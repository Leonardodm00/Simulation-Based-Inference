/* opening.test.mjs -- unit checks of the built opening (sbitool/web/opening.js) with a fake clock and a stand-in for the
 * page (specs/SPEC.md block 97, T97b to T97g). One fake clock drives the script's clock, Date.now and the frames.
 * Run: node sbitool/web/tests/opening.test.mjs   (prints PASS / FAIL lines; exit 1 on a failure)
 * Pure ASCII, LF only. */

import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const WEB = new URL('../', import.meta.url);
const SRC = readFileSync(new URL('opening.js', WEB), 'utf8'), LOGO = JSON.parse(readFileSync(new URL('shared/logo.json', WEB), 'utf8'));
const results = [];
async function check(name, fn) {
  try { const detail = await fn(); results.push(['PASS', name, detail || '']); }
  catch (err) { results.push(['FAIL', name, err && err.stack ? err.stack.split('\n').slice(0, 4).join(' | ') : String(err)]); }
}
function ok(c, what) { if (!c) throw new Error(what); }
function eq(a, b, what) { const A = JSON.stringify(a), B = JSON.stringify(b); if (A !== B) throw new Error((what || 'value') + ': expected ' + B + ', got ' + A); }

/** A page: the script compiled in a context of its own. The script's loop and the waves' loop have separate frame queues
 *  (requestAnimationFrame and window.requestAnimationFrame), so that what each leaves can be counted. */
function makePage(o) {
  o = o || {};
  const P = { now: 1000, mine: new Map(), waves: new Map(), timers: new Map(), win: {}, doc: {}, calm: !!o.calm, seen: [], done: [], store: {} };
  let id = 0;
  const on = function (t) { return function (k, f) { (t[k] = t[k] || new Set()).add(f); }; }, off = function (t) { return function (k, f) { if (t[k]) t[k].delete(f); }; };
  const queue = function (q) { return function (f) { q.set(++id, f); return id; }; }, drop = function (q) { return function (k) { q.delete(k); }; };
  const document = { hidden: false, addEventListener: on(P.doc), removeEventListener: off(P.doc) };
  const ctx = function (c) { return new Proxy(c, { get: function (t, k) { return k in t ? t[k] : function () { if (['fill', 'fillRect', 'drawImage'].indexOf(k) >= 0) t.drawn++; if (k === 'arc') t.arcs++; }; }, set: function (t, k, v) { t[k] = v; return true; } }); };
  const canvas = function (l, t, w, h) { const c = { drawn: 0, arcs: 0 }, x = ctx(c); return { count: c, clientWidth: w, clientHeight: h, width: 0, height: 0, style: {}, getContext: function () { return x; },
    getBoundingClientRect: function () { return { left: l, top: t, width: w, height: h }; } }; };
  const sessionStorage = { getItem: function (k) { return k in P.store ? P.store[k] : null; }, setItem: function (k, v) { P.store[k] = String(v); } };
  const FakeDate = class extends Date { static now() { return P.now * 1000; } };
  const sb = { console, Math, JSON, Date: FakeDate, Promise, document, sessionStorage,
    requestAnimationFrame: queue(P.mine), cancelAnimationFrame: drop(P.mine),
    setTimeout: function (f, ms) { P.timers.set(++id, { f: f, at: P.now + ms / 1000 }); return id; }, clearTimeout: function (k) { P.timers.delete(k); },
    getComputedStyle: function () { return { getPropertyValue: function (k) { return k === '--ink' ? '#111111' : '#ff00aa'; } }; },
    window: { devicePixelRatio: 1, addEventListener: on(P.win), removeEventListener: off(P.win), requestAnimationFrame: queue(P.waves), cancelAnimationFrame: drop(P.waves),
      matchMedia: function (q) { return { matches: /reduce/.test(q) && P.calm }; } } };
  vm.createContext(sb); vm.runInContext(SRC, sb);
  P.Opening = vm.runInContext('Opening', sb); P.Waves = vm.runInContext('Waves', sb);
  P.bg = canvas(0, 0, 1440, 900); P.logo = canvas(460, 120, 520, 520); P.word = { style: {} }; P.document = document;
  P.mount = function (more) { P.h = P.Opening.mount(Object.assign({ canvas: P.bg, logo: P.logo, word: P.word, data: LOGO, palette: 'forest', motion: true, play: true,
    clock: function () { return P.now; }, onPage: function (u) { P.seen.push(u); }, onDone: function (w) { P.done.push(w); } }, more || {})); return P.h; };
  P.frame = function (ms) { P.now += ms / 1000;
    Array.from(P.timers).forEach(function (q) { if (q[1].at <= P.now) { P.timers.delete(q[0]); q[1].f(); } });
    [P.mine, P.waves].forEach(function (q) { const e = Array.from(q.values()); q.clear(); e.forEach(function (f) { f(P.now * 1000); }); }); };
  P.started = function () { let k = 0; while (!(P.h.waves.plan() && P.mine.size === 1 && k > 2) && k++ < 10) P.frame(16); };
  P.until = function (t, ms) { let k = 0; while (P.h.time() < t && !P.done.length && k++ < 5000) P.frame(ms || 33); return k; };
  P.keys = function () { return (P.win.keydown || new Set()).size; };
  P.left = function () { return { frames: P.mine.size, keys: P.keys(), timers: P.timers.size }; };
  return P;
}
const NOTHING = { frames: 0, keys: 0, timers: 0 };

await check('T97b the sequence', async function () {
  const P = makePage(), h = P.mount();
  ok(P.logo.count.arcs === LOGO.N && h.waves.plan() === null, 'the logo\'s first frame is drawn before the flight is planned (' + P.logo.count.arcs + ' points)');
  P.started();
  const pl = h.waves.plan(); ok(pl && h.time() < 0.05, 'the clock starts after the plan (' + h.time() + ' s)');
  eq([pl.N, pl.travelling + pl.N, pl.way, pl.limited, pl.start], [512, 8000, 'source', true, 12.2], 'the plan');
  // each travelling dot leaves from its logo point: just after its leaving time it stands where that point is then
  const D = P.Waves.init(P.Waves.gridOf(1440, 900)), rows = []; for (let n = 0; n < D.N; n++) if (pl.src[n] >= 0) rows.push(n);
  eq(rows.length, pl.travelling, 'the travelling dots'); let worst = 0, tried = 0;
  for (let i = 0; i < rows.length; i += 500) { const n = rows[i], ts = pl.te[n] + 1e-5, ab = P.Waves.absorbAt(pl, ts, 0), s0 = P.Waves.state(D, ts, 1440, 900, null, 0, null, null), s1 = P.Waves.state(D, ts, 1440, 900, null, 0, null, ab), out = [0, 0, 0];
    ok(pl.src[n] < 512 && pl.te[n] >= pl.t0[pl.src[n]], 'a dot leaves before its point'); P.Waves.pointPos(pl, pl.src[n], pl.te[n], s0, out);
    worst = Math.max(worst, Math.hypot(s1.x[n] - out[0], s1.y[n] - out[1])); tried++; }
  ok(worst < 0.05, 'a dot is not at its point when it leaves: ' + worst + ' px');
  const before = P.bg.count.drawn; P.until(12.15); eq(P.bg.count.drawn - before, 0, 'the drawings of the waves\' canvas before 12.2 s');
  ok(P.logo.style.visibility === 'visible' && P.seen.length === 0, 'the logo alone until then');
  P.until(12.3); ok(P.bg.count.drawn > 0 && P.logo.style.visibility === 'hidden', 'then the points fly in the waves\' canvas');
  P.until(99); eq(P.done, ['end'], 'the end'); eq(P.left(), NOTHING, 'what is left');
  ok(P.seen[0] === 0 && P.seen[P.seen.length - 1] === 1 && P.seen.every(function (u, i) { return !i || u >= P.seen[i - 1]; }), 'the page\'s u: ' + P.seen);
  ok(h.waves.focus().blur > 0 && Math.abs(h.tDone - (pl.end + 0.7)) < 1e-9, 'the waves blurred');
  return 'page from ' + h.tPage.toFixed(2) + ' s, in use at ' + h.tDone.toFixed(2) + ' s; ' + tried + ' dots leave within ' + worst.toExponential(1) + ' px of their points; u ' + P.seen.join(' ');
});

await check('T97c Skip and a key', async function () {
  for (const how of ['skip', 'key']) for (const at of [0, 1, 13, 15]) {
    const P = makePage(), h = P.mount(); if (at) { P.started(); P.until(at); }
    if (how === 'skip') h.skip(); else Array.from(P.win.keydown)[0]({ key: 'a' });
    eq([P.done, P.seen[P.seen.length - 1], P.left()], [[how], 1, NOTHING], how + ' at ' + at + ' s');
    for (let k = 0; k < 5; k++) P.frame(33);
    eq([P.done, P.left()], [[how], NOTHING], 'nothing comes after'); h.skip(); eq(P.done.length, 1, 'done once');
    const w = h.waves; ok(w.focus().blur > 0 && w.focus().veil > 0 && (!w.plan() || h.time() > w.plan().end) && !(w.options().hidden && !w.plan()), 'the waves whole and blurred');
    h.destroy(); eq([P.waves.size, P.mine.size], [0, 0], 'destroyed'); }
  return 'at 0 (before the plan), 1, 13 and 15 s';
});

await check('T97d play false, motion off, reduced motion', async function () {
  const A = makePage(); let asked = 0; A.mount({ play: false, data: function () { asked++; return LOGO; } }); await null; await null;
  eq([A.done, asked, A.left()], [['none'], 0, NOTHING], 'play false'); ok(A.h.waves.focus(0).blur > 0 && !A.h.waves.options().hidden, 'blurred from the first frame');
  A.frame(33); ok(A.bg.count.drawn > 0, 'the waves drawn');
  const t = [];
  for (const o of [{ motion: false }, { calm: true }]) { const P = makePage(o), h = P.mount(o.motion === false ? { motion: false } : {}); P.started();
    ok(h.waves.plan().calm && h.waves.plan().start === 0 && P.logo.count.arcs === LOGO.N, 'the still logo, the cross-fade from 0 s'); const n = P.logo.count.arcs; P.until(99);
    eq([P.done, P.left()], [['end'], NOTHING], 'ended'); eq(P.logo.count.arcs, n, 'the logo is not drawn again'); t.push(h.tDone.toFixed(2)); }
  return 'the page in use at ' + t.join(' and ') + ' s';
});

await check('T97e a slow machine', async function () {
  const A = makePage(), a = A.mount(); A.started(); A.until(12.1, 60); ok(a.perf().fade, 'frames of 60 ms: the cross-fade is chosen');
  A.until(12.6, 60); ok(+A.logo.style.opacity > 0 && +A.logo.style.opacity < 1 && Math.abs(+A.logo.style.opacity + +A.bg.style.opacity - 1) < 1e-9 && a.waves.focus().blur > 0, 'the logo fades out while the blurred waves fade in');
  A.until(99, 60); eq([A.done, A.bg.style.opacity, A.left()], [['end'], '', NOTHING], 'its end'); const ta = a.tDone;
  const B = makePage(), b = B.mount(); B.started(); B.until(12.2, 33); const k = B.until(99, 150);
  eq([B.done, B.left()], [['slow'], NOTHING], 'frames of 150 ms in the flight'); ok(!b.perf().fade && k <= 11, 'within ten frames of the flight: ' + k);
  const C = makePage(), c = C.mount(); C.started(); C.until(99, 45); eq([C.done, c.perf().fade], [['end'], false], 'frames of 45 ms: the flight');
  // a tab hidden for a while is not a slow machine
  const E = makePage(), e = E.mount(); E.started(); E.until(1.5); E.document.hidden = true; E.frame(33); E.now += 1; E.document.hidden = false; Array.from(E.doc.visibilitychange).forEach(function (f) { f(); }); E.until(99); eq([E.done, e.perf().fade], [['end'], false], 'a hidden tab');
  const F = makePage(), f = F.mount(F.Opening.FRAME); F.started(); F.until(99, 60); eq([F.done, f.perf().fade], [['end'], false], 'the frame keeps its flight');
  return 'the cross-fade ends at ' + ta.toFixed(2) + ' s; "slow" after ' + k + ' frames';
});

await check('T97e2 a resize, the data that do not come', async function () {
  const A = makePage(), a = A.mount(); A.started(); A.until(3); A.bg.clientWidth = 1100; a.resize(); eq([A.done, A.left()], [['skip'], NOTHING], 'a resize ends it');
  ok(!a.waves.plan(), 'and no flight is planned again'); a.setMotion(false); a.setPalette('rose'); a.cover(true); a.cover(false);
  for (const d of [function () { return Promise.reject(new Error('404')); }, function () { throw new Error('no fetch'); }]) { const P = makePage(); P.mount({ data: d }); await new Promise(function (r) { setTimeout(r, 0); });
    eq([P.done, P.seen, P.left()], [['none'], [1], NOTHING], 'data refused'); ok(!P.h.waves.options().hidden && P.h.waves.focus().blur > 0, 'the waves stand'); }
  const Q = makePage(); Q.mount({ data: function () { return new Promise(function () {}); } }); for (let k = 0; k < 95 && !Q.done.length; k++) Q.frame(33); eq([Q.done, Q.left()], [['none'], NOTHING], 'data that never come: after 3 s');
  const R = makePage(); R.mount({ data: function () { return Promise.resolve(LOGO); } }); await new Promise(function (r) { setTimeout(r, 0); }); R.started(); R.until(99); eq(R.done, ['end'], 'data that come');
  return 'resize: skip; refused, thrown or late data: none';
});

await check('T97f the mark', async function () {
  const O = makePage().Opening, st = function () { const m = {}; return { m: m, getItem: function (k) { return k in m ? m[k] : null; }, setItem: function (k, v) { m[k] = v; } }; }, tok = 'abcdefgh-rest', s = st();
  ok(O.firstShowing(tok, '', s) && O.firstShowing(tok, '#/', s), 'the first showing plays; asking does not use it up');
  const P = makePage(); P.mount({ token: tok }); eq(P.store, { 'sbitool.opening': 'abcdefgh' }, 'the mark, set when it starts');
  s.m['sbitool.opening'] = 'abcdefgh'; ok(!O.firstShowing(tok, '', s) && !O.firstShowing(tok, '#/', s), 'neither a return nor a reload');
  ok(O.firstShowing('zzzzzzzz-new', '', s), 'a new token plays');
  const l = st(); ok(!O.firstShowing(tok, '#/processing', l) && !O.firstShowing(tok, '#/', l), 'a layout\'s address: not then, nor on the way back');
  ok(!O.firstShowing('', '', st()) && !O.firstShowing(tok, '', null) && !O.firstShowing(tok, '', { getItem: function () { throw new Error('refused'); }, setItem: function () { throw new Error('refused'); } }), 'no token, no storage');
  return 'one token, one opening';
});

await check('T97g the palette', async function () {
  const O = makePage().Opening, m = {}, s = { getItem: function (k) { return k in m ? m[k] : null; }, setItem: function (k, v) { m[k] = v; } };
  eq([O.palette(null, s), O.palette('teal', s)], ['forest', 'teal'], 'no key'); ok(O.keepPalette('rose', s) && !O.keepPalette('purple', s), 'kept');
  eq([m, O.palette(null, s), O.palette('olive', s), O.palette('purple', s)], [{ 'sbitool.front.palette': 'rose' }, 'rose', 'olive', 'rose'], 'the project first, then the browser');
  const P = makePage(), h = P.mount({ palette: 'rose' }); eq(h.waves.options().palette, 'rose', 'from the first frame'); P.started(); P.until(2); const end = h.tDone; h.setPalette('teal'); eq([h.waves.options().palette, h.tDone], ['teal', end], 'a change during it');
  return 'project, browser, default';
});

await check('T97e3 no plan when it would take too long', async function () {
  // the fake clock stands still during the probe: an estimate of 0 ms, over a budget of -1 only
  const A = makePage(), a = A.mount(); A.started(); ok(a.perf().estimate_ms === 0 && a.waves.plan(), 'within the budget: the flight is planned');
  const t = [];
  for (const o of [{}, { calm: true }]) { const P = makePage(o), h = P.mount({ budget: -1 }); for (let k = 0; k < 4; k++) P.frame(16);
    ok(!h.waves.plan() && h.perf().plan_ms === null && h.perf().fade, 'no plan, the cross-fade'); const at = o.calm ? 0 : 12.2;
    if (!o.calm) { P.frame(33); const n = P.bg.count.drawn; P.until(12.1); eq([P.bg.count.drawn - n, P.bg.style.opacity, P.logo.style.visibility], [0, '0', 'visible'], 'the logo alone, the waves neither seen nor drawn'); }
    P.until(at + 0.5); const x = +P.bg.style.opacity; ok(x > 0 && x < 1 && Math.abs(x + +P.logo.style.opacity - 1) < 1e-9 && h.waves.focus().blur > 0 && P.bg.count.drawn > 0, 'the blurred waves come in');
    P.until(99); eq([P.done, P.bg.style.opacity, P.left(), P.seen[P.seen.length - 1]], [['end'], '', NOTHING, 1], 'its end'); t.push(h.tDone.toFixed(2)); }
  const S = makePage(), s = S.mount({ budget: -1 }); for (let k = 0; k < 4; k++) S.frame(16); S.until(3); s.skip(); eq([S.done, S.bg.style.opacity, S.left()], [['skip'], '', NOTHING], 'Skip before it'); const n = S.bg.count.drawn; S.frame(40); S.frame(80); ok(S.bg.count.drawn > n, 'the waves are drawn after Skip');
  const F = makePage(), f = F.mount(Object.assign({}, F.Opening.FRAME)); ok(f.perf().probe_ms === null && f.waves.plan(), 'the frame: no probe, always the flight');
  eq(F.Opening.PLAN_BUDGET_MS, 1200); return 'the page in use at ' + t.join(' s, with motion off at ') + ' s';
});

await check('T97k the waves stand still during a run', async function () {
  const place = function (P) { const w = P.h.waves; return w.t; };
  for (const how of ['play false', 'after the opening', 'after a cross-fade']) {
    const P = makePage(), h = P.mount(how === 'play false' ? { play: false } : how === 'after a cross-fade' ? { budget: -1 } : {});
    if (how !== 'play false') { P.started(); P.until(99); } for (let k = 0; k < 6; k++) P.frame(80);
    const before = place(P); h.pause(); const t = place(P), n = P.bg.count.drawn; ok(t - before >= 0 && t - before < 0.1, 'the last picture is the present one (' + (t - before) + ' s)'); h.pause();
    eq(P.waves.size + P.mine.size, 0, 'no frame is requested'); for (let k = 0; k < 100; k++) P.frame(1000); eq([P.waves.size + P.mine.size, P.bg.count.drawn], [0, n], 'nor drawn, for 100 s');
    h.setPalette('teal'); ok(P.bg.count.drawn > n && P.waves.size === 0 && Math.abs(place(P) - t) < 1e-9, 'a new palette: one picture, the same instant');
    h.cover(true); h.cover(false); h.resize(); h.setMotion(true); ok(P.waves.size === 0 && Math.abs(place(P) - t) < 1e-9, 'a window over it, a new size: still');
    h.resume(); h.resume(); eq(P.waves.size, 1, 'one loop again'); P.frame(40); ok(Math.abs(place(P) - t - 0.04) < 1e-6, how + ': it goes on from the same phase, a frame later (' + (place(P) - t) + ' s)'); P.frame(80); ok(Math.abs(place(P) - t - 0.12) < 1e-6 && h.waves.focus().blur > 0, 'and on');
    h.pause(); h.destroy(); h.resume(); eq(P.waves.size, 0, 'destroyed: nothing'); }
  const Q = makePage(), q = Q.mount(); Q.started(); Q.until(2); q.pause(); Q.until(99); eq([Q.done, Q.waves.size, Q.left()], [['end'], 0, NOTHING], 'asked during the opening: it plays, then the waves stand'); ok(q.waves.focus().blur > 0, 'blurred');
  const R = makePage(), r = R.mount(); R.started(); R.until(2); r.pause(); r.resume(); R.until(99); eq(R.waves.size, 1, 'taken back during the opening'); 
  return 'no frame requested for 100 s; the phase kept';
});

results.forEach(function (r) { console.log(r[0] + ' ' + r[1] + (r[2] ? ': ' + r[2] : '')); });
process.exit(results.some(function (r) { return r[0] === 'FAIL'; }) ? 1 : 0);
