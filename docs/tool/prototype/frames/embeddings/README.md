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
| `emb_data.py` | The seeded script (seed 20261201): the embeddings (E = 32; 800 held-out simulations; `culture_01`, 40 windows, the open recording; `culture_02`, 24 windows), the projections with three components or more (PCA, the contrast axes, t-SNE at perplexity 10, 20, 30, 40, 50 (the parameter accepts only these: `stepOnly`)), the model read from the kit's shared `placeholder_model.json` (23 parameters, GD11; no table of its own), for four examples; and the REFERENCE of every number at the default parameters, computed in Python. Writes `data/emb_data.json` and `data/emb_ref.json` under the output folder. |
| `emb_layout.js` | `kitLayout(kit)`: seven panels (Map, Discrepancy test, Effective rank, Path in time, Nearest simulations, Witness, Null-referenced map), ten parameters under `embeddings.*`, five run steps; in marked blocks the illustrative computations, with the pipeline's estimators. |
| `gen_emb.py` | Calls `kit_build.build` and writes `Embeddings.dc.html`. |
| `make_tours.py` | Writes `embeddings.tours.json` and `embeddings.md`. |
| `emb_check.js` | The kit's check (`K.all`), then every number of the five steps in the four examples against the Python reference, V15's own rules, and the drawings without the illustrative data (C). |
| `render/make_scenarios.py` | The render scenarios: `sc_walk.json` and `sc_<layer>.json`. |

## The drawings and the illustrative data (SPEC, blocks 98 to 102, C1 to C8; commit A of block 102, 2026-12-22)

`emb_layout.js` holds two things that are now apart, and no pixel changed when they were separated:

- **the layout and its drawings**, which read only the results of the steps (`S.results[step]`), the state (`S.ran`, `S.view`,
  `S.sel`, `S.params`) and the fields of `kit.data` named in the file's head, each at the moment it draws. One form per step:
  the head of the file lists every field;
- **the illustrative data**, between the lines `// @illustrative` and `// @end`: the generators `SIMS[step]`, the picture
  before the run (`REST`), the second recording (`OTHER`), the example switch with its tours' actions, and the sentences that
  are true of the frame only (`SAY`). The application's build cuts the four blocks (`sbitool/web/pages/src/build_pages.py`),
  and the server's records take their place through an adapter.

**The two forms of the test.** What this frame called `p_group` is the median of the windows' p, the recording as ONE group: the
engine's `p_one`. The engine's `p_group` is the other form, with the subregions as groups. The value names them `pOneGroup` and
`pSubregionGroups` (null here: the frame has one stream), and the verdict is the field `discrepant`: no drawing compares a p
with the level. (`emb_ref.json` keeps the script's name `p_group` for the first.)

A missing value never becomes a number. `WANTS` lists what each panel cannot be drawn without; when one is absent, null or
NaN the picture is empty with "Nothing to draw: missing or not defined: ...", the status and the information say the same, and
the legend is empty; before "Embeddings and projections" has run, where no illustrative data exist, they say which step to
run. (The map, the path, the witness and the null map are drawn by the kit's view, which has no place for a sentence: their
picture is blank and the status and the information give the reason.) A single statistic that does not exist reads "not
defined"; neighbours without parameters keep their distances, and the lower half says that the parameters are missing.
`emb_check.js` (C) cuts the blocks as the build does and checks: no generator and no name of the frame's data is left; given
the values alone, every panel draws, says and lists exactly what the frame does; without a value every panel is empty with
its reason; each value taken away in turn (null, then NaN) gives no exception and no number made up.

The views' cache keys hold the values' `digest`, so a run with other settings never reads an older range or density. They do
not hold the window whose nearest simulations are shown: as before, choosing another window while they are shown keeps the
first one's axis range and, in 1D, its curve (open: a visible change, for commit B). The ids of the two advices are
`"<name>:<configuration key>"`, so that their `why` and fixes attach to the engine's.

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
| Embeddings and projections | `embeddings.tsne.perplexity` (30), `embeddings.tsne.trustworthiness_k` (10) |
| Discrepancy test | `embeddings.gate.factors` (0.25 to 4), `embeddings.gate.n_reference` (400), `embeddings.gate.n_null` (400), `embeddings.gate.alpha` (0.05) |
| Witness | the bandwidths and the reference above, `embeddings.witness.grid` (36) |
| Null-referenced map | `embeddings.witness.n_null_draws` (200), `embeddings.witness.level` (0.95) |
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
- The null-referenced map draws the observed witness in units of its family-wise threshold, with the kit's contours at
  -1 and +1 (the thresholds) and its colour bar; the Z map of the pipeline's figure is described in the information.
- The fidelity is given first for what is shown (`S.viewState`: the dimension and the axes chosen; the variance they
  hold, or t-SNE's trustworthiness on those axes), then for the first one, two and three axes.
- The view's range covers the witness and null fields and the simulated density (kit da1cb70).
- The four view panels keep their own shift, zoom and rotation (D-243): the layout shares no view object, range, key
  or camera between them (each spec's key starts with the panel's id); only the selection, the hover, the time window
  and the declared view options (the map's projection and colour, X9) are common. emb_check.js asserts it for every
  ordered pair in 1D, 2D and 3D. What the user saw is the kit's: `_cvRef` (kit_core.js) adds a `wheel` listener to the
  canvas element each time the reference fires and never removes it, so a canvas the runtime reuses for another panel
  (a panel ticked or unticked in the View list, a slot given to another panel) keeps the earlier panel's listener and a
  wheel over it zooms both; `_nvRef` does the same for the navigator. Reproduced in the browser
  (render/ scenario: two columns witness + null map, untick Witness and tick Path in time, wheel over the path: the
  stale witness listener throws "Cannot read properties of undefined (reading 'getBoundingClientRect')" in `_wheel`).
- The pair plots are the map's view with its axes chosen in "more" (any two of PC1 to PC4 in 2D, any three in 3D).

## Provenance of the information texts

The kit's Sources line shows literature references only; the other provenance of each panel's information is kept here.

| Panel | Literature (shown) | Project documents and own reasoning (not shown) |
|---|---|---|
| Map | Schmitt et al. (Fig. 1, 3; project knowledge base); Zhao et al. 2024, doi:10.1016/j.compbiomed.2024.109105 (abstract only) | the witness interpretation guide (docs/witness_interpretation.md secs. 4-7), witness_usage.md sec. 10 |
| Discrepancy test | Schmitt et al. sec. 3.4, Fig. 8a | hpc/npe_misspec.py (mmd2_multiscale, bandwidth_grid, _pvalue, _one_gate), SBI_PIPELINE.md sec. 9; the witness guide |
| Effective rank | Schmitt et al. Fig. 8b | hpc/gate_data.py effective_rank; the witness guide sec. 8; own reasoning: one culture's windows have a lower rank |
| Path in time | none | own reasoning (the whole panel); the deck pack sec. D (replicate consistency) |
| Nearest simulations | none | own reasoning (the whole panel) |
| Witness | Gretton et al. 2012 (as cited by Schmitt et al.) | the witness guide; hpc/npe_misspec.py witness_function, witness_maps; hpc/witness_run.py |
| Null-referenced map | none | the witness guide; hpc/npe_misspec.py witness_null_map; own reasoning: simulation-dense cells with tens of windows can be sampling |

## Uniformity (D-246, kit step 2a)

- U1: every step has `short` (Projections, Discrepancy test, Witness, Null map, Neighbours); U7: step names without an
  article, the panel and its step share the name.
- U2: the frame carries the kit's commit; regenerate after every kit change.
- U4: the recordings (culture_01, culture_02 of the batch DIV21), the model file and the model come from the kit's
  `illustrative_project.json` and `placeholder_model.json`; the chooser is grouped by batch.
- U6: the top bar holds only the layout's own static items ("conditional on the encoder", the checkpoint); the
  model's name, "Viewer" and the "Layouts" menu are the kit's (the former link to Posteriors is gone).
- U7: every number through `kit.fmt` (percentages with one decimal, time spans with two, the true minus).
- U8: every numeric parameter is `int` / `float` with `range` and `options`; the perplexity accepts only 10 to 50 in
  steps of 10 (`stepOnly`: the data hold t-SNE at those five).
- U9 / U10: colours by role: the chosen recording in `chosen`, the two recordings together in their identity colours,
  everything simulated (the density, the null, the reference curve, the nearest simulations) in `simulations`, flagged
  windows in `flagged`.
- U12: the map's tool "Windows and their nearest simulations" uses the icon `neighbours`.
- U13: the first preset is "Overview" (test, map, path); the path's navigator is full (the layout plays the recording).

## Provenance of the parameter explanations (`params[].explain`, `cards[].explain`)

| Parameter | Plain and formal texts rest on |
|---|---|
| `perplexity` | t-SNE's definition of perplexity (van der Maaten and Hinton 2008, JMLR 9; no DOI) as implemented by scikit-learn; the plain sentence is own reasoning |
| `trust_k` | the trustworthiness formula of `sklearn.manifold.trustworthiness` (Venna and Kaski; cited by scikit-learn, not read here); plain: own reasoning |
| `factors` | the pipeline's gate, `hpc/npe_misspec.py` `bandwidth_grid`, `mmd2_multiscale` (the kernel two-sample test of Gretton et al. 2012, JMLR 13; no DOI) |
| `n_ref`, `n_null`, `alpha` | the pipeline's gate, `hpc/npe_misspec.py` `_pvalue`, `_one_gate`, and SBI_PIPELINE.md sec. 9; the binomial comparison is this layout's (emb_layout.js testVerdict) |
| `grid`, `B`, `level` | the project's witness guide (docs/witness_interpretation.md) and `hpc/npe_misspec.py` `witness_maps`, `witness_null_map`; the 6 % margin is this layout's |
| `k_nn` | own reasoning (the panel has no source; emb_layout.js computeNbrs) |
| card "Map" | the map panel's own definitions (see above); own reasoning for the plain text |
