# HANDOFF 2026-12-16 -- for the designer: a results presentation on the DUP15q cultures

> **SUPERSEDED 2026-12-16 (D-293).** The 12-electrode LindDUPCoarse line was stopped by the user and its outputs on davinci deleted; the work goes on with the 9-electrode set-up. This document is kept for the record only. Its configuration files were removed from the repositories (last present at SBI `sci/coarse` aaf1d5d, Sbi-extractor `sci/coarse` 220d97f).


| Date | Change |
|---|---|
| 2026-12-16 | v5. SUPERSEDED (D-293): the 12-electrode results this deck was planned around are withdrawn. Sections 1, 2, 3.2, 3.3, 5, 7 and 8 (the story, the in silico culture, the method, the limits, the style, the glossary) do not depend on the data set and can seed a later deck on the 9-electrode results; sections 3.1, 6 and 6A describe withdrawn or earlier results and must not be presented. |
| 2026-12-16 | v4. First real results: section 6A, from LindDUPCoarse's recorded evaluation (run 2026-12-16): recovery and calibration on simulations, the eight copies, and the headline that all 24 recordings are flagged as outside the simulator's reach; a first exploratory look per well; a sixth limit. 16 figures, the report and the metrics filed in `deck_pack_linddupcoarse/results_evaluation/`. Section 6 stays as placeholders for R5 to R7 only. |
| 2026-12-16 | v3. Section 6 rewritten as placeholder results from the earlier data set (LindDUP, first run of the posterior checks): the recording-against-recording table with plain meanings, contraction, trade-offs, flagged-window counts; four figures filed in `deck_pack_linddupcoarse/placeholder_linddup_run1/`. Section 3.1: 3 control and 5 DUP15q wells. |
| 2026-12-16 | v2. The in silico culture's note and its three figures arrived from the Neuro-astro network project (11:13) and are filed in `deck_pack_linddupcoarse/in_silico_culture/`; section 3.2 rewritten from it, with two corrections the designer must respect (3.2, "Two differences"); 3.1 corrected (one representative electrode per recording); section 9 marked answered; section 10 updated. |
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
- The data set used for the results is called LindDUPCoarse: 8 wells (3 control, 5 DUP15q `[davinci 2026-12-16]`), 3 recording windows per well, 24 windows in all, each 180 s long `[LOG D-267, D-268]`. Each recording site has 12 electrodes; the analysis keeps one representative electrode per recording, the one whose firing rate is closest to the middle of the twelve `[LOG D-267]`. Say on the slide: "one representative electrode per recording".
- Two conditions: control and DUP15q. `[to supply]`: one plain sentence on what the 15q duplication is and why it matters; the cell type and the age of the cultures; who recorded them.
- Figure slot F1: a photo or schematic of the array and one example raster per condition. `[to supply]` (photo or schematic); rasters `[PENDING]`.

### 3.2 The in silico culture (1 to 2 slides)

Source: `deck_pack_linddupcoarse/in_silico_culture/LCDUP15_in_silico_culture_designer_note.md` (written by the Neuro-astro network project from its code, commit `01ca0cc`; every statement there carries its own source tag). Read it in full; what follows is the part for the slides.

One-line description to use: **"a small, purely excitatory, randomly wired network of simplified neurons, driven by noise."**

- **The network:** 159 neurons, all excitatory, scattered at random on a 350 um square (1300 neurons per mm^2). Any neuron connects to any other with the same chance, whatever the distance; that chance is the "wiring density". Nothing stimulates the culture from outside: each neuron is jostled by random noise, and the spikes this triggers spread through the connections. No inhibitory neurons, no astrocytes.
- **The neuron:** it fires when its voltage crosses a threshold, and it tires: each spike adds a brake that fades with time ("adaptation"). Figure `fig3_neuron_step_response.png`.
- **The synapse:** each connection has a limited stock of neurotransmitter, spent by spikes and refilled slowly, so connections weaken during a burst and recover after it.
- **The 14 adjustable properties** and their plain meanings: the table in section 3 of the note. Use its "plain meaning" column on slides, never the code name alone. They group into four families, which is a good way to draw them: noise (1), neuron tiredness (3), synapse behaviour (7), connection strength and wiring (3).
- **The training set:** two simulation campaigns, 476,005 and 306,530 simulations (the second counted just before it was stopped; final count not verified) `[note, sec. 5]`. How many of them the trained model actually used is `[PENDING]` (read from the bank's record on davinci). Say "several hundred thousand simulations" until then.
- **Figures:** F2 = `fig1_network_schematic.png`; F3a = `fig2_raster_and_electrodes.png`; F3b = `fig3_neuron_step_response.png`. All three show a demonstration run made for the note, not a simulation from the campaigns: caption them "illustration".

**Two differences between the note's figures and the analysis presented (must be respected):**

1. **Electrodes.** The note's figures 1 and 2 show nine virtual electrodes in a 3 x 3 grid, the simulator's default. The LindDUPCoarse analysis does not use that layout: each simulation is read through **one** virtual electrode at the centre, sized so that it picks up neurons from the same distance as a real electrode (edge 70.9 um) `[LOG D-267, D-271; Sbi-extractor sim_reextract/profiles/linddupcoarse.sh]`. Either redraw figure 1 with a single central electrode, or caption it "the simulator's default layout; this study uses one central electrode". Do not write "nine electrodes" on a results slide.
2. **Parameter ranges.** The note's table gives the second campaign's ranges. The model was trained on both campaigns together, with the wider of the two ranges for each parameter `[LOG D-268]`; they differ only for the release share (`U_0_sr`), whose allowed range in the analysis is 0.01 to 1. If ranges are shown, use the pooled ones `[PENDING: a table from the bank's record]`.

Not verified, by the note or here: whether the analysis discards a start-up period of each simulation; whether signal travel time and long-term learning are active in the simulator. Keep both off the slides.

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

## 6A. Real results, part 1: the test of the method on LindDUPCoarse (replaces the placeholders for R1 to R4)

Source: the recorded evaluation of LindDUPCoarse, run on davinci on 2026-12-16 (jobs 2124347, 2124348; `REC SAMPLE OK`, `REC METRICS OK`, `REC FIGURES OK`, `REC REPORT OK`). Every number below was read from its metrics files `[davinci output, read here]`. Files: `deck_pack_linddupcoarse/results_evaluation/` (16 figures, the report, the two metrics files).

**Read this first: the headline changes the deck.** Every one of the 24 recordings falls outside the range of activity the simulated culture produces, as seen by the model (R3 below). The posteriors of the recordings exist, but they are the model's answer to inputs unlike anything it was trained on. The results slides on control against DUP15q (section 4.3) must be framed as exploratory, and this finding is itself a main result. Suggested title for the deck's turning-point slide: **"The method works on simulations. The recordings look different from every simulation."**

### R1 -- On simulated data with known answers, is the method right and honest?

Tested on 612 simulated cultures the model never saw during training.

- **Which properties can be recovered at all.** Figure `acc_contraction.png` (grey squares) or `acc_recovery.png` (one panel per property: true value against inferred value). Six properties are well pinned down from a recording: how long a neuron stays tired (0.81 on the 0-to-1 scale of section 8), how much each spike adds to tiredness (0.74), the slow connection strength (0.68), the noise strength (0.62), how quickly a synapse refills (0.61), the released share (0.54). The fast connection strength is intermediate (0.46). The other seven are barely constrained (0.02 to 0.17): for those, the method correctly reports "I cannot tell".
- **Honest uncertainty.** Figure `cal_coverage.png`, left panel: the thick line should follow the diagonal. It does up to the middle, then falls below: ranges stated as "90 % sure" contain the truth 78 % of the time. The right panel explains most of it: simulations whose true values sit at the very edge of the allowed range (about one in six) are always missed; for the others the 90 % ranges contain the truth 92 % of the time. Plain wording: "the stated uncertainty is honest except for cultures at the edge of the allowed range, where the method is overconfident".
- **Why eight copies.** Same figure, thin lines: each copy alone is clearly overconfident (its "90 % sure" ranges hold the truth 61 to 69 % of the time); combined, they are much closer to honest. One good slide: thin lines against the thick line, title "one model is overconfident; eight together are nearly honest".
- Per property, the ranges are sound: each property's 90 % range contains the truth 86 to 92 % of the time. One property (the released share) shows a detectable distortion.

### R2 -- Do the eight copies agree?

Their scores on held-out simulations are alike (keep numbers off the slide). They disagree where it matters for honesty (R1, thin lines). Use the R1 slide for both messages.

### R3 -- Do the recordings look like something the simulator can produce? No.

- Figure `emb_pca_real.png` (the key figure): eight panels, one per copy of the model. Grey = 800 simulated cultures; pink = control recordings; purple = DUP15q recordings. In every panel the 24 recordings sit together in a tight cluster at the rim of the grey cloud, not inside it.
- Figure `gate_null.png`: the test's score for simulations (grey, spread evenly from 0 to 1) and for the 24 recordings (blue: all in the last bar, at the extreme).
- The count: 24 of 24 recordings flagged; 9 of 9 control and 15 of 15 DUP15q; every well. For comparison, held-out simulations are flagged 6 times out of 62, close to the 5 % the test is built for.
- Plain wording: "to the model, every recording looks unlike the simulated cultures -- and the recordings look alike among themselves".
- Second observation, same figure: control and DUP15q recordings are mixed inside that cluster. The model's summary does not separate the two conditions at a glance.
- What is **not** known, and must not be claimed: why. Candidate reasons, none tested: the simulated culture lacks something real cultures have (it has no inhibitory neurons, no distance-dependent wiring, 159 cells); the way a recording is reduced to one electrode and rescaled differs between real and simulated data; the simulated electrode differs from the real one. `[my reasoning, not established]`

### R4 -- What the recordings constrain

Figure `acc_contraction.png`, blue dots with their range over the 24 recordings, beside the grey squares of R1. For the noise strength, the slow connection strength, synapse refilling and the released share, the recordings are about as informative as simulations. For three properties they are far less informative than simulations lead one to expect: how much each spike adds to tiredness (0.08 against 0.74), the fast connection strength (0.08 against 0.46), and how long a neuron stays tired (0.46 against 0.81). This gap is another sign that the recordings differ from the simulations (R3).

### A first look at R8 (well by well), strictly exploratory

Figure `rec_wells_real.png`: one panel per property; each vertical line is one well (3 pink control wells, 5 purple DUP15q wells), dot = middle, line = the range covering 90 %.

- Technical caution to keep in the speaker notes: each line pools the three recordings of a well; it shows where they put their weight and does not get narrower with more recordings. It is not a combined answer for the well.
- What the eye sees: the ranges are wide and overlap for every property. The middles of the DUP15q wells sit higher than all three control wells for the slow connection strength and the wiring density, and for the fast connection strength; lower in four of five wells for "how much each spike adds to tiredness".
- What may be said on a slide, at most: "a tendency, inside wide and overlapping ranges, in recordings the model does not reproduce, from cultures of different batches". No claim of a difference.
- Note for whoever compares with section 6: the placeholder (earlier data set, one recording pair) pointed the other way for "how much each spike adds to tiredness". Placeholders are not results; this is why.

### Updated limits slide (adds to section 5)

6. **Every recording is outside the model's reach** (24 of 24). All parameter results for the recordings are extrapolations. This is the first limit to state, before the batch confound.

## 6. Placeholder results (earlier data set), to build the results slides before the real ones arrive

Everything in this section comes from the earlier data set (LindDUP: the same cultures recorded with the earlier electrode selection, the model trained with the older preprocessing and 10 copies). It is here so that the results slides can be laid out now. **Every slide built from it carries the stamp "PLACEHOLDER -- earlier data set" until its content is replaced.** The real results (LindDUPCoarse) replace it slot by slot.

Files: `deck_pack_linddupcoarse/placeholder_linddup_run1/`. Source of every number below: the result tables of the first run of the posterior checks, read on 2026-12-16 `[davinci output, read here]`.

### 6.1 Placeholder for R6 and R7 -- one DUP15q recording against one control recording

Figure: `marginals_window__row-1458__vs__window__row-702.png`. Fourteen panels, one per property; dark solid = the DUP15q recording, light dashed = the control recording; thin lines = each of the 10 copies of the model; vertical lines = the middle of each curve.

Message for the slide title (placeholder): "In this pair of recordings, four properties are clearly higher in the DUP15q culture."

Table for the summary slide (R7). "Chance DUP is higher": 0.5 means no difference, near 1 means higher in DUP15q, near 0 means lower. "Overlap": 1 = the two curves coincide, 0 = they do not touch. "Copies agreeing": how many of the 10 copies of the model give the same direction.

| Property (plain meaning) | Code name | Chance DUP is higher | Overlap | Copies agreeing | Reading |
|---|---|---|---|---|---|
| how much each spike adds to the neuron's tiredness | `delta_gA` | 0.93 | 0.30 | 10 of 10 | higher in DUP15q |
| strength of the fast (AMPA) part of a connection | `g_ampa` | 0.87 | 0.41 | 10 of 10 | higher in DUP15q |
| how long a neuron stays tired after firing | `tauA` | 0.85 | 0.21 | 10 of 10 | higher in DUP15q (clearest) |
| strength of the random jostling (noise) | `Sigma` | 0.75 | 0.58 | 10 of 10 | somewhat higher |
| share of a synapse's stock released by a spike | `U_0_sr` | 0.73 | 0.66 | 10 of 10 | somewhat higher |
| how hard the brake pulls under sustained excitation | `gbarA` | 0.68 | 0.70 | 10 of 10 | slightly higher |
| how quickly the delayed release dies out | `Omega_f_ar` | 0.32 | 0.68 | 10 of 10 | slightly lower |
| how quickly a synapse refills its stock | `Omega_d` | 0.26 | 0.61 | 8 of 10 | somewhat lower |
| how quickly the spike-by-spike boost fades | `Omega_f_sr` | 0.61 | 0.80 | 8 of 10 | no clear difference |
| wiring density | `conn_prob` | 0.58 | 0.80 | 7 of 10 | no clear difference |
| size of one packet of neurotransmitter | `x0` | 0.55 | 0.83 | 7 of 10 | no difference |
| ceiling of the delayed release | `U_max` | 0.53 | 0.88 | 6 of 10 | no difference |
| how much each spike raises the delayed release | `U_0_ar` | 0.53 | 0.83 | 7 of 10 | no difference |
| strength of the slow (NMDA) part of a connection | `g_nmda` | 0.52 | 0.44 | 5 of 10 | curves differ in shape, no direction; the copies disagree |

Design suggestion for R7: one horizontal bar per property, centred on 0.5, coloured only where the copies agree 10 of 10; the property's plain meaning as the label.

What this placeholder must not be read as: it compares **one** recording with **one** recording. It says nothing about DUP15q against control in general.

### 6.2 Placeholder for R4 -- how well each property is pinned down

Figure: `contraction.png`. Use **only the two panels titled `window:row=702` and `window:row=1458`**. The two panels marked UNRELIABLE (wells 13 and 32) show the failed combination of section 5, point 3: their bars at 1.0 are an artefact and must not appear on a slide.

- The DUP15q recording pins down "how long a neuron stays tired" (0.96) and "how much each spike adds to tiredness" (0.94) almost completely, then the two connection strengths (0.74 and 0.61).
- The control recording pins down "how quickly a synapse refills" (0.72) and the noise strength (0.70).
- Most other properties stay close to 0 in both: the recording says little about them. That is a finding, not a failure, and worth a line on the slide: "a single recording informs a few properties well and most only weakly".
- The dots are the 10 copies of the model; where they are spread out, the copies disagree on how informative the recording is.

### 6.3 Placeholder for R5 -- trade-offs between properties

Figures: `conditional_window__row-1458.png` and `conditional_window__row-702.png`. Each has two coloured grids (red = two properties rise together, blue = one rises as the other falls) and a bar chart.

- In the DUP15q recording 24 of the 91 pairs of properties show a trade-off stronger than 0.3; in the control recording, 4 of 91.
- The strongest: noise strength with "how long a neuron stays tired" (0.84) in the DUP15q recording.
- The bar chart (right) is the simplest message for a slide: once the other properties are held fixed, each one is known much more precisely (orange bars shorter than blue). Plain wording: "the recording constrains combinations of properties better than each property alone".
- These grids were computed at reduced size (20 reference points); the real ones use 100.

### 6.4 Placeholder facts for R1 to R3 and for the limits slide

- Earlier data set: 1620 recording windows; the test of section 4.1 (R3) flagged 760 of them as outside the model's reach, most of them control recordings (one control group lost all 270 of its windows, the other 466 of 648; the DUP15q groups lost 24 of 648 and 0 of 54) `[davinci, 2026-12-14]`. Layout for R3: one bar per group, flagged against kept. Whether LindDUPCoarse shows the same imbalance is `[PENDING]`; if it does, it belongs on the limits slide.
- LindDUPCoarse, known now: 3 control wells (9 recordings) and 5 DUP15q wells (15 recordings) `[davinci, 2026-12-16]`; a model of 8 copies whose scores on held-out simulations are alike.
- The failed combination (limits slide, point 3): combining 40 and 54 recordings of one well left effectively one sample out of about 20,000, so no combined result per well exists for the earlier data set.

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

## 9. Text attached in the Neuro-astro network chat (answered 2026-12-16 11:13; kept for the record)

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
| The in silico culture's description, parameter table and figures (section 9) | the Neuro-astro network project | received 2026-12-16; filed in `deck_pack_linddupcoarse/in_silico_culture/` |
| Figure 1 redrawn with one central electrode; the pooled parameter ranges; the number of simulations used | the SBI analysis | pending |
| Evaluation figures (R1 to R4) | the SBI analysis | done 2026-12-16, section 6A |
| Why every recording is flagged (R3) | the SBI analysis with the Neuro-astro network project | open; decides how the comparison slides are framed |
| Posterior checks figures (R4 to R8) | the SBI analysis | after the evaluation and the first look |
| Recording-against-simulation panels (R9, F3) | the Neuro-astro network project, from parameter sets the SBI analysis delivers | needs the replay mapping (in progress) |
| A combined control-against-DUP15q result | the SBI analysis | needs the new combining method; not planned for the first version of the deck |
