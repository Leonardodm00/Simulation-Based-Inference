// The probe picker (D-246 step 2c; D-244 point 6): ONE component, taken from the Processing layout (proc_layout.js:
// probeGeo, drawProbe, regionRows, selIds / allIds, PICK_ACTIONS, the popovers "picker" and "regions") and matched with
// Neuronal dynamics' copy ("THE PROBE PICKER"). A layout declares
//   probe: { electrodes: function (S) -> { rows, cols, list: [{ id, row, col }] }   (id: the electrode's number),
//            regions:    function (S) -> [{ members: [id, ...], name? }]            (subregion k = the k-th; [] before they exist),
//            status:     function (S) -> { <id>: <kind> }                           (optional; no outline colour without it),
//            kinds:      { <kind>: { name, color } }                                (color: a key of S.C: 'ok', 'flag', 'line', 'muted', 'accent3', ...),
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
  function draw(ctx, r, S) { var E = els(S), g = geo(r, E), cs = g.cs, C = S.C, reg = regionOf(S), hr = hovReg(S), st = P.status ? P.status(S) || {} : {}, hits = [];
    E.list.forEach(function (q) { var e = q.id, x = g.x0 + q.col * cs, y = g.y0 + q.row * cs, K = kindOf(st[e]), j = e in reg ? reg[e] : -1, sel = !!(S.sel || {})[eid(e)];
      ctx.save(); ctx.strokeStyle = K ? C[K.color] || C.line : C.line; ctx.lineWidth = 1.2; ctx.strokeRect(x + 1.5, y + 1.5, cs - 3, cs - 3); ctx.restore();
      if (sel) { ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5; ctx.strokeRect(x - 0.5, y - 0.5, cs + 1, cs + 1); ctx.restore(); }
      var on = hr !== null && j === hr, dim = hr !== null && !on, rad = j < 0 ? Math.max(1.1, cs * 0.08) : Math.max(1.6, cs * 0.168);
      ctx.save(); ctx.globalAlpha = dim ? 0.28 : 1; ctx.fillStyle = j < 0 ? C.muted : color(S, j); ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad, 0, 6.283185307); ctx.fill();
      if (on) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, rad + 2.2, 0, 6.283185307); ctx.stroke(); }
      ctx.restore();
      hits.push({ x0: x, y0: y, x1: x + cs, y1: y + cs, id: eid(e), text: 'electrode ' + e + (j >= 0 ? ' \u00b7 ' + (regs(S)[j].name || 'S' + (j + 1)) : '') + (K ? ' \u00b7 ' + K.name : '') + (sel ? ' \u00b7 selected' : '') }); });
    return hits; }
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
