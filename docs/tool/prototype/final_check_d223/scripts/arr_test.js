// V1 / G6 / G7: every route on both frames (my own assertions), random operation sequences, and the geometry.
const { loadComponent } = require('./lib.js'); const fs = require('fs');
const ARRJ = JSON.parse(fs.readFileSync('/home/claude/work/proto/shared/arrangements.json', 'utf8')), PJ = JSON.parse(fs.readFileSync('/home/claude/work/proto/shared/panels.json', 'utf8'));
const res = { wideSlotsJson: {}, an: { ops: 0, viol: [], mineChip: null }, bench: { ops: 0, viol: [], mineChip: null }, geo: [] };
// wide slots recomputed from the fractions
for (const [id, A] of Object.entries(ARRJ.arrangements)) { const w = []; let k = 0;
  if (A.bands) A.bands.forEach(b => b[1].forEach(f => { k++; if (f >= ARRJ.wide_min - 1e-12) w.push('s' + k); }));
  else A.columns.forEach(c => c[1].forEach(() => { k++; if (c[0] >= ARRJ.wide_min - 1e-12) w.push('s' + k); }));
  res.wideSlotsJson[id] = { mine: w, json: A.wide_slots, n: k, n_json: A.n_slots, ok: JSON.stringify(w) === JSON.stringify(A.wide_slots) && k === A.n_slots }; }
let seed = 12345; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }; const pick = a => a[Math.floor(rnd() * a.length)];
const shape = p => (PJ.panels[p] || {}).shape || 'free';
function check(fr, layout, op) { const A = ARRJ.arrangements[layout.arr]; const seen = {};
  Object.entries(layout.slots).forEach(([k, p]) => { if (!p) return; if (shape(p) === 'wide' && A.wide_slots.indexOf(k) < 0) res[fr].viol.push(['wide-in-narrow', op, layout.arr, k, p]);
    if (+k.slice(1) > A.n_slots) res[fr].viol.push(['slot-out-of-range', op, layout.arr, k]); if (seen[p]) res[fr].viol.push(['twice', op, p]); seen[p] = 1; }); }
// ---------------- analysis
{ const { Component, props } = loadComponent('out/an'); const c = new Component(props); c.state = { page: 'arrange', layer: 'expert' }; c._hostExtra = { now: () => 0, setTimeout: () => 0, clearTimeout() {}, raf: () => 0, caf() {} };
  const panels = Object.keys(PJ.panels).filter(p => PJ.panels[p].layouts.indexOf('analysis') >= 0), arrs = Object.keys(ARRJ.arrangements);
  for (let i = 0; i < 1500; i++) { const r = rnd(); let op;
    if (r < 0.15) { const m = pick(['Culture', 'Spikes', 'Bursts']); op = 'preset ' + m; c.setState({ preset: m, arr: null, slots: null, expand: null }); }
    else if (r < 0.35) { const id = pick(arrs); op = 'arr ' + id; c._pickArr(id); }
    else if (r < 0.75) { const L = c._layoutNow(); const sid = 's' + (1 + Math.floor(rnd() * ARRJ.arrangements[L.arr].n_slots)), p = pick(panels); op = 'assign ' + sid + ' ' + p; c.setState({ azone: sid }); const v = c.renderVals(); const it = v.panelList.filter(q => q.p === p)[0]; it.pick();
      const ok = shape(p) !== 'wide' || ARRJ.arrangements[L.arr].wide_slots.indexOf(sid) >= 0; if (!ok && !it.dim) res.an.viol.push(['not-dimmed', op]); if (!ok && it.why !== 'needs a wide place') res.an.viol.push(['no-title', op, it.why]); }
    else if (r < 0.85) { op = 'mine'; const v = c.renderVals(); const ch = v.presetChips.filter(q => q.label === 'My arrangement')[0]; if (ch) ch.pick(); res.an.mineChip = !!ch; }
    else if (r < 0.92) { op = 'clear'; const v = c.renderVals(); const ms = pick(v.miniSlots); ms.clear(); }
    else { op = 'reset'; c.renderVals().resetArr(); }
    res.an.ops++; check('an', c._layoutNow(), op);
    if (i % 50 === 0) { const v = c.renderVals(); v.miniSlots.forEach(ms => { const L = c._layoutNow(); const p = L.slots[ms.id]; const want = p ? PJ.panels[p].title : '+'; if (ms.label !== want) res.an.viol.push(['mini-label', ms.id, ms.label, want]); }); }
  }
  // geometry at three sizes, every arrangement filled by the reflow of all panels
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([vw, vh]) => arrs.forEach(id => { const W = vw - 52 - 18, H = vh - 48 - 30 - 18;
    c._centreEl = { getBoundingClientRect: () => ({ width: W + 18, height: H + 18 }) };
    const A = ARRJ.arrangements[id]; const slots = c._core().reflow({ s1: 'map', s2: 'raster', s3: 'stats', s4: 'trace', s5: 'probe', s6: 'isi' }, A, p => shape(p)); c.setState({ arr: id, slots });
    const g = c._geo(); const bad = [];
    Object.values(g.rects).forEach(r => { if (!r.panel) return; if (r.y + r.h > g.H + 0.5) bad.push(['below-centre', r.slot, r.y + r.h, g.H]); if (r.h > r.room + 1e-6) bad.push(['taller-than-room', r.slot]);
      if (PJ.panels[r.panel].shape === 'square') { const need = c._needH(r.panel, r.w); if (Math.abs(r.h - Math.min(need, r.room)) > 1e-6) bad.push(['square-not-content', r.slot, r.panel, r.h, need, r.room]); } });
    const rs = Object.values(g.rects).filter(r => r.panel && r.h > 0); for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) { const a = rs[i], b = rs[j]; if (a.x < b.x + b.w - 0.5 && b.x < a.x + a.w - 0.5 && a.y < b.y + b.h - 0.5 && b.y < a.y + a.h - 0.5) bad.push(['overlap', a.slot, b.slot]); }
    res.geo.push({ fr: 'an', size: vw + 'x' + vh, id, bad, rects: Object.values(g.rects).map(r => [r.slot, r.panel, Math.round(r.x), Math.round(r.y), Math.round(r.w), Math.round(r.h), Math.round(r.room)]) }); }));
}
// ---------------- workbench
{ const { Component, props } = loadComponent('out/bench'); const c = new Component(props); c.state = { page: 'arrange', layer: 'expert' }; c._hostExtra = { now: () => 0, timer: { set() {}, clear() {} }, raf: () => 0, caf() {} };
  const panels = Object.keys(PJ.panels).filter(p => PJ.panels[p].layouts.indexOf('bench') >= 0), arrs = Object.keys(ARRJ.arrangements);
  for (let i = 0; i < 1500; i++) { const r = rnd(); let op;
    if (r < 0.15) { const m = pick(['Signal', 'Activity', 'Windows', 'Everything']); op = 'preset ' + m; const v = c.renderVals(); v.presetChips.filter(q => q.label === m)[0].pick(); }
    else if (r < 0.35) { const id = pick(arrs); op = 'arr ' + id; const v = c.renderVals(); const th = v.thumbs.filter(q => q.id === id || q.arr === id)[0]; if (th) th.pick(); else c._pickArr(id); }
    else if (r < 0.75) { const L = c._arrNow(); const sid = 's' + (1 + Math.floor(rnd() * ARRJ.arrangements[L.arr].n_slots)), p = pick(panels); op = 'assign ' + sid + ' ' + p; c.setState({ slotSel: sid }); const v = c.renderVals(); const it = v.panelList.filter(q => q.id === p)[0]; if (it) { it.pick();
      const ok = shape(p) !== 'wide' || ARRJ.arrangements[L.arr].wide_slots.indexOf(sid) >= 0; if (!ok && !it.dim) res.bench.viol.push(['not-dimmed', op]); if (!ok && !/needs a wide place/.test(it.tip || '')) res.bench.viol.push(['no-title', op, it.tip]); } }
    else if (r < 0.85) { op = 'mine'; const v = c.renderVals(); const ch = v.presetChips.filter(q => /My arrangement/.test(q.label))[0]; if (ch) ch.pick(); res.bench.mineChip = res.bench.mineChip || !!ch; res.bench.chipLabels = v.presetChips.map(q => q.label); }
    else if (r < 0.92) { op = 'clear'; const v = c.renderVals(); const ms = pick(v.miniSlots); if (ms.remove) ms.remove(); }
    else { op = 'reset'; c.renderVals().resetArr(); }
    res.bench.ops++; check('bench', c._arrNow(), op);
  }
  [[1440, 900], [1280, 800], [1100, 760]].forEach(([vw, vh]) => arrs.forEach(id => { const W = vw - 52 - 12, H = vh - 48 - 40 - 2 - 12;
    const A = ARRJ.arrangements[id]; const K = c._core().B.placeKeep(A, ['map', 'raster', 'stats', 'trace', 'probe', 'checks'], p => shape(p) === 'wide', ARRJ.wide_min); c.setState({ arr: id, slots: K.slots, preset: 'mine', mine: { arrangement: id, slots: K.slots } });
    const rs = c._arrRects(W, H); const bad = [];
    rs.forEach(r => { const y = r.y, h = r.h; if (y + h > H + 0.5) bad.push(['below-centre', r.slot || r.sid, y + h, H]); });
    for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) { const a = rs[i], b = rs[j]; if (a.x < b.x + b.w - 0.5 && b.x < a.x + a.w - 0.5 && a.y < b.y + b.h - 0.5 && b.y < a.y + a.h - 0.5) bad.push(['overlap', a.slot || a.sid, b.slot || b.sid]); }
    res.geo.push({ fr: 'bench', size: vw + 'x' + vh, id, bad, keys: rs[0] ? Object.keys(rs[0]) : [], rects: rs.map(r => [r.slot || r.sid, r.panel, Math.round(r.x), Math.round(r.y), Math.round(r.w), Math.round(r.h)]) }); }));
}
fs.writeFileSync('out/arr_test.json', JSON.stringify(res, null, 1));
console.log('wide_slots ok:', Object.values(res.wideSlotsJson).every(x => x.ok), Object.entries(res.wideSlotsJson).filter(([k, x]) => !x.ok).map(([k]) => k));
console.log('an ops', res.an.ops, 'viol', res.an.viol.length, JSON.stringify(res.an.viol.slice(0, 6)), 'mineChip', res.an.mineChip);
console.log('bench ops', res.bench.ops, 'viol', res.bench.viol.length, JSON.stringify(res.bench.viol.slice(0, 6)), 'mineChip', res.bench.mineChip, res.bench.chipLabels);
const gb = res.geo.filter(g => g.bad.length); console.log('geo cases', res.geo.length, 'with problems', gb.length, JSON.stringify(gb.slice(0, 5).map(g => [g.fr, g.size, g.id, g.bad.slice(0, 3)])));
