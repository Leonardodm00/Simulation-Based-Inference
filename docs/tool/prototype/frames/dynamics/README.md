# The Neuronal dynamics layout (`Dynamics.dc.html`)

Contract V13 (D-240), on the kit (`../shared/kit/`, GD0 to GD11, and its additions of 2026-12-02 (2)). The population's
activity of the planted recordings the Processing layout lists (`culture_01`, `culture_03`; the kit's recording chooser) as a path in the space of its principal components: the trajectories in 1D,
2D or 3D, its playback beside the spikes, the eigenvalues' decay, the loadings over the probe, the components in time.
Reached from Processing (its top bar and Analysis card, V12.2); its top bar links back to Processing.

| File | What it is |
|---|---|
| `dyn_dump.js` | Writes `dyn_raw_<name>.json`: `culture_01` and `culture_03` from `../prep/prep_core.js` (Processing's seed), its subregions (`../processing/proc_core.js` partitionWith at the defaults), its windows (W = 256 bins of 0.02 s), each electrode's bursts (Processing's MaxInterval, `../shared/bursts.md`). Nothing invented. |
| `dyn_data.py` | Writes `dyn_data.json` (the frame's data: trains, probe, subregions, windows, each electrode's bursts, the navigator's activity; the recording's bursts at 5 % for the check) and `dyn_ref.json` (the two steps computed with numpy / scipy for six configurations over the two recordings: `scipy.ndimage.gaussian_filter1d`, `numpy.linalg.svd`; the recording's bursts at four shares). No random draw. A `dyn_data.json` made before 2026-12-23 has no `electrode_bursts`: run it again before `gen_dyn.py`. |
| `dyn_layout.js` | The layout object (`kitLayout`), the forms it reads (its head) and, between the markers `@illustrative` and `@end`, the frame's own computations (`dynCore`: the rates, the PCA by the Jacobi method on the E x E covariance). |
| `gen_dyn.py` | The generator: `page_data()` puts `dyn_data.json` in the form the layout reads, then `kit_build.build`. |
| `dynamics.tours.json` | The tutorials (a first run; leaving electrodes out; playback; the cluster); the same file is `../tours/dynamics.tours.json`. |
| `dyn_check.js` | The node check: `kit_check.js` `all(F)`, then A the data are Processing's, B the frame's steps against numpy (1e-8), C an independent recomputation (power iteration) against numpy (1e-7), D the rules of V13, E drawing apart from data, F the two views and the kit's `views`, `host`, `pageNeeds`, `pageFaults`. |
| `render/make_scenarios.py` | The render scenarios: `sc_<layer>.json` (each layer, both views, three sizes), `sc_light.json`, `sc_walk.json` (the layout's own pictures) and `sc_tours.json`. |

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

## Two views (2026-12-29; D-327 to D-330, SPEC wave V, block V1)

- Stages: `rates` (step `rates`; its results open on the preset `rates`: Activity alone, whose tool opens the probe) and `pca`, "Trajectories" (step `pca`; `overview`).
- Leaving electrodes out: "Leave out the selected" and "Whole probe" under Activity and Loadings and in the probe picker, beside "Use for
  the computation"; each declares `sets: 'electrodes'`. The parameter lists the electrodes that are IN, so leaving some out writes the
  others that were in; at least two stay. Nothing is computed until the rates run again. The other nine parameters are set in Settings only.
- An empty `dynamics.electrodes` reads "every active electrode" (`empty`). Activity has the time navigator only where no other panel shown
  has it (`nav: 'alone'`: the preset `rates`); the card Playback stands only beside its panel (`cards[].panel`).
- While "To the recording's end" is on, "Span end" does not apply (`params[].off`): its row, and Computed with, say "the recording's end".
- No parameter, key or default changed.

## Drawing apart from data (SPEC, blocks 98 to 102, section 0: C1, C2, C6)

The application's page is this layout file without what stands between `// @illustrative` and `// @end` (whole lines;
`sbitool/web/pages/src/build_pages.py` cuts them). Three blocks are marked: `dynCore`; what the frame says of its own
recordings and computation (their seed, two sentences "in this recording", the Jacobi method); the steps' `compute`.
Everything else reads one form per step and per recording, written at the head of `dyn_layout.js`, where it draws:

- `kit.data.rec[<recording>]`, from `gen_dyn.py` here and from the adapter in the application; `kit.data.planted`
  is the frame's alone and is read only in a marked block.
- `S.results.rates` and `S.results.pca`. The rates carry the recording's `bursts`; before a run there are none. `X` and
  `sweeps` are extra fields of the frame's values, for its PCA and `dyn_check.js`; nothing drawn reads them.
- `digest` names a result: the view's `key` and the pieces of the path kept between two drawings use it.

A missing value: `READS` lists what each panel reads, and the kit asks the panel's `pending` (K-b) before anything of its
own. If a field is missing, if the PCA was made from other rates than those shown, or if a picture asks for a component
that was not kept, the panel is empty and its picture says why. `dyn_check.js` E removes the marked blocks, then every
field in turn.
`subject_options` and `order` are read once, when the layout is built.

## Commit B (2026-12-23): the frame follows its engine (`sbitool/dyn_engine.py`, `dynamics.py`)

Visible in the frame:
1. The recording's bursts come with the step Smoothed rates: before it no marks on the navigator, no shading, no legend
   entry in Activity [built on a default: the user's question U3].
2. A tenth parameter, "Electrodes in a burst at once" (5 %, `dynamics.network_bursts.min_fraction`), on Trajectories and
   Activity, in Settings, the configuration and the job [U3].
3. No model: the note about parameter names leaves the Configuration page (K-h).
4. Fewer than two electrodes with activity, or fewer than the components asked for: no PCA, the pictures say why (and
   since the follow-up below the step is failed).
5. A 2D or 3D picture of fewer components than its axes says so (it was drawn with undefined coordinates).
6. Texts: the engine's functions and record keys instead of the frame's; "of the q components"; active means analysed in
   Processing (both rate thresholds, the exclusion by hand); the points are the bursts' means only.
7. The line of a span that ends before it starts.
Not visible: Problem ids `"<name>:<key>"`; Loadings on a probe that is not square, or without a known pitch.
Not done: the open upper end of the span's two rows (`[0, null]`, `[1, null]`): `kit_check.js` D-243.2 refuses an open end
in a frame without a host. The application takes the row's range from the server.

## After commit B (2026-12-23): a refused PCA, the raster kept

- A PCA that the engine refuses (`refusal()`: fewer than two electrodes with activity, more components than there are) is
  a FAILED step: the rates stand, the stepper says "1 of 2". The kit fails a step whose `run` rejects with
  `{name, line, what}` (kit README (11)); in the frame the PCA has a `run` only when it would be refused, so that every
  other run is simulated as before. The panels say why in their picture (`pending`), in the application too.
- The raster is kept (`keptPicture`): drawn once on a canvas of its own and put on the panel's pixel for pixel, the
  playback cursor over it. It is made anew when the recording's spikes, places or windows, the rates' digest, the
  electrodes chosen, the span shown, the selection, the size, the scale, the palette or the fonts change.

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
  empty (the default, as the kit requires) means every active electrode (those Processing analyses; in the frame's
  recordings a mean rate >= 0.1 Hz). The probe tool (on the path, the activity and the loadings) opens the kit's picker:
  the probe with click and rectangle selection, All / Clear / Invert, "Leave out the selected", "Use for the computation", Whole probe, and the
  Regions list (Processing's nine subregions). The kit stores the ids as strings. D-244 point 6: the picker is
  Processing's (its drawing, actions and popovers matched: 212 / 176 px), now the kit's component `kit_probe.js` (kit 7cf31e2):
  the layout only declares `probe` (electrodes, regions S1-S9, status, kinds, its two actions, count, the three
  panels) in the block "THE PROBE PICKER" of `dyn_layout.js`; the selection is the kit's one selection, so
  the pickers of Activity, Trajectories and Loadings, and Loadings' own probe (click and rectangle), are one state.
- D-244 point 2: the windows have no points in the views; they stay navigator marks, a selected one highlighting its
  stretch. The bursts keep theirs.
- D-243 point 3: each view's camera is the kit's per panel; the check moves Trajectories and Playback in 1D, 2D and 3D
  and asserts the other unchanged. Nothing was shared in the layout or in the kit.
- At the defaults nothing is flagged: the Trajectories' status says, as information, how much of the variance the
  shown axes hold and how many components reach the chosen fraction (until 2026-12-02 it was a flag when the 3 axes
  held less than `variance_fraction`: 77.8 % < 80 % on culture_01).
- The recordings: the kit's chooser (`topbar.subject`) with Processing's two; every content function of the layout
  object takes the recording from the state it is given (`S.subject`).
- The span: `span_start` (0 s), `span_to_end` (on: the span ends at the recording's end, valid for every recording)
  and `span_end` (used only with `span_to_end` off; never past the recording); the step refuses less than 1 s.
- Activity `feeds` the rates step: its raster is drawn from the trains before any run; the population rate is offered
  once the rates have run (the option disabled with its reason before).
- The loadings panel lists its parameters as standardise, electrodes: the kit's GD4 check changes a panel's FIRST
  parameter and reads its `range`, which an `ids` parameter has not.
- The recording's bursts (the navigator's marks and the highlighted stretches) join the electrodes' MaxInterval bursts:
  an interval in which at least a share of the active electrodes (`burst_min_fraction`, 5 %: 6 of 120) are inside one of
  their own bursts at once. This rule is the tool's own; on `culture_01` it gives one burst per planted burst (9).
- Playback speed: the kit plays the navigator's window in 8 s; it has no speed control, so the speed is set by the
  window's length only.
- The Trajectories panel (id `path`; D-244 renamed it) shows the moving marker as a point (id `now`), not as the kit's path marker: the highlighted stretches
  are extra paths, and in 1D the kit draws a marker line for every path, so the panel passes no playback time to its
  view. The playback panel uses the kit's marker and tail on one path (the navigator's window).
- The Jacobi method converges in about 10 sweeps for E = 120 (a few hundred ms in a browser).
- Configuration keys (all proposed; the pipeline's `hpc/pipeline/config.py` has no dynamics section): see the report.

## Provenance not shown in the frame (D-243 point 4)

The kit shows only literature in an information panel's Sources (here: Cunningham and Yu 2014, Nat Neurosci,
doi:10.1038/nn.3776, read in its abstract only). The rest of what the panels say rests on:
- the pipeline's documents: the bursts of each electrode are Processing's MaxInterval detector
  (`../shared/bursts.md`); the trains, subregions and windows are Processing's (`../prep/prep_core.js`,
  `../processing/proc_core.js`);
- this frame's own reasoning: the rule that joins the electrodes' bursts into the recording's bursts (at least a
  share of the active electrodes in a burst at once); every "How to read it" text (excursions, loops, blobs, drifts; the decay's
  few components, flat decay and floor; the loadings' signs and mixing; the lead or lag the smoothing causes in
  playback; what each picture cannot tell).

## The parameters' explanations (`params[].explain`, `cards[].explain`; D-246 U13)

Every parameter and the Playback card carry a plain explanation and a formal definition. Sources: the definitions of
the binning and of the Gaussian smoothing follow `scipy.ndimage.gaussian_filter1d` as Processing ports it
(`../prep/prep_core.js` smooth(); pipeline documents); PCA, the scores, the eigenvalues and the cumulative fraction
follow the approach of Cunningham and Yu 2014 (doi:10.1038/nn.3776, abstract only) in their standard form; the active
electrodes' rule is Processing's partition (Sbi-extractor partition_subregions, pipeline documents). The plain sentences
(what a parameter does to the result) are this frame's own reasoning.
