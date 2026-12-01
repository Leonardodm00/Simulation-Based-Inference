# The model builder: tutorials

The model builder shows the joint model, an encoder that summarises a window of activity and a flow that turns the summary into a distribution over a simulator's parameters, in three dimensions. It has two modes: "Search ranges", where the ranges of a search are set and the drawing shows the smallest and the largest model they allow, and "Model", which shows one model: a loaded one, or an instance drawn from the ranges. Each section below is one of the interactive tours of the "Tutorials" button, step for step, so it can be followed without them.

## The synthetic tutorial data

The tours start from the preset "Synthetic tutorial data". The data were made by the pipeline's own bench generator: a burst model of 100 units, sampled at 100 Hz and cut into windows of 180 s (18,000 samples). Each window comes from ten parameters the generator drew itself, mapped onto ten burst properties (burst rate, irregularity, the spread of the intervals between bursts, the number of fragments, the rate inside a burst, participation, burst duration, fragment duty, the concentration of participation, the background rate), so the true parameters of every window are known.

There are two arms of data. The simulated arm draws 20,000 parameter vectors uniformly over the whole box, two wells each, one window per well (40,000 windows). The synthetic "real" arm is two independent cohorts, R0 and R3, each of 3 conditions x 9 donors x 2 wells x 6 windows (324 windows). R0 is built exactly like the simulation (gap severity 0); R3 has a deliberate simulation gap of severity 0.3: the range of the free parameters shifted, a slow drift, and contaminated windows. The cohorts' parameters are recorded but withheld from training, so the fitted model can be scored against them.

The search set up on these data has five searches: A1 once, and A2 and A5 once on each cohort; 20 initial points then 4 rounds of 10, 60 trials per search; the encoder's depth 3 to 5, the embedding 16 to 64, both poolings.

## Tour 1: Setting the search's ranges

Searches, a range with its two heads, the switch "Search this", a problem and its fix, the reset, the GP's budget, the anchors, the training it implies, the block and copying it.

1. **Open the search ranges**: "Search ranges" is where the search is set up: every value the search tries is a range. The tour opens it in the Expert layer, where every group can be changed.
2. **Which arms are searched**: Each chip is one search of the GP, one arm of the model. The page starts from the code's default ranges with A1 alone; press A2 to add it.
3. **A range has two heads**: The left head is the smallest value the search tries, the right head the largest; the boxes beside the slider are the same two numbers and can be typed. The heads cannot cross. Set the maximum to 32. A dot beside a name marks a row that differs from the code's default.
4. **Search this**: A value that is not searched is held at one value; the switch "Search this" changes between the two. Turn it off for the dropout.
5. **A range in the training group**: The training group holds the two extra terms and the optimiser. The tour opens it and narrows the margin of the metric term to 0.3 - 0.6.
6. **The margin's row**: A dot beside a name marks a row that differs from the code's default; the row also names the problem this range makes.
7. **A problem**: Each problem is one row: its mark says whether the code refuses it or it is advice. Open the row about the margin: what it means, which control causes it, why, and how to handle it.
8. **Its fix**: The fixes are buttons where they are mechanical; nothing changes until you press one. Press "Widen to 0.2 - 0.6".
9. **Reset to the defaults**: The reset puts every range, held value and switch back to the code's defaults, after one confirmation; it is greyed out when nothing differs.
10. **The GP's budget**: How many trials each search makes: random points first, then rounds proposed by the GP.
11. **The anchors**: The anchors size the search for the problem: p and the embedding anchor set the flow's width rule, d_theta the draws' lower bound.
12. **The training it implies**: The GP's search and the training, computed from the configuration: trials per search = initial points + rounds x trials per round, the searches, the ensemble's members and so the final trainings, the epochs' bounds and the patience. Point at a row for its key and formula.
13. **The checks**: The card on the right says whether the configuration can be written; its problems are the rows of "Problems".
14. **The configuration block**: The search's keys as the project's configuration writes them.
15. **Copy it**: Copy the block.

In more detail: Mode "Search ranges"; the tour sets the layer to Expert so that every axis is editable (the Standard layer edits the encoder's and the flow's ranges only). Each search is a campaign of CAMPAIGNS: the pins it puts on the axes decide which are free. A2 has the metric term always on, so its loss settings are searched. One slider, two heads: the minimum and the maximum over the axis's allowed interval, on a log scale where the axis is log-scaled, in whole steps where it is an integer; typed numbers are clamped into the interval and never past the other head. Held, a numeric axis is written as [v, v] in space_overrides (apply_overrides wants two ends) and pinned in every campaign; a categorical one as its one level. Margin [0.3, 0.6] while the loss type is searched: under "joint" and "joint_sep" the margin is not read and canonicalise_config writes 0.2 into it. The row differs from default_joint_space's range; the tuner's check (override_problems) is listed under it and in "Problems". The rows are the code's own refusals (here the tuner's, override_problems, raised before it starts) and the advice the code does not enforce; each opens in place. The fix widens the range to contain the value canonicalise_config writes, so the replay stays inside the space. space.js defaults(shape): default_joint_space's ranges for the current shape anchors, the pooling held at the campaigns' 1; the searches stay. search.n_initial_points + search.gp_rounds x search.trials_per_round trials per search. shape_anchors {p, d_theta, embedding_dim}: default_joint_space resolves hidden_features at about [2, 8] x max(p, E) and the draws at 4 d_theta; a range left at the code's follows a new anchor. Keys of hpc/pipeline/config.py: search.n_initial_points, gp_rounds, trials_per_round, max_concurrent_trials, the seeds, gp_noise_sigma, max_total_walltime_h; search.trial.epochs; best_fit.member_seeds, epochs, patience_epochs. config.py's schema, apply_overrides and joint_space.override_problems, ported and compared with the code. search.shape_anchors, search.space_overrides, search.flow, the GP's budget, and the searches (or synthetic.searches). Copy the block to the clipboard.

## Tour 2: The ranges in the drawing

The smallest and the largest architecture of the ranges, moving a head, an instance drawn from the ranges, another, and back.

1. **Open the search ranges**: The drawing follows the mode: in "Search ranges" it shows the ranges, in "Model" one model. The tour opens the ranges in the Expert layer.
2. **The smallest and the largest**: The two ends of the current ranges, drawn alone: the smallest on top in grey, the largest below in the accent colour, each labelled with its blocks, its multiplier, E, its transforms and its parameters.
3. **Move a head**: Move a head of the depth exponent: the outline of that end changes as the head moves.
4. **Show an instance**: An instance is one model the search could train, drawn at random from the ranges. The outlines are hidden while it is shown.
5. **Another**: Each press draws another model from the same ranges.
6. **Back to the ranges**: The outlines come back and the ranges can be changed again.

In more detail: Mode "Search ranges": the drawing's range scene (engine view.scene = "range"); layer Expert, so that every head can be moved. Each end takes every searched axis at its low end (or at its high end), with the categorical levels that give fewer (more) parameters; the outlines are arch.js's layout of those two models. The range drawing is re-laid out from the new ends a fraction of a second after a head moves. Each searched axis drawn uniformly over its range (log-uniformly where its prior is log), held axes at their value, pinned axes at their pin, for the first search chosen. A new seed, the same ranges. Mode "Search ranges" again; the instance is kept until the next draw.

## Tour 3: One model in 3-D

Open one model, turn it, open a part and one of its operations, come back up, and read its values.

1. **Open "Model"**: "Model" shows one model: the loaded one, or an instance drawn from the ranges while a search is set up.
2. **Turn and zoom**: The window x on the left, the encoder, the embedding z on its sphere, the flow and the posterior on the right. Drag to turn, scroll to zoom.
3. **Open a part**: Click a part: the encoder, a stage, the head, the embedding or the flow. The camera moves to it and the inspector on the right describes it.
4. **Where you are**: The path goes from the whole model down to the part you opened; each name is a button back to that level.
5. **Open an operation**: A block opens into its operations in order; in the Expert layer they are also listed in the inspector.
6. **Up one level**: "Up one level" returns to the parent of what is open; clicking empty space in the drawing does the same.
7. **The values**: Every value of the model, grouped as in the code: encoder, flow, ensemble, training objective, optimiser. Read only.
8. **The encoder's values**: Depth, multiplier, family, embedding, head and dropout of this model.
9. **The flow's values**: Transforms, hidden features, hidden layers and bins.
10. **The ensemble**: Members trained from different seeds, averaged with equal weights.
11. **The training objective**: The metric term and the replicate term, with their weights.
12. **The optimiser**: Learning rate, beta_1, weight decay and batch size.

In more detail: Mode "Model": the drawing's model scene, the values read only in the left panel. The drawing is the architecture of h_psi and q_omega as arch.js computes it (a port of hpc/dsn/backbone.py and of sbi/zuko's NSF). Cell values, the trace and the particles are illustrative. Click any element; the engine focuses it and the inspector shows its description, shapes and parameter counts. The parents of the focused path (model / encoder / stage / block / operation); each is a focus target. An operation path is block:k/c i; the inspector gives its role, its shape and its parameter count. Up is the engine's back(): focus(parentOf(path)). The hyper-parameters of the drawn model; for an instance, the draw from the ranges mapped onto the drawing's settings. h_psi's settings as backbone.py reads them. q_omega's settings as zuko's NSF reads them. M members, an equal-weight mixture. lambda_dsn, the margin and mining; lambda_rep, the draws and the warm-up. Adam's settings and the NPE batch size.

## Tour 4: The forward pass and the views

Run a window through the model and switch the drawing's views on and off.

1. **Open "Model"**: The views are those of the model drawing.
2. **Run the forward pass**: The forward pass follows one window through the stem, each stage, the head, the embedding and the flow. It needs "Motion" on in the settings.
3. **Training objective**: Where each term of the objective attaches: the NPE term at the posterior, the metric term on the sphere, the replicate term across the flow.
4. **Ensemble**: The other members of the ensemble, behind the first.
5. **Labels**: The names and shapes written in the drawing.
6. **Reset the view**: "Reset view" returns the camera to the whole model.
7. **The live numbers**: Parameters per member and in all, and the length of the signal through the encoder.

In more detail: Mode "Model". The pulse moves through the tensors in order; the particles then travel through the flow's transforms into the box. Illustrative values. The three terms and their gradients' targets. M - 1 ghosts of the same architecture. Sprite labels. focus("model"). Counts from arch.js, checked against the code.

## Tour 5: The settings

The gear: the four layers, the explanations, the motion and the palettes.

1. **Open the settings**: The gear opens the settings: the layer, the explanations, the motion and the palette. Escape, a click outside or the gear close it.
2. **Guided**: Press "Guided".
3. **The guided view**: Guided shows every range as text; only the starting point and the main searches can be changed.
4. **Standard**: Press "Standard".
5. **The standard view**: Standard changes the encoder's and the flow's ranges; the training group is read only.
6. **Expert**: Press "Expert".
7. **The expert view**: Expert changes every range, the GP's budget and the tuner, and shows the block for the configuration.
8. **Author**: Press "Author".
9. **The author view**: Author adds, for each value the plan fixes, what a shared model has to keep.
10. **Explanations off**: With the explanations off there is no running text and no "i": names, values and units only.
11. **Explanations on**: Turn the explanations on again.
12. **Motion**: With motion off nothing moves: the drawing changes at once and the forward pass is off.
13. **A palette**: Four palettes, two light and two dark.

In more detail: One menu; every item is reachable by keyboard, the arrows move between them. Guided: the presets and the three main searches only. Standard: the encoder's and the flow's axes. Expert: every axis, the anchors, the budget and the JSON. The bundle's fixed settings, from the explanations' author sections. The notes, the "i" buttons and the inspector's prose are hidden. Back on. Tweens end at once, the shimmer and the pulse stop. Pick a palette.

## Tour 6: An explanation card

Open the explanation of one parameter and close it.

1. **Open the search ranges**: Open "Search ranges".
2. **Press an "i"**: Every value has an "i": it opens its explanation in the inspector, at the detail of your layer.
3. **Read the card**: What it is, its unit, and what it changes, at the standard level.
4. **Close it**: Press "Close".

In more detail: Mode "Search ranges". explainFor(DB, "embedding_size", layer): the sections of texts/explain.json for this layer. The expert sections: the formula and the code that reads it.

## Tour 7: The synthetic tutorial data

What the synthetic data are, why their true parameters are known, and the search set up on them.

1. **Open the search ranges**: The tour opens "Search ranges" and switches to Expert, where every group of the ranges is shown.
2. **Load the synthetic data's search**: The synthetic tutorial data are made by the pipeline's bench generator: a burst model of 100 units at 100 Hz, cut into windows of 180 s. Each window comes from parameters the generator drew itself, so they are known; the cohorts' parameters are recorded but withheld from training, so the model can be scored against them.
3. **The searches and the cohorts**: Five searches: A1 once, A2 and A5 once per cohort. R0 and R3 are two independent cohorts of 3 conditions x 9 donors x 2 wells x 6 windows; R0 has no simulation gap (pi = 0), R3 a gap of severity pi = 0.3 (a shifted range of the free axes, a slow drift, contaminated windows).
4. **The anchors**: p = d_theta = 10, the generator's ten parameters, and the embedding anchor 64.
5. **The configuration block**: The block reproduces the synthetic project's search keys: the anchors, the overrides (depth 3-5, embedding 16-64, both poolings), the flow and the budget of 20 + 4 x 10 = 60 trials per search, and the five searches.

In more detail: Mode "Search ranges", a search being set up, layer Expert (Author stays Author). hpc/pipeline/projects/synth/synth.json (kind synthetic): theta in (0, 1)^10 mapped affinely onto ten burst parameters (bench_burst_provider.BENCH_AXES); arm S: 20,000 theta on the whole box, 2 wells x 1 window; arm R: the cohorts, theta recorded and withheld (build_latent_bank.py, theta_withheld). synthetic.searches: A1 on R0 (its best fit is scored on R3 at the evaluation), A2 and A5 on R0 and on R3; synthetic.real: R0 pi = 0, R3 pi = 0.3 with the gap modes range_shift, drift and contamination (latent_gap.py). shape_anchors {p: 10, d_theta: 10, embedding_dim: 64}: p sets the flow's width rule, d_theta the draws' lower bound 4 d_theta = 40. It writes synthetic.searches (name, campaign, real, alt_best_fit false) and the search keys; search.campaign and search.arm do not exist in a synthetic configuration (config.py SCHEMA_SYNTHETIC).

## Tour 8: The other windows

The links to the other windows and the list of tours.

1. **The other windows**: "How preprocessing works" explains how a recording becomes windows; "Processing layout" is where the recordings are looked at, preprocessed and analysed.
2. **The tutorials**: Every tour, with what it covers and how long it takes.

In more detail: Links to Preprocess.dc.html (the explainer) and Processing.dc.html (the working layout). The list of tours.
