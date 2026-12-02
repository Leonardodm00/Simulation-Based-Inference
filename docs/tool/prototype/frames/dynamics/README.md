# The Neuronal dynamics layout (`Dynamics.dc.html`)

Contract V13 (D-240), on the kit (`../shared/kit/`, GD0 to GD11, and its additions of 2026-12-02 (2)). The population's
activity of the planted recordings the Processing layout lists (`culture_01`, `culture_03`; the kit's recording chooser) as a path in the space of its principal components: the path in 1D,
2D or 3D, its playback beside the spikes, the eigenvalues' decay, the loadings over the probe, the components in time.
Reached from Processing (its top bar and Analysis card, V12.2); its top bar links back to Processing.

| File | What it is |
|---|---|
| `dyn_dump.js` | Writes `dyn_raw_<name>.json`: `culture_01` and `culture_03` from `../prep/prep_core.js` (Processing's seed), its subregions (`../processing/proc_core.js` partitionWith at the defaults), its windows (W = 256 bins of 0.02 s), each electrode's bursts (Processing's MaxInterval, `../shared/bursts.md`). Nothing invented. |
| `dyn_data.py` | Writes `dyn_data.json` (the frame's data: trains, probe, subregions, windows, the recording's bursts, the navigator's activity, the placeholder model) and `dyn_ref.json` (the two steps computed with numpy / scipy for six configurations over the two recordings: `scipy.ndimage.gaussian_filter1d`, `numpy.linalg.svd`). No random draw. |
| `dyn_layout.js` | The layout object (`kitLayout`) and its computations (`dynCore`: the rates, the PCA by the Jacobi method on the E x E covariance). |
| `gen_dyn.py` | The generator (calls `kit_build.build`). |
| `dynamics.tours.json` | The tutorials (a first run; playback). |
| `dyn_check.js` | The node check: `kit_check.js` `all(F)`, then A the data are Processing's, B the frame's steps against numpy (1e-8), C an independent recomputation (power iteration) against numpy (1e-7), D the rules of V13. |
| `render/make_scenarios.py` | The render scenarios: `sc_walk.json` (the layout's interactions) and `sc_<layer>.json` (each layer at three sizes). |

## Regenerate, check, render

```sh
cd docs/tool/prototype/frames/dynamics
node dyn_dump.js                                   # /home/claude/work/frames_d232/dyn/data/dyn_raw_<name>.json
flock /tmp/heavy.lock python3 dyn_data.py          # dyn_data.json, dyn_ref.json
python3 gen_dyn.py                                 # /home/claude/work/frames_d232/dyn/Dynamics.dc.html
flock /tmp/heavy.lock node dyn_check.js            # ends with ALL PASS n of n checks
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
flock /tmp/heavy.lock node render.js <this folder>/render/sc_walk.json --out <out>/walk
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <this folder>/render/sc_$L.json --out <out>/$L; done
```

## The method (stated in the panels' information)

x_e(t): counts of electrode e in bins of width dt over the span [t0, t0 + K dt), K = floor(L / dt), smoothed by a
Gaussian of width sigma (scipy's `gaussian_filter1d` rule: radius int(4 sigma / dt + 0.5) bins, mode reflect; the same
rule as Processing's `prep_core.js` `smooth()`), divided by dt [Hz]. X: the T x E matrix, columns centred (and divided
by their standard deviation, ddof 1, when standardised); electrodes with no variance over the span are left out. PCA:
X = U S V^T; scores y_k(t) = (U S)_{tk}; lambda_k = S_kk^2 / (T - 1); F_k the cumulative fraction; k* = min{k : F_k >= f}.
Sign: the loading of largest absolute value of each component positive. Source of the approach: Cunningham and Yu 2014,
doi:10.1038/nn.3776 (abstract only); the rest is own reasoning.

## Choices and limits

- The electrodes: the parameter `dynamics.electrodes` (the kit's `ids` kind) lists the probe's electrode indices;
  empty (the default, as the kit requires) means every active electrode (mean rate >= 0.1 Hz over the recording,
  Processing's partition rule). The probe tool (on the path, the activity and the loadings) opens the kit's picker:
  the probe with click and rectangle selection, All / Clear / Invert, Whole probe, "Use for the computation", and the
  Regions list (Processing's nine subregions and the active electrodes in none). The kit stores the ids as strings.
- The recordings: the kit's chooser (`topbar.subject`) with Processing's two; every content function of the layout
  object is called through `use()`, which points the layout's data at the subject in its arguments.
- The span: `span_start` and `span_end` (default 300 s: the recording's end); the step refuses less than 1 s.
- Activity `feeds` the rates step: its raster is drawn from the trains before any run; the population rate is offered
  once the rates have run (the option disabled with its reason before).
- The loadings panel lists its parameters as standardise, electrodes: the kit's GD4 check changes a panel's FIRST
  parameter and reads its `range`, which an `ids` parameter has not.
- The recording's bursts (the navigator's marks and the highlighted stretches) join the electrodes' MaxInterval bursts:
  an interval in which at least 5 % of the active electrodes (6 of 120) are inside one of their own bursts at once.
  This rule is the frame's own; on `culture_01` it gives one burst per planted burst (9).
- Playback speed: the kit plays the navigator's window in 8 s; it has no speed control, so the speed is set by the
  window's length only.
- The path panel shows the moving marker as a point (id `now`), not as the kit's path marker: the highlighted stretches
  are extra paths, and in 1D the kit draws a marker line for every path, so the panel passes no playback time to its
  view. The playback panel uses the kit's marker and tail on one path (the navigator's window).
- The Jacobi method converges in about 10 sweeps for E = 120 (a few hundred ms in a browser).
- Configuration keys (all proposed; the pipeline's `hpc/pipeline/config.py` has no dynamics section): see the report.
