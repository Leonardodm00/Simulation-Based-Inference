"""Source of tours/builder.tours.json (the builder's tutorials, D-202 wave 2) and of tours/builder.md, the written page.
Run: python3 tours_src.py  -> writes both.  Texts: guided (plain), standard (with the numbers), expert (formulas and code),
author (what a shared model fixes).  Arms are written @A1@, @A2@, @A5@ and filled from shared/names.json."""
import json

OUT_JSON = '/home/claude/work/proto/tours/builder.tours.json'
OUT_MD = '/home/claude/work/proto/tours/builder.md'
NAMES = json.load(open('/home/claude/work/proto/shared/names.json', encoding='utf8'))

DATA = ('The synthetic tutorial data: windows made by the pipeline\'s own bench generator from parameters it drew itself, '
        'so the true parameters behind every window are known.')


def st(target, title, g, s, e, a, action=None, expect=None):
    d = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a}}
    if expect:
        d['action'] = action or expect
        d['expect'] = expect
    return d


TOURS = [
 {'id': 'drawing', 'title': 'The 3-D drawing', 'minutes': 3,
  'about': 'Turn the model, open a part and one of its operations, and come back up.',
  'steps': [
   st('drawing', 'Turn and zoom',
      'The middle of the window is a drawing of the model. Drag to turn it, scroll to zoom.',
      'The drawing is built from the settings in "One model": the window x on the left, the encoder, the embedding z on its sphere, the flow and the posterior on the right. Drag to turn, scroll to zoom.',
      'The drawing is the architecture of h_{psi} and q_{omega} as arch.js computes it from the settings (a port of hpc/dsn/backbone.py and of sbi/zuko\'s NSF). Cell values, the trace and the particles are illustrative. Drag to orbit, scroll to zoom.',
      'As the expert text. A shared model fixes this architecture: what is drawn is what a bundle would have to reproduce, layer for layer.'),
   st('drawing', 'Open a part',
      'Click a part of the drawing, for example the encoder. Or press "Do it for me".',
      'Click a part: the encoder, a stage, the head, the embedding or the flow. The camera moves to it and the inspector on the right describes it.',
      'Click any element; the engine focuses it (engine_4_loop.js focus) and the inspector shows _desc for its path, with its shapes and parameter counts.',
      'As the expert text; the parameter counts in the inspector are the ones a shared model must match.', expect='partOpen'),
   st('crumbs', 'Where you are',
      'The path at the top shows where you are in the model. Click a name to go back to it.',
      'The breadcrumbs show the path from the whole model down to the part you opened; each name is a button back to that level.',
      'The breadcrumbs are the parents of the focused path (model / encoder / stage / block / operation); each is a focus target.',
      'As the expert text.'),
   st('inspector', 'Open an operation',
      'Open one operation inside a block: a convolution, a normalisation, an activation. Press "Do it for me" to open the first block\'s second operation.',
      'A block opens into its operations in order. In the Expert layer they are also listed in the inspector; in every layer you can click one in the drawing.',
      'An operation path is block:k/c i; the inspector gives its role, its shape and its parameter count, and the Expert layer lists the operations in order with their counts.',
      'As the expert text; the operations and their order are part of what a shared model fixes.', expect='opOpen'),
   st('up', 'Up one level',
      'Press "Up one level" to go back to the block.',
      '"Up one level" returns to the parent of what is open; clicking empty space in the drawing does the same.',
      'Up is the engine\'s back(): focus(parentOf(path)).',
      'As the expert text.', expect='upDone'),
   st('inspector', 'Read the inspector',
      'The inspector says what the part is and why it is there, in plain words.',
      'The inspector says what the part is, what it is in this model, with its numbers, and why it is there.',
      'The inspector adds the numbers table and, for a block, the operations list. The descriptions are drafts written from the code, cited at the bottom.',
      'As the expert text.'),
  ]},
 {'id': 'pass', 'title': 'The forward pass and the views', 'minutes': 2,
  'about': 'Run a window through the model and switch the drawing\'s views on and off.',
  'steps': [
   st('play', 'Run the forward pass',
      'Press "Forward pass": a window travels through the model, from the recording to the parameters.',
      '"Forward pass" animates one window through the encoder into the embedding and through the flow into the posterior.',
      'The pass follows the order of evaluation: x, the stem, the stages, the head, z = h_{psi}(x), then the flow\'s transforms from noise u to theta. It is illustrative: nothing is computed from data.',
      'As the expert text.', expect='played'),
   st('chip-loss', 'Training objective',
      'This switch shows how the model is trained: the parts of the score it learns from.',
      '"Training objective" draws the three terms of the joint loss: the NPE term and, when they are on, the metric term and the replicate term.',
      'The objective is -log q_{omega}(theta | h_{psi}(x)) + lambda_{dsn} l_{DSN} + lambda_{rep} L_{rep}; the drawing shows which parameters each term\'s gradient reaches (omega and psi, psi only, psi only).',
      'As the expert text; which terms are on is what distinguishes the arms @A1@, @A2@ and @A5@.', expect='viewLoss'),
   st('chip-range', 'Search range',
      'This switch shows the smallest and the largest encoder the search can try.',
      '"Search range" draws the two corners of the search\'s box over depth and width multiplier, with their parameter counts.',
      'The corners are the space\'s (depth, multiplier) bounds at the largest family, E and head; they follow the space tab.',
      'As the expert text.', expect='viewRange'),
   st('chip-ghosts', 'Ensemble',
      'This switch shows or hides the other members of the ensemble behind the model.',
      '"Ensemble" draws the M members trained from different seeds; their posteriors are averaged with equal weights.',
      'The mixture is (1/M) sum_{m} q_{omega_{m}}(theta | h_{psi_{m}}(x)).',
      'As the expert text.', expect='viewGhosts'),
   st('chip-labels', 'Labels',
      'This switch shows or hides the names on the drawing.',
      '"Labels" shows or hides the names of the parts.',
      '"Labels" toggles the text sprites of the drawing.',
      'As the expert text.', expect='viewLabels'),
   st('view-tools', 'Reset the view',
      '"Reset view" brings the whole model back into view.',
      '"Reset view" returns to the whole model.',
      '"Reset view" focuses the path "model".',
      'As the expert text.'),
   st('hud', 'The live numbers',
      'The bar at the bottom counts the model\'s parameters and shows how the window shrinks inside the encoder.',
      'The bottom bar gives the parameters per member and for all members, the length through the encoder and the receptive field; a warning appears when the settings make the signal too short.',
      'The counts are arch.js\'s, checked against the code (arch_check); the length sequence is W, ceil(W / 4), then halved per stage.',
      'As the expert text; these counts are what a shared model must reproduce.'),
  ]},
 {'id': 'model', 'title': 'One model', 'minutes': 3,
  'about': 'Each section of "One model": encoder, flow, ensemble, training objective, optimiser.',
  'steps': [
   st('tab-model', 'Open "One model"',
      'Open the tab "One model". The tour sets the builder to "Setting up a training", where the drawing can change.',
      'Open "One model" while setting up a training: its sliders change the model that is drawn.',
      'Open "One model" in a set-up. The settings are the drawn model\'s hyper-parameters; the band on a slider is the search\'s range.',
      'As the expert text.', expect='modelOpen'),
   st('sec-enc', 'The encoder',
      'The encoder reads a window and turns it into a short summary. Change its depth (in this layer, press "Do it for me"): the drawing rebuilds.',
      'Encoder: depth (2^{d} blocks), width multiplier, block family, embedding size E, what the head reads, the pooling and the dropout. Change the depth and watch the stages change.',
      'h_{psi}: stem, 2^{d} residual blocks in stages of widths w_{j} = w_{0} m^{k_{j}} (RegNet\'s quantised rule), the head and the L2 normalisation onto the unit sphere of R^{E}.',
      'As the expert text; every value here is fixed in a shared model.', expect='depthCh'),
   st('sec-flow', 'The flow',
      'The flow turns the summary into the probable values of the parameters. Change its number of steps.',
      'Flow: the number of transforms, the hidden features and layers of the conditioners, the spline bins (10, fixed by the code).',
      'q_{omega}: a neural spline flow of K masked autoregressive transforms, each a monotonic rational-quadratic spline per parameter, conditioned on z.',
      'As the expert text.', expect='transformsCh'),
   st('sec-ens', 'The ensemble',
      'Several copies of the model are trained and their answers averaged. Change how many.',
      'Members: models trained from different seeds, averaged with equal weights.',
      'M members; the posterior is the equal-weight mixture of the members\' flows.',
      'As the expert text.', expect='membersCh'),
   st('sec-loss', 'The training objective',
      'What the model learns from. Change the weight of the replicate term.',
      'The metric term and the replicate term, their weights and settings; the arm decides which are on.',
      'lambda_{dsn} and lambda_{rep} in log_{10}, the margin and the mining of l_{DSN}, the draws and the warm-up of L_{rep}.',
      'As the expert text.', expect='lamRepCh'),
   st('sec-opt', 'The optimiser',
      'How fast the model learns. Change the learning rate.',
      'The learning rate, 1 - beta_{1}, the weight decay and the batch size of the NPE term.',
      'lr, 1 - beta_{1} and the weight decay on log_{10} scales; 1 - beta_{2} is fixed by the plan.',
      'As the expert text.', expect='lrCh'),
   st('hud', 'The numbers follow',
      'The counts at the bottom follow every change.',
      'The parameter counts and lengths at the bottom follow the settings.',
      'The counts are recomputed from the architecture on every change.',
      'As the expert text.'),
  ]},
 {'id': 'purpose', 'title': 'Setting up or loaded', 'minutes': 2,
  'about': 'The two purposes of the builder: setting up a training, or looking at a loaded model.',
  'steps': [
   st('tab-space', 'Open the search\'s space',
      'Open the tab "The search\'s space" while setting up a training.',
      'Open "The search\'s space" in a set-up.',
      'Open the space tab with the purpose "Setting up a training".',
      'As the expert text.', expect='spaceOpen'),
   st('purpose', 'A loaded model',
      'Press "A loaded model". Now the model is only shown, nothing can be changed.',
      '"A loaded model" makes every control read only, in every layer: the model is inspected, not changed.',
      'With the purpose "loaded" the setters of the settings and of the space refuse every change.',
      'As the expert text.', expect='loadedOn'),
   st('sp-summary', 'What a loaded model shows',
      'The search the model came from is summarised here, each value with its explanation. "One model" lists its settings the same way.',
      'A loaded model shows its search as a summary and its settings as read-only values; the drawing, the views and the explanations all still work.',
      'The summary gives the searches, the free axes per search and the GP\'s budget; no configuration block is written for a loaded model.',
      'As the expert text.'),
   st('purpose', 'Back to setting up',
      'Press "Setting up a training" to change things again.',
      'Back to "Setting up a training".',
      'Back to the purpose "setup".',
      'As the expert text.', expect='setupOn'),
  ]},
 {'id': 'layers', 'title': 'The four layers', 'minutes': 3,
  'about': 'Guided, Standard, Expert and Author: what each shows and lets you change.',
  'steps': [
   st('tab-space', 'Open the search\'s space',
      'Open the tab "The search\'s space" while setting up a training: it is where the layers differ most.',
      'Open the space tab in a set-up.',
      'Open the space tab in a set-up.',
      'As the expert text.', expect='spaceOpen'),
   st('layers', 'Guided',
      'Press "Guided".',
      'Press "Guided": the simplest layer.',
      'Press "Guided".',
      'Press "Guided".', expect='layerGuided'),
   st('sp-summary', 'The guided view',
      'Guided lets you choose where the search starts and which arms it searches; everything else is a short summary.',
      'In Guided only the starting point and the main searches can be changed; the rest is summarised and every value has its explanation.',
      'Guided: presets and the main searches only; no slider; explanations of one section.',
      'As the expert text.'),
   st('layers', 'Standard', 'Press "Standard".', 'Press "Standard".', 'Press "Standard".', 'Press "Standard".', expect='layerStandard'),
   st('sp-blocks', 'The standard view',
      'Standard also lets you set the encoder\'s and the flow\'s ranges; the other blocks are shown.',
      'Standard adds searched or held, the ranges and the suggestions for the encoder and the flow, and the map; the other blocks, the anchors and the GP\'s budget are read only; no configuration block.',
      'Standard: the encoder and flow blocks editable, the rest read-only; explanations with four sections.',
      'As the expert text.'),
   st('layers', 'Expert', 'Press "Expert".', 'Press "Expert".', 'Press "Expert".', 'Press "Expert".', expect='layerExpert'),
   st('cfg-json', 'The expert view',
      'Expert shows everything, including the block to paste into a configuration.',
      'Expert opens every block, the anchors, the GP\'s budget and the configuration block.',
      'Expert: every axis, the anchors, the GP, the JSON block; explanations with formulas, ranges and where the code reads each value.',
      'As the expert text.'),
   st('layers', 'Author', 'Press "Author".', 'Press "Author".', 'Press "Author".', 'Press "Author".', expect='layerAuthor'),
   st('cfg-author', 'The author view',
      'Author adds what a shared model fixes.',
      'Author adds, under the configuration, what a shared model fixes.',
      'Author adds the bundle\'s view: what a shared model fixes and what must match.',
      'This is your layer: each fixed setting, with what the bundle records about it.'),
   st('layers', 'Choose your layer',
      'Pick the layer you want to work in; the explanations follow it.',
      'Pick your layer; explanations and the tours\' texts follow it.',
      'Pick your layer; the explanations and the tours follow it.',
      'Pick your layer.'),
  ]},
 {'id': 'explain', 'title': 'An explanation card', 'minutes': 1,
  'about': 'Open the explanation of a setting with its "i" button, read it and close it.',
  'steps': [
   st('tab-model', 'Open "One model"', 'Open "One model".', 'Open "One model" in a set-up.', 'Open "One model" in a set-up.', 'As the expert text.', expect='modelOpen'),
   st('sec-enc', 'Press an "i"',
      'Press the "i" beside "Embedding size E".',
      'Press the "i" beside "Embedding size E": every setting, axis and fixed value has one.',
      'Press the "i" of the embedding size: it selects the parameter and the inspector shows its card.',
      'As the expert text.', expect='paramEmb'),
   st('excard', 'Read the card',
      'The card says what the setting does.',
      'The card says what it does, what it works with, what it changes and its typical values.',
      'The card adds the formula, the range in the code and where the code reads it.',
      'The card adds what the bundle records and what must match.'),
   st('inspector', 'Close it', 'Press "Close" at the top of the inspector.', 'Press "Close".', 'Press "Close".', 'Press "Close".', expect='paramClosed'),
  ]},
 {'id': 'data', 'title': 'The synthetic tutorial data', 'minutes': 3,
  'about': 'What the synthetic data are, why their true parameters are known, and the search set up on them.',
  'steps': [
   st('tab-space', 'Open the search\'s space',
      'Press "Do it for me": the tour opens the search\'s space in a set-up, in the Expert layer.',
      'The tour opens the search\'s space in a set-up and switches to Expert, where every part of the space is shown.',
      'The space tab, purpose setup, layer Expert (author stays Author).',
      'As the expert text.', expect='spaceSetup'),
   st('sp-presets', 'Start from the synthetic data',
      'Press "Synthetic tutorial data". These are recordings made by a simulator, not by a lab, so the true answer behind each window is known.',
      'The synthetic tutorial data are made by the pipeline\'s bench generator: a burst model of 100 units at 100 Hz, cut into windows of 180 s. Each window comes from parameters the generator drew itself, so they are known; the cohorts\' parameters are recorded but withheld from training, so the model can be scored against them.',
      'hpc/pipeline/projects/synth/synth.json (kind synthetic): theta in (0, 1)^{10} mapped affinely onto ten burst parameters (bench_burst_provider.BENCH_AXES); arm S: 20,000 theta on the whole box, 2 wells x 1 window; arm R: the cohorts, theta recorded and withheld (build_latent_bank.py, theta_withheld).',
      'As the expert text; the preset holds exactly the synthetic project\'s search keys.', expect='presetSynth'),
   st('sp-searches', 'The searches and the cohorts',
      'Three arms are searched. @A2@ and @A5@ are searched once on each of two synthetic groups of donors: one built exactly like the simulation, one with a deliberate mismatch.',
      'Five searches: @A1@ once, @A2@ and @A5@ once per cohort. R0 and R3 are two independent cohorts of 3 conditions x 9 donors x 2 wells x 6 windows; R0 has no simulation gap (pi = 0), R3 a gap of severity pi = 0.3 (a shifted range of the free axes, a slow drift, contaminated windows).',
      'synthetic.searches: @A1@ on R0 (its best fit is scored on R3 at the evaluation), @A2@ and @A5@ on R0 and on R3; synthetic.real: R0 pi = 0, R3 pi = 0.3 with the gap modes range_shift, drift and contamination (latent_gap.py).',
      'As the expert text.'),
   st('sp-anchors', 'The anchors',
      'The search is sized for the ten parameters of the generator.',
      'p = d_{theta} = 10, the generator\'s ten parameters, and the embedding anchor 64.',
      'shape_anchors {p: 10, d_theta: 10, embedding_dim: 64}: p sets the flow\'s width rule, d_{theta} the draws\' lower bound 4 d_{theta} = 40.',
      'As the expert text.'),
   st('cfg-json', 'The configuration block',
      'This is the text that goes into the project\'s file.',
      'The block reproduces the synthetic project\'s search keys: the anchors, the overrides (depth 3-5, embedding 16-64, both poolings), the flow and the budget of 20 + 4 x 10 = 60 trials per search, and the five searches.',
      'It writes synthetic.searches (name, campaign, real, alt_best_fit false) and the search keys; search.campaign and search.arm do not exist in a synthetic configuration (config.py SCHEMA_SYNTHETIC).',
      'As the expert text.'),
  ]},
 {'id': 'space', 'title': 'The search\'s space', 'minutes': 6,
  'about': 'Start from, searches, anchors, searched or held, ranges, a suggestion, a problem and its fix, the map, the GP\'s budget, the block and copying it.',
  'steps': [
   st('tab-space', 'Open the search\'s space',
      'Press "Do it for me": this tour needs the Expert layer and a set-up.',
      'The tour opens the space in a set-up and switches to Expert.',
      'The space tab, purpose setup, layer Expert (author stays Author).',
      'As the expert text.', expect='spaceSetup'),
   st('sp-presets', 'Start from', 'Press "Synthetic tutorial data".',
      'A starting point fills every axis; start from the synthetic tutorial data.',
      'A preset sets the anchors, the overrides, the flow and the budget of a project file.',
      'As the expert text.', expect='presetSynth'),
   st('sp-searches', 'Which arms are searched',
      'Turn @A5@ off (or press "Do it for me"). You can turn it back on later.',
      'Each chip is a search; switching one off removes its searches on both cohorts.',
      'Campaigns of the joint space (joint_space.py CAMPAIGNS); variants appear only in Expert and Author.',
      'As the expert text.', expect='searchesCh'),
   st('sp-anchors', 'The anchors', 'Change p.',
      'p and the embedding anchor set the flow\'s width rule; d_{theta} sets the draws\' lower bound.',
      'default_joint_space(p, embedding_dim, d_theta): ranges left at the code\'s follow the anchors.',
      'As the expert text.', expect='anchorsCh'),
   st('ax-dropout', 'Searched or held', 'Hold the dropout at one value.',
      'Each axis is searched over a range or held at one value; hold the dropout.',
      'A held numeric axis is written [v, v] and pinned by apply_overrides.',
      'As the expert text.', expect='dropHeld'),
   st('ax-dropout', 'A suggestion', 'Press the suggestion "Code" under the dropout.',
      'Suggestions offer the code\'s range, the project\'s, a cost limit or a fix; apply the code\'s range.',
      'The "Code" suggestion restores config.SearchConfig.dropout_range.',
      'As the expert text.', expect='dropSearched'),
   st('blk-dsn_loss', 'A range', 'Open the metric term\'s block and narrow the margin to 0.3 - 0.6.',
      'Narrow the margin\'s range to 0.3 - 0.6.',
      'Set margin [0.3, 0.6] under the @A2@ search, whose loss type is free.',
      'As the expert text.', expect='marginCh'),
   st('ax-margin', 'A problem and its fix',
      'A warning appears: press the suggestion "Fix".',
      'The margin must contain 0.2, the value it takes when the loss type does not read it; apply "Fix".',
      'canonicalise_config writes margin 0.2 for loss types that do not read it; outside the range the ledger cannot be replayed into the GP. "Fix" widens the range to contain it.',
      'As the expert text.', expect='marginFixed'),
   st('sp-map', 'The map', 'Click a square of the map to draw that encoder.',
      'The map colours the encoder\'s size over depth and width multiplier; your space is outlined; click a cell to draw it.',
      'Cells at depth 3-6 and multiplier 1.5-3.0 set (d, m) in one update; a dot marks a signal one step long before the last stage.',
      'As the expert text.', expect='mapPicked'),
   st('sp-blocks', 'The other blocks',
      'The other blocks hold the training terms, the flow and the optimiser.',
      'Open the replicate term, the flow and the optimiser blocks the same way.',
      'The five blocks follow JOINT_KNOB_ORDER; switches are set by the campaign.',
      'As the expert text.'),
   st('sp-fixed', 'Fixed by the plan', 'These values never change.',
      'These settings are fixed by the plan, outside the space.',
      'FIXED: stem and group width, GroupNorm, kernels and strides, the bins, strict semi-hard mining, the separation warm-up, 1 - beta_{2}.',
      'As the expert text: a shared model carries them as they are.'),
   st('sp-gp', 'The GP\'s budget', 'Press the suggestion under the budget.',
      'Initial random points, GP rounds and trials per round; the suggestion gives 3.8 initial points per free axis.',
      'About n_initial + rounds x trials per round trials per search.',
      'As the expert text.', expect='gpCh'),
   st('cfg', 'The checks', 'The card says whether the configuration is ready.',
      'The card checks the configuration with the code\'s rules and lists every problem.',
      'config.py\'s schema, apply_overrides, the canonical values and the draws\' bound, ported and compared with the code.',
      'As the expert text.'),
   st('cfg-json', 'The configuration block', 'This is the text for the project\'s file.',
      'The search keys for the project\'s file.',
      'Replace these keys and keep the others.',
      'As the expert text.'),
   st('cfg-copy', 'Copy it', 'Press "Copy the block".', 'Copy the block.', 'Copy the block to the clipboard.', 'As the expert text.', expect='copied'),
  ]},
 {'id': 'look', 'title': 'Palettes and the other windows', 'minutes': 1,
  'about': 'The colour palettes, the links to the other windows and this list.',
  'steps': [
   st('palettes', 'A palette', 'Pick another palette.', 'Four palettes, two light and two dark.', 'Pick a palette.', 'Pick a palette.', expect='palCh'),
   st('links', 'The other windows',
      '"The three arms" and "Preprocessing" open the other windows of the tool.',
      '"The three arms" compares @A1@, @A2@ and @A5@; "Preprocessing" shows how windows are cut from recordings.',
      'Links to Arms.dc.html and Preprocess.dc.html.',
      'As the expert text.'),
   st('tutorials', 'The tutorials', 'This button lists every tour.', 'Every tour, with what it covers and how long it takes.', 'The list of tours.', 'The list of tours.'),
  ]},
]


def fill(t):
    return t.replace('@A1@', NAMES['arms']['A1']).replace('@A2@', NAMES['arms']['A2']).replace('@A5@', NAMES['arms']['A5'])


def plain(t):
    import re
    return re.sub(r'\^\{([^}]*)\}', r'^\1', re.sub(r'_\{([^}]*)\}', r'_\1', fill(t)))


def write():
    doc = {'frame': 'Builder', 'data': DATA, 'tours': TOURS}
    json.dump(doc, open(OUT_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=True)
    L = ['# The model builder: tutorials', '',
         'The model builder shows the joint model, an encoder that summarises a window of activity and a flow that turns the '
         'summary into a distribution over a simulator\'s parameters, in three dimensions; it sets up the search\'s space for a '
         'training, or shows a loaded model. Each section below is one of the interactive tours of the "Tutorials" button, step '
         'for step, so it can be followed without them.', '',
         '## The synthetic tutorial data', '',
         'The tours start from the preset "%s". The data were made by the pipeline\'s own bench generator: a burst model of 100 '
         'units, sampled at 100 Hz and cut into windows of 180 s (18,000 samples). Each window comes from ten parameters the '
         'generator drew itself, mapped onto ten burst properties (burst rate, irregularity, the spread of the intervals between '
         'bursts, the number of fragments, the rate inside a burst, participation, burst duration, fragment duty, the concentration of '
         'participation, the background rate), so the true parameters of every window are known.' % NAMES['presets']['synth'], '',
         'There are two arms of data. The simulated arm draws 20,000 parameter vectors uniformly over the whole box, two wells '
         'each, one window per well (40,000 windows). The synthetic "real" arm is two independent cohorts, R0 and R3, each of 3 '
         'conditions x 9 donors x 2 wells x 6 windows (324 windows). R0 is built exactly like the simulation (gap severity 0); R3 '
         'has a deliberate simulation gap of severity 0.3: the range of the free parameters shifted, a slow drift, and '
         'contaminated windows. The cohorts\' parameters are recorded but withheld from training, so the fitted model can be '
         'scored against them.', '',
         'The search set up on these data has five searches: %s once, and %s and %s once on each cohort; 20 initial points then '
         '4 rounds of 10, 60 trials per search; the encoder\'s depth 3 to 5, the embedding 16 to 64, both poolings.'
         % (NAMES['arms']['A1'], NAMES['arms']['A2'], NAMES['arms']['A5']), '']
    for k, t in enumerate(TOURS, 1):
        L += ['## Tour %d: %s' % (k, t['title']), '', plain(t['about']), '']
        for i, s in enumerate(t['steps'], 1):
            L.append('%d. **%s**: %s' % (i, s['title'], plain(s['text']['standard'])))
        L += ['', 'In more detail: ' + ' '.join(plain(s['text']['expert']) for s in t['steps'] if not s['text']['expert'].startswith('As the expert') and not s['text']['expert'].startswith('Press')), '']
    md = '\n'.join(L).replace('’', "'")
    md.encode('ascii')
    open(OUT_MD, 'w', encoding='ascii').write(md)
    print('written', OUT_JSON, OUT_MD, sum(len(t['steps']) for t in TOURS), 'steps in', len(TOURS), 'tours')


if __name__ == '__main__':
    write()
