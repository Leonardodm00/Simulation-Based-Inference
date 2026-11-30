# Independent check of the D-221 / D-223 working layouts (Analysis.dc.html, PrepBench.dc.html)

Saved by the orchestrator on 2026-11-30 from the checker's final message: the checker (an agent on Opus that wrote
none of the frames) could not write this file itself. The text below is its report; nothing was added to its
findings. What was done about them is in `frames/shared/CONTRACT.md`, "Round 7", and in the decision log.

Checked: the built files as of 2026-11-30 17:25 (Analysis.dc.html 2 360 468 bytes, PrepBench.dc.html 758 124
bytes). Every test is the checker's own, written from CONTRACT.md (read from Round 6 backwards) and
`shared/bursts.md`; the frames' own checks and reference scripts were neither run nor read. Data were taken from
the built `.dc.html` files; the frames' logic was driven in Node with the checker's own stand-in runtime
(`scripts/lib.js`) and in Chrome with the render harness. Scripts: `scripts/`; scenarios: `scen/`.

## Verdict: FAIL

Every number recomputed agrees with the frames: the largest relative difference is 1.5e-14, and no count, burst
list, colour, geometry or arrangement differs. The FAIL comes from three things: the two linked layouts do not
show the same preprocessing chain (contract C15); they do not show the same recordings (D-218 and C15); rule G8
("no word overlaps anything") fails on several screens a user can reach.

## Findings

### High: a rule of the contract not met

H1. The two layouts do not share one preprocessing chain (C15, R5). The analysis's State page lists "Band-pass
300-3000 Hz, order 2" and "Reference: median per probe row" and its status bar shows "band-pass, reference,
detection". The workbench at its defaults applies neither (`_prop()` gives `bp: null, ref: 'none'`): its State
page lists only "1 File as read -- not filtered" and the tool's own steps, the raster's options say "Signal: no
filter, no reference", its status bar shows only "detection".

H2. Recordings with the same name are different recordings in the two layouts (D-218: "each frame starts from the
same seeded recording"; C15). Both frames call culture_01 seed 20261129, but:

| culture_01 | spikes | analysed | below threshold |
|---|---|---|---|
| Workbench | 4018 | 120 | 24 |
| Analysis | 4176 | 130 | 14 |

Only 22 of the 144 electrodes have the same spike count in both. culture_02 holds spike trains in the workbench
and voltage in the analysis. The workbench's recording path `/home/claude/work/proto/bench/data/` is an empty
folder.

### Medium: a defect a user sees

M1. Box plots that compare two recordings are unreadable in small slots (G8, R3, S1): arrangements top4-strip,
side3-strip and top3-main at 1100 and 1280, and the Lora font at 1100. Statistic names are drawn over recording
names, "n" labels over each other, dots across boxes; 69 `canvas_text_overlap` and 2 `canvas_text_clipped`
findings in the analysis views.

M2. Analysis: the time axis's "s" collides with the first tick when the span does not start at 0 (G8): the axis
reads "s20.0" on the raster and the trace (1280 and 1100).

M3. Workbench: the top bar overflows at 1100 x 760 with the Lora font (G8): 2 high `text_overlap` (the recording
chip against the workflow, the workflow against the link) and 3 medium `leaves_container`. The analysis collapses
its top bar at narrow widths; the workbench does not.

M4. Analysis: the map loses its drawing while the statistics are recomputed (V7): only the electrode outlines
remain and the scale reads "... Hz ...". The workbench keeps its previous drawing.

M5. Workbench: the recording menu does not close with Escape (its `onKey` has no case for it); the analysis's
does.

M6. Analysis: the overlaid trace's right-hand scale shows "0.22" and "0" with no quantity or unit (P3).

### Low

- L1. The workbench's box-plot caption reads "dots below: electrodes"; V6c fixes "... dots: electrodes".
- L2. The workbench labels the option "Windows on the time axis"; V4 names it "Show windows".
- L3. P3 puts the unit at the axis's end; the analysis writes "s" at the start of each time axis, the workbench
  "20 s" at the end.
- L4. The two shells differ where the contract says they are the same: "(Hz)" against "[Hz]"; the trace's axis
  label ("spikes / bin / electrode" against a rotated "spikes per bin per electrode"); raster row labels ("297"
  against "e 297"); statistic names ("CV of the ISIs" against "Variability of the intervals (CV)"); the map's foot
  ordered differently, the workbench's without "N removed"; "My arrangement" disabled in the analysis, hidden
  until first used in the workbench; the State page's headings; grid lines at the time ticks in the workbench,
  none in the analysis.
- L5. The workbench's box plots are a scroller: in Activity at 1440 with Compare on, the 4th statistic is cut
  under the caption.
- L6. Mixed precision in the Bursts list: a duration of 1.745 s shows as "1.75" beside "0.162".
- L7. Only code comments still carry implementation remarks. A scan of every visible text in the 772 screenshots
  found none of the words G2 withdraws, and no progress text while waiting.

Not a defect: deep zooms outside the stored full-resolution window draw blocky columns, reached only by writing
the zoom into the state directly; the frame's own zoom stops at 24 envelope columns there.

## What was recomputed, on how many cases, and the largest differences

### Analysis

| What | Cases | Result |
|---|---|---|
| Per-electrode statistics and burst lists (own detector, also equal to the tool's `by_definition` on every case) | 2592 electrode-cases: 3 recordings x 3 spans x 2 threshold sets; merging matters in 267; 2121 bursts | Largest relative difference 6.3e-16; every burst list identical |
| Electrode status | 3 recordings | 0 mismatches |
| Map: fill, interpolated colour, opacity, smoothed colour, scale ends | 28 cases: none / single / block / corner / whole row / all-but-one removed, x 3 statistics, x 0 and 30 um | Fill and colour 1.5e-14; opacity 0; opacity with smoothing equals opacity without, exactly; the fill never goes past the scale's ends |
| Map as drawn (colour per pixel and per cell) | 2 x 7616 pixels, 2 x 125 cells | RGB differs by at most 1 (rounding); alpha 0; 125 of 125 cell colours |
| Whole well: histogram, quartiles, smoothed curve | 25 | Counts and quartiles exact; curve 6.1e-15 |
| Box plots, including the comparison span (S4) | 56 rows | Quartiles 2e-16; whiskers 2.6e-16; outliers, n and dots identical; dots never overlap boxes (S1) |
| ISI histograms | 18 | Exact; S5 labels correct |
| Raw-trace map cells and line columns | 16 cases | 0 difference |
| Raw-trace colour limit; lines or map at 63 / 64 / 65 / 144 electrodes | -- | Exact; lines up to 64, map from 65 |
| Lines' shared voltage scale (R6b) | 10 rows | Same px per uV on rows of 42.5 to 183 uV; 100 uV bar correct |
| Raw-trace map colours and bursts over the map (S3) | 130 rows | Colours exact; bursts drawn as 370 overlines, no filled bands |
| Pooled trace | 1 | Exact (K = 1500) |

The embedded data against the saved SpikeInterface recording: the voltage envelope within half a quantisation
step; the noise levels equal to `noise_level_mad_raw` and `get_noise_levels` exactly; re-running `detect_peaks`
gives the same spike trains on 144 of 144 channels, for both recordings.

### Workbench

| What | Cases | Result |
|---|---|---|
| Statistics and bursts | 2 recordings x 144 electrodes | Largest relative difference 4e-16; burst lists identical |
| Electrode status | 144 | 0 mismatches |
| Detected peaks | 200 | All at or below -5 x noise; none closer than the exclusion sweep |
| Band-pass against SciPy (Butterworth order 2, `sosfiltfilt`) | 1 electrode | Transfer function 2.2e-16; filtered signal 1.3e-15 |
| Map fields | 6 | At most 1.2e-15 |
| Box plots and comparison span | 28 rows | Exact |
| Windows against the extractor's `windows_of` | 5 windows | Exact; numbering and shading as V4 requires |
| Line scale and threshold lines | 9 rows | Exact |

### Arrangements (both frames)

The wide slots of all 12 arrangements match a recomputation from the width fractions. 1500 random operations per
frame (presets, arrangements, slot picks including unfit ones, My arrangement, clear, Reset) never put a wide
panel in a narrow slot; unfit panels are dimmed with the title "needs a wide place". 72 geometry cases (12
arrangements x 3 sizes x 2 frames): no overlapping panels, none past the centre, the square panels exactly as tall
as their content.

### Other checks

Starting a tour switches to the tutorial recording and the status bar says "tutorial data"; ending it returns to
culture_01 (both frames). Every id the analysis shows exists in `texts/explain.json`; the workbench no longer
shows `well_smooth`, the only id it dropped; `show_windows` and `stats_compare` exist. Fonts: only the G1 link;
Lato 400 / 700 and JetBrains Mono load; the only network address is the fonts' link; the two frames link to each
other.

## Rendering

772 screenshots with audits: both frames at the four layers and the three sizes, with every page of the rail and
every panel's options in each analysis and preset, plus the views the brief lists (the map in its modes, raw
traces as map and as lines, bursts, windows, the threshold, the overlay, the smoothed histogram, one and three ISI
rows, box plots with one and two recordings, every arrangement, a wait in progress, the Lora font). The eight
layer runs had 0 high or medium audit findings; the analysis views 71 medium (M1, M2); the workbench views 2 high
and 3 medium (M3). About 30 screenshots were looked at by the checker itself.

## Truth of the texts (48 statements, all from ids these two frames show)

47 confirmed, 1 incomplete, none wrong.

| # | id | Statement (short) | Verdict | Evidence |
|---|---|---|---|---|
| 1 | analysis_mode | The package gives the spike times and three statistics | confirmed | session.py `statistics` |
| 2 | map_statistic | `Session.statistics` returns n, rate_hz, isi_cv per electrode | confirmed | session.py L211-226 |
| 3 | cache_folder | In-memory cache of subregions, traces and cut, cleared when exclusions change | confirmed | session.py `_cache` |
| 4 | excluded_electrodes | `set_excluded` clears the cache | confirmed | session.py L241-244 |
| 5 | compliance_status | `_extraction_vs_bank`: w_size required, rel_tol 1e-12, ExportRefused; n_e only when present | confirmed | export.py L211-250 |
| 6 | config_block | The extraction block is exactly EXTRACTION_KEYS (10 keys) | confirmed | schema.py L33 |
| 7 | config_block | COMMANDS has no `run` | confirmed | __main__.py |
| 8 | config_block | `load_config` drops a `_` key and refuses `proposed` | confirmed | run on copies |
| 9 | config_block | config.py has no `extraction` key | confirmed | grep |
| 10 | detect_exclude_sweep_ms | sweep size = int(ms fs / 1000); `traces[size:-size]` is empty when size is 0 | confirmed | by_channel.py L55, L63 |
| 11 | detect_exclude_sweep_ms | A sweep shorter than one sample finds no spike | confirmed | follows from 10 |
| 12 | detect_threshold | NOISE_SEED and DETECTION_DEFAULT | confirmed | si.py L23, schema.py L38 |
| 13 | isi_bin_ms | `bin_ms` default 1.0; the docstring calls it `bins_ms`, an int | confirmed | isi_distribution.py |
| 14 | isi_window_ms | 100 edges, 99 bins, `density=True`, whole train | confirmed | source; recomputation |
| 15 | map_color_range | `color_range=None` uses imshow's min and max | confirmed | peak_activity.py |
| 16 | map_mode | `to_image(linear)` uses `griddata` | confirmed | probe.py L1443 |
| 17 | map_mode | Bilinear interpolation equals RegularGridInterpolator | confirmed | map recomputation |
| 18 | map_mode | The fill stays within the scale; all-but-one removed gives that value | confirmed | 28 cases |
| 19 | map_smooth_um | `gaussian_filter` defaults are reflect, truncate 4 | confirmed | signature |
| 20 | meta_annotations | Annotation keys; band-pass sets is_filtered and it is passed on | confirmed | run (in-memory and generated recordings; binary not run) |
| 21 | meta_channels | `get_property_keys` lists only what is set | confirmed | run |
| 22 | meta_channels | No location property; physical-unit properties are None | confirmed | run |
| 23 | meta_probe | Probe attributes from annotations, None when absent | confirmed | probe.py |
| 24 | meta_provenance | The keys of `to_dict`; an in-memory recording is not JSON-serialisable | confirmed | run |
| 25 | meta_recording | `has_scaleable_traces` needs both gain and offset | confirmed | run |
| 26 | raster_order | Signature of `plot_rasters` | incomplete | also has segment_indices, color, backend |
| 27 | raster_order | `sort_by_depth` needs a SortingAnalyzer with unit_locations; argsort of y | confirmed | rasters.py L467-475 |
| 28 | raster_selection | `time_range` only sets the axis limits | confirmed | rasters.py L499-517 |
| 29 | raster_selection | mode "auto" uses lines when at most 64 channels | confirmed | traces.py L150 |
| 30 | raw_bandpass_hz | Band-pass defaults: 300 to 6000 Hz, order 5, sos, forward-backward, margin auto | confirmed | signatures |
| 31 | raw_bandpass_hz | `from_recording` applies no filter | confirmed | si.py |
| 32 | raw_reference | Common-reference defaults: global, median | confirmed | signature |
| 33 | stat_noise_level | Noise: MAD per chunk / 0.67449, mean over chunks, return_in_uV False, 20 x 500 ms, seed 0 | confirmed | main.py L80-89; recording_tools.py L483-594 |
| 34 | stat_peak_amplitude | Peak amplitude computed by the detector but not kept by `from_recording` | confirmed | by_channel.py L95; si.py L199 |
| 35 | state_chain | `get_parent` and nested `to_dict` | confirmed | run |
| 36 | state_chain | The four functions in pipeline.py exist | confirmed | hasattr |
| 37 | state_is_filtered | Re-referencing alone does not set is_filtered | confirmed | run |
| 38 | state_is_filtered | The binary reader takes is_filtered as an option | confirmed | signature |
| 39 | state_is_filtered | Bad-channel detection high-passes when not filtered | confirmed | detect_bad_channels.py L257 |
| 40 | stats_boxplot | matplotlib 3.11.2 `boxplot_stats` equals the NumPy rule | confirmed | run |
| 41 | well_smooth | Kernel width = factor x sd (ddof 1) | confirmed | relative difference 5.9e-17 |
| 42 | well_smooth | A single distinct value raises | confirmed | LinAlgError |
| 43 | stat_cv_isi | `variation(diff)` for n >= 4 | confirmed | session.py |
| 44 | stat_firing_rate | rate = n / (t1 - t0) | confirmed | session.py |
| 45 | stat_spike_count, recording_span | Span rules and window selection | confirmed | session.py L100-162 |
| 46 | preview_span | Subregions use `mean_firing_rates(inv, T_rec)` | confirmed | windows.py L192 |
| 47 | mfr_max_hz | Only `mfr_threshold_hz` exists in the package | confirmed | schema.py |
| 48 | selected_recording | The package does not scan a folder for recordings | confirmed | grep |

## What could not be checked, and why

- The canvas's real runtime: only stand-ins were used (the harness's and the checker's own).
- The size budget: CONTRACT.md has no size budget for the analysis frame; sizes are reported above.
- The extractor's `windows_of`: it could not be imported (the extractor checkout is absent); compared against its
  body copied verbatim from a test-fixture copy.
- Workbench detection: checked for consistency only; SpikeInterface's `detect_peaks` was not re-run on its
  JavaScript-generated voltage, nor its noise levels recomputed.
- Screens not inspected visually: the Spike train and Summary panels, the hover texts, the tours walked step by
  step, the Compliance page's three states.
- Coverage: about 30 of the 772 screenshots were looked at and the audits relied on for the rest; 48 of about 165
  candidate sentences of the texts were sampled.
