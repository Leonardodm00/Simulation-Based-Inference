# The model builder: tutorials

The model builder shows the joint model, an encoder that summarises a window of activity and a flow that turns the summary into a distribution over a simulator's parameters, in three dimensions; it sets up the search's space for a training, or shows a loaded model. Each section below is one of the interactive tours of the "Tutorials" button, step for step, so it can be followed without them.

## The synthetic tutorial data

The tours start from the preset "Synthetic tutorial data". The data were made by the pipeline's own bench generator: a burst model of 100 units, sampled at 100 Hz and cut into windows of 180 s (18,000 samples). Each window comes from ten parameters the generator drew itself, mapped onto ten burst properties (burst rate, irregularity, the spread of the intervals between bursts, the number of fragments, the rate inside a burst, participation, burst duration, fragment duty, the concentration of participation, the background rate), so the true parameters of every window are known.

There are two arms of data. The simulated arm draws 20,000 parameter vectors uniformly over the whole box, two wells each, one window per well (40,000 windows). The synthetic "real" arm is two independent cohorts, R0 and R3, each of 3 conditions x 9 donors x 2 wells x 6 windows (324 windows). R0 is built exactly like the simulation (gap severity 0); R3 has a deliberate simulation gap of severity 0.3: the range of the free parameters shifted, a slow drift, and contaminated windows. The cohorts' parameters are recorded but withheld from training, so the fitted model can be scored against them.

The search set up on these data has five searches: A1 once, and A2 and A5 once on each cohort; 20 initial points then 4 rounds of 10, 60 trials per search; the encoder's depth 3 to 5, the embedding 16 to 64, both poolings.

## Tour 1: The 3-D drawing

Turn the model, open a part and one of its operations, and come back up.

1. **Turn and zoom**: The drawing is built from the settings in "One model": the window x on the left, the encoder, the embedding z on its sphere, the flow and the posterior on the right. Drag to turn, scroll to zoom.
2. **Open a part**: Click a part: the encoder, a stage, the head, the embedding or the flow. The camera moves to it and the inspector on the right describes it.
3. **Where you are**: The breadcrumbs show the path from the whole model down to the part you opened; each name is a button back to that level.
4. **Open an operation**: A block opens into its operations in order. In the Expert layer they are also listed in the inspector; in every layer you can click one in the drawing.
5. **Up one level**: "Up one level" returns to the parent of what is open; clicking empty space in the drawing does the same.
6. **Read the inspector**: The inspector says what the part is, what it is in this model, with its numbers, and why it is there.

In more detail: The drawing is the architecture of h_psi and q_omega as arch.js computes it from the settings (a port of hpc/dsn/backbone.py and of sbi/zuko's NSF). Cell values, the trace and the particles are illustrative. Drag to orbit, scroll to zoom. Click any element; the engine focuses it (engine_4_loop.js focus) and the inspector shows _desc for its path, with its shapes and parameter counts. The breadcrumbs are the parents of the focused path (model / encoder / stage / block / operation); each is a focus target. An operation path is block:k/c i; the inspector gives its role, its shape and its parameter count, and the Expert layer lists the operations in order with their counts. Up is the engine's back(): focus(parentOf(path)). The inspector adds the numbers table and, for a block, the operations list. The descriptions are drafts written from the code, cited at the bottom.

## Tour 2: The forward pass and the views

Run a window through the model and switch the drawing's views on and off.

1. **Run the forward pass**: "Forward pass" animates one window through the encoder into the embedding and through the flow into the posterior.
2. **Training objective**: "Training objective" draws the three terms of the joint loss: the NPE term and, when they are on, the metric term and the replicate term.
3. **Search range**: "Search range" draws the two corners of the search's box over depth and width multiplier, with their parameter counts.
4. **Ensemble**: "Ensemble" draws the M members trained from different seeds; their posteriors are averaged with equal weights.
5. **Labels**: "Labels" shows or hides the names of the parts.
6. **Reset the view**: "Reset view" returns to the whole model.
7. **The live numbers**: The bottom bar gives the parameters per member and for all members, the length through the encoder and the receptive field; a warning appears when the settings make the signal too short.

In more detail: The pass follows the order of evaluation: x, the stem, the stages, the head, z = h_psi(x), then the flow's transforms from noise u to theta. It is illustrative: nothing is computed from data. The objective is -log q_omega(theta | h_psi(x)) + lambda_dsn l_DSN + lambda_rep L_rep; the drawing shows which parameters each term's gradient reaches (omega and psi, psi only, psi only). The corners are the space's (depth, multiplier) bounds at the largest family, E and head; they follow the space tab. The mixture is (1/M) sum_m q_omega_{m}(theta | h_psi_{m}(x)). "Labels" toggles the text sprites of the drawing. "Reset view" focuses the path "model". The counts are arch.js's, checked against the code (arch_check); the length sequence is W, ceil(W / 4), then halved per stage.

## Tour 3: One model

Each section of "One model": encoder, flow, ensemble, training objective, optimiser.

1. **Open "One model"**: Open "One model" while setting up a training: its sliders change the model that is drawn.
2. **The encoder**: Encoder: depth (2^d blocks), width multiplier, block family, embedding size E, what the head reads, the pooling and the dropout. Change the depth and watch the stages change.
3. **The flow**: Flow: the number of transforms, the hidden features and layers of the conditioners, the spline bins (10, fixed by the code).
4. **The ensemble**: Members: models trained from different seeds, averaged with equal weights.
5. **The training objective**: The metric term and the replicate term, their weights and settings; the arm decides which are on.
6. **The optimiser**: The learning rate, 1 - beta_1, the weight decay and the batch size of the NPE term.
7. **The numbers follow**: The parameter counts and lengths at the bottom follow the settings.

In more detail: Open "One model" in a set-up. The settings are the drawn model's hyper-parameters; the band on a slider is the search's range. h_psi: stem, 2^d residual blocks in stages of widths w_j = w_0 m^k_j (RegNet's quantised rule), the head and the L2 normalisation onto the unit sphere of R^E. q_omega: a neural spline flow of K masked autoregressive transforms, each a monotonic rational-quadratic spline per parameter, conditioned on z. M members; the posterior is the equal-weight mixture of the members' flows. lambda_dsn and lambda_rep in log_10, the margin and the mining of l_DSN, the draws and the warm-up of L_rep. lr, 1 - beta_1 and the weight decay on log_10 scales; 1 - beta_2 is fixed by the plan. The counts are recomputed from the architecture on every change.

## Tour 4: Setting up or loaded

The two purposes of the builder: setting up a training, or looking at a loaded model.

1. **Open the search's space**: Open "The search's space" in a set-up.
2. **A loaded model**: "A loaded model" makes every control read only, in every layer: the model is inspected, not changed.
3. **What a loaded model shows**: A loaded model shows its search as a summary and its settings as read-only values; the drawing, the views and the explanations all still work.
4. **Back to setting up**: Back to "Setting up a training".

In more detail: Open the space tab with the purpose "Setting up a training". With the purpose "loaded" the setters of the settings and of the space refuse every change. The summary gives the searches, the free axes per search and the GP's budget; no configuration block is written for a loaded model. Back to the purpose "setup".

## Tour 5: The four layers

Guided, Standard, Expert and Author: what each shows and lets you change.

1. **Open the search's space**: Open the space tab in a set-up.
2. **Guided**: Press "Guided": the simplest layer.
3. **The guided view**: In Guided only the starting point and the main searches can be changed; the rest is summarised and every value has its explanation.
4. **Standard**: Press "Standard".
5. **The standard view**: Standard adds searched or held, the ranges and the suggestions for the encoder and the flow, and the map; the other blocks, the anchors and the GP's budget are read only; no configuration block.
6. **Expert**: Press "Expert".
7. **The expert view**: Expert opens every block, the anchors, the GP's budget and the configuration block.
8. **Author**: Press "Author".
9. **The author view**: Author adds, under the configuration, what a shared model fixes.
10. **Choose your layer**: Pick your layer; explanations and the tours' texts follow it.

In more detail: Open the space tab in a set-up. Guided: presets and the main searches only; no slider; explanations of one section. Standard: the encoder and flow blocks editable, the rest read-only; explanations with four sections. Expert: every axis, the anchors, the GP, the JSON block; explanations with formulas, ranges and where the code reads each value. Author adds the bundle's view: what a shared model fixes and what must match. Pick your layer; the explanations and the tours follow it.

## Tour 6: An explanation card

Open the explanation of a setting with its "i" button, read it and close it.

1. **Open "One model"**: Open "One model" in a set-up.
2. **Press an "i"**: Press the "i" beside "Embedding size E": every setting, axis and fixed value has one.
3. **Read the card**: The card says what it does, what it works with, what it changes and its typical values.
4. **Close it**: Press "Close".

In more detail: Open "One model" in a set-up. The card adds the formula, the range in the code and where the code reads it.

## Tour 7: The synthetic tutorial data

What the synthetic data are, why their true parameters are known, and the search set up on them.

1. **Open the search's space**: The tour opens the search's space in a set-up and switches to Expert, where every part of the space is shown.
2. **Start from the synthetic data**: The synthetic tutorial data are made by the pipeline's bench generator: a burst model of 100 units at 100 Hz, cut into windows of 180 s. Each window comes from parameters the generator drew itself, so they are known; the cohorts' parameters are recorded but withheld from training, so the model can be scored against them.
3. **The searches and the cohorts**: Five searches: A1 once, A2 and A5 once per cohort. R0 and R3 are two independent cohorts of 3 conditions x 9 donors x 2 wells x 6 windows; R0 has no simulation gap (pi = 0), R3 a gap of severity pi = 0.3 (a shifted range of the free axes, a slow drift, contaminated windows).
4. **The anchors**: p = d_theta = 10, the generator's ten parameters, and the embedding anchor 64.
5. **The configuration block**: The block reproduces the synthetic project's search keys: the anchors, the overrides (depth 3-5, embedding 16-64, both poolings), the flow and the budget of 20 + 4 x 10 = 60 trials per search, and the five searches.

In more detail: The space tab, purpose setup, layer Expert (author stays Author). hpc/pipeline/projects/synth/synth.json (kind synthetic): theta in (0, 1)^10 mapped affinely onto ten burst parameters (bench_burst_provider.BENCH_AXES); arm S: 20,000 theta on the whole box, 2 wells x 1 window; arm R: the cohorts, theta recorded and withheld (build_latent_bank.py, theta_withheld). synthetic.searches: A1 on R0 (its best fit is scored on R3 at the evaluation), A2 and A5 on R0 and on R3; synthetic.real: R0 pi = 0, R3 pi = 0.3 with the gap modes range_shift, drift and contamination (latent_gap.py). shape_anchors {p: 10, d_theta: 10, embedding_dim: 64}: p sets the flow's width rule, d_theta the draws' lower bound 4 d_theta = 40. It writes synthetic.searches (name, campaign, real, alt_best_fit false) and the search keys; search.campaign and search.arm do not exist in a synthetic configuration (config.py SCHEMA_SYNTHETIC).

## Tour 8: The search's space

Start from, searches, anchors, searched or held, ranges, a suggestion, a problem and its fix, the map, the GP's budget, the block and copying it.

1. **Open the search's space**: The tour opens the space in a set-up and switches to Expert.
2. **Start from**: A starting point fills every axis; start from the synthetic tutorial data.
3. **Which arms are searched**: Each chip is a search; switching one off removes its searches on both cohorts.
4. **The anchors**: p and the embedding anchor set the flow's width rule; d_theta sets the draws' lower bound.
5. **Searched or held**: Each axis is searched over a range or held at one value; hold the dropout.
6. **A suggestion**: Suggestions offer the code's range, the project's, a cost limit or a fix; apply the code's range.
7. **A range**: Narrow the margin's range to 0.3 - 0.6.
8. **A problem and its fix**: The margin must contain 0.2, the value it takes when the loss type does not read it; apply "Fix".
9. **The map**: The map colours the encoder's size over depth and width multiplier; your space is outlined; click a cell to draw it.
10. **The other blocks**: Open the replicate term, the flow and the optimiser blocks the same way.
11. **Fixed by the plan**: These settings are fixed by the plan, outside the space.
12. **The GP's budget**: Initial random points, GP rounds and trials per round; the suggestion gives 3.8 initial points per free axis.
13. **The checks**: The card checks the configuration with the code's rules and lists every problem.
14. **The configuration block**: The search keys for the project's file.
15. **Copy it**: Copy the block.

In more detail: The space tab, purpose setup, layer Expert (author stays Author). A preset sets the anchors, the overrides, the flow and the budget of a project file. Campaigns of the joint space (joint_space.py CAMPAIGNS); variants appear only in Expert and Author. default_joint_space(p, embedding_dim, d_theta): ranges left at the code's follow the anchors. A held numeric axis is written [v, v] and pinned by apply_overrides. The "Code" suggestion restores config.SearchConfig.dropout_range. Set margin [0.3, 0.6] under the A2 search, whose loss type is free. canonicalise_config writes margin 0.2 for loss types that do not read it; outside the range the ledger cannot be replayed into the GP. "Fix" widens the range to contain it. Cells at depth 3-6 and multiplier 1.5-3.0 set (d, m) in one update; a dot marks a signal one step long before the last stage. The five blocks follow JOINT_KNOB_ORDER; switches are set by the campaign. FIXED: stem and group width, GroupNorm, kernels and strides, the bins, strict semi-hard mining, the separation warm-up, 1 - beta_2. About n_initial + rounds x trials per round trials per search. config.py's schema, apply_overrides, the canonical values and the draws' bound, ported and compared with the code. Replace these keys and keep the others. Copy the block to the clipboard.

## Tour 9: Palettes and the other windows

The colour palettes, the links to the other windows and this list.

1. **A palette**: Four palettes, two light and two dark.
2. **The other windows**: "The three arms" compares A1, A2 and A5; "Preprocessing" shows how windows are cut from recordings.
3. **The tutorials**: Every tour, with what it covers and how long it takes.

In more detail: Pick a palette. Links to Arms.dc.html and Preprocess.dc.html. The list of tours.
