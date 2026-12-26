// SPDX-License-Identifier: GPL-3.0-or-later
// Snow and fireworks painted with Cairo, for the desktops that have no GNOME extensions. What
// falls, burns and piles up is that of the two extensions next door; only the painting is here.
//
// A scene has resize(w, h), setWindows(rects), step(dt), draw(cr), rest() and touched: the
// parts of the screen that changed since the last frame, as tiles.

import Cairo from 'cairo';

import {GRID_H, GRID_W, caneWidth, drawCane, drawSnowman} from '../christmas-snow@localhost/decor.js';
import {Pile, STEP, cleanRect, segments} from '../christmas-snow@localhost/pile.js';
import {BOX_H, BOX_W, DOT, MUZZLE, TAIL_H, TAIL_W, dot, drawBox, fuseEnd, shape, tail} from '../new-year-fireworks@localhost/art.js';
import {FUSE_SECONDS, Show, nearMidnight, visibleEdges} from '../new-year-fireworks@localhost/show.js';

/** Changes are counted in squares of this many pixels: a region of a few hundred tiny boxes costs more than it saves. */
export const TILE = 48;

class Tiles {
    constructor() {
        this.now = new Set();
        this.before = new Set();
    }

    /** What is drawn in this frame. It has to be wiped in the next one. */
    add(x, y, w, h) {
        if (![x, y, w, h].every(Number.isFinite))
            return;
        const x0 = Math.max(0, Math.floor(x / TILE)), x1 = Math.min(400, Math.floor((x + w) / TILE));
        const y0 = Math.max(0, Math.floor(y / TILE)), y1 = Math.min(400, Math.floor((y + h) / TILE));
        for (let ty = y0; ty <= y1; ty++) {
            for (let tx = x0; tx <= x1; tx++)
                this.now.add(ty * 1000 + tx);
        }
    }

    /** All tiles of this frame and the last one, as rectangles; then a new frame begins. */
    take() {
        const all = [...new Set([...this.now, ...this.before])].sort((a, b) => a - b);
        [this.before, this.now] = [this.now, new Set()];
        const out = [];
        let last = null;
        for (const t of all) {
            if (last && last.end === t && t % 1000 !== 0) {
                last.w += TILE;
                last.end++;
            } else {
                last = {x: t % 1000 * TILE, y: Math.floor(t / 1000) * TILE, w: TILE, h: TILE, end: t + 1};
                out.push(last);
            }
        }
        return out;
    }
}

/** A picture painted once and then only moved. */
function picture(w, h, paint) {
    const s = new Cairo.ImageSurface(Cairo.Format.ARGB32, Math.max(1, Math.ceil(w)), Math.max(1, Math.ceil(h)));
    const cr = new Cairo.Context(s);
    paint(cr);
    cr.$dispose();
    return s;
}

const paintAt = (cr, s, x, y, alpha = 1) => {
    cr.setSourceSurface(s, x, y);
    if (alpha < 1)
        cr.paintWithAlpha(alpha);
    else
        cr.paint();
};

// ------------------------------------------------------------------ snow
const FLAKES = 150, CANES = 5, SNOWMAN = 90, BUILD_SECONDS = 180, WIND = 0.15;
const DRIFT = 12, GROUND = 9, HANG = 8;
const FALLS_S = 24, FADE_S = 3, REST_S = 150;   // without a GPU: a flurry, its end, and how long it then rests
const seconds = () => Date.now() / 1000;

export class SnowScene {
    constructor() {
        this.tiles = new Tiles();
        this.w = this.h = this.t = 0;
        this.count = FLAKES;
        this.dots = new Map();
        this.flakes = [];
        this.canes = [];
        this.piles = new Map();
        this.surfaces = [];
        this.age = 0;
        this.man = null;
        this.manDrawn = -10;
        this.stand = null;
        this.nextGrow = 0;
        this.saving = false;        // no GPU: snow in flurries, see christmas-snow@localhost/flurry.js
        this.air = 1;               // how much of what falls can be seen
        this.fell = 0;
        this.restUntil = 0;
    }

    configure({amount} = {}) {
        this.count = Math.round(FLAKES * (amount > 0 ? Math.min(3, amount) : 1));
    }

    /** Flakes of one size share one picture. */
    _flake(size) {
        let s = this.dots.get(size);
        if (!s) {
            this.dots.set(size, s = picture(size + 2, size + 2, cr => {
                cr.arc(size / 2 + 1, size / 2 + 1, size / 2, 0, 6.2832);
                cr.setSourceRGBA(1, 1, 1, Math.min(1, 0.5 + size / 10));
                cr.fill();
            }));
        }
        return s;
    }

    resize(w, h) {
        const first = !this.w;
        [this.w, this.h] = [w, h];
        if (first) {
            for (let i = 0; i < this.count; i++) {
                const r = Math.random(), size = 1.5 + r * r * 3.5;
                this.flakes.push({size, x: Math.random() * w, y: -Math.random() * h, vy: (22 + size * 11) * (0.8 + Math.random() * 0.4), sway: 8 + Math.random() * 18,
                    freq: 0.6 + Math.random() * 1.4, phase: Math.random() * 6.28, art: this._flake(Math.round(size * 2) / 2)});
            }
            for (let i = 0; i < CANES; i++) {
                const ch = Math.round(22 + Math.random() * 12), cw = caneWidth(ch), flip = Math.random() < 0.5;
                this.canes.push({w: cw, h: ch, s: picture(cw, ch, cr => drawCane(cr, cw, ch, flip)), x: Math.random() * w, y: -h * (i + Math.random()) / CANES - ch, t: Math.random() * 10,
                    vy: 48 + ch * 0.9 + Math.random() * 14, sway: 10 + Math.random() * 12, freq: 0.5 + Math.random() * 0.4, tilt: 14 + Math.random() * 16, lean: Math.random() * 30 - 15});
            }
        }
        this.setWindows([]);
    }

    /** rects: {x, y, w, h, dock} from the lowest to the highest. */
    setWindows(rects) {
        const out = [{key: 'ground', y: this.h, x: 0, w: this.w, cap: GROUND, chance: 1, drape: false, above: []}];
        const good = rects.map(r => ({...r, ...cleanRect(r.x, r.y, r.w, r.h) ?? {w: 0}})).filter(r => r.w >= 40 && r.h >= 20).slice(-60);
        good.forEach((r, i) => {
            const drape = r.y < 5, inset = r.dock ? 4 : 9;
            out.push({key: `w${r.id ?? i}`, x: r.x + inset, w: r.w - 2 * inset, y: Math.max(0, r.y), cap: drape ? HANG : DRIFT, chance: drape ? 0.1 : 0.35, drape, above: good.slice(i + 1)});
        });
        out[0].above = good.filter(r => r.dock);
        this.surfaces = out.filter(s => s.w >= STEP * 4);
        const seen = new Set();
        for (const s of this.surfaces) {
            seen.add(s.key);
            let p = this.piles.get(s.key);
            if (!p)
                this.piles.set(s.key, p = {pile: new Pile(s.w, s.drape), s: null, mask: null, art: null});
            p.s = s;
            p.art = null;
            p.pile.drape = s.drape;
            p.pile.resize(s.w);
            p.mask = Uint8Array.from({length: p.pile.columns}, (_v, c) => (this._covered(s, s.x + (c + 0.5) * STEP) ? 1 : 0));
        }
        for (const key of [...this.piles.keys()]) {
            if (!seen.has(key))
                this.piles.delete(key);
        }
        // He stands at the bottom right, on a panel that lies along the bottom there.
        const mw = Math.round(SNOWMAN * GRID_W / GRID_H), x = this.w - mw - 28;
        const under = good.filter(r => r.dock && r.x < x + mw && r.x + r.w > x && r.y > this.h * 0.6 && r.h < this.h * 0.3);
        this.stand = {x, w: mw, y: Math.min(this.h, ...under.map(r => r.y + 1)) - SNOWMAN};
    }

    _covered(s, x) {
        const y = s.drape ? s.y + 1 : s.y - 1;
        return s.above.some(r => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
    }

    /** Seconds in which nothing falls. */
    rest() {
        return Math.max(0, this.restUntil - seconds());
    }

    _flurry(dt) {
        if (this.restUntil) {
            if (this.rest() > 0)
                return false;
            this.restUntil = this.fell = 0;
            for (const f of this.flakes)
                Object.assign(f, {x: Math.random() * this.w, y: -f.size - Math.random() * this.h * 0.8});
            for (const c of this.canes)
                Object.assign(c, {x: Math.random() * this.w, y: -c.h * 1.5 - Math.random() * this.h});
        }
        this.fell += dt;
        this.air = Math.min(1, Math.max(0, (FALLS_S - this.fell) / FADE_S));
        if (this.air > 0)
            return true;
        this.restUntil = seconds() + REST_S;
        return false;
    }

    step(dt) {
        if (this.saving && !this._flurry(dt))
            return;
        this.t += dt;
        for (const f of this.flakes) {
            const drift = Math.sin(this.t * f.freq + f.phase) * f.sway + WIND * 70 * (0.4 + f.size / 5);
            const x = (f.x + drift * dt + this.w) % this.w, y = f.y + f.vy * dt;
            const hit = this.surfaces.find(s => f.y < s.y && y >= s.y && x >= s.x && x < s.x + s.w && Math.random() < s.chance && !this._covered(s, x));
            if (hit)
                this.piles.get(hit.key)?.pile.land(x - hit.x, f.size, hit.cap);
            if (hit || y > this.h)
                Object.assign(f, {x: Math.random() * this.w, y: -f.size - Math.random() * 80});
            else
                Object.assign(f, {x, y});
            this.tiles.add(f.x - 1, f.y - 1, f.size + 2, f.size + 2);
        }
        for (const c of this.canes) {
            c.t += dt;
            const swing = Math.sin(c.t * c.freq * 2);
            c.y += c.vy * dt;
            c.x += (swing * c.sway + WIND * 35) * dt;
            c.turn = (c.lean + swing * c.tilt) * Math.PI / 180;
            if (c.y > this.h + c.h)
                Object.assign(c, {x: Math.random() * this.w, y: -c.h * 1.5 - Math.random() * this.h * 0.6});
            this.tiles.add(c.x - c.h, c.y - c.h, c.h * 3, c.h * 3);
        }
        if (this.t >= this.nextGrow) {
            this.nextGrow = this.t + 0.5;
            for (const p of this.piles.values()) {
                const {pile, s} = p;
                pile.grow(0.5, s.cap);
                p.art = null;
                this.tiles.add(s.x, s.drape ? s.y : s.y - s.cap - 3, s.w, s.cap + 4);
            }
            this.age = Math.min(BUILD_SECONDS, this.age + 0.5);
            const m = this.stand;
            if (m && this.age - this.manDrawn >= (this.age > BUILD_SECONDS * 0.8 ? 0.5 : 1)) {
                this.manDrawn = this.age;
                this.man = picture(m.w, SNOWMAN, cr => drawSnowman(cr, m.w, SNOWMAN, this.age / BUILD_SECONDS));
            }
            if (m)
                this.tiles.add(m.x, m.y, m.w, SNOWMAN);
        }
    }

    draw(cr) {
        if (this.man)
            paintAt(cr, this.man, this.stand.x, this.stand.y);
        for (const p of this.piles.values())
            this._pile(cr, p);
        if (this.air <= 0)
            return;
        for (const f of this.flakes)
            paintAt(cr, f.art, f.x - 1, f.y - 1, this.air);
        for (const c of this.canes) {
            cr.save();
            cr.translate(c.x + c.w / 2, c.y + c.h / 2);
            cr.rotate(c.turn ?? 0);
            paintAt(cr, c.s, -c.w / 2, -c.h / 2, this.air);
            cr.restore();
        }
    }

    /** Painted again when it grew, twice a second, and not for every frame. */
    _pile(cr, p) {
        const {s} = p, H = s.cap + 3;
        p.art ??= picture(s.w, H, c => this._paintPile(c, p, H));
        paintAt(cr, p.art, s.x, s.drape ? s.y : s.y + 1 - H);
    }

    _paintPile(cr, {pile, s, mask}, H) {
        const hs = pile.outline(mask, s.cap);
        if (s.drape) {      // the same drawing upside down: the snow hangs from the edge
            cr.translate(0, H);
            cr.scale(1, -1);
        }
        const fill = new Cairo.LinearGradient(0, H, 0, H - s.cap), [base, crest] = s.drape ? [1, 0] : [0, 1];
        fill.addColorStopRGBA(base, 0.74, 0.84, 0.96, 0.97);
        fill.addColorStopRGBA(0.5, 0.93, 0.97, 1, 0.98);
        fill.addColorStopRGBA(crest, 1, 1, 1, 1);
        for (const [from, to] of segments(hs, 0.4)) {
            cr.newPath();
            cr.moveTo(from * STEP, H);
            let px = from * STEP, py = H;
            for (let k = from; k <= to; k++) {
                const x = k < to ? (k + 0.5) * STEP : to * STEP, y = k < to ? H - hs[k] : H, mid = (px + x) / 2;
                cr.curveTo(mid, py, mid, y, x, y);
                [px, py] = [x, y];
            }
            cr.setSource(fill);
            cr.fillPreserve();
            cr.setSourceRGBA(0.45, 0.6, 0.8, 0.45);
            cr.setLineWidth(0.8);
            cr.stroke();
        }
    }
}

// ------------------------------------------------------------- fireworks
const BOX = 74;

export class FireworksScene {
    constructor() {
        this.tiles = new Tiles();
        this.show = new Show();
        this.stars = new Map();
        this.burnt = 0;
        this.second = 0;
        this.spit = 0;
        this.box = null;
        this.stand = null;
        this.w = this.h = 0;
    }

    configure({colors, amount} = {}) {
        this.show.configure({colors, size: 1, perMinute: (this.saving ? 2 : 8) * (amount > 0 ? Math.min(7, amount) : 1)});
        this.stars.clear();
        this._paintBox();
    }

    resize(w, h) {
        [this.w, this.h] = [w, h];
        this.show.resize(w, h);
        this.setWindows([]);
        this._paintBox();
    }

    setWindows(rects) {
        const w = Math.round(BOX * BOX_W / BOX_H), x = this.w - w - 26;
        const under = rects.filter(r => r.dock && r.x < x + w && r.x + r.w > x && r.y > this.h * 0.6 && r.h < this.h * 0.3);
        const y = Math.min(this.h, ...under.map(r => r.y + 1)) - BOX;
        if (this.stand)
            this.tiles.add(this.stand.x - 4, this.stand.y - 4, w + 8, BOX + 8);
        this.stand = {x, y, w};
        this.tiles.add(x - 4, y - 4, w + 8, BOX + 8);
        this.show.setEdges(visibleEdges(rects));
    }

    _paintBox() {
        if (!this.stand)
            return;
        const {x, y, w} = this.stand;
        this.box = picture(w, BOX, cr => drawBox(cr, w, BOX, Math.min(1, this.burnt / FUSE_SECONDS), this.show.colors));
        this.tiles.add(x, y, w, BOX);
    }

    /** Seconds for which nothing will move. */
    rest() {
        return this.show.idle ? Math.min(1, this.show.rest) : 0;
    }

    /** Once a second: the fuse, and the clock on New Year's Eve. */
    tick(seconds, date) {
        this.burnt += Math.min(5, seconds);
        const {x, y, w} = this.stand;
        if (this.burnt >= FUSE_SECONDS) {
            this.burnt = 0;
            this.show.volley(x + MUZZLE[0] * w, y + MUZZLE[1] * BOX);
        } else if (++this.spit % 3 === 0) {
            const [fx, fy] = fuseEnd(this.burnt / FUSE_SECONDS);
            this.show.spit(x + fx * w, y + fy * BOX, 3);
        }
        this._paintBox();
        this.show.clock(date);
    }

    get hurry() {
        return nearMidnight(new Date());
    }

    step(dt) {
        this.show.step(dt);
        for (const s of this.show.stars) {
            if (s.on) {
                const r = 12 + Math.min(120, Math.hypot(s.vx, s.vy) * s.tail);
                this.tiles.add(s.x - r, s.y - r, 2 * r, 2 * r);
            }
        }
    }

    /** A picture from its pixels, once per colour. */
    _star(color, paint, w, h) {
        const key = paint.name + color;
        let s = this.stars.get(key);
        if (!s) {
            const data = paint(color);
            s = picture(w, h, cr => {
                for (let i = 0; i < w * h; i++) {
                    const [r, g, b, a] = data.subarray(i * 4, i * 4 + 4);
                    if (a > 0) {
                        cr.rectangle(i % w, Math.floor(i / w), 1, 1);
                        cr.setSourceRGBA(r / a, g / a, b / a, a / 255);
                        cr.fill();
                    }
                }
            });
            this.stars.set(key, s);
        }
        return s;
    }

    draw(cr) {
        if (this.box)
            paintAt(cr, this.box, this.stand.x, this.stand.y);
        for (const s of this.show.stars) {
            if (!s.on)
                continue;
            const [size, thick, long] = shape(s), alpha = Show.alpha(s) * 0.9;
            cr.save();
            cr.translate(s.x, s.y);
            if (long > 0) {
                cr.save();
                cr.rotate(Math.atan2(s.vy, s.vx));
                cr.scale(long, thick);
                cr.setSourceSurface(this._star(s.color, tail, TAIL_W, TAIL_H), -TAIL_W, -TAIL_H / 2);
                cr.paintWithAlpha(alpha);
                cr.restore();
            }
            cr.scale(size, size);
            cr.setSourceSurface(this._star(s.color, dot, DOT, DOT), -DOT / 2, -DOT / 2);
            cr.paintWithAlpha(alpha);
            cr.restore();
        }
    }
}
