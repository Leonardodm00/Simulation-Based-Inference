# The viewer's prototypes (canvas frames)

Sources of the prototypes of the tool's interface (decisions D-186 to D-218). Each frame is one self-contained
`.dc.html` page for a design canvas, written by a Python generator from JavaScript sources and checked in node with a
stand-in for the canvas runtime. Nothing here is the application: it is the design, with its texts and its checks,
for the application's blocks (50 to 54 and those to be specified) to take over. Parts labelled "proposed" in a frame
are not in the package's code.

| Frame | Sources | Generate and check |
|---|---|---|
| The viewer (workflow, Load, Run, architecture layout, logo) | `viewer/gen3.py`, `viewer/main_check.js` | `python3 gen3.py <explain.json>`; `node main_check.js` |
| The model builder (3-D, layers, the search's space) | `builder/` | `python3 tours_src.py; python3 gen_builder.py; node frame_check.js; node space_check.js; node engine_check.js; python3 space_frame_oracle.py <repo>` |
| The three training arms | `frames/arms/` | `python3 gen_arms.py; node arms_check.js` |
| Preprocessing explained | `frames/prep/` | `node prep_dump.js; python3 prep_ref.py; python3 make_tours.py; python3 gen_prep.py; node prep_check.js` |
| The preprocessing workbench (reorganised 2026-11-29, D-218: panels only, its own submenu) | `frames/bench/` | `python3 bench_meta.py; node bench_dump.js; python3 bench_ref.py; python3 make_bench_tours.py; python3 gen_bench.py; node --max-old-space-size=3500 bench_check.js` |
| The data-analysis layout (2026-11-29, D-218: electrode, culture, spikes, bursts) | `frames/analysis/` | `node an_planted.js; python3 an_build.py; node an_dump.js; python3 an_ref.py; python3 make_tours.py; python3 gen_analysis.py; node --max-old-space-size=3000 an_check.js` |
| The data inspector (retired 2026-11-29, D-218: replaced by the data-analysis layout; sources kept) | `frames/inspect/` | `python3 si_slices.py; python3 make_tours.py; python3 gen_inspect.py; node inspect_dump.js; python3 inspect_ref.py; node inspect_check.js` |

Shared by all frames, in `frames/shared/`: `CONTRACT.md` (the rules every frame follows), `names.json` (the ONE table
of display names: arms, searches, presets), `explain_ids.json` and `explain_rt.js` (the parameters' explanations at
four levels of detail; the texts are `frames/texts/explain.json`, their sources `frames/texts/SOURCES.md`, their check
`explain_check.js`), `tour_rt.js` (the tutorials' engine), `logo_spinner.js` (the waiting mark); since D-218 also `palettes.json` (the four palettes with their secondary hues and three sequential ramps each, written and checked by `make_palettes.py`), `panels.json` (the panels of the working layouts and their preset arrangements) and `bursts.md` (the burst statistics the frames implement). The tours are
`frames/tours/*.tours.json`; the written tutorials, one per frame, are in `docs/tool/tutorials/`.

Not in the repository: the bundled Three.js r187 the builder loads (rebuild with esbuild from `three` and its
addons, as `builder/gen_builder.py` describes), the generated reference data (`*_cases.json`, `*_ref.json`, `bench_meta.json`, `an_data.json`, the analysis frame's `data/` with its raw signal: written by
the dump, build and reference scripts) and the generated frames themselves (on the design canvas). The paths inside the
scripts are those of the session that wrote them (`/home/claude/work/...`, the repository at `/home/claude/tool`,
the extractor at `/home/claude/sbix`): adjust them before running elsewhere.
