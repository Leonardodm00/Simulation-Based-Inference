// node emb_check.js [frame] : the Embeddings layout checked by the kit's own check (kit_check.js: GD1-GD11, V1, V5.4,
// V8.1), then the layout's numbers: every number the steps compute in the frame, at the default parameters and in the
// four examples, against the seeded script's independent Python computation (emb_ref.json), and the layout's own rules
// (V15: the dimension view on the map, the path, the witness and the null map; the encoder in the top bar; the keys).
// Last, the drawings apart from the illustrative data (C): with the marked blocks cut as the application's build cuts them the
// layout has no computation and no example; given the frame's values it draws, says and lists exactly what the frame does;
// without a value every panel is empty with its reason; each value taken away in turn: no throw, no number made up.
// Usage: flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js
'use strict';
const fs = require('fs');
const K = require(__dirname + '/../shared/kit/kit_check.js');
const OUT = '/home/claude/work/frames_d232/emb';
const FRAME = process.argv[2] || OUT + '/Embeddings.dc.html', F = K.load(FRAME);
K.all(F);
const need = F.need, REF = JSON.parse(fs.readFileSync(OUT + '/data/emb_ref.json', 'utf8')), REF_T = JSON.parse(fs.readFileSync(OUT + '/data/emb_data.json', 'utf8')).meta.recs.map(q => q.T);
// the data are stored with six significant digits: every comparison allows a relative 1e-4 (and 2e-5 absolute for p-values)
function close(a, b, rel, abs) { rel = Math.max(rel || 0, 1e-4); return Math.abs(a - b) <= Math.max(abs || 2e-5, rel * Math.max(Math.abs(a), Math.abs(b))); }
function arr(a, b, tag, rel, absScale) { if (!a || !b || a.length !== b.length) { need(false, tag + ': length ' + (a && a.length) + ' vs ' + (b && b.length)); return; }
  const sc = absScale !== undefined ? absScale : 1e-4 * Math.max(...b.map(Math.abs)); let bad = -1;
  for (let i = 0; i < a.length; i++) if (!close(a[i], b[i], rel, sc)) { bad = i; break; } need(bad < 0, tag + (bad >= 0 ? ': at ' + bad + ' ' + a[bad] + ' vs ' + b[bad] : '')); }
let numbers = 0;
['well', 'bulk', 'support', 'collapsed'].forEach(ex => {
  const c = F.mk({ example: ex, layer: 'author' }); F.render(c); c._runGo(); c._flush(); F.render(c, 'ran ' + ex);
  const R = c._results(), X = REF.ex[ex], tag = 'numbers ' + ex;
  need(['load', 'test', 'witness', 'nullmap', 'nbrs'].every(s => s in R), tag + ': every step ran');
  // the projections' variance and the trustworthiness for 1, 2 and 3 dimensions
  ['pca', 'contrast'].forEach(k => { arr(R.load.spaces[k].held.slice(0, 3), X.space[k].held.slice(0, 3), tag + ' ' + k + ' held', 1e-4); });
  Object.keys(X.trust).forEach(k => need(close(R.load.trust[k], X.trust[k], 1e-3, 5e-4), tag + ' trustworthiness ' + k + ': ' + R.load.trust[k] + ' vs ' + X.trust[k]));
  need(close(R.load.rankSim, X.rank_sim, 1e-6), tag + ' effective rank'); arr(R.load.evSim, X.ev_sim, tag + ' spectrum', 1e-5, 1e-9);
  need(close(R.test.sim.med, X.med, 1e-6), tag + ' median distance'); numbers += 12;
  X.recs.forEach((xr, r) => { const t = R.test.sim.recs[r], tg = tag + ' rec ' + (r + 1);
    arr(t.t, xr.t, tg + ' window statistics', 1e-6); arr(t.p, xr.p, tg + ' p', 1e-9, 1e-9); arr(t.nullT, xr.null, tg + ' null', 1e-6);
    need(JSON.stringify(t.flag) === JSON.stringify(xr.flag) && t.kFlag === xr.k_flag && t.kCrit === xr.k_crit, tg + ' flags and the binomial quantile');
    need(close(t.T, xr.T, 1e-6) && close(t.pOneGroup, xr.p_group, 1e-9) && close(t.crit, xr.crit, 1e-6), tg + ' the recording\'s statistic, p and the null\'s quantile');
    need(close(R.load.sim.recs[r].rank_real, xr.rank_real, 1e-6), tg + ' real effective rank'); numbers += 3 * xr.t.length + xr.null.length + 5; });
  // the recording-specific steps (neighbours, witness, null map) for each recording of the kit's subject chooser
  const subjects = c._L().topbar.subject.options.map(o => o.id);
  subjects.forEach((sid, r) => { const cs = r ? F.mk({ example: ex, layer: 'author', subject: sid }) : c; if (r) { F.render(cs); cs._runGo(); cs._flush(); F.render(cs, 'ran ' + ex + ' ' + sid); }
  need(cs._S().subject === sid, tag + ': the subject is ' + sid); const RR = cs._results(), x0 = X.recs[r], tg = tag + ' ' + sid;
  RR.nbrs.nn.forEach((q, j) => { need(JSON.stringify(q.map(z => z[0])) === JSON.stringify(x0.nn[j].map(z => z[0])), tg + ' neighbours of window ' + (j + 1)); arr(q.map(z => z[1]), x0.nn[j].map(z => z[1]), tg + ' neighbour distances', 1e-6); });
  need(close(RR.nbrs.ref, X.nn_ref, 1e-6), tg + ' the simulations\' nearest distance'); numbers += 10 * x0.nn.length;
  ['pca', 'contrast'].forEach(k => { const w = RR.witness.sp[k], xw = x0.witness[k], nm = RR.nullmap.sp[k], tag = tg;
    arr([w.x0, w.x1, w.y0, w.y1], X.space[k].ext, tag + ' ' + k + ' grid extent', 1e-6); arr(w.v, xw.g, tag + ' ' + k + ' witness', 1e-5);
    need(close(w.rho, xw.rho, 1e-5) && w.faithful === xw.faithful, tag + ' ' + k + ' slice fidelity ' + w.rho + ' vs ' + xw.rho); arr(w.scope, xw.scope, tag + ' ' + k + ' scope', 1e-6);
    arr(nm.sim.obs, xw.obs, tag + ' ' + k + ' observed field', 1e-5); arr(nm.rel, xw.rel, tag + ' ' + k + ' field / threshold', 1e-5);
    need(close(nm.tNeg, xw.t_neg, 1e-6) && close(nm.tPos, xw.t_pos, 1e-6) && close(nm.subregions[0].value, xw.gv, 1e-6) && close(nm.pointTNeg, xw.pt_neg, 1e-6) && nm.subregions[0].flag === xw.flag, tag + ' ' + k + ' thresholds and the point level');
    need(nm.nNeg === xw.n_neg && nm.nPos === xw.n_pos, tag + ' ' + k + ' cells beyond the thresholds'); numbers += 3 * xw.g.length + 12; });
  need(cs._time().T === REF_T[r], tg + ': the time axis is the recording\'s (' + cs._time().T + ' s)'); });
  // the verdicts are the examples' (bulk fails, support is a support failure, well passes, collapsed: weak evidence)
  const S = c._S('test'), st = c._status('test'), info = c._infoParts('test')[0];
  need(info.head === 'This result', tag + ': "This result" after the run');
  const want = { well: /Consistent/, bulk: /Discrepant/, support: /support failure/, collapsed: /weak evidence/ }[ex];
  need(want.test(st.reason) && want.test(JSON.stringify(info)), tag + ': the test\'s verdict in its status popover and information');
  need((ex === 'collapsed') === (c._status('rank').kind === 'flag') && (ex === 'collapsed') === (c._status('map').kind === 'flag'), tag + ': the collapse flags the map and the rank');
  need(/1, 2 and 3 dimensions/.test(c._status('map').reason), tag + ': the map\'s fidelity for the dimensions in its status popover');
});
console.log('numbers compared with the Python reference: ' + numbers);
// V15: the dimension view on the map, the path, the witness and the null map; t-SNE in 1, 2 and 3 dimensions
{ const c = F.mk({ layer: 'author' }); F.render(c); c._runGo(); c._flush();
  const Lay = c._L(); ['map', 'path', 'witness', 'nullmap'].forEach(id => { const p = Lay.panels.filter(q => q.id === id)[0]; need(p && typeof p.view === 'function' && !p.dims, 'V15: ' + id + ' is the kit\'s dimension view in 1D, 2D, 3D'); });
  ['pca', 'contrast', 'tsne'].forEach(k => { c.setState({ more: { map: { space: k } } }); const sp = c._viewSpec('map'); need(sp && sp.comps.length >= 3 && sp.pts.every(q => q.c.length >= 3), 'V15: ' + k + ' has three components'); });
  c.setState({ more: { witness: { space: 'contrast' } } }); const ws = c._viewSpec('witness'); need(ws.field && ws.field.comps.join() === '0,1' && ws.field.v.length === ws.field.nx * ws.field.ny, 'GD10: the witness is a field on the plane of the first two axes');
  const ns = c._viewSpec('nullmap'); need(ns.field && ns.field.ramp === 'div' && ns.field.lo === -2 && ns.field.hi === 2, 'V15: the null map as a signed field around its thresholds');
  // the navigator's marks are the path's points: one selection
  const marks = Lay.time.marks(c._S()), ps = c._viewSpec('path').pts; need(marks.every(m => ps.some(q => q.id === m.id)), 'V15: every window of the navigator is a point of the path (the kit\'s selection API)');
  c.kitSelect([marks[3].id], 'set'); need(c._viewSpec('map').sel[marks[3].id] && c._viewSpec('path').sel[marks[3].id], 'V15: a window chosen on the navigator is selected on the map and the path');
  // the fidelity of what is shown (S.viewState): the dimension and the axes
  c.kitSetView('map', 'space', 'pca'); c.setState({ dims: Object.assign({}, c._st().dims, { map: 2 }) }); F.render(c);
  need(/Shown \(2D\): PC1 and PC2 hold \d+\.\d %/.test(c._status('map').reason), 'D: the map\'s status names the shown axes: ' + c._status('map').reason.slice(0, 60));
  c.setState({ dims: Object.assign({}, c._st().dims, { map: 1 }) }); F.render(c); need(/Shown \(1D\): PC1 holds/.test(c._status('map').reason), 'D: and in 1D');
  c.kitSetView('map', 'space', 'tsne'); c.setState({ dims: Object.assign({}, c._st().dims, { map: 3 }) }); F.render(c); need(/Shown \(3D\): t-SNE 1, t-SNE 2 and t-SNE 3, trustworthiness/.test(c._status('map').reason), 'D: t-SNE\'s trustworthiness on the shown axes'); c.kitSetView('map', 'space', 'pca');
  need(JSON.stringify(c._viewSpec('nullmap').field.contours) === '[-1,1]' && c._viewSpec('nullmap').field.label && c._viewSpec('witness').field.label, 'C, B: the null map\'s thresholds as contours, colour bars on both fields');
  // feeds: the map, the path, the witness and the null map are drawn from the data before any run, in 1, 2 and 3 dimensions
  { const c0 = F.mk({ layer: 'author' }); F.render(c0); ['map', 'path', 'witness', 'nullmap'].forEach(id => { const p = Lay.panels.filter(q => q.id === id)[0]; need(!p.step && p.feeds && p.feeds.length, 'X8: ' + id + ' feeds its steps');
      [1, 2, 3].forEach(d => { let ok = true; try { c0.setState({ dims: Object.assign({}, c0._st().dims, { [id]: d }) }); F.render(c0, id + ' ' + d + 'D before the run'); ok = !!c0._viewSpec(id); } catch (e) { ok = false; } need(ok, 'V15: ' + id + ' in ' + d + 'D before the run'); }); });
    need(!c0._viewSpec('witness').field && !c0._viewSpec('nullmap').field, 'V15: no field before its step ran');
    const mv = c0._moreRows('map'), ts = mv.filter(r => r.name === 'Projection')[0].opts.filter(o => o.label === 't-SNE')[0]; need(ts.dis && /comes with the step/.test(ts.title), 'X5: t-SNE disabled with its reason before the run'); }
  // one view value in two places: the card "Map" and the map's "more"
  need(Lay.cards && Lay.cards[0].rows().map(r => r.more).join() === 'map.space,map.by', 'X9: the card shows the map\'s projection and colour');
  c.kitSetView('map', 'space', 'contrast'); need(c._S('map').view.space === 'contrast' && c._S().views.map.space === 'contrast', 'X9: kit.setView sets the one value'); c.kitSetView('map', 'space', 'pca');
  // the subject chooser holds the recording; the top bar keeps the model and the encoder
  need(Lay.topbar.subject.options.map(o => o.id).join() === 'culture_01,culture_02' && Lay.topbar.items.every(q => !/^culture_/.test(q.text)), 'X11: the recordings in the subject chooser, not in the items');
  // the encoder in the top bar; colour only; the keys under embeddings
  need(Lay.topbar.items.map(q => q.text).join(' ').indexOf('conditional on the encoder member_0.safetensors') >= 0, 'V15: "conditional on the encoder <checkpoint>" in the top bar\'s items');
  need(Lay.params.every(q => /^embeddings\./.test(q.key)), 'GD7: every key under embeddings');
  { const SH = JSON.parse(fs.readFileSync(__dirname + '/../shared/kit/placeholder_model.json', 'utf8')), F2 = ['id', 'name', 'symbol', 'unit', 'range'];
    need(Lay.model.placeholder && Lay.model.name === SH.name && Lay.model.parameters.length === SH.parameters.length, 'GD11: the frames\' one placeholder model (' + SH.parameters.length + ' parameters), marked placeholder');
    SH.parameters.forEach((q, i) => { const m = Lay.model.parameters[i]; need(m && F2.every(k => JSON.stringify(m[k]) === JSON.stringify(q[k])) && c._pname(i) === q.name, 'GD11: parameter ' + (i + 1) + ' is the shared file\'s ' + q.name); }); }
  ['map', 'test', 'rank', 'path', 'nbrs', 'witness', 'nullmap'].forEach(id => { const p = Lay.panels.filter(q => q.id === id)[0]; need(p.info && p.info.read.length >= 3 && p.info.sources.length >= 1 && p.info.what.formal, 'GD3: ' + id + ' information in full'); }); }
// D-243: the four view panels are independent: panning, zooming and rotating one leaves every other's camera and drawing
// unchanged (each ordered pair, 1D / 2D / 3D, the kit's wheel and drag handlers, after a run; selection, hover, the time
// window and the declared view options stay common). In the browser the kit's wheel listener is bound per canvas
// element (kit_core.js _cvRef) and outlives a change of the panel shown in it: see the README.
{ const c = F.mk({ layer: 'author' }); F.render(c); c._runGo(); c._flush(); const V = ['map', 'path', 'witness', 'nullmap'];
  const snap = id => { const o = c._proj[id]; return JSON.stringify({ cam: c._cam(id), p: o ? o.proj.map(q => [q.id, +q.x.toFixed(2), +q.y.toFixed(2)]) : null }); };
  const act = (id, kind) => { if (kind === 'wheel') { c._wheel(id)({ clientX: 120, clientY: 110, deltaY: -240, preventDefault() {} }); c._commitCam(id); }
    else { const ev = c._evts(id), alt = kind === 'pan'; ev.down({ clientX: 100, clientY: 100, button: 0, altKey: alt }); ev.move({ clientX: 150, clientY: 130, altKey: alt }); ev.move({ clientX: 180, clientY: 160, altKey: alt }); ev.up({ clientX: 180, clientY: 160, altKey: alt }); } };
  V.forEach(a => V.filter(b => b !== a).forEach(b => [1, 2, 3].forEach(dim => { c.setState({ arr: 'two-columns', slots: { s1: a, s2: b }, dims: { [a]: dim, [b]: dim }, cams: {}, zoom: null }); F.render(c);
    ['wheel', 'drag', 'pan'].forEach(kind => { const b0 = snap(b), a0 = snap(a); act(a, kind); F.render(c);
      need(snap(b) === b0, 'D-243: ' + kind + ' on ' + a + ' leaves ' + b + ' unchanged (' + dim + 'D)'); need(snap(a) !== a0, 'D-243: ' + kind + ' moves ' + a + ' itself (' + dim + 'D)'); }); }))); }
// the tours: every target rendered at its step, every action and predicate defined, each predicate holding after its action
{ const T = JSON.parse(fs.readFileSync(__dirname + '/embeddings.tours.json', 'utf8')); let n = 0;
  T.tours.forEach(t => { const c = F.mk({ layer: 'standard' }); F.render(c); const Lay = c._L();
    t.steps.forEach((s, i) => { n++; if (s.action) need(Lay.tourDo[s.action], 'tours: action ' + s.action); if (s.expect) need(Lay.tourOk[s.expect], 'tours: predicate ' + s.expect);
      if (s.action) { Lay.tourDo[s.action](c._kitApi(), c); c._flush(); } const R = F.render(c, 'tour ' + t.id + ' ' + i);
      need(R.rendered.has(s.target), 'tours: ' + t.id + ' step ' + (i + 1) + ' target rendered: ' + s.target);
      if (s.expect) need(Lay.tourOk[s.expect](c._S()), 'tours: ' + t.id + ' step ' + (i + 1) + ' holds after its action'); }); });
  const md = fs.readFileSync(__dirname + '/embeddings.md', 'utf8').split('\n').filter(l => /^\d+\. \*\*/.test(l)).length; need(md === n, 'tours: the written page has the tours\' ' + n + ' steps'); }
const src = ['emb_layout.js', 'emb_data.py', 'gen_emb.py', 'make_tours.py', 'emb_check.js', 'embeddings.tours.json', 'embeddings.md', 'README.md', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
// (C) the drawings apart from the illustrative data
{ const CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, text = fs.readFileSync(__dirname + '/emb_layout.js', 'utf8'), left = text.replace(CUT, '');
  const KD = JSON.parse(fs.readFileSync(OUT + '/data/emb_data.json', 'utf8')), code = F.code.replace(CUT, '').replace(/^var KIT_DATA = .*;$/m, 'var KIT_DATA = PAGE_DATA;'), DCL = Object.getPrototypeOf(F.Component), own = F.Component;
  const blocks = text.match(CUT); need(blocks.length === 4 && !/@illustrative|\/\/ @end/.test(left) && blocks.every(b => F.code.indexOf(b) > 0), 'C2: four marked blocks, whole, and the frame built with them');
  const words = left.replace(/^\s*\/\/.*$/gm, '').match(/\b(sq|kmean|k1|quantile|median|binomPpf|jacobiEig|effRank|rankTable|bandwidths|ext2|lift|factorsOf|cached|zSim|zReal|realOf|pictureOf|windowsOf|ri)\(|\b(SIMS|REST|OTHER|compute|computeNbrs|memo)\b|\b[DM]\.[A-Za-z_]+/g) || [];
  need(words.length === 0, 'C2: no generator and no name of the frame\'s data outside the marked blocks (' + words.join(', ') + ')');
  need(!/\bp_group\b|\bp_one\b/.test(left.replace(/^\s*\/\/.*$/gm, '').replace(/keys: '[^']*'/g, '')), 'the two forms of the test: no drawing uses the bare names p_group, p_one');
  function page(data, props) { F.Component = new Function('DCLogic', 'PAGE_DATA', code + '\nreturn Component;')(DCL, data); try { return F.mk(props); } finally { F.Component = own; } }
  // everything a panel shows: the canvas calls, the hit regions, the view, the legend, the status, the information, the count
  function shown(c, pid) { const p = c._P(pid), S = c._S(pid), log = [], t = { kitAxes: [] }, err = (c._cbErr || []).length;
    const ctx = new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length }); return function () { log.push([k].concat([].slice.call(arguments))); }; }, set(o, k, v) { o[k] = v; log.push([k, v]); return true; } });
    const hits = p.draw ? c._cb(p.draw, [ctx, { x: 0, y: 0, w: 640, h: 360 }, S, c._lib().D], [], pid + '.draw') : null, st = c._status(pid), spec = p.view ? c._viewSpec(pid) : null, V = Object.assign({}, spec); delete V.key; delete V._ek; delete V._segs;
    let viewErr = null; if (spec) try { c._lib().V.draw(ctx, { w: 640, h: 360 }, spec, c._cam(pid), S); } catch (e) { viewErr = String(e); }
    const out = { log: log, hits: hits, spec: spec && V, legend: c._legendOf(pid), status: [st.kind, st.reason], info: c._infoParts(pid), count: p.count ? p.count(S) : null };
    out.err = (c._cbErr || []).slice(err).concat(viewErr || []); out.text = JSON.stringify([log.filter(q => q[0] === 'fillText').map(q => q[1]), hits || 0, spec ? [spec.pts.map(q => q.name), spec.groups.map(q => q.name)] : 0, out.legend.map(q => q.name), out.status, out.info, out.count]); out.axes = t.kitAxes.length;
    const words = []; (function walk(v) { if (typeof v === 'string') words.push(v); else if (v && typeof v === 'object') Object.keys(v).forEach(k => { if (k !== 'color') walk(v[k]); }); })([out.log.filter(q => q[0] === 'fillText').map(q => q[1]), (hits || []).map(q => q.text), spec ? [spec.pts.map(q => q.name), spec.groups.map(q => q.name)] : 0, out.legend.map(q => q.name), out.status, out.info]);
    out.words = words; out.bare = words.filter(w => /\b(undefined|NaN|Infinity)\b/.test(w) || /(^|[:=<(,\u00b1] ?|about |of |holds? |are )null( |[,.;:)%]|$)/.test(w)); return out; }
  const around = c => { const L = c._L(), S = c._S(), n = L.popovers[0].blocks; return JSON.stringify([n[0].text(S), n[1].buttons[0].dis(S), n[2].rows(S), L.time.marks(S), L.time.activity(S), c._time(), L.time.minLen, L.topbar.items, L.topbar.subject, L.model, c._problems().map(q => [q.id, q.what])]); };
  const clean = v => { const o = Object.assign({}, v); delete o.sim; if (o.sp) { o.sp = Object.assign({}, o.sp); Object.keys(o.sp).forEach(k => { o.sp[k] = Object.assign({}, o.sp[k]); delete o.sp[k].sim; }); } return o; };
  // the other recording as the frame gives it: its windows on this one's axes, its test
  function otherData(E, T, r, id) { const at = r ? KD.meta.recs[0].n : 0, n = KD.meta.recs[r].n, cut = q => q ? q.real.slice(at, at + n) : null, W = KD.meta.win_s, s = E.sim.spaces;
    return { id: id, name: id, digest: 'other', win: [...Array(n).keys()].map(j => ({ w: j, c: null, k: j, t0: j * W, t1: (j + 1) * W })), pca: cut(s.pca), contrast: cut(s.contrast), tsne: cut(s.tsne), test: T ? T.sim.recs[r] : null }; }
  const pageData = other => ({ subjects: KD.meta.subjects, windowS: KD.meta.win_s, model: KD.model, other: other });
  function give(c, id, R, W) { const w = {}; Object.keys(R).forEach(k => { w[k] = Object.assign({}, W[k], { ex: null }); }); c.setState({ results: { [id]: R }, ranWith: { [id]: w } }); c._resLatest = null; c._ranLatest = null; return c; }
  const cleanAll = c => { const R = {}, R0 = c._results(); Object.keys(R0).forEach(k => { R[k] = clean(R0[k]); }); return R; };
  const SIDS = KD.meta.subjects.map(q => q.id);
  // the frame's own words: they stand on marked lines, and the page's information differs by them and by nothing else
  const plain = s => s.split('Positions and parameters of the neighbours: illustrative. ').join('').split('; the parameters shown here are illustrative').join('').split('emb_layout.js computeNbrs (not in the pipeline)').join('sbitool/embeddings.py, step nbrs').split('emb_layout.js (this panel)').join('sbitool/embeddings.py, step load');
  let same = 0;
  ['well', 'bulk', 'support', 'collapsed'].forEach(ex => SIDS.forEach((sid, r) => ['standard', 'author'].forEach(layer => { const a = F.mk({ example: ex, layer: layer, subject: sid }); F.render(a); a._runGo(); a._flush();
    const R0 = a._results(), b = page(pageData(otherData(R0.load, R0.test, 1 - r, SIDS[1 - r])), { layer: layer, subject: sid }); give(b, sid, cleanAll(a), a._ranWith());
    need(R0.test.pOneGroup === R0.test.sim.recs[r].pOneGroup && R0.test.pSubregionGroups === null && R0.test.discrepant === (R0.test.pOneGroup < R0.test.alpha) && R0.load.n === R0.load.win.length && R0.load.win.length === R0.test.t.length, 'the form: the value is this recording\'s, the test\'s two forms apart, ' + ex + ' ' + sid);
    need(b._L().steps.every(s => !s.compute) && !b._L().example && !b._L().tourDo.bulk && !b._L().tourDo.selectRun, 'C2: the cut layout has no computation, no example');
    [['pca', 'rec', 2, false], ['tsne', 'flag', 3, false], ['contrast', 'flag', 1, true]].forEach(v => { [a, b].forEach(c => { c.kitSelect(v[3] ? ['w' + (r + 1) + '_3'] : [], 'set'); c.setState({ more: { map: { space: v[0], by: v[1], nbrs: v[3] }, path: { space: v[0] }, witness: { space: v[3] ? 'contrast' : 'pca' }, nullmap: { space: v[3] ? 'contrast' : 'pca' } }, dims: { map: v[2], path: v[2], witness: v[2], nullmap: v[2] } }); });   // the window first: the view's key does not hold the chosen window (README, open points)
      a._L().panels.forEach(p => { same++; const x = shown(a, p.id), y = shown(b, p.id), k = ['log', 'hits', 'spec', 'legend', 'status', 'info', 'count'].filter(q => plain(JSON.stringify(x[q]) || '') !== (JSON.stringify(y[q]) || '')); need(!k.length && !x.err.length && !y.err.length && x.log.length > 20, 'C1: ' + p.id + ', ' + [ex, sid, layer].concat(v).join(', ') + ': the same picture and words from the values alone (' + k.concat(x.err, y.err).join('; ') + ')'); });
      need(around(a) === around(b), 'C1: the list of windows, the navigator, the top bar, the problems from the values alone, ' + [ex, sid, layer].concat(v).join(', ')); }); })));
  console.log('(C) panels compared, frame and cut layout: ' + same);
  // nothing given: before a run, and with a run that returned no value (the kit stores `true`)
  const EMPTY = /Nothing to draw( yet)?: /, IDS = ['map', 'test', 'rank', 'path', 'nbrs', 'witness', 'nullmap'];
  const blank = (c, id, tag) => { const s = shown(c, id), p = c._P(id), res = JSON.stringify(s.info[0]); need(!s.err.length && s.axes === 0 && !(s.hits || []).length && !s.spec && !s.legend.length && s.status[0] === 'needs' && EMPTY.test(s.status[1]) && EMPTY.test(res) && s.count === null && (!p.draw || s.log.filter(q => q[0] === 'fillText').map(q => q[1]).join(' ') === s.status[1]), 'C2: ' + id + ', ' + tag + ': empty, the reason in the picture, the status and the information (' + s.status.join(': ') + ' ' + s.err + ')'); };
  [{}, pageData(null)].forEach((data, i) => { const c = page(data, { layer: 'author' }); F.render(c, 'no data');
    need(c._L().panels.every(p => !p.view || c._viewSpec(p.id) === null) && !c._L().time.marks(c._S()).length && c._L().time.activity(c._S()) === null && !c._L().popovers[0].blocks[2].rows(c._S()).length && !(c._cbErr || []).length, 'C2: before a run without the frame\'s data: no picture, no window, no throw (' + (c._cbErr || []).join('; ') + ')');
    IDS.forEach(id => { const s = c._P(id), q = c._S(id); if (s.feeds) need(EMPTY.test(s.status(q).reason) && /run \u201cEmbeddings and projections\u201d/.test(s.status(q).reason), 'C2: ' + id + ' before a run says which step to run'); });
    c._runGo(); c._flush(); F.render(c, 'no data, run'); IDS.forEach(id => blank(c, id, i ? 'a run without values' : 'no data at all')); need(!(c._cbErr || []).length, 'C2: no data: nothing throws (' + (c._cbErr || []).join('; ') + ')'); });
  // a result of one step only: what rests on `load` stays empty
  { const a = F.mk({ layer: 'author' }); F.render(a); a._runGo(); a._flush(); const all = cleanAll(a), W = a._ranWith();
    ['test', 'witness', 'nullmap', 'nbrs'].forEach(id => { const b = give(page(pageData(null), { layer: 'author' }), SIDS[0], { [id]: all[id] }, W); ['map', 'path', 'witness', 'nullmap'].forEach(q => { if (c0(b, q)) need(false, 'C2: ' + q + ' drawn without load, with ' + id); }); need(!(b._cbErr || []).length, 'C2: only ' + id + ': nothing throws (' + (b._cbErr || []).join('; ') + ')'); });
    function c0(b, q) { return b._viewSpec(q) !== null; }
    // another recording whose test is not known is not shown as "not flagged"
    const R0 = a._results(), o = otherData(R0.load, null, 1, SIDS[1]); o.tsne = null; o.win = null; const b = give(page(pageData(o), { layer: 'author' }), SIDS[0], all, W); b.setState({ more: { map: { by: 'flag' } } });
    const sp = b._viewSpec('map'), g = sp.pts.filter(q => /^w2_/.test(q.id)); need(g.length === KD.meta.recs[1].n && g.every(q => sp.groups[q.g].name === SIDS[1] + ', not tested' && q.name.indexOf('(') < 0), 'C2: another recording without a test has its own group, its windows no invented time');
    b.setState({ more: { map: { space: 'tsne' } } }); need(b._viewSpec('map').pts.every(q => /^w1_/.test(q.id)), 'C2: another recording without t-SNE coordinates is left out there');
    const T2 = Object.assign({}, all.test, { discrepant: true, pOneGroup: 0.4, pSubregionGroups: 0.001 }), T3 = Object.assign({}, all.test, { discrepant: false, pOneGroup: 0.4, pSubregionGroups: 0.001, kFlag: 0 });
    b.setState({ more: {} }); give(b, SIDS[0], Object.assign({}, all, { test: T2 }), W); need(b._status('test').kind === 'flag' && /^Discrepant: p = 0\.400/.test(b._status('test').reason), 'the verdict is the value\'s, not a comparison of the page');
    give(b, SIDS[0], Object.assign({}, all, { test: T3 }), W); need(b._status('test').kind === 'ok' && /p = 0\.400/.test(b._status('test').reason) && !/0\.001/.test(JSON.stringify(b._infoParts('test')[0])), 'the p shown is the recording\'s as one group, never the subregions\''); }
  // each value taken away in turn (null, and NaN in place of every number of a list): the panel is as it was, or it says so
  const nan = v => typeof v === 'number' ? NaN : Array.isArray(v) ? v.map(nan) : v && typeof v === 'object' ? Object.keys(v).reduce((o, k) => { o[k] = nan(v[k]); return o; }, {}) : v;
  const put = (o, path, fn) => { const c = Array.isArray(o) ? o.slice() : Object.assign({}, o); c[path[0]] = path.length === 1 ? fn(o[path[0]]) : put(o[path[0]], path.slice(1), fn); return c; };
  let n = 0, kept = 0; ['well', 'support', 'collapsed'].forEach(ex => ['pca', 'tsne'].forEach(space => { const a = F.mk({ layer: 'author', example: ex }); F.render(a); a._runGo(); a._flush(); const all = cleanAll(a), W = a._ranWith(), o = otherData(a._results().load, a._results().test, 1, SIDS[1]);
    const mkB = R => { const b = give(page(pageData(o), { layer: 'author' }), SIDS[0], R, W); b.setState({ more: { map: { space: space, by: 'flag', nbrs: true }, path: { space: space } } }); return b; }, base = {}, less = {}, b0 = mkB(all); IDS.forEach(id => { base[id] = shown(b0, id).text; less[id] = {}; shown(b0, id).words.forEach(w => { [w, w.replace(/ \u00b7 [\d.]+ %$/, ''), w.replace(/ \([\d.]+ \u2013 [\d.]+ s\)/, ''), w.replace(/ \([\d.]+ \u2013 [\d.]+ s\)/g, '')].forEach(q => { less[id][q] = 1; }); }); });
    const paths = []; Object.keys(all).forEach(id => { const walk = (v, p, d) => { Object.keys(v).forEach(k => { if (k === 'digest') return; const q = p.concat(k); paths.push(q); const w = v[k]; if (w && typeof w === 'object' && !Array.isArray(w) && d < 4) walk(w, q, d + 1); }); }; walk(all[id], [id], 0); });
    [['nbrs', 'nn', 0], ['nbrs', 'theta', 0], ['nbrs', 'theta', 0, 0], ['test', 'flag', 3], ['test', 'p', 3], ['load', 'win', 2, 't0'], ['load', 'spaces', 'pca', 'real', 5]].forEach(q => paths.push(q));
    paths.forEach(path => [() => null, nan].forEach((fn, j) => { const b = mkB(put(all, path, fn)); let thrown = ''; try { around(b); } catch (e) { thrown = String(e); }
      need(!thrown, 'C2: the list, the navigator and the top bar with ' + path.join('.') + (j ? ' NaN' : ' null') + ': no throw (' + thrown + ')');
      IDS.forEach(id => { n++; const s = shown(b, id), eq = s.text === base[id], said = EMPTY.test(s.status[1]) || /not defined|are missing|has no|not known/.test(s.text), bad = s.bare.filter(w => !(w in less[id])), fewer = s.words.every(w => w in less[id]);   // fewer: nothing is said that the whole value does not say (a name without its times, an axis without its share)
           if (eq) kept++;
        need(!s.err.length && (eq || said || fewer) && !bad.length, 'C2: ' + id + ', ' + ex + ', ' + space + ', without ' + path.join('.') + (j ? ' (NaN)' : ' (null)') + ': as it was, or it says what is missing (' + (s.err[0] || '') + (bad.length ? ' a bare null or NaN: ' + bad[0].slice(0, 90) : '') + ')'); }); })); }));
  console.log('(C) values taken away, panels looked at: ' + n + ', of them unchanged: ' + kept); }
process.exit(K.report(F));
