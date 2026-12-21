# HANDOFF 2026-12-16 -- LindDUP, 9 electrodes, retrained on n01 + n02: the run sheet

| Date | Change |
|---|---|
| 2026-12-21 | v1.7. The evaluation read (the log's row of the same date has the numbers): D_sim NLL -8.566, coverage at 0.90 0.812 (interior 0.962), SBC rejects Sigma; the gate flags 126 of 540 recorded windows, all class 0. Not clearly worse than LindDUP A1 on D_sim: no search (D-293's criterion). Open: the first look's finishing job; Sigma's SBC; the batch pattern of the flagged control wells. |
| 2026-12-21 | v1.6. Run complete: `PIPELINE DONE` 2026-12-19 17:11 (M = 10, L_bar -8.565676 nats/row); the chain: evaluation complete (`runs/linddupn/evaluation_rec`, 82 MB), first look submitted (`runs/linddupn/first_look`, 41 MB, 5 sample files; only `jobs` and `samples` present on 2026-12-21, its end not yet seen). Next: read the evaluation; the comparison with the earlier 9-electrode ensemble (D-293). |
| 2026-12-18 | v1.5. 15:00: `sim_redetection`, `label_freeze`, `bank_plan` done; `real_bank` refused at 13:28 (the cohort of record holds pooled traces; normalised pooling needs each electrode's). Remedy (D-300): copy the window test's v2 N bank to `/davinci-1/home/ldellamea/banks/linddupn_real`, then `--retry real_bank`; the stage is skipped on its artefact and `sim_bank` resumes. |
| 2026-12-18 | v1.4. Restart done at 13:15 (SBI `sci/coarse` 7ab4f49): the plan resumed (391 tasks kept, 0 to run), no test task, gate job 2127507 submitted 13:18; stage `running`. Next to look for: `sim_redetection: wrote .../REEXTRACTION_RECORD.json`, then `bank_plan`. |
| 2026-12-18 | v1.3. The retry of 2026-12-17 14:24 (job 2126246) stopped at 14:25: the plan refused the root ("already holds detections. Pass --resume"); seen only on 2026-12-18 13:09, a day lost. Fixed in the stage (D-299): a start on a held root resumes and, with nothing left, runs the gate alone. Restart: pull SBI `sci/coarse`, then `--retry sim_redetection --accept-config-change`. Pass line to look for in `pipeline.log`: `sim_redetection: wrote .../REEXTRACTION_RECORD.json`. |
| 2026-12-17 | v1.2. Launched 2026-12-16 17:48 (sequencer 2125771; chain job 2125774 accepted with walltime 240 h after the queue refused 244 h, fix aca7e1c). `sim_redetection`: array of 391 tasks done overnight; the gate refused one task three times and the stage stopped at 07:27 -- n02's `sweep_intel_task0198`, `topo_00021`: 43 raw iterations, 42 re-detected, `_failures.log` present; 782808 of 782809 iterations read. Remedy `[orchestrator]`: the task is left out by name (`sim.plan_args --exclude-task`, 1051 iterations of 782809), SBI `sci/coarse` cf. the commit below; restart with `--retry sim_redetection --accept-config-change`. The cause of the failing iteration not yet read (its `_failures.log`). |
| 2026-12-16 | v1.1. L0-L4 run by the user (17:46, dvlogin02): finalist `8c07ad448fc3 S-A1`; the N bank present; the sequencer's dry run clean (eight stages, `real_extraction` found done, 10 members on gpu); the chain's plan clean. The plan showed the base environment's python: the chain job would have run outside `sbi_env`. Fixed (the job's command starts with `python`); pull again before L6. |
| 2026-12-16 | v1. The plan of D-293 as commands. Nothing run on davinci yet. Code: SBI `sci/coarse` 998d0ce (project `linddupn`, `tools/post_fit_chain.py`). |

## What runs

One sequencer launch, then one chain job. After that nothing is started by hand.

| Stage | What | Notes |
|---|---|---|
| `real_extraction` | LindDUP's cohort of record | already extracted: found done |
| `sim_redetection` | n01 and n02 at the DUP15HD probe (3 x 3 virtual electrodes) | into `mea_out_linddupn_lcdup15`; n01 is detected again so that A1's folder stays as it was |
| `label_freeze`, `bank_plan` | the pooled plan on the union boxes | Sigma linear (D-289) |
| `sim_bank` | the simulated bank, every electrode normalised | `banks/linddupn_sim` |
| `real_bank` | the cohort's nine original sub-regions, normalised | only completes the chain; not analysed |
| `best_fit_A1` | A1's finalist, no search, 10 members, 40 passes, patience 10, one A100 each | `runs/linddupn/A1/linddupn_best` |
| chain job | waits for the best fit; recorded evaluation; then the first look | recordings: the window test's v2 N bank (D-264's regions, at most 3 per well, normalised) |

Decided: D-293 (the user), D-283 (pooling), D-262 (normalisation), D-264 (regions).
Mechanics: D-297 `[orchestrator]`.

## Not verified before the first run

- The pooled plan with 9 electrodes (run on 2026-12-15 with 1 electrode).
- The sequencer's `real_bank` with normalised pooling on 9 electrodes. If it fails, training does not start; the simulated bank's jobs go on.
- The pairing of the window test's N bank with an ensemble in the evaluation and the first look: designed for D-262, never run on davinci.
- The chain job's two submitters started from a compute node in `sbi_env`.
- Durations: none measured for this size.

## Commands (dvlogin04; one line at a time)

```bash
# L0. the checkouts; pass: 998d0ce (or later), then the extractor's head
cd /davinci-1/home/ldellamea/SBI_coarse && git pull origin sci/coarse && git log --oneline -1
cd /davinci-1/home/ldellamea/repos/Sbi-extractor && git pull origin sci/coarse && git log --oneline -1

# L1. A1's finalist, copied outside LindDUP's best-fit folder; pass: 8c07ad448fc3 S-A1
mkdir -p /davinci-1/home/ldellamea/pipeline/linddupn_inputs && cp /davinci-1/home/ldellamea/runs/linddup/A1/linddup_best/finalist_config.json /davinci-1/home/ldellamea/pipeline/linddupn_inputs/a1_finalist_config.json && python3 -c "import json; d=json.load(open('/davinci-1/home/ldellamea/pipeline/linddupn_inputs/a1_finalist_config.json')); print(d['trial_id'], d['campaign'])"

# L2. the recordings' bank (the window test's v2 N bank); pass: shard_0000.npz and shard_0000.json listed
ls -la /davinci-1/home/ldellamea/runs/linddup/window_test_v2/banks/N/linddup_real/

# L3. the sequencer's dry run; pass: eight stages, real_extraction done, no REFUSE
cd /davinci-1/home/ldellamea/SBI_coarse && bash hpc/pipeline/run_pipeline.sh --project linddupn --dry-run

# L4. the chain's plan (writes nothing); pass: "waits for ... [absent]", the two links, no REFUSE
cd /davinci-1/home/ldellamea/SBI_coarse && python3 hpc/pipeline/tools/post_fit_chain.py --config hpc/pipeline/projects/linddupn/linddupn.json --eval-config hpc/pipeline/projects/linddupn/linddupn_rec_eval.json --look-config hpc/pipeline/projects/linddupn/linddupn_look.json --control-cls 0 --real-bank /davinci-1/home/ldellamea/runs/linddup/window_test_v2/banks/N/linddup_real plan

# L5. launch the sequencer; pass: "SUBMITTED the sequencer: job <id>"
cd /davinci-1/home/ldellamea/SBI_coarse && bash hpc/pipeline/run_pipeline.sh --project linddupn

# L6. launch the chain job; pass: "CHAIN SUBMIT OK: job <id>"
cd /davinci-1/home/ldellamea/SBI_coarse && python3 hpc/pipeline/tools/post_fit_chain.py --config hpc/pipeline/projects/linddupn/linddupn.json --eval-config hpc/pipeline/projects/linddupn/linddupn_rec_eval.json --look-config hpc/pipeline/projects/linddupn/linddupn_look.json --control-cls 0 --real-bank /davinci-1/home/ldellamea/runs/linddup/window_test_v2/banks/N/linddup_real submit

# L7. any time: the sequencer, then the chain
cd /davinci-1/home/ldellamea/SBI_coarse && bash hpc/pipeline/run_pipeline.sh --project linddupn --status | grep -E "\| [a-z_A-Z0-9]+ +\| |STOP|PIPELINE DONE"
cd /davinci-1/home/ldellamea/SBI_coarse && python3 hpc/pipeline/tools/post_fit_chain.py --config hpc/pipeline/projects/linddupn/linddupn.json --eval-config hpc/pipeline/projects/linddupn/linddupn_rec_eval.json --look-config hpc/pipeline/projects/linddupn/linddupn_look.json --control-cls 0 --real-bank /davinci-1/home/ldellamea/runs/linddup/window_test_v2/banks/N/linddup_real status
```

A failed sequencer stage: fix, then `run_pipeline.sh --project linddupn --retry <stage>`. The chain job keeps waiting (up to 240 h) and needs no restart. A failed chain: its log is `runs/linddupn/post_fit_chain/jobs/chain.log`; `submit` again after the fix (it skips what is complete).

## After the training (the user, 2026-12-16)

Compare the evaluation on simulations (recovery, calibration) with the earlier 9-electrode ensemble (A1, old preprocessing, n01 only). If it is clearly worse, run a short search.
