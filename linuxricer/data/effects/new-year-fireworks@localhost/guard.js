// SPDX-License-Identifier: GPL-3.0-or-later
// Login safety. No GNOME Shell imports, so it can be unit tested with plain gjs.
//
// GNOME turns extensions off after the shell crashes, but not after it hangs. An extension that
// hangs the shell at login would hang it at every login, and the user could not get in to
// disable it. So the extension keeps a dead man's switch in its own settings:
//
//   start-pending  set before any snow runs, cleared once snow has run for a while without
//                  trouble or was stopped in an orderly way
//   safe-mode      set when a session finds start-pending still set, i.e. the previous one
//                  hung, crashed or was powered off during that time. Snow stays off until
//                  the user turns it back on.
//
// Settings are stored by a separate process (dconf-service), so the mark survives a hung shell.

export class StartGuard {
    /** @param {{get_boolean: Function, set_boolean: Function}} settings */
    constructor(settings) {
        this._settings = settings;
    }

    get safeMode() {
        return this._settings.get_boolean('safe-mode');
    }

    get pending() {
        return this._settings.get_boolean('start-pending');
    }

    /** Call first, once per enable(). Returns true if snow may be started. */
    check() {
        if (this.pending) {
            this._set('safe-mode', true);
            this._set('start-pending', false);
        }
        return !this.safeMode;
    }

    /** Snow is about to run. */
    arm() {
        this._set('start-pending', true);
    }

    /** Snow has proven itself, or was stopped in an orderly way. */
    disarm() {
        this._set('start-pending', false);
    }

    /** Something went wrong at runtime: stay off until the user decides otherwise. */
    trip() {
        this._set('safe-mode', true);
        this._set('start-pending', false);
    }

    _set(key, value) {
        if (this._settings.get_boolean(key) !== value)
            this._settings.set_boolean(key, value);
    }
}
