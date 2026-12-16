# GCREDITS_TIMINGS -- davinci timings and search traces for the Google-credits proposal (v8)

| Date | Change |
|---|---|
| 2026-12-16 | v1.8, amendment 8: G5's environment is `sbi_export`, read from the existing re-detections' `mea_env.json` (D-298 corrects D-295 (2)); the first `g5` job failed in `brian_env` (no scipy). |
| 2026-12-16 | v1.7, amendment 7: round 2 of the final check (report `specs/test_reports/gcredits/2026-12-16_1713_incremental.md`) settled: a raising run summary's rows "not recorded" with the exception alone (F8); one G1 row for a failed A1 trace (F9); one row per item for a raising rows_g0_g1 (F10); parse_select's unread values (S9); status lines (S10). |
| 2026-12-16 | v1.6, amendment 6: the final check's findings settled (report `specs/test_reports/gcredits/2026-12-16_1555_full.md`): a raising block's rows keep their place with the exception (F1, F2), cluster_checks.sh writes no bytecode (F3), the configuration's roots normalised (F4), best_epoch None without an `epoch` field (F5, H2), select chunk counts (F6), statistics.median (F7); the spec's gaps S1-S8 stated. |
| 2026-12-16 | v1.5, amendment 5 (text): blocks H2 and K merged after their amendments; the four blocks' status lines; H2's second-report and K's accepted deviations recorded. |
| 2026-12-16 | v1.4, amendment 4 (orchestrator, plumbing): `jobs/cluster_checks.sh`, the kit's login-node checks as one script (sec. 6). |
| 2026-12-16 | v1.3, amendment 3 (K): the training runs' per-pass quantities divide by the passes actually made (passes_run = epochs_run * passes / epochs), and G3's new member gets the rows "passes run" and "wall per pass" the handoff asks for (D-296). |
| 2026-12-16 | v1.2, amendment 2: K's ISSUE settled -- `--device` omitted for a cpu run whose source declares none (the search's runner, b4584cf, is CPU-only and has no such flag); `check` prints the sigma runner checkout's HEAD, changes and reflog; G5 runs in `brian_env` (D-295); H2's bank_report takes every task's counts and seconds from the bank's completion markers, the logs only for a task without one (D-295), and the bank plan's commit; H2's accepted deviations recorded; text: `summarise`'s signature, the member record's `epochs`. |
| 2026-12-16 | v1.1, amendment 1 (text only): blocks H1 and T merged; the l_sel gloss made exact (the runner's 1e-6 nats margin); the deviations accepted at the gate recorded in the H1 and T entries; harvest.py's UTC stamp made timezone-aware (plumbing). |
| 2026-12-16 | v1. The contract of wave 1 (blocks H1, H2, T, K), written by the orchestrating chat (the SBI timings chat) under D-294; nothing implemented yet. |

This file is the specification of the kit `hpc/gcredits/` on branch
`sci/gcredits` (from `sci/coarse` e27548b). It is separate from
`specs/SPEC.md` because the kit is a measurement tool for one proposal, not a
stage of the pipeline. Decisions: D-294 (this work, approved by the user on
2026-12-16), D-293 (LindDUPCoarse stopped and to be deleted), D-149 (the
LindDUP search ranks trials on the report split), D-088/D-089 (split
85/10/5 by donor; the best fit's members share one split), all in
`docs/project/SBI_decisions_and_ideas_log.md` on `main`.

Pure ASCII, LF only, in every file of the kit (davinci; `hpc/.gitattributes`).

## 1. Goal

The Google-credits thread's handoff of 2026-12-13 asks for items G0-G10
measured on davinci. The kit answers them in two ways:

1. **The harvest** (`harvest.py`, read-only, on a login node): reads what
   davinci already records -- the LindDUP searches' ledgers, rounds files and
   runner records; the pipelines' `state.json`; the best fits' member records
   and GPU logs; the evaluations' sample records; the re-detection and bank
   logs; the extraction stage -- and the outputs of the new runs below. It
   writes the search traces (G0), the five best configurations (G1) and the
   reply table (G0-G10) under `$GC_ROOT/harvest/`.
2. **The new runs** (`make_runs.py` and `jobs/launch_runs.sh`): G2 (one trial
   of the costliest configuration at batch 512 on N ~ 200,000 windows, one
   A100, 12/24/48 cores streamed plus one in memory at 12 cores), G3 (one
   member of the A1 finalist on the same N), sigma_trial (five seed repeats of
   the A1 finalist at trial length on the full bank, `intel`), G5
   (re-detection at 1, 9, 16, 25, 64 electrodes, one core), G8 (one
   high-density well's extraction).

Consumers: the user, who pastes the reply table into the Google-credits
thread; that thread re-runs `check_budget_v8.py` from it.

## 2. Conventions

- **Units.** Time in seconds (`_s`) or hours (`_h`). Memory in GiB (`_gib`,
  2^30 bytes): PBS's own units are binary (PBS Pro: 1 kb = 1024 bytes;
  `gc_common.pbs_mem_to_gib`), the runner's probes report `ru_maxrss` /
  1024^2 (KiB to GiB) and the GPU check of 2026-11-27 gave GPU peaks in
  GiB, so the kit does the same; nvidia-smi's memory.used stays in MiB
  (`_mib`). NLL in nats per window (one bank row = one 180-s window), in
  the coordinates the runner trains in (the unit box for LindDUP).
- **Not recorded / not measured.** A value no file or record holds is
  `None` in Python and "not recorded" in the table; an item no run attempted
  is "not measured". Nothing is ever estimated or defaulted in place of a
  missing value: a function that cannot find a value returns `None` for it
  and says where it looked (a `why` string).
- **Read-only.** The harvest opens every source file for reading only and
  writes only under `$GC_ROOT/harvest/`. `qstat` is queried only with
  `--qstat`; nothing else touches the scheduler. The run kit writes only
  under `$GC_ROOT/` (subset folder, run folders) and submits only through
  `launch_runs.sh submit` without `DRYRUN=1`.
- **The configuration** is `hpc/gcredits/gc_davinci.json` (orchestrator's):
  every path, every queue and resource, every run's settings. Code takes no
  path from anywhere else. Loaded by `gc_common.load_config(path)`, which
  normalises `gc_root`, `home` and `keep_root` (`os.path.normpath`: no
  trailing slash, no `.` or `..`), so that a folder built from them compares
  equal wherever it is built [amendment 6, F4].
- **Path fallback.** `gc_common.resolve(path, cfg)`: the path if it exists;
  else, when `cfg["keep_root"]` exists, the same path re-rooted from
  `cfg["home"]` to `keep_root` (the tarball of LindDUPCoarse's small records,
  D-293/D-294, extracted there) if that re-rooted path exists; else the
  original path (which does not exist). A path outside `home` is returned as
  given [amendment 6, S1]. Every reader of a source path calls it.
- **Environment.** The harvest and `make_runs.py` run on a login node in
  `sbi_env` (python 3.11, numpy); stdlib plus numpy only, no torch, no
  scipy, no pandas; Python 3.8 syntax. `timed_run.py` runs inside the
  training job's environment (`sbi_gpu` or `sbi_env`) and imports torch
  only after the runner's own path setup.
- **Rows.** Every reported quantity is a row, built by `gc_common.row(...)`:
  `{"item": "G2", "quantity": str, "value": number | str | None, "unit": str,
  "source": str, "commit": str, "date": str, "note": str}`. `source` is the
  file path or the PBS job id the value came from; `commit` the git commit of
  the code that produced the value when known (else ""); `date` YYYY-MM-DD of
  the measurement (the record's own time stamp; else the file's mtime date,
  said in `note`).

## 3. The mathematics of G0 and G1 (block H1)

**Searches.** S in {A1, A2, A5}, the LindDUP arms' searches; the folder of S
is `<tune_root>/<S>/<campaign>` (campaigns S-A1, S-A2-only, S-A5-only).

**Trials and t.** `pipeline_rounds.json` lists the rounds r = 0, 1, ...,
each with its `trial_ids` in the order the file lists them. Concatenating the
rounds in order gives the trials tau_1, ..., tau_T: t is the position, 1-based.
Every trial listed counts in t, whatever its status (D-294 (4)). A ledger
record that no round lists (a tagged record, an orphan) is not in the trace;
it is listed under `orphans`.

**Status of a trial.** Its ledger record `trials/<id>.json`, field `status`
(absent = "ok", as the tuner reads it); without a readable record, the
status the pipeline's state gives it (`state.json` -> `stages` ->
`search_<S>` -> `sub` -> `trials` -> `<id>` -> `status`, e.g. "cancelled");
else "no_record". Records set aside (`<id>.json.<suffix><k>`) are ignored.

**Scores.** For trial tau with a readable runner record:
- l_sel(tau) = min over its epochs e of `history[e]["val_npe"]`, finite
  values only: the selection-split NLL of the best epoch. It equals the
  selection NLL of the state the runner keeps (`joint_train.train_joint`
  restores the best-val state) to within the runner's improvement margin:
  `train_joint` keeps the first epoch that beats the running best by more
  than 1e-6 nats (joint_train.py l. 368), so the two differ by at most 1e-6
  nats per window, and best_epoch differs only when a later epoch improves
  by less than that [amendment 1, 2026-12-16, from H1's report];
  best_epoch(tau) = that e's `epoch` field, the first such e on an exact tie
  of `val_npe` (as train_joint's strict improvement test keeps it), None
  with a why when that entry has no integer `epoch` [amendment 6, S8, F5];
  epochs_run(tau) = len(history).
- l_rep(tau) = the ledger record's `nll` (= the runner's `L`, the mean NLL
  over the report split, at the best-val state; the search's own ranking,
  D-149).
- Either is NaN (`None` in JSON) when its source is missing or not finite.
The runner record is the ledger's `runner_record` path, resolved; if that
does not exist, the one file matching `<search>/runs/<id>/*_seed*.json`
that is not `*_probe.json` (more than one: NaN, `why` says so).

**Best so far.** L*(t) = min over u <= t of l(tau_u), over finite values;
NaN while no finite value has been seen. Computed separately for l_sel
(L*_sel) and l_rep (L*_rep).

**Rounds and their ends.** round_sizes = the number of trial ids per round;
ends e_r = cumulative sums (e_0 = size of round 0). A round is *complete*
when every trial of it has status in {ok, failed, killed} (it ran); a round
with a trial cancelled, waiting, running, examining or no_record is
incomplete.

**The rule** (the handoff's; lag = 20 trials): for sigma > 0, the search is
converged at t when t - 20 >= 1, both L*(t - 20) and L*(t) are finite, and

    L*(t - 20) - L*(t) < sigma.

Reported per search, per split (sel, rep) and per sigma:
- `first_t_round_end`: the smallest t among the *candidates* at which the
  rule holds, None if none. Candidates = the ends e_r of complete rounds with
  e_r >= 70 and e_r - 20 also an end of a complete round (D-294 (4): with
  LindDUP's design 50 + 10 r, t = 70, 80, ..., 250).
- `holds_at_100`: the rule at t = 100 (None when 100 is not a candidate).
- `first_t_from_100`: the smallest candidate t >= 100 at which it holds (v8's
  protocol stops there; None if none).
- `first_t_any`: the smallest t in 21..T at which it holds, per trial in the
  order above (order-dependent within a round: reported as such).
- `max_drop_round_end`: max over candidates of L*(t - 20) - L*(t) (how far
  from converged the worst candidate was).

**The sigmas.**
- sigma_seed: the A1 best fit's members, each member record's `L`
  (report-split NLL); sigma_seed = sample SD, ddof 1, over the members with
  a finite `L` (D-136's ddof); n >= 2 else None. The members' split seed is
  recorded (it is the best fit's, not the search's).
- sigma_trial: the five seed repeats of the finalist (K's runs
  `sigma_seed<k>`), each its runner record's l_sel and `L` as above;
  sigma_trial_sel = SD (ddof 1) of the l_sel values (D-294 (3)), and
  sigma_trial_rep of the `L` values; n >= 2 else None.
- `--sigma <value>` (repeatable) adds fixed values for a sensitivity row.

**G1, the five best.** The A1 trials with status ok and finite l_rep,
sorted by l_rep ascending, ties by trial id; the first five with: rank,
trial_id, round, l_rep, l_sel, the ledger record's `config` verbatim, `arm`.
The same by l_sel is reported beside it (`by_sel`). Check: rank 1 by l_rep
equals the finalist of `SEARCH_COMPLETE.json` (`finalist.trial_id`); a
mismatch is reported, not hidden.

## 4. Blocks

### Block H1 -- traces (`hpc/gcredits/traces.py`)

- Status: implemented and gated (check 1 by the orchestrator; the smoke test passes on Python 3.8 and 3.13), d999782, merged 3af1681; final check: rounds 1 and 2 (`specs/test_reports/gcredits/`).
- Public API (signatures in the stub):
  - `best_so_far(scores) -> ndarray (T,) float64`
  - `rule_holds(lstar, t, sigma, lag=20) -> bool`
  - `first_t(lstar, sigma, candidates, lag=20) -> int | None`
  - `round_ends(round_sizes) -> list[int]`
  - `rule_candidates(ends, complete, lag=20, t_min=70) -> list[int]`
  - `read_search(search_dir, name, status_by_trial=None, wall_by_trial=None, cfg=None) -> dict`
  - `write_trace_csv(trace, path) -> None`
  - `top_k(trace, k=5, by="l_rep") -> list[dict]`
  - `sd_ddof1(values) -> float | None`
  - `members_sigma(best_fit_root, cfg=None) -> dict`
  - `sigma_trial(run_dirs, cfg=None) -> dict`
  - `rule_report(trace, sigmas) -> dict`
  - `rows_g0_g1(traces, top5, members, repeats, rules, files) -> list[dict]`
- Inputs: the search folder (`pipeline_rounds.json`, `trials/*.json`, the
  runner records, `SEARCH_COMPLETE.json`); optional maps from H2
  (`status_by_trial`, `wall_by_trial`: trial id -> status / dict with
  `wall_s`).
- `read_search` returns `{"schema": "gc_trace/1", "name", "search_dir",
  "trials": [{"t", "round", "trial_id", "status", "l_sel", "l_rep",
  "best_epoch", "epochs_run", "wall_s", "n_jobs", "record", "runner_record",
  "config", "why"}], "round_sizes", "round_complete", "ends", "finalist":
  {"trial_id", "nll"} | None, "ended_by", "orphans", "counts": {status: n}}`.
- `write_trace_csv` columns, in this order: `t, round, trial_id, status,
  l_sel, l_rep, Lstar_sel, Lstar_rep, best_epoch, epochs_run, wall_h,
  n_jobs` (empty field for None/NaN; floats with repr precision).
- `members_sigma` reads `<root>/member_seed<k>/*_seed<k>.json` (the runner
  records; not `*_probe.json`): returns `{"n", "seeds", "L", "sd", "mean",
  "min", "max", "split_seeds", "epochs_run", "best_epoch", "n_train",
  "records"}`.
- `sigma_trial` reads each run folder's runner record (`*_seed<k>.json`)
  and returns `{"n", "seeds", "l_sel", "l_rep", "sd_sel", "sd_rep",
  "records", "why"}`.
- `rule_report(trace, {"sigma_trial_sel": v, "sigma_seed": w, ...})` ->
  `{sigma_name: {"sigma": v, "sel": {...}, "rep": {...}}}` with the five
  fields of sec. 3 per split; a None sigma gives None fields.
- Library calls: `numpy` (`fmin.accumulate` or an explicit loop for L*,
  `std(ddof=1)`), `json`, `csv`, `glob`.
- Accepted at the gate (amendment 1; H1's report): a missing score is None in
  the returned dicts and NaN only inside the arrays given to `best_so_far`;
  `top_k` reads `arm` from the trial's ledger record; `orphans` = [{"trial_id",
  "record", "tag", "status"}]; `search_dir` = the path actually read (the
  keep_root fallback said in `why`); `ended_by` from SEARCH_COMPLETE.json,
  else from the rounds file; `rule_report` gives None fields for a sigma that
  is not a number > 0 (`rule_holds` and `first_t` still raise); a member
  folder with more than one `*_seed<k>.json` gives no L (ambiguous, a why),
  as for trials; `sigma_trial` reads the record in each run folder itself
  (K sets the runner's `--out-dir` to the run folder) and k from the folder's
  trailing `seed<k>`; l_sel is read whatever the trial's status; a round whose
  ids are out of id order gets a why; the rows of `rows_g0_g1` say "not
  reached", "no candidate", "not a candidate", "no finite drop" where a rule
  answer was computed and is None, and "not recorded" only where no record
  holds the value.
- Custom code: the rule and L* are a few lines of numpy; nothing in a
  library computes them.
- Oracles (smoke test `hpc/gcredits/tests/test_smoke_traces.py`): a
  hand-made trace whose L* and rule answers are known (known answer); L*
  against a brute-force double loop (reference); L* non-increasing,
  L* <= every score seen (invariants); NaN handling (a NaN first score, all
  NaN); round ends and candidates for 50 + 10 r with one incomplete round;
  a synthetic search folder (rounds file, ledger records with and without
  `runner_record`, a set-aside record, an orphan, a failed trial without a
  runner record) read end to end; the finalist check; ties in `top_k`.

### Block H2 -- records (`hpc/gcredits/records.py`)

- Status: implemented and gated (check 1 by the orchestrator; the smoke test passes on Python 3.8 and 3.13), 7f6d50b (amendment 2), merged 0f2a6c8; final check F5 fixed in 8910fc8, merged ceb6859 [amendment 7, S10]; final check: rounds 1 and 2 (`specs/test_reports/gcredits/`).
- Public API:
  - `stage_jobs(state, stage) -> list[dict]`
  - `trial_status(state, stage) -> dict`
  - `trial_walltimes(state, stage) -> dict`
  - `members_report(best_fit_root, state, stage, device, cfg=None, qstat=None) -> list[dict]`
  - `bank_report(task_logs_dir, bank_root, state, stage, cfg=None, qstat=None) -> dict`
  - `eval_report(eval_root, cfg=None, qstat=None) -> dict`
  - `redetect_report(out_root, cfg=None) -> dict`
  - `extract_report(state, stage, out_root, cfg=None, qstat=None) -> dict`
  - `rows_records(reports) -> list[dict]`
- Uses `gc_common` for `read_json`, `load_state`, `parse_select`,
  `qstat_fields`, `gpu_index_from_log`, `gpu_util_summary`, `resolve`,
  `row`.
- **stage_jobs**: the stage's `jobs` list from `state.json`, each normalised
  to `{"id", "role", "submitted_utc", "finished", "exit_status",
  "walltime_s", "host", "ncpus", "ngpus", "mem_gib", "log"}`; ncpus, ngpus and
  memory parsed from the job's `cmd` (the qsub line's `-l select=...`) by
  `gc_common.parse_select`, None when absent: the totals over the select's
  chunks (joined by `+`), each chunk's values times its count N in
  `select=N:...` (1 when absent), as PBS allocates them [amendment 6, F6,
  S5]. Only the values the chunks name count: a chunk that names no value
  of a key adds nothing to it (PBS's per-chunk defaults are not read; every
  job the kit reads is `select=1` with one chunk), and a value that does not
  parse makes that key's total None [amendment 7, S9].
- **trial_status / trial_walltimes**: from `stages[<stage>]["sub"]["trials"]`
  (`status`; `jobs` = job ids) joined with `stage_jobs` by id; `wall_s` =
  sum of the finished jobs' `walltime_s` (None if any finished job lacks it,
  `why` says so), `n_jobs`, `hosts`. Fallback without `sub`: jobs whose role
  starts with `trial <first 12 chars of the id>`.
- **members_report** (G3; one dict per member seed found in
  `<root>/member_seed<k>/`): `seed`, `split_seed`, `record` (runner record
  path), `epochs_run` (len(history)), `best_epoch`, `passes` and `epochs`
  (the record's `passes`; `epochs` its top-level field, else `config.epochs`,
  the runner's vars(args): the main record has no top-level `epochs`,
  run_joint_arms.py l. 1258-1291; amendment 2, text), `passes_per_epoch` = passes / epochs,
  `passes_run` = epochs_run * passes_per_epoch, `n_train`, `n_sel`, `L`,
  `wall_s` (sum over the member's jobs in the stage, matched by the member's
  argv/log names `member_seed<k>.<n>.*` or role), `wall_per_pass_s` =
  wall_s / passes_run, `ncpus`, `ngpus`, `device`; on a GPU member
  (`device == "cuda"`): `gpu_index` from its job log's `gpu choice` line and
  `gpu` = `gc_common.gpu_util_summary(<argv stem>.gpu_util.csv, index)`;
  with `qstat`: `mem_gib` (`resources_used.mem`), `cput_s`. A member without
  a record (stopped) is listed with `record: None` and its epochs counted
  from its job log's `epoch N |` lines when the log exists (`why` says so).
  Note: wall_s includes start-up, per-epoch scoring and the final
  diagnostics; the row says so.
- **bank_report** (G6). Per task i, its counts and seconds come from its
  completion marker `<bank_root>/tasks/task_<iiii>.json` (Sbi-extractor
  `export_windows/bank_export.py` l. 409-418: written once when the task
  completes, kept across rounds): `rows_read` = `totals.read`, `rows_kept`
  = `totals.kept`, `seconds` = `finished` - `started` (ISO stamps with their
  UTC offset, 1-s resolution), `host` = `host`; `source` "marker". A task
  without a marker (failed, or not run) takes the `[task] read R, kept K,
  dropped by the floor D (...), S s` line of its newest-round log
  `bank_task_<i>.log` in `task_logs_dir` (Sbi-extractor
  `export_windows/<tag>/logs/`; logs of earlier rounds ignored, said in
  `why`), `source` "log". Where a task has both a marker and a read line in
  a newest-round log, the log's R must equal `totals.read`: a difference
  goes into the task's `why`, and the marker's figures stand. A marker
  whose `plan_sha256` differs from `BANK_RECORD.json`'s is not counted
  (`why`). The marker's span starts after `export_task`'s plan checks and
  the log's S at `bank_task.py`'s start, so the two differ by the plan's
  loading; the rows say the seconds are the markers' (amendment 2, D-295:
  every task of every round is counted, where the logs of a rerun round
  hold only the rerun tasks' read lines). The bank's `BANK_RECORD.json`
  (rows written); the stage's jobs for the array and the verification job
  (role `bank verify ...`). Returns `tasks` (index, rows_read, rows_kept,
  seconds, host, source), `n_markers`, `n_tasks_counted`, `rows_read`,
  `rows_kept`, `task_seconds` (sums over the counted tasks),
  `process_s_per_window` = sum seconds / sum rows_read, `ncpus_per_task`
  (from the array job's cmd or qstat; None if neither: the pipeline records
  the bank array with cmd `["launch_bank.sh", "array"]`, bank.py l. 681,
  which holds no select, so in practice it needs `--qstat`, and without it
  the core-second rows say so [amendment 6, S6]), `core_s_per_window`
  = process_s_per_window * ncpus_per_task (None if ncpus is None), and the
  same two per window kept, `process_s_per_window_kept` = sum seconds / sum
  rows_kept and `core_s_per_window_kept` (the bank's windows are the kept
  rows; per window read is the processing rate; both are rows of the
  table, labelled),
  `verify` (walltime_s, ncpus, core_h), and `commit`: the bank plan's
  `git` (the plan file `BANK_RECORD.json` names; `export_windows/bank_plan.py`
  l. 379), for the rows' commit column (amendment 2).
- **eval_report** (G7): every sample provenance JSON the recordings
  evaluation wrote under `<eval_root>/samples/` (the writer is SBI
  `sci/tool`'s `hpc/pipeline/evaluation/ev_rec_sample.py`: fields `seconds`,
  `ncpus`, `torch_threads`, among others -- read the writer for the exact
  names), the `REC SAMPLE OK` lines of `<eval_root>/jobs/logs/*.log`, and
  the jobs' ids from those logs for qstat. Returns per ensemble: `seconds`,
  `ncpus`, `torch_threads`, `core_h_allocated` = seconds * ncpus / 3600,
  `n_post`, `n_draw_rows`, `n_rows_sim`, `n_windows_real`, `M`, and with
  qstat `cput_s`, `mem_gib`, `walltime_s`; the report job likewise when
  found.
- **redetect_report** (G5, existing runs): the re-detection's per-task
  records under `out_root` (written by ANN's `submit_mea_array.sh` /
  `process_campaign.py`; Sbi-extractor's `sim_reextract/c8_diag.py` reads
  host, workers and times from them: read both for the format) and the
  `REEXTRACTION_RECORD.json`: per task, workers, simulations processed and
  seconds; `s_per_sim_per_worker` = seconds * workers / simulations
  (one worker per topology, D-071), with `n_side` and electrodes from the
  record's `extra_args`. Summary: median and range over tasks.
- **extract_report** (G8, the LindDUPCoarse extraction): the stage
  `real_extraction`'s jobs (`stage_jobs`), the cohort manifest and the
  per-well `traces_meta.json` under `out_root` (Sbi-extractor's
  `cohort_manifest.py`, `run_channel_subset_extraction.py`: read them for
  the fields); per well: walltime_s, ncpus, core_h = walltime_s * ncpus /
  3600, with qstat `mem_gib`, `cput_s`; electrodes, duration, fs from the
  manifest.
- **rows_records**: rows for G3 (existing members), G5 (existing
  re-detections), G6, G7, G8 (LindDUPCoarse), in the order of sec. 6.
- Every report carries `why` strings for each None, the files it read
  (`sources`) and `job_ids`, the PBS job ids it found: the harvest calls
  every report once, queries those ids in one `qstat` pass (with
  `--qstat`) and calls the reports again with the records (`qstat`
  argument: {job id: fields}).
- Library calls: `json`, `glob`, `re`, `statistics` / numpy.
- Custom code: log-line parsers (no library parses these project logs).
- Accepted at the gate (amendment 2; H2's report): a member's jobs are the
  ids of `sub.members[k].jobs` when listed (best_fit.py drops `sub.members`
  but keeps the stage's jobs when the finalist changes, and the new members
  reuse the roles and log names), else the spec's role / file-name match,
  and the jobs not counted are named in `why`; a trial or member with no
  finished job has wall_s None, not 0; a job the state still has as running
  counts once PBS gives it an exit status; PBS's walltime stands in for a
  missing state walltime; slots held and released (exit 94/96) are counted
  and named; a member's mem_gib is the max and cput_s the sum over its
  jobs, None if a job lacks a PBS record; without `sub.trials` the trials
  are keyed by the 12-character role prefix (harvest.py maps them to full
  ids); a GPU member's `gpu_index` and `gpu` are its last job's, every
  job's in `gpu_by_job`, and a log with no `gpu choice` line gives gpu None
  (never all GPUs of the node pooled); `n_windows_real` from the job log's
  `bank <r>: <n> window(s)` lines; the report job's ncpus from its `EVAL
  JOB` line and its seconds the sum of REC_REPORT_COMPLETE.json's three
  phases; re-detection seconds = mea_manifest.json's mtime - mea_env.json's
  `written` (its UTC offset honoured), electrodes = n_side^2, idle workers
  (more workers than topologies) counted and named; extraction subjob ids
  from each well's array log (`RUN_ARGV: host <h>, job <id>`), ncpus from
  PBS else `sub.cores.per`, wells joined to logs by out_dir, else by
  culture; an absent best-fit root gives one stub entry (seed None) with
  the reason; rows: G3 per member, G5 median/min/max per project, G6 six
  rows per project, G7 per ensemble plus the report job, G8 per-well
  median/min/max (and the sum for core hours); dates are the records' own
  stamps, else the file's mtime (said in the note).
- Accepted at the gate of amendment 2 (H2's second report): a marker that
  cannot be used (unreadable; no totals.read, totals.kept, `started` or
  `finished`; a stamp without its UTC offset) falls back to the task's log,
  its problem in the task's why, while a marker of another plan is not
  counted and does not fall back; without BANK_RECORD.json there is no
  plan_sha256 to check, so every marker counts and why["plan_sha256"] says
  so; `n_from_logs` and `counting` (the rows' note) beside `n_markers`; the
  verification job's row has no commit (it runs SBI's
  `tools/bank_verify.py`, not the bank plan's code); `last_task_started` is
  the latest by parsed time.
- Oracles (`hpc/gcredits/tests/test_smoke_records.py`): a synthetic davinci
  tree (state.json with a search stage, a best fit stage with CPU and GPU
  members, a bank stage; member records; device_check logs with a `gpu
  choice` line and a `gpu_util.csv`; bank task logs from two rounds; an
  evaluation sample JSON and log; a re-detection task record; an extraction
  stage) built from the formats the writers use (cite file and line in the
  test); known sums and ratios checked; a missing file gives None plus a
  `why`, never an exception; nothing is written outside the test's temp dir
  (checked by listing the tree before and after).

### Block T -- timed runner (`hpc/gcredits/timed_run.py`)

- Status: implemented and gated (check 1 by the orchestrator; the smoke test passes on Python 3.8 and 3.13), eb9c3f9, merged 45ef941; final check: rounds 1 and 2 (`specs/test_reports/gcredits/`).
- CLI: `python3 timed_run.py --timing-json <path> -- <runner.py> <runner args...>`.
- Runs `run_joint_arms.py` in this process (`runpy.run_path(runner,
  run_name="__main__")`, `sys.argv = [runner] + args`) after putting the
  runner's own import paths on `sys.path` the way the runner does (read the
  runner's header) and replacing, in the module `joint_train` that the
  runner imports by that name, `evaluate_npe_shards`, `evaluate_npe` and
  `train_joint` with timed wrappers. The runner binds these names at import,
  after the replacement, so it calls the wrappers; nothing in the runner
  changes. The wrappers synchronise the CUDA device (when torch has
  initialised CUDA) before taking each time stamp, so asynchronous GPU work is
  charged to the phase that queued it.
- Writes `<path>` (atomically: temporary file, then rename) even when the
  runner raises or exits non-zero, and re-raises / exits with the runner's
  status:
  `{"schema": "gc_timing/1", "argv": [...], "runner": path, "exit_code":
  int, "error": str | None, "t_start_utc", "t_end_utc", "total_s",
  "setup_s" (start to the first train_joint call), "train_joint_s",
  "scoring_calls": [{"start_s", "end_s", "dur_s"}] (relative to start),
  "scoring_total_s", "training_s" (= train_joint_s - scoring_total_s),
  "post_s" (end of train_joint to the end), "epochs_scored",
  "host_maxrss_gib" (`resource.getrusage(RUSAGE_SELF).ru_maxrss`, KiB on
  Linux, / 1024^2, as the runner's probe), "torch_threads", "device"
  ("cuda" when CUDA was initialised, else "cpu"), "gpu_name",
  "gpu_peak_allocated_gib", "gpu_peak_reserved_gib"
  (torch.cuda.max_memory_allocated / max_memory_reserved / 2^30),
  "cuda_visible_devices"}`.
- Prints as its last line, on success:
  `TIMED RUN OK: total <s> s, training <s> s, scoring <s> s (<p> %), epochs <n>, host peak <g> GiB, gpu peak <g> GiB`;
  on failure `TIMED RUN FAILED: <exit code or exception>` (the JSON written).
- `train_joint` called more than once (a probe's warm-up): every call timed,
  `train_joint_s` the sum, `train_joint_calls` the count.
- Library calls: `runpy`, `time.perf_counter`, `resource`, `json`, torch
  only if already imported by the runner.
- Accepted at the gate (amendment 1; T's report): scoring calls made outside
  any `train_joint` call (the probe's validation rows) go to
  `scoring_calls_outside` and are in none of the sums, so `training_s =
  train_joint_s - scoring_total_s` holds; `argv` is the runner's ([runner] +
  its arguments), `runner` its absolute path; the clock starts in `main`
  after the CLI is read (the imports of joint_train and torch are in
  `setup_s`); `epochs_scored` counts the in-training scoring calls that
  returned; a usage error exits 2 with no JSON; KeyboardInterrupt gives 130; a
  PBS walltime kill (SIGTERM, SIGKILL) leaves no JSON (no signal handler: it
  would change how the runner reacts to signals), so the runs' walltimes are
  set with room.
- Custom code: the wrapper (no library times another script's inner calls).
- Oracles (`hpc/gcredits/tests/test_smoke_timed_run.py`): (1) a stand-in
  runner and a stand-in `joint_train` module in a temp dir, with known
  sleeps in training and scoring: the measured phases match the sleeps
  within 0.05 s (timer resolution plus scheduling; the stand-ins sleep at
  least 0.2 s); the JSON's fields and types; a runner that raises: JSON
  written, exit code non-zero, `error` set; a runner that calls `sys.exit(3)`:
  exit code 3. (2) When torch, sbi and zuko import (a venv with torch 2.10.0
  CPU and sbi 0.27.0, as `sbi_env`): the real `run_joint_arms.py` of this
  checkout on a toy bank written with `latent_bank.write_shard` (a few
  hundred rows, W small enough for the encoder's minimum length -- read the
  device suite `hpc/joint/stage3/smoke_test_device.py` for a toy bank that
  works), 2 epochs, streamed: `epochs_scored == 2`, scoring and training
  positive, the runner's own record written; skipped with the reason when
  torch is missing.

### Block K -- run kit (`hpc/gcredits/make_runs.py`, `hpc/gcredits/gc_measure.py`, `hpc/gcredits/runs_summary.py`, `hpc/gcredits/jobs/launch_runs.sh`)

- Status: implemented and gated (check 1 by the orchestrator; the smoke test passes on Python 3.8 and 3.13), 98ea19f (amendments 2 and 3), merged e6c9d80; final check: rounds 1 and 2 (`specs/test_reports/gcredits/`).
- **Subset** `make_subset(bank_glob, n_target, out_dir) -> dict`: the bank's
  shards sorted by name; each shard's row count from the `x` header without
  decompressing it (`latent_bank.npz_member_shape(z, "x")`, SBI
  `hpc/joint/stage1/latent_bank.py`); shards taken in order until the
  cumulative count reaches n_target (whole shards, D-294 (5)); `out_dir` gets
  one symlink per shard and one per sidecar (`<shard>.json`, which
  `ShardIndex` opens beside each shard path) and `SUBSET.json`
  `{"schema": "gc_subset/1", "source_glob", "n_target", "n", "shards":
  [{"name", "source", "rows"}], "created_utc"}`. Idempotent: an existing
  `out_dir` with the same `SUBSET.json` shards is reused; one that differs
  is refused (exit 2). The source shards are never written.
- **Argv conversion** `convert_argv(source, out_dir, device, threads,
  sim_shards=None, seed=None, split_seed=None, buffer_shards=None,
  runner=None, python="python3", wrapper=None, timing_json=None) -> list`:
  from a `run_joint_arms.py` command (one argument per line, or the
  `argv` list of a ledger record): drop `--resume`, `--dry-run`,
  `--stop-after-epoch V`, `--probe-steps V`, `--probe-val-rows V`,
  `--probe-full-loss`; set `--out-dir`, `--threads`, `--device` (only when
  the device is cuda or the source already carries `--device`: the runner's
  default is cpu, and the search's runner -- SBI `sci/pipeline` b4584cf --
  declares no `--device` and runs on the CPU only, so for a cpu run from
  such a source the flag is omitted and the command means the same
  [amendment 2, from K's ISSUE]), and `--sim-shards` / `--buffer-shards`
  when given; when `seed` is given, set
  `--seed` and set `--split-seed` to `split_seed` if given, else to the
  source's effective split seed (its `--split-seed`, else its `--seed`), so
  that a new seed never redraws the donor split (G9); replace the
  interpreter with `python`; replace the runner path with `runner` when
  given; when `wrapper` is given, the command becomes
  `[python, wrapper, "--timing-json", timing_json, "--", runner_path, args...]`.
  Reuses `read_argv`, `flag_value`, `set_flag`, `drop_flag` of SBI
  `hpc/joint/stage3/device_probe_argv.py`. Refuses (ValueError) a source
  that is not a `run_joint_arms.py` command or an `--out-dir` equal to the
  source's.
- **Runs** `plan_runs(cfg, only=None, write=True) -> list[dict]`
  (arguments by position or keyword; amendment 6, S3) and the CLI
  `make_runs.py --config gc_davinci.json plan|show [--only NAME ...]`:
  writes, per run, `$GC_ROOT/runs/<name>/` with `run.argv` (one argument
  per line) and `run.json`:
  `{"schema": "gc_run/1", "name", "item" ("G2"|"G3"|"SIGMA"|"G5"|"G8"),
  "kind" ("trial"|"member"|"seed_repeat"|"redetect"|"extract"),
  "config_label", "device", "queue", "ncpus", "ngpus", "mem", "walltime",
  "env", "repo" (the checkout whose code runs), "argv_file", "log",
  "timing_json" | None, "measure_json" | None, "gpu_util_csv" | None,
  "source" (the argv or record it was converted from), "N" | None,
  "subset" | None, "buffer_shards", "seed", "split_seed", "passes",
  "epochs", "patience", "b_sim", "qsub" (the qsub argv), "created_utc"}`.
  The runs (D-294 (2), (3), (5); names fixed):
  - `g2_c12`, `g2_c24`, `g2_c48`: source `g2.source_argv` (the gate's
    costliest at batch 512), subset N, device cuda, threads = cores,
    `--buffer-shards 4` (the source's), wrapper `timed_run.py`, queue gpu,
    `ngpus=1`, the gcredits checkout's runner (it has `--device`).
  - `g2_c12_mem`: as `g2_c12` with `--buffer-shards 0`.
  - `g3_c12`: source the A1 best fit's member seed 1 argv (the newest
    `member_seed1.<n>.argv`), subset N, device cuda, threads 12, wrapper.
  - `sigma_seed1` ... `sigma_seed5`: source the finalist's ledger record's
    `argv`, full bank (its own `--sim-shards`), device cpu, threads 48,
    seed k, split seed = the source's (0), queue intel, the runner of the
    source (the checkout that ran the search; `--device` omitted when it
    declares none, as above), no wrapper; its runner record is what H1
    reads.
  - `g5`: one CPU job, in the environment `runs.g5.env` (`sbi_export`: the
    environment the LindDUP re-detections ran in, as each task's
    `mea_env.json` records (`env_name`); amendment 8, D-298. [corrected
    2026-12-16: amendment 2 said `brian_env`, from `submit_mea_array.sh`'s
    `DEFAULT_ENV_NAME`; on davinci that environment has no scipy and the
    first `g5` job, 2125798, failed at import]), that runs, for each n_side in
    `g5.n_side`, the
    command `python3 <tools>/process_campaign.py --campaign <task> --out
    <run>/out_nside<k> --library <tools>/eap_library.npz --workers 1
    --limit_topos 1 --limit_iters <n> --n_side <k> --pitch <p> --edge <e>
    --fs <fs>` through `gc_measure.py` (one `measure_nside<k>.json` each);
    `<task>` = the first folder of `g5.campaign_glob` (sorted) holding a
    `topo_*` folder; read ANN's `process_campaign.py` for its CLI.
  - `g8_hd`: one CPU job running, through `gc_measure.py`, the per-well
    command that Sbi-extractor's `extractor/run_extractor_array_mea.pbs` runs
    for one well of the DUP15HD cohort of record (its flags from
    `g8.flags_file`; the well from `g8.ptrain_folder`, or the first well of
    `g8.cohort_manifest`), its output redirected to `<run>/out/`; read that
    job script, `list_extraction_jobs.py` and
    `run_channel_subset_extraction.py` for the exact command.
  A run whose config holds a value starting `[to verify` is refused with
  the field named (exit 2); `--only` restricts to the named runs.
- **Measure** `gc_measure.py --json <path> [--label L] -- <command...>`:
  runs the command as a child process (`subprocess.Popen`, stdout and
  stderr passed through to this process's own and the last 40 lines kept),
  and writes `{"schema": "gc_measure/1", "label", "argv", "exit_code",
  "t_start_utc", "t_end_utc", "wall_s", "user_s", "sys_s",
  "maxrss_gib_children" (the children's ru_maxrss, KiB / 1024^2),
  "stdout_tail"}` from `time.perf_counter` and
  `resource.getrusage(RUSAGE_CHILDREN)`; exits with the child's status.
- **Launcher** `jobs/launch_runs.sh {check|plan|submit} [NAME ...]`
  (bash; `set -euo pipefail` with the conda block of the
  `hpc-git-delivery` rule only if it activates an environment; it needs only
  `python3` of the caller's `sbi_env`):
  - `check`: read-only facts for the plan: the GPU nodes' cores, GPUs and
    memory (`pbsnodes -a`, filtered to nodes with `resources_available.ngpus`
    > 0), the queues' limits (`qmgr -c "list queue gpu"`, `intel`, `cpu`
    when allowed), the checkouts' commits, whether every source file of the
    configuration exists; prints `CHECK OK` or `CHECK FAILED: <what>`.
    For the sigma runs it also prints, as information that fails nothing,
    the source checkout's HEAD (short sha, commit date, subject), the
    number of tracked files changed under its `hpc/` (`git status
    --porcelain --untracked-files=no -- hpc`), and the moves of its HEAD
    since 2026-11-20 (`git reflog --date=iso`): sigma_trial is meant to run
    on the search's code, and the run sheet asks the user to compare them
    with the end of the A1 search (2026-12-03 03:55) [amendment 2].
  - `plan`: `make_runs.py plan` (writes the run folders; submits nothing);
    prints each run's qsub line and `PLAN OK: <n> run(s)`.
  - `submit`: for each named run (all by default) submits its `qsub` line;
    `DRYRUN=1` prints the lines and submits nothing (D-294: dry run
    first); refuses a run whose `run.json` is missing or whose folder
    already holds a log or a timing/measure JSON (a run is never
    overwritten); prints `SUBMITTED <name> <job id>` per run.
  The GPU and CPU training runs and the G5/G8 jobs are submitted as
  `hpc/joint/stage3/jobs/device_check.pbs` with `MODE=argv`,
  `ENV_NAME=<env>`, `REPO=<the run's checkout>`, `ARGV_FILE`, `WORKDIR` (it
  picks the idle GPU, logs nvidia-smi every 5 s to
  `<argv stem>.gpu_util.csv`, and works without a GPU too); `-o <run>/run.log`.
- **Runs summary** `runs_summary.py`: `summarise(gc_root, cfg=None,
  qstat=None) -> list[dict]` (the stub's and harvest.py's signature;
  amendment 2, text) and `rows_runs(summary) -> list[dict]`: per run folder with a
  `run.json`: the timing JSON (G2, G3: total, setup, training, scoring and
  its share, post, epochs scored, host and GPU peaks), the GPU log
  (`gc_common.gpu_util_summary` with the index from the run log's `gpu
  choice` line), the runner record for passes and N (`n_train`, `n_sel`,
  `steps_per_epoch_effective`, `history` length, best epoch), the measure
  JSONs (G5: per n_side, `s_per_sim` = the `[mea] ... processed in X s`
  line's X / simulations done, workers 1; G8: wall, user + sys = core
  seconds, maxrss), and with qstat the job's `resources_used`. For each
  training run (G2, G3): passes_run = epochs_run * passes / epochs (the
  record's `passes`; `epochs` its top-level field, else `config.epochs`;
  epochs_run = len(history)): the passes actually made, fewer than `passes`
  when the run stopped early; and wall_per_pass_s = total_s / passes_run;
  both are rows (for G3 they answer "passes before early stopping" and
  "wall time per pass"), with epochs_run of epochs and the requested passes
  in the note. G2's rows include u_N = wall_h / (passes_run * N) and
  u_train = wall_h / (passes_run * n_train) in GPU-h per window per pass
  (v8's u divides by the whole set's N), and the scoring share [amendment
  3, D-296: per pass is per pass made; for a run that ran all its epochs
  passes_run = passes and nothing changes]. sigma_trial is H1's; runs_summary
  lists only the repeats' wall times and status. Each run's dict carries
  `job_ids` (from its run log's `job` line, `device_check.pbs` prints
  `job : <id>`), as H2's reports do.
- Accepted at the gate (K's two reports; amendment 5): the runner's
  `--out-dir` is the run folder itself; the subset folder is
  `$GC_ROOT/subset_<n_target>` and `--sim-shards` is `<subset>/<the
  basename of bank_glob>`; `make_subset` also refuses n_target < 1, a glob
  with no match, a shard without its sidecar, two shards of one name, a bank
  with fewer rows than n_target and a subset folder holding anything but its
  links (a removed link is re-created); `convert_argv` keeps the stub's
  signature and also refuses a source without `--out-dir`, a first argument
  that is not a python interpreter, `--out-dir` or `--device` given twice,
  `--seed` / `--split-seed` given twice when the split seed is derived, a
  wrapper without timing_json and a device other than cpu or cuda; a source
  that starts with the runner gets `python` prepended; with neither
  `--split-seed` nor `--seed` the effective split seed is the runner's
  default 0; `split_seed` without `seed` sets `--split-seed`; G3's newest
  member argv has the largest `<n>`, compared as a number; REPO is
  `runs.checkout` for G2, G3, G5 and G8 (device_check.pbs needs an SBI
  checkout) and the source runner's checkout for the sigma runs, the qsub
  script always `runs.checkout`'s device_check.pbs, run.json "repo" the
  code that runs (`g5.tools`, `g8.sbix`), and `-v` carries only MODE,
  ENV_NAME, REPO, ARGV_FILE and WORKDIR (no WORK_ROOT, so activate_env.sh
  writes nothing outside $GC_ROOT); G5 is one `bash -c` job running the
  five measured commands in turn and exiting with the last failing status,
  and `plan` refuses G5 without `eap_library.npz` (process_campaign.py would
  write one into tools/); with `ptrain_folder` null, G8's well is the first
  cohort-manifest well's `traces_meta.json` `source_folder`, its flags the
  single `EXTRA_FLAGS` line, its output `measure_extract.json` (label
  "extract"), plots on as in the array job; run.json's `measure_json` is a
  list for G5 and a string for G8, seed, split_seed and buffer_shards are
  the effective values, passes, epochs, patience and b_sim as given or
  None, N None for the sigma runs, `gpu_util_csv` only for cuda runs, and
  the G5 and G8 `config_label` composed by make_runs; `plan` is
  all-or-nothing and never rewrites a run folder holding anything besides
  run.argv and run.json ("kept"); `submit` writes `<run>/run.jobid` after
  qsub succeeds (PBS writes the `-o` log only at the end), refuses a folder
  holding anything besides run.argv and run.json, goes on after a refused
  run (exit 2) and stops at a qsub failure (exit 1), and by default submits
  the runs that have a run.json; `check` fails when a planned command's flag
  is not declared by its runner, not when qmgr refuses to list a queue; its
  sigma section (information) prints the runner path and the ledger record
  that names it, HEAD's committer date, and the reflog entries whose
  `HEAD@{date}` is on or after 2026-11-20, newest first (both dates are
  constants of make_runs.py), runs git with GIT_OPTIONAL_LOCKS=0 (git >=
  2.15) so that `git status` rewrites no index, and prints "not known" for
  what it cannot read; gc_measure copies stdout through (the last 40 lines
  kept), inherits stderr, forwards SIGTERM and SIGINT to the child (the JSON
  is still written at a walltime kill), exits 128 + N for a signal and
  127 / 126 when the command cannot start, and prints a final GC_MEASURE
  line; runs_summary computes the u's and wall per pass from the timed
  runner's total_s on one GPU, per pass only for the kinds trial and member
  (passes_run 0 is a value; wall per pass and the u's are then None with a
  why), the scoring share as scoring_total_s / train_joint_s in %, the best
  epoch as the smallest finite val_npe, G8's T_rec and n_present from the
  run's output fragment, job ids from the log's `job :` lines and the
  marker, the commit from the log's `repo (...)` line for training runs and
  from the fragment's extractor_commit for G8; a run never submitted, or
  without a folder, is one "not measured" row; the seed repeats' wall times
  need `--qstat`.
- Oracles (`hpc/gcredits/tests/test_smoke_make_runs.py`): a toy bank of
  real shards (`latent_bank.write_shard`, numpy only) -> the subset's N and
  symlinks, idempotence, refusal; `convert_argv` on argv files shaped like
  a gate probe's, a member's and a ledger record's (flags dropped and set,
  the split seed kept when the seed changes, the wrapper prefix); `plan`
  on a fake davinci tree with a fake `qsub` (no real submission): run
  folders and `run.json` fields; `[to verify` refusal; `submit` with
  `DRYRUN=1` prints and submits nothing, without it calls the fake `qsub`
  and refuses a second submission; `gc_measure.py` on `sleep 0.3` and on a
  failing command; `runs_summary` on fake run folders (a timing JSON, a
  gpu_util.csv and log, measure JSONs with `[mea]` lines, a runner record):
  known ratios.

## 5. Data flow

```
gc_davinci.json --gc_common.load_config--> harvest.py
  state.json --records.trial_status/trial_walltimes--> traces.read_search --> traces_<S>.csv, rule_report, top5
  member records --traces.members_sigma--> sigma_seed --> rule_report
  runs/sigma_seed<k>/ --traces.sigma_trial--> sigma_trial --> rule_report
  records.members_report / bank_report / eval_report / redetect_report / extract_report --> rows (G3, G5, G6, G7, G8)
  runs/<name>/ (run.json, timing.json, measure_*.json, *.gpu_util.csv) --runs_summary--> rows (G2, G3, G4, G5, G8)
  static rows (G4 memory facts, G8 formats, G9, G10: harvest.py) + all rows --> REPLY_TABLE.md, harvest.json
make_runs.py plan --> runs/<name>/{run.argv, run.json}; launch_runs.sh submit --> device_check.pbs --> timed_run.py --> run_joint_arms.py
```

## 6. The entry point `harvest.py` (orchestrator) and the reply table

`python3 hpc/gcredits/harvest.py --config hpc/gcredits/gc_davinci.json [--qstat] [--sigma V ...] [--out DIR]`
writes `$GC_ROOT/harvest/` (or DIR): `traces_A1.csv`, `traces_A2.csv`,
`traces_A5.csv`, `top5_A1.json`, `harvest.json` (every report), and
`REPLY_TABLE.md` (one row per quantity: Item, Quantity, Value, Unit, Source,
Commit, Date, Note), and prints `HARVEST OK: <n> row(s), <m> not recorded;
wrote <dir>`. Order of the rows: G0, G1, G2, G3, G4, G5, G6, G7, G8, G9,
G10, then SIGMA (the seed repeats' status and wall time) and ERR (one row
per block that raised, its exception's last line in Note) [amendment 6,
S2]. A block that raises is reported in its rows as "not recorded" with the
exception's last line in Note, and the harvest goes on (`HARVEST OK` then
says `with <k> error(s)`). Which rows [amendment 6, F1, F2, S4]: an H2
report's rows, by item and project; every row of the run summary when it
raised, each "not recorded" (value None) with the exception alone in Note
[amendment 7, F8]; a search whose trace raised keeps one G0 row (and, for
A1, the one G1 row of a missing trace, which carries the exception too
[amendment 7, F9]), and its `traces_<S>.csv` is not written (the Note says
so); a rows function that raised gives one "not recorded" row per item it
fills (for rows_g0_g1: one G0 row and one G1 row [amendment 7, F10]). The
ERR rows stay as a summary.

`hpc/gcredits/jobs/cluster_checks.sh` (orchestrator; amendment 4): the
kit's checks on davinci's login node, run before the harvest and before any
submission: the interpreter (Python >= 3.8, numpy importable); no CR byte
in any `.sh`, `.pbs`, `.py`, `.json` or `.md` of the kit and no non-ASCII
byte in its `.py`, `.sh`, `.pbs`; every `.py` of the kit compiled in
memory (`compile()`, no bytecode written; `tests/spec/` too when present);
`bash -n` of the two job scripts; then the kit's own tests
(`tests/test_gc_common.py`, `tests/test_smoke_*.py`; not `tests/spec/`,
which needs pytest), with no bytecode written (`PYTHONDONTWRITEBYTECODE=1`,
`python -B`) [amendment 6, F3, S7]. Its last line is
`CLUSTER CHECKS OK`, or `CLUSTER CHECKS FAILED: <what>` with exit 1. It
writes nothing outside the tests' temporary folders, and no test it runs
calls a real PBS command (the fakes are first on PATH).

## 7. Coverage

Covered: sec. 3 (H1), sec. 4 (H2, T, K), sec. 6 (with
`cluster_checks.sh`). Not covered: the
pipeline itself (unchanged), the runner's numerics (unchanged; T only times
it), anything on LindDUP's new 9-electrode retraining (D-293 (2)).
