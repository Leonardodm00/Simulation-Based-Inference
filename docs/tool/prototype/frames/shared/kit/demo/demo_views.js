// The demo with two views, Settings and Results (README (16)): `views`, a tool that declares the setting it changes, one that is
// only proposed. Inlined after demo_layout.js by gen_demo.py into KitDemoViews.dc.html; no other frame has it. ASCII only.
var viewsLayout0 = kitLayout;
kitLayout = function (kit) { var L = viewsLayout0(kit), by = {};
  L.panels.forEach(function (p) { by[p.id] = p; });
  L.views = { stages: [
    { id: 'prep', name: 'Preprocessing', steps: ['summaries'], intro: 'Summarises the recording: the intervals between its events, and their rate over time.', check: 'tools', next: 'an',
      guide: 'Look at the probe and at the event rate. Exclude the electrodes that should not enter the analysis, then run the analysis.' },
    { id: 'an', name: 'Analysis', steps: ['embedding', 'predictive'], intro: 'Places every window in a space of a few dimensions, and checks the model against the recording.', check: 'space', next: null }] };
  var act = L.probe.actions[0]; act.sets = 'excluded'; act.then = 'The electrodes left are used by the next run of Preprocessing.';
  by.probe.tools = [{ id: 'exclude', sets: 'excluded', label: 'Exclude the selected', title: act.title, dis: act.dis, do: act.do, then: act.then },
    { id: 'drop', proposed: true, label: 'Drop the subregion', title: 'Proposed: no step reads such a setting yet' }];
  L.tourDo.runPrep = function (k, c) { c._runStage('prep'); };
  return L; };
