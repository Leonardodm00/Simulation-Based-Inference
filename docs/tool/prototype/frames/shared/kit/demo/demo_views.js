// The demo with two views, Settings and Results (README (16)): `views`, a tool that declares the setting it changes, one that is
// only proposed. Inlined after demo_layout.js by gen_demo.py into KitDemoViews.dc.html; no other frame has it. ASCII only.
var viewsLayout0 = kitLayout;
kitLayout = function (kit) { var L = viewsLayout0(kit), by = {};
  L.panels.forEach(function (p) { by[p.id] = p; });
  L.views = { stages: [
    { id: 'prep', name: 'Preprocessing', steps: ['summaries'], intro: 'Summarises the recording: the intervals between its events, and their rate over time.', check: 'tools', next: 'an',
      guide: 'Look at the probe and the event rate.' },
    { id: 'an', name: 'Analysis', steps: ['embedding', 'predictive'], intro: 'Places every window in a space of a few dimensions, and checks the model against the recording.', check: 'space', next: null }] };
  var act = L.probe.actions[0]; act.sets = 'excluded'; act.then = 'The electrodes left are used by the next run of Preprocessing.';
  by.probe.tools = [{ id: 'exclude', sets: 'excluded', label: 'Exclude the selected', title: act.title, dis: act.dis, do: act.do, then: act.then },
    { id: 'drop', proposed: true, label: 'Drop the subregion', title: 'Proposed: no step reads such a setting yet' }];
  // a card of one panel, and a navigator only where no other panel has one (README (19))
  L.cards.push({ id: 'probecard', title: 'Probe', panel: 'probe', explain: { plain: 'What the probe shows; this card stands only beside the probe.', formal: 'Shown while the panel "probe" is placed.' }, rows: function (S) { return [{ name: 'Electrodes selected', text: String(Object.keys(S.sel).filter(function (k) { return /^e\d/.test(k); }).length) }]; } }); by.rate.nav = 'alone';
  L.tourDo.runPrep = function (k, c) { c._runStage('prep'); };
  return L; };
