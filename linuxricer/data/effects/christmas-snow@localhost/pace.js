// SPDX-License-Identifier: GPL-3.0-or-later
// Frame pacing. No GNOME Shell imports, so it can be unit tested with plain gjs.
//
// Motion looks smooth when every step is shown for the same time, so the snow moves on every
// Nth screen refresh, never "every so many milliseconds". N is 1 on a machine that can afford
// it. Where painting is slow (no GPU: every frame is drawn by the CPU) N goes up, because an
// even 30 steps a second look better than 60 of which some are missed, and because the rest
// of the desktop needs the time too.

/** Largest share of the time that may go into painting before the pace slows down. */
export const BUDGET = 0.65;
const SLOWEST_STEP_MS = 51;     // never slower than about 20 steps a second...
const WINDOW_MS = 1500;         // how long to watch, and
const WINDOW_STEPS = 10;        // how many steps to see, before judging
const LATE_SHARE = 0.2;         // this share of steps shown too late is too much
const FIRST_HOLD_MS = 15000;    // wait before trying a faster pace again; doubles every time
const LAST_HOLD_MS = 240000;

export class Pace {
    /**
     * @param {number} refreshHz of the screen
     * @param {number} maxFps the user's limit
     */
    constructor(refreshHz, maxFps) {
        const hz = Number.isFinite(refreshHz) && refreshHz >= 20 && refreshHz <= 1000 ? refreshHz : 60;
        const fps = Number.isFinite(maxFps) && maxFps > 0 ? maxFps : 60;
        this.refresh = 1000 / hz;
        this.fastest = Math.max(1, Math.ceil(hz / fps - 0.1));
        this.slowest = Math.max(this.fastest, Math.floor(SLOWEST_STEP_MS / this.refresh));
        this.every = Math.min(this.slowest, Math.max(this.fastest, Math.round(hz / 30)));
        this._pending = 0;
        this._hold = FIRST_HOLD_MS;
        this._holdLeft = 0;
        this._bad = 0;
        this._good = 0;
        this._reset();
    }

    get fps() {
        return 1000 / (this.refresh * this.every);
    }

    /** A screen refresh, `ms` after the previous one. Returns how far to move the snow, or 0. */
    frame(ms) {
        if (!(ms > 0))
            return 0;
        this._pending += ms;
        this._watched += ms;
        this._holdLeft -= ms;
        if (this._watched >= WINDOW_MS && this._steps >= WINDOW_STEPS)
            this._judge();
        if (this._pending < (this.every - 0.5) * this.refresh)
            return 0;
        const step = this._pending;
        this._pending = 0;
        // A refresh missed between two steps does no harm: only a late step is a stutter.
        this._steps++;
        if (step > (this.every + 0.5) * this.refresh)
            this._late++;
        return step;
    }

    /** The snow was hidden: the next frame says nothing about how fast painting is. */
    skip() {
        this._pending = 0;
        this._reset();
    }

    /** What a frame with a step in it cost, in ms: script, layout and painting. */
    cost(ms) {
        if (ms >= 0) {
            this._cost += ms;
            this._costs++;
        }
    }

    _reset() {
        this._watched = 0;
        this._steps = 0;
        this._late = 0;
        this._cost = 0;
        this._costs = 0;
    }

    _judge() {
        const cost = this._costs > 0 ? this._cost / this._costs : 0;
        const late = this._steps > 0 ? this._late / this._steps : 0;
        this.lastCost = cost;
        this.lastLate = late;
        this._reset();

        const load = every => cost / (every * this.refresh);
        const tooFast = load(this.every) > BUDGET || late > LATE_SHARE;
        const roomToSpare = load(this.every - 1) < BUDGET * 0.8 && late < LATE_SHARE / 3;

        // Two bad windows in a row: a single one is usually the user opening something.
        this._bad = tooFast ? this._bad + 1 : 0;
        this._good = !tooFast && roomToSpare ? this._good + 1 : 0;
        if (this._bad >= 2 && this.every < this.slowest) {
            this.every++;
            this._bad = 0;
            this._holdLeft = this._hold;
            this._hold = Math.min(LAST_HOLD_MS, this._hold * 2);
        } else if (this._good >= 2 && this.every > this.fastest && this._holdLeft <= 0) {
            this.every--;
            this._good = 0;
        }
    }
}
