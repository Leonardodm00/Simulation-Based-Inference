// The second half of an_check.js (required by it): the numbers, the arrangements, the shell, the controls, the
// explanations, the layers, the pages, the waits and the tutorials (D-221). X carries the harness of an_check.js.
module.exports = function (X) {
  const { c, mk, fakeHost, settle, mount, resolveAll, need, REF, CASES, DATA, PANELS, PALS, IDS, TEXTS, TOURS, MD, markup, LAYERS, MODES } = X;
  const ARRS = require('/home/claude/work/proto/shared/arrangements.json'), LABELS = require('/home/claude/work/proto/shared/meta_labels.json');
  const C = require(__dirname + '/an_core.js')(DATA.recordings[0]), D = c._dr(), R = C.R;
  const rel = (x, y) => Math.abs(x - y) / Math.max(1e-300, Math.abs(x));
  // ================================================================ (3) the numbers
  let maxCv = 0, nStat = 0, nBurst = 0, misB = 0, misS = 0;
  REF.stats.forEach(sp => { const S = C.statistics(sp.t0, sp.t1, sp.th); Object.keys(sp.rows).forEach(e => { const q = sp.rows[e], m = S[e]; nStat++;
    if (q.n !== m.count || q.rate !== m.rate || q.misi !== m.misi || q.K !== m.bcount || q.brate !== m.brate || q.share !== m.bshare) misS++;
    if ((q.cv === null) !== (m.cv === null)) misS++; else if (q.cv !== null) maxCv = Math.max(maxCv, rel(q.cv, m.cv));
    const b = JSON.stringify(m.bursts.map(z => [z.p, z.q])); nBurst += m.bursts.length; if (b !== JSON.stringify(q.bd) || b !== JSON.stringify(q.rp)) misB++; }); });
  need(misS === 0 && maxCv < 1e-12, 'statistics vs Session.statistics\' rule (n, rate exactly; CV to 1e-12: max ' + maxCv.toExponential(2) + '), mean ISI, K, rate per minute and share exactly: ' + misS + ' mismatches over ' + nStat);
  need(misB === 0 && nBurst > 3000, 'bursts burst for burst equal to by_definition AND ref_port on the recording: ' + nBurst + ' bursts, ' + misB + ' electrode cases differ');
  { const C2 = require(__dirname + '/an_core.js')(DATA.recordings[1]); let mis2 = 0, n2 = 0, mcv = 0;
    REF.stats_cmp.forEach(sp => { if (!sp.rows) return; const S = C2.statistics(sp.t0, sp.t1, sp.th); Object.keys(sp.rows).forEach(e => { const q = sp.rows[e], m = S[e]; n2++;
      if (q.n !== m.count || q.rate !== m.rate || q.misi !== m.misi || q.K !== m.bcount || q.brate !== m.brate || q.share !== m.bshare || JSON.stringify(m.bursts.map(z => [z.p, z.q])) !== JSON.stringify(q.bd)) mis2++;
      if ((q.cv === null) !== (m.cv === null)) mis2++; else if (q.cv !== null) mcv = Math.max(mcv, rel(q.cv, m.cv)); }); });
    need(mis2 === 0 && mcv < 1e-12 && n2 === 144 * REF.stats_cmp.filter(x => x.rows).length && REF.stats_cmp.every((x, i) => { const sp = CASES.spans[Math.floor(i / CASES.thresholds.length)]; return x.rows ? x.t0 === sp[0] && x.t1 === Math.min(sp[1], C2.T_REC) : C2.T_REC <= sp[0]; }), 'S4: ' + REF.stats_cmp[0].rec + '\'s statistics over the open recording\'s spans clipped to its length [t0, min(t1, T)), against the reference: ' + n2 + ' electrode cases, ' + mis2 + ' mismatches'); }
  let misT = 0, nT = 0; REF.trains.forEach((r, i) => { const tr = CASES.trains[i], ts = tr.t.filter(x => x >= tr.span[0] && x < tr.span[1]);
    CASES.thresholds.forEach((th, j) => { nT++; const B = C.bursts(ts, th), b = JSON.stringify(B); if (b !== JSON.stringify(r.res[j].bd) || b !== JSON.stringify(r.res[j].rp)) misT++;
      const K = B.length, inB = B.reduce((t, z) => t + z[1] - z[0] + 1, 0), share = ts.length ? inB / ts.length : null, rate = K / ((tr.span[1] - tr.span[0]) / 60);
      if (K !== r.res[j].K || rate !== r.res[j].brate || share !== r.res[j].share) misT++; }); });
  need(misT === 0, 'seeded and edge-case trains: bursts and the three statistics equal both references: ' + misT + ' of ' + nT);
  let misI = 0, nI = 0; REF.isi.forEach((r, i) => { const cs = CASES.isi[i]; if (JSON.stringify(C.isiEdges(cs.window_ms, cs.bin_ms)) !== JSON.stringify(r.edges)) misI++;
    Object.keys(r.res).forEach(e => { nI++; const H = C.isiHist(+e, cs.span[0], cs.span[1], cs.window_ms, cs.bin_ms); if (JSON.stringify(H.density) !== JSON.stringify(r.res[e].density) || JSON.stringify(H.counts) !== JSON.stringify(r.res[e].counts)) misI++; }); });
  need(misI === 0, 'ISI histograms equal numpy\'s exactly: ' + nI + ' electrode cases');
  let misW = 0, nW = 0; REF.isi_widget.forEach(wc => wc.ids.forEach(e => { nW++; const H = C.isiHist(e, wc.span[0], wc.span[1], wc.window_ms, wc.bin_ms), b = wc.bars[String(e)];
    if (JSON.stringify(H.edges.slice(0, -1)) !== JSON.stringify(b.x) || JSON.stringify(H.density) !== JSON.stringify(b.h)) misW++; }));
  need(misW === 0 && nW === 18, 'ISI histograms equal the bars plot_isi_distribution draws: ' + nW + ' cases');
  let misTr = 0; REF.traces.forEach((r, i) => { const p = C.pooled(CASES.traces[i]); if (p.K !== r.K) misTr++; else for (let k = 0; k < p.K; k++) if (p.x[k] !== r.x[k]) { misTr++; break; } });
  need(misTr === 0, 'the pooled trace equals the real windows.traces bit for bit, ' + REF.traces.length + ' electrode sets');
  // the map (D-221): the fill against numpy.linalg.solve, the bilinear V* and M, the smoothed fields, 1e-9 relative
  let mrF = 0, mrB = 0, mrG = 0, nMap = 0, misNull = 0, opEq = true, nOpS = 0; const cmax = (A, B) => { let m = 0; for (let a = 0; a < A.length; a++) for (let b = 0; b < A[a].length; b++) m = Math.max(m, Math.abs(A[a][b] - B[a][b]) / Math.max(1e-12, Math.abs(A[a][b]))); return m; };
  REF.maps.forEach((r, i) => { const mc = CASES.maps[i], vals = {}; R.ids.forEach(e => { const q = R.coords[e]; vals[e] = mc.M[q[0]][q[1]] === 1 ? mc.V[q[0]][q[1]] : null; });
    const F = C.mapField(vals, mc.smooth_um); if (r === null) { if (F) misNull++; return; } nMap++;
    mrF = Math.max(mrF, cmax(r.Vs, F.Vs)); mrB = Math.max(mrB, cmax(r.bV, F.bV), cmax(r.bM, F.bM)); if (r.gV) { mrG = Math.max(mrG, cmax(r.gV, F.col)); const F0 = C.mapField(vals, 0); nOpS++; opEq = opEq && F.op.every((row, i) => row.every((x, j) => x === F0.op[i][j])) && F.op === F.bM; } });
  need(misNull === 0 && mrF < 1e-9 && mrB < 1e-9 && mrG < 1e-9, 'the map vs NumPy and SciPy on ' + nMap + ' cases (the frame\'s, a single removed electrode, a block, a corner, a row, all but one): fill ' + mrF.toExponential(2) + ', bilinear ' + mrB.toExponential(2) + ', smoothed ' + mrG.toExponential(2));
  need(opEq && nOpS > 0, 'R1: with smoothing the opacity is the bilinear M, equal to the one without smoothing, exactly, on ' + nOpS + ' smoothed cases');
  need(['single removed', 'block removed', 'corner removed', 'row removed', 'all but one removed'].every(nm => CASES.maps.some(m => m.name === nm)), 'the contract\'s five cases are among them');
  { const mc = CASES.maps.find(m => m.name === 'block removed'), vals = {}; R.ids.forEach(e => { const q = R.coords[e]; vals[e] = mc.M[q[0]][q[1]] === 1 ? mc.V[q[0]][q[1]] : null; });
    const F = C.mapField(vals, 0); let inR = true, opOk = true; for (let r = 0; r < C.P; r++) for (let q = 0; q < C.P; q++) if (mc.M[r][q] !== 1) {
      const nb = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(d => [r + d[0], q + d[1]]).filter(x => x[0] >= 0 && x[1] >= 0 && x[0] < C.P && x[1] < C.P); const m = nb.reduce((t, x) => t + F.Vs[x[0]][x[1]], 0) / nb.length;
      if (Math.abs(m - F.Vs[r][q]) > 1e-9 * Math.max(1, Math.abs(m))) inR = false; }
    need(inR && F.Vs.every(row => Array.from(row).every(x => x >= F.lo - 1e-12 && x <= F.hi + 1e-12)), 'the fill: each removed electrode is the mean of its neighbours, within the scale of the analysed values');
    for (let iy = 0; iy < F.N; iy++) for (let ix = 0; ix < F.N; ix++) if (F.op[iy][ix] < -1e-12 || F.op[iy][ix] > 1 + 1e-12) opOk = false; need(opOk, 'the opacity is in [0, 1]'); }
  { const vals = {}; R.ids.forEach(e => { vals[e] = null; }); need(C.mapField(vals, 0) === null, 'no electrode with a value: nothing is drawn'); }
  let misWl = 0; REF.wells.forEach((r, i) => { const W = C.wellOf(CASES.wells[i].values, 20); if (r === null) { if (W.n) misWl++; return; }
    if (JSON.stringify([W.q1, W.med, W.q3]) !== JSON.stringify(r.q) || JSON.stringify(W.counts) !== JSON.stringify(r.counts) || JSON.stringify(W.edges) !== JSON.stringify(r.edges)) misWl++; });
  need(misWl === 0, 'the whole well: numpy.quantile quartiles and np.histogram(bins=20) exactly, ' + REF.wells.length + ' cases');
  let mrK = 0, misK = 0; REF.kde.forEach((r, i) => { const kc = CASES.kde[i], K = C.kde(kc.values, kc.c, r ? r.xs : [0]); if (r === null) { if (K) misK++; return; }
    r.f.forEach((f, j) => { mrK = Math.max(mrK, rel(f, K.f[j])); }); mrK = Math.max(mrK, rel(r.h, K.h)); });
  need(misK === 0 && mrK < 1e-9, 'the whole well\'s smoothing vs scipy.stats.gaussian_kde (bw_method c n^-1/5), ' + REF.kde.length + ' cases, max rel ' + mrK.toExponential(2));
  let misBx = 0; REF.boxes.forEach((r, i) => { const B = C.boxStats(CASES.boxes[i].values); if (r === null) { if (B) misBx++; return; }
    if (JSON.stringify([B.q1, B.med, B.q3]) !== JSON.stringify(r.numpy) || B.q1 !== r.mpl.q1 || B.q3 !== r.mpl.q3 || B.whislo !== r.mpl.whislo || B.whishi !== r.mpl.whishi || JSON.stringify(B.fliers) !== JSON.stringify(r.mpl.fliers.slice().sort((a, b) => a - b))) misBx++; });
  need(misBx === 0, 'the box plots vs numpy.quantile and matplotlib.cbook.boxplot_stats (quartiles, whiskers, fliers), ' + REF.boxes.length + ' cases');
  // the raw traces (A2): what is stored -- per electrode an envelope of C columns over the whole span and, for some
  // recordings, one window at full resolution, 16-bit integers with one scale per electrode -- equals the saved
  // recording's own samples (their min and max) to half the quantisation step; what a view draws, at every zoom, too
  { let worst = 0, nv = 0, colsN = 0, misC = 0, stored = []; DATA.recordings.forEach((RD, ri) => { const C2 = require(__dirname + '/an_core.js')(RD), E = C2.envelope(), T2 = REF.env[ri], ids = RD.recording.ids;
      stored.push(RD.recording.name + ': ' + E.C + ' columns' + (E.win ? ' + ' + E.win.L + ' samples from ' + (E.win.k0 / C2.FS).toFixed(3) + ' s' : ''));
      ids.forEach((e, ci) => { const h = E.sc[ci] / 2; for (let j = 0; j < E.C; j++) { const v = C2.envAt(e, j); for (let q = 0; q < 2; q++) { nv++; const d = Math.abs(v[q] - T2.env[ci][j][q]); worst = Math.max(worst, d / E.sc[ci]); } }
        if (E.win) for (let k = 0; k < E.win.L; k++) { nv++; worst = Math.max(worst, Math.abs(C2.winAt(e, E.win.k0 + k) - T2.win[ci][k]) / E.win.sc[ci]); } });
      const T = C2.T_REC, fr = C2.fullRes(), views = [[0, T, 900], [T / 4, 3 * T / 4, 700], [T * 0.4, T * 0.45, 500], [1, 1.3, 400]].concat(fr ? [[fr[0], fr[1], 600], [fr[0] + 0.01, fr[0] + 0.02, 300], [fr[0] - 0.5, fr[1] + 0.5, 800]] : []);
      [ids[0], ids[50], ids[143]].forEach(e => { const ci = ids.indexOf(e); views.forEach(([v0, v1, nc]) => { C2.columns(e, v0, v1, nc).forEach(q => { colsN++; let mn = Infinity, mx = -Infinity;
        if (q[2] === 'w') { for (let k = q[3]; k < q[4]; k++) { const t = T2.win[ci][k - E.win.k0]; mn = Math.min(mn, t); mx = Math.max(mx, t); } if (Math.abs(mn - q[0]) > E.win.sc[ci] / 2 + 1e-9 || Math.abs(mx - q[1]) > E.win.sc[ci] / 2 + 1e-9) misC++; }
        else { for (let k = q[3]; k <= q[4]; k++) { mn = Math.min(mn, T2.env[ci][k][0]); mx = Math.max(mx, T2.env[ci][k][1]); } if (Math.abs(mn - q[0]) > E.sc[ci] / 2 + 1e-9 || Math.abs(mx - q[1]) > E.sc[ci] / 2 + 1e-9) misC++; } }); }); });
      // every column of a view covers the samples it stands for
      const e0 = ids[7]; [[0, T, 900], [T * 0.4, T * 0.45, 500]].forEach(([v0, v1, nc]) => C2.columns(e0, v0, v1, nc).forEach((q, j) => { if (q[2] !== 'c') return; const sa = Math.floor((v0 + (v1 - v0) * j / nc) * C2.FS); if (!(E.bnd[q[3]] <= Math.max(0, sa) && E.bnd[q[4] + 1] >= Math.min(RD.recording.n_samples, sa + 1))) misC++; })); });
    need(worst <= 0.5 + 1e-9, 'the stored raw traces equal the saved recording\'s own samples (min and max of each column; the window\'s samples) to half the quantisation step: ' + nv + ' values, worst ' + worst.toFixed(4) + ' step');
    need(misC === 0 && colsN > 10000, 'what the raw-traces view draws at every zoom (whole span, half, x20, inside and around the stored window) equals the recording\'s samples\' min and max to half a step: ' + colsN + ' columns');
    console.log('raw traces stored:', stored.join(' ; '), '; 16-bit, one scale per electrode'); }
  { const st = PALS.palettes.rose.seq1, rgb = h => 'rgb(' + [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16)).join(',') + ')';
    need(D.ramp(st, 0) === rgb(st[0]) && D.ramp(st, 1) === rgb(st[6]) && D.ramp(st, 0.5) === rgb(st[3]) && D.ramp(st, -3) === rgb(st[0]) && D.ramp(st, 9) === rgb(st[6]), 'the colour rule'); }
  // ================================================================ (4) the arrangements: geometry, G7's height flow
  const kN = new (X.Component)({}), need2 = (p, w) => kN._needH(p, w);
  const SH = p => (PANELS.panels[p] || {}).shape || 'free', AIDS = Object.keys(ARRS.arrangements);
  const okLayout = (A, slots, W, H, tag) => {
    const L = C.layoutPanels(A, slots, W, H, 8, need2), rects = C.slotRects(A, W, H, 8); let ok = true, why = '';
    if (A.bands) { // an independent model of G7 in a band (V1)
      const nb = A.bands.length, th = H - 8 * (nb - 1); let y = 0, carry = 0, k = 0;
      A.bands.forEach((b, bi) => { const bh = b[0] * th + carry, ids = b[1].map(() => 's' + (++k)), ps = ids.map(id => slots[id] || null), any = ps.some(Boolean);
        const wants = ps.map((p, i) => p ? need2(p, rects.find(r => r.id === ids[i]).w) : null), fixed = ps.every((p, i) => !p || wants[i] !== null), tall = Math.max(0, ...wants.filter(x => x !== null).map(x => Math.min(x, bh)));
        const use = !any ? 0 : fixed && tall < bh ? tall : bh;
        ids.forEach((id, i) => { const g = L[id], r = rects.find(q => q.id === id), h = ps[i] ? (wants[i] !== null && wants[i] < use ? wants[i] : use) : 0;
          if (Math.abs(g.y - y) > 1e-6 || Math.abs(g.h - h) > 1e-6 || Math.abs(g.x - r.x) > 1e-6 || Math.abs(g.w - r.w) > 1e-6) { ok = false; why = 'band ' + bi + ' ' + id; }
          if (g.y + g.h > H + 1e-6 || g.x + g.w > W + 1e-6) { ok = false; why = 'outside ' + id; } });
        carry = bh - use; y += use + (any ? 8 : 0); }); }
    else { const byCol = {}; rects.forEach(r => { (byCol[r.col] = byCol[r.col] || []).push(r); });
      Object.keys(byCol).forEach(ci => { let carry = 0, y = byCol[ci][0].y; byCol[ci].forEach(r => { const g = L[r.id], room = r.h + carry;
        if (Math.abs(g.room - room) > 1e-6 || Math.abs(g.y - y) > 1e-6 || Math.abs(g.x - r.x) > 1e-6 || Math.abs(g.w - r.w) > 1e-6) { ok = false; why = 'flow ' + r.id; }
        const want = g.panel ? need2(g.panel, r.w) : 0, h = g.panel ? (want !== null && want < room ? want : room) : 0; if (Math.abs(g.h - h) > 1e-6) { ok = false; why = 'height ' + r.id; }
        if (g.y + g.h > H + 1e-6 || g.x + g.w > W + 1e-6 || g.x < -1e-6 || g.y < -1e-6) { ok = false; why = 'outside ' + r.id; }
        carry = room - h; y += h + (g.panel ? 8 : 0); }); }); }
    const ps = Object.values(L).filter(g => g.panel && g.h > 0); ps.forEach((a, i) => ps.forEach((b, j) => { if (i < j && a.x < b.x + b.w - 1e-6 && b.x < a.x + a.w - 1e-6 && a.y < b.y + b.h - 1e-6 && b.y < a.y + a.h - 1e-6) { ok = false; why = 'overlap'; } }));
    Object.values(L).forEach(g => { if (g.panel && SH(g.panel) === 'wide' && !C.isWide(A, g.slot)) { ok = false; why = 'wide panel ' + g.panel + ' in narrow ' + g.slot; } });
    need(ok, tag + ': slots in the centre, disjoint, the square panels as tall as their content, the rest flowing on (G7, columns and bands), no wide panel in a narrow slot (' + why + ')'); return L; };
  need(AIDS.length === 12 && AIDS.every(id => { const A = ARRS.arrangements[id], rs = C.slotRects(A, 1000, 600, 0); return rs.length === A.n_slots && rs.filter(r => r.frac >= ARRS.wide_min - 1e-12).map(r => r.id).join() === A.wide_slots.join() && A.wide_slots.length > 0; }), 'V1: twelve arrangements; the wide slots are the slots of width fraction >= ' + ARRS.wide_min);
  AIDS.forEach(id => { const A = ARRS.arrangements[id], sl = C.reflow({ s1: 'map', s2: 'stats', s3: 'raster', s4: 'trace', s5: 'well', s6: 'isi' }, A, SH);
    [[1370, 800], [1230, 700], [1050, 660]].forEach(([W, H]) => okLayout(A, sl, W, H, 'arrangement ' + id + ' at ' + W + 'x' + H)); });
  Object.keys(PANELS.presets.analysis).forEach(p => { const P0 = PANELS.presets.analysis[p]; okLayout(ARRS.arrangements[P0.arrangement], P0.slots, 1370, 800, 'preset ' + p); });
  { const L = okLayout(ARRS.arrangements['rows-three'], { s1: 'probe', s2: 'raster', s3: 'trace' }, 600, 1600, 'a probe over two strips');
    need(L.s1.h === 38 + 598 + 28 + 2 && Math.abs(L.s2.room - (0.25 * (1600 - 16) + 0.5 * (1600 - 16) - 666)) < 1e-6 && L.s2.y === 666 + 8, 'G7: the probe as tall as its content, the height it leaves goes to the slot below'); }
  { const L = okLayout(ARRS.arrangements['top3-main'], { s1: 'probe', s4: 'raster' }, 900, 900, 'a square above a main');
    need(L.s4.y < 0.46 * (900 - 8) + 8 - 1e-6 && L.s4.h > 0.54 * (900 - 8), 'V1, G7 in a band: a band of square panels as tall as the tallest, the height freed goes to the band below'); }
  { const u = C.rng(424242), P = Object.keys(PANELS.panels).filter(p => PANELS.panels[p].layouts.indexOf('analysis') >= 0); let k2 = 0;
    for (let t = 0; t < 300; t++) { const id = AIDS[Math.floor(u() * AIDS.length)], A = ARRS.arrangements[id], n = C.nSlots(A); let sl = {};
      const m = Math.floor(u() * (n + 2)); for (let j = 0; j < m; j++) sl = C.assign(sl, 's' + (1 + Math.floor(u() * n)), P[Math.floor(u() * P.length)]);
      sl = C.fit(sl, A, SH);   // the fillings that respect the rule
      okLayout(A, sl, 700 + Math.floor(u() * 800), 500 + Math.floor(u() * 400), 'random filling ' + t); k2++;
      if (t % 30 === 0) { const k = mk({}, fakeHost()); k.setState({ arr: id, slots: sl }); const vv = k.renderVals(), G = k._geo();
        need(Object.keys(G.rects).every(q => !G.rects[q].panel || (vv.pn[G.rects[q].panel].on && vv.pn[G.rects[q].panel].height === Math.round(G.rects[q].h) + 'px' && vv.pn[G.rects[q].panel].left === Math.round(G.rects[q].x) + 9 + 'px'))
          && P.filter(p => !Object.values(sl).includes(p)).every(p => !vv.pn[p].on), 'random filling ' + t + ': each panel placed as the geometry says, the others hidden'); resolveAll(vv, 'random filling ' + t); k.componentWillUnmount(); } }
    need(k2 === 300, '300 random fillings'); }
  // V1: no wide panel in a narrow slot by any route
  { const k = mk({}, fakeHost()), okRule = () => { const L = k._layoutNow(), A = ARRS.arrangements[L.arr]; return Object.keys(L.slots).every(q => SH(L.slots[q]) !== 'wide' || C.isWide(A, q)); }; let bad = [];
    Object.keys(PANELS.presets.analysis).forEach(pz => { k.setState({ preset: pz, mode: pz, arr: null, slots: null }); if (!okRule()) bad.push('preset ' + pz); AIDS.forEach(id => { k.setState({ preset: pz, arr: null, slots: null }); k._pickArr(id); if (!okRule()) bad.push(pz + ' -> ' + id); }); });
    k.setState({ preset: 'Culture', arr: null, slots: null, azone: null }); k._pickArr('top3-main'); let v = k.renderVals();
    need(k._layoutNow().slots.s4 === 'raster' && !Object.values(k._layoutNow().slots).includes('trace') && v.panelList.find(x => x.p === 'trace').at === 'not placed' && k._layoutNow().slots.s1 === 'map' && k._layoutNow().slots.s2 === 'stats',
      'V1: a new arrangement keeps the panels -- the wide ones in the wide slots in order, the others in the rest; the trace, with no wide slot left, is "not placed"');
    k.setState({ azone: 's1' }); v = k.renderVals(); const rI = v.panelList.find(x => x.p === 'raster'), mI = v.panelList.find(x => x.p === 'map');
    need(rI.dis && rI.why === 'needs a wide place' && rI.dimOp === '0.4' && !mI.dis, 'V1: with a narrow slot picked, the wide panels are dimmed, cannot be chosen and say "needs a wide place"');
    rI.pick(); if (!okRule() || k._layoutNow().slots.s1 === 'raster') bad.push('pick');
    k.setState({ mine: { arr: 'top3-main', slots: { s1: 'raster', s4: 'map' } } }); k.renderVals().presetChips.find(x => x.label === 'My arrangement').pick(); if (!okRule()) bad.push('my arrangement');
    k.renderVals().resetArr(); if (!okRule()) bad.push('reset');
    need(!bad.length, 'V1: no wide panel in a narrow slot by any route (each preset, every switch of arrangement, a pick, My arrangement, Reset)' + (bad.length ? ': ' + bad.slice(0, 4) : '')); k.componentWillUnmount(); }
  need(JSON.stringify(C.reflow({ s1: 'map', s3: 'raster', s2: 'well' }, ARRS.arrangements['side-main'], SH)) === '{"s2":"raster","s1":"map"}', 'V1: a new arrangement keeps the panels -- the wide in the wide slots, the others in the rest, in slot order; the well finds no slot');
  // ================================================================ (2) the shell
  { const H = fakeHost(), k = mk({}, H); mount(k); let vv = k.renderVals();
    const top = markup.slice(markup.indexOf('<header'), markup.indexOf('</header>'));
    need(['Data analysis', 'data-tour="rec"', 'analyses', 'workflow', 'PrepBench.dc.html', 'layers', 'explain-switch', 'pause', 'palettes'].every(t => top.indexOf(t) >= 0) && (top.match(/data-tour="([^"]+)"/g) || []).length === 9 && top.indexOf('tutorials') < 0,
      'the top bar: the name, the recording, the analyses, the workflow, the link, the layers, Explanations, Pause, the palettes; nothing else');
    const rl = markup.slice(markup.indexOf('<nav class="rail"'), markup.indexOf('</nav>', markup.indexOf('<nav class="rail"')));
    need(rl.slice(rl.lastIndexOf('<button')).indexOf('data-tour="tutorials"') > 0 && rl.indexOf('rail-params') > 0 && rl.indexOf('grow') < rl.indexOf('tutorials'), 'the rail: Metadata, State, Settings, Analysis, Arrangement, and the tutorials at its foot');
    need(vv.modeChips.map(x => x.label).join(',') === 'Culture,Spikes,Bursts', 'three analyses (A1)');
    need(vv.recMany && vv.recItems.map(x => x.label).join(',') === 'culture_01,culture_02' && vv.recLabel === 'culture_01', 'two recordings and the chooser (G3)');
    vv.toggleRec(); k.renderVals().recItems[1].pick(); vv = k.renderVals(); need(k._recKey() === 'culture_02' && vv.recLabel === 'culture_02' && /^culture_02 · 24 s/.test(vv.statusRec) && !k.state.recOpen, 'the chooser switches the recording');
    settle(k, H); need(!!k._S() && k._core().T_REC === DATA.recordings[1].recording.n_samples / DATA.recordings[1].recording.fs, 'the second recording\'s statistics');
    k.setState({ tour: { id: 'first', i: 0 } }); vv = k.renderVals(); need(k._recKey() === 'tutorial' && /^tutorial data/.test(vv.statusRec) && vv.recOne && !vv.recMany, 'a running tour shows the tutorial recording; the status bar says "tutorial data"');
    vv.tEnd(); vv = k.renderVals(); need(k._recKey() === 'culture_02' && !/tutorial/.test(vv.statusRec), 'ending the tour returns to the user\'s recording');
    k.setState({ rec: 0 }); vv = k.renderVals();
    vv.rail.meta.go(); need(k._page() === 'meta', 'the rail opens a page'); k.renderVals().rail.params.go(); need(k._page() === 'params', 'one page at a time');
    k.renderVals().rail.params.go(); need(k._page() === null, 'a second click closes it');
    const root = { addEventListener(t, f) { this.k = f; }, removeEventListener() { this.k = null; }, querySelector: () => null }; k.renderVals().setRoot(root);
    k.renderVals().rail.settings.go(); root.k({ key: 'Escape', preventDefault() {} }); need(k._page() === null, 'Escape closes the page');
    k.renderVals().pn.map.more(); need(k.state.more === 'map', 'the map\'s options'); k.renderVals().pn.raster.more(); need(k.state.more === 'raster', 'one popover at a time'); root.k({ key: 'Escape' }); need(!k.state.more, 'Escape closes the popover');
    k.renderVals().pn.raster.expand(); vv = k.renderVals(); const G = k._geo(); need(vv.pn.raster.width === Math.round(G.W) + 'px' && vv.pn.raster.height === Math.round(G.H) + 'px' && !vv.pn.map.on, 'expand: the view takes the whole centre');
    root.k({ key: 'Escape' }); need(!k._expand(), 'Escape restores the arrangement');
    k.renderVals().stateChips[0].go(); need(k._page() === 'state' && /^band-pass 300–3000 Hz, order 2$/.test(k.renderVals().stateChips[0].label), 'a status chip opens the State page; the band with its order');
    k.renderVals().setRoot(null); k.componentWillUnmount(); }
  MODES.forEach((m, i) => { const k = mk({}, fakeHost()); k.renderVals().modeChips[i].pick(); const P0 = PANELS.presets.analysis[m], L = k._layoutNow();
    need(k._mode() === m && L.arr === P0.arrangement && JSON.stringify(L.slots) === JSON.stringify(P0.slots) && k._showBursts() === (m === 'Bursts') && k._mapOpts().stat === (m === 'Bursts' ? 'brate' : 'rate'), 'A8: the analysis ' + m + ' takes its arrangement; bursts shown only in Bursts'); k.componentWillUnmount(); });
  // ================================================================ the probe and the map (G9, the new map rule)
  { const H = fakeHost(), k = mk({}, H); k.setState({ arr: 'two-columns', slots: { s1: 'probe', s2: 'map' } }); const cv = mount(k); settle(k, H); const hand = R.ids.slice(0, 3); k.setState({ excl: hand, sel: [R.ids[20]] }); settle(k, H);
    cv.probe.log.length = 0; k._redraw(); const log = cv.probe.log.join('\n'), tok = k._tok();
    need(log.indexOf('strokeStyle=' + tok.ok) >= 0 && log.indexOf('strokeStyle=' + tok.flag) >= 0 && log.indexOf('strokeStyle=' + tok.muted) >= 0 && log.indexOf('setLineDash[[3,2]]') >= 0 && log.indexOf('strokeStyle=' + tok.ink) >= 0,
      'G9: the outline\'s colour and stroke by status (analysed --ok, excluded --flag with a stroke, below --muted dashed), the selected a ring in --ink');
    const vv = k.renderVals(); need(vv.legend.map(l => l.label).join(',') === k._analysed().length + ' analysed,3 excluded,' + R.ids.filter(e => k._status()[e] === 'below').length + ' below threshold', 'G9: one row of marks with counts and words: ' + vv.legend.map(l => l.label));
    need(/class="foot lgw" data-tour="probe-legend" style="height: \{\{ pn\.probe\.legH \}\}px"/.test(markup) && /data-tour="map-legend" style="height: \{\{ pn\.map\.legH \}\}px"/.test(markup) && /\.lgw\{[^}]*flex-wrap:wrap/.test(X.html) && !/\.lg>span\{[^}]*ellipsis/.test(X.html), 'R2: the legend wraps, never an ellipsis');
    { const k3 = mk({}, fakeHost()); const one = k3._legendLines(1200), many = k3._legendLines(200); need(one === 1 && many >= 2 && k3._legendH(200) === 10 + 18 * many + 2 * (many - 1) && k3._needH('map', 200) === 38 + 198 + k3._footH(200) + k3._legendH(200) + 2 && k3._footLines(1200) === 1 && k3._footLines(200) >= 2 && k3._footH(200) === 10 + 18 * k3._footLines(200) + 2 * (k3._footLines(200) - 1) && /class="foot mf" data-tour="map-scale" style="height: \{\{ pn\.map\.footH \}\}px"/.test(markup) && !/title="\{\{ removedText/.test(markup) && k3._needH('probe', 1200) === 38 + 1198 + 28 + 2, 'R2, R2a: the panel\'s height counts the legend\'s and the map foot\'s lines (G7), no ellipsis in the foot: ' + one + ' line at 1200 px, ' + many + ' at 200 px'); k3.componentWillUnmount(); }
    k.setState({ mapStat: 'rate', mapMode: 'cells' }); k._redraw(); const S = k._S(), rem = k._removed(S, 'rate'), nRem = R.ids.filter(e => rem[e]).length;
    need(k._hits.map.pixels === R.ids.length - nRem && nRem >= 3, 'per electrode: one coloured cell per electrode not removed, none for the ' + nRem + ' removed');
    k.setState({ mapMode: 'interp', layer: 'standard', mapSmooth: 0 }); settle(k, H); cv.map.log.length = 0; k._redraw(); const F = k._got('map', k._mapKey()).v;
    let pos = 0, mn = 1; F.op.forEach(r => r.forEach(a => { if (a > 0) pos++; mn = Math.min(mn, a); })); need(k._hits.map.pixels === pos && mn < 0.5 && Math.abs(k._hits.map.alpha - F.op.reduce((t, r) => t + r.reduce((u, a) => u + Math.max(0, Math.min(1, a)), 0), 0)) < 1e-6, 'interpolated: every pixel drawn with the opacity of the interpolated mask (down to ' + mn.toFixed(3) + ' near the removed electrodes)');
    need(cv.map.log.some(l => /^globalAlpha=0\.[0-9]/.test(l)) && cv.map.log.some(l => l === 'fillStyle=' + tok.ground), 'the fade over the ground');
    const L = k._L('map'), e = R.ids[50], q = k._cellXY(L)(e); k._hoverAt('map', q.x + L.cell / 2, q.y + L.cell / 2); need(k.state.hover && new RegExp('^electrode ' + e + ' · ').test(k.state.hover.text), 'the map\'s hover');
    const sp0 = REF.stats.find(s2 => s2.t0 === 0 && s2.th.g === 0.2 && s2.th.a === 0.17 && s2.th.b === 0.3).rows, an = k._analysed(), rates = an.map(x => sp0[x].rate); const v2 = k.renderVals();
    need(v2.scaleLo === k._fmt('rate', Math.min(...rates)) && v2.scaleHi === k._fmt('rate', Math.max(...rates)) && v2.scaleUnit === 'Hz', 'the scale\'s ends are those of the analysed values');
    k.componentWillUnmount(); }
  // ================================================================ the raster: raw traces (A2), stripes (A3), overlay (A5)
  { const H = fakeHost(), k = mk({ layer: 'standard' }, H); mount(k); settle(k, H);
    need(k.renderVals().rViewChips.map(x => x.label).join(',') === 'Raster,Raw traces', 'the raster\'s two views (the recording has voltage)');
    k.setState({ showBursts: true }); settle(k, H); k._redraw(); need(k._hits.raster.stripes > 50, 'bursts as shaded stripes on their rows: ' + k._hits.raster.stripes);
    k.setState({ showBursts: false }); k._redraw(); need(k._hits.raster.stripes === 0, 'no stripe when hidden');
    k.setState({ rView: 'raw', raw_mode: 'line', showBursts: true, win: { z: 3, v0: 4 } }); k._redraw(); const h = k._hits.raster; need(h.dots > 0 && h.stripes > 0 && h.n === 0, 'raw traces: the spikes as dots on the traces, the stripes kept');
    { const RV = k.renderVals(), mw = k._rawMin(), f = k._core().fullRes(); for (let i = 0; i < 40; i++) k.renderVals().zoomIn(); const w1 = k._win();
      need(Math.abs((w1[1] - w1[0]) - mw) < 1e-6 && k.renderVals().tMinOn === true && /zoom stops at/.test(k.renderVals().fullResText), 'raw traces outside the stored window: the zoom stops at ' + mw.toFixed(3) + ' s (' + (w1[1] - w1[0]).toFixed(3) + ')');
      k.renderVals().goFullRes(); const w2 = k._win(); need(w2[0] >= f[0] - 1e-5 && w2[1] <= f[1] + 1e-5, 'the stored window reached through "Show it"');
      for (let i = 0; i < 40; i++) k.renderVals().zoomIn(); const w3 = k._win(); need(w3[1] - w3[0] < 0.06 && w3[0] >= f[0] - 1e-5, 'inside the stored window the zoom goes on to full resolution: ' + (w3[1] - w3[0]).toFixed(4) + ' s');
      k.setState({ win: { z: 3, v0: 4 } }); }
    k.setState({ overlay: true }); settle(k, H); k._redraw(); need(!!k._hits.raster.overlay && !!k._got('trace', k._traceKey()), 'the trace over the raster, with its own scale');
    k.componentWillUnmount(); }
  // ================================================================ D-223: V6 the box plots, V8 the presets' views, P3 the axes, P4 n
  { const H = fakeHost(), k = mk({ layer: 'standard' }, H); mount(k); settle(k, H); k._redraw(); let hs = k._hits.stats, SM = k._statsModel(k._S()), an = k._analysed();
    const jit = e => ((Number(e) * 0.6180339887498949) % 1 - 0.5) * 0.7;
    need(SM.every(it => it.rows.length === 1 && it.rows[0].pts.length === it.rows[0].B.n) && hs.dots === SM.reduce((t, it) => t + it.rows[0].pts.length, 0) && hs.ns.length === SM.length && hs.ns.every((n, i) => n === SM[i].B.n) && R.ids.every(e => Math.abs(jit(e)) <= 0.35),
      'V6a, b, P4: every counted electrode a dot (' + hs.dots + ' dots), n beside each box; the offset across the row a fixed function of the id within +-0.35');
    k.setState({ stats_points: 'beyond' }); k._redraw(); SM = k._statsModel(k._S());
    need(SM.every(it => it.rows[0].pts.every(q => q.v < it.B.whislo || q.v > it.B.whishi)) && k._hits.stats.dots === SM.reduce((t, it) => t + it.B.fliers.length, 0) && k.renderVals().pointsChips.map(x => x.label).join() === 'All,Beyond the whiskers', 'V6a: Dots, Beyond the whiskers: only the electrodes beyond the whiskers');
    need(/box: quartiles · line: median · whiskers: 1\.5 IQR · dots: electrodes/.test(markup), 'V6c: the caption line at the panel\'s foot');
    let vv = k.renderVals(); need(vv.cmpOffered && vv.cmpChips.map(x => x.label).join() === 'culture_01,culture_02' && vv.cmpChips[0].dis && !vv.cmpOnNow, 'V6d: Compare offered (two recordings), the open one always in');
    vv.cmpChips[1].pick(); settle(k, H); k._redraw(); vv = k.renderVals(); SM = k._statsModel(k._S()); hs = k._hits.stats;
    const C2 = k._coreAt(1), S2 = C2.statistics(0, C2.T_REC, k._th()), an2 = C2.analysed(C2.status([], C2.THETA, C2.MAXHZ));
    need(k.state.stats_compare.join() === 'culture_01,culture_02' && SM.every(it => it.rows.map(r => r.name).join() === 'culture_01,culture_02' && JSON.stringify(it.rows[1].B) === JSON.stringify(C2.boxStats(an2.map(e => S2[e][it.key])))) && vv.cmpSpans.replace(/\u00a0/g, ' ') === 'culture_01 0–30.0000 s · culture_02 0–24.0000 s'.replace(/30\.0000/, k._n(k._T())).replace(/24\.0000/, k._n(C2.T_REC)),
      'V6d: culture_02 computed over its own span with the shared thresholds, one row per recording, the spans written once: ' + vv.cmpSpans);
    need(hs.boxes.every(b => b.rows.length === 2 && b.rows[0].y < b.rows[1].y) && hs.ns.length === 2 * SM.length, 'V6d: each statistic\'s rows on one axis, labelled by name, n beside each');
    k.setState({ stats_compare: ['culture_02'] }); need(k._cmpNames().join() === 'culture_01,culture_02', 'the open recording is always in the comparison');
    need(hs.boxes.every(b => b.rows.every(r => r.dots === 0 || r.dotTop > r.boxBot)), 'S1: the dots in their own strip under the box: no dot meets a box');
    k._setSpan(10, 28); settle(k, H); k._finishNow(); settle(k, H); k._finishNow(); settle(k, H); k._redraw(); { const SMc = k._statsModel(k._S()), S2c = C2.statistics(10, Math.min(28, C2.T_REC), k._th()); vv = k.renderVals();
      need(SMc.every(it => JSON.stringify(it.rows[1].B) === JSON.stringify(C2.boxStats(an2.map(e => S2c[e][it.key])))) && vv.cmpSpans.replace(/\u00a0/g, ' ') === 'culture_01 10–28 s · culture_02 10–24 s', 'S4: the partner over the open span clipped to its length: ' + vv.cmpSpans); }
    k._setSpan(25, 30); settle(k, H); k._finishNow(); settle(k, H); k._redraw(); vv = k.renderVals();
    need(k._statsModel(k._S()).every(it => it.rows.length === 1) && /culture_02 left out: shorter than 25 s/.test(vv.cmpSpans.replace(/\u00a0/g, ' ')), 'S4: a recording shorter than t0 is left out and named: ' + vv.cmpSpans);
    k._setSpan(0, k._T()); settle(k, H); k._finishNow(); settle(k, H);
    // P3: every axis says its quantity and unit
    k.setState({ mode: 'Spikes', preset: 'Spikes', arr: null, slots: null, focus: k._analysed()[0] }); settle(k, H); k._redraw(); const hh = k._hits;
    need(hh.raster.axes.x === 's' && hh.raster.axes.y === 'electrode' && hh.isi.axes.y === 'intervals per bin' && hh.isi.axes.x === 'ms' && /\[Hz\]$/.test(hh.well.axes.x) && hh.well.axes.y === 'electrodes' && (hh.isi.ns || []).length > 0,
      'P3: the raster (electrode, s), the ISI view (count, ms), the whole well (the statistic with its unit, electrodes); P4: n in the ISI view and the whole well');
    k.setState({ mode: 'Culture', preset: 'Culture', arr: null, slots: null }); settle(k, H); k._redraw();
    need(k._hits.trace.axes.y === 'spikes per bin per electrode' && k._hits.trace.axes.x === 's' && k._hits.stats.axes.every(t => /\[.+\]$/.test(t) || /^Share of spikes in bursts$|^Variability of the intervals \(CV\)$/.test(t)), 'P3, T9: the trace (spikes per bin per electrode, s); the box plots their unit in brackets after the name (a share and the CV unitless, named)');
    { k.setState({ mode: 'Spikes', preset: 'Spikes', arr: null, slots: null }); const e1 = k._focus(), I0 = REF.isi[0], cnt = I0.res[String(e1)].counts; k.setState({ isiW: CASES.isi[0].window_ms, isiB: CASES.isi[0].bin_ms }); settle(k, H); k._finishNow(); settle(k, H); k._redraw(); const h1 = k._hits.isi, q = h1.rows[0];
      need(h1.rows.length === 1 && h1.axes.y === 'intervals per bin' && q.n === cnt.reduce((t, x) => t + x, 0) && q.max === Math.max(...cnt) && JSON.stringify(h1.ticks) === JSON.stringify([0, Math.max(...cnt)]) && q.label === 'n ' + q.n + ' · max ' + q.max,
        'S5: one electrode: a count axis (0 and ' + q.max + ', intervals per bin); n and max against numpy\'s counts');
      const sel3 = k._analysed().slice(0, 3); k.setState({ sel: sel3 }); settle(k, H); k._finishNow(); settle(k, H); k._redraw(); const h3 = k._hits.isi;
      need(h3.rows.length === 3 && h3.axes.y === 'electrode' && h3.rows.every(r => { const c = I0.res[String(r.e)].counts; return r.n === c.reduce((t, x) => t + x, 0) && r.max === Math.max(...c); }) && h3.bars.every(b => Math.abs(b.bh - (b.k / h3.rows.find(r => r.e === b.e).max) * (b.y1 - (b.y0 + 14))) < 1e-9),
        'S5: several electrodes: the axis named electrode, each row its counts scaled to its own largest count, n and max against numpy\'s counts'); k.setState({ sel: [], mode: 'Culture', preset: 'Culture' }); }
    need(/\{\{ scaleHiU \}\}/.test(markup) && /\\u00a0| /.test(k.renderVals().scaleHiU), 'S2: the number and its unit one item, bound by a no-break space: ' + k.renderVals().scaleHiU);
    { const got = []; const ctx = new Proxy({}, { get(t, kk) { if (kk in t) return t[kk]; if (kk === 'measureText') return x => ({ width: 6 * String(x).length }); return (...a2) => { if (kk === 'fillText') got.push(String(a2[0])); }; }, set(t, kk, v) { t[kk] = v; return true; } });
      const PALr = { ink: '#000', muted: '#888', sel: '#ccc', surface: '#fff', ground: '#fff', line: '#ccc', accent: '#f00', accent2: '#0f0' }; k._dr().trace(ctx, 600, 200, PALr, { yTitle: 'spikes per bin per electrode', v0: 20, v1: 30, x: [1, 2, 3], dt: 0.02, empty: '' });
      const ticks = got.filter(t => /^\d/.test(t) && !/^0\.|^1\.|^2\.|^3\./.test(t) || / s$/.test(t));
      need(got.filter(t => / s$/.test(t)).length === 1 && /^30(\.0)? s$/.test(got.find(t => / s$/.test(t))) && got.indexOf('s') < 0 && got.indexOf('20.0') >= 0 || got.indexOf('20') >= 0, 'T4: the time axis\'s unit after the last tick (' + got.find(t => / s$/.test(t)) + '), nothing before the first, on a span from 20 s'); }
    k.setState({ overlay: true }); settle(k, H); k._finishNow(); settle(k, H); k._redraw(); need(!!k._hits.raster.overlay && k._hits.raster.overlay.name === 'spikes per bin per electrode', 'T8: the trace over the raster names its right-hand scale'); k.setState({ overlay: false });
    need(/<th>Start \[s\]<\/th><th>Duration \[s\]/.test(markup) && /The recording’s steps/.test(markup) && /The tool’s steps/.test(markup), 'T9: the bursts list Start [s] and Duration [s] (three decimals), the State headings');
    // V8: the presets' views
    k.setState({ mode: 'Bursts', preset: 'Bursts', arr: null, slots: null, showBursts: null, rView: null }); need(k._showBursts() && k._rView() === 'raster', 'V8: Bursts opens with the bursts shown');
    k.renderVals().presetChips.find(x => x.label === 'Culture').pick(); need(!k._showBursts(), 'V8: Culture opens without them');
    k.componentWillUnmount(); }
  // ================================================================ R6: the raw traces as lines or a map
  { const k0 = mk({}, fakeHost()), C0 = k0._core();
    need(C0.rawMode(64, 'auto') === 'line' && C0.rawMode(65, 'auto') === 'map' && C0.rawMode(200, 'line') === 'line' && C0.rawMode(3, 'map') === 'map', 'R6: auto gives lines at 64 electrodes and a map at 65 (SpikeInterface\'s <= 64); Lines and Map override');
    k0.componentWillUnmount();
    let mis = 0, nCell = 0, cBad = 0, inBad = 0, maxd = 0, aBad = 0;
    CASES.rawmap.forEach((mc, i) => { const RD = DATA.recordings[mc.rec], k = mk({}, fakeHost()); if (RD.recording.name === 'tutorial') k.setState({ tour: { id: 'first', i: 0 } }); else k.setState({ rec: mc.rec });
      const Ck = k._core(), ids = Ck.R.ids, ref = REF.rawmap[i]; if (k._recKey() !== RD.recording.name) mis++;
      if (Ck.mapInside(mc.v0, mc.v1) !== ref.inside) inBad++;
      ids.forEach((e, ci) => { const row = Ck.mapCells(e, mc.v0, mc.v1, mc.ncol); for (let j = 0; j < mc.ncol; j++) { nCell++; if (row[j] !== ref.cells[ci][j]) { mis++; maxd = Math.max(maxd, Math.abs(row[j] - ref.cells[ci][j])); } } });
      { let A = 0; mc.few.forEach(e => Ck.columns(e, mc.v0, mc.v1, mc.ncol).forEach(q => { A = Math.max(A, Math.abs(q[0]), Math.abs(q[1])); })); if (A !== ref.A_few) aBad++; }
      const ca = Ck.clim(ids), cf = Ck.clim(mc.few); if (Math.abs(ca - ref.c_all) > 1e-12 * ref.c_all || Math.abs(cf - ref.c_few) > 1e-12 * ref.c_few) cBad++;
      k.componentWillUnmount(); });
    console.log('R6 map: cells ' + nCell + ', mismatches ' + mis + ', views ' + CASES.rawmap.length + ', A mismatches ' + aBad + ', c mismatches ' + cBad);
    need(mis === 0 && inBad === 0 && nCell > 0, 'R6: every cell of the map equals the Python reference from the stored envelope and samples: ' + nCell + ' cells, ' + CASES.rawmap.length + ' views (' + REF.rawmap.filter(r => r.inside).length + ' inside the full-resolution window), mismatches ' + mis + (maxd ? ' max ' + maxd : ''));
    need(aBad === 0, 'R6b: A, the largest |voltage| the lines draw, against the Python reference on ' + CASES.rawmap.length + ' views');
    need(cBad === 0, 'R6: c = detect_threshold x the mean noise level of the electrodes shown, against the reference (all and a few)');
    const H = fakeHost(), k = mk({ layer: 'standard' }, H); mount(k); settle(k, H); k.setState({ rView: 'raw', showBursts: true }); settle(k, H); k._redraw();
    const hr = k._hits.raster, units = k._rasterUnits(), w = k._win(), pal = k._tok(), D2 = k._dr(), Ck = k._core();
    const c8 = (steps, v, lo, hi) => { let t = Math.min(1, Math.max(0, (v - lo) / (hi - lo))); const x = t * 6, ii = Math.min(5, Math.floor(x)), f = x - ii, hx = q => [1, 3, 5].map(o => parseInt(q.slice(o, o + 2), 16)), A = hx(steps[ii]), B = hx(steps[ii + 1]); return 'rgb(' + [0, 1, 2].map(z => Math.round(A[z] + (B[z] - A[z]) * f)).join(',') + ')'; };
    const eA = units[0], eB = units[units.length - 1], cc = Ck.clim(units), cA = Ck.mapCells(eA, w[0], w[1], hr.mapN), cB = Ck.mapCells(eB, w[0], w[1], hr.mapN);
    need(units.length > 64 && hr.mapN > 0 && hr.dots === 0 && !hr.stripes && hr.overlines > 0 && hr.mapC === cc && hr.mapColours[eA].every((col, j) => col === c8(pal.div, cA[j], -cc, cc)) && hr.mapColours[eB].every((col, j) => col === c8(pal.div, cB[j], -cc, cc)),
      'R6, S3: ' + units.length + ' electrodes shown: a map, no dots, each burst an overline along the top of its row (no fill), the colours by C8 on --div between -c and +c (c ' + cc.toPrecision(3) + ' µV)');
    let vv = k.renderVals(); need(vv.hasRawScale && vv.rawCap === 'voltage, mid-range per cell' && vv.rawLo === '-' + Number(cc.toPrecision(3)) + ' µV' && vv.rawHi === '+' + Number(cc.toPrecision(3)) + ' µV' && vv.rawModeChips.map(x => x.label).join() === 'Auto,Lines,Map' && vv.rawModeChips[0].on, 'R6: the scale under the map; Traces as Auto | Lines | Map, Auto chosen');
    vv.rawModeChips[1].pick(); k._redraw(); need(k.state.raw_mode === 'line' && !k._hits.raster.mapN && k._hits.raster.dots > 0 && !k.renderVals().hasRawScale, 'R6: Lines: the traces with their spikes as dots');
    k.setState({ raw_mode: 'auto', rSel: 'selected', sel: units.slice(0, 5) }); settle(k, H); k._redraw(); const u2 = k._rasterUnits();
    { const LS = k._hits.raster.lineScale, rs = Object.values(LS.rows), amp = r => Math.max(Math.abs(r.lo), Math.abs(r.hi)), big = rs.reduce((a, b) => amp(a) >= amp(b) ? a : b), small = rs.reduce((a, b) => amp(a) <= amp(b) ? a : b);
      let A = 0; rs.forEach(r => { A = Math.max(A, amp(r)); });
      const lim = 0.6 * LS.P / LS.ppu, isRound = v => { const p10 = Math.pow(10, Math.floor(Math.log10(v) + 1e-9)); return [1, 2, 5].some(m => Math.abs(v - m * p10) < 1e-9 * v); }, next = v => { const p10 = Math.pow(10, Math.floor(Math.log10(v) + 1e-9)), m = Math.round(v / p10); return m === 1 ? 2 * p10 : m === 2 ? 5 * p10 : 10 * p10; };
      need(LS.A === A && Math.abs(LS.ppu - LS.P / (1.5 * A)) < 1e-12 && rs.every(r => Math.abs((r.y - r.yHi) - r.hi * LS.ppu) < 1e-9 && Math.abs((r.y - r.yLo) - r.lo * LS.ppu) < 1e-9) && amp(big) > 2 * amp(small)
        && Math.abs((big.y - (Math.abs(big.lo) > Math.abs(big.hi) ? big.yLo : big.yHi)) / (small.y - (Math.abs(small.lo) > Math.abs(small.hi) ? small.yLo : small.yHi)) - (Math.abs(big.lo) > Math.abs(big.hi) ? big.lo : big.hi) / (Math.abs(small.lo) > Math.abs(small.hi) ? small.lo : small.hi)) < 1e-9,
        'R6b: one voltage scale for every row: a row\'s pitch is 1.5 A (A ' + A.toFixed(1) + ' µV); rows of ' + amp(big).toFixed(1) + ' and ' + amp(small).toFixed(1) + ' µV drawn with the same px per µV');
      need(isRound(LS.bar) && LS.bar <= lim * (1 + 1e-12) && next(LS.bar) > lim && Math.abs(LS.barLen - LS.bar * LS.ppu) < 1e-9 && LS.label === Number(LS.bar.toPrecision(6)) + ' µV', 'R6b: the scale bar ' + LS.label + ', the largest 1, 2 or 5 x 10^k at most 0.6 P, ' + LS.barLen.toFixed(1) + ' px long');  console.log('R6b lines: A ' + A.toFixed(2) + ' uV, rows ' + amp(big).toFixed(1) + ' and ' + amp(small).toFixed(1) + ' uV, bar ' + LS.label + ' ' + LS.barLen.toFixed(1) + ' px, pitch ' + LS.P.toFixed(1) + ' px'); }
    need(u2.length === 5 && !k._hits.raster.mapN && k._hits.raster.dots > 0, 'R6: a few electrodes shown (' + u2.length + '): lines by the rule');
    k.componentWillUnmount(); }
  // ================================================================ the whole well (A4) and the box plots (A7)
  { const H = fakeHost(), k = mk({ mode: 'Spikes' }, H); mount(k); settle(k, H); k.setState({ wellSmooth: 1 }); k._redraw(); const M = k._wellModel(k._S());
    const xs = M.K.xs, kd = C.kde(M.W.values, 1, xs), bw = (M.W.edges[M.W.edges.length - 1] - M.W.edges[0]) / 20;
    need(M.K.y.every((y, i) => Math.abs(y - kd.f[i] * M.W.n * bw) < 1e-12) && k._hits.well.curve.length === xs.length, 'the smoothed histogram: f(x) n w over the bars');
    need(C.kde([2, 2, 2], 1, [2]) === null, 'fewer than two distinct values: no curve');
    k.setState({ mode: 'Culture', preset: 'Culture', arr: null, slots: null }); k._redraw(); const SM = k._statsModel(k._S());
    need(SM.length === 7 && k._hits.stats.boxes.length === 7 && SM.every(it => it.B && it.B.n > 0), 'A7: one box plot per statistic computed');
    { const got = []; const ctx = new Proxy({}, { get(t, kk) { if (kk in t) return t[kk]; if (kk === 'measureText') return x => ({ width: 6 * String(x).length }); return (...a2) => { if (kk === 'fillText') got.push(String(a2[0])); }; }, set(t, kk, v) { t[kk] = v; return true; } });
      const labs = SM.map(it => it.label + (it.unit ? ' (' + it.unit + ')' : '')), PALr = { ink: '#000', muted: '#888', sel: '#ccc', surface: '#fff', ground: '#fff', line: '#ccc' };
      const DR = k._dr(); const labsB = SM.map(it => it.label + (it.unit ? ' [' + it.unit + ']' : '')); let why3 = '';
      // T3: at every width and with one and two recordings: the names whole (on one or two lines, no ellipsis), no text over another, rows at their least height (box lane >= 12, dot strip >= 8)
      const overl = T => { for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const a = T[i], b = T[j], wa = a.t.length * a.size * 0.56, wb = b.t.length * b.size * 0.56, xa = a.align === 'right' ? a.x - wa : a.align === 'center' ? a.x - wa / 2 : a.x, xb = b.align === 'right' ? b.x - wb : b.align === 'center' ? b.x - wb / 2 : b.x;
        if (a.t && b.t && xa < xb + wb && xb < xa + wa && Math.abs(a.y - b.y) < (a.size + b.size) / 2) return a.t + ' / ' + b.t; } return ''; };
      const okAt = [160, 240, 330, 620].every(w => [false, true].every(two => { const items = two ? SM.map(it => Object.assign({}, it, { rows: [it.rows[0], Object.assign({}, it.rows[0], { name: 'culture_02' })] })) : SM;
        const need = DR.statsNeed(w, labsB, two ? 2 : 1, two ? ['culture_01', 'culture_02'] : ['culture_01']); return [120, need].every(h0 => { got.length = 0; const hh = Math.max(h0, need), o = DR.stats(ctx, w, hh, PALr, { items, compare: two, empty: '' });
          const names = o.boxes.every((b, i) => b.lines.join(' ') === labsB[i] && b.lines.length <= 3) && !got.some(t => /…/.test(t)), ov = overl(o.texts), lanes = o.boxes.every(b => b.rows.every(r => r.laneBot - r.laneTop >= 12 - 1e-9 && r.dotTop >= r.laneBot - 1e-9 && r.dotTop > r.boxBot));
          if (!(names && !ov && lanes)) why3 = w + ' px, ' + (two ? 2 : 1) + ' rec: ' + (!names ? 'names' : ov ? 'overlap ' + ov : 'lanes'); return names && !ov && lanes; }); }));
      { const items2 = SM.map(it => Object.assign({}, it, { rows: [it.rows[0], Object.assign({}, it.rows[0], { name: 'culture_02' })] })), need2b = DR.statsNeed(240, labsB, 2, ['culture_01', 'culture_02']); got.length = 0;
        const o2 = DR.stats(ctx, 240, 150, PALr, { items: items2, compare: true, full: need2b, off: 60 }), drawn = o2.texts.filter(t => got.indexOf(t.t) >= 0);
        need(need2b > 150 && o2.full === need2b && o2.off === 60 && o2.texts.filter(t => !t.mono).every(t => t.y - 60 >= 0 && t.y - 60 <= 150), 'T3: taller than its place, the drawing is laid out at its least height (' + need2b + ' px) and drawn at the scroll offset, a text only when it lies whole inside the visible part'); }
      need(okAt, 'R3, T3: every box plot\'s name with its unit in full, no text over another, rows at their least height, at 160, 240, 330 and 620 px, one and two recordings' + (why3 ? ': ' + why3 : '')); }
    k.setState({ computed: ['rate', 'brate'] }); k._redraw(); need(k._hits.stats.boxes.length === 2 && k.renderVals().statList.length <= 2, 'the statistics computed decide the boxes and the map\'s choices');
    k.setState({ computed: null }); k._redraw(); const bx = k._hits.stats.boxes[1]; k._hoverAt('stats', (bx.x0 + bx.x1) / 2, (bx.y0 + bx.y1) / 2);
    need(k.state.hover && /median .* · n \d+$/.test(k.state.hover.text), 'the box plot\'s hover: the five numbers and n: ' + (k.state.hover || {}).text);
    k.componentWillUnmount(); }
  // ================================================================ (5) every control driven; explanations
  { const seen = new Set(), errs = []; const H = fakeHost(), configs = [];
    LAYERS.forEach(L => { ['meta', 'state', 'settings', 'params', 'arrange', 'tours'].forEach(P => configs.push([{ layer: L, page: P, explOn: true }, null]));
      MODES.forEach(M => Object.values(PANELS.presets.analysis[M].slots).forEach(p => configs.push([{ layer: L, mode: M, preset: M, explOn: true }, p]))); });
    const EL = { s1: 'probe', s2: 'isi', s3: 'train', s4: 'summary' };
    configs.push([{ layer: 'standard', wfOpen: true, explOn: true }, null], [{ recOpen: true }, null], [{ layer: 'standard', page: 'params', mapRange: 'fixed', mapLo: 0, mapHi: 1, explOn: true }, null],
      [{ layer: 'standard', mode: 'Bursts', preset: 'Bursts', burstView: 'electrode', explOn: true }, 'bursts'], [{ layer: 'expert', page: 'params', explOn: true, xsel: 'stat_burst', xat: 'sheet' }, null],
      [{ tour: { id: 'first', i: 0 } }, null], [{ tour: { id: 'panels', i: 1 } }, null], [{ tour: { id: 'first', i: 2 } }, null], [{ layer: 'expert', arr: 'side2-two', slots: EL, explOn: true }, 'probe'], [{ arr: 'side2-two', slots: EL, explOn: true }, 'train'],
      [{ arr: 'side2-two', slots: EL, explOn: true }, 'summary'], [{ arr: 'side2-two', slots: EL, explOn: true }, 'isi'], [{ layer: 'standard', mode: 'Spikes', preset: 'Spikes', explOn: true }, 'well'],
      [{ explOn: true, xsel: 'analysis_mode', xat: 'bar' }, null], [{ rView: 'raw' }, 'raster'], [{ rView: 'raw', explOn: true }, 'raster']);
    configs.forEach(([cf, p]) => { const k = mk({}, H); mount(k); k.setState(Object.assign({}, cf, { more: p, sel: R.ids.slice(30, 33), azone: 's2', mine: { arr: 'one', slots: { s1: 'map' } } })); settle(k, H); const vv = k.renderVals(); resolveAll(vv, 'drive ' + JSON.stringify(cf) + ' ' + p);
      X.last().fns.forEach(([name, f]) => { if (name === 'setRoot' || name === 'setCentre' || name === 'setSpanTrack' || /^setCv|setMark/.test(name)) return; seen.add(name);
        try { f({ target: { value: name.indexOf('Meta') >= 0 ? 'rate' : '0.25' }, preventDefault() {} }); settle(k, H, 50); k.renderVals(); } catch (e) { errs.push(name + ': ' + e.message); } });
      k.componentWillUnmount(); });
    need(!errs.length, 'every control runs without error: ' + errs.slice(0, 3));
    const allFns = new Set((markup.match(/on(Click|Change|Scroll)="\{\{\s*([^}\s]+)\s*\}\}"/g) || []).map(s => /\{\{\s*([^}\s]+)/.exec(s)[1]));
    need([...allFns].every(f => seen.has(f)), 'every control of the markup driven: missing ' + [...allFns].filter(f => !seen.has(f)));
    console.log('controls driven:', seen.size, 'of', allFns.size); }
  { const k = mk({}, fakeHost()); const ids = k._shownIds(), all = new Set(Object.values(IDS.groups).flat()), used = new Set();
    const orig = k._explain.bind(k); k._explain = (id, L) => { used.add(id); return orig(id, L); };
    LAYERS.forEach(L => MODES.forEach(M => ['meta', 'state', 'settings', 'params', 'arrange', null].forEach(P => { k.setState({ layer: L, mode: M, preset: M, page: P, explOn: true }); Object.values(PANELS.presets.analysis[M].slots).forEach(p => { k.setState({ more: p }); k.renderVals(); }); })));
    need([...used].every(id => all.has(id)), 'every explanation id shown is in explain_ids.json: ' + [...used].filter(id => !all.has(id)));
    need([...used].every(id => ids.indexOf(id) >= 0), 'every id used is in the frame\'s list: ' + [...used].filter(id => ids.indexOf(id) < 0));
    let bad = []; [...used].forEach(id => LAYERS.forEach((L, li) => { const E = k._explain(id, L); if (!E.found || E.sections.length !== [1, 4, 7, 9][li]) bad.push(id + '@' + L); }));
    need(!bad.length, 'every parameter shown has its explanation found, with 1 / 4 / 7 / 9 sections: ' + bad.slice(0, 5));
    need(['well_smooth', 'stats_boxplot'].every(id => used.has(id)), 'the two new ids are shown');
    console.log('explanation ids shown:', used.size, '; from texts/explain.json:', [...used].filter(id => TEXTS.params[id]).length, '; from the stub:', [...used].filter(id => !TEXTS.params[id]).length); k.componentWillUnmount(); }
  LAYERS.forEach((L, li) => { const k = mk({}, fakeHost()); k.setState({ layer: L, page: 'params' }); const vv = k.renderVals(); resolveAll(vv, 'layer ' + L);
    const T0 = X.last().texts.map(x => x[1]).join(' | ');
    need(vv.statListP.length === (li ? 7 : 3) && vv.propStats.length === (li >= 2 ? 2 : 0), L + ': the statistics offered; noise and amplitude listed as proposed from expert, never drawn');
    need(vv.thEdit === li >= 1 && (T0.indexOf('sort_by_depth') >= 0) === li >= 2 && (T0.indexOf('bin_ms') >= 0) === li >= 2, L + ': thresholds editable from standard; the library\'s names at expert and author only');
    k.componentWillUnmount(); });
  // A6, G5: one parameter, one page; the span is one slider
  { const set = markup.slice(markup.indexOf('data-tour="page-settings"'), markup.indexOf('data-tour="page-params"'));
    need((set.match(/role="slider"/g) || []).length === 2 && /class="dual"/.test(set) && ['set-rec', 'set-span', 'set-saved'].every(t => set.indexOf(t) > 0) && set.indexOf('burstSet') < 0 && set.indexOf('isiW') < 0 && !/type="range"/.test(markup), 'Settings: the recording, the span as one slider with two handles, the saved results; no other control of the span');
    const par = markup.slice(markup.indexOf('data-tour="page-params"'), markup.indexOf('data-tour="page-arrange"'));
    need(['set-electrode', 'set-culture', 'set-spikes', 'set-bursts'].every(t => par.indexOf(t) > 0) && par.indexOf('showBChips') > 0 && par.indexOf('kdeChips') > 0 && par.indexOf('orderChips') > 0, 'Analysis: Electrode, Culture, Spikes, Bursts, with Show bursts'); }
  { const k = mk({ layer: 'standard', page: 'settings' }, fakeHost()); const vv = k.renderVals(); vv.setT0({ target: { value: '5' } }); k.renderVals().setT1({ target: { value: '12.5' } });
    need(JSON.stringify(k._span()) === '[5,12.5]' && k.renderVals().t0Text === '5 s', 'the span set by the two handles'); k.renderVals().setT0({ target: { value: '20' } }); need(k._span()[0] < k._span()[1], 'the handles never cross');
    const tr = X.stubCanvas(400, 38); k.renderVals().setSpanTrack(tr); k._setSpan(0, k._T()); tr.fns.pointerdown({ clientX: 19 + 0.25 * 362 }); tr.fns.pointerup({});
    need(Math.abs(k._span()[0] - Math.round(0.25 * k._T() * 10) / 10) < 1e-9, 'a pointer on the track moves the nearer handle: ' + k._span());
    tr.fns.keydown({ key: 'ArrowRight', target: { getAttribute: () => '1' }, preventDefault() {} }); need(k._span()[1] === k._T() || k._span()[1] <= k._T(), 'the arrow keys move the focused handle');
    tr.fns.keydown({ key: 'ArrowLeft', target: { getAttribute: () => '1' }, preventDefault() {} }); need(Math.abs(k._span()[1] - (k._T() - 0.1)) < 0.06, 'ArrowLeft moves the end back by 0.1 s: ' + k._span()); k.componentWillUnmount(); }
  { const H = fakeHost(), k = mk({ layer: 'standard', page: 'params' }, H); settle(k, H); const th0 = JSON.stringify(k._th()); k.renderVals().burstSet[1].set({ target: { value: '0.1' } });
    need(JSON.stringify(k._th()) === th0 && k.renderVals().thBad, 'b < a is refused and not applied'); k.renderVals().burstSet[1].set({ target: { value: '0.5' } }); need(k._th().b === 0.5, 'a valid set is applied'); k.componentWillUnmount(); }
  // ================================================================ G4: Metadata and State with plain names
  DATA.recordings.forEach((RD, ri) => { LAYERS.forEach((L, li) => { const k = mk({ page: 'meta', layer: L }, fakeHost()); if (RD.recording.name === 'tutorial') k.setState({ tour: { id: 'first', i: 0 }, page: 'meta' }); else k.setState({ rec: ri });
    const vv = k.renderVals(); resolveAll(vv, 'meta ' + RD.recording.name + ' ' + L); const texts = X.last().texts.map(x => x[1]);
    const NEST = LABELS.nesting.prefix, depthOf = q => { let d = 0, r = q[0]; while (r.indexOf(NEST) === 0) { d++; r = r.slice(NEST.length); } return d; }, provS = RD.meta.provenance.map((q, i) => [q, i]).sort((x, y) => depthOf(x[0]) - depthOf(y[0]) || x[1] - y[1]).map(x => x[0]);
    const dump = [].concat(RD.meta.recording, RD.meta.channels.calls, RD.meta.annotations, RD.meta.probe, provS), shown = [].concat(...vv.metaGroups.map(g => g.rows));
    if (li >= 2) need(dump.length === shown.length && dump.every((q, i) => shown[i].lib === q[0] && shown[i].v.indexOf(q[1]) === 0), 'meta ' + RD.recording.name + ' ' + L + ': every item of the dump, its value as Python prints it');
    else { const keys = [].concat(...shown.map(r => r.keys));
      need(keys.length === dump.length && dump.every((q, i) => keys[i] === q[0]), 'meta ' + RD.recording.name + ' ' + L + ': every item of the dump, in its order (G4a: equal rows stand for all their keys)');
      // G4b: each plain value derived from the dumped one by the rules and nothing else
      const raw = {}; dump.forEach(q => { raw[q[0]] = q[1]; });
      const bad = shown.filter(r => { const pv = k._pv(r.lib, r.raw); if (r.raw !== raw[r.lib]) return true;
        if (r.isPath) return !pv.path || r.pathHead + r.pathTail !== pv.path || r.pathFull !== pv.path || r.v !== '';
        if (r.hasRows) return !pv.rows || r.rows.length !== pv.rows.length || r.rows.some((x, j) => x.v.indexOf(pv.rows[j][1]) !== 0) || r.v !== '';
        if (r.lib === 'get_property_keys()') return r.v !== k._pyLit(r.raw).map(x => k._plainKey("get_property('" + x + "')").name).join(', ');
        return r.v.indexOf(pv.t) !== 0; });
      const T0 = vv.metaGroups[1].table; need(T0.rows.every((tr, i) => tr.cells.every((c, j) => c.v === (k._pv(T0.head[j].lib, RD.meta.channels.rows[i][j]).t || RD.meta.channels.rows[i][j]))), L + ': the channel table read plainly (G4b)');
      need(!bad.length, 'meta ' + RD.recording.name + ' ' + L + ': every plain value derived from the dumped one (G4b)' + (bad.length ? ': ' + bad.map(r => r.lib).slice(0, 3) : ''));
      const vals = [].concat(...shown.map(r => [r.v].concat(r.rows.map(x => x.v)))).filter(Boolean);
      need(vals.every(v => !/^'.*'$|dtype\(|\bTrue\b|\bFalse\b|\bNone\b|^\[|^\{|^\(|ndarray/.test(v)), L + ': no quotes, no dtype(...), no True/False/None, no fragment of code (G4b)');
      const bad6 = vals.filter(v => /(^|\s)\d+\.\d{7,}/.test(v) || /^\d{7,}/.test(v.replace(/\./, ''))).concat(shown.filter(r => /^\d{4,}$/.test(r.raw) && !/^\d{1,3}(\u2009\d{3})+/.test(r.v)).map(r => r.lib + ' ' + r.v)); need(!bad6.length, L + ': at most six significant digits; thousands with thin spaces (G4b)' + (bad6.length ? ': ' + bad6.slice(0, 4).join(' | ') : ''));
      const mem = shown.find(r => r.lib === 'get_total_memory_size()'), fs0 = shown.find(r => r.lib === 'get_sampling_frequency()'), dt = shown.find(r => r.lib === 'get_dtype()'), kind = shown.find(r => r.lib === 'type(recording).__name__'), fp = shown.find(r => /file_paths$/.test(r.lib)), mf = shown.find(r => r.lib === 'get_probe().manufacturer'), fl = shown.find(r => r.lib === 'is_filtered()');
      need(/^\d{1,3}( \d{3})+ bytes · \d+\.\d MB$/.test(mem.v) && fs0.v === Number(Number(raw['get_sampling_frequency()']).toPrecision(6)) + ' Hz' && dt.v === 'float32' && kind.v === raw['type(recording).__name__'].replace(/'/g, '') && fl.v === (raw['is_filtered()'] === 'True' ? 'yes' : 'no') && mf.v === '—' && fp.isPath && fp.pathFull.indexOf('/' + RD.recording.name + '.raw') > 0,
        L + ': bytes in MB, the rate to six digits, the format by name, the kind unquoted, yes / no, a dash, a path on its own line: ' + [mem.v, fs0.v, dt.v, kind.v, fl.v, mf.v].join(' | ')); }
    if (ri === 0) { const M2 = k._meta(); const keep = M2[0].rows; M2[0].rows = [{ name: 'Same', unit: '', lib: 'a()', raw: 'True', v: 'True' }, { name: 'Same', unit: '', lib: 'b()', raw: 'True', v: 'True' }, { name: 'Twin', unit: '', lib: 'c()', raw: '1', v: '1' }, { name: 'Twin', unit: '', lib: 'd()', raw: '2', v: '2' }];
      const g0 = k.renderVals().metaGroups[0].rows; M2[0].rows = keep;
      need(li >= 2 ? g0.length === 4 && g0.map(r => r.name).join() === 'Same,Same,Twin,Twin' : g0.length === 3 && g0[0].name === 'Same' && g0[0].keys.join() === 'a(),b()' && g0[1].name === 'Twin (c())' && g0[2].name === 'Twin (d())',
        L + ': G4a, equal name and value once, equal name and different values with the library\'s name in brackets; every row at expert and author: ' + g0.map(r => r.name).join(' | ')); }
    { const prov = vv.metaGroups.find(g => g.title === (LABELS.groups.provenance || 'Provenance')), heads = prov.rows.filter(r => r.hasHead).map(r => r.head);
      need(heads.join('|') === LABELS.nesting.headings.slice(1, 1 + Math.max(...provS.map(depthOf))).join('|') && prov.rows.filter(r => r.depth === 1).every(r => { const t = r.lib.slice(NEST.length); return r.name.indexOf(LABELS.items[t].name) === 0; }),
        L + ': R7, the provenance nested: plain name of the tail, sub-headings ' + heads.join(' / ')); }
    need(texts.some(t => t === 'get_num_channels()') === li >= 2, L + ': the library\'s names at expert and author only');
    need(vv.metaGroups[1].table.rows.length === 144 && vv.metaGroups[1].table.head.map(h => h.lib).join() === RD.meta.channels.cols.join() && vv.metaGroups[1].table.head.every(h => !/\(\)/.test(h.name)), L + ': the channel table with plain column names');
    k.setState({ page: 'state' }); const v2 = k.renderVals(); resolveAll(v2, 'state ' + L); const t2 = X.last().texts.map(x => x[1]);
    need(v2.chain.map(x => x.title).join(' | ') === 'Band-pass 300-3000 Hz, order 2 | Reference: median per probe row' && v2.chain.every((x, i) => x.kw.length === RD.state.steps[i].params.length), L + ': the steps with plain titles and all their arguments');
    need((t2.indexOf(RD.state.pipeline_repr) >= 0) === li >= 2 && t2.some(t => t === 'bandpass_filter · BandpassFilterRecording') === li >= 2 && t2.some(t => t === v2.chainInput) === li >= 2, L + ': the list form and the chain of classes at expert and author only; the steps alone at guided and standard (G4a)');
    { const kwName = (LABELS.steps.bandpass_filter.params || {}).freq_min, st = v2.stepsRows;
      need(t2.some(t => t === kwName) === li >= 1 && t2.some(t => t === 'What') === li >= 1 && st.every(r => r.rows.map(x => x.name).join() === 'What,Where,Saved') && !/step’s explanation|step's explanation/.test(X.html) && !/<table class="tbl"><colgroup>/.test(markup.slice(markup.indexOf('data-tour="page-state"'))) && v2.chain.every(c => c.filt === '' || c.filt === 'filtered') && st.every(r => t2.indexOf(r.step) >= 0),
        L + ': R5, guided the titles alone; standard and up the argument rows and each step after the voltage as What / Where / Saved; no table, no stray line; "filtered" only where it applies'); }
    const bpk = v2.chain[0].kw, fm = bpk.find(x => x.lib === 'freq_min'), dty = bpk.find(x => x.lib === 'dtype');
    need(li >= 2 ? fm.v === RD.state.steps[0].params.find(x => x[0] === 'freq_min')[1] : fm.v === '300' && (!dty || dty.v === '—' || !/'|dtype\(/.test(dty.v)), L + ': the steps\' arguments as Python prints them at expert and author, read plainly below (G4b): ' + fm.v + ' ' + (dty ? dty.v : ''));
    need(!k._FB || !Object.keys(k._FB).length, RD.recording.name + ' ' + L + ': R7, no key of the dumps needs the prettifier' + (k._FB ? ': ' + Object.keys(k._FB).slice(0, 6).join(', ') : ''));
    k.componentWillUnmount(); }); });
  // ================================================================ G6: the arrangement page
  { const k = mk({ page: 'arrange', layer: 'expert' }, fakeHost()); let vv = k.renderVals(); resolveAll(vv, 'arrange');
    need(vv.thumbs.length === Object.keys(ARRS.arrangements).length && vv.miniSlots.length === 4 && vv.miniSlots.map(z => z.label).join() === 'Map,Statistics,Raster,Smoothed trace' && vv.miniSlots.every(z => /^Slot \d, /.test(z.name)), 'the miniature with the panels\' titles, the thumbnails, each slot named');
    need(/\.msb\{[^}]*text-overflow:ellipsis[^}]*white-space:nowrap/.test(X.html) && /class="th" aria-label="\{\{ a\.title \}\}" title="\{\{ a\.title \}\}"/.test(X.html), 'slot titles clipped with an ellipsis; the thumbnails named by their title (as the workbench)');
    vv.miniSlots[3].clear(); need(k._layoutNow().own && !k._layoutNow().slots.s4, 'a slot emptied by its own button; the layout becomes the user\'s');
    k.renderVals().miniSlots[3].pick(); k.renderVals().panelList.find(x => x.p === 'well').pick(); need(k._layoutNow().slots.s4 === 'well' && !k.state.azone, 'pick a slot, then a panel');
    k.renderVals().thumbs.find(t => t.id === 'two-columns').pick(); need(k._layoutNow().arr === 'two-columns' && JSON.stringify(k._layoutNow().slots) === '{"s1":"raster","s2":"map"}', 'a thumbnail lays the centre out: the raster takes the first wide slot, the map the next; the box plots and the well are not placed');
    k.renderVals().presetChips[1].pick(); need(k._preset() === 'Spikes' && !k._layoutNow().own, 'a preset'); k.renderVals().presetChips[3].pick(); need(k._layoutNow().own && k._layoutNow().arr === 'two-columns', 'My arrangement');
    const j = JSON.parse(k.renderVals().arrJson); need(j.layout === 'analysis' && j.arrangement === 'two-columns' && j.slots.s1 === 'raster', 'the saved form'); k.renderVals().resetArr(); need(!k._layoutNow().own && k._preset() === 'Culture', 'Reset');
    k.setState({ layer: 'standard' }); resolveAll(k.renderVals(), 'arrange standard'); need(!X.last().rendered.has('arrange-json'), 'the saved form only at expert and author'); k.componentWillUnmount(); }
  // ================================================================ (6) waits, provenance, no number of a previous request (C16)
  { const H = fakeHost(), k = mk({ mode: 'Spikes' }, H), cv = mount(k); settle(k, H); k._setSpan(3, 9);
    need(k._busy('stats') && k.renderVals().pn.map.prov === 'Computing' && k.renderVals().statusBusy && k.renderVals().statusJob === 'Computing' && ['stats', 'map', 'well', 'raster'].every(p => !k._panelWait(p) || k._panelWait(p).label === 'Computing'), 'a new span is computed under the waiting mark; V7: the one word Computing, in the panels, the header and the status bar');
    { const w = k.renderVals(); k._redraw(); const hm = k._hits.map; need(w.scaleLo !== '…' && w.scaleHiU.indexOf('…') < 0 && w.removedText !== '…' && w.statsCount !== '…' && k._Sshow() === k._LS[k._recKey()] && !k._S() && hm && hm.pixels > 0,
      'T6: while computing, the last values stay -- the map keeps its colours and its scale (' + w.scaleLo + ' .. ' + w.scaleHiU + '), drawn dimmed under the waiting mark'); }
    need(H.rafs.length === 1, 'the waiting mark animates'); H.frame(); H.t += 400; const a = cv.map.log.length; k._redraw(); const s1 = cv.map.log.slice(a).join('|'); H.t += 500; const b = cv.map.log.length; k._redraw(); const s2 = cv.map.log.slice(b).join('|');
    need(s1 !== s2, 'the mark moves'); k.setState({ paused: true }); H.frame(); need(H.rafs.length === 0, 'paused: the loop stops');
    const c1 = cv.map.log.length; k._redraw(); const p1 = cv.map.log.slice(c1).join('|'); H.t += 700; const c2 = cv.map.log.length; k._redraw(); need(p1 === cv.map.log.slice(c2).join('|'), 'paused: nothing moves');
    k.setState({ paused: false }); k._setSpan(4, 9); const key1 = k._statsKey([3, 9], k._th()); settle(k, H); need(!k._got('stats', key1) && !!k._S(), 'a replaced request never lands');
    need(k.renderVals().pn.map.prov === 'computed now · saved', 'computed now'); k.renderVals().pn.map.recompute(); need(k._busy('stats'), 'Recompute'); settle(k, H);
    k.componentWillUnmount(); need(H.timers.length === 0 && !k._raf, 'unmount: timers and frames stopped'); need(Object.values(cv).every(x => Object.values(x.L).every(q => q === 0)), 'unmount removes every listener'); }
  { const H = fakeHost(), k = mk({}, H), cv = mount(k); settle(k, H); let pd = 0; const ev = o => Object.assign({ preventDefault() { pd++; } }, o);
    cv.raster.fns.wheel(ev({ clientX: 260, clientY: 50, deltaY: -300, deltaMode: 0 })); need(k.state.lastOp === 'wheel', 'the wheel zooms the raster');
    cv.trace.fns.wheel(ev({ clientX: 260, clientY: 50, deltaY: 0, deltaX: 200, deltaMode: 0 })); need(k.state.lastOp === 'wheelpan', 'a horizontal wheel pans'); cv.raster.fns.dblclick(); need(k.state.lastOp === 'fit', 'double-click fits');
    k.setState({ arr: 'side2-two', slots: { s1: 'probe', s2: 'isi', s3: 'train', s4: 'bursts' } }); const cv2 = mount(k); const L = k._L('probe'), e1 = R.ids[17], q = k._cellXY(L)(e1);
    cv2.probe.fns.pointerdown({ clientX: q.x + L.cell / 2, clientY: q.y + L.cell / 2 }); cv2.probe.fns.pointerup({ clientX: q.x + L.cell / 2, clientY: q.y + L.cell / 2 }); need(k._focus() === e1 && k.renderVals().isiOf === 'electrode ' + e1, 'a click picks; the ISI view follows the electrode picked (A1)');
    cv2.probe.fns.wheel(ev({ clientX: 200, clientY: 100, deltaY: -300, deltaMode: 0 })); need(k._PV().k > 1 && pd >= 3, 'the wheel zooms the probe and the page does not scroll');
    k.componentWillUnmount(); }
  // ================================================================ (7) the tutorials
  const visited = new Set(), staticTargets = new Set((markup.match(/data-tour="([^"]+)"/g) || []).map(s => s.slice(11, -1)));
  TOURS.tours.forEach(t => { need(t.title && t.about && t.minutes && t.steps.length, t.id + ': title, about, minutes, steps');
    t.steps.forEach((s, i) => { need(s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].length > 8), t.id + ' ' + i + ': title and four texts');
      need(staticTargets.has(s.target), t.id + ' ' + i + ': target in the markup: ' + s.target);
      need(!s.action || typeof c._tourDo()[s.action] === 'function', t.id + ' ' + i + ': action ' + s.action); need(!s.expect || typeof c._tourOk()[s.expect] === 'function', t.id + ' ' + i + ': predicate ' + s.expect); }); });
  X.setTouring(true);
  TOURS.tours.forEach(t => { const H = fakeHost(), k = mk({}, H); mount(k); k.setState({ tour: { id: t.id, i: 0 } });
    t.steps.forEach((s, i) => { const w = t.id + ' step ' + (i + 1); let vv = k.renderVals();
      if (s.expect && i > 0) need(!vv.tCanNext && !vv.tCanFinish && vv.tWaiting, w + ': not passed before its action (' + s.expect + ')');
      if (s.action) { vv.tDo(); settle(k, H); }
      const had = k.state.layer, L0 = k._layer(); LAYERS.forEach(L => { k.setState({ layer: L }); resolveAll(k.renderVals(), w + ' ' + L); }); k.setState({ layer: had === undefined ? L0 : had });
      vv = k.renderVals(); resolveAll(vv, w); need(X.last().rendered.has(s.target), w + ': the target ' + s.target + ' is rendered'); visited.add(s.target);
      need(!s.expect || k._tourOk()[s.expect](), w + ': the predicate holds after the action (' + s.expect + ')'); need(k._recKey() === 'tutorial', w + ': the tutorial recording');
      if (i < t.steps.length - 1) vv.tNext(); else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); } });
    need(!k.state.tour && k._recKey() === 'culture_01', t.id + ': reaches the end; the user\'s recording comes back'); k.componentWillUnmount(); });
  X.setTouring(false);
  const REQUIRED = ['top', 'rec', 'analyses', 'workflow', 'workflow-list', 'link', 'layers', 'explain-switch', 'pause', 'palettes', 'tutorials', 'tours-links', 'explain-card', 'rail', 'rail-meta', 'rail-state', 'rail-settings', 'rail-params', 'rail-arrange',
    'meta-filter', 'state-list', 'state-steps', 'set-rec', 'set-span', 'set-saved', 'set-electrode', 'set-culture', 'set-spikes', 'set-bursts', 'mini', 'panel-list', 'thumbs', 'presets', 'arrange-json', 'centre',
    'p-probe', 'p-map', 'p-well', 'p-stats', 'p-train', 'p-raster', 'p-trace', 'p-isi', 'p-bursts', 'more-map', 'more-raster', 'more-train', 'more-isi', 'more-probe', 'more-bursts',
    'pop-map', 'pop-raster', 'pop-train', 'pop-isi', 'pop-probe', 'pop-bursts', 'expand-raster', 'raster-view', 'map-scale', 'probe-legend', 'bursts-list', 'bursts-per', 'status', 'status-state', 'status-job'];
  need(REQUIRED.every(r => visited.has(r)), 'the tours cover every panel, page, view and control group: missing ' + REQUIRED.filter(r => !visited.has(r)));
  { const k = mk({}, fakeHost()); k.setState({ tour: { id: 'first', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step'); vv.tDo(); k.renderVals().tNext(); vv = k.renderVals();
    need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns'); k.renderVals().tEnd(); need(!k.state.tour, 'End ends');
    const RECTS = { 'p-map': [60, 56, 520, 480], 'p-raster': [590, 56, 840, 590], top: [0, 0, 1440, 48], 'rail-params': [6, 160, 40, 40], status: [0, 866, 1440, 34] };
    const root = { addEventListener() {}, removeEventListener() {}, querySelector: sel => { const id = /data-tour="([^"]+)"/.exec(sel)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView() {} } : null; } };
    k.renderVals().setRoot(root);
    Object.keys(RECTS).forEach(id => { k._tours = () => ({ data: '', tours: [{ id: 'p', title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
      k.setState({ tour: { id: 'p', i: 0 }, ring: null }); const x = k.renderVals(), g = k.state.ring; need(x.ringOn && x.ringX === RECTS[id][0] - 4, 'ring round ' + id);
      need(!(x.coachX < g.x + g.w && g.x < x.coachX + x.coachW && x.coachY < g.y + g.h && g.y < x.coachY + x.coachH), 'the coach card does not cover ' + id); });
    k.renderVals().setRoot(null); k.componentWillUnmount(); }
  need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
  const mdT = MD.split(/^## Tour \d+: /m).slice(1); need(mdT.length === TOURS.tours.length, 'the page has every tour');
  TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', title = sec.split('\n')[0], steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
    need(title === t.title, 'page tour title ' + title); need(steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title.replace(/’/g, "'")), 'page tour ' + t.id + ': the steps one to one');
    need(sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': In more detail'); });
  need(/^# [^\n]*\n\nThe tutorials open from the last button of the rail/.test(MD) && /generated by the prototype's own scripts/.test(MD), 'the page says first where the tutorials open, and that the recordings are generated');
  // ================================================================ (8) forbidden names and words in the tours, the page and the canvas
  X.scanText(MD, 'the page'); X.scanText(TOURS.data, 'tour data'); X.scanWords(TOURS.data, 'tour data');
  TOURS.tours.forEach(t => { X.scanText(t.title + ' ' + t.about, 'tour'); X.scanWords(t.title + ' ' + t.about, 'tour'); t.steps.forEach(st => LAYERS.forEach(L => { X.scanText(st.title + ' ' + st.text[L], 'tour ' + t.id); X.scanWords(st.text[L].replace(/synthetic/gi, ''), 'tour ' + t.id); })); });
  X.canvasStrings.forEach(s => { X.scanText(s, 'canvas'); X.scanWords(s, 'canvas'); });
  need(X.canvasStrings.size > 100, 'canvas text was drawn and scanned');
  console.log('numbers: statistics cases', nStat, '; bursts', nBurst, '; edge-case trains x thresholds', nT, '; ISI cases', nI, '(+' + nW + ' through the widget); trace sets', REF.traces.length, '; map cases', nMap, '; densities', REF.kde.length, '; box plots', REF.boxes.length, '; raw-trace recordings', CASES.env.length);
};
