// SPDX-License-Identifier: GPL-3.0-or-later
// gjs -m tests/effects/flurry-test.js: when it snows without a graphics card, and when it rests.
import GLib from 'gi://GLib';
import System from 'system';

const root = GLib.path_get_dirname(GLib.path_get_dirname(GLib.path_get_dirname(GLib.filename_from_uri(import.meta.url)[0])));
const {FADE_S, Flurry, cpuSeconds} = await import(`file://${root}/linuxricer/data/effects/christmas-snow@localhost/flurry.js`);

let failed = 0;
const check = (name, ok, got = '') => {
    if (!ok) {
        failed++;
        print(`FAILED ${name} ${got}`);
    }
};
const stat = '7 (a (b) c) S ' + Array(10).fill(0).join(' ') + ' 250 50 0';
check('cpu time', cpuSeconds(() => stat) === 3, cpuSeconds(() => stat));
check('no cpu time', cpuSeconds(() => { throw new Error('gone'); }) === null);
check('nonsense', cpuSeconds(() => 'x') === null);

/** A flurry of 24 s that takes `cores`, while other things take `other`. The first rest shows how much that is.
 * `busy`: what other things take in a second rest, before the flurry that counts. */
function rest(cores, other = 0, busy = null) {
    let used = 0;
    const f = new Flurry(() => used);
    f.start(1);
    used += (cores + other) * 24;
    f.stop(25);
    used += other * 75;
    f.start(100);
    check('all of it falls', f.air(110) === 1);
    check('the air clears', f.air(124 - FADE_S / 2) === 0.5 && f.air(124) === 0, f.air(124 - FADE_S / 2));
    used += (cores + other) * 24;
    const secs = f.stop(124);
    if (busy === null)
        return secs;
    used += busy * 76;
    f.start(200);
    used += (cores + other) * 24;
    return f.stop(224);
}
check('cheap snow rests a little', rest(0.2) === 40, rest(0.2));
check('dear snow rests until the average is a quarter of a core', Math.abs(rest(2) - 168) < 1, rest(2));
check('but not forever', rest(8) === 300, rest(8));
check('what other programs draw is not its fault', Math.abs(rest(2, 3) - rest(2)) < 1, rest(2, 3));
check('a busy rest does not make the snow look cheap', Math.abs(rest(2, 0.5, 3) - rest(2)) < 1, rest(2, 0.5, 3));
check('a quiet rest counts at once', Math.abs(rest(2, 0.5, 0.5) - rest(2)) < 1, rest(2, 0.5, 0.5));
const blind = new Flurry(() => null);
blind.start(10);
check('without numbers it is careful', blind.stop(34) > 100);
if (failed)
    System.exit(1);
print('ok: flurry');
