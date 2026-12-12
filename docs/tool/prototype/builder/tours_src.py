"""Source of tours/builder.tours.json (the builder's tutorials, D-202 wave 2) and of tours/builder.md, the written page.
Run: python3 tours_src.py  -> writes both.  Texts: guided (plain), standard (with the numbers), expert (formulas and code),
author (what a shared model fixes).  Arms are written @A1@, @A2@, @A5@ and filled from shared/names.json."""
import json

import os
WORK = os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build')   # generated, not in the repository
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
OUT_JSON = WORK + '/tours/builder.tours.json'
OUT_MD = WORK + '/tours/builder.md'
NAMES = json.load(open(PROTO + 'frames/shared/names.json', encoding='utf8'))

DATA = ('The synthetic tutorial data: windows made by the pipeline\'s own bench generator from parameters it drew itself, '
        'so the true parameters behind every window are known.')


def st(target, title, g, s, e, a, action=None, expect=None):
    d = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a}}
    if expect:
        d['action'] = action or expect
        d['expect'] = expect
    return d


TOURS = [
 {'id': 'ranges', 'title': 'Setting the search\'s ranges', 'minutes': 6,
  'about': 'Searches, a range with its two heads, the switch "Search this", a problem and its fix, the reset, the GP\'s budget, the anchors, the training it implies, the block and copying it.',
  'steps': [
   st('mode', 'Open the search ranges',
      'Press "Do it for me": this tour needs the Expert layer and a search being set up.',
      '"Search ranges" is where the search is set up: every value the search tries is a range. The tour opens it in the Expert layer, where every group can be changed.',
      'Mode "Search ranges"; the tour sets the layer to Expert so that every axis is editable (the Standard layer edits the encoder\'s and the flow\'s ranges only).',
      'As the expert text.', expect='rangesSetup'),
   st('sp-searches', 'Which arms are searched', 'Add the search of @A2@.',
      'Each chip is one search of the GP, one arm of the model. The page starts from the code\'s default ranges with @A1@ alone; press @A2@ to add it.',
      'Each search is a campaign of CAMPAIGNS: the pins it puts on the axes decide which are free. @A2@ has the metric term always on, so its loss settings are searched.',
      'As the expert text.', expect='searchesCh'),
   st('ax-embedding_size', 'A range has two heads',
      'Embedding size is searched between two values. Drag the right head to 32, or type 32 in the box on the right and press Enter.',
      'The left head is the smallest value the search tries, the right head the largest; the boxes beside the slider are the same two numbers and can be typed. The heads cannot cross. Set the maximum to 32. A dot beside a name marks a row that differs from the code\'s default.',
      'One slider, two heads: the minimum and the maximum over the axis\'s allowed interval, on a log scale where the axis is log-scaled, in whole steps where it is an integer; typed numbers are clamped into the interval and never past the other head.',
      'As the expert text.', expect='embHi'),
   st('ax-dropout', 'Search this', 'Turn "Search this" off for the dropout: it is then held at one value.',
      'A value that is not searched is held at one value; the switch "Search this" changes between the two. Turn it off for the dropout.',
      'Held, a numeric axis is written as [v, v] in space_overrides (apply_overrides wants two ends) and pinned in every campaign; a categorical one as its one level.',
      'As the expert text.', expect='dropHeld'),
   st('grp-training', 'A range in the training group', 'Open "Training" and narrow the margin to 0.3 - 0.6.',
      'The training group holds the two extra terms and the optimiser. The tour opens it and narrows the margin of the metric term to 0.3 - 0.6.',
      'Margin [0.3, 0.6] while the loss type is searched: under "joint" and "joint_sep" the margin is not read and canonicalise_config writes 0.2 into it.',
      'As the expert text.', expect='marginCh'),
   st('ax-margin', 'The margin\'s row', 'The margin now reads 0.3 - 0.6, and a dot marks it as changed.',
      'A dot beside a name marks a row that differs from the code\'s default; the row also names the problem this range makes.',
      'The row differs from default_joint_space\'s range; the tuner\'s check (override_problems) is listed under it and in "Problems".',
      'As the expert text.'),
   st('problems', 'A problem', 'The section "Problems" names it. Open its row.',
      'Each problem is one row: its mark says whether the code refuses it or it is advice. Open the row about the margin: what it means, which control causes it, why, and how to handle it.',
      'The rows are the code\'s own refusals (here the tuner\'s, override_problems, raised before it starts) and the advice the code does not enforce; each opens in place.',
      'As the expert text.', expect='probOpened'),
   st('problems', 'Its fix', 'Press the first fix of the row: the margin is widened to contain 0.2.',
      'The fixes are buttons where they are mechanical; nothing changes until you press one. Press "Widen to 0.2 - 0.6".',
      'The fix widens the range to contain the value canonicalise_config writes, so the replay stays inside the space.',
      'As the expert text.', expect='marginFixed'),
   st('ranges-reset', 'Reset to the defaults', 'Press "Reset to the defaults", then confirm.',
      'The reset puts every range, held value and switch back to the code\'s defaults, after one confirmation; it is greyed out when nothing differs.',
      'space.js defaults(shape): default_joint_space\'s ranges for the current shape anchors, the pooling held at the campaigns\' 1; the searches stay.',
      'As the expert text.', expect='resetDone'),
   st('grp-gp', 'The GP\'s budget', 'Open "The GP\'s budget" and change a number.',
      'How many trials each search makes: random points first, then rounds proposed by the GP.',
      'search.n_initial_points + search.gp_rounds x search.trials_per_round trials per search.',
      'As the expert text.', expect='gpCh'),
   st('grp-tuner', 'The anchors', 'Change p.',
      'The anchors size the search for the problem: p and the embedding anchor set the flow\'s width rule, d_{theta} the draws\' lower bound.',
      'shape_anchors {p, d_theta, embedding_dim}: default_joint_space resolves hidden_features at about [2, 8] x max(p, E) and the draws at 4 d_{theta}; a range left at the code\'s follows a new anchor.',
      'As the expert text.', expect='anchorsCh'),
   st('training', 'The training it implies', 'The card counts the trials and the trainings this configuration asks for.',
      'The GP\'s search and the training, computed from the configuration: trials per search = initial points + rounds x trials per round, the searches, the ensemble\'s members and so the final trainings, the epochs\' bounds and the patience. Point at a row for its key and formula.',
      'Keys of hpc/pipeline/config.py: search.n_initial_points, gp_rounds, trials_per_round, max_concurrent_trials, the seeds, gp_noise_sigma, max_total_walltime_h; search.trial.epochs; best_fit.member_seeds, epochs, patience_epochs.',
      'As the expert text.'),
   st('cfg', 'The checks', 'The card says whether the configuration is ready.',
      'The card on the right says whether the configuration can be written; its problems are the rows of "Problems".',
      'config.py\'s schema, apply_overrides and joint_space.override_problems, ported and compared with the code.',
      'As the expert text.'),
   st('cfg-json', 'The configuration block', 'This is the text for the project\'s file.',
      'The search\'s keys as the project\'s configuration writes them.',
      'search.shape_anchors, search.space_overrides, search.flow, the GP\'s budget, and the searches (or synthetic.searches).',
      'As the expert text.'),
   st('cfg-copy', 'Copy it', 'Press "Copy the block".', 'Copy the block.', 'Copy the block to the clipboard.', 'As the expert text.', expect='copied'),
  ]},
 {'id': 'render', 'title': 'The ranges in the drawing', 'minutes': 3,
  'about': 'The smallest and the largest architecture of the ranges, moving a head, an instance drawn from the ranges, another, and back.',
  'steps': [
   st('mode', 'Open the search ranges', 'Press "Do it for me" to open "Search ranges" (in the Expert layer, where the heads can be moved).',
      'The drawing follows the mode: in "Search ranges" it shows the ranges, in "Model" one model. The tour opens the ranges in the Expert layer.',
      'Mode "Search ranges": the drawing\'s range scene (engine view.scene = "range"); layer Expert, so that every head can be moved.',
      'As the expert text.', expect='rangesSetup'),
   st('render-legend', 'The smallest and the largest',
      'The drawing shows two outlines: the smallest model the search can make, on top, and the largest, below. The bar names them with their number of parameters.',
      'The two ends of the current ranges, drawn alone: the smallest on top in grey, the largest below in the accent colour, each labelled with its blocks, its multiplier, E, its transforms and its parameters.',
      'Each end takes every searched axis at its low end (or at its high end), with the categorical levels that give fewer (more) parameters; the outlines are arch.js\'s layout of those two models.',
      'As the expert text.'),
   st('ax-depth_exponent', 'Move a head', 'Move a head of the depth: the outlines follow.',
      'Move a head of the depth exponent: the outline of that end changes as the head moves.',
      'The range drawing is re-laid out from the new ends a fraction of a second after a head moves.',
      'As the expert text.', expect='depthHi'),
   st('render-bar', 'Show an instance', 'Press "Show an instance" above the drawing.',
      'An instance is one model the search could train, drawn at random from the ranges. The outlines are hidden while it is shown.',
      'Each searched axis drawn uniformly over its range (log-uniformly where its prior is log), held axes at their value, pinned axes at their pin, for the first search chosen.',
      'As the expert text.', expect='instOn'),
   st('inst-another', 'Another', 'Press "Another" for a new draw.', 'Each press draws another model from the same ranges.', 'A new seed, the same ranges.', 'As the expert text.', expect='instAgain'),
   st('left', 'Back to the ranges', 'Press "Back to the ranges" on the left.', 'The outlines come back and the ranges can be changed again.', 'Mode "Search ranges" again; the instance is kept until the next draw.', 'As the expert text.', expect='rangesBack'),
  ]},
 {'id': 'drawing', 'title': 'One model in 3-D', 'minutes': 4,
  'about': 'Open one model, turn it, open a part and one of its operations, come back up, and read its values.',
  'steps': [
   st('mode', 'Open "Model"', 'Press "Do it for me": the drawing shows one model.',
      '"Model" shows one model: the loaded one, or an instance drawn from the ranges while a search is set up.',
      'Mode "Model": the drawing\'s model scene, the values read only in the left panel.',
      'As the expert text.', expect='modelOpen'),
   st('drawing', 'Turn and zoom',
      'The middle of the window is a drawing of the model. Drag to turn it, scroll to zoom.',
      'The window x on the left, the encoder, the embedding z on its sphere, the flow and the posterior on the right. Drag to turn, scroll to zoom.',
      'The drawing is the architecture of h_{psi} and q_{omega} as arch.js computes it (a port of hpc/dsn/backbone.py and of sbi/zuko\'s NSF). Cell values, the trace and the particles are illustrative.',
      'As the expert text; a shared model fixes this architecture layer for layer.'),
   st('drawing', 'Open a part',
      'Click a part of the drawing, for example the encoder. Or press "Do it for me".',
      'Click a part: the encoder, a stage, the head, the embedding or the flow. The camera moves to it and the inspector on the right describes it.',
      'Click any element; the engine focuses it and the inspector shows its description, shapes and parameter counts.',
      'As the expert text.', expect='partOpen'),
   st('crumbs', 'Where you are',
      'The path at the top of the inspector shows where you are in the model. Click a name to go back to it.',
      'The path goes from the whole model down to the part you opened; each name is a button back to that level.',
      'The parents of the focused path (model / encoder / stage / block / operation); each is a focus target.',
      'As the expert text.'),
   st('inspector', 'Open an operation',
      'Open one operation inside a block. Press "Do it for me" to open the first block\'s second operation.',
      'A block opens into its operations in order; in the Expert layer they are also listed in the inspector.',
      'An operation path is block:k/c i; the inspector gives its role, its shape and its parameter count.',
      'As the expert text.', expect='opOpen'),
   st('up', 'Up one level', 'Press "Up one level" to go back to the block.',
      '"Up one level" returns to the parent of what is open; clicking empty space in the drawing does the same.',
      'Up is the engine\'s back(): focus(parentOf(path)).', 'As the expert text.', expect='upDone'),
   st('model-values', 'The values', 'On the left, the model\'s values. They are read here, not changed.',
      'Every value of the model, grouped as in the code: encoder, flow, ensemble, training objective, optimiser. Read only.',
      'The hyper-parameters of the drawn model; for an instance, the draw from the ranges mapped onto the drawing\'s settings.',
      'As the expert text.'),
   st('sec-enc', 'The encoder\'s values', 'The encoder\'s values, with an "i" for each.',
      'Depth, multiplier, family, embedding, head and dropout of this model.', 'h_{psi}\'s settings as backbone.py reads them.', 'As the expert text.'),
   st('sec-flow', 'The flow\'s values', 'The flow\'s values.', 'Transforms, hidden features, hidden layers and bins.', 'q_{omega}\'s settings as zuko\'s NSF reads them.', 'As the expert text.'),
   st('sec-ens', 'The ensemble', 'How many models are trained and averaged.', 'Members trained from different seeds, averaged with equal weights.', 'M members, an equal-weight mixture.', 'As the expert text.'),
   st('sec-loss', 'The training objective', 'The extra terms of the training.', 'The metric term and the replicate term, with their weights.', 'lambda_{dsn}, the margin and mining; lambda_{rep}, the draws and the warm-up.', 'As the expert text.'),
   st('sec-opt', 'The optimiser', 'How the training steps.', 'Learning rate, beta_{1}, weight decay and batch size.', 'Adam\'s settings and the NPE batch size.', 'As the expert text.'),
  ]},
 {'id': 'pass', 'title': 'The forward pass and the views', 'minutes': 2,
  'about': 'Run a window through the model and switch the drawing\'s views on and off.',
  'steps': [
   st('mode', 'Open "Model"', 'Press "Do it for me": the views belong to one model.', 'The views are those of the model drawing.', 'Mode "Model".', 'As the expert text.', expect='modelOpen'),
   st('play', 'Run the forward pass',
      'Press "Forward pass": a window travels through the model, layer by layer.',
      'The forward pass follows one window through the stem, each stage, the head, the embedding and the flow. It needs "Motion" on in the settings.',
      'The pulse moves through the tensors in order; the particles then travel through the flow\'s transforms into the box. Illustrative values.',
      'As the expert text.', expect='played'),
   st('chip-loss', 'Training objective', 'Show the training objective.', 'Where each term of the objective attaches: the NPE term at the posterior, the metric term on the sphere, the replicate term across the flow.', 'The three terms and their gradients\' targets.', 'As the expert text; which terms are on is what distinguishes the arms @A1@, @A2@ and @A5@.', expect='viewLoss'),
   st('chip-ghosts', 'Ensemble', 'Show or hide the other members.', 'The other members of the ensemble, behind the first.', 'M - 1 ghosts of the same architecture.', 'As the expert text.', expect='viewGhosts'),
   st('chip-labels', 'Labels', 'Show or hide the labels.', 'The names and shapes written in the drawing.', 'Sprite labels.', 'As the expert text.', expect='viewLabels'),
   st('view-tools', 'Reset the view', '"Reset view" returns to the whole model.', '"Reset view" returns the camera to the whole model.', 'focus("model").', 'As the expert text.'),
   st('hud', 'The live numbers', 'At the bottom, the size of the model.', 'Parameters per member and in all, and the length of the signal through the encoder.', 'Counts from arch.js, checked against the code.', 'As the expert text.'),
  ]},
 {'id': 'settings', 'title': 'The settings', 'minutes': 3,
  'about': 'The gear: the four layers, the explanations, the motion and the palettes.',
  'steps': [
   st('settings-open', 'Open the settings', 'Press "Settings" at the top right.',
      'The gear opens the settings: the layer, the explanations, the motion and the palette. Escape, a click outside or the gear close it.',
      'One menu; every item is reachable by keyboard, the arrows move between them.',
      'As the expert text.', expect='menuOpen'),
   st('settings-menu', 'Guided', 'Press "Guided".', 'Press "Guided".', 'Press "Guided".', 'Press "Guided".', expect='layerGuided'),
   st('grp-encoder', 'The guided view',
      'In Guided the ranges are shown, not changed: choose where the search starts and which arms it searches.',
      'Guided shows every range as text; only the starting point and the main searches can be changed.',
      'Guided: the presets and the three main searches only.', 'As the expert text.'),
   st('settings-menu', 'Standard', 'Press "Standard".', 'Press "Standard".', 'Press "Standard".', 'Press "Standard".', expect='layerStandard'),
   st('grp-encoder', 'The standard view', 'Standard changes the encoder\'s and the flow\'s ranges.',
      'Standard changes the encoder\'s and the flow\'s ranges; the training group is read only.', 'Standard: the encoder\'s and the flow\'s axes.', 'As the expert text.'),
   st('settings-menu', 'Expert', 'Press "Expert".', 'Press "Expert".', 'Press "Expert".', 'Press "Expert".', expect='layerExpert'),
   st('cfg-json', 'The expert view', 'Expert changes everything and shows the configuration block.',
      'Expert changes every range, the GP\'s budget and the tuner, and shows the block for the configuration.', 'Expert: every axis, the anchors, the budget and the JSON.', 'As the expert text.'),
   st('settings-menu', 'Author', 'Press "Author".', 'Press "Author".', 'Press "Author".', 'Press "Author".', expect='layerAuthor'),
   st('cfg-author', 'The author view', 'Author adds what a shared model fixes.',
      'Author adds, for each value the plan fixes, what a shared model has to keep.', 'The bundle\'s fixed settings, from the explanations\' author sections.', 'As the expert text.'),
   st('settings-menu', 'Explanations on', 'Turn "Explanations" on: the notes and the "i" buttons appear.',
      'They are off at first, as everywhere in the tool: with them on, every value has its "i" and the panels their notes.', 'The notes, the "i" buttons and the inspector\'s prose are shown.', 'As the expert text.', expect='explainOn'),
   st('settings-menu', 'Explanations off', 'Turn them off again: only names, values and units remain.', 'Turn the explanations off again.', 'Off.', 'As the expert text.', expect='explainOff'),
   st('settings-menu', 'Motion', 'Turn "Motion" off or on.', 'With motion off nothing moves: the drawing changes at once and the forward pass is off.', 'Tweens end at once, the shimmer and the pulse stop.', 'As the expert text.', expect='motionCh'),
   st('settings-menu', 'A palette', 'Pick another palette.', 'Four palettes, two light and two dark.', 'Pick a palette.', 'Pick a palette.', expect='palCh'),
  ]},
 {'id': 'explain', 'title': 'An explanation card', 'minutes': 1,
  'about': 'Open the explanation of one parameter and close it.',
  'steps': [
   st('mode', 'Open the search ranges', 'Press "Do it for me".', 'Open "Search ranges".', 'Mode "Search ranges".', 'As the expert text.', expect='rangesOpen'),
   st('ax-embedding_size', 'Press an "i"', 'Press the "i" of "Embedding size E".',
      'Every value has an "i": it opens its explanation in the inspector, at the detail of your layer.',
      'explainFor(DB, "embedding_size", layer): the sections of texts/explain.json for this layer.', 'As the expert text.', expect='paramEmb'),
   st('excard', 'Read the card', 'The card says what the value is and what it does.',
      'What it is, its unit, and what it changes, at the standard level.', 'The expert sections: the formula and the code that reads it.', 'The author section: what a shared model fixes.'),
   st('inspector', 'Close it', 'Press "Close" at the top of the inspector.', 'Press "Close".', 'Press "Close".', 'Press "Close".', expect='paramClosed'),
  ]},
 {'id': 'data', 'title': 'The synthetic tutorial data', 'minutes': 3,
  'about': 'What the synthetic data are, why their true parameters are known, and the search set up on them.',
  'steps': [
   st('mode', 'Open the search ranges',
      'Press "Do it for me": the tour opens "Search ranges" in the Expert layer.',
      'The tour opens "Search ranges" and switches to Expert, where every group of the ranges is shown.',
      'Mode "Search ranges", a search being set up, layer Expert (Author stays Author).',
      'As the expert text.', expect='rangesSetup'),
   st('sp-searches', 'Load the synthetic data\'s search',
      'Press "Do it for me": the tour loads the search of the synthetic tutorial data. These are recordings made by a simulator, not by a lab, so the true answer behind each window is known.',
      'The synthetic tutorial data are made by the pipeline\'s bench generator: a burst model of 100 units at 100 Hz, cut into windows of 180 s. Each window comes from parameters the generator drew itself, so they are known; the cohorts\' parameters are recorded but withheld from training, so the model can be scored against them.',
      'hpc/pipeline/projects/synth/synth.json (kind synthetic): theta in (0, 1)^{10} mapped affinely onto ten burst parameters (bench_burst_provider.BENCH_AXES); arm S: 20,000 theta on the whole box, 2 wells x 1 window; arm R: the cohorts, theta recorded and withheld (build_latent_bank.py, theta_withheld).',
      'As the expert text; the tour loads exactly the synthetic project\'s search keys.', expect='presetSynth'),
   st('sp-searches', 'The searches and the cohorts',
      'Three arms are searched. @A2@ and @A5@ are searched once on each of two synthetic groups of donors: one built exactly like the simulation, one with a deliberate mismatch.',
      'Five searches: @A1@ once, @A2@ and @A5@ once per cohort. R0 and R3 are two independent cohorts of 3 conditions x 9 donors x 2 wells x 6 windows; R0 has no simulation gap (pi = 0), R3 a gap of severity pi = 0.3 (a shifted range of the free axes, a slow drift, contaminated windows).',
      'synthetic.searches: @A1@ on R0 (its best fit is scored on R3 at the evaluation), @A2@ and @A5@ on R0 and on R3; synthetic.real: R0 pi = 0, R3 pi = 0.3 with the gap modes range_shift, drift and contamination (latent_gap.py).',
      'As the expert text.'),
   st('grp-tuner', 'The anchors',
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
 {'id': 'look', 'title': 'The other windows', 'minutes': 1,
  'about': 'The way back to the Viewer, the menu of the layouts and the list of tours.',
  'steps': [
   st('layouts-open', 'The other windows',
      '"Viewer" goes back to the front page; "Layouts" opens any of the layouts, or this model builder.',
      '"Viewer" returns to the front page; the menu "Layouts" lists every layout and the model builder in one fixed order, the same in every window, with this page checked.',
      'The kit\'s top bar parts: the Viewer link (Main.dc.html) and the Layouts menu (shared/names.json "layouts").', 'As the expert text.'),
   st('tutorials', 'The tutorials', 'This button lists every tour.', 'Every tour, with what it covers.', 'The list of tours.', 'The list of tours.'),
  ]},
]


def fill(t):
    return t.replace('@A1@', NAMES['arms']['A1']).replace('@A2@', NAMES['arms']['A2']).replace('@A5@', NAMES['arms']['A5'])


def plain(t):
    import re
    return re.sub(r'\^\{([^}]*)\}', r'^\1', re.sub(r'_\{([^}]*)\}', r'_\1', fill(t)))


def write():
    doc = {'frame': 'Builder', 'data': DATA, 'tours': TOURS}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(doc, open(OUT_JSON, 'w', encoding='utf8'), indent=1, ensure_ascii=True)
    L = ['# The model builder: tutorials', '',
         'The model builder shows the joint model, an encoder that summarises a window of activity and a flow that turns the '
         'summary into a distribution over a simulator\'s parameters, in three dimensions. It has two modes: "Search ranges", '
         'where the ranges of a search are set and the drawing shows the smallest and the largest model they allow, and "Model", '
         'which shows one model: a loaded one, or an instance drawn from the ranges. Each section below is one of the interactive tours of the "Tutorials" button, step '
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
