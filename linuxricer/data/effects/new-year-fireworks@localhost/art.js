// SPDX-License-Identifier: GPL-3.0-or-later
// Drawings of the box of fireworks with its fuse, and of a star. Only needs Cairo, no GNOME
// Shell imports. Everything is drawn here: no picture files are shipped.

import Cairo from 'cairo';

const TAU = Math.PI * 2;
const clamp01 = v => (v > 0 ? Math.min(1, v) : 0);     // NaN becomes 0

export function rgb(hex) {
    const n = parseInt(String(hex).slice(1), 16);
    return Number.isFinite(n) ? [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255] : [1, 1, 1];
}

// ---- the box -------------------------------------------------------------

/** The box is designed on a grid this big and scaled to its real size. */
export const BOX_W = 150;
export const BOX_H = 74;
const LEFT = 92, TOP = 26, RIGHT = 144, GROUND = 72;

// The fuse lies on the ground, makes a loop and climbs into the box. Points at even distances.
const FUSE = (() => {
    const curves = [[4, 70, 26, 60, 34, 74, 50, 69], [50, 69, 70, 63, 62, 46, 53, 53], [53, 53, 44, 61, 70, 74, 80, 62], [80, 62, 86, 55, 86, 44, 93, 44]];
    const out = [];
    for (const [x0, y0, x1, y1, x2, y2, x3, y3] of curves) {
        for (let i = 0; i < 16; i++) {
            const t = i / 16, u = 1 - t;
            out.push([u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3,
                u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3]);
        }
    }
    return [...out, [93, 44]];
})();

/** Where the fuse burns at `burnt` (0..1), as shares of the drawing's width and height. */
export function fuseEnd(burnt) {
    const p = clamp01(burnt) * (FUSE.length - 1), i = Math.min(FUSE.length - 2, Math.floor(p));
    const [a, b] = [FUSE[i], FUSE[i + 1]], f = p - i;
    return [(a[0] + (b[0] - a[0]) * f) / BOX_W, (a[1] + (b[1] - a[1]) * f) / BOX_H];
}

/** Where the shots leave the box, as shares of its width and height. */
export const MUZZLE = [(LEFT + RIGHT) / 2 / BOX_W, (TOP - 4) / BOX_H];

/** Draw into w x h px. It stands on the bottom edge. */
export function drawBox(cr, w, h, burnt, colors) {
    const [gold, main, ...more] = colors.map(rgb);
    const paper = main ?? gold;
    const third = more[2] ?? more[0] ?? gold;
    cr.scale(w / BOX_W, h / BOX_H);
    cr.setLineCap(Cairo.LineCap.ROUND);
    cr.setLineJoin(Cairo.LineJoin.ROUND);

    // The fuse: ash where it burnt, cord where it will.
    const at = clamp01(burnt) * (FUSE.length - 1);
    const line = (from, to, [r, g, b, a], width) => {
        cr.newPath();
        for (let i = Math.max(0, Math.floor(from)); i <= Math.min(FUSE.length - 1, Math.ceil(to)); i++)
            cr.lineTo(...FUSE[i]);
        cr.setSourceRGBA(r, g, b, a);
        cr.setLineWidth(width);
        cr.stroke();
    };
    line(0, at, [0.4, 0.4, 0.44, 0.35], 1.4);
    if (burnt < 1) {
        line(at, FUSE.length, [0.1, 0.09, 0.12, 0.8], 3.6);
        line(at, FUSE.length, [0.93, 0.9, 0.8, 1], 2.2);
        const [x, y] = fuseEnd(burnt).map((v, i) => v * (i ? BOX_H : BOX_W));
        const glow = new Cairo.RadialGradient(x, y, 0, x, y, 9);
        glow.addColorStopRGBA(0, 1, 1, 0.92, 1);
        glow.addColorStopRGBA(0.25, gold[0], gold[1], gold[2], 0.9);
        glow.addColorStopRGBA(1, gold[0], gold[1], gold[2], 0);
        cr.setSource(glow);
        cr.newPath();
        cr.arc(x, y, 9, 0, TAU);
        cr.fill();
    }

    // Three tubes at the back, then the box in its paper.
    for (const x of [LEFT + 9, (LEFT + RIGHT) / 2, RIGHT - 9]) {
        cr.newPath();
        cr.rectangle(x - 7, TOP - 7, 14, 14);
        cr.setSourceRGBA(0.62, 0.47, 0.32, 1);
        cr.fillPreserve();
        cr.setSourceRGBA(0.2, 0.13, 0.1, 0.9);
        cr.setLineWidth(1.4);
        cr.stroke();
        cr.save();
        cr.translate(x, TOP - 7);
        cr.scale(1, 0.32);
        cr.newPath();
        cr.arc(0, 0, 7, 0, TAU);
        cr.restore();
        cr.setSourceRGBA(0.16, 0.11, 0.1, 1);
        cr.fillPreserve();
        cr.setSourceRGBA(0.78, 0.62, 0.44, 1);
        cr.setLineWidth(1.2);
        cr.stroke();
    }
    const face = new Cairo.LinearGradient(LEFT, 0, RIGHT, 0);
    face.addColorStopRGBA(0, paper[0], paper[1], paper[2], 1);
    face.addColorStopRGBA(1, paper[0] * 0.68, paper[1] * 0.68, paper[2] * 0.68, 1);
    cr.newPath();
    cr.rectangle(LEFT, TOP, RIGHT - LEFT, GROUND - TOP);
    cr.setSource(face);
    cr.fillPreserve();
    cr.save();
    cr.clip();
    cr.setSourceRGBA(gold[0], gold[1], gold[2], 1);
    cr.rectangle(LEFT, TOP + 5, RIGHT - LEFT, 3);
    cr.rectangle(LEFT, GROUND - 8, RIGHT - LEFT, 3);
    cr.fill();
    // A shell that opens, as every label has it.
    const [cx, cy] = [(LEFT + RIGHT) / 2, (TOP + GROUND) / 2];
    for (let ring = 0; ring < 2; ring++) {
        const n = ring ? 8 : 16, [r, g, b] = ring ? third : [1, 1, 1];
        cr.setSourceRGBA(r, g, b, 0.95);
        cr.setLineWidth(ring ? 2 : 1.4);
        for (let i = 0; i < n; i++) {
            const a = i / n * TAU + ring * 0.2, reach = ring ? 6.5 : 12;
            cr.moveTo(cx + Math.cos(a) * reach * 0.45, cy + Math.sin(a) * reach * 0.45);
            cr.lineTo(cx + Math.cos(a) * reach, cy + Math.sin(a) * reach);
            cr.stroke();
        }
    }
    cr.restore();
    cr.newPath();
    cr.rectangle(LEFT, TOP, RIGHT - LEFT, GROUND - TOP);
    cr.setSourceRGBA(0.1, 0.07, 0.12, 0.85);
    cr.setLineWidth(1.6);
    cr.stroke();
}

// ---- a star -------------------------------------------------------------

/** Pictures of a star and of its tail. The tail ends at the right, where the star is. */
export const DOT = 24;
export const TAIL_W = 64;
export const TAIL_H = 12;

/** Premultiplied RGBA from paint(x, y) => [alpha, how white, how dark]. */
function pixels(w, h, hex, paint) {
    const color = rgb(hex), data = new Uint8Array(w * h * 4);
    for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
            const [a, white, dark] = paint(x, y), i = (y * w + x) * 4;
            color.forEach((c, k) => {
                const shade = c * (1 - dark);
                data[i + k] = 255 * a * (shade + (1 - shade) * white);
            });
            data[i + 3] = 255 * a;
        }
    }
    return data;
}

/** A white heart in its colour, with a darker rim, so that it can be seen on a white window too. */
export function dot(hex) {
    const c = (DOT - 1) / 2;
    return pixels(DOT, DOT, hex, (x, y) => {
        const r = Math.hypot(x - c, y - c) / c;
        return [clamp01((1 - r) * 2.2) ** 1.3, clamp01(1 - r * 2.1), 0.3 * clamp01((r - 0.35) * 2)];
    });
}

export function tail(hex) {
    const c = (TAIL_H - 1) / 2;
    return pixels(TAIL_W, TAIL_H, hex, (x, y) => {
        const along = (x + 1) / TAIL_W, across = Math.abs(y - c) / c / (0.2 + 0.8 * along);
        return [clamp01(1 - across) * along ** 1.8 * 0.95, 0.35 * clamp01(1 - across * 2.5) * along ** 3, 0.12];
    });
}

/** How a star is drawn: the scale of its dot, and of its tail across and along (0: it is too slow for one). */
export function shape(s) {
    const size = s.size / 5.2, long = Math.min(130, Math.hypot(s.vx, s.vy) * s.tail);
    return [size, s.size * 0.26, long > s.size * 1.8 ? long / TAIL_W : 0];
}

export const GLOW = 64;

/** Premultiplied RGBA of a soft round light. */
export function softLight(hex) {
    const [r, g, b] = rgb(hex);
    const data = new Uint8Array(GLOW * GLOW * 4), c = (GLOW - 1) / 2;
    for (let y = 0; y < GLOW; y++) {
        for (let x = 0; x < GLOW; x++) {
            const a = Math.max(0, 1 - Math.hypot(x - c, y - c) / c) ** 2;
            data.set([255 * a * r, 255 * a * g, 255 * a * b, 255 * a], (y * GLOW + x) * 4);
        }
    }
    return data;
}
