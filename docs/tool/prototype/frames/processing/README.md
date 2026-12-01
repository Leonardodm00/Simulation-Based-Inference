# The Processing layout (`Processing.dc.html`)

One page in which the data-visualization windows (voltage traces, raster, probe, map, box plots, whole well, smoothed
trace, compliance) are always present and the results of the preprocessing and of the analysis are drawn on them as
overlays (D-232; contract section "The viewer reworked", V1 and V2). It replaces the preprocessing workbench
(`../bench/`) and the data-analysis layout (`../analysis/`), which stay as they are.

| File | What it is |
|---|---|
| `proc_core.js` | The workbench's `bench_core.js`, copied; only `blockPlan` changed (it also returns the stages raw, band-passed, referenced) and `envelope`, `rawEnvelope` added. The check asserts that every other function is the workbench's, character for character. |
| `proc_draw.js` | The workbench's `bench_draw.js` with the overlays (bursts as shaded intervals on their row, spikes as a layer that can be switched off), the traces as a map above 64 electrodes, the subregions' markers. |
| `proc_logic.js` | The workbench's `bench_logic.js` with the settings menu (V1), the right menu (V2.3), the runs, the overlays (V2.2), the stages (V2.4), the selection and the picker (V2.5), the subregions (V2.6), the whole well. |
| `gen_proc.py` | The generator: CSS, markup, the inlined sources. |
| `make_tours.py` | Writes `processing.tours.json` (the tours) and `processing.md` (the written tutorial). |
| `proc_check.js` | The node check (sections A to I). |
| `render/` | The render scenarios: `sc_walk.json` (the scenario of D-232 step by step), `sc_<layer>.json` (every layer at the three sizes). |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/processing
python3 make_tours.py
python3 gen_proc.py                      # writes /home/claude/work/frames_d232/proc/Processing.dc.html
flock /tmp/heavy.lock node --max-old-space-size=3000 proc_check.js
cd /home/claude/work/proto/render        # the render tool (npm install there once)
flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/processing/render/sc_walk.json --out <out>/walk
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <repo>/.../render/sc_$L.json --out <out>/$L; done
```

Read, not written: `/home/claude/work/proto/bench/bench_meta.json` (the Metadata and State pages, written by
`../bench/bench_meta.py` from real SpikeInterface objects) and `/home/claude/work/proto/bench/bench_ref.json` (the
workbench's references, written by `../bench/bench_dump.js` and `../bench/bench_ref.py`). Neither is in the repository.

## What the page computes

Nothing the two layouts did not compute: the workbench's chain (band-pass of order 2, the median reference per probe
row, SpikeInterface's detection, ported and checked), its statistics and bursts (`statsOf`, MaxInterval), its maps,
box plots, histogram and density. The recordings are the workbench's: `culture_01` (voltage, 30 s) and `culture_03`
(spike trains, 24 s), from the planted trains of `../prep/prep_core.js` (the same seeds as the analysis layout's
`culture_01` and `culture_02`). The analysis layout's voltage files (built with SpikeInterface) are not carried over:
here, as in the workbench, the voltage is synthesised in the page from the planted trains.

## Choices and limits (see also the build report)

- The raster and the traces are one window with a switch (D-223 V2), so it carries one probe button whose id follows
  the view: `pick-raster` on the raster, `pick-traces` on the traces. One selection serves the page: the picker, the
  probe window and the expanded view's probe set it with the same gestures.
- The stages are those the chain produces, in its order: raw, band-passed ("Filtered"), referenced. No layout computes
  a whitening, so none is offered (the contract's V2.4 names it; V2.7 forbids computing anything new).
- The subregions' hues: the palette's two secondary hues and its accent, in turn; the shape alone tells the nine apart.
- Before the preprocessing is run, the traces shown as a map (more than 64 electrodes) use SpikeInterface's default
  colour range of +-200 uV: the noise levels that set the tool's range come with the detection.
- While a page of the rail is open, the right menu stands as its strip.
- Not built here: the analysis layout's ISI distribution, its list of bursts and its one-electrode spike train, and its
  voltage files built through SpikeInterface (the voltage is synthesised in the page, as in the workbench).
