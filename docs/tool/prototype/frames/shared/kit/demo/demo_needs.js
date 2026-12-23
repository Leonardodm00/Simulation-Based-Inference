// The demo with what the application's pages need of the kit (README (14), K-a to K-h), each once. Inlined after demo_layout.js
// by gen_demo.py into KitDemoNeeds.dc.html; no other frame has it. ASCII only.
var needsLayout0 = kitLayout;
kitLayout = function (kit) { var L = needsLayout0(kit), by = {}, bank = 'bank_2', said = null, cost = null, many = [];
  L.panels.forEach(function (p) { by[p.id] = p; }); L.steps.forEach(function (s) { by['s:' + s.id] = s; });
  for (var i = 1; i <= 34; i++) many.push({ v: 'r' + i, label: 'culture_' + (i < 10 ? '0' : '') + i, group: i <= 12 ? 'Batch A' : i <= 25 ? 'Batch B' : 'Batch C', dis: i === 5, title: i === 5 ? 'culture_05: its embedding has not run' : '' });
  // K-a: in "more" (options may be a function), the same value on a card, and a short list of the card's own
  by.hist.more = (by.hist.more || []).concat([{ id: 'other', name: 'Compare with', list: true, options: function () { return many; }, default: 'r2' }]);
  L.cards = (L.cards || []).concat([{ id: 'held', title: 'Held-out simulations', explain: { plain: 'Where the simulations the checks use come from.' }, rows: function () { return [{ more: 'hist.other' },
    { id: 'bank', name: 'Bank', list: true, options: ['bank_1', 'bank_2', 'bank_3'].map(function (b) { return { v: b, label: 'cortical_' + b }; }), value: bank, set: function (v) { bank = v; kit.setParam('bins', kit.state().params.bins); } },
    // K-e
    { buttons: [{ id: 'load', label: 'Load the evaluation', do: function (k) { said = 'load'; k.setView('hist', 'other', 'r3'); } }, { id: 'compute', label: 'Compute from simulations', dis: function (S) { return !S.results.summaries; }, title: 'Needs Summaries' }] },
    { name: 'Last action', text: said || 'none' }]; } }]);
  // K-b: live data on their way (over the last picture), and a panel that has nothing yet for a reason outside this layout
  by.hist.more.push({ id: 'live', name: 'The picture\u2019s data', options: [{ v: 'here', label: 'Here' }, { v: 'way', label: 'On their way' }], default: 'here' });
  by.hist.pending = function (S) { return S.view.live === 'way' ? { wait: 'The voltage of this window is being read.' } : null; };
  by.rate.pending = function (S) { return S.params.smooth > 5 ? { none: 'Run Detection and Subregions in Processing first.', link: { label: 'Processing', href: 'Processing.dc.html' } } : null; };
  // K-c: a step no run can start; its panel is `probe2`
  by['s:predictive'].unavailable = 'The predictive check comes with the simulator, which is not built yet.';
  L.panels.push({ id: 'ppc', title: 'Predictive check', shape: 'free', step: 'predictive', draw: function () { return []; }, info: { what: { plain: 'Whether simulations from the posterior look like the recording.' }, read: ['A recording outside the band is not explained by the model.'] } });
  L.presets.push({ id: 'needs', title: 'Needs', arrangement: 'side2-two', slots: { s1: 'hist', s2: 'corr', s3: 'ppc', s4: 'rate' } });
  // K-d: a quantity under a step, asked for by its button
  by['s:embedding'].line = function () { return cost === 'asked' ? { busy: true, buttons: [{ id: 'cost', label: 'Estimate' }] } : { text: cost ? 'About ' + cost : 'Expected time: not asked', buttons: [{ id: 'cost', label: 'Estimate', do: function (k) { cost = 'asked'; setTimeout(function () { cost = '4 min on this computer'; k.setView('hist', 'live', k.state().views.hist.live); }, 900); k.setView('hist', 'live', k.state().views.hist.live); } }] }; };
  // K-f: a pair whose correlation is not defined
  var comp = by['s:summaries'].compute; by['s:summaries'].compute = function () { var r = comp.apply(this, arguments); r.corr = r.corr.map(function (a) { return a.slice(); }); r.corr[0][3] = r.corr[3][0] = NaN; r.corr[2][5] = r.corr[5][2] = null; return r; };
  // K-g
  L.stepGroups[0].note = 'of this recording'; L.stepGroups[1].note = function (S0) { return 'of the node: well ' + S0.subject; };
  // K-h: a layout without a model: the matrix's names are then the page's own
  var names = L.model.parameters.map(function (q) { return q.name; }); L.model = null;
  [[by.corr, 'draw', 2], [by.corr, 'status', 0], [by.corr.info, 'result', 0]].forEach(function (q) { var f = q[0][q[1]]; if (f) q[0][q[1]] = function () { var a = [].slice.call(arguments); a[q[2]] = Object.assign({}, a[q[2]], { pname: function (i) { return names[i]; } }); return f.apply(this, a); }; });
  // (15) an option that is off with its reason; a step that fails when its run cannot be made (Bins at 15)
  L.params.filter(function (q) { return q.id === 'bins'; })[0].options[2] = { v: 60, label: '60', dis: true, title: 'This recording has too few intervals' };
  by['s:embedding'].short = 'Conditional correlations';   // 24 characters, the longest short name
  Object.defineProperty(by['s:embedding'], 'run', { configurable: true, get: function () { return kit.state().params.bins !== 15 ? undefined : function () { return Promise.reject({ name: 'Too few bins', line: '15 bins hold no structure to embed', what: 'Choose 30 bins.' }); }; } });
  return L; };
