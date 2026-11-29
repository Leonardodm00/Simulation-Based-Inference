"""Writes the workbench's tours (tours/bench.tours.json, the format of shared/tour_rt.js) and its written tutorial
(tours/bench.md, ASCII), for the working layout of D-218: the rail and its pages, the panels in their zones with their
own options, the status bar. Each step rings ONE control. What the tours say about the synthetic data is read in:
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
START = lambda what: T('The tour sets the page up: ' + what + ', on the ' + SYN + '.', SYN_WHAT, NO_RAW, 'Every value the tour sets is the synthetic bank\'s.')
TOURS = []
TOURS.append({'id': 'glance', 'title': 'The workbench at a glance', 'about': 'the panels, a panel\'s options, expanding a panel, the rail, the status bar', 'minutes': 4, 'steps': [
    step('centre', 'Start', START('raw voltage, a loaded model, the arrangement "Signal"'), 'startStandard', 'standardReady'),
    step('layout-name', 'The layout', T('This is the preprocessing workbench.', 'It prepares one recording for a model, from raw voltage or spike trains to the windows.', 'Its pages hold every option; at rest only the panels show.', 'A working layout: minimal, no running text unless asked.')),
    step('zones', 'Panels in zones', T('The middle shows panels only.', 'Eight zones in two rows of four; a panel with empty room below or to its right takes it, downwards first.', 'The arrangement "Signal": raw voltage on top, the raster and the smoothed trace below.', 'The Arrangement page changes which panel sits where.')),
    step('panel-raw', 'A panel', T('Each panel has one header row: its name, where its data came from, two buttons.', 'The panel draws a short part of the recording: the preview span.', 'Computed now, saved, or read from the saved results, with the date.', 'The header never holds settings.')),
    step('prov', 'Where the data came from', T('This mark says where the drawing came from.', 'Computed now and saved, or read back from the saved results.', 'A saved result is read back only when its manifest matches.', 'The layout of the saved results is proposed.')),
    step('more-raw', 'The panel\'s own options', T('Open the options of the raw voltage panel.', 'Only what concerns this panel: which electrodes it shows, its numbers.', 'The noise level and the threshold of the first electrode shown.', 'Every other option lives in a page.'), 'moreRaw', 'moreRaw'),
    step('popover', 'The popover', T('The options open beside the header.', 'They concern this panel only.', 'With the explanations on, an option\'s explanation appears at the foot.', 'Escape closes it.')),
    step('dot-legend', 'Spikes as dots', T('Every detected spike is a dot on the trace.', 'At its time and its voltage; zoomed out, one dot per pixel column.', 'The peaks of SpikeInterface\'s rule on the processed voltage.', 'The dashed line is the threshold.')),
    step('more-raw', 'Close the options', T('Close the options again.', 'A second click, or Escape.', 'Nothing was changed.', 'One popover at a time.'), 'moreClose', 'moreClosed'),
    step('centre', 'Expand a panel', T('Expand the raw voltage: it takes the whole middle.', 'Every chosen electrode stacked, on the same time window.', 'The other panels are not computed meanwhile.', 'Escape or Back returns to the same arrangement.'), 'expandRaw', 'zoomRaw'),
    step('centre', 'Back to the panels', T('Go back to the panels.', 'The arrangement is as it was.', 'The time window is kept.', 'A view choice only.'), 'back', 'notZoom'),
    step('rail', 'The rail', T('The icons on the left open the pages of this layout.', 'Metadata, State, Settings, Compliance, Arrangement: one page at a time, beside the rail.', 'A second click, Escape or the close button closes it.', 'The page is a state of the layout, remembered.')),
    step('workflow', 'The workflow', T('This chip names what you are doing.', 'Four workflows contain a preprocessing step; it decides whether the compliance is checked.', 'Preprocess a recording has no inference, so no check.', 'Diagnose a model has no preprocessing and is not offered here.')),
    step('statusbar', 'The status bar', T('The bottom row: the recording, the span, the steps, the compliance, what is computing.', 'One row; each chip opens its page.', 'The spinner shows while anything computes.', 'Waits are simulated here and labelled so.')),
    step('status-rec', 'The recording', T('The recording\'s name and length.', 'One recording at a time.', 'Chosen in the Settings page.', 'From the folder named there.')),
    step('status-span', 'The span', T('The part of it being shown.', 'Every panel draws this preview span.', 'Raw voltage: up to 30 s; spike trains: up to 300 s.', 'Applying to the whole recording is a separate action.')),
    step('status-steps', 'The steps', T('The steps applied so far.', 'Each chip opens the State page.', 'Filter and reference appear only when set.', 'They are proposed for the tool.')),
    step('status-comply', 'The compliance mark', T('Whether the values fit the simulated data.', 'It opens the Compliance page.', 'Absent when the workflow has no inference.', 'Flagged when no simulated data were given.'))],
    'detail': 'The shell is the same in every working layout: a top bar of one row, a rail whose buttons open one page at a time as a side sheet, the panels in eight zones (2 rows of 4, the SpikeInterface GUI\'s scheme: a zone stretches into empty room below, then to its right), and a status bar of one row. A panel\'s header holds its name, its provenance mark, its options and its expand button.'})
TOURS.append({'id': 'pages', 'title': 'Metadata and state of the recording', 'about': 'the Metadata page, the filter, the State page, closing a page', 'minutes': 4, 'steps': [
    step('rail', 'Start', START('the expert layer, raw voltage'), 'startExpert', 'expertReady'),
    step('rail-meta', 'Open Metadata', T('Open the Metadata page.', 'Everything the recording object holds, read through SpikeInterface.', 'Dumped by a script from a real NumpyRecording built on this page\'s illustrative signal.', 'Nothing is expected: the keys are the library\'s.'), 'pageMeta', 'pageMeta'),
    step('sheet', 'A page', T('The page opens beside the rail; the panels take the rest.', 'Its title row and its content, which scrolls.', 'The Metadata and State pages are wider.', 'One page at a time.')),
    step('meta-recording', 'The recording', T('The recording\'s own numbers.', 'Channels, samples, sampling frequency, duration, data type, memory.', 'Each line is a call to the object, with what it returned.', 'An array is shown by its shape and type.')),
    step('meta-probe', 'The probe', T('The probe the recording carries.', 'Contacts, their shape and size, the outline, the channel indices.', 'A 12 by 12 patch at 60 um, square contacts of 30 um.', 'The probe\'s own annotations.')),
    step('meta-filter', 'Filter the keys', T('Type "gain" in the filter.', 'Only the keys that contain it stay.', 'The channel table keeps its matching columns.', 'A key the recording does not have is never shown empty.'), 'metaGain', 'metaGain'),
    step('meta-table', 'Per channel', T('One row per channel.', 'The channel ids, their locations and every property the recording holds.', 'There is no location property: positions come from the probe.', 'The gain and offset to microvolts were set by the script.')),
    step('meta-filter', 'Clear the filter', T('Empty the filter.', 'Every key again.', 'Annotations and provenance follow.', 'The provenance is the object\'s own description.'), 'metaClear', 'metaClear'),
    step('page-meta', 'Provenance', T('At the end: how the object was built.', 'Its class, the library\'s version, its arguments.', 'to_dict() of the object.', 'What a saved recording would carry.')),
    step('rail-state', 'Open State', T('Open the State page.', 'Which preprocessing steps were done.', 'Two parts: the object\'s chain, the tool\'s steps.', 'Both read, not assumed.'), 'pageState', 'pageState'),
    step('page-state', 'The State page', T('What has been done to the recording.', 'The object\'s chain, then the tool\'s steps.', 'Read from the objects.', 'Nothing assumed.')),
    step('state-chain', 'The object\'s chain', T('The steps the recording object records, in order.', 'With no filter or reference, only the raw recording.', 'Each step with its arguments and is_filtered, read from the object.', 'Filter and reference are proposed for the tool.')),
    step('state-filtered', 'Filtered or not', T('Whether the recording is filtered.', 'The annotation the filter sets.', 'A reference alone leaves it false.', 'is_filtered() of the last step.')),
    step('state-pipeline', 'As a pipeline list', T('The same chain as a list.', 'The form the preprocessing travels in to the cluster.', 'SpikeInterface rebuilds it from the object and applies it back; checked here to give the same traces.', 'The list form only: the dict form is deprecated.')),
    step('state-tool', 'The tool\'s steps', T('The tool\'s steps after the voltage.', 'Detection, spike trains, exclusion, regions, binning, smoothing, windows.', 'Each says whether it was done on the span or the whole recording, and when.', 'And whether its result is saved.')),
    step('sheet-close', 'The close button', T('This button closes the page.', 'So does Escape.', 'The panels take the room again.', 'The page is remembered as closed.')),
    step('rail-state', 'Close it from the rail', T('Click the State icon again to close the page.', 'A second click closes.', 'One page at a time.', 'The rail stays.'), 'pageClose', 'pageClosed')],
    'detail': 'The Metadata page shows what SpikeInterface 0.106 returns for the recording: get_* and has_* items, the property keys with per-channel values, the annotations, the probe, to_dict(). The State page shows the chain of steps recorded by the preprocessed object and the list of {name, params} steps that PreprocessingPipeline accepts, checked here to reproduce the chained calls.'})
TOURS.append({'id': 'source', 'title': 'Choose the recording and the span', 'about': 'the Settings page: simulated data, folder, recording, kind of source, preview span, saved results', 'minutes': 4, 'steps': [
    step('centre', 'Start', START('raw voltage, a loaded model'), 'startStandard', 'standardReady'),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'Every setting of the workbench, grouped.', 'The layer decides which groups are listed.', 'Then the configuration block.'), 'pageSettings', 'pageSettings'),
    step('page-settings', 'The Settings page', T('The settings, grouped in the order they act.', 'Source, raw signal, detection, electrodes, trace, window, preview and saving.', 'Then the configuration they produce.', 'The layer decides what is listed.')),
    step('ctl-bank', 'The simulated data', T('The simulated data the model is trained on.', 'They fix the values the compliance is checked against.', 'An illustrative bank (labelled) records n_e = 9 and a 0.02 s bin.', 'Its folder is named, never loaded.')),
    step('ctl-folder', 'The recordings folder', T('The folder of the recordings.', 'The tool lists what it finds and reads on demand.', 'Illustrative here.', 'The configuration names it.')),
    step('ctl-recording', 'Pick a recording', T('Choose the third recording.', 'Every panel is computed again on it.', 'Each recording has its own seed and length.', 'The values stay one set for all.'), 'pickRec3', 'rec3'),
    step('ctl-kind', 'Spike trains', T('Choose spike trains as the source.', 'No detection: the trains are used as given.', 'The configuration then writes detection: null.', 'The raw voltage panel has nothing to draw.'), 'kindTrains', 'kindTrains'),
    step('rail-meta', 'Metadata of spike trains', T('Open Metadata again.', 'For spike trains there is no SpikeInterface object.', 'The page shows the tool\'s own Recording.', 'Name, rate, samples, grid and source.'), 'pageMeta', 'pageMeta'),
    step('meta-nosi', 'No SpikeInterface object', T('The page says so.', 'The tool\'s Recording instead.', 'Built with the fields the spike-train adapter gives.', 'Its check() is empty: valid.')),
    step('rail-settings', 'Back to Settings', T('Back to the Settings page.', 'The source group.', 'Nothing changed.', 'One page at a time.'), 'pageSettings', 'pageSettings'),
    step('ctl-kind', 'Back to raw', T('Choose the raw recording again.', 'Spikes are found in it with the detection settings.', 'Today the code detects on the recording as given.', 'Filter and reference are proposed.'), 'kindRaw', 'kindRaw'),
    step('ctl-fs', 'The sampling rate', T('The recording\'s own sampling rate.', 'It turns sample numbers into times.', 'Read from the recording.', 'A model refuses another rate.')),
    step('span', 'A longer span', T('Choose a span of 20 s.', 'Every panel now shows 20 s.', 'Raw voltage up to 30 s; spike trains up to 300 s.', 'Detection is the cost of a raw span.'), 'span20', 'span20'),
    step('overview', 'Move the span', T('Click the strip, or move the span later.', 'The shaded part is the span.', 'The whole recording, computed once and saved.', 'It never changes the values.'), 'spanLater', 'spanLater'),
    step('span-entry', 'Type the span', T('Or type its start and length.', 'In seconds.', 'Kept inside the recording.', 'Limits shown below.')),
    step('cache', 'Where results are saved', T('Results are saved beside the recordings.', 'One folder per recording, each result with its manifest.', 'Proposed layout: read back only when the manifest matches.', 'Nothing is saved by the code today.'))],
    'detail': 'The Source group names the simulated data and the recordings folder, picks one recording and says whether it is raw voltage or spike trains. The preview span is the part every panel draws; the overview strip is the whole recording.'})
TOURS.append({'id': 'raw', 'title': 'Raw recordings: filter and detect', 'about': 'the proposed filter and reference, the detection threshold, what the panel shows', 'minutes': 3, 'steps': [
    step('centre', 'Start', START('a model being prepared, in the author layer, raw voltage'), 'startAuthor', 'authorReady'),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'The settings are editable now.', 'Only while a model is prepared, in the author layer.', 'A loaded model\'s values are read-only.'), 'pageSettings', 'pageSettings'),
    step('ctl-raw_bandpass_hz', 'A band-pass', T('Choose the 300 to 3000 Hz band-pass.', 'The raw voltage is redrawn, filtered: a Butterworth of order 2, forward and backward (the library\'s default order is 5).', 'Proposed: the code applies no filter today.', 'Written under _proposed in the configuration.'), 'bp3000', 'bp3000'),
    step('ctl-raw_reference', 'A reference', T('Choose the median reference.', 'Each sample minus the median of the electrodes of its probe row.', 'Proposed, like the filter.', 'SpikeInterface\'s common_reference with one group per row.'), 'refMedian', 'refMedian'),
    step('ctl-detect_threshold', 'The threshold', T('Set the threshold to 4 times the noise.', 'More peaks are detected.', 'A peak is a sample below minus T times the noise and lowest within the sweep.', 'The detection is SpikeInterface\'s by_channel.'), 'thr4', 'thr4'),
    step('ctl-mfr_max_hz', 'An upper rate', T('Leave out electrodes above 3 Hz.', 'They are ruled out of the regions.', 'Proposed: the code has only the lower threshold.', 'The simulated data would need the same rule.'), 'max3', 'max3'),
    step('panel-raw', 'What changed', T('The panel shows the processed voltage and its peaks.', 'Computed again on the preview span only.', 'The noise level comes from 20 chunks of 0.5 s.', 'Applying to the whole recording is a separate action.')),
    step('status-steps', 'The steps', T('The status bar now lists band-pass and reference.', 'Each opens the State page.', 'Their chain is the one the State page shows.', 'Proposed for the tool.'))],
    'detail': 'The band-pass (order 2, forward and backward) and the reference (median or average over each probe row) are proposed: the package detects peaks on the recording as given. The detection uses the extraction\'s detection block.'})
TOURS.append({'id': 'chain', 'title': 'From spikes to the trace and the windows', 'about': 'the raster, counts and smoothed trace, the region, the bin, the smoothing, the window', 'minutes': 4, 'steps': [
    step('centre', 'Start', START('a model being prepared, spike trains'), 'startComply', 'complyReady'),
    step('panel-raster', 'The raster', T('The spikes of the region shown.', 'One row per electrode of the region.', 'Regions are formed on the whole recording\'s rates.', 'The extractor\'s partition.')),
    step('more-raster', 'The raster\'s options', T('Open the options of the raster.', 'Its numbers.', 'Spikes in the span, electrodes of the region.', 'Where its spikes come from.'), 'moreRaster', 'moreRaster'),
    step('more-raster', 'Close them', T('Close them again.', 'Nothing changed.', 'A popover is a view of one panel.', 'Escape works too.'), 'moreClose', 'moreClosed'),
    step('panel-trace', 'The smoothed trace', T('The trace of the region.', 'Spikes per bin per electrode, smoothed.', 'With the windows\' boundaries.', 'On the preview span.')),
    step('more-trace', 'The trace\'s options', T('Open the options of the smoothed trace.', 'What it draws, its numbers.', 'The kernel in bins, the windows per region.', 'A view choice.'), 'moreTrace', 'moreTrace'),
    step('opt-tshow', 'The counts', T('Draw the counts per bin.', 'The spikes of the region in each bin.', 'numpy.histogram on the bins of the whole recording.', 'Before the smoothing.'), 'counts', 'counts'),
    step('opt-tshow', 'The smoothed trace', T('Draw the smoothed trace again.', 'The counts smoothed by a Gaussian, per electrode.', 'gaussian_filter1d, clipped at 0, divided by the electrodes of the region.', 'With the windows\' boundaries.'), 'smoothed', 'smoothed'),
    step('more-trace', 'Close the options', T('Close the options.', 'The panel stays as chosen.', 'Nothing else changed.', 'One popover at a time.'), 'moreClose', 'moreClosed'),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'The Trace group.', 'Region, bin width, smoothing.', 'Then the window.'), 'pageSettings', 'pageSettings'),
    step('ctl-region', 'Another region', T('Show the second region.', 'The raster and the trace follow.', 'A view choice: the regions are what they are.', 'Each region gives its own windows.'), 'region2', 'region2'),
    step('ctl-w_size_s', 'The bin width', T('Set the bin width to 0.02 s.', 'Fewer, wider bins.', 'The code refuses a bin unequal to the bank\'s.', 'See the Compliance page.'), 'bin20', 'bin20'),
    step('ctl-gaussian_window_s', 'The smoothing', T('Set the smoothing to 0.1 s.', 'A smoother trace.', 'Sigma in bins is the width over the bin.', 'No bank records it.'), 'smooth100', 'smooth100'),
    step('ctl-window_bins', 'The window', T('Set W to 256 bins.', 'Shorter windows.', 'A window is W consecutive bins; the bank fixes W.', 'Checked here, proposed.'), 'w256', 'w256'),
    step('rail-arrange', 'Open Arrangement', T('Open the Arrangement page.', 'To bring the windows panel in.', 'The presets of this layout.', 'Or your own.'), 'pageArrange', 'pageArrange'),
    step('arr-presets', 'The preset "Window"', T('Choose the preset Window.', 'The trace, the windows and the probe.', 'The zones stretch into the empty room.', 'A view choice.'), 'presetWindow', 'presetWindow'),
    step('panel-windows', 'The windows', T('The windows of the region over the whole recording.', 'Each shaded in turn; the bins left at the end are not used.', 'windows_of: starts 0, W, 2W while they fit.', 'For raw voltage, on the planted spikes (illustrative).')),
    step('more-windows', 'Their numbers', T('Open the options of the windows.', 'W, the windows of the region, the bins left.', 'The bins of the whole recording.', 'Where the spikes come from.'), 'moreWindows', 'moreWindows'),
    step('more-windows', 'Close them', T('Close them again.', 'The panel stays.', 'Nothing recomputed.', 'One popover at a time.'), 'moreClose', 'moreClosed')],
    'detail': 'Spikes are counted in bins of the whole recording, smoothed by a Gaussian (gaussian_filter1d, mode reflect), clipped at zero and divided by the electrodes of the region; the windows are W consecutive bins from the start.'})
TOURS.append({'id': 'map', 'title': 'The map and the whole well', 'about': 'a statistic on the probe, per electrode or interpolated, smoothing, the colour range, the distribution', 'minutes': 4, 'steps': [
    step('centre', 'Start', START('spike trains, the arrangement "Activity", a 60-s span'), 'startActivity', 'activityReady'),
    step('panel-map', 'The map', T('The probe as a map of one statistic.', 'One cell per electrode, coloured by its value on the span.', 'Holes: electrodes left out, or where the statistic is undefined; never coloured as zero.', 'One ramp per kind of quantity.')),
    step('map-scale', 'The colour scale', T('The two end values and the unit.', 'Light is little, dark is much (or the reverse on black).', 'Colours interpolated between seven steps of one hue.', 'Never a rainbow.')),
    step('more-map', 'The map\'s options', T('Open the options of the map.', 'The statistic, the mode, the smoothing, the colour range.', 'The burst thresholds are listed at the expert layer.', 'All for this panel only.'), 'moreMap', 'moreMap'),
    step('opt-mstat', 'Burst rate', T('Show the burst rate.', 'Bursts per minute on each electrode.', 'MaxInterval bursts at the default thresholds.', 'Defined; not yet in the package.'), 'statBurst', 'statBurst'),
    step('opt-mmode', 'Interpolated', T('Interpolate between the electrodes.', 'A continuous map of the culture.', 'Bilinear on the grid; a cell touching a hole stays empty.', 'SpikeInterface\'s own map triangulates instead.'), 'modeInterp', 'modeInterp'),
    step('opt-msmooth', 'Smoothing', T('Smooth it over 60 um.', 'A Gaussian over the map.', 'Normalised: holes never count as zero.', 'Where too little is valid, the map stays empty.'), 'smooth60', 'smooth60'),
    step('opt-mrange', 'A fixed range', T('Fix the colour range.', 'The ends stay while you change settings.', 'So that two maps can be compared.', 'The data\'s own range otherwise.'), 'rangeFixed', 'rangeFixed'),
    step('more-map', 'Close the options', T('Close the options.', 'The map keeps them.', 'Hover a cell for its electrode and value.', 'Holes say why.'), 'moreClose', 'moreClosed'),
    step('panel-well', 'The whole well', T('The same statistic over the whole well.', 'One dot per electrode, the quartiles and the median.', 'Only electrodes counted: defined, not excluded, within the thresholds.', 'numpy.quantile\'s linear rule.')),
    step('more-well', 'The well\'s options', T('Open the options of the whole well.', 'Its statistic, the median, the quartiles, the electrodes counted.', 'The same statistic as the map.', 'numpy.quantile, linear.'), 'moreWell', 'moreWell'),
    step('more-well', 'Close them', T('Close them again.', 'The panel stays.', 'Nothing recomputed.', 'One popover at a time.'), 'moreClose', 'moreClosed'),
    step('centre', 'Expand the map', T('Expand the map.', 'It takes the whole middle.', 'Drawn alone.', 'Back returns.'), 'expandMap', 'zoomMap'),
    step('centre', 'Back', T('Back to the panels.', 'The arrangement as it was.', 'Nothing recomputed.', 'A view choice.'), 'back', 'notZoom')],
    'detail': 'Seven statistics: spike count, firing rate, CV of the ISIs (those three are the package\'s Session.statistics), mean ISI and three burst statistics (defined, computed here, not yet in the package). Noise level and peak amplitude are proposed and listed only. The colour is the statistic\'s ramp; holes are left out of both modes and of the summary.'})
TOURS.append({'id': 'probe', 'title': 'The probe: choose and exclude', 'about': 'the probe panel, choosing electrodes, excluding them by hand', 'minutes': 3, 'steps': [
    step('centre', 'Start', START('spike trains, the arrangement "Window"'), 'startProbe', 'probeReady'),
    step('panel-probe', 'The probe', T('The probe: every electrode in its place.', 'The chosen ones filled, the region shown dotted, those left out marked.', 'A dashed ring below the lower rate threshold, a triangle above the upper one, a cross excluded by hand.', 'Rates over the whole recording.')),
    step('more-probe', 'The probe\'s options', T('Open the options of the probe.', 'What a click does, quick choices, the exclusions.', 'Choosing is a view choice; excluding changes the regions.', 'Exclusions are yours in every layer.'), 'moreProbe', 'moreProbe'),
    step('opt-ptool', 'Clicks exclude', T('Make a click exclude.', 'A click now rules an electrode out.', 'It is left out of the regions, as the code\'s set_excluded does.', 'The map shows it as a hole.'), 'toolExclude', 'toolExclude'),
    step('panel-probe', 'Exclude one', T('Exclude one electrode of the region.', 'The regions are formed again without it.', 'windows.subregions(exclude=...).', 'Every panel follows.'), 'excludeOne', 'excludeOne'),
    step('opt-phand', 'Clear the exclusions', T('Clear the exclusions.', 'Every electrode back.', 'The regions as before.', 'Saved results that match are read back.'), 'clearHand', 'clearHand'),
    step('opt-ptool', 'Clicks choose', T('Make a click choose again.', 'Choosing marks electrodes for the expanded stack.', 'A view choice.', 'It changes nothing in the regions.'), 'toolChoose', 'toolChoose'),
    step('more-probe', 'Close the options', T('Close the options.', 'The probe as you left it.', 'The tool stays as chosen.', 'One popover at a time.'), 'moreClose', 'moreClosed')],
    'detail': 'The probe panel marks the electrodes below the lower firing-rate threshold, above the upper one (proposed) and excluded by hand. Exclusion by hand is passed to the regions as the code\'s exclude list.'})
TOURS.append({'id': 'comply', 'title': 'Compliance with the simulated data', 'about': 'the three states of the Compliance page, the checks and their classes', 'minutes': 5, 'steps': [
    step('centre', 'Start', START('a model being prepared, spike trains'), 'startComply', 'complyReady'),
    step('rail-comply', 'Open Compliance', T('Open the Compliance page.', 'The values compared with the simulated data.', 'Three classes: refused by the code, compared here (proposed), not recorded.', 'Live, as you change a value.'), 'pageComply', 'pageComply'),
    step('comply-status', 'The verdict', T('One line says whether the values fit.', 'With the reasons below, when the explanations are on.', 'The bank\'s values come from its sidecar.', 'The synthetic bank: bin 0.01 s, W 18000.')),
    step('comply-checks', 'The checks', T('The checks, in three classes.', 'Each row: the value here, the bank\'s, the verdict.', 'Computed live.', 'An i per row with the explanations on.')),
    step('checks-code', 'Checked by the code', T('What the code would refuse.', 'The bin width must equal the bank\'s.', 'sbitool/export.py _extraction_vs_bank, ported.', 'The electrodes per region only where the bank records them.')),
    step('checks-proposed', 'Compared here', T('What is compared here only.', 'W and the window\'s length in seconds.', 'Proposed: the code does not check them yet.', 'They decide the windows\' shape.')),
    step('checks-none', 'Not recorded', T('What cannot be compared.', 'The smoothing width.', 'No bank sidecar records it.', 'Keep it equal by hand.')),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'To change a value.', 'The bin width.', 'The check follows live.'), 'pageSettings', 'pageSettings'),
    step('ctl-w_size_s', 'A wrong bin', T('Set the bin width to 0.02 s.', 'The code would refuse it.', 'w_size_s 0.02 against the bank\'s 0.01.', 'The status bar flags it.'), 'bin20', 'bin20'),
    step('status-comply', 'The mark', T('The status bar says it is refused.', 'Click it for the page.', 'In the flag colour.', 'Green only when everything fits.')),
    step('workflow', 'The workflow list', T('Open the workflow list.', 'Four workflows.', 'Only one has no inference.', 'Diagnose a model is not offered here.'), 'wfMenu', 'wfMenu'),
    step('workflow-menu', 'The list', T('The four workflows with a preprocessing step.', 'The current one ticked.', 'Infer, preprocess and infer, the full pipeline, preprocess only.', 'From the viewer.')),
    step('workflow', 'No inference', T('Choose Preprocess a recording.', 'No model is applied, so nothing is checked.', 'The page says so in one line; the status bar has no mark.', 'The settings stay as they are.'), 'wfPrepro', 'wfPrepro'),
    step('rail-comply', 'Not activated', T('Open the Compliance page.', 'One line: not part of this workflow.', 'Nothing is marked compliant or not.', 'State one of three.'), 'pageComply', 'pageComply'),
    step('workflow', 'Back to the full pipeline', T('Choose the full pipeline again.', 'Inference again.', 'The checks return.', 'State three.'), 'wfFull', 'wfFull'),
    step('comply-proto', 'No simulated data', T('Say no simulated data were given.', 'Prototype only: this switch stands for what you gave.', 'Highlighted: nothing is checked, nothing is marked compliant.', 'State two.'), 'refNone', 'refNone'),
    step('comply-fix', 'The field that fixes it', T('This field names the simulated data.', 'Giving them makes the check possible.', 'The folder of the simulated bank (or a model file).', 'Nothing is marked compliant meanwhile.')),
    step('page-comply', 'Give them', T('Name the simulated data: the synthetic bank.', 'The one field that fixes it.', 'The checks are made again.', 'Back to state three.'), 'refBank', 'refBank'),
    step('rail-arrange', 'Open Arrangement', T('Open the Arrangement page.', 'To bring the compliance panel in.', 'It shows only when the reference is known.', 'A small panel.'), 'pageArrange', 'pageArrange'),
    step('arr-presets', 'Everything', T('Choose the preset Everything.', 'All eight panels.', 'The compliance panel among them.', 'A view choice.'), 'presetEverything', 'presetEverything'),
    step('panel-checks', 'The compliance panel', T('The checks in one small panel.', 'The same rows as the page.', 'Only in state three.', 'Its options open the page.')),
    step('more-checks', 'Its options', T('Open its options.', 'A way to the Compliance page.', 'Nothing else.', 'The page holds the rest.'), 'moreChecks', 'moreChecks'),
    step('more-checks', 'Close them', T('Close them again.', 'The panel stays.', 'Nothing changed.', 'The tour ends here.'), 'moreClose', 'moreClosed')],
    'detail': 'Three states: with no inference in the workflow the check is not activated; with inference but no simulated data and no model file the page and the status bar say that nothing is checked, in the flag colour; with the reference known, the checks of the code (refused), the proposed ones and what the bank does not record.'})
TOURS.append({'id': 'arrange', 'title': 'Arrange the panels', 'about': 'presets, assigning a panel to a zone, removing it, your arrangement, the JSON', 'minutes': 3, 'steps': [
    step('centre', 'Start', START('the expert layer, spike trains'), 'startArrange', 'arrangeReady'),
    step('rail-arrange', 'Open Arrangement', T('Open the Arrangement page.', 'The zones as a small grid and the list of panels.', 'Two rows of four zones.', 'Kept as a small JSON.'), 'pageArrange', 'pageArrange'),
    step('page-arrange', 'The page', T('Presets, zones and panels.', 'Choose a zone, then a panel.', 'Remove with one click.', 'Reset to the default.')),
    step('arr-presets', 'A preset', T('Choose the preset Activity.', 'The map, the raster, the whole well and the trace.', 'The layout\'s own presets.', 'Each one named.'), 'presetActivity', 'presetActivity'),
    step('arr-zones', 'The zones', T('The eight zones and what each holds.', 'Top row zones 1 to 4, bottom row 5 to 8.', 'Empty zones give their room to their neighbours.', 'Downwards first, then to the right.')),
    step('zone-z3', 'Choose a zone', T('Choose zone 3.', 'Then a panel to put there.', 'A panel sits in one zone only.', 'Choosing it again moves it.'), 'zoneSel3', 'zoneSel3'),
    step('plist-map', 'Put the map there', T('Choose the map.', 'It moves to zone 3.', 'The arrangement becomes yours.', 'Kept for this session.'), 'assignMap', 'assignMap'),
    step('arr-panels', 'The panels', T('Every panel of this layout and where it sits.', 'Not placed panels are not computed.', 'The compliance panel only when the reference is known.', 'From the shared registry.')),
    step('arr-remove', 'Remove a panel', T('Remove the panel of zone 3.', 'One click.', 'Its room goes to the neighbours.', 'Your arrangement is updated.'), 'removeZ3', 'removeZ3'),
    step('arr-json', 'As JSON', T('The arrangement as it would be saved.', 'Zone to panel.', 'At the expert and author layers.', 'SpikeInterface GUI keeps its layout so.')),
    step('arr-reset', 'Reset', T('Reset to the layout\'s default.', 'The preset Signal.', 'Your arrangement stays in the presets.', 'Until the session ends.'), 'reset', 'reset')],
    'detail': 'The arrangement follows the SpikeInterface GUI: eight zones in two rows of four, described by a small JSON (zone to panel). A zone with free room below stretches into it first, then to its right; rows and columns no panel reaches give their room.'})
TOURS.append({'id': 'saved', 'title': 'Waiting, saving and applying', 'about': 'the waiting mark, Recompute, applying to the whole recording, the configuration and its copy', 'minutes': 3, 'steps': [
    step('centre', 'Start', START('raw voltage, a loaded model'), 'startStandard', 'standardReady'),
    step('status-busy', 'The waiting mark', T('While something computes, the mark turns here.', 'With what is computed and how far.', 'The affected panel shows it too; the controls stay usable.', 'A newer request replaces an older one.')),
    step('more-raw', 'The raw panel\'s options', T('Open the options of the raw voltage.', 'Its own options and Recompute.', 'Recompute ignores the saved result.', 'Then saves the new one.'), 'moreRaw', 'moreRaw'),
    step('recompute', 'Recompute', T('Recompute the panel.', 'The waiting mark shows while it works.', 'Then it says computed now.', 'The wait is simulated.'), 'recompute', 'recomputed'),
    step('more-raw', 'Close the options', T('Close the options.', 'The panel is up to date.', 'Its result is saved.', 'Read back next time.'), 'moreClose', 'moreClosed'),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'Preview and saving at its end.', 'Apply, and the configuration.', 'Scroll down.'), 'pageSettings', 'pageSettings'),
    step('apply', 'Apply to the whole recording', T('Apply the settings to the whole recording.', 'Every region\'s windows, with the waiting mark.', 'Saved with its manifest.', 'Read back when nothing changed.'), 'apply', 'applied'),
    step('saved', 'The result', T('What was made and where it is saved.', 'Regions times windows, the windows\' shape.', 'The proposed folder of saved results.', 'Recompute to make it again.')),
    step('group-save', 'Preview and saving', T('The span, the saved results and Apply together.', 'The preview is short; Apply is the whole.', 'Nothing else is computed on the whole recording.', 'Live effects only on the span.')),
    step('config-block', 'The configuration', T('The configuration these settings produce.', 'The same whether it runs here or on a cluster.', 'Its extraction object is the bundle\'s extraction block; W and _proposed sit beside it.', 'No code reads the block as a whole today; the one call that would take it is proposed.')),
    step('config-copy', 'Copy it', T('Copy the configuration.', 'To paste it into the project\'s file.', 'On a cluster the one call is proposed.', 'python -m sbitool run <project>.json'), 'copy', 'copied'),
    step('status-steps', 'Applied', T('The status bar says it was applied.', 'Its chip opens the State page.', 'Each step says where and when.', 'And whether it is saved.'))],
    'detail': 'Every result is saved and read back when its manifest (the values that produced it) matches; the provenance mark says computed now, saved, or read from the saved results with the date. The waits are simulated, seeded and growing with the size of the request.'})
TOURS.append({'id': 'expand', 'title': 'Expanded views', 'about': 'the stack of every electrode, choosing some on the probe, the time window, the overlaid traces', 'minutes': 4, 'steps': [
    step('centre', 'Start', START('raw voltage, a loaded model'), 'startStandard', 'standardReady'),
    step('centre', 'Expand the raw voltage', T('Expand the raw voltage.', 'Every electrode stacked.', 'Only the rows in view are computed.', 'Scroll for all.'), 'expandRaw', 'zoomRaw'),
    step('zoom', 'The expanded view', T('One panel takes the middle.', 'Its own controls above it.', 'The rail and the pages still work.', 'Escape returns.')),
    step('tzoom-z', 'Zoom in time', T('Zoom in five times.', 'The window narrows inside the span.', 'Wheel over the view, or + and -.', 'Shared by every time panel.'), 'zx5', 'zx5'),
    step('tzoom-z', 'Fit', T('Fit the whole span again.', 'Or double click.', 'Limits: 5 ms on raw voltage.', 'A view choice.'), 'fit', 'fitted'),
    step('pick-mode', 'Choose some', T('Show only the region\'s electrodes.', 'The probe appears to choose others.', 'A view choice.', 'It changes nothing in the regions.'), 'pickRegion', 'pickRegion'),
    step('probe', 'The probe', T('Click or drag on the probe to choose.', 'Shift for a rectangle.', 'Arrow keys and Space too.', 'Marked as on the probe panel.')),
    step('probe-ops', 'Quick choices', T('All, none, invert, this region.', 'In probe order.', 'Row by row.', 'A view choice.')),
    step('probe-legend', 'The marks', T('What each mark means, with the counts.', 'Five shapes.', 'Not colour alone.', 'Above the upper threshold is proposed.')),
    step('row-height', 'Row height', T('The height of each row.', 'From 16 to 80 px.', 'At most 41 rows drawn at once.', 'A view choice.')),
    step('hover', 'Where you point', T('The electrode under the pointer.', 'Its row, column and place.', 'Its place in um.', 'From the probe.')),
    step('cap', 'How many', T('How many are chosen and drawn.', 'Scroll for all.', 'The rest are computed when scrolled to.', 'With the waiting mark.')),
    step('stack', 'The stack', T('Every chosen electrode on one time axis.', 'The spikes as dots.', 'The threshold dashed.', 'From the saved detections.')),
    step('zoom-back', 'The way back', T('This button returns to the panels.', 'So does Escape.', 'The arrangement as it was.', 'The window is kept.')),
    step('centre', 'Back', T('Go back to the panels.', 'The arrangement as it was.', 'Nothing recomputed.', 'A view choice.'), 'back', 'notZoom'),
    step('centre', 'Expand the trace', T('Expand the smoothed trace.', 'Larger, with other regions overlaid.', 'The windows\' boundaries.', 'A view choice.'), 'expandTrace', 'zoomTrace'),
    step('overlays', 'Regions overlaid', T('Overlay other regions.', 'Each region a line.', 'The first in the accent.', 'A view choice.')),
    step('zoom-trace', 'The large trace', T('The regions\' traces on the span.', 'With the windows\' boundaries.', 'Computed for the regions chosen.', 'Saved as computed.')),
    step('centre', 'Back', T('Go back to the panels.', 'The arrangement as it was.', 'Nothing recomputed.', 'The tour ends here.'), 'back', 'notZoom')],
    'detail': 'Expanding the raw voltage or the raster shows every chosen electrode stacked, detected only for the rows in view; expanding the trace overlays the regions. The time window is shared by every time panel, expanded or not.'})
TOURS.append({'id': 'layers', 'title': 'Layers, the model and explanations', 'about': 'the four layers, a loaded or prepared model, the Explanations switch', 'minutes': 3, 'steps': [
    step('centre', 'Start', START('the guided layer, raw voltage'), 'startGuided', 'guidedReady'),
    step('layers', 'Standard', T('Choose the standard layer.', 'More settings and statistics are listed.', 'The explanations say more.', 'Every layer has explanations.'), 'layerStandard', 'isStandard'),
    step('layers', 'Expert', T('Choose the expert layer.', 'The code\'s keys appear under each setting.', 'Formulas in the explanations.', 'Proposed items say so.'), 'layerExpert', 'isExpert'),
    step('layers', 'Author', T('Choose the author layer.', 'For someone preparing a model.', 'Settings become editable while a model is prepared.', 'And what must match.'), 'layerAuthor', 'isAuthor'),
    step('explain-switch', 'Explanations on', T('Turn the explanations on.', 'An "i" appears beside each setting.', 'Off by default: labels, values and units only.', 'Running text only when asked.'), 'explainOn', 'explainOn'),
    step('rail-settings', 'Open Settings', T('Open the Settings page.', 'Each setting with its i.', 'Pick one.', 'Any page works the same.'), 'pageSettings', 'pageSettings'),
    step('ctl-w_size_s', 'Explain a setting', T('Open the explanation of the bin width.', 'It appears at the foot of the page.', 'At the current layer\'s level of detail.', 'In a panel\'s options, at their foot.'), 'selBin', 'selBin'),
    step('explain-card', 'The explanation', T('The explanation of the setting, at the foot of the page.', 'What it does, what it changes, its typical values.', 'Its formula and where the code reads it.', 'What must match.')),
    step('sheet-foot', 'At the foot of the page', T('A page shows an explanation at its foot.', 'The page scrolls above it.', 'Its own close button, or Escape.', 'One explanation at a time.')),
    step('workflow', 'An i outside a page', T('Explain the workflow: its i is in the top bar.', 'Its explanation opens in a card above the status bar.', 'An i in a panel\'s options explains at the popover\'s foot.', 'Every i shows its text somewhere on the screen.'), 'explainWf', 'explainWf'),
    step('bar-card', 'The card above the status bar', T('The explanation of the workflow.', 'Closed by its button or Escape.', 'At the current layer\'s level of detail.', 'The same texts as everywhere.')),
    step('rail-settings', 'Back to Settings', T('Open the Settings page again.', 'The model\'s mode is in its Source group.', 'Read-only or editable.', 'Depending on the layer.'), 'pageSettings', 'pageSettings'),
    step('ctl-model', 'Preparing a model', T('Say a model is being prepared.', 'The settings become editable here.', 'A loaded model\'s values are read-only.', 'Without simulated data no model is loaded.'), 'modePreparing', 'isPreparing'),
    step('ctl-model', 'A loaded model', T('Say a model is loaded again.', 'Its values come back.', 'Edits are set aside.', 'Read-only.'), 'modeLoaded', 'isLoaded'),
    step('explain-switch', 'Explanations off', T('Turn the explanations off.', 'Labels, values and units only.', 'The default in working layouts.', 'Nothing else changes.'), 'explainOff', 'explainOff'),
    step('layers', 'Back to guided', T('Choose the guided layer again.', 'The fewest settings.', 'The plainest explanations.', 'The tour ends here.'), 'layerGuided', 'isGuided')],
    'detail': 'The layer decides which settings, statistics and pages\' items are listed and how much an explanation says. With the explanations off, the layout has no running text.'})
TOURS.append({'id': 'look', 'title': 'Motion, palettes and the way on', 'about': 'pausing motion, the palettes, the tutorials and the links', 'minutes': 2, 'steps': [
    step('centre', 'Start', START('raw voltage, a loaded model'), 'startStandard', 'standardReady'),
    step('topbar', 'The top bar', T('One row: the layout, the workflow, the link, then the layers and the view switches.', 'Nothing else.', 'The same in every working layout.', 'Minimal.')),
    step('pause', 'Pause motion', T('Pause every motion.', 'Nothing moves; the waiting mark is drawn still.', 'Also when the system asks for reduced motion.', 'Computations go on.'), 'pauseOn', 'isPaused'),
    step('pause', 'Resume', T('Resume motion.', 'The waiting mark turns again.', 'Only while something computes.', 'And the page is visible.'), 'pauseOff', 'notPaused'),
    step('palettes', 'A palette', T('Choose the olive palette.', 'The panels follow.', 'Each palette has three ramps for the maps.', 'Colour only where it carries a value or a state.'), 'palOlive', 'palOlive'),
    step('palettes', 'Back to rose', T('Choose rose again.', 'The default palette.', 'For this page only.', 'Nothing else changes.'), 'palRose', 'palRose'),
    step('link-analysis', 'Data analysis', T('This link opens the data-analysis layout.', 'Electrode, culture, spikes and bursts, on the preprocessed recording.', 'In this prototype it starts from the same recording; the selection is not carried over.', 'The tour stays here.')),
    step('tutorials', 'The tutorials', T('Open the list of tutorials.', 'Each says what it covers.', 'A tour waits for you at each step.', 'Do it for me performs a step.'), 'tourList', 'tourList'),
    step('tour-list', 'The list', T('Every tour of this layout.', 'With its length.', 'Pick one to start it.', 'Its written page follows the same steps.')),
    step('link-explainer', 'How preprocessing works', T('This link opens the explainer.', 'The same rules, animated, step by step.', 'Each stage with its formula.', 'The tour stays here.')),
    step('link-main', 'The main view', T('This link opens the main view.', 'Where a model is applied.', 'It reads the windows made here.', 'The tour stays here.')),
    step('tutorials', 'Close the list', T('Close the list.', 'Back to the panels.', 'The tutorials stay one click away.', 'At the foot of the rail.'), 'tourListOff', 'tourListOff')],
    'detail': 'Pause motion stops every animation. The palettes are the viewer\'s four, each with two quiet secondary hues, a reserved "in order" colour, the flag colour and three sequential ramps for the maps. The tutorials list holds the links to the explainer and the main view.'})

DATA = ('The ' + SYN + ': the synthetic project\'s simulated bank (bin 0.01 s, W 18000 bins, 180 s), whose true parameters are known '
        'because the simulator drew them; it has no raw voltage, so the recordings shown are illustrative.')
out = {'frame': 'PrepBench.dc.html', 'data': DATA, 'tours': [{k: v for k, v in t.items() if k != 'detail'} for t in TOURS]}
json.dump(out, open(OUT_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=True)

L = ['# The preprocessing workbench', '',
     'A tutorial for the workbench page. The tutorials open from the last button of the rail, at its foot (the question mark below the pages). This page follows the tours step by step; you can follow it without them.', '',
     '## Purpose', '',
     'The workbench prepares one recording for a model, from raw voltage (spike detection first) or from spike trains, up to the smoothed '
     'trace and the windows. Its panels show the effect of every setting live on a short part of the recording; its pages hold every '
     'option: the recording\'s metadata and state as SpikeInterface reports them, the settings and the configuration they produce, the '
     'compliance with the simulated data, and the arrangement of the panels. Applying to the whole recording is a separate action whose '
     'result is saved.', '',
     '## How the screen is organised', '',
     'At rest the screen shows a top bar of one row (the layout\'s name, the workflow, the link to the data-analysis layout, the four '
     'layers, Explanations, Pause motion, the palettes), the rail of icons on the left, the panels in the middle and a status bar of one '
     'row. A click on a rail icon opens its page beside the rail; a second click, Escape or the close button closes it. A panel\'s '
     'header holds its name, where its data came from, its own options and the expand button.', '',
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
