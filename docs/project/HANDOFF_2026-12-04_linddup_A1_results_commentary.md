# HANDOFF 2026-12-04 -- commenting on the LindDUP A1 results: the evaluation (D-251) and the first look (D-252)

| Date | Change |
|---|---|
| 2026-12-04 | v1. Written by the LindDUP chat (the pipeline chat that ran the LindDUP run and built the first look) for a new chat that reads and comments on the results with the user, at the user's request of 12:06 Europe/Rome. State at writing: the evaluation done (sec. 2); the first look handed to the user for submission, not confirmed submitted. |

Tags: `[LOG D-nnn]` the decision log on `main` (`docs/project/SBI_decisions_and_ideas_log.md`); `[CLUSTER, the user's paste of hh:mm]`; `[CODE <branch>@<commit> file]` read in the code; `[SPEC ...]` a spec on the branch named; `[SANDBOX 2026-12-04]` run in the author's sandbox; `[BENCH]` the synthetic relaunch (synth v4, D-136); `[reasoning]` the author's inference, not checked. The run's own history is in `docs/project/HANDOFF_2026-11-17_linddup_lcdup15_three_arms.md` (v32); this file does not repeat it.

## 1. The task

- Read and comment on two sets of results with the user:
  - (A) the tool's evaluation for recordings on A1's ensemble (D-251): held-out simulations (NLL, calibration of members and mixture, recovery, contraction, edge rows apart) and the real bank (posteriors, embeddings, the gate);
  - (B) the first look (D-252): the embeddings of the control and DUP windows, the per-well posteriors in physical units, and the parameter vectors J and S per well meant for the ANN project (the Neuro-astro network) to simulate the pathological traces.
- One computation is owed (D-251 (1)): the members' row-by-row disagreement on the held-out simulations, by a standalone script on `A1_sim_rows.npz` (sec. 6).
- Do not change code or configurations, and submit nothing on davinci. The results reach the chat as files the user uploads (sec. 5). Standalone analysis on the uploaded files is fine; Claude Science's analysis tools are on in the user's sessions and are the place for it. A suspected bug goes back to the LindDUP chat with the evidence (the code: SBI `sci/tool`, `hpc/pipeline/evaluation/`, `specs/SPEC.md` sec. 2.6 and blocks 33-38; SBI `sci/linddup`, `hpc/pipeline/projects/linddup/first_look/`, `specs/LINDDUP_FIRST_LOOK.md`).
- The project instructions bind as everywhere: the explanation modes, the source rules (KB, then PubMed, bioRxiv and the data repositories; full text for any number), the decision log (read before acting on what a decision constrains; append when the user decides). LindDUP has no roadmap (`specs/roadmap/` holds synth only `[CODE SBI sci/pipeline]`).

## 2. State at handoff (2026-12-04, about 12:10 Europe/Rome)

| What | State | Basis |
|---|---|---|
| The LindDUP run | done: PIPELINE DONE 2026-12-04 05:51 | `[CLUSTER, the user's paste of 09:07]`; LindDUP handoff v24 |
| A1's ensemble | finalist 8c07ad448fc3 (search nll -5.082, round 16 of 20), M = 10 members; per-member L from -6.264 to -6.055 nats/row (mean -6.149); ensemble L_bar -7.156 nats/row; `runs/linddup/A1/linddup_best/BEST_FIT_COMPLETE.json` | `[CLUSTER, the user's paste of 09:07]` |
| A2, A5 | stopped by hand, no ensemble (the real bank's control wells are bad, D-171; D-185) | `[LOG D-171, D-185]` |
| (A) The evaluation | complete at the third submission: "REC SAMPLE OK: A1_A1 (3 file(s), M=10, n_post=1000, 298 draw row(s) of 25131, oracle max 0.01 nats, 1159 s)", "REC METRICS OK: 1 ensemble(s), 2 data-set file(s), 0 comparison(s), 2 left out", "REC FIGURES OK: 16 figure(s)", "REC REPORT OK"; both jobs exit 0 | `[CLUSTER, the user's paste of 12:03]`; `[LOG D-251 Status]` |
| The rebuild oracle | tolerance 0.1 nats after two refusals on float32 roundoff (0.00302 and 0.0102 nats, means about 1.3e-05) | `[LOG D-253]` |
| (B) The first look | built and checked (two independent final checks, PASS WITH ISSUES, no BLOCKER or MAJOR); the dry run on davinci clean (11:25); the submission (LK3) handed to the user at about 11:50, not confirmed. Check first with LK4 (sec. 5) | `[LOG D-252, D-254 Status]`; `specs/test_reports/2026-12-04_1036_full.md` and `_1121_incremental.md` on `sci/linddup` |
| Results read by anyone | none: no figure or table of (A) or (B) has been read in any chat yet | this chat |

## 3. The data and the model, in one table

| Item | Value | Basis |
|---|---|---|
| Simulated bank | campaign `lcdup15_rho1300_neur_n01` (ANN `LindaColloDUP`), 189 tasks, 5,984 topologies, 476,005 windows before the floor; one 180-s window per simulation, W = 18,000 samples (0.01 s), one smoothed rate trace per row | LindDUP handoff sec. 9, N6 `[CLUSTER 2026-11-18]`; `[CODE run_joint_arms._rows_x]` |
| Axes | p = 14: the 13 free axes Sigma (lin), gbarA, tauA, U_0_ar, U_max, U_0_sr, Omega_f_sr, Omega_f_ar, Omega_d, g_ampa, g_nmda, delta_gA, x0 (ln), and conn_prob (lin, per topology); the members work in the unit box, uniform prior | ANN reply sec. 4.1-4.2 (ANN repo `docs/project/HANDOFF_2026-11-17_reply_to_SBI_LindDUP.md`); `linddup.json` |
| Split | by topology (a simulated "donor" = a topology): train / selection / report = 85 / 10 / 5 % of the topologies; the report split here has 25,131 rows and 298 networks (one draw row each) | `[LOG D-088]`; `[CLUSTER 12:03]` |
| A1 | encoder (DSN) and flow trained on the simulated bank only; no real window enters A1's training | `[LOG D-171 Statement]` |
| Real bank `real` | 30 wells, 1,620 windows, 54 per well (9 subregions x 6 windows of 180 s), none contaminated; cls 0 = control (17 wells, 918 windows, batches 2-4), cls 1 = pathological, "DUP" in the look (13 wells, 702 windows, batches 0, 1, 5); donor = condition (D-144) | `[CLUSTER, the user's --inspect paste of 10:51]` |
| Control wells | reported bad by the user ("the controls are bad wells"); what is bad was not specified; not verified in any chat | `[LOG D-171]` |

## 4. What each result is

### (A) The evaluation (`/davinci-1/home/ldellamea/runs/linddup/evaluation_rec/`)

- Definitions are in SBI `sci/tool` `specs/SPEC.md` sec. 2.6 and blocks 33-38, and decisions D-159..D-165, D-172 (read there; not restated here). In short `[LOG D-163]`: on the held-out simulations, each member's log density at the row's own theta (hence the NLL) on every row; posterior draws, HPD coverage (ensemble and each member), SBC, TARP and recovery on one row per network; edge rows (a theta coordinate within 0.006693 of the box's edge, the flow's bound) reported apart; no L-C2ST in this wave (D-163 (2)). On the real bank: per-window posteriors (descriptive), per-well summaries as the mixture of the well's windows, which is not the well's posterior (D-160), and the per-window gate (D-161: one ensemble statistic from each member's embedding distance to held-out simulated windows, ranked and averaged, its p-value against held-out simulated windows).
- Files: `REC_REPORT.md` (the tables), `figures/FIGURES.md` (one caption per figure), `figures/ensembles/A1_A1/`: `cal_coverage`, `cal_sbc_ecdf`, `cal_sbc_hist`, `cal_tarp`, `acc_nll`, `acc_recovery`, `acc_zscore`, `acc_contraction`, `emb_pca_real`, `rec_wells_real`, `rec_corner_real_c0`, `rec_corner_real_c1`, `gate_null`, `gate_wells_real`, `gate_windows_real`, `gate_members_real` (png and pdf) `[CLUSTER, the user's ls of 12:03]`; `metrics/`, `samples/A1_A1_sim.npz`, `samples/A1_A1_real.npz`.
- What the bench leads one to expect `[BENCH]` (LindDUP handoff sec. 6): members overfit and the mixture repairs (members' C(0.95) 0.63-0.85, the mixture's 0.957-0.980 off the box edges; mixture gain 0.7-1.1 nats); edge rows carry the coverage deficit (10.8 % of rows at p = 10; 17.2 % expected at p = 14 if theta were uniform `[reasoning]`). Here the mixture gains 1.0 nat on the mean member and 0.89 on the best (L_bar -7.156 against -6.149 and -6.055), within the bench's range `[reasoning]`.

### (B) The first look (`/davinci-1/home/ldellamea/runs/linddup/first_look/`, when run)

- Spec: SBI `sci/linddup` `specs/LINDDUP_FIRST_LOOK.md` (v4), equations (E1)-(E8) and blocks L0-L3. A job of its own (D-252 (1)): 5 sampling shards (6 wells each), then a finish job.
- Per well w, two vectors (D-252 (2)), with q_E(u | x) = (1/M) sum_m q_m(u | x) the ensemble mixture on the unit box:
  - J: the candidate maximising J_w(u) = sum over the well's windows i of log q_E(u | x_i), the candidates being the 100 draws of highest own-window density of each window (about 5,400 per well). Under one theta per well, windows independent given it and the flat prior, this is the well's MAP among the candidates. A MAP depends on coordinates: this one is in the unit box, uniform in the ANN coordinate (log-uniform in the physical value on the log axes). One theta for 9 subregions of a culture is an assumption, not a result `[reasoning]`.
  - S: the single draw with the highest q_E under its own window.
- Files: `ann/ann_parameter_sets.csv` (one row per well and kind J/S: well, class, condition, reliability flag "unreliable: control wells bad (D-171)" on control rows, batch, source window, `logq_own_nats`, `joint_nats`, `joint_per_window_nats`, the 14 unit-box values `u_<name>`, the 14 physical values `<name>_<unit>`, the 37 `theta37_*` (ANN coordinates) then the 37 `params37_*` (the simulator's natural values)); `ann/ann_parameter_sets.json` (strict JSON, the same rows, units, `log_axes`, the files read); `ann/posterior_wells.csv` (per well and axis: q05, q50, q95 in physical units by an order statistic of the pooled draws, D-254; J and S); `figures/look_emb_pca`, `look_posteriors_wells`, `look_vectors_by_condition` (png, pdf) and `FIGURES.md`; `samples/look_sample_s<k>.json` (provenance, the oracle per member).
- The 37-D vectors' 24 constant columns and the params/theta ratios are read from the campaign's own `iter_*.json` and checked against its `manifest.json`; the finish job refuses on any mismatch `[SPEC LINDDUP_FIRST_LOOK.md, block L2]`. Not run on real files before this run.

## 5. Bringing the files to the chat (davinci, then upload)

```
# E8 (the evaluation): one tarball in ~; pass: the shapes printed, then the file listed
cd /davinci-1/home/ldellamea/runs/linddup/evaluation_rec && python3 -c "import numpy as np; d=np.load('samples/A1_A1_sim.npz'); k=['rows','donor','well','cls','theta_ref','in_box','logq_ref_members','logq_ref','calib','draw','draw_idx']; np.savez_compressed('/tmp/A1_sim_rows.npz', **{x: d[x] for x in k}); print({x: d[x].shape for x in k})" && tar -czf ~/linddup_eval_A1.tar.gz REC_REPORT.md figures/FIGURES.md figures/ensembles/A1_A1/*.png -C /tmp A1_sim_rows.npz && ls -la ~/linddup_eval_A1.tar.gz

# LK4 (the first look): the jobs and their pass lines; pass: 5 x LOOK SAMPLE OK, LOOK VECTORS OK, LOOK FIGURES OK, LOOK FINISH OK, every EVAL JOB EXIT: 0
qstat -u ldellamea | grep lk_ ; grep -h "LOOK SAMPLE OK\|LOOK VECTORS OK\|LOOK FIGURES OK\|LOOK FINISH OK\|REFUSE\|WARNING\|EVAL JOB EXIT" /davinci-1/home/ldellamea/runs/linddup/first_look/jobs/logs/*.log

# LF1 (the first look, once LK4 passes): one tarball in ~
cd /davinci-1/home/ldellamea/runs/linddup/first_look && tar -czf ~/linddup_first_look.tar.gz ann/ann_parameter_sets.csv ann/ann_parameter_sets.json ann/posterior_wells.csv figures/FIGURES.md figures/*.png samples/look_sample_s*.json && ls -la ~/linddup_first_look.tar.gz
```

`A1_sim_rows.npz` keys (`[CODE SBI sci/tool ev_rec_sample.py SIM_ARRAYS]`): `rows` (n,) bank rows; `donor`, `well`, `cls` (n,); `theta_ref` (n, 14) unit box; `in_box` (n,) bool; `logq_ref_members` (n, 10) float64, each member's log q at the row's own theta (-inf where not in the open box); `logq_ref` (n,) the mixture's; `calib`, `draw` (n,) bool; `draw_idx`. n = 25,131 expected. If the first look has not been submitted, its submission is LK3 in the LindDUP handoff sec. 9 (the user's to run).

## 6. The owed computation: the members' disagreement (D-251 (1))

On the held-out rows of `A1_sim_rows.npz`, with l_im = -logq_ref_members[i, m] (member m's NLL at row i) and l_i = -logq_ref[i] (the mixture's):

- the identity to check first: min_m l_im <= l_i <= min_m l_im + ln M on every in-box row (M = 10), and mean_i l_i over the rows the runner used against L_bar = -7.156 (whether the runner's rows are the in-box ones is not known here: say what matches);
- per row: the gain over the mean member (mean_m l_im - l_i) and over the best member on average; which member is best how often; the spread of l_im across members per row, and its correlation with the gain;
- the same with the edge rows apart (a coordinate of `theta_ref` within 0.006693 of 0 or 1; D-163);
- whether the 1-nat gain comes from many rows a little or from few rows a lot (its distribution), which is the question behind "the members disagree row by row" (the LindDUP chat's guess, not checked `[reasoning]`).

The script is a standalone analysis on the uploaded file (Claude Science's tools where available), delivered with its output.

## 7. Questions the user will want answered

1. Calibration: are the members over-confident and the mixture calibrated on the held-out simulations, as on the bench; how much of any deficit sits on the edge rows (`cal_coverage`, `cal_sbc_*`, `cal_tarp`, REC_REPORT's tables)?
2. Accuracy: which axes are learned and which stay near the prior (`acc_recovery`, `acc_contraction`, `acc_zscore`); sloppy combinations show as wide marginals with tight joints (project KB: "Sloppiness and Emergent Theories").
3. The real recordings against the simulations: do the control and DUP windows sit inside the simulated cloud in each member's embedding (`emb_pca_real`, and `look_emb_pca` from (B)); what share of windows the gate flags, per well and per class (`gate_*`); whether the gate singles out the control wells the user reports bad (D-161's reading of the flags is open; Q-R1 closed by D-172 as reported without a verdict).
4. Posteriors: per axis, do the DUP wells' posteriors differ from the controls' (`rec_wells_real`, `look_posteriors_wells`), with the controls' unreliability (D-171) and D-160's caveat stated.
5. The ANN sets (B): do J and S agree per well; are vectors at the box's edges (the `u_*` columns near 0 or 1); are the DUP wells' vectors consistent across wells and batches; which set (J, S, or both) the user sends to the ANN project. That choice is the user's; record it in the log when made.

## 8. Decisions in force for this reading

| ID | What it fixes |
|---|---|
| D-144 | the donor of a real well is its condition (control, pathological) |
| D-160 | a well's summary is the mixture over its windows, not the well's posterior |
| D-161 | the gate: one ensemble statistic per window, from held-out simulated windows |
| D-163 | one draw row per network; no L-C2ST in wave 1; the edge strip 0.0067 |
| D-171 | the control wells are bad (the user); A2 and A5 stopped |
| D-185 | A2's and A5's best fits stopped; A1 alone |
| D-251 | A1 evaluated with the tool's evaluation; LindDUP only |
| D-252 | the first look: J and S per well, controls flagged, 14 physical values and the 37-D vectors |
| D-253 | the rebuild oracle's tolerance 0.1 nats (roundoff) |
| D-254 | the look's quantiles by an order statistic; non-finite densities skipped; strict JSON |

## 9. Sources

- The decision log on `main`: D-088, D-136, D-144, D-159..D-165, D-171, D-172, D-185, D-251..D-254.
- `docs/project/HANDOFF_2026-11-17_linddup_lcdup15_three_arms.md` v32 (the run, the evaluation's and the look's davinci steps).
- SBI `sci/tool` 021f9ec: `specs/SPEC.md` sec. 2.6, blocks 33-38; `hpc/pipeline/evaluation/`; `hpc/pipeline/projects/linddup/linddup_rec_eval.json`.
- SBI `sci/linddup` 52ee89f: `specs/LINDDUP_FIRST_LOOK.md` v4; `specs/test_reports/2026-12-04_1036_full.md`, `2026-12-04_1121_incremental.md`; the testers' tests on `tester/2026-12-04_1036` and `tester/2026-12-04_1121`.
- ANN repository (the Neuro-astro network) 58be1e6: `docs/project/HANDOFF_2026-11-17_reply_to_SBI_LindDUP.md` sec. 4 (axes, units, coordinates).
