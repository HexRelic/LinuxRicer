// SPDX-License-Identifier: GPL-3.0-or-later
// Snow or fireworks over the desktop, where GNOME Shell extensions don't exist: Xfce, KDE
// Plasma, Cinnamon, MATE, Hyprland, Sway and others.
//
//   gjs -m main.js            show what sky.json asks for; with "none", or without the file, end
//
// It is an ordinary program in a transparent window: it can crash without taking the desktop
// with it, and clicks go through it. Running it again makes the one that runs read sky.json
// again. It opens no network connection; on Sway and Hyprland it asks the compositor, over its
// local socket, where the windows are.

import Cairo from 'cairo';
import gi from 'gi';
import Gdk from 'gi://Gdk?version=3.0';
import GLib from 'gi://GLib';
import Gtk from 'gi://Gtk?version=3.0';
import System from 'system';

import {Pace} from '../new-year-fireworks@localhost/pace.js';
import {FireworksScene, SnowScene} from './scenes.js';
import {SELF, windowsOf} from './windows.js';

const APP_ID = 'io.github.hexrelic.LinuxRicer.Sky';
const GPU = hasGpu();
const FPS = GPU ? 30 : 20;
const LOOK_MS = 500;            // how often to ask where the windows are
const TOO_SLOW_MS = 60;         // a frame that takes this long to paint...
const MAX_SLOW = 60;            // ...this many times in a row ends it: the desktop comes first
const SCENES = {snow: SnowScene, fireworks: FireworksScene};

// No promises in here, and no await: they do not run while the main loop runs inside of a module.
let LayerShell = null;
if (GLib.getenv('GDK_BACKEND') !== 'x11' && GLib.getenv('WAYLAND_DISPLAY')) {
    try {
        LayerShell = gi.require('GtkLayerShell', '0.1');
    } catch {
        // said in sky(): without it a Wayland compositor would show an ordinary window
    }
}

/** Whether something else than the CPU can paint: then the kernel has a render node. */
function hasGpu() {
    try {
        const dir = GLib.Dir.open('/dev/dri', 0);
        for (let name = dir.read_name(); name; name = dir.read_name()) {
            if (name.startsWith('renderD'))
                return true;
        }
    } catch {
        // no such folder: no GPU
    }
    return false;
}

function wish() {
    const path = GLib.build_filenamev([GLib.get_user_config_dir(), 'linuxricer', 'sky.json']);
    try {
        const o = JSON.parse(new TextDecoder().decode(GLib.file_get_contents(path)[1]));
        return {effect: Object.hasOwn(SCENES, o.effect) ? o.effect : 'none', colors: o.colors, amount: o.amount};
    } catch {
        return {effect: 'none'};
    }
}

/** One transparent window, over one monitor (Wayland) or over all of them (X11), and its scene. */
class Pane {
    constructor(sky, monitor, scene) {
        this.sky = sky;
        this.scene = scene;
        this.monitor = monitor;
        this.slow = 0;
        this.last = 0;
        const win = this.window = new Gtk.Window({type: Gtk.WindowType.TOPLEVEL, app_paintable: true, decorated: false, accept_focus: false,
            focus_on_map: false, skip_taskbar_hint: true, skip_pager_hint: true, title: SELF, application: sky.app});
        const visual = win.get_screen().get_rgba_visual();
        if (!visual)
            throw new Error('this screen has no transparency');
        win.set_visual(visual);
        if (LayerShell) {
            LayerShell.init_for_window(win);
            LayerShell.set_namespace(win, 'linuxricer-sky');
            // above windows and below what is fullscreen; it takes no room and no keys
            LayerShell.set_layer(win, LayerShell.Layer.TOP);
            LayerShell.set_monitor(win, monitor);
            LayerShell.set_exclusive_zone(win, -1);
            LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.NONE);
            for (const e of ['LEFT', 'RIGHT', 'TOP', 'BOTTOM'])
                LayerShell.set_anchor(win, LayerShell.Edge[e], true);
        } else {
            win.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION);
            win.set_keep_above(true);
            win.stick();
        }
        const area = this.area = new Gtk.DrawingArea();
        win.add(area);
        area.connect('draw', (_w, cr) => {
            const t = GLib.get_monotonic_time();
            cr.setOperator(Cairo.Operator.CLEAR);
            cr.paint();
            cr.setOperator(Cairo.Operator.OVER);
            this.scene.draw(cr);
            cr.$dispose();
            this.painted((GLib.get_monotonic_time() - t) / 1000);
            return true;
        });
        // Nobody can click on it: set before it is shown, and again whenever it gets a new size.
        const through = () => win.get_window()?.input_shape_combine_region(new Cairo.Region(), 0, 0);
        win.connect('realize', through);
        win.connect('size-allocate', (_w, box) => {
            through();
            if (box.width !== this.w || box.height !== this.h) {
                [this.w, this.h] = [box.width, box.height];
                this.scene.resize(this.w, this.h);
            }
        });
        const g = this.place();
        win.set_default_size(g.width, g.height);
        win.move(g.x, g.y);
        win.set_resizable(true);
        area.show();
        win.show();
    }

    place() {
        if (this.monitor)
            return this.monitor.get_geometry();
        const s = this.window.get_screen();
        return {x: 0, y: 0, width: s.get_width(), height: s.get_height()};
    }

    painted(ms) {
        this.slow = ms > TOO_SLOW_MS ? this.slow + 1 : 0;
        if (this.slow >= MAX_SLOW)
            this.sky.end('painting is too slow on this computer');
    }

    start() {
        if (this.tickId || !this.window.get_mapped())
            return;
        this.last = 0;
        this.pace = new Pace(60, FPS);
        this.tickId = this.area.add_tick_callback((_w, clock) => {
            const t = clock.get_frame_time(), ms = this.last ? (t - this.last) / 1000 : 0;
            this.last = t;
            const step = this.pace.frame(ms);
            if (step)
                this.step(Math.min(0.1, step / 1000));
            return GLib.SOURCE_CONTINUE;
        });
    }

    stop() {
        if (this.tickId)
            this.area.remove_tick_callback(this.tickId);
        this.tickId = 0;
    }

    step(dt) {
        if (!this.w)
            return;
        this.scene.step(dt);
        const region = new Cairo.Region();
        for (const r of this.scene.tiles.take())
            region.unionRectangle({x: r.x, y: r.y, width: r.w, height: r.h});
        this.area.queue_draw_region(region);
    }

    close() {
        this.stop();
        this.window.destroy();
    }
}

class Sky {
    constructor(app) {
        this.app = app;
        this.panes = [];
        this.key = '';
        this.timer = 0;
        this.second = GLib.get_monotonic_time();
    }

    /** Do what sky.json says now. */
    read() {
        const w = wish(), key = JSON.stringify(w);
        if (w.effect === 'none') {
            this.end();
            return;
        }
        if (key === this.key)
            return;
        this.key = key;
        this.close();
        const display = Gdk.Display.get_default(), screen = Gdk.Screen.get_default();
        const wayland = display.constructor.name.includes('Wayland');
        if (wayland && !LayerShell?.is_supported()) {
            this.end(LayerShell ? 'this compositor has no layers for it' : 'gtk-layer-shell is not installed');
            return;
        }
        if (!this.watching) {
            this.watching = true;
            const again = () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
                this.key = '';
                this.read();
                return GLib.SOURCE_REMOVE;
            });
            screen.connect('monitors-changed', again);
            screen.connect('size-changed', again);
            screen.connect('composited-changed', () => this.look());
        }
        const monitors = LayerShell ? Array.from({length: display.get_n_monitors()}, (_v, i) => display.get_monitor(i)) : [null];
        for (const m of monitors) {
            const scene = new SCENES[w.effect]();
            scene.saving = !GPU;    // every frame would keep the CPU busy, here and in the compositor
            scene.configure(w);
            this.panes.push(new Pane(this, m, scene));
        }
        this.look();
        this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, LOOK_MS, () => {
            this.look();
            return GLib.SOURCE_CONTINUE;
        });
    }

    /** Twice a second: where the windows are, whether anybody can see us, and the clock. */
    look() {
        const now = GLib.get_monotonic_time();
        const tick = now - this.second >= 1e6 ? (now - this.second) / 1e6 : 0;
        if (tick)
            this.second = now;
        // Without a compositor the window would not be transparent but cover everything.
        const seen = LayerShell !== null || Gdk.Screen.get_default().is_composited();
        windowsOf(this.panes.map(p => p.place()), lists => {
            this.panes.forEach((p, i) => {
                const {rects = [], fullscreen = false} = lists[i] ?? {};
                const show = seen && !fullscreen;
                if (show !== p.window.get_visible())
                    p.window.set_visible(show);
                if (!show) {
                    p.stop();
                    return;
                }
                const key = JSON.stringify(rects);
                if (key !== p.key && p.w) {
                    p.key = key;
                    p.scene.setWindows(rects);
                    if (!p.tickId)
                        p.area.queue_draw();    // it rests, but what lies on a window goes with it
                }
                if (tick && p.w)
                    p.scene.tick?.(tick, new Date());
                if (p.scene.rest() > LOOK_MS / 1000)
                    p.stop();
                else
                    p.start();
            });
        });
    }

    close() {
        if (this.timer)
            GLib.source_remove(this.timer);
        this.timer = 0;
        for (const p of this.panes)
            p.close();
        this.panes = [];
    }

    end(why = '') {
        if (why)
            printerr(`LinuxRicer sky: ${why}`);
        this.close();
        this.app.release();
        this.app.quit();
    }
}

const app = new Gtk.Application({application_id: APP_ID});
let sky = null;
app.connect('activate', () => {
    if (!sky) {
        if (wish().effect === 'none')
            return;     // nothing to show, and nobody else runs: end
        app.hold();
        sky = new Sky(app);
    }
    try {
        sky.read();
    } catch (e) {
        sky.end(e.message);
    }
});
System.exit(app.run([]));
