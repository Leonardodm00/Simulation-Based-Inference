# The Embeddings layout (`Embeddings.dc.html`)

Where a recording's windows sit in the cloud of simulated embeddings the networks were trained on, how far each picture
can be trusted, and the test that turns "looks different" into a p-value (contract `../shared/CONTRACT.md`, V10 with
V1, V5.4 and V8; what it shows is section 3 of `docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md`). Same family as the
Processing layout (`../processing/`): its CSS classes, the settings menu, the rail and its sheet, the panels' head, the
right menu in stacked cards.

Its data are ILLUSTRATIVE: made by the seeded script `emb_data.py` and labelled "illustrative data" once in the layout
(the status bar). Nothing in them comes from a simulator, an encoder or a recording.

| File | What it is |
|---|---|
| `emb_data.py` | The seeded script (seed 20261201): the arrays (E = 32, 800 held-out simulations, `culture_01` 40 windows and `culture_02` 24 windows of 5.12 s, 23 parameters in prior units) for four examples, and every number the frame draws, with the pipeline's estimators (cited by file and function in its docstring). Writes `emb_data.json` (inlined by the generator) and `emb_raw.json` (the raw arrays, splits and random draws, for the check). |
| `emb_draw.js` | The drawings (Canvas 2-D): map, witness, test, spectrum, pair plots, path, navigator, neighbours. |
| `emb_logic.js` | The component: state, panels, presets, verdicts computed from the numbers, the selection, the navigator, the tours' actions and predicates. |
| `gen_emb.py` | The generator: CSS, markup, the inlined sources. |
| `make_tours.py` | Writes `embeddings.tours.json` (four tours) and `embeddings.md` (the written tutorial). |
| `emb_check.js` | The node check (sections A to K; its header lists them). |
| `render/` | `make_scenarios.py` writes `sc_<layer>.json` (each layer at the three sizes) and `sc_tours.json` (every step of every tour). |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/embeddings
flock /tmp/heavy.lock python3 emb_data.py   # writes /home/claude/work/frames_d232/emb/emb_data.json and emb_raw.json (about a minute)
python3 make_tours.py
python3 gen_emb.py                          # writes /home/claude/work/frames_d232/emb/Embeddings.dc.html
flock /tmp/heavy.lock node --max-old-space-size=3000 emb_check.js
(cd render && python3 make_scenarios.py)
cd /home/claude/work/proto/render
for L in guided standard expert author tours; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/embeddings/render/sc_$L.json --out <out>/$L; done
```

The generated files (`emb_data.json`, `emb_raw.json`, the frame) are not in the repository.

## What the layout shows (the note's section 3, row by row)

| Row of the note | Panel | Availability shown |
|---|---|---|
| The real windows on the cloud of simulated embeddings (PCA, contrast plane, t-SNE) | Map (projection in the Map card and the panel's options; t-SNE from Expert up, marked non-linear) | loaded from the cluster's results |
| Its fidelity with every map | Map's head: the share of variance (linear planes), the trustworthiness at k = 10 (t-SNE); the line under the head says how far to trust it | as the map |
| Pair plots of the leading coordinates | Pair plots (a corner plot of the four leading principal directions) | computed here |
| The discrepancy with its null | Discrepancy test (null histogram, the recording's statistic, the 95 % quantile, the windows' ticks, p, flags) | loaded from the cluster's results |
| The witness and the null-referenced map with its thresholds | Witness (two views; Expert up) | loaded from the cluster's results |
| Effective rank and explained variance, real against simulated | Effective rank | loaded from the cluster's results |
| The windows' path over the recording's time | Path in time, with the compact time navigator; the path can also be drawn on the map | computed here |
| For a chosen window, its nearest simulated neighbours | Nearest simulations (positions and parameters illustrative; traces not available yet) | not available yet |
| Conditional on the encoder | The top bar: "conditional on the encoder members/member_0.safetensors" beside the model file | -- |

The layers: Guided shows the map with its fidelity and the test with its verdict; Standard adds the pair plots, the
effective rank, the path in time and the neighbours; Expert adds t-SNE, the witness and the null-referenced map;
Author adds the arrays' and the code's names (in the panels' information and the Settings page).

## Choices and limits

- The panels and the presets are this layout's own (`shared/panels.json` has none of them).
- The test is the pipeline's gate for one recording (R = 1): each window against the reference simulations, the null
  of single simulated windows, the recording's p the median over its windows; the tool's own per-window gate (the
  members' ranks) is not reproduced.
- The witness and its null map take the open recording as the one group; the bandwidths are the pipeline's grid
  (0.25 to 4 times the median pooled distance), stated in the witness's foot and on the Settings page.
- One member's encoder is shown (member 1 of 5); the others are not offered.
- The parameters of the neighbours are shown by index (1 to 23) in prior units: the names and units are the model
  file's, which these data do not have.
- Explanations of the computation's values (bandwidths, null draws, k, perplexity) are the panels' information: no
  explanation ids exist for them in `shared/explain_ids.json`.
