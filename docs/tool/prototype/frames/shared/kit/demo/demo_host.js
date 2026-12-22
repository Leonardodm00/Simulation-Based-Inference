// The demo with a HOST (README (13)): a stand-in for the application's kit_host.js, with timers in place of a server, so that the
// seam H1 to H13 can be seen in a browser (render/sc_host.json). Inlined after demo_layout.js by gen_demo.py into
// KitDemoHost.dc.html; no other frame has it. What it does: it opens the page with a saved result (H1, H8), refuses an upper rate
// above 15 Hz (H2), answers "done" for the saved step (H3), gives a row an open end and another a none_at (H4), writes a job and
// loads results (H5), counts what it is told (H7) and needs 1.2 s to stop a cancelled step (H9). ASCII only.
var KIT_HOST = (function () {
  var kit = null, files = {}, told = [], saved = { smooth: 2 }, stored = { 'demo.rate.smoothing_s': 2, 'demo.rate.band_level': 0.95 };
  function later(ms, fn) { return new Promise(function (ok, no) { setTimeout(function () { try { ok(fn ? fn() : undefined); } catch (e) { no(e); } }, ms); }); }
  var L0 = null; function keyOf(id) { return L0.params.filter(function (q) { return q.id === id; })[0].key; }
  function refuse(name, line) { var e = new Error(line); e.name = name; e.line = line; e.what = line; throw e; }
  var H = { cancelLine: '', told: told, stored: stored, routeLines: { local: 'the steps run on this computer, through the project\u2019s server; the results appear as each step ends.' },
    initial: function () { return { params: saved, layer: 'standard', pal: 'forest', view: { preset: 'overview' } }; },
    setParam: function (id, v) { return later(250, function () { if (id === 'upper' && v > 15) refuse('Out of range', 'This recording\u2019s fastest electrode fires at 15 Hz: ' + v + ' Hz would leave none out.'); saved[id] = v; stored[keyOf(id)] = v; }); },
    reset: function (ids) { return later(250, function () { ids.forEach(function (id) { delete saved[id]; delete stored[keyOf(id)]; }); kit.patch({}); }); },
    // another tab's run of a step (H10), as the page's console or the scenario starts it: ticks for 2.4 s, then its result
    other: function (step) { var n = 0, sub = L0.topbar.subject.default, t = setInterval(function () { n++; if (n > 12) { clearInterval(t); return; } kit.patch({ running: { step: step, subject: sub, frac: n / 12, note: step + ': ' + n + ' of 12', elapsed: n * 0.2, cancel: function () { clearInterval(t); H.cancelLine = ''; } } }); }, 200); },
    state: function (step) { return files[step] || null; },
    openEnd: function (row) { return row.id === 'span_end' ? 'up to the recording\u2019s end' : 'no upper limit'; },
    changed: function (k, v) { told.push([k, v]); },
    writeJob: function (steps) { return later(700, function () { return { text: '#!/bin/bash\n#PBS -N demo\npython3 -m sbitool demo --steps ' + steps.join(','), folder: '/home/you/sbi-projects/cortical/jobs/demo_0001', id: 'demo_0001' }; }); },
    loadResults: function () { return later(700, function () { refuse('No results in this folder', 'plan.json names 2 steps and none has a result yet.'); }); } };
  // what build_pages.py does with KIT_HOST.layout: the frame's layout with the host's rows and runs
  var layout0 = kitLayout;
  kitLayout = function (k) { kit = k; var L = L0 = layout0(k);
    L.params.push({ id: 'upper', name: 'Upper rate threshold', unit: 'Hz', kind: 'float', range: [0.5, 20], step: 0.5, default: 0, none_at: 0, key: 'demo.probe.upper_rate_hz', explain: { plain: 'Electrodes faster than this are left out; none: no upper limit.' } },
      { id: 'span_end', name: 'End of the span', unit: 's', kind: 'float', range: [0, null], step: 0.5, default: null, key: 'demo.span.end_s', explain: { plain: 'Where the analysed part of the recording ends.' } });
    L.steps[0].params = L.steps[0].params.concat(['upper', 'span_end']); L.panels.forEach(function (p) { if (p.id === 'rate') p.params = (p.params || []).concat(['upper', 'span_end']); });
    L.steps.forEach(function (s) { var compute = s.compute; delete s.compute; s.run = function (ctx) { return new Promise(function (ok) { var n = 0, stop = false, t = setInterval(function () { n++; if (stop) { if (n > 12) { clearInterval(t); H.cancelLine = ''; kit.patch({}); } return; }
      ctx.progress(n / 10, s.name + ': ' + n + ' of 10'); if (n >= 10) { clearInterval(t); files[s.id] = null; ok(compute(ctx.params, ctx.data, ctx.results, ctx.example, ctx.subject)); } }, 200);
      ctx.onCancel(function () { stop = true; n = 6; H.cancelLine = 'The step ends its current electrode, then stops.'; }); }); }; });
    // a saved result: known to the files at once, in the page after 900 ms (H3, H8)
    var P = {}; L.params.forEach(function (q) { P[q.id] = saved[q.id] !== undefined ? saved[q.id] : q.default; }); files.summaries = { state: 'done', reasons: [] };
    var sub = L.topbar.subject.default, first = layout0(k).steps[0].compute; setTimeout(function () { var R = {}, W = {}; R[sub] = { summaries: first(P, k.data, {}, null, sub) }; W[sub] = { summaries: { params: P, route: 'local' } }; k.patch({ results: R, ran: W }); }, 900);
    return L; };
  return H; })();
if (typeof module !== 'undefined') module.exports = { KIT_HOST: KIT_HOST };
