# The Processing layout (`Processing.dc.html`), on the shared kit

The data-visualization windows of the recording (probe, raster and traces, smoothed trace, map, statistics, whole
well, compliance), with the preprocessing and the analyses as the run's steps whose results are drawn on them
(contract V12 with GD0 to GD11; V2, V5, V8 where GD does not change them). The shell, the heads, the popovers'
frames, the Run card and panel, the navigator, the colours and the Configuration page are the kit's
(`../shared/kit/README.md`); this folder holds only the layout's content.

| File | What it is |
|---|---|
| `proc_layout.js` | The layout: `kitLayout(kit)` returns the panels, the parameters with their configuration keys, the eight steps with their computations, the presets, the tools and popovers (picker, regions), the problems, the job, the information texts. |
| `proc_core.js` | The workbench's `bench_core.js` (band-pass, reference, noise levels, statistics, bursts, box plots, histograms, the map's interpolation), unchanged but for `blockPlan` and the envelopes; inlined before the layout. |
| `proc_data.py` | Writes `<out>/data/proc_data.json`: the two recordings (seeds, lengths, kinds), the defaults, the illustrative bank's sidecar, the metadata read from `bench_meta.json`. |
| `gen_proc.py` | Calls `kit_build.build` with `prep/prep_core.js` (a copy whose comment's two braces are replaced), `proc_core.js` and `proc_layout.js`. |
| `proc_check.js` | `kit_check.js`'s `all(F)` first, then the cores against their references, the panels against the cores, and the drawings against the data they read (below). |
| `processing.tours.json` | The tours (the format of `shared/tour_rt.js`). |
| `region_colors.json`, `make_regions.js` | The nine colours of V5.1 (read by the kit as the base of its colour sets). |
| `render/make_scenarios.py` | Writes `sc_walk.json` and `sc_<layer>.json`. |

## The data a drawing reads

A drawing, legend, status, count, information text, mark or list reads only `S.results[step]`, `S.ran`, `S.view`, `S.sel`,
`S.time` and `kit.data`, when it is drawn. What generates or stands in for data stands in `proc_layout.js` between the lines
`// @illustrative` and `// @end` (five blocks); the application's page is the same file without them.

| Value | Form |
|---|---|
| `filt` | `band` ([lo, hi] Hz or null), `order` (null without a band), `given` (spike trains: nothing to filter) |
| `ref` | `operator` ('median', 'average' or null), `by`, `given` |
| `det` | `given`, `fs`, `T`, `ids`, `trains` ({e: sample indices}), `counts`, `thr`, `sweep`, `sweepSamples`, `grid` |
| `win` | `status` ({e: 'ok', 'hand', 'below', 'above'}), `subs` ([{center, members, mean_mfr}]), `none`, `K`, `dt` [s], `W`, `starts` [bins], `traces` (one array of K per subregion), `err` |
| `rates` | `per` ({e: {n, rate, cv, meanIsi}}; null: not defined) |
| `bursts` | `per` ({e: [[t0, t1]]} [s]), `stats` ({e: {burstRate, burstFrac, burstCount}}), `total` |
| `stats` | `per` ({statistic: {n, pts: [{e, v}], box}}), `box` null or {q1, med, q3, whislo, whishi, min, max, n, n_fliers}; `other`, `otherName` (the second recording) |
| `hist` | `rule`, `per` ({statistic: {n, counts, edges, w, med, kde: {x, y, h} or null}}, or {n: 0}) |
| every value | `rec`, `digest` (which run it came from: the key of what is cached from it) |
| `kit.data` | `subjects`, `rec`, `activity`, `view`, `compliance`, `metaRows`: the forms are at the head of `kitLayout` and at `columns` |

The voltage comes through one function, `columns(S, ids, a, b, cols, stage)`: the lines, the map, the scale, the threshold and
the spikes' dots read its result. The frame computes an electrode's detection when its spikes are first read.

A value that is missing leaves its panel empty with the reason in its middle (`nothing`). `proc_check.js` section (3) makes the
page's cut itself and removes `prep_core.js`'s function: no generator is left, every panel without data shows its reason and
no number, and with this frame's values the cut layout makes the frame's canvas calls, one for one.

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
