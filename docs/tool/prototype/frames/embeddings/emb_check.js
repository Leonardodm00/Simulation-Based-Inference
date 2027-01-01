// node emb_check.js [frame] : the Embeddings layout checked by the kit's own check (kit_check.js: GD1-GD11, V1, V5.4,
// V8.1), then the layout's numbers: every number the steps compute in the frame, at the default parameters and in the
// four examples, against the seeded script's independent Python computation (emb_ref.json), and the layout's own rules
// (V15: the dimension view on the map, the path, the witness and the null map; the encoder in the top bar; the keys).
// Last, the drawings apart from the illustrative data (C): with the marked blocks cut as the application's build cuts them the
// layout has no computation and no example; given the frame's values it draws, says and lists exactly what the frame does;
// without a value every panel is empty with its reason; each value taken away in turn: no throw, no number made up.
// Then the two views (D: SPEC, wave V, block V4), with the kit's own checks of them (views, host, pageNeeds, pageFaults).
// Usage: flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js [frame]
'use strict';
const fs = require('fs');
const K = require(__dirname + '/../shared/kit/kit_check.js');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/emb/Embeddings.dc.html', OUT = require('path').dirname(FRAME);   // the data beside the frame
const F = K.load(FRAME);
K.all(F);
const need = F.need, REF = JSON.parse(fs.readFileSync(OUT + '/data/emb_ref.json', 'utf8')), REF_D = JSON.parse(fs.readFileSync(OUT + '/data/emb_data.json', 'utf8')), REF_T = REF_D.meta.recs.map(q => q.T);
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
  need(close(R.load.rankSim, X.rank_sim, 1e-6), tag + ' effective rank'); arr(R.load.evSim, X.ev_sim, tag + ' spectrum', 1e-5, 1e-9);
  need(close(R.test.sim.med, X.med, 1e-6), tag + ' median distance among the reference embeddings'); numbers += 2;
  // every step for each recording of the kit's subject chooser: each is projected and tested by itself
  const subjects = c._L().topbar.subject.options.map(o => o.id);
  subjects.forEach((sid, r) => { const cs = r ? F.mk({ example: ex, layer: 'author', subject: sid }) : c; if (r) { F.render(cs); cs._runGo(); cs._flush(); F.render(cs, 'ran ' + ex + ' ' + sid); }
  need(cs._S().subject === sid, tag + ': the subject is ' + sid); const RR = cs._results(), x0 = X.recs[r], tg = tag + ' ' + sid, t = RR.test;
  ['pca', 'contrast'].forEach(k => arr(RR.load.spaces[k].held.slice(0, 3), x0.space[k].held.slice(0, 3), tg + ' ' + k + ' held', 1e-4));
  Object.keys(x0.trust).forEach(k => need(close(RR.load.trust[k], x0.trust[k], 1e-3, 5e-4), tg + ' trustworthiness ' + k + ': ' + RR.load.trust[k] + ' vs ' + x0.trust[k]));
  arr(t.t, x0.t, tg + ' window statistics', 1e-6); arr(t.p, x0.p, tg + ' p', 1e-9, 1e-9); arr(t.nullT, x0.null, tg + ' null', 1e-6); arr(t.size, x0.size, tg + ' the band of a calibrated check', 1e-6);
  need(JSON.stringify(t.flag) === JSON.stringify(x0.flag) && t.kFlag === x0.k_flag, tg + ' flags');
  need(close(t.T, x0.T, 1e-6) && close(t.pOneGroup, x0.p_one, 1e-9) && close(t.pSubregionGroups, x0.p_group, 1e-9) && close(t.crit, x0.crit, 1e-6), tg + ' the recording\'s statistic, both forms of its p and the null\'s quantile: ' + [t.pOneGroup, x0.p_one, t.pSubregionGroups, x0.p_group].join(' '));
  need(t.discrepant === (x0.p_one < 0.05) && t.nRef === 400 && t.nNull === 400 && t.nSub === REF_D.meta.recs[r].centres.length, tg + ' the verdict from the recording as one group');
  need(close(RR.load.rankReal, x0.rank_real, 1e-6), tg + ' real effective rank'); numbers += 13 + 3 * t.t.length + t.nullT.length + 8;
  RR.nbrs.nn.forEach((q, j) => { need(JSON.stringify(q.map(z => z[0])) === JSON.stringify(x0.nn[j].map(z => z[0])), tg + ' neighbours of window ' + (j + 1)); arr(q.map(z => z[1]), x0.nn[j].map(z => z[1]), tg + ' neighbour distances', 1e-6); });
  need(close(RR.nbrs.ref, X.nn_ref, 1e-6), tg + ' the simulations\' nearest distance'); numbers += 10 * x0.nn.length;
  ['pca', 'contrast'].forEach(k => { const w = RR.witness.sp[k], xw = x0.witness[k], nm = RR.nullmap.sp[k], tag = tg;
    { const e = xw.ext, hx = (e[1] - e[0]) / 70, hy = (e[3] - e[2]) / 70; arr([w.x0, w.x1, w.y0, w.y1], [e[0] - hx, e[1] + hx, e[2] - hy, e[3] + hy], tag + ' ' + k + ' the field\'s edges, half a step beyond its first and last points', 1e-6); } arr(w.v, xw.g, tag + ' ' + k + ' witness', 1e-5);
    need(close(w.rho, xw.rho, 1e-5) && w.faithful === xw.faithful && close(w.varFrac, xw.var_frac, 1e-5), tag + ' ' + k + ' slice fidelity ' + w.rho + ' vs ' + xw.rho); arr(w.scope, xw.scope, tag + ' ' + k + ' scope', 1e-6);
    arr(nm.sim.obs, xw.obs, tag + ' ' + k + ' observed field', 1e-5); arr(nm.rel, xw.rel, tag + ' ' + k + ' field / threshold', 1e-5);
    need(close(nm.tNeg, xw.t_neg, 1e-6) && close(nm.tPos, xw.t_pos, 1e-6), tag + ' ' + k + ' thresholds');
    need(nm.nNeg === xw.n_neg && nm.nPos === xw.n_pos, tag + ' ' + k + ' cells beyond the thresholds'); numbers += 3 * xw.g.length + 10; });
  need(cs._time().T === REF_T[r], tg + ': the time axis is the recording\'s (' + cs._time().T + ' s)'); });
  // the verdicts are the examples' (bulk fails, support is a support failure, well passes, collapsed: weak evidence)
  const S = c._S('test'), st = c._status('test'), info = c._infoParts('test')[0];
  need(info.head === 'This result', tag + ': "This result" after the run');
  const want = { well: /^No discrepancy found.*weak evidence.*0 of 40 windows flagged \(0\.0 %\); a calibrated check would flag [\d.]+ % to [\d.]+ % of them/, bulk: /^Discrepant: p = 0\.015 at the level 0\.05.*40 of 40/, support: /^No discrepancy found.*6 of 40 windows flagged \(15\.0 %\)/, collapsed: /^No discrepancy found.*says even less/ }[ex];
  need(want.test(st.reason) && want.test(info.paras[0].segs.map(q => q.t).join('')), tag + ': the test\'s verdict in its status popover and information: ' + st.reason);
  need(st.kind === (ex === 'bulk' ? 'flag' : 'ok'), tag + ': the count of flagged windows is no verdict');
  need(info.paras.length === 2 && /^Second form, its 4 subregions as groups: p = /.test(info.paras[1].segs.map(q => q.t).join('')), tag + ': the second form of the test, one line from Expert');
  need((ex === 'collapsed') === (c._status('rank').kind === 'flag') && (ex === 'collapsed') === (c._status('map').kind === 'flag'), tag + ': the collapse flags the map and the rank');
  need(/1, 2 and 3 dimensions/.test(c._status('map').reason), tag + ': the map\'s fidelity for the dimensions in its status popover');
});
console.log('numbers compared with the Python reference: ' + numbers);
// V15: the dimension view on the map, the path, the witness and the null map; t-SNE in 1, 2 and 3 dimensions
{ const c = F.mk({ layer: 'author' }); F.render(c); c._runGo(); c._flush();
  const Lay = c._L(); ['map', 'path', 'witness', 'nullmap'].forEach((id, i) => { const p = Lay.panels.filter(q => q.id === id)[0]; need(p && typeof p.view === 'function' && (i < 2 ? !p.dims : p.dims.join() === '1,2'), 'V15: ' + id + ' is the kit\'s dimension view in ' + (i < 2 ? '1D, 2D, 3D' : '1D, 2D: a plane of its own')); });
  ['pca', 'contrast', 'tsne'].forEach(k => { c.setState({ more: { map: { space: k } } }); const sp = c._viewSpec('map'); need(sp && sp.comps.length >= 3 && sp.pts.every(q => q.c.length >= 3), 'V15: ' + k + ' has three components'); });
  c.setState({ more: { witness: { space: 'contrast' } } }); const ws = c._viewSpec('witness'); need(ws.field && ws.field.comps.join() === '0,1' && ws.field.v.length === ws.field.nx * ws.field.ny, 'GD10: the witness is a field on the plane of the first two axes');
  const ns = c._viewSpec('nullmap'); need(ns.field && ns.field.ramp === 'div' && ns.field.lo === -2 && ns.field.hi === 2, 'V15: the null map as a signed field around its thresholds');
  // the navigator's marks are the path's points: one selection
  const marks = Lay.time.marks(c._S()), ps = c._viewSpec('path').pts; need(ps.length === 10 && ps.every(q => marks.some(m => m.id === q.id && m.t0 === q.t0)), 'V15: every point of the path is a window of the navigator (the kit\'s selection API)');
  c.kitSelect([marks[3].id], 'set'); need(c._viewSpec('map').sel[marks[3].id] && c._viewSpec('path').sel[marks[3].id], 'V15: a window chosen on the navigator is selected on the map and the path');
  // the fidelity of what is shown (S.viewState): the dimension and the axes
  c.kitSetView('map', 'space', 'pca'); c.setState({ dims: Object.assign({}, c._st().dims, { map: 2 }) }); F.render(c);
  need(/Shown \(2D\): PC1 and PC2 hold \d+\.\d %/.test(c._status('map').reason), 'D: the map\'s status names the shown axes: ' + c._status('map').reason.slice(0, 60));
  c.setState({ dims: Object.assign({}, c._st().dims, { map: 1 }) }); F.render(c); need(/Shown \(1D\): PC1 holds/.test(c._status('map').reason), 'D: and in 1D');
  c.kitSetView('map', 'space', 'tsne'); c.setState({ dims: Object.assign({}, c._st().dims, { map: 3 }) }); F.render(c); need(/Shown \(3D\): t-SNE 1, t-SNE 2 and t-SNE 3, trustworthiness/.test(c._status('map').reason), 'D: t-SNE\'s trustworthiness on the shown axes'); c.kitSetView('map', 'space', 'pca');
  need(JSON.stringify(c._viewSpec('nullmap').field.contours) === '[-1,1]' && c._viewSpec('nullmap').field.label && c._viewSpec('witness').field.label, 'C, B: the null map\'s thresholds as contours, colour bars on both fields');
  // the witness and the null map have the witness's plane and places, not the map's
  { const w = c._viewSpec('witness'), n = c._viewSpec('nullmap'), m = c._viewSpec('map'), W = c._results().witness.sp; c.setState({ more: Object.assign({}, c._st().more, { witness: { space: 'pca' } }) }); const wp = c._viewSpec('witness');
    need(wp.pts.every((q, j) => q.c === W.pca.real[j] && q.c.length === 2) && n.pts.every((q, j) => q.c === W.pca.real[j]) && w.pts.every((q, j) => q.c === W.contrast.real[j]) && wp.comps.join() === 'plane axis 1,plane axis 2', 'U16: the windows on the witness\'s own plane, in both panels');
    need(Math.max(...wp.pts.map((q, j) => Math.abs(q.c[0] - m.pts[j].c[0]))) > 0.01 && /plane of their own/.test(c._status('witness').reason) && /plane of their own/.test(c._status('nullmap').reason) && c._status('nullmap').kind === 'ok', 'U16: other places than the map\'s, said in the status'); }
  // the path: one line for each subregion, the first at rest
  { const P = v => { c.setState({ more: Object.assign({}, c._st().more, { path: { sub: v } }) }); return c._viewSpec('path'); }, one = P(undefined), three = P(2), all = P('all');
    need(one.paths.length === 1 && one.paths[0].name === 'S1' && one.pts.every(q => /^culture_01, window \d+ of S1/.test(q.name)) && three.paths[0].name === 'S3' && three.pts.length === 10 && three.key !== one.key, 'U15: the path opens with the first subregion; another is chosen');
    need(all.paths.length === 4 && all.pts.length === 40 && all.paths.every(p => p.t.every((x, i) => !i || x > p.t[i - 1])) && new Set(all.paths.map(p => p.color)).size === 4 && c._legendOf('path').length === 6, 'U15: All: one line for each subregion in its colour, none joins two');
    need(Lay.time.activity(c._S()).length === 10 && Lay.time.activity(c._S()).every((v, k) => v === Math.max(...[0, 1, 2, 3].map(s => c._results().test.t[10 * s + k]))), 'the navigator\'s strip: the largest distance over the subregions at each time'); P(undefined); }
  // another recording: none at rest, from a list, on the linear axes only
  { const V = o => { c.setState({ more: Object.assign({}, c._st().more, { map: Object.assign({ space: 'pca', by: 'rec' }, o) }) }); return c._viewSpec('map'); }, has = sp => sp.pts.filter(q => /^w2_/.test(q.id)).length;
    need(has(V({})) === 0 && c._legendOf('map').filter(q => /^culture_/.test(q.name)).length === 1, 'U14: the map opens with this recording alone');
    const on = V({ other: 'culture_02' }), D1 = REF_D.ex.well.by[0].pca; need(has(on) === 18 && on.pts.filter(q => q.id === 'w2_5')[0].c.every((v, i) => Math.abs(v - D1.over[4][i]) < 1e-9) && c._legendOf('map').some(q => q.name === 'culture_02') && on.density.c.every((q, i) => q === c._results().load.spaces.pca.sim[i]), 'U14: another recording on the axes of this one, which stay as they are');
    need(/culture_02: no discrepancy found, p = /.test(JSON.stringify(c._infoParts('test')[0])), 'its verdict in one sentence');
    need(has(V({ other: 'culture_02', space: 'tsne' })) === 0 && /culture_02 is not shown: t-SNE cannot place new windows/.test(c._status('map').reason), 'U14: not on t-SNE, and the status says why');
    const mo = c._moreOpt('map', 'other').options(c._S()); need(mo.map(o => o.label).join() === 'None,culture_02' && c._moreOpt('map', 'other').list === true, 'K-a: the list of the other recordings'); V({}); }
  // the view's key holds the chosen window: with its nearest simulations shown, another window's give other ranges and curves
  { c.setState({ more: { map: { nbrs: true } } }); c.kitSelect(['w1_1'], 'set'); const a = c._viewSpec('map').key; c.kitSelect(['w1_30'], 'set'); need(c._viewSpec('map').key !== a, 'the map\'s key changes with the window whose nearest simulations are shown'); c.kitSelect([], 'set'); c.setState({ more: {} }); }
  // feeds: the map and the path are drawn from the data before any run, in 1, 2 and 3 dimensions
  { const c0 = F.mk({ layer: 'author' }); F.render(c0); ['map', 'path'].forEach(id => { const p = Lay.panels.filter(q => q.id === id)[0]; need(!p.step && p.feeds && p.feeds.length, 'X8: ' + id + ' feeds its steps');
      [1, 2, 3].forEach(d => { let ok = true; try { c0.setState({ dims: Object.assign({}, c0._st().dims, { [id]: d }) }); F.render(c0, id + ' ' + d + 'D before the run'); ok = !!c0._viewSpec(id); } catch (e) { ok = false; } need(ok, 'V15: ' + id + ' in ' + d + 'D before the run'); }); });
    need(['witness', 'nullmap'].every(id => c0._viewSpec(id) === null && c0._status(id).kind === 'notrun'), 'V15: the witness and the null map wait for their steps');
    const mv = c0._moreRows('map'), ts = mv.filter(r => r.name === 'Projection')[0].opts.filter(o => o.label === 't-SNE')[0]; need(ts.dis && /comes with the step/.test(ts.title), 'X5: t-SNE disabled with its reason before the run'); }
  // one view value in two places: the card "Map" and the map's "more"
  need(Lay.cards && Lay.cards[0].rows(c._S()).map(r => r.more).join() === 'map.space,map.by,map.other', 'X9: the card shows the map\'s projection, colour and other recording');
  c.kitSetView('map', 'space', 'contrast'); need(c._S('map').view.space === 'contrast' && c._S().views.map.space === 'contrast', 'X9: kit.setView sets the one value'); c.kitSetView('map', 'space', 'pca');
  // the subject chooser holds the recording; the top bar keeps the model and the encoder
  need(Lay.topbar.subject.options.map(o => o.id).join() === 'culture_01,culture_02' && Lay.topbar.items.every(q => !/^culture_/.test(q.text)), 'X11: the recordings in the subject chooser, not in the items');
  // the encoder in the top bar; colour only; the keys under embeddings
  need(Lay.topbar.items.map(q => q.text).join(' ').indexOf('conditional on the encoder of network 1 of 5') >= 0, 'V15: "conditional on the encoder of network 1 of 5" in the top bar\'s items');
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
  V.forEach(a => V.filter(b => b !== a).forEach(b => [1, 2, 3].forEach(dim => { if (dim === 3 && [a, b].some(q => q === 'witness' || q === 'nullmap')) return; c.setState({ arr: 'two-columns', slots: { s1: a, s2: b }, dims: { [a]: dim, [b]: dim }, cams: {}, zoom: null }); F.render(c);
    ['wheel', 'drag', 'pan'].forEach(kind => { const b0 = snap(b), a0 = snap(a); act(a, kind); F.render(c);
      need(snap(b) === b0, 'D-243: ' + kind + ' on ' + a + ' leaves ' + b + ' unchanged (' + dim + 'D)'); need(snap(a) !== a0, 'D-243: ' + kind + ' moves ' + a + ' itself (' + dim + 'D)'); }); }))); }
// the tours: every target rendered at its step, every action and predicate defined, each predicate holding after its action
{ const T = JSON.parse(fs.readFileSync(__dirname + '/embeddings.tours.json', 'utf8')); let n = 0;
  T.tours.forEach(t => { const c = F.mk({ layer: 'standard' }); F.render(c); const Lay = c._L();
    t.steps.forEach((s, i) => { n++; if (/^par-/.test(s.target)) need(s.open && s.open.param === s.target.slice(4), 'tours: ' + t.id + ' step ' + (i + 1) + ' opens the setting it points at: ' + s.target);
      if (s.open) c._tourOpen(s.open); if (s.action) need(Lay.tourDo[s.action], 'tours: action ' + s.action); if (s.expect) need(Lay.tourOk[s.expect], 'tours: predicate ' + s.expect);
      if (s.expect) { const held = Lay.tourOk[s.expect](c._S()); need(!held, 'tours: ' + t.id + ' step ' + (i + 1) + ' waits: ' + s.expect + ' does not hold before its action'); }
      if (s.action) { Lay.tourDo[s.action](c._kitApi(), c); c._flush(); } const R = F.render(c, 'tour ' + t.id + ' ' + i);
      need(R.rendered.has(s.target), 'tours: ' + t.id + ' step ' + (i + 1) + ' target rendered: ' + s.target);
      if (s.action === 'showFlagged') { const v = c._viewSpec('path'); need(v.paths.length === 1 && s.text.guided.indexOf('Choose ' + v.paths[0].name + ' in') > 0 && v.pts.some(q => /, flagged$/.test(q.name)), 'tours: the subregion the step names is shown, with a flagged window'); }
      if (s.expect) need(Lay.tourOk[s.expect](c._S()), 'tours: ' + t.id + ' step ' + (i + 1) + ' holds after its action'); }); });
  const md = fs.readFileSync(__dirname + '/embeddings.md', 'utf8').split('\n').filter(l => /^\d+\. \*\*/.test(l)).length; need(md === n, 'tours: the written page has the tours\' ' + n + ' steps');
  need(fs.readFileSync(__dirname + '/../tours/embeddings.tours.json', 'utf8') === fs.readFileSync(__dirname + '/embeddings.tours.json', 'utf8'), 'tours: the copy in frames/tours is this layout\'s'); need(fs.readFileSync(__dirname + '/../tours/embeddings.md', 'utf8') === fs.readFileSync(__dirname + '/embeddings.md', 'utf8'), 'tours: and the copy of the tutorial');
  const acts = [].concat(...T.tours.map(t => t.steps)); ['action', 'expect'].forEach(k => { const L0 = F.mk({})._L(), def = Object.keys(k === 'action' ? L0.tourDo : L0.tourOk); need(def.every(d => acts.some(s => s[k] === d) || d === 'collapsed' || d === 'isCollapsed'), 'tours: no ' + k + ' that no step uses'); }); }
// D7: the words of the two views, in the layout, its tours and its tutorial
{ const texts = []; (function walk(v) { if (typeof v === 'string') texts.push(v); else if (v && typeof v === 'object') Object.keys(v).forEach(k => walk(v[k])); })([F.mk({})._L().panels.map(p => [p.info.what, p.info.read]), F.mk({})._L().params.map(q => q.explain), JSON.parse(fs.readFileSync(__dirname + '/embeddings.tours.json', 'utf8')).tours]);
  const named = texts.filter(t => /\b(red|black|white|gr[ea]y|blue|orange|green|pink|violet|purple)\b/i.test(t)); need(texts.length > 60 && !named.length, 'no text names a colour: the palettes differ: ' + named.map(t => t.slice(0, 80))); }
{ const said = ['emb_layout.js', 'embeddings.tours.json', 'embeddings.md', 'make_tours.py'].map(f => [f, fs.readFileSync(__dirname + '/' + f, 'utf8').match(/\b[Ss]tale\b|\bHPC\b|\bRun card\b|\bRun panel\b/g) || []]).filter(q => q[1].length); need(!said.length, 'D7: no old word: ' + JSON.stringify(said)); }
const src = ['emb_layout.js', 'emb_data.py', 'gen_emb.py', 'make_tours.py', 'emb_check.js', 'embeddings.tours.json', 'embeddings.md', 'README.md', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
// (C) the drawings apart from the illustrative data
{ const CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, text = fs.readFileSync(__dirname + '/emb_layout.js', 'utf8'), left = text.replace(CUT, '');
  const KD = REF_D, code = F.code.replace(CUT, '').replace(/^var KIT_DATA = .*;$/m, 'var KIT_DATA = PAGE_DATA;'), DCL = Object.getPrototypeOf(F.Component), own = F.Component;
  const blocks = text.match(CUT); need(blocks.length === 4 && !/@illustrative|\/\/ @end/.test(left) && blocks.every(b => F.code.indexOf(b) > 0), 'C2: four marked blocks, whole, and the frame built with them');
  const words = left.replace(/^\s*\/\/.*$/gm, '').match(/\b(sq|kmean|k1|quantile|median|binomPpf|jacobiEig|effRank|rankTable|bandwidths|ext2|lift|factorsOf|cached|zSim|zReal|realOf|pictureOf|windowsOf|ri)\(|\b(SIMS|REST|OTHER|compute|computeNbrs|memo)\b|\b[DM]\.[A-Za-z_]+/g) || [];
  need(words.length === 0, 'C2: no generator and no name of the frame\'s data outside the marked blocks (' + words.join(', ') + ')');
  need(!/\bp_group\b|\bp_one\b/.test(left.replace(/^\s*\/\/.*$/gm, '').replace(/keys: '[^']*'/g, '')), 'the two forms of the test: no drawing uses the bare names p_group, p_one');
  function page(data, props) { F.Component = new Function('DCLogic', 'PAGE_DATA', code + '\nreturn Component;')(DCL, data); try { return F.mk(props); } finally { F.Component = own; } }
  // everything a panel shows: the canvas calls, the hit regions, the view, the legend, the status, the information, the count
  function shown(c, pid) { const p = c._P(pid), S = c._S(pid), log = [], t = { kitAxes: [] }, err = (c._cbErr || []).length;
    const ctx = new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length }); return function () { log.push([k].concat([].slice.call(arguments))); }; }, set(o, k, v) { o[k] = v; log.push([k, v]); return true; } });
    c._hits = c._hits || {}; let drawn = null, viewErr = null; try { drawn = c._paint(ctx, pid, { w: 640, h: 360 }, S); } catch (e) { viewErr = String(e); }
    const hits = p.draw ? c._hits[pid] : null, st = c._status(pid), spec = p.view ? c._viewSpec(pid) : null, V = Object.assign({}, spec); delete V.key; delete V._ek; delete V._segs;
    const out = { log: log, hits: hits, spec: spec && V, legend: c._legendOf(pid), status: [st.kind, st.reason], info: c._infoParts(pid), count: p.count ? p.count(S) : null };
    out.err = (c._cbErr || []).slice(err).concat(viewErr || []); out.text = JSON.stringify([log.filter(q => q[0] === 'fillText').map(q => q[1]), hits || 0, spec ? [spec.pts.map(q => q.name), spec.groups.map(q => q.name)] : 0, out.legend.map(q => q.name), out.status, out.info, out.count]); out.axes = t.kitAxes.length;
    const words = []; (function walk(v) { if (typeof v === 'string') words.push(v); else if (v && typeof v === 'object') Object.keys(v).forEach(k => { if (k !== 'color') walk(v[k]); }); })([out.log.filter(q => q[0] === 'fillText').map(q => q[1]), (hits || []).map(q => q.text), spec ? [spec.pts.map(q => q.name), spec.groups.map(q => q.name)] : 0, out.legend.map(q => q.name), out.status, out.info]);
    out.words = words; out.bare = words.filter(w => /\b(undefined|NaN|Infinity)\b/.test(w) || /(^|[:=<(,\u00b1] ?|about |of |holds? |are )null( |[,.;:)%]|$)/.test(w)); return out; }
  const around = c => { const L = c._L(), S = c._S(), n = L.popovers[0].blocks; return JSON.stringify([n[0].text(S), n[1].buttons[0].dis(S), n[2].rows(S), L.time.marks(S), L.time.activity(S), c._time(), L.time.minLen, L.topbar.items, L.topbar.subject, L.model, L.cards[0].rows(S), c._optsOf(c._moreOpt('path', 'sub')), c._problems().map(q => [q.id, q.what])]); };
  const clean = v => { const o = Object.assign({}, v); delete o.sim; delete o.theta; if ('discrepant' in o) o.discrepant = null; if (o.sp) { o.sp = Object.assign({}, o.sp); Object.keys(o.sp).forEach(k => { o.sp[k] = Object.assign({}, o.sp[k]); delete o.sp[k].sim; }); } return o; };
  // what the page asks for beside the values: the other recording on this one's axes, its test, the verdict, the neighbours' parameters
  function asks(R0, T1, by, id) { const o = {}; if (id) { o.other = { id: id, pca: by.pca.over, contrast: by.contrast.over }; if (T1) { o.otherTest = { id: id, flag: T1.flag }; o.otherVerdict = { id: id, discrepant: T1.discrepant, p: T1.pOneGroup }; } }
    if (R0) { o.verdict = { form: 'pOneGroup', p: R0.test.pOneGroup, alpha: R0.test.alpha, discrepant: R0.test.discrepant }; o.theta = R0.nbrs.theta; } return o; }
  const pageData = more => Object.assign({ subjects: KD.meta.subjects, windowS: KD.meta.win_s, model: KD.model }, more);
  function give(c, id, R, W) { const w = {}; Object.keys(R).forEach(k => { w[k] = Object.assign({}, W[k], { ex: null }); }); c.setState({ results: { [id]: R }, ranWith: { [id]: w } }); c._resLatest = null; c._ranLatest = null; return c; }
  const cleanAll = c => { const R = {}, R0 = c._results(); Object.keys(R0).forEach(k => { R[k] = clean(R0[k]); }); return R; };
  const SIDS = KD.meta.subjects.map(q => q.id);
  // the frame's own words: they stand on marked lines, and the page's information differs by them and by nothing else
  const plain = s => s.split('Positions and parameters of the neighbours: illustrative. ').join('').split('; the parameters shown here are illustrative').join('');
  let same = 0;
  ['well', 'bulk', 'support', 'collapsed'].forEach(ex => { const both = SIDS.map(sid => { const a = F.mk({ example: ex, layer: 'author', subject: sid }); F.render(a); a._runGo(); a._flush(); return a._results(); });
    SIDS.forEach((sid, r) => ['standard', 'author'].forEach(layer => { const a = F.mk({ example: ex, layer: layer, subject: sid }), o = 1 - r; F.render(a); a._runGo(); a._flush();
    const R0 = a._results(), b = page(pageData(asks(R0, both[o].test, KD.ex[ex].by[r], SIDS[o])), { layer: layer, subject: sid }); give(b, sid, cleanAll(a), a._ranWith());
    need(R0.load.n === R0.load.win.length && R0.load.win.length === R0.test.t.length && R0.witness.sp.pca.real.length === R0.load.n && R0.nullmap.from === R0.witness.digest, 'the form: the value is this recording\'s, ' + ex + ' ' + sid);
    need(b._L().steps.every(s => !s.compute) && !b._L().example && !b._L().tourDo.bulk && !b._L().tourDo.selectRun, 'C2: the cut layout has no computation, no example');
    [['pca', 'rec', 2, false, 0, ''], ['tsne', 'flag', 3, false, 2, SIDS[o]], ['contrast', 'flag', 1, true, 'all', SIDS[o]]].forEach(v => { [a, b].forEach(c => { c.setState({ more: { map: { space: v[0], by: v[1], nbrs: v[3], other: v[5] }, path: { space: v[0], sub: v[4] }, witness: { space: v[3] ? 'contrast' : 'pca' }, nullmap: { space: v[3] ? 'contrast' : 'pca' } }, dims: { map: v[2], path: v[2], witness: Math.min(2, v[2]), nullmap: Math.min(2, v[2]) } }); c.kitSelect(v[3] ? ['w' + (r + 1) + '_3'] : [], 'set'); });
      a._L().panels.forEach(p => { same++; const x = shown(a, p.id), y = shown(b, p.id), k = ['log', 'hits', 'spec', 'legend', 'status', 'info', 'count'].filter(q => plain(JSON.stringify(x[q]) || '') !== (JSON.stringify(y[q]) || '')); need(!k.length && !x.err.length && !y.err.length && x.log.length > 20, 'C1: ' + p.id + ', ' + [ex, sid, layer].concat(v).join(', ') + ': the same picture and words from the values alone (' + k.concat(x.err, y.err).join('; ') + ')'); });
      need(around(a) === around(b), 'C1: the list of windows, the navigator, the top bar, the problems from the values alone, ' + [ex, sid, layer].concat(v).join(', ')); }); })); });
  console.log('(C) panels compared, frame and cut layout: ' + same);
  // nothing given: before a run, and with a run that returned no value (the kit stores `true`)
  const EMPTY = /Nothing to draw( yet)?: /, IDS = ['map', 'test', 'rank', 'path', 'nbrs', 'witness', 'nullmap'];
  const blank = (c, id, tag, kind) => { const s = shown(c, id); need(!s.err.length && s.axes === 0 && !(s.hits || []).length && !s.spec && !s.legend.length && s.status[0] === kind && EMPTY.test(s.status[1]) && s.log.filter(q => q[0] === 'fillText').map(q => q[1]).join(' ').replace(/\u2026$/, '').slice(0, 60) === s.status[1].slice(0, 60), 'C2: ' + id + ', ' + tag + ': empty, the reason in the picture and the status (' + s.status.join(': ') + ' ' + s.err + ')'); };
  [{}, pageData()].forEach((data, i) => { const c = page(data, { layer: 'author' }); F.render(c, 'no data');
    need(c._L().panels.every(p => !p.view || c._viewSpec(p.id) === null) && !c._L().time.marks(c._S()).length && c._L().time.activity(c._S()) === null && !c._L().popovers[0].blocks[2].rows(c._S()).length && !(c._cbErr || []).length, 'C2: before a run without the frame\'s data: no picture, no window, no throw (' + (c._cbErr || []).join('; ') + ')');
    ['map', 'path'].forEach(id => { blank(c, id, 'before a run', c._status(id).kind); need(/run \u201cEmbeddings and projections\u201d/.test(c._status(id).reason), 'C2: ' + id + ' before a run says which step to run'); });
    c._runGo(); c._flush(); F.render(c, 'no data, run'); IDS.forEach(id => blank(c, id, i ? 'a run without values' : 'no data at all', c._status(id).kind)); need(!(c._cbErr || []).length, 'C2: no data: nothing throws (' + (c._cbErr || []).join('; ') + ')'); });
  // a result of one step only: what rests on `load` stays empty
  { const a = F.mk({ layer: 'author' }); F.render(a); a._runGo(); a._flush(); const all = cleanAll(a), W = a._ranWith(), R0 = a._results(), by = KD.ex.well.by[0], mk = (more, R) => give(page(pageData(more), { layer: 'author' }), SIDS[0], R || all, W);
    ['test', 'witness', 'nullmap', 'nbrs'].forEach(id => { const b = mk({}, { [id]: all[id] }); ['map', 'path', 'witness', 'nullmap'].forEach(q => need(b._viewSpec(q) === null, 'C2: ' + q + ' is not drawn without load, with ' + id)); F.render(b, 'only ' + id); need(!(b._cbErr || []).length, 'C2: only ' + id + ': nothing throws (' + (b._cbErr || []).join('; ') + ')'); });
    // another recording: not there yet; there without its test
    const ask = asks(R0, null, by, SIDS[1]), b = mk(Object.assign({}, ask, { other: null })); b.setState({ more: { map: { by: 'flag', other: SIDS[1] } } }); need(/culture_02 is not shown: its windows are missing/.test(b._status('map').reason) && b._viewSpec('map').pts.length === 40, 'C2: another recording that did not come is said');
    const d = mk(ask); d.setState({ more: { map: { by: 'flag', other: SIDS[1] } } }); const sp = d._viewSpec('map'), g = sp.pts.filter(q => /^w2_/.test(q.id)); need(g.length === 18 && g.every(q => sp.groups[q.g].name === SIDS[1] + ', not tested' && q.name.indexOf('(') < 0), 'C2: another recording without a test has its own group, its windows no invented time');
    // the verdict asked for the page: it must be the one of the result shown
    need(mk(Object.assign({}, ask, { verdict: { form: 'pOneGroup', p: 0.5, alpha: 0.05, discrepant: false } }))._status('test').kind === 'needs' || EMPTY.test(mk(Object.assign({}, ask, { verdict: { form: 'pOneGroup', p: 0.5, alpha: 0.05, discrepant: false } }))._status('test').reason), 'the verdict of another result is not shown for this one');
    const T2 = Object.assign({}, all.test, { discrepant: true, pOneGroup: 0.4, pSubregionGroups: 0.001 }), T3 = Object.assign({}, T2, { discrepant: false }), t2 = mk(ask, Object.assign({}, all, { test: T2 })), t3 = mk(ask, Object.assign({}, all, { test: T3 }));
    need(t2._status('test').kind === 'flag' && /^Discrepant: p = 0\.400/.test(t2._status('test').reason), 'the verdict is the value\'s, not a comparison of the page');
    need(t3._status('test').kind === 'ok' && /p = 0\.400/.test(t3._status('test').reason) && /0\.001/.test(JSON.stringify(t3._infoParts('test')[0].paras[1])) && !/0\.001/.test(JSON.stringify(t3._infoParts('test')[0].paras[0])), 'the p of the verdict\'s sentence is the recording\'s as one group; the subregions\' stands in the second form\'s line');
    // the null map of an earlier witness; a recording of one window; neighbours without parameters
    need(/has run again since/.test(mk(ask, Object.assign({}, all, { witness: Object.assign({}, all.witness, { digest: 'later' }) }))._status('nullmap').reason), 'the null map is not drawn with the places of a later witness');
    const one = mk(ask, { load: Object.assign({}, all.load, { n: 1, win: all.load.win.slice(0, 1), spaces: { pca: Object.assign({}, all.load.spaces.pca, { real: all.load.spaces.pca.real.slice(0, 1) }) }, rankReal: null, evReal: all.load.evReal.map(() => NaN) }) }), so = shown(one, 'rank');
    need(!so.err.length && so.log.length > 20 && so.legend.length === 2 && /one window has no covariance/.test(JSON.stringify(so.info[0])) && one._viewSpec('path').pts.length === 1 && !shown(one, 'path').err.length, 'a recording of one window: the simulations\' curve alone, with the reason; a path of one point');
    const th = mk(Object.assign({}, ask, { theta: null })), st = shown(th, 'nbrs'); need(!st.err.length && st.legend.length === 2 && /need the model\u2019s evaluation/.test(st.status[1]) && st.log.length > 20, 'neighbours without parameters: the distances alone, and why'); }
  // each value taken away in turn (null, and NaN in place of every number of a list): the panel is as it was, or it says so
  const nan = v => typeof v === 'number' ? NaN : Array.isArray(v) ? v.map(nan) : v && typeof v === 'object' ? Object.keys(v).reduce((o, k) => { o[k] = nan(v[k]); return o; }, {}) : v;
  const put = (o, path, fn) => { const c = Array.isArray(o) ? o.slice() : Object.assign({}, o); c[path[0]] = path.length === 1 ? fn(o[path[0]]) : put(o[path[0]], path.slice(1), fn); return c; };
  let n = 0, kept = 0; ['well', 'support', 'collapsed'].forEach(ex => ['pca', 'tsne'].forEach(space => { const a = F.mk({ layer: 'author', example: ex }); F.render(a); a._runGo(); a._flush(); const all = cleanAll(a), W = a._ranWith(), o = asks(a._results(), null, KD.ex[ex].by[0], SIDS[1]);
    const mkB = R => { const b = give(page(pageData(o), { layer: 'author' }), SIDS[0], R, W); b.setState({ more: { map: { space: space, by: 'flag', nbrs: true, other: SIDS[1] }, path: { space: space, sub: 2 } } }); return b; }, base = {}, less = {}, b0 = mkB(all); IDS.forEach(id => { base[id] = shown(b0, id).text; less[id] = {}; shown(b0, id).words.forEach(w => { [w, w.replace(/ \u00b7 [\d.]+ %$/, ''), w.replace(/ \([\d.]+ \u2013 [\d.]+ s\)/, ''), w.replace(/ \([\d.]+ \u2013 [\d.]+ s\)/g, '')].forEach(q => { less[id][q] = 1; }); }); });
    const paths = []; Object.keys(all).forEach(id => { const walk = (v, p, d) => { Object.keys(v).forEach(k => { if (k === 'digest') return; const q = p.concat(k); paths.push(q); const w = v[k]; if (w && typeof w === 'object' && !Array.isArray(w) && d < 4) walk(w, q, d + 1); }); }; walk(all[id], [id], 0); });
    [['nbrs', 'nn', 0], ['load', 'win', 2, 'c'], ['test', 'flag', 3], ['test', 'p', 3], ['load', 'win', 2, 't0'], ['load', 'spaces', 'pca', 'real', 5]].forEach(q => paths.push(q));
    paths.forEach(path => [() => null, nan].forEach((fn, j) => { const b = mkB(put(all, path, fn)); let thrown = ''; try { around(b); } catch (e) { thrown = String(e); }
      need(!thrown, 'C2: the list, the navigator and the top bar with ' + path.join('.') + (j ? ' NaN' : ' null') + ': no throw (' + thrown + ')');
      IDS.forEach(id => { n++; const s = shown(b, id), eq = s.text === base[id], said = EMPTY.test(s.status[1]) || /not defined|are missing|has no|not known|is missing|is not shown|window \d+ of \d+[: ("]|too small to say/.test(s.text), bad = s.bare.filter(w => !(w in less[id])), fewer = s.words.every(w => w in less[id]);   // fewer: nothing is said that the whole value does not say (a name without its times, an axis without its share)
           if (eq) kept++;
        need(!s.err.length && (eq || said || fewer) && !bad.length, 'C2: ' + id + ', ' + ex + ', ' + space + ', without ' + path.join('.') + (j ? ' (NaN)' : ' (null)') + ': as it was, or it says what is missing (' + (s.err[0] || '') + (bad.length ? ' a bare null or NaN: ' + bad[0].slice(0, 90) : '') + ')'); }); })); }));
  console.log('(C) values taken away, panels looked at: ' + n + ', of them unchanged: ' + kept); }
// (V4b) a subregion keeps its number and its colour when others are discarded; what the recording has set aside is said once, by count
{ const RECS = REF_D.meta.recs, W = RECS.map(q => [...new Set(q.subregion)]);
  need(RECS.every((q, r) => q.subregion.length === q.n && q.centres.length === W[r].length) && W[0].join() === '0,1,2,3' && W[1].join() === '1,2,3' && RECS[0].dropped.length + RECS[0].excluded.length === 0 && RECS[1].dropped.length === 1 && RECS[1].excluded.length === 1, 'V4b: the data: one recording whole, one without its first subregion and an electrode');
  const c = F.mk({ layer: 'author' }); F.render(c); const L = c._L(), hue = k => c._C().subregion(k), row = x => (x.renderVals().lcards.find(q => q.tour === 'card-mapview') || { rows: [] }).rows.filter(q => q.isText).map(q => [q.name, q.text]);
  const path = (x, v) => { x.setState({ more: { path: { sub: v } } }); return x._viewSpec('path'); }, picked = x => { const v = x._viewVal('path', 'sub'); return x._optsOf(x._moreOpt('path', 'sub')).filter(o => o.v === v).map(o => o.label).join(); };
  const flat = x => { const t = []; (function walk(v) { if (typeof v === 'string') t.push(v); else if (v && typeof v === 'object') Object.keys(v).forEach(k => { if (k !== 'color') walk(v[k]); }); })(x); return t.join(' '); };
  // the whole recording: nothing is said, at rest or after a run
  const every = x => flat([L.panels.map(p => [x._legendOf(p.id), p.count ? p.count(x._S(p.id)) : '', x._status(p.id).reason]), x.renderVals().lcards.map(q => q.rows.map(z => [z.name, z.text]))]);
  const SAID = /set aside|left out|discarded|\d of \d+ subregions/i;
  need(!row(c).length && !SAID.test(every(c)), 'V4b: nothing set aside: nothing is said'); c._runGo(); c._flush(); F.render(c, 'V4b: whole, run');
  need(!row(c).length && !SAID.test(every(c)) && ['path', 'map'].every(id => !/Processing/.test(flat(c._infoParts(id)[0]))), 'V4b: nor after the run');
  const all0 = path(c, 'all').paths.map(p => [p.name, p.color]); need(JSON.stringify(all0) === JSON.stringify([1, 2, 3, 4].map(k => ['S' + k, hue(k)])), 'V4b: S1 to S4 in the shared colours');
  // the recording with a discard: S2, S3, S4 as in Processing, in the colours they have where nothing is discarded
  path(c, 2); c.setState({ subj: RECS[1].name }); F.render(c, 'V4b: the other recording'); need(picked(c) === 'S3' && c._viewSpec('path').paths[0].name === 'S3' && c._viewSpec('path').paths[0].color === hue(3), 'V4b: S3 stays S3 from one recording to the other');
  path(c, 0); need(picked(c) === 'S2' && c._viewSpec('path').paths.map(p => p.name).join() === 'S2' && c._legendOf('path').some(q => q.name === 'S2' && q.color === hue(2)), 'V4b: the first subregion discarded: the path opens with S2, and the list says so');
  c.kitSetView('path', 'sub', 3); need(picked(c) === 'S4' && c._viewSpec('path').paths[0].name === 'S4', 'V4b: another is chosen');
  for (const run of [0, 1]) { if (run) { c._runGo(); c._flush(); } F.render(c, 'V4b: with a discard ' + run); const tag = run ? 'after the run' : 'before a run';
    need(JSON.stringify(path(c, 'all').paths.map(p => [p.name, p.color])) === JSON.stringify([2, 3, 4].map(k => ['S' + k, hue(k)])), 'V4b: S2, S3, S4 keep numbers and colours, ' + tag);
    need(c._optsOf(c._moreOpt('path', 'sub')).map(o => o.label).join() === 'All,S2,S3,S4' && c._viewSpec('map').pts.map(q => q.name.match(/of (S\d)/)[1]).join() === RECS[1].subregion.map(k => 'S' + (k + 1)).join() && L.popovers[0].blocks[2].rows(c._S()).every((q, j) => q.name.indexOf('S' + (RECS[1].subregion[j] + 1) + ' window ') === 0) && L.time.marks(c._S()).every(q => !/ S1\b/.test(q.name)), 'V4b: the same names on the map, the list and the navigator, ' + tag);
    need(JSON.stringify(row(c)) === '[["Windows","3 of 4 subregions, 1 electrode left out"]]' && (every(c).match(/3 of 4 subregions, 1 electrode left out/g) || []).length === 1 && !SAID.test(every(c).replace('3 of 4 subregions, 1 electrode left out', '')), 'V4b: said once, by count, ' + tag);
    need(/18 windows in 3 subregions .* Discarded in Processing: S1; the others keep their numbers\. Left out in Processing: 1 electrode\./.test(L.panels.find(p => p.id === 'path').info.result(c._S('path'))) && / Discarded in Processing: S1; the others keep their numbers\. Left out in Processing: 1 electrode\.$/.test(L.panels.find(p => p.id === 'map').info.result(c._S('map'))), 'V4b: by name in the information, ' + tag); }
  L.presets.forEach(p => { c._applyPreset(p.id); F.render(c, 'V4b: ' + p.id); need(row(c).length === 1, 'V4b: it stands beside ' + p.id); });
  need(/^Second form, its 3 subregions as groups/.test(c._infoParts('test')[0].paras[1].segs.map(q => q.t).join('')), 'V4b: the second form counts the subregions that are left');
  need(L.steps.every(s => s.brief(c._params()).every(b => !SAID.test(b.t))) && !L.params.some(q => /exclu|dropp|discard/.test(q.key)), 'V4b: no control of it here: it is set in Processing');
  // each form of the count, from the values alone
  const E = c._results().load, say = q => { const S = c._S(); return L.cards[0].rows(Object.assign({}, S, { results: Object.assign({}, S.results, { load: Object.assign({}, E, q) }) })).filter(x => x.text).map(x => x.text).join('|'); };
  [[{ dropped: [], excluded: [] }, ''], [{ dropped: null, excluded: null }, ''], [{ dropped: undefined, excluded: undefined, centres: undefined }, ''], [{ dropped: [] }, '1 electrode left out'], [{ dropped: [], excluded: [3, 4] }, '2 electrodes left out'], [{ excluded: [] }, '3 of 4 subregions'], [{ centres: [9], dropped: [1, 2, 3], excluded: [7, 8] }, '1 of 4 subregions, 2 electrodes left out'], [{ centres: null, excluded: [] }, '1 subregion discarded']].forEach(q => need(say(q[0]) === q[1], 'V4b: ' + JSON.stringify(q[0]) + ' reads \'' + q[1] + '\': ' + say(q[0])));
  // block G5b's finding: a record without centres (written before block E7) never says that the others keep their numbers
  { const S = c._S('path'), old = Object.assign({}, S, { results: Object.assign({}, S.results, { load: Object.assign({}, E, { centres: null }) }) }), t = L.panels.find(p => p.id === 'path').info.result(old);
    need(/Discarded in Processing: 1 subregion; run Projections again to see the others under their own numbers\./.test(t) && !/keep their numbers/.test(t), 'V4b: a record without centres says nothing of the numbers kept: ' + t.slice(-160)); }
  need(!(c._cbErr || []).length, 'V4b: no callback error ' + (c._cbErr || [])[0]); }
// no sentence of the page's tours states a fact of these data: they are built from the frame's (make_tours.py)
{ const T = JSON.parse(require('child_process').execFileSync(process.env.SBITOOL_PYTHON || 'python3', ['-B', '-c', 'import json, make_tours; print(json.dumps(make_tours.page_tours()))'], { cwd: __dirname, encoding: 'utf8' })), n = [];
  T.tours.forEach(t => [t.title, t.about].concat(...t.steps.map(s => [s.title].concat(Object.values(s.text)))).forEach(x => n.push(x)));
  const FACT = /\bS\d\b|\bculture_|\billustrative\b|\bexample\b|\b(\d+|one|two|three|four|some|a few) (of \w+ )?(windows|subregions?|electrodes?) (was|were|is|are|lie|lies|has|have)\b|\b(discarded|excluded|left out|set aside)\b|\bflags the windows\b/i, bad = n.filter(x => FACT.test(x));
  need(n.length > 60 && !bad.length, 'tours: the page\'s state no fact of the illustrative data: ' + bad.join(' | '));
  need(['One was discarded in Processing.', 'Choose S3 in the view options.', 'A few windows lie outside.', 'Its test flags the windows.'].every(x => FACT.test(x)), 'tours: and the rule finds such a sentence'); }
// (D) the two views (SPEC, wave V, block V4)
async function two() { const end = x => { x._flush(); return x; }, X = F.mk({ phase: null, layer: 'guided' }); let R = F.render(X, 'V4: opened'); const LY = X._L(), V = LY.views;
  need(V && V.stages.map(g => [g.id, g.name, g.steps.join(), g.check, g.next].join(':')).join('|') === 'load:Projections:load:space:cmp|cmp:Comparison:test,witness,nullmap,nbrs:witness:', 'V4: the two stages, their steps, the presets they lead to');
  need(X._phase() === 'settings' && R.rendered.has('settings-view'), 'V4: with nothing computed it opens in Settings');
  // the presets a stage leads to: in every layer, each of their panels too
  V.stages.forEach(g => { const pr = LY.presets.find(p => p.id === g.check); need(pr && !pr.min && Object.values(pr.slots).every(id => !(LY.panels.find(p => p.id === id).min)), 'V4: the preset ' + g.check + ' and its panels are there in every layer'); });
  // no parameter added, removed or renamed, no default changed
  need(LY.params.map(q => q.id + '=' + q.key.replace('embeddings.', '') + '=' + q.default).join('|') === 'perplexity=tsne.perplexity=30|trust_k=tsne.trustworthiness_k=10|factors=gate.factors=0.25,0.5,1,2,4|n_ref=gate.n_reference=400|n_null=gate.n_null=400|alpha=gate.alpha=0.05|grid=witness.grid=36|B=witness.n_null_draws=200|level=witness.level=0.95|k_nn=neighbours.k=5', 'V4: the ten parameters, their keys and defaults as they were');
  // the board: an icon of its own, one sentence, the values in one line, a short name
  need(new Set(LY.steps.map(s => s.icon)).size === 5 && LY.steps.every(s => /^M[\d.]/.test(s.icon || '') && /^[^.]+\.$/.test(s.about || '')), 'V4: every step has its icon and one sentence');
  need(LY.params.every(q => q.short && q.short.length <= 18) && new Set(LY.params.map(q => q.short)).size === 10, 'V4: every parameter has a short name of its own');
  LY.steps.forEach(s => { const P = X._params(), b0 = s.brief ? s.brief(P) : []; need(b0.length && b0.every(b => b.t && b.ids.every(i => s.params.indexOf(i) >= 0)), 'V4: ' + s.id + ' says its values in one line'); b0.forEach((b, i) => b.ids.forEach(id => { const q = X._par(id), o = (q.options || []).find(x => x.v !== P[id]); need(s.brief(Object.assign({}, P, { [id]: o.v }))[i].t !== b.t, 'V4: the line of ' + s.id + ' follows ' + id); })); });
  // nothing is discarded on a picture here: no tool sets a parameter (SPEC, V4: none is declared)
  { const tools = [].concat(...LY.panels.map(p => p.tools || []), ...(LY.popovers || []).map(p => [].concat(...p.blocks.filter(b => b.kind === 'actions').map(b => b.buttons))), (LY.probe && LY.probe.actions) || []); need(tools.length === 2 && tools.every(t => !('sets' in t)), 'V4: no tool of the pictures sets a parameter'); }
  // the first stage alone, and its results
  end((X._runStage('load'), X)); need(Object.keys(X._results()).join() === 'load' && X._phase() === 'settings', 'V4: the projections run alone, and the view stays'); X.renderVals().setStages[0].open(); R = F.render(X, 'V4: the space');
  need(X._phase() === 'results' && X._curPreset() === 'space' && X._viewSpec('map') && X._status('rank').kind === 'ok' && R.v.barGo === 'Go to Comparison' && !(X._moreRows('map').find(r => r.name === 'Projection').opts.find(o => o.label === 't-SNE').dis), 'V4: the space, with t-SNE, in Guided; then the way to the comparison');
  X._applyPreset('witness'); need(['witness', 'nullmap'].every(id => X._viewSpec(id) === null && /^Not computed yet/.test(X._none(id).reason)), 'V4: the witness and the null map say in their place that they are not computed');
  // the second, on the first one's value
  R.v.barGoTo(); const kept = X._results().load; end((X._runStage('cmp'), X)); need(X._results().load === kept && ['test', 'witness', 'nullmap', 'nbrs'].every(s => s in X._results()), 'V4: the comparison runs its four steps and does not run the first again'); X.renderVals().setStages[1].open(); F.render(X, 'V4: the witness');
  need(X._curPreset() === 'witness' && X._viewSpec('witness').field && X._viewSpec('nullmap').field, 'V4: the witness and the null map, in Guided');
  // a setting of the second stage leaves the first done; one of the first makes the second out of date
  X.kitSetPhase('settings'); X._setParam('alpha', 0.1); need(!X._stale('load') && X._stale('test') && !X._stale('witness') && !X._stale('nbrs'), 'V4: the test level concerns the test alone'); X._setParam('alpha', 0.05); X._setParam('perplexity', 20); need(LY.steps.every(s => X._stale(s.id)), 'V4: the perplexity concerns every step, as the chain says'); X._setParam('perplexity', 30);
  need(!/phase|views/.test(X._configText()), 'V4: the view is not in the configuration'); need(!(X._cbErr || []).length, 'V4: no callback error ' + (X._cbErr || [])[0]);
  // the kit's own: the two views, the host's seam, what the pages need, the page's faults
  const n0 = F.n, nv = await K.views(F); await K.host(F); K.pageNeeds(F); await K.pageFaults(F); console.log('views ' + nv + ', host, pageNeeds and pageFaults ' + (F.n - n0 - nv) + ' checks'); }
two().then(() => process.exit(K.report(F)), e => { console.log('FAIL ' + (e && e.stack || e)); process.exit(1); });
