# HANDOFF 2026-12-16 -- for the designer: a results presentation on the DUP15q cultures

| Date | Change |
|---|---|
| 2026-12-16 | v1. Written before the results exist: the story, the slide plan, the figure slots, the plain-language wording and the limits that must appear on the slides. Every slot marked PENDING is filled when the analysis of LindDUPCoarse has run. Section 3 (the in silico culture) waits for the text asked of the Neuro-astro network project (section 9). |

Reader: a designer who builds the slides. No background in neuroscience, statistics or machine learning is assumed. Everything you need to say on a slide is written here in plain words; technical names are in the glossary (section 8) and should stay off the slides unless marked "keep".

Source tags used below: `[LOG D-n]` a decision in the project's log; `[davinci]` read from the cluster's output; `[code]` read from the code; `[to supply]` not known to the author of this handoff, to be supplied by the user or the Neuro-astro network project; `[PENDING]` waits for results.

---

## 1. What the presentation is for

One sentence to keep in mind: **we recorded the electrical activity of neuronal cultures, built a computer model of such a culture, and used a statistical method to ask which settings of the model reproduce each recording; then we compared those settings between control cultures and cultures carrying the DUP15q duplication.**

- Focus: the results (about three quarters of the deck).
- Before the results: a short introduction to (a) the cultures and recordings, (b) the in silico culture, (c) the inference method. Four to six slides in total.
- Tone: plain, visual, one message per slide. Prefer a figure with a one-line reading over text.

## 2. The story in five steps

1. **The question.** Do DUP15q cultures differ from control cultures in a way we can express as properties of the network (how neurons adapt, how strong their connections are), and not only as "they fire differently"?
2. **The tool: a culture in the computer.** A simulated network of neurons whose behaviour depends on a set of adjustable properties (its "parameters").
3. **The method: working backwards.** Normally one sets the parameters and watches the simulated activity. We do the reverse: given a recording, which parameter values could have produced it? The answer is not one value but a range of plausible values, with their probabilities.
4. **The check: can we trust it?** Before reading any biological result, we test the method on simulated data where the true answer is known, and we test whether each recording looks like something the model can produce at all.
5. **The result.** For each recording, each well and each condition: which properties are pinned down, which differ between control and DUP15q, and what remains uncertain.

## 3. Introduction slides: the cultures and the in silico culture

### 3.1 The recordings (1 slide)

What to show: a multi-electrode array (a grid of electrodes under the culture) and a raster plot (each row an electrode, each tick a detected spike).

Facts available:
- The data set used for the results is called LindDUPCoarse: 8 wells, 3 recording windows per well, 24 windows in all, each 180 s long, 12 electrodes per window `[LOG D-267, D-268]`.
- Two conditions: control and DUP15q. `[to supply]`: one plain sentence on what the 15q duplication is and why it matters; the cell type and the age of the cultures; who recorded them.
- Figure slot F1: a photo or schematic of the array and one example raster per condition. `[to supply]` (photo or schematic); rasters `[PENDING]`.

### 3.2 The in silico culture (1 to 2 slides)

What to show: a schematic of the simulated network next to a simulated raster that looks like a recorded one.

Facts available to this handoff (few; the rest is asked in section 9):
- The campaign used for these cultures simulates neurons only: 159 excitatory neurons of the CAdEx type, at 1300 cells per mm^2, on a square of 350 um side `[handoff of 2026-11-17, from the campaign's files]`. [Rated: Likely for LindDUPCoarse -- the figures are those of the first campaign of this family; the second campaign's are to be confirmed, section 9.]
- The simulated activity is read through virtual electrodes placed as in the real array, so that a simulation and a recording are measured the same way `[LOG D-267]`.
- Each simulation is run with a different combination of parameter values drawn at random from allowed ranges. Several hundred thousand simulations form the training set (the second campaign was stopped at about 306,000, the user's figure, not counted by the tools) `[LOG D-284]`.
- Parameters that are inferred (14 in the earlier data set; names such as `Sigma`, `tauA`, `g_ampa`, `g_nmda`, `conn_prob`) `[davinci]`. Their plain meanings are `[to supply]` (section 9): the slides need a table "parameter -> what it means in a culture".
- Figure slots: F2 network schematic `[to supply]`; F3 one simulated raster beside one recorded raster `[PENDING, needs the replays]`.

### 3.3 The method (2 slides)

Slide A, "working backwards". Draw two arrows:
- Forward (easy): parameters -> simulator -> activity.
- Backward (hard, what we want): activity -> ? -> parameters.

Plain wording: "We train a neural network on hundreds of thousands of simulations. It learns, from an activity pattern, which parameter values are plausible. Once trained, it answers for a real recording in seconds."

Slide B, "what the answer looks like". Show one probability curve per parameter (a posterior). Plain wording: "The answer is a range, not a number. A narrow curve means the recording pins the parameter down. A flat curve means the recording says nothing about it."

Facts:
- The model has two parts trained together: a first network that compresses a recording into a short list of numbers (a summary), and a second that turns the summary into probabilities over the parameters `[code; project documents]`.
- It is trained several times from different random starts; the copies are combined ("ensemble"). For LindDUPCoarse the ensemble has 8 copies `[LOG D-290; davinci 2026-12-16]`.
- Method name to cite once, small: simulation-based inference (neural posterior estimation). Reference for the approach in neuroscience: Goncalves et al., eLife 2020, 9:e56261 (full text read in this project).
- Figure slot F4: the two-arrow schematic (to draw). F5: one example posterior curve per parameter `[PENDING]`.

## 4. Results slides

Each block below is one to three slides. For every figure: title = the message in one sentence; the figure; one line "how to read it".

### 4.1 Can we trust the method? (2 to 3 slides)

- R1. On simulations with known answers, does the method recover them, and are its stated uncertainties honest (calibration)? Figures: recovery and calibration plots of the recorded evaluation `[PENDING]`.
- R2. Do the 8 copies agree with each other? `[PENDING]`. Fact available now: their scores on held-out simulations are close, from -5.03 to -5.25 (in nats per simulation, lower is better; keep the numbers off the slide, say "the eight copies score alike") `[davinci 2026-12-16]`.
- R3. Does each recording look like something the simulator can produce? A recording that does not is "flagged" and left out of the combined results. Figure: recordings shown as points inside or outside the cloud of simulations; a count of flagged windows per well `[PENDING]`.

### 4.2 What each recording tells us (2 slides)

- R4. Which parameters are pinned down. Figure: `contraction.png` (one bar per parameter: 0 = the recording says nothing, 1 = fully pinned down) `[PENDING]`.
- R5. Trade-offs between parameters: two parameters can compensate for each other, so only their combination is known. Figure: `conditional_<node>.png` `[PENDING]`.

### 4.3 Control against DUP15q (3 to 5 slides, the core)

- R6. Parameter by parameter: the two conditions' curves overlaid. Figure: `marginals_<A>__vs__<B>.png`, one panel per parameter `[PENDING]`. Reading line: "where the dark and the light curve separate, the conditions differ on that property".
- R7. A summary table or chart: for each parameter, how far apart the two conditions are and whether all 8 copies agree on the direction `[PENDING]`.
- R8. Well by well: is the difference seen in every well or driven by one? `[PENDING]`.
- R9. Side by side, recording and simulation: for each well (and each window), the recorded raster next to a simulation run with the inferred parameters, and their firing-rate curves `[PENDING; depends on simulations run by the Neuro-astro network project, LOG D-291]`.

### 4.4 What we can and cannot conclude (1 slide, mandatory)

See section 5. This slide must be in the deck.

## 5. Limits that must appear on the slides

These are not optional caveats; without them the results slides overstate.

1. **Condition and batch coincide.** Every control well comes from one batch and every DUP15q well from another `[run sheet, sec. 4]`. Any difference between the conditions is equally a difference between the batches. Wording for the slide: "Control and DUP15q cultures were prepared in different batches; this analysis cannot separate the effect of the duplication from the effect of the batch."
2. **Small numbers.** 8 wells and 24 recording windows.
3. **Results are per window and per well, not per condition.** The method for combining many recordings into one answer failed in a first test on the earlier data set (it collapsed when 40 to 54 recordings were combined) `[davinci 2026-12-16, POSTERIOR_CHECKS_USAGE.md]`. A replacement is planned. Until then no "all control" against "all DUP15q" combined result exists `[LOG D-290, D-291]`.
4. **A model, not the culture.** The parameters are properties of the simulated network. A difference in a parameter is a hypothesis about the cultures, not a measurement.
5. **Flagged recordings are left out.** Say how many `[PENDING]`.

## 6. Example of what a result slide looks like (earlier data set, illustration only)

A first run on the earlier data set (LindDUP, older preprocessing) compared one DUP15q window with one control window `[davinci 2026-12-16]`. It is an illustration of the figure type, **not a result to present**: one window against one window says nothing about the conditions.

- File: `marginals_window__row-1458__vs__window__row-702.png` (14 panels, one per parameter, dark = DUP15q window, light = control window, thin lines = the individual copies of the model).
- What such a slide would say: "Four properties are higher in this DUP15q recording, with all copies of the model agreeing; four others do not differ."

Use it to design the layout of R6.

## 7. Style

- One message per slide, written as the title.
- Parameter names (`tauA`, `g_ampa`) never alone on a slide: always with their plain meaning (table of section 9, `[to supply]`).
- Two colours for the two conditions, the same on every slide; a third, neutral, for simulations.
- Uncertainty is always drawn (a curve or a band), never a single bar without a range.
- Numbers on slides: few, rounded, with their unit. No number from this handoff marked "keep off the slide".
- Every figure taken from the analysis keeps its file name in the speaker notes, so that it can be regenerated.

## 8. Glossary (plain meaning; "keep" = may appear on a slide)

| Term | Plain meaning | On slides |
|---|---|---|
| Parameter | an adjustable property of the simulated network | keep |
| Simulator, in silico culture | the computer model of a culture | keep |
| Posterior | the range of parameter values compatible with a recording, with their probabilities | say "plausible range" |
| Prior | the range of values allowed before seeing any recording | say "allowed range" |
| Simulation-based inference (SBI) | working backwards from activity to parameters by training on simulations | keep, once |
| Ensemble, member | the model trained several times; each copy | say "copies of the model" |
| Calibration | whether the stated uncertainty is honest | say "honest uncertainty" |
| Contraction | how much a recording narrows a parameter's range (0 to 1) | say "how well pinned down" |
| Window | one 180 s stretch of recording from one group of electrodes | say "recording" |
| Well | one culture dish position; holds several windows | keep |
| Flagged window, gate | a recording the simulator cannot reproduce; the test that finds it | say "recordings outside the model's reach" |
| Product posterior | the combined answer of several recordings assumed to share the same parameters | say "combined answer" |
| Replay | a new simulation run with inferred parameters, to compare with the recording | say "simulated with the inferred settings" |
| Raster plot | spikes over time, one row per electrode or neuron | keep |
| Wasserstein distance, overlap | two measures of how far apart two curves are | off the slides |

## 9. Text to attach in the Neuro-astro network chat (asks for the in silico culture's description)

> For a results presentation built by a designer (no technical background), I need a short, plain description of the in silico neuronal culture used for the LindaColloDUP campaigns (`campaign_lcdup15_rho1300_neur_n01` and `_n02`). Please write it as a Markdown note of one to two pages, every statement taken from the code or the campaign files (say which), with:
>
> 1. **The network in plain words:** how many neurons, of which kinds, on what area and at what density; how they are connected (the rule and what `conn_prob` controls); what drives the activity (noise, `Sigma`); whether astrocytes are simulated in these campaigns. Confirm or correct: 159 excitatory CAdEx neurons, 1300 cells/mm^2, a 350 um square, neurons only.
> 2. **The neuron and synapse model in two or three sentences each:** what adaptation is, what short-term plasticity is, which receptors are modelled (AMPA, NMDA).
> 3. **A table of the free parameters of n02** (the ones varied between simulations): name in the code, one-line plain meaning ("how quickly a neuron tires after firing"), unit, range, and whether it is varied on a logarithmic scale. Include at least: `Sigma`, `gbarA`, `tauA`, `U_0_ar`, `U_max`, `U_0_sr`, `Omega_f_sr`, `Omega_f_ar`, `Omega_d`, `g_ampa`, `g_nmda`, `delta_gA`, `x0`, `conn_prob`. Say which parameters are fixed and at what value.
> 4. **How a simulation becomes "a recording":** the virtual electrodes (how many, where, how a spike is detected), the simulated duration, and what is discarded at the start.
> 5. **The size of the two campaigns:** the number of simulations each holds, counted from the files.
> 6. **Two or three figures** a designer can use: a schematic of the network (neurons on the square with the virtual electrodes), one simulated raster with its electrode traces, and, if it exists, a figure of the neuron model's response. PNG, with the script that made each.
> 7. **One paragraph on what the model leaves out** compared with a real culture (inhibitory neurons, astrocytes, growth, anything else), so that the slides do not overclaim.
>
> Mark anything you cannot confirm from the code or the files as not verified, rather than filling it in.

## 10. What is still missing, and who supplies it

| Item | Who | State |
|---|---|---|
| The biology of the cultures: the duplication in one sentence, cell type, age, who recorded | the user | to supply |
| The in silico culture's description, parameter table and figures (section 9) | the Neuro-astro network project | asked with this handoff |
| Evaluation figures (R1 to R3) | the SBI analysis | running 2026-12-16 |
| Posterior checks figures (R4 to R8) | the SBI analysis | after the evaluation and the first look |
| Recording-against-simulation panels (R9, F3) | the Neuro-astro network project, from parameter sets the SBI analysis delivers | needs the replay mapping (in progress) |
| A combined control-against-DUP15q result | the SBI analysis | needs the new combining method; not planned for the first version of the deck |
