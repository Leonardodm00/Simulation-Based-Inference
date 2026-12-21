# LindDUP: the window test -- uniform 3x3 patches and per-electrode equalisation (D-257)

| Date | Change |
|---|---|
| 2026-12-21 | amendment 8 (D-304 `[orchestrator]`; the data set's names, so that the tool builds another cohort's bank -- first use: DUP15 DIV 35, D-302). Three optional keys of sec. 4, LindDUP's values when absent, so that LindDUP's configuration and its results are unchanged: `dataset_tag` ("linddup"): the bank folders `<tag>_real` and `<tag>_sim` and the project file `<tag>.json` of every variant (it is the `dataset` of the base pipeline config, whose simulated bank `<banks_root>/<tag>_sim` must exist); `recordings_map_root` ("extracted_v2"): the first path component of the recordings map's `extracted_path` keys; `manifest_sha256_prefix` may be `*`, which pins no manifest (a cohort extracted for the first time; the digest is still written to `bank_report.json` and the sidecar). Each name is letters, digits and `_` only (WtRefuse otherwise). [after the independent check `specs/test_reports/2026-12-21_1900_incremental.md`, M2] A `dataset_tag` given in the configuration must equal the base pipeline config's `dataset` (WtRefuse before anything is read); an absent tag is not checked, as before. No change to (P1)-(P5), (W1)-(W9) or any number. Blocks: wt_common (`load`, `variant_paths`, `DEFAULT_DATASET_TAG`, `DEFAULT_MAP_ROOT`, `MANIFEST_ANY`), W3 (`build`: the map's key, the simulated bank's folder, the manifest check). Test: `test_smoke_wt_bank.py::test_dataset_names` (the default names; another tag and root give the same rows and `x` as LindDUP's names; four refusals); `test_reference`'s stand-in profile gains `pooling="mean"` (Sbi-extractor Block 15 reads it; the test errored since then). |
| 2026-12-11 | amendment 7, text only, after the independent check of amendments 4-6 (`specs/test_reports/2026-12-11_1457_incremental.md`, PASS WITH ISSUES, 4 NOTEs, 4 spec gaps): sec. 4 gains `region_rule`, `region_reach` and v2's `out_root` (S1, S4); (P2') states how a tie is decided in floating point (F1); W3 states the near_similar sidecar strings and what r, c mean per rule (S2, S3); wt_common's extractor check is per process (F2). No code changed: the v2 bank stands. |
| 2026-12-05 | amendment 6 (D-264, `[user]` 09:26 and a card: 7x7 box, floor kept): the regions need not be 3x3 squares. (P2') added: rule `near_similar`, a seed and the 8 valid electrodes within 3 grid steps (Chebyshev) with rates closest to the seed's; (P3)-(P5) unchanged. Config keys `region_rule` ("square" when absent, v1) and `region_reach`; `out_root` `.../window_test_v2` (v1's banks kept). Blocks affected: W1 (`candidate_regions`, `select_patches(rule, reach)`), W3 (passes them; sidecar text and rule name), wt_common (the keys). |
| 2026-12-05 | amendment 5, after the first davinci run of W3 (job 2113161, 2026-12-05): the job loaded every well and then failed on `bank_export.extraction_provenance`, absent from davinci's Sbi-extractor checkout (older than Block 12, 0b75089, 2026-12-01). wt_common's `use_extractor` now checks every extractor name W3 calls (`EXTRACTOR_API`) and refuses, naming the missing ones; W3's `--submit` (and `--dry-run`) calls it on the login node before writing or submitting anything; oracle (h) added to W3's test. Plumbing only. |
| 2026-12-04 | amendment 4, after the final checks of wave 2 (SBI `specs/test_reports/2026-12-04_1944_incremental.md`, PASS WITH ISSUES; Sbi-extractor's of Block 13, PASS WITH ISSUES): `--seeds` with a repeated seed refused (W5); `retrain.new_tag` restricted to letters, digits and _ (wt_common); sec. 3's scale_convention line brought in line with amendment 3. Plumbing only. |
| 2026-12-04 | wave 2, the contract (D-262, approved 19:33, 10 members): sec. 9 (the retraining), Block W5 (`wt_retrain.py`), amendment 3 (W3: each variant's scale_convention), `sci/device` merged (3fdbd9c); the simulated bank's pooling is Sbi-extractor's Block 13 (branch `sci/pooling`). |
| 2026-12-04 | amendment 2 (D-261, `[orchestrator]`), after the final check `specs/test_reports/2026-12-04_1856_full.md` (PASS WITH ISSUES; F1-F3 MINOR/NOTE, S1-S6): (P1) excludes a zero-rate electrode; a ValueError of W1/W2 in W3 is a refusal; the sidecar's windows text from the config; W4 refuses a non-finite posterior median and reports the wells used; oracle (d)'s h is scipy's kernel radius; the condition labels; look_n_shards 1. Blocks affected: W1, W3, W4. |
| 2026-12-04 | amendment 1 (D-260, `[orchestrator]`): Block W2's oracle (c) corrected (x^E changes by mbar'/mbar when one electrode is doubled; x^N is the invariant), found by W2's implementer and checked by the orchestrator; the length of pool_windows' info arrays stated (every window start). Blocks affected: W2 (its test), W3 (consumes the info). |
| 2026-12-04 | v1, the contract of wave 1 (blocks W1-W4), written by the commentary chat (orchestrator) after the user's approval of 18:41 ("GO on. These are simple things use sonnet agents"): the rule, the mathematics, the files and the oracles. Implementers and final check on Sonnet at the user's request (D-259). |

Branch `sci/window_test` of the SBI repository, from `sci/linddup` 52ee89f
(the first look's code, used unchanged). Decisions: D-252 (the first look),
D-257 (this test), D-259 (the agents' model), in
`docs/project/SBI_decisions_and_ideas_log.md` on `main`.

## 1. Goal

The recordings' windows are the pooled IFR of 9 electrodes whose activity
differs a lot (one hot electrode can dominate the trace). The test asks
whether choosing 9 similarly active, contiguous electrodes and equalising
their weights brings the recorded windows closer to the simulated ones, as
read by the trained ensemble A1 (no retraining), and whether A1's embedding
depends on a window's overall amplitude at all.

Deliverables:
1. New recording banks of LindDUP (30 wells, 17 control, 13 DUP), one per
   variant: 3 patches per well, the 6 windows of 180 s of each patch (18
   rows per well), in the arm-R contract of the existing real bank, so that
   the first look (D-252) runs on them unchanged.
2. For each variant, the first look's outputs (draws, embeddings, J and S)
   -- produced by the existing first look on davinci; no code here.
3. A comparison: the gate's flagged share and statistic per well and per
   condition, the agreement of a well's windows on the six readable axes,
   and the shift of embedding and posterior when a window is rescaled.

Out of scope: retraining (D-257 (3): only if necessary, later), figures,
the simulated bank (unchanged).

## 2. Mathematics

Notation, for one well w (the subscript w is dropped where it is fixed):

| Symbol | Meaning | Type, units |
|---|---|---|
| e | an electrode: the integer index k of its file `ptrain_<k>.mat` | int |
| E_w | the electrodes with a file in the well's raw folder | set of int |
| g(e) = (r_e, c_e) | the electrode's grid row and column: `electrode_coords(e, grid_width, index_base)` of the extractor | (int, int), 0-based |
| S_e | the spike times of e: the loader's sample indices / fs_raw | float64 array, s |
| T_rec | the recording's duration, the loader's (n_samples / fs_raw) | float, s |
| Delta_t, sigma_sm | the IFR bin width and smoothing width: the cohort manifest's `w_size` and `gaussian_window` | float, s |
| K | the bins of the recording: int(T_rec / Delta_t) (compute_ifr_trace's rule) | int |
| W | the bins of a window: round(t_win / Delta_t), t_win the pipeline's `bank.t_win_s` (180 s) | int (18,000) |
| theta_lo, theta_hi | the manifest's `mfr_threshold` and optional `mfr_max` (None = no upper end) | float, Hz |

### 2.1 The patches (block W1)

(P1) MFR_e = N_e / T_rec, N_e the spike count of e over the recording
(the extractor's `mean_firing_rates`), in Hz. e is valid iff MFR_e > 0
and theta_lo <= MFR_e and (theta_hi is None or MFR_e <= theta_hi), both
ends of the band inclusive (the extractor's rule, Block 11, plus MFR_e > 0
[amendment 2, D-261]: a silent electrode is never valid, so (P3) never
takes ln 0; with LindDUP's theta_lo = 0.1 Hz the set is unchanged). V_w =
the valid electrodes.

(P2) The patch at (r, c) is P(r, c) = { e in E_w : r <= r_e <= r + 2 and
c <= c_e <= c + 2 }. It is a candidate iff it holds 9 electrodes, all
valid.

(P2') [amendment 6, D-264; rule `near_similar`, the default of v2] For
each valid seed e0: N(e0) = { e in V_w, e != e0 : max(|r_e - r_e0|,
|c_e - c_e0|) <= reach } (reach 3: a 7x7 box). If |N(e0)| >= 8, the
candidate is e0 and the 8 of N(e0) with the smallest |ln MFR_e -
ln MFR_e0| (ties by (r_e, c_e)); its (r, c) is the seed's. [amendment 7,
F1] The distance is the float64 value of |ln MFR_e - ln MFR_e0| as numpy
computes it, and a tie is an exact equality of two such values: two
electrodes at the same ratio above and below the seed (rates 2 and 8
around 4) can differ by one unit in the last place and are then ordered by
that difference, not by (r_e, c_e). Either electrode is at the same
distance in exact arithmetic, the choice is deterministic and independent
of the input order, so it is accepted. Candidates in
the seeds' (r, c) order; a member set reached from two seeds is kept once,
with the first. Contiguity is not required. (P3)-(P5) apply unchanged, with
"patch" read as "region" and P as the region's member set.

(P3) Its uniformity: u(P) = sqrt( (1/9) sum_{e in P} (ln MFR_e - L_P)^2 ),
L_P = (1/9) sum_{e in P} ln MFR_e (natural log; population standard
deviation, ddof 0). Dimensionless; 0 = nine equal rates; invariant under a
common rescaling of the rates.

(P4) The activity floor: a candidate is eligible iff
median_{e in P} MFR_e >= median_{e in V_w} MFR_e (numpy's median, the
mean of the two middle values for an even count; inclusive). A patch of
nine barely active electrodes would otherwise be the most uniform.

(P5) The selection: the eligible patches ordered by (u ascending, r
ascending, c ascending); the first is taken; then, in that order, every
patch sharing no electrode with those already taken, until n_patches (3)
are taken. Fewer eligible disjoint patches: the ones found (reported); none:
the well gives no row (reported). Patch rank q = 0, 1, 2 in the order
taken; it is the bank's `subregion`. Members in row-major order (r, c),
(r, c+1), ..., (r+2, c+2).

### 2.2 The windows (block W2)

For one patch P and electrode e in P:

(W1) c_e[k] = |S_e intersect [k Delta_t, (k+1) Delta_t)|, k = 0..K-1, by
`numpy.histogram` on the edges `arange(K + 1) * Delta_t` (as
compute_ifr_trace: the last bin is closed). Spike counts per bin.

(W2) s_e = compute_ifr_trace([S_e], params), as float64: the extractor's
primitive (SBI `hpc/dsn/generate_burst_data.py`) on one electrode, i.e.
clip(gaussian_filter1d(c_e, sigma_sm / Delta_t), 0). Spikes per bin.

(W3) Windows back to back from 0: start j W, j = 0..floor((K - W) / W)
(the real bank's `windows_of`, D-056). Six for T_rec = 1200 s.

(W4) m_{e,j} = (1/W) sum_{k = jW}^{jW + W - 1} c_e[k]: e's mean raw count
per bin in window j (spikes per bin).

(W5) F_j = { e in P : m_{e,j} > 0 }, n_j = |F_j|;
mbar_j = (1/9) sum_{e in P} m_{e,j} (all nine, silent ones included).

(W6) Reference, today's pooling on the new patches:
x^R_j[i] = (1/9) sum_{e in P} s_e[jW + i], i = 0..W-1.
Spikes per bin per electrode (D-180), the unit of the training banks.

(W7) Equalised: x^E_j[i] = (1/n_j) sum_{e in F_j} (mbar_j / m_{e,j}) s_e[jW + i].
Each firing electrode's trace is rescaled to the window's mean electrode
rate mbar_j before the average, so every electrode weighs the same and the
window keeps its level: mean_i x^E_j[i] = mbar_j up to the smoothing's
leakage at the window's two ends, as mean_i x^R_j[i] does. Spikes per bin
per electrode.

(W8) Normalised: x^N_j[i] = x^E_j[i] / mbar_j. Dimensionless, mean 1 up to
the same leakage. For a retraining only (A1 was trained on x in spikes per
bin per electrode).

(W9) Rescaled reference: x^{R,a}_j = a x^R_j, a in `scale_factors`
(0.5, 2): the scale test.

A window with n_j = 0 (no spike on the nine electrodes) is dropped from
every variant and counted.

Per-window normalisation (not over the recording): a simulated window is a
whole run, so its level is its own (D-257 plan, approved 18:41).

### 2.3 The comparison (block W4)

Inputs per variant v: the first look's shards (`look_sample_s<k>.npz`:
`well`, `cls`, `subregion`, `window_idx`, `draws` (n, n_post, p) in the
unit box, `z` (M, n, d_z)) and its provenance json (`axes.names`). The
gate's sets: the evaluation's `<stem>_sim.npz` (`gate_role` (n_sim,),
`z_idx` (n_z,), `z` (M, n_z, d_z)), with role_z = gate_role[z_idx].

(C1) The gate: `ev_gate.gate(z_ref, z_rank, z_null, z_test, factors)` with
z_ref = z[:, role_z == ROLE_REF], z_rank and z_null likewise, z_test the
look's z, `factors` the evaluation config's `gate.factors`; T and p per
window as it returns; a window is flagged iff p < alpha, alpha the
evaluation config's `gate.alpha` (ev_rec_metrics' rule, D-164). Nothing of
the gate is recomputed by hand.

(C2) Per well: n windows, the share flagged, mean T.

(C3) Agreement on the readable axes A (`readable_axes`: Sigma, tauA,
Omega_d, g_ampa, g_nmda, delta_gA; contraction 0.62-0.79 on held-out
simulations, REC_REPORT.md): mu_{i,a} = the median over window i's
n_post draws on axis a (unit box); per well, s_{w,a} = the standard
deviation (ddof 1) of mu_{i,a} over the well's windows; per condition, the
median over wells of s_{w,a}, and of the mean over a in A of s_{w,a}.
Smaller = the windows of a well agree more. [amendment 2, D-261] A well
with fewer than 2 windows has s_{w,a} undefined (NaN) and is left out of
its condition's medians; conditions.csv gives the number of wells used. A
non-finite mu_{i,a} (a non-finite draw) is a refusal, `REFUSED: <variant>:
<n> window(s) with a non-finite posterior median`, exit 3: it is an
upstream defect, never averaged around.

(C4) Per condition -- "control" (cls = control_cls) and "DUP" (every
other class; the bank's class name is `pathological`) [amendment 2]: wells, windows, the share of windows flagged, the
median over wells of the mean T, the agreement of (C3).

(C5) The scale test, for each scaled variant v = R x a against R, rows
matched on (well, subregion, window_idx): the embedding shift
d_i = (1/M) sum_m ||z^v_{m,i} - z^R_{m,i}|| / D_m, D_m the median
Euclidean distance over all pairs of distinct R windows of member m
(scipy.spatial.distance.pdist); the posterior shift
delta_i = (1/|A|) sum_{a in A} |mu^v_{i,a} - mu^R_{i,a}|; and the change of
the flagged share. Reported as quantiles (5, 50, 95 %) of d and delta per
condition. d near 0 = A1's embedding ignores the amplitude; d near 1 = a
rescaling moves a window as far as the typical distance between windows.

(C6) The baseline: the same (C1)-(C4) on the original first look
(`baseline_look_root`, the bank of 9 subregions x 6 windows). Acceptance on
davinci: its flagged count equals the evaluation's (760 of 1,620 windows,
REC_REPORT.md), which checks (C1)'s wiring end to end.

## 3. Data contracts

- The cohort manifest: `<real.extract_root>/cohort_manifest.json` of the
  pipeline config (with its `.sha256`; digest prefix `manifest_sha256_prefix`
  of wt_config, c925c5106137fe82), read by the extractor's
  `cohort_manifest.read_manifest`; `sim_preprocessing_from_manifest` gives
  (Delta_t, sigma_sm, electrodes_per_subset, ...); `preprocessing` holds
  fs_raw, index_base, grid_width, mfr_threshold, mfr_max (optional);
  `source_format` the ptrain format, variable and name pattern (None =
  the extractor's defaults); `wells` each with `culture`, `out_dir`,
  `T_rec`; `classes`.
- The cohort map: the pipeline config's `real.cohort_map`, read by the
  extractor's `export_windows/cohort_map.read_cohort_map(path, manifest)`
  (donor_of, rep_group_of, excluded, sha256, labels). An excluded well
  gives no row.
- The recordings map: `window_test/linddup_recordings_map.csv` (a copy of
  `docs/project/linddup_recordings_map.csv` on `main` 4ee484b): columns
  `extracted_path` (`extracted_v2/<out_dir>`), `raw_path_new` (relative to
  `raw_root`), `n_electrode_files`. A manifest well is matched on
  `extracted_path` = "extracted_v2/" + out_dir ("/" separators).
- The raw recordings: `<raw_root>/<raw_path_new>/ptrain_<k>.mat`, read by
  the extractor's `load_ptrain_folder(folder, fs_raw, index_base,
  name_pattern, varname, fmt)` (a PtrainInventory: `spikes` {k: sample
  indices}, `fs_raw`, `T_rec`).
- The ids, exactly as the existing real bank (`export_windows/bank_real.py`
  of the extractor, REAL_VERSION 2): well = the well's index in the
  manifest; cls = classes.index(<class folder>); batch = the index of the
  well's root folder in the sorted roots of every manifest well; donor and
  rep_group from the cohort map; realisation_id = well (uint64); nu zeros
  (n, 5) float32; theta (n, 0) float32; contaminated False.
- A bank shard: SBI `hpc/joint/stage1/latent_bank.py` `write_shard(path,
  arrays, sidecar)`, sidecar by `build_sidecar(...)` with arm "R", coord
  "unit_box", param_names [], bounds_theta [], fs 1/Delta_t, w_size
  Delta_t, T_win t_win, W, scale_convention `wt_common.SCALE_CONVENTIONS[pool]` of the
  variant [amendment 3; v1 named the extractor's single `bank_export.SCALE_CONVENTION`],
  generator_sha256 the manifest digest.
- The first look's files: `look_common.sample_paths(look_cfg, k)`; the
  evaluation's `<stem>_sim.npz`: `ev_rec_sample.SIM_ARRAYS`.

Units inside: s for times, Hz for rates, spikes per bin per electrode for
x^R and x^E, dimensionless for x^N, unit box for draws, nats nowhere.

## 4. Configuration: `window_test/wt_config.json`

| Key | Meaning | Value |
|---|---|---|
| `base_pipeline_config` | the pipeline config the first look ran with | `/davinci-1/home/ldellamea/runs/linddup/linddup_for_sbi_tool.json` |
| `base_look_config` | the first look's config | `<checkout>/hpc/pipeline/projects/linddup/first_look/look_config.json` |
| `eval_config` | the evaluation's config (gate factors, alpha) | `<checkout>/hpc/pipeline/projects/linddup/linddup_rec_eval.json` |
| `eval_sim_npz` | the evaluation's simulated-side samples | `/davinci-1/home/ldellamea/runs/linddup/evaluation_rec/samples/A1_A1_sim.npz` |
| `baseline_look_root` | the original first look | `/davinci-1/home/ldellamea/runs/linddup/first_look` |
| `raw_root` | the folder `raw_path_new` is relative to | `.../Phenomenological_finalv1/LindaColloDUP` |
| `recordings_map` | relative to the window_test folder | `linddup_recordings_map.csv` |
| `manifest_sha256_prefix` | the manifest the existing bank used; [amendment 8] `*` pins none | `c925c5106137fe82` |
| `dataset_tag` | [amendment 8] the tag of the variants' folders and project file (`<tag>_real`, `<tag>_sim`, `<tag>.json`); absent = "linddup" | absent (DUP15 DIV 35: `linddupn`) |
| `recordings_map_root` | [amendment 8] the first component of the map's `extracted_path` keys; absent = "extracted_v2" | absent (DUP15 DIV 35: `extracted_dup15div35`) |
| `out_root` | everything written | `/davinci-1/home/ldellamea/runs/linddup/window_test_v2` [amendment 6: v1's square patches stay in `.../window_test`] |
| `n_patches`, `patch_side` | (P5), (P2) | 3, 3 |
| `region_rule` | [amendment 6, 7] "square" (P2) or "near_similar" (P2'); absent = "square" | `near_similar` |
| `region_reach` | [amendment 6, 7] (P2')'s reach in grid steps, an integer >= 1; absent = 3; checked under either rule, used only by "near_similar" | 3 |
| `variants` | name -> {"pool": "R" or "E" or "N", "scale": a} | R, E, N, R_x0p5, R_x2 |
| `look_variants` | the variants the first look is run on | R, E, R_x0p5, R_x2 |
| `look_n_shards` | the first look's shards per variant | 1 [amendment 2: was 2; 4 variants x 1 shard x 48 cores + 4 x 4 = 208 cores, under the user's cap of 250 (D-252)] |
| `readable_axes` | A of (C3) | Sigma, tauA, Omega_d, g_ampa, g_nmda, delta_gA |
| `control_cls` | the control class (the first look's inspect, 10:51) | 0 |
| `jobs.bank` | the bank job | intel, 48 cores, 96gb, 06:00:00 |

`<checkout>` is the SBI checkout the code runs from (wt_common.CHECKOUT).
`wt_common.load(path)` checks every key (WtRefuse on a missing key or a
wrong type) and resolves `<checkout>` and the relative `recordings_map`.

## 5. Layout and data flow

```
window_test/wt_common.py   (orchestrator)  config, paths, imports, atomic writes
window_test/wt_patches.py  W1 (model)      MFRs, grid -> patches        pure
window_test/wt_pool.py     W2 (model)      spike times, patch -> windows pure
window_test/wt_bank.py     W3 (loading)    raw files -> banks, configs, provenance; the job
window_test/wt_compare.py  W4 (analysis)   look outputs -> tables
```

Data flow: W3 calls W1 (`select_patches`) and W2 (`patch_windows`); the
banks feed the first look (unchanged, davinci); W4 reads the looks.
W1 and W2 import nothing of each other.

## 6. Blocks

### Block W1: `wt_patches.py`, the patches (model)

- Module: `hpc/pipeline/projects/linddup/window_test/wt_patches.py`; test
  `hpc/pipeline/tests/test_smoke_wt_patches.py`.
- API (pure functions of their arguments; numpy only; no file, no print):
  - `valid_mask(mfr, lo, hi)` -> (n,) bool: (P1). mfr (n,) float64 Hz;
    hi None = no upper end.
  - `candidate_patches(rows, cols, valid, side=3)` -> list of `Patch`
    (namedtuple `r, c, members`): every (r, c) whose side x side block holds
    side*side electrodes, all valid; members = the positions (indices into
    the input arrays) in row-major order. rows, cols (n,) int.
  - `uniformity(mfr_members)` -> float: (P3).
  - `select_patches(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3)` ->
    (list of `Selected` namedtuple `rank, r, c, members, member_ids, u,
    median_mfr`, dict info): (P1)-(P5); ids (n,) int the electrode
    indices; info = {"n_valid", "well_median_mfr", "n_candidates",
    "n_eligible", "n_selected"}.
- Refuse (ValueError): arrays of different lengths; two electrodes on one
  grid position; a non-finite or negative MFR; side < 1 or n_patches < 1.
  [amendment 2, D-261] `valid_mask` implements (P1) with MFR_e > 0.
  - [amendment 6] `candidate_regions(rows, cols, valid, mfr, size=9,
    reach=3)` -> list of `Patch`: (P2'). `select_patches(..., rule="square",
    reach=3)`: rule "square" (P2) or "near_similar" (P2', size side*side);
    another rule, or size or reach < 1: ValueError. Oracle (f): an
    independent loop rewrite of (P1), (P2'), (P3)-(P5) on 200 random wells;
    nine equal rates scattered in a box come first with u = 0; invariance
    under a common rate factor and input order; disjoint, floor, reach and
    size on every selection; a checkerboard well with no square patch gets 3
    regions.
- Custom code: the patch search (no library function enumerates fixed
  blocks of a sparse grid); `numpy.median`, `numpy.log`, `numpy.std`.
- Oracles: (a) brute force on small grids (5x5 to 8x8, random rates, some
  invalid, some positions missing): every candidate enumerated by a naive
  triple loop, the selection reproduced; (b) known answers: a grid with
  one uniform block of equal rates above the median gives u = 0 and that
  block first; (c) invariances: u and the selection unchanged when every
  MFR is multiplied by a common factor; the selection unchanged by a
  permutation of the input order; (d) disjointness and the floor of (P4)
  hold on every selection; (e) edge cases: fewer than 3 disjoint
  eligible patches; none; mfr_max excluding a hot electrode; ties in u
  broken by (r, c).
- Status: drafted.

### Block W2: `wt_pool.py`, the windows (model)

- Module: `hpc/pipeline/projects/linddup/window_test/wt_pool.py`; test
  `hpc/pipeline/tests/test_smoke_wt_pool.py`.
- API (pure; numpy, scipy through compute_ifr_trace):
  - `electrode_traces(spike_times, T_rec, w_size, gaussian_window)` ->
    (counts (n_e, K) float64, smoothed (n_e, K) float64): (W1), (W2);
    spike_times a list of n_e float64 arrays in s; the smoothing by SBI's
    `compute_ifr_trace` on one electrode at a time (imported through
    `wt_common.ifr_primitive()`), never copied.
  - `window_starts(K, W)` -> list of int: (W3).
  - `pool_windows(counts, smoothed, W, pool)` -> (x (n_kept, W) float32,
    info dict of (n_all,) arrays over every window start of (W3), in start
    order -- `start` int64, `mbar` float64, `n_fired` int64, `kept` bool):
    pool in {"R", "E", "N"}: (W4)-(W8); x holds the kept windows only
    (n_fired > 0), in start order, so x[i] is the i-th start with kept
    True [amendment 1, D-260: the arrays' length stated]. `mbar` in
    spikes per bin.
  - `patch_windows(spike_times, T_rec, w_size, gaussian_window, W,
    variants)` -> dict variant -> (x float32, info): every variant of
    the config ({"pool", "scale"}), x = scale * pool, the same kept
    windows in every variant.
- Refuse (ValueError): no electrode; W < 1; a spike time outside
  [0, T_rec]; an unknown pool. K < W is no error: no window, x of shape
  (0, W) and empty info arrays.
- Custom code: the equalised pooling (W7) (no library function; a
  weighted mean).
- Oracles: (a) reference: x^R equals the extractor's `subregion_ifr` of
  the same members cut at the same windows (`channel_subset_extraction`
  from the extractor checkout), max |diff| <= 1e-5 * max(x^R) (float32
  rounding of the two paths); (b) known answer: nine identical spike
  trains give x^E = x^R and x^N = x^R / mbar; (c) invariance [amendment 1, D-260]: repeating
  every spike of one electrode (its counts doubled exactly) changes x^R,
  leaves x^N unchanged, and changes x^E only by the factor mbar'_j / mbar_j
  (mbar_j averages all nine electrodes, so it moves with the doubled one):
  x^E_j / mbar_j is unchanged (to float32 rounding); (d) levels: with h = int(4.0 sigma_sm / Delta_t + 0.5), the radius of
  gaussian_filter1d's kernel (scipy, truncate 4.0) [amendment 2: was
  stated as ceil(...)], and B_{e,j} the spikes of e in the bins k with
  |k - E| <= h for E either end of window j (jW or (j+1)W; inside or
  outside the window; an upper bound),
  |mean_i x^R_j[i] - mbar_j| <= (1/9) sum_e B_{e,j} / W and
  |mean_i x^E_j[i] - mbar_j| <= (1/n_j) sum_{e in F_j} (mbar_j / m_{e,j})
  B_{e,j} / W, plus float32 rounding (the smoothing moves a spike's unit
  mass across a window edge only within h bins; mode "reflect" loses none
  at the recording's ends); the same for x^N against 1 after division by
  mbar_j; (e) contract:
  shapes, dtypes float32, finite, non-negative; the same kept windows in
  every variant; scale exact; (f) edge cases: a silent electrode in one
  window (n_j = 8); a window with all nine silent (dropped, counted); K
  not a multiple of W (the tail ignored); T_rec shorter than a window.
- Status: drafted.

### Block W3: `wt_bank.py`, the banks (loading and driver)

- Module: `hpc/pipeline/projects/linddup/window_test/wt_bank.py`; test
  `hpc/pipeline/tests/test_smoke_wt_bank.py`.
- Entry: `python3 wt_bank.py --wt-config <wt_config.json> [--ncpus N]
  [--wells i,j,...] [--check-against <existing real shard>]` builds;
  `python3 wt_bank.py --wt-config <...> --submit [--dry-run]` submits the
  build as one job (as `first_look/submit_look.py` submits its jobs: the
  argv file, `hpc/pipeline/evaluation/jobs/eval_run.pbs`, the pipeline
  config's `envs.extract`, resources `jobs.bank`; `--dry-run` prints the
  qsub line only). `main(argv=None) -> int`; `build(wt, ncpus, wells=None,
  check_against=None, log=print) -> dict` (the report). [amendment 5]
  `--submit` and `build` first load the extractor through
  `wt_common.use_extractor`, which refuses a checkout lacking any name of
  `wt_common.EXTRACTOR_API` (the names W3 calls; Block 12 of Sbi-extractor
  or later): a stale checkout is refused at the dry run, not by the job.
  The check imports the extractor's modules by name, so it holds for one
  checkout per process (the command line's case); a second checkout loaded
  in the same process is not re-checked [amendment 7, F2: accepted].
  [amendment 7, S2, S3] Under "near_similar" the sidecar's
  `provenance.window_test.rule` is `near_similar_<side^2>_reach<reach>`
  (`near_similar_9_reach3`) and `latent_spec.windows` ends "<n_patches>
  regions per well of <side^2> electrodes within <reach> grid steps of a
  seed with rates closest to its (D-257, D-264)"; under "square" they are
  `uniform_<side>x<side>` and the v1 text. In `patches.csv`, r and c are
  the block's top-left position under "square" and the seed's position
  under "near_similar".
- Steps: (1) read the base pipeline config, the manifest (digest prefix
  checked), the cohort map, the recordings map; refuse a well of the
  included set without a row in the recordings map, or whose raw folder
  is missing; (2) per included well, in a process pool of ncpus: load the
  raw folder (format from the manifest's `source_format`), check the
  number of files against `n_electrode_files` and T_rec against the
  manifest's (within one bin), MFRs by the extractor's
  `mean_firing_rates`, grid positions by `electrode_coords`, W1's
  `select_patches`, W2's `patch_windows` for every variant; (3) gather
  the rows in (well, patch rank, window) order, the ids of sec. 3; (4)
  `--check-against`: for every well in both, cls, donor, batch and
  rep_group equal the existing bank's, else refuse before writing; (5)
  write, per variant v, `<out_root>/banks/<v>/linddup_real/shard_0000.npz`
  (+ its json) and the symlink `<out_root>/banks/<v>/linddup_sim` -> the
  base config's `<banks_root>/linddup_sim`; per look variant,
  `<out_root>/configs/<v>/linddup.json` (the base pipeline config with
  `paths.banks_root` = `<out_root>/banks/<v>`) and
  `<out_root>/configs/<v>/look_config.json` (the base look config with
  `out_root` = `<out_root>/looks/<v>`, `n_shards` = `look_n_shards`);
  `<out_root>/patches.csv` (one row per selected patch: well, culture,
  cls, rank, r, c, member ids, member MFRs, u, median MFR, the well's
  n_valid, median MFR, n_candidates, n_eligible), `<out_root>/windows.csv`
  (one row per window: well, rank, window_idx, start, mbar, n_fired,
  kept), `<out_root>/bank_report.json`. A folder that already holds a
  shard is refused (a bank is never overwritten). Last line `WT BANK OK`
  (exit 0) or `REFUSED: <reason>` (exit 3); exit 2 on bad arguments. A
  ValueError raised by W1 or W2 on a well is a refusal, `REFUSED:
  <culture>: <message>`, exit 3, nothing written [amendment 2, D-261].
- [amendment 3, D-262] The sidecar's `scale_convention` names the variant's pooling:
  `wt_common.SCALE_CONVENTIONS[pool]` -- "per_electrode_mean" for R (and R x a: the factor is in the
  provenance), "per_electrode_equalised" for E, "per_electrode_normalised" for N (the string of
  Sbi-extractor's Block 13, so the retraining's sim and real banks name one pooling).
- The sidecar of a variant: sec. 3, latent_spec as bank_real's with
  "windows": "W samples back to back from t = 0 (D-056); <n_patches>
  uniform <side>x<side> patches per well (D-257)", from the config
  [amendment 2: was the literal 3 and 3x3], and in the provenance (outside the digest)
  "window_test": {"variant", "pool", "scale", "x_unit", "n_patches",
  "rule": "uniform_3x3", "spec": "specs/LINDDUP_WINDOW_TEST.md"}, per_class,
  n_wells, wells_without_patches, windows_dropped.
- Custom code: none beyond the wiring (the loader, the MFRs, the grid,
  the IFR primitive, the cohort map and the shard writer are the existing
  ones).
- Oracles: on a synthetic cohort built in the test (a temporary extract
  root with a cohort manifest written by the extractor's own
  `write_manifest` or a minimal one the reader accepts, 3-4 wells of a
  small grid, ptrain files written with scipy.io.savemat in the
  manifest's format, a cohort map, a recordings map): (a) the shard reads
  back through `latent_bank.read_shard`/`concat_shards` and the
  evaluation's `ev_rec_data`-style checks (arm R, keys, dtypes); (b) the
  ids equal those `bank_real.build_real` gives the same cohort (cls,
  donor, batch, rep_group, well per well); (c) the x of a row equals W2
  run directly on that patch's spike times; (d) `--check-against` refuses
  a bank whose ids differ; (e) the configs written parse and differ from
  the base only in the two keys; (f) refusals: a missing raw folder, a
  file count mismatch, an existing shard, a manifest digest mismatch;
  (g) `--submit --dry-run` prints one qsub line naming eval_run.pbs, the
  env and the resources, and submits nothing.
- Status: drafted.

### Block W4: `wt_compare.py`, the comparison (analysis)

- Module: `hpc/pipeline/projects/linddup/window_test/wt_compare.py`; test
  `hpc/pipeline/tests/test_smoke_wt_compare.py`.
- Entry: `python3 wt_compare.py --wt-config <wt_config.json> [--variants
  R,E,...]` (default: the baseline and every look variant whose shards
  exist; a missing one is named and skipped); `main(argv=None) -> int`.
- Functions (pure, for the test): `gate_sets(gate_role, z_idx, z)` -> (z_ref,
  z_rank, z_null); `gate_windows(sets, z_test, factors, alpha)` -> dict T,
  p, flag (C1); `well_table(...)` (C2), (C3); `condition_table(...)` (C4);
  `scale_table(...)` (C5).
- Writes under `<out_root>/compare/`: `windows_<v>.csv`, `wells.csv`,
  `conditions.csv`, `scale.csv`, `SUMMARY.md` (the tables of (C4) and (C5)
  as Markdown, the baseline's flagged count beside the expected 760 of
  1,620); last line `WT COMPARE OK`.
- Custom code: the per-well and per-condition aggregation (pandas
  groupby is allowed); the gate is ev_gate's, the flag ev_rec_metrics'.
- Oracles: (a) `gate_windows` on synthetic embeddings equals a direct call
  of `ev_gate.gate` with the role-selected sets; (b) known answer: a test
  set equal to rows of the null set gives the null's p-values; windows
  far from the reference are flagged; (c) the scale test: z^v = z^R gives
  d = 0 and delta = 0; z^v = z^R + a shift of norm D_m gives d = 1;
  (d) agreement: windows with identical draws give s = 0; (e) rows matched
  on (well, subregion, window_idx) whatever their order; (f) a missing
  variant is skipped and named; the baseline's count is printed.
- Status: drafted.

## 7. On davinci (after the merge; the handoff gives the exact lines)

1. `git fetch && git checkout sci/window_test` in `~/SBI_look`.
2. `python3 .../window_test/wt_bank.py --wt-config ... --submit --dry-run`,
   then without `--dry-run`. Pass line `WT BANK OK`.
3. Per look variant: `first_look/submit_look.py --config
   <out_root>/configs/<v>/linddup.json --eval-config <eval_config>
   --look-config <out_root>/configs/<v>/look_config.json --inspect`, then
   `--control-cls 0`.
4. `wt_compare.py --wt-config ...`: `WT COMPARE OK`; the baseline's
   flagged count 760 of 1,620.

## 9. The retraining (D-262)

The network of A1's finalist trained again, no search, on banks pooled by (W8) on both sides
`[LOG D-262]`:

- the simulated bank: Sbi-extractor's Block 13 with `pooling` "normalised" -- the same plan as A1's bank
  (the same record, freeze, manifest, sample seed), so the same rows, only x pooled by (N5), x^N of one
  window of W bins per run; written to `<banks_root>/<new_tag>_sim` by `launch_bank.sh` (plan, test,
  array, gate) with the profile W5 writes;
- the recordings: W3's variant N (3 patches per well, 18 windows);
- the members: A1's best fit's member seeds (`BEST_FIT_COMPLETE.json` `member_seeds`, 10), each with the
  command line it was trained with (`jobs/member_seed<k>.<n>.argv`, the highest n), so the same
  hyperparameters, seed, split seed and fractions, epochs, passes, patience and posterior draws; only the
  banks, the output folder, the threads, the code checkout and the device change; on davinci's GPUs through
  `hpc/joint/stage3/jobs/device_check.pbs` MODE=argv (it sets CUDA_VISIBLE_DEVICES to the idle GPU,
  activates the environment, runs the argv file);
- the result: a best-fit folder `<runs_root>/A1/<dataset>_best` laid out as the pipeline's (block 7):
  `member_seed<k>/` with the runner's record and per-row file, `ensemble_nll.json`,
  `BEST_FIT_COMPLETE.json`, so the evaluation (D-251) and the first look (D-252) read it through config
  copies, unchanged.

The trainer: `run_joint_arms.py` of this branch with `sci/device` merged (block 39, `--device cuda`, D-169).
It differs from `sci/pipeline`'s only in block 62b (the metric batch skips unlabelled rows), which acts on
the DSN term alone; A1's finalist trains the NPE term `[reasoning: arm A1]`.

### Data contracts of the retraining

- A1's best fit, `retrain.a1_best_root`: `BEST_FIT_COMPLETE.json` (`member_seeds`, `finalist`, `split_seed`,
  `split_fracs`, `passes`, `epochs`, `patience_epochs`, `n_posterior_draws`, `members[].record`);
  `jobs/member_seed<k>.<n>.argv`: one argument per line, as `npe_tune_joint.py argv` writes it (argv[0] the
  interpreter, argv[1] `<old checkout>/hpc/joint/stage3/run_joint_arms.py`, then the runner's flags,
  `--sim-shards`, `--real-shards`, `--out-dir`, `--seed`, `--threads`, `--resume` among them).
- The base bank profile, `retrain.base_profile`: the pipeline's `<work_root>/bank_profile_<dataset>.json`
  (`bank_plan_config.BankPlanConfig`'s keys; `plan_out`, `bank_root`, `real_bank_root` among them).
- The members' records: the runner's `<stem>_seed<k>.json` and `<stem>_seed<k>_perrow.npz` in the
  member's out dir (block 6's naming); `split_hash` in the record.

### Configuration: the `retrain` block of `wt_config.json`

| Key | Meaning | Value |
|---|---|---|
| `a1_best_root` | A1's best fit | `/davinci-1/home/ldellamea/runs/linddup/A1/linddup_best` |
| `base_profile` | the pipeline's bank profile of LindDUP | `/davinci-1/home/ldellamea/pipeline/linddup/bank_profile_linddup.json` |
| `new_tag` | the new bank's tag; letters, digits and _ only [amendment 4] | `linddupN` |
| `banks_root` | where `<new_tag>_sim` is written | `/davinci-1/home/ldellamea/banks` |
| `real_variant` | W3's variant used as the recordings | `N` |
| `runs_root` | the retraining's root | `/davinci-1/home/ldellamea/runs/linddupN` |
| `env` | the GPU environment | `sbi_gpu` |
| `device` | the runner's `--device` | `cuda` |
| `threads` | the runner's `--threads` | 8 |
| `job` | one member's job | queue `gpu`, ncpus 8, ngpus 1, mem `120gb`, walltime `24:00:00` |

### Block W5: `wt_retrain.py`, the retraining (driver)

- Module: `hpc/pipeline/projects/linddup/window_test/wt_retrain.py`; test
  `hpc/pipeline/tests/test_smoke_wt_retrain.py`.
- Entry: `python3 wt_retrain.py --wt-config <wt_config.json> <command>`, command one of:
  - `profile`: writes `<dirname(base_profile)>/bank_profile_<new_tag>.json`, the base profile with
    `pooling` "normalised", `bank_root` `<banks_root>/<new_tag>_sim`, `real_bank_root`
    `<banks_root>/<new_tag>_real` (unused: the recordings come from W3), `plan_out` the base's with its
    folder `<tag>` replaced by `<new_tag>` (`.../export_windows/<new_tag>/bank_plan.json`), `_comment`
    naming D-262; every other key equal. Refused: the base lacks one of those keys or already has
    `pooling`; the output exists with other content (an equal one is accepted, idempotent). Prints the
    profile's path. Last line `RETRAIN PROFILE OK`.
  - `submit [--dry-run] [--seeds k,...]`: `--seeds` naming a seed twice is refused, exit 2
    [amendment 4, after the final check's F1: two jobs would write one member's folder]. (1) checks: `<banks_root>/<new_tag>_sim/BANK_RECORD.json`
    exists (the gate passed); the sim bank's and W3's real N bank's sidecars both have scale_convention
    "per_electrode_normalised" (else refused, naming both); A1's `BEST_FIT_COMPLETE.json` and one argv
    file per member seed. (2) the folder `<runs_root>/banks/` with the symlinks `<dataset>_sim` ->
    `<banks_root>/<new_tag>_sim` and `<dataset>_real` -> W3's `<out_root>/banks/<real_variant>/linddup_real`
    (an existing link pointing elsewhere refused). (3) per seed k (all of `member_seeds`, or `--seeds`):
    the argv of A1's member k (the highest n), transformed by (T1)-(T7), written to
    `<runs_root>/A1/<dataset>_best/jobs/member_seed<k>.0.argv`; a seed whose out dir already holds its
    record is skipped ("done"). (4) one qsub per seed: `qsub -N rt_s<k> -q <job.queue> -l
    select=1:ncpus=<job.ncpus>:ngpus=<job.ngpus>:mem=<job.mem> -l walltime=<job.walltime> -j oe -o
    <jobs>/member_seed<k>.0.log -v MODE=argv,ENV_NAME=<env>,REPO=<CHECKOUT>,ARGV_FILE=<argv>,WORKDIR=<CHECKOUT>/hpc/joint/stage3
    <CHECKOUT>/hpc/joint/stage3/jobs/device_check.pbs`; `--dry-run` prints them and writes nothing. (5)
    `<jobs>/retrain_submit.json`: per seed the source argv, the new argv, the job id. Last line
    `RETRAIN SUBMIT OK: <n> job(s)` (or `RETRAIN DRY RUN: <n> job(s) would be submitted`).
    The transform of one argv (a list of strings), for seed k:
    - (T1) argv[0] -> "python" (the activated environment's interpreter);
    - (T2) argv[1] must end with `/hpc/joint/stage3/run_joint_arms.py` (else refused); R_old = its prefix
      before `/hpc/`; every argument that starts with R_old + "/" has that prefix replaced by CHECKOUT + "/"
      (the runner, `--sbi-hpc-dir`, `--dsn-main-dir` when under the old checkout);
    - (T3) the value after `--sim-shards` -> `<runs_root>/banks/<dataset>_sim/shard_*.npz`; after
      `--real-shards` -> `<runs_root>/banks/<dataset>_real/shard_*.npz` (refused when either flag is absent);
    - (T4) the value after `--out-dir` -> `<runs_root>/A1/<dataset>_best/member_seed<k>`;
    - (T5) the value after `--threads` -> `threads` (appended when absent);
    - (T6) `--device <device>` appended (refused when `--device` is already present);
    - (T7) the value after `--seed` must equal k (refused otherwise); every other argument verbatim, order
      kept.
  - `status`: per seed: the record (yes/no), a checkpoint (`*_train_ckpt.pt`), the last line of its log.
  - `finish`: refused unless every member's record and per-row file exist; runs
    `<CHECKOUT>/hpc/pipeline/tools/ensemble_nll.py --out <best>/ensemble_nll.json --members <perrow files in
    seed order>` with the current interpreter; writes `<best>/BEST_FIT_COMPLETE.json` with the keys the
    pipeline's best fit writes (schema `best_fit_complete/1`; `finalist`, `split_seed`, `split_fracs`,
    `passes`, `epochs`, `patience_epochs`, `n_posterior_draws` copied from A1's; `member_seeds`; `members`
    with seed, record, L (the record's), dir; `ensemble` from ensemble_nll.json; `finished_utc`) plus
    `retrained_from` (A1's folder), `device`, `pooling` "normalised", `split_same_as_a1` (every member's
    record `split_hash` equals A1's member's of the same seed; printed `split: same as A1` or `split:
    DIFFERENT from A1 (seeds ...)`); and the config copies under `<runs_root>/configs/`: `linddup.json`
    (base pipeline config, `paths.banks_root` = `<runs_root>/banks`, `paths.runs_root` = `<runs_root>`),
    `linddup_rec_eval.json` (the evaluation config, `out_root` = `<runs_root>/evaluation_rec`),
    `look_config.json` (the base look config, `out_root` = `<runs_root>/first_look`). An existing
    `BEST_FIT_COMPLETE.json` is refused. Last line `RETRAIN FINISH OK: M=<M> L_bar=<L_bar>`.
- Exit codes: 0 OK, 2 bad arguments, 3 refused (`REFUSED: <reason>`), 4 a qsub failure.
- Custom code: the argv transform (no library function); JSON and subprocess from the standard library.
- Oracles: (a) the transform on a synthetic argv as `npe_tune_joint.build_argv` writes it (built by
  calling it, or a literal copy of its output shape): (T1)-(T7) hold, nothing else changed (a diff of the
  two lists names only the replaced positions and the appended flags); the refusals of (T2), (T3), (T6),
  (T7); (b) `profile`: the written profile differs from the base in exactly the four keys `pooling`, `bank_root`, `real_bank_root`, `plan_out`, and `_comment` [corrected at the gate: v1 said "the five keys"],
  and `bank_plan_config` of the extractor checkout (`WT_SBIX_DIR`) loads it (with Block 13: `pooling`
  accepted; SKIP with the reason when the checkout predates Block 13); (c) `submit --dry-run` on a synthetic
  A1 folder: one qsub line per seed with the resources, `device_check.pbs`, MODE=argv, ENV_NAME; nothing
  written; a missing BANK_RECORD.json, a scale_convention mismatch and a done seed behave as stated;
  (d) `finish` on synthetic records and per-row files: ensemble_nll.json equals a direct call of
  `ensemble_nll.ensemble_nll` (or the tool) on them; BEST_FIT_COMPLETE.json has the keys and values stated;
  `ev_rec_plan._members(<best>)` (the evaluation's reader) accepts the folder; the config copies differ from
  the bases only in the named keys; `split_same_as_a1` true and false cases.
- Status: drafted.

## 8. Status

| Block | Status |
|---|---|
| W1 | implemented, smoke-tested (6 pass, 1 skip); final check PASS (`specs/test_reports/2026-12-04_1914_incremental.md`, after 2026-12-04_1856_full.md PASS WITH ISSUES and amendment 2) |
| W2 | implemented, smoke-tested (6 pass, 1 skip); final check PASS (as W1) |
| W3 | implemented, smoke-tested (7 pass, 1 skip; the integration check with the real W1 and W2 included); final check PASS (as W1); not yet run on davinci |
| W4 | implemented, smoke-tested (6 pass, 1 skip); final check PASS (as W1); the baseline acceptance (760 of 1,620) not yet run on davinci |
| W3 amendment 3 | implemented, smoke-tested (7 pass, 1 skip); final check of wave 2 PASS WITH ISSUES (`specs/test_reports/2026-12-04_1944_incremental.md`, settled) |
| W3 amendment 5 | implemented by the orchestrator (a one-file fix), smoke-tested (7 pass, 1 skip; oracle (h): a stub extractor without the Block 12 names refused, with them accepted; a real pre-Block-12 checkout, 0b75089~1, refused by hand); first davinci run 2026-12-05 failed before it (job 2113161), not yet re-run |
| W1/W3 amendment 6 | implemented by the orchestrator (D-264), smoke-tested (W1 7 pass, 1 skip with oracle (f); W3 7 pass, 1 skip, the near_similar sidecar checked; W2, W4, W5 unchanged and passing); not yet run on davinci |
| W5 | implemented, smoke-tested (6 pass, 2 skip; the profile checked against Sbi-extractor's loader with Block 13); final check of wave 2 PASS WITH ISSUES, F1 fixed by amendment 4 (the tester's suite on e912989: 142 pass, its 2 failures the superseded F3 and the deliberate F4); not yet run on davinci |
