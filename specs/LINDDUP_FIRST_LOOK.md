# LindDUP: a first look at A1's ensemble on the recordings (D-252)

| Date | Change |
|---|---|
| 2026-12-22 | v10 (D-317; the user: each window replayed with its own vector and with its well's). Blocks L0, L5: `hier.replay_levels` may list "window" (level 0) beside the names of `hier.levels`. Then the sets file holds, before the levels' rows and in the bank's row order, one row per window that has a vector: (H4)'s u_i, mapped by (E6)-(E7) as any node's; `set_id` `window:row=<bank row>`, `level` "window", `node` `row=<bank row>`, `group` the window's top-level node, `n_used` 1 if the window is used (not contaminated and, with `exclude_flagged`, not flagged) else 0, `joint` = `joint_per_window` = J_i. (H4)'s "never replayed" holds when "window" is not listed, and every output is then as before. `replay_sets` counts these rows too. Test: `test_smoke_look_hier.py::test_window_sets`. |
| 2026-12-22 | v9 (D-316; the user: the wider range per axis; the rest `[orchestrator]`). (a) Pooled campaigns, blocks L0, L2, L5: `ann.pooled_roots` (optional list of campaign folders, none of them `ann.campaign_root`, the reference). Given, ANN check 2 compares each axis's bounds in the shards with [min lo, max hi] over the reference's and the pooled campaigns' `param_bounds_theta` (matched by parameter name; tolerance BOUND_ATOL) instead of the reference's alone; each pooled campaign must have the reference's free parameters with the same log status, no parameter the reference lacks, and, in each of its first `ann.n_iter_files` iteration files [after the independent check `specs/test_reports/2026-12-22_1400_incremental.md`: the first file alone before; units compared too], the reference's units and fixed parameters (theta and params) and scale ratios params / f(theta) (RATIO_RTOL); LookRefuse otherwise. (E6)-(E7) are unchanged: theta from the shards' bounds, the vectors in the reference's layout and constants. `ann_columns` returns also `ref_bounds` (p, 2; NaN for conn_prob) and `pooled` (roots, files read, `reference_only`: the reference's parameters no pooled campaign has), None without pooling. L5's sets file gains, only with pooling, a last column `outside_reference_box`: the axes (`;`-joined) whose theta lies outside the reference's own bounds by more than BOUND_ATOL, empty otherwise; the json gains `ann_pooled` (null without pooling). (b) No control class, blocks L0, L5: `look_hier.py --control-cls` is optional (absent: the `control` column False for every row, `control_cls` null); `submit_look.py --no-control --hier` submits the hierarchy so (the finish without `--control-cls`); `--no-control` without `--hier` and `--samples-only --hier` are exit 2. Without the new key and option every output is as before, but for the json's new key `ann_pooled` (null). Tests: `test_smoke_look_hier.py::test_pooled_box_and_no_control`, `test_smoke_look_submit.py::test_hier_no_control`. |
| 2026-12-21 | v8. Block L0 amendment (D-304 `[orchestrator]`): `submit_look.py --samples-only`, a third choice beside `--inspect` and `--control-cls C` (mutually exclusive): the `n_shards` sampling jobs alone, no `lk_finish`, no class named -- for a bank without a control class (L2 and L3 name one class "control" and every other "DUP"), whose samples the posterior checks read. Refusals as the plain submit (empty shard, existing samples without `--force`); `--samples-only --hier` is exit 2. `submitted.json` gains `samples_only` and holds `control_cls` null then. Pass lines unchanged (`LOOK DRY RUN: <n> job(s) ...`, `LOOK SUBMIT OK: <n> job(s) submitted`, n = n_shards). L1-L5 unchanged. Test: `test_smoke_look_submit.py::test_samples_only`. |
| 2026-12-13 | v7. Sec. 7 amendment 2, after the independent check of dce4ac2 (`specs/test_reports/2026-12-13_0030_incremental.md`, PASS WITH ISSUES, no BLOCKER or MAJOR): K_h above n_post refused at load; the own-term check refuses a one-sided non-finite pair; the pass line's n_w and the CSV encoding stated. |
| 2026-12-13 | v6. Sec. 7 amendment 1, at the gate of L4 (2b34506) and L5 (74f9e56): the points both implementers left open are settled in "Sec. 7 amendment 1"; HT7's own-term trigger reworded; L5 refuses an unknown `--control-cls`; the launcher `submit_look.py --hier` specified. |
| 2026-12-13 | v5. Sec. 7 added: the hierarchy of D-266 (window -> region -> well -> group), blocks L4 and L5 and the orchestrator's helpers, written before the code. Branch `sci/coarse`. Sec. 1 to 6 are unchanged. |
| 2026-12-04 | v4. Amendment 3, after the final check of 4ba4202 (`specs/test_reports/2026-12-04_1036_full.md` on the tester's branch, PASS WITH ISSUES): `oracle_tol` 0.1 (D-253); L1 ranks non-finite densities last (F1); L2's json is strict JSON (F3); npz temp names (F5); `--inspect` lists the members (F6). Blocks L0, L1, L2. |
| 2026-12-04 | v3. Amendment 2 (D-254): non-finite log densities are left out of (E3)-(E4)'s argmax, not refused; a well may lack J or S (blocks L2, L3). |
| 2026-12-04 | v2. Amendment 1 (D-254 [orchestrator]): (E8)'s quantile method is "inverted_cdf" (V6 likewise); L2's json carries `axes` and `log_axes` (the names of the log axes) and L3 reads it for its log mask; L2's CSV groups theta37 then params37; L2 refuses a control class with no window; posterior_wells.csv's unit is the manifest's. Blocks L2 and L3. |
| 2026-12-04 | v1. The contract of D-252 (`docs/project/SBI_decisions_and_ideas_log.md` on SBI `main`): blocks L0-L3, written before the code. Branch `sci/linddup`, from `sci/tool` 19600aa (the commit of `~/SBI_tool` on davinci, where D-251's evaluation runs); new files only. |

This file is the specification of the code under
`hpc/pipeline/projects/linddup/first_look/` and of its smoke tests. It is
standalone analysis code: it reuses the evaluation's modules
(`hpc/pipeline/evaluation/`, SBI `specs/SPEC.md` blocks 19 and 33-38) and
changes none of them. `specs/SPEC.md` is not edited on this branch.

## 1. Goal

For the LindDUP run's A1 ensemble (the finalist's best fit, M = 10 members,
`runs/linddup/A1/linddup_best`), on the windows of LindDUP's real bank
(control and DUP wells):

1. the embeddings of the real windows, beside held-out simulated windows;
2. the posteriors, per well, in physical units;
3. per well, two parameter vectors for the ANN project (the Neuro-astro
   network, `LindaColloDUP`) to simulate: J, the joint MAP among
   candidates over the well's windows, and S, the best single window's
   draw (D-252 (2)); the control wells flagged unreliable (D-171,
   D-252 (3)); written as the 14 values in physical units and as the
   ANN's 37-D vectors (D-252 (4)).

Consumers: the user (figures, CSV) and the ANN project (the CSV).

## 2. Mathematics

Symbols:

| Symbol | Meaning | Type, domain | Units |
|---|---|---|---|
| p | number of inferred axes, 14 (13 free axes and conn_prob) | int | -- |
| u | a parameter vector in the unit box, the coordinates the members were trained in | u in (0, 1)^p | dimensionless |
| x | one window, the smoothed rate trace of the bank (W = 18,000 samples) | x in R^W | the bank's |
| M | number of members, 10 | int | -- |
| q_m(u \| x) | member m's posterior density at u given x, on the unit box | density on (0, 1)^p | 1 per unit-box volume |
| q_E(u \| x) | the ensemble's mixture, (1/M) sum_m q_m(u \| x) | density on (0, 1)^p | as q_m |
| w | a well of the real bank | int id | -- |
| I_w | the windows of well w that are not contaminated (`contaminated` False) | set of bank rows | -- |
| n_post | draws per window, 1000 (n_post / M = 100 per member) | int | -- |
| K | candidates kept per window, `candidates_per_window` (100) | int | -- |
| C_w | the candidates of well w: for each i in I_w, the K draws of window i with the highest log q_E(. \| x_i) | finite subset of (0, 1)^p | -- |
| lo_k, hi_k | axis k's box in the ANN's coordinate (the simulated bank's sidecar `bounds_theta`) | lo_k < hi_k | the coordinate's |
| t_k | axis k's ANN coordinate: ln(v_k / unit_k) on a log axis, v_k / unit_k on a linear one (the ANN reply sec. 4.1) | real | dimensionless |
| v_k | axis k's physical value, in the unit `unit_k` of the ANN's manifest | > 0 | `unit_k` |

(E1) The mixture, for each fixed x and every u in the box:

    log q_E(u | x) = logsumexp_m log q_m(u | x) - log M.

(E2) The joint score of a candidate u in C_w, for each well w:

    J_w(u) = sum over i in I_w of log q_E(u | x_i).

Reading: with one parameter vector shared by all of w's windows, the
windows conditionally independent given it, and the prior uniform on the
box (the members' training prior), p(u | x_i, i in I_w) is proportional to
prod_i q_E(u | x_i) on the box (the prior's |I_w| - 1 extra factors are
constants there); J_w is its logarithm up to a constant, so the argmax of
(E3) is the well's MAP among the candidates. A MAP depends on the
coordinates: this one is taken in the unit box, which is uniform in t_k
(log-uniform in v_k on a log axis).

(E3) J, for each well w with I_w non-empty:

    u_J(w) = argmax over u in C_w of J_w(u)   (ties: the lowest candidate index).

(E4) S, for each well w with I_w non-empty:

    u_S(w) = argmax over (i in I_w, draw j of window i) of log q_E(u_ij | x_i),

the draw with the highest mixture density under its own window (ties: the
lowest window index in bank order, then the lowest draw index). u_S(w) is
the first-ranked candidate of its window (block L1 ranks a non-finite value
last, amendment 3), so it is in C_w and J_w(u_S(w)) is known.

[amendment 2, D-254] Non-finite values in (E3) and (E4). A
`logq_draws` value that is not finite (a draw on the box's boundary, where
the flow's float32 density is not finite) is left out of (E4)'s argmax; a
`cand_joint` that is not finite is left out of (E3)'s argmax. A well left
with no finite value has no S, or no J; it is logged, listed in L2's json
(`wells_without_J`, `wells_without_S`) and has no CSV row of that kind. The
counts go to L2's json (`nonfinite_logq`, `nonfinite_joint`) and to a
WARNING line. Neither is a refusal. L3 draws the vectors that exist and
does not refuse a well with only one of them.

(E5) From the unit box to the ANN's coordinate, axis k (the inverse of
Sbi-extractor's `export_windows/bank_row.py` `to_unit_box`):

    t_k = lo_k + u_k (hi_k - lo_k).

(E6) From the coordinate to the physical value in `unit_k`:

    v_k = exp(t_k) on a log axis (k in the manifest's `log_param_indices`);
    v_k = t_k on a linear axis (Sigma; conn_prob, which is its own value).

(E7) The 37-D vectors of one parameter set: `theta37` (the ANN's
coordinates, the `theta` key of its iteration files) and `params37` (the
simulator's natural values, the `params` key): the 13 free columns
(the manifest's `active_indices`) from (E5) and from s_k * f_k(t_k), with
f_k = exp on a log axis and the identity on a linear one, and s_k the
ratio params[k] / f_k(theta[k]) read on the campaign's iteration files
(constant across them, block L2's check); the other 24 columns copied from
the iteration files (constant across them). conn_prob is not a column of
either (the ANN reply sec. 4.2): it is its own column.

(E8) Per-well posterior summary (descriptive): the q-quantiles, q in
{0.05, 0.5, 0.95}, per axis, of the pooled draws of the windows in I_w,
computed with `numpy.quantile(..., method="inverted_cdf")` (an order
statistic of the pooled draws), then mapped by (E5)-(E6). The maps are
increasing, so they carry order statistics to order statistics: the
quantiles of the mapped draws are exactly the mapped quantiles. [amendment
1, D-254: was unstated; numpy's default "linear" method interpolates
between order statistics and does not commute with exp.] This pooled sample is the mixture
over the well's windows, not a posterior of the well's parameter (D-160).

## 3. Data contracts

- The real bank: `ev_rec_data.recording(view, name)` (dict: `x` (n, W)
  float32; `cls`, `donor`, `well`, `batch`, `subregion`, `window_idx`,
  `rep_group` (n,) int64; `contaminated` (n,) bool; `sidecar`; `paths`),
  rows in bank order. Which `cls` is the control class is not in the bank
  in a form this code reads: it is the launcher's `--control-cls` (the
  user confirms it from `--inspect`), passed to L2 and L3.
- The simulated bank: `ev_rec_data.sim_index(view)`; its sidecar's
  `param_names` and `bounds_theta` give the p axis names and (lo_k, hi_k)
  (`ev_rec_data.axes_of`).
- The members: `ev_rec_plan.find(view, ensemble).records`, rebuilt by
  `ev_models.rebuild(record, index)`; densities and draws from
  `ev_sample` (`draws_of`, `logq_draws_of`, `logq_at`, `embed`,
  `sample_set`). All on the unit box.
- The ANN campaign (L2): `<campaign_root>/sweep_*/manifest.json` (keys
  `param_names`, `param_units`, `param_bounds_theta`, `log_param_indices`,
  `active_indices`, `n_dims`) and `<campaign_root>/sweep_*/topo_*/iter_*.json`
  (keys `theta`, `params`, `param_names`), `campaign_root` from
  `look_config.json`.

Units inside: unit-box coordinates for u, nats for every log density,
`unit_k` for v_k. No time unit is used.

## 4. Configuration: `look_config.json` (block L0)

| Key | Meaning | Value |
|---|---|---|
| `ensemble` | the ensemble's name in the recorded view | `"A1:A1"` |
| `bank` | the real bank's name in the view; null = the ensemble's only bank | null |
| `out_root` | where everything is written | `/davinci-1/home/ldellamea/runs/linddup/first_look` |
| `seed` | the base seed | 5252 |
| `n_post` | draws per window (a multiple of M) | 1000 |
| `batch_rows` | windows per forward batch | 64 |
| `candidates_per_window` | K | 100 |
| `oracle_rows` | report rows of the simulated bank on which each member must reproduce its recorded per-row NLL | 256 |
| `oracle_tol` | the largest absolute difference allowed, nats | 0.1 [amendment 3: D-253; 0.002, then 0.01, refused on float32 roundoff in D-251's evaluation] |
| `sim_ref_max_rows` | held-out simulated rows embedded for the figure | 1000 |
| `sim_ref_rows_per_network` | at most this many per network | 3 |
| `n_shards` | sampling jobs; well w goes to shard (rank of w among the bank's sorted wells) mod n_shards | 5 |
| `ann.campaign_root` | the ANN campaign's folder | `.../LindaColloDUP/campaign_lcdup15_rho1300_neur_n01` |
| `ann.n_iter_files` | iteration files read for the constant columns and s_k | 24 |
| `jobs` | queue and resources: `sample` (per shard) and `finish` | intel; sample 48 cores, 96gb, 06:00:00; finish 4 cores, 32gb, 02:00:00 |

`look_common.load(path)` returns it as a dict with every key checked
(L0); a missing key or a wrong type is a `LookRefuse`.

## 5. Blocks

Data flow: L1 (per shard) -> `samples/look_sample_s<k>.npz` + `.json` ->
L2 -> `ann/ann_parameter_sets.csv` + `.json`, `ann/posterior_wells.csv` ->
L3 (reads L1's and L2's files) -> `figures/`.

Exit codes for L1-L3: 0 done; 2 bad arguments; 3 a refusal (`REFUSE: <why>`
on stdout, nothing written). Every file is written to `<name>.tmp` and
renamed (an npz to `<base>.tmp.npz`, amendment 3). Pure ASCII, LF only (the cluster's rule).

### Block L0: configuration, shared helpers, launcher (orchestrator)

- Module: `first_look/look_common.py`, `first_look/look_config.json`,
  `first_look/submit_look.py`, `first_look/look_finish.py`; test
  `hpc/pipeline/tests/test_smoke_look_submit.py`.
- `look_common`: `LookRefuse(Exception)`; `load(path) -> dict`;
  `shard_of_wells(wells, n_shards) -> dict well -> shard` (wells sorted
  ascending, shard = rank mod n_shards); `paths(cfg) -> dict` with
  `samples`, `ann`, `figures`, `jobs` folders under `out_root`;
  `sample_paths(cfg, k) -> (npz, json)`; `write_json_atomic(path, obj)`;
  `write_npz_atomic(path, arrays)`; `eval_imports()` (puts
  `hpc/pipeline/evaluation` on sys.path).
- `submit_look.py --config <pipeline config> --eval-config <rec eval
  config> --look-config <look_config.json> (--inspect | --control-cls C
  [--dry-run])`: `--inspect` reads the view and the real bank only and
  prints, per `cls`: wells, windows, batches, donors, contaminated windows;
  each member's record, relative to the ensemble's folder (amendment 3);
  the bank sidecar's top-level keys; the ensemble's members; the shards'
  wells. Otherwise it submits n_shards sampling jobs (`lk_s<k>`) and the
  finish job (`lk_finish`, `afterok` on them all) through the evaluation's
  `jobs/eval_run.pbs` with WORKDIR the checkout that holds
  `submit_look.py`. It refuses when a shard's sample json exists, unless
  `--force`; a submission writes `<out_root>/jobs/<name>.argv` and
  `jobs/submitted.json` (the sampling jobs' ids, the control class).
  `--inspect` also prints the sidecar entries, top level and one level
  down, whose key names a class, cohort, donor, condition, label or
  group. Pass lines `LOOK INSPECT OK`, `LOOK DRY RUN: <n>
  job(s) would be submitted`, `LOOK SUBMIT OK: <n> job(s) submitted`.
- `look_finish.py`: runs L2's `main` then L3's `main` with the same
  arguments; exit the first non-zero.

### Block L1: `look_sample.py`, the sampling (model)

- Module: `first_look/look_sample.py`; test
  `hpc/pipeline/tests/test_smoke_look_sample.py`.
- Entry: `python3 look_sample.py --config <pipeline config> --eval-config
  <rec eval config> --look-config <look_config.json> --shard k
  [--ncpus N]`; `main(argv=None) -> int`; `run(cfg_path, ecfg_path,
  look_path, shard, ncpus=None, log=print) -> dict` (the provenance).
- Steps:
  1. `torch.set_num_threads(ncpus)`; view = `ev_rec_plan.load_view`, the
     ensemble by `ev_rec_plan.find`, the bank (`bank`, or the ensemble's
     only one; refuse if it has several and `bank` is null), the simulated
     index, the members by `ev_models.rebuild`. Refuse if n_post is not a
     multiple of M.
  2. Oracle: the first `oracle_rows` report rows of the simulated bank in
     bank order whose theta is in the open box
     (`ev_rec_data.report_rows` with the first member's split); for each
     member m, `ev_sample.logq_at` there, compared with the member's
     `<record>_perrow.npz` `nll` at the same report rows (that array is
     indexed by the report rows' rank): refuse if any |nll + log q| >
     `oracle_tol`. Record the largest and the mean per member.
  3. The shard's windows: the bank rows whose well is in this shard
     (`look_common.shard_of_wells`), in bank order.
     `ev_sample.sample_set(models, x, zeros (n, p), all-False in_box,
     n_post, seed_k, batch_rows, log)`, seed_k =
     `ev_plan.seed_of(seed, "look", k)`. Keep `draws`, `draw_member`,
     `logq_draws` (the mixture, (E1)), `z`.
  4. Candidates, per well w of the shard, from the windows in I_w (a well
     with I_w empty has no candidates and is logged): the K draws of each
     window with the highest `logq_draws` (ties: lower draw index first;
     `numpy.argsort(-logq, kind="stable")`; [amendment 3, final check F1]
     a non-finite value, +inf included, ranks as -inf, i.e. last); then (E2) for every candidate
     over every window of I_w, computed in float64 with
     `ev_sample.logq_draws_of(model, draws, x, batch)` where `draws` holds
     the well's candidates repeated for each window (shape (|I_w|, |C_w|,
     p)) and `x` the windows of I_w, member by member, then (E1) and the
     sum over windows.
  5. Shard 0 only: the reference rows, the report rows in bank order, at
     most `sim_ref_rows_per_network` per network (`ev_rec_data.draw_rows`
     on their donors), the first `sim_ref_max_rows` of them; each member's
     embedding (`ev_sample.embed`). Other shards write the same keys with
     zero rows.
- Output `samples/look_sample_s<k>.npz` (n windows of the shard, n_c
  candidates, n_ref reference rows; d_z the embedding size):

  | key | shape, dtype | content |
  |---|---|---|
  | `rows` | (n,) int64 | real-bank rows, ascending |
  | `cls`, `donor`, `well`, `batch`, `subregion`, `window_idx`, `rep_group` | (n,) int64 | as the bank |
  | `contaminated` | (n,) bool | as the bank |
  | `draws` | (n, n_post, p) float32 | unit box |
  | `draw_member` | (n_post,) int64 | the member of each draw column |
  | `logq_draws` | (n, n_post) float32 | log q_E(draw \| own window), nats |
  | `z` | (M, n, d_z) float32 | each member's embedding |
  | `cand_well` | (n_c,) int64 | the candidate's well |
  | `cand_win` | (n_c,) int64 | index into the n windows: the window it was drawn for |
  | `cand_draw` | (n_c,) int64 | index into n_post |
  | `cand_rank` | (n_c,) int64 | its rank among its window's draws by `logq_draws`, 0 = highest |
  | `cand_u` | (n_c, p) float32 | = `draws[cand_win, cand_draw]` |
  | `cand_joint` | (n_c,) float64 | J_w(u), (E2), nats |
  | `cand_nwin` | (n_c,) int64 | \|I_w\| |
  | `sim_rows` | (n_ref,) int64 | simulated-bank rows |
  | `sim_donor` | (n_ref,) int64 | their networks |
  | `sim_u` | (n_ref, p) float64 | their theta (unit box) |
  | `z_sim` | (M, n_ref, d_z) float32 | each member's embedding |

  Candidates are ordered by well (ascending), then window (bank order),
  then rank.
- Output `samples/look_sample_s<k>.json`: `schema` `"linddup_look_sample/1"`,
  `ensemble`, `bank`, `shard`, `n_shards`, `wells` (the shard's, ascending),
  `M`, `n_post`, `p`, `K`, `axes` {`names`, `bounds`} (`axes_of` on the
  simulated bank's sidecar), `members` (the rebuild infos), `oracle`
  {`max_abs_nats` per member, `mean_abs_nats` per member, `rows`, `tol`},
  `seed`, `seeds`, `n`, `n_c`, `n_ref`, `wells_without_windows`,
  `config`, `config_sha256`, `eval_config`, `look_config`, `seconds`,
  `ncpus`. Written last.
- Pass line: `LOOK SAMPLE OK: shard <k>/<n_shards>: <n> window(s) of <w>
  well(s), <n_c> candidate(s), <n_ref> reference row(s), oracle max <x>
  nats, <s> s`.
- Library calls: the evaluation's modules (above), numpy, scipy
  `logsumexp`, torch. Custom code: none beyond indexing.
- Test oracles (`test_smoke_look_sample.py`, on `rec_fixture`'s recorded
  configuration `cfg_rec` and `ecfg_rec`, ensemble `S-A1:A1` (M = 2), its bank
  `real` (24 windows, 12 wells of 2 windows, 3 classes, W = 128, p = 10;
  build it once and pass `REC_FIXTURE=<dir>`); a look config written by the test with n_post 20,
  K 3, n_shards 2, oracle_rows 8, sim_ref_max_rows 12):
  - R1 contract: every key, shape and dtype of the table; the json keys;
    the pass line; exit 0.
  - R2 the shards partition the bank: the union of the shards' `rows` is
    every bank row, each once; the wells of shard k are the wells with
    rank mod 2 = k.
  - R3 brute force: for one well, (E2) recomputed with `estimator.log_prob`
    of each member on (candidate, window) pairs one at a time, then
    logsumexp - log M and the sum, equals `cand_joint` within 1e-4 nats
    (float32 networks).
  - R4 candidates: per window, the K draws with the highest `logq_draws`;
    `cand_u` equals `draws[cand_win, cand_draw]`; `cand_rank` 0..K-1.
  - R5 a contaminated window: on a copy of the bank with one window marked
    contaminated, it contributes no candidate and no term of (E2), and
    `cand_nwin` drops by one in its well.
  - R6 determinism: the same shard twice gives identical arrays.
  - R7 the oracle refuses: with oracle_tol 1e-12 the run exits 3 with
    `REFUSE`, nothing written.

### Block L2: `look_vectors.py`, the parameter sets and the summaries (analysis)

- Module: `first_look/look_vectors.py`; test
  `hpc/pipeline/tests/test_smoke_look_vectors.py`.
- Entry: `python3 look_vectors.py --look-config <look_config.json>
  --control-cls C [--config ... --eval-config ...]` (the last two accepted
  and ignored, so `look_finish.py` passes one argument list);
  `main(argv=None) -> int`; `run(look_path, control_cls, log=print) ->
  dict`. Pure functions it exposes (for L3 and the tests):
  `to_coord(u, bounds) -> t` (E5); `to_physical(t, log_mask) -> v` (E6);
  `select_J(cand_well, cand_joint) -> dict well -> candidate index` (E3);
  `select_S(well, contaminated, logq_draws) -> dict well -> (window,
  draw)` (E4); `ann_columns(manifests, iter_files, names, bounds) -> dict`
  (the checks below; returns `cols` (the 13 axes' column in the 37),
  `log_mask` (p,) bool, `units` (p,) str, `s` (p,) float (NaN for
  conn_prob), `theta_const` (37,), `params_const` (37,), `n_dims`).
- Inputs: every `samples/look_sample_s<k>.npz` and `.json`, k = 0..n_shards-1
  (refuse if one is missing or they disagree on `ensemble`, `bank`, `M`,
  `n_post`, `p`, `K`, `axes`, `n_shards`); the ANN campaign files.
- The ANN checks (refuse on any failure, naming the file and the value):
  1. Manifests: every `sweep_*/manifest.json` under `campaign_root` that
     exists (refuse if none does); all equal on `param_names`, `param_units`, `param_bounds_theta`,
     `log_param_indices`, `active_indices`, `n_dims`.
  2. Axes: the p axis names of `axes` are the manifest's
     `[param_names[i] for i in active_indices]` plus `conn_prob`, as a set,
     each once; for each of the 13, `bounds` equals `param_bounds_theta`
     at its column within 1e-9 absolute; conn_prob's bounds lie in [0, 1].
  3. Iteration files: the first `ann.n_iter_files` `iter_*.json` taken in
     sorted order over sorted `sweep_*` and `topo_*` folders, at most 4
     per topology folder (so several topologies are read); `param_names`
     equals the manifest's; the non-active columns of `theta` and of
     `params` equal across the files (exactly); for each active column k,
     params[k] / f_k(theta[k]) equal across the files within 1e-9
     relative -- that ratio is s_k.
- Selection: per well with I_w non-empty, J by (E3) and S by (E4) over the
  shards' arrays (a well is in one shard only).
- Outputs, under `out_root/ann/`:
  - `ann_parameter_sets.csv`: one row per (well, kind), wells ascending, J
    before S. Columns, in order: `set_id` (`w<well>_<J|S>`), `kind`,
    `well`, `cls`, `condition` (`control` if cls == C, else `DUP`),
    `reliability` (`unreliable: control wells bad (D-171)` for control,
    `ok` otherwise), `batch`, `n_windows` (\|I_w\|), `source_row` (real-bank
    row), `source_subregion`, `source_window_idx`, `cand_rank`,
    `logq_own_nats` (log q_E at the vector under its source window),
    `joint_nats` (J_w at the vector), `joint_per_window_nats` (joint /
    n_windows); then for each axis k in the bank's order `u_<name>` (unit
    box); then `<name>_<unit>` (v_k by (E6); unit `1` for conn_prob,
    characters outside `[A-Za-z0-9]` in the unit replaced by `_`); then
    `theta37_<i>` for i = 0..n_dims-1, then `params37_<i>` for i =
    0..n_dims-1, by (E7) [amendment 1: the two groups one after the
    other]. Floats written with `repr(float(x))` (round-trip).
  - [amendment 3, final check F3] Non-finite numbers: the CSV writes
    `repr(float(x))` (`nan`, `inf`, `-inf`); the json is strict JSON, a
    non-finite number written as `null`.
  - `ann_parameter_sets.json`: `schema` `"linddup_ann_sets/1"`, the rows as
    objects, the column list, `units`, `log_axes`, `cols`, `s`,
    `campaign_root`, the manifests and iteration files read, `control_cls`,
    the mode's coordinate note ("J is the MAP among candidates in the unit
    box, uniform in the ANN coordinate t"), the shards' provenance hashes;
    [amendment 1] `axes` {`names`, `bounds`} (the shards') and `log_axes`,
    the names of the axes on a log axis, a sublist of `axes.names` in its
    order (block L3 reads it).
  - `posterior_wells.csv`: one row per (well, axis): `well`, `cls`,
    `condition`, `batch`, `axis`, `unit` (the manifest's, unsanitised;
    `1` for conn_prob), `n_windows`, `n_draws`, `q05`,
    `q50`, `q95` (physical, (E8)), `u_q05`, `u_q50`, `u_q95` (unit box),
    `J`, `S` (the physical values of the well's two vectors).
- [amendment 1] `--control-cls C` that is the class of no window of the
  shards is a refusal (as in L3 and the launcher).
- Pass line: `LOOK VECTORS OK: <n_sets> set(s) of <n_wells> well(s)
  (<n_control> control, flagged), <n_dims>-D vectors from <f> iteration
  file(s)`.
- Library calls: numpy, csv, json. Custom code: none beyond (E3)-(E8).
- Test oracles (`test_smoke_look_vectors.py`, synthetic shards written by
  the test per the L1 table, and a synthetic campaign tree with 2 sweeps,
  2 topologies each, 3 iteration files each, 37 columns, the 13 active
  columns and units of the ANN reply's table 4.1):
  - V1 (E5)-(E6) on the table's boxes: u = 0 gives the box's low value,
    u = 1 the high one, u = 0.5 the geometric mean on a log axis (e.g.
    gbarA: 0.01, 10, 0.3162 nS) and the midpoint on Sigma (9 mV).
  - V2 round trip: for each iteration file, its active `theta` mapped to u
    by `to_unit_box`'s formula and back by (E5) equals the file's theta
    within 1e-12; `params37` built from that u equals the file's `params`
    within 1e-9 relative.
  - V3 selection against brute force: J and S equal a plain Python loop
    over the arrays; ties go to the lower index.
  - V4 the checks refuse: a manifest with one bound changed by 1e-6, a
    file with a different constant column, an axis name missing -- each
    exits 3 with `REFUSE`, nothing written.
  - V5 the CSV: its header is the column list in order; reading it back
    gives the arrays exactly; control rows carry the flag.
  - V6 (E8): the quantiles of the mapped pooled draws equal the mapped
    quantiles (numpy `quantile`, method "inverted_cdf") within 1e-12
    relative [amendment 1, D-254: was "linear"].

### Block L3: `look_figures.py`, the figures (plotting)

- Module: `first_look/look_figures.py`; test
  `hpc/pipeline/tests/test_smoke_look_figures.py`.
- Entry: `python3 look_figures.py --look-config <look_config.json>
  --control-cls C [--config ... --eval-config ...]` (the last two
  ignored); `main(argv=None) -> int`; `run(look_path, control_cls,
  log=print) -> list of (name, caption)`.
- Inputs: L1's shards (npz, json) and L2's `ann_parameter_sets.csv`,
  `posterior_wells.csv` and `ann_parameter_sets.json` (read as files; L3
  imports L2's `to_coord` and `to_physical` only). [amendment 1, D-254:
  the json added] The log mask of the y axes is the json's `log_axes`:
  axis k is on a log axis iff its name is in it; refuse if a name in
  `log_axes` is not an axis or the json's `axes` differ from the shards'.
- Figures, under `out_root/figures/`, each as png (dpi 200) and pdf, with
  a caption in `FIGURES.md` (one line per figure: file, caption):
  - `look_emb_pca`: one panel per member; PCA (sklearn, 2 components,
    `random_state` the look's seed) fitted on that member's pooled
    embeddings of the reference rows and of every real window; reference
    rows grey, real windows by condition (control, DUP), the explained
    variance in the axis labels.
  - `look_posteriors_wells`: one panel per axis; the wells on x, grouped by
    condition then batch; per well a vertical bar from q05 to q95 and a dot
    at q50 (`posterior_wells.csv`), J as a diamond and S as a cross; y in
    `unit_k`, log scale on log axes, limits the axis's box mapped by
    (E5)-(E6).
  - `look_vectors_by_condition`: one panel per axis; the J values of the
    wells as points by condition (control, DUP; jittered on x, seeded), S
    as open markers; y as above.
  Control is drawn and named "control (unreliable, D-171)" in every legend.
  Style: the evaluation's (`ev_figures` palette and `panels`,
  `ev_rec_figures._cls_style` by condition rank), text in ink colours,
  one legend per figure.
- Pass line: `LOOK FIGURES OK: <n> figure(s)`.
- Library calls: matplotlib, sklearn `PCA`, numpy. Custom code: none.
- Test oracles (`test_smoke_look_figures.py`, synthetic shards and L2 CSVs
  written by the test per the tables above):
  - G1 every figure file exists in both formats, non-empty;
    `FIGURES.md` lists 3 figures; the pass line.
  - G2 PCA: the coordinates drawn for one member equal sklearn's PCA on
    the same pooled array (computed by the test) up to sign per component.
  - G3 the y limits of a log axis panel are the box's physical ends
    (within 1e-9 relative); the scale is "log".
  - G4 the legend names "control (unreliable, D-171)".
  - G5 refuse (exit 3) when `posterior_wells.csv` is missing.

## 6. Status

| Block | Status |
|---|---|
| L0 | implemented (f61e73a, ba922d0): test_smoke_look_submit 6 of 6; final checks as L1; on davinci --inspect and --dry-run clean (2026-12-04 10:51, 11:25) |
| L1 | implemented (53bdfc2, amendment 3): test_smoke_look_sample 10 pass, 2 skip; final checks 2026-12-04_1036 (full) and 2026-12-04_1121 (incremental): PASS WITH ISSUES, no BLOCKER or MAJOR |
| L2 | implemented (855abce, amendments 1-3): test_smoke_look_vectors 11 pass, 1 skip; final checks as L1 |
| L3 | implemented (80961ee, amendments 1-2): test_smoke_look_figures 7 pass, 1 skip, no test double; final checks as L1 |

## 7. The hierarchy (D-266): blocks L4, L5

D-266 (the user, 2026-12-11; the answers of 2026-12-11 15:56 and 2026-12-12
18:42): "Given a region we use the product across the windows's single
posterior to define the region's one. and so on across regions for a well,
across wells for a batch"; the batch level runs separately for control and
DUP within a batch (the bank's `rep_group`, condition x batch, D-146); no
sub-batch level; windows the gate flags can be left out or kept, left out by
default; replays from the region level up, one seed each. Sec. 2's (E2)-(E3)
is the well level of this hierarchy; this section generalises it to any
nested set of levels, read from the configuration, so that a data set with
one electrode per well (LindDUPCoarse, D-267) uses the same code with the
levels well -> group.

### 7.1 Mathematics

Symbols added to sec. 2's:

| Symbol | Meaning | Type, domain | Units |
|---|---|---|---|
| l | a level, l = 1..L, fine to coarse (`hier.levels`); level 0 is the window | int | -- |
| n | a node of level l: the windows sharing the values of the level's bank columns (`by`) | set of bank rows | -- |
| G | a top-level node (level L) | node | -- |
| f_i | the gate's flag of window i: p_i < alpha ((C1) of `specs/LINDDUP_WINDOW_TEST.md` sec. 2.3, `ev_gate.gate` on the members' embeddings, alpha and the factors from the evaluation config) | bool | -- |
| e | `hier.exclude_flagged` | bool | -- |
| A_G | the windows of G that are not contaminated (`contaminated` False), in bank order | set of bank rows | -- |
| I_n | the windows of n that are USED: i in n, not contaminated, and (not e or not f_i) | subset of A_G | -- |
| K_h | `hier.candidates_per_window` | int, 1 <= K_h <= n_post | -- |
| D_i | the candidates of window i: its K_h draws with the highest log q_E(. \| x_i) (L1's order: descending, ties by the lower draw index, a non-finite value last) | K_h points of (0, 1)^p | -- |
| T[c, i] | log q_E(u_c \| x_i) for a candidate c of G and a window i of A_G, (E1) | real, or non-finite | nats |
| m_i | window i's posterior median per axis, the 0.5-quantile of its n_post draws, `numpy.quantile(..., method="inverted_cdf")` | (0, 1)^p | unit box |

(H1) The candidates of a node n, at any level:

    C_n = union over i in I_n of D_i.

(H2) The joint score of a candidate u in C_n:

    J_n(u) = sum over i in I_n of log q_E(u | x_i).

Reading: with one parameter vector shared by every window of n, the windows
conditionally independent given it and the prior uniform on the box (sec. 2,
the reading of (E2)), the posterior of n is proportional to the product over
i in I_n of q_E(u | x_i): the product of the posteriors of n's children,
because the children partition I_n. J_n is its logarithm up to a constant.
The assumptions are stronger at each level up: one vector per region, per
well, per group.

(H3) The node's parameter set, for I_n non-empty:

    u_n = argmax over u in C_n with J_n(u) finite of J_n(u)

(ties: the candidate of the lower bank row, then of the lower rank). A node
with I_n empty, or with no finite J_n, has no set; it is listed.

(H4) Level 0, the window (reported, never replayed): for i in A_G, u_i = the
first-ranked candidate of D_i, J_i = T[that candidate, i]; a flagged window
is reported with its flag whatever e is.

(H5) Additivity (the product over children; an invariant the tests check):
for a node n with children c_1..c_r (the nodes of the level below inside it)
and any candidate u of G, J_n(u) = sum over j of J_{c_j}(u), where J_c(u) is
(H2)'s sum over I_c evaluated at u whether or not u is in C_c.

(H6) What a node loses under its parent's set, per window, for a node n
below the top level whose parent P has a set:

    loss_n = (J_n(u_n) - J_n(u_P)) / |I_n|   [nats per window].

u_P need not be in C_n, so loss_n can be negative (the parent's set, drawn
for a sibling's window, scores higher on n than any of n's own candidates).
NaN when n or P has no set or J_n(u_P) is not finite.

(H7) Spread of the windows inside a node, per axis k:

    s_{n,k} = the standard deviation (ddof 1) over i in I_n of m_{i,k}

(NaN for |I_n| = 1), and the disagreement of its children, for a node of
level l >= 2 (level 1's children are the windows, (H7)'s first line):

    d_{n,k} = the standard deviation (ddof 1) over the children c of n that
              have a set of u_{c,k}

(NaN for fewer than two such children). Both in unit-box coordinates.
Descriptive: they show how far "one vector per node" is from what the
windows say; the product in (H2) gets sharper with |I_n| whether or not the
windows agree.

(H8) The well level against sec. 2: when a level's nodes are the wells,
K_h = K, e is false (or no window of the well is flagged), then C_n = C_w,
J_n = J_w and u_n = u_J(w) of (E3). With K_h < K the search is over a subset
of C_w, so J_n(u_n) <= J_w(u_J(w)).

(H9) Mapping to the ANN's coordinate, the physical values and the 37-D
vectors: (E5)-(E7), unchanged.

### 7.2 Data flow and files

L1 (unchanged) -> `samples/look_sample_s<k>.npz` -> L4 (one job per
top-level node, needs the members) -> `hier/terms_g<gggg>.npz` + `.json` ->
L5 (no network) -> `hier/hier_nodes.csv`, `hier/hier_windows.csv`,
`hier/hier_parameter_sets.csv`, `hier/hier.json`.

The node enumeration is `look_common.hier_nodes(ids, levels)` (orchestrator;
implemented with this section): the levels in the configuration's order,
each level's keys sorted ascending, `labels` such as `well=3;subregion=1`,
each window's node index, each node's parent index and class; ValueError when
the levels are not nested or a node holds two classes. The top-level nodes
are numbered g = 0..n_G-1 in that sorted order, over ALL the bank's windows
(contaminated ones included, so that g does not depend on the flags). L4 and
L5 both take the enumeration from this function and from nowhere else.
`look_common.hier_of(cfg)`, `hier_paths(cfg)`, `hier_terms_paths(cfg, g)`,
`node_label(by, key)` are the other shared helpers.

### 7.3 Configuration: the `hier` block of `look_config.json` (optional; orchestrator)

| Key | Meaning | LindDUP's value |
|---|---|---|
| `hier.levels` | the levels, fine to coarse: a list of {`name`, `by`: bank columns among well, subregion, rep_group, batch, donor, cls} | region by [well, subregion]; well by [well]; group by [rep_group] |
| `hier.candidates_per_window` | K_h | 20 |
| `hier.exclude_flagged` | e | true |
| `hier.eval_sim_npz` | the evaluation's samples file with the gate's rows (`gate_role`, `z_idx`, `z`) | `<the evaluation's samples>/A1_A1_sim.npz` |
| `hier.replay_levels` | the levels whose sets go to the ANN | region, well, group |
| `hier.replay_seeds` | simulations asked per set | 1 |
| `hier.jobs` | `terms` (per top-level node) and `finish` resources; the queue is `jobs.queue` | terms 48 cores, 96gb, 12:00:00; finish 4 cores, 32gb, 02:00:00 |

`look_common.load` checks the block when present (LookRefuse otherwise); a
configuration without it is the first look of sec. 1-6, unchanged.

### Block L4: `look_hier_terms.py`, the terms of one top-level node (model)

- Module: `first_look/look_hier_terms.py`; test
  `hpc/pipeline/tests/test_smoke_look_hier_terms.py`.
- Entry: `python3 look_hier_terms.py --config <pipeline config> --eval-config
  <rec eval config> --look-config <look_config.json> (--group g | --list)
  [--ncpus N]`; `main(argv=None) -> int`; `run(cfg_path, ecfg_path,
  look_path, group, ncpus=None, log=print) -> dict`. `--list` prints one line
  per top-level node, `g <tab> label <tab> cls <tab> windows <tab>
  not contaminated`, then `LOOK HIER LIST OK: <n_G> group(s)`, and needs
  neither the members nor L1's files.
- Steps:
  1. As L1's step 1 (threads, the view, the ensemble, the bank, the members
     by `ev_models.rebuild`); the configuration's `hier` block
     (`look_common.hier_of`); `look_common.hier_nodes` on the bank's columns.
     Refuse (exit 3) on its ValueError, on g outside 0..n_G-1, and when an L1
     shard holding a window of G is missing or its json's `n_post`, `M`,
     `ensemble`, `bank` differ from this run's.
  2. A_G: the bank rows of G with `contaminated` False, ascending. From L1's
     shards (the shard of each well by `look_common.shard_of_wells`): each
     window's `draws` and `logq_draws`. D_i by L1's order (import or repeat
     `numpy.argsort(-logq, kind="stable")` with non-finite values last).
     Candidates ordered by bank row, then rank.
  3. T: for every candidate c and every window i of A_G,
     log q_E(u_c | x_i) by `ev_sample.logq_draws_of(model, draws, x, batch)`
     member by member (draws (n_w, n_c, p) holding the candidates repeated
     for each window, in chunks of windows so that memory stays bounded by
     `batch_rows` windows at a time), then (E1) in float64, stored float32.
     Non-finite values are stored as they are.
  4. Own-term check: for every candidate, T[c, its own window] against
     L1's `logq_draws` of that draw: the largest |difference| over the finite
     pairs is recorded (`own_max_abs_nats`) and must be <= `oracle_tol`
     (sec. 4), else a refusal -- the members here are the members L1
     sampled from.
- Output `hier/terms_g<gggg>.npz` (n_w windows, n_c = n_w K_h candidates):

  | key | shape, dtype | content |
  |---|---|---|
  | `rows` | (n_w,) int64 | A_G, bank rows ascending |
  | `cls`, `donor`, `well`, `batch`, `subregion`, `window_idx`, `rep_group` | (n_w,) int64 | as the bank |
  | `cand_win` | (n_c,) int64 | index into `rows`: the window the candidate was drawn for |
  | `cand_draw` | (n_c,) int64 | index into n_post |
  | `cand_rank` | (n_c,) int64 | 0..K_h-1 |
  | `cand_u` | (n_c, p) float32 | unit box |
  | `terms` | (n_c, n_w) float32 | T, nats |

  and `.json` (written last): `schema` `"linddup_look_hier_terms/1"`,
  `ensemble`, `bank`, `group` g, `n_groups`, `label`, `level`, `cls`, `K_h`,
  `M`, `n_post`, `p`, `n_w`, `n_c`, `n_contaminated`, `own_max_abs_nats`,
  `nonfinite_terms`, `axes` (as L1's json), `shards` (the L1 files read,
  with their sha256), `config`, `eval_config`, `look_config`, `seconds`,
  `ncpus`.
- Pass line: `LOOK HIER TERMS OK: group <g>/<n_G> <label>: <n_w> window(s),
  <n_c> candidate(s), own-term max <x> nats, <s> s`.
- A top-level node with A_G empty writes the files with zero rows and the
  pass line (L5 lists it as a node without a set).
- Library calls: the evaluation's modules, numpy, scipy `logsumexp`, torch.
  Custom code: none beyond indexing.
- Test oracles (`test_smoke_look_hier_terms.py`, on `rec_fixture`'s recorded
  configuration as L1's test, after running L1 there with n_post 20, K 3,
  n_shards 2; `hier` with two levels (well by [well]; group by [cls] or
  another column that nests on the fixture), K_h 2):
  - HT1 contract: every key, shape and dtype; the json keys; the pass line;
    exit 0; `--list`.
  - HT2 brute force: for one group, T recomputed with `estimator.log_prob`
    of each member on (candidate, window) pairs one at a time, then
    logsumexp - log M, equals `terms` within 1e-4 nats.
  - HT3 candidates: per window, the K_h draws with the highest
    `logq_draws`; `cand_u` equals L1's `draws[window, cand_draw]`.
  - HT4 against L1: with K_h = K, for every well of the group and every
    candidate of that well, the sum of `terms` over the well's windows equals
    L1's `cand_joint` within 1e-4 nats per window.
  - HT5 a contaminated window: it is not in `rows`, gives no candidate, and
    g and the labels are the same as without it.
  - HT6 determinism: the same group twice gives identical arrays.
  - HT7 refusals: a missing shard; a shard of another n_post; g out of
    range; non-nested levels; `oracle_tol` 1e-12 (the own-term check).
- Files of this block: `first_look/look_hier_terms.py`,
  `hpc/pipeline/tests/test_smoke_look_hier_terms.py`.
- Status: implemented (2b34506, amendment 2): test_smoke_look_hier_terms 9 pass, 2 skip (sbi 0.28.0, torch 2.15.0 CPU in the sandbox); final check 2026-12-13_0030 (incremental): PASS WITH ISSUES, no BLOCKER or MAJOR.

### Block L5: `look_hier.py`, the nodes' parameter sets (analysis)

- Module: `first_look/look_hier.py`; test
  `hpc/pipeline/tests/test_smoke_look_hier.py`. No torch, no member.
- Entry: `python3 look_hier.py --look-config <look_config.json> --eval-config
  <rec eval config> --control-cls C [--config ...]` (the last accepted and
  ignored); `main(argv=None) -> int`; `run(look_path, ecfg_path,
  control_cls, log=print) -> dict`. Pure functions it exposes (for the
  tests): `used_mask(contaminated, flag, exclude) -> (n,) bool`;
  `node_scores(terms, cand_win, used_cols, node_of_window, j) -> (J (n_c,)
  float64 with NaN for candidates outside C_n, |I_n|)` for node j of one
  level (the sum of (H2) in float64 over the node's used windows);
  `select(J, cand_win, cand_rank) -> candidate index or -1` (H3);
  `spread(medians, used, node_of_window, n_nodes) -> (n_nodes, p)` (H7,
  first line); `child_spread(u_children, parent, n_parents) -> (n_parents,
  p)` (H7, second line).
- Steps:
  1. The configuration and its `hier` block; L1's shards (their `z`, `draws`,
     the bank columns, `contaminated`; the same checks L2 makes on them);
     every `hier/terms_g<gggg>` of `look_common.hier_nodes` (refuse when one
     is missing, or its json's `K_h`, `ensemble`, `bank`, `n_post` differ from
     the configuration's and from L1's).
  2. The flags: (C1) as `window_test/wt_compare.py` computes it --
     `gate_sets(gate_role, z_idx, z)` from `hier.eval_sim_npz`,
     `ev_gate.gate(z_ref, z_rank, z_null, z_test, factors)` on L1's `z` of
     every window, flag = p < alpha, factors and alpha from the evaluation
     config's `gate`. Import the two functions from `wt_compare` if that
     module imports without side effects, else repeat the two calls; do not
     reimplement `ev_gate`. Computed for every window whatever e is.
  3. m_i (sec. 7.1) from L1's `draws`.
  4. For every top-level node and every node under it, levels fine to
     coarse: I_n, C_n, (H2) in float64, (H3), then (H6), (H7); level 0 by
     (H4).
  5. (H9) with L2's functions (`look_vectors.to_coord`, `to_physical`,
     `ann_columns` and the checks it makes on the campaign's files), the
     axes and bounds from L1's json.
- Output `hier/hier_windows.csv`, one row per bank window of the look, bank
  order: `row`, `cls`, `well`, `subregion`, `rep_group`, `window_idx`,
  `contaminated`, `gate_T`, `gate_p`, `flag`, `used`, then `m_<axis>` (p
  columns, unit box).
- Output `hier/hier_nodes.csv`, one row per node, levels in the order
  window, then `hier.levels`; inside a level the enumeration's order (the
  windows in bank order): `level`, `node` (the label; `row=<bank row>` for a
  window), `parent` (the parent's label, empty at the top level; a window's
  parent is its level-1 node), `group` (g), `cls`, `control` (cls ==
  control_cls), `n_windows` (the node's bank windows), `n_contaminated`,
  `n_flagged` (among the non-contaminated), `n_used` (|I_n|),
  `n_candidates` (|C_n|), `has_set`, `cand_row` (the bank row of the window
  u_n was drawn for), `cand_draw`, `cand_rank`, `joint` (J_n(u_n), nats),
  `joint_per_window`, `loss_under_parent` (H6), then `u_<axis>` (unit box),
  `v_<axis>` (physical, the ANN manifest's unit), `s_<axis>`, `d_<axis>`
  (p columns each; NaN where undefined or the node has no set).
- Output `hier/hier_parameter_sets.csv`: one row per node WITH a set of the
  levels in `hier.replay_levels` (never the windows), in `hier_nodes.csv`'s
  order: `set_id` (`<level>:<label>`), `level`, `node`, `group`, `cls`,
  `control`, `n_used`, `n_seeds` (`hier.replay_seeds`), `joint`,
  `joint_per_window`, then exactly the vector columns L2 writes in
  `ann_parameter_sets.csv` for one parameter set (`conn_prob`, the p unit-box
  and physical columns, `theta37_*`, `params37_*`), built by the same
  functions, so that the ANN's replay reader takes either file.
- Output `hier/hier.json` (written last): `schema` `"linddup_look_hier/1"`,
  `ensemble`, `bank`, `levels`, `K_h`, `exclude_flagged`, `alpha`,
  `factors`, `n_windows`, `n_contaminated`, `n_flagged`, `n_used`,
  `nodes_per_level`, `nodes_without_set` (labels by level),
  `nonfinite_joint`, `replay_sets`, `replay_simulations` (sets x seeds),
  `control_cls`, `axes`, `log_axes`, `units`, `terms` (the files read with
  their sha256), `eval_sim_npz` with its sha256, `look_config`, `seconds`.
- Pass line: `LOOK HIER OK: <n> node(s) over <L> level(s), <r> replay
  set(s), <f> of <n_w> window(s) flagged (<excluded|kept>), <m> node(s)
  without a set`.
- Library calls: numpy, pandas (the CSVs, as L2), the evaluation's
  `ev_gate` through `wt_compare`, L2's functions. Custom code: the sums and
  argmax of (H2)-(H7) on arrays.
- Test oracles (`test_smoke_look_hier.py`; the terms files, the L1 shards
  and the gate's sets are SYNTHETIC arrays the test writes in the contract's
  format -- no torch -- with a small ANN campaign fixture as L2's test builds
  it; 3 levels region/well/group, 2 groups of 2 wells of 2 regions of 2
  windows, K_h 2, p as L2's fixture):
  - HH1 contract: the three CSVs' columns and row counts, the json keys, the
    pass line, exit 0.
  - HH2 known answer: terms built so that one candidate maximises each
    node's sum by construction; u_n is that candidate at every level.
  - HH3 additivity (H5): for random terms, J of a well at a fixed candidate
    equals the sum of J of its regions at that candidate; likewise group and
    wells.
  - HH4 reference: an independent loop rewrite of (H1)-(H3), (H6), (H7) on
    random terms agrees with the CSV at every node (1e-9 nats; exact
    indices).
  - HH5 flags: with e true a flagged window gives neither candidates nor
    terms to any node above it, `n_used` drops and it stays in
    `hier_windows.csv` with `used` False; with e false the result equals the
    one obtained with no flag; a node whose windows are all flagged has no
    set and no replay row.
  - HH6 the well level against L2 (H8): on a fixture where K_h = K and no
    window is flagged, u_n of each well equals the candidate
    `look_vectors.select_J` picks from the same sums.
  - HH7 non-finite terms: a candidate with a non-finite J is left out of
    (H3); a node with none finite has no set; the count is in the json.
  - HH8 (H9): `v_<axis>` and the 37-D columns equal L2's functions applied
    to `u_<axis>`.
  - HH9 determinism, and invariance under a permutation of the terms files'
    reading order.
  - HH10 refusals: a missing terms file; a terms file of another K_h;
    `hier` absent; an unreadable `eval_sim_npz`.
- Files of this block: `first_look/look_hier.py`,
  `hpc/pipeline/tests/test_smoke_look_hier.py`.
- Status: implemented (74f9e56, amendments 1-2): test_smoke_look_hier 10 pass; final check as L4.

### The launcher: `submit_look.py --hier` (orchestrator)

`python3 submit_look.py --config .. --eval-config .. --look-config ..
--control-cls C --hier [--dry-run] [--force]`: one `terms` job per top-level
node (`lk_hg<gggg>`: L4 with `--group g --ncpus hier.jobs.terms.ncpus`) and
the `finish` job (`lk_hier`: L5) `afterok` on them all, with the resources of
`hier.jobs` and the first look's queue, job script and environment. It prints
the levels with their node counts and one line per group. Refuses (exit 3):
no `hier` block; a bank that does not nest; `--control-cls` not a class of
the bank; a shard of the first look not sampled; `hier.eval_sim_npz` not a
file; a group that already has its terms json (unless `--force`).
`--dry-run` prints the qsub lines and writes nothing
(`LOOK HIER DRY RUN: <n> job(s) would be submitted; nothing written`); a
submission ends `LOOK HIER SUBMIT OK: <n> job(s) submitted` and writes
`jobs/submitted_hier.json`. Tests: `test_smoke_look_submit.py`
(`test_hier_dry_run`, `test_hier_refusals`, `test_hier_fake_qsub`).

### Sec. 7 amendment 1 (2026-12-13, at the gate; D-279 [orchestrator])

Points the entries above left open, as the code now has them:

- L4: `own_max_abs_nats` is JSON null when no (candidate, own window) pair
  is finite (A_G empty); the pass line then prints `nan`. L4 also refuses
  K_h > n_post, n_post not a multiple of M, a row of A_G found in no shard.
  HT7's own-term trigger: one candidate's `logq_draws` moved by 0.01 nats
  in a copy of an L1 shard, default tolerance (on the fixture the own term
  reproduces L1 exactly, so a tolerance of 1e-12 does not refuse).
- L5, window rows of `hier_nodes.csv`: every bank window has a row;
  `n_used` is 0 or 1; `n_candidates` is K_h for a window of A_G and 0 for a
  contaminated one; `joint_per_window` = `joint`; `loss_under_parent` is
  T[own first-ranked candidate, i] - T[the region's set, i] for a used
  window whose level-1 node has a set, NaN otherwise.
- L5: for a node without a set every `u_`, `v_`, `s_`, `d_` cell is NaN and
  `cand_row`, `cand_draw`, `cand_rank` are empty.
- L5 counts: `n_flagged` (json, pass line) = flagged among the
  non-contaminated windows; the pass line's node counts cover the levels
  1..L (not the windows); `nodes_per_level` and `nodes_without_set` include
  the window level; `nonfinite_joint` = the (node, candidate in C_n) pairs
  with a non-finite J_n at levels 1..L.
- L5 json: `eval_sim_npz` is {path, sha256}; `terms` a list of {group,
  label, npz, npz_sha256, json, json_sha256}; extra keys `shards`,
  `manifests`, `iter_files`, `outside_unit_box`, `files`.
- L5: the terms json's `bank` is compared with L1's, and with the
  configuration's only when that is not null. L5 also refuses terms whose
  `rows` are not A_G, whose bank columns differ from L1's, whose n_c is not
  n_w K_h, or whose `cand_u` is not L1's draw.
- L5 refuses a `--control-cls` that is the class of no window (as L2, L3 and
  the launcher do); the implementer's version warned.
- L5 exposes `node_sums(terms, used_cols, node_of_window, j)`: (H2)'s raw
  sum at every candidate of the file, used for (H5) and (H6);
  `node_scores` is that sum masked to NaN outside C_n, for (H3) only.
- The CSVs are written by L2's writer (repr floats), not pandas, so that
  the vector columns are byte-for-byte L2's; the vector columns are
  `u_<axis>`, `<axis>_<unit>`, `theta37_*`, `params37_*` as L2 names them
  (conn_prob through its own axis columns).

### Sec. 7 amendment 2 (2026-12-13, after the independent check; D-279 [orchestrator])

- S1: `look_common.load` refuses `hier.candidates_per_window` > `n_post`
  (as it does the first look's K), so the launcher refuses before any job.
- S3: L4's own-term check refuses when, for a candidate, exactly one of
  T[c, own window] and L1's `logq_draws` is finite; a pair with both
  non-finite is skipped as before.
- P1: `<n_w>` in L5's pass line is the number of non-contaminated windows.
- P2: the CSV cells are L2's writer's: booleans `True` / `False`, floats by
  `repr`, NaN as `nan`, a missing integer as an empty cell.
- S2 (noted, not changed): nothing ties `hier.eval_sim_npz` to the look's
  ensemble beyond the shapes (M, d_z); the path in the configuration is the
  guarantee, as for the window test.
- P3 (noted): the project's own tests do not run L1 -> L4 -> L5 on real
  files (the fixture has no `conn_prob` axis and no gate rows); the
  tester's `tests/spec/` suite does, on its branch.

### The launcher and the handoff (orchestrator, after L4 and L5)

The launcher is specified above. The handoff to the Neuro-astro chat for
the replays and the raster and cumulative-IFR figures per level is a
document under `docs/project/` on `main`, not code of this repository.

