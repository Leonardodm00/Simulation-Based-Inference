# Posterior checks -- usage

| Date | Change |
|---|---|
| 2026-12-14 | v1. Written with the tool (D-285, D-286, D-287). Code: SBI `sci/coarse`, `hpc/pipeline/posterior_checks/`; specification `specs/POSTERIOR_CHECKS.md`. Run so far only on the test fixture in the sandbox; nothing on davinci. |

Tags: `[SPEC]` the specification; `[SANDBOX]` run on the test fixture; `[not run]` never executed on real data.

## 1. What it does

For nodes you name -- a window, or a node of any configured level (region, well, group ...) -- it computes, from a trained ensemble and the first look's posterior draws `[SPEC sec. 1]`:

| Check | Question it answers | Output |
|---|---|---|
| Product posterior (N1) | What does the node's posterior look like when its windows are multiplied (D-266)? | `nodes/node_<label>.npz/.json`: weighted draws, effective number of draws (ESS) |
| Marginal comparison (N2) | On each axis, how do two nodes' posteriors differ? | `marginals/marginals_pairs.csv`: median shift, 1-D Wasserstein, overlap, P(A > B) |
| Contraction (N2) | Which axes do the data inform at all? | `marginals/marginals_nodes.csv`: `contraction` (0 = as wide as the prior, 1 = fully determined) |
| Member by member (N2) | Does a difference hold in every ensemble member? | the same CSVs, rows with `member` 0..M-1; `sign_agree` |
| Conditional correlations (N3) | Which axes compensate each other? | `conditional/cond_<label>.npz/.csv`: `r_marginal` against `rho_mean` |
| Cross-conditionals (N4) | From B's setting, which way must one axis alone move to fit A's data? | `cross/cross_<A>__vs__<B>.npz/.csv`: `delta_mean_u`, `share_positive`, `support` |
| Figures (N5) | -- | `figures/*.png` |

It is not tied to a data set: levels are bank columns named in the configuration; axes and bounds come from the bank.

## 2. Before you run it

Needed on disk: the ensemble (the pipeline's best fit), the recorded evaluation of that ensemble (for the gate's file, if flagged windows are to be left out), and the first look's sampling (`submit_look.py`, whose `samples/` this tool reads).

## 3. The configuration

A JSON file; template: `hpc/pipeline/projects/linddupcoarse/linddupcoarse_checks.json`. The keys that matter `[SPEC sec. 3]`:

- `look_config`: the first look's configuration (absolute path).
- `out_root`: where the outputs go.
- `levels`: the hierarchy, fine to coarse, as bank columns. LindDUP: region by `[well, subregion]`, well by `[well]`, group by `[rep_group]`. LindDUPCoarse: well by `[well]`, group by `[cls]`.
- `nodes`: the labels to prepare. `pairs`: `[[A, B], ...]`, compared in N2; in N4, A is the target and B the reference.
- `exclude_flagged` (default true) with `eval_sim_npz`: leave out windows the gate flags.
- `physical`: null, or the log axes and units, to get physical values beside the unit box.
- `ess_min` (50): below it a node is marked unreliable.
- `conditional`: `grid` 30, `n_points` 100 (Goncalves et al. 2020 used 50 and 500), `member_repeat` false.

## 4. Running it on davinci `[not run]`

From the checkout whose first look you are using (`$C` the pipeline config, `$E` the recorded-evaluation config, `$K` the checks file):

1. List the labels (no network, seconds):

```bash
python3 hpc/pipeline/posterior_checks/submit_checks.py --config $C --eval-config $E --checks $K --list-nodes
```

It prints every node per level with its windows, contaminated, flagged and used windows, then every window, and ends `PC LIST OK: <n> label(s)`. Copy the labels you want into `nodes` and `pairs`.

2. Dry run:

```bash
python3 hpc/pipeline/posterior_checks/submit_checks.py --config $C --eval-config $E --checks $K --dry-run
```

Expect one line per node with its used windows and the cost of its conditional correlations, the qsub lines, and `PC DRY RUN: <n> job(s) would be submitted; nothing written`. `<n>` = 2 x nodes + pairs + 2.

3. Submit: the same line without `--dry-run`; it ends `PC SUBMIT OK: <n> job(s) submitted`. `--skip-conditional` and `--skip-cross` leave those jobs out (the marginal comparison alone is cheap).

4. Pass lines, in `<out_root>/jobs/logs/`: `PC NODE OK: ...`, `PC MARGINALS OK: ...`, `PC CONDITIONAL OK: ...`, `PC CROSS OK: ...`, `PC FIGURES OK: ...`. A line starting `REFUSE:` says why a step stopped; nothing is written by a refused step.

## 5. Reading the results

- **ESS and "unreliable".** The product of many windows' posteriors is sharp, so few of the existing draws carry weight. `ess` in the node file and CSVs says how many effective draws stand behind the marginals. Below `ess_min` every table marks the node `reliable` False and the figures carry a red note. A well or a group will often be unreliable; that is the product telling you its windows do not share one narrow region the draws cover, not a fault of the tool `[own reasoning]`.
- **Marginal comparison.** `dmed_u` is the shift of the medians (A minus B), `w1_u` the 1-D Wasserstein distance (the average distance mass must move; 0 to 1 in the unit box), `overlap` the shared mass (1 = identical), `p_a_gt_b` the probability that a draw of A exceeds a draw of B (0.5 = no ordering). `_t` columns are in the bank's coordinate, `_v` in physical units when `physical` is set.
- **Contraction** near 0: the axis is not informed, and two nodes will agree on it whatever the cultures are. For a pooled bank (D-268) the prior is only treated as uniform, so the value is approximate.
- **Member by member.** `sign_agree` = how many members give the same sign of `dmed_u` as the ensemble. A difference that reverses between members is not robust.
- **Conditional correlations.** `r_marginal` is the ordinary correlation of the posterior; `rho_mean` the correlation of two axes with all others held fixed, averaged over fixed points. Strong `rho_mean` with weak `r_marginal`, and `cond_sd_mean` well below `marg_sd`, are the marks of compensation.
- **Cross-conditionals.** `delta_mean_u` > 0: with everything else at B's values, axis k has to be higher to fit A's data. With compensation several axes can each do this alone, so it ranks "can explain it alone", not "which axis changed". `support` near 0 at a reference point means A's posterior has almost no mass there and the network is extrapolating; read `support_min` and `support_share_below_0.01` in the json before trusting a shift.

## 6. Cost `[own arithmetic]`

Conditional correlations dominate: points = S (p (p - 1) / 2 G^2 + p G_1), each evaluated under every used window and member. At the defaults with p = 11 and M = 10: about 5.2e7 density evaluations for a window, 1.6e8 for a 3-window well, 7.8e8 for a 15-window group. Reduce `grid` or `n_points`, or use `--skip-conditional`, for large nodes. No measured time on davinci yet.

## 7. What was checked

Commit: SBI `sci/coarse` d752658 or later.

- Checked `[SANDBOX]`: every block against known answers and brute-force recomputation (48 checks pass); the whole chain through its command lines on the test fixture; an independent agent's recomputation of every block's numbers from the specification (PASS WITH ISSUES; three minor findings, fixed). Details: decision log D-287 and `specs/test_reports/2026-12-14_1430_incremental.md`.
- Not checked: anything on davinci or on real recordings; time and memory at real sizes; the three fixes made after the independent check (my reruns only).

## Sources

- `specs/POSTERIOR_CHECKS.md` (SBI `sci/coarse`).
- Goncalves et al. 2020, eLife 9:e56261, Methods, "Identifying conditional correlations" `[KB, read 2026-12-14]`.
- Decision log: D-266, D-268, D-285, D-286, D-287.

## First run on real data (LindDUP, run 1; 2026-12-16)

Source: the result tables of `runs/linddup/posterior_checks_run1` (archive sent by the user 2026-12-16 10:14; the `.npz` pools not read). `[davinci output, read here]`

- **The well-level product collapsed.** ESS 1.00 for `well:well=13` (40 windows, pool of 20000 draws) and 1.16 for `well:well=32` (54 windows, 19980 draws), against `ess_min` 50; every member's own ESS is between 1.0 and 1.9. Both nodes are `reliable: false`, and every well-level number (marginals, contraction 1.000, conditional correlations, cross-conditionals) describes one draw, not a posterior. Importance weights on the windows' own draws do not reach a product over 40-54 windows in p = 14 dimensions. Not yet tried: fewer windows per product (region level), or sampling the product density directly.
- **Single windows are reliable** (ESS 1000 by construction): `window:row=702` (control) and `window:row=1458` (DUP).
- **Physical values were not written** (`dmed_v`, `w1_v` are NaN; the axes carry `log_axes: null`, `units: null`). Cause not established.
- **Support diagnostic of the window pair:** `support_mean` 0.0, share below 0.01 = 1.0: every reference point drawn from the control window lies in the far tail of the DUP window's joint posterior, so the cross-conditionals of that pair are slices through a tail.
- **Measured cost (16 cores):** node 34 s (1 window), 189 s (40), 242 s (54); conditional correlations of one window 129 s at grid 20, 20 points; cross-conditional 63 s (windows), 1261 s (wells).

