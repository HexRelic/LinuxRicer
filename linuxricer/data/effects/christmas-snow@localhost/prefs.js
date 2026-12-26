// SPDX-License-Identifier: GPL-3.0-or-later
import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk';

import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class ChristmasSnowPrefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();
        const page = new Adw.PreferencesPage({title: 'Snow', icon_name: 'weather-snow-symbolic'});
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

        // Shown only after a session ended badly (see guard.js).
        const safety = new Adw.PreferencesGroup();
        const paused = new Adw.ActionRow({
            title: 'Snow is paused for safety',
            subtitle: 'Last time, the desktop stopped before the snow had proven stable.',
        });
        const resume = new Gtk.Button({label: 'Turn Back On', valign: Gtk.Align.CENTER});
        resume.connect('clicked', () => settings.set_boolean('safe-mode', false));
        paused.add_suffix(resume);
        safety.add(paused);
        settings.bind('safe-mode', safety, 'visible', Gio.SettingsBindFlags.GET);
        page.add(safety);

        const weather = new Adw.PreferencesGroup({title: 'Weather'});
        weather.add(spin('Snowflakes', 'How many flakes fall at once', 'flake-count', 10, 600, 10, 0));
        weather.add(spin('Flake size', 'Size multiplier', 'flake-size', 0.5, 2.5, 0.1, 1));
        weather.add(spin('Fall speed', 'Speed multiplier', 'fall-speed', 0.3, 3, 0.1, 1));
        weather.add(spin('Wind', 'Negative blows left, positive blows right', 'wind', -1, 1, 0.05, 2));
        page.add(weather);

        const piling = new Adw.PreferencesGroup({title: 'Snow piles'});
        piling.add(spin('Drift height', 'Tallest drifts, in pixels; 0 turns piling off', 'max-pile-height', 0, 24, 1, 0));
        piling.add(spin('Ground snow bank', 'Tallest drifts along the bottom of the screen, in pixels; 0 turns it off', 'ground-pile-height', 0, 60, 1, 0));
        piling.add(toggle('Windows', 'Pile up on window title bars', 'pile-on-windows'));
        piling.add(toggle('Top bar', 'Snow hanging over the edge of the top bar', 'pile-on-bar'));
        piling.add(toggle('Docks', 'Pile up on docks (matched by name: dock, dash, taskbar)', 'pile-on-docks'));
        piling.add(toggle('Dock icons', 'A small cap of snow on each icon', 'pile-on-dock-icons'));
        page.add(piling);

        const decorations = new Adw.PreferencesGroup({title: 'Decorations'});
        decorations.add(spin('Candy canes', 'How many fall at once; 0 turns them off', 'candy-canes', 0, 20, 1, 0));
        decorations.add(spin('Snowman height', 'Builds up at the bottom right, in pixels; 0 turns him off', 'snowman-height', 0, 240, 5, 0));
        page.add(decorations);

        const behaviour = new Adw.PreferencesGroup({title: 'Behaviour'});
        behaviour.add(toggle('Hide in Activities overview', null, 'hide-in-overview'));
        behaviour.add(toggle('Hide when a window is fullscreen', null, 'hide-in-fullscreen'));
        behaviour.add(toggle('Flurries without a GPU', 'Where the processor has to paint every frame, it snows for a while and then rests', 'flurries'));
        behaviour.add(spin('Frame rate', 'Most steps per second; slows down by itself on slow machines', 'frame-rate', 10, 240, 5, 0));
        page.add(behaviour);
    }
}
