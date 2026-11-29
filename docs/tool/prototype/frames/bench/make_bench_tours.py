"""Writes the workbench's tours (tours/bench.tours.json, the format of shared/tour_rt.js) and its written tutorial
(tours/bench.md, ASCII). What the tours say about the synthetic data is read in:
  hpc/pipeline/projects/synth/synth.json  synthetic.builder: provider "bench", fs 100.0, T_win 180.0, n_neurons 100;
  hpc/pipeline/stages/synthetic.py  expect(): W = int(round(T_win * fs)) = 18000;
  hpc/joint/stage1/build_latent_bank.py  build_sidecar(w_size = 1.0 / spec.fs, T_win, W, latent_spec = spec.to_dict());
  hpc/joint/stage1/latent_sbi_simulator.py  LatentSpec.to_dict: no n_e (n_neurons instead);
  hpc/joint/stage1/bench_burst_provider.py  gaussian_window 0.04 s, which no sidecar records.
The synthetic project has no raw voltage, no spike detection, no electrodes or regions: the workbench shows its
illustrative recordings with the synthetic bank's values, and the tours say so."""
import json

NAMES = json.load(open('/home/claude/work/proto/shared/names.json', encoding='utf8'))
SYN = NAMES['presets']['synth']
OUT_JSON = '/home/claude/work/proto/tours/bench.tours.json'
OUT_MD = '/home/claude/work/proto/tours/bench.md'


def T(g, s, e, a):
    return {'guided': g, 'standard': s, 'expert': e, 'author': a}


def step(target, title, text, action=None, expect=None):
    d = {'target': target, 'title': title, 'text': text}
    if action:
        d['action'] = action
    if expect:
        d['expect'] = expect
    return d


SYN_WHAT = ('The ' + SYN + ' are the synthetic project\'s simulated cultures: a simulator of 100 neurons draws their spikes from known '
            'parameters, so the true parameters are known. Its simulated bank records a bin width of 0.01 s, windows of W = 18000 bins and '
            'T_win = 180 s, and no number of electrodes.')
NO_RAW = ('The synthetic data have no raw voltage, no spike detection, no electrodes and no regions: the recordings shown are illustrative, '
          'made in the page from a seed, and are cut with the synthetic bank\'s values.')
TOURS = []
TOURS.append({'id': 'glance', 'title': 'The workbench at a glance', 'about': 'the three panels, the live views and the strip at the bottom', 'minutes': 3, 'steps': [
    step('centre', 'Start', T('The tour sets the page up on the ' + SYN + ' with a loaded model.', SYN_WHAT, 'The values are the bank\'s: bin 0.01 s, smoothing 0.04 s, W 18000.', 'Nothing is editable with a loaded model.'), 'startStandard', 'standardReady'),
    step('centre', 'The live views', T('The middle shows a short part of one recording, step by step: raw voltage, spikes, counts, smoothed trace.', 'The views share one time axis and are redrawn whenever a value changes.', NO_RAW, 'Each view is computed on the preview span only.')),
    step('dot-legend', 'Spikes as dots', T('Every detected spike is a dot on the trace, at its time and its voltage.', 'Zoomed out, one dot per pixel column.', 'The dots are the peaks of the SpikeInterface rule on the processed voltage.', 'The dashed line is the threshold.')),
    step('tzoom', 'Zoom with the wheel', T('Zoom in: the mouse wheel over any view zooms around the pointer, or use + and -.', 'All the views share one time window.', 'Drag or Shift and wheel to move; double click or Fit to see the whole span.', 'Keys + - 0 and the arrows on a focused view.'), 'zx5', 'zx5'),
    step('tzoom', 'Fit', T('Press Fit: the whole span again.', 'The window is shown beside the buttons.', 'Limits: 5 ms on raw voltage, the span at most.', 'A view choice.'), 'fit', 'fitted'),
    step('left', 'The source panel', T('On the left you choose the recording and the part of it to look at.', 'The simulated data, the folder, the recording, the kind of source, the span.', 'The rates and the regions always come from the whole recording.', 'One recording at a time.')),
    step('right', 'The settings panel', T('On the right are the settings, in the order they act.', 'Raw signal, detection, electrodes, regions, bin width, smoothing, window.', 'The code\'s key is shown under each name in this layer.', 'Editable only while a model is prepared, in the author layer.')),
    step('compliance', 'The strip at the bottom', T('The strip says whether the values fit the simulated data.', 'Checks made by the code apart from checks proposed here.', 'The code compares the bin width and the electrodes per region with the bank.', 'Then the configuration and Apply.')),
    step('left-handle', 'Hide the source panel', T('Hide the left panel with its handle.', 'The views take the room.', 'The handle stays on the edge.', 'Every side panel can be hidden.'), 'hideLeft', 'leftHidden'),
    step('left-handle', 'Show it again', T('Show the left panel again.', 'It comes back as it was.', 'Its choices are kept.', 'Same for the right panel.'), 'showLeft', 'leftShown'),
    step('right-handle', 'Hide the settings', T('Hide the right panel.', 'The views widen.', 'They are redrawn at the new width.', 'The values are unchanged.'), 'hideRight', 'rightHidden'),
    step('right-handle', 'Show the settings', T('Show the right panel again.', 'Back to the three panels.', 'Nothing was recomputed.', 'The layout is a view choice only.'), 'showRight', 'rightShown')],
    'detail': 'The centre draws four views of the preview span on one time axis. With a raw recording the raw voltage is on top; with spike trains it is absent. The left and right panels hide with the handles on their edges.'})
TOURS.append({'id': 'source', 'title': 'Choose the recording and the span', 'about': 'the simulated data, the folder, one recording, the kind of source, the preview span', 'minutes': 3, 'steps': [
    step('bank', 'The simulated data', T('Start from the ' + SYN + '.', SYN_WHAT, 'An illustrative bank (labelled) records n_e = 9 and a 0.02 s bin.', 'The bank sets the values the compliance is checked against.'), 'startStandard', 'standardReady'),
    step('folder', 'The recordings folder', T('The tool lists the recordings it finds in the folder.', 'The recordings are not loaded: one is read when you open it.', 'The folder and its recordings are illustrative here.', 'The path is the one the configuration will name.')),
    step('recordings', 'Pick a recording', T('Choose the third recording.', 'Its views are computed again on its own signal.', 'Each recording has its own seed and length.', 'The values stay one set for all recordings.'), 'pickRec3', 'rec3'),
    step('kind', 'Spike trains', T('Choose spike trains as the source.', 'The raw view and the detection settings disappear.', 'A sorting is used as it is: no detection is applied.', 'The configuration then writes detection: null.'), 'kindTrains', 'kindTrains'),
    step('kind', 'Back to raw', T('Choose the raw recording again.', 'The raw voltage view returns on top.', 'Spikes are found in it with the detection settings.', 'Today the code detects on the recording as given.'), 'kindRaw', 'kindRaw'),
    step('fs', 'The sampling rate', T('The recording\'s own sampling rate.', 'It turns sample numbers into times.', 'It is read from the recording, not set here.', 'A recording at another rate is refused by a model.')),
    step('span', 'A longer span', T('Choose a span of 20 s.', 'All the views now show 20 s.', 'Raw voltage up to 30 s; spike trains up to 300 s.', 'Detection is the cost of a raw span.'), 'span20', 'span20'),
    step('overview', 'Move the span', T('Click the strip, or move the span forward.', 'The shaded part is the span shown.', 'The strip is the whole recording, computed once and saved.', 'It never changes the values.'), 'spanLater', 'spanLater'),
    step('cache', 'Where results are saved', T('Results are saved in a folder beside the recordings.', 'One sub-folder per recording, each result with its manifest.', 'Proposed layout: read back only when the manifest matches.', 'Nothing is saved by the code today.'))],
    'detail': 'The left panel names the simulated bank, the recordings folder and one recording, the kind of source and the preview span. The span is chosen on a strip of the whole recording; the preview never changes how the whole recording is cut.'})
TOURS.append({'id': 'expand', 'title': 'Expand a view and choose electrodes', 'about': 'a view on the whole layout, every electrode stacked, the probe to choose some, returning', 'minutes': 4, 'steps': [
    step('view-raw', 'Start', T('The tour starts on the ' + SYN + ' with a loaded model.', 'A raw recording, the four views.', NO_RAW, 'Nothing is editable.'), 'startStandard', 'standardReady'),
    step('expand', 'The Expand button', T('Each view has an Expand button; a click on the view does the same.', 'A drag on a view moves in time instead.', 'A double click fits the time window.', 'Enter on a focused view expands it.')),
    step('workspace', 'Expand the raw voltage', T('Press Expand, or click the view: it takes the whole page.', 'The side panels and the bottom strip give way.', 'Only the expanded view is drawn and computed.', 'The values are unchanged.'), 'expandRaw', 'zoomRaw'),
    step('zoom', 'The whole page', T('The raw voltage now fills the page.', 'The panels and the strip at the bottom are out of the way.', 'The other views are neither drawn nor computed meanwhile.', 'Your values are unchanged.')),
    step('cap', 'How many rows', T('How many electrodes are chosen and how many rows are drawn.', 'At most 41 rows are drawn at once.', 'Only the rows in view are drawn and detected.', 'Scroll for the rest.')),
    step('stack', 'Every electrode, stacked', T('All the electrodes of the recording, one row each, on the same time axis.', 'Each row has its threshold line and its peaks.', 'Only the rows in view are drawn and detected; scrolling reaches all.', 'At most 41 rows are drawn at a time.')),
    step('stack', 'Scroll down', T('Scroll the stack down.', 'The rows below are detected as they come into view.', 'Each electrode is computed once per set of values, then kept.', 'With a reference, its probe row is processed together.'), 'scrollDown', 'scrolled'),
    step('hover', 'Which electrode', T('Point at a row: its electrode and its place on the probe are shown here.', 'Row and column, and the position in micrometres.', 'From the grid and the pitch.', 'A view aid.')),
    step('row-height', 'Taller rows', T('Make the rows 48 px tall.', 'Fewer rows per screen, more detail per row.', 'A view choice only.', 'The detection is unchanged.'), 'rowH48', 'rowH48'),
    step('pick-mode', 'Some electrodes', T('Choose Some: a probe appears beside the stack.', 'The probe is only for choosing electrodes.', 'The stack shows exactly the chosen ones, in probe order.', 'It changes nothing that enters the regions.'), 'pickSome', 'pickSome'),
    step('probe', 'A rectangle on the probe', T('Drag a rectangle on the probe, or let the tour choose one.', 'Click toggles one electrode; Shift and click chooses a rectangle from the last one.', 'Arrow keys and Space work too.', 'The marks are the data inspector\'s: ring, triangle, cross.'), 'pickRect', 'pickRect'),
    step('probe-ops', 'This region', T('Press This region.', 'Exactly the region\'s electrodes are chosen.', 'All, None and Invert are beside it.', 'The region shown is dotted on the probe.'), 'pickRegion', 'pickRegion'),
    step('probe-ops', 'Invert', T('Press Invert.', 'Every electrode but the region\'s.', 'In probe order.', 'Still a view choice.'), 'pickInvert', 'pickInvert'),
    step('probe-legend', 'The marks', T('Below the lower threshold: a dashed ring. Above the upper one: a triangle.', 'Shape and colour, as in the data inspector.', 'The workbench has no exclusion by hand: none are crossed.', 'The upper threshold is proposed.')),
    step('tzoom-z', 'Zoom in time', T('Zoom in five times: the mouse wheel over the stack does the same, around the pointer.', 'Shift and wheel, or a drag, moves in time; a double click fits.', 'One wheel notch is a factor 1.25; the window stays inside the span, at least 5 ms.', 'Nothing is recomputed: a view choice.'), 'zx5', 'zx5'),
    step('drawer-toggle', 'The settings drawer', T('Open the settings drawer.', 'The settings stay at hand while expanded.', 'Their effect shows live in the stack.', 'Editable in the author layer, preparing.'), 'drawerOn', 'drawerOn'),
    step('drawer', 'Settings while expanded', T('The settings, compact, beside the expanded view.', 'Change one and watch the stack follow.', 'The same settings as the right panel.', 'Same read-only rule.')),
    step('zoom-back', 'The way back', T('Back to all views is at the top left; Escape does the same.', 'The page returns as it was before.', 'Nothing is recomputed that was kept.', 'The electrode choice is kept.')),
    step('workspace', 'Back to all views', T('Press Back to all views at the top left, or Escape.', 'The page returns as it was.', 'The electrode choice is kept for next time.', 'The panels reopen as they were.'), 'back', 'notZoom')],
    'detail': 'An expanded view takes the whole page; the side panels and the bottom strip give way and the settings stay in a drawer. The raw voltage shows every electrode stacked (All) or those chosen on the probe (Some); only the rows in view, at most 41, are drawn and detected.'})
TOURS.append({'id': 'expand2', 'title': 'Expanded traces and a longer span', 'about': 'the expanded trace with regions overlaid, the larger preview span', 'minutes': 3, 'steps': [
    step('view-ifr', 'Start with spike trains', T('The tour starts with spike trains.', 'Spike trains are cheap to process: spans up to 300 s.', 'Raw voltage up to 30 s: detection is the cost.', 'Measured in the page.'), 'startTrains', 'trainsReady'),
    step('span', 'A minute of recording', T('Choose a span of 60 s.', 'All the views now show a minute.', 'Spike trains: 2 to 300 s; raw voltage: 1 to 30 s.', 'Before, 2 to 60 s for both.'), 'span60', 'span60'),
    step('span-entry', 'Type the span', T('Type a start and a length here.', 'Or click the strip above.', 'The limits follow the kind of source.', 'A view choice.')),
    step('workspace', 'Expand the trace', T('Expand the smoothed trace.', 'It takes the whole page.', 'With the windows\' boundaries.', 'Zoom in time as for the raw voltage.'), 'expandIfr', 'zoomIfr'),
    step('overlays', 'Overlay another region', T('Overlay the next region.', 'Two traces on one axis.', 'Each region\'s own trace, the code\'s rule.', 'A view choice.'), 'ovl2', 'ovl2'),
    step('zoom-trace', 'The large trace', T('The trace large, with the windows\' boundaries.', 'The first region in the accent colour.', 'Spikes per bin per electrode.', 'The windows are the model\'s inputs.')),
    step('workspace', 'Back', T('Return to all views with the button at the top left.', 'Escape does the same.', 'The span is kept.', 'The layout is as before.'), 'back', 'notZoom')],
    'detail': 'The preview span goes to 300 s for spike trains and to 30 s for raw voltage (from the measured cost of the detection, about 1 ms per electrode-second), with direct entry of its start and length. The expanded counts and trace overlay several regions and show the windows\' boundaries.'})
TOURS.append({'id': 'raw', 'title': 'Raw recordings: filter and detect', 'about': 'the raw voltage, the proposed filter and reference, the spike detection', 'minutes': 4, 'steps': [
    step('view-raw', 'Prepare a model', T('The tour switches to the author layer, preparing a model.', 'Now the values can be set.', NO_RAW, 'Edits are kept only while preparing.'), 'startAuthor', 'authorReady'),
    step('view-raw', 'The raw voltage', T('Three electrodes of the region, with the threshold line and the detected peaks.', 'The dashed line is the threshold; the dots are spikes found.', 'The threshold is T times the noise level of each electrode.', 'Detection runs on the span plus a margin.')),
    step('electrodes', 'Other electrodes', T('Show the next electrodes of the region.', 'The raw view shows three at a time.', 'Every electrode of the region is detected.', 'A view choice only.'), 'page2', 'page2'),
    step('group-det', 'The detection settings', T('The detection: method, sign, threshold, isolation.', 'The method and the sign are fixed by the code.', 'SpikeInterface by_channel, negative peaks.', 'They are the model\'s for every raw recording.')),
    step('ctl-detect_threshold', 'Lower the threshold', T('Set the threshold to 4 times the noise.', 'More peaks are detected; watch the views update.', 'The spikes feed the raster, the counts and the trace.', 'The configuration block changes too.'), 'thr4', 'thr4'),
    step('group-raw', 'Filter and reference: proposed', T('These two settings are proposed: the code does not apply them yet.', 'They act before the detection.', 'Shown here so their effect can be judged.', 'Written under the key proposed.')),
    step('ctl-raw_bandpass_hz', 'Turn the band-pass on', T('Choose the 300 to 3000 Hz band.', 'The noise and the peaks change.', 'A Butterworth band-pass, order 2, forward and backward.', 'Proposed: the simulated spikes have no counterpart.'), 'bp3000', 'bp3000'),
    step('ctl-raw_reference', 'A median reference', T('Choose the median reference.', 'The common signal of the region is removed.', 'Each sample minus the median of the region\'s electrodes.', 'Proposed, like the filter.'), 'refMedian', 'refMedian')],
    'detail': 'The raw view shows the processed voltage of three electrodes of the region with the threshold line -T sigma and the peaks detected by the SpikeInterface by_channel rule. The filter and the reference are proposed settings; the detection settings are the extraction\'s.'})
TOURS.append({'id': 'chain', 'title': 'From spikes to the smoothed trace', 'about': 'the raster, the counts, the smoothed trace and the windows, the regions', 'minutes': 4, 'steps': [
    step('view-raster', 'Prepare a model', T('The tour starts in the author layer, preparing a model.', 'On the ' + SYN + '.', NO_RAW, 'Edits are yours until you leave preparing.'), 'startAuthor', 'authorReady'),
    step('view-raster', 'The spikes', T('The spikes of the region\'s electrodes in the span.', 'From the detection, or the spike trains as given.', 'The regions come from the whole recording\'s rates.', 'One row per electrode.')),
    step('group-reg', 'The regions', T('How many regions, and how many electrodes in each.', 'Each region pools its electrodes into one trace.', 'The most active free electrode and its nearest neighbours, greedily.', 'The bank must have been made with the same number of electrodes.')),
    step('region', 'Another region', T('Show the second region.', 'All the views follow.', 'Regions are ordered by their centre\'s rate.', 'Each region gives its own trace.'), 'region2', 'region2'),
    step('view-counts', 'The counts per bin', T('The spikes are counted in time bins.', 'One bar per bin.', 'The bins of the whole recording, edges k times the bin width.', 'The bin width is the one the bank was made with.')),
    step('ctl-gaussian_window_s', 'A wider smoothing', T('Set the smoothing to 0.1 s.', 'The trace becomes smoother.', 'sigma_b = sigma_sm / Delta t bins.', 'The bank does not record the smoothing.'), 'smooth100', 'smooth100'),
    step('view-ifr', 'The trace and the windows', T('The smoothed trace, with the boundaries of the windows.', 'A window is W bins; here 180 s.', 'Windows back to back from the start of the recording.', 'Each window is one input of the model.')),
    step('group-elec', 'Electrodes kept', T('Electrodes too quiet are left out.', 'An upper limit is proposed too.', 'MFR_e = N_e / T_rec on the whole recording.', 'The upper threshold is proposed.')),
    step('ctl-mfr_max_hz', 'An upper threshold', T('Set an upper threshold of 3 Hz.', 'The most active electrodes leave the regions.', 'They are excluded as the code excludes an electrode.', 'Proposed: the simulated data would need the same rule.'), 'max3', 'max3'),
    step('ctl-mfr_max_hz', 'Turn it off', T('Turn the upper threshold off.', 'The regions return.', 'Today\'s code has the lower threshold only.', 'Written as null under proposed.'), 'maxOff', 'maxOff')],
    'detail': 'The raster, the counts and the smoothed trace are computed with the code\'s rules on the preview span; the values on the span equal those of the whole trace. The windows start at multiples of W bins from the start.'})
TOURS.append({'id': 'comply', 'title': 'Compliance with the simulated data', 'about': 'the checks the code makes, the checks proposed here, what cannot be compared', 'minutes': 3, 'steps': [
    step('compliance', 'Prepare a model', T('The tour starts in the author layer, preparing a model.', SYN_WHAT, 'The checks read the bank\'s sidecar.', 'A loaded model always complies with its own bank.'), 'startAuthor', 'authorReady'),
    step('checks-code', 'Checked by the code', T('The code compares the bin width, and the electrodes per region when the bank records them.', 'The synthetic bank records no electrodes per region.', 'sbitool/export.py refuses a bin width that differs.', 'The export would stop with the message shown.')),
    step('ctl-w_size_s', 'A different bin width', T('Set the bin width to 0.02 s.', 'The status turns to a refusal.', 'Relative tolerance 1e-12.', 'The networks were trained on 0.01 s bins.'), 'bin20', 'refusedByCode'),
    step('ctl-w_size_s', 'Back to the bank\'s', T('Set the bin width back to 0.01 s.', 'The refusal goes away.', 'Equal to the sidecar\'s w_size.', 'Fixed once the model exists.'), 'bin10', 'complies'),
    step('checks-proposed', 'Checked here, proposed', T('The window length is compared here, though the code does not check it yet.', 'W in bins and the window\'s seconds.', 'W against the bank\'s W; W times the bin width against T_win.', 'Proposed checks.')),
    step('ctl-window_bins', 'Another window length', T('Set the window to 256 bins.', 'The proposed check fails; the code\'s does not.', '256 bins is 2.56 s, not 180 s.', 'The windows would not match the simulated ones.'), 'w256', 'propFails'),
    step('ctl-window_bins', 'The bank\'s window', T('Set it back to 18000 bins.', 'Everything complies again.', '18000 x 0.01 s = 180 s.', 'Equal to the bank\'s W.'), 'w18000', 'w18000'),
    step('checks-none', 'Not comparable', T('The smoothing cannot be compared.', 'The bank does not record it.', 'No sidecar holds the smoothing width.', 'It rests on the author\'s declaration.'))],
    'detail': 'Two classes: what sbitool/export.py _extraction_vs_bank compares (the bin width with the sidecar\'s w_size, the electrodes per region with latent_spec.n_e when present), and what is checked here and proposed (W and W times the bin width against the bank\'s W and T_win). The smoothing is recorded by no bank.'})
TOURS.append({'id': 'saved', 'title': 'Waiting, saving and applying', 'about': 'the waiting mark, where each view comes from, Recompute, the configuration, Apply', 'minutes': 3, 'steps': [
    step('view-raster', 'Start', T('The tour starts on the ' + SYN + ' with a loaded model.', 'Each view says where its data came from.', 'Computed now, or read from the saved results.', 'Waits are simulated in this page.'), 'startStandard', 'standardReady'),
    step('recompute', 'Recompute', T('Press Recompute on a view.', 'The waiting mark turns while it computes.', 'A newer request replaces an older one.', 'The controls stay usable.'), 'recompute', 'recomputed'),
    step('view-status', 'Where the data came from', T('The label says computed now, or read from the saved results with its date.', 'Just recomputed: computed now, and saved.', 'A result is read back only when its values match.', 'The proposed manifest decides.')),
    step('recordings', 'A recording processed before', T('Choose the second recording: it was processed before.', 'Its views are read back without a wait.', 'The saved results match the values.', 'Its manifest names the values that made it.'), 'pickRec2', 'readBack'),
    step('config', 'The configuration', T('Show the configuration.', 'The block a model is written with.', 'The extraction, W, and the proposed settings apart.', 'Copy it into the configuration file.'), 'cfgOpen', 'cfgOpen'),
    step('config-block', 'Its content', T('The keys are the code\'s.', 'Proposed settings sit under their own key.', 'detection is null for spike trains.', 'W is the bundle\'s.')),
    step('apply', 'Apply to the whole recording', T('Press Apply.', 'It reads the saved result or computes it.', 'Every region, the whole recording.', 'The result is saved with its manifest.'), 'apply', 'applied'),
    step('saved', 'The saved result', T('The whole recording\'s result and where it is.', 'Regions times windows: the model\'s input.', 'Recompute ignores what was saved.', 'Proposed layout under sbitool_cache.'))],
    'detail': 'Every result is saved and read back when its values match (proposed layout: sbitool_cache/<recording>/ with a manifest). While something computes, its view shows the waiting mark and the progress; a newer request replaces an older one.'})
TOURS.append({'id': 'layers', 'title': 'Layers, modes and explanations', 'about': 'the four layers, the two modes, the Explanations switch', 'minutes': 3, 'steps': [
    step('layers', 'Start', T('The tour starts in the guided layer.', 'Four layers: guided, standard, expert, author.', 'The layer sets the detail.', 'Only the author layer edits.'), 'startGuided', 'guidedReady'),
    step('layers', 'The standard layer', T('Choose Standard.', 'The detection method and sign appear.', 'Values read-only.', 'Same values as guided.'), 'layerStandard', 'isStandard'),
    step('explain-switch', 'Explanations on', T('Turn the explanations on.', 'An i appears beside each value.', 'Off by default: only labels, values and units.', 'Notes appear too.'), 'explainOn', 'explainOn'),
    step('ctl-w_size_s', 'Explain the bin width', T('Open the explanation of the bin width.', 'It opens at the top of the right panel.', 'At the layer\'s level of detail.', 'Including what must match.'), 'selBin', 'selBin'),
    step('explain-card', 'The explanation', T('The text of the selected setting.', 'More in higher layers.', 'Formulas in the expert layer.', 'The bundle and its rules in the author layer.')),
    step('layers', 'The expert layer', T('Choose Expert.', 'Formulas appear under the views.', 'With the code\'s file and function.', 'Read-only.'), 'layerExpert', 'isExpert'),
    step('modes', 'Preparing a model', T('Choose Preparing a model.', 'Still read-only below the author layer.', 'Preparing writes a new configuration.', 'Edits are kept while preparing.'), 'modePreparing', 'isPreparing'),
    step('layers', 'The author layer', T('Choose Author.', 'Now the settings have controls.', 'Every value is yours to set.', 'The configuration follows.'), 'layerAuthor', 'isAuthor'),
    step('modes', 'A loaded model', T('Choose A loaded model.', 'Everything is read-only again.', 'The values are the model\'s.', 'Your edits are set aside.'), 'modeLoaded', 'isLoaded'),
    step('explain-switch', 'Explanations off', T('Turn the explanations off.', 'Back to labels and values.', 'The explanation closes.', 'The switch is per page.'), 'explainOff', 'explainOff')],
    'detail': 'Layers change the detail; the two modes decide whether anything can be edited: with a loaded model nothing is, in any layer; while preparing, only the author layer edits. The Explanations switch is off by default.'})
TOURS.append({'id': 'look', 'title': 'Motion, palettes and the way on', 'about': 'pausing motion, the palettes, the tutorials and the links', 'minutes': 2, 'steps': [
    step('pause', 'Pause motion', T('Press Pause motion: nothing moves.', 'The waiting mark stands still.', 'The loop stops; views are redrawn only when data change.', 'Useful when presenting.'), 'pauseOn', 'isPaused'),
    step('pause', 'Resume motion', T('Press Resume motion.', 'The waiting mark turns again.', 'The loop runs only while something computes.', 'Kept while you stay.'), 'pauseOff', 'notPaused'),
    step('palettes', 'Another palette', T('Choose the olive palette.', 'The page and the views change colour.', 'Four palettes, two light, two dark.', 'Nothing else changes.'), 'palOlive', 'palOlive'),
    step('palettes', 'Back to rose', T('Choose rose again.', 'The default palette.', 'The views follow.', 'For this page only.'), 'palRose', 'palRose'),
    step('tutorials', 'The tutorials', T('This button lists the tutorials.', 'Each says what it covers.', 'A tour waits for you at each step.', 'Do it for me performs a step.')),
    step('link-explainer', 'How this works', T('This link opens the explainer of the preprocessing.', 'The same rules, animated, step by step.', 'Each stage with its formula.', 'The tour stays here.')),
    step('link-inspect', 'The data inspector', T('This link opens the data inspector.', 'Statistics of the recordings.', 'The same saved results.', 'The tour stays here.')),
    step('link-main', 'The main view', T('This link opens the main view.', 'Where a model is applied.', 'It reads the windows made here.', 'The tour stays here.'))],
    'detail': 'Pause motion stops every animation: the waiting mark is drawn still and no transition runs. The palettes are the viewer\'s four. The links lead to the explainer, the data inspector and the main view.'})

DATA = ('The ' + SYN + ': the synthetic project\'s simulated bank (bin 0.01 s, W 18000 bins, 180 s), whose true parameters are known '
        'because the simulator drew them; it has no raw voltage, so the recordings shown are illustrative.')
out = {'frame': 'PrepBench.dc.html', 'data': DATA, 'tours': [{k: v for k, v in t.items() if k != 'detail'} for t in TOURS]}
json.dump(out, open(OUT_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=True)

L = ['# The preprocessing workbench', '',
     'A tutorial for the workbench page. It follows the page\'s tours step by step; you can follow it without them.', '',
     '## Purpose', '',
     'The workbench prepares the recordings for a model, from raw voltage (spike detection first) or from spike trains, up to the smoothed '
     'trace and the windows. It shows the effect of every setting live on a short part of one recording, checks the values against the '
     'simulated data the model is trained on, writes the configuration, and applies it to the whole recording, saving the result.', '',
     '## The synthetic data', '',
     SYN_WHAT + ' ' + NO_RAW + ' The bank\'s smoothing (0.04 s) is the simulator\'s and is recorded by no bank.', '']
for k, t in enumerate(TOURS):
    L += ['## Tour %d: %s' % (k + 1, t['title']), '', '%s. About %d min, %d steps.' % (t['about'][0].upper() + t['about'][1:], t['minutes'], len(t['steps'])), '']
    for i, s in enumerate(t['steps']):
        L.append('%d. **%s.** %s' % (i + 1, s['title'], s['text']['standard']))
    L += ['', '**In more detail.** ' + t['detail'], '']
md = '\n'.join(L).replace('’', "'")
assert all(ord(ch) < 128 for ch in md), [ch for ch in md if ord(ch) >= 128][:5]
open(OUT_MD, 'w', encoding='ascii').write(md)
print('tours:', len(TOURS), 'steps:', sum(len(t['steps']) for t in TOURS), '->', OUT_JSON, OUT_MD)
