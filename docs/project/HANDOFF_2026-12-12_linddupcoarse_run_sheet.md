# LindDUPCoarse: the davinci run sheet (wave 1)

> **SUPERSEDED 2026-12-16 (D-293).** The 12-electrode LindDUPCoarse line was stopped by the user and its outputs on davinci deleted; the work goes on with the 9-electrode set-up. This document is kept for the record only. Its configuration files were removed from the repositories (last present at SBI `sci/coarse` aaf1d5d, Sbi-extractor `sci/coarse` 220d97f).


| Date | Change |
|---|---|
| 2026-12-16 | v1.8. SUPERSEDED (D-293): the line is stopped, its davinci folders deleted by the user, its configuration removed from the repositories. Kept for the record. |
| 2026-12-16 | v1.7. After the pipeline (the user's pastes, 11:17-12:44). C8 the recorded evaluation: first attempt died on `state digest mismatch` (trained in `sbi_gpu`, read in `sbi_env`; fixed by D-292, SBI `sci/coarse` e27548b); second attempt complete (jobs 2124347, 2124348; sampling 799 s): **the gate flags 24 of 24 real windows**. Real bank: control = class 0 (wells 0-2, rows 0-8), DUP = class 1 (wells 3-7, rows 9-23); windows of W 18000 at 100 Hz, mean 1. C9 the first look (`--control-cls 0`): `LOOK SAMPLE OK` for both shards (196 s and 41 s, oracle max 0.007 nats); `lk_finish` exited 3 at `look_vectors`, as expected (the replay mapping, open). Posterior checks submitted 12:40-12:44 with every window kept (`exclude_flagged` false): wells, 33 jobs (2124618-2124650, `linddupcoarse_checks.json`, out `posterior_checks/`); single windows, 27 jobs with `--skip-conditional` (2124656-2124682, `linddupcoarse_checks_windows.json`, out `posterior_checks_windows/`). Not yet seen: any result of the checks. C10 (the hierarchy) not run. |
| 2026-12-16 | v1.6. `PIPELINE DONE` at 10:45 (the user's paste of 10:50). By the user's decision (D-290) seeds 9 and 10 were stopped and the configuration set to seeds 1-8 (SBI `sci/coarse` b7a8c6c); restart with `--accept-config-change` (job 2124204): `BEST FIT COMPLETE: M=8 members, ensemble L_bar -5.861526 nats/row` (members -5.0281 to -5.2460). The restart under a changed configuration with the stage running, read from the code only, worked. Next: sec. 6 (C8 the recorded evaluation). |
| 2026-12-16 | v1.5. State at 10:02 (the user's pastes of 10:01-10:04): `sim_bank` done and verified (`BANK_VERIFIED.json`), `real_bank` done, `search_A1` skipped (the given finalist), `best_fit_A1` running, phase `members`, 8 of 10 finished (seeds 1-10; logs of seeds 1-4 ended 2026-12-15 21:26-22:46, seeds 5-8 2026-12-16 04:56-06:43); seeds 9 and 10 running (jobs 2123319, 2123320) since about 04:57 and 05:40. A running member has no log yet: the member jobs carry no `-k`, so PBS copies the log at the job's end `[code read]`. Inferred from the log times, not measured: the queue ran about four members at a time, seeds 5-8 took 7.5-8 h each, so seeds 9-10 should end about 12:30-13:40; then the sequencer assembles the ensemble itself (phase `ensemble`, no job) and writes `BEST_FIT_COMPLETE.json`. Progress of a running member: its per-epoch `member_seed<k>/*_train_ckpt.pt` (epoch, history, best epoch; deleted when the member ends); walltimes of finished members: `state.json` `stages.best_fit_A1.jobs[].walltime_s`. |
| 2026-12-15 | v1.4. Restarted 13:01 with `--retry bank_plan` (sequencer job 2123299; the user's pastes of 13:04 and 13:06): the plan printed the Sigma note, `bank_plan` done 13:04:37, `real_bank` done 13:05:28, `sim_bank` running (test task 2123302). The pooled plan with the excepted axis passed on the real campaigns. Not yet seen: `sim_bank`'s array, the GPU training. |
| 2026-12-15 | v1.3. The run of 2026-12-14 (job 2122063) ended at 15:47 with `STOP: stage bank_plan failed` (the user's paste, 12:53): the extractor refused the simulator's registry because Sigma, [1, 15] mV, is linear in `LOG_PARAMS` against rule (1). `real_extraction`, `sim_redetection`, `label_freeze` are done. Fixed in Sbi-extractor `sci/coarse` 341d745 (Block 16 amendment 5, D-289). Restart: pull the extractor, then `run_pipeline.sh --project linddupcoarse --retry bank_plan` after its `--dry-run`. Not yet seen on davinci. |
| 2026-12-14 | v1.2. Run on davinci (the user's pastes; D-284): C0-C5 passed. C6 first start 12:22 stopped at `real_extraction` ("could not read the config's cohort block"): the cohort block carried a `_comment` key, which `load_cohort` refuses. Fixed with two faults the same path would have met later: the cohort's committed flags file `extractor/extraction_flags_linddupcoarse.sh` was missing (Sbi-extractor `sci/coarse` ac3c6f3), and the cohort map's `out_dir` used the leaf folder where the extraction writes parent_leaf (`Well_11_well_11_...`) (SBI `sci/coarse` ffa62ef). Restarted 12:30 with `--retry real_extraction`, sequencer job 2122063. Known and accepted by the user: started about 10 minutes after n02 was stopped, so n02 tasks changed within the hour before the simulation plan are left out (`--quiet-hours 1`). Checkout names: C1 now passes at ffa62ef; a bare `git pull` in the extractor needed `origin sci/coarse` (upstream now set). Login node dvlogin02 was out of file handles (ENFILE); dvlogin04 used. |
| 2026-12-13 | v1.1. Sec. 6 added: what follows the best fit (the recorded evaluation, the first look, the hierarchy of D-266), with the configurations written in wave 2 (D-279) and the open point on the vector mapping. Nothing has run. |
| 2026-12-12 | v1. Written by the commentary chat after wave 1 (D-267, D-268, D-270 to D-274): the code is on Sbi-extractor `sci/coarse` (7d34f49 or later) and SBI `sci/coarse` (66d7cc8 or later). Nothing below has run on davinci. |

Reader: whoever runs LindDUPCoarse on davinci, or a later chat picking it up.

## 1. What this runs

The pipeline of `hpc/pipeline/projects/linddupcoarse/linddupcoarse.json`, eight stages:

| Stage | What | Where |
|---|---|---|
| real_extraction | 8 wells (3 control of Batch2, 5 Group 02 of Batch1), one electrode per well: the valid one nearest the well's median rate | intel |
| sim_redetection | lcdup15 n01 and n02 re-detected at one centre electrode of edge 70.9 um | intel, 48 cores per task |
| label_freeze | the 13 active axes and conn_prob over both campaigns | login node |
| bank_plan | one plan over both campaigns on the union boxes | login node |
| sim_bank, real_bank | every window divided by its own mean | intel; login node |
| search_A1 | no search: done when both banks are (the finalist is given) | -- |
| best_fit_A1 | LindDUP's A1 finalist, 10 members, one GPU each | gpu, 8 cores, 120 GB, 24 h |

Not in this sheet: the evaluation, the first look and the hierarchical posteriors (D-266), which are wave 2.

## 2. Steps, one line at a time

```bash
# C0. the extractor at sci/coarse; pass: "SAFE", then 7d34f49 (or later). "NOT SAFE": nothing changed, stop and send the output
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && { module load proxy 2>/dev/null || true; } && git branch --show-current && git log -1 --oneline && git fetch origin sci/coarse && if [ -z "$(git status --short --untracked-files=no)" ] && git merge-base --is-ancestor HEAD FETCH_HEAD; then echo SAFE && git checkout -B sci/coarse FETCH_HEAD && git log -1 --oneline; else echo "NOT SAFE: nothing changed"; fi

# C1. a checkout of SBI sci/coarse of its own (~/SBI and ~/SBI_look stay as they are); pass: 66d7cc8 (or later)
{ module load proxy 2>/dev/null || true; } && git clone -b sci/coarse "$(git -C ~/SBI_look remote get-url origin)" /davinci-1/home/ldellamea/SBI_coarse && git -C /davinci-1/home/ldellamea/SBI_coarse log -1 --oneline

# C2. LindDUP's A1 finalist, copied outside LindDUP's best-fit folder; pass: a trial id and "S-A1"
mkdir -p /davinci-1/home/ldellamea/pipeline/linddupcoarse_inputs && cp /davinci-1/home/ldellamea/runs/linddup/A1/linddup_best/finalist_config.json /davinci-1/home/ldellamea/pipeline/linddupcoarse_inputs/a1_finalist_config.json && python3 -c "import json; d=json.load(open('/davinci-1/home/ldellamea/pipeline/linddupcoarse_inputs/a1_finalist_config.json')); print(d['trial_id'], d['campaign'])"

# C3. Sigma's coordinate in n02 (the open point of D-272); pass: "log_params has Sigma: False". True: stop and send the output
python3 -c "
import json
m=json.load(open('/davinci-1/home/ldellamea/ANN/Astro-Neuron-Network/hpc/Phenomenological_finalv1/LindaColloDUP/campaign_lcdup15_rho1300_neur_n02/sweep_intel_task0000/manifest.json'))
n=m['param_names']; i=n.index('Sigma')
print('n names', len(n), 'log_params has Sigma:', 'Sigma' in (m.get('log_params') or []))
print('Sigma bounds', m['param_bounds'][i], 'manifest_version', m.get('manifest_version'))"

# C4. the recordings against the cohort config; pass: last line "PROBE OK; CONFIG MATCHES ..."
cd /davinci-1/home/ldellamea/repos/Sbi-extractor/extractor && source ../env.sh && python3 probe_ptrain_tree.py --config /davinci-1/home/ldellamea/SBI_coarse/hpc/dsn/hpc/Config/config_linddupcoarse_cohort.davinci.json --out-json /tmp/probe_linddupcoarse_cfg.json 2>&1 | tail -25

# C5. the dry run; pass: eight stages listed, no line with REFUSE or STOP. Read the qsub line of best_fit_A1 (queue gpu, ngpus=1, ENV_NAME=sbi_gpu)
cd /davinci-1/home/ldellamea/SBI_coarse && bash hpc/pipeline/run_pipeline.sh --project linddupcoarse --dry-run 2>&1 | tee ~/pipeline_linddupcoarse_dry.log | grep -E "REFUSE|STOP|FAILED|\| (real_extraction|sim_redetection|label_freeze|bank_plan|sim_bank|real_bank|search_A1|best_fit_A1) |qsub -N bf_"

# C6. the run: submits the sequencer's first job and returns
cd /davinci-1/home/ldellamea/SBI_coarse && bash hpc/pipeline/run_pipeline.sh --project linddupcoarse

# C7. any time
bash /davinci-1/home/ldellamea/SBI_coarse/hpc/pipeline/run_pipeline.sh --project linddupcoarse --status; tail -n 12 /davinci-1/home/ldellamea/pipeline/linddupcoarse/pipeline.log
```

## 3. Where it is expected to stop if an assumption is wrong

| Assumption | Where it shows | What it says |
|---|---|---|
| Sigma is linear in n02 (the user, 2026-12-12 20:04) | C3; else bank_plan | "label names or coordinates differ", or "differs in log_params on the active axes" |
| n02 has finished and every topology folder has its topology_meta.json | sim_redetection's plan | a refusal naming the task |
| The two campaigns differ only in the six boxes, the 38th column and manifest_version (the ANN chat's reply) | bank_plan | "the label contract differs in <field>" naming the axis |
| The cohort block matches the files | C4 | "CONFIG DIFFERS on: ..." |
| `sbi_gpu` has a torch with CUDA | a member's log | `DEVICE_CHECK EXIT: <rc>`, the member resubmitted twice, then the stage fails |

Each of these stops before a bank or a model is written wrongly.

## 4. Known and accepted

- The pooled bank's prior is a mixture of the two campaigns' boxes, treated as uniform on the union box (D-268). The plan records it (`prior_note`).
- Group02 Well8 has 6 of 12 electrodes above 0.1 Hz: its median lies between a silent and an active electrode and the rule takes the nearest valid one.
- Class and batch coincide (control in Batch2, Group 02 in Batch1).
- Changing `bank.profile_extra` after the plan exists is refused by the bank stages: plan again with `--retry bank_plan`.
- After the given finalist file changes, a finished pipeline stays done: `--retry best_fit`.

## 5. Not verified

Nothing here ran on davinci: no real campaign file, no recording, no GPU, no qsub, and nothing that imports `sbi`. The code's checks ran on synthetic fixtures (the test reports of 2026-12-12 on the two `sci/coarse` branches).

## 6. After the best fit (wave 2, D-279) -- not run

Configurations on SBI `sci/coarse` (e263104 or later): `hpc/pipeline/projects/linddupcoarse/linddupcoarse_rec_eval.json` (the recorded evaluation, LindDUP's values) and `linddupcoarse_look.json` (the first look and the hierarchy: window -> well -> group, the group being the class).

Order: (C8) the recorded evaluation of ensemble A1:A1, which writes `runs/linddupcoarse/evaluation_rec/samples/A1_A1_sim.npz`; (C9) the first look's sampling (`submit_look.py ... --control-cls <the control class> --dry-run`, then without); (C10) the hierarchy (`--hier`), as sec. 2 of `HANDOFF_2026-12-13_hierarchy_sets_and_replays.md` with these three files. The command lines of C8 are the evaluation's usual ones (the LindDUP handoff of 2026-11-17) with this project's files; they are written out here once C7 has passed, since the control class and the bank's name come from C7's output.

Expected stop: the last job of C9 (`look_finish`) and of C10 (`look_hier.py`) will refuse at the vector mapping, because the bank is on the declared boxes (D-268) and the mapping compares each axis's bounds with one campaign's manifest (U_0_sr differs from n02's). The sampling and the terms do not depend on it. Open: in which registry and box the replays of this data set run (the user and the Neuro-astro chat).

