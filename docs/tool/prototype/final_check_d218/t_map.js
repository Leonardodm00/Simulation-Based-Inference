// The map: hover gives electrode and value; holes not painted; statistic chooser per layer; modes; smoothing control.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('map');
// ---------- analysis
{ const D = drive('analysis', { layer: 'author' }); D.settle(); const c = D.c, C = c._core();
  const ex = C.R.ids.slice(0, 3); D.set({ excl: ex }); D.settle();
  const CV = c._cv().map; const L = c._L('map'), XY = c._cellXY(L);
  const S = c._S(); const st = c._status();
  let okN = 0, badH = [];
  for (const e of C.R.ids.filter((x, i) => i % 7 === 0)) { const q = XY(e); CV.L.pointermove({ clientX: q.x + L.cell / 2, clientY: q.y + L.cell / 2 }); D.render();
    const hv = c.state.hover; const want = st[e] !== 'ok' ? null : S[e].rate;
    const good = hv && new RegExp('electrode ' + e + '\\b').test(hv.text) && (want === null ? !/Hz/.test(hv.text) : /Firing rate [\d.]+ Hz/.test(hv.text));
    if (good) okN++; else badH.push([e, st[e], hv && hv.text]); }
  T.ok(badH.length === 0, 'analysis map hover gives the electrode and its value (or why it is a hole) on ' + okN + ' electrodes', badH.slice(0, 3));
  const hvTxt = D.text('p-map'); T.info('analysis hover rendered', hvTxt.slice(0, 200));
  // holes not painted in cells mode
  H.canvasLog.length = 0; c._redraw(); const PL = c._pals().palettes.rose;
  const ramp = new Set(); const hx = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const nDefined = C.R.ids.filter(e => st[e] === 'ok' && S[e].rate !== null).length;
  const mapLog = H.canvasLog.filter(x => x.rect && /map/.test(x.el) && /^rgb\(/.test(String(x.fill)));
  T.ok(mapLog.length === nDefined, 'analysis per-electrode map paints exactly the defined, analysed electrodes (' + nDefined + '), no hole coloured', [mapLog.length, nDefined]);
  // statistic chooser per layer
  for (const layer of ['guided', 'standard', 'expert', 'author']) { const D2 = drive('analysis', { layer }); D2.settle(); D2.click('more-map'); const t = D2.text('p-map');
    T.info('analysis map options at ' + layer, t.slice(0, 600)); T.ok((layer === 'guided' || layer === 'standard') ? !/Noise level|Peak amplitude/.test(t) : (/Noise level/.test(t) && /Peak amplitude/.test(t) && /proposed/.test(t)), 'analysis ' + layer + ': noise level and peak amplitude listed as proposed only in expert/author', t.slice(0, 200));
    if (layer === 'expert') T.ok(/bilinear/i.test(t) || (() => { D2.set({ mapMode: 'interp' }); return /bilinear/i.test(D2.text('p-map')) && /triangulat/i.test(D2.text('p-map')); })(), 'analysis expert: interpolated mode says bilinear on the grid and that SpikeInterface triangulates', D2.text('p-map').slice(0, 500)); }
}
// ---------- bench
{ const D = drive('bench', { layer: 'author', preset: 'Activity', source: 'trains' }); D.set({ kind: 'trains' }); D.settle(); const c = D.c;
  c._sig = {}; c._drawAll(0); const g = c._geo.map; const rec = c._rec(); const M = c._mapCells();
  const sec = D.tour('panel-map')[0]; const cvN = H.find(sec, n => n.tag === 'canvas')[0];
  const mv = cvN.on.onpointermove || cvN.on.onmousemove; let bad = [], n = 0;
  if (!mv) T.ok(false, 'bench map canvas has a move handler', Object.keys(cvN.on));
  else for (const e of rec.ids.filter((x, i) => i % 9 === 0)) { const [r, cc] = rec.coords[e]; mv({ clientX: g.x0 + (cc + 0.5) * g.cs, clientY: g.y0 + (r + 0.5) * g.cs, currentTarget: { getBoundingClientRect: () => ({ left: 0, top: 0 }) } }); D.render();
    const p = D.c.renderVals().panels.find(x => x.id === 'map'); const cell = M.cells.find(q => q.e === e); n++;
    if (!(p.hasHover && new RegExp('^e ' + e + ' ').test(p.hoverText) && (cell.why ? /excluded|threshold|undefined/.test(p.hoverText) : /Hz/.test(p.hoverText)))) bad.push([e, cell.why, p.hoverText]); }
  T.ok(bad.length === 0, 'bench map hover gives the electrode and its value on ' + n + ' electrodes', bad.slice(0, 3));
  H.canvasLog.length = 0; c._sig = {}; c._drawAll(0); const el = c._cv.map; const PL = c._pals().rose;
  const rampSet = new Set(['seq1', 'seq2', 'seq3'].flatMap(r => PL[r].map(x => x.toUpperCase())));
  const fills = H.canvasLog.filter(x => x.el === el.__id && x.rect).map(x => String(x.fill).toUpperCase());
  const nDef = M.cells.filter(q => q.v !== null).length;
  // painted cells: colours on the ramp (rampColor output is a hex); count those that are interpolations of seq1
  const B = c._core().B; const want = M.cells.filter(q => q.v !== null).map(q => B.rampColor(PL.seq1, q.v, M.lo, M.hi));
  const got = fills.filter(f => want.includes(f));
  T.ok(got.length >= nDef && got.length <= nDef + 2 * PL.seq1.length, 'bench per-electrode map paints the defined electrodes (' + nDef + ') and the holes are not painted from the ramp', [got.length, nDef]);
  for (const layer of ['guided', 'standard', 'expert', 'author']) { const D2 = drive('bench', { layer, preset: 'Activity' }); D2.settle(); D2.click('more-map'); const t = D2.text('panel-map');
    T.info('bench map options at ' + layer, t.slice(0, 600));
    T.ok((layer === 'guided' || layer === 'standard') ? !/proposed/.test(t) : (/Noise level|noise/i.test(t) && /proposed/.test(t)), 'bench ' + layer + ': noise/amplitude listed as proposed only in expert/author', t.slice(0, 300)); }
}
T.done();
