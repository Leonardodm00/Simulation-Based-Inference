"""Writes the preprocessing frame's tutorials: /home/claude/work/proto/tours/preprocess.tours.json (the tours, in the
format of shared/tour_rt.js) and /home/claude/work/proto/tours/preprocess.md (the written page, the same steps one to
one). The synthetic facts come from (read 2026-11-29):
  hpc/pipeline/projects/synth/synth.json  synthetic.builder: provider "bench", fs 100.0, T_win 180.0, n_neurons 100;
      sim: 1 window per well; real: 6 windows; the real cohorts' theta recorded and withheld
  hpc/pipeline/stages/synthetic.py  the builder's arguments (--fs, --T-win, --n-neurons) and W = round(T_win fs)
  hpc/joint/stage1/bench_burst_provider.py  BenchBurstProvider.__call__: Delta t = 1 / fs; compute_ifr_trace
      unchanged with gaussian_window 0.04 s (load_bench_provider's default; build_latent_bank.py
      make_provider_and_spec passes none); x = R~ / n_neurons ("per_unit_mean"); windows back to back from 0
  hpc/joint/stage1/latent_sbi_simulator.py + latent_nuisance.py apply_nuisance: x' = A x + b per row, after the IFR
  sbitool/export.py _extraction_vs_bank: an --extraction whose w_size_s is not the simulated bank's w_size is refused
Usage: python3 make_tours.py"""
import json
import re

OUT_JSON = '/home/claude/work/proto/tours/preprocess.tours.json'
OUT_MD = '/home/claude/work/proto/tours/preprocess.md'
NAMES = json.load(open('/home/claude/work/proto/shared/names.json', encoding='utf8'))
SYN = NAMES['presets']['synth']


def T(g, s, e, a):
    return {'guided': g, 'standard': s, 'expert': e, 'author': a}


def step(target, title, text, action=None, expect=None):
    d = {'target': target, 'title': title, 'text': text}
    if action:
        d['action'] = action
    if expect:
        d['expect'] = expect
    return d


SYN_WHAT = ('The %s are the synthetic project: cultures made by a simulator, so the true parameters behind every '
            'window are known (the simulator drew them and recorded them).' % SYN)
NO_SYN = 'The synthetic data have no counterpart for this stage, so the page draws its own illustrative signal here.'

STAGE = [
    ('Raw voltage',
     T('Each electrode records a voltage; spikes are found in it. ' + NO_SYN + ' The synthetic simulator makes spike times directly: there is no voltage to read.',
       'Raw voltage only exists for a recording read as voltage; a recording read as spike trains skips this step. ' + NO_SYN + ' The synthetic data are spike times of 100 simulated neurons, with no voltage and no electrodes.',
       'The dashed line is -T sigma_c, with sigma_c the noise of channel c, its MAD estimate (median absolute deviation / 0.6745). ' + NO_SYN + ' The bench simulator emits spike times per neuron; no detection runs on them.',
       'The detection belongs to the model: its four values are written into the extraction block when a model is prepared. ' + NO_SYN + ' A model trained only on the synthetic data has no recording behind it, so nothing in the synthetic project fixes the detection.')),
    ('Detected spikes',
     T('A spike is a dip below the line that is the lowest point near it. ' + NO_SYN,
       'Filled marks are detected spikes; rings are planted spikes the rule misses. The exclusion sweep (the band) keeps one spike per dip. ' + NO_SYN,
       'Spike at sample i when v[i] < -T sigma and v[i] is below every sample within s = int(exclude_sweep_ms fs_raw / 1000) samples (strictly before, or equal after). With s = 0 nothing is detected. ' + NO_SYN,
       'The code accepts any sweep above 0, but a sweep shorter than one sample detects nothing; the configuration card flags it while a model is prepared. ' + NO_SYN)),
    ('Electrodes kept',
     T('Electrodes that fire too rarely are dropped. ' + NO_SYN + ' The synthetic data pool 100 neurons and drop none.',
       'An electrode is kept when its mean firing rate is at least the threshold (0.1 Hz here). ' + NO_SYN + ' The synthetic data have no electrodes and no threshold: all 100 neurons are pooled.',
       'MFR_e = N_e / T_rec; the kept set is V = {e : MFR_e >= theta}. ' + NO_SYN + ' In the synthetic data the pooled units are the 100 neurons, all of them.',
       'The threshold is part of the extraction block; the synthetic project fixes no value for it, so the extractor\'s default is shown. ' + NO_SYN)),
    ('Regions',
     T('The kept electrodes are grouped into regions that do not overlap. ' + NO_SYN + ' The synthetic data form one pool of 100 neurons.',
       'The most active free electrode becomes a centre and takes its nearest free neighbours, until there are enough regions. ' + NO_SYN + ' The synthetic data have no grid and no partition.',
       'Greedy disjoint partition: ranked by rate (ties to the lower index), each region the centre and its n_e - 1 nearest unassigned kept electrodes on the grid; too few electrodes and the recording is refused. ' + NO_SYN,
       'Grid width, index base and pitch must match every recording the model reads. The synthetic project fixes none of them; the extractor\'s defaults are shown. ' + NO_SYN)),
    ('Binning',
     T('Time is cut into equal bins and the spikes are counted in each. The synthetic data use bins of 0.01 s.',
       'The bin width is 0.01 s in the synthetic data: one bin per sample of their 100 Hz trace. The drawn spikes are the page\'s illustrative ones.',
       'K = int(T_rec / Delta t) bins, edges k Delta t; C[k] counts the spikes in [k Delta t, (k + 1) Delta t). The synthetic simulator calls the same function with Delta t = 1 / fs = 0.01 s.',
       'The bin width of a model is checked at export: an extraction whose w_size_s differs from the simulated bank\'s bin width is refused. For the synthetic bank that is 0.01 s.')),
    ('Smoothing',
     T('The counts are smoothed with a bell-shaped kernel. The synthetic data use the same smoothing, 0.04 s wide.',
       'The kernel\'s width is 0.04 s in the synthetic data, 4 bins of 0.01 s; the smoothing is the same function as for recordings.',
       'sigma_b = sigma_sm / Delta t = 4 bins, radius int(4 sigma_b + 0.5) = 16 bins, reflected at the ends, clipped at 0. The synthetic simulator uses its default sigma_sm of 0.04 s.',
       'The smoothing width is written by the model\'s author; no bank records it, so the export cannot check it. Keep it equal to the value the simulated data were made with.')),
    ('Pooled trace',
     T('The smoothed counts are divided by how many electrodes were pooled. The synthetic data divide by their 100 neurons.',
       'The trace is in spikes per bin per electrode. The synthetic data divide by the 100 neurons instead: spikes per bin per neuron, the same kind of average.',
       'x_S[k] = R~_S[k] / n_e for a region; the synthetic simulator computes x[k] = R~[k] / N with N = 100 neurons, recorded as the per-unit mean. It then adds a nuisance per batch (a gain, a baseline and a drift), which the extraction of a recording does not do.',
       'One neuron and one electrode are different units: the two scales are made alike by design, not proven equal. The divisor is recorded in the simulated bank\'s sidecar.')),
    ('The window',
     T('The trace is cut into back-to-back windows; each is one input of the model. Synthetic windows are 180 s long: 18000 bins.',
       'W = 18000 bins in the synthetic data (180 s at 100 Hz); the drawn recording is 400 s, so two windows fit and the rest is not used.',
       'Starts at j W for j = 0 ... floor((K - W) / W); the encoder reads (n, W) as (n, 1, W). The synthetic simulator cuts its windows the same way, back to back from the start.',
       'W belongs to the model (the length its encoder was built for), not to the extraction block: it is never editable here.')),
]

TOURS = []
# 1. the chain
chain = [step('source', 'Start on the ' + SYN,
              T(SYN_WHAT + ' The tour switches to them and to the guided layer.',
                SYN_WHAT + ' The tour selects them, the guided layer and an existing model.',
                SYN_WHAT + ' Their bin width, smoothing and window come from the synthetic project; the other values are the extractor\'s defaults.',
                SYN_WHAT + ' The source holds exactly what the synthetic project fixes for this chain: bin width 0.01 s, smoothing 0.04 s, W = 18000.'),
              'setupChain', 'chainReady'),
         step('recording', 'The folder of recordings',
              T('At the top: the folder and the recordings found in it. The path and the list are illustrative.',
                'The tool lists what it finds in the folder and reads one recording at a time; it never loads them all.',
                'Each listed recording shows its length and its active electrodes; the i explains the folder and the selection.',
                'The folder is the data, not part of the model: the extraction block does not name it.')),
         step('recording-list', 'Choose a recording',
              T('The folder lists its recordings; you work on one at a time. Choose the third: the whole chain is redrawn on it.',
                'Each recording has its own signal (illustrative): its own rates and active electrodes. Choosing one redraws every stage on it.',
                'The tool lists the folder and reads one recording on demand. For the synthetic source the folder is the synthetic cohort\'s, whose windows are already traces; the drawing stays illustrative.',
                'Choosing a recording changes the data, never the values: the extraction is one set for all recordings and the simulated data.'),
              'pickRec3', 'rec3')]
for i, (title, text) in enumerate(STAGE):
    chain.append(step('stage-view', 'Stage %d: %s' % (i + 1, title), text, 'stage%d' % i, 'atStage%d' % i))
chain.append(step('stage-nav', 'Previous and next',
                  T('These buttons move between the stages; the arrow keys do too.', 'Previous and Next move one stage; Overview shows all eight.',
                    'The drawing follows: the camera moves to the stage and its animation starts.', 'Nothing here changes a value; it only moves the view.')))
chain.append(step('inspector', 'What the inspector says',
                  T('The panel on the right explains the open stage in plain words.', 'It lists the values the stage reads, each with its explanation.',
                    'From the expert layer it adds the formulas, where the code does it and what the code refuses.', 'In the author layer the configuration block sits above it.')))
TOURS.append({'id': 'chain', 'title': 'The chain, stage by stage', 'about': 'the eight stages from a recording to a window, on the synthetic data', 'minutes': 5, 'steps': chain,
              'detail': 'Stages 1 to 4 (voltage, detection, electrodes kept, regions) have no synthetic counterpart: the synthetic simulator writes spike times for 100 neurons that are pooled together, so the page draws its illustrative signal there. Stages 5 to 8 use the synthetic values: Delta t = 1 / fs = 0.01 s, sigma_sm = 0.04 s, the pooled trace divided by the number of units, and W = round(T_win fs) = 18000. The recordings of the folder are illustrative: six, each made from its own seed.'})
# 2. run through
TOURS.append({'id': 'run', 'title': 'Run through', 'about': 'the whole chain animated', 'minutes': 1, 'steps': [
    step('source', 'Start on the ' + SYN, T(SYN_WHAT, SYN_WHAT, SYN_WHAT, SYN_WHAT), 'setupChain', 'chainReady'),
    step('run', 'Run through', T('Press Run through: the page visits every stage in turn.', 'Each stage is shown for a few seconds with its animation.',
                                 'The animation runs only while the page is visible and stops when it is hidden.', 'Nothing changes in the values while it runs.'), 'play', 'playing'),
    step('stage-view', 'Watch the stages', T('Watch the eight stages pass.', 'The same eight stages as the first tour, one after another.',
                                             'The camera moves to each stage card; with reduced motion it jumps.', 'Press Stop to end it early.')),
    step('overview', 'Back to the overview', T('At the end the page shows all eight stages again.', 'Overview stops the run and shows all stages.',
                                               'The run ends by itself after the eighth stage.', 'The tour stops the run if it is still going.'), 'stopRun', 'atOverview')],
    'detail': 'The run-through moves the camera from stage 1 to stage 8, about 2.6 s each, then returns to the overview. The drawing loop stops when the page is hidden or closed.'})
# 3. the settings, group by group
SG = [('group-det', 'Spike detection', 'selThreshold', 'The detection values: method, peak sign, threshold, sweep and the sampling rate. The synthetic data have none of them: no voltage, no detection.',
       'The tour opens the threshold\'s explanation. Method and sign each have one value the code accepts.'),
      ('group-rate', 'Electrodes kept', 'selMfr', 'The firing-rate threshold. The synthetic data have no counterpart.', 'The tour opens its explanation.'),
      ('group-reg', 'Regions and the grid', 'selRegions', 'How many regions, how many electrodes each, and the grid. The synthetic data have none: one pool of 100 neurons.', 'The tour opens the number of regions.'),
      ('group-bin', 'Bins and smoothing', 'selBin', 'The bin width and the smoothing: 0.01 s and 0.04 s in the synthetic data.', 'The tour opens the bin width.'),
      ('group-win', 'The window', 'selW', 'W, the window\'s length: 18000 bins in the synthetic data. It is the model\'s, never editable.', 'The tour opens W.')]
st = [step('layers', 'Start in the standard layer', T('The tour switches to the standard layer on the ' + SYN + '.', 'Values are visible and read-only in this layer.',
                                                    'The same panel shows each value\'s key and the range the code accepts in the expert layer.', 'In the author layer, while a model is prepared, the values become controls.'),
           'setupSettings', 'settingsReady')]
for tgt, title, act, a, b in SG:
    st.append(step(tgt, title, T(a, a + ' ' + b, a + ' ' + b + ' Each value says what it changes.', a + ' ' + b + ' These values go into the extraction block.'), act, act))
st.append(step('explain', 'The explanation card', T('The card says what the value does.', 'It adds what it works with, what it changes and typical values.',
                                                  'It adds the formula, the range in the code and where the code reads it.', 'It adds where the value sits in the bundle and what must match it.')))
TOURS.append({'id': 'settings', 'title': 'The settings, group by group', 'about': 'every group of the left panel', 'minutes': 3, 'steps': st,
              'detail': 'The groups follow the stages: detection (stages 1-2), electrodes kept (3), regions and the grid (4), bins and smoothing (5-6), the window (8). Only bins, smoothing and W have synthetic values; the rest shows the extractor\'s defaults.'})
# 4. an explanation card
TOURS.append({'id': 'explain', 'title': 'An explanation card', 'about': 'how one value is explained at each layer', 'minutes': 2, 'steps': [
    step('layers', 'Start in the standard layer', T('The tour switches to the standard layer.', 'Values are read-only here.', 'The card grows with the layer.', 'Four levels of detail.'), 'setupSettings', 'settingsReady'),
    step('ctl-w_size_s', 'Open the bin width', T('Press the i beside the bin width.', 'The i opens the card in the inspector.', 'The card is the shared text for w_size_s.', 'The same text is used everywhere the value appears.'), 'selBin', 'selBin'),
    step('explain', 'Read the card', T('It says what the bin width does.', 'It says what it works with, what it changes and typical values.', 'More appears in the expert layer.', 'More appears in the author layer.')),
    step('layers', 'Switch to expert', T('Choose Expert.', 'The card gains the formula, the range and the code location.', 'Formulas use the full notation.', 'Next comes the author layer.'), 'layerExpert', 'isExpert'),
    step('explain', 'The formula and the code', T('The card now has a formula.', 'It names where the code reads the value.', 'The range is the one the code accepts.', 'These are checked against the code.')),
    step('layers', 'Switch to author', T('Choose Author.', 'The card gains the bundle and what must match.', 'The configuration block appears above.', 'Now the card is complete.'), 'layerAuthor', 'isAuthor'),
    step('explain', 'The bundle and what must match', T('The card says where the value is stored.', 'And what has to agree with it.', 'For the bin width: the simulated bank\'s own bin width.', 'The export refuses a model whose bin width differs from its simulated bank.'))],
    'detail': 'Each value has one text with four levels; the inspector shows the level of the current layer. The texts are shared by every page of the tool.'})
# 5. the layers
TOURS.append({'id': 'layers', 'title': 'The four layers', 'about': 'guided, standard, expert and author', 'minutes': 3, 'steps': [
    step('layers', 'Guided', T('The tour starts in the guided layer.', 'Guided shows the chain and plain captions.', 'No controls, no formulas.', 'For experimentalists.'), 'setupChain', 'chainReady'),
    step('stagelist', 'The stage list', T('In the guided layer the left panel lists the stages.', 'Each has a one-line caption.', 'Clicking one opens it.', 'Values appear in the inspector, read-only.')),
    step('layers', 'Standard', T('Choose Standard.', 'Values become visible, read-only, with what each changes.', 'For computational users.', 'Still nothing editable.'), 'layerStandard', 'isStandard'),
    step('group-det', 'Values, read-only', T('The values are shown, not editable.', 'The note says why: they came with the model.', 'One configuration cut the training data and cuts every recording.', 'Only a model being prepared can change them.')),
    step('layers', 'Expert', T('Choose Expert.', 'Each value shows its key and the code\'s range.', 'The inspector adds formulas.', 'For model authors and auditors.'), 'layerExpert', 'isExpert'),
    step('stage-view', 'Open the regions', T('The tour opens stage 4.', 'The inspector shows its formulas.', 'And what the code refuses.', 'And where the code does it.'), 'stage3', 'atStage3'),
    step('inspector', 'Formulas, code, refusals', T('Read the formulas.', 'They are the code\'s rules.', 'With the file and function.', 'And the refusals, such as too few electrodes.')),
    step('layers', 'Author', T('Choose Author.', 'The configuration block appears.', 'Controls appear only while a model is prepared.', 'For someone preparing a model.'), 'layerAuthor', 'isAuthor'),
    step('card', 'The configuration block', T('This is the block a model carries.', 'It is read-only with an existing model.', 'Its keys are the extraction\'s, in the code\'s order.', 'Prepare a model to edit it.'))],
    'detail': 'A layer changes which controls are shown and how much detail each explanation has; every layer has explanations. Formulas, code locations and refusals start in the expert layer; the configuration block in the author layer.'})
# 6. the two modes
TOURS.append({'id': 'modes', 'title': 'Existing model or preparing one', 'about': 'the read-only rule', 'minutes': 3, 'steps': [
    step('modes', 'An existing model', T('The tour starts in the author layer with an existing model.', 'With an existing model nothing is editable, in any layer.', 'Its values are the model\'s.', 'Here: the ' + SYN + '.'), 'setupAuthor', 'authorReady'),
    step('ctl-w_size_s', 'Read-only', T('The bin width cannot be changed.', 'The model was trained on data cut with it.', 'Changing it would cut recordings differently from the training data.', 'Switch to preparing a model to set it.')),
    step('modes', 'Preparing a model', T('Choose Preparing a model.', 'Now the author layer edits.', 'Other layers stay read-only.', 'The values become controls.'), 'modePreparing', 'isPreparing'),
    step('ctl-w_size_s', 'Change the bin width', T('Set the bin width to 0.02 s.', 'The drawing follows at once.', 'The binning, kernel and window change.', 'The synthetic bank was made with 0.01 s: the export would refuse this block for it.'), 'setBin', 'binSet'),
    step('recording-list', 'The same value on another recording',
         T('Choose the fifth recording: the chain is redrawn on it with the same 0.02 s.',
           'The values are one set for all recordings and the simulated data, not one per recording.',
           'Watch the binning and the window on two recordings: the rule is the same, only the data differ.',
           'Set the values while looking at several recordings: whatever you choose applies to every one of them.'),
         'pickRec5', 'rec5'),
    step('card', 'The block follows', T('The block now has 0.02 s.', 'It is what the model would carry.', 'The simulated data and the recordings must both use it.', 'The export compares it with the simulated bank.')),
    step('modes', 'Back to the existing model', T('Choose Existing model.', 'The model\'s values come back.', 'Your edit is not the model\'s.', 'It is kept for when you prepare again.'), 'modeExisting', 'isExisting'),
    step('ctl-window_bins', 'W is never editable', T('W stays read-only in both modes.', 'It is the model\'s length, not an extraction value.', '18000 bins for the synthetic data.', 'It is set by the encoder, not here.'))],
    'detail': 'The preprocessing values are set once, while a model is prepared, in one block shared by the simulated data and the recordings; afterwards they are read-only. The export checks the bin width against the simulated bank\'s.'})
# 7. the configuration block and its problems
TOURS.append({'id': 'config', 'title': 'The configuration block and its problems', 'about': 'the block and a sweep too short', 'minutes': 3, 'steps': [
    step('modes', 'Start as an author', T('The tour starts in the author layer.', 'With an existing model.', 'On the ' + SYN + '.', 'Next you prepare a model.'), 'setupAuthor', 'authorReady'),
    step('modes', 'Prepare a model', T('Choose Preparing a model.', 'The values become editable.', 'The block becomes yours.', 'The card checks it.'), 'modePreparing', 'isPreparing'),
    step('card', 'The block', T('This is the configuration block.', 'It says whether the code would accept it.', 'The check is the code\'s validation of the extraction block.', 'Copy it into the model\'s configuration file.')),
    step('ctl-detect_exclude_sweep_ms', 'A sweep too short', T('Set the sweep to 0.05 ms.', 'The control shows a problem.', 'int(0.05 x 10110.09 / 1000) = 0 samples: no spike would be detected.', 'The code accepts the value; the card warns.'), 'sweepBad', 'sweepBad'),
    step('card', 'The problem on the card', T('The card shows the same problem.', 'It names the smallest sweep that works: 0.099 ms here.', 'At another sampling rate the smallest sweep changes.', 'Fix it before using the block.')),
    step('ctl-detect_exclude_sweep_ms', 'Fix the sweep', T('Set the sweep to 0.1 ms.', 'The problem goes away.', 'int(0.1 x 10110.09 / 1000) = 1 sample.', 'The block is valid again.'), 'sweepFix', 'sweepFixed'),
    step('stage-view', 'See the spikes again', T('The tour opens the detected spikes.', 'Spikes are found again.', NO_SYN, 'The synthetic data have no detection, so nothing there depends on the sweep.'), 'stage1', 'atStage1')],
    'detail': 'The sweep in samples is int(exclude_sweep_ms fs_raw / 1000); SpikeInterface detects nothing when it is 0, which the code\'s validation does not catch. The card flags it with the smallest working sweep at the current rate.'})
# 8. W
TOURS.append({'id': 'window', 'title': 'W, the window\'s length', 'about': 'the model\'s window and the tensor', 'minutes': 2, 'steps': [
    step('layers', 'Start in the standard layer', T('The tour starts in the standard layer.', 'On the ' + SYN + '.', 'W is 18000 bins there.', 'W comes with the model.'), 'setupSettings', 'settingsReady'),
    step('ctl-window_bins', 'Open W', T('Press the i beside W.', 'Its card opens.', 'W is the encoder\'s input length.', 'It is read-only in every layer and mode.'), 'selW', 'selW'),
    step('explain', 'What W is', T('W is how many bins one window has.', 'Synthetic windows: 180 s at 100 Hz.', '18000 = 180 x 100.', 'Not part of the extraction block.')),
    step('stage-view', 'The window stage', T('The tour opens stage 8.', 'Two windows fit in the 400-s drawn recording.', 'The bins after the last whole window are not used.', 'Each window is a (1, W) input.'), 'stage7', 'atStage7'),
    step('hud', 'What the encoder receives', T('The last number is the input of the model.', '(n, 1, 18000): n windows, one channel.', 'float32, in spikes per bin per electrode.', 'For the synthetic data: per neuron.')),
    step('source', 'The illustrative signal', T('Choose the illustrative signal.', 'W becomes 256 bins there.', 'That value is illustrative only.', 'It is not any model\'s.'), 'srcIllustrative', 'srcIllustrative'),
    step('source', 'Back to the synthetic data', T('Choose the ' + SYN + ' again.', 'W is 18000 again.', 'The bin width is 0.01 s again.', 'The tour ends here.'), 'srcSynth', 'srcSynth')],
    'detail': 'W is the bundle\'s window length, round(T_win fs) for the synthetic data (18000); the windows start at j W and the encoder reads (n, W) as (n, 1, W).'})
# 9. the HUD
TOURS.append({'id': 'hud', 'title': 'The live numbers', 'about': 'the numbers at the bottom', 'minutes': 2, 'steps': [
    step('hud', 'Start', T('The tour starts in the standard layer.', 'On the ' + SYN + '.', 'The numbers follow every value.', 'They are computed, not stored.'), 'setupSettings', 'settingsReady'),
    step('hud', 'Five numbers', T('Bins per window, kernel width, electrodes kept, regions, and the input of the model.', 'Each is computed from the values.', 'Kernel width is sigma_sm / Delta t bins.', 'Electrodes kept is in the drawn patch.')),
    step('hud', 'Open the kernel width', T('Click the kernel width.', 'Its value opens in the inspector.', '4 bins for the synthetic data.', 'Radius 16 bins.'), 'selKernel', 'selKernel'),
    step('explain', 'The smoothing', T('The card explains the smoothing.', 'It is 0.04 s in the synthetic data.', 'The same function for simulated data and recordings.', 'Keep it equal to the simulated data\'s.')),
    step('stage-view', 'See the kernel', T('The tour opens stage 6.', 'The kernel slides over the counts.', 'Its width is the number above.', 'Drawn on the illustrative spikes.'), 'stage5', 'atStage5')],
    'detail': 'The numbers are recomputed on every change: W, sigma_b = sigma_sm / Delta t and its radius, the kept electrodes of the patch, the regions or the refusal, and the input shape (n, 1, W).'})
# 10. look, data, the way back
TOURS.append({'id': 'look', 'title': 'Data, palettes, motion and the way on', 'about': 'the data source, the palettes, pausing motion, the tutorials and the links', 'minutes': 2, 'steps': [
    step('source', 'The illustrative signal', T('The tour starts on the illustrative signal.', 'Its values are the extractor\'s defaults.', 'W = 256 bins, illustrative.', 'No model has these values.'), 'setupIllustrative', 'illustrativeReady'),
    step('source', 'The ' + SYN, T('Choose the ' + SYN + '.', SYN_WHAT, 'Bin 0.01 s, smoothing 0.04 s, W 18000.', 'Exactly what the synthetic project fixes.'), 'srcSynth', 'srcSynth'),
    step('palettes', 'Another palette', T('Choose the olive palette.', 'The page and the drawing change colour.', 'Four palettes, two light and two dark.', 'Nothing else changes.'), 'palOlive', 'palOlive'),
    step('palettes', 'Back to rose', T('Choose the rose palette.', 'The default palette.', 'The drawing follows.', 'Saved for this page only.'), 'palRose', 'palRose'),
    step('pause', 'Pause motion', T('Press Pause motion: nothing in the page moves any more.', 'The drawing stays still and Run through is off.', 'The animation loop stops; the drawing is redrawn only when a value changes.', 'Useful when reading or presenting.'), 'pauseOn', 'isPaused'),
    step('pause-note', 'Run through is off', T('While motion is paused, Run through is off; the note beside it says so.', 'Nothing moves: no drawing, no run-through, no transitions.', 'Stages still open on a click; the camera jumps instead of gliding.', 'The values and the configuration stay editable.')),
    step('pause', 'Resume motion', T('Press Resume motion.', 'The animations start again.', 'The loop runs only while the page is visible.', 'The setting is kept while you stay on the page.'), 'pauseOff', 'notPaused'),
    step('bench-link', 'Open the workbench', T('This page explains the preprocessing. Open the workbench to set it on your own recordings.', 'The workbench is minimal: live views of a short part of one recording.', 'Same rules, same code, without the animation.', 'Prepare a model there, looking at its effect live.')),
    step('tutorials', 'The tutorials', T('This button lists the tutorials.', 'Each says what it covers and how long it takes.', 'A tour waits for you at each step.', 'Do it for me performs the step.')),
    step('builder-link', 'The model builder', T('This link opens the model builder.', 'It shows the networks the windows go into.', 'The window W is its input.', 'The tour stays on this page.'))],
    'detail': 'The data source sets the values a model would carry: the illustrative signal with the extractor\'s defaults, or the synthetic project\'s bin width, smoothing and W. The palettes change only the colours. Pause motion stops every animation; the workbench applies the same rules to one recording at a time without the animation.'})

DATA = ('The ' + SYN + ': the synthetic project\'s simulated cultures (100 neurons, a 100 Hz trace, windows of 180 s), whose true '
        'parameters are known because the simulator drew them; stages without a synthetic counterpart show the page\'s illustrative signal.')
out = {'frame': 'Preprocess.dc.html', 'data': DATA, 'tours': [{k: v for k, v in t.items() if k != 'detail'} for t in TOURS]}
json.dump(out, open(OUT_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=True)

# ------------------------------------------------------------------ the written page (ASCII)
L = ['# Preprocessing: from a recording to the windows the model reads', '',
     'A tutorial for the Preprocess page. It follows the page\'s tours step by step; you can follow it without them.', '',
     '## Purpose', '',
     'The page shows how a recording becomes the windows the model reads, in eight stages: raw voltage, detected spikes, '
     'electrodes kept, regions, binning, smoothing, the pooled trace and the window. The signal is synthetic and made in the '
     'page (illustrative); the rules applied to it are the code\'s, so every value changes the drawing as it would change the windows. '
     'The values come with a model and are read-only; they are set only while a model is prepared, in the author layer.', '',
     '## The synthetic data', '',
     SYN_WHAT + ' They are made by a simulator of 100 neurons whose spikes are pooled together; the pooled trace has one sample every '
     '0.01 s (100 Hz) and is smoothed with a 0.04 s kernel, divided by the 100 neurons, and cut into windows of 180 s (W = 18000 bins), back to back from the start.', '',
     'The page works on one recording at a time, chosen among those found in a folder (an illustrative folder of six, each with its own signal); choosing another redraws the whole chain on it. '
     'With the synthetic source the folder is the synthetic cohort\'s, whose windows are already traces made by the simulator.', '',
     'What the synthetic data do not have: raw voltage, spike detection, electrodes, a grid, a firing-rate threshold and regions. '
     'For those stages the page shows its own illustrative signal with the extractor\'s default values, and says so. '
     'In the page, the data source "' + SYN + '" sets the bin width, the smoothing and W to the synthetic values; the drawn recording is then 400 s long so that two windows fit.', '']
for k, t in enumerate(TOURS):
    L += ['## Tour %d: %s' % (k + 1, t['title']), '', '%s. About %d min, %d steps.' % (t['about'][0].upper() + t['about'][1:], t['minutes'], len(t['steps'])), '']
    for i, s in enumerate(t['steps']):
        L.append('%d. **%s.** %s' % (i + 1, s['title'], s['text']['standard']))
    L += ['', '**In more detail.** ' + t['detail'], '']
md = '\n'.join(L)
md = md.replace('’', "'")
assert all(ord(ch) < 128 for ch in md), [ch for ch in md if ord(ch) >= 128][:5]
open(OUT_MD, 'w', encoding='ascii').write(md)
print('tours:', len(TOURS), 'steps:', sum(len(t['steps']) for t in TOURS), '->', OUT_JSON, OUT_MD)
