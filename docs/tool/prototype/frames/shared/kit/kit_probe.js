// The probe picker (D-246 step 2c; D-244 point 6): ONE component, taken from the Processing layout (proc_layout.js:
// probeGeo, drawProbe, regionRows, selIds / allIds, PICK_ACTIONS, the popovers "picker" and "regions") and matched with
// Neuronal dynamics' copy ("THE PROBE PICKER"). A layout declares
//   probe: { electrodes: function (S) -> { rows, cols, list: [{ id, row, col }] }   (id: the electrode's number),
//            regions:    function (S) -> [{ members: [id, ...], name? }]            (subregion k = the k-th; [] before they exist),
//            status:     function (S) -> { <id>: <kind> }                           (optional; no outline colour without it),
//            kinds:      { <kind>: { name, color } }                                (color: a key of S.C: 'ok', 'flag', 'line', 'muted', 'accent3', ...;
//                          dim (optional): true, or an opacity: the electrode's dot and value are drawn that faint, its outline as before),
//            actions:    [{ id, label, title, dis(S), do(kit) }]                    (the layout's own, after All, Clear, Invert),
//            count:      function (S) -> text                                       (optional; the picker's first line),
//            panels:     [<panel id>, ...] }                                        (the panels that carry the tool "Choose electrodes")
// and the kit adds, for that layout: the tool on the named panels (with the picker and the regions as their companions),
// the popovers "picker" (the count, the probe, the actions; its own tool "Regions") and "regions" (one row per subregion:
// hover rings its electrodes, click selects them; the count of electrodes in no subregion). The selection is the kit's ONE
// selection (ids 'e<id>'), shared by every panel and popover of the layout. Picking: click sets, Shift+click toggles,
// Alt+click removes; a dragged rectangle the same (the kit's `selects`). A layout may draw the probe in a panel of its own
// with kit.probe().draw (that panel declares `selects: true`). Colours: the status outline in its kind's colour, the
// selected ones with the thicker ink square, subregion k's electrodes a dot in S.C.subregion(k) (U10), one in no subregion
// the small muted dot; a hovered subregion ('r<k>', its row in the list) rings its dots in ink and dims the others.
// ASCII only.
function kitProbe(P) {
  var eid = function (e) { return 'e' + e; }, idOf = function (s) { return +String(s).slice(1); };
  function els(S) { var E = P.electrodes(S) || {}; return { rows: E.rows || 1, cols: E.cols || 1, list: E.list || [] }; }
  function regs(S) { return (P.regions ? P.regions(S) : null) || []; }
  function regionOf(S) { var out = {}; regs(S).forEach(function (g, j) { g.members.forEach(function (e) { out[e] = j; }); }); return out; }
  function color(S, j) { var C = S.C; return C.subregion ? C.subregion(j + 1) : C.cat(9)[j % 9]; }
  function hovReg(S) { var h = S.hov; return typeof h === 'string' && /^r\d+$/.test(h) ? +h.slice(1) - 1 : null; }
  function geo(r, E) { var cs = Math.max(4, Math.floor(Math.min((r.w - 8) / E.cols, (r.h - 8) / E.rows))); return { cs: cs, x0: r.x + Math.floor((r.w - cs * E.cols) / 2), y0: r.y + Math.floor((r.h - cs * E.rows) / 2) }; }
  function selIds(S) { return Object.keys(S.sel || {}).filter(function (k) { return /^e\d+$/.test(k) && S.sel[k]; }); }
  function allIds(S) { return els(S).list.map(function (q) { return eid(q.id); }); }
  function kindOf(k) { return (P.kinds || {})[k] || null; }
  // the probe: every electrode a cell; returns one hit per electrode (the kit's tooltips, picking and rectangle)
  // o.values (README (16)): {v: {id: number or null}, name, unit, dec}: each cell in its value's colour on the sequential ramp, the
  // colour bar beside the probe, the value in the hover text; an electrode without a value has an empty cell
  function draw(ctx, r, S, o) { var VV = o && o.values && o.values.v ? o.values : null, R0 = VV ? range(VV.v) : null; if (!R0) VV = null; var E = els(S), g = geo(VV ? { x: r.x, y: r.y, w: r.w - 70, h: r.h } : r, E), cs = g.cs, C = S.C, reg = regionOf(S), hr = hovReg(S), st = P.status ? P.status(S) || {} : {}, hits = [];
    E.list.forEach(function (q) { var e = q.id, x = g.x0 + q.col * cs, y = g.y0 + q.row * cs, K = kindOf(st[e]), j = e in reg ? reg[e] : -1, sel = !!(S.sel || {})[eid(e)], val = VV ? VV.v[e] : null;
      if (val !== null && val !== undefined && isFinite(val)) { ctx.save(); if (K && K.dim) ctx.globalAlpha = K.dim === true ? 0.28 : +K.dim; ctx.fillStyle = C.seq((val - R0[0]) / (R0[1] - R0[0])); ctx.fillRect(x + 2.5, y + 2.5, cs - 5, cs - 5); ctx.restore(); }
      ctx.save(); ctx.strokeStyle = K ? C[K.color] || C.line : C.line; ctx.lineWidth = 1.2; ctx.strokeRect(x + 1.5, y + 1.5, cs - 3, cs - 3); ctx.restore();
      if (sel) { ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5; ctx.strokeRect(x - 0.5, y - 0.5, cs + 1, cs + 1); ctx.restore(); }
      var on = hr !== null && j === hr, dim = hr !== null && !on, faint = K && K.dim ? (K.dim === true ? 0.28 : +K.dim) : 1, rad = j < 0 ? Math.max(1.1, cs * 0.08) : Math.max(1.6, cs * 0.168);
      ctx.save(); ctx.globalAlpha = dim ? Math.min(0.28, faint) : on ? 1 : faint; ctx.fillStyle = j < 0 ? C.muted : color(S, j); ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad, 0, 6.283185307); ctx.fill(); if (VV && j >= 0) { ctx.strokeStyle = C.surface; ctx.lineWidth = 1; ctx.stroke(); }
      if (on) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad + 2.2, 0, 6.283185307); ctx.stroke(); }
      ctx.restore();
      hits.push({ x0: x, y0: y, x1: x + cs, y1: y + cs, id: eid(e), text: 'electrode ' + e + (j >= 0 ? ' \u00b7 ' + (regs(S)[j].name || 'S' + (j + 1)) : '') + (K ? ' \u00b7 ' + K.name : '') + (val !== null && val !== undefined && isFinite(val) ? ' \u00b7 ' + num(val, VV.dec) + (VV.unit ? ' ' + VV.unit : '') : '') + (sel ? ' \u00b7 selected' : '') }); });
    if (VV) bar(ctx, g.x0 + g.cs * E.cols + 14, g.y0 + 18, Math.max(40, Math.min(g.cs * E.rows - 24, 180)), r, S, VV, R0);
    return hits; }
  function num(v, dec) { return kitDraw().fmtx.num(v, dec === undefined ? 2 : dec); }
  function range(v) { var lo = Infinity, hi = -Infinity; Object.keys(v).forEach(function (e) { if (v[e] !== null && isFinite(v[e])) { lo = Math.min(lo, v[e]); hi = Math.max(hi, v[e]); } }); return lo === Infinity ? null : [lo, hi > lo ? hi : lo + 1]; }
  function bar(ctx, bx, by, bh, r, S, VV, R0) { var D = kitDraw(), C = S.C, n = 40, i, tk = D.ticks(R0[0], R0[1], 3), said = [], last = -1e9, nm = VV.name + (VV.unit ? ', ' + VV.unit : '');
    for (i = 0; i < n; i++) { ctx.fillStyle = C.seq(1 - (i + 0.5) / n); ctx.fillRect(bx, by + i * bh / n, 10, bh / n + 0.5); }
    ctx.fillStyle = C.muted; ctx.font = D.mono(10); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    tk.slice().reverse().forEach(function (v) { var y = by + (R0[1] - v) / (R0[1] - R0[0]) * bh; if (y < by - 1 || y > by + bh + 1 || y - last < 12) return; ctx.fillText(D.fmt(v, tk), bx + 14, y); said.push(D.fmt(v, tk)); last = y; });
    ctx.font = D.font(S, 10.5); ctx.textBaseline = 'alphabetic'; ctx.fillText(nm, Math.min(bx - 2, r.x + r.w - ctx.measureText(nm).width - 4), by - 6);
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: null, y: { name: VV.name, unit: VV.unit || '', ticks: said, line: true, colourBar: true } }); }
  function regionRows(S) { return regs(S).map(function (g, j) { return { id: 'r' + (j + 1), color: color(S, j), name: g.name || 'S' + (j + 1), value: String(g.members.length), hoverId: 'r' + (j + 1), selectIds: g.members.map(eid) }; }); }
  function noRegion(S) { var reg = regionOf(S); return els(S).list.filter(function (q) { return !(q.id in reg); }).length; }
  // the status legend of a probe panel: the kinds present (with their counts)
  function legend(S) { if (!P.status) return []; var st = P.status(S) || {}, n = {}; Object.keys(st).forEach(function (e) { n[st[e]] = (n[st[e]] || 0) + 1; });
    return Object.keys(P.kinds || {}).filter(function (k) { return n[k]; }).map(function (k) { return { name: n[k] + ' ' + P.kinds[k].name, color: S.C[P.kinds[k].color] || S.C.line, form: 'line' }; }); }
  var ACTIONS = [
    { id: 'all', label: 'All', do: function (k) { k.select(allIds(k.state()), 'set'); } },
    { id: 'clear', label: 'Clear', dis: function (S) { return !selIds(S).length; }, do: function (k) { k.select(selIds(k.state()), 'remove'); } },
    { id: 'invert', label: 'Invert', do: function (k) { var S = k.state(), cur = selIds(S); k.select(allIds(S).filter(function (q) { return cur.indexOf(q) < 0; }), 'set'); } }].concat(P.actions || []);
  var TOOL = { id: 'pick', icon: 'probe', label: 'Choose electrodes', opens: 'picker' };
  var POPOVERS = [
    { id: 'picker', title: P.title || 'Electrodes', width: 212, kitProbe: true, tools: [{ id: 'regions', icon: 'regions', label: 'Regions', opens: 'regions' }],
      blocks: [{ kind: 'text', text: function (S) { return P.count ? P.count(S) : selIds(S).length + ' of ' + els(S).list.length + ' electrodes'; } },
        { kind: 'canvas', height: function (S, w) { return Math.min(188, w); }, selects: true, draw: draw },
        { kind: 'actions', buttons: ACTIONS }] },
    { id: 'regions', title: 'Regions', width: 176, kitProbe: true,
      blocks: [{ kind: 'list', rows: regionRows },
        { kind: 'text', text: function (S) { return regs(S).length ? noRegion(S) + ' in no subregion' : 'No subregions yet'; } }] }];
  return { eid: eid, idOf: idOf, draw: draw, geo: geo, regionOf: regionOf, regionRows: regionRows, selIds: selIds, allIds: allIds, legend: legend, actions: ACTIONS, tool: TOOL, popovers: POPOVERS, companions: ['picker', 'regions'], panels: P.panels || [] };
}
// the kit's side: a layout's `probe` merged into the layout (kit_core.js _L calls it): the popovers (unless the layout
// defines its own of the same id), the tool and the companions on the named panels
function kitProbeMerge(LY) { if (!LY || !LY.probe) return null; var PB = kitProbe(LY.probe), have = {};
  LY.popovers = LY.popovers || []; LY.popovers.forEach(function (q) { have[q.id] = true; }); PB.popovers.forEach(function (q) { if (!have[q.id]) LY.popovers.push(q); });
  LY.panels.forEach(function (p) { if (PB.panels.indexOf(p.id) < 0) return; p.tools = p.tools || []; if (!p.tools.some(function (t) { return t.opens === 'picker'; })) p.tools.unshift(PB.tool);
    if (!p.companions) p.companions = PB.companions.slice(); });
  return PB; }
if (typeof module !== 'undefined') module.exports = { kitProbe: kitProbe, kitProbeMerge: kitProbeMerge };
