# The Embeddings layout (`Embeddings.dc.html`), on the kit

Where a recording's windows sit in the cloud of simulated embeddings the networks were trained on, how far each picture
can be trusted, and the test that turns "looks different" into a p-value (contract V15 with GD0 to GD11; what it shows is
section 3 of `docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md`). The layout is one object for the shared kit
(`../shared/kit/`, its README is the interface): panels, parameters, run steps, presets, the time navigator's data. The
shell, the panels' heads, the popovers, the Run card, the Configuration page, the n-dimensional view and the colours are
the kit's.

The data are ILLUSTRATIVE: made by the seeded script `emb_data.py` (no simulator, encoder or recording).

| File | What it is |
|---|---|
| `emb_data.py` | The seeded script (seed 20261201): the embeddings (E = 32; 800 held-out simulations; `culture_01`, 40 windows, the open recording; `culture_02`, 24 windows), the projections with three components or more (PCA, the contrast axes, t-SNE at perplexity 10, 30, 50), the model read from the kit's shared `placeholder_model.json` (23 parameters, GD11; no table of its own), for four examples; and the REFERENCE of every number at the default parameters, computed in Python. Writes `data/emb_data.json` and `data/emb_ref.json` under the output folder. |
| `emb_layout.js` | `kitLayout(kit)`: seven panels (Map, Discrepancy test, Effective rank, Path in time, Nearest simulations, Witness, Null-referenced map), ten parameters under `embeddings.*`, five run steps that compute in the frame with the pipeline's estimators. |
| `gen_emb.py` | Calls `kit_build.build` and writes `Embeddings.dc.html`. |
| `make_tours.py` | Writes `embeddings.tours.json` and `embeddings.md`. |
| `emb_check.js` | The kit's check (`K.all`), then every number of the five steps in the four examples against the Python reference, and V15's own rules. |
| `render/make_scenarios.py` | The render scenarios: `sc_walk.json` and `sc_<layer>.json`. |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/embeddings
flock /tmp/heavy.lock python3 emb_data.py   # /home/claude/work/frames_d232/emb/data/ (about a minute and a half)
python3 make_tours.py
python3 gen_emb.py                          # /home/claude/work/frames_d232/emb/Embeddings.dc.html
flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js   # ends with ALL PASS n of n checks
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
for L in walk guided standard expert author; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/embeddings/render/sc_$L.json --out <out>/$L; done
```

The generated files (the data, the reference, the frame) are not in the repository.

## The run's steps and the configuration keys (section `embeddings`; all proposed: `hpc/pipeline/config.py` has none)

| Step | Parameters (key) |
|---|---|
| Embeddings loaded and projected | `embeddings.tsne.perplexity` (30), `embeddings.tsne.trustworthiness_k` (10) |
| The discrepancy test | `embeddings.gate.factors` (0.25 to 4), `embeddings.gate.n_reference` (400), `embeddings.gate.n_null` (400), `embeddings.gate.alpha` (0.05) |
| The witness | the bandwidths and the reference above, `embeddings.witness.grid` (36) |
| The null-referenced map | `embeddings.witness.n_null_draws` (200), `embeddings.witness.level` (0.95) |
| Nearest simulations | `embeddings.neighbours.k` (5) |

The model file's own gate holds `gate.factors`, `gate.alpha` and `gate.n_null` (`sbitool/schema.py`): the keys here are the
layout's analysis of the embeddings, not the model's gate, and are named to match.

## Choices and limits

- The recording is the kit's subject chooser (`topbar.subject`: `culture_01`, 40 windows, 204.8 s; `culture_02`, 24
  windows, 122.88 s): the test's "this recording", the path, the witness, the null map, the neighbours, the windows list and
  the time axis follow it, and the results are kept per recording. `example` holds only the four specification examples.
  The map shows both recordings (colour by recording); the test's information names the other recording's verdict.
- The map, the path, the witness and the null map `feed` their steps: before a run they draw the linear projections from
  the loaded data (the windows, the simulated density; no field), in 1, 2 and 3 dimensions; t-SNE (and colour by flag) are
  disabled with their reason until the step that makes them has run. They open in 2D.
- The card "Map" (between Run and View) shows the map's projection and colour: one value with the map's "more"
  (`kit.setView`, `S.views`).
- The map's tool "list" opens "Windows and their nearest simulations" beside it: the recording's windows (hover lights the
  point, a click selects the window on the map, the path and the navigator), the chosen window's nearest simulations, and
  "Show them on the map".
- The null-referenced map draws the observed witness in units of its family-wise threshold (beyond +-1: beyond the
  threshold): the kit's view draws no contour lines; the Z map of the pipeline's figure is described in the information.
- The fidelity is given for 1, 2 and 3 dimensions (the first one, two, three axes) in the map's status popover and
  information: the kit does not pass the panel's shown dimensions to a layout.
- The view's range is taken from the points (kit_view.js `ranges`), not from the field or the density: where the windows
  sit together (displaced in bulk) the witness opens zoomed onto them and its simulation-dense side is off screen until
  one zooms out. Reported to the kit.
- The pair plots are the map's view with its axes chosen in "more" (any two of PC1 to PC4 in 2D, any three in 3D).
