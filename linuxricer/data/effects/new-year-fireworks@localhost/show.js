// SPDX-License-Identifier: GPL-3.0-or-later
// The fireworks themselves: where every star is, and when the next shell goes up. No GNOME
// Shell and no drawing here, so it can be unit tested with plain gjs, and the overlay for the
// other desktops (overlay.js) shows the same fireworks.
//
// This code can run on the compositor's main thread, where an endless loop freezes the whole
// desktop. The rules are those of Christmas Snow, and the tests enforce them:
//   1. every loop is counted, over a fixed number of stars, shots or edges;
//   2. a star is always at a finite place, or it is off.
//
// Nothing here flashes: a shell lights a small part of the sky, brightens within a moment and
// fades slowly, and no star flickers.

/** Stars that can burn at the same time. */
export const MAX_STARS = 480;
/** Soft lights in the sky, one for each shell that has just opened. */
export const MAX_GLOWS = 10;
const MAX_WAITING = 200;
const MAX_EDGES = 64;
const TAU = Math.PI * 2;

export const COLORS = ['#ffd45e', '#ff5f8f', '#52e08a', '#6aa8ff', '#d58bff', '#fff6df'];

/** Seconds a fuse burns before the box fires its volley. */
export const FUSE_SECONDS = 180;
const COUNT_FROM = 10;          // the last seconds of the year
const FINALE_SECONDS = 90;

/** What the settings hold may be anything: at least one real colour, at most twelve. */
export function cleanColors(list) {
    const good = (Array.isArray(list) ? list : [])
        .filter(c => typeof c === 'string' && /^#[0-9a-fA-F]{6}$/.test(c)).slice(0, 12);
    return good.length > 0 ? good : COLORS;
}

const between = (v, lo, hi, or) => (Number.isFinite(v) ? Math.min(hi, Math.max(lo, v)) : or);

// ---- shapes ---------------------------------------------------------------

// One stroke per digit in a box of 10 x 16: numbers of M, L and C, as in an SVG path.
const DIGITS = {
    0: [['M', 5, 0], ['C', 0, 0, 0, 16, 5, 16], ['C', 10, 16, 10, 0, 5, 0]],
    1: [['M', 1.5, 4], ['L', 5.5, 0], ['L', 5.5, 16]],
    2: [['M', 0.8, 4], ['C', 1, -1.6, 9.4, -1.4, 9, 4.4], ['C', 8.6, 8.6, 1.6, 11.6, 0.6, 16], ['L', 9.6, 16]],
    3: [['M', 1, 1.8], ['C', 4, -1.4, 9, 0, 8.6, 4], ['C', 8.3, 7, 5, 7.4, 4, 7.4],
        ['C', 7, 7.4, 9.8, 9, 9.4, 12.2], ['C', 9, 16.8, 2.6, 17.2, 0.6, 13.4]],
    4: [['M', 7, 16], ['L', 7, 0], ['L', 0.4, 11], ['L', 9.8, 11]],
    5: [['M', 9, 0], ['L', 2, 0], ['L', 1.2, 7], ['C', 5, 4.6, 9.8, 6.6, 9.4, 11], ['C', 9, 16.6, 2.4, 17.2, 0.6, 13.6]],
    6: [['M', 8, 0.4], ['C', 3, 3, 0.4, 7, 0.6, 11.4], ['C', 0.8, 17.4, 9.4, 17.4, 9.4, 11.4], ['C', 9.4, 6, 2.4, 6, 1, 10.4]],
    7: [['M', 0.6, 0], ['L', 9.4, 0], ['C', 6.4, 5, 4.6, 10, 4, 16]],
    8: [['M', 5, 7.4], ['C', 0.4, 6, 1.4, 0, 5, 0], ['C', 8.6, 0, 9.6, 6, 5, 7.4], ['C', -0.8, 9.4, 0.4, 16, 5, 16], ['C', 9.6, 16, 10.8, 9.4, 5, 7.4]],
    9: [['M', 9, 5], ['C', 8.6, 10, 1, 10, 0.8, 5], ['C', 0.8, -1.6, 9.2, -1.6, 9.2, 5], ['C', 9.2, 9, 7, 13, 4, 16]],
};

/** About `n` points at even distances along a stroke. */
function along(path, n) {
    const fine = [];
    let x = 0, y = 0;
    for (const [op, ...p] of path) {
        if (op === 'M') {
            fine.push([p[0], p[1]]);
        } else {
            for (let i = 1; i <= 24; i++) {
                const t = i / 24, u = 1 - t;
                fine.push(op === 'L' ? [x + (p[0] - x) * t, y + (p[1] - y) * t]
                    : [u * u * u * x + 3 * u * u * t * p[0] + 3 * u * t * t * p[2] + t * t * t * p[4],
                        u * u * u * y + 3 * u * u * t * p[1] + 3 * u * t * t * p[3] + t * t * t * p[5]]);
            }
        }
        [x, y] = p.slice(-2);
    }
    let length = 0;
    const at = fine.map((q, i) => (length += i ? Math.hypot(q[0] - fine[i - 1][0], q[1] - fine[i - 1][1]) : 0));
    const out = [];
    let k = 0;
    for (let i = 0; i < n; i++) {
        const want = length * i / Math.max(1, n - 1);
        for (; k < at.length - 1 && at[k] < want; k++);
        out.push(fine[k]);
    }
    return out;
}

/** A number as points around (0, 0), `h` high. */
export function numberPoints(text, h, perDigit = 22) {
    const digits = [...String(text)].filter(c => c in DIGITS).slice(0, 6);
    const unit = h / 16;
    const width = digits.length * 14 - 4;
    return digits.flatMap((c, i) => along(DIGITS[c], c === '1' ? Math.round(perDigit * 0.7) : perDigit)
        .map(([x, y]) => [(x + i * 14 - width / 2) * unit, (y - 8) * unit]));
}

const SHAPES = {
    heart: t => [0.94 * Math.sin(t) ** 3, -(0.8 * Math.cos(t) - 0.3 * Math.cos(2 * t) - 0.12 * Math.cos(3 * t) - 0.05 * Math.cos(4 * t))],
    star: t => {
        const p = (t / TAU * 10) % 10, i = Math.floor(p), f = p - i;
        const corner = j => [Math.sin(j * Math.PI / 5) * (j % 2 ? 0.42 : 1), -Math.cos(j * Math.PI / 5) * (j % 2 ? 0.42 : 1)];
        const [a, b] = [corner(i), corner(i + 1)];
        return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
    },
};

// ---- the calendar -----------------------------------------------------------

/**
 * What New Year's night asks for at this moment: {count: 10..1} in the last seconds of the
 * year, {year, second} in the first ones of the next, null at any other time.
 */
export function moment(date) {
    const [month, day, h, m, s] = [date.getMonth(), date.getDate(), date.getHours(), date.getMinutes(), date.getSeconds()];
    if (month === 11 && day === 31 && h === 23 && m === 59 && s >= 60 - COUNT_FROM)
        return {count: 60 - s};
    if (month === 0 && day === 1 && h === 0 && m * 60 + s < FINALE_SECONDS)
        return {year: date.getFullYear(), second: m * 60 + s};
    return null;
}

/** Whether the count is about to begin: then nobody may sleep for longer than a second. */
export function nearMidnight(date) {
    return moment(date) !== null || (date.getMonth() === 11 && date.getDate() === 31 && date.getHours() === 23 && date.getMinutes() >= 58);
}

// ---- edges ----------------------------------------------------------------------

/**
 * The parts of the tops of `rects` ({x, y, w, h}, bottom to top) that you can see: where a
 * window lies in front of an edge, no spark can bounce on it.
 */
export function visibleEdges(rects) {
    const list = rects.filter(r => [r.x, r.y, r.w, r.h].every(Number.isFinite) && r.w > 0 && r.h > 0).slice(-MAX_EDGES);
    const out = [];
    for (let i = 0; i < list.length; i++) {
        let parts = [[list[i].x, list[i].x + list[i].w]];
        const y = list[i].y;
        for (const o of list.slice(i + 1)) {
            if (o.y <= y && y < o.y + o.h)
                parts = parts.flatMap(([a, b]) => [[a, Math.min(b, o.x)], [Math.max(a, o.x + o.w), b]].filter(([p, q]) => q > p)).slice(0, 8);
        }
        for (const [a, b] of parts) {
            if (b - a >= 8)
                out.push({x: a, w: b - a, y});
        }
    }
    return out.slice(-MAX_EDGES);
}

// ---- the show -----------------------------------------------------------------

const KINDS = ['peony', 'peony', 'chrysanthemum', 'chrysanthemum', 'willow', 'ring', 'palm', 'crossette', 'heart', 'star'];

export class Show {
    constructor(random = Math.random) {
        this._random = random;
        this.colors = COLORS;
        this.size = 1;
        this.perMinute = 8;
        this.w = 0;
        this.h = 0;
        this.t = 0;
        this.stars = Array.from({length: MAX_STARS}, () => ({on: false, x: 0, y: 0, vx: 0, vy: 0, age: 0, life: 1,
            color: COLORS[0], size: 2, tail: 0, drag: 0, g: 0, fade: 2, split: 0, bounce: false, shell: null}));
        this.glows = Array.from({length: MAX_GLOWS}, () => ({on: false, x: 0, y: 0, r: 0, age: 0, life: 1, color: COLORS[0]}));
        this.burning = 0;
        this._free = 0;             // where to look for a star that is off
        this._edges = [];
        this._waiting = [];
        this._next = 1.2;
        this._said = '';
    }

    /** The size of the sky. */
    resize(w, h) {
        this.w = between(w, 1, 32768, 1);
        this.h = between(h, 1, 32768, 1);
    }

    /** Tops of windows and docks, {x, w, y}: sparks that fall on them bounce once and go out. */
    setEdges(edges) {
        this._edges = edges.filter(e => [e.x, e.y, e.w].every(Number.isFinite) && e.w > 0).slice(0, MAX_EDGES);
    }

    configure({colors, size, perMinute} = {}) {
        this.colors = cleanColors(colors ?? this.colors);
        this.size = between(size, 0.3, 2.5, this.size);
        this.perMinute = between(perMinute, 0, 60, this.perMinute);
        const next = this.t + this._pause();
        this._next = this.perMinute > 0 ? Math.min(this._next, next) : next;
    }

    /** Nothing burns and nothing is on its way: nobody has to draw. */
    get idle() {
        return this.burning === 0 && this._waiting.length === 0;
    }

    /** Seconds until the next shell, from now. */
    get rest() {
        return Math.max(0, this._next - this.t);
    }

    /** Time that passed while nobody was looking. */
    sleep(seconds) {
        this.t += between(seconds, 0, 3600, 0);
    }

    // ---- what goes up -------------------------------------------------------

    _pause() {
        return this.perMinute > 0 ? 60 / this.perMinute * (0.4 + this._random() * 1.2) : 3600;
    }

    _pick(list) {
        return list[Math.min(list.length - 1, Math.floor(this._random() * list.length))];
    }

    /** One shell from the bottom of the sky, or from `from`. */
    launch({x, from, top, kind, lean = 0, scale = 1} = {}) {
        if (this.w < 40 || this.h < 40)
            return;
        const x0 = between(x, 0, this.w, this.w * (0.08 + this._random() * 0.84));
        const y0 = between(from, 0, this.h, this.h);
        const y1 = Math.min(y0 - 30, between(top, 0, this.h, this.h * (0.13 + this._random() * 0.32)));
        const time = 0.95 + this._random() * 0.45;
        const v = 2 * (y0 - y1) / time;
        this._light({x: x0, y: y0, vx: lean, vy: -v, g: v / time, life: time, color: this.colors[0], size: 2.6, tail: 0.09, fade: 6,
            shell: {kind: kind ?? this._pick(KINDS), scale, color: this._pick(this.colors), other: this._pick(this.colors)}});
    }

    /** Seven shots in a fan, one after the other. */
    volley(x, y) {
        for (let i = 0; i < 7; i++) {
            const side = (i % 2 ? 1 : -1) * Math.ceil(i / 2) / 3;
            this._later(0.2 + i * 0.55, {x, from: y, lean: side * this.w * 0.07 - this.w * 0.05, scale: 0.8,
                top: this.h * (0.2 + this._random() * 0.3), kind: i === 6 ? 'willow' : undefined});
        }
    }

    _later(seconds, shot) {
        if (this._waiting.length < MAX_WAITING)
            this._waiting.push({at: this.t + seconds, shot});
    }

    /** A number in the sky, in stars. */
    write(text, {x = this.w / 2, y = this.h * 0.3, h = this.h * 0.16, life = 1.05, color = this.colors[0]} = {}) {
        const drag = 7;
        for (const [px, py] of numberPoints(text, h))
            this._light({x, y, vx: px * drag, vy: py * drag, drag, g: life > 2 ? 9 : 0, life: life * (0.92 + this._random() * 0.16), color, size: 2.8, tail: 0.05, fade: 5});
    }

    /** Call it about once a second: on New Year's night it counts, writes the year and lets everything go. */
    clock(date) {
        const now = moment(date);
        const key = now === null ? '' : 'count' in now ? `-${now.count}` : String(now.year);
        if (key === this._said)
            return;
        this._said = key;
        if (now === null)
            return;
        if ('count' in now) {
            this.write(now.count);
            return;
        }
        if (now.second < 5)
            this.write(now.year, {h: this.h * 0.26, y: this.h * 0.34, life: 5});
        for (let i = 0; i < 110; i++)
            this._later(0.6 + i * 0.75 + this._random() * 0.5, {scale: 0.9 + this._random() * 0.4});
    }

    /** A few sparks, such as those at the end of a fuse. */
    spit(x, y, n = 2) {
        for (let i = 0; i < Math.min(8, n); i++) {
            const a = this._random() * TAU, v = 25 + this._random() * 45;
            this._light({x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 20, drag: 2, g: 120, life: 0.25 + this._random() * 0.3,
                color: this.colors[0], size: 1.4, tail: 0.05, fade: 2});
        }
    }

    // ---- how it opens -------------------------------------------------------

    _burst(x, y, {kind, scale, color, other}) {
        const R = Math.min(this.w, this.h) * (0.13 + this._random() * 0.06) * this.size * scale;
        const room = Math.max(0, MAX_STARS - this.burning - 20);
        const gold = this.colors[0];
        // A star flies v / drag far: so a speed of reach * drag ends at `reach`.
        const send = (dx, dy, o) => {
            const drag = o.drag ?? 2.4;
            this._light({x, y, vx: dx * R * drag, vy: dy * R * drag, drag, g: 38, life: 1.7, color, size: 2.4, tail: 0.13, fade: 2.4, bounce: true, ...o});
        };
        const ball = (n, o) => {
            const count = Math.min(n, room);
            for (let i = 0; i < count; i++) {
                // Even over a sphere that is seen from the side.
                const z = 2 * (i + 0.5) / count - 1, a = i * 2.39996 + this._random() * 0.4;
                const r = Math.sqrt(1 - z * z) * (0.93 + this._random() * 0.14);
                send(Math.cos(a) * r, z * 0.98, o(i));
            }
        };
        const outline = (f, n) => {
            const count = Math.min(n, room), turn = (this._random() - 0.5) * 0.5;
            for (let i = 0; i < count; i++) {
                const [px, py] = f((i + 0.5) / count * TAU);
                send(px * Math.cos(turn) - py * Math.sin(turn), px * Math.sin(turn) + py * Math.cos(turn),
                    {drag: 3.4, g: 20, life: 2 + this._random() * 0.2, tail: 0.06, size: 2.8});
            }
        };
        switch (kind) {
        case 'willow':
            ball(46, () => ({color: gold, drag: 1.7, g: 70, life: 2.6 + this._random() * 0.9, tail: 0.34, size: 1.9, fade: 1.5}));
            break;
        case 'palm':
            for (let i = 0; i < Math.min(11, room); i++) {
                const a = i / 11 * TAU + this._random() * 0.3;
                send(Math.cos(a) * 1.05, Math.sin(a) * 0.8 - 0.25, {color: gold, drag: 1.8, g: 85, life: 2.1 + this._random() * 0.5, tail: 0.42, size: 3.4});
            }
            break;
        case 'ring': {
            const tilt = 0.25 + this._random() * 0.4, turn = this._random() * TAU;
            for (let i = 0; i < Math.min(38, room); i++) {
                const a = i / 38 * TAU, px = Math.cos(a), py = Math.sin(a) * tilt;
                send(px * Math.cos(turn) - py * Math.sin(turn), px * Math.sin(turn) + py * Math.cos(turn), {tail: 0.08});
            }
            for (let i = 0; i < Math.min(16, room - 38); i++) {
                const a = this._random() * TAU, r = Math.sqrt(this._random()) * 0.4;
                send(Math.cos(a) * r, Math.sin(a) * r, {color: other});
            }
            break;
        }
        case 'crossette':
            for (let i = 0; i < Math.min(12, room); i++) {
                const a = i / 12 * TAU + this._random() * 0.2;
                send(Math.cos(a) * 0.85, Math.sin(a) * 0.85, {split: 0.55, life: 1.2, tail: 0.1, size: 3});
            }
            break;
        case 'heart':
            outline(SHAPES.heart, 44);
            break;
        case 'star':
            outline(SHAPES.star, 50);
            break;
        case 'chrysanthemum':
            ball(74, i => ({color: i % 5 === 0 ? other : color, tail: 0.26, life: 1.9 + this._random() * 0.4, size: 2.1}));
            break;
        default:        // peony: a ball of dots with another one inside
            ball(56, () => ({tail: 0.09, life: 1.5 + this._random() * 0.4}));
            for (let i = 0; i < Math.min(20, room - 56); i++) {
                const a = this._random() * TAU, r = Math.sqrt(this._random()) * 0.48;
                send(Math.cos(a) * r, Math.sin(a) * r, {color: other, tail: 0.07});
            }
        }
        const glow = this.glows.find(g => !g.on);
        if (glow)
            Object.assign(glow, {on: true, x, y, r: R * 1.5, age: 0, life: 1.3, color});
    }

    _light(o) {
        for (let i = 0; i < MAX_STARS; i++) {
            const s = this.stars[(this._free + i) % MAX_STARS];
            if (s.on)
                continue;
            this._free = (this._free + i + 1) % MAX_STARS;
            Object.assign(s, {on: true, age: 0, vx: 0, vy: 0, life: 1, drag: 0, g: 0, fade: 2, tail: 0, size: 2, split: 0, bounce: false, shell: null}, o);
            s.size *= 0.7 + 0.3 * this.size;
            this.burning++;
            return;
        }
    }

    _out(s) {
        s.on = false;
        this.burning--;
    }

    // ---- time passes ----------------------------------------------------------

    /** How bright a star is, 0..1. */
    static alpha(s) {
        const p = s.age / s.life;
        return p >= 1 ? 0 : 1 - p ** s.fade;
    }

    /** Move everything by `dt` seconds. */
    step(dt) {
        dt = between(dt, 0, 0.1, 0);
        this.t += dt;
        if (this.t >= this._next) {
            this._next = this.t + this._pause();
            this.launch();
        }
        if (this._waiting.length > 0) {
            const due = this._waiting.filter(w => w.at <= this.t);
            if (due.length > 0) {
                this._waiting = this._waiting.filter(w => w.at > this.t);
                for (const w of due.slice(0, 4))
                    this.launch(w.shot);
            }
        }
        for (const g of this.glows) {
            if (g.on && (g.age += dt) >= g.life)
                g.on = false;
        }
        for (let i = 0; i < MAX_STARS; i++) {
            const s = this.stars[i];
            if (s.on)
                this._move(s, dt);
        }
    }

    _move(s, dt) {
        s.age += dt;
        if (s.age >= s.life) {
            const {x, y, shell} = s;
            this._out(s);
            if (shell)
                this._burst(x, y, shell);
            return;
        }
        const keep = Math.exp(-s.drag * dt), y0 = s.y;
        s.vx *= keep;
        s.vy = s.vy * keep + s.g * dt;
        s.x += s.vx * dt;
        s.y += s.vy * dt;
        if (![s.x, s.y, s.vx, s.vy].every(Number.isFinite) || s.y > this.h + 60 || Math.abs(s.x) > 65536) {
            this._out(s);
            return;
        }
        if (s.shell && this._random() < dt * 40)        // what a rocket leaves behind
            this._light({x: s.x, y: s.y, vx: (this._random() - 0.5) * 20, vy: 25, drag: 1, g: 60, life: 0.35, color: s.color, size: 1.2, tail: 0.04});
        if (s.split && s.age >= s.split) {
            s.split = 0;
            for (let k = 0; k < 4; k++) {
                const a = Math.PI / 4 + k * Math.PI / 2, v = 130 * this.size;
                this._light({x: s.x, y: s.y, vx: s.vx * 0.3 + Math.cos(a) * v, vy: s.vy * 0.3 + Math.sin(a) * v, drag: 2.6, g: 40, life: 0.75, color: s.color, size: 2, tail: 0.12, bounce: true});
            }
            this._out(s);
            return;
        }
        if (s.bounce && s.vy > 0) {
            for (const e of this._edges) {
                if (y0 < e.y && s.y >= e.y && s.x >= e.x && s.x < e.x + e.w) {
                    s.y = e.y - 1;
                    s.vy *= -0.45;
                    s.vx *= 0.7;
                    s.tail *= 0.5;
                    s.life = Math.min(s.life, s.age + 0.6);
                    s.bounce = false;
                    break;
                }
            }
        }
    }
}
