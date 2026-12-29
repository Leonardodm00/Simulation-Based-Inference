# The Network diagnostics layout (`Diagnostics.dc.html`), on the kit

The checks of the two networks of a model, the encoder and the NPE, on simulations held out from training; it needs
only the model (contract V10 for what it shows, V15 and GD0 to GD11 for how; D-238 item 4, D-239, D-240, D-241). The
layout is ONE declarative object, `diag_layout.js` (`kitLayout(kit)`): its panels, their information and parameters,
the three stages and their twelve steps, the presets, the Model page. Everything else (shell, heads, status icons, popovers, the
Settings board, Configuration page, splitters, colours, the 1D / 2D / 3D view, tours) is the shared kit's
(`../shared/kit/`, inlined unchanged by `kit_build.py`).

**Every number is illustrative data**, written by `diag_data.py` (seeded). The illustrative model is our own
construction, not the pipeline's simulator: 23 parameters, a uniform prior, an exact Gaussian posterior in probit
coordinates (so the right answer is known), an ensemble of 5 networks drawn around it, three examples (well calibrated;
overconfident, every network 0.75 as wide; biased, six parameters shifted by 0.9 posterior sd), one held-out set of 800
rows (400 true vectors, two windows each), of which every check uses one row per true vector (N = 400), as the tool's
engine does (D-306), 50 or 100 draws per observation, an embedding of dimension
32. The script calls the pipeline's own functions (`hpc/npe_diagnostics.py`, `hpc/npe_local.py`,
`hpc/joint/stage3/joint_diagnostics.py`, `hpc/joint/replicate_statistic.py`, read-only) for the primary outputs (HPD
levels, ranks, TARP fractions, quantiles, contraction, the information spectrum, the replicate statistic, the
encoder's spectrum, three principal components, k-means, ARI, silhouette); the run's steps (the marked block of
`diag_layout.js`, see "The drawings and the illustrative data") turn them into curves, bands, counts and readings with the parameters' values. The seed was chosen so that the
well-calibrated example passes every band. The training curves and the search's trials are illustrative shapes, anchored on the computed held-out log-probabilities.

The parameters' names (`g_AMPA` ... `tau_AHP`, with units and ranges) are PLACEHOLDERS of the loaded model's table
(D-241): since kit da1cb70 they are the frames' ONE placeholder model, `../shared/kit/placeholder_model.json`, read by
`diag_data.py` through `kit_build.placeholder_model()` (U4) and written into the data as the model object; the kit reads
them from there and the Configuration page says "placeholder names". The kit's file was copied from this layout's former
table: the check asserts that ids, names, symbols, units and ranges are unchanged. The model's card and file are the old
Model window's example values (D-239).

Built on the kit at sci/tool `a35e507` (step 2a, the uniformity rules U1 to U13; before it da1cb70 and 45d7d38). The
Model page is the rail kind `model`; its model file and the project come from the kit's illustrative project
(`kit.project`: `cortical_9el_v2`, `/data/models/cortical_9el_v2.sbibundle`, project `cortical`). The card's other rows
(title, question, what it infers and reads, sha256, check, software, the networks, the checks) are still this layout's
example values of D-239 (`CARD` in `diag_data.py`): the illustrative project holds no model card.

| File | What it is |
|---|---|
| `diag_data.py` | The seeded illustrative data and the pipeline estimators' outputs (writes `diag_data.json`, embedded, and `diag_raw.json`, the raw data the check recomputes from) |
| `diag_layout.js` | The layout object: panels, information texts, parameters with their keys, steps, presets, problems, the Model page, the tours' actions; the illustrative data in marked blocks |
| `gen_diag.py` | The generator (calls `kit_build.build`) |
| `make_tours.py` | Writes `diagnostics.tours.json`, `diagnostics.md` and their copies in `../tours/`; with `--page` the application's tours instead (`sbitool/web/pages/src/diagnostics/tours.json`) |
| `diag_check.js` | The node check: the kit's `all(F)`, then the numbers (D, S), the signatures (E), the layout's rules (L), the drawings without the illustrative data (C), and the two views (V) with the kit's `stepCard`, `views`, `host`, `pageNeeds` and `pageFaults` |
| `render/make_scenarios.py` | Writes `render/sc_<layer>.json`, `sc_walk.json`, `sc_light.json` (the four palettes) and `sc_tours.json` |

## Two views (SPEC, wave V, block V2; 2026-12-29)

**Settings** is the kit's board, **Results** the panels (the kit's README (16) to (18)). Three stages:

| Stage | Steps | "Open the results" leads to |
|---|---|---|
| `data`, Held-out set | `heldout` | `overview` |
| `npe`, NPE | `coverage`, `sbc`, `tarp`, `recovery`, `contraction`, `local`, `logprob` | `calibration` |
| `enc`, Encoder | `spectrum`, `embedding`, `info`, `replicate` | `encoder` |

- No run fills `heldout`: it names its card (`card: 'heldout'`), whose rows stand in the open step and whose first button, "Load the
  evaluation", is the stage's button while the step is empty. While it is filled the button is Cancel. Filled again, every check is out of date.
- The encoder's stage needs the held-out set only: both locks open once it is there.
- The frame opens with nothing computed [corrected 2026-12-29: before, it opened as on a project whose evaluation is loaded].
- `calibration`, `encoder` and the panels TARP coverage and SBC, one parameter had a lowest layer; they are now in every layer, because a
  stage leads to them.
- No panel shows the held-out set, so `overview` is empty after the first stage: its guide line says so and leads on. Interim: with the kit's block 107c the stage has no
  `check`, and the main button goes to the next stage's run.
- Each step has `icon`, `about` and `brief`, each parameter `short` (`BOARD` and `SHORT` in `diag_layout.js`). No tool declares `sets`:
  nothing is discarded on a picture here. The parameters, their keys and their defaults are unchanged.
- The kit's suites `all`, `views`, `host`, `pageNeeds` and `pageFaults` see the layout without its first stage and without the refusal of the
  calibration split (`KITS` in `diag_check.js` says why); sections (B) and (V) check both.

## The drawings and the illustrative data (SPEC, blocks 98 to 102, C1 to C8; commit A of block 100, 2026-12-22)

`diag_layout.js` holds two things that are now apart, and no pixel changed when they were separated:

- **the layout and its drawings**, which read only the results of the steps (`S.results[step]`), the state (`S.view`, `S.sel`,
  `S.params`) and the fields of `kit.data` named in the file's head, each at the moment it draws. One form per step: the
  head of the file lists every field;
- **the illustrative data**, between the lines `// @illustrative` and `// @end`: the generators `SIM[step]` that return
  those forms from `diag_data.json`, the training, search and card records per example, the example switch with its tour's
  actions, the illustrative actions of the card "Held-out simulations". The application's build cuts these blocks (`sbitool/web/pages/src/build_pages.py`), and the server's records take
  their place through an adapter. (Four blocks: the other three are one line each: an example's record, the frame's own advices, the card's action.)

A missing value never becomes a number. `WANTS` lists what each panel cannot be drawn without; when one is absent, null or
NaN, the panel is empty with the sentence "Nothing to draw: missing or not defined: ..." under the kit's ring (`pending`,
kit README (14), K-b), the status "Nothing yet" says the same, and there is no legend. A single statistic that is not defined reads "not
defined". `diag_check.js` (C) cuts the blocks as the build does and checks: no generator and no name of the frame's data is
left; given the values alone, every panel draws, says and lists exactly what the frame does; without a value every panel is
empty with its reason; each value taken away in turn (null, then NaN) gives no exception and no bare null in a text.

The ids of the two advices are `"<name>:<configuration key>"`, so that their `why` and fixes attach to the engine's.

## Commit B of block 100 (2026-12-23): the layout follows its engine (`sbitool/diagnostics.py`)

What is visible, one change per line, and where:

| Change | Where it shows |
|---|---|
| A first step "Held-out simulations", group "Data", that Run never chooses; the other eleven need it | the board, the status bar's count (12); every panel while there is no held-out set |
| A card "Held-out simulations": what is loaded, "Load the evaluation", a bank, windows per network, "Compute from simulations" | in the open step on the board; in Results between "Computed with" and View |
| One window of each simulated network (N = 400 true vectors) instead of 400 rows of 200 | every panel that a step fills |
| The rank histogram's band and expected count per bin, from the bins' own probabilities | SBC, one parameter |
| Local calibration counts h_n < alpha, strictly, as `hpc/npe_local.py`; its p-value (200 null replicates) on hover | Local calibration; two formulas |
| Parameter recovery shows all N networks | Parameter recovery |
| Log-probability over every held-out window in the prior's box, and says so | Held-out log-probability |
| Search trials in the order of their names; a trial without a loss is a tick on the axis; no sentence on the order of the search | Search trials |
| Training: the axis ends at the last epoch; no patience, no maximum number of epochs | Training and validation (the overconfident example ends at epoch 34) |
| Axis ticks chosen for the number of directions | Effective rank, Information spectrum |
| "Calibration split (no stored draws)": choosing it is refused, with the reason and the fix | the parameter "Held-out set", the Problems |
| Model page: no gate weights; the mean log q of each network once the step has run | the Model page |
| The page's own marks (1.5, 0.15, e^{0.2}, 1 nat, the words on the silhouette) are called its own | the information |
| A step that the held-out set can never serve is unavailable, with the engine's reason (`refused_steps` of the `heldout` record), and the run goes on | Local calibration, Information spectrum, Replicate consistency |
| TARP names no direction (D-323, corrected by D-326): the largest gap and its level; in "How to read it" the two patterns of the TARP paper with their condition (posteriors narrow compared with their distance to the reference points), the many-parameters case, and that a one-sided curve names no failure | TARP coverage, its information |
| The tour "Reading the checks" has a stop at the held-out set | Tutorials |

`L.opened` puts in the record of a loaded evaluation: the check's page uses it. `make_tours.py --page` writes the application's tours
(`sbitool/web/pages/src/diagnostics/tours.json`): without the example switch, which the application does not have.

## Regenerate and check

```sh
cd docs/tool/prototype/frames/diagnostics
flock /tmp/heavy.lock python3 diag_data.py          # /home/claude/work/frames_d232/diag/diag_data.json, diag_raw.json
python3 make_tours.py
python3 gen_diag.py                                 # /home/claude/work/frames_d232/diag/Diagnostics.dc.html
flock /tmp/heavy.lock node --max-old-space-size=2500 diag_check.js
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
for L in walk guided standard expert author light tours; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/diagnostics/render/sc_$L.json --out <out>/$L; done
```

Neither JSON file nor the frame is in the repository.

## Configuration keys (section `diagnostics`; all proposed: the pipeline's schema has no diagnostics section)

`diagnostics.heldout.set`, `diagnostics.draws.per_observation`, `diagnostics.coverage.band_level`,
`diagnostics.sbc.bins`, `diagnostics.sbc.band_level`, `diagnostics.sbc.family_level`, `diagnostics.tarp.band_level`,
`diagnostics.contraction.threshold`, `diagnostics.local.n_neighbors`, `diagnostics.local.band_level`,
`diagnostics.embedding.variance_fraction`, `diagnostics.information.threshold`, `diagnostics.replicate.correct_mc`.
Related keys that exist elsewhere and are not the same thing: `split.fractions` (how the bank is split),
`best_fit.n_posterior_draws` (the replicate term's draws in training).

## Sources and the provenance of the texts (D-243.4)

The information panels show only literature references (`kb`, `abstract`), as plain references with their DOI where
there is one. What each reference supports, and every source that is not literature, stays here:

| Panel | Literature shown (what it supports) | Not shown: pipeline documents and own reasoning |
|---|---|---|
| Expected coverage | Deistler et al. 2025 (preprint; arXiv 2508.12939), sec. 3.4, Fig. 7c, App. A5, and its "Key considerations": global checks are necessary conditions only; Hermans et al. 2022, TMLR: coverage as the criterion, ensembles more reliable | `hpc/npe_diagnostics.py` expected_coverage; `hpc/npe_local.py` hpd_values |
| SBC, every parameter; SBC, one parameter | Deistler et al. 2025, Fig. 7c, App. A5; Modrak et al. 2025, Bayesian Analysis (abstract only): the choice of test quantities changes what SBC can detect, the prior passes plain SBC | `hpc/npe_diagnostics.py` simulation_based_calibration and `_rank_uniformity` (the names of the shapes) |
| TARP coverage | Lemos et al. 2023, ICML, sec. 3, 4.1, 4.3, Fig. 2, 4-5 | `hpc/npe_diagnostics.py` tarp (its docstring on reference points that depend on the observation) |
| Parameter recovery | Deistler et al. 2025, Fig. 8-10 (worked examples) | the layout of the panel (own reasoning) |
| Contraction per parameter | Deistler et al. 2025, Fig. 10g (marginals ordered by spread relative to the prior) | `SBI_PIPELINE.md` sec. 10 |
| Local calibration | Zhao, Dalmasso, Izbicki, Lee 2021, UAI (GCT, LCT, P-P plots); Deistler et al. 2025, sec. 3.4, Fig. 7d, 10e | `hpc/npe_local.py`, with two of its checks still open |
| Effective rank | Schmitt et al. 2024 (preprint; arXiv 2406.03154), Fig. 8b (cumulative explained variance of the summary space) | `witness_usage.md` sec. 10 |
| Held-out log-probability; Training and validation; Search trials | none: no Sources part | the project's deck pack, G.6 (the search's objective is the held-out NLL); `RESULTS_LAYOUTS_WHAT_TO_SHOW.md` section 1 (the curves the removed Training step showed) |
| Embedding of held-out simulations | none: no Sources part | the deck pack, G.6 (ARI and silhouette logged, never optimised) |
| Information spectrum | none: no Sources part | `SBI_PIPELINE.md` sec. 10; the deck pack, sec. D; `hpc/npe_diagnostics.py` information_spectrum (its docstring on reading the rank) |
| Replicate consistency | none: no Sources part | `SBI_PIPELINE.md` sec. 10; the deck pack, sec. D; `hpc/joint/replicate_statistic.py` (eq. 3, 9) |

DOIs given: Deistler et al. 2025, 10.48550/arXiv.2508.12939 and Schmitt et al. 2024, 10.48550/arXiv.2406.03154 (the
arXiv numbers as the project's documents cite them, `hpc/joint/docs/E1_THE_PROBLEM.md`); Modrak et al. 2025,
10.1214/23-BA1404 (as the layout cited it before). Not given, for want of a source on this machine that states them:
Hermans et al. 2022 (TMLR), Lemos et al. 2023 (ICML), Zhao et al. 2021 (UAI).

## Choices and limits

- Levels and shares ([orchestrator] convention, every layout): the keys `diagnostics.coverage.band_level`,
  `diagnostics.sbc.band_level`, `diagnostics.sbc.family_level`, `diagnostics.tarp.band_level`,
  `diagnostics.local.band_level` and `diagnostics.embedding.variance_fraction` hold a FRACTION in the file (0.95) and are
  shown and typed as a percentage ("95 %") through the kit's `display: {factor: 100, unit: '%'}` (kit 7cf31e2). The
  declarations are made in ONE place, `levelParam` in `diag_layout.js` (`var LEVEL_PCT = false`); the steps receive the
  fraction. The check asserts 0.95 in the configuration and "95 %" on screen.
- The Model page reads the model card from `kit.project.model.card` (the illustrative project, kit 43e4b63); the layout
  holds no card of its own. "By network" gives the mean held-out log q of each network once Held-out log-probability has run.

## Explanations of the parameters (`params[].explain`, U13)

Written in `PARAM_EXPLAIN` (`diag_layout.js`): plain for every layer, formal from Standard. What each rests on:

| Parameter | Plain explanation | Source of the formal text |
|---|---|---|
| Held-out set (`split`) | Which held-out simulations every check is computed on. The evaluation of a model stores posterior draws for the test split only, so the calibration split cannot be used. | own reasoning, the pipeline's split (`SBI_PIPELINE.md`) |
| Posterior draws per observation (`draws`) | How many posterior samples are drawn for each held-out observation, shared equally among the networks. More samples make the ranks and the coverage finer and the checks less noisy, and take longer. | own reasoning (the ensemble as an equal-weight mixture: `hpc/npe_diagnostics.py`) |
| Coverage band level (`cov_level`) | How wide the grey band around the diagonal of the coverage curve is. At 95 %, a well-calibrated posterior stays inside the band 95 times in 100; a higher level widens the band and flags less. | the DKW inequality (own statement of a textbook result); coverage as in Deistler et al. 2025, doi:10.48550/arXiv.2508.12939 |
| Rank histogram bins (`sbc_bins`) | How many bars the rank histogram of one parameter has. Fewer bars hold more observations each and show less noise; the curve beside the histogram does not depend on this choice. | Deistler et al. 2025 (SBC, App. A5), doi:10.48550/arXiv.2508.12939; the binomial band own reasoning |
| SBC band level (`sbc_level`) | How wide the band of each parameter's rank check is: a curve or bar outside it is flagged. A higher level flags less often. | as above; the mid-rank fractions from `hpc/npe_diagnostics.py` |
| Family level (`sbc_family`) | How sure the verdict on all parameters together is. With many parameters a few fall outside their band by chance, so the family is judged with a wider band. | own reasoning (Bonferroni) |
| TARP band level (`tarp_level`) | How wide the grey band around the TARP curve is: how sure it is that the curve of accurate posteriors stays inside. | Lemos et al. 2023, ICML (TARP; no DOI given); the band own reasoning |
| Informed above (`con_thr`) | From which contraction on a parameter counts as informed by the data: 0 means the posterior is as wide as the prior, 1 that the data pin the parameter down. | `hpc/npe_diagnostics.py` posterior_contraction; `SBI_PIPELINE.md` sec. 10 |
| Neighbours of the local check (`lct_k`) | How many neighbouring held-out simulations (nearest in the encoder's summary) the local check averages over. Few: truly local but noisy; many: smooth but no longer local. | Zhao, Dalmasso, Izbicki, Lee 2021, UAI (no DOI given); `hpc/npe_local.py` |
| Local band level (`lct_level`) | How wide the band of the local check is, over all its credibility levels together. A higher level flags less often. | own reasoning (binomial quantiles, Bonferroni) |
| Share of variance to reach (`var_frac`) | The share of the summary's variance the effective-rank panel counts directions up to: how many directions of the encoder's output are needed to hold that share. | Schmitt et al. 2024 (Fig. 8b), doi:10.48550/arXiv.2406.03154; own reasoning |
| Direction informed above (`info_thr`) | From which value a combination of the parameters counts as informed by the summary in the information spectrum. | `hpc/npe_diagnostics.py` information_spectrum; `SBI_PIPELINE.md` sec. 10 |
| Finite-draw correction (`rep_correct`) | Whether the replicate statistic removes the part that comes only from estimating each posterior with a finite number of draws. On: the target is reached by a calibrated posterior whatever the number of draws. | `hpc/joint/replicate_statistic.py` (eq. 3, 9); the deck pack, sec. D |

The plain texts are own reasoning written for this tool. The layout has no card of its own (`cards: []`).
- Step and panel names (U1, U7): a panel and its step share the name ("TARP coverage", "Contraction per parameter",
  "Embedding of held-out simulations"; the two SBC panels "SBC, every parameter" and "SBC, one parameter" fill from the
  step "SBC"); short names for the stepper: Expected coverage, SBC, TARP coverage, Recovery, Contraction, Local
  calibration, Log-probability, Effective rank, Embedding, Information, Replicates. "The search's trials" is "Search
  trials".
- Notation on the pictures (U7): axis titles use the kit's markup (`log_{10}(T / p_{eff})`, rendered by `D.rich`), and
  so does the effective rank's mark (`r_{eff}`, drawn with `D.rich`); `log q(theta* | x)` keeps the Greek theta.
  Legends are plain text in the kit (no markup), so the legend "T at its target" stays in words. Every displayed
  number goes through `kit.fmt` (true minus; levels by `fmt.level`; a held variance with one decimal).
- Flagged items take `D.flagged(S)` (U9); "Parameter in focus" the icon `focus` (U12); no top-bar item or link of the
  layout's own (U6: the kit shows the model's name and the Layouts menu).
- The embedding of held-out simulations is the step's panel (as every other): before the run it shows the kit's "not
  run" state in 1D, 2D and 3D; the logged copy that stood in before the run (a guard against the kit's former crash of
  the view's "more" before a run) is removed.

- NPE / Encoder: the panels' order and the presets (Overview; NPE: calibration; NPE: accuracy; NPE: networks and
  local; Encoder; Encoder in full); no heading with text (GD2). The arrangements hold at most six panels.
- Bands: rank histograms, binomial; ECDF curves, simultaneous DKW; the SBC family, Bonferroni over the parameters; the
  local P-P plots, binomial with Bonferroni over their levels. Levels are parameters.
- TARP's axis is the credibility level c, the curve the share of simulations whose fraction f of draws closer to the reference
  point is at most c (`npe_diagnostics.tarp`, `ev_metrics.coverage_curve`), as in the paper. The three examples (N = 400, 100
  draws, 23 parameters, band 0.068): well calibrated, largest gap +0.04 at level 0.52; overconfident, -0.16 at 0.78 and 0.82
  alike (the page names the first), below the diagonal at every level from 0.06 on: NOT the paper's crossing; biased, +0.14 at
  0.30, above at every level. A computation of ours with the pipeline's definition of f on a Gaussian case gives the paper's
  crossing for a posterior half as wide as the right one with 1 or 2 parameters (+0.13 at level 0.1, -0.17 to -0.19 at 0.9)
  and, with 23, almost only the part below (+0.05 at 0.1, -0.28 at 0.9); one twice as wide is then above at every level
  computed (+0.09 at 0.1, +0.43 at 0.5, +0.10 at 0.9): with many parameters the crossing can disappear. The data were not
  adjusted.
  [2026-12-23, D-326] The orchestrator's check `docs/tool/briefs/tarp_dimension_check.py` (4000 simulations, 200 draws)
  shows what sets the side: the posterior's width relative to its distance from the reference points, growing with the
  square root of the number of parameters. With 23 parameters the crossing comes back for a posterior ten times narrower.
- TARP is drawn with random reference points (the pipeline's `tarp` in its random mode). The engine's record also holds the
  curve with reference points that depend on the window; the value carries it (`tarp.x`) and nothing draws it.
- Local calibration: the k-NN estimate of `npe_local.local_coverage_test` at the most central observation of each class,
  with its null test (in the frame its own 200 seeded replicates); it needs the coverage step (the HPD levels).
- The parameter in focus of the one-parameter SBC, the recovery and the embedding's colouring: the parameter selected
  in the SBC overview or in the list "Parameter in focus" (a click), else the parameter the classes are made of.
- The training curves and the search's trials have no run step: they are read from the model file.
