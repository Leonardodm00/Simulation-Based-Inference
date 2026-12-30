# The Embeddings layout (`Embeddings.dc.html`), on the kit

Where a recording's windows sit in the cloud of simulated embeddings the networks were trained on, how far each picture
can be trusted, and the test that turns "looks different" into a p-value (contract V15 with GD0 to GD11; what it shows is
section 3 of `docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md`). The layout is one object for the shared kit
(`../shared/kit/`, its README is the interface): panels, parameters, run steps, presets, the time navigator's data. The
shell, the panels' heads, the popovers, the Settings board, the Configuration page, the n-dimensional view and the colours are
the kit's.

The data are ILLUSTRATIVE: made by the seeded script `emb_data.py` (no simulator, encoder or recording).

| File | What it is |
|---|---|
| `emb_data.py` | The seeded script (seed 20261201): the embeddings (d = 32; 800 held-out simulations; `culture_01`, 4 subregions x 10 windows, the open recording; `culture_02`, 3 x 6: its partition's first subregion is discarded and one electrode left out), for each recording with the simulations alone the projections (PCA, the contrast axes, t-SNE at perplexity 10, 20, 30, 40, 50 (the parameter accepts only these: `stepOnly`)) and the other recording on the linear axes, the witness's own plane, the model read from the kit's shared `placeholder_model.json` (23 parameters, GD11), for four examples; and the REFERENCE of every number at the default parameters, computed in Python. `--pipeline` compares that reference with the pipeline's own functions (relative 1e-9). Writes `data/emb_data.json` and `data/emb_ref.json` under the output folder. |
| `emb_layout.js` | `kitLayout(kit)`: seven panels (Map, Discrepancy test, Effective rank, Path in time, Nearest simulations, Witness, Null-referenced map), ten parameters under `embeddings.*`, five run steps; in marked blocks the illustrative computations, with the pipeline's estimators. |
| `gen_emb.py` | Calls `kit_build.build` and writes `Embeddings.dc.html`. |
| `make_tours.py` | Writes `embeddings.tours.json`, `embeddings.md` and their copies in `../tours/`; with `--page` the application's tours instead (`sbitool/web/pages/src/embeddings/tours.json`). |
| `emb_check.js` | The kit's check (`K.all`), then every number of the five steps in the four examples against the Python reference, V15's own rules, the drawings without the illustrative data (C), and the two views (D) with the kit's `views`, `host`, `pageNeeds` and `pageFaults`. |
| `render/make_scenarios.py` | The render scenarios: `sc_walk.json`, `sc_<layer>.json`, `sc_colours.json`, `sc_tours.json`. |

## Two views (SPEC, wave V, block V4; 2026-12-29)

**Settings** is the kit's board, **Results** the panels (the kit's README (16) to (18)). Two stages:

| Stage | Steps | "Open the results" leads to |
|---|---|---|
| `load`, Projections | `load` | `space` (Effective rank, Map in 3D) |
| `cmp`, Comparison | `test`, `witness`, `nullmap`, `nbrs` | `witness` (Witness, Null-referenced map) |

- `space`, `witness` and the panel Effective rank had a lowest layer; they are now in every layer, because a stage leads to them.
- Each step has `icon`, `about` and `brief`, each parameter `short` (`BOARD` and `SHORT` in `emb_layout.js`).
- No stage has a `guide`: nothing has to be done on the pictures before going on. No tool declares `sets`: nothing is discarded here.
- The parameters, their keys and their defaults are unchanged.

## What Processing has set aside (SPEC, block V4b; 2026-12-30)

- A subregion is named and coloured by its index in the recording's partition BEFORE any removal (`win[].c`, the engine's `subregion`;
  colour `S.C.subregion(c + 1)`, as in Posteriors): with S1 discarded the others are S2, S3 and S4 everywhere (path, map, list, navigator).
- The value of `load` holds three lists of electrodes: `centres` (the centre of each subregion that is left, in the order of the indices),
  `dropped` (the centres of those discarded) and `excluded` (the electrodes left out). The data file holds them, and `subregion` per window,
  under these names (`meta.recs`).
- The card "Map", which stands beside every preset, opens with the row "Windows: 3 of 4 subregions, 1 electrode left out"; the row is not
  there when nothing is set aside. Which subregion was discarded stands in the information of Map and of Path in time.
- Both are set in Processing: there is no control here, and no link, because the kit has no 'Change in Processing'.
- "Subregion" of the path: where the one chosen is not in the recording shown, the first that is left stands in for it, in the list too.
- `culture_01` is whole; `culture_02` has its first subregion discarded and one electrode left out.

## The drawings and the illustrative data (SPEC, blocks 98 to 102, C1 to C8; commit A of block 102, 2026-12-22)

`emb_layout.js` holds two things that are now apart, and no pixel changed when they were separated:

- **the layout and its drawings**, which read only the results of the steps (`S.results[step]`), the state (`S.ran`, `S.view`,
  `S.sel`, `S.params`) and the fields of `kit.data` named in the file's head, each at the moment it draws. One form per step:
  the head of the file lists every field;
- **the illustrative data**, between the lines `// @illustrative` and `// @end`: the generators `SIMS[step]`, the picture
  before the run (`REST`), the second recording (`OTHER`), the example switch with its tours' actions, and the sentences that
  are true of the frame only (`SAY`). The application's build cuts the four blocks (`sbitool/web/pages/src/build_pages.py`),
  and the server's records take their place through an adapter.

**The two forms of the test.** The value names them `pOneGroup` (the recording as ONE group, the median of its windows' p: the
engine's `p_one`) and `pSubregionGroups` (its subregions as groups: the engine's `p_group`), and the verdict is the field
`discrepant`: no drawing compares a p with the level. On the well specified example the second form gives 0.002 while the first
gives 0.80: the subregions of one culture are not independent, which the second form takes them to be.

A missing value never becomes a number. `WANTS` lists what each panel cannot be drawn without; when one is absent, null or
NaN the picture is empty with "Nothing to draw: missing or not defined: ...", the status and the information say the same, and
the legend is empty; before "Embeddings and projections" has run, where no illustrative data exist, they say which step to
run. The kit's `pending` (K-b) puts the reason in the picture. A single statistic that does not exist reads "not
defined"; neighbours without parameters keep their distances, and the lower half says that the parameters are missing.
`emb_check.js` (C) cuts the blocks as the build does and checks: no generator and no name of the frame's data is left; given
the values alone, every panel draws, says and lists exactly what the frame does; without a value every panel is empty with
its reason; each value taken away in turn (null, then NaN) gives no exception and no number made up.

The views' cache keys hold the values' `digest` and the window whose nearest simulations are shown, so neither a run with other
settings nor another window reads an older range or curve.
The ids of the two advices are
`"<name>:<configuration key>"`, so that their `why` and fixes attach to the engine's.

## Commit B of block 102 (2026-12-23): the frame follows its engine (`sbitool/embeddings.py`)

One visible change per line; [default]: built on the first option of a question the user has not answered.

- The recordings have subregions (4 x 10 and 4 x 6 windows [corrected 2026-12-30: 3 x 6, see 'What Processing has set aside']; 51.2 and 30.72 s): names "window 3 of S2", the strip's height the largest
  distance over the subregions at each time.
- Each recording is projected with the simulations alone.
- The kernel's bandwidths are multiples of the median distance among the reference embeddings alone (they pooled every row).
- [U13] The Discrepancy test's verdict is the engine's, from the recording as one group; "support failure" is gone; the share of
  flagged windows stands beside the share a calibrated check flags; a pass "is weak evidence"; from Expert, one line gives the second
  form.
- [U14] The map opens with this recording alone; "Another recording" from a list in the view options and on the card "Map".
- [U15] The path is one line per subregion, the first at rest.
- [U16] The witness and the null map: their own plane, 1D and 2D, nothing before their steps; the grid covers the 0.5 % to 99.5 %
  quantile range plus 6 %.
- The null map: status ok with both counts of cells and why no verdict is read; the "point level" sentence is gone.
- "Collapsed" below an effective rank of 1.5 (it was 2), said to be the page's own mark.
- A recording of one window: the simulations' curve alone, with the reason.
- The top bar names "network 1 of 5" instead of the checkpoint's file.
- With the nearest simulations shown, choosing another window gives its own axis range and 1D curve.
- The texts: d dimensions, the records' own key names (Author), the engine's functions, the mathematics as the engine has it.

## Regenerate and check

```sh
cd docs/tool/prototype/frames/embeddings
flock /tmp/heavy.lock python3 emb_data.py   # /home/claude/work/frames_d232/emb/data/ (about three minutes)
python3 make_tours.py
python3 gen_emb.py                          # /home/claude/work/frames_d232/emb/Embeddings.dc.html
flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js   # ends with ALL PASS n of n checks
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
for L in walk guided standard expert author colours tours; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/embeddings/render/sc_$L.json --out <out>/$L; done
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

- The recording is the kit's subject chooser (`topbar.subject`): every step, the windows list and the time axis follow it, and the
  results are kept per recording. `example` holds only the four specification examples.
- The map opens with this recording alone; "Another recording" (a list) draws one more on its axes, on PCA and Contrast. t-SNE
  cannot place new windows, and the map's status says so.
- The map and the path `feed` their steps: before a run they draw the linear projections from the loaded data, in 1, 2 and 3
  dimensions; t-SNE (and colour by flag) are disabled with their reason until the step that makes them has run. The witness and
  the null map wait for their steps: they have the witness's own plane (1D and 2D), on which a window has another place than on
  the map.
- The path is one line for each subregion; the first at rest, "All" or another from the view options.
- The card "Map" (between "Computed with" and View) shows the map's projection, colour and other recording: one value with the map's "more"
  (`kit.setView`, `S.views`).
- The map's tool "list" opens "Windows and their nearest simulations" beside it: the recording's windows (hover lights the
  point, a click selects the window on the map, the path and the navigator), the chosen window's nearest simulations, and
  "Show them on the map".
- The null-referenced map draws the observed witness in units of its family-wise threshold, with the kit's contours at
  -1 and +1 (the thresholds) and its colour bar; no verdict is read from it.
- The fidelity is given first for what is shown (`S.viewState`: the dimension and the axes chosen; the variance they
  hold, or t-SNE's trustworthiness on those axes), then for the first one, two and three axes.
- The view's range covers the witness and null fields, the windows and the simulated density (kit da1cb70).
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
- U6: the top bar holds only the layout's own static items ("conditional on the encoder of network 1 of 5"); the
  model's name, "Viewer" and the "Layouts" menu are the kit's (the former link to Posteriors is gone).
- U7: every number through `kit.fmt` (percentages with one decimal, time spans with two, the true minus).
- U8: every numeric parameter is `int` / `float` with `range` and `options`; the perplexity accepts only 10 to 50 in
  steps of 10 (`stepOnly`: the data hold t-SNE at those five).
- U9 / U10: colours by role: the chosen recording in `chosen`, the two recordings together in their identity colours,
  everything simulated (the density, the null, the reference curve, the nearest simulations) in `simulations`, flagged
  windows in `flagged`.
- U12: the map's tool "Windows and their nearest simulations" uses the icon `neighbours`.
- U13 (of the uniformity list): the first preset is "Overview" (test, map, path); the path's navigator is full (the layout plays the recording).

## Provenance of the parameter explanations (`params[].explain`, `cards[].explain`)

| Parameter | Plain and formal texts rest on |
|---|---|
| `perplexity` | t-SNE's definition of perplexity (van der Maaten and Hinton 2008, JMLR 9; no DOI) as implemented by scikit-learn; the plain sentence is own reasoning |
| `trust_k` | the trustworthiness formula of `sklearn.manifold.trustworthiness` (Venna and Kaski; cited by scikit-learn, not read here); plain: own reasoning |
| `factors` | the pipeline's gate, `hpc/npe_misspec.py` `bandwidth_grid`, `mmd2_multiscale` (the kernel two-sample test of Gretton et al. 2012, JMLR 13; no DOI) |
| `n_ref`, `n_null`, `alpha` | the pipeline's gate, `hpc/npe_misspec.py` `_pvalue`, `_one_gate`, and SBI_PIPELINE.md sec. 9; the band of a calibrated check is `hpc/pipeline/evaluation/ev_rec_metrics.py` `gate_size` |
| `grid`, `B`, `level` | the project's witness guide (docs/witness_interpretation.md) and `hpc/npe_misspec.py` `witness_maps`, `witness_null_map`; the grid's range is `_view_window`'s |
| `k_nn` | own reasoning (the panel has no source); `sbitool/embeddings.py` step nbrs |
| card "Map" | the map panel's own definitions (see above); own reasoning for the plain text |
