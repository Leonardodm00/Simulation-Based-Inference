class Component extends DCLogic {
// ---------------------------------------------------------------- inlined sources (gen_arms.py fills them)
_story() { if (!this.__st) { /*STORY*/ this.__st = armsStory(); } return this.__st; }
_db() { if (!this.__db) this.__db = /*EXPLAIN_DB*/; return this.__db; }
_names() { return /*NAMES*/; }
_palData() { return /*PALS*/; }
_tours() { return /*TOURS*/; }
_tr() { if (!this.__tr) { /*TOUR_RT*/ this.__tr = { tourList: tourList, tourFind: tourFind, tourStep: tourStep, tourView: tourView, tourNext: tourNext, tourPrev: tourPrev }; } return this.__tr; }
_src() { var s = this.state || {}; return s.src === 'synth' ? 'synth' : 'runner'; }
_explain(id, layer) {
/*EXPLAIN_RT*/
  return explainFor(this._db(), id, layer);
}
// ---------------------------------------------------------------- small helpers
_segs(text) {                // "h_{psi}" and "m^{k}" -> segments with sub / sup flags (the builder's pattern)
  var out = [], re = /([_^])\{([^}]*)\}/g, last = 0, m;
  text = String(text); for (var _k = 0; _k < 4; _k++) { var _f = text.replace(/([_^]\{[^{}]*)([_^])\{([^{}]*)\}/g, '$1$2$3'); if (_f === text) break; text = _f; }   // a mark inside a mark is flattened: q_{omega_{m}} -> q_{omega_m}
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push({ t: text.slice(last, m.index), pl: true, sub: false, sup: false });
    out.push({ t: m[2], pl: false, sub: m[1] === '_', sup: m[1] === '^' }); last = re.lastIndex;
  }
  if (last < text.length) out.push({ t: text.slice(last), pl: true, sub: false, sup: false });
  return out;
}
_nm(text) {                  // @A1@ -> the arm's display name (names.json)
  var N = this._names().arms;
  return String(text).replace(/@(A[125])@/g, function (_, a) { return N[a]; });
}
_plain(text) { return String(text).replace(/[_^]\{([^}]*)\}/g, '$1'); }
_arm() { var s = this.state || {}; return s.arm || this.props.arm || 'A1'; }
_layer() { var s = this.state || {}; var L = s.layer || this.props.layer || 'guided';
  return ['guided', 'standard', 'expert', 'author'].indexOf(L) >= 0 ? L : 'guided'; }
_pal() { var s = this.state || {}; return s.pal || this.props.palette || 'rose'; }
_ends() { var e = [], acc = 0; this._story().PH.forEach(function (p) { acc += p.dur; e.push(acc); }); return e; }
_total() { var e = this._ends(); return e[e.length - 1]; }
_phaseAt(t) {                // phase index and progress p in [0, 1]; t exactly at an end belongs to the phase ending there
  var PH = this._story().PH, start = 0;
  for (var i = 0; i < PH.length; i++) { var end = start + PH[i].dur;
    if (t <= end || i === PH.length - 1) return { i: i, p: Math.max(0, Math.min(1, (t - start) / PH[i].dur)) };
    start = end; }
  return { i: 0, p: 0 };
}
_curT() { var s = this.state || {}; return typeof this._t === 'number' ? this._t : (s.t || 0); }
// ---------------------------------------------------------------- the scene: what is drawn at time t (pure)
// Geometry in a logical 1000 x 540 frame.  Every shape is illustrative; the routes follow the code's data flow.
_geom() {
  return {
    nodes: { sim: [20, 60, 150, 90], real: [20, 330, 150, 110], enc: [260, 180, 150, 170], flow: [540, 120, 170, 200],
             npe: [780, 60, 190, 80], dsn: [560, 400, 200, 80], rep: [780, 240, 190, 90] },
    z: [470, 265, 15], sum: [900, 470, 26], psi: [335, 212], omega: [625, 146],
    R: {
      sim: [[170, 105], [215, 105], [215, 225], [260, 225]],
      real: [[170, 385], [215, 385], [215, 305], [260, 305]],
      enc: [[262, 265], [410, 265], [455, 265]],
      theta: [[95, 60], [95, 32], [580, 32], [580, 120]],
      npe: [[485, 265], [510, 265], [510, 170], [710, 160], [780, 100]],
      dsn: [[470, 280], [470, 440], [560, 440]],
      rep: [[485, 268], [540, 280], [710, 290], [780, 290]],
      s_npe: [[970, 100], [985, 100], [985, 470], [926, 470]],
      s_dsn: [[760, 440], [820, 440], [820, 470], [874, 470]],
      s_rep: [[880, 330], [880, 444]],
      g_npe_omega: [[926, 470], [985, 470], [985, 100], [780, 100], [710, 160], [625, 146]],
      g_npe_psi: [[926, 470], [985, 470], [985, 100], [780, 100], [710, 160], [510, 170], [510, 265], [410, 265], [335, 212]],
      g_dsn_psi: [[874, 470], [820, 470], [820, 440], [560, 440], [470, 440], [470, 280], [410, 265], [335, 212]],
      g_rep_omega: [[880, 444], [880, 330], [780, 290], [710, 290], [668, 218]],      // ends at the barrier, short of omega
      g_rep_psi: [[880, 444], [880, 330], [780, 290], [710, 290], [540, 280], [485, 268], [410, 265], [335, 212]],
      g_rep_cov: [[880, 444], [880, 330], [940, 300], [948, 278]]                      // ends at the barrier on C_bar
    }
  };
}
_len(pts) { var L = 0; for (var i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return L; }
_at(pts, f) {               // point at fraction f of the polyline's length
  f = Math.max(0, Math.min(1, f)); var L = this._len(pts) * f;
  for (var i = 1; i < pts.length; i++) { var a = pts[i - 1], b = pts[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (L <= d || i === pts.length - 1) { var u = d ? Math.min(1, L / d) : 0; return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]; }
    L -= d; }
  return pts[pts.length - 1];
}
_fracOf(pts, q) {           // fraction of the polyline's length at its vertex nearest to q (for barriers)
  var best = 0, bd = 1e9, L = 0, tot = this._len(pts);
  for (var i = 0; i < pts.length; i++) { if (i) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    var d = Math.hypot(pts[i][0] - q[0], pts[i][1] - q[1]); if (d < bd) { bd = d; best = L / tot; } }
  return best;
}
_scene(arm, t, layer, reduced, src) {
  var G = this._geom(), R = G.R, ph = this._phaseAt(t), i = ph.i, p = reduced ? 1 : ph.p, self = this;
  var expert = layer === 'expert' || layer === 'author', has = { dsn: arm === 'A2', rep: arm === 'A5', real: arm !== 'A1' };
  var PIDX = { data: 0, encode: 1, flow: 2, terms: 3, sum: 4, back: 5, clip: 6, update: 7 };
  var S = { phase: i, p: p, nodes: [], edges: [], packets: [], walls: [], texts: [], rings: [], badges: [] };
  var done = function (k) { return i > PIDX[k] || (i === PIDX[k] && p >= 1); };
  var now = function (k) { return i === PIDX[k]; };
  var seen = function (k) { return i >= PIDX[k]; };
  // nodes: [id, title (plain), title (expert), sub (plain), sub (expert), active]
  var subReal = arm === 'A1' ? ['not read in this arm', 'not read in this arm'] :
    arm === 'A2' ? ['windows with condition labels', 'windows x with labels c'] : ['pairs of windows, two wells', 'pairs (x_{g}, x_{g′}), two wells'];
  if (src === 'synth' && arm !== 'A1') subReal = arm === 'A2' ? ['a cohort: 324 windows, 3 conditions', '324 windows, C = 3'] : ['a cohort: 324 windows, 972 pairs', '324 windows, N_{pair} = 972'];
  var subSim = src === 'synth' ? ['40,000 windows, parameters known', '40,000 (θ_{i}, x_{i}), θ known'] : ['parameters and activity', '(θ_{i}, x_{i}) ~ p_{sim}'];
  var N = [
    ['sim', 'Simulated pairs', 'Simulated pairs', subSim[0], subSim[1], true],
    ['real', 'Recordings', 'Recordings', subReal[0], subReal[1], has.real],
    ['enc', 'Encoder', 'Encoder h_{ψ}', 'window to summary', 'z = h_{ψ}(x) ∈ S^{E−1}', true],
    ['flow', 'Flow', 'Flow q_{ω}', 'summary to distribution', 'q_{ω}(θ | z)', true],
    ['npe', 'Prediction loss', 'NPE term', 'weight 1', '−log q_{ω}(θ | h_{ψ}(x)) × 1', true],
    ['dsn', 'Grouping loss', 'Metric term', 'times its weight', 'ℓ_{DSN}(h_{ψ}(x), c) × λ_{dsn}', has.dsn],
    ['rep', 'Agreement loss', 'Replicate term', 'times weight and ramp', 'ℓ_{rep} × λ_{rep} r_{rep}(t)', has.rep]
  ];
  var hot = { sim: now('data'), real: now('data') && has.real, enc: now('encode') || (now('back') && p > 0.6),
              flow: now('flow'), npe: now('terms') || now('sum'), dsn: (now('terms') || now('sum')) && has.dsn,
              rep: (now('terms') || now('sum')) && has.rep };
  N.forEach(function (n) {
    if ((n[0] === 'dsn' || n[0] === 'rep') && !n[5]) return;          // a term the arm does not have is not drawn
    var r = G.nodes[n[0]];
    S.nodes.push({ id: n[0], x: r[0], y: r[1], w: r[2], h: r[3], title: expert ? n[2] : n[1], sub: expert ? n[4] : n[3],
      active: n[5], hot: !!hot[n[0]], op: n[5] ? 1 : 0.38 });
  });
  // the embedding and the sum
  S.rings.push({ id: 'z', x: G.z[0], y: G.z[1], r: G.z[2], label: 'z', hot: now('encode') || now('flow') });
  S.rings.push({ id: 'sum', x: G.sum[0], y: G.sum[1], r: G.sum[2], label: expert ? 'L̂_{step}' : 'sum', hot: now('sum') || now('clip'),
    clip: now('clip') ? 1 - 0.28 * Math.sin(Math.PI * p) : 0 });
  // weight badges psi, omega (glow when a gradient reaches them; flash at the update)
  var reachO = now('back') && p > 0.72, reachP = now('back') && p > 0.86, upd = now('update');
  S.badges.push({ id: 'psi', x: G.psi[0], y: G.psi[1], label: 'ψ', hit: reachP || upd, upd: upd ? Math.sin(Math.PI * p) : 0 });
  S.badges.push({ id: 'omega', x: G.omega[0], y: G.omega[1], label: 'ω', hit: reachO || upd, upd: upd ? Math.sin(Math.PI * p) : 0 });
  // forward edges, drawn once their phase has started, packets while it runs
  function fwd(route, k, on, n, spread) {
    if (!on || !seen(k)) return;
    S.edges.push({ route: route, pts: R[route], kind: 'fwd', op: now(k) ? 0.95 : 0.45 });
    if (now(k) && !reduced) for (var j = 0; j < n; j++) {
      var f = p * (1 + spread * (n - 1)) - spread * j; if (f <= 0 || f >= 1) continue;
      var q = self._at(R[route], f); S.packets.push({ route: route, kind: 'fwd', x: q[0], y: q[1], r: 4.5 });
    }
  }
  fwd('sim', 'data', true, 4, 0.12); fwd('real', 'data', has.real, 4, 0.12);
  fwd('enc', 'encode', true, 4, 0.1);
  fwd('theta', 'flow', true, 3, 0.12); fwd('npe', 'flow', true, 4, 0.12);
  fwd('dsn', 'flow', has.dsn, 3, 0.15); fwd('rep', 'flow', has.rep, 3, 0.15);
  if (has.rep && seen('flow')) {           // the S_mc draws fan out after the flow (illustrative: 7 of them)
    for (var k = 0; k < 7; k++) { var fy = 290 + (k - 3) * 7 * (now('flow') ? p : 1);
      S.packets.push({ route: 'draws', kind: 'draw', x: 735 + 4 * Math.abs(k - 3), y: fy, r: 2.4 }); }
  }
  fwd('s_npe', 'sum', true, 3, 0.15); fwd('s_dsn', 'sum', has.dsn, 3, 0.15); fwd('s_rep', 'sum', has.rep, 3, 0.15);
  // weights next to the terms (the code: weight 1, lambda_dsn, lambda_rep * ramp)
  if (seen('terms')) {
    var wo = now('terms') ? p : 1;
    S.texts.push({ id: 'w_npe', x: 875, y: 152, segs: expert ? '× 1' : 'weight 1', op: wo, kind: 'weight' });
    if (has.dsn) S.texts.push({ id: 'w_dsn', x: 660, y: 498, segs: expert ? '× λ_{dsn}' : 'times its weight', op: wo, kind: 'weight' });
    if (has.rep) S.texts.push({ id: 'w_rep', x: 875, y: 346, segs: expert ? '× λ_{rep} r_{rep}(t)' : 'times weight and ramp', op: wo, kind: 'weight' });
  }
  // gradients: each route ends at its target; a barrier stops the replicate term's branch to omega and to C_bar
  var routes = [['g_npe_omega', 'npe', 'omega', null], ['g_npe_psi', 'npe', 'psi', null]];
  if (has.dsn) routes.push(['g_dsn_psi', 'dsn', 'psi', null]);
  if (has.rep) routes.push(['g_rep_omega', 'rep', 'omega', [668, 218]], ['g_rep_psi', 'rep', 'psi', null], ['g_rep_cov', 'rep', 'cov', [948, 278]]);
  if (seen('back')) routes.forEach(function (rt) {
    var pts = R[rt[0]];
    var reach = rt[3] ? 0 : 1;
    S.edges.push({ route: rt[0], pts: pts, kind: 'grad', from: rt[1], target: rt[2], blocked: !!rt[3], op: now('back') ? 0.95 : 0.4, dash: true,
      dashOff: now('back') ? -p * 120 : 0 });
    if (now('back') && !reduced) for (var j = 0; j < 3; j++) {
      var f = Math.min(1, p * 1.3 - 0.12 * j); if (f <= 0) continue;
      var q = self._at(pts, f); S.packets.push({ route: rt[0], kind: 'grad', from: rt[1], target: rt[2], x: q[0], y: q[1], r: 4,
        arrived: f >= 1 && reach === 1, stopped: f >= 1 && !!rt[3] });
    }
    if (rt[3]) S.walls.push({ id: rt[2] === 'omega' ? 'wall_omega' : 'wall_cov', x: rt[3][0], y: rt[3][1],
      angle: rt[2] === 'omega' ? -0.95 : 0.35, label: rt[2] === 'omega' ? (expert ? 'stop-gradient on ω' : 'stopped: the flow is held') :
      (expert ? 'C̄ detached' : 'uncertainty held fixed'), hot: now('back') && p > 0.5 });
  });
  if (now('clip')) S.texts.push({ id: 'clip', x: 900, y: 524, segs: expert ? 'clip: one global norm over (ψ, ω)' : 'scaled down as a whole if too strong', op: 1, kind: 'note' });
  if (now('update')) S.texts.push({ id: 'upd', x: 480, y: 128, segs: expert ? 'AdamW step on ψ and ω' : 'both networks take one step', op: Math.min(1, p * 2), kind: 'note' });
  S.texts.push({ id: 'illus', x: 20, y: 530, segs: 'Illustrative drawing: shapes, packets and timing are not computed from data.', op: 1, kind: 'foot', align: 'left' });
  return S;
}
// ---------------------------------------------------------------- the painter (Canvas 2-D)
_paint() {
  var cv = this._cv; if (!cv || !cv.getContext) return;
  var ctx = cv.getContext('2d'); if (!ctx) return;
  var P = this._palData()[this._pal()] || this._palData().rose, W = cv.width, H = cv.height;
  var sc = Math.min(W / 1000, H / 540), ox = (W - 1000 * sc) / 2, oy = (H - 540 * sc) / 2, self = this;
  var S = this._scene(this._arm(), this._curT(), this._layer(), this._reduced, this._src());
  this._lastScene = S;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, W, H);
  ctx.setTransform(sc, 0, 0, sc, ox, oy);
  function rr(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath(); }
  function text(str, x, y, size, col, weight, align) {    // _{sub} and ^{sup} drawn smaller, shifted
    var sg = self._segs(str), wsum = 0, i;
    var font = function (sz) { return (weight || 400) + ' ' + sz + 'px Inter, system-ui, sans-serif'; };
    for (i = 0; i < sg.length; i++) { ctx.font = font(sg[i].pl ? size : size * 0.72); wsum += ctx.measureText(sg[i].t).width; }
    var cx = align === 'left' ? x : align === 'right' ? x - wsum : x - wsum / 2;
    ctx.fillStyle = col; ctx.textBaseline = 'alphabetic';
    for (i = 0; i < sg.length; i++) { var s2 = sg[i]; ctx.font = font(s2.pl ? size : size * 0.72);
      ctx.fillText(s2.t, cx, y + (s2.sub ? size * 0.28 : s2.sup ? -size * 0.42 : 0)); cx += ctx.measureText(s2.t).width; }
  }
  function line(pts, col, w, dash, off, alpha) { ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = col; ctx.lineWidth = w;
    if (ctx.setLineDash) ctx.setLineDash(dash ? [7, 6] : []); ctx.lineDashOffset = off || 0; ctx.lineJoin = 'round'; ctx.beginPath();
    pts.forEach(function (q, k) { if (k) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); }); ctx.stroke(); ctx.restore(); }
  // edges
  S.edges.forEach(function (e) { if (e.kind === 'fwd') line(e.pts, P.accent, 2, false, 0, e.op * 0.8);
    else line(e.pts, P.flag, 2.4, true, e.dashOff, e.op); });
  // nodes
  S.nodes.forEach(function (n) { ctx.save(); ctx.globalAlpha = n.op;
    rr(n.x, n.y, n.w, n.h, 12); ctx.fillStyle = n.hot ? P.sel : P.surface; ctx.fill();
    ctx.lineWidth = n.hot ? 2.2 : 1.2; ctx.strokeStyle = n.hot ? P.accent : P.hair2; ctx.stroke();
    text(n.title, n.x + 12, n.y + 24, 14, P.ink, 600, 'left'); text(n.sub, n.x + 12, n.y + 45, 11.5, P.muted, 400, 'left');
    ctx.restore(); });
  S.rings.forEach(function (r) { ctx.save(); ctx.beginPath(); ctx.arc(r.x, r.y, r.r * (r.clip ? r.clip : 1), 0, Math.PI * 2);
    ctx.fillStyle = r.hot ? P.sel : P.surface; ctx.fill(); ctx.lineWidth = r.hot ? 2.4 : 1.2; ctx.strokeStyle = r.hot ? P.accent : P.hair2; ctx.stroke();
    text(r.label, r.x, r.y + 4, r.id === 'sum' ? 11 : 13, P.ink, 600, 'center'); ctx.restore(); });
  S.badges.forEach(function (b) { ctx.save(); ctx.beginPath(); ctx.arc(b.x, b.y, 13 + 5 * b.upd, 0, Math.PI * 2);
    ctx.fillStyle = b.hit ? P.flag : P.ground; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = b.hit ? P.flag : P.accent; ctx.stroke();
    text(b.label, b.x, b.y + 5, 14, b.hit ? P.ground : P.accent, 700, 'center'); ctx.restore(); });
  S.walls.forEach(function (w) { ctx.save(); ctx.translate(w.x, w.y); ctx.rotate(w.angle);
    ctx.fillStyle = P.flag; ctx.globalAlpha = w.hot ? 1 : 0.7; ctx.fillRect(-3, -15, 6, 30);
    for (var k = -12; k <= 12; k += 6) { ctx.fillRect(3, k - 1, 5, 2); ctx.fillRect(-8, k - 1, 5, 2); }
    ctx.restore(); text(w.label, w.x + (w.id === 'wall_omega' ? -6 : 0), w.y + (w.id === 'wall_omega' ? -22 : -24), 11, P.flag, 600, w.id === 'wall_omega' ? 'right' : 'center'); });
  S.packets.forEach(function (k) { ctx.save(); ctx.beginPath(); ctx.arc(k.x, k.y, k.r, 0, Math.PI * 2);
    ctx.fillStyle = k.kind === 'grad' ? P.flag : P.accent; ctx.globalAlpha = k.stopped ? 0.45 : 1; ctx.fill(); ctx.restore(); });
  S.texts.forEach(function (t) { ctx.save(); ctx.globalAlpha = t.op;
    text(t.segs, t.x, t.y, t.kind === 'foot' ? 11 : 12, t.kind === 'foot' ? P.muted : t.kind === 'weight' ? P.accent : P.ink, t.kind === 'weight' ? 600 : 500, t.align || 'center');
    ctx.restore(); });
  ctx.setTransform(1, 0, 0, 1, 0, 0);
}
// ---------------------------------------------------------------- clock and loop (requestAnimationFrame)
_now() { return (typeof performance !== 'undefined' && performance.now) ? performance.now() : Date.now(); }
_raf(fn) { return (typeof requestAnimationFrame === 'function') ? requestAnimationFrame(fn) : setTimeout(function () { fn(Date.now()); }, 16); }
_caf(id) { if (id == null) return; if (typeof cancelAnimationFrame === 'function') cancelAnimationFrame(id); else clearTimeout(id); }
_active() { return !!this._cv && !this._hidden && !this._offscreen; }
_startLoop() {
  var self = this; if (this._rafId != null || !this._active()) return;
  this._last = this._now();
  this._tick = this._tick || function () {
    self._rafId = null;
    var s = self.state || {}; if (!self._playing || !self._active()) return;
    var n = self._now(), dt = Math.max(0, Math.min(100, n - self._last)); self._last = n;
    var T = self._total(), t = Math.min(T, self._curT() + dt * (s.speed || 1));
    self._t = t; self._paint();
    var ph = self._phaseAt(t).i;
    if (t >= T) { self._t = T; self._playing = false; self.setState({ t: T, playing: false }); return; }
    if (ph !== self._pushedPh || n - (self._pushedAt || 0) > 120) { self._pushedPh = ph; self._pushedAt = n; self.setState({ t: t }); }
    self._rafId = self._raf(self._tick);
  };
  this._rafId = this._raf(this._tick);
}
_stopLoop() { this._caf(this._rafId); this._rafId = null; }
_setT(t, extra) { var T = this._total(); t = Math.max(0, Math.min(T, Number(t) || 0)); this._t = t;
  this.setState(Object.assign({ t: t }, extra || {})); this._paint(); }
_play() { var t = this._curT(); if (t >= this._total()) t = 0;
  this._t = t; this._playing = true; this.setState({ playing: true, t: t, played: true }); this._startLoop(); }
_pause() { this._playing = false; this._stopLoop(); this.setState({ playing: false, t: this._curT() }); }
_halt() { this._playing = false; this._stopLoop(); }
// ---------------------------------------------------------------- mount: the canvas ref
_mount(el) {
  var self = this; this._cv = el;
  this._reduced = !!(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  this._fit = function () { if (!self._cv) return; var par = self._cv.parentElement, r = par && par.getBoundingClientRect ? par.getBoundingClientRect() : { width: 1000, height: 540 };
    var dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, w = Math.max(320, r.width || 1000), h = w * 0.54;
    self._cv.width = Math.round(w * dpr); self._cv.height = Math.round(h * dpr); self._paint(); };
  this._fit();
  if (typeof window !== 'undefined' && window.ResizeObserver && el.parentElement) { this._ro = new ResizeObserver(this._fit); this._ro.observe(el.parentElement); }
  if (typeof window !== 'undefined' && window.IntersectionObserver) {
    this._io = new IntersectionObserver(function (es) { es.forEach(function (e) { self._offscreen = !e.isIntersecting;
      if (self._offscreen) self._stopLoop(); else if (self._playing) self._startLoop(); }); });
    this._io.observe(el);
  }
  this._vis = function () { self._hidden = !!document.hidden; if (self._hidden) self._stopLoop(); else if (self._playing) self._startLoop(); };
  if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('visibilitychange', this._vis);
  if (this._playing) this._startLoop();
}
_unmount() {
  this._playing = false; this._stopLoop();
  if (this._ro) this._ro.disconnect(); if (this._io) this._io.disconnect(); this._ro = this._io = null;
  if (this._vis && typeof document !== 'undefined' && document.removeEventListener) document.removeEventListener('visibilitychange', this._vis);
  this._vis = null; this._cv = null;
}
componentWillUnmount() { this._unmount(); this._rootRef(null); }
componentDidUpdate() { this._paint(); this._measure(); }      // palette, layer, arm, step: the drawing follows the state; the ring its target
// ---------------------------------------------------------------- the tours' ring (measured from data-tour="<target>")
_rootRef(el) {
  var self = this;
  if (el) { this._root = el; this._onResize = this._onResize || function () { self._measure(); };
    if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('resize', this._onResize); this._measure(); }
  else { if (this._onResize && typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('resize', this._onResize); this._root = null; }
}
_measure() {
  var s = this.state || {}, st = s.tour, step = st && this._tr().tourStep(this._tours(), st);
  if (!step || !this._root || !this._root.querySelector) { if (s.ring && !st) this.setState({ ring: null }); return; }
  var el = this._root.querySelector('[data-tour="' + step.target + '"]'); if (!el || !el.getBoundingClientRect) return;
  var key = st.id + ':' + st.i;
  if (this._scrolledKey !== key && el.scrollIntoView) { this._scrolledKey = key; el.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: this._reduced ? 'auto' : 'smooth' }); }
  var r = el.getBoundingClientRect(), R = this._root.getBoundingClientRect(), vw = (typeof window !== 'undefined' && window.innerWidth) || 1440, vh = (typeof window !== 'undefined' && window.innerHeight) || 900;
  var ring = { key: key, x: Math.round(r.left - R.left - 6), y: Math.round(r.top - R.top - 6), w: Math.round(r.width + 12), h: Math.round(r.height + 12),
    // the coach card goes to the corner away from the target's centre, so it never covers it
    left: r.left + r.width / 2 > vw / 2, top: r.top + r.height / 2 > vh / 2 };
  var o = s.ring;
  if (!o || o.key !== ring.key || o.x !== ring.x || o.y !== ring.y || o.w !== ring.w || o.h !== ring.h || o.left !== ring.left || o.top !== ring.top) this.setState({ ring: ring });
}
// ---------------------------------------------------------------- the tours' actions and predicates
_navTo(nav, t) { this._halt(); this._setT(t, { playing: false, nav: nav }); }
_next() { var e = this._ends().filter(function (x) { return x > this._curT() + 1; }, this)[0]; this._navTo('next', e == null ? this._total() : e); }
_prev() { var b = [0].concat(this._ends()).filter(function (x) { return x < this._curT() - 1; }, this); this._navTo('prev', b.length ? b[b.length - 1] : 0); }
_chip(k) { this._navTo('chip', this._ends()[k]); }
_pickArm(a, extra) { this._halt(); this._t = 0; this.setState(Object.assign({ arm: a, t: 0, playing: false, sel: null }, extra || {})); }
_maps() {
  if (this._tourDo) return;
  var self = this, ends = function () { return self._ends(); }, S = function () { return self.state || {}; };
  this._tourDo = {
    useSynth: function () { self.setState({ src: 'synth' }); }, armA2: function () { self._pickArm('A2'); }, headA5: function () { self._pickArm('A5'); },
    play: function () { self._play(); }, pause: function () { self._pause(); }, next: function () { self._next(); }, prev: function () { self._prev(); },
    restart: function () { self._navTo('restart', 0); }, scrubHalf: function () { self._navTo('scrub', Math.round(self._total() / 2 / 10) * 10); },
    speed2: function () { self.setState({ speed: 2 }); }, chip5: function () { self._chip(5); },
    startA1: function () { self._pickArm('A1', { src: 'synth', nav: 'startA1' }); }, startA2: function () { self._pickArm('A2', { src: 'synth', nav: 'startA2' }); },
    startA5: function () { self._pickArm('A5', { src: 'synth', nav: 'startA5' }); }, startStrip: function () { self._pickArm('A1', { src: 'synth', nav: 'startStrip', layer: 'guided' }); },
    startLayers: function () { self.setState({ layer: 'guided', nav: 'startLayers' }); },
    startExplain: function () { self._halt(); self._t = ends()[0]; self.setState({ arm: 'A2', src: 'synth', layer: 'standard', t: ends()[0], playing: false, sel: null, nav: 'startExplain' }); },
    layerStd: function () { self.setState({ layer: 'standard' }); }, layerExp: function () { self.setState({ layer: 'expert' }); },
    layerAuth: function () { self.setState({ layer: 'author' }); }, layerGuided: function () { self.setState({ layer: 'guided' }); },
    selMetric: function () { self.setState({ sel: 'batch_size_metric' }); }, selClip: function () { self.setState({ sel: 'grad_clip' }); },
    palForest: function () { self.setState({ pal: 'forest' }); }, palRose: function () { self.setState({ pal: 'rose' }); }
  };
  this._tourOk = {
    isSynth: function () { return self._src() === 'synth'; }, isA2: function () { return self._arm() === 'A2'; }, isA5: function () { return self._arm() === 'A5'; },
    playing: function () { return !!S().playing; }, paused: function () { return !!S().played && !S().playing; },
    navNext: function () { return S().nav === 'next'; }, navPrev: function () { return S().nav === 'prev'; }, navScrub: function () { return S().nav === 'scrub'; },
    navRestart: function () { return S().nav === 'restart' && self._curT() === 0; }, speed2: function () { return S().speed === 2; },
    chip5: function () { return S().nav === 'chip' && self._curT() === ends()[5]; },
    startA1: function () { return S().nav === 'startA1' && self._arm() === 'A1' && self._src() === 'synth'; },
    startA2: function () { return S().nav === 'startA2' && self._arm() === 'A2' && self._src() === 'synth'; },
    startA5: function () { return S().nav === 'startA5' && self._arm() === 'A5' && self._src() === 'synth'; },
    startStrip: function () { return S().nav === 'startStrip' && self._arm() === 'A1' && self._src() === 'synth' && self._layer() === 'guided'; },
    startLayers: function () { return S().nav === 'startLayers' && self._layer() === 'guided'; },
    startExplain: function () { return S().nav === 'startExplain' && self._arm() === 'A2' && self._layer() === 'standard'; },
    layerStd: function () { return self._layer() === 'standard'; }, layerExp: function () { return self._layer() === 'expert'; },
    layerAuth: function () { return self._layer() === 'author'; }, layerGuided: function () { return self._layer() === 'guided'; },
    selMetric: function () { return S().sel === 'batch_size_metric'; }, selClip: function () { return S().sel === 'grad_clip'; },
    palForest: function () { return self._pal() === 'forest'; }, palRose: function () { return self._pal() === 'rose'; }
  };
  for (var k = 0; k < 8; k++) (function (k) { self._tourDo['ph' + k] = function () { self._chip(k); };
    self._tourOk['ph' + k] = function () { return self._curT() === ends()[k]; }; })(k);
}
_tourOkNow() { var s = this.state || {}, step = s.tour && this._tr().tourStep(this._tours(), s.tour); this._maps();
  return !!(step && (!step.expect || (this._tourOk[step.expect] && this._tourOk[step.expect]()))); }
// ---------------------------------------------------------------- the values of the markup
renderVals() {
  var self = this, s = this.state || {}, arm = this._arm(), layer = this._layer(), pal = this._pal(), ST = this._story(), NM = this._names();
  var LK = ['guided', 'standard', 'expert', 'author'].indexOf(layer), segs = this._segs.bind(this), nm = this._nm.bind(this);
  if (!this._refCb) this._refCb = function (el) { if (el) self._mount(el); else self._unmount(); };
  var t = this._curT(), T = this._total(), ph = this._phaseAt(t), ends = this._ends(), PHD = ST.PH[ph.i];
  var chip = function (on) { return { bg: on ? 'var(--accent)' : 'transparent', fg: on ? 'var(--on-accent)' : 'var(--ink)', bd: on ? 'var(--accent)' : 'var(--hair2)' }; };
  var pickArm = function (a) { return function () { self._pickArm(a); }; };
  var arms = ['A1', 'A2', 'A5'].map(function (a) { var c = chip(a === arm); return { label: NM.arms[a], summary: NM.arm_summary[a], on: a === arm,
    bg: c.bg, fg: c.fg, bd: c.bd, pick: pickArm(a) }; });
  var layers = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']].map(function (q) {
    var c = chip(q[0] === layer); return { label: q[1], on: q[0] === layer, bg: c.bg, fg: c.fg, bd: c.bd,
      pick: function () { self.setState({ layer: q[0] }); } }; });
  var PD = this._palData();
  var palettes = [['forest', 'Forest'], ['teal', 'Teal'], ['rose', 'Rose'], ['olive', 'Olive']].map(function (q) {
    return { name: q[1], ground: PD[q[0]].ground, accent: PD[q[0]].accent, ring: pal === q[0] ? 'var(--ink)' : 'transparent', on: pal === q[0],
      pick: function () { self.setState({ pal: q[0] }); } }; });
  var speed = s.speed || 1;
  var speeds = [[0.5, '0.5×'], [1, '1×'], [2, '2×']].map(function (q) { var c = chip(q[0] === speed);
    return { label: q[1], on: q[0] === speed, bg: c.bg, fg: c.fg, bd: c.bd, pick: function () { self.setState({ speed: q[0] }); } }; });
  var phases = ST.PH.map(function (q, k) { var on = k === ph.i, c = chip(on);
    return { n: String(k + 1), title: q.title, on: on, bg: c.bg, fg: c.fg, bd: c.bd, aria: 'Step ' + (k + 1) + ': ' + q.title,
      pick: function () { self._chip(k); } }; });
  // captions: cumulative over the layers
  var C = ST.phase(PHD.id, arm), cap = [{ label: 'What happens', text: C.g }];
  if (LK >= 1) cap.push({ label: 'What interacts and what changes', text: C.s });
  if (LK >= 2) cap.push({ label: 'In formulas', text: C.e }, { label: 'Where the code reads it', text: C.code });
  if (LK >= 3) cap.push({ label: 'What the arm fixes', text: C.a });
  var caption = cap.map(function (c) { var mono = c.label === 'Where the code reads it'; return { label: c.label, textS: segs(nm(c.text)), mono: mono, plainp: !mono }; });
  // the inspector: the selected arm, term or setting, from the shared texts
  var sel = s.sel || arm;
  var items = [];
  items.push({ id: 'arm_' + arm, kind: 'Arm', label: NM.arms[arm] + ': ' + NM.arm_summary[arm], value: '' });
  var syn = this._src() === 'synth', val = function (q, x) { return syn ? (ST.SYNVAL[q.id] || ST.SYN_SEARCHED) : x; };
  ((ST.STEPPARAMS[PHD.id] || {})[arm] || []).forEach(function (q) { items.push({ id: q.id, kind: 'Used in this step', label: self._explain(q.id, layer).name, value: val(q, q.v) }); });
  ST.TERMS[arm].forEach(function (id) { items.push({ id: id, kind: 'Term', label: self._explain(id, layer).name, value: '' }); });
  if (LK >= 1) ST.PARAMS[arm].forEach(function (q) { if (!q.deep || LK >= 2) items.push({ id: q.id, kind: 'Setting', label: self._explain(q.id, layer).name, value: val(q, LK >= 2 && q.vx ? q.vx : q.v) }); });
  if (LK >= 2) ST.SHARED.forEach(function (q) { items.push({ id: q.id, kind: 'Shared setting', label: self._explain(q.id, layer).name, value: val(q, q.v) }); });
  var seenIds = {}; items = items.filter(function (it) { if (seenIds[it.id]) return false; seenIds[it.id] = 1; return true; });
  var selId = sel === arm ? 'arm_' + arm : sel; if (!items.some(function (it) { return it.id === selId; })) selId = 'arm_' + arm;
  var X = this._explain(selId, layer);
  var list = items.map(function (it) { var on = it.id === selId;
    return { kind: it.kind, labelS: segs(nm(it.label)), valueS: segs(it.value), hasValue: !!it.value, on: on, bg: on ? 'var(--sel)' : 'transparent',
      id: it.id, pick: function () { self.setState({ sel: it.id }); } }; });
  // the strip: three columns, rows in plain words (guided, standard) or symbols (expert, author)
  var strip = ST.STRIP.map(function (r) { return { k: r[0], cells: [0, 1, 2].map(function (j) { var a = ['A1', 'A2', 'A5'][j];
    return { textS: segs(LK >= 2 ? r[2][j] : r[1][j]), bg: a === arm ? 'var(--sel)' : 'transparent' }; }) }; });
  var heads = ['A1', 'A2', 'A5'].map(function (a) { var c = chip(a === arm); return { label: NM.arms[a], summary: NM.arm_summary[a], bg: c.bg, fg: c.fg, bd: c.bd, on: a === arm, pick: pickArm(a) }; });
  var pc = chip(!!s.playing);
  var TOURS = this._tours(), TR = this._tr(); this._maps();
  if (!this._rootCb) this._rootCb = function (el) { self._rootRef(el); };
  var CV = TR.tourView(TOURS, s.tour || null, layer, this._tourOkNow()), ring = s.ring, ringOn = CV.on && ring && ring.key === (s.tour.id + ':' + s.tour.i);
  var tc = chip(!!s.tourMenu || !!s.tour);
  return {
    pal: pal, layers: layers, palettes: palettes, arms: arms, setCanvas: this._refCb,
    armName: NM.arms[arm], armSummary: NM.arm_summary[arm],
    canvasAria: 'Animated drawing of one training step of arm ' + NM.arms[arm] + ': ' + PHD.title + '. Illustrative.',
    playLabel: s.playing ? 'Pause' : (t >= T ? 'Replay' : 'Play'), playing: !!s.playing, playBg: pc.bg, playFg: pc.fg, playBd: pc.bd,
    play: function () { if (self._playing) self._pause(); else self._play(); },
    next: function () { self._next(); }, prev: function () { self._prev(); }, restart: function () { self._navTo('restart', 0); },
    scrubMax: T, scrubV: Math.round(t), scrub: function (e) { self._navTo('scrub', Number(e.target.value)); },
    speeds: speeds, phases: phases, stepNo: String(ph.i + 1), stepOf: String(ST.PH.length), stepTitle: PHD.title,
    timeLabel: (t / 1000).toFixed(1) + ' / ' + (T / 1000).toFixed(1) + ' s at ' + speed + '×',
    caption: caption,
    list: list, insKind: (items.filter(function (it) { return it.id === selId; })[0] || {}).kind || 'Arm',
    insTitleS: segs(nm(selId.indexOf('arm_') === 0 ? NM.arms[arm] + ': ' + NM.arm_summary[arm] : X.name)),
    insUnit: X.unit, hasUnit: !!X.unit, insSecs: X.sections.map(function (q) { return { label: q.label, textS: segs(nm(q.text)) }; }),
    heads: heads, strip: strip, showStripNote: LK >= 2,
    defaultsNote: syn ? 'Values from the ' + NM.presets.synth.toLowerCase() + ' where the synthetic project fixes them; the others are set by its searches.' : 'Values are the defaults of the arms’ runner; a search sets its own.',
    hasDefaultsNote: LK >= 1 || syn,
    srcs: [['runner', 'Runner defaults'], ['synth', NM.presets.synth]].map(function (q) { var on = self._src() === q[0], c = chip(on);
      return { label: q[1], on: on, bg: c.bg, fg: c.fg, bd: c.bd, pick: function () { self.setState({ src: q[0] }); } }; }),
    synOn: syn, synTitle: NM.presets.synth, synFacts: syn ? ST.SYNFACTS.map(function (f) { return { k: f[0], textS: segs(nm(f[1])) }; }) : [],
    setRoot: this._rootCb, tutBg: tc.bg, tutFg: tc.fg, tutBd: tc.bd, tutPressed: !!s.tourMenu,
    tutToggle: function () { self.setState({ tourMenu: !(self.state || {}).tourMenu }); },
    tourMenuOn: !!s.tourMenu, tourData: TOURS.data,
    tourList: TR.tourList(TOURS).map(function (q) { return { title: nm(q.title), about: nm(q.about), minutes: q.minutes, steps: q.steps,
      pick: function () { self._scrolledKey = null; self.setState({ tour: { id: q.id, i: 0 }, tourMenu: false, ring: null }); } }; }),
    coachOn: CV.on, coachTitle: nm(CV.title), coachCount: CV.count, coachStepS: segs(nm(CV.stepTitle)), coachTextS: segs(nm(CV.text)),
    coachDoOn: CV.hasAction, coachWaiting: CV.waiting, coachNextOff: !CV.canNext, coachBackOff: CV.isFirst, coachNextLabel: CV.isLast ? 'Finish' : 'Next',
    coachDo: function () { var st = self._tr().tourStep(TOURS, (self.state || {}).tour); self._maps(); if (st && st.action && self._tourDo[st.action]) self._tourDo[st.action](); },
    coachNext: function () { if (!self._tourOkNow()) return; self.setState({ tour: self._tr().tourNext(TOURS, (self.state || {}).tour) }); },
    coachBack: function () { var st = (self.state || {}).tour; if (st) self.setState({ tour: self._tr().tourPrev(TOURS, st) }); },
    coachEnd: function () { self.setState({ tour: null, ring: null }); },
    coachL: ring && ring.left ? '16px' : 'auto', coachR: ring && ring.left ? 'auto' : '16px', coachT: ring && ring.top ? '16px' : 'auto', coachB: ring && ring.top ? 'auto' : '16px',
    ringOn: !!ringOn, ringX: ringOn ? ring.x : 0, ringY: ringOn ? ring.y : 0, ringW: ringOn ? ring.w : 0, ringH: ringOn ? ring.h : 0
  };
}
}
