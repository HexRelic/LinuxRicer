// SPDX-License-Identifier: GPL-3.0-or-later
// Pure snow-pile model. No GNOME Shell imports, so it can be unit tested with plain gjs.
//
// This code runs on the compositor's main thread, where an endless loop freezes the whole
// desktop. Two rules follow, and the tests enforce them:
//   1. every loop is a counted `for` over a bounded range, never "until the data looks right";
//   2. a height is always a finite number in [0, cap], whatever the caller passes in.

/** Width in pixels of one pile column. */
export const STEP = 4;
/** Hard limit on columns per pile (16384 px). */
export const MAX_COLUMNS = 4096;
/** Maximum height difference (px) between neighbouring columns. */
export const SLOPE = 2;

const COORD_LIMIT = 32768;
const GROW_SECONDS = 18;
const MELT_SECONDS = 20;
const BUMP = [0.25, 0.6, 0.9, 1, 0.9, 0.6, 0.25];

/**
 * The single gate for geometry coming from the shell. Actors that are not laid out yet report
 * NaN, and NaN passes checks such as `w < 40`. Returns integers, or null if unusable.
 */
export function cleanRect(x, y, w, h) {
    if (![x, y, w, h].every(Number.isFinite))
        return null;
    if (Math.abs(x) > COORD_LIMIT || Math.abs(y) > COORD_LIMIT)
        return null;
    if (w < 1 || h < 0 || w > COORD_LIMIT || h > COORD_LIMIT)
        return null;
    return {x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h)};
}

function columnsFor(width) {
    if (!Number.isFinite(width) || width <= 0)
        return 1;
    return Math.min(MAX_COLUMNS, Math.max(1, Math.ceil(width / STEP)));
}

/** Ranges [from, to) of columns at least `min` high. NaN counts as empty. */
export function segments(heights, min) {
    const out = [];
    let from = -1;
    for (let i = 0; i <= heights.length; i++) {
        const on = i < heights.length && heights[i] >= min;
        if (on && from < 0) {
            from = i;
        } else if (!on && from >= 0) {
            out.push([from, i]);
            from = -1;
        }
    }
    return out;
}

export class Pile {
    /**
     * @param {number} width surface width in px
     * @param {boolean} drape snow hanging from an edge (scallops) instead of lying on it (drifts)
     * @param {boolean} dome one rounded cap, for small things such as icons
     */
    constructor(width, drape = false, dome = false) {
        this.drape = drape;
        this.dome = dome;
        this.h = new Float32Array(columnsFor(width));
        this._phase = [0, 1, 2].map(() => Math.random() * Math.PI * 2);
    }

    get columns() {
        return this.h.length;
    }

    /** Resample when the surface changes width. Unusable widths are ignored. */
    resize(width) {
        if (!Number.isFinite(width) || width <= 0)
            return;
        const n = columnsFor(width);
        const old = this.h;
        if (n === old.length)
            return;
        const next = new Float32Array(n);
        for (let i = 0; i < n; i++)
            next[i] = old[Math.min(old.length - 1, Math.floor(i * old.length / n))];
        this.h = next;
    }

    /**
     * Shape of a full pile at column i, 0..1. Mounds and hollows of different widths, rounded
     * off at both ends, so a full pile looks like drifted snow and not like a flat strip.
     */
    shape(i) {
        const [a, b, c] = this._phase;
        const x = i * STEP;
        const wide = 0.5 + 0.3 * Math.sin(x / 36 + b) + 0.2 * Math.sin(x / 89 + c);
        let v;
        if (this.dome)
            v = 0.88 + 0.12 * Math.sin(x / 9 + a);
        else if (this.drape)
            v = 0.12 + 0.2 * wide + 0.8 * wide * Math.abs(Math.sin(x / 13 + a));
        else
            v = 0.12 + 0.8 * wide + 0.14 * Math.sin(x / 14 + a) * wide;

        const n = this.h.length;
        const edge = Math.min(6, n / 2);
        const t = Math.min(1, (Math.min(i, n - 1 - i) + 0.5) / edge);
        return Math.min(1, Math.max(0, v)) * Math.sqrt(1 - (1 - t) * (1 - t));
    }

    /**
     * Let time pass: columns creep towards their shape (settling snow, slow melting), and the
     * shape itself drifts. Returns the largest change of any column in px.
     */
    grow(dt, cap) {
        if (!(dt > 0) || !(cap >= 0))
            return 0;
        const step = Math.min(dt, 5);
        this._phase[0] += step * 0.006;
        this._phase[1] -= step * 0.009;
        this._phase[2] += step * 0.005;

        const up = 1 - Math.exp(-step / GROW_SECONDS);
        const down = 1 - Math.exp(-step / MELT_SECONDS);
        let most = 0;
        for (let i = 0; i < this.h.length; i++) {
            const diff = cap * this.shape(i) - this.h[i];
            const d = diff * (diff > 0 ? up : down);
            this._set(i, this.h[i] + d, cap);
            most = Math.max(most, Math.abs(d));
        }
        return most;
    }

    /** A flake lands at local x (px): a small bump that later settles into the drift. */
    land(x, size, cap) {
        if (!Number.isFinite(x) || !Number.isFinite(size) || !(cap >= 0))
            return;
        const c = Math.floor(x / STEP);
        const amount = Math.min(2.5, Math.max(0, size) * 0.45);
        for (let k = 0; k < BUMP.length; k++) {
            const i = c + k - 3;
            if (i >= 0 && i < this.h.length)
                this._set(i, this.h[i] + amount * BUMP[k], cap);
        }
        this._limitSlope();
    }

    /** A chunk around column c breaks off. Returns the average height removed. */
    slip(c, radius) {
        if (!Number.isFinite(c) || !Number.isFinite(radius))
            return 0;
        const r = Math.min(40, Math.max(1, Math.round(radius)));
        let gone = 0;
        for (let k = -r; k <= r; k++) {
            const i = Math.round(c) + k;
            if (i < 0 || i >= this.h.length)
                continue;
            const cut = this.h[i] * 0.85 * Math.cos(k / (r + 1) * Math.PI / 2);
            this.h[i] -= cut;
            gone += cut;
        }
        return gone / (2 * r + 1);
    }

    /** How full the pile is, 0..1. */
    fullness(cap) {
        if (!(cap > 0))
            return 0;
        let sum = 0;
        for (let i = 0; i < this.h.length; i++)
            sum += this.h[i];
        return Math.min(1, sum / this.h.length / (cap * 0.5));
    }

    /** Smoothed heights ready to draw; masked columns are empty. */
    outline(mask, cap) {
        const n = this.h.length;
        const raw = new Float32Array(n);
        for (let i = 0; i < n; i++)
            raw[i] = mask?.[i] ? 0 : Math.min(cap, this.h[i]);
        const out = new Float32Array(n);
        for (let i = 0; i < n; i++)
            out[i] = (raw[Math.max(0, i - 1)] + raw[i] * 2 + raw[Math.min(n - 1, i + 1)]) / 4;
        return out;
    }

    _set(i, v, cap) {
        this.h[i] = Number.isFinite(v) ? Math.min(cap, Math.max(0, v)) : 0;
    }

    /** Two sweeps are enough to bound the slope everywhere. */
    _limitSlope() {
        const h = this.h;
        for (let i = 1; i < h.length; i++)
            h[i] = Math.min(h[i], h[i - 1] + SLOPE);
        for (let i = h.length - 2; i >= 0; i--)
            h[i] = Math.min(h[i], h[i + 1] + SLOPE);
    }
}
