"""Writes tours/analysis.tours.json and tours/analysis.md: the data-analysis layout's tutorials (shared/tour_rt.js
format) and the written page that follows them step for step. Each step: (target, title, action, expect, guided,
standard, expert, author). What is said of the synthetic data was read in hpc/pipeline/projects/synth/synth.json
(synthetic.builder: provider "bench", fs 100.0, T_win 180.0, n_neurons 100): the windows are simulated directly, so
there are no electrodes, no probe and no spike detection. What is said of the recording was read in an_build.py
(its chain and the package's detection) and of the libraries in their source (see an_core.js).
ASCII only in the page. Usage: python3 make_tours.py"""
import io
import json
import re

PROTO = '/home/claude/work/proto/'
NAMES = json.load(open(PROTO + 'shared/names.json', encoding='utf8'))
SYN = NAMES['presets']['synth']
DATA = ('%s: the synthetic project, whose true parameters are known because its windows are simulated. It has no electrodes, '
        'no probe and no spike detection (each window pools 100 simulated neurons), so these tours run on the illustrative '
        'recording of this page, made from a fixed seed and labelled as such.' % SYN)


def S(target, title, action, expect, g, s, e, a):
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    return st


def same(t):
    return (t, t, t, t)


SYN_G = ('Do it for me chooses "%s". It has no electrodes, so the screen keeps its illustrative recording, culture_01, labelled as such.' % SYN)
SYN_S = ('"%s" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike '
         'detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.' % SYN)
SYN_E = ('"%s" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. '
         'Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and '
         're-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package.' % SYN)
SYN_A = SYN_E + ' The analysis does not depend on the simulated data: there is no compliance page here.'

T = []
T.append({'id': 'first', 'title': 'A first look at the culture', 'about': 'The four analyses, the panels, the status bar', 'minutes': 5, 'steps': [
    S('top', 'Start from the tutorial data', 'setupGuided', 'guidedReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('centre', 'Only panels', None, None,
      'The middle of the screen holds panels only: each shows one view of the recording.',
      'At rest the screen shows the top bar, the rail, the panels and the status bar; every option lives in a page or in a panel\'s own options.',
      'The panels sit in eight zones, two rows of four; a panel stretches into free zones below it first, then to its right.',
      'The arrangement is a small description of which panel sits in which zone, saved with the session.'),
    S('p-map', 'The map', None, None,
      'The map shows the probe from above; each square is an electrode, coloured by how fast it fires.',
      'One cell per electrode, coloured by the chosen statistic over the span; electrodes left out are drawn as empty marks, never as zero.',
      'The firing rate is n / (t1 - t0) in Hz over the span [t0, t1), as Session.statistics computes it.',
      'The map is a view only: nothing on it enters the configuration.'),
    S('map-scale', 'The colour scale', None, None,
      'Light to dark: least to most. The two numbers are the ends of the scale.',
      'The scale gives the statistic, the two end values and the unit; holes are counted beside it.',
      'One sequential ramp of seven steps per kind of quantity: rates and counts, bursts, intervals and regularity.',
      'A value v on [lo, hi] takes t = (v - lo) / (hi - lo), clipped to [0, 1], between the seven steps; hi = lo takes step 4.'),
    S('p-raster', 'The raster', None, None,
      'Each row is one electrode; each dot is one spike, in time from left to right.',
      'One row per analysed electrode, the first at the bottom, as SpikeInterface\'s raster draws it; bursts are marked behind the dots.',
      'The raster follows plot_rasters: one row per unit (here per electrode) at the index of unit_ids, time_range as the axis limits.',
      'The spike trains are those the workbench saved: detected by the package on the band-passed, re-referenced recording.'),
    S('p-trace', 'The trace under it', None, None,
      'Under the raster, on the same time axis, the activity of all those electrodes together.',
      'The pooled trace of the raster\'s electrodes, smoothed; it follows the raster\'s time view and selection.',
      'The code\'s region trace: counts in bins of 20 ms summed over the electrodes, Gaussian smoothing of 40 ms, divided by their number.',
      'It is computed with the code\'s own rule (windows.traces), here on the raster\'s electrodes instead of a region.'),
    S('p-well', 'The whole well', None, None,
      'How the statistic is spread over the electrodes: a histogram, with the middle value and the middle half marked.',
      'The distribution over the analysed electrodes, its median, its quartiles and how many electrodes it counts.',
      'Quartiles as numpy.quantile computes them (linear); electrodes where the statistic is undefined are not counted.',
      'Excluded electrodes and those outside the rate thresholds are never counted.'),
    S('status', 'The status bar', None, None,
      'At the bottom: the recording, the part of it analysed, and what is being computed.',
      'The recording and its duration, the span, the preprocessing steps applied (each opens the State page) and the current computation.',
      'The step chips are read from the recording object; the job on the right shows the waiting mark while it runs.',
      'No compliance mark here: the analysis does not depend on the simulated data.'),
    S('analyses', 'One electrode', 'modeElectrode', 'isElectrode',
      'Choose Electrode beside the layout\'s name.', 'Electrode: one electrode, its spike train, its intervals, its bursts, its place on the probe.',
      'Each analysis is a default arrangement of the same panels.', 'The arrangement of each analysis comes from the shared panel registry.'),
    S('p-train', 'Its spike train', None, None,
      'Each dot is one spike of this electrode; the shaded bands are its bursts.',
      'The spikes are drawn as dots on the electrode\'s line, the bursts as bands with their start and end.',
      'Bursts by the MaxInterval method with five thresholds; the train shares the raster\'s time view.',
      'The bursts are defined, not yet in the package: the frame computes them from the definition.'),
    S('p-isi', 'Its intervals', None, None,
      'How long the electrode waits between spikes, as a histogram.',
      'The distribution of the inter-spike intervals, one row per selected electrode, in ms.',
      'As plot_isi_distribution: edges numpy.arange(0, window_ms, bin_ms), a density; at the defaults 99 bins, the last edge 99 ms.',
      'The library draws each unit\'s whole train; restricting the intervals to the span is the tool\'s own.'),
    S('p-bursts', 'Its bursts', None, None,
      'The list of bursts: when each starts, how long it lasts, how many spikes.',
      'Each row a burst of the selection: electrode, start, duration, spikes. Click a row to see it on the train.',
      'Phase 1 cuts at intervals above b, phase 2 merges gaps below g, phase 3 keeps bursts of at least m spikes and D_min seconds.',
      'With g <= b phase 2 never merges, so it is inactive at the defaults.'),
    S('p-summary', 'The numbers', None, None,
      'The numbers of this electrode: spikes, rate, bursts.',
      'The summary of the current analysis: one electrode here, the selection or the whole well in the others.',
      'Count, rate and CV are Session.statistics\'; mean ISI and the burst numbers are computed by the frame.',
      'Mean ISI and the burst statistics are defined and not yet in the package.'),
    S('analyses', 'The bursts of the culture', 'modeBursts', 'isBursts',
      'Choose Bursts.', 'Bursts: the bursts found, their count, rate, duration and size, on the raster and on the probe.',
      'The map shows the burst rate in bursts per minute.', 'The burst rate is K / ((t1 - t0) / 60).'),
    S('analyses', 'The spikes', 'modeSpikes', 'isSpikes',
      'Choose Spikes.', 'Spikes: counts, rates and intervals, per electrode and over the well.',
      'The ISI view shows the selected electrodes, or the electrode in focus.', 'The span decides every number.'),
    S('analyses', 'Back to the culture', 'modeCulture', 'isCulture',
      'Choose Culture.', 'Culture: the map, the raster, the pooled trace and the whole well.',
      'The raster and the trace share columns, so the trace lies exactly under the raster.', 'The default analysis at opening is Culture.'),
]})
T.append({'id': 'panels', 'title': 'Panels and their options', 'about': 'A panel\'s own options, hover, expand, zoom', 'minutes': 5, 'steps': [
    S('top', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('more-map', 'Open the map\'s options', 'moreMap', 'moreMap',
      'Press the three dots in the map\'s header.', 'Each panel\'s three dots open its own options, and only those.',
      'The options of one panel never live elsewhere, except the ones the Settings page repeats.', 'The options are part of the view, not of the configuration.'),
    S('pop-map', 'Choose the statistic', 'statCv', 'isCv',
      'Choose CV of the ISIs.', 'The CV of the intervals: how irregular the firing is; it needs at least 4 spikes.',
      'scipy.stats.variation(np.diff(t)) for n >= 4, as Session.statistics; the ramp changes to the one of intervals and regularity.',
      'An electrode with fewer than 4 spikes in the span is a hole for this statistic.'),
    S('pop-map', 'Interpolated', 'mapInterp', 'isInterp',
      'Choose Interpolated: the map becomes smooth between electrodes.', 'Between electrodes the value is interpolated; a cell next to a hole stays empty.',
      'Bilinear on the grid, checked against RegularGridInterpolator; SpikeInterface\'s activity map triangulates instead.',
      'Nothing is interpolated through a hole, so the holes are never filled with invented values.'),
    S('pop-map', 'Smoothed', 'mapSmooth', 'isSmooth',
      'Choose 60 um of smoothing.', 'The map is smoothed with a Gaussian of the chosen width.',
      'A normalised convolution G[V] / G[M], kept where G[M] >= 0.5 inside the defined part; G is gaussian_filter.',
      'The smoothing is for viewing only.'),
    S('pop-map', 'A fixed colour range', 'mapFixed', 'isFixed',
      'Choose Fixed: the colours keep the same meaning when the data change.', 'Fixed: you set the two ends; values outside are clipped to them.',
      'The data\'s own range is the smallest and largest value among the analysed electrodes.', 'Use a fixed range to compare spans or recordings.'),
    S('p-map', 'Hover an electrode', 'hoverMap', 'hovering',
      'Point at an electrode: its number and value appear.', 'The hover names the electrode and its value, or why it is a hole.',
      'The value shown is the per-electrode value, also in the interpolated mode.', 'The hover reads the same statistics as the map.'),
    S('more-map', 'Close the options', 'moreClose', 'moreClosed',
      'Press the three dots again.', 'A second press, Escape or another panel\'s dots close it.', 'One popover at a time.', 'Nothing of it is saved.'),
    S('expand-raster', 'Expand a view', 'expandRaster', 'rasterExpanded',
      'Press the expand button of the raster: it takes the whole centre.', 'Expand shows one panel over the whole centre; press it again to restore.',
      'The arrangement is not changed by an expand.', 'Escape restores the arrangement too.'),
    S('expand-raster', 'Restore', 'collapse', 'collapsed', *same('Press the button again: the arrangement comes back.')),
    S('p-raster', 'Zoom with the wheel', 'wheelZoom', 'wheelZoomed',
      'Turn the wheel over the raster: it zooms around the pointer.', 'The wheel zooms in time around the pointer; shift and the wheel pans.',
      'The trace and the spike train follow the same time view.', 'The view never leaves the span; the shortest view is 5 ms.'),
    S('p-raster', 'Drag to pan', 'dragPan', 'dragged', *same('Drag the raster sideways to move along the recording.')),
    S('p-raster', 'Fit', 'fitT', 'isFitT', 'Double-click to see the whole span again.', 'Double-click, the 0 key or Fit shows the whole span.',
      'In plot_rasters this is time_range: it only sets the axis limits.', 'The time view is for viewing only.'),
    S('more-raster', 'The raster\'s options', 'moreRaster', 'moreRaster',
      'Open the raster\'s options.', 'Order, the electrodes shown, the bursts, the time view.',
      'The library\'s names appear beside them in the expert and author layers.', 'They are the analysis\'s settings, not the configuration\'s.'),
    S('pop-raster', 'Order by position', 'orderPos', 'orderPos',
      'Choose By position.', 'By position: by row, then by column of the probe.',
      'sort_by_depth in the library orders by y alone; row then column is the tool\'s own. On this grid both orders coincide with the ids.',
      'The library needs unit locations from a SortingAnalyzer for sort_by_depth; here the positions are the contacts\'.'),
    S('more-raster', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
]})
T.append({'id': 'electrode', 'title': 'One electrode', 'about': 'Choose an electrode, its train, its intervals, exclusion', 'minutes': 5, 'steps': [
    S('top', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('analyses', 'Electrode', 'modeElectrode', 'isElectrode', *same('Choose the Electrode analysis.')),
    S('p-probe', 'Pick an electrode', 'pickBusy', 'oneSel',
      'Click one electrode on the probe.', 'A click selects one electrode and puts it in focus; shift-click adds one, a drag selects a rectangle.',
      'Arrow keys move the focus, space toggles it; the wheel zooms the probe.', 'Selection is for viewing; it changes nothing by itself.'),
    S('p-train', 'Its spike train', None, None,
      'Its spikes as dots and its bursts as bands.', 'The train of the electrode in focus over the span.',
      'Only spikes inside the span are used: a burst crossing an end is seen by its part inside.', 'The thresholds are absolute times.'),
    S('more-train', 'Another electrode', 'moreTrain', 'moreTrain',
      'Open the train\'s options: the arrows move to the next electrode.', 'The arrows step through the analysed electrodes; bursts can be hidden.',
      'The time view is shared with the raster and the trace.', 'Nothing is saved.'),
    S('pop-train', 'Step through the electrodes', None, None, *same('The two arrows move the focus to the previous or the next analysed electrode.')),
    S('more-train', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
    S('more-isi', 'The ISI view\'s options', 'moreIsi', 'moreIsi',
      'Open the options of the ISI view.', 'The window and the bin of the histogram, in ms.',
      'window_ms 100 and bin_ms 1.0 by default, the library\'s.', 'The same two values are in the Settings page.'),
    S('pop-isi', 'A wider window', 'isiWide', 'isiWide',
      'Do it for me sets a window of 200 ms with bins of 2 ms.', 'A wider window shows longer intervals; a wider bin smooths the histogram.',
      'Intervals at or beyond the last edge are not counted; the density is normalised over those that are.', 'Computed under the waiting mark, then saved.'),
    S('p-isi', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
    S('more-probe', 'The probe\'s options', 'moreProbe', 'moreProbe',
      'Open the probe\'s options.', 'Selection, exclusion, the ids, the zoom.',
      'The thresholds shown there are the workbench\'s: 0.1 Hz below, none above.', 'Excluding here is the same exclusion as in the workbench.'),
    S('pop-probe', 'Leave electrodes out', 'exclTop', 'exclThree',
      'Do it for me excludes the three busiest electrodes.', 'An excluded electrode leaves the map, the raster, the trace and the well; it becomes a hole.',
      'An excluded electrode is treated as one below the lower threshold.', 'In the application the exclusions travel to the workbench.'),
    S('pop-probe', 'Include them again', 'inclAll', 'exclNone', *same('Press Include all.')),
    S('pop-probe', 'Zoom the probe', 'probeZoom', 'probeZoomed', *same('Use + or the wheel over the probe to zoom it.')),
    S('pop-probe', 'Fit the probe', 'probeFit', 'probeFit', *same('Press Fit.')),
    S('p-summary', 'Its numbers', 'moreClose', 'moreClosed',
      'The summary gives the electrode\'s numbers.', 'Spike count, rate, CV, mean ISI and the burst numbers over the span.',
      'Mean ISI is (s_n - s_1) / (n - 1), defined for n >= 2.', 'Mean ISI and bursts are computed by the frame, not yet in the package.'),
]})
T.append({'id': 'bursts', 'title': 'The bursts', 'about': 'Bursts on the raster, the list, the thresholds', 'minutes': 5, 'steps': [
    S('top', 'Start from the tutorial data', 'setupExpert', 'expertReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('analyses', 'Bursts', 'modeBursts', 'isBursts', *same('Choose the Bursts analysis.')),
    S('p-raster', 'Bursts on the raster', None, None,
      'The coloured bars behind the dots are bursts.', 'Each burst is a bar from its first to its last spike on the electrode\'s row.',
      'MaxInterval with a = 0.17 s, b = 0.3 s, g = 0.2 s, D_min = 0.01 s, m = 3 by default.', 'Defined; not yet in the package.'),
    S('bursts-list', 'The list', None, None,
      'Every burst of the electrodes in view, in time order.', 'Start, duration and spikes per burst; the selected electrodes only when some are selected.',
      'The list is computed with the statistics of the span.', 'The numbers enter neither the extraction, nor the windows, nor the training.'),
    S('more-bursts', 'The panel\'s options', 'moreBursts', 'moreBursts', *same('Open the options of the bursts panel.')),
    S('pop-bursts', 'Per electrode', 'burstsPerEl', 'burstsPerEl',
      'Choose Per electrode.', 'Per electrode: the count, the rate per minute and the share of spikes in bursts.',
      'Share = sum of the bursts\' spikes / n, undefined only for n = 0.', 'No burst is a count and a rate of 0, not an undefined value.'),
    S('bursts-per', 'The table', None, None, *same('One row per electrode of the selection, or of the whole well.')),
    S('pop-bursts', 'The list again', 'burstsList', 'burstsList', *same('Choose The bursts.')),
    S('rail-settings', 'The thresholds', 'pageSettings', 'pageSettings',
      'Open Settings from the rail.', 'The five burst thresholds are in the Settings page.',
      'Their names in the definition are shown beside them: a, b, g, D_min, m.', 'Defined; not yet in the package.'),
    S('set-bursts', 'Let bursts merge', 'thMerge', 'thMerge',
      'Do it for me sets the smallest gap to 0.4 s.', 'With a gap larger than b, bursts close together merge into one.',
      'With g <= b phase 2 never merges; g = 0.4 s > b = 0.3 s makes it active.', 'The statistics are recomputed under the waiting mark.'),
    S('set-bursts', 'A value that is refused', 'thBad', 'thBad',
      'Do it for me sets b below a: the screen says the value is not applied.', 'The five values must satisfy 0 < a <= b, g >= 0, D_min >= 0, m >= 2.',
      'A refused set is kept as typed and not applied; the last valid one stays in use.', 'Nothing invalid ever reaches the numbers.'),
    S('set-bursts', 'Back to the defaults', 'thReset', 'thDefault', *same('Press Defaults.')),
    S('p-summary', 'The numbers of the bursts', None, None,
      'Over the electrodes: bursts, rate, share, duration and size.', 'Medians and quartiles over the analysed electrodes, or the selection.',
      'Duration is s_q - s_p of each burst; size is q - p + 1.', 'All are computed by the frame from the definition.'),
    S('sheet-close', 'The close button', None, None, *same('The close button, Escape or a second click on the rail closes the page.')),
    S('rail', 'Close the page', 'pageClose', 'pageClosed', *same('Close the page: the centre takes the room back.')),
]})
T.append({'id': 'pages', 'title': 'The pages of the submenu', 'about': 'Metadata, State, Settings, Arrangement', 'minutes': 7, 'steps': [
    S('top', 'Start from the tutorial data', 'setupExpert', 'expertReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('rail', 'The rail', None, None,
      'The narrow bar on the left opens the pages of this layout, one at a time.', 'One button per page: Metadata, State, Settings, Arrangement.',
      'A second click, Escape or the close button closes the page; the centre takes the room back.', 'There is no compliance page here.'),
    S('rail-meta', 'Metadata', 'pageMeta', 'pageMeta',
      'Open Metadata.', 'Everything the recording object holds, read through SpikeInterface.',
      'Recording, Channels, Annotations, Probe, Provenance, under the library\'s own key names.', 'The values were dumped from a real SpikeInterface object.'),
    S('meta-filter', 'Filter the keys', 'metaFilter', 'metaFiltered', *same('Type "gain" in the filter: only the matching keys stay.')),
    S('meta-filter', 'Clear the filter', 'metaClear', 'metaClear', *same('Empty the filter.')),
    S('rail-state', 'State', 'pageState', 'pageState',
      'Open State.', 'Which preprocessing produced what is analysed: the chain in the recording object, then the tool\'s steps.',
      'The band-pass and the reference are proposed for the tool; the package applies none today.', 'is_filtered is an annotation the filter sets.'),
    S('state-list', 'The chain as a list', None, None,
      'The steps in the form the library reads back.', 'The list of steps, innermost first, each with its name and its arguments.',
      'apply_preprocessing_pipeline rebuilds the chain from this list; the prototype\'s script checked it.', 'This is the form in which the preprocessing travels to the cluster.'),
    S('state-steps', 'The tool\'s steps', None, None, *same('Detection, spike trains, exclusion and the rest: where each was done and whether it is saved.')),
    S('rail-settings', 'Settings', 'pageSettings', 'pageSettings', *same('Open Settings.')),
    S('set-span', 'A shorter span', 'spanShort', 'spanShort',
      'Do it for me analyses the part from 5 to 15 s.', 'Every number is computed on the spikes with t0 <= t < t1.',
      'The thresholds of the workbench use the whole recording\'s rates.', 'The span is the analysis\'s, not the configuration\'s.'),
    S('set-isi', 'The ISI view', None, None, *same('The window and the bin of the ISI view, with the library\'s names.')),
    S('set-raster', 'Order of the raster', 'orderPos', 'orderPos', *same('Choose By position.')),
    S('set-thresholds', 'The workbench\'s thresholds', None, None,
      'Which electrodes the workbench leaves out.', 'Below 0.1 Hz an electrode is not analysed; the upper threshold is proposed and off.',
      'MFR_e = N_e / T_rec over the whole recording.', 'They are set in the workbench, read-only here.'),
    S('set-span', 'The whole recording', 'spanWhole', 'spanWhole', *same('Press Whole recording.')),
    S('rail-arrange', 'Arrangement', 'pageArrange', 'pageArrange',
      'Open Arrangement.', 'Eight zones, two rows of four; the panels; the presets.',
      'A zone with free room below or to its right stretches into it, downwards first.', 'Kept for the session in this prototype.'),
    S('zones', 'Empty a zone', 'zoneEmpty', 'zoneEmpty', *same('Press the cross of zone 6.')),
    S('zones', 'Choose a zone', 'zonePick', 'zonePicked', *same('Click zone 6.')),
    S('panel-list', 'Put a panel there', 'zoneAssign', 'zoneAssigned', *same('Choose Bursts: it goes to zone 6.')),
    S('presets', 'A preset', 'presetCulture', 'presetCulture', *same('Choose the Culture preset.')),
    S('presets', 'My arrangement', 'presetMine', 'presetMine', *same('Choose My arrangement: yours comes back.')),
    S('arrange-json', 'As it is saved', None, None, *same('The arrangement as the small description it would be saved as.')),
    S('presets', 'Back to the preset', 'presetCulture', 'presetCulture', *same('Choose Culture again.')),
    S('rail', 'Close the page', 'pageClose', 'pageClosed', *same('Close the page.')),
]})
T.append({'id': 'screen', 'title': 'Working with the screen', 'about': 'Layers, explanations, motion, palettes, the workflow, the link', 'minutes': 5, 'steps': [
    S('top', 'Start from the tutorial data', 'setupGuided', 'guidedReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('layers', 'More detail', 'layerStandard', 'isStandard',
      'Choose Standard.', 'The layer decides which options a page shows and how much an explanation says.',
      'Expert adds the library\'s names and what is the tool\'s own.', 'Author adds what must match.'),
    S('explain-switch', 'Explanations', 'explOn', 'explOn',
      'Turn Explanations on: small "i" buttons appear.', 'Off by default: then only labels, values and units are shown.',
      'An explanation is shown at the current layer\'s level of detail.', 'The texts are shared by every frame.'),
    S('rail-settings', 'Open Settings', 'pageSettings', 'pageSettings', *same('Open Settings.')),
    S('set-bursts', 'Read one explanation', 'explPick', 'explPicked', *same('Press an "i": the explanation appears at the foot of the page.')),
    S('explain-card', 'An explanation outside a page', 'explBar', 'explBar',
      'The "i" beside the four analyses shows its explanation in a card above the status bar.', 'An "i" outside an open page or popover shows its text in the card above the status bar; its Close button or Escape closes it.',
      'Every "i" shows its explanation somewhere on the screen: the sheet\'s foot, the popover\'s foot, or this card.', 'The card holds one explanation at a time.'),
    S('explain-switch', 'Explanations off', 'explOff', 'explOff', *same('Turn Explanations off again.')),
    S('pause', 'Pause motion', 'pauseOn', 'paused', *same('Press Pause motion: the waiting mark stands still.')),
    S('pause', 'Resume', 'pauseOff', 'notPaused', *same('Press Resume motion.')),
    S('palettes', 'Another palette', 'palOlive', 'palOlive', *same('Choose the olive dot.')),
    S('palettes', 'Back', 'palRose', 'palRose', *same('Choose the rose dot.')),
    S('workflow', 'The workflow', 'wfOpen', 'wfOpen', *same('Press the workflow chip: the list of workflows opens.')),
    S('workflow-list', 'The list', None, None, *same('Five workflows, the same as in the viewer.')),
    S('workflow', 'Choose one', 'wfPick', 'wfPicked',
      'Choose Preprocess a recording.', 'The analysis is the same in every workflow: it reads the preprocessed recording.',
      'The workflow decides the steps of the viewer.', 'Nothing of the analysis depends on it.'),
    S('link', 'The workbench', None, None,
      'This button opens the preprocessing workbench.', 'In the application the recording, the span, the selection and the exclusions travel with you.',
      'In this prototype each screen starts from the same seeded recording; its hover text says so.', 'The two layouts are linked both ways.'),
    S('status-state', 'The steps applied', None, None, *same('Each chip opens the State page.')),
    S('status-job', 'What is computed', None, None,
      'While something computes, the mark turns here and in the panel.', 'The waiting mark, with what is computed; the controls stay usable.',
      'The wait is simulated in the prototype and labelled so.', 'A newer request replaces an older one.'),
    S('more-map', 'Recompute', 'moreMap', 'moreMap', *same('Open the map\'s options.')),
    S('pop-map', 'Recompute it', 'recompute', 'recomputed',
      'Press Recompute: the statistics are computed again.', 'Each view says where its numbers come from: computed now, or read from the saved results.',
      'Saved results are proposed: a folder beside the recordings, one manifest per result.', 'A result is read back only when its manifest matches.'),
    S('tutorials', 'The tutorials', 'pageTours', 'pageTours', *same('The last button of the rail, at its foot, opens the list of every tour of this screen.')),
    S('tours-links', 'Other screens', None, None, *same('Under the list: the explainer of preprocessing and the main view.')),
    S('rail', 'Close the list', 'pageClose', 'pageClosed', *same('Close the page.')),
    S('layers', 'Author', 'layerAuthor', 'isAuthor', *same('Choose Author.')),
    S('layers', 'Guided again', 'layerGuided', 'isGuided', *same('Choose Guided.')),
]})
TOURS = {'frame': 'Analysis', 'data': DATA, 'tours': T}
json.dump(TOURS, open(PROTO + 'tours/analysis.tours.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def asc(t):
    t = t.replace('’', "'").replace('–', '-').replace('·', '-').replace('µ', 'u')
    assert re.match(r'^[\x00-\x7f]*$', t), t
    return t


md = io.StringIO()
md.write('# The data-analysis layout: a tutorial\n\n')
md.write('The tutorials open from the last button of the rail, at its foot: it lists the tours of this screen, and a running tour shows each step in a card beside its target.\n\n')
md.write('The data-analysis layout analyses one preprocessed recording: the spike trains after detection and exclusion. '
         'Four analyses sit beside the layout\'s name: Electrode (one electrode), Culture (the whole well), Spikes (counts, rates, intervals) '
         'and Bursts. Each is an arrangement of the same panels: the probe, the map, the whole well, the spike train, the raster, the pooled '
         'trace, the ISI distribution, the bursts and the summary. Every option lives in a page of the rail (Metadata, State, Settings, '
         'Arrangement) or in a panel\'s own options.\n\n')
md.write('## The data\n\n' + asc(DATA) + ' The recording, culture_01, is 30 s of a seeded signal on a 12 x 12 patch of electrodes at a 60 um pitch, '
         'written to a file, read with SpikeInterface, band-passed (300 to 3000 Hz, a Butterworth of order 2 applied forward and backward) and '
         're-referenced (the median of each probe row), with its spikes detected by the package.\n\n')
for k, t in enumerate(T):
    md.write('## Tour %d: %s\n\n%s (%d minutes).\n\n' % (k + 1, t['title'], asc(t['about']), t['minutes']))
    for i, s in enumerate(t['steps']):
        md.write('%d. **%s.** %s\n' % (i + 1, asc(s['title']), asc(s['text']['standard'])))
    md.write('\n**In more detail.** ' + asc(' '.join(s['text']['expert'] for s in t['steps'] if s['text']['expert'] != s['text']['standard'])) + '\n\n')
open(PROTO + 'tours/analysis.md', 'w', encoding='ascii').write(md.getvalue())
print('tours:', len(T), 'with', sum(len(t['steps']) for t in T), 'steps; page written')
