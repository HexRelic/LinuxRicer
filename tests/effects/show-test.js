// SPDX-License-Identifier: GPL-3.0-or-later
// gjs -m tests/effects/show-test.js [box.png]: the fireworks without a screen.
import Cairo from 'cairo';
import GLib from 'gi://GLib';
import System from 'system';

const root = GLib.path_get_dirname(GLib.path_get_dirname(GLib.path_get_dirname(GLib.filename_from_uri(import.meta.url)[0])));
const dir = `file://${root}/linuxricer/data/effects/new-year-fireworks@localhost`;
const {COLORS, FUSE_SECONDS, MAX_STARS, Show, cleanColors, moment, nearMidnight, numberPoints, visibleEdges} = await import(`${dir}/show.js`);
const {BOX_H, BOX_W, DOT, GLOW, TAIL_H, TAIL_W, dot, drawBox, fuseEnd, shape, softLight, tail} = await import(`${dir}/art.js`);

let failed = 0;
const check = (name, ok, got = '') => {
    if (!ok) {
        failed++;
        print(`FAILED ${name} ${got}`);
    }
};
function dice(seed) {
    let a = seed;
    return () => {
        a = (a + 0x6D2B79F5) | 0;
        let t = Math.imul(a ^ (a >>> 15), 1 | a);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}
const sane = show => show.stars.every(s => !s.on || [s.x, s.y, s.vx, s.vy, s.size, s.life].every(Number.isFinite) && Show.alpha(s) >= 0 && Show.alpha(s) <= 1);

// Ten minutes of a busy sky: never more stars than there is room for, and the count is right.
for (const seed of [1, 2, 3]) {
    const show = new Show(dice(seed));
    show.resize(1920, 1080);
    show.configure({perMinute: 60, size: 2});
    show.setEdges(visibleEdges([{x: 300, y: 500, w: 900, h: 500}, {x: 100, y: 900, w: 1700, h: 100}]));
    let most = 0;
    for (let i = 0; i < 18000; i++) {
        show.step(1 / 30);
        most = Math.max(most, show.burning);
        if (i % 50 === 0) {
            check('sane', sane(show));
            check('count', show.burning === show.stars.filter(s => s.on).length);
        }
    }
    check('busy', most > 60 && most <= MAX_STARS, most);
}

// Quiet times: between two shells nothing burns, so nobody has to draw.
{
    const show = new Show(dice(9));
    show.resize(1920, 1080);
    let idle = 0;
    for (let i = 0; i < 9000; i++) {
        show.step(1 / 30);
        idle += show.idle ? 1 : 0;
    }
    check('rests', idle > 9000 * 0.3, idle);
    show.configure({perMinute: 0});
    for (let i = 0; i < 300; i++)
        show.step(1 / 30);
    check('off', show.idle && show.rest > 600, show.rest);
    show.sleep(NaN);
    show.sleep(1e12);
    check('sleep', Number.isFinite(show.t));
}

// Every kind opens where the rocket was, and all of it goes out again.
for (const kind of ['peony', 'chrysanthemum', 'willow', 'ring', 'palm', 'crossette', 'heart', 'star', 'nonsense']) {
    const show = new Show(dice(4));
    show.resize(1600, 900);
    show.configure({perMinute: 0});
    show.launch({x: 800, top: 300, kind});
    let far = 0, burst = 0;
    for (let i = 0; i < 240; i++) {
        show.step(1 / 30);
        burst = Math.max(burst, show.burning);
        for (const s of show.stars)
            far = Math.max(far, s.on && i > 50 ? Math.abs(s.x - 800) : 0);
    }
    check(`${kind} opens`, burst >= 11, burst);
    check(`${kind} stays near`, far > 40 && far < 420, far);
    check(`${kind} goes out`, show.idle, show.burning);
}

// Broken input: sizes, colours and edges can be anything.
{
    const show = new Show(dice(5));
    for (const bad of [NaN, Infinity, -5, 0, undefined]) {
        show.resize(bad, bad);
        show.configure({size: bad, perMinute: bad, colors: bad});
        show.setEdges([{x: bad, y: bad, w: bad}]);
        show.launch({x: bad, from: bad, top: bad, lean: bad});
        show.volley(bad, bad);
        show.step(bad);
        for (let i = 0; i < 60; i++)
            show.step(0.1);
        check(`survives ${bad}`, sane(show) && Number.isFinite(show.t));
    }
    show.resize(1000, 800);
    show.launch({x: NaN, from: NaN, top: NaN, lean: NaN});
    show.volley(NaN, NaN);
    for (let i = 0; i < 90; i++) {
        show.step(1 / 30);
        check('no NaN in the sky', sane(show));
    }
    check('colours', JSON.stringify(cleanColors(['red', '#12345', 7, null])) === JSON.stringify(COLORS));
    check('colours kept', JSON.stringify(cleanColors(['#ABCDEF', 'x'])) === '["#ABCDEF"]');
}

// Sparks bounce on the top of a window, and not where another window lies in front of it.
{
    const e = visibleEdges([{x: 0, y: 100, w: 500, h: 300}, {x: 100, y: 50, w: 200, h: 200}, {x: 400, y: 100, w: 50, h: 20}]);
    check('edges', JSON.stringify(e) === JSON.stringify([{x: 0, w: 100, y: 100}, {x: 300, w: 100, y: 100}, {x: 450, w: 50, y: 100},
        {x: 100, w: 200, y: 50}, {x: 400, w: 50, y: 100}]), JSON.stringify(e));
    check('many edges', visibleEdges(Array.from({length: 500}, (_v, i) => ({x: i, y: i, w: 400, h: 400}))).length <= 64);
    const show = new Show(dice(6));
    show.resize(1000, 800);
    show.configure({perMinute: 0});
    show.setEdges([{x: 0, w: 1000, y: 400}]);
    show.launch({x: 500, top: 330, kind: 'willow'});
    let bounced = 0, through = 0;
    for (let i = 0; i < 200; i++) {
        const above = show.stars.filter(s => s.on && s.bounce && s.y < 400 && s.vy > 0);
        show.step(1 / 30);
        bounced += above.filter(s => s.on && !s.bounce && s.vy < 0).length;
        through += above.filter(s => s.on && s.y >= 400).length;
    }
    check('bounce', bounced > 5 && through === 0, `${bounced} ${through}`);
}

// The night itself.
{
    const at = (...a) => moment(new Date(...a));
    check('count', at(2026, 11, 31, 23, 59, 50)?.count === 10 && at(2026, 11, 31, 23, 59, 59)?.count === 1);
    check('year', at(2027, 0, 1, 0, 0, 0)?.year === 2027 && at(2027, 0, 1, 0, 1, 29)?.second === 89);
    check('else', at(2026, 11, 31, 23, 59, 49) === null && at(2027, 0, 1, 0, 1, 30) === null &&
        at(2026, 11, 30, 23, 59, 55) === null && at(2027, 1, 1, 0, 0, 0) === null);
    check('awake', nearMidnight(new Date(2026, 11, 31, 23, 58, 0)) && !nearMidnight(new Date(2026, 11, 31, 23, 57, 59)));
    const show = new Show(dice(7));
    show.resize(1920, 1080);
    show.configure({perMinute: 0});
    const t0 = new Date(2026, 11, 31, 23, 59, 45).getTime();
    const seen = [];
    let most = 0;
    for (let i = 0; i < 130 * 30; i++) {
        if (i % 30 === 0) {
            const before = show.burning;
            show.clock(new Date(t0 + i / 30 * 1000));
            if (show.burning > before)
                seen.push(i / 30);
            check('sane night', sane(show));
        }
        show.step(1 / 30);
        most = Math.max(most, show.burning);
    }
    check('ten numbers and a year', JSON.stringify(seen) === '[5,6,7,8,9,10,11,12,13,14,15]', JSON.stringify(seen));
    check('finale', most > 200, most);
    check('peace', show.idle, show.burning);
    check('digits', numberPoints('2027', 160).every(([x, y]) => Math.abs(x) < 300 && Math.abs(y) <= 90) && numberPoints('x y').length === 0);
}

// Drawings.
{
    check('fuse', FUSE_SECONDS === 180 && [NaN, -1, 0, 0.5, 1, 7].every(v => fuseEnd(v).every(q => q >= 0 && q <= 1)));
    check('pictures', dot('#ffd45e').length === DOT * DOT * 4 && tail('nonsense').length === TAIL_W * TAIL_H * 4 && softLight('x').length === GLOW * GLOW * 4);
    check('a tail only when it is fast', shape({size: 2.4, vx: 0, vy: 1, tail: 0.1})[2] === 0 && shape({size: 2.4, vx: 300, vy: 0, tail: 0.1})[2] > 0);
    const s = new Cairo.ImageSurface(Cairo.Format.ARGB32, BOX_W * 4, BOX_H * 4 * 3);
    [0.02, 0.55, 1].forEach((b, i) => {
        const cr = new Cairo.Context(s);
        cr.translate(0, i * BOX_H * 4);
        drawBox(cr, BOX_W * 4, BOX_H * 4, b, COLORS);
        cr.$dispose();
    });
    if (ARGV[0])
        s.writeToPNG(ARGV[0]);
}
print(failed ? `${failed} checks failed` : 'ok: show');
System.exit(failed ? 1 : 0);
