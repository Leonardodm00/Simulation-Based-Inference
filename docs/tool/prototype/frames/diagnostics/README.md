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
(D-241): they are written into the data as the model object and the kit reads them from there; the Configuration page
says "placeholder names". The model's card and file are the old Model window's example values (D-239).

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

## Choices and limits

- NPE / Encoder: the panels' order and the presets (Overview; NPE: calibration; NPE: accuracy; NPE: networks and
  local; Encoder; Encoder in full); no heading with text (GD2). The arrangements hold at most six panels.
- Bands: rank histograms, binomial; ECDF curves, simultaneous DKW; the SBC family, Bonferroni over the parameters; the
  local P-P plots, binomial with Bonferroni over their levels. Levels are parameters.
- TARP uses random reference points (the pipeline's `tarp` in its random mode, the points given); its status says that
  whether the pipeline's runs record its curve is not verified.
- Local calibration: the k-NN estimate of `npe_local.local_coverage_test` at the most central observation of each class,
  without its null test; it needs the coverage step (the HPD levels).
- The chosen parameter of the one-parameter SBC, the recovery and the embedding's colouring: the parameter selected in
  the SBC overview (a click), else the panel's own choice in "more", else the parameter the classes are made of.
- The training curves and the search's trials have no run step: they are read from the run records (status: loaded).
