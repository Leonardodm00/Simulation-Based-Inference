// loading_logic.js -- the component of the loading-screen frames (contract V17, D-242).  gen_loading.py inlines it
// with: PALS (palettes.json's palettes), ORDER, VERSION ('A', 'B' or 'C'), LOGO (the logo's data, viewer/gen3.py),
// the waves (waves.js) and, in the class, the logo's player (viewer/gen3.py LOGO_METHODS, unchanged).
//
// One requestAnimationFrame loop draws the background and the logo, at most WAVES.FPS times per second; it does not
// run while the page is hidden.  The clock is the wall clock, so that the three versions, open side by side, show
// the same picture at the same moment; the prop `at` (seconds) freezes it (screenshots, checks).
class Component extends DCLogic {
__LOGO_METHODS__
// the current settings: the aid's choices over the props
_cur() { const s = this.state || {}, p = this.props || {};
  return { pal: s.pal || (PALS[p.palette] ? p.palette : 'forest'), ground: s.ground || (p.ground === 'light' ? 'light' : 'dark'),
    logo: s.logo != null ? s.logo : p.logo !== false, motion: s.motion != null ? s.motion : p.motion !== false, clean: !!p.clean }; }
_calm() { return !this._cur().motion || (typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
// the background's time [s] and the logo's
_time() { const p = this.props || {};
  if (this._calm()) return { t: WAVES.T_STILL, tl: 0 };
  const now = typeof p.at === 'number' ? p.at : Date.now() / 1000;
  return { t: now % WAVES.TW, tl: now % this._lgD()._T }; }
// the screen's size in css px, without the aid
_screen() { const w = (typeof window !== 'undefined' && window.innerWidth) || 1440, h = (typeof window !== 'undefined' && window.innerHeight) || 900;
  return { w: w, h: this._cur().clean ? h : h - AID_H, vw: w, vh: h }; }
// the logo's place, from the same rule as its css (side min(520 px, 72 vmin), the name 18 px below it, the column
// centred): the waves' quiet centre does not depend on whether the logo is shown
_logoBox(sc) { const S = Math.min(520, 0.72 * Math.min(sc.vw, sc.vh)); return { cx: sc.w / 2, cy: sc.h / 2 - LOGO_DROP, S: S }; }
_tables() { const c = this._cur(), k = c.pal + '|' + c.ground;
  this._tab = this._tab || {}; if (!this._tab[k]) this._tab[k] = { tab: colourTable(PALS[c.pal], c.ground, VERSION, c.pal), sc: screenColours(PALS[c.pal], c.ground) };
  return this._tab[k]; }
// the state of the dots at the current time on the current screen (version-independent)
_dots(t) { const sc = this._screen(); this._D = this._D || wavesInit(); this._buf = wavesState(this._D, t, sc.w, sc.h, this._logoBox(sc), this._buf); return this._buf; }
// one frame: both canvases
_frame() {
  const cv = this._wcv, dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, sc = this._screen(), tm = this._time(), t0 = typeof performance !== 'undefined' ? performance.now() : 0;
  if (cv && cv.getContext) {
    const W = Math.round(sc.w * dpr), H = Math.round(sc.h * dpr);
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    const ctx = cv.getContext('2d');
    if (ctx) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, sc.w, sc.h);
      this._fills = wavesDraw(ctx, this._D || (this._D = wavesInit()), this._dots(tm.t), this._tables().tab.colours, sc.w, sc.h); }
  }
  const lc = this._lcv;
  if (lc && this._cur().logo) {
    const side = lc.clientWidth || 520, n = Math.round(side * dpr);
    if (lc.width !== n || lc.height !== n) { lc.width = n; lc.height = n; }
    this._lgDraw(lc, tm.tl, this._calm());
  }
  if (typeof window !== 'undefined' && typeof performance !== 'undefined') {
    const P = window.__loadPerf || (window.__loadPerf = []); P.push(performance.now() - t0); if (P.length > 600) P.shift(); }
  this._drawn = { t: tm.t, w: sc.w, h: sc.h, key: this._key() };
}
_key() { const c = this._cur(), sc = this._screen(); return [c.pal, c.ground, c.logo, c.motion, sc.w, sc.h, (this.props || {}).at].join('|'); }
_start() {
  if (this._on) return; this._on = true;
  const raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : null;
  if (!raf) { this._frame(); return; }
  this._tick = (now) => {
    this._raf = null; if (!this._on) return;
    if (typeof document !== 'undefined' && document.hidden) return;                 // resumed by visibilitychange
    const still = this._calm() || typeof (this.props || {}).at === 'number';
    if (still ? (!this._drawn || this._drawn.key !== this._key()) : (this._last == null || now - this._last >= 1000 / WAVES.FPS - 2)) { this._last = now; this._frame(); }
    this._raf = raf(this._tick); };
  this._vis = () => { if (typeof document !== 'undefined' && !document.hidden && this._on && !this._raf) this._raf = raf(this._tick); };
  if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._vis);
  this._raf = raf(this._tick);
}
_stop() {
  this._on = false;
  if (this._raf && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(this._raf); this._raf = null;
  if (this._vis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._vis); this._vis = null;
}
componentDidMount() { this._start(); }
componentWillUnmount() { this._stop(); this._wcv = null; this._lcv = null; }
componentDidUpdate(pp) { const p = this.props || {};
  if (pp && (pp.palette !== p.palette || pp.ground !== p.ground || pp.logo !== p.logo || pp.motion !== p.motion)) this.setState({ pal: null, ground: null, logo: null, motion: null });
  this._drawn = null; }
_fn(k, f) { this._fns = this._fns || {}; if (!this._fns[k]) this._fns[k] = f; return this._fns[k]; }
renderVals() {
  const c = this._cur(), tb = this._tables(), sc = this._screen(), blur = VERSION === 'C' ? WAVES.V.C_BLUR * Math.min(sc.w, sc.h) / 900 : 0;
  const btn = (on) => 'height: 30px; padding: 0 11px; border-radius: 15px; font-family: Lato, system-ui, sans-serif; font-size: 12px; cursor: pointer; '
    + (on ? 'background: #2E2D2B; color: #F7F6F3; border: 1px solid #2E2D2B; font-weight: 700' : 'background: #FBFAF8; color: #2E2D2B; border: 1px solid #A9A59E; font-weight: 400');
  const opt = (key, val, label) => ({ label: label, pressed: c[key] === val ? 'true' : 'false', style: btn(c[key] === val),
    click: this._fn(key + '|' + val, () => this.setState({ [key]: val })) });
  return {
    screenStyle: 'position: relative; overflow: hidden; width: 100%; height: ' + (c.clean ? '100vh' : 'calc(100vh - ' + AID_H + 'px)') + '; background: ' + tb.sc.ground,
    waveStyle: 'position: absolute; left: 0; top: 0; width: 100%; height: 100%; display: block; filter: ' + (blur > 0 ? 'blur(' + blur.toFixed(2) + 'px)' : 'none'),
    logoOn: c.logo, aidOn: !c.clean,
    logoVars: 'position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; '
      + '--ink: ' + tb.sc.ink + '; --accent: ' + tb.sc.accent + '; color: ' + tb.sc.ink,
    setWave: this._fn('wave', (el) => { this._wcv = el; this._drawn = null; if (el) this._start(); }),
    setLogo: this._fn('logo', (el) => { this._lcv = el; this._drawn = null; }),
    pals: ORDER.map((k) => opt('pal', k, PALS[k].label || (k.charAt(0).toUpperCase() + k.slice(1)))),
    grounds: [opt('ground', 'dark', 'Dark'), opt('ground', 'light', 'Light')],
    logos: [opt('logo', true, 'Shown'), opt('logo', false, 'Hidden')],
    motions: [opt('motion', true, 'On'), opt('motion', false, 'Off')],
    version: VERSION_LABEL
  };
}
}
