// SPDX-License-Identifier: GPL-3.0-or-later
// Test helper for run.sh. Never shipped.
//
//   PROBE_UUID       the extension under test
//   PROBE_WINDOWS    "TITLE,W,H ..." windows to open; the title "max" is maximised
//   PROBE_SHOTS      "16 26" seconds at which to save PROBE_DIR/shot-N.png
//   PROBE_VOLLEY=N   fire the box after N seconds
//   PROBE_MIDNIGHT=N make the clock say 23:59:48 on New Year's Eve after N seconds
//   PROBE_BREAK=1    make every step throw from 12 s on
//   PROBE_HANG=1     block the shell for good after 10 s
//   PROBE_RESUME=1   turn it back on after 4 s, like the button in the notification
//   PROBE_TOGGLE=1   switch the extension off and on every 2 s from 9 s on
//   PROBE_STATS=1    print CPU use every 5 s
//   PROBE_LOGIN=what "users" or "password": make the login screen show them, without GDM
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

const env = GLib.getenv;

export default class Probe extends Extension {
    enable() {
        if (this._on)
            return;
        this._on = true;
        const uuid = env('PROBE_UUID') ?? '';
        const t0 = GLib.get_monotonic_time();
        const windows = (env('PROBE_WINDOWS') ?? '').split(' ').filter(Boolean);
        const shots = (env('PROBE_SHOTS') ?? '').split(' ').filter(Boolean).map(Number);
        const at = name => (env(name) ? Number(env(name)) * 4 : -1);
        let n = 0;
        // The heartbeat: run.sh treats a session whose beats stop early as a hung shell.
        GLib.timeout_add(GLib.PRIORITY_HIGH, 250, () => {
            const o = Main.extensionManager.lookup(uuid)?.stateObj, s = o?._settings;
            print(`[probe] beat t=${((GLib.get_monotonic_time() - t0) / 1e6).toFixed(2)} on=${o?._container ? 1 : 0} ` +
                `burning=${o?._show?.burning ?? 0} playing=${o?._timeline?.is_playing() ? 1 : 0} ` +
                `safe=${s?.get_boolean('safe-mode')} pending=${s?.get_boolean('start-pending')}`);
            n++;
            if (n === 12) {
                for (const spec of windows)
                    Gio.Subprocess.new(['env', 'WAYLAND_DISPLAY=wayland-0', 'gjs', '-m', `${this.path}/window.js`, ...spec.split(',')], Gio.SubprocessFlags.NONE);
            }
            if (n === 22)
                this._place();
            if (n === at('PROBE_VOLLEY'))
                s.set_int('volley', 1);
            if (n === at('PROBE_MIDNIGHT')) {
                const Real = Date, shift = new Real(2026, 11, 31, 23, 59, 48).getTime() - Real.now();
                globalThis.Date = class extends Real {
                    constructor(...a) {
                        super(...(a.length ? a : [Real.now() + shift]));
                    }
                };
            }
            if (n === 48 && env('PROBE_BREAK')) {
                o._show.step = () => {
                    throw new Error('injected failure');
                };
            }
            if (n === 40 && env('PROBE_HANG')) {
                print('[probe] hanging the shell now');
                for (;;);
            }
            if (n === 16 && env('PROBE_RESUME'))
                s.set_boolean('safe-mode', false);
            if (n % 8 === 0 && n > 36 && env('PROBE_TOGGLE'))
                Main.extensionManager[Main.extensionManager.lookup(uuid).enabled ? 'disableExtension' : 'enableExtension'](uuid);
            if (n === 12 && env('PROBE_LOGIN'))
                this._login(env('PROBE_LOGIN') === 'users');
            if (shots.includes(n / 4))
                this._shoot(n / 4);
            return GLib.SOURCE_CONTINUE;
        });
        if (env('PROBE_STATS'))
            this._stats();
    }

    disable() {}

    /** CPU is that of the whole process: with software rendering, painting is done by threads. */
    _stats() {
        const cpu = () => {
            const [, raw] = GLib.file_get_contents('/proc/self/stat');
            const f = new TextDecoder().decode(raw).split(') ')[1].split(' ');
            return (Number(f[11]) + Number(f[12])) * 10;    // ms, at 100 ticks per second
        };
        let frames = 0, c0 = cpu(), t0 = GLib.get_monotonic_time();
        global.stage.connect('after-update', () => frames++);
        GLib.timeout_add(GLib.PRIORITY_DEFAULT, 5000, () => {
            const secs = (GLib.get_monotonic_time() - t0) / 1e6, used = cpu() - c0;
            print(`[probe] stats frames=${(frames / secs).toFixed(1)}/s cpu=${(used / secs / 10).toFixed(0)}% per frame=${(used / Math.max(1, frames)).toFixed(1)}ms`);
            [frames, c0, t0] = [0, cpu(), GLib.get_monotonic_time()];
            return GLib.SOURCE_CONTINUE;
        });
    }

    _login(users) {
        const d = Main.screenShield._dialog;
        const user = name => ({get_user_name: () => name.toLowerCase(), get_real_name: () => name, get_icon_file: () => null, is_loaded: true, locked: false,
            is_logged_in: () => false, get_num_sessions: () => 0, connectObject() {}, disconnectObject() {}, connect: () => 0, disconnect() {}, is_system_account: () => false});
        d._userSelectionBox.visible = users;
        d._userSelectionBox.opacity = 255;
        if (users) {
            for (const n of ['Ada', 'Grace', 'Linus'])
                d._userList.addUser(user(n));
            d._userList.show();
            d._userList.opacity = 255;
            d._notListedButton.show();
            Object.values(d._userList._items)[0]?.add_style_pseudo_class('focus');
        } else {
            d._authPrompt.setUser(user('Ada'));
            d._authPrompt.show();
            d._authPrompt.opacity = 255;
            d._authPrompt.setQuestion('Password');
            d._authPrompt.setMessage?.('Sorry, that didn\u2019t work. Please try again.', 2);
        }
        Main.panel.statusArea.quickSettings?.menu.open(false);
    }

    _place() {
        const spots = [[120, 460], [900, 520], [1300, 300]];
        global.get_window_actors().forEach((a, i) => {
            const w = a.meta_window;
            if (w.title === 'max')
                w.maximize();
            else
                w.move_frame(true, ...spots[i % spots.length]);
        });
    }

    _shoot(sec) {
        const stream = Gio.File.new_for_path(`${env('PROBE_DIR')}/shot-${sec}.png`).replace(null, false, Gio.FileCreateFlags.NONE, null);
        new Shell.Screenshot().screenshot(false, stream, (o, res) => {
            try {
                o.screenshot_finish(res);
                stream.close(null);
                print(`[probe] shot ${sec}`);
            } catch (e) {
                print(`[probe] shot failed ${e.message}`);
            }
        });
    }
}
