# The application's step (step 2 of D-233): implementation plan -- DRAFT for the user's approval

| Date | Change |
|---|---|
| 2026-12-13 | v2. The two risk tests. A (the kit's asynchronous run): PASSED and merged (sci/tool 4f25f55; optional `steps[].run`, resolve / reject / cancel / progress; demo check 1700 of 1700; README section 11 holds the host's interface for block 96; the application's shell needs a check in a real browser, because batched state updates hid the Cancel button while the node checks passed). B (the hierarchy's product posterior on a CPU; scripts and tables in `/home/claude/work/spike_b/`, `derived.md`; all numbers on a STAND-IN flow of the pipeline's architecture with untrained weights and Gaussian stand-in window posteriors, because no real bundle and not the finalist's hyperparameters are on this machine; p = 14 for LindDUP, not 23): (i) importance resampling of the pooled draws degenerates: effective sample size 36 to 53 of 2000 at 2 windows, about 5 at 5 windows, about 1 from 30 windows, also when one shared vector is true; (ii) slice sampling (sbi's `SliceSamplerVectorized`) recovers the known Gaussian answers; its cost per effective draw was 119 to 136 density evaluations on a diagonal target and 6462 on one strongly correlated target, so 1000 effective draws take minutes to hours for a region (6 windows), about 1 hour to days for a well (54), hours to weeks for a group; (iii) one conditional costs seconds to minutes up to 1000 windows; all 91 two-dimensional conditionals take 35 minutes to 2.8 hours at 10 windows and hours to days for a well or a group. CONSEQUENCE, an approach question put to the user: blocks 84 and 85 cannot be 'this computer, immediate' above the window level as planned; not decided yet. |
| 2026-12-13 | v1. APPROVED by the user (decision D-280): the waves' order as written. His answers to part D, as numbered when listed to him: 1a the hierarchy's product posteriors (D-266; `docs/project/HANDOFF_2026-12-13_hierarchy_sets_and_replays.md` on main), 1b the flows' coordinate, 1d the prior's bounds; 2 and 3 as recommended; 4 structure at every level of the hierarchy, the grouping chosen by the user; 6 from the evaluation's arrays; 16, 17 as recommended; 7 to 15 and 18 to 21 as recommended. OPEN: 1c (the conditioning point: his answer was not understood, asked again) and 5 (the predictive check: he asked for an explanation first). Consequences for part B, to be written into SPEC.md before the blocks start: blocks 84 and 85 take a NODE of the hierarchy (window, region, well, group) and its product density, proportional to the product over the node's used windows i of q_E(u given x_i) on the unit box; the second risk test also measures how that product can be sampled (one window's draws reweighted by the other windows' densities; effective sample size against the number of windows). Real data for testing: not now. The two risk tests are started (notes `/home/claude/work/spike_a_note.md`, `spike_b_note.md`). |
| 2026-12-12 | v0. Drafted by a planning agent (Opus, read-only; sources named in its first paragraph), reviewed by the orchestrator, NOT yet approved by the user: no implementer starts on it before he approves the waves and answers part D (directive 6, directive 3). Orchestrator's notes: (1) the tags [SCIENCE: Qn] inside part B were written before part D was renumbered: read them as 'the questions of part D that concern this block', by subject; (2) block numbers start at 80 (77 is taken on sci/pipeline); (3) the precondition (wave 0) is in work: the kit's last colour commit, then the five layouts' joint build. |


Status of this draft: read-only exploration of `/home/claude/tool` (branch `sci/tool` at b85e0ad) and of the frame worktrees `/home/claude/wt-m-proc2`, `wt-m-dyn2`, `wt-m-diag2`, `wt-m-post2`, `wt-m-emb2`, `wt-m-main3`, `wt-m-build2`, `wt-k-kit3` (the layouts' last builds are on their branches, NOT merged: plan v37 row). Nothing was written. Where I rely on a file I name it; where I could not find something I say so.

Sources read: `docs/tool/IMPLEMENTATION_PLAN_D226.md` (v1 to v37); `specs/SPEC.md` blocks 67, 69, 70, 68, 71, 50, 51, 72, 52, 53, 54, 76, 73, 74, 75 (lines 9867-11083) and sec. 8; `frames/shared/CONTRACT.md` from D-240 to the end (GD0-GD11, V11-V19, D-243 to D-250, U1-U14); `frames/shared/kit/README.md` (all additions (1) to (9)); the READMEs and layout files of processing, dynamics, diagnostics, posteriors, embeddings, loading; `viewer/gen3.py` (PROPOSED list, line 2175); `builder/gen_builder.py` head; `docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md`; the package's module APIs (grep of `def`/constants); `hpc/npe_diagnostics.py`, `hpc/npe_local.py`, `hpc/npe_misspec.py`, `hpc/joint/replicate_statistic.py`, `hpc/joint/stage3/joint_diagnostics.py`, `hpc/pipeline/config.py` (`validate`), `hpc/pipeline/evaluation/ev_sample.py`, `ev_metrics.py`, `ev_simulate.py`, `ev_config.py`, `ev_rec_metrics.py`. Library versions checked here: sbi 0.27.0 (`sbi.analysis.conditional_corrcoeff(density, limits, condition, subset, resolution)`, `eval_conditional_density`, `conditional_pairplot` present), scikit-learn 1.9.1, SciPy 1.18.1, SpikeInterface 0.106.0, NumPy 2.5.3; NOT installed: h5py, pyarrow, statsmodels.

---

## A. THE GAP

Legend: "today" = what `sci/tool` serves through `python3 -m sbitool view` (blocks 50-54, 67-76). The three routes today are `#/workbench`, `#/analysis`, `#/session` (block 51, `sbitool/web/shell.js`); none of the new layouts exists in the application.

### A.1 The shared shell (the kit)

| Part | The frame has (kit, `frames/shared/kit/`) | The application has today | Missing |
|---|---|---|---|
| Page format / runtime | `kit_build.build()` inlines `kit_core.js`, `kit_markup.html`, `kit.css`, `kit_draw.js`, `kit_view.js`, `kit_nav.js`, `kit_parts.js`, `kit_probe.js`, `kit_stepper.js`, `kit_colors.json`, `names.json`, the layout JS and `KIT_DATA` into ONE self-contained `.dc.html` | `sbitool/web/runtime.js` (from `render/support.js`), `api.js`, `data.js`, `shell.js`; three pages in the same `.dc.html` format (block 51) | The kit served as files of the application (`sbitool/web/kit/`), data from the server instead of `KIT_DATA`, a host adapter that turns a step's synchronous `compute(P, data, results, example, subject)` (kit_core.js line 146, run simulated by `st.ms`, lines 132-140) into an asynchronous engine job with block 71's progress records |
| Top bar and Layouts menu (U6, `kitTopbar`) | name, recording chooser grouped by batch label (`topbar.subject`, U4 `subject_options`), model name, items, "Viewer", "Layouts" (six entries of `names.json`), layer, Settings | block 51's top bar: layout name, four layer chips, Explanations, Pause motion, palette dots; links workbench <-> analysis | The whole U6 bar; subject chooser fed by the project's labelled sources; the Layouts menu routing between seven routes |
| Settings (U3, `kitSettingsMenu`) | Layer, Explanations, Motion, Palette, page section; ONE setting for the whole tool, "saved with the project" | layer, palette, motion in `localStorage` | Settings stored in the project (server-side), not per browser |
| Run card, stepper, Run panel with routes (GD6, GD7 amended, `kit_stepper.js`) | checklist of steps with `needs`, `route: both/hpc`, parameters grouped by step (each key once, D-243.1), stepper dots with 6 states, "This computer" / "The HPC", job text with Copy, "Load results" | one waiting mark "Computing"; jobs through `POST /api/jobs` (block 50) with block 71's record; no route, no job text, no load | Engine-backed steps per layout; HPC job text written by the engine (not by the page); "Load results" reading result folders; the stepper fed by real progress records (block 71's `stage`, `done`, `total`) |
| Parameters with typed values and keys (GD4, D-243.2, display scale) | params table per layout with `kind`, `range`, `options`, `default`, `key`, `display` | workbench `settings()`/`set_settings()` (block 68), no keys, no config file | ONE configuration schema in Python (keys, defaults, ranges, units) that the engines validate and the pages read; writing `config/...json`; the Configuration rail page reading the file |
| Information panels, literature-only Sources (GD3, D-243.4) | `info {result, what, read, sources, estimator, code, keys}` in each layout | `shared/explain.json` explanations only | The info texts come with the layout files (ported); `info.result` must read the engine's results |
| Explanations (U13) | small "i" per param/card with `explain {plain, formal}` | block 51 Explanations switch over `explain.json` | follows from porting the layout files |
| Tutorials (U13) | `kitTourList`, `kitTourRunner`, tours JSON per layout | none (blocks 52-54 "NOT BUILT: tours") | Tours ported; their `tourDo` actions must call the live run |
| Colours by role (U10) | `kit_colors.json` `role` table, `S.C.role`, `S.C.subregion(k)`, `S.C.recording(id)` | `shared/palettes.json` CSS variables | `recording(id)` keyed by the project's recording ids |
| Probe picker (`kit_probe.js`) | one component; `probe.electrodes/regions/status/kinds/actions` | `SbiDraw.probe` (block 72) | Fed by `Workbench.status` (block 74) and `regions` (block 70) |
| n-D view (GD10, `kit_view.js`) | 1D/2D/3D on a 2-D canvas | none | none on the server side beyond the arrays |
| Busy / Problems / states (GD5, U9) | spiral chip, Problems "n cannot be written - b advice", eight states | "Computing" word; refusals as one line | Problems from the engines' refusals and from `export.compare_with_bank` |

### A.2 Pages

| Page | The frame has | Today (block) | Missing |
|---|---|---|---|
| Opening (`frames/loading/waves.js`, V18) | `Waves.mount`, `absorb`, `setFocus`, the logo's flight, one `page-bg` canvas | none | Pure front-end; the waves module and the logo data copied into `sbitool/web/` |
| Front page: projects (V16.5) | project = name + folder; New / Open / recent / Close; tree `project.json, config/, processed/<label>/, analysis/<label>/, results/, exports/, jobs/, logs/` | none; `view` takes `--recordings`/`--bundle` on the command line (block 50 `main`) | A project engine; `view --project`; a no-project state; listing folders for the dialogs (the frame says "in the application the tool's server lists the folders") |
| Front page: labelled sources (V16.3) | list of `{label, path}` for recordings and for simulations; one rule "same settings for all"; model one file | block 58 listing of ONE folder with one adapter (`recordings/listing.py`) | Several sources with labels; a recording's identity = (label, name); store per label |
| Front page: Summary and export sets (V16.4) | batches, pooled / side by side / both, contents, named export sets with formats (PNG/SVG/PDF, CSV/Parquet, NPZ/HDF5), destination, tree preview | none | An export engine; formats needing packages not installed (Parquet: pyarrow; HDF5: h5py) |
| Front page: workflow and step states | six steps with substeps, states Done / Not run / Flagged / Blocked (U9), Run step with the stepper | none | A workflow-state method reading the project (what exists in `results/`, `processed/`), and the pipeline run (block 55 `run.py`, block 56 `runner_local.py`) |
| Model builder (V7, D-234/235/237, V19) | Search ranges and Model modes; 3-D drawing with Three.js r187 loaded from a canvas blob (`THREE_URL = '/_blob/...'`, gen_builder.py); mirrors sci/pipeline's block-62 validation | none | An engine: the architecture from a bundle manifest (`schema.ARCHITECTURE_KEYS`) and search ranges validated by the pipeline's own validator; Three.js vendored (contradicts block 51's "nothing vendored") |
| Processing (V2, V5, V8, V12) | steps Filtering, Referencing, Detection, Subregions and windows, Map, Bursts, Statistics, Histograms (groups Preprocessing / Analysis); panels Probe, Raster and traces (stage raw / filtered / referenced; card "Layers"), Subregions and windows, Map, Statistics, Histograms (binning rule Sturges / square root / Freedman-Diaconis; density factor c), Compliance; rail Metadata, State; HPC job text ("Proposed: no stage of hpc/pipeline runs the processing steps yet", proc_layout.js line 474) | blocks 52, 53, 67, 68, 70, 72, 73, 74: nearly every number exists in `Workbench` (`raw_view`, `detect`, `statistics`, `bursts`, `map`, `kde`, `histogram`, `boxes`, `regions`, `trace`, `window_bands`, `configuration`, `compliance`, `status`, `metadata`, `chain`, `state`) | Traces per stage (raw_view has only `processed: bool`); histogram by a binning RULE (block 73 refuses a non-integer `bins`); several labelled sources; steps as result records with their parameters (staleness, route, load); the HPC job; the store inside the project (block 58 writes `sbitool_cache` beside the recordings, against V16.5) |
| Neuronal dynamics (V13, D-244) | steps Smoothed rates, PCA; Trajectories, Playback, Activity, Eigenvalues, Loadings, Components in time; recording-level bursts by the frame's own rule (>= 5 % of active electrodes inside an own burst at once, dynamics/README) | none | All of it: `dynamics.py` (rates, PCA), the network-burst rule (to settle), the page |
| Network diagnostics (V10, V15) | 11 steps (Expected coverage, SBC, TARP coverage, Recovery, Contraction, Local calibration, Log-probability, Effective rank, Embedding, Information, Replicates); Training and Search trials read from run records; rail Model page with card | `Session.model()` (block 76) gives the card, `Bundle.sim_metrics()` (evaluation/sim.json summary) and `Bundle.training()` | The held-out ARRAYS (theta_true, draws, HPD levels, embeddings): the bundle holds only `evaluation/sim.json` and the gate sets (`schema.FIXED_MEMBERS`, `GATE_ARRAYS = z_ref, z_rank, z_null`); the full arrays are the evaluation's `<stem>_sim.npz` on the cluster (`ev_rec_metrics.py` line 522). Data source to settle (D, Q7) |
| Posteriors (V14) | steps Windows of the span, Posterior draws, Summaries, Conditional distributions, Misspecification check, Posterior predictive check (HPC only); panels Marginals, Pairs, Correlation matrix, Conditional distributions, Conditional correlations, Stiff and sloppy directions, Windows along the recording, One window, Ensemble members, Posterior predictive check, Local calibration | block 49 `Session` + block 76: `infer`, `window_posteriors`, `window_posterior`, `model`, `reproduce`; one bundle and one recording given at start; the old session page (block 54) | Session over a project's recording (by label) and the project's model; correlations, stiff/sloppy, marginal histograms; conditionals from the FLOW (the frame used an exact mixture: post_core.js); local calibration (frame: nearest-neighbour stand-in); PPC (not built anywhere for a recording: SPEC sec. 8 Q-R6 open) |
| Embeddings (V15) | steps Projections (PCA, contrast, t-SNE at perplexity, trustworthiness), Discrepancy test, Witness, Null map, Neighbours; panels Map, Discrepancy test, Effective rank, Path in time, Nearest simulations, Witness, Null-referenced map | `infer.ARRAYS["z"]` (M, n, d_z) is computed and written to `posterior.npz`, but `Session` does not expose it (block 54: "NOT GIVEN BY THE ENGINE: the embeddings z") | An embeddings engine: real z, simulated reference z (bundle gate sets or a bank), projections, the test, the witness, the null map, k-NN |

---

## B. THE BLOCKS

Conventions for every block: its SPEC entry (sec. 5) is written before its stub commit, with inputs, outputs, shapes, units and full notation; one Opus implementer per block, own files only; smoke test `sbitool/tests/test_smoke_tool_<name>.py` in the package's table format (`| check | result | seconds |`, so `sbitool smoke` reads it); heavy commands under `flock /tmp/heavy.lock`. Blocks with logic marked [SCIENCE] start only after the matching question of part D is answered.

PRECONDITION (wave 0, orchestrator, no implementer): the five layouts' last builds and the kit are merged to `sci/tool` and published together on one kit commit (U2); that commit is frozen as "the frames' version" the application ports. Today the latest layouts are on `wip/frame5-proc2` (e4cb67b), `wip/frame5-dyn2` (5ed434d), `wip/frame5-diag2` (17d215e), `wip/frame5-post2` (3f62f3a), `wip/frame5-emb2` (1a722d4), the kit at 43e4b63 plus one open commit (plan v37). Porting from `sci/tool`'s current copies would port stale layouts (e.g. on `sci/tool` Embeddings still declares numeric `choice` parameters and Diagnostics levels in percent; both changed on their branches).

### WAVE E1 -- foundations (engines; 5 implementers; parallel)

**Block 80 -- the project** (new)
- Purpose: a project is a name and a folder; every file the tool generates locally goes inside it (V16.5); the project file records the labelled sources and the model; recent projects.
- Files: `sbitool/project.py` (new); `sbitool/tests/test_smoke_tool_project.py`.
- API: `PROJECT_SCHEMA = "sbitool_project/1"`; `FOLDERS = ("config", "processed", "analysis", "results", "exports", "jobs", "logs")`; `create(parent, name) -> Project` (refuses an empty or invalid folder name, an existing non-empty folder; V16.5 b); `open(path) -> Project` (refuses a folder without `project.json`); `Project.describe() -> {name, folder, file, sources: {recordings: [{label, path, found}], simulations: [...]}, model: path|None, route}`; `add_source(kind, path, label=None)`, `rename_source(kind, old, new)` (unique labels; default the folder's base name), `remove_source`, `move_source(kind, label, index)`, `set_model(path)`, `set_route("local"|"hpc")`; `recordings(label=None) -> [{label, name, path, kind}]` through block 58's `recordings.listing.list_recordings` per source; `path_for(kind, label=None, *parts)` -> the only way any engine obtains a write path; `list_folders(path) -> [{name, kind: "project"|"empty"|"files"}]` for the dialogs (directories only, names only). Recent projects: see Q15.
- Library: `json`, `pathlib`, `os`; block 58 listing.
- Serves: front page V16.3, V16.5 a-f; keys `project.name`, `project.folder`, `data.recordings[]`, `data.simulations[]`, `data.model`, `run.route`.
- Smoke test: create / reopen round trip; the three refusals of New project; duplicate label refused; reorder; a source whose folder disappeared reported `found: 0` not refused; nothing written outside the folder (a test that snapshots the parent directory).
- Depends on: 58.

**Block 81 -- the tool's configuration: ONE schema of keys** (new) [SCIENCE for defaults: Q13, Q15, Q21]
- Purpose: GD7: every parameter a layout shows is a key of ONE Python table that the engines validate and the pages read; the Configuration rail page reads the file; the frames' parameter tables and this table must agree (checked).
- Files: `sbitool/toolconfig.py` (new), `sbitool/tests/test_smoke_tool_toolconfig.py`.
- API: `KEYS`: tuple of `{key, section, kind: int|float|bool|choice|ids|list, default, range: [lo, hi] (numeric), step, step_only, options, unit, display: {factor, unit}|None, exists: "<where it exists>"|None}` for every key of part C (after the user's answers); `SECTIONS = ("processing", "dynamics", "diagnostics", "inference", "embeddings")`; `defaults(section=None)`; `validate(cfg) -> [problems]` (unknown key, kind, range, `step_only` multiples, a level outside (0, 1)); `read(project) / write(project, cfg)` at `config/sbitool.json` (Q15); `diff(cfg) -> {key: (value, default)}`; `extraction_of(cfg) -> dict` the `schema.EXTRACTION_KEYS` block the processing section produces, validated by `schema.validate_extraction` (so the frame's `processing.extraction.*` and the bundle's extraction are one thing); `params_for_kit(section) -> [kit param rows]` (the JSON the pages read, so a page never declares a default of its own).
- Library: `json`; `sbitool.schema` validators.
- Contract test (in this block's suite): for each layout file of the frozen frames, every `params[].key`, `default`, `range`, `kind` equals this table's (parsed from the JS by a small regex reader in the test, or from each frame's data JSON if the generator writes it), listing every difference. This is what keeps the application on the frames.
- Depends on: none (reads `schema.py`).

**Block 82 -- results records, staleness, the store in the project** (new; amends 58)
- Purpose: a step's result is a FILE with the values it was computed with, whatever the route; staleness is computed from it (Q14); loaded cluster results are the same files.
- Files: `sbitool/results.py` (new); `sbitool/cache.py` (amend: `default_root` takes the project's `processed/<label>/` when a project is given; `STORE_DIR` kept for the no-project command line); `sbitool/tests/test_smoke_tool_results.py`; one added check in `test_smoke_tool_cache.py`.
- API: `RECORD_SCHEMA = "sbitool_result/1"`; `write(project, layout, subject, step, arrays: {name: ndarray}, summary: dict, params: {key: value}, inputs: {name: sha256}, route, software)` -> `results/<layout>/<subject>/<step>.json` + `.npz` (atomic, `os.replace`); `read(...)`; `state(project, layout, subject, step, cfg, needs: [step]) -> "not_run"|"done"|"stale"` with the rule of the kit README ("a step is stale when one of its parameters ... differs from the value it ran with ... or when a step it needs ran after it or is stale"), here on the file's `params` and `inputs`; `load_folder(project, path) -> [loaded records]` (results copied back from the cluster: schema checked, records whose `inputs` digests do not match the project's sources refused with the reason).
- Library: `numpy.savez`, `json`, `hashlib`.
- Smoke test: write/read round trip bit for bit; a changed key turns exactly the dependent steps stale (mirror of kit check D-245.10); a needed step re-run after a dependent turns it stale; `load_folder` accepts a copied folder and refuses one with another recording's digest; nothing written outside the project.
- Depends on: 80, 81, 58.

**Block 83 -- the population dynamics (computations)** (new) [SCIENCE: Q10, Q11]
- Purpose: V13's method as pure functions.
- Files: `sbitool/dynamics.py`, `sbitool/tests/test_smoke_tool_dynamics.py`.
- API (as dynamics/README "The method", to be confirmed): `rates(spike_times: {e: (n_e,) s}, electrodes, t0, t1, bin_s, sigma_s) -> {"t": (K,) s, "x": (K, E) Hz}`: counts in K = floor((t1 - t0) / bin_s) bins, `scipy.ndimage.gaussian_filter1d(sigma = sigma_s / bin_s, mode="reflect", truncate=4.0)`, divided by bin_s; `pca(x, standardise, n_keep, frac) -> {"scores": (K, n_keep), "loadings": (E, n_keep), "lambda": (min(K,E),), "cum": (...), "k_star": int, "electrodes_used": [...]}` with X centred (and divided by the column SD, ddof 1, when standardised), zero-variance columns dropped, X = U S V^T by `numpy.linalg.svd(full_matrices=False)`, lambda_k = S_kk^2 / (K - 1), k* = min{k : F_k >= frac}, sign: the loading of largest |value| of each component positive; `active(rates_hz, threshold_hz)`; `network_bursts(...)` -> per Q11.
- Smoke test: against `dyn_ref.json`'s six configurations (written by `frames/dynamics/dyn_data.py` with `gaussian_filter1d` and `numpy.linalg.svd`) to 1e-8; `sklearn.decomposition.PCA(svd_solver="full")` as an independent oracle of the scores up to sign; a planted rank-2 activity recovers k* = 2.
- Depends on: none.

**Block 84 -- the posterior's structure from draws** (new) [SCIENCE: Q2, Q3, Q4]
- Purpose: Posteriors' Marginals, Pairs, Correlation matrix, Stiff and sloppy directions, Ensemble members from draws only (no flow).
- Files: `sbitool/poststruct.py`, `sbitool/tests/test_smoke_tool_poststruct.py`.
- API: `to_coordinate(draws_u (m, p), bounds (p, 2), coord: "unit"|"logit"|"physical"|"log")`; `marginals(draws, bins) -> {j: {"counts", "edges"}}` (`numpy.histogram`); `pair_hist(draws, i, j, bins)` (`numpy.histogram2d`); `correlation(draws, coord) -> (p, p)` (`numpy.corrcoef`); `order(C)` (the angular order of the leading eigenvectors the frame uses: own reasoning in the frame; to confirm); `stiff_sloppy(draws_phys, bounds) -> {"eigvals", "eigvecs"}` (`numpy.linalg.eigh` of the covariance of ln(theta) where lo > 0, else theta / (hi - lo)); `members(draws, draw_member, M) -> per member q05/q50/q95`.
- Smoke test: on draws of a known Gaussian, the correlation within its Monte Carlo error; eigenvectors of a known covariance; `numpy` direct calls as oracles; the coordinate maps inverse to 1e-12.
- Depends on: none.

**Block 85 -- conditionals from the normalizing flow** (new; amends 76) [SCIENCE: Q1]
- Purpose: V14.5 on the real model: q(theta_i | theta*_{-i}, x) and q(theta_i, theta_j | theta*_{-ij}, x) on a grid, and the conditional correlation matrix averaged over n conditioning draws (Goncalves et al. 2020, Fig. 6c-d, as `RESULTS_LAYOUTS_WHAT_TO_SHOW.md` sec. 2 cites it).
- Files: `sbitool/conditionals.py` (new); `sbitool/session.py` (one method `Session.density(row) -> object with log_prob(theta (m, p)) -> (m,)`: the ensemble mixture log q_E(theta | x_row) = logsumexp_k log q_k - log M for the window `row` of the inference kept, through `sbitool.model.load(bundle)`); `sbitool/server.py` METHODS; test `test_smoke_tool_conditionals.py`.
- API: `conditional_1d(density, limits (p, 2), condition (p,), i, resolution)` and `conditional_2d(..., i, j, resolution)` via `sbi.analysis.eval_conditional_density`; `conditional_corr(density, limits, conditions (n, p), subset, resolution) -> (|subset|, |subset|)` = mean over the n conditions of `sbi.analysis.conditional_corrcoeff(density, limits, condition, subset, resolution)`.
- Library: sbi 0.27 `sbi.analysis` (signatures read here); torch.
- Cost note for the SPEC entry: a full matrix is |subset|^2/2 grids of resolution^2 log-density evaluations, times M members, times n conditions: the step must report progress per pair (block 71) and run as a job.
- Smoke test: on a density object that is a known Gaussian (closed-form conditionals and conditional correlation) the grid results within discretisation error; on block 49's fixture bundle, `Session.density(row).log_prob` at the inference's draws equals `logq_draws` of `posterior.npz` (same mixture definition) to float32 tolerance.
- Depends on: 76, 49.

### WAVE E2 -- the layouts' engines (5 implementers; parallel; after E1)

Common to blocks 86 to 90: each layout gets ONE engine module with one method per kit step, `run_step(subject, step, progress=None) -> record summary`, reading its parameters from block 81's configuration (never from arguments of its own), writing its result through block 82, and `results(subject)`, `state(subject)`, `job(subject, steps) -> {"text", "file"}`. The same module is what the cluster runs (block 91), so "This computer" and "The HPC" compute the same thing by construction.

**Block 86 -- Processing engine** (amends 68, 70, 73, 58) [SCIENCE: Q21]
- Files: `sbitool/processing.py` (new: steps filt, ref, det, win, rates, bursts, stats, hist over `Workbench`); `sbitool/workbench.py` (amend: `Workbench(project=...)` built from the project's labelled sources -- a recording named `<label>/<name>` --, store root from block 82; `raw_view(..., stage="raw"|"filtered"|"referenced")` through `si.preprocess` with the first k steps of the preprocessing list); `sbitool/analysis.py` (amend `histogram(values, bins)` to accept a rule name of `numpy.histogram_bin_edges`: "sturges", "sqrt", "fd"); server METHODS; suites of 68, 73 extended, new `test_smoke_tool_processing.py`.
- Inputs/outputs: as blocks 68 and 70 (spike times s, rates Hz, voltages uV, views (n_e, n_px) float32); `processing.extraction.*` mapped to `schema.EXTRACTION_KEYS` by block 81.
- Serves: every Processing key of part C.
- Smoke test: each step's arrays equal block 68's / 70's methods called directly with the same settings (the existing oracles); per-stage view equal to `get_traces` of `si.preprocess(rec, steps[:k])`; histogram bins equal `numpy.histogram_bin_edges(v, rule)`; two labelled sources with a same-named recording kept apart; nothing written outside the project.
- Depends on: 80, 81, 82, 68, 70, 73, 74.

**Block 87 -- Neuronal dynamics engine**
- Files: `sbitool/dyn_engine.py` (steps `rates`, `pca` over block 83, the spikes of Processing's detection in force for the subject), server METHODS, `test_smoke_tool_dyn_engine.py`.
- Serves: `dynamics.*`. Electrodes default = the active ones by `processing.extraction.mfr_threshold_hz` (frame: 0.1 Hz) -- Q10.
- Depends on: 83, 86, 82.

**Block 88 -- Network diagnostics engine** [SCIENCE: Q7, Q23]
- Files: `sbitool/diagnostics.py`, `test_smoke_tool_diagnostics.py`.
- Steps (frame `diag_layout.js` steps): `coverage` (`npe_local.hpd_values`, `npe_diagnostics.expected_coverage`; binomial band as `ev_metrics.binomial_band`), `sbc` (`npe_diagnostics.simulation_based_calibration`; ECDF band: the frame says "simultaneous DKW"; no DKW function exists in the pipeline (grep: none) and statsmodels is not installed -- the epsilon = sqrt(ln(2/alpha) / (2n)) is a one-line custom formula, to be stated), `tarp` (`npe_diagnostics.tarp`, random reference points), `recovery` (`ev_metrics.recovery_arrays`), `contraction` (`npe_diagnostics.posterior_contraction`), `local` (`npe_local.local_coverage_test`), `logprob` (`ev_metrics.nll_block` or the stored `logq_ref`), `spectrum` (`joint_diagnostics.effective_rank`; note `gate_data.effective_rank` is the same participation ratio), `embedding` (sklearn PCA, k-means, ARI, silhouette as `joint_diagnostics.cluster_scores`), `info` (`npe_diagnostics.information_spectrum`), `replicate` (`joint_diagnostics.replicate_report` / `replicate_statistic.replicate_statistic(..., correct_mc)`); Training and Search trials from `Bundle.training()`.
- Inputs: per Q7 (the evaluation's arrays loaded, or a held-out bank + the bundle).
- Smoke test: each step equal to the pipeline function called directly on the same arrays (the frame's `diag_data.py` already calls them: reuse its fixture construction, seeded); levels as fractions.
- Depends on: 81, 82, 76 (`model()`), the pipeline's `hpc/` importable (block 45's `_evaluation()` path).

**Block 89 -- Posteriors engine** (amends 49, 76) [SCIENCE: Q4, Q6, Q17, Q18]
- Files: `sbitool/posteriors.py` (steps `windows`, `draws`, `summaries`, `cond`, `gate`, `ppc` (HPC only: job text and load), `local`); `sbitool/session.py` (amend: a Session built from the project's model and a project recording `<label>/<name>`, its spikes from Processing's detection in force or the bundle's own detection -- Q17; `infer` output directory under `results/posteriors/<subject>/`); server METHODS; `test_smoke_tool_posteriors.py`.
- Uses 84 and 85; the gate is `infer.run`'s (`ev_gate.gate` on the bundle's sets) unchanged.
- Smoke test: `draws` equals `Session.infer` for the same n_post / seed (block 76's oracles); `summaries` equals block 84 on those draws; `cond` equals block 85; `gate` equals `infer.ARRAYS` gate keys; PPC step refused on "This computer" with the frame's reason.
- Depends on: 84, 85, 82, 81, 86 (windows of a project recording).

**Block 90 -- Embeddings engine** [SCIENCE: Q8, Q9, Q24]
- Files: `sbitool/embeddings.py`, `sbitool/session.py` (one method exposing the kept inference's `z` (M, n, d_z) float32: block 54's "NOT GIVEN"), `test_smoke_tool_embeddings.py`.
- Steps: `load` (PCA by `numpy.linalg.svd` or sklearn `PCA`; contrast axes as `npe_misspec._project_2d("contrast")`, extended to a third axis as the frame did (`emb_data.py` line 17-18: custom); `sklearn.manifold.TSNE(n_components=3, init="pca", perplexity, random_state)`; `sklearn.manifold.trustworthiness(n_neighbors)`); `test` (per Q8: `npe_misspec.misspecification_gate` or `mmd2_multiscale` + `_pvalue`, or the bundle's gate); `witness` (`npe_misspec.witness_function` / `witness_maps` field "lift"); `nullmap` (`npe_misspec.witness_null_map`, which writes PNG + npz to `outdir`: called with `outdir` = the step's results folder, its npz read back -- Q9); `nbrs` (`sklearn.neighbors.NearestNeighbors`).
- Smoke test: each equal to the pipeline / sklearn function called directly on the same arrays (the frame's `emb_data.py` reference construction); a planted bulk shift rejected, a null case not.
- Depends on: 89 (z), 82, 81.

### WAVE E3 -- cluster side and the server (4 implementers; parallel)

**Block 91 -- the layouts' steps as a command (the HPC route)** (new) [SCIENCE: Q14, Q16]
- Purpose: the kit's default job text proposes `python3 -m sbitool <id> --config ... --steps ...` (kit README, `job`); here it is built: one command for every layout so the cluster runs the same engine code.
- Files: `sbitool/steps.py` (new), the `COMMANDS` entry `"steps": "sbitool.steps:main"`; `sbitool/jobs.py` (new: `job_text(layout, project, subject, steps, resources) -> str`, a PBS script ASCII-only, LF, with the conda activation block of the `hpc-git-delivery` skill and the pipeline's `envs.*` / `jobs` keys); `test_smoke_tool_steps.py`.
- API: `steps <layout> --project DIR --subject LABEL/NAME --steps a,b [--out DIR]`: runs the engine's `run_step` in order, writes block 82 records into `--out` (default the project's `results/`); exit codes 0 / 2 / 3 as `view`.
- Smoke test: the command's records equal the engine's called in process (bit for bit) for Processing and Dynamics; the job text passes the ASCII and CRLF checks of `hpc-python-compat`; a copied results folder loads through block 82.
- Depends on: 82, 86-90 (at least 86, 87 for its test).

**Block 92 -- the posterior predictive check on the cluster** (new) [SCIENCE: Q5]
- Files: `sbitool/ppc.py`; `test_smoke_tool_ppc.py` (sandbox: SKIP for the simulator part; the statistics and tail probabilities tested on stored arrays).
- Per Q5 recommendation: draws evenly spaced as `ev_sample.ppc_set` (`idx = arange(ppc_draws) * (n_post // ppc_draws)`), simulated windows by `ev_simulate.windows_at(theta, latent_spec, seed, ncpus)`, features `ev_simulate.fixed_stats` (the eight `STAT_NAMES`), tail probability and band per `ev_metrics.ppc_block`; prior predictive from the bank's own windows.
- Depends on: 89, 91; the cluster (not executable in this sandbox: SPEC sec. 7).

**Block 93 -- the server over a project** (amends 50)
- Files: `sbitool/server.py`; `test_smoke_tool_server.py` extended.
- API: `view [--project DIR]` (no argument: the no-project state); engines built from the project: `project` (block 80, 81), `processing`, `dynamics`, `diagnostics`, `posteriors`, `embeddings`, `export` (block 94), `builder` (block 95); `METHODS` per engine; `LONG` = every `run_step`; `POST /api/project/open|create|close`; `GET /api/folders?path=` (block 80 `list_folders`, names only); settings (layer, palette, motion, explanations) read and written in `project.json` (U3: "saved with the project"). The old engines "workbench" and "session" stay for the old command lines until block 101 retires them.
- Smoke test: fake engines as block 50; one real project with a tiny recording; a job's progress records reach `GET /api/jobs/<id>`.
- Depends on: 80, 81; 86-90 by name only.

**Block 94 -- Summary and export sets** (new) [SCIENCE: Q19]
- Files: `sbitool/exporting.py`, `test_smoke_tool_exporting.py`.
- API: `plan(project, set) -> tree` (V16.4: the tree with labels as folders, shown before anything is saved); `write(project, set, figures: {name: png_bytes}) -> [paths]`: tables CSV (`csv` / numpy), arrays NPZ (`numpy.savez`); Parquet and HDF5 only if their packages are added (Q19); figures: PNG bytes sent by the browser from the kit's canvases (one drawing code: the kit's), SVG/PDF per Q19; the configuration and `project.json` copied when the set says so; destination `exports/<set>/` or a user path (said in the result).
- Depends on: 80, 82.

### WAVE S -- the shell (3 implementers; parallel; after E3)

**Block 95 -- builder engine** (new) [SCIENCE: Q20]
- Files: `sbitool/builder.py`: `architecture(bundle_path) -> manifest["architecture"]` keys (`schema.ARCHITECTURE_KEYS`) and counts; `validate_search(ranges) -> problems` by importing the pipeline's own validation (block 62 is on `sci/pipeline`; this repository's `hpc/pipeline/config.py` has `validate` and `_check_search_item`; which function block 62 added I could not read on this branch -- to check on `sci/pipeline`).
- Depends on: 80, 81.

**Block 96 -- the kit in the application, live** (new; amends 51; the KIT itself gains one optional field)
- Purpose: the application's pages ARE the kit: the same kit files the frames inline, served as files, with a host adapter for live data. One kit (GD0): the async field is added in `docs/tool/prototype/frames/shared/kit/` first (kit commit, frames regenerated, `kit_check.js` passing), then copied.
- [corrected 2026-12-22, D-315] Block 96 builds NO `sbitool/web/kit/` folder and no second copy of the kit: the application's pages are BUILT from the frames' own sources by `build_pages.py` (the built files are committed), and the kit gains an optional host seam. The `Files:` line below is superseded by `specs/SPEC.md`, 'Block 96' and 'Wave S ...: the orchestrator's rulings'.
- Files: `sbitool/web/kit/` (copies of `kit_core.js`, `kit_markup.html`, `kit.css`, `kit_draw.js`, `kit_view.js`, `kit_nav.js`, `kit_parts.js`, `kit_probe.js`, `kit_stepper.js`, `kit_colors.json`, `names.json`, `placeholder_model.json` (frames only), `illustrative_project.json` (frames only)), `sbitool/web/kit_host.js` (new): `kitHost({api, data, engine, layout})` supplies `kit.data` from `GET` calls, replaces each step's `compute` by `run: (P, subject) => api.job(engine, "run_step", {subject, step}, onProgress)` and feeds the stepper with block 71's records, maps refusals to Problems (`severity: "refuse"`), writes a parameter change through `project.set_config(key, value)` and shows the engine's refusal in the typed field, "Load results" -> `results.load_folder`; `sbitool/web/shell.js` (routes `#/`, `#/builder`, `#/processing`, `#/dynamics`, `#/diagnostics`, `#/posteriors`, `#/embeddings`; the Layouts menu from `names.json`); the kit amendment: `steps[].run` (optional; returns a promise; when present the kit awaits it instead of simulating `ms`) and `time.T` etc. as functions of loaded data (kit README addition (4) item 10 already allows functions).
- Smoke test: kit_check's `all(F)` on a demo layout driven by fake engines through the real server; the stepper's states follow real records; a refused parameter restored; no request off 127.0.0.1.
- Depends on: 93, the frozen kit.

**Block 97 -- the opening and the front page's engine-facing parts** (new)
- Files: `sbitool/web/waves.js` (copy of `frames/loading/waves.js`), the logo data; `sbitool/web/front_model.js` (the front page's state from the project engine: steps' states from `results.state`, sources, Summary). The page itself waits for the look (part E).
- Depends on: 93, 96.

### WAVE P -- the pages (5 implementers; parallel; after S)

[corrected 2026-12-22, D-315] In the paragraph below, 'ported to `sbitool/web/pages/<layout>/layout.js`' becomes 'built from the frame's own layout file': one source for the frame and the page; a block edits its frame's layout file where a drawing must be separated from its illustrative data, with a pixel comparison of the frame before and after.
Common: each page = the frozen frame's layout file, ported to `sbitool/web/pages/<layout>/layout.js` with every `compute` removed (the engine's steps replace them) and every drawing, info text, preset, tour and probe declaration kept; a generator `sbitool/web/pages/src/<layout>/gen.py` that produces the served page byte for byte (block 52's rule); a CONTRACT TEST that the page's `params`, `steps` (ids, needs, route, short), `panels` (ids, titles, step), `presets` equal the frame's (the frame's layout file is read from `docs/`); browser suite as blocks 52-54 (three sizes, four palettes, no blank canvas, no text over text, numbers read from the page equal to the engine's).

- **Block 98 -- Processing page** (replaces blocks 52, 53 for new projects). Depends on 86, 96.
- **Block 99 -- Neuronal dynamics page**. Depends on 87, 96.
- **Block 100 -- Network diagnostics page**. Depends on 88, 96.
- **Block 101 -- Posteriors page** (replaces block 54's page; the old routes retired when 98 and 101 pass). Depends on 89, 92 (load only), 96.
- **Block 102 -- Embeddings page**. Depends on 90, 96.

### WAVE P2 -- after the user's choice of looks (U14 / V19; 2 implementers)
- **Block 103 -- front page** (projects, sources, workflow, Summary and saving, opening) in the chosen look. Depends on 94, 97.
- **Block 104 -- model builder** in the chosen look, Three.js per Q20. Depends on 95, 96.

### WAVE C -- the independent check (1 to 2 Opus testers; never the orchestrator's model)
- **Block 105 -- the final check**: the integration-tester procedure of the `scientific-coding` skill over the assembled application; one real project with two labelled batches; every layout's numbers against the pipeline's functions called directly; every key written equal to block 81's table; the change report (directive 8).

Concurrency: 2 cores / 7 GB. E1 5, E2 5, E3 4, S 3, P 5, P2 2, C 1-2. Implementers write code at once but heavy suites serialise under `flock /tmp/heavy.lock`; P's browser suites are the bottleneck (blocks 52-54 took 61-425 s each) -- expect P to be wall-clock bound by the lock.

---

## C. THE CONFIGURATION

Values from the latest layout files on their branches (`wt-m-*2`); "EXISTS" names where; my proposal in the last column.

| Layout | Key (frame) | Default | Range / options | Unit | Exists? | Proposal |
|---|---|---|---|---|---|---|
| Processing | processing.extraction.preprocessing.bandpass_filter | "300-3000" | off, 300-3000, 300-5000 | Hz | EXISTS in another shape: `schema.PREPROCESSING_PARAMS["bandpass_filter"] = (freq_min, freq_max, filter_order)` inside `extraction.preprocessing` (a list of steps) | RENAME to the schema's structure: `processing.extraction.preprocessing` = list of `{name, params}`; the chips set freq_min/freq_max; add filter_order (Q21) |
| Processing | ...preprocessing.common_reference.operator | "median" | none, median, average | - | EXISTS (`PREPROCESSING_OPERATORS`) | accept inside the list; add `by` ("all" / "probe_row", `PREPROCESSING_BY`) -- Q21 |
| Processing | processing.extraction.detection.detect_threshold | 5.0 | 2-15, step 0.5 | x noise | EXISTS (`DETECTION_DEFAULT`) | accept |
| Processing | ...detection.exclude_sweep_ms | 1.0 | 0.05-3 | ms | EXISTS | accept |
| Processing | ...detection.method | by_channel | fixed | - | EXISTS | accept (fixed) |
| Processing | ...detection.peak_sign | neg | fixed | - | EXISTS | accept (fixed) |
| Processing | processing.extraction.mfr_threshold_hz | 0.1 | 0-2 | Hz | EXISTS (`EXTRACTION_KEYS`) | accept |
| Processing | processing.extraction.mfr_max_hz | 0 ("none") | 0-20 | Hz | EXISTS but None = none (`EXTRACTION_OPTIONAL_KEYS`) | accept the key; store None for "none", not 0 |
| Processing | processing.extraction.n_subsets | 9 | 1-16 | - | EXISTS | accept |
| Processing | processing.extraction.electrodes_per_subset | 9 | 1-16 | - | EXISTS | accept |
| Processing | processing.excluded_electrodes | [] | ids | - | engine setting `excluded` (block 68), not a key | accept |
| Processing | processing.extraction.w_size_s | 0.02 | 0.001-0.1 | s | EXISTS | accept |
| Processing | processing.extraction.gaussian_window_s | 0.04 | 0.001-0.2 | s | EXISTS | accept |
| Processing | processing.windows.window_bins | 256 | 16-1024, multiples of 16 | bins | EXISTS as manifest `W` (and `EXTRACTION_VS_BANK_NAMES` "W", workbench setting "W") | RENAME `processing.W` (GD7: no new key for a thing that has one) |
| Processing | processing.bursts.max_begin_isi_s / max_end_isi_s / min_ibi_s / min_duration_s / min_spikes | 0.17 / 0.3 / 0.2 / 0.01 / 3 | 0.01-1 / 0.01-1 / 0-1 / 0-0.5 / 2-10 | s / s / s / s / - | EXISTS (`bursts.DEFAULTS`, same names) | accept |
| Processing | processing.histograms.bins | sturges | sturges, sqrt, fd | - | PROPOSED | accept (values = `numpy.histogram_bin_edges` names) |
| Processing | processing.histograms.kde_factor | 0 (none) | 0-2 | - | argument `c` of `analysis.kde` | accept |
| Dynamics | dynamics.rates.bin_s | 0.02 | 0.005-0.1 | s | PROPOSED | accept |
| Dynamics | dynamics.rates.smoothing_s | 0.1 | 0.01-0.5 | s | PROPOSED | accept (Q10) |
| Dynamics | dynamics.span.start_s / end_s / to_end | 0 / 20 / true | 0-299 / 1-300 / bool | s | PROPOSED | accept; ranges from the subject's duration, not constants |
| Dynamics | dynamics.electrodes | [] (all active) | ids | - | PROPOSED | accept |
| Dynamics | dynamics.pca.standardise | false | bool | - | PROPOSED | accept |
| Dynamics | dynamics.pca.n_components | 3 | 1-10 | - | PROPOSED (sklearn `n_components`) | accept |
| Dynamics | dynamics.pca.variance_fraction | 0.8 | 0.5-0.99 | fraction | PROPOSED | accept (fraction, shown %) |
| Dynamics | (none in frame) network-burst rule threshold 5 % | 0.05 | - | fraction | NOT A KEY (constant in the frame) | ADD `dynamics.network_bursts.min_fraction` if Q11 keeps the rule |
| Diagnostics | diagnostics.heldout.set | test | test, calibration | - | PROPOSED; related `split.fractions` exists | ask Q7 which sets exist in the evaluation's arrays |
| Diagnostics | diagnostics.draws.per_observation | 100 | 50 or 100 (step_only) | draws | EXISTS as `n_post` in `ev_config.py` ("posterior draws per row") | RENAME `diagnostics.n_post`; range from what the arrays hold |
| Diagnostics | diagnostics.coverage.band_level | 0.95 | 0.5-0.999 | fraction | PROPOSED | accept |
| Diagnostics | diagnostics.sbc.bins | 10 | 5-40 | - | PROPOSED | accept |
| Diagnostics | diagnostics.sbc.band_level / family_level | 0.99 / 0.95 | 0.5-0.999 | fraction | PROPOSED | accept |
| Diagnostics | diagnostics.tarp.band_level | 0.95 | 0.5-0.999 | fraction | PROPOSED | accept |
| Diagnostics | diagnostics.contraction.threshold | 0.05 | 0-0.5 | - | PROPOSED | accept |
| Diagnostics | diagnostics.local.n_neighbors | 50 | 10-100 | - | argument of `npe_local.local_coverage_test` | accept |
| Diagnostics | diagnostics.local.band_level | 0.95 | 0.5-0.999 | fraction | PROPOSED | accept |
| Diagnostics | diagnostics.embedding.variance_fraction | 0.9 | 0.5-0.99 | fraction | PROPOSED | accept |
| Diagnostics | diagnostics.information.threshold | 0.05 | 0.01-0.5 | - | PROPOSED | accept |
| Diagnostics | diagnostics.replicate.correct_mc | true | bool | - | argument `correct_mc` of `replicate_statistic` | accept |
| Posteriors | inference.span.start_s / end_s | 0 / T_rec | 0-T_rec | s | PROPOSED (Session's `t0`, `t1`) | accept |
| Posteriors | inference.n_post | 100 | 50-200, step 10 | draws | EXISTS (`schema.SAMPLE_KEYS`, `ev_config.py`) | accept the name; default = the bundle's `sample.n_post`; must be a multiple of M (`infer.run` refuses otherwise): range and step from M |
| Posteriors | inference.seed | 4242 | 0-99999 | - | EXISTS (`sample.seed`) | accept; default = the bundle's |
| Posteriors | inference.summaries.bins | 25 | 10-60 | - | PROPOSED | accept |
| Posteriors | inference.conditional.point | median | median, draw | - | PROPOSED | accept (Q1: "median draw" must be defined) |
| Posteriors | inference.conditional.draw | 0 | 0-(n x n_post - 1) | - | PROPOSED | accept; range from the inference kept |
| Posteriors | inference.conditional.n_draws | 20 | 5-60 | draws | PROPOSED | accept |
| Posteriors | inference.conditional.grid | 32 | 16-48 | points per axis | sbi's argument is `resolution` (default 50) | RENAME `inference.conditional.resolution` |
| Posteriors | inference.ppc_draws | 100 | 10-100 | windows | EXISTS (`ev_config.py`; refused when > n_post) | accept; add the ev_config cross-check |
| Posteriors | inference.ppc.alpha | 0.05 | 0.01-0.2 | - | PROPOSED | accept |
| Embeddings | embeddings.tsne.perplexity | 30 | 10-50, step 10 | - | PROPOSED (sklearn `perplexity`) | accept; on the app any value in range (the frame's step_only came from precomputed data) |
| Embeddings | embeddings.tsne.trustworthiness_k | 10 | 2-50 | - | sklearn `n_neighbors` | RENAME `embeddings.tsne.trust_n_neighbors` (one spelling of neighbours across layouts) |
| Embeddings | embeddings.gate.factors | 0.25,0.5,1,2,4 | three choices | x median distance | EXISTS in the bundle's `gate.factors` (`schema.GATE_KEYS`) | per Q8 |
| Embeddings | embeddings.gate.n_reference | 400 | 50-400 | - | EXISTS as `gate.n_ref` (`GATE_KEYS`) | RENAME `embeddings.gate.n_ref` |
| Embeddings | embeddings.gate.n_null | 400 | 50-400 | windows | EXISTS (`gate.n_null`) | accept |
| Embeddings | embeddings.gate.alpha | 0.05 | 0.001-0.2 | - | EXISTS (`gate.alpha`) | accept |
| Embeddings | embeddings.witness.grid | 36 | 12-64 | cells a side | argument `grid` of `witness_null_map` (default 100) | accept |
| Embeddings | embeddings.witness.n_null_draws | 200 | 20-400 | - | argument `n_null` of `witness_null_map` | RENAME `embeddings.witness.n_null` |
| Embeddings | embeddings.witness.level | 0.95 | 0.8-0.999 | fraction | argument `level` | accept |
| Embeddings | embeddings.neighbours.k | 5 | 1-10 | - | sklearn `n_neighbors` | RENAME `embeddings.nearest.n_neighbors` (spelling as `diagnostics.local.n_neighbors`) |
| Front page | project.name, project.folder | - | - | - | PROPOSED | accept, in `project.json` |
| Front page | data.recordings[] = {label, path}, data.simulations[] = {label, path}, data.model | - | - | - | PROPOSED | accept, in `project.json` |
| Front page | run.route | local | local, hpc (cluster) | - | PROPOSED | accept |
| Front page | summary.batches / show / contents | all / side / all five | pooled, side, both | - | PROPOSED | accept (in `project.json` or the tool config: Q15) |
| Front page | export.sets[] {name, batches, contents, formats.figures/tables/arrays, with_config, with_project_file, destination} | - | PNG/SVG/PDF; CSV/Parquet; NPZ/HDF5 | - | PROPOSED | accept the keys; formats per Q19 |
| Front page / builder | the pipeline's keys (`paths.*`, `envs.*`, `search.*`, `best_fit.*`, `search.gp_seed`, `.train_seed`, `.gp_noise_sigma`) | - | - | - | EXIST (`hpc/pipeline/config.py` SCHEMA) | unchanged; written to the pipeline's own file (its `validate` refuses unknown keys: config.py `validate`, "unknown key (not in the schema)") |

Two notes for the orchestrator: (1) `sbitool/schema.py` holds no `processing` / `dynamics` / `diagnostics` / `inference` / `embeddings` section; "EXISTS" above means the quantity exists under another root (the bundle's extraction, sample, gate) or as a function's argument; (2) the frames' README of Network diagnostics still says levels are written "as percentages", while its layout on `wip/frame5-diag2` stores fractions (`levelParam(..., 0.95, ...)`): the README is stale.

---

## D. THE SCIENCE TO SETTLE BEFORE ANY LOGIC (directive 3)

Each with options, my recommendation and its basis. Tags: [read here] = file read in this session; [frame] = the frame's own choice; [own reasoning].

1. **Conditional distributions from the flow (V14.5).** The frame computes them exactly from a known Gaussian mixture (post_core.js; README "the conditionals exact"). The real posterior is an ensemble of flows per window. (a) Density: the ensemble mixture q_E(theta | x_w) of ONE window w, or the mixture over every window of the span (the frame's)? (b) Coordinate of the grid: the flows' coordinate (block 35's, "bounds not applied", infer.ARRAYS comment), logit, or physical? (c) "The median draw": the draw nearest the coordinate-wise median (which metric?), or the coordinate-wise median itself (not a draw; may sit in a low-density region)? (d) Grid limits: the prior's bounds. Recommendation: (a) one window, chosen in the Windows panel, default the window whose gate p is largest -- a conditional of the mixture over windows is a conditional of a mixture of different x, which Goncalves et al.'s Fig. 6 does not show [own reasoning]; (b) the flows' coordinate, drawn mapped to physical; (c) the draw minimising the Mahalanobis distance to the coordinate-wise median under the draws' covariance [own reasoning]; computed with `sbi.analysis.eval_conditional_density` / `conditional_corrcoeff` [read here: present in sbi 0.27]. Cost: see block 85.

2. **Correlation coordinate.** Frame: z = logit(u) (README "Choices and limits"). Options: unit box u, logit, physical, log-physical. Recommendation: the same coordinate as Q1(b) for all of Pairs, Correlation matrix and Conditional correlations, so the marginal and conditional matrices are comparable [own reasoning].

3. **Stiff and sloppy directions.** Frame: eigen-decomposition of the posterior covariance of ln(theta) where the prior's range is positive, else theta / range width, "standing in for the Fisher matrix" (README provenance: own). Transtrum et al. (cited in the frame, doi 10.1063/1.4923066) define sloppiness on the Fisher information. Options: keep the frame's stand-in (labelled own), or the inverse covariance (posterior precision) in log-parameters (equivalent eigenvectors, inverted eigenvalues). Recommendation: keep it, labelled as a stand-in, per window as Q4 [own reasoning].

4. **Pooled vs per-window structure.** Frame: Marginals, Pairs, Correlations on "the mixture, with equal weights, over every window and network of the span". The pipeline's own note says that mixture "is not the posterior of the recording's parameter given its windows" (`infer.MIXTURE_NOTE`) [read here]. Correlations of a mixture over windows mix between-window spread into "correlation". Options: pooled (as frame), per window, both with a switch. Recommendation: per window for Pairs / Correlations / Stiff-sloppy / Conditionals; pooled only for Marginals, labelled with MIXTURE_NOTE [own reasoning].

5. **Posterior predictive check (V14.6).** Frame: Processing's spike features (firing rate, burst rate, ISI variability) of simulated windows from an illustrative generator, at ONE reference window, tail probability against `inference.ppc.alpha`. The pipeline's evaluation PPC: `ev_sample.ppc_set` (draws evenly spaced), `ev_simulate.windows_at` (one simulated IFR window per draw, fresh nuisance, no gap), `ev_simulate.fixed_stats` (eight statistics: mean, sd, max, q90, burst_frac, acf1, skew, roughness), `ev_metrics.ppc_block` (rank, 5-95 % range, fraction outside) [read here]. Spike-level features need spike trains re-detected "as the bank's simulations were" (SPEC sec. 8 Q-R6, open). Decide: (a) features: the eight fixed statistics (exists) or Processing's spike features (needs the simulator's spikes and a re-detection contract); (b) which windows: one chosen window, every window of the span, or a sample; (c) the tail probability: two-sided 2 min(F, 1 - F) from the rank, or the 5-95 % rule of `ppc_block`; multiplicity over features (none / Bonferroni / Holm via `npe_diagnostics.holm_bonferroni`); (d) prior predictive: the bank's own windows (already prior simulations) or new simulations; (e) runs: HPC only (as frame and GD6). Recommendation: (a) the eight fixed statistics; (b) every window of the span, summarised, with one window drawn in detail; (c) two-sided rank tail with Holm over the eight; (d) the bank's windows; (e) HPC only, results loaded [basis: the pipeline's existing PPC; the rest own reasoning].

6. **Local calibration.** Posteriors' frame: "a nearest-neighbour stand-in, experimental"; Diagnostics' frame: the k-NN estimate of `npe_local.local_coverage_test` "without its null test". The method is Zhao et al.'s LCT (README: Zhao, Dalmasso, Izbicki, Lee 2021); `npe_local.local_coverage_test(hpd, Z_cal, Z_eval, alpha_grid, n_null, n_neighbors, ...)` needs HPD values of a CALIBRATION set of simulations with their embeddings, which the bundle does not hold [read here]; RESULTS_LAYOUTS says "two checks open (L7, L8): show as experimental". Options: (a) drop from this step; (b) compute from the evaluation's arrays loaded from the cluster (HPD from `logq_draws` / `logq_ref`, `Z_cal` = their z) with the null test; (c) a cluster step. Recommendation: (b), marked experimental, both layouts on the same computation.

7. **Network diagnostics: where the held-out arrays come from.** The bundle holds `evaluation/sim.json` (a summary) and the gate's embeddings only; the arrays every panel needs (theta_true, posterior draws, logq, z of held-out simulations) are the evaluation's `<stem>_sim.npz` and the sample npz on the cluster [read here: `ev_rec_metrics.py` line 522, `ev_sample.py`]. Options: (a) Load results: the evaluation's metrics and sample folders copied into `results/diagnostics/`, the tool recomputing bands, levels and summaries from the arrays at the chosen parameters; (b) compute locally from a held-out bank given as a labelled simulations source plus the bundle (sampling n_post x n_obs x M on CPU); (c) both (a) by default, (b) when a bank is given. Also: what are "Test split" and "Calibration split" in the pipeline's terms (the evaluation's rows are the report split of split seed 1, Q-E2)? Recommendation: (c); the two sets named as the evaluation names them. Also export a small `evaluation/arrays.npz` into future bundles (a block 41 amendment) -- for the user to decide, not this step.

8. **The discrepancy test of Embeddings vs the model's gate.** Posteriors' "Misspecification check" is `infer.run`'s gate: `ev_gate.gate(z_ref, z_rank, z_null, z, factors)` per window, parameters fixed by the bundle [read here]. The Embeddings frame computes its own test with `npe_misspec.bandwidth_grid`, `mmd2_multiscale`, `_pvalue`, `_one_gate` (R = 1) and adjustable n_reference, n_null, factors, alpha (emb_data.py lines 21-23) [read here]. Options: (a) Embeddings shows the bundle's gate (keys fixed, read from the bundle; the frame's parameters become `fixed`); (b) a recording-level `npe_misspec.misspecification_gate` (group-aware: groups = subregions? cultures?) with the reference = the bundle's `z_ref` (so no bank needed; n_ref <= its N) and the null from `z_null`; (c) (b) with a bank's embeddings computed by the encoder. Recommendation: (b), and the information panel says how it differs from Posteriors' per-window gate; groups = the recording's subregions [own reasoning, to confirm].

9. **Witness and null-referenced map.** `npe_misspec.witness_null_map(z_sim, z_real, outdir, groups, method, bandwidths, n_null=200, grid=100, level=0.95, ...)` writes a PNG and an npz to `outdir` [read here]; it is 2-D ("pca" or "contrast"); the frame extended the contrast plane to a third axis (emb_data.py line 17-18) and draws the field "on the floor" in 3D. Options: (a) call the pipeline's function with `outdir` = the step's results folder and read its npz (library first; a figure file is written as a side effect); (b) ask sci/pipeline for a pure function (another chat's branch); (c) reimplement (refused by directive 1). Groups: the whole recording as one group (frame) or subregions. Recommendation: (a), groups as Q8; the third contrast axis kept as the frame's custom extension, stated.

10. **Population rates and PCA (Dynamics).** Frame: per electrode counts in bins of 0.02 s, Gaussian smoothing sigma 0.1 s (`gaussian_filter1d`, reflect), centred, optionally standardised, SVD; active electrodes = mean rate >= 0.1 Hz (Processing's partition rule); source of the approach Cunningham and Yu 2014 (abstract only, per the frame). The model's own input is the extractor's IFR per SUBREGION (`windows.traces`), a different smoothing (`gaussian_window_s` 0.04 s). Options: (a) the frame's per-electrode rates (as written); (b) the extractor's IFR per subregion (what the networks see); (c) both. Also: the active threshold tied to `processing.extraction.mfr_threshold_hz` or its own key. Recommendation: (a) as the frame, with the threshold read from Processing's key (one rule for "active"), and say in the information panel that it is not the model's input [own reasoning].

11. **The recording-level burst rule (Dynamics).** The frame's own rule: an interval in which at least 5 % of the active electrodes are inside one of their own MaxInterval bursts at once (dynamics/README, "This rule is the frame's own"). Options: (a) keep it, as a parameter `dynamics.network_bursts.min_fraction` (default 0.05), labelled own; (b) adopt a published network-burst detector (candidates exist in the MEA literature; NONE was read here -- it must be grounded through PubMed / the knowledge base, full text, before being chosen); (c) show the electrodes' bursts only, no recording-level bursts. Recommendation: (a) now, (b) as an idea for the log.

12. **Levels stored as fractions.** An [orchestrator] rule (kit README addition (7), "Levels are FRACTIONS in the configuration of every layout"), shown as percentages. It changes what the user reads in the configuration file. Recommendation: confirm as is.

13. **"Stale" when a step ran on the cluster.** The kit compares the parameters a result was computed with (`S.ran[step].params`) with the current ones. For cluster results, the only trustworthy record is what the job wrote. Options: (a) block 82's record carries the section's values and the inputs' sha256 (recording, bundle, bank), and staleness compares those; (b) trust the job's submission time. Also: a change made while a cluster job is out: the loaded result is then Stale at once. Recommendation: (a) [own reasoning].

14. **What a project's folder holds, and where caches go.** V16.5: every generated file inside the project. Today block 58's store writes `sbitool_cache/` BESIDE the recordings (`cache.default_root(recordings_folder, recording_name)`) [read here] and `infer --out` goes anywhere. Decide: (a) store moves to `<project>/processed/<label>/` (detections, envelopes) and `analysis/<label>/`; (b) ONE tool configuration file `config/sbitool.json` with the five sections, and the pipeline's own file `config/pipeline.json` separately (the pipeline refuses unknown keys); `project.json` holds project, data, run, summary, export; (c) the list of recent projects: the one file outside any project (e.g. under the user's home), or kept by the browser only. Recommendation: (a), (b), and (c) in the browser's localStorage, so the tool writes nothing outside a project [own reasoning].

15. **Results computed on the cluster: how they come back.** The tool never connects to the cluster (sec. 2.9: an SSH tunnel for `view` only). Options: (a) the job writes block 82 records under its own `--out`; the user copies that folder back (rsync / scp) into the project; "Load results" takes its path; (b) the tool fetches over SSH (new trust surface). Recommendation: (a).

16. **Which extraction governs Posteriors' windows.** The model was trained on the bundle's extraction (W, bin width, smoothing, detection, preprocessing); the project's Processing settings may differ. Options: (a) the bundle's extraction always governs Posteriors and Embeddings, and Processing's differing keys are shown as Problems (block 61's `compare_with_bank`-style comparison, here against the bundle); (b) Processing's settings govern, refused when they differ. Recommendation: (a) [basis: block 65, "the bundle's preprocessing reaches the reader"].

17. **n_post and seed defaults.** `infer.run` refuses an n_post that is not a multiple of M; the frame's range 50-200 step 10 is a placeholder. Recommendation: defaults the bundle's `sample.n_post` and `sample.seed`; range and step built from M.

18. **Export formats.** Parquet needs pyarrow, HDF5 needs h5py (both NOT installed here). Figures: the kit draws on 2-D canvases; PNG from the canvas is the same drawing; SVG / PDF would need a second drawing code (matplotlib) or a canvas-to-SVG library. Options: add the two packages, or offer CSV / NPZ only; figures PNG only now. Recommendation: CSV + NPZ + PNG in this step; the rest when the user wants them (each a package to add with its licence).

19. **Three.js for the builder.** The builder frame loads Three.js r187 from the canvas's asset (`THREE_URL`); the application serves nothing from another host (block 51) and vendored nothing until now. Options: vendor three.module.js r187 (MIT) under `sbitool/web/vendor/` with its licence; or keep the builder a frame only for now. Recommendation: vendor it, the one exception, recorded.

20. **Processing's defaults.** Frame: band-pass 300-3000 Hz and median reference ON by default; the engine starts with no preprocessing; block 53 offers order 2 when turned on; the schema needs `filter_order` and `by`, which the frame does not show. Decide defaults (on/off, order, by = "all" | "probe_row"). Recommendation: as the frame (on, 300-3000, median), filter_order and by added as parameters with the engine's values (2, probe_row) -- to confirm with the bank's extraction (block 61 compares them).

21. **t-SNE in 3D, contrast's third axis, trustworthiness per dimension.** Frame's choices (emb_data.py). Recommendation: keep, stated as own; the fidelity reported for the dimensions shown.

---

## E. NOT IN THIS STEP

- The LOOK of the front page and of the builder: V19 / U14 are the user's to choose after seeing the four frames; blocks 103-104 wait for it. Their engines (80, 94, 95, 97) are look-independent and go ahead.
- Whitening: computed nowhere (plan v19); the frames do not ask for it.
- Parameter names: the loaded model's data (D-241); the app reads `manifest["parameters"]["names", "units", "bounds"]` (`schema.PARAMETER_KEYS`); the frames' placeholder table is never shipped.
- Running the PIPELINE (search, training) from the front page on this computer: block 55 / 56 exist, but the frame itself says it is "proposed" (gen3.py `localNote`); not in this step unless the user asks.
- The PPC's spike-level features and the simulator's re-detection contract (SPEC sec. 8 Q-R6).
- A published network-burst detector (Q11 (b)): an idea for the log.
- Signing or authenticating bundles (SPEC sec. 8 Q-T5).
- Moving the old pages (blocks 52-54): kept until blocks 98 and 101 pass, then retired in one commit (no deletion without the user's yes: they are the user's reviewed work).

---

## F. RISKS AND THE ORDER TO REDUCE THEM

1. **The kit's run is synchronous and simulated** (kit_core.js lines 132-146). The whole application hinges on an async host. SPIKE FIRST: block 96's kit amendment (`steps[].run` returning a promise) on the kit demo with a fake engine, before any page block starts. If the kit cannot take it without changing every layout, the plan changes.
2. **Frames not merged / kit still moving** (plan v37: layouts on branches, a kit commit open). Freeze one kit commit (U2) before block 96 copies it; every later kit change goes through docs first, then a copy with a check that the copies equal the kit's files.
3. **Conditionals' cost on CPU** (block 85): pairs x resolution^2 x M members x n conditions. Measure first on block 49's fixture bundle (23 parameters at resolution 32: 253 pairs x 1024 points x M) before fixing defaults; this is the second spike.
4. **Diagnostics without arrays** (Q7): if the evaluation's arrays are not obtainable for the user's bundle, the layout is empty on real data. Test first on REAL data: the LindDUP evaluation recently run on the cluster (commits 19600aa to 021f9ec, `projects/linddup/linddup_rec_eval.json`) -- ask the user for its `metrics/` and sample folders.
5. **The store moving into the project** changes block 58's behaviour used by blocks 68 and 52-54; keep the old default for the command lines without a project, and test both.
6. **Processing on real recordings at scale**: block 53 never ran a recording with more than 64 electrodes (its NOT RUN); the frames assume 120 electrodes. Test Processing's engine on one real raw recording of the user's (the MaxWell / MEA files the adapters read) early, in wave E2.
7. **The pipeline's functions with side effects** (`witness_null_map` writes PNGs; `_project_2d` and `_one_gate` are private): pin the `hpc/` commit the tool imports, and list every private function used in the SPEC entries.
8. **Two cores**: the browser suites of wave P (61-425 s each under the lock in V7/V8) will serialise; budget for it, run the engines' suites first.
9. **Packages**: sbi 0.27's `conditional_corrcoeff` API, scikit-learn 1.9.1's `TSNE` / `trustworthiness` must be the cluster environment's too for the HPC route (block 91): check `hpc/requirements.txt` against the versions here before writing job texts.

Order: wave 0 (freeze frames) -> spikes (kit async host; conditionals cost) -> E1 (80, 81, 82, 83, 84 in parallel; 85 after the cost spike) -> real-recording test of 86 -> E2 -> E3 -> S -> P -> the user's look choice -> P2 -> C.

### Critical Files for Implementation
- /home/claude/tool/docs/tool/prototype/frames/shared/kit/kit_core.js (and its README.md): the run engine to make asynchronous
- /home/claude/tool/sbitool/session.py: Posteriors / Embeddings engines (z, density, project recordings)
- /home/claude/tool/sbitool/workbench.py: Processing engine (sources, stages, store root)
- /home/claude/tool/sbitool/server.py and /home/claude/tool/sbitool/web/shell.js: the project-aware server and the routes
- /home/claude/tool/sbitool/schema.py and /home/claude/tool/hpc/npe_misspec.py, /home/claude/tool/hpc/npe_local.py, /home/claude/tool/hpc/pipeline/evaluation/ev_sample.py (the pipeline functions the engines call)
- Frame sources to port: /home/claude/wt-m-proc2, wt-m-dyn2, wt-m-diag2, wt-m-post2, wt-m-emb2 (docs/tool/prototype/frames/<layout>/<layout>_layout.js), /home/claude/wt-m-main3/docs/tool/prototype/viewer/gen3.py
