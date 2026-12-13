# HANDOFF 2026-12-13 -- the hierarchy of posteriors (D-266): how to run it, and the replays and figures asked of the Neuro-astro network

| Date | Change |
|---|---|
| 2026-12-13 | v1. Written by the SBI commentary chat after wave 2 (D-278, D-279): the code is on SBI `sci/coarse` (see sec. 6 for the commit and what was checked). Nothing below has run on davinci. |

Readers: (a) whoever runs the hierarchy on davinci (sec. 2-3); (b) the Neuro-astro network project (repository `Leonardodm00/Astro-Neuron-Network`), for the replays and the figures (sec. 4-5).

Tags: `[SPEC]` `specs/LINDDUP_FIRST_LOOK.md` sec. 7 on SBI `sci/coarse`; `[LOG D-n]` the decision log on SBI `main`; `[SANDBOX]` run in the commentary chat's sandbox on the test fixture; `[pick]` a choice of this document, open to change; `[not run]` not executed anywhere yet.

## 0. In five lines

- D-266 (the user, 2026-12-11): a region's posterior is the product of its windows' posteriors, a well's the product over its regions, a group's the product over its wells; a group is one condition within one batch (control and DUP separately; the bank's `rep_group`), with no sub-batch level `[LOG D-266]`.
- The code gives every node (region, well, group) ONE parameter vector: the candidate that maximises the sum of the windows' log posterior densities `[SPEC (H1)-(H3)]`.
- Windows the gate flags as unlike any simulation are left out by default; one switch keeps them `[LOG D-266, D-278]`.
- Asked of the Neuro-astro network: one simulation (1 seed) per node from the region level up, and for each node the raster plots and the cumulative IFR of the recorded and of the simulated activity (sec. 4-5) `[LOG D-266]`.
- The product gets sharper with every window added whether or not the windows agree. The node table therefore carries, per node, how much its windows disagree and how much each child loses under its parent's vector; read those before trusting a well's or a group's vector (sec. 3.3).

## 1. What is computed

Symbols: i a recorded window (one 180-s segment of one region), x_i its IFR trace, u a parameter vector in the unit box (0, 1)^p, q_E(u | x_i) the ensemble's posterior density of u given window i (the uniform mixture of the M = 10 members), n a node (a region, a well or a group), I_n the windows of n that are used (not contaminated and, by default, not flagged by the gate), K_h = 20 `[SPEC 7.3]`.

- Candidates of n: C_n = the union, over the windows i in I_n, of the K_h posterior draws of window i with the highest q_E(. | x_i).
- Score of a candidate u in C_n: J_n(u) = sum over i in I_n of log q_E(u | x_i) [nats].
- The node's vector: u_n = the candidate in C_n with the highest finite J_n(u).

Reading: if one parameter vector is shared by all windows of n, the windows are independent given it, and the prior is uniform on the box, then the posterior given all windows of n is proportional to the product of the windows' posteriors; J_n is its logarithm up to a constant, and u_n is the best of the candidates under it. It is a search over posterior draws, not a continuous optimisation: u_n is always a draw made for one window of n.

Levels: LindDUP region (well, subregion) -> well -> group (`rep_group`); LindDUPCoarse (one electrode per well) well -> group (the class) `[SPEC 7.3; LOG D-278]`.

What it assumes, more strongly at each level up: one vector per region, per well, per group. The windows of a region share the electrodes, so they are not independent given the vector in the strict sense; the product then overstates the sharpness. `[own reasoning]`

## 2. Running it on davinci (the user)

Needs: a first look already sampled (its `samples/look_sample_s<k>.npz`), the evaluation's samples file of the same ensemble (`hier.eval_sim_npz`), and a checkout of SBI `sci/coarse` at the commit of sec. 6. `~/SBI_look` below is the checkout the first look ran from; any checkout on that commit will do.

One line at a time; each prints a line to look for.

```bash
cd ~/SBI_look && git fetch origin && git checkout sci/coarse && git pull && git log -1 --oneline
```

```bash
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/look_hier_terms.py --config /davinci-1/home/ldellamea/runs/linddup/linddup_for_sbi_tool.json --eval-config hpc/pipeline/projects/linddup/linddup_rec_eval.json --look-config hpc/pipeline/projects/linddup/first_look/look_config.json --list
```

Expect one line per group (index, `rep_group=<code>`, class, windows, windows not contaminated) and `LOOK HIER LIST OK: <n> group(s)`. Four groups are expected for LindDUP `[LOG D-266]`; if the count differs, or a `REFUSE` says the levels are not nested or a node holds two classes, stop and send the output: the bank's `rep_group` is then not what the hierarchy assumes.

```bash
cd ~/SBI_look && conda activate sbi_env && python3 hpc/pipeline/projects/linddup/first_look/submit_look.py --config /davinci-1/home/ldellamea/runs/linddup/linddup_for_sbi_tool.json --eval-config hpc/pipeline/projects/linddup/linddup_rec_eval.json --look-config hpc/pipeline/projects/linddup/first_look/look_config.json --control-cls 0 --hier --dry-run 2>&1 | grep -E "REFUSE|hierarchy:|  group |would be sub|DRY RUN"
```

Expect `hierarchy: ... levels region (<n>) -> well (<n>) -> group (4) ...`, one `group` line each, one `lk_hg<gggg> would be submitted` per group, one `lk_hier`, and `LOOK HIER DRY RUN: 5 job(s) would be submitted; nothing written`. Then the same line without `--dry-run` and without the `grep`; it ends `LOOK HIER SUBMIT OK: 5 job(s) submitted`.

When the jobs have ended:

```bash
tail -n 2 /davinci-1/home/ldellamea/runs/linddup/first_look/jobs/logs/lk_hg*.log /davinci-1/home/ldellamea/runs/linddup/first_look/jobs/logs/lk_hier.log
```

Expect `LOOK HIER TERMS OK: group <g>/<n> ...: <n_w> window(s), <n_c> candidate(s), own-term max <x> nats` in every terms log (x at most 0.1, the look's `oracle_tol`) and `LOOK HIER OK: <n> node(s) over 3 level(s), <r> replay set(s), <f> of <n_w> window(s) flagged (excluded), <m> node(s) without a set` in the last.

Cost: (windows of the group)^2 x K_h x M density evaluations per group, about 9.7 million for 220 windows `[LOG D-278; own arithmetic]`; 48 cores and 12 h are reserved per group `[pick; not run]`.

Which ensemble: as the configuration stands this runs on the existing first look (ensemble A1 on the bank of 2026-12-04, 9 subregions per well as regions). After the retraining with the new preprocessing (D-262) the same commands take that run's configuration files; the region level is then the three regions per culture of D-264.

To keep the flagged windows: copy `look_config.json`, set `hier.exclude_flagged` to false and `out_root` to another folder holding a copy (or a link) of `samples/`, and run the same lines with the copy.

LindDUPCoarse: the same lines with `--config hpc/pipeline/projects/linddupcoarse/linddupcoarse.json --eval-config hpc/pipeline/projects/linddupcoarse/linddupcoarse_rec_eval.json --look-config hpc/pipeline/projects/linddupcoarse/linddupcoarse_look.json`, after its pipeline (run sheet C0-C7), its recorded evaluation and its first look have run. The terms (L4) will run; the last job will refuse at the vector mapping until the open point of sec. 5.3 is decided.

## 3. The files

Under `<out_root>/hier/` (`/davinci-1/home/ldellamea/runs/linddup/first_look/hier/`) `[SPEC Block L5]`:

### 3.1 `hier_parameter_sets.csv` (for the replays)

One row per node that has a vector, levels region, well, group. Columns: `set_id` (`<level>:<label>`, e.g. `region:well=3;subregion=1`, `well:well=3`, `group:rep_group=2`), `level`, `node`, `group` (the group's index), `cls`, `control`, `n_used` (windows behind the vector), `n_seeds` (1), `joint` (J_n(u_n), nats), `joint_per_window`, then the vector in the same columns as the first look's `ann_parameter_sets.csv`: `u_<axis>` (unit box), the physical values with the unit in the name, `theta37_*`, `params37_*`, built by the same functions (so the same reader takes either file).

### 3.2 `hier_windows.csv`

One row per recorded window: its bank columns, `contaminated`, the gate's `gate_T`, `gate_p`, `flag`, whether it was `used`, and its posterior median per axis.

### 3.3 `hier_nodes.csv` (read this before the replays)

One row per window and per node. Beside the vector: `n_windows`, `n_contaminated`, `n_flagged`, `n_used`, `has_set`, the window the vector was drawn for (`cand_row`), `joint`, `joint_per_window`, and three measures of whether "one vector for this node" is tenable:

- `s_<axis>`: the standard deviation, across the node's used windows, of the windows' posterior medians (unit box). Large against the box (order 0.3 is a uniform spread) means the windows point to different values on that axis.
- `d_<axis>`: the standard deviation across the node's children of the children's vectors.
- `loss_under_parent` [nats per window]: how much lower the node's windows score at its parent's vector than at its own. Near zero: the parent's vector explains this child as well as its own does. Large: the parent's vector is a compromise this child does not fit. It can be slightly negative (the parent's vector was drawn for a sibling's window and happens to score higher than any of the child's own candidates).

These are descriptive. No threshold is set `[LOG D-278]`.

## 4. Asked of the Neuro-astro network: the replays

- Input: `hier_parameter_sets.csv` (sec. 3.1). One simulation per row: 1 topology at the row's `conn_prob`, 1 run seed, 180 s `[LOG D-266: "Only from region level up. Just 1 seed"]`. With the configuration of sec. 2 on the existing bank that is at most 9 regions x 30 wells + 30 wells + 4 groups = 304 rows, fewer where a node has no vector (all its windows flagged or contaminated) `[own arithmetic; not run]`.
- Code state and settings: those of the campaign the ensemble was trained on (as sec. 1.1 of `HANDOFF_2026-12-04_SBI_to_ANN_linddup_sets_and_ranges.md`), then the virtual MEA at the data set's preset.
- Order if cores are short: groups, then wells, then regions; DUP before control (the control wells are reported bad, D-171) `[pick]`.

## 5. Asked of the Neuro-astro network: the figures

At each level, the graphs already produced for the first look: raster plots and the cumulative IFR, of the real data and of the simulated one `[LOG D-266]`.

### 5.1 Per node (one figure per row of `hier_parameter_sets.csv`)

1. Recorded rasters of the node's windows that were USED (`hier_windows.csv`, `used` true, joined on the node's columns): a region has up to 6 windows of its electrodes; a well and a group have many, so show the window the vector was drawn for (`cand_row` in `hier_nodes.csv`) and at most 5 others spread over the node's children `[pick]`.
2. The simulated raster of the node's one run: the neurons, and the virtual electrodes.
3. The cumulative IFR: the recorded windows of the node as thin lines (all used windows, one line each), their mean as a thick line, the simulated run's as a thick line of another colour. For a well or a group, the children's simulated runs as thin lines of the simulation's colour, so that the figure shows the parent's run among its children's.

IFR definition, preprocessing and windows as the bank's (bin 0.01 s, Gaussian width 0.02 s, 180 s; the normalised pooling of the ensemble's bank where it was trained with it), the same on both sides.

### 5.2 Per level

One summary per level: for every node, a distance between the simulated and the mean recorded cumulative IFR (the measure the first-look comparison already used), against `joint_per_window` and against `loss_under_parent`. It shows whether the nodes whose vector fits their windows worst in the posterior's terms are also the ones whose replay looks least like the recording `[pick]`.

### 5.3 Open points

- O1. Flagged windows are not behind any vector by default. Showing them in the figures (greyed) is useful and is asked `[pick]`.
- O2. LindDUPCoarse: the bank is on the union of n01's and n02's boxes (D-268), and the code that turns a unit-box vector into the ANN's coordinate takes ONE campaign's manifest and refuses when an axis's bounds differ from it (U_0_sr: declared [0.01, 1], n02 [0.01, 0.7]). Until it is decided in which registry and box the replays of this data set run, there is no `hier_parameter_sets.csv` for it. The user's and the Neuro-astro network's call.
- O3. The map from the bank's `well`, `subregion`, `rep_group` codes to the recordings' files is the real bank's sidecar and the cohort map (`hpc/pipeline/projects/linddup/linddup_cohort_map.csv`), as O1 of the handoff of 2026-12-04.

## 6. What was checked, and what was not

Commit: SBI `sci/coarse` e263104 or later.

- Checked `[SANDBOX]`: the chain L1 -> L4 -> L5 through its real command lines on the test fixture, by an independent agent that wrote none of the code (`specs/test_reports/2026-12-13_0030_incremental.md`: PASS WITH ISSUES, no BLOCKER or MAJOR): every node's vector and score against an independent rewrite of the formulas; the terms against the members' densities pair by pair; the well level against the first look's J; the vector columns against the first look's mapping.
- Not checked: anything on davinci; LindDUP's sizes (memory and time of the terms jobs are estimates); that the real bank's `rep_group` gives four groups; that the evaluation's `A1_A1_sim.npz` holds the gate's rows for this ensemble (the window test read the same file, which is evidence that it does); the two small fixes made after the independent check (the orchestrator's tests only). The sandbox ran sbi 0.28.0; davinci has 0.27.0.

## Sources

- `specs/LINDDUP_FIRST_LOOK.md` sec. 7 (SBI `sci/coarse`).
- Decision log (SBI `main`): D-146, D-171, D-252, D-262, D-264, D-266, D-268, D-278, D-279.
- `docs/project/HANDOFF_2026-12-04_SBI_to_ANN_linddup_sets_and_ranges.md`; `docs/project/HANDOFF_2026-12-12_linddupcoarse_run_sheet.md`.
