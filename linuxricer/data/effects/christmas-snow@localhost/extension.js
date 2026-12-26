// SPDX-License-Identifier: GPL-3.0-or-later
// Christmas Snow: falling snow that drifts on windows, docks, dock icons and the top bar.
// Offline by design: this file imports nothing network related.
//
// This code runs on the compositor's main thread: an endless loop here freezes the desktop.
// Keep loops counted, pass shell geometry through cleanRect(), and see guard.js for what
// happens if something still goes wrong.

import Cairo from 'cairo';
import Clutter from 'gi://Clutter';
import Cogl from 'gi://Cogl';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';

import {GRID_H, GRID_W, caneWidth, drawCane, drawSnowman} from './decor.js';
import {Flurry, cpuSeconds} from './flurry.js';
import {StartGuard} from './guard.js';
import {Pace} from './pace.js';
import {Pile, STEP, cleanRect, segments} from './pile.js';

// Lifecycle
const FIRST_DELAY_MS = 6000;    // first start in a session: let the login settle
const AGAIN_DELAY_MS = 500;     // later starts, e.g. after unlocking the screen
const PROVEN_US = 60e6;         // running time after which the session counts as healthy
const SLOW_TICK_US = 100000;    // a tick this slow is a strike...
const MAX_STRIKES = 10;         // ...and this many within STRIKE_WINDOW ticks stops the snow
const STRIKE_WINDOW = 300;
const SOFTWARE_FPS = 24;        // most steps per second without a GPU
const STILL_MS = 250;           // between two flurries: how often to see whether a window moved...
const STILL_MOVING_MS = 40;     // ...and while one does

// Reading the positions of windows, bar and docks
const LOOK_US = 200000;         // this often while nothing moves...
const FOLLOW_US = 700000;       // ...and on every step for this long after something did
const DOCK_SEARCH_US = 5e6;     // how often to look for new icons in a dock

// Piles. Work is spread out, a pile or two per step, so that no step takes much longer than
// the others: an uneven step is visible as a stutter.
const GROW_US = 400000;         // how often a drift changes shape
const REPAINT_MIN_US = 400000;  // per pile
const REPAINTS_PER_STEP = 2;
const PURGE_US = 10e6;
const REPAINT_DELTA = 0.3;      // px of change worth a repaint
const KEEP_HIDDEN_US = 600e6;   // an auto-hidden bar or dock keeps its snow this long
const MAX_PILES = 96;
const MAX_SURFACES = 160;
const WINDOW_INSET = 10;        // keep piles off rounded window corners
const DOCK_INSET = 6;
const DRAPE_CAP = 8;            // snow hanging over a bar or a window at the screen edge
const ICON_CAP = 6;
const ICON_SINK = 3;            // icons have some transparent padding at the top
const MIN_ROOM = 5;             // less space than this above a window: drape instead

// Decorations
const BUILD_SECONDS = 180;      // from the first snowball to the hat
const SNOWMAN_MARGIN = 28;      // px from the right edge

const DOCK_NAME_RE = /dock|dash|taskbar|panel/i;

const PILE_WINDOW_TYPES = new Set([
    Meta.WindowType.NORMAL,
    Meta.WindowType.DIALOG,
    Meta.WindowType.MODAL_DIALOG,
    Meta.WindowType.UTILITY,
    Meta.WindowType.SPLASHSCREEN,
]);

const INTERNAL_KEYS = new Set(['start-pending', 'safe-mode']);

/** On-screen rectangle of an actor, or null while it is hidden or not laid out. */
function actorRect(actor) {
    if (!actor?.visible || !actor.mapped || !actor.has_allocation())
        return null;
    const [x, y] = actor.get_transformed_position();
    const [w, h] = actor.get_transformed_size();
    return cleanRect(x, y, w, h);
}

function overlapX(a, b) {
    return Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
}

/** A white dot with a soft edge, `px` wide. Flakes of the same size share one image. */
function flakeImage(px) {
    const data = new Uint8Array(px * px * 4);
    const c = (px - 1) / 2;
    for (let y = 0; y < px; y++) {
        for (let x = 0; x < px; x++) {
            const cover = Math.min(1, Math.max(0, px / 2 - Math.hypot(x - c, y - c)));
            data.fill(Math.round(cover * 255), (y * px + x) * 4, (y * px + x) * 4 + 4);
        }
    }
    const image = St.ImageContent.new_with_preferred_size(px, px);
    image.set_bytes(global.stage.context.get_backend().get_cogl_context(), new GLib.Bytes(data),
        Cogl.PixelFormat.RGBA_8888_PRE, px, px, px * 4);
    return image;
}

/** Refresh rate of the fastest screen: the one the timeline follows. */
function refreshRate() {
    return Math.max(...global.stage.peek_stage_views().map(v => v.get_refresh_rate()));
}

// These outlive disable(), which the shell calls whenever the screen is locked.
let startedBefore = false;      // in this shell process
let snowmanAge = 0;             // seconds he has been built for

export default class ChristmasSnow extends Extension {
    // ---- lifecycle ------------------------------------------------------

    enable() {
        this._settings = this.getSettings();
        this._guard = new StartGuard(this._settings);
        this._signals = [];
        this._connect(this._settings, 'changed', (_s, key) => this._onSettings(key));
        this._connect(global, 'shutdown', () => this._onShutdown());

        // The mark is set before the wait, so it is on disk by the time any snow code runs.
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

    _later(ms, fn) {
        this._cancelLater();
        this._laterId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => {
            this._laterId = 0;
            fn();
            return GLib.SOURCE_REMOVE;
        });
        GLib.Source.set_name_by_id(this._laterId, '[christmas-snow] later');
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
            this._tryStart();
    }

    _tryStart() {
        try {
            this._start();
        } catch (e) {
            this._trip(`${e.message}\n${e.stack}`);
        }
    }

    _start() {
        startedBefore = true;
        if (this._container || !this._settings)
            return;
        this._guard.arm();
        this._loadSettings();

        this._flakes = [];
        this._canes = [];
        this._flakeImages = new Map();
        this._piles = new Map();
        this._dockCache = new Map();
        this._surfaces = [];
        this._look();
        const now = GLib.get_monotonic_time();
        this._lastUpdate = now;
        this._nextSlip = now + 15e6;
        this._nextPurge = 0;
        this._turns = [];
        this._stepAt = 0;
        this._ran = 0;
        this._ticks = 0;
        this._strikes = 0;
        this._failure = null;

        this._container = new St.Widget({
            name: 'christmas-snow',
            reactive: false,
            can_focus: false,
            track_hover: false,
        });
        this._container.connect('destroy', () => {
            // Someone else (the shell, at shutdown) destroyed the actors: never touch them again.
            this._container = null;
            this._flakes = null;
            this._canes = null;
            this._snowman = null;
            this._piles = null;
            this._air = null;
            this._stop();
        });
        this._air = new Clutter.Actor({reactive: false});  // what falls; what lies is in the container itself
        this._container.add_child(this._air);
        this._flurry = global.backend.is_rendering_hardware_accelerated() || !this._cfg.flurries ? null
            : new Flurry(() => cpuSeconds(f => new TextDecoder().decode(GLib.file_get_contents(f)[1])));
        this._flurry?.start(now / 1e6);
        this._still = false;
        this._fitContainer();
        Main.uiGroup.add_child(this._container);
        this._rebuildFlakes(true);
        this._rebuildCanes();
        this._rebuildSnowman();

        Main.layoutManager.connectObject('monitors-changed', () => {
            this._fitContainer();
            this._newPace();
            this._look();
        }, this);
        // Things that are about to move: follow them on every step instead of looking now and
        // then. Whatever is missing here is still noticed within LOOK_US.
        const follow = () => this._follow();
        global.display.connectObject('grab-op-begin', follow, 'grab-op-end', follow,
            'window-created', follow, 'restacked', follow, this);
        Main.layoutManager.panelBox.connectObject('notify::y', follow, 'notify::translation-y', follow,
            'notify::visible', follow, this);

        // Steps run inside the compositor's frame clock, so motion lands exactly on frames.
        this._newPace();
        global.stage.connectObject('after-update', () => {
            if (this._stepAt)
                this._pace?.cost((GLib.get_monotonic_time() - this._stepAt) / 1000);
            this._stepAt = 0;
        }, this);
        this._timeline = new Clutter.Timeline({actor: global.stage, duration: 1000, repeat_count: -1});
        // Keep a reference outside of JavaScript as well. An object that only JavaScript owns makes
        // GJS schedule a full garbage collection every time native code lets go of it, here after
        // every frame signal: the whole desktop then stops for a moment every 10 seconds.
        this._holder = new Gio.ListStore({item_type: Clutter.Timeline});
        this._holder.append(this._timeline);
        this._timeline.connect('new-frame', timeline => this._onFrame(timeline.get_delta()));
        this._timeline.start();
    }

    _newPace() {
        // Without a GPU every frame is drawn by the CPU, on all cores: be modest there.
        const gpu = global.backend.is_rendering_hardware_accelerated();
        this._pace = new Pace(refreshRate(), Math.min(this._cfg.fps, gpu ? Infinity : SOFTWARE_FPS));
    }

    /** Safe to call at any time and more than once. */
    _stop() {
        this._cancelLater();
        this._timeline?.stop();
        this._timeline = null;
        this._holder = null;
        Main.layoutManager.disconnectObject(this);
        Main.layoutManager.panelBox.disconnectObject(this);
        global.display.disconnectObject(this);
        global.stage.disconnectObject(this);
        for (const dock of [...this._dockCache?.keys() ?? []])
            this._forgetDock(dock);
        this._dockCache = null;
        const container = this._container;
        this._container = null;
        this._flakes = null;
        this._canes = null;
        this._snowman = null;
        this._flakeImages = null;
        this._piles = null;
        this._surfaces = null;
        this._pace = null;
        this._air = null;
        this._flurry = null;
        container?.destroy();
    }

    /** Give up for good (until the user turns snow back on) instead of risking the desktop. */
    _trip(reason) {
        console.error(`[christmas-snow] stopped: ${reason}`);
        this._stop();
        this._guard.trip();
        this._notifySafeMode();
    }

    _notifySafeMode() {
        if (this._notification)
            return;
        const source = MessageTray.getSystemSource();
        this._notification = new MessageTray.Notification({
            source,
            title: 'Christmas Snow is paused',
            body: 'Last time, the desktop stopped before the snow had proven stable, so it stays off for safety.',
            iconName: 'weather-snow-symbolic',
        });
        this._notification.connect('destroy', () => (this._notification = null));
        this._notification.addAction('Turn Snow Back On',
            () => this._settings?.set_boolean('safe-mode', false));
        source.addNotification(this._notification);
    }

    /**
     * A screen refresh. `ms` is the time between this one and the previous one on the frame
     * clock, not the time at which this script happened to run: that varies by milliseconds.
     */
    _onFrame(ms) {
        const step = this._container ? this._pace.frame(ms) : 0;
        if (!step)
            return;
        const now = this._stepAt = GLib.get_monotonic_time();
        const elapsed = Math.min(now - this._lastUpdate, 1e6);
        this._lastUpdate = now;
        try {
            if (this._failure)
                throw this._failure;
            this._tick(now, Math.min(step / 1000, 0.1));
        } catch (e) {
            this._trip(`${e.message}\n${e.stack}`);
            return;
        }

        if (++this._ticks % STRIKE_WINDOW === 0)
            this._strikes = 0;
        if (GLib.get_monotonic_time() - now > SLOW_TICK_US && ++this._strikes >= MAX_STRIKES) {
            this._trip('animation is too slow on this machine');
            return;
        }
        if (this._ran < PROVEN_US) {
            this._ran += elapsed;
            if (this._ran >= PROVEN_US)
                this._guard.disarm();
        }
    }

    /** Hidden (overview, fullscreen): stop the frame clock and poll cheaply until visible. */
    _pause() {
        this._container.hide();
        this._timeline.stop();
        this._later(500, () => {
            if (!this._container)
                return;
            if (!this._shouldShow()) {
                this._pause();
                return;
            }
            this._container.show();
            this._look();
            if (this._still)
                this._rest();
            else
                this._fall();
        });
    }

    /** Let the frame clock run (again). */
    _fall() {
        this._lastUpdate = GLib.get_monotonic_time();
        this._pace.skip();
        this._timeline.start();
    }

    // ---- flurries, without a GPU ----------------------------------------

    /** The flurry is over. The air is clear, and nothing is painted until something moves. */
    _endFlurry(now) {
        this._still = true;
        this._stillUntil = now + this._flurry.stop(now / 1e6) * 1e6;
        this._air.hide();
        this._timeline.stop();
        this._rest();
    }

    /** Between two flurries the snow that lies follows its windows, and that is all. */
    _rest() {
        const now = GLib.get_monotonic_time();
        this._later(now < this._followUntil ? STILL_MOVING_MS : STILL_MS, () => {
            try {
                if (this._container)
                    this._restStep(GLib.get_monotonic_time());
            } catch (e) {
                this._trip(`${e.message}\n${e.stack}`);
            }
        });
    }

    _restStep(now) {
        if (this._failure)
            throw this._failure;
        if (!this._shouldShow()) {
            this._pause();
            return;
        }
        this._syncPiles(this._gatherSurfaces(), now);
        this._updatePiles(now, false);
        if (this._snowman?.goal)
            this._stepSnowman(0);
        if (now < this._stillUntil) {
            this._rest();
            return;
        }
        this._still = false;
        const [, H] = global.stage.get_size();
        for (const f of this._flakes)
            this._respawn(f, H * 0.8);
        for (const c of this._canes)
            this._respawnCane(c, Math.random() * H);
        this._air.opacity = 255;
        this._air.show();
        this._flurry.start(now / 1e6);
        this._fall();
    }

    // ---- settings -------------------------------------------------------

    _loadSettings() {
        const s = this._settings;
        this._cfg = {
            count: s.get_int('flake-count'),
            size: s.get_double('flake-size'),
            speed: s.get_double('fall-speed'),
            wind: s.get_double('wind'),
            maxPile: s.get_int('max-pile-height'),
            groundPile: s.get_int('ground-pile-height'),
            pileWindows: s.get_boolean('pile-on-windows'),
            pileBar: s.get_boolean('pile-on-bar'),
            pileDocks: s.get_boolean('pile-on-docks'),
            pileIcons: s.get_boolean('pile-on-dock-icons'),
            hideOverview: s.get_boolean('hide-in-overview'),
            hideFullscreen: s.get_boolean('hide-in-fullscreen'),
            debug: s.get_boolean('debug-timing'),
            fps: s.get_int('frame-rate'),
            canes: s.get_int('candy-canes'),
            snowman: s.get_int('snowman-height'),
            flurries: s.get_boolean('flurries'),
        };
    }

    _onSettings(key) {
        if (key === 'safe-mode' && !this._guard.safeMode && !this._container) {
            this._notification?.destroy();
            this._later(AGAIN_DELAY_MS, () => this._startWhenReady());
        }
        if (INTERNAL_KEYS.has(key) || !this._container)
            return;
        this._loadSettings();
        if (key === 'flake-count' || key === 'flake-size')
            this._rebuildFlakes(false);
        if (key === 'candy-canes')
            this._rebuildCanes();
        if (key === 'snowman-height')
            this._rebuildSnowman();
        if (key === 'frame-rate')
            this._newPace();
        if (key === 'flurries') {
            this._stop();
            this._later(AGAIN_DELAY_MS, () => this._startWhenReady());
            return;
        }
        this._look();
    }

    _connect(obj, signal, cb) {
        this._signals.push([obj, obj.connect(signal, cb)]);
    }

    // ---- container ------------------------------------------------------

    _fitContainer() {
        const [w, h] = global.stage.get_size();
        this._container.set_position(0, 0);
        this._container.set_size(w, h);
    }

    _shouldShow() {
        if (this._cfg.hideOverview && Main.overview.visible)
            return false;
        return !(this._cfg.hideFullscreen &&
            Main.layoutManager.monitors.some(m => m.inFullscreen));
    }

    // ---- flakes ---------------------------------------------------------

    _rebuildFlakes(initial) {
        for (const f of this._flakes)
            f.actor.destroy();
        this._flakes = [];
        const [, H] = global.stage.get_size();
        for (let i = 0; i < this._cfg.count; i++) {
            const f = this._makeFlake();
            this._flakes.push(f);
            // Stagger the first appearance so snow does not arrive as one wall.
            this._respawn(f, initial ? H : H * 0.3);
        }
    }

    _makeFlake() {
        const r = Math.random();
        const size = (1.5 + r * r * 3.5) * this._cfg.size;
        const px = Math.max(2, Math.round(size) + 1);     // one more for the soft edge
        let content = this._flakeImages.get(px);
        if (!content)
            this._flakeImages.set(px, content = flakeImage(px));
        const actor = new Clutter.Actor({
            content,
            reactive: false,
            width: px,
            height: px,
            opacity: Math.min(255, 130 + Math.round(size / (5 * this._cfg.size) * 125)),
        });
        this._air.add_child(actor);
        return {
            actor,
            size: px - 1,
            x: 0, y: 0,
            vy: (22 + size * 11 / this._cfg.size) * (0.8 + Math.random() * 0.4),
            sway: 8 + Math.random() * 18,
            freq: 0.6 + Math.random() * 1.4,
            phase: Math.random() * Math.PI * 2,
            t: 0,
        };
    }

    _respawn(f, spread = 80) {
        f.x = Math.random() * global.stage.get_size()[0];
        f.y = -f.size - Math.random() * spread;
    }

    // ---- decorations ----------------------------------------------------

    /** A drawing that is painted when it changes, not when it moves. */
    _makeDrawing(width, height, draw) {
        const actor = new St.DrawingArea({reactive: false, width, height});
        actor.connect('repaint', () => {
            // Errors in a paint handler are only logged, so hand them to the next frame.
            try {
                const cr = actor.get_context();
                try {
                    draw(cr, ...actor.get_surface_size());
                } finally {
                    cr.$dispose();
                }
            } catch (e) {
                this._failure ??= e;
            }
        });
        return actor;
    }

    _rebuildCanes() {
        for (const c of this._canes)
            c.actor.destroy();
        this._canes = [];
        const [, H] = global.stage.get_size();
        for (let i = 0; i < this._cfg.canes; i++) {
            const h = Math.round(22 + Math.random() * 12);
            const w = caneWidth(h);
            const flip = Math.random() < 0.5;
            const actor = this._makeDrawing(w, h, (cr, sw, sh) => drawCane(cr, sw, sh, flip));
            actor.set_pivot_point(0.5, 0.5);
            this._air.add_child(actor);
            const c = {
                actor, w, h,
                x: 0, y: 0, t: Math.random() * 10,
                vy: 48 + h * 0.9 + Math.random() * 14,
                sway: 10 + Math.random() * 12,
                freq: 0.5 + Math.random() * 0.4,
                tilt: 14 + Math.random() * 16,
                lean: Math.random() * 30 - 15,
            };
            this._canes.push(c);
            this._respawnCane(c, H * (i + Math.random()) / this._cfg.canes);
        }
    }

    _respawnCane(c, above) {
        c.x = Math.random() * Math.max(1, global.stage.get_size()[0] - c.w);
        c.y = -c.h * 1.5 - above;
    }

    _stepCanes(dt) {
        const [W, H] = global.stage.get_size();
        for (const c of this._canes) {
            c.t += dt;
            c.y += c.vy * this._cfg.speed * dt;
            const swing = Math.sin(c.t * c.freq * 2);
            c.x += (swing * c.sway + this._cfg.wind * 35) * dt;
            if (c.y > H + c.h || c.x < -2 * c.w || c.x > W + c.w)
                this._respawnCane(c, Math.random() * H * 0.6);
            c.actor.set_translation(c.x, c.y, 0);
            c.actor.rotation_angle_z = c.lean + swing * c.tilt;
        }
    }

    _rebuildSnowman() {
        this._snowman?.actor.destroy();
        this._snowman = null;
        const h = this._cfg.snowman;
        if (h <= 0)
            return;
        const w = Math.round(h * GRID_W / GRID_H);
        const actor = this._makeDrawing(w, h,
            (cr, sw, sh) => drawSnowman(cr, sw, sh, snowmanAge / BUILD_SECONDS));
        this._container.insert_child_at_index(actor, 0);    // his feet are in the snow
        this._snowman = {actor, w, h, x: null, y: null, goal: null, drawn: snowmanAge};
    }

    /**
     * Bottom right of the primary monitor. He stands on a dock or bar that lies along the bottom
     * there, and next to one that runs down the right side.
     */
    _snowmanSpot(surfaces) {
        const m = Main.layoutManager.primaryMonitor;
        const {w, h} = this._snowman;
        const spot = m && cleanRect(m.x + m.width - w - SNOWMAN_MARGIN, m.y + m.height, w, h);
        if (!spot)
            return null;
        const bottom = spot.y;
        for (const s of surfaces) {
            if ((s.kind !== 'dock' && s.kind !== 'panel') || overlapX(s, spot) <= 0 ||
                s.y + s.h < bottom - h || s.y >= bottom)
                continue;
            if (s.h < m.height * 0.3)
                spot.y = Math.min(spot.y, s.y + 1);
            else if (s.x > m.x + m.width / 2)
                spot.x = Math.min(spot.x, s.x - w - SNOWMAN_MARGIN);
        }
        return spot;
    }

    _stepSnowman(dt) {
        const man = this._snowman;
        if (!man?.goal)
            return;
        if (snowmanAge < BUILD_SECONDS) {
            snowmanAge = Math.min(BUILD_SECONDS, snowmanAge + dt);
            // The balls grow slowly; arms, face, scarf and hat arrive with a small movement.
            const often = snowmanAge > BUILD_SECONDS * 0.8 ? 0.15 : 1;
            if (snowmanAge - man.drawn >= often || snowmanAge === BUILD_SECONDS) {
                man.drawn = snowmanAge;
                man.actor.queue_repaint();
            }
        }
        const {x, y} = man.goal;
        if (man.x === x && man.y === y)
            return;
        const near = man.x === null || Math.abs(x - man.x) + Math.abs(y - man.y) < 0.5;
        const part = near ? 1 : Math.min(1, dt * 8);
        man.x = near ? x : man.x + (x - man.x) * part;
        man.y = near ? y : man.y + (y - man.y) * part;
        man.actor.set_position(Math.round(man.x), Math.round(man.y) - man.h);
    }

    // ---- surfaces -------------------------------------------------------

    /** Read all positions on the next step and refresh everything that depends on them. */
    _look() {
        this._signature = null;
        this._nextLook = 0;
        this._follow();
    }

    _follow() {
        this._followUntil = GLib.get_monotonic_time() + FOLLOW_US;
    }

    /**
     * Everything snow can lie on, bottom to top. `lineY` is the edge the snow sits on; a drape
     * hangs down from it, a drift lies on top of it. `solid` surfaces hide what is behind them.
     */
    _gatherSurfaces() {
        const cfg = this._cfg;
        const out = [];
        const add = (key, kind, r, inset, cap, extra = {}) => {
            if (out.length < MAX_SURFACES) {
                out.push({key, kind, ...r, px: r.x + inset, pw: r.w - 2 * inset, lineY: r.y,
                    cap, chance: 0.35, drape: false, solid: true, ...extra});
            }
        };

        const panel = actorRect(Main.layoutManager.panelBox);
        const mons = Main.layoutManager.monitors;

        // Ground: the bottom edge of every monitor that has no monitor directly below it.
        for (const m of mons) {
            const below = mons.some(o => o !== m && o.y === m.y + m.height &&
                o.x < m.x + m.width && o.x + o.width > m.x);
            const r = cleanRect(m.x, m.y + m.height, m.width, 0);
            if (r && !below)
                add(`ground${m.index}`, 'ground', r, 0, cfg.groundPile, {chance: 1, solid: false});
        }

        const windows = [];
        for (const actor of global.get_window_actors()) {
            const win = actor.meta_window;
            if (!win || !actor.visible || win.minimized)
                continue;
            const type = win.get_window_type();
            const kind = PILE_WINDOW_TYPES.has(type) ? 'window'
                : type === Meta.WindowType.DOCK ? 'dock' : null;
            const f = kind && win.get_frame_rect();
            const r = f && cleanRect(f.x, f.y, f.width, f.height);
            if (r && r.w >= 40 && r.h >= 20)
                windows.push({win, kind, r});
        }
        for (const {win, kind, r} of windows) {
            const key = `w${win.get_stable_sequence()}`;
            if (kind === 'dock') {
                add(key, kind, r, DOCK_INSET, cfg.pileDocks ? cfg.maxPile : 0);
                continue;
            }
            const cap = cfg.pileWindows ? cfg.maxPile : 0;
            const room = this._roomAbove(r, windows, panel, mons);
            if (room >= MIN_ROOM)
                add(key, kind, r, WINDOW_INSET, Math.min(cap, room));
            else
                add(key, kind, r, WINDOW_INSET, Math.min(cap, DRAPE_CAP), {drape: true, chance: 0.1});
        }

        this._gatherDocks(add);

        if (panel && panel.h >= 8 && panel.y + panel.h > 1) {
            const drape = !mons.some(m => panel.y - m.y >= m.height / 2);   // bar at the top
            const cap = cfg.pileBar ? cfg.maxPile : 0;
            add('panel', 'panel', panel, 0,
                drape ? Math.min(cap, DRAPE_CAP, Math.round(panel.h / 4)) : cap,
                {drape, chance: drape ? 0.1 : 0.35});
        }
        return out;
    }

    /** Free pixels above a window: up to the screen edge, the top bar or a neighbouring window. */
    _roomAbove(r, windows, panel, mons) {
        const mid = r.x + r.w / 2;
        let room = r.y;
        for (const m of mons) {
            if (mid >= m.x && mid < m.x + m.width && r.y >= m.y && r.y < m.y + m.height)
                room = r.y - m.y;
        }
        const consider = o => {
            const gap = r.y - (o.y + o.h);
            if (gap >= -4 && overlapX(r, o) > 40)
                room = Math.min(room, Math.max(0, gap));
        };
        if (panel)
            consider(panel);
        for (const o of windows) {
            if (o.r !== r)
                consider(o.r);
        }
        return room;
    }

    /** Shell-drawn docks (Dash to Dock, Ubuntu Dock, ...), matched by actor name. */
    _gatherDocks(add) {
        const cfg = this._cfg;
        const [, H] = global.stage.get_size();
        let idx = 0;
        for (const t of Main.layoutManager._trackedActors ?? []) {
            const a = t?.actor;
            if (!a || a === Main.layoutManager.panelBox || !a.visible || !a.mapped ||
                !DOCK_NAME_RE.test(a.name ?? ''))
                continue;
            const {background, icons} = this._dockParts(a);
            const r = actorRect(background);
            if (!r || r.w < 40 || r.h < 20 || r.y >= H - 4)
                continue;
            const key = `dock${idx++}`;
            add(key, 'dock', r, DOCK_INSET, cfg.pileDocks ? cfg.maxPile : 0);
            for (let i = 0; i < icons.length; i++) {
                const ir = actorRect(icons[i]);
                if (ir && ir.w >= 16 && ir.y + ICON_SINK < H) {
                    add(`${key}-icon${i}`, 'icon', ir, Math.round(ir.w * 0.16),
                        cfg.pileIcons ? Math.min(cfg.maxPile, ICON_CAP) : 0,
                        {lineY: ir.y + ICON_SINK, solid: false});
                }
            }
        }
    }

    /**
     * The visible background of a dock ('dash-background' in GNOME's dash, Dash to Dock and
     * Ubuntu Dock) and its app icons. Cached for a few seconds.
     * Without a background actor the container is used, unless it spans the whole screen.
     */
    _dockParts(container) {
        const now = GLib.get_monotonic_time();
        const hit = this._dockCache.get(container);
        if (hit && now - hit.at < DOCK_SEARCH_US)
            return hit;

        const found = {background: null, icons: [], at: now};
        let level = [container];
        for (let depth = 0; depth < 14 && level.length > 0; depth++) {
            const next = [];
            for (const node of level) {
                if (!node.mapped)
                    continue;
                if (node.has_style_class_name?.('dash-background')) {
                    found.background ??= node;
                } else if (node.has_style_class_name?.('overview-icon')) {
                    if (node.icon && found.icons.length < 64)
                        found.icons.push(node.icon);
                } else if (next.length < 500) {
                    next.push(...node.get_children());
                }
            }
            level = next;
        }
        if (!found.background) {
            const [W, H] = global.stage.get_size();
            const r = actorRect(container);
            if (r && r.w < W * 0.9 && r.h < H * 0.9)
                found.background = container;
        }
        // Icons can be destroyed at any time (app closed, icon size changed): forget them then.
        this._forgetDock(container);
        for (const actor of new Set([container, found.background, ...found.icons]))
            actor?.connectObject('destroy', () => this._forgetDock(container), this);
        this._dockCache.set(container, found);
        return found;
    }

    _forgetDock(container) {
        const parts = this._dockCache?.get(container);
        if (!parts)
            return;
        this._dockCache.delete(container);
        for (const actor of new Set([container, parts.background, ...parts.icons]))
            actor?.disconnectObject(this);
    }

    _covered(surfaces, above, px, py) {
        for (let j = above + 1; j < surfaces.length; j++) {
            const s = surfaces[j];
            if (s.solid && px >= s.x && px < s.x + s.w && py >= s.y && py < s.y + s.h)
                return true;
        }
        return false;
    }

    /** The ground is only hidden behind docks; everything else is in front of it. */
    _groundCovered(surfaces, px, py) {
        return surfaces.some(s => s.kind === 'dock' &&
            px >= s.x && px < s.x + s.w && py >= s.y && py < s.y + s.h);
    }

    // ---- piles ----------------------------------------------------------

    _hashSurfaces(surfaces) {
        let h = surfaces.length;
        for (const s of surfaces) {
            for (let i = 0; i < s.key.length; i++)
                h = (Math.imul(h, 31) + s.key.charCodeAt(i)) | 0;
            h = (Math.imul(h, 31) + s.x * 7 + s.y * 13 + s.w * 17 + s.h * 19 +
                s.cap * 23 + (s.drape ? 1 : 0)) | 0;
        }
        return h;
    }

    /** Take over newly read surfaces. Nothing to do while they are where they were. */
    _syncPiles(surfaces, now) {
        const sig = this._hashSurfaces(surfaces);
        if (sig === this._signature && now < this._nextPurge)
            return;
        if (sig !== this._signature)
            this._follow();
        this._signature = sig;
        this._nextPurge = now + PURGE_US;
        this._surfaces = surfaces;
        if (this._snowman)
            this._snowman.goal = this._snowmanSpot(surfaces);

        const seen = new Set();
        for (let idx = 0; idx < surfaces.length; idx++) {
            const s = surfaces[idx];
            if (s.cap <= 0 || s.pw < STEP * 4)
                continue;
            seen.add(s.key);

            let rec = this._piles.get(s.key);
            if (!rec) {
                if (this._piles.size >= MAX_PILES)
                    continue;
                rec = this._makePile(s);
            }
            const wasHidden = rec.hiddenAt > 0;
            rec.hiddenAt = 0;
            rec.surf = s;
            rec.pile.drape = s.drape;
            rec.pile.resize(s.pw);

            const ah = s.cap + 3;
            const ay = s.drape ? s.lineY : s.lineY + 1 - ah;
            rec.area.set_position(s.px, ay);
            if (rec.aw !== s.pw || rec.ah !== ah || rec.drape !== s.drape) {
                rec.aw = s.pw;
                rec.ah = ah;
                rec.drape = s.drape;
                rec.area.set_size(s.pw, ah);
                rec.dirty = true;
            }
            if (wasHidden)
                rec.area.show();
            this._updateMask(rec, surfaces, idx);
        }

        for (const [key, rec] of this._piles) {
            if (seen.has(key))
                continue;
            if (!rec.hiddenAt) {
                rec.hiddenAt = now;
                rec.area.hide();
            } else if (now - rec.hiddenAt > KEEP_HIDDEN_US || this._piles.size > MAX_PILES / 2) {
                rec.area.destroy();
                this._piles.delete(key);
            }
        }
    }

    _makePile(s) {
        const rec = {
            pile: new Pile(s.pw, s.drape, s.kind === 'icon'),
            area: new St.DrawingArea({reactive: false}),
            surf: s, mask: null, dirty: true, drift: 0, hiddenAt: 0,
            lastPaint: 0, grownAt: GLib.get_monotonic_time() - Math.random() * GROW_US,
        };
        rec.area.connect('repaint', () => {
            // Errors in a paint handler are only logged, so hand them to the next frame.
            try {
                this._paint(rec);
            } catch (e) {
                this._failure ??= e;
            }
        });
        this._container.add_child(rec.area);
        this._piles.set(s.key, rec);
        return rec;
    }

    _updateMask(rec, surfaces, idx) {
        const s = rec.surf;
        const mask = new Uint8Array(rec.pile.columns);
        const y = s.drape ? s.lineY + 1 : s.lineY - 1;
        for (let c = 0; c < mask.length; c++) {
            const x = s.px + (c + 0.5) * STEP;
            mask[c] = (s.kind === 'ground' ? this._groundCovered(surfaces, x, y)
                : this._covered(surfaces, idx, x, y)) ? 1 : 0;
        }
        if (!rec.mask || rec.mask.length !== mask.length || mask.some((v, i) => v !== rec.mask[i]))
            rec.dirty = true;
        rec.mask = mask;
    }

    _paint(rec) {
        const {pile, area, mask, surf} = rec;
        const [, H] = area.get_surface_size();
        const cr = area.get_context();
        try {
            const cap = surf.cap;
            if (surf.drape) {
                // Same drawing upside down: the snow hangs from the edge.
                cr.translate(0, H);
                cr.scale(1, -1);
            }
            const hs = pile.outline(mask, cap);

            // Snow is brightest where the light hits it; the blue shade keeps it visible on
            // white windows.
            const fill = new Cairo.LinearGradient(0, H, 0, H - cap);
            const [base, crest] = surf.drape ? [1, 0] : [0, 1];
            fill.addColorStopRGBA(base, 0.74, 0.84, 0.96, 0.97);
            fill.addColorStopRGBA(0.5, 0.93, 0.97, 1, 0.98);
            fill.addColorStopRGBA(crest, 1, 1, 1, 1);

            for (const [from, to] of segments(hs, 0.4)) {
                const trace = () => {
                    cr.moveTo(from * STEP, H);
                    let px = from * STEP;
                    let py = H;
                    for (let k = from; k <= to; k++) {
                        const x = k < to ? (k + 0.5) * STEP : to * STEP;
                        const y = k < to ? H - hs[k] : H;
                        const mid = (px + x) / 2;
                        cr.curveTo(mid, py, mid, y, x, y);
                        px = x;
                        py = y;
                    }
                };
                trace();
                cr.closePath();
                cr.setSource(fill);
                cr.fill();
                trace();
                cr.setSourceRGBA(0.45, 0.6, 0.8, 0.45);
                cr.setLineWidth(0.8);
                cr.stroke();
            }
        } finally {
            cr.$dispose();
        }
    }

    /** `growing`: whether snow falls that they can grow from. */
    _updatePiles(now, growing = true) {
        // Oldest first, a few per step.
        let grows = growing ? Math.ceil(this._piles.size / 16) : 0;
        let repaints = REPAINTS_PER_STEP;
        for (const [key, rec] of this._piles) {
            if (rec.hiddenAt)
                continue;
            let worked = false;
            if (grows > 0 && now - rec.grownAt >= GROW_US) {
                grows--;
                worked = true;
                rec.drift += rec.pile.grow((now - rec.grownAt) / 1e6, rec.surf.cap);
                rec.grownAt = now;
                rec.dirty ||= rec.drift > REPAINT_DELTA;
            }
            if (repaints > 0 && rec.dirty && now - rec.lastPaint > REPAINT_MIN_US) {
                repaints--;
                worked = true;
                rec.dirty = false;
                rec.drift = 0;
                rec.lastPaint = now;
                rec.area.queue_repaint();
            }
            if (worked)
                this._turns.push(key);
            if ((growing && grows <= 0) && repaints <= 0)
                break;
        }
        // To the back of the queue: a Map keeps insertion order.
        for (const key of this._turns) {
            const rec = this._piles.get(key);
            this._piles.delete(key);
            this._piles.set(key, rec);
        }
        this._turns.length = 0;

        if (growing && now >= this._nextSlip) {
            this._nextSlip = now + (4 + Math.random() * 6) * 1e6;
            this._slip();
        }
    }

    /** Now and then a chunk of a full pile breaks off and falls as a little flurry. */
    _slip() {
        const full = [...this._piles.values()].filter(r => !r.hiddenAt &&
            r.surf.kind !== 'ground' && r.surf.kind !== 'icon' && r.pile.fullness(r.surf.cap) > 0.6);
        if (full.length === 0)
            return;
        const rec = full[Math.floor(Math.random() * full.length)];
        const {surf, pile, mask} = rec;
        const c = Math.floor(Math.random() * pile.columns);
        if (mask?.[c])
            return;
        const radius = 5 + Math.random() * 9;
        if (pile.slip(c, radius) < 0.5)
            return;
        rec.dirty = true;
        let left = 9;
        for (const f of this._flakes) {
            if (left > 0 && f.y < 0) {      // still waiting above the screen: nobody sees it move
                left--;
                f.x = surf.px + c * STEP + (Math.random() * 2 - 1) * radius * STEP;
                f.y = surf.lineY + 2 + Math.random() * 14;
            }
        }
    }

    // ---- simulation -----------------------------------------------------

    _stepFlakes(dt, surfaces) {
        const [W, H] = global.stage.get_size();
        const wind = this._cfg.wind * 70;
        const speed = this._cfg.speed;

        for (const f of this._flakes) {
            f.t += dt;
            const nx0 = f.x + (Math.sin(f.t * f.freq + f.phase) * f.sway + wind * (0.4 + f.size / 5)) * dt;
            const nx = nx0 < 0 ? nx0 + W : (nx0 >= W ? nx0 - W : nx0);
            const ny = f.y + f.vy * speed * dt;

            const hit = this._landing(f, nx, ny, surfaces);
            if (hit) {
                const rec = this._piles.get(hit.key);
                if (rec) {
                    rec.pile.land(nx - hit.px, f.size, hit.cap);
                    rec.dirty = true;
                }
                this._respawn(f);
            } else if (ny > H) {
                this._respawn(f);
            } else {
                f.x = nx;
                f.y = ny;
            }
            f.actor.set_translation(f.x, f.y, 0);
        }
    }

    /**
     * The surface a flake settles on in this step, if any. Only some of the flakes that cross
     * an edge settle; the rest keep falling in front, so it snows on the whole screen.
     */
    _landing(f, nx, ny, surfaces) {
        let hit = null;
        for (let i = 0; i < surfaces.length; i++) {
            const s = surfaces[i];
            if (s.cap <= 0 || nx < s.px || nx >= s.px + s.pw)
                continue;
            if (f.y + f.size > s.lineY || ny + f.size < s.lineY)
                continue;
            if (Math.random() >= s.chance || (hit && hit.lineY <= s.lineY))
                continue;
            if (s.kind !== 'ground' &&
                this._covered(surfaces, i, nx, s.drape ? s.lineY + 1 : s.lineY - 1))
                continue;
            hit = s;
        }
        return hit;
    }

    _recordTiming(start) {
        const t = this._timing ??= {since: start, prev: start, n: 0, maxGap: 0, maxWork: 0, sumWork: 0};
        const work = (GLib.get_monotonic_time() - start) / 1000;
        t.maxGap = Math.max(t.maxGap, (start - t.prev) / 1000);
        t.prev = start;
        t.n++;
        t.sumWork += work;
        t.maxWork = Math.max(t.maxWork, work);
        if (start - t.since >= 5e6) {
            console.log(`[christmas-snow] frames=${t.n} fps=${(t.n / ((start - t.since) / 1e6)).toFixed(1)} ` +
                `work avg=${(t.sumWork / t.n).toFixed(2)}ms max=${t.maxWork.toFixed(2)}ms ` +
                `maxGap=${t.maxGap.toFixed(0)}ms piles=${this._piles.size} pace=${this._pace.fps.toFixed(0)}/s ` +
                `frame=${(this._pace.lastCost ?? 0).toFixed(1)}ms late=${((this._pace.lastLate ?? 0) * 100).toFixed(0)}%`);
            this._timing = null;
        }
    }

    /** Move everything by `dt` seconds. */
    _tick(now, dt) {
        if (!this._shouldShow()) {
            this._pause();
            return;
        }
        if (now >= this._nextLook || now < this._followUntil) {
            this._nextLook = now + LOOK_US;
            this._syncPiles(this._gatherSurfaces(), now);
        }
        this._stepFlakes(dt, this._surfaces);
        this._stepCanes(dt);
        this._stepSnowman(dt);
        this._updatePiles(now);
        if (this._cfg.debug)
            this._recordTiming(now);
        if (this._flurry) {
            const air = this._flurry.air(now / 1e6);
            this._air.opacity = Math.round(255 * air);
            if (air === 0)
                this._endFlurry(now);
        }
    }
}
