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
DATA = ('The tours run on the tutorial recording that comes with the tool: while a tour runs it takes the place of your '
        'recording, and when the tour ends your recording comes back.')


def S(target, title, action, expect, g, s, e, a):
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    return st


def same(t):
    return (t, t, t, t)


SET_G = 'Do it for me sets the screen as the tour expects it. While a tour runs, the screen shows the tutorial recording (the status bar says "tutorial data").'
SET_S = SET_G + ' It is 12 s of a 12 x 12 patch of electrodes at a 60 um pitch.'
SET_E = SET_S + ' Its voltage was band-passed (300-3000 Hz, order 2) and re-referenced (the median of each probe row) before the spikes were detected.'
SET_A = SET_E + ' The analysis does not depend on the data the model was trained on.'

T = []
T.append({'id': 'first', 'title': 'A first look at the culture', 'about': 'The three analyses and their panels', 'minutes': 5, 'steps': [
    S('top', 'Start', 'setupGuided', 'guidedReady', SET_G, SET_S, SET_E, SET_A),
    S('centre', 'Only panels', None, None,
      'The middle of the screen holds panels only: each shows one view of the recording.',
      'At rest the screen shows the top bar, the rail, the panels and the status bar; every option lives in a page of the rail or in a panel\'s own options.',
      'The panels sit in an arrangement of columns and rows; a panel that keeps the probe\'s shape is only as tall as it needs.',
      'The arrangement is saved as a small description of which panel sits in which slot.'),
    S('p-map', 'The map', None, None,
      'The map shows the probe from above; each square is an electrode, coloured by how fast it fires. Its outline says whether it is analysed.',
      'One cell per electrode, coloured by the chosen statistic over the span; the outline says the status: green analysed, dashed below the rate threshold, crossed excluded.',
      'The firing rate is n / (t1 - t0) in Hz over the span [t0, t1); removed electrodes are left empty.',
      'The map is a view only: nothing on it enters the configuration.'),
    S('map-scale', 'The colour scale', None, None,
      'Light to dark: least to most. The two numbers are the ends of the scale.',
      'The scale gives the statistic, the two end values, the unit and how many electrodes are removed from the map.',
      'One sequential ramp of seven steps per kind of quantity: rates and counts, bursts, intervals and regularity.',
      'A value v on [lo, hi] takes t = (v - lo) / (hi - lo), clipped to [0, 1], between the seven steps.'),
    S('p-stats', 'Every statistic at once', None, None,
      'One box per statistic: each dot is one electrode, the box holds the middle half of them, the line is the middle value, n says how many.',
      'Box plots of every statistic computed, each on its own scale and unit, every electrode a dot and n beside the box; point at one for its five numbers. With a second recording open, Compare (the panel\'s options) puts both on one axis per statistic.',
      'Quartiles as numpy.quantile computes them; whiskers reach the most extreme values within 1.5 interquartile ranges; the dots can be limited to those beyond the whiskers. A comparison computes the other recording over its own span with the same burst thresholds; no test is made.',
      'Only the analysed electrodes on which a statistic is defined are counted.'),
    S('p-raster', 'The raster', None, None,
      'Each row is one electrode; each dot is one spike, in time from left to right.',
      'One row per analysed electrode, the first at the bottom; the header switches to the raw traces.',
      'One row per unit (here per electrode) at its index, the time view as the axis limits.',
      'The spike trains are those the package detected on the preprocessed voltage.'),
    S('p-trace', 'The trace under it', None, None,
      'A low strip under the raster: the activity of all those electrodes together, on the same time axis.',
      'The pooled trace of the raster\'s electrodes, smoothed; it follows the raster\'s time view and selection.',
      'The code\'s region trace: counts in 20 ms bins summed over the electrodes, Gaussian smoothing of 40 ms, divided by their number.',
      'It can also be drawn over the raster (the raster\'s options).'),
    S('status', 'The status bar', None, None,
      'At the bottom: the recording, the part of it analysed, and what is being computed.',
      'The recording and its duration, the span, the preprocessing steps applied (each opens the State page) and the current computation.',
      'While a tour runs it says "tutorial data".', 'The waiting mark turns while something is computed; the controls stay usable.'),
    S('analyses', 'The spikes', 'modeSpikes', 'isSpikes',
      'Choose Spikes beside the layout\'s name.', 'Spikes: the map, the whole well, the raster and the ISI distribution.',
      'Each analysis is a default arrangement of the same panels.', 'The arrangements are listed in the Arrangement page.'),
    S('p-well', 'The whole well', None, None,
      'How the statistic is spread over the electrodes: a histogram, with the middle value and the middle half marked.',
      'The distribution over the analysed electrodes, its median, its quartiles and how many electrodes it counts; it can be smoothed.',
      'The smoothing is a Gaussian kernel density with Scott\'s bandwidth times a factor.', 'Excluded electrodes and those outside the rate thresholds are never counted.'),
    S('p-isi', 'The intervals of one electrode', None, None,
      'How long the picked electrode waits between spikes, as a histogram.',
      'The distribution of the inter-spike intervals of the electrode picked on the probe or the map, in ms.',
      'Edges numpy.arange(0, window_ms, bin_ms), a density; at the defaults 99 bins, the last edge 99 ms.',
      'Only the spikes inside the span are used.'),
    S('analyses', 'The bursts', 'modeBursts', 'isBursts',
      'Choose Bursts.', 'Bursts: the map of the burst rate, the box plots, the raster with the bursts shaded, the list of bursts.',
      'Bursts by the MaxInterval method with five thresholds.', 'The burst rate is K / ((t1 - t0) / 60).'),
    S('p-bursts', 'The list of bursts', None, None,
      'The bursts of the picked electrode: when each starts, how long it lasts, how many spikes.',
      'Each row a burst of the electrode picked; click a row to see it on the raster.',
      'Phase 1 cuts at intervals above b, phase 2 merges gaps below g, phase 3 keeps bursts of at least m spikes and D_min seconds.',
      'With g <= b phase 2 never merges, so it is inactive at the defaults.'),
    S('analyses', 'Back to the culture', 'modeCulture', 'isCulture', *same('Choose Culture.')),
]})
T.append({'id': 'panels', 'title': 'Panels and their options', 'about': 'Options, hover, expand, zoom, raw traces', 'minutes': 6, 'steps': [
    S('top', 'Start', 'setupStandard', 'standardReady', SET_G, SET_S, SET_E, SET_A),
    S('more-map', 'Open the map\'s options', 'moreMap', 'moreMap',
      'Press the three dots in the map\'s header.', 'Each panel\'s three dots open its own options, and only those.',
      'Every option is also in the Analysis page of the rail.', 'The options are part of the view, not of the configuration.'),
    S('pop-map', 'Choose the statistic', 'statCv', 'isCv',
      'Choose CV of the ISIs.', 'The CV of the intervals: how irregular the firing is; it needs at least 4 spikes.',
      'scipy.stats.variation(np.diff(t)) for n >= 4, as the package computes it; the ramp changes with the kind of quantity.',
      'An electrode with fewer than 4 spikes in the span is removed from the map for this statistic.'),
    S('pop-map', 'Interpolated', 'mapInterp', 'isInterp',
      'Choose Interpolated: the map becomes smooth between electrodes and fades towards the removed ones.',
      'Between electrodes the value is interpolated; towards a removed electrode the colour fades into the background.',
      'The removed electrodes are filled from their neighbours, then interpolated bilinearly; the opacity is the interpolated mask.',
      'The fill never widens the scale: its values stay within their neighbours\' range.'),
    S('pop-map', 'Smoothed', 'mapSmooth', 'isSmooth', *same('Choose 60 um of smoothing: a Gaussian of that width blurs the colour and the fade alike.')),
    S('p-map', 'Point at an electrode', 'hoverMap', 'hovering', *same('Point at an electrode: its number and value appear.')),
    S('more-map', 'Close the options', 'moreClose', 'moreClosed', *same('Press the three dots again; Escape closes them too.')),
    S('expand-raster', 'Expand a view', 'expandRaster', 'rasterExpanded', *same('Press the expand button of the raster: it takes the whole centre.')),
    S('expand-raster', 'Restore', 'collapse', 'collapsed', *same('Press the button again: the arrangement comes back.')),
    S('p-raster', 'Zoom with the wheel', 'wheelZoom', 'wheelZoomed',
      'Turn the wheel over the raster: it zooms around the pointer.', 'The wheel zooms in time around the pointer; shift and the wheel pans.',
      'The trace and the spike train follow the same time view.', 'The view never leaves the span; the shortest view is 5 ms.'),
    S('p-raster', 'Drag to pan', 'dragPan', 'dragged', *same('Drag the raster sideways to move along the recording.')),
    S('p-raster', 'Fit', 'fitT', 'isFitT', *same('Double-click to see the whole span again.')),
    S('raster-view', 'The raw traces', 'rawView', 'isRaw',
      'Choose Raw traces in the raster\'s header: the voltage of each electrode, with its spikes as dots.',
      'The preprocessed voltage of the raster\'s electrodes, one row each, on the same time axis; the spikes are dots on the trace.',
      'A long view draws, per pixel column, the smallest and the largest sample it covers.', 'The traces are the recording\'s own samples after the preprocessing.'),
    S('raster-view', 'Back to the raster', 'rasterView', 'isRasterView', *same('Choose Raster.')),
    S('more-raster', 'The raster\'s options', 'moreRaster', 'moreRaster', *same('Open the raster\'s options: order, electrodes, bursts, the trace, the time view.')),
    S('pop-raster', 'Show the bursts', 'burstsOn', 'burstsShown', *same('Choose Shown: each burst becomes a shaded stripe on its electrode\'s row.')),
    S('pop-raster', 'The trace over the raster', 'overlayOn', 'overlayOn',
      'Choose Overlay: the trace is drawn over the raster.', 'The pooled trace over the raster, on the same time axis, with its own scale at the right edge.',
      'With the overlay on, the separate trace panel is not needed.', 'The overlay is the same trace as the strip.'),
    S('pop-raster', 'Overlay off', 'overlayOff', 'overlayOff', *same('Choose Off.')),
    S('more-raster', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
]})
T.append({'id': 'electrode', 'title': 'One electrode', 'about': 'Pick an electrode: its train, its intervals, its bursts', 'minutes': 5, 'steps': [
    S('top', 'Start', 'setupStandard', 'standardReady', SET_G, SET_S, SET_E, SET_A),
    S('centre', 'Panels of one electrode', 'layoutElectrode', 'electrodeLayout',
      'Do it for me places the probe and the panels of one electrode.', 'The spike train, the ISI distribution and the bursts follow the electrode picked on the probe or the map.',
      'Any panel can go in any slot (the Arrangement page).', 'This arrangement becomes "My arrangement".'),
    S('p-probe', 'Pick an electrode', 'pickBusy', 'oneSel',
      'Click one electrode on the probe.', 'A click picks one electrode; shift-click adds one to the selection, a drag selects a rectangle.',
      'Arrow keys move, space toggles; the wheel zooms the probe.', 'Selection is for viewing; it changes nothing by itself.'),
    S('probe-legend', 'The outlines', None, None,
      'The outline of each electrode says its status; the row under the probe counts them.',
      'Green: analysed; dashed: below the rate threshold; crossed: excluded by you; dotted: above an upper threshold when one is set.',
      'The rate threshold is the workbench\'s, 0.1 Hz over the whole recording.', 'The upper threshold is proposed.'),
    S('p-train', 'Its spike train', None, None, *same('Its spikes as dots on a line; the bursts as shaded bands when shown.')),
    S('more-train', 'Another electrode', 'moreTrain', 'moreTrain', *same('Open the train\'s options: the arrows move to the previous or next analysed electrode.')),
    S('pop-train', 'Step through', None, None, *same('The arrows step through the analysed electrodes; the time view is shared with the raster.')),
    S('more-train', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
    S('more-isi', 'The ISI view\'s options', 'moreIsi', 'moreIsi', *same('Open the options of the ISI view: the window and the bin, in ms.')),
    S('pop-isi', 'A wider window', 'isiWide', 'isiWide',
      'Do it for me sets a window of 200 ms with bins of 2 ms.', 'A wider window shows longer intervals; a wider bin smooths the histogram.',
      'Intervals at or beyond the last edge are not counted; the density is normalised over those that are.', 'Computed under the waiting mark, then saved.'),
    S('more-isi', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
    S('p-bursts', 'Its bursts', None, None, *same('The list of its bursts: start, duration, number of spikes.')),
    S('more-probe', 'The probe\'s options', 'moreProbe', 'moreProbe', *same('Open the probe\'s options: selection, exclusion, the ids, the zoom.')),
    S('pop-probe', 'Leave electrodes out', 'exclTop', 'exclThree',
      'Do it for me excludes the three busiest electrodes.', 'An excluded electrode leaves the map, the raster, the trace and the statistics; its outline is crossed.',
      'An excluded electrode is treated as one below the rate threshold.', 'In the application the exclusions travel to the workbench.'),
    S('pop-probe', 'Include them again', 'inclAll', 'exclNone', *same('Press Include all.')),
    S('pop-probe', 'Zoom the probe', 'probeZoom', 'probeZoomed', *same('Use + or the wheel over the probe to zoom it.')),
    S('pop-probe', 'Fit the probe', 'probeFit', 'probeFit', *same('Press Fit.')),
    S('more-probe', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
]})
T.append({'id': 'bursts', 'title': 'The bursts', 'about': 'Stripes, the list, the thresholds', 'minutes': 5, 'steps': [
    S('top', 'Start', 'setupExpert', 'expertReady', SET_G, SET_S, SET_E, SET_A),
    S('analyses', 'Bursts', 'modeBursts', 'isBursts', *same('Choose the Bursts analysis.')),
    S('p-raster', 'Bursts as stripes', None, None,
      'The shaded stripes on the raster are bursts.', 'Each burst is a band on its electrode\'s row from its first spike to its last.',
      'MaxInterval with a = 0.17 s, b = 0.3 s, g = 0.2 s, D_min = 0.01 s, m = 3 by default.', 'The burst numbers enter neither the extraction, nor the windows, nor the training.'),
    S('bursts-list', 'The list', None, None, *same('The bursts of the picked electrode, in time order.')),
    S('more-bursts', 'The panel\'s options', 'moreBursts', 'moreBursts', *same('Open the options of the bursts panel.')),
    S('pop-bursts', 'Per electrode', 'burstsPerEl', 'burstsPerEl',
      'Choose Per electrode.', 'Per electrode: the count, the rate per minute and the share of spikes in bursts.',
      'Share = the bursts\' spikes / n, undefined only for n = 0.', 'No burst is a count and a rate of 0, not an undefined value.'),
    S('bursts-per', 'The table', None, None, *same('One row per electrode of the selection, or of the whole well.')),
    S('pop-bursts', 'The list again', 'burstsList', 'burstsList', *same('Choose The bursts.')),
    S('more-bursts', 'Close', 'moreClose', 'moreClosed', *same('Close the options.')),
    S('rail-params', 'The analysis parameters', 'pageParams', 'pageParams',
      'Open Analysis from the rail.', 'Every parameter of the analysis, in four groups: Electrode, Culture, Spikes, Bursts.',
      'A parameter appears in one page only; a panel\'s options repeat those that concern it.', 'These are the analysis\'s parameters, not the configuration\'s.'),
    S('set-bursts', 'Let bursts merge', 'thMerge', 'thMerge',
      'Do it for me sets the smallest gap to 0.4 s.', 'With a gap larger than b, bursts close together merge into one.',
      'With g <= b phase 2 never merges; g = 0.4 s > b = 0.3 s makes it active.', 'The statistics are recomputed under the waiting mark.'),
    S('set-bursts', 'A value that is refused', 'thBad', 'thBad',
      'Do it for me sets b below a: the page says the value is not applied.', 'The five values must satisfy 0 < a <= b, g >= 0, D_min >= 0, m >= 2.',
      'A refused set is kept as typed and not applied; the last valid one stays in use.', 'Nothing invalid ever reaches the numbers.'),
    S('set-bursts', 'Back to the defaults', 'thReset', 'thDefault', *same('Press Defaults.')),
    S('rail', 'Close the page', 'pageClose', 'pageClosed', *same('Close the page: the centre takes the room back.')),
]})
T.append({'id': 'pages', 'title': 'The pages of the rail', 'about': 'Metadata, State, Settings, Analysis, Arrangement', 'minutes': 7, 'steps': [
    S('top', 'Start', 'setupExpert', 'expertReady', SET_G, SET_S, SET_E, SET_A),
    S('rail', 'The rail', None, None,
      'The narrow bar on the left opens the pages of this layout, one at a time; the tutorials are its last button.',
      'Metadata, State, Settings, Analysis, Arrangement; a second click, Escape or the close button closes the page.',
      'There is no compliance page here: the analysis does not depend on the model\'s training data.', 'The page open is part of the session.'),
    S('rail-meta', 'Metadata', 'pageMeta', 'pageMeta',
      'Open Metadata.', 'Everything the recording holds, under plain names: the recording, its channels, its annotations, its probe, how it was built.',
      'In the expert and author layers the library\'s own name of each item is shown under its plain name.', 'The values are printed as Python prints them.'),
    S('meta-filter', 'Filter', 'metaFilter', 'metaFiltered', *same('Type "rate" in the filter: only the matching items stay.')),
    S('meta-filter', 'Clear the filter', 'metaClear', 'metaClear', *same('Empty the filter.')),
    S('rail-state', 'State', 'pageState', 'pageState',
      'Open State.', 'Which preprocessing produced what is analysed: the band-pass and the reference, then the steps after the voltage.',
      'The band-pass and the reference are proposed for the tool; the package applies none today.', 'The list below is the form in which the preprocessing travels to the cluster.'),
    S('state-list', 'The chain as a list', None, None, *same('The steps in the form the library reads back and rebuilds the preprocessing from.')),
    S('state-steps', 'After the voltage', None, None, *same('Detection, spike trains, exclusion, binning and smoothing: where each was done and whether it is saved.')),
    S('rail-settings', 'Settings', 'pageSettings', 'pageSettings', *same('Open Settings: the recording, the span, the saved results.')),
    S('set-rec', 'The recording', None, None, *same('The folder of your recordings and, when there are several, the chooser; the same chooser sits beside the layout\'s name.')),
    S('set-span', 'A shorter span', 'spanShort', 'spanShort',
      'Do it for me analyses the part from 2 to 9 s.', 'One slider with two handles: every number is computed on the spikes with t0 <= t < t1.',
      'The thresholds of the workbench use the whole recording\'s rates.', 'The span is the analysis\'s, not the configuration\'s.'),
    S('set-span', 'The whole recording', 'spanWhole', 'spanWhole', *same('Drag the handles to the ends: the whole recording.')),
    S('set-saved', 'Saved results', None, None, *same('Everything computed is saved beside the recordings and read back when nothing changed.')),
    S('rail-params', 'Analysis', 'pageParams', 'pageParams', *same('Open Analysis: every parameter of the analysis.')),
    S('set-electrode', 'Electrode', None, None, *same('The window and the bin of the ISI view.')),
    S('set-culture', 'Culture', None, None, *same('The map\'s statistic, mode, smoothing and colour range; the whole well\'s bins and smoothing; the raster\'s order and electrodes.')),
    S('set-spikes', 'Which statistics', 'noCount', 'noCount', *same('Do it for me turns the spike count off: it leaves the box plots and the map\'s choices.')),
    S('set-spikes', 'All of them', 'allStats', 'allStats', *same('Turn every statistic on again.')),
    S('rail-arrange', 'Arrangement', 'pageArrange', 'pageArrange',
      'Open Arrangement.', 'A miniature of the main view, the panels, the predefined arrangements.',
      'Slots are numbered column by column, top to bottom.', 'The arrangement is saved with the session.'),
    S('mini', 'Pick a slot', 'slotPick', 'slotPicked', *same('Click slot 4 in the miniature.')),
    S('panel-list', 'Put a panel there', 'slotAssign', 'slotAssigned', *same('Choose Whole well: it goes to slot 4.')),
    S('thumbs', 'Another arrangement', 'arrThree', 'arrThree', *same('Choose Three above a main: the raster takes its one wide place, the map and the box plots the small ones; the trace finds no wide place and is listed as not placed.')),
    S('presets', 'A preset', 'presetCulture', 'presetCulture', *same('Choose Culture.')),
    S('presets', 'My arrangement', 'presetMine', 'presetMine', *same('Choose My arrangement: yours comes back.')),
    S('arrange-json', 'As it is saved', None, None, *same('The arrangement as the small description it would be saved as.')),
    S('presets', 'Back to the preset', 'presetCulture', 'presetCulture', *same('Choose Culture again.')),
    S('rail', 'Close the page', 'pageClose', 'pageClosed', *same('Close the page.')),
]})
T.append({'id': 'screen', 'title': 'Working with the screen', 'about': 'Layers, explanations, motion, palettes, recordings', 'minutes': 5, 'steps': [
    S('top', 'Start', 'setupGuided', 'guidedReady', SET_G, SET_S, SET_E, SET_A),
    S('rec', 'Your recordings', None, None,
      'Beside the layout\'s name: the recording\'s file name; with several recordings it opens the list.',
      'The recordings are the files found in the folder you gave; during a tour the tutorial recording takes their place.',
      'Whether a file holds voltage or spike trains is read from it and shown in Metadata.', 'Each recording keeps its own saved results.'),
    S('layers', 'More detail', 'layerStandard', 'isStandard',
      'Choose Standard.', 'The layer decides which options a page shows and how much an explanation says.',
      'Expert adds the library\'s names of the options and of the metadata.', 'Author adds what must match.'),
    S('explain-switch', 'Explanations', 'explOn', 'explOn',
      'Turn Explanations on: small "i" buttons appear.', 'Off by default: then only labels, values and units are shown.',
      'An explanation is shown at the current layer\'s level of detail.', 'The texts are shared by every screen.'),
    S('rail-params', 'Open Analysis', 'pageParams', 'pageParams', *same('Open the Analysis page.')),
    S('set-bursts', 'Read one explanation', 'explPick', 'explPicked', *same('Press an "i": the explanation appears at the foot of the page.')),
    S('explain-card', 'An explanation outside a page', 'explBar', 'explBar', *same('The "i" beside the analyses shows its explanation in a card above the status bar; Close or Escape closes it.')),
    S('explain-switch', 'Explanations off', 'explOff', 'explOff', *same('Turn Explanations off again.')),
    S('pause', 'Pause motion', 'pauseOn', 'paused', *same('Press Pause motion: the waiting mark stands still.')),
    S('pause', 'Resume', 'pauseOff', 'notPaused', *same('Press Resume motion.')),
    S('palettes', 'Another palette', 'palOlive', 'palOlive', *same('Choose the olive dot.')),
    S('palettes', 'Back', 'palRose', 'palRose', *same('Choose the rose dot.')),
    S('workflow', 'The workflow', 'wfOpen', 'wfOpen', *same('Press the workflow chip: the list of workflows opens.')),
    S('workflow-list', 'The list', None, None, *same('Five workflows, the same as in the viewer; the analysis is the same in each.')),
    S('workflow', 'Choose one', 'wfPick', 'wfPicked', *same('Choose Preprocess a recording.')),
    S('link', 'The workbench', None, None, *same('This button opens the preprocessing workbench; the recording, the span, the selection and the exclusions travel with you.')),
    S('status-state', 'The steps applied', None, None, *same('Each chip opens the State page.')),
    S('status-job', 'What is computed', None, None, *same('While something computes, the mark turns here and in the panel; a newer request replaces an older one.')),
    S('more-map', 'Recompute', 'moreMap', 'moreMap', *same('Open the map\'s options.')),
    S('pop-map', 'Recompute it', 'recompute', 'recomputed',
      'Press Recompute: the statistics are computed again.', 'Each panel says where its numbers come from: computed now, or read from the saved results.',
      'Saved results are proposed: a folder beside the recordings, one manifest per result.', 'A result is read back only when its manifest matches.'),
    S('tutorials', 'The tutorials', 'pageTours', 'pageTours', *same('The last button of the rail, at its foot, lists every tour of this screen.')),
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
md.write('The data-analysis layout analyses preprocessed recordings: the spike trains after detection and exclusion, and the preprocessed voltage. '
         'Three analyses sit beside the layout\'s name: Culture (the whole well), Spikes (counts, rates, intervals) and Bursts. Each is an arrangement '
         'of the same panels: the probe, the map, the whole well, the statistics (box plots), the raster and its raw traces, the pooled trace, the spike train, '
         'the ISI distribution, the bursts and the summary. Every option lives in a page of the rail (Metadata, State, Settings, Analysis, Arrangement) or in a panel\'s own options.\n\n')
md.write('## The data\n\nThe recordings of this prototype, culture_01 (30 s) and culture_02 (24 s), and the tutorial recording (12 s) are generated by the prototype\'s own scripts '
         '(an_planted.js and an_build.py): a seeded voltage on a 12 x 12 patch of electrodes at a 60 um pitch, written to a file, read with SpikeInterface, '
         'band-passed (300 to 3000 Hz, a Butterworth of order 2 applied forward and backward) and re-referenced (the median of each probe row), with its spikes '
         'detected by the package. ' + asc(DATA) + '\n\n')
for k, t in enumerate(T):
    md.write('## Tour %d: %s\n\n%s (%d minutes).\n\n' % (k + 1, t['title'], asc(t['about']), t['minutes']))
    for i, s in enumerate(t['steps']):
        md.write('%d. **%s.** %s\n' % (i + 1, asc(s['title']), asc(s['text']['standard'])))
    md.write('\n**In more detail.** ' + asc(' '.join(s['text']['expert'] for s in t['steps'] if s['text']['expert'] != s['text']['standard'])) + '\n\n')
open(PROTO + 'tours/analysis.md', 'w', encoding='ascii').write(md.getvalue())
print('tours:', len(T), 'with', sum(len(t['steps']) for t in T), 'steps; page written')
