// opening.js -- the opening of the front page (contract V18; D-249, D-280 (22), D-281, D-282): the logo's own animation, its
// last form's points becoming the waves (way 2: they are the source of the others), the page fading in while the background
// racks to its blur.  ONE script, for the frame (viewer/gen3.py inlines it) and for the application (gen_loading.py --app
// writes it, with waves.js before it, to sbitool/web/opening.js).  A plain script that defines ONE global, `Opening`; it
// needs waves.js and its palettes before it (the global `Waves`).
//
//   var h = Opening.mount({ canvas, logo, word,      // the page's elements: the background's canvas, the logo's canvas (its
//                                                    // ink and accent are the CSS variables --ink and --accent), the word
//     data,                                          // the logo's data (shared/logo.json): the object, or a function giving it
//                                                    // or a promise of it, called only when the opening plays
//     palette: 'forest', motion: true, play: true, clock: () => seconds (any origin; default the wall clock),
//     token,                                         // the tool's token: the mark of `firstShowing` is set when it starts
//     onPage: (u) => {}, onDone: (why) => {},        // u: the page's opacity, in steps of 0.1 from 0 to 1, never back;
//                                                    // why: 'end' | 'skip' | 'key' | 'slow' | 'none'
//     stand, calmStart, replan, slow, budget });     // see DEFAULTS; the frame passes Opening.FRAME
//   h.pause() / h.resume(): while a run occupies this computer the waves stand still (their last picture stays, no frame is
//   requested), then go on from the same phase; idempotent; asked during the opening, it holds from its end
//   h.skip(); h.setPalette(name); h.setMotion(bool); h.cover(bool); h.resize(); h.setTime(t | null); h.perf(); h.destroy();
//   h.attach({ logo, word }): elements that come later than the canvas (or leave: null); a logo that comes starts the sequence
//   h.rewind(): back to the start, waiting for a logo; h.time(), h.tPage, h.tDone [s]; h.waves (waves.js's handle)
//
//   Opening.firstShowing(token, hash, store): does it play?  Once for each start of the tool (one token), at the front page,
//   not at a reload, not on coming back, not when the address opened is a layout's.
//   Opening.palette(projectPalette, store), Opening.keepPalette(name, store): the palette's two sources.
//
// One clock (seqS: seconds since the sequence began, or a pinned instant) drives the logo, the waves, the flight, the word,
// the page and the rack of focus.  It starts AFTER the flight is planned (one synchronous computation).  Skip and any key end
// the sequence at once; so does, in the application, a resize (it would plan again; why 'skip').
// A SLOW MACHINE (slow: true).  The clock is real time: frames are dropped, the opening is never longer.  When the median
// interval between the logo's frames from SLOW_FROM to SLOW_TO s exceeds SLOW_LOGO_MS, the flight is replaced by a
// cross-fade at the same instant: the logo's last form fades out while the waves, already blurred and moving, fade in.
// The flight's planning comes before the clock and would hold the opening: a probe (the same planning for one logo point in
// PROBE.EVERY and as large a share of the dots) is timed first, and when the plan would take more than PLAN_BUDGET_MS it is not
// made: the logo plays and the same cross-fade follows.
// When SLOW_RUN frames in a row of the flight exceed SLOW_FLIGHT_MS each, the page is shown at once ('slow').
// Pure ASCII, LF only.
var Opening = (function () {
  'use strict';
  // the sequence [s, ms]: the logo plays from 0; its points leave at T_ABS (the posterior held: the logo's last form); TRAVEL
  // dots travel; the word fades over WORD; the page fades in from the flight's end less PAGE_LEAD over PAGE_IN while the
  // background racks to its blur over FOCUS_MS
  var SEQ = { TRAVEL: 8000, T_ABS: 12.2, WORD: 1.0, PAGE_LEAD: 0.3, PAGE_IN: 1.0, FOCUS_MS: 1000 };
  var SLOW = { SLOW_LOGO_MS: 50, SLOW_FLIGHT_MS: 100, SLOW_FROM: 1, SLOW_TO: 3, SLOW_RUN: 10, SLOW_MIN: 2 };   // SLOW_MIN: intervals needed to judge
  var DATA_MS = 3000;          // the longest wait for the logo's data [ms]; after it the page is shown ('none')
  // the plan must fit in this [ms]: at about 0.63 s (the machine it was set on) the flight is kept, 4 and 6 times slower it is not
  var PLAN_BUDGET_MS = 1200;
  // the probe: one point in EVERY; RATIO: the whole plan's time over the probe's, measured in Chrome (8.4 to 9.3 at full speed on
  // 1440 x 900 and 1100 x 760; 7 to 13 on a processor slowed 4 and 6 times)
  var PROBE = { EVERY: 3, RATIO: 9 };
  // stand: the logo's first frame is painted before the flight is planned; calmStart: with motion off, the instant of the
  // cross-fade [s]; replan: a resize plans the flight again instead of ending the opening; slow: the slow machine's paths;
  // budget: the planning's [ms], null: no probe, always the flight
  var DEFAULTS = { stand: true, calmStart: 0, replan: false, slow: true, budget: PLAN_BUDGET_MS };
  var FRAME = { stand: false, calmStart: SEQ.T_ABS, replan: true, slow: false, budget: null };      // the frame on the canvas, as it was
  var MARK = 'sbitool.opening', PAL_KEY = 'sbitool.front.palette', PAL_IDS = ['forest', 'teal', 'rose', 'olive'];

  // ------------------------------------------------------------------ the logo's player
  // canvas 2-D, one requestAnimationFrame loop (_lgPlay: the Logo frame's; the opening draws by its own clock) that stops
  // when the canvas goes, the frame unmounts or the page is hidden; the positions are logo_video3.Motion.at, interpolated
  // from the data, and, from the raster's departure to the posterior, the network phase (_lgNet).  The methods between the
  // two marks are also put, as they are, in the class of the Logo frame and of the opening's demo (gen_loading.logo_methods)
  var LOGO = null;
  class Player {
//<LOGO_METHODS>
_lgD() { const D = LOGO;
if (!D._PA) { const sl = (S, k) => { const o = new Float64Array(2 * D.N); D.perm[k].forEach((j, i) => { o[2 * i] = S[k][2 * j]; o[2 * i + 1] = S[k][2 * j + 1]; }); return o; };
  D._PA = D.A.map((_, k) => sl(D.A, k)); D._PB = D.B.map((_, k) => sl(D.B, k));
  D._t0 = []; let c = 0; for (let k = 0; k < D.K; k++) { D._t0.push(c); c += D.hold[k] + D.move; } D._T = c;
  const n = D.net; n._tl = n.ts.map((x) => x + 7 * n.H + n.Hp); }
return D; }
// the minimum-jerk profile 10u^3 - 15u^4 + 6u^5 on [0, 1]
_lgMj(u) { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); }
// a straight move from (ax, ay) to (bx, by) at eased progress e, with the swirl of wave set wv and drift of weight dr
_lgMv(D, i, ax, ay, bx, by, e, wv, dr, W, out) {
const dx = bx - ax, dy = by - ay, lx = ax + dx * e, ly = ay + dy * e;
const L = Math.sqrt(dx * dx + dy * dy), amp = D.swirl * (0.35 + 0.65 * Math.min(1, L / 20)) * Math.sin(Math.PI * e);
let fx = 0, fy = 0;
for (let j = 0; j < 3; j++) { const kx = wv.kx[j], ky = wv.ky[j], kn = Math.sqrt(kx * kx + ky * ky), c = Math.cos(lx * kx + ly * ky + wv.ph[j]);
  fx += c * ky / kn; fy -= c * kx / kn; }
out[0] = lx + amp * 0.5 * fx + dr * Math.cos(D.nx[i] * W + D.px[i]);
out[1] = ly + amp * 0.5 * fy + dr * Math.sin(D.ny[i] * W + D.py[i]); }
// the stage clock of the pass, the same for every traveller: sigma(tau) runs 0..7 through the eight nodes, a stage per H,
// each stage a blend of a uniform and a minimum-jerk step, so the speed dips at every node to DIP (stages per H) without
// stopping (the input node included: the move in arrives at that speed); then 7..8 over Hp, the projection, ending at rest. sigma, its first and its
// second derivative are continuous throughout.
_lgSig(D, tau) {
const n = D.net, H = n.H, d = n.dip, e = (u) => u * u * u * (10 - 15 * u + 6 * u * u);
if (tau <= 0) return d * tau / H;
if (tau < 7 * H) { const k = Math.floor(tau / H), u = tau / H - k; return k + d * u + (1 - d) * e(u); }
const dp = d * n.Hp / H, u = Math.min(1, (tau - 7 * H) / n.Hp), v = 1 - u;
return 7 + e(u) - dp * v * v * v * (-4 + 7 * v - 3 * v * v); }
// traveller t at stage index sg, in the structure's frame: the natural cubic spline through its nodes (sg <= 7), then the
// quintic Hermite segment on to its slot beside the network, (px1, py1)
_lgCurve(D, t, sg, px1, py1, out) {
const n = D.net, q = n.q[t], M = n.M[t];
if (sg <= 7) { const h = Math.min(6, Math.floor(sg)), A = h + 1 - sg, B = 1 - A, ca = (A * A * A - A) / 6, cb = (B * B * B - B) / 6;
  out[0] = A * q[2 * h] + B * q[2 * h + 2] + ca * M[2 * h] + cb * M[2 * h + 2];
  out[1] = A * q[2 * h + 1] + B * q[2 * h + 3] + ca * M[2 * h + 1] + cb * M[2 * h + 3]; return; }
const u = sg - 7, u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), H0 = 1 - H5, H1 = u - u3 * (6 - 8 * u + 3 * u * u), H4 = u3 * (-4 + 7 * u - 3 * u * u);
out[0] = q[14] * H0 + n.V0[t][0] * H1 + n.V1[t][0] * H4 + px1 * H5;
out[1] = q[15] * H0 + n.V0[t][1] * H1 + n.V1[t][1] * H4 + py1 * H5; }
// the pan: the whole scene moves left by X, minimum jerk, while the travellers are projected
_lgPan(D, t) { const n = D.net; return -n.X * this._lgMj((t - n.pan0) / (n.pan1 - n.pan0)); }
// the structure's translation: the pan, and from ex0 on its slide on out of the square (ramp to V2, minimum-jerk ramp)
_lgSlide(D, t) { const n = D.net, tau = t - n.ex0, a = n.ta2, E = (x) => x * x * x * x * (2.5 - 3 * x + x * x);
return this._lgPan(D, t) - n.V2 * (tau <= 0 ? 0 : tau < a ? a * E(tau / a) : a / 2 + tau - a); }
// the network phase, from the raster's departure (net.tin) to the posterior's moment (net.tout): the points come in from
// the raster; the travellers pass through the standing structure in step, stage by stage, and are projected onward to
// the right, into the posterior beside it, while the scene pans left until that posterior stands at the centre; the
// structure slides on out of the square, fading (from x = xf0 to xf1, once the pan has begun); then, invisible, each of
// its points is put on its posterior slot and fades in there, densest slots first (vis: opacity factor; sz: size factor)
_lgNet(D, t) {
const N = D.N, n = D.net, a = D._PB[1], b = D._PA[2], c = D._PA[3], W = 2 * Math.PI * t / D._T, q = [0, 0], pan = this._lgPan(D, t);
const x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N), vis = new Float64Array(N).fill(1), sz = new Float64Array(N).fill(1);
const sl = this._lgSlide(D, t), ez = this._lgMj((t - n.pan1) / (n.tout - n.pan1));             // after the pan: the travellers' drift and colouring ease in
for (let i = 0; i < N; i++) { const j = D.perm[2][i], tr = j >= n.ns, tt = j - n.ns, ac = D.acc[i];
  if (tr && t >= n.ts[tt]) {
    if (t < n._tl[tt]) { this._lgCurve(D, tt, this._lgSig(D, t - n.ts[tt]), c[2 * i] + n.X, c[2 * i + 1], q); x[i] = q[0] + pan; y[i] = q[1]; tint[i] = 1; m[i] = 1; }
    else { const dr = D.drift * ez;
      x[i] = c[2 * i] + n.X + pan + dr * Math.cos(D.nx[i] * W + D.px[i]); y[i] = c[2 * i + 1] + dr * Math.sin(D.ny[i] * W + D.py[i]); tint[i] = 1 - ez; m[i] = 1 + (ac - 1) * ez; } }
  else if (!tr && t >= n.fin[i]) { const e = this._lgMj((t - n.fin[i]) / n.fd), dr = D.drift * e;
    x[i] = c[2 * i] + dr * Math.cos(D.nx[i] * W + D.px[i]); y[i] = c[2 * i + 1] + dr * Math.sin(D.ny[i] * W + D.py[i]); vis[i] = e; sz[i] = 0.55 + 0.45 * e; m[i] = ac * e; }
  else if (tr) { const u = Math.max(0, Math.min(1, (t - n.tin) / D.dur[1][i])), u3 = u * u * u, H5 = u3 * (10 - 15 * u + 6 * u * u), H4 = u3 * (-4 + 7 * u - 3 * u * u), dr = D.drift * (1 - H5);
    // the move in of a traveller: from rest on the raster into the input column at the pass's own speed (quintic Hermite)
    x[i] = a[2 * i] * (1 - H5) + b[2 * i] * H5 + n.Vin[tt][0] * H4 + dr * Math.cos(D.nx[i] * W + D.px[i]) + pan;
    y[i] = a[2 * i + 1] * (1 - H5) + b[2 * i + 1] * H5 + n.Vin[tt][1] * H4 + dr * Math.sin(D.ny[i] * W + D.py[i]); tint[i] = H5; m[i] = ac + (1 - ac) * H5; }
  else { const e = this._lgMj((t - n.tin - D.dly[1][i]) / D.dur[1][i]);
    this._lgMv(D, i, a[2 * i], a[2 * i + 1], b[2 * i], b[2 * i + 1], e, D.waves[1], D.drift * (1 - e), W, q); x[i] = q[0] + sl; y[i] = q[1];
    if (t >= n.pan0) vis[i] = this._lgMj((x[i] - n.xf1) / (n.xf0 - n.xf1));
    m[i] = ac * (1 - e); } }
return { x, y, tint, m, vis, sz, pan, k: t < D._t0[2] ? 1 : t < n.pan1 ? 2 : 3 };
}
_lgAt(D, t) {
const n = D.net; if (t >= n.tin && t < n.tout) return this._lgNet(D, t);
const N = D.N, K = D.K; let k = 0; while (k < K - 1 && t >= D._t0[k + 1]) k++;
const hk = D.hold[k], tau = t - D._t0[k], a = D._PB[k], b = D._PA[(k + 1) % K], wv = D.waves[k], W = 2 * Math.PI * t / D._T;
const x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N), q = [0, 0], vis = new Float64Array(N).fill(1), sz = vis;
for (let i = 0; i < N; i++) { const e = this._lgMj((tau - hk - D.dly[k][i]) / D.dur[k][i]);
  this._lgMv(D, i, a[2 * i], a[2 * i + 1], b[2 * i], b[2 * i + 1], e, wv, D.drift, W, q); x[i] = q[0]; y[i] = q[1]; m[i] = D.acc[i]; }
return { x, y, tint, m, vis, sz, k: tau < hk + D.move / 2 ? k : (k + 1) % K };
}
// the still frame (reduced motion): the network, its structure in place and each traveller on one node of its path
_lgStill(D) {
const N = D.N, net = D.net, k = net.k, x = new Float64Array(N), y = new Float64Array(N), tint = new Float64Array(N), m = new Float64Array(N);
for (let i = 0; i < N; i++) { const j = D.perm[k][i];
  if (j >= net.ns) { const t = j - net.ns, s = net.still[t]; x[i] = net.q[t][2 * s]; y[i] = net.q[t][2 * s + 1]; tint[i] = 1; m[i] = 1; }
  else { x[i] = D._PA[k][2 * i]; y[i] = D._PA[k][2 * i + 1]; } }
const vis = new Float64Array(N).fill(1);
return { x, y, tint, m, vis, sz: vis, k };
}
// a colour as [r, g, b] from '#rgb', '#rrggbb' or 'rgb(...)'; null if it cannot be read
_lgRgb(s) { s = String(s || '').trim(); let mm = /^#([0-9a-f]{3})$/i.exec(s);
if (mm) return mm[1].split('').map((h) => parseInt(h + h, 16));
mm = /^#([0-9a-f]{6})$/i.exec(s); if (mm) return [0, 2, 4].map((o) => parseInt(mm[1].slice(o, o + 2), 16));
mm = /^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/i.exec(s); return mm ? [+mm[1], +mm[2], +mm[3]] : null; }
_lgDraw(cv, t, calm) {
if (!cv || !cv.getContext) return 0;
const D = this._lgD(), ctx = cv.getContext('2d'); if (!ctx) return 0;
const w = cv.width, h = cv.height, f = Math.min(w, h) / 100, rr = Math.min(w, h) / 520 * 1.6, p = calm ? this._lgStill(D) : this._lgAt(D, t);
let ink = '#888', acc = '#888';
if (typeof getComputedStyle === 'function') { const cs = getComputedStyle(cv); ink = (cs.getPropertyValue('--ink') || '').trim() || ink; acc = (cs.getPropertyValue('--accent') || '').trim() || acc; }
const ri = this._lgRgb(ink), ra = this._lgRgb(acc);
ctx.clearRect(0, 0, w, h);
for (let pass = 0; pass < 2; pass++) for (let i = 0; i < D.N; i++) {        // the ink first, the accent over it (a lit node shows lit)
  const mi = p.m[i]; if ((mi >= 0.5) !== (pass === 1) || !(p.vis[i] > 0)) continue; ctx.globalAlpha = Math.max(D.o[i], p.tint[i] * 0.85) * p.vis[i];
  ctx.fillStyle = mi <= 0 ? ink : mi >= 1 ? acc : ri && ra ? 'rgb(' + [0, 1, 2].map((z) => Math.round(ri[z] + (ra[z] - ri[z]) * mi)).join(',') + ')' : mi >= 0.5 ? acc : ink;
  ctx.beginPath(); ctx.arc(p.x[i] * f, p.y[i] * f, rr * D.r[i] * p.sz[i], 0, 2 * Math.PI); ctx.fill(); }
ctx.globalAlpha = 1;
return p.k;
}
_lgCalm() { return !!this._still || (typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }   // Motion off in the settings (D-232) as reduced motion
// play: opt = { loop, onEnd, onCalm }; the clock is kept in this._lgClock so the hidden page resumes it
_lgPlay(cv, opt) {
this._lgStop(); if (!cv) return;
const D = this._lgD(), dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, side = (cv.clientWidth || 520);
cv.width = Math.round(side * dpr); cv.height = Math.round(side * dpr);
this._lgCv = cv; this._lgOpt = opt || {}; this._lgOn = true;
if (this._lgCalm()) { this._lgDraw(cv, 0, true); this._lgOn = false; if (this._lgOpt.onCalm) this._lgOpt.onCalm(); return; }
const raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : null;
if (!raf) { this._lgDraw(cv, 0); return; }
this._lgVis = () => { if (typeof document !== 'undefined' && !document.hidden && this._lgOn && !this._lgRaf) { this._lgLast = null; this._lgRaf = raf(this._lgTick); } };
if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._lgVis);
this._lgClock = this._lgClock || 0; this._lgLast = null;
this._lgTick = (now) => {
  this._lgRaf = null; if (!this._lgOn || this._lgCv !== cv) return;
  if (typeof document !== 'undefined' && document.hidden) return;          // resumed by visibilitychange
  if (this._lgLast != null) this._lgClock += Math.min(0.1, (now - this._lgLast) / 1000);
  this._lgLast = now;
  let t = this._lgClock;
  if (t >= D._T) { if (this._lgOpt.loop) { t = t % D._T; this._lgClock = t; } else { this._lgDraw(cv, D._T); this._lgOn = false; if (this._lgOpt.onEnd) this._lgOpt.onEnd(); return; } }
  this._lgK = this._lgDraw(cv, t);
  this._lgRaf = raf(this._lgTick); };
this._lgRaf = raf(this._lgTick);
}
_lgStop() {
this._lgOn = false;
if (this._lgRaf && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(this._lgRaf); this._lgRaf = null;
if (this._lgVis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._lgVis); this._lgVis = null;
}
//</LOGO_METHODS>
  }
  function player(data) { if (data) LOGO = data; return new Player(); }

  // ------------------------------------------------------------------ when it plays, and in which palette
  function stored(store, key) { try { return store ? store.getItem(key) : null; } catch (e) { return null; } }
  function keep(store, key, v) { try { if (store) { store.setItem(key, v); return true; } } catch (e) { /* storage refused: nothing kept */ } return false; }
  function session() { try { return typeof sessionStorage !== 'undefined' ? sessionStorage : null; } catch (e) { return null; } }
  function local() { try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (e) { return null; } }
  function markOf(token) { return String(token || '').slice(0, 8); }
  // hash: the address the browser OPENED (location.hash when the page loaded).  A layout's address uses up this start of the
  // tool: going to the front page afterwards is coming back from a layout.  Without a token or a storage it does not play
  // (nothing could tell a reload from a start)
  function firstShowing(token, hash, store) {
    var st = store === undefined ? session() : store, m = markOf(token);
    try { if (!m || !st || st.getItem(MARK) === m) return false; } catch (e) { return false; }
    if (!/^#?\/?$/.test(String(hash || ''))) { keep(st, MARK, m); return false; }
    return true;
  }
  function known(p) { return PAL_IDS.indexOf(p) >= 0; }
  function palette(project, store) { if (known(project)) return project; var v = stored(store === undefined ? local() : store, PAL_KEY); return known(v) ? v : PAL_IDS[0]; }
  function keepPalette(name, store) { return known(name) && keep(store === undefined ? local() : store, PAL_KEY, name); }

  // ------------------------------------------------------------------ the sequence
  function mj(u) { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); }
  function median(a) { var b = a.slice().sort(function (x, y) { return x - y; }); return b.length ? b[b.length >> 1] : null; }
  function stats(a) { var b = a.slice().sort(function (x, y) { return x - y; }), n = b.length; return n ? { n: n, median: b[n >> 1], p95: b[Math.floor(n * 0.95)], max: b[n - 1] } : { n: 0, median: null, p95: null, max: null }; }

  function mount(opts) {
    var o = {}, k; for (k in DEFAULTS) o[k] = opts[k] === undefined ? DEFAULTS[k] : opts[k];
    var win = typeof window !== 'undefined' ? window : null, doc = typeof document !== 'undefined' ? document : null;
    var rq = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : null, cq = typeof cancelAnimationFrame === 'function' ? cancelAnimationFrame : null;
    var clock = typeof opts.clock === 'function' ? opts.clock : function () { return Date.now() / 1000; };
    var bg = opts.canvas, logo = opts.logo || null, word = opts.word || null, pal = opts.palette || PAL_IDS[0], pl = new Player();
    var onPage = opts.onPage || function () {}, onDone = opts.onDone || function () {};
    var pin = null, origin = null, running = false, raf = null, over = !opts.play, gone = false, stillDrawn = null, lastU = null, run = 0;
    var tAbs = SEQ.T_ABS, tPage = null, tDone = null, fade = false, shift = 0, formDrawn = false, onKey = null, onVis = null, waitT = null;
    var held = null, hold = false, waiting = false, covered = false;       // held: the clock's reading at pause; hold: a pause asked during the opening; waiting: the waves of a cross-fade, before it
    var last = null, judged = false, streak = 0, P = { probe_ms: null, estimate_ms: null, plan_ms: null, logo: [], flight: [] }, why = null, w = null;
    pl._still = opts.motion === false;

    function seqS() { if (pin != null) return pin; var now = held != null ? held : clock(); if (origin == null) origin = now; return now - origin; }
    // the waves' clock: the sequence's; after a cross-fade's start, moved past the flight's and the rack's end, so that the
    // waves stand whole and blurred (nothing of them was seen before)
    function wavesAt(s) { return fade && s >= tAbs ? s + shift : s; }
    function focus() { var q = (Waves.palettes || {})[pal] || {}; return Waves.focusFor(!q.dark, bg.clientWidth || 1440); }
    function mountWaves(hidden) {
      if (w) w.destroy();
      w = Waves.mount(bg, { palette: pal, ground: 'page', version: 'A', motion: !pl._still, clock: function () { return wavesAt(seqS()); }, hidden: hidden });
      h.waves = w; if (!hidden) w.setFocus(focus(), 0, -1e9); if (covered || waiting) w.pause(true); }
    // the logo's last form as points for Waves.absorb, in css px of the background's canvas
    function points() {
      if (!logo || !LOGO || !logo.getBoundingClientRect || !bg.getBoundingClientRect) return null;
      var r = logo.getBoundingClientRect(), b = bg.getBoundingClientRect(), S = r.width; if (!(S > 0)) return null;
      var D = pl._lgD(), calm = pl._lgCalm(), C = (Waves.palettes || {})[pal] || {};
      var p = calm ? pl._lgStill(D) : pl._lgAt(D, SEQ.T_ABS), q = calm ? p : pl._lgAt(D, SEQ.T_ABS + 0.05), f = S / 100, rr = S / 520 * 1.6, out = [];
      for (var i = 0; i < D.N; i++) { if (!(p.vis[i] > 0)) continue;
        out.push({ x: r.left - b.left + p.x[i] * f, y: r.top - b.top + p.y[i] * f, r: rr * D.r[i] * p.sz[i], color: p.m[i] >= 0.5 ? C.accent : C.ink,
          alpha: Math.max(D.o[i], p.tint[i] * 0.85) * p.vis[i], vx: (q.x[i] - p.x[i]) * f / 0.05, vy: (q.y[i] - p.y[i]) * f / 0.05 }); }
      return out; }
    // the flight planned, then the sharp stage and the rack of focus set on the clock.  D-280: the logo plays plain on the
    // page's ground; D-282: the dots are emitted from the logo's points as they fly, only TRAVEL of them travel, the rest of
    // the wave comes in with the blur
    function plan() { if (over || !logo) return; var p = points(); if (!p) return;
      var t0 = Date.now(); w.setQuiet([]); w.absorb(p, { start: tAbs, assemble: 'source', travel: SEQ.TRAVEL }); P.plan_ms = Date.now() - t0;
      tPage = w.plan().end - SEQ.PAGE_LEAD; tDone = tPage + SEQ.PAGE_IN;
      w.setFocus({ blur: 0, veil: 0 }, 0, -1e9); w.setFocus(focus(), SEQ.FOCUS_MS, tPage); }
    // would the plan take more than the budget?  The probe's time, scaled
    function tooLong() { if (o.budget == null) return false; var p = points(); if (!p) return false;
      var W = bg.clientWidth || 1, H = bg.clientHeight || 1, D = Waves.init(Waves.gridOf(W, H)), t0 = Date.now();
      Waves.planWay(p.filter(function (q, i) { return i % PROBE.EVERY === 0; }), tAbs, { D: D, w: W, h: H, quiet: [], fade: 0 }, pl._lgCalm(), 'source', Math.round(SEQ.TRAVEL / PROBE.EVERY));
      P.probe_ms = Date.now() - t0; P.estimate_ms = P.probe_ms * PROBE.RATIO; return P.estimate_ms > o.budget; }
    function drawLogo(s, calm) {
      var n = Math.round((logo.clientWidth || 520) * ((win && win.devicePixelRatio) || 1)); if (logo.width !== n) { logo.width = n; logo.height = n; formDrawn = false; }
      if (!calm || stillDrawn !== pal) { pl._lgDraw(logo, calm ? 0 : s, calm); stillDrawn = calm ? pal : null; } }
    // one frame of what the waves' module does not draw: the logo until its points leave, the word, the page
    function frame() { var s = seqS(), calm = pl._lgCalm();
      if (tPage == null) plan();
      if (pin == null && judge(s)) return;
      var tp = tPage != null ? tPage : tAbs + 3;
      if (waiting && s >= tAbs) { waiting = false; w.pause(covered); }
      if (logo) { var fd = fade ? mj((s - tAbs) / Waves.WAVES.ABSORB.FADE) : 0, show = s < tAbs || (fade && fd < 1); if (logo.style) logo.style.visibility = show ? 'visible' : 'hidden';
        if (show && s < tAbs) drawLogo(s, calm);
        else if (show && !formDrawn) { drawLogo(tAbs, calm); formDrawn = true; }
        if (fade) { if (logo.style) logo.style.opacity = String(1 - fd); if (bg.style) bg.style.opacity = s < tAbs ? '0' : String(fd); } }
      if (word && word.style) word.style.opacity = String(1 - mj((s - tAbs) / SEQ.WORD));
      if (s >= tp) { var u = Math.round(10 * mj((s - tp) / SEQ.PAGE_IN)) / 10;
        if (u >= 1) { finish('end'); return; }
        if (lastU !== u) { lastU = u; onPage(u); } } }
    // the slow machine: the intervals between this loop's frames [ms], measured on the real clock; true when it ended the opening
    function judge(s) {
      var now = clock(), dt = last == null ? null : (now - last) * 1000; last = now; if (dt == null) return false;
      if (s >= SLOW.SLOW_FROM && s < tAbs) P.logo.push(dt); else if (s >= tAbs && tPage != null && s < tPage) P.flight.push(dt);
      if (!o.slow || tPage == null || pl._lgCalm()) return false;
      if (!judged && s >= SLOW.SLOW_TO && s < tAbs) { judged = true;
        if (P.logo.length >= SLOW.SLOW_MIN && median(P.logo) > SLOW.SLOW_LOGO_MS) crossFade(); }
      if (!fade && s >= tAbs && s < tPage) { streak = dt > SLOW.SLOW_FLIGHT_MS ? streak + 1 : 0; if (streak >= SLOW.SLOW_RUN) { finish('slow'); return true; } }
      return false; }
    // with a plan: past its end (shift); without one: the waves mounted whole, blurred, unseen and not drawn until they come in
    function crossFade() { fade = true; judged = true;
      if (w.plan()) shift = tDone + 0.05 - tAbs; else { shift = 0; waiting = true; if (bg.style) bg.style.opacity = '0'; mountWaves(false); }
      tPage = tAbs + Waves.WAVES.ABSORB.FADE - SEQ.PAGE_LEAD; tDone = tPage + SEQ.PAGE_IN; }

    function loop() { if (raf || !rq) return;
      var tick = function () { raf = null; if (!running) return; frame(); if (running && !(doc && doc.hidden)) raf = rq(tick); };
      raf = rq(tick);
      if (!onVis && doc && doc.addEventListener) { onVis = function () { if (!doc.hidden && running && !raf) { last = null; raf = rq(tick); } }; doc.addEventListener('visibilitychange', onVis); } }
    function stop() { running = false; run++; if (raf && cq) cq(raf); raf = null; if (waitT) { clearTimeout(waitT); waitT = null; }
      if (onVis && doc && doc.removeEventListener) doc.removeEventListener('visibilitychange', onVis); onVis = null; }
    function keyOff() { if (onKey && win && win.removeEventListener) win.removeEventListener('keydown', onKey); onKey = null; }

    // the sequence from its first instant: the data, the logo's first frame standing, the flight planned, then the clock
    function start() { var id = ++run; running = true; origin = null; stillDrawn = null; last = null; w.setTime(pin != null ? wavesAt(pin) : null);
      if (opts.token) keep(session(), MARK, markOf(opts.token));
      if (win && win.addEventListener && !onKey) { onKey = function () { finish('key'); }; win.addEventListener('keydown', onKey); }
      var d = null; try { d = typeof opts.data === 'function' ? opts.data() : opts.data; } catch (e) { d = null; }
      var got = function (v) { if (id !== run || !running) return; if (waitT) { clearTimeout(waitT); waitT = null; } if (v) LOGO = v; if (!LOGO) { finish('none'); return; } ready(id); };
      if (d && typeof d.then === 'function') { waitT = setTimeout(function () { got(null); }, DATA_MS); d.then(got, function () { got(null); }); } else if (d || LOGO) got(d); else Promise.resolve().then(function () { got(null); }); }
    function ready(id) {
      tAbs = pl._lgCalm() ? o.calmStart : SEQ.T_ABS;
      var go = function () { if (id !== run || !running) return; try { if (tooLong()) crossFade(); else plan(); } catch (e) { finish('none'); return; } origin = null; loop(); };
      if (!o.stand || !rq) { go(); return; }
      if (logo && logo.getContext) drawLogo(0, pl._lgCalm());
      raf = rq(function () { raf = rq(function () { raf = null; go(); }); }); }          // two frames: the first is on the screen before the plan
    // in the application, once the page is in use: the waves mounted again on the same canvas and clock without the flight's
    // plan (the picture is the same: after its end the plan changes no dot), so that a new size or motion does not plan it again
    function shed() { if (!over || o.replan || !w.plan()) return false; mountWaves(false); return true; }
    // the page in use: the waves stay, blurred, on the same clock, put at the sequence's end when it is ended before
    function finish(reason) { if (over || gone) return; over = true; why = reason; stop(); keyOff();
      if (waiting) { waiting = false; w.pause(covered); }
      if (w.options().hidden && !w.plan()) mountWaves(false);
      if (hold) { hold = false; held = clock(); }
      if (pin == null) origin = clock() - ((tDone != null ? tDone : SEQ.T_ABS + 4) + 0.05);
      if (fade && bg.style) bg.style.opacity = ''; lastU = 1; settle(); onPage(1); onDone(reason); }
    // while paused: one picture, drawn at once at the held instant, and the module's loop ended (destroy: it stops requesting
    // frames, the canvas keeps its picture).  resume mounts the waves again on the same canvas with the clock where it was
    function settle() { if (held == null || !over || gone) return; w.draw(); w.destroy(); }

    var h = {
      waves: null, get tPage() { return tPage; }, get tDone() { return tDone; }, time: seqS,
      skip: function () { finish('skip'); },
      attach: function (els) { if ('word' in els) word = els.word || null; if (!('logo' in els) || els.logo === logo) return;
        logo = els.logo || null; if (!logo) stop(); else if (!over) start(); },
      rewind: function () { stop(); keyOff(); over = false; origin = null; tPage = null; tDone = null; logo = null; lastU = null; if (fade) { fade = false; waiting = false; if (bg.style) bg.style.opacity = ''; mountWaves(true); } judged = false; streak = 0; w.setTime(pin != null ? pin : null); },
      setPalette: function (name) { pal = name; w.setPalette(name); if (over) w.setFocus(focus(), 0, -1e9); else if (fade) w.setFocus(focus(), 0, -1e9); else if (logo && tPage != null) { tPage = null; plan(); } settle(); },
      setMotion: function (m) { pl._still = !m; if (!shed()) w.setMotion(!!m); settle(); },
      cover: function (c) { covered = !!c; w.pause(covered || waiting); },
      pause: function () { if (held != null || gone) return; if (!over) { hold = true; return; } held = clock(); settle(); },
      resume: function () { hold = false; if (held == null || gone) return; if (origin != null) origin += clock() - held; held = null; mountWaves(false); if (pin != null) w.setTime(wavesAt(pin)); },
      resize: function () { if (!over && running && !o.replan) { finish('skip'); }
        if (!shed()) w.resize(); if (!over && o.replan) { tPage = null; plan(); } settle(); },
      setTime: function (t) { pin = typeof t === 'number' ? t : null; last = null; w.setTime(pin != null ? wavesAt(pin) : null); stillDrawn = null; if (pin == null) return;
        if (pin < (tDone || 99)) over = false; if (!over) frame(); else settle(); },
      perf: function () { return { probe_ms: P.probe_ms, estimate_ms: P.estimate_ms, plan_ms: P.plan_ms, logo: stats(P.logo), flight: stats(P.flight), waves: w.perf(), fade: fade, why: why }; },
      destroy: function () { gone = true; stop(); keyOff(); w.destroy(); }
    };
    mountWaves(!over);
    if (!over && logo) start();
    if (!opts.play) { why = 'none'; Promise.resolve().then(function () { if (!gone) onDone('none'); }); }
    return h;
  }
  return { SEQ: SEQ, SLOW: SLOW, DATA_MS: DATA_MS, PLAN_BUDGET_MS: PLAN_BUDGET_MS, PROBE: PROBE, DEFAULTS: DEFAULTS, FRAME: FRAME, MARK: MARK, PAL_KEY: PAL_KEY, PAL_IDS: PAL_IDS,
    mount: mount, player: player, firstShowing: firstShowing, palette: palette, keepPalette: keepPalette };
})();
if (typeof module !== 'undefined') module.exports = Opening;
