# The Network diagnostics layout (`Diagnostics.dc.html`)

The checks of the two networks of a model, the encoder and the NPE, on simulations held out from training; it needs
only the model (contract V10, D-238 item 4; what it shows is section 1 of `docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md`).
Two groups, NPE and Encoder, each with a verdict computed from the data at its head; the NPE group prints the caution
that every global check is a necessary condition only. Since D-239 the rail's first page, Model, holds what the front
page's Model step held: the model's card, the model file, the table by network (Expert up), the project and the file's
checks with "Check again" (Author); the search's trials are a panel (Expert up).

**Every number in this frame is illustrative data**, written by `diag_data.py` (seeded) and labelled once on the
screen ("Example - illustrative data"). The illustrative model is our own construction, not the pipeline's simulator:
23 parameters in the 0-to-1 scale with a uniform prior, an exact Gaussian posterior in probit coordinates (so the
correct answer is known), an ensemble of 5 networks drawn around it, three examples (well calibrated; overconfident,
every network 0.75 as wide; biased, six parameters shifted by 0.9 posterior sd), two held-out sets of 400 observations
(200 true vectors, two replicates each), 100 draws per observation, an embedding of dimension 32. The diagnostics are
computed by calling the pipeline's own functions (`hpc/npe_diagnostics.py`, `hpc/npe_local.py`,
`hpc/joint/stage3/joint_diagnostics.py`, `hpc/joint/replicate_statistic.py`, read-only from the tool's checkout). The
two seeds were chosen so that the well-calibrated example passes every band (with 95% bands one calibrated set in
twenty fails by chance); the training curves and the search's trials are illustrative shapes anchored on the computed
held-out log-probabilities. The parameters are named theta 1 to theta 23: no source here gives the 23 physical names,
units and ranges (they are in the simulator's registry, not in the repository).

| File | What it is |
|---|---|
| `diag_data.py` | The seeded illustrative data and every number the frame draws (writes `diag_data.json`, embedded, and `diag_raw.json`, the raw data the check recomputes from) |
| `diag_draw.js` | The drawings (Canvas 2-D), one function per diagnostic in its standard form; each returns a record of its axes and numbers |
| `diag_logic.js` | The component: shell (settings menu V1, rail and pages, right menu Checks / View, status bar), groups, panels, verdicts, availability, tours |
| `gen_diag.py` | The generator: CSS (the Processing family's), markup, the inlined sources |
| `make_tours.py` | Writes `diagnostics.tours.json` and `diagnostics.md` (the written tutorial) |
| `diag_check.js` | The node check, sections A to J (its header lists them) |
| `render/make_scenarios.py` | Writes `render/sc_<layer>.json`, the render scenarios (every layer at the three sizes) |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/diagnostics
flock /tmp/heavy.lock python3 diag_data.py          # writes /home/claude/work/frames_d232/diag/diag_data.json, diag_raw.json
python3 make_tours.py
python3 gen_diag.py                                 # writes /home/claude/work/frames_d232/diag/Diagnostics.dc.html
flock /tmp/heavy.lock node --max-old-space-size=2500 diag_check.js
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/diagnostics/render/sc_$L.json --out <out>/$L; done
```

Neither JSON file nor the frame is in the repository.

## Choices and limits

- Availability (V10.2), from the note's last column: "loaded from the cluster's results" for what the pipeline computes
  today; TARP "not available yet" until Compute, then "computed here on illustrative data"; Compute turns the checked
  ones to "computed here". The training curves and the trials come from the run records only and are not recomputed.
- TARP uses random reference points (the pipeline's `tarp` in its random mode, the points given); with them it cannot
  see an estimator that ignores the data, as its "i" says. The pipeline does have a `tarp` function
  (`hpc/npe_diagnostics.py`); the note's "not verified" was kept for the state.
- Local calibration is the k-NN estimate of `npe_local.local_coverage_test` (k = 50) at the most central observation of
  each class; its null test is not run; the panel is tagged experimental.
- The bands: rank histograms, binomial 99%; ECDF curves, simultaneous DKW (95% for coverage and TARP, 99% for SBC);
  the SBC family, Bonferroni over 23 at 95%. The shape of a failed rank test is named by the pipeline's rule.
- The centre scrolls; a canvas draws only the words inside its visible part (the render audit does not clip canvas
  words by a scrolled ancestor). Panels fall to one column when two would be narrower than 330 px; while a page of
  the rail is open the right menu stands as its strip.
- The model's card, file, gate p per network, project path and checks are the old Model window's example values
  (`viewer/gen3.py` at 76e8c0d); "Infers" names this layout's 23 parameters.
