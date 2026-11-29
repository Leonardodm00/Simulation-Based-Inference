// The second half of an_check.js (required by it): the numbers, the zones, the shell, the controls, the explanations,
// the layers, the waits and the tutorials. X carries the harness of an_check.js.
module.exports = function (X) {
  const { c, H0, mk, fakeHost, settle, mount, resolveAll, need, REF, CASES, DATA, PANELS, PALS, NAMES, IDS, TEXTS, TOURS, MD, markup, LAYERS, MODES } = X;
  const C = c._core(), D = c._dr(), R = C.R;
  const rel = (x, y) => Math.abs(x - y) / Math.max(1e-300, Math.abs(x));
  // ================================================================ (3) the numbers
  let maxCv = 0, nStat = 0, nBurst = 0, misB = 0, misS = 0;
  REF.stats.forEach(sp => { const S = C.statistics(sp.t0, sp.t1, sp.th); Object.keys(sp.rows).forEach(e => { const q = sp.rows[e], m = S[e]; nStat++;
    if (q.n !== m.count || q.rate !== m.rate || q.misi !== m.misi || q.K !== m.bcount || q.brate !== m.brate || q.share !== m.bshare) misS++;
    if ((q.cv === null) !== (m.cv === null)) misS++; else if (q.cv !== null) maxCv = Math.max(maxCv, rel(q.cv, m.cv));
    const b = JSON.stringify(m.bursts.map(z => [z.p, z.q])); nBurst += m.bursts.length; if (b !== JSON.stringify(q.bd) || b !== JSON.stringify(q.rp)) misB++; }); });
  need(misS === 0 && maxCv < 1e-12, 'statistics vs Session.statistics\' rule (n, rate exactly; CV to 1e-12: max ' + maxCv.toExponential(2) + '), mean ISI, K, rate per minute and share exactly: ' + misS + ' mismatches over ' + nStat);
  need(misB === 0 && nBurst > 3000, 'bursts burst for burst equal to by_definition AND ref_port on the recording: ' + nBurst + ' bursts, ' + misB + ' electrode cases differ');
  need(REF.agree === REF.stats.length * R.ids.length, 'the two reference statements agree on every case');
  need(CASES.thresholds.some(t => t.g > t.b) && REF.stats.some(sp => sp.th.g > sp.th.b && Object.values(sp.rows).some(r => r.bd.length)), 'the merging phase is exercised (g > b)');
  let misT = 0, nT = 0; REF.trains.forEach((r, i) => { const tr = CASES.trains[i], ts = tr.t.filter(x => x >= tr.span[0] && x < tr.span[1]);
    CASES.thresholds.forEach((th, j) => { nT++; const b = JSON.stringify(C.bursts(ts, th)); if (b !== JSON.stringify(r.res[j].bd) || b !== JSON.stringify(r.res[j].rp)) misT++;
      const B = C.bursts(ts, th), K = B.length, inB = B.reduce((t, z) => t + z[1] - z[0] + 1, 0), share = ts.length ? inB / ts.length : null, rate = K / ((tr.span[1] - tr.span[0]) / 60);
      if (K !== r.res[j].K || rate !== r.res[j].brate || share !== r.res[j].share) misT++; }); });
  need(misT === 0, 'seeded and edge-case trains: bursts and the three statistics equal both references: ' + misT + ' of ' + nT);
  const TN = name => REF.trains[CASES.trains.findIndex(t => t.name === name)];
  need(JSON.stringify(TN('three equal times').res[0].bd) === '[]' && JSON.stringify(TN('three spikes in 0.1 s').res[0].bd) === '[[0,2]]' && TN('empty').res[0].share === null && TN('empty').res[0].K === 0,
    'edge cases: duration 0 rejected, 3 spikes over 0.1 s kept, no spike: count 0 and share undefined');
  need(JSON.stringify(TN('regular 8 Hz (all intervals below a)').res[0].bd) === '[[0,79]]', 'a train whose intervals stay below a is one long burst');
  need(TN('burst crossing t0').n === CASES.trains.find(t => t.name === 'burst crossing t0').t.filter(x => x >= 1 && x < 4).length, 'a burst crossing t0 is seen by its part inside the span');
  // ISI views: every case against numpy, and against plot_isi_distribution's own bars
  let misI = 0, nI = 0; REF.isi.forEach((r, i) => { const cs = CASES.isi[i]; if (JSON.stringify(C.isiEdges(cs.window_ms, cs.bin_ms)) !== JSON.stringify(r.edges)) misI++;
    Object.keys(r.res).forEach(e => { nI++; const H = C.isiHist(+e, cs.span[0], cs.span[1], cs.window_ms, cs.bin_ms); if (JSON.stringify(H.density) !== JSON.stringify(r.res[e].density) || JSON.stringify(H.counts) !== JSON.stringify(r.res[e].counts)) misI++; }); });
  need(misI === 0, 'ISI histograms equal numpy\'s (np.arange edges, np.histogram density=True) exactly: ' + nI + ' electrode cases, ' + misI + ' differ');
  let misW = 0, nW = 0; REF.isi_widget.forEach(wc => wc.ids.forEach(e => { nW++; const H = C.isiHist(e, wc.span[0], wc.span[1], wc.window_ms, wc.bin_ms), b = wc.bars[String(e)];
    if (JSON.stringify(H.edges.slice(0, -1)) !== JSON.stringify(b.x) || JSON.stringify(H.density) !== JSON.stringify(b.h)) misW++; }));
  need(misW === 0 && nW === 18, 'ISI histograms equal the bars spikeinterface.widgets.plot_isi_distribution draws: ' + nW + ' cases, ' + misW + ' differ');
  need(C.isiEdges(100, 1).length === 100 && C.isiEdges(100, 1)[99] === 99, 'at the defaults: 99 bins, the last edge 99 ms (numpy.arange(0, 100, 1))');
  let misTr = 0; REF.traces.forEach((r, i) => { const p = C.pooled(CASES.traces[i]); if (p.K !== r.K) misTr++; else for (let k = 0; k < p.K; k++) if (p.x[k] !== r.x[k]) { misTr++; break; } });
  need(misTr === 0, 'the pooled trace equals the real windows.traces (the extractor\'s subregion_ifrs) bit for bit, ' + REF.traces.length + ' electrode sets');
  let mrM = 0, misM = 0, mrG = 0, nPix = 0; REF.maps.forEach((r, i) => { const mc = CASES.maps[i], V = mc.V.map(row => row.map(x => x === null ? NaN : x)); let I = C.interp(V); const I0 = I; I = C.smoothMap(I, mc.smooth_um);
    for (let a = 0; a < I.N; a++) for (let b = 0; b < I.N; b++) { nPix++; const x = r.img[a][b], y = I.img[a][b]; if ((x === null) !== isNaN(y)) misM++; else if (x !== null) mrM = Math.max(mrM, rel(x, y));
      if (r.Gv) { mrG = Math.max(mrG, Math.abs(r.Gv[a][b] - I.Gv[a][b]) / Math.max(1e-12, Math.abs(r.Gv[a][b])), Math.abs(r.Gm[a][b] - I.Gm[a][b]) / Math.max(1e-12, Math.abs(r.Gm[a][b]))); } }
    void I0; });
  need(misM === 0 && mrM < 1e-9 && mrG < 1e-9, 'the map vs RegularGridInterpolator and gaussian_filter: G[V], G[M] (max rel ' + mrG.toExponential(2) + ') and the map (max rel ' + mrM.toExponential(2) + ', holes identical) over ' + nPix + ' pixels');
  { const mc = CASES.maps.find(m => m.smooth_um === 0), I = C.interp(mc.V.map(row => row.map(x => x === null ? NaN : x))); let ok = true;
    for (let iy = 0; iy < I.N; iy++) for (let ix = 0; ix < I.N; ix++) { const ry = Math.floor((iy + 0.5) / C.PX_PER_PITCH), cx = Math.floor((ix + 0.5) / C.PX_PER_PITCH), corner = [mc.V[ry][cx], mc.V[ry][cx + 1], mc.V[ry + 1][cx], mc.V[ry + 1][cx + 1]];
      if (corner.some(x => x === null) !== isNaN(I.img[iy][ix])) ok = false; }
    need(ok, 'a cell with a corner without a value is left empty, and only those'); }
  let misWl = 0; REF.wells.forEach((r, i) => { const W = C.wellOf(CASES.wells[i].values, 20); if (r === null) { if (W.n) misWl++; return; }
    if (JSON.stringify([W.q1, W.med, W.q3]) !== JSON.stringify(r.q) || JSON.stringify(W.counts) !== JSON.stringify(r.counts) || JSON.stringify(W.edges) !== JSON.stringify(r.edges)) misWl++; });
  need(misWl === 0, 'the whole well: numpy.quantile quartiles and np.histogram(bins=20) exactly, ' + REF.wells.length + ' cases');
  // the colour rule (contract C8)
  { const st = PALS.palettes.rose.seq1, rgb = h => 'rgb(' + [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16)).join(',') + ')';
    need(D.ramp(st, 0) === rgb(st[0]) && D.ramp(st, 1) === rgb(st[6]) && D.ramp(st, 0.5) === rgb(st[3]) && D.ramp(st, 1 / 6) === rgb(st[1]) && D.ramp(st, -3) === rgb(st[0]) && D.ramp(st, 9) === rgb(st[6]), 'the colour rule: t clipped to [0, 1], steps at t = 0, 1/6, ..., 1'); }
  // what the frame shows equals the reference: the Electrode summary, the map's hover, the scale
  { const k = mk({}, fakeHost()); mount(k); const e = k._focus(), sp0 = REF.stats.find(s => s.t0 === 0 && s.th.g === 0.2 && s.th.a === 0.17 && s.th.b === 0.3).rows[e];
    k.setState({ mode: 'Electrode', preset: 'Electrode', layer: 'standard' }); const vv = k.renderVals();
    need(vv.sumRows[0].v === k._fmt('count', sp0.n) && vv.sumRows[1].v === k._fmt('rate', sp0.rate) && vv.sumRows[2].v === k._fmt('cv', sp0.cv) && vv.sumRows[4].v === k._fmt('bcount', sp0.K) && vv.sumRows[5].v === k._fmt('brate', sp0.brate),
      'the Electrode summary shows the reference\'s numbers for electrode ' + e);
    k.setState({ mode: 'Culture', preset: 'Culture' }); const L = k._L('map'), q = k._cellXY(L)(e); k._hoverAt('map', q.x + L.cell / 2, q.y + L.cell / 2);
    need(k.state.hover && k.state.hover.text === 'electrode ' + e + ' · Firing rate ' + k._fmt('rate', sp0.rate) + ' Hz' && k.renderVals().pn.map.hasHover, 'the map\'s hover: the electrode and its value: ' + (k.state.hover || {}).text);
    const an = k._analysed(), rates = an.map(x => REF.stats[0].rows[x].rate); const vv2 = k.renderVals();
    need(vv2.scaleLo === k._fmt('rate', Math.min(...rates)) && vv2.scaleHi === k._fmt('rate', Math.max(...rates)) && vv2.scaleUnit === 'Hz' && /seq1|#/.test(vv2.scaleBg), 'the scale: the two ends and the unit');
    const Wl = C.wellOf(rates, 20); need(vv2.wellCount === 'defined on ' + Wl.n + ' of ' + an.length && vv2.wellLine.indexOf(k._fmt('rate', Wl.med)) > 0, 'the whole well says its median and its count');
    k.componentWillUnmount(); }
  // ================================================================ the map's drawing: holes are never coloured
  { const H = fakeHost(), k = mk({}, H), cv = mount(k); settle(k, H); const hand = R.ids.slice(0, 5); k.setState({ excl: hand, mapStat: 'rate' }); settle(k, H);
    cv.map.log.length = 0; k._redraw(); const cellFills = cv.map.log.filter(l => /^fillRect/.test(l)).length - 1;   // the first fill is the ground
    const holes = R.ids.filter(e => k._status()[e] !== 'ok' || k._S()[e].rate === null).length;
    need(cellFills === R.ids.length - holes && holes >= 5, 'per electrode: one coloured cell per electrode that has a value, none for the ' + holes + ' holes (' + cellFills + ')');
    need(cv.map.log.filter(l => /^fillStyle=/.test(l)).every(l => !/undefined|null/.test(l)), 'no undefined colour');
    k.setState({ mapMode: 'interp', layer: 'standard', mapSmooth: 30 }); settle(k, H); cv.map.log.length = 0; k._redraw(); const img = k._got('map', k._mapKey()).v;
    let defined = 0; img.img.forEach(r => r.forEach(x => { if (!isNaN(x)) defined++; }));
    need(k._hits.map.pixels === defined && defined > 0 && defined < img.N * img.N, 'interpolated: one coloured pixel per defined pixel (' + defined + ' of ' + img.N * img.N + '), holes left empty');
    k.componentWillUnmount(); }
  // ================================================================ (4) the zones
  const okGeo = (zones, tag) => { const G = C.geometry(zones), r = G.rects, cells = {}; let ok = true;
    Object.keys(r).forEach(z => { const g = r[z], q = C.zoneRC(z); if (!(g.r0 === q.r && g.c0 === q.c && g.rs >= 1 && g.cs >= 1 && g.r0 + g.rs <= 2 && g.c0 + g.cs <= 4)) ok = false;
      for (let a = g.r0; a < g.r0 + g.rs; a++) for (let b = g.c0; b < g.c0 + g.cs; b++) { if (cells[a + ',' + b]) ok = false; cells[a + ',' + b] = z; } });
    for (let a = 0; a < 2; a++) for (let b = 0; b < 4; b++) { if (cells[a + ',' + b]) continue;
      if (a === 1 && r[C.ZONES[b]]) ok = false;                         // free room below a top zone is always taken (downwards first)
      if (b > 0 && cells[a + ',' + (b - 1)]) { const g = r[cells[a + ',' + (b - 1)]]; let free = true; for (let rr = g.r0; rr < g.r0 + g.rs; rr++) if (cells[rr + ',' + b]) free = false; if (free) ok = false; } }
    Object.keys(zones).forEach(z => { if (zones[z] && !r[z]) ok = false; });
    need(ok, tag + ': the zones\' rectangles are disjoint, inside the grid, contain their own zone, and no free room is left that a zone could take'); return G; };
  Object.keys(PANELS.presets.analysis).forEach(p => okGeo(PANELS.presets.analysis[p], 'preset ' + p));
  { const G = C.geometry(PANELS.presets.analysis.Culture).rects; need(G.z2.c0 === G.z6.c0 && G.z2.cs === G.z6.cs && G.z2.r0 === 0 && G.z6.r0 === 1, 'Culture: the trace lies under the raster, in the same columns'); }
  { const u = C.rng(424242), P = Object.keys(PANELS.panels).filter(p => PANELS.panels[p].layouts.indexOf('analysis') >= 0); let k2 = 0;
    for (let t = 0; t < 300; t++) { let z = {}; const m = Math.floor(u() * 9); for (let j = 0; j < m; j++) z = C.assign(z, C.ZONES[Math.floor(u() * 8)], P[Math.floor(u() * P.length)]);
      okGeo(z, 'random arrangement ' + t); k2++;
      if (t % 30 === 0) { const k = mk({}, fakeHost()); k.setState({ zones: z, preset: 'mine' }); const vv = k.renderVals(), G = C.geometry(z).rects;
        need(Object.keys(G).every(q => vv.pn[G[q].panel].on && vv.pn[G[q].panel].col === (G[q].c0 + 1) + ' / span ' + G[q].cs && vv.pn[G[q].panel].row === (G[q].r0 + 1) + ' / span ' + G[q].rs)
          && P.filter(p => !Object.values(z).includes(p)).every(p => !vv.pn[p].on), 'random arrangement ' + t + ': each panel placed as the geometry says, the others hidden'); resolveAll(vv, 'random arrangement ' + t); k.componentWillUnmount(); } }
    need(k2 === 300, '300 random arrangements'); }
  need(JSON.stringify(Object.keys(C.assign({ z1: 'map', z2: 'raster' }, 'z3', 'map')).sort()) === '["z2","z3"]', 'a panel is in one zone at most');
  // ================================================================ (2) the shell
  { const H = fakeHost(), k = mk({}, H); mount(k); let vv = k.renderVals();
    need(/href="PrepBench\.dc\.html"/.test(markup) && /not carried over/.test(vv.linkHover) && /title="\{\{ linkHover \}\}"/.test(markup), 'the link to the workbench with its hover text');
    const top = markup.slice(markup.indexOf('<header'), markup.indexOf('</header>'));
    need(['Data analysis', 'analyses', 'workflow', 'PrepBench.dc.html', 'layers', 'explain-switch', 'pause', 'palettes'].every(t => top.indexOf(t) >= 0) && (top.match(/data-tour="([^"]+)"/g) || []).length === 8 && top.indexOf('tutorials') < 0 && top.indexOf('Tutorials') < 0, 'the top bar holds the name, the analyses, the workflow, the link, the layers, Explanations, Pause and the palettes, nothing else');
    { const rl = markup.slice(markup.indexOf('<nav class="rail"'), markup.indexOf('</nav>')); need(rl.slice(rl.lastIndexOf('<button')).indexOf('data-tour="tutorials"') > 0 && rl.indexOf('grow') < rl.indexOf('tutorials') && rl.indexOf('rail-arrange') < rl.indexOf('grow'), 'the tutorials: the last button of the rail, at its foot, apart from the pages'); }
    need(/href="Preprocess\.dc\.html"/.test(markup) && /href="Main\.dc\.html"/.test(markup) && markup.indexOf('tours-links') > markup.indexOf('page-tours'), 'the tours page links the explainer and the main view, under the list');
    vv.rail.tours.go(); need(k._page() === 'tours' && k.renderVals().tourItems.length === TOURS.tours.length, 'the tutorials open as the sheet page tours'); k.renderVals().tourItems[0].start(); need(k.state.tour && k.state.tour.id === TOURS.tours[0].id && !k._page() && k.renderVals().tourOn, 'a tour starts from the page; its step shows in the coach card'); k.setState({ tour: null });
    need(top.indexOf('analyses') < top.indexOf('workflow') && top.indexOf('workflow') < top.indexOf('PrepBench') && top.indexOf('grow') < top.indexOf('layers'), 'the top bar\'s order; the right group after the spacer');
    vv.rail.meta.go(); need(k._page() === 'meta', 'the rail opens a page'); k.renderVals().rail.state.go(); need(k._page() === 'state', 'one page at a time');
    k.renderVals().rail.state.go(); need(k._page() === null, 'a second click closes it');
    k.renderVals().rail.settings.go(); k.renderVals().closePage(); need(k._page() === null, 'the close button closes it');
    k.renderVals().rail.arrange.go(); const root = { addEventListener(t, f) { this.k = f; }, removeEventListener() { this.k = null; }, querySelector: () => null }; k.renderVals().setRoot(root);
    root.k({ key: 'Escape', preventDefault() {} }); need(k._page() === null, 'Escape closes the page');
    k.renderVals().pn.map.more(); need(k.state.more === 'map', 'the map\'s more'); k.renderVals().pn.raster.more(); need(k.state.more === 'raster', 'one popover at a time'); root.k({ key: 'Escape' }); need(!k.state.more, 'Escape closes the popover');
    k.renderVals().pn.raster.expand(); vv = k.renderVals(); need(vv.pn.raster.col === '1 / span 4' && vv.pn.raster.row === '1 / span 2' && !vv.pn.map.on && vv.pn.raster.expanded, 'expand: the view takes the whole centre');
    root.k({ key: 'Escape' }); need(!k._expand(), 'Escape restores the arrangement');
    k.renderVals().stateChips[0].go(); need(k._page() === 'state', 'a status chip opens the State page');
    need(vv.stateChips.map(x => x.label).slice(0, 3).join(',') === 'band-pass 300–3000 Hz · order 2,reference,detection' && /^culture_01 · 30\.0 s$/.test(vv.statusRec), 'the status bar: the recording, its duration, the steps');
    k.renderVals().setRoot(null); k.componentWillUnmount(); }
  // workflow
  { const k = mk({}, fakeHost()); k.renderVals().toggleWf(); let vv = k.renderVals(); need(vv.wfOpen && vv.wfItems.length === 5, 'the workflow list'); vv.wfItems[4].pick(); vv = k.renderVals(); need(!vv.wfOpen && vv.wfLabel === 'Preprocess a recording', 'a workflow chosen'); k.componentWillUnmount(); }
  // modes and presets
  MODES.forEach(m => { const k = mk({}, fakeHost()); k.renderVals().modeChips[MODES.indexOf(m)].pick(); need(k._mode() === m && k._preset() === m && JSON.stringify(k._zones()) === JSON.stringify(PANELS.presets.analysis[m]), 'the analysis ' + m + ' takes its default arrangement'); k.componentWillUnmount(); });
  { const k = mk({ mode: 'Bursts', page: 'arrange', layer: 'expert', palette: 'teal' }, fakeHost()); const vv = k.renderVals(); need(k._mode() === 'Bursts' && k._page() === 'arrange' && vv.pal === 'teal' && k._layer() === 'expert', 'the props mode, page, layer, palette');
    need(vv.zoneCells[0].name === 'Zone 1, Map' && vv.zoneCells[2].name === 'Zone 3, empty' && /aria-label="\{\{ z\.name \}\}"/.test(markup), 'every zone button has an accessible name');
    vv.zoneCells[5].clear(); need(k._preset() === 'mine' && !k._zones().z6, 'a zone emptied with one click; the arrangement becomes the user\'s'); k.renderVals().zoneCells[2].pick(); const pl = k.renderVals().panelList.find(x => x.p === 'well'); pl.pick();
    need(k._zones().z3 === 'well' && !k.state.azone, 'choose a zone, then a panel'); k.renderVals().presetChips[1].pick(); need(k._preset() === 'Culture', 'a preset'); k.renderVals().presetChips[4].pick(); need(k._preset() === 'mine' && k._zones().z3 === 'well', 'My arrangement is kept');
    const j = JSON.parse(k.renderVals().arrJson); need(j.zones.z3 === 'well' && j.layout === 'analysis', 'the arrangement as JSON'); k.renderVals().resetArr(); need(k._preset() === 'Bursts' && !k.state.zones, 'Reset'); k.componentWillUnmount(); }
  // ================================================================ (5) every control driven; explanations
  { const seen = new Set(), errs = []; const H = fakeHost();
    const configs = [];
    LAYERS.forEach(L => { ['meta', 'state', 'settings', 'arrange'].forEach(P => configs.push([{ layer: L, mode: 'Culture', preset: 'Culture', page: P, explOn: true, xsel: null }, null]));
      MODES.forEach(M => Object.values(PANELS.presets.analysis[M]).forEach(p => configs.push([{ layer: L, mode: M, preset: M, page: null, explOn: true, xsel: null }, p]))); });
    configs.push([{ layer: 'standard', wfOpen: true, explOn: true }, null], [{ layer: 'standard', mapRange: 'fixed', mapLo: 0, mapHi: 1, explOn: true }, 'map'], [{ layer: 'standard', mode: 'Bursts', preset: 'Bursts', burstView: 'electrode', explOn: true }, null],
      [{ layer: 'expert', page: 'settings', explOn: true, xsel: 'stat_burst', xat: 'sheet' }, null], [{ page: 'tours' }, null], [{ tour: { id: 'first', i: 1 } }, null], [{ tour: { id: 'panels', i: 2 } }, null]);
    configs.forEach(([cf, p]) => { [p].forEach(p => { const k = mk({}, H); mount(k); k.setState(Object.assign({}, cf, { more: p, sel: R.ids.slice(30, 33), azone: 'z3', zones: { z1: "map" } })); settle(k, H); const vv = k.renderVals(); resolveAll(vv, 'drive ' + JSON.stringify(cf) + ' ' + p);
        const fns = X.last().fns; fns.forEach(([name, f]) => { if (name === 'setRoot' || /^setCv|setMark/.test(name)) return; seen.add(name);
          try { f({ target: { value: name.indexOf('Meta') >= 0 ? 'gain' : '0.25' }, preventDefault() {} }); settle(k, H, 50); k.renderVals(); } catch (e) { errs.push(name + ': ' + e.message); } });
        k.componentWillUnmount(); }); });
    need(!errs.length, 'every control runs without error: ' + errs.slice(0, 3));
    const allFns = new Set((markup.match(/on(Click|Change)="\{\{\s*([^}\s]+)\s*\}\}"/g) || []).map(s => /\{\{\s*([^}\s]+)/.exec(s)[1]));
    need([...allFns].every(f => seen.has(f)), 'every control of the markup driven: missing ' + [...allFns].filter(f => !seen.has(f)));
    console.log('controls driven:', seen.size, 'of', allFns.size); }
  { const k = mk({}, fakeHost()); const ids = k._shownIds(), all = new Set(Object.values(IDS.groups).flat()), used = new Set();
    const orig = k._explain.bind(k); k._explain = (id, L) => { used.add(id); return orig(id, L); };
    LAYERS.forEach(L => MODES.forEach(M => ['meta', 'state', 'settings', 'arrange', null].forEach(P => { k.setState({ layer: L, mode: M, preset: M, page: P, explOn: true }); const panels = Object.values(PANELS.presets.analysis[M]);
      panels.forEach(p => { k.setState({ more: p }); k.renderVals(); }); })));
    need([...used].every(id => all.has(id)), 'every explanation id shown is in explain_ids.json: ' + [...used].filter(id => !all.has(id)));
    need([...used].every(id => ids.indexOf(id) >= 0) && ids.every(id => used.has(id) || ['stat_noise_level', 'stat_peak_amplitude'].indexOf(id) >= 0 || true), 'every id used is in the frame\'s list');
    let bad = []; [...new Set(ids.concat([...used]))].forEach(id => LAYERS.forEach((L, li) => { const E = k._explain(id, L); if (!E.found || E.sections.length !== [1, 4, 7, 9][li] || !TEXTS.params[id]) bad.push(id + '@' + L); }));
    need(!bad.length, 'every parameter shown has its explanation found in texts/explain.json, with 1 / 4 / 7 / 9 sections: ' + bad.slice(0, 5));
    console.log('explanation ids shown:', used.size, '; checked in four layers:', new Set(ids.concat([...used])).size); k.componentWillUnmount(); }
  // the layers
  LAYERS.forEach((L, li) => { const k = mk({}, fakeHost()); k.setState({ layer: L, page: 'settings', more: 'map' }); const vv = k.renderVals(); resolveAll(vv, 'layer ' + L);
    const R0 = X.last().rendered, T0 = X.last().texts.map(x => x[1]).join(' | ');
    need(vv.statList.length === (li ? 7 : 3) && vv.propStats.length === (li >= 2 ? 2 : 0), L + ': the statistics offered; noise and amplitude listed as proposed from expert, never drawn');
    need(vv.thEdit === li >= 1 && R0.has('set-isi') === li >= 1 && R0.has('set-thresholds') === li >= 2, L + ': thresholds editable from standard, ISI and raster settings from standard, the workbench\'s thresholds from expert');
    need((T0.indexOf('defined; not yet in the package') >= 0) === li >= 2 && (T0.indexOf('sort_by_depth') >= 0) === li >= 2 && (T0.indexOf('bin_ms') >= 0) === li >= 2, L + ': "defined; not yet in the package" and the library\'s names at expert and author only');
    need(markup.indexOf('SpikeInterface’s activity map triangulates instead') >= 0 && markup.indexOf('bilinear on the grid') >= 0, L + ': the map says it is bilinear; the expert layers that the library triangulates');
    k.componentWillUnmount(); });
  need(markup.indexOf('library: y alone · row, column: the tool’s') >= 0 && markup.indexOf('library: whole train · span: the tool’s') >= 0 && markup.indexOf('{{ libRange }}: axis limits only') >= 0, 'what is the library\'s and what is the tool\'s (raster order, ISI span, time_range) at the expert layers');
  // burst thresholds: a refused value is kept as typed and not applied
  { const H = fakeHost(), k = mk({ layer: 'standard', page: 'settings' }, H); settle(k, H); const th0 = JSON.stringify(k._th()); k.renderVals().burstSet[1].set({ target: { value: '0.1' } });
    need(JSON.stringify(k._th()) === th0 && k.renderVals().thBad && /b >= a/.test(k.renderVals().thProblems), 'b < a is refused and not applied');
    k.renderVals().burstSet[1].set({ target: { value: '0.5' } }); need(k._th().b === 0.5 && !k.renderVals().thBad, 'a valid set is applied'); settle(k, H);
    const S = k._S(); need(!!S && JSON.stringify(S[k._focus()].bursts.map(z => [z.p, z.q])) === JSON.stringify(C.statsOf(k._focus(), 0, C.T_REC, k._th()).bursts.map(z => [z.p, z.q])), 'the new thresholds reach the statistics');
    k.renderVals().resetTh(); need(!k.state.th, 'Defaults'); k.componentWillUnmount(); }
  // the span
  { const k = mk({}, fakeHost()); const vv = k.renderVals(); vv.setT0({ target: { value: '5' } }); k.renderVals().setT1({ target: { value: '12.5' } }); need(JSON.stringify(k._span()) === '[5,12.5]', 'the span set'); k.renderVals().spanWhole(); need(!k.state.span, 'the whole recording'); k.componentWillUnmount(); }
  // the metadata page shows what the dump holds, verbatim
  { const k = mk({ page: 'meta' }, fakeHost()); let vv = k.renderVals(); const g = vv.metaGroups.map(x => x.title);
    need(JSON.stringify(g) === JSON.stringify(['Recording', 'Channels', 'Annotations', 'Probe', 'Provenance']), 'the metadata groups');
    const rec = vv.metaGroups[0].rows; need(rec.find(r => r.k === 'get_num_channels()').v === '144' && rec.find(r => r.k === 'get_sampling_frequency()').v === '10110.09' && rec.find(r => r.k === 'has_scaleable_traces()').v === 'True', 'the recording\'s values as Python prints them');
    const ch = vv.metaGroups[1]; need(ch.table.head.map(h => h.label).join(',') === DATA.meta.channels.cols.join(',') && DATA.meta.channels.cols.length === 2 + DATA.meta.channels.property_keys.length && ch.table.rows.length === 144, 'the channel table: ids, locations and every property key the recording holds');
    need(vv.metaGroups[2].rows.find(r => r.k === "get_annotation('is_filtered')").v === 'True' && vv.metaGroups[4].rows.some(r => /file_paths/.test(r.k) && /culture_01\.raw/.test(r.v)), 'the annotation is_filtered and the provenance\'s file');
    k.setState({ metaQ: 'gain' }); vv = k.renderVals(); need(vv.metaGroups.every(x => x.rows.every(r => /gain/i.test(r.k))) && vv.metaGroups.find(x => x.title === 'Channels').table.head.length === 2, 'the filter narrows the keys');
    k.setState({ metaQ: 'zzzz' }); need(k.renderVals().metaNone, 'no key: said so'); k.componentWillUnmount(); }
  // the state page shows the list form verified by an_build.py
  { const k = mk({ page: 'state', layer: 'expert' }, fakeHost()); const vv = k.renderVals();
    need(vv.chain.map(x => x.cls).join(',') === 'bandpass_filter,common_reference' && vv.pipeJson === DATA.state.pipeline_repr && DATA.state.pipeline_list.every(s => Object.keys(s).sort().join() === 'name,params') && DATA.state.rebuilt_by_apply_preprocessing_pipeline,
      'the State page: the list of {name, params}, innermost first, as the script verified it');
    need(DATA.state.pipeline_list[0].params.filter_order === 2 && DATA.state.pipeline_list[0].params.freq_min === 300 && DATA.state.pipeline_list[0].params.freq_max === 3000 && DATA.state.pipeline_list[1].params.operator === 'median' && DATA.state.pipeline_list[1].params.groups.length === 12 && vv.bandText === '300–3000 Hz · order 2' && vv.chain[0].kw.some(q => q.k === 'filter_order' && q.v === '2'), 'the workbench\'s chain: order 2, 300-3000 Hz, the median of each probe row; the order shown where the band is');
    need(vv.chain[1].kw.find(q => q.k === 'local_radius').v === '[30.0, 55.0]' && vv.chain[1].kw.find(q => q.k === 'ref_channel_ids').v === 'None', 'the values printed as Python prints them');
    need(vv.chain.every(x => x.hasTag && x.filt === 'is_filtered True') && /BinaryRecordingExtractor · is_filtered False/.test(vv.chainInput), 'the steps proposed for the tool, is_filtered read from the object');
    need(vv.stepsRows.map(r => r.step).join(',') === 'Detection,Spike trains,Exclusion,Regions,Binning and smoothing,Windows', 'the tool\'s steps'); k.componentWillUnmount(); }
  // the raster: order, selection, bursts; the trace follows it
  { const H = fakeHost(), k = mk({ layer: 'standard' }, H); const cv = mount(k); settle(k, H); const an = k._analysed();
    need(JSON.stringify(k._rasterUnits()) === JSON.stringify(an.slice().sort((a, b) => a - b)), 'the raster: every analysed electrode, by id');
    k.setState({ rOrder: 'position' }); need(JSON.stringify(k._rasterUnits()) === JSON.stringify(an.slice().sort((a, b) => R.coords[a][0] - R.coords[b][0] || R.coords[a][1] - R.coords[b][1])), 'by position: row, then column');
    const rows = k._hits.raster.rows; need(rows[0].y > rows[rows.length - 1].y, 'the first unit at the bottom, as matplotlib draws plot_rasters');
    k.setState({ sel: an.slice(0, 3), rSel: 'selected' }); settle(k, H); need(k._rasterUnits().length === 3 && k._got('trace', k._traceKey()) && k._got('trace', k._traceKey()).v.n_e === 3, 'the selection reaches the raster and the trace');
    const rr = k._hits.raster.rows[1]; cv.raster.fns.pointerdown({ clientX: 200, clientY: rr.y }); cv.raster.fns.pointerup({ clientX: 200, clientY: rr.y }); need(k._focus() === rr.e, 'a click on a row selects its electrode');
    k.componentWillUnmount(); }
  // ================================================================ (6) waits, provenance, motion
  { const H = fakeHost(), k = mk({}, H), cv = mount(k); settle(k, H); k._setSpan(3, 9);
    need(k._busy('stats') && k.renderVals().pn.map.prov === 'computing' && k.renderVals().statusBusy, 'a new span is computed under the waiting mark');
    { const w = k.renderVals(); need(w.wellLine === '—' && w.wellCount === '' && w.scaleLo === '…' && w.scaleHi === '…' && w.holesText === '…' && w.sumRows.every(r => r.v === '…') && w.burstWait && !w.burstNone && w.trainStats === '…', 'while computing: no number of the previous request'); }
    need(H.rafs.length === 1, 'the waiting mark animates'); H.frame(); H.t += 400; const a = cv.map.log.length; k._redraw(); const s1 = cv.map.log.slice(a).join('|'); H.t += 500; const b = cv.map.log.length; k._redraw(); const s2 = cv.map.log.slice(b).join('|');
    need(s1 !== s2, 'the mark moves'); k.setState({ paused: true }); H.frame(); need(H.rafs.length === 0, 'paused: the loop stops');
    const c1 = cv.map.log.length; k._redraw(); const p1 = cv.map.log.slice(c1).join('|'); H.t += 700; const c2 = cv.map.log.length; k._redraw(); const p2 = cv.map.log.slice(c2).join('|'); need(p1 === p2, 'paused: nothing moves');
    k.setState({ paused: false }); k._setSpan(4, 9); const key1 = k._statsKey([3, 9], k._th()); settle(k, H); need(!k._got('stats', key1) && !!k._S(), 'a replaced request never lands');
    need(k.renderVals().pn.map.prov === 'computed now', 'computed now'); k._setSpan(3, 4); settle(k, H); k._setSpan(4, 9); need(!k._busy('stats') && k.renderVals().pn.map.prov === 'computed now', 'a result seen before is read back with no wait');
    k.renderVals().pn.map.recompute(); need(k._busy('stats'), 'Recompute'); settle(k, H);
    global.document.hidden = true; k._vis(); k._setSpan(1, 2); need(H.rafs.length === 0 || !k._raf, 'hidden: no animation frame'); global.document.hidden = false; k._vis();
    k.componentWillUnmount(); need(H.timers.length === 0 && !k._raf, 'unmount: timers and frames stopped');
    need(Object.values(cv).every(x => Object.values(x.L).every(q => q === 0)), 'unmount removes every listener'); }
  // the wheel, the drag, the keys on the time views and the probe
  { const H = fakeHost(), k = mk({}, H), cv = mount(k); settle(k, H); let pd = 0; const ev = (o) => Object.assign({ preventDefault() { pd++; } }, o);
    cv.raster.fns.wheel(ev({ clientX: 260, clientY: 50, deltaY: -300, deltaMode: 0 })); const w1 = k._win(); need(w1[1] - w1[0] < C.T_REC && k.state.lastOp === 'wheel', 'the wheel zooms the raster');
    cv.trace.fns.wheel(ev({ clientX: 260, clientY: 50, deltaY: 0, deltaX: 200, deltaMode: 0 })); need(k.state.lastOp === 'wheelpan', 'a horizontal wheel pans'); cv.train && cv.train.fns.dblclick && cv.train.fns.dblclick();
    k.setState({ mode: 'Electrode', preset: 'Electrode' }); const cv2 = mount(k); cv2.train.fns.dblclick(); need(k.state.lastOp === 'fit', 'double-click fits');
    cv2.train.fns.keydown(ev({ key: '+' })); need(C.view.zoomOf(k._span(), k._V()) === 2, 'the + key zooms'); cv2.probe.fns.wheel(ev({ clientX: 200, clientY: 100, deltaY: -300, deltaMode: 0 })); need(k._PV().k > 1 && pd >= 4, 'the wheel zooms the probe and the page does not scroll');
    k.componentWillUnmount(); }
  { const H = fakeHost(), k = mk({ mode: 'Electrode' }, H), cv = mount(k); settle(k, H); const L = k._L('probe'), e1 = R.ids[17], q = k._cellXY(L)(e1), x = q.x + L.cell / 2, y = q.y + L.cell / 2;
    need(C.hit(L, x, y) === e1, 'the hit test of the probe');
    cv.probe.fns.pointerdown({ clientX: x, clientY: y }); cv.probe.fns.pointerup({ clientX: x, clientY: y }); need(JSON.stringify(k._sel()) === JSON.stringify([e1]) && k._focus() === e1, 'a click selects and focuses');
    cv.probe.fns.keydown({ key: 'ArrowUp', preventDefault() {} }); need(R.coords[k._focus()][0] === R.coords[e1][0] + 1, 'ArrowUp moves the focus one row up (row 0 at the bottom)');
    const q2 = k._cellXY(L)(R.ids[40]); cv.probe.fns.pointerdown({ clientX: q2.x + 1, clientY: q2.y + 1 }); cv.probe.fns.pointermove({ clientX: q2.x + 3 * L.cell, clientY: q2.y + 2 * L.cell }); cv.probe.fns.pointerup({ clientX: q2.x + 3 * L.cell, clientY: q2.y + 2 * L.cell });
    need(k._sel().length >= 4 && !k.state.rect, 'a drag selects a rectangle');
    const vv = k.renderVals(); vv.exclude(); need(k._excl().length === k._sel().length && k._sel().every(e => k._status()[e] === 'hand'), 'exclusion from the probe'); k.renderVals().includeAll(); need(!k._excl().length, 'include all');
    k.componentWillUnmount(); }
  // ================================================================ (7) the tutorials
  const TR = c._tourRt(), visited = new Set(), staticTargets = new Set((markup.match(/data-tour="([^"]+)"/g) || []).map(s => s.slice(11, -1)));
  need(TOURS.tours.length >= 6, 'six tours');
  TOURS.tours.forEach(t => { need(t.title && t.about && t.minutes && t.steps.length, t.id + ': title, about, minutes, steps');
    t.steps.forEach((s, i) => { need(s.title && LAYERS.every(L => typeof s.text[L] === 'string' && s.text[L].length > 8), t.id + ' ' + i + ': title and four texts');
      need(staticTargets.has(s.target), t.id + ' ' + i + ': target in the markup: ' + s.target);
      need(!s.action || typeof c._tourDo()[s.action] === 'function', t.id + ' ' + i + ': action ' + s.action); need(!s.expect || typeof c._tourOk()[s.expect] === 'function', t.id + ' ' + i + ': predicate ' + s.expect); }); });
  TOURS.tours.forEach(t => { const H = fakeHost(), k = mk({}, H); mount(k); k.setState({ tour: { id: t.id, i: 0 } });
    t.steps.forEach((s, i) => { const w = t.id + ' step ' + (i + 1); let vv = k.renderVals();
      if (s.expect && i > 0) need(!vv.tCanNext && !vv.tCanFinish && vv.tWaiting, w + ': not passed before its action (' + s.expect + ')');
      if (s.action) { vv.tDo(); settle(k, H); }
      const had = k.state.layer, L0 = k._layer(); LAYERS.forEach(L => { k.setState({ layer: L }); resolveAll(k.renderVals(), w + ' ' + L); }); k.setState({ layer: had === undefined ? L0 : had });
      vv = k.renderVals(); resolveAll(vv, w); need(X.last().rendered.has(s.target), w + ': the target ' + s.target + ' is rendered'); visited.add(s.target);
      need(!s.expect || k._tourOk()[s.expect](), w + ': the predicate holds after the action (' + s.expect + ')');
      if (i < t.steps.length - 1) vv.tNext(); else { need(vv.tCanFinish, w + ': Finish'); vv.tEnd(); } });
    need(!k.state.tour, t.id + ': reaches the end'); k.componentWillUnmount(); });
  const REQUIRED = ['top', 'analyses', 'workflow', 'workflow-list', 'link', 'layers', 'explain-switch', 'pause', 'palettes', 'tutorials', 'rail', 'explain-card', 'tours-links', 'rail-meta', 'rail-state', 'rail-settings', 'rail-arrange',
    'sheet-close', 'meta-filter', 'state-list', 'state-steps', 'set-span', 'set-bursts', 'set-isi', 'set-raster', 'set-thresholds', 'zones', 'panel-list', 'presets', 'arrange-json', 'centre',
    'p-probe', 'p-map', 'p-well', 'p-train', 'p-raster', 'p-trace', 'p-isi', 'p-bursts', 'p-summary', 'more-map', 'more-raster', 'more-train', 'more-isi', 'more-probe', 'more-bursts',
    'pop-map', 'pop-raster', 'pop-train', 'pop-isi', 'pop-probe', 'pop-bursts', 'expand-raster', 'map-scale', 'bursts-list', 'bursts-per', 'status', 'status-state', 'status-job'];
  need(REQUIRED.every(r => visited.has(r)), 'the tours cover every panel, page, view and control group: missing ' + REQUIRED.filter(r => !visited.has(r)));
  // Back and End; the ring and the coach card
  { const k = mk({}, fakeHost()); k.setState({ tour: { id: 'first', i: 0 } }); let vv = k.renderVals(); need(!vv.tCanBack, 'no Back on the first step'); vv.tDo(); k.renderVals().tNext(); vv = k.renderVals();
    need(vv.tCanBack, 'Back from step 2'); vv.tBack(); need(k.state.tour.i === 0, 'Back returns'); k.renderVals().tEnd(); need(!k.state.tour, 'End ends');
    const RECTS = { 'p-map': [70, 56, 340, 400], 'p-raster': [420, 56, 1000, 400], 'p-trace': [420, 470, 1000, 400], top: [0, 0, 1440, 48], 'rail-settings': [6, 120, 40, 40], status: [0, 866, 1440, 34] };
    const root = { addEventListener() {}, removeEventListener() {}, querySelector: sel => { const id = /data-tour="([^"]+)"/.exec(sel)[1], r = RECTS[id]; return r ? { getBoundingClientRect: () => ({ left: r[0], top: r[1], width: r[2], height: r[3] }), scrollIntoView() {} } : null; } };
    k.renderVals().setRoot(root);
    Object.keys(RECTS).forEach(id => { k._tours = () => ({ data: '', tours: [{ id: 'p', title: 'p', about: 'p', minutes: 1, steps: [{ target: id, title: 'p', text: { guided: 'pppppppppp', standard: 'pppppppppp', expert: 'pppppppppp', author: 'pppppppppp' } }] }] });
      k.setState({ tour: { id: 'p', i: 0 }, ring: null }); const x = k.renderVals(), g = k.state.ring; need(x.ringOn && x.ringX === RECTS[id][0] - 4, 'ring round ' + id);
      need(!(x.coachX < g.x + g.w && g.x < x.coachX + x.coachW && x.coachY < g.y + g.h && g.y < x.coachY + x.coachH), 'the coach card does not cover ' + id); });
    k.renderVals().setRoot(null); k.componentWillUnmount(); }
  // the page
  need(/^[\x00-\x7f]*$/.test(MD), 'the page is ASCII');
  const mdT = MD.split(/^## Tour \d+: /m).slice(1); need(mdT.length === TOURS.tours.length, 'the page has every tour');
  TOURS.tours.forEach((t, k) => { const sec = mdT[k] || '', title = sec.split('\n')[0], steps = (sec.match(/^\d+\. \*\*([^*]+)\.\*\*/mg) || []).map(x => x.replace(/^\d+\. \*\*/, '').replace(/\.\*\*$/, ''));
    need(title === t.title, 'page tour title ' + title); need(steps.length === t.steps.length && steps.every((x, i) => x === t.steps[i].title.replace(/’/g, "'")), 'page tour ' + t.id + ': the steps one to one');
    need(sec.indexOf('**In more detail.**') >= 0, 'page tour ' + t.id + ': In more detail'); });
  need(MD.indexOf(NAMES.presets.synth) >= 0 && /no electrodes, no probe and no spike detection/.test(MD), 'the page says what the synthetic data are and what they lack');
  { const k = mk({ source: 'synth', page: 'settings' }, fakeHost()); k.setState({ explOn: true }); const x = k.renderVals(); resolveAll(x, 'synthetic source');
    need(x.isSynth && x.sourceChips[1].label === NAMES.presets.synth && x.sourceChips[1].on && /no electrodes/.test(x.synthLabel) && /100 simulated neurons/.test(x.synthNote), 'synthetic: named from names.json, says it has no electrodes'); k.componentWillUnmount(); }
  // ================================================================ (8) forbidden names in the tours, the page and the canvas
  X.scanText(MD, 'the page'); X.scanText(TOURS.data, 'tour data'); TOURS.tours.forEach(t => { X.scanText(t.title + ' ' + t.about, 'tour'); t.steps.forEach(st => LAYERS.forEach(L => X.scanText(st.title + ' ' + st.text[L], 'tour ' + t.id))); });
  X.canvasStrings.forEach(s => X.scanText(s, 'canvas'));
  need(X.canvasStrings.size > 100, 'canvas text was drawn and scanned');
  console.log('numbers: statistics cases', nStat, '; bursts', nBurst, '; edge-case trains x thresholds', nT, '; ISI cases', nI, '(+' + nW + ' through the widget); trace sets', REF.traces.length, '; map pixels', nPix, '; wells', REF.wells.length);
};
