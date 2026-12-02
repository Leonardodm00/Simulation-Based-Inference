# The Network diagnostics layout (`Diagnostics.dc.html`), on the kit

The checks of the two networks of a model, the encoder and the NPE, on simulations held out from training; it needs
only the model (contract V10 for what it shows, V15 and GD0 to GD11 for how; D-238 item 4, D-239, D-240, D-241). The
layout is ONE declarative object, `diag_layout.js` (`kitLayout(kit)`): its panels, their information and parameters,
the run's eleven steps, the presets, the Model page. Everything else (shell, heads, status icons, popovers, Run card
and panel, Configuration page, splitters, colours, the 1D / 2D / 3D view, tours) is the shared kit's
(`../shared/kit/`, inlined unchanged by `kit_build.py`).

**Every number is illustrative data**, written by `diag_data.py` (seeded). The illustrative model is our own
construction, not the pipeline's simulator: 23 parameters, a uniform prior, an exact Gaussian posterior in probit
coordinates (so the right answer is known), an ensemble of 5 networks drawn around it, three examples (well calibrated;
overconfident, every network 0.75 as wide; biased, six parameters shifted by 0.9 posterior sd), two held-out sets of
400 observations (200 true vectors, two replicates each), 50 or 100 draws per observation, an embedding of dimension
32. The script calls the pipeline's own functions (`hpc/npe_diagnostics.py`, `hpc/npe_local.py`,
`hpc/joint/stage3/joint_diagnostics.py`, `hpc/joint/replicate_statistic.py`, read-only) for the primary outputs (HPD
levels, ranks, TARP fractions, quantiles, contraction, the information spectrum, the replicate statistic, the
encoder's spectrum, three principal components, k-means, ARI, silhouette); the run's steps (in `diag_layout.js`) turn
them into curves, bands, counts and readings with the parameters' values. The two seeds were chosen so that the
well-calibrated example passes every band. The training curves and the search's trials are illustrative shapes (run
records), anchored on the computed held-out log-probabilities.

The parameters' names (`g_AMPA` ... `tau_AHP`, with units and ranges) are PLACEHOLDERS of the loaded model's table
(D-241): since kit da1cb70 they are the frames' ONE placeholder model, `../shared/kit/placeholder_model.json`, read by
`diag_data.py` through `kit_build.placeholder_model()` (U4) and written into the data as the model object; the kit reads
them from there and the Configuration page says "placeholder names". The kit's file was copied from this layout's former
table: the check asserts that ids, names, symbols, units and ranges are unchanged. The model's card and file are the old
Model window's example values (D-239).

Built on the kit at sci/tool `da1cb70` (the run stepper, the typed value, a parameter once in the Run panel, views per
panel, Sources literature only).

| File | What it is |
|---|---|
| `diag_data.py` | The seeded illustrative data and the pipeline estimators' outputs (writes `diag_data.json`, embedded, and `diag_raw.json`, the raw data the check recomputes from) |
| `diag_layout.js` | The layout object: panels, information texts, parameters with their keys, steps, presets, problems, the Model page, the tours' actions |
| `gen_diag.py` | The generator (calls `kit_build.build`) |
| `make_tours.py` | Writes `diagnostics.tours.json` and `diagnostics.md` |
| `diag_check.js` | The node check: the kit's `all(F)`, then the numbers (D, S), the signatures (E) and the layout's rules (L) |
| `render/make_scenarios.py` | Writes `render/sc_<layer>.json` and `render/sc_walk.json` |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/diagnostics
flock /tmp/heavy.lock python3 diag_data.py          # /home/claude/work/frames_d232/diag/diag_data.json, diag_raw.json
python3 make_tours.py
python3 gen_diag.py                                 # /home/claude/work/frames_d232/diag/Diagnostics.dc.html
flock /tmp/heavy.lock node --max-old-space-size=2500 diag_check.js
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/diagnostics/render/sc_$L.json --out <out>/$L; done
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
| TARP coverage | Lemos et al. 2023, ICML, sec. 3, 4.3, Fig. 4-5 | `hpc/npe_diagnostics.py` tarp (its docstring on reference points that depend on the observation) |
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

- Band levels and the share of variance are parameters in percent (`95`, unit `%`; written to the configuration as
  percentages), shown as "95 %" (U7); the steps use the fraction. Every numeric parameter is `int` or `float` with a
  range and suggested values (U8): draws 50 or 100 (`stepOnly`, the only two the data hold), bins 10 / 20 (5 to 40),
  neighbours 25 / 50 / 100 (10 to 100), thresholds 0.05 / 0.10 / 0.20, levels 90 / 95 / 99 % (50 to 99.9 %).
- Step and panel names (U1, U7): a panel and its step share the name ("TARP coverage", "Contraction per parameter",
  "Embedding of held-out simulations"; the two SBC panels "SBC, every parameter" and "SBC, one parameter" fill from the
  step "SBC"); short names for the stepper: Expected coverage, SBC, TARP coverage, Recovery, Contraction, Local
  calibration, Log-probability, Effective rank, Embedding, Information, Replicates. "The search's trials" is "Search
  trials".
- Notation on the pictures (U7): the kit sets axis titles and legends as plain text, so they carry Greek letters and
  Unicode digits where those exist (`log q(theta* | x)` with the Greek theta, `log` with the subscript 10) and words
  where a subscript cannot be written ("T over its target", "T at its target" for T / p_eff); the effective rank's mark
  is drawn by the layout with a real subscript. The information panels keep the full notation.
- The embedding of held-out simulations is the step's panel (as every other): before the run it shows the kit's "not
  run" state in 1D, 2D and 3D; the logged copy that stood in before the run (a guard against the kit's former crash of
  the view's "more" before a run) is removed.
- "Parameter in focus" keeps the kit's `list` icon until the kit's `focus` icon lands (U12).
- The rail page "Model" keeps its own icon until the kit's table of page kinds lands (U5): the kind it needs is "Model".

- NPE / Encoder: the panels' order and the presets (Overview; NPE: calibration; NPE: accuracy; NPE: networks and
  local; Encoder; Encoder in full); no heading with text (GD2). The arrangements hold at most six panels.
- Bands: rank histograms, binomial; ECDF curves, simultaneous DKW; the SBC family, Bonferroni over the parameters; the
  local P-P plots, binomial with Bonferroni over their levels. Levels are parameters.
- TARP uses random reference points (the pipeline's `tarp` in its random mode, the points given); its status says that
  whether the pipeline's runs record its curve is not verified.
- Local calibration: the k-NN estimate of `npe_local.local_coverage_test` at the most central observation of each class,
  without its null test; it needs the coverage step (the HPD levels).
- The parameter in focus of the one-parameter SBC, the recovery and the embedding's colouring: the parameter selected
  in the SBC overview or in the list "Parameter in focus" (a click), else the parameter the classes are made of.
- The training curves and the search's trials have no run step: they are read from the run records (status: loaded).
