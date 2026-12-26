// SPDX-License-Identifier: GPL-3.0-or-later
// New Year Fireworks: shells over the desktop, a box with a fuse in the corner, the countdown.
// Offline by design: this file imports nothing network related.
//
// The sister of Christmas Snow, and built like it. This code runs on the compositor's main
// thread: an endless loop here freezes the desktop. Keep loops counted, and see guard.js for
// what happens if something still goes wrong. The fireworks themselves are in show.js.
//
// Between two shells nothing moves, so nothing is drawn: the clock that drives the stars stops
// and a timer starts it again.

import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';

import {BOX_H, BOX_W, DOT, GLOW, MUZZLE, TAIL_H, TAIL_W, dot, drawBox, fuseEnd, shape, softLight, tail} from './art.js';
import {StartGuard} from './guard.js';
import {Pace} from './pace.js';
import {FUSE_SECONDS, Show, nearMidnight, visibleEdges} from './show.js';

const FIRST_DELAY_MS = 6000;    // first start in a session: let the login settle
const AGAIN_DELAY_MS = 500;     // later starts, e.g. after unlocking the screen
const PROVEN_US = 60e6;         // time without trouble after which the session counts as healthy
const SLOW_TICK_US = 100000;    // a tick this slow is a strike...
const MAX_STRIKES = 10;         // ...and this many within STRIKE_WINDOW ticks stops it
const STRIKE_WINDOW = 300;
const SOFTWARE_FPS = 24;        // most steps per second without a GPU...
const SOFTWARE_RARE = 4;        // ...where only every 4th shell goes up...
const SOFTWARE_FUSE_S = 12;     // ...and the fuse is painted this often: each time may paint the whole screen
const LOOK_US = 400000;         // how often to look where the windows are, while something burns
const SPIT_US = 2.4e6;          // a few sparks at the end of the fuse this often
const BOX_MARGIN = 26;          // px from the right edge
const DOCK_NAME_RE = /dock|dash|taskbar|panel/i;

const EDGE_TYPES = new Set([Meta.WindowType.NORMAL, Meta.WindowType.DIALOG, Meta.WindowType.MODAL_DIALOG, Meta.WindowType.UTILITY, Meta.WindowType.DOCK]);
const INTERNAL_KEYS = new Set(['start-pending', 'safe-mode']);

/** What a picture is painted by, and its size. */
const KIND = {dot: [dot, DOT, DOT], tail: [tail, TAIL_W, TAIL_H], glow: [softLight, GLOW, GLOW]};

function image(data, w, h) {
    const content = St.ImageContent.new_with_preferred_size(w, h);
    content.set_bytes(global.stage.context.get_backend().get_cogl_context(), new GLib.Bytes(data), Cogl.PixelFormat.RGBA_8888_PRE, w, h, w * 4);
    return content;
}

/** Refresh rate of the fastest screen: the one the timeline follows. */
function refreshRate() {
    return Math.max(...global.stage.peek_stage_views().map(v => v.get_refresh_rate()));
}

// These outlive disable(), which the shell calls whenever the screen is locked.
let startedBefore = false;      // in this shell process
let burnt = 0;                  // seconds the fuse has been burning

export default class NewYearFireworks extends Extension {
    // ---- lifecycle ------------------------------------------------------

    enable() {
        this._settings = this.getSettings();
        this._guard = new StartGuard(this._settings);
        this._signals = [];
        this._connect(this._settings, 'changed', (_s, key) => this._onSettings(key));
        this._connect(global, 'shutdown', () => this._onShutdown());

        // The mark is set before the wait, so it is on disk by the time any of this runs.
        if (this._guard.check())
            this._guard.arm();
        this._later(startedBefore ? AGAIN_DELAY_MS : FIRST_DELAY_MS, () => this._startWhenReady());
    }

    disable() {
        this._stop();
        this._guard?.disarm();
        for (const [obj, id] of this._signals ?? [])
            obj.disconnect(id);
        this._signals = null;
        this._notification?.destroy();
        this._notification = null;
        this._guard = null;
        this._settings = null;
    }

    /** Logout or power off. The shell does not call disable() here and destroys our actors. */
    _onShutdown() {
        const pending = this._guard.pending;
        this._stop();
        this._guard.disarm();
        if (pending)
            this._settings.constructor.sync();  // the process is about to exit
    }

    _connect(obj, signal, cb) {
        this._signals.push([obj, obj.connect(signal, cb)]);
    }

    _later(ms, fn) {
        this._cancelLater();
        this._laterId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => {
            this._laterId = 0;
            fn();
            return GLib.SOURCE_REMOVE;
        });
        GLib.Source.set_name_by_id(this._laterId, '[new-year-fireworks] later');
    }

    _cancelLater() {
        if (this._laterId)
            GLib.source_remove(this._laterId);
        this._laterId = 0;
    }

    _startWhenReady() {
        if (this._guard.safeMode)
            this._notifySafeMode();
        else if (Main.layoutManager._startingUp)
            this._later(FIRST_DELAY_MS, () => this._startWhenReady());
        else
            this._try(() => this._start());
    }

    /** Whatever goes wrong stops the fireworks, never the desktop. */
    _try(fn) {
        try {
            fn();
        } catch (e) {
            this._trip(`${e.message}\n${e.stack}`);
        }
    }

    _start() {
        startedBefore = true;
        if (this._container || !this._settings)
            return;
        this._guard.arm();
        this._gpu = global.backend.is_rendering_hardware_accelerated();
        this._images = new Map();
        this._actors = [];
        this._tails = [];
        this._lights = [];
        this._show = new Show();
        this._failure = null;
        this._ran = this._ticks = this._strikes = this._stepAt = 0;
        this._nextLook = this._nextSpit = this._nextClock = 0;
        this._last = GLib.get_monotonic_time();

        this._container = new St.Widget({name: 'new-year-fireworks', reactive: false, can_focus: false, track_hover: false});
        this._container.connect('destroy', () => {
            // Someone else (the shell, at shutdown) destroyed the actors: never touch them again.
            this._container = null;
            this._stop();
        });
        this._loadSettings();
        Main.layoutManager.connectObject('monitors-changed', () => {
            this._fit();
            this._newPace();
        }, this);

        // Steps run inside the compositor's frame clock, so motion lands exactly on frames.
        this._newPace();
        global.stage.connectObject('after-update', () => {
            if (this._stepAt)
                this._pace?.cost((GLib.get_monotonic_time() - this._stepAt) / 1000);
            this._stepAt = 0;
        }, this);
        this._timeline = new Clutter.Timeline({actor: global.stage, duration: 1000, repeat_count: -1});
        // Keep a reference outside of JavaScript as well: an object that only JavaScript owns makes
        // GJS stop the whole desktop for a full garbage collection every few seconds.
        this._holder = new Gio.ListStore({item_type: Clutter.Timeline});
        this._holder.append(this._timeline);
        this._timeline.connect('new-frame', timeline => this._onFrame(timeline.get_delta()));
        this._timeline.start();
    }

    _newPace() {
        // Without a GPU every frame is drawn by the CPU, on all cores: be modest there.
        this._pace = new Pace(refreshRate(), Math.min(this._cfg.fps, this._gpu ? Infinity : SOFTWARE_FPS));
    }

    /** Safe to call at any time and more than once. */
    _stop() {
        this._cancelLater();
        this._timeline?.stop();
        this._timeline = null;
        this._holder = null;
        Main.layoutManager.disconnectObject(this);
        global.stage.disconnectObject(this);
        const container = this._container;
        this._container = null;
        this._show = null;
        this._actors = null;
        this._tails = null;
        this._lights = null;
        this._images = null;
        this._box = null;
        this._pace = null;
        container?.destroy();
    }

    /** Give up for good (until the user turns it back on) instead of risking the desktop. */
    _trip(reason) {
        console.error(`[new-year-fireworks] stopped: ${reason}`);
        this._stop();
        this._guard?.trip();
        this._notifySafeMode();
    }

    _notifySafeMode() {
        if (this._notification || !this._settings)
            return;
        const source = MessageTray.getSystemSource();
        this._notification = new MessageTray.Notification({
            source,
            title: 'New Year Fireworks are paused',
            body: 'Last time, the desktop stopped before they had proven stable, so they stay off for safety.',
            iconName: 'dialog-warning-symbolic',
        });
        this._notification.connect('destroy', () => (this._notification = null));
        this._notification.addAction('Turn Fireworks Back On', () => this._settings?.set_boolean('safe-mode', false));
        source.addNotification(this._notification);
    }

    // ---- settings -------------------------------------------------------

    _loadSettings() {
        const s = this._settings;
        this._cfg = {
            strength: s.get_double('strength'), box: s.get_int('box-height'), inFront: s.get_boolean('in-front'),
            bounce: s.get_boolean('bounce'), countdown: s.get_boolean('countdown'), fps: s.get_int('frame-rate'),
            hideOverview: s.get_boolean('hide-in-overview'), hideFullscreen: s.get_boolean('hide-in-fullscreen'),
        };
        this._show.configure({colors: s.get_strv('colors'), size: s.get_double('burst-size'), perMinute: s.get_int('per-minute') / (this._gpu ? 1 : SOFTWARE_RARE)});
        this._container.get_parent()?.remove_child(this._container);
        if (this._cfg.inFront)
            Main.uiGroup.add_child(this._container);
        else
            global.window_group.insert_child_above(this._container, Main.layoutManager._backgroundGroup);
        this._makeBox();
        this._fit();
    }

    _onSettings(key) {
        if (key === 'safe-mode' && !this._guard.safeMode && !this._container) {
            this._notification?.destroy();
            this._later(AGAIN_DELAY_MS, () => this._startWhenReady());
        }
        if (INTERNAL_KEYS.has(key) || !this._container)
            return;
        this._try(() => {
            if (key === 'volley')
                burnt = FUSE_SECONDS;
            else
                this._loadSettings();
            if (key === 'frame-rate')
                this._newPace();
            this._wake();
        });
    }

    _fit() {
        const [w, h] = global.stage.get_size();
        this._container.set_position(0, 0);
        this._container.set_size(w, h);
        const m = Main.layoutManager.primaryMonitor;
        this._show.resize(w, m ? m.y + m.height : h);
        this._nextLook = 0;
    }

    // ---- the box --------------------------------------------------------

    _makeBox() {
        this._box?.actor.destroy();
        this._box = null;
        const h = this._cfg.box;
        if (h <= 0)
            return;
        const w = Math.round(h * BOX_W / BOX_H);
        const actor = new St.DrawingArea({reactive: false, width: w, height: h});
        actor.connect('repaint', () => {
            // Errors in a paint handler are only logged, so hand them to the next step.
            try {
                const cr = actor.get_context();
                try {
                    drawBox(cr, ...actor.get_surface_size(), Math.min(1, burnt / FUSE_SECONDS), this._show?.colors ?? []);
                } finally {
                    cr.$dispose();
                }
            } catch (e) {
                this._failure ??= e;
            }
        });
        this._container.insert_child_at_index(actor, 0);
        this._box = {actor, w, h, x: 0, y: 0};
    }

    /** Bottom right of the primary monitor, on a dock that lies along the bottom there, next to one on the right. */
    _placeBox(docks) {
        const m = Main.layoutManager.primaryMonitor, box = this._box;
        if (!m || !box)
            return;
        let x = m.x + m.width - box.w - BOX_MARGIN, y = m.y + m.height;
        for (const d of docks) {
            if (d.x >= x + box.w || d.x + d.w <= x || d.y + d.h < m.y + m.height - box.h || d.y >= m.y + m.height)
                continue;
            if (d.h < m.height * 0.3)
                y = Math.min(y, d.y + 1);
            else if (d.x > m.x + m.width / 2)
                x = Math.min(x, d.x - box.w - BOX_MARGIN);
        }
        box.x = Math.round(x);
        box.y = Math.round(y) - box.h;
        box.actor.set_position(box.x, box.y);
    }

    _burnFuse(seconds, now) {
        const box = this._box;
        if (!box)
            return;
        burnt += seconds;
        box.actor.queue_repaint();
        if (burnt >= FUSE_SECONDS) {
            burnt = 0;
            this._show.volley(box.x + MUZZLE[0] * box.w, box.y + MUZZLE[1] * box.h);
        } else if (now >= this._nextSpit) {
            this._nextSpit = now + SPIT_US;
            const [fx, fy] = fuseEnd(burnt / FUSE_SECONDS);
            this._show.spit(box.x + fx * box.w, box.y + fy * box.h, 3);
        }
    }

    // ---- windows --------------------------------------------------------

    _look() {
        const rects = [], docks = [];
        for (const actor of global.get_window_actors()) {
            const win = actor.meta_window;
            if (!win || !actor.visible || win.minimized || !EDGE_TYPES.has(win.get_window_type()))
                continue;
            const f = win.get_frame_rect();
            const r = {x: f.x, y: f.y, w: f.width, h: f.height};
            rects.push(r);
            if (win.get_window_type() === Meta.WindowType.DOCK)
                docks.push(r);
        }
        for (const t of Main.layoutManager._trackedActors ?? []) {
            const a = t?.actor;
            if (!a || a === Main.layoutManager.panelBox || !a.visible || !a.mapped || !a.has_allocation() || !DOCK_NAME_RE.test(a.name ?? ''))
                continue;
            const seen = this._background(a);
            const [x, y] = seen.get_transformed_position(), [w, h] = seen.get_transformed_size();
            if ([x, y, w, h].every(Number.isFinite) && w >= 40 && h >= 20)
                docks.push({x, y, w, h});
        }
        this._placeBox(docks);
        this._show.setEdges(this._cfg.bounce && this._cfg.inFront ? visibleEdges(rects.concat(docks)) : []);
    }

    /** What you see of a dock: GNOME's dash, Dash to Dock and Ubuntu Dock are wider than their background. */
    _background(dock) {
        let level = [dock];
        for (let depth = 0; depth < 14 && level.length > 0; depth++) {
            const next = [];
            for (const node of level) {
                if (!node.mapped)
                    continue;
                if (node.has_style_class_name?.('dash-background'))
                    return node;
                if (next.length < 500)
                    next.push(...node.get_children());
            }
            level = next;
        }
        return dock;
    }

    _shouldShow() {
        return !(this._cfg.hideOverview && Main.overview.visible) &&
            !(this._cfg.hideFullscreen && Main.layoutManager.monitors.some(m => m.inFullscreen));
    }

    // ---- time -----------------------------------------------------------

    _onFrame(ms) {
        const step = this._container ? this._pace.frame(ms) : 0;
        if (!step)
            return;
        const now = this._stepAt = GLib.get_monotonic_time();
        this._try(() => {
            if (this._failure)
                throw this._failure;
            this._tick(now, Math.min(step / 1000, 0.1));
        });
        if (!this._container)
            return;
        if (++this._ticks % STRIKE_WINDOW === 0)
            this._strikes = 0;
        if (GLib.get_monotonic_time() - now > SLOW_TICK_US && ++this._strikes >= MAX_STRIKES)
            this._trip('animation is too slow on this machine');
    }

    _tick(now, dt) {
        const passed = Math.min(now - this._last, 5e6);
        this._last = now;
        if (this._ran < PROVEN_US && (this._ran += passed) >= PROVEN_US)
            this._guard.disarm();
        if (!this._shouldShow()) {
            this._container.hide();
            this._sleep(500);
            return;
        }
        if (now >= this._nextLook) {
            this._nextLook = now + LOOK_US;
            this._look();
        }
        if (now >= this._nextClock) {
            const since = this._nextClock ? (now - this._nextClock) / 1e6 + 1 : 0;
            this._nextClock = now + 1e6;
            this._burnFuse(Math.min(since, SOFTWARE_FUSE_S + 1), now);
            if (this._cfg.countdown)
                this._show.clock(new Date());
        }
        this._show.step(dt);
        this._draw();
        if (this._show.idle) {
            // Nothing burns. The fuse moves once a second, and near midnight nobody may be late.
            const most = nearMidnight(new Date()) ? 1000 : !this._gpu ? SOFTWARE_FUSE_S * 1000 : this._box ? 1000 : 5000;
            this._sleep(Math.max(20, Math.min(most, this._show.rest * 1000)));
        }
    }

    /** Stop the frame clock for a while. */
    _sleep(ms) {
        this._timeline.stop();
        const began = GLib.get_monotonic_time();
        this._later(Math.ceil(ms), () => {
            this._show?.sleep((GLib.get_monotonic_time() - began) / 1e6);
            this._wake();
        });
    }

    _wake() {
        if (!this._container || this._timeline.is_playing())
            return;
        this._cancelLater();
        if (this._shouldShow())
            this._container.show();
        this._pace.skip();
        this._timeline.start();
    }

    // ---- drawing --------------------------------------------------------

    _image(color, [paint, w, h]) {
        const key = paint.name + color;
        let content = this._images.get(key);
        if (!content)
            this._images.set(key, content = image(paint(color), w, h));
        return content;
    }

    /** An actor for one picture, made when it is needed for the first time and kept. */
    _picture(list, i, kind, color, px, py) {
        let a = list[i];
        if (!a) {
            a = list[i] = new Clutter.Actor({reactive: false, width: kind[1], height: kind[2]});
            a.set_pivot_point(px, py);
            this._container.add_child(a);
        }
        if (a._color !== color) {
            a._color = color;
            a.content = this._image(color, kind);
        }
        return a;
    }

    /** Every star is a small picture that is moved, turned and stretched: nothing is painted again. */
    _draw() {
        const {stars, glows} = this._show, strength = this._cfg.strength * 255;
        for (let i = 0; i < stars.length; i++) {
            const s = stars[i];
            if (!s.on) {
                if (this._actors[i]?.visible)
                    this._actors[i].hide();
                if (this._tails[i]?.visible)
                    this._tails[i].hide();
                continue;
            }
            const [size, thick, long] = shape(s), opacity = Math.round(Show.alpha(s) * strength);
            if (long > 0) {
                const t = this._picture(this._tails, i, KIND.tail, s.color, 1, 0.5);
                t.set_scale(long, thick);
                t.rotation_angle_z = Math.atan2(s.vy, s.vx) * 180 / Math.PI;
                t.set_translation(s.x - TAIL_W, s.y - TAIL_H / 2, 0);
                t.opacity = opacity;
                t.show();
            } else {
                this._tails[i]?.hide();
            }
            const a = this._picture(this._actors, i, KIND.dot, s.color, 0.5, 0.5);
            a.set_scale(size, size);
            a.set_translation(s.x - DOT / 2, s.y - DOT / 2, 0);
            a.opacity = opacity;
            a.show();
        }
        if (!this._gpu)
            return;     // a large soft light is the most expensive thing to blend without a GPU
        for (let i = 0; i < glows.length; i++) {
            const g = glows[i];
            if (!g.on) {
                this._lights[i]?.hide();
                continue;
            }
            const a = this._picture(this._lights, i, KIND.glow, g.color, 0.5, 0.5);
            a.set_scale(g.r * 2 / GLOW, g.r * 2 / GLOW);
            a.set_translation(g.x - GLOW / 2, g.y - GLOW / 2, 0);
            a.opacity = Math.round((1 - g.age / g.life) ** 2 * strength * 0.24);
            a.show();
        }
    }
}
