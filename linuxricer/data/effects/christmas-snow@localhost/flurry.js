// SPDX-License-Identifier: GPL-3.0-or-later
// Snow for computers without a GPU. No GNOME Shell imports, so it can be unit tested with plain gjs.
//
// There every frame is painted by the CPU, on all cores at once, and often the whole screen for
// a few flakes. Snow that never stops then takes several cores for as long as it is on. How long
// a frame takes doesn't show that (see pace.js), the CPU time of the process does. So it snows in
// flurries: a while of falling snow, then the air is clear until the average is modest again.
// What lies on windows and docks stays, and costs nothing while nothing moves.

const FALLS_S = 24;             // a flurry
export const FADE_S = 3;        // its last seconds, in which the air clears
const SHARE = 0.25;             // of one core, on average
const REST_MIN_S = 40;
const REST_MAX_S = 300;

/** CPU time of this process so far, with all its threads, in seconds; null if it can't be told. */
export function cpuSeconds(read) {
    try {
        // The name of the program is in brackets and may contain anything, also brackets.
        const f = read('/proc/self/stat').split(') ').pop().split(' ');
        const ticks = Number(f[11]) + Number(f[12]);
        return Number.isFinite(ticks) ? ticks / 100 : null;
    } catch {
        return null;
    }
}

export class Flurry {
    /** @param {Function} cpu returns seconds of CPU time, or null */
    constructor(cpu) {
        this._cpu = cpu;
        // Cores in use while nothing falls: other programs draw as well. The quietest rest counts. After a
        // busy one the snow would look cheap, and come back long before it has paid for the last flurry.
        this._idle = null;
        this._begin(0);
    }

    _begin(now) {
        this._at = now;
        this._used = this._cpu();
    }

    /** Cores in use since the last _begin(). */
    _load(now) {
        const used = this._cpu(), secs = now - this._at;
        return used === null || this._used === null || secs < 1 ? null : Math.max(0, (used - this._used) / secs);
    }

    /** It starts to snow. All times in seconds. */
    start(now) {
        const load = this._at > 0 ? this._load(now) : null;
        if (load !== null)
            this._idle = Math.min(load, this._idle ?? load);
        this._begin(now);
    }

    /** How much of the snow is in the air: 1, less while it clears, 0 when the flurry is over. */
    air(now) {
        return Math.min(1, Math.max(0, (this._at + FALLS_S - now) / FADE_S));
    }

    /** The flurry is over: how many seconds to rest. */
    stop(now) {
        const secs = now - this._at;
        const cost = Math.max(0, (this._load(now) ?? 2) - (this._idle ?? 0));
        this._begin(now);
        return Math.min(REST_MAX_S, Math.max(REST_MIN_S, secs * (cost / SHARE - 1)));
    }
}
