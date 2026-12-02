// node emb_check.js [frame] : the Embeddings layout checked by the kit's own check (kit_check.js: GD1-GD11, V1, V5.4,
// V8.1), then the layout's numbers: every number the steps compute in the frame, at the default parameters and in the
// four examples, against the seeded script's independent Python computation (emb_ref.json), and the layout's own rules
// (V15: the dimension view on the map, the path, the witness and the null map; the encoder in the top bar; the keys).
// Usage: flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js
'use strict';
const fs = require('fs');
const K = require(__dirname + '/../shared/kit/kit_check.js');
const OUT = '/home/claude/work/frames_d232/emb';
const F = K.load(process.argv[2] || OUT + '/Embeddings.dc.html');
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
  need(close(R.load.rank_sim, X.rank_sim, 1e-6), tag + ' effective rank'); arr(R.load.ev_sim, X.ev_sim, tag + ' spectrum', 1e-5, 1e-9);
  need(close(R.test.med, X.med, 1e-6), tag + ' median distance'); numbers += 12;
  X.recs.forEach((xr, r) => { const t = R.test.recs[r], tg = tag + ' rec ' + (r + 1);
    arr(t.t, xr.t, tg + ' window statistics', 1e-6); arr(t.p, xr.p, tg + ' p', 1e-9, 1e-9); arr(t.null, xr.null, tg + ' null', 1e-6);
    need(JSON.stringify(t.flag) === JSON.stringify(xr.flag) && t.k_flag === xr.k_flag && t.k_crit === xr.k_crit, tg + ' flags and the binomial quantile');
    need(close(t.T, xr.T, 1e-6) && close(t.p_group, xr.p_group, 1e-9) && close(t.crit, xr.crit, 1e-6), tg + ' the recording\'s statistic, p and the null\'s quantile');
    need(close(R.load.recs[r].rank_real, xr.rank_real, 1e-6), tg + ' real effective rank'); numbers += 3 * xr.t.length + xr.null.length + 5; });
  // the recording-specific steps (neighbours, witness, null map) for each recording of the kit's subject chooser
  const subjects = c._L().topbar.subject.options.map(o => o.id);
  subjects.forEach((sid, r) => { const cs = r ? F.mk({ example: ex, layer: 'author', subject: sid }) : c; if (r) { F.render(cs); cs._runGo(); cs._flush(); F.render(cs, 'ran ' + ex + ' ' + sid); }
  need(cs._S().subject === sid, tag + ': the subject is ' + sid); const RR = cs._results(), x0 = X.recs[r], tg = tag + ' ' + sid;
  RR.nbrs.nn.forEach((q, j) => { need(JSON.stringify(q.map(z => z[0])) === JSON.stringify(x0.nn[j].map(z => z[0])), tg + ' neighbours of window ' + (j + 1)); arr(q.map(z => z[1]), x0.nn[j].map(z => z[1]), tg + ' neighbour distances', 1e-6); });
  need(close(RR.nbrs.ref, X.nn_ref, 1e-6), tg + ' the simulations\' nearest distance'); numbers += 10 * x0.nn.length;
  ['pca', 'contrast'].forEach(k => { const w = RR.witness.sp[k], xw = x0.witness[k], nm = RR.nullmap[k], tag = tg;
    arr(w.ext, X.space[k].ext, tag + ' ' + k + ' grid extent', 1e-6); arr(w.g, xw.g, tag + ' ' + k + ' witness', 1e-5);
    need(close(w.rho, xw.rho, 1e-5) && w.faithful === xw.faithful, tag + ' ' + k + ' slice fidelity ' + w.rho + ' vs ' + xw.rho); arr(w.scope, xw.scope, tag + ' ' + k + ' scope', 1e-6);
    arr(nm.obs, xw.obs, tag + ' ' + k + ' observed field', 1e-5); arr(nm.rel, xw.rel, tag + ' ' + k + ' field / threshold', 1e-5);
    need(close(nm.t_neg, xw.t_neg, 1e-6) && close(nm.t_pos, xw.t_pos, 1e-6) && close(nm.gv, xw.gv, 1e-6) && close(nm.pt_neg, xw.pt_neg, 1e-6) && nm.flag === xw.flag, tag + ' ' + k + ' thresholds and the point level');
    need(nm.n_neg === xw.n_neg && nm.n_pos === xw.n_pos, tag + ' ' + k + ' cells beyond the thresholds'); numbers += 3 * xw.g.length + 12; });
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
process.exit(K.report(F));
