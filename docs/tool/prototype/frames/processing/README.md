# The Processing layout (`Processing.dc.html`), on the shared kit

The data-visualization windows of the recording (probe, raster and traces, smoothed trace, map, statistics, whole
well, compliance), with the preprocessing and the analyses as the run's steps whose results are drawn on them
(contract V12 with GD0 to GD11; V2, V5, V8 where GD does not change them). The shell, the heads, the popovers'
frames, the Run card and panel, the navigator, the colours and the Configuration page are the kit's
(`../shared/kit/README.md`); this folder holds only the layout's content.

| File | What it is |
|---|---|
| `proc_layout.js` | The layout: `kitLayout(kit)` returns the panels, the parameters with their configuration keys, the eight steps with their computations, the presets, the tools and popovers (picker, regions), the two views' stages, the problems, the job, the information texts. |
| `proc_core.js` | The workbench's `bench_core.js` (band-pass, reference, noise levels, statistics, bursts, box plots, histograms, the map's interpolation), unchanged but for `blockPlan` and the envelopes; inlined before the layout. |
| `proc_data.py` | Writes `<out>/data/proc_data.json`: the two recordings (seeds, lengths, kinds), the defaults, the illustrative bank's sidecar, the metadata read from `bench_meta.json`. |
| `gen_proc.py` | Calls `kit_build.build` with `prep/prep_core.js` (a copy whose comment's two braces are replaced), `proc_core.js` and `proc_layout.js`. |
| `proc_check.js` | `kit_check.js`'s `all(F)` first, then the cores against their references, the panels against the cores, and the drawings against the data they read (below). |
| `processing.tours.json` | The tours (the format of `shared/tour_rt.js`). |
| `region_colors.json`, `make_regions.js` | The nine colours of V5.1 (read by the kit as the base of its colour sets). |
| `render/make_scenarios.py` | Writes `sc_walk.json`, `sc_<layer>.json` (both views), `sc_freeze.json` (the tours), `sc_follow.json` and `sc_palettes.json`. |

## The two views (block 106, D-327 to D-329)

Settings, then Results (`../shared/kit/README.md` (16)). Two stages: Preprocessing (Filtering, Referencing, Detection, Subregions and windows; its results
in the preset "Preprocessing check": Probe, Raster and traces, Subregions and windows) and Analysis (Map, Bursts, Statistics, Histograms; "Activity").

What is left out is left out on the pictures, after the preprocessing. Both lists are of THIS recording (block E1, block 107e), each a setting of the step
Subregions and windows and `per: 'subject'` for the kit:

| Setting | Key | Tools in Results | What the next run does |
|---|---|---|---|
| `excluded_here`, "Electrodes left out" (electrode ids) | `processing.excluded_electrodes_by_recording` | Probe: "Leave out the selected" (`tool-probe-exclude`), "Take back all electrodes" (`tool-probe-unexclude`); Subregions and windows: "Leave out its electrodes" (`tool-trace-exclude-region`) | forms the subregions again from the electrodes that are left: their number stays `n_subsets` |
| `dropped_here`, "Subregions discarded" (centre electrodes) | `processing.excluded_subregions_by_recording` | Subregions and windows: "Discard this subregion" (`tool-trace-drop-region`), "Take it back" (`tool-trace-take-back`) | forms the same subregions and cuts no windows from those discarded; no other takes their place |

The project's one list, `processing.excluded_electrodes`, which the engine unites with the recording's, has no control here. The probe's cells are the
electrodes' mean firing rates over the whole recording, MFR_e = N_e / T_rec [Hz] (from Detection on).

**A discarded subregion** keeps its number and its colour, and so do the others. It has no line, no name in the legend and no window; on the probe its electrodes
are faint with an outline of their own, and in Regions it reads "discarded", where it is chosen to be taken back. Its electrodes stay analysed: the map, the
bursts and the statistics hold them. The panels say how many are kept ("8 of 9 kept"). The record gives the members of the subregions kept and only the
centres of the others, so `formedOf` finds a discarded one's place and electrodes by the partition's own rule (centres by rate descending, index ascending; each
with its n_e - 1 nearest unassigned valid electrodes, ties by the lower index); `proc_check.js` (5) compares it with the partition for each of the nine.

**An electrode left out** is the centre of no subregion and a member of none (`sbitool/windows.py` `subregions`, `exclude`). On the two recordings of this frame,
for the electrodes of each of the nine subregions: the other eight stay as they are and a new one is formed; with `n_subsets` one lower the result is exactly
the other eight (checked with the extractor's own `partition_subregions` on these rates, and in `proc_check.js` (5) for S3 of culture_01).

## The data a drawing reads

A drawing, legend, status, count, information text, mark or list reads only `S.results[step]`, `S.ran`, `S.view`, `S.sel`,
`S.time` and `kit.data`, when it is drawn. What generates or stands in for data stands in `proc_layout.js` between the lines
`// @illustrative` and `// @end` (eight blocks); the application's page is the same file without them.

| Value | Form |
|---|---|
| `filt` | `band` ([lo, hi] Hz or null), `order` (null without a band), `given` (spike trains: nothing to filter) |
| `ref` | `operator` ('median', 'average' or null), `by`, `given` |
| `det` | `given`, `fs`, `T`, `ids`, `trains` ({e: sample indices}), `counts`, `thr`, `sweep`, `sweepSamples`, `grid` |
| `win` | `status` ({e: 'ok', 'hand', 'below', 'above'}), `subs` ([{center, members, mean_mfr}], those kept, in the partition's order), `dropped` and `dropAbsent` (centres: discarded; on the list and the centre of none), `none` (electrodes in no subregion kept), `K`, `dt` [s], `W`, `starts` [bins], `traces` (one array of K per subregion kept), `err` |
| `rates` | `per` ({e: {n, rate, cv, meanIsi}}; null: not defined) |
| `bursts` | `per` ({e: [[t0, t1]]} [s]), `stats` ({e: {burstRate, burstFrac, burstCount}}), `total` |
| `stats` | `per` ({statistic: {n, pts: [{e, v}], box}}), `box` null or {q1, med, q3, whislo, whishi, min, max, n, n_fliers}; `other`, `otherName` (the second recording) |
| `hist` | `rule`, `per` ({statistic: {n, counts, edges, w, med, kde: {x, y, h} or null}}, or {n: 0}) |
| every value | `rec`, `digest` (which run it came from: the key of what is cached from it) |
| `kit.data` | `subjects`, `rec`, `activity`, `view`, `compliance`, `metaRows`, `host.live`: the forms are at the head of `kitLayout` |

The layout tells its host which voltage it wants: `kit.data.request.view(S, size)` gives {subject, t0, t1, n_px, electrodes,
stage} (the electrodes shown, the stage after its fallback, the plot's width in columns) or null. The lines, the map, the
scale, the threshold and the spikes' dots read the answer, `voltage(S)`; a spike's dot stands at the least value of its
column. While another answer is awaited the last one stays, under its own axes, and the panel says that it waits.

A value that is missing leaves its panel empty with the reason in the picture's place (`LACKS`, the kit's `pending`: K-b).
`proc_check.js` section (3) makes the page's cut itself and removes `prep_core.js`'s function: no generator is left, every
panel without data gives its reason and draws nothing, and with this frame's values the cut layout makes the frame's canvas
calls, one for one.

## What follows the engine (block 98, commit B)

Each a visible change of the frame; `render/sc_follow.json` shows them.

1. Before Detection the traces are those of the recording's first nine electrodes; the nine most active follow Detection.
2. A pixel column of the voltage covers every 2 ms bucket it touches, and a spike's dot stands at its column's least value
   (before: the buckets that start in the column, and the least value of the spike's own bucket).
3. The detection threshold is drawn, and named in the legend, only while Detection is current.
4. When Filtering or Referencing alone runs again, the spikes stay Detection's own (before: those of the new chain).
5. A dead time under one sample is refused (before: advice).
6. The problems have the engine's names, lines and explanations; the fix for the simulated data is "Use the bank's values",
   for each value that differs.
7. Compliance lists the engine's six names (bin width, window length, electrodes per subregion, smoothing width, the two rate
   thresholds) with its outcomes and sentences; the row on the window's length in seconds is gone; it scrolls.
8. The panels' information names the engine's functions and record fields, and the map's its interpolation and its kernel.
9. No model is named on the Configuration page (`model: null`).

Not visible in this frame's recordings: the probe and the map are as wide as the recording's own electrodes; electrodes without
a regular grid are chosen in the raster; the smoothing needs a known pitch.

## Regenerate and check

```sh
cd docs/tool/prototype/frames/processing
flock /tmp/heavy.lock python3 proc_data.py   # /home/claude/work/frames_d232/proc/data/proc_data.json
python3 gen_proc.py                          # /home/claude/work/frames_d232/proc/Processing.dc.html
flock /tmp/heavy.lock node --max-old-space-size=3000 proc_check.js
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
flock /tmp/heavy.lock node render.js <this folder>/render/sc_walk.json --out <out>/walk
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <this folder>/render/sc_$L.json --out <out>/$L; done
```

Read, not written: `/home/claude/work/proto/bench/bench_meta.json`, `bench_ref.json` (the references of the cores).

## Provenance of the information texts (D-243)

The panels' Sources show literature only: Cotterill et al. 2016 (doi:10.1152/jn.00093.2016) and Gelfman et al. 2018
(doi:10.1371/journal.pcbi.1006506), both read in full for shared/bursts.md. The rest of each text's provenance stays
in `proc_layout.js` (`SRC`, tags `docs` and `own`): the code it follows (texts/SOURCES.md lines for the detection, the
preprocessing, the partition, the pooled trace, the statistics, the box plots, the histograms, the map, the
compliance) and, tagged `own`, the reading guides that are this frame's reasoning.

## The parameters' and card's explanations (U13)

`EXPLAIN` in `proc_layout.js` gives every parameter a plain and a formal text. Those of the preprocessing, detection,
subregion, window and burst parameters and the density factor rest on `texts/explain.json` (sources listed in
`texts/SOURCES.md`: SpikeInterface 0.106 `by_channel.py` and `get_noise_levels`, scipy `gaussian_filter1d` and
`gaussian_kde`, the Sbi-extractor's `partition_subregions`, `sbitool/schema.py`; the burst thresholds on
`shared/bursts.md` after Cotterill et al. 2016, doi:10.1152/jn.00093.2016). The binning rule (`hist_bins`) and the card
"Layers" are this frame's own wording (the rules themselves: numpy.histogram_bin_edges' Sturges, square root and
Freedman-Diaconis).
