// SPDX-License-Identifier: GPL-3.0-or-later
import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk';

import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class NewYearFireworksPrefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();
        const page = new Adw.PreferencesPage({title: 'Fireworks', icon_name: 'starred-symbolic'});
        window.add(page);

        const bind = (key, row, prop) =>
            settings.bind(key, row, prop, Gio.SettingsBindFlags.DEFAULT);
        const spin = (title, subtitle, key, lower, upper, step, digits) => {
            const row = new Adw.SpinRow({
                title, subtitle, digits,
                adjustment: new Gtk.Adjustment({lower, upper, step_increment: step, page_increment: step * 5}),
            });
            bind(key, row, 'value');
            return row;
        };
        const toggle = (title, subtitle, key) => {
            const row = new Adw.SwitchRow({title, subtitle});
            bind(key, row, 'active');
            return row;
        };
        const button = (row, label, onClick) => {
            const b = new Gtk.Button({label, valign: Gtk.Align.CENTER});
            b.connect('clicked', onClick);
            row.add_suffix(b);
            return row;
        };

        // Shown only after a session ended badly (see guard.js).
        const safety = new Adw.PreferencesGroup();
        safety.add(button(new Adw.ActionRow({
            title: 'Fireworks are paused for safety',
            subtitle: 'Last time, the desktop stopped before they had proven stable.',
        }), 'Turn Back On', () => settings.set_boolean('safe-mode', false)));
        settings.bind('safe-mode', safety, 'visible', Gio.SettingsBindFlags.GET);
        page.add(safety);

        const sky = new Adw.PreferencesGroup({title: 'Sky'});
        sky.add(spin('Shells per minute', '0 leaves only the box and New Year’s night', 'per-minute', 0, 60, 1, 0));
        sky.add(spin('Size', 'Size multiplier', 'burst-size', 0.3, 2.5, 0.1, 1));
        sky.add(spin('Strength', 'Lower lets more of your windows show through', 'strength', 0.2, 1, 0.05, 2));
        sky.add(toggle('In front of the windows', 'Off: only over the wallpaper', 'in-front'));
        sky.add(toggle('Sparks bounce', 'On the tops of windows and docks', 'bounce'));
        page.add(sky);

        const box = new Adw.PreferencesGroup({title: 'The box in the corner'});
        box.add(spin('Height', 'Its fuse burns for three minutes, then it fires; 0 takes it away', 'box-height', 0, 200, 2, 0));
        box.add(button(new Adw.ActionRow({title: 'Fire it now'}), 'Fire', () => settings.set_int('volley', (settings.get_int('volley') + 1) % 1000)));
        page.add(box);

        const behaviour = new Adw.PreferencesGroup({title: 'Behaviour'});
        behaviour.add(toggle('Countdown on New Year’s Eve', 'The last ten seconds, then the year and ninety seconds of everything', 'countdown'));
        behaviour.add(toggle('Hide in Activities overview', null, 'hide-in-overview'));
        behaviour.add(toggle('Hide when a window is fullscreen', null, 'hide-in-fullscreen'));
        behaviour.add(spin('Frame rate', 'Most steps per second; slows down by itself on slow machines', 'frame-rate', 10, 240, 5, 0));
        page.add(behaviour);
    }
}
