"""Writes tours/inspect.tours.json and tours/inspect.md: the data inspector's tutorials (shared/tour_rt.js format) and
the written page that follows them step for step. Each step: (target, title, action, expect, guided, standard,
expert, author). What is said of the synthetic data was read in hpc/pipeline/projects/synth/synth.json
(synthetic.builder: provider "bench", fs 100.0, T_win 180.0, n_neurons 100) and hpc/joint/stage1/
bench_burst_provider.py (BenchBurstProvider.__call__: the windows are the smoothed population count of the
n_neurons simulated neurons divided by n_neurons; "The bench has no electrodes and no detection model").
ASCII only in the page. Usage: python3 make_tours.py"""
import io
import json
import re

PROTO = '/home/claude/work/proto/'
NAMES = json.load(open(PROTO + 'shared/names.json', encoding='utf8'))
SYN = NAMES['presets']['synth']
DATA = ('%s: the synthetic project, whose true parameters are known because its windows are simulated. It has no electrodes, '
        'no probe and no spike detection (each window pools 100 simulated neurons), so these tours run on the illustrative '
        'recordings of this page, made from a fixed seed and labelled as such.' % SYN)


def S(target, title, action, expect, g, s, e, a):
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    return st


SYN_G = ('Choose "%s". It has no electrodes: its windows come from 100 simulated neurons pooled together, so the screen shows '
         'six illustrative recordings instead, labelled as such.' % SYN)
SYN_S = ('Choose "%s". The synthetic project simulates its windows directly, so their true parameters are known; it has no probe, '
         'no electrodes and no spike detection. The tours therefore use the page\'s illustrative recordings.' % SYN)
SYN_E = ('Choose "%s" (the synthetic project: bench generator, 100 neurons, 100 Hz, windows of 180 s, each the pooled smoothed '
         'count divided by the 100 neurons). Nothing of it maps onto electrodes, so the illustrative folder is used, made from fixed seeds.' % SYN)
SYN_A = SYN_E + ' A model prepared on the synthetic data has no electrode thresholds to match; one prepared for recordings does.'

T = []
T.append({'id': 'first', 'title': 'A first look at a recording', 'about': 'Open a recording, read its probe, see one electrode', 'minutes': 4, 'steps': [
    S('source', 'Start from the tutorial data', 'setupGuided', 'guidedReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('left-panel', 'The panel of the data', None, None,
      'On the left: the folder, its recordings, the part of the recording used, and the saved results.',
      'The left panel holds the source, the folder and its recordings, the span of the statistics, the saved results and the probe\'s facts.',
      'Each value there has its explanation when the explanations are on; the panel can be hidden.',
      'Nothing in this panel is part of the model; the folder is named in the project\'s configuration.'),
    S('folder', 'The folder', None, None,
      'The recordings live in a folder; the tool lists what it finds there and reads one recording at a time.',
      'The folder is named, not loaded: the tool lists its recordings and reads one on demand. The path and the list here are illustrative.',
      'Listing a folder is proposed, not built: today the code reads one recording path given to it (sbitool/windows.py from_file).',
      'Listing a folder is proposed, not built. The configuration names the folder of the recordings once for the whole project.'),
    S('recordings', 'Open a raw recording', 'pickRec3', 'rec3Ready',
      'Click culture_03.h5. It is raw voltage, so the tool first finds the spikes in it; the waiting mark shows the progress.',
      'Open culture_03.h5 (raw voltage). Its spikes are detected electrode by electrode while the waiting mark runs; the controls stay usable.',
      'Opening raw voltage runs the model\'s detection: SpikeInterface by_channel, threshold 5 times the MAD noise level, 1 ms sweep, noise on 20 random chunks of 500 ms with seed 0. The wait is simulated and includes this page\'s own detection.',
      'Opening raw voltage runs the detection the model declares (its extraction.detection); the user cannot override it.'),
    S('probe', 'Read the probe', None, None,
      'Each disc is an electrode, drawn where it sits on the probe. Its colour shows how fast it fires.',
      'The electrodes are drawn on their grid, one cell per pitch of 60 um. The colour is the firing rate over the span.',
      'The colour is n / (t1 - t0) in Hz over the span [t0, t1), as Session.statistics computes it; the grid is the 12 x 12 patch drawn.',
      'The colour is the span\'s rate, Session.statistics; the thresholds below use the whole recording\'s rate instead.'),
    S('scale', 'The colour scale', None, None,
      'Light to strong: slow to fast. The numbers at the two ends are the slowest and the fastest electrode, in Hz.',
      'The scale runs from the smallest to the largest value among the electrodes that have one, in the statistic\'s unit.',
      'The ends are the minimum and maximum over the electrodes with a value; electrodes without one are drawn as an empty ring.',
      'The scale is per recording and per span; it is a display choice only.'),
    S('legend', 'The marks', None, None,
      'A dashed ring marks an electrode that fires too little to be used; a cross one you left out; a square one you selected.',
      'Each mark has a shape, not only a colour: dashed ring below the lower threshold, triangle above the upper one, cross excluded by hand, square selected; the counts follow.',
      'Below: MFR_e < theta over the whole recording; above: MFR_e > the upper threshold (proposed); by hand: your excluded set.',
      'The marks show exactly the sets passed to the partition: the excluded electrodes are removed before it, as windows.subregions does.'),
    S('probe', 'Select one electrode', 'selOne', 'oneSel',
      'Click one electrode on the probe.', 'Click one electrode; it is outlined by a square.',
      'A click selects one electrode; shift, ctrl or cmd and click adds or removes one.', 'Selection is for viewing and for excluding; it changes nothing by itself.'),
    S('traces', 'Its voltage and its spikes', None, None,
      'Below the probe its voltage appears, with a tick at each spike found. The tool reads the voltage while the mark turns.',
      'The selected electrode\'s voltage is read for the view shown (2 s by default) and drawn with its spikes as ticks.',
      'The voltage is drawn as its minimum and maximum per pixel column; it is read only for views of 4 s or less.',
      'The voltage is what the detection read; the ticks are its detected peaks, the spikes every later step uses.'),
    S('trace-tools', 'Spikes only', 'viewSpikes', 'isSpikes',
      'Choose "Spikes" to see only the spike trains.', 'Traces, Spikes or Both: the view of the selected rows.',
      'Spike trains need no voltage, so any length of view is drawn at once.', 'Spike-train sources have no voltage: only this view exists for them.'),
    S('right-panel', 'The panel of numbers', None, None,
      'On the right: the selected electrodes\' numbers and what will be used.',
      'The right panel holds the table of the selected electrodes, the exclusions and what enters the regions.',
      'In the expert and author layers it also holds the thresholds with the histogram of the rates.',
      'In the author layer it also says what belongs to the project\'s one configuration.'),
    S('regions', 'What enters the regions', None, None,
      'How many electrodes will be used, and whether there are enough to build the model\'s regions.',
      'Kept of all, and whether the regions can be formed: 9 regions of 9 electrodes need 81 valid electrodes, and the partition can need more.',
      'The extractor\'s partition_subregions on the kept electrodes; it refuses with InsufficientElectrodesError, which windows.subregions passes on.',
      'n_subsets and electrodes_per_subset are the model\'s; a recording that cannot give them is refused, never cut differently.'),
]})
T.append({'id': 'select', 'title': 'Selecting electrodes and viewing them', 'about': 'Click, add, rectangle, all, none, invert, keyboard; zoom and scroll', 'minutes': 4, 'steps': [
    S('source', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('recordings', 'Open culture_04.h5', 'pickRec4', 'rec4Ready',
      'Click culture_04.h5 and wait for the mark to finish.', 'Open culture_04.h5 (raw voltage); its spikes are detected first.',
      'The detection runs on all 144 electrodes of the patch; the progress counts electrodes.', 'The same detection as the model\'s, on this recording.'),
    S('probe', 'Drag a rectangle', 'selRect', 'rectSel',
      'Press on the probe and drag: every electrode inside the rectangle is selected.', 'Drag a rectangle on the probe to select the electrodes inside it.',
      'A drag of more than 4 px is a rectangle; with shift, ctrl or cmd held it adds to the selection.', 'Rectangles select by the electrodes\' centres.'),
    S('probe', 'Add one more', 'selAdd', 'multiSel',
      'Hold shift (or ctrl, or cmd) and click another electrode to add it.', 'Shift-, ctrl- or cmd-click adds an electrode, or removes it if it was selected.',
      'The selection is a set of electrode ids, kept sorted.', 'The selection is not saved in the configuration.'),
    S('sel-tools', 'Invert', 'selInvert', 'invSel',
      'Invert selects every electrode that was not selected.', '"Invert" swaps selected and not selected.', 'Invert: the complement within the recording\'s electrodes.', 'Invert then Exclude leaves out everything outside a chosen area.'),
    S('sel-tools', 'All', 'selAll', 'allSel', 'All selects every electrode.', '"All" selects every electrode of the recording.', 'All: every id of the recording.', 'All, then Include, clears every exclusion of the selection.'),
    S('sel-tools', 'None', 'selNone', 'noneSel', 'None clears the selection.', '"None" clears it; Escape on the probe does the same.', 'None: the empty set.', 'Clearing the selection changes nothing else.'),
    S('probe', 'From the keyboard', 'keyMove', 'keyMoved',
      'Click the probe, then use the arrow keys to move and space to select.',
      'With the probe focused, the arrow keys move a dotted focus, space selects or deselects it, Escape selects none, ctrl or cmd and A all.',
      'The focus moves on the grid and stops at its edges.', 'Everything the pointer does on the probe can be done from the keyboard.'),
    S('probe', 'Zoom the probe', 'probeZoom', 'probeZoomed',
      'Turn the mouse wheel over the probe: it zooms in around the pointer, so dense grids can be looked at closely.',
      'The wheel over the probe zooms it around the pointer; when zoomed, drag pans it (shift-drag still draws a selection rectangle).',
      'Probe zoom from 1 to 8 times; the zoomed probe always covers its box, so it cannot be lost. Clicks and rectangles still select the electrodes under the pointer.',
      'The probe\'s zoom is a display only; it changes nothing in what is computed.'),
    S('probe-zoom', 'Fit the probe', 'probeFit', 'probeFit',
      'Click "Fit" beside the probe to see all of it again.', '"Fit" (or a double-click on the probe, or 0 with the probe focused) returns to the whole probe; + and - zoom by 2.',
      'Fit resets the probe view to 1 times.', 'A display only.'),
    S('time-zoom', 'Zoom in on the time', 'zoomIn', 'zoomed',
      'Click "+" to see half as much time.', '"+" halves the window, "-" doubles it, "Fit" shows the whole span; the window and the zoom are written beside them.',
      'The window stays inside the span and is never shorter than 5 ms; zoom from the buttons and keys is around the centre.', 'The view is for looking only; it chooses nothing for the model.'),
    S('traces', 'Zoom with the wheel', 'wheelZoom', 'wheelZoomed',
      'Turn the wheel over the traces: they zoom around the pointer, and the moment under the pointer stays under it.',
      'One notch of the wheel zooms by 1.25 around the pointer; a trackpad zooms smoothly in proportion. Shift and the wheel, or a sideways swipe, pans in time.',
      'The instant under the pointer is kept (within a microsecond), except where the span\'s edge stops the view. The page does not scroll while the pointer is over the view.',
      'Zoom is kept on a fine grid, so zooming in and out again returns to exactly the same window.'),
    S('traces', 'Drag to pan', 'dragPan', 'dragged',
      'Press on the traces and drag sideways to move in time.', 'Dragging the traces pans the view; the voltage of the new window is read under the small waiting mark while the old one stays drawn.',
      'A drag of more than 2 px pans; a shorter press is no drag.', 'Panning never leaves the span.'),
    S('trace-tools', 'Pan with the arrows', 'scrollOn', 'scrolled',
      'Click the right arrow to move on in time.', 'The arrows move the view by half its length; with the view focused the left and right keys move it by a quarter.',
      'Every pan is clamped to the span.', 'Panning never leaves the span.'),
    S('traces', 'Voltage only', 'viewTraces', 'isTraces',
      'Choose "Traces" to see only the voltage.', '"Traces" draws the voltage alone; at most 16 rows are drawn, the lowest ids first.',
      'Each row is scaled to its own range; with more than 16 selected the note says how many are drawn.', 'The rows are the selection sorted by id.'),
    S('traces', 'Spikes as dots on the trace', 'viewBoth', 'isBoth',
      'Choose "Both": each spike found is a dot on the trace, at its peak.', '"Both" draws each detected spike as a dot on the voltage, at the spike\'s sample and the voltage there.',
      'The dot is at t = s / fs and at v(s), the sample the detection chose; when several fall in one pixel column only the most negative is drawn.', 'The dots are the spikes every later step uses.'),
    S('dot-legend', 'Several spikes in one dot', None, None,
      'Zoomed far out, spikes close together share one dot; point at it to read how many.', 'Pointing at a dot shows "n spikes" when it stands for several in one pixel column, or the spike\'s time.',
      'One dot per pixel column and row: the extreme value among the spikes in it.', 'A display only.'),
    S('time-zoom', 'Fit', 'fitT', 'isFitT',
      'Click "Fit" to see the whole span again.', '"Fit", a double-click on the traces or 0 shows the whole span; past 4 s the voltage is not drawn and the spikes become ticks.',
      'Fit is a zoom of 1: the window is exactly the span.', 'A display only.'),
    S('table', 'The selected electrodes\' numbers', None, None,
      'The table lists each selected electrode with its numbers.', 'One row per selected electrode: count, rate, CV, noise and peak amplitude over the span.',
      'Up to 64 rows are listed; the rest are counted.', 'The table is a display; nothing in it enters the configuration.'),
]})
T.append({'id': 'stats', 'title': 'The statistics of each electrode', 'about': 'Count, rate, CV, noise, peak amplitude, burst; the span', 'minutes': 4, 'steps': [
    S('source', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('recordings', 'Open a spike-train recording', 'pickRec2', 'rec2Ready',
      'Click culture_02_spikes: its spikes were found elsewhere, so there is nothing to detect.', 'A spike-train source is used as it is: no detection, no voltage.',
      'Spike trains arrive through si.read (a sorting) or the extractor\'s files (ptrain); their sample indices are used unchanged.', 'Spike trains should have been detected as the training data were; the tool cannot check that.'),
    S('stat-chips', 'Spike count', 'statCount', 'isCount',
      'Choose "Count": the number of spikes of each electrode in the span.', 'Count: n_e, the spikes with t0 <= t < t1.', 'Session.statistics "n".', 'Built in the code: Session.statistics.'),
    S('stat-chips', 'Regularity (CV)', 'statCv', 'isCv',
      'Choose "CV": how irregular the spikes are. Electrodes with fewer than four spikes have no value.', 'CV of the inter-spike intervals: their spread over their mean, defined from 4 spikes.',
      'scipy.stats.variation(np.diff(t)), std with ddof 0 over the mean, for n >= CV_MIN_SPIKES = 4, None otherwise.', 'Built in the code: Session.statistics "isi_cv".'),
    S('recordings', 'Open a raw recording', 'pickRec1', 'rec1Ready',
      'Now click culture_01.h5, which is raw voltage.', 'Noise and amplitude exist only for raw voltage; open culture_01.h5.', 'The detection runs first, as before.', 'The same detection as the model\'s.'),
    S('stat-chips', 'Noise level', 'statNoise', 'isNoise',
      'Choose "Noise": how large the background noise of each electrode is.', 'Noise: the MAD noise level of the whole recording, which the detection threshold multiplies.',
      'Proposed for display: get_noise_levels (mad, 20 chunks of 500 ms, seed 0) inside detect_peaks; si.from_recording discards it today.', 'Proposed: not kept by the code today; in the recording\'s own units.'),
    S('stat-chips', 'Peak amplitude', 'statAmp', 'isAmp',
      'Choose "Amplitude": the typical size of the spikes found.', 'Peak amplitude: the median voltage at the electrode\'s detected peaks in the span; negative.',
      'Proposed for display: the by_channel amplitude traces[sample, channel], median over the span\'s peaks; its size is above 5 times the noise.', 'Proposed: discarded by si.from_recording today.'),
    S('stat-chips', 'Burst statistic', 'statBurst', 'isBurst',
      'The burst statistic is not defined yet, so nothing is shown for it.', 'Its definition has not been chosen: no number and no formula are shown.',
      'No code computes it; a definition is to be proposed and confirmed first.', 'Not defined yet; nothing has to match it.'),
    S('span', 'Choose a span', 'spanShort', 'spanShort',
      'Set the span to 5 to 15 s: the numbers are computed again on that part only.', 'The statistics follow the span [t0, t1); a new span is computed under the waiting mark and saved.',
      'Session._span: 0 <= t0 < t1 <= duration; the statistics use the spikes with t0 <= t < t1. The thresholds keep the whole recording\'s rates.', 'The span chooses what is shown; the regions always use the whole recording.'),
    S('saved', 'Where the numbers came from', None, None,
      'Each view says whether its numbers were just computed or read back from saved results.', '"computed now" just after a computation, "read from the saved results" with the date when they were saved before.',
      'Proposed layout: sbitool_cache/ in the folder, one sub-folder per recording, a manifest per result; read back only when it matches.', 'Proposed, not built: the code saves nothing between sessions today.'),
    S('span', 'Back to the whole recording', 'spanWhole', 'spanWhole',
      'Click "Whole recording": those numbers were saved, so there is no wait.', 'A span computed before is read from the saved results at once.',
      'The saved statistics are keyed by recording and span.', 'A saved result is reused only when what produced it is unchanged.'),
]})
T.append({'id': 'exclude', 'title': 'Leaving electrodes out', 'about': 'Exclude, include, and when the regions are refused', 'minutes': 3, 'steps': [
    S('source', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('recordings', 'Open culture_02_spikes', 'pickRec2', 'rec2Ready', 'Click culture_02_spikes.', 'Open culture_02_spikes (spike trains).', 'No detection: the trains are read as they are.', 'The same rules apply to any source.'),
    S('exclusion', 'Exclude four electrodes', 'exclTop', 'exclFour',
      'Select the four fastest electrodes and click "Exclude selected".', '"Exclude selected" leaves the selected electrodes out of the regions.',
      'An excluded electrode\'s rate is removed before partition_subregions (windows.subregions exclude=).', 'With a loaded model the exclusions are your choice, recorded with the result.'),
    S('probe', 'They are crossed out', None, None,
      'Each excluded electrode now has a cross.', 'The cross marks exclusion by hand; the regions are formed again from the rest.',
      'Removing an electrode can change every region formed after it, since the partition is greedy by rate.', 'Session.set_excluded clears the cached regions, traces and windows.'),
    S('exclusion', 'Put one back', 'inclOne', 'exclThree',
      'Click an electrode in the list to put it back.', 'Each excluded electrode is listed; clicking it includes it again, as does "Include selected".', 'The excluded set is per recording.', 'An id the recording does not hold is refused by the code.'),
    S('regions', 'Too many left out', 'exclMany', 'refused',
      'Exclude the 40 fastest electrodes: now there are too few left and the regions cannot be formed.',
      'With too few valid electrodes the partition is refused; the panel says which region failed and how many were needed.',
      'InsufficientElectrodesError: cannot complete a region of electrodes_per_subset, or fewer than n_subsets formed; windows.subregions raises it as WindowsError.',
      'A refused recording is never cut with other values: the model\'s n_subsets and electrodes_per_subset hold.'),
    S('regions', 'Include them all again', 'inclAll', 'exclNone',
      'Put all of them back.', 'Including every electrode restores the regions.', 'The partition is deterministic: the same set gives the same regions.', 'The same exclusions must be used to reproduce a result.'),
]})
T.append({'id': 'thresholds', 'title': 'The two thresholds', 'about': 'The lower threshold, the proposed upper one, the histogram, model or preparation', 'minutes': 4, 'steps': [
    S('source', 'Start in the expert layer', 'setupExpert', 'expertReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('recordings', 'Open culture_02_spikes', 'pickRec2', 'rec2Ready', 'Click culture_02_spikes.', 'Open culture_02_spikes.', 'Its rates are N_e / T_rec over the whole recording.', 'The thresholds act on these rates.'),
    S('thresholds', 'Read-only with a loaded model', None, None,
      'With a loaded model the thresholds are the model\'s and cannot change.', 'A loaded model fixes the lower threshold (0.1 Hz here) and has no upper one.',
      'mfr_threshold_hz is an extraction key; the upper threshold mfr_max_hz is proposed and in no model today.', 'One configuration cut the simulated data and cuts every recording.'),
    S('modes', 'Prepare a model', 'preparing', 'isPreparing',
      'Choose "Preparing a model".', 'While preparing a model the thresholds become yours to set (expert and author layers).', 'They are written into the configuration you are preparing.', 'The proposed upper threshold would go under the configuration\'s separate key for proposed settings.'),
    S('thresholds', 'Raise the lower threshold', 'thetaUp', 'thetaUp',
      'Move the lower threshold to 0.5 Hz.', 'Electrodes below the lower threshold are left out, like excluded ones.',
      'V = {e not excluded : MFR_e >= theta}; the partition draws from V only.', 'The simulated data are cut with the same theta.'),
    S('hist', 'The histogram', None, None,
      'The bars count electrodes by how fast they fire; the line is the threshold.', 'The histogram of the electrodes\' mean rates over the whole recording, with the lower threshold solid and the upper dashed.',
      'Bins of the MFR_e = N_e / T_rec values; the lines are theta and the upper threshold.', 'The rates shown are the ones the partition receives.'),
    S('thresholds', 'Turn on the upper threshold', 'maxOn', 'maxOn',
      'Turn the upper threshold on at 4 Hz: faster electrodes are left out too.', 'The upper threshold (proposed) leaves out electrodes firing faster than it.',
      'Proposed, not in the code: an electrode with MFR_e above it is passed as excluded to windows.subregions.', 'The simulated bank would need the same rule; its sidecar records no such threshold today.'),
    S('legend', 'Count the marks', None, None,
      'The legend now counts the electrodes below, above and excluded.', 'Each kind of electrode left out has its own mark and count.', 'The kept count is all minus below, above and by hand (overlaps counted once).', 'These are the sets the configuration fixes.'),
    S('layers', 'The author layer', 'layerAuthor', 'isAuthor',
      'Switch to "Author".', 'The author layer adds what belongs to the project\'s configuration.', 'Author: everything of the expert layer, plus the configuration\'s rule.', 'Switch to Author to see the rule.'),
    S('author-line', 'One configuration', None, None,
      'The thresholds and exclusions must be the same for the simulated data.', 'Exclusions and thresholds belong to the one configuration and must hold for the simulated data too.',
      'The extraction of the simulated bank and of every recording is one set of values.', 'A model prepared with these thresholds must cut its simulated data with them as well.'),
    S('modes', 'Back to the loaded model', 'loaded', 'isLoaded',
      'Choose "A loaded model": the thresholds return to the model\'s.', 'With a loaded model your changes to the thresholds no longer apply.', 'The model\'s values are shown again, read-only.', 'Exclusion by hand stays possible with a loaded model.'),
]})
T.append({'id': 'screen', 'title': 'Working with the screen', 'about': 'Explanations, layers, panels, saved results, pausing, palettes, links', 'minutes': 4, 'steps': [
    S('source', 'Start from the tutorial data', 'setupStandard', 'standardReady', SYN_G, SYN_S, SYN_E, SYN_A),
    S('recordings', 'Open culture_03.h5', 'pickRec3', 'rec3Ready', 'Click culture_03.h5 and wait.', 'Open culture_03.h5.', 'The detection runs once; afterwards its results are saved.', 'Saved results are proposed, not built.'),
    S('explain-switch', 'Turn the explanations on', 'explOn', 'explOn',
      'Turn on "Explanations": each setting gets an i button and its description.', 'With explanations off the screen shows only labels, values and units; on, each setting has its explanation.',
      'The explanation\'s detail follows the layer: 1, 4, 7 or 9 sections.', 'In the author layer it also says what is in the bundle and what must match.'),
    S('explain', 'An explanation', None, None,
      'Here is what the firing rate means.', 'The selected setting\'s explanation at the current level of detail.', 'In the expert layer it adds the formula, the code\'s range and where the code reads it.', 'The author layer adds the bundle and what must match.'),
    S('layers', 'More detail', 'layerExpert', 'isExpert',
      'Switch to "Expert": the explanation grows.', 'A layer changes which controls are shown and how much each explanation says.', 'Expert adds the thresholds and the "proposed" labels.', 'Author adds the configuration\'s rule.'),
    S('explain-switch', 'Turn them off', 'explOff', 'explOff', 'Turn the explanations off again.', 'Off: no running text, only labels, values and units.', 'Off is the default of a working screen.', 'Off is the default of a working screen.'),
    S('left-handle', 'Hide the left panel', 'hideLeft', 'leftHidden', 'Click the arrow at the top of the left panel to hide it.', 'Each side panel can be hidden; the centre takes the room.', 'The probe and the traces redraw at the new width.', 'Panels are hidden per page.'),
    S('left-show', 'Show it again', 'showLeft', 'leftShown', 'Click the arrow on the edge to bring it back.', 'The handle on the edge shows the panel again.', 'The same for the right panel.', 'The same for the right panel.'),
    S('right-handle', 'Hide the right panel', 'hideRight', 'rightHidden', 'Hide the right panel too.', 'Hide the right panel.', 'The centre widens.', 'The centre widens.'),
    S('right-show', 'And show it again', 'showRight', 'rightShown', 'Bring it back.', 'Show it again from its handle.', 'Nothing was recomputed.', 'Nothing was recomputed.'),
    S('recordings', 'Open another recording', 'pickRec2', 'rec2Ready', 'Click culture_02_spikes.', 'Open culture_02_spikes.', 'Its trains are read and their statistics computed and saved.', 'The same rules apply.'),
    S('recordings', 'Come back: no wait', 'pickRec3', 'readSaved',
      'Click culture_03.h5 again: it opens at once, read from the saved results.', 'A recording seen before is read from the saved results, with no wait; the panel gives the date.',
      'Read back only while the result\'s manifest matches (parameters, source size and date, package version): proposed.', 'Proposed layout, not built.'),
    S('recompute', 'Recompute', 'recompute', 'recomputed', 'Click "Recompute" to compute it all again.', '"Recompute" ignores the saved result and computes again under the waiting mark.', 'The new result replaces the saved one.', 'A newer request replaces an older one; the older never lands.'),
    S('pause', 'Pause motion', 'pauseOn', 'paused', 'Click "Pause motion": nothing on the screen moves.', 'Pause stops every animation, the waiting mark included (it is drawn still).', 'Computations go on; only motion stops.', 'Reduced motion in the system also draws the mark still.'),
    S('pause', 'Resume', 'pauseOff', 'notPaused', 'Click again to resume.', 'Resume motion.', 'The waiting mark turns again when something computes.', 'Resume motion.'),
    S('palettes', 'Palettes', 'palOlive', 'palOlive', 'Choose the olive palette.', 'Four palettes, two light and two dark.', 'The canvases follow the palette.', 'The palette is a display choice.'),
    S('links', 'The other screens', None, None,
      'From here: the preprocessing workbench, how preprocessing works, and the viewer.', 'The workbench sets the preprocessing on one recording; "How preprocessing works" explains it; the viewer goes on to the posterior.',
      'The same recordings and rules appear in each.', 'The workbench writes the preprocessing part of the configuration.'),
    S('probe-facts', 'The probe\'s facts', None, None,
      'The grid\'s width and the distance between electrodes.', 'Grid width 48 electrodes per row (12 x 12 drawn) and a pitch of 60 um.',
      'grid_width, index_base and pitch_um are extraction keys; a recording that differs is refused.', 'They must match the model\'s; a pitch from positions within 1 um.'),
    S('tutorials', 'More tutorials', None, None, 'The Tutorials button lists every tour.', 'Every tour is also written out on the tutorial page.', 'The tours run on the illustrative recordings.', 'The tours run on the illustrative recordings.'),
]})

DETAIL = {
    'first': 'The detection is the code\'s route for raw voltage, sbitool/recordings/si.py from_recording: SpikeInterface detect_peaks with method by_channel, peak sign negative, threshold 5 times the noise level, an exclusion sweep of 1 ms, the noise level estimated per channel as the median absolute deviation divided by 0.6744897501960817 on 20 random chunks of 500 ms drawn with seed 0. In this page the detection runs on an illustrative signal and gives the same spikes as SpikeInterface on that signal. The probe\'s colour is the rate n / (t1 - t0) over the span; the marks use the whole recording\'s rate N_e / T_rec.',
    'select': 'The time view is kept as a zoom level and a start: the zoom on a grid of 1e-9 and the start on a grid of 1 microsecond, so that zooming in and out again returns to exactly the same window; the window is never shorter than 5 ms and never leaves the span. The wheel zooms by 1.25 per notch around the pointer (trackpad deltas in proportion), shift and the wheel pans; the probe zooms from 1 to 8 times. Selection is a sorted set of electrode ids. A drag of more than 4 px is a rectangle that selects the electrodes whose centres lie inside it (added to the selection with shift, ctrl or cmd). The trace view stays inside the span; its length runs from 0.05 s to the span\'s length; the voltage is read only for views of 4 s or less and drawn as its minimum and maximum per pixel column, at most 16 rows.',
    'stats': 'Count, rate and CV are built in the code (Session.statistics: n, n / (t1 - t0), scipy.stats.variation of the intervals for at least 4 spikes). The noise level and the peak amplitude are proposed: the detector computes them and si.from_recording discards them today. The burst statistic is not defined yet. Saved results are proposed: a folder sbitool_cache/ in the recordings\' folder, one sub-folder per recording, each result with a manifest of the parameters, the source file\'s size and modification time and the package version.',
    'exclude': 'An excluded electrode is removed before the partition (windows.subregions, exclude), exactly as an electrode below the threshold. The partition ranks the valid electrodes by rate and grows each region from the fastest free electrode with its nearest free valid neighbours; it is refused with InsufficientElectrodesError when a region cannot be completed or fewer than n_subsets regions form.',
    'thresholds': 'The lower threshold is the extraction key mfr_threshold_hz. The upper threshold is proposed and not in the code: an electrode above it would be passed to the partition as excluded, and the simulated data would need the same rule. With a loaded model both are the model\'s and read-only; while preparing a model they are set in the expert and author layers.',
    'screen': 'With explanations off the screen shows only labels, values and units. Every computation that takes time shows the waiting mark with its progress; the wait is simulated with a seeded delay that grows with the size of the request. A newer request on a view replaces the older one, whose result never lands. Pausing motion stops every animation; the computations continue.',
}


def ascii(t):
    t = t.replace('’', "'").replace('–', '-').replace('—', '-').replace('µ', 'u')
    t.encode('ascii')
    return t


def main():
    doc = {'frame': 'Inspect.dc.html', 'data': DATA, 'tours': T}
    with io.open(PROTO + 'tours/inspect.tours.json', 'w', encoding='utf8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    out = ['# The data inspector: tutorial', '',
           'The data inspector is a working screen for looking at each recording of a folder before a model uses it: the probe with a '
           'statistic for each electrode, the voltage and the spikes of the electrodes you select, the electrodes you leave out, the '
           'thresholds, and whether the regions the model needs can still be formed. This page follows the interactive tours (the '
           'Tutorials button) step for step, so it can be read without them.', '',
           '## The data the tutorials run on', '', ascii(DATA), '',
           'The synthetic project (the "%s" source) is a test with known answers: its windows are simulated by the bench burst generator '
           'from parameters drawn at random, at 100 Hz, 180 s per window, each window the smoothed spike count of 100 simulated neurons '
           'divided by 100. Because it has no electrodes, no probe and no spike detection, nothing on this screen applies to it; the '
           'tours choose it at their start, say so, and work on the six illustrative recordings of the page (three of raw voltage, three '
           'of spike trains), which are made from fixed seeds. The rules applied to them are the code\'s.' % SYN, '']
    for k, t in enumerate(T):
        out += ['## Tour %d: %s' % (k + 1, t['title']), '', ascii(t['about']) + '. About %d minutes.' % t['minutes'], '']
        for i, st in enumerate(t['steps']):
            out.append('%d. **%s.** %s' % (i + 1, ascii(st['title']), ascii(st['text']['standard'])))
        out += ['', '**In more detail.** ' + ascii(DETAIL[t['id']]), '']
    text = '\n'.join(out)
    text.encode('ascii')
    with io.open(PROTO + 'tours/inspect.md', 'w', encoding='ascii', newline='\n') as fh:
        fh.write(text)
    print('tours:', len(T), 'steps:', sum(len(t['steps']) for t in T))


if __name__ == '__main__':
    main()
