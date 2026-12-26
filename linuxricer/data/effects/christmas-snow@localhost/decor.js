// SPDX-License-Identifier: GPL-3.0-or-later
// Drawings of the candy cane and the snowman. Only needs Cairo, no GNOME Shell imports, so
// tests can render them to an image. Everything is drawn here: no picture files are shipped.

import Cairo from 'cairo';

const TAU = Math.PI * 2;
const clamp01 = v => (v > 0 ? Math.min(1, v) : 0);     // NaN becomes 0
const smooth = v => v * v * (3 - 2 * v);

// ---- candy cane ---------------------------------------------------------

/** Width of a cane for its height, in px. */
export const caneWidth = height => Math.ceil(height * 0.62);

/** A cane with its hook to the left (or right), filling w x h px. */
export function drawCane(cr, w, h, flip = false) {
    const line = h * 0.17;
    const pad = line / 2 + 1;
    const r = (w - 2 * pad) / 2;
    if (!(r > 0))
        return;
    if (flip) {
        cr.translate(w, 0);
        cr.scale(-1, 1);
    }
    const trace = () => {
        cr.newPath();
        cr.moveTo(w - pad, h - pad);
        cr.lineTo(w - pad, pad + r);
        cr.arcNegative(w - pad - r, pad + r, r, 0, Math.PI);
        cr.lineTo(pad, pad + r + line * 0.5);
    };
    cr.setLineCap(Cairo.LineCap.ROUND);

    trace();
    cr.setSourceRGBA(1, 1, 1, 1);
    cr.setLineWidth(line);
    cr.stroke();

    // Red bands, only where there already is cane.
    cr.setOperator(Cairo.Operator.ATOP);
    cr.setSourceRGBA(0.84, 0.09, 0.15, 1);
    cr.setLineWidth(line * 0.52);
    const gap = line * 1.2;
    for (let i = -1; i < 12; i++) {
        const y = i * gap;
        cr.moveTo(-2, y);
        cr.lineTo(w + 2, y - w * 0.7);
        cr.stroke();
    }
    // Roundness: a light streak on one side of the stem.
    cr.setSourceRGBA(1, 1, 1, 0.45);
    cr.setLineWidth(line * 0.16);
    cr.moveTo(w - pad - line * 0.2, h - pad);
    cr.lineTo(w - pad - line * 0.2, pad + r);
    cr.stroke();

    // A thin dark rim behind it, so it stands out on white windows.
    cr.setOperator(Cairo.Operator.DEST_OVER);
    trace();
    cr.setSourceRGBA(0.45, 0.08, 0.12, 0.55);
    cr.setLineWidth(line + 1.2);
    cr.stroke();
    cr.setOperator(Cairo.Operator.OVER);
}

// ---- snowman ------------------------------------------------------------

/** The snowman is designed on a grid this big and scaled to its real size. */
export const GRID_W = 104;
export const GRID_H = 128;

/** When each part is built: from, to, as shares of the whole build. */
const STAGES = {
    bottom: [0, 0.36],
    middle: [0.3, 0.6],
    head: [0.55, 0.78],
    arms: [0.8, 0.83],
    buttons: [0.83, 0.86],
    face: [0.86, 0.89],
    nose: [0.89, 0.92],
    scarf: [0.92, 0.96],
    hat: [0.96, 1],
};

/** How far each part is at `progress` (0..1): 0 not there yet, 1 finished. */
export function snowmanStages(progress) {
    const p = clamp01(progress);
    const out = {};
    for (const [name, [from, to]] of Object.entries(STAGES))
        out[name] = smooth(clamp01((p - from) / (to - from)));
    return out;
}

function ball(cr, x, y, r) {
    if (r < 0.5)
        return;
    const light = new Cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.05);
    light.addColorStopRGBA(0, 1, 1, 1, 1);
    light.addColorStopRGBA(0.6, 0.94, 0.97, 1, 1);
    light.addColorStopRGBA(1, 0.72, 0.82, 0.95, 1);
    cr.newPath();
    cr.arc(x, y, r, 0, TAU);
    cr.setSource(light);
    cr.fillPreserve();
    cr.setSourceRGBA(0.42, 0.56, 0.76, 0.6);
    cr.setLineWidth(0.9);
    cr.stroke();
}

function dot(cr, x, y, r) {
    cr.newPath();
    cr.arc(x, y, r, 0, TAU);
    cr.fill();
}

function arm(cr, x, y, side, grown) {
    const end = [x + side * 21 * grown, y - 13 * grown];
    cr.newPath();
    cr.moveTo(x, y);
    cr.lineTo(...end);
    if (grown > 0.7) {
        cr.moveTo(x + side * 15, y - 9.3);
        cr.lineTo(x + side * 16.5, y - 16);
        cr.moveTo(x + side * 17, y - 10.5);
        cr.lineTo(x + side * 23, y - 9.5);
    }
    cr.stroke();
}

/** Draw into w x h px. He stands on the bottom edge and looks to the left. */
export function drawSnowman(cr, w, h, progress) {
    const s = snowmanStages(progress);
    cr.scale(w / GRID_W, h / GRID_H);
    cr.setLineCap(Cairo.LineCap.ROUND);
    cr.setLineJoin(Cairo.LineJoin.ROUND);

    const x = GRID_W / 2;
    const ground = GRID_H - 3;
    const r1 = 27 * s.bottom, r2 = 19.5 * s.middle, r3 = 13.5 * s.head;
    const y1 = ground - r1 * 0.9;
    const y2 = y1 - r1 * 0.78 - r2 * 0.62;
    const y3 = y2 - r2 * 0.78 - r3 * 0.66;

    // The snow he is built from, heaped around his feet.
    const heap = 12 + 26 * s.bottom;
    cr.save();
    cr.translate(x, GRID_H);
    cr.scale(1, 0.2);
    cr.newPath();
    cr.arc(0, 0, heap, Math.PI, TAU);
    cr.restore();
    cr.setSourceRGBA(0.93, 0.97, 1, 1);
    cr.fillPreserve();
    cr.setSourceRGBA(0.42, 0.56, 0.76, 0.45);
    cr.setLineWidth(0.8);
    cr.stroke();

    if (s.arms > 0) {
        cr.setSourceRGBA(0.56, 0.39, 0.25, 1);
        cr.setLineWidth(2.4);
        arm(cr, x - r2 * 0.85, y2 - 3, -1, s.arms);
        arm(cr, x + r2 * 0.85, y2 - 3, 1, s.arms);
    }
    ball(cr, x, y1, r1);
    ball(cr, x, y2, r2);
    ball(cr, x, y3, r3);

    cr.setSourceRGBA(0.13, 0.14, 0.17, 1);
    if (s.buttons > 0) {
        for (const dy of [-5, 2.5, 10])
            dot(cr, x - 2, y2 + dy, 1.7 * s.buttons);
    }
    if (s.face > 0) {
        dot(cr, x - 6.4, y3 - 3.2, 1.7 * s.face);
        dot(cr, x + 2.6, y3 - 3.2, 1.7 * s.face);
        for (const [dx, dy] of [[-7.6, 4.2], [-5, 6.2], [-2, 7], [1, 6.4], [3.6, 4.6]])
            dot(cr, x + dx, y3 + dy, 0.95 * s.face);
    }
    if (s.nose > 0) {
        cr.newPath();
        cr.moveTo(x - 1.6, y3 - 1.4);
        cr.lineTo(x - 1.6 - 12 * s.nose, y3 + 1.6);
        cr.lineTo(x - 1.2, y3 + 2.4);
        cr.closePath();
        cr.setSourceRGBA(0.95, 0.49, 0.12, 1);
        cr.fillPreserve();
        cr.setSourceRGBA(0.62, 0.28, 0.05, 0.7);
        cr.setLineWidth(0.6);
        cr.stroke();
    }
    if (s.scarf > 0) {
        const y = y3 + r3 * 0.86;
        const side = 11.5 * s.scarf;
        const strap = () => {
            cr.newPath();
            cr.moveTo(x - side, y - 1);
            cr.curveTo(x - side / 2, y + 4, x + side / 2, y + 4, x + side, y - 1);
            cr.moveTo(x + side * 0.55, y + 2);
            cr.lineTo(x + side * 0.75, y + 2 + 14 * s.scarf);
        };
        strap();
        cr.setSourceRGBA(0.5, 0.04, 0.09, 1);
        cr.setLineWidth(6.4);
        cr.stroke();
        strap();
        cr.setSourceRGBA(0.82, 0.11, 0.17, 1);
        cr.setLineWidth(5);
        cr.stroke();
    }
    if (s.hat > 0) {
        // Drops onto his head from a little above.
        const y = y3 - r3 * 0.72 - 9 * (1 - s.hat);
        cr.save();
        cr.translate(x, y);
        cr.rotate(0.1);
        const box = (left, top, width, height, [r, g, b]) => {
            cr.newPath();
            cr.rectangle(left, top, width, height);
            cr.setSourceRGBA(r, g, b, s.hat);
            cr.fill();
        };
        box(-9, -17, 18, 17, [0.16, 0.17, 0.21]);
        box(-9, -5.5, 18, 4, [0.78, 0.1, 0.16]);
        box(-14.5, -1.8, 29, 3.4, [0.12, 0.13, 0.16]);
        box(-7.4, -15.6, 2, 9, [0.3, 0.32, 0.38]);
        cr.restore();
    }
}
