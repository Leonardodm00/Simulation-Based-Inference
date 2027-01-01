# POSTTRAIN -- the flow retrained for chosen nodes: specification

| Date | Change |
|---|---|
| 2026-12-31 | v0. The frame only: what the user decided (D-352, D-353, D-354), the notation, the rules agreed so far, the plan's five steps, the toy's numbers. No block is specified yet and nothing here is code. |
| 2026-12-31 | v1. Blocks 1 to 4 written, status drafted: the toy problem with its exact posterior and its small estimator (step S1), the rule of need on arrays and the reference test (step S2). Rule 3 made exact in Block 3: one row per simulated network, the region's gap against a permutation null, the verdict. Sec. 2: five symbols added. Sec. 4: the rule on the toy, on simulated HPD values, and the grid's accuracy. Sec. 5 the blocks' conventions, sec. 6 the blocks, sec. 7 the plan, sec. 8 the questions for the user. No code yet. |
| 2027-01-01 | v2. The plan of sec. 7 approved by the user (D-358); the proposals of sec. 8 stand, none objected to. Block 5 written, status drafted: the register of the PT identification codes and its check. The register is written once Blocks 1 to 3 are merged (its fingerprints are those of the merged code), not with the contract commit as v1 said. |
| 2027-01-01 | v3. Contract amendment 1 (D-360, `[orchestrator]`), Block 3: the null is refused when region and bulk admit no more than n_null distinct partitions or either holds fewer than two values; the family is refused when J >= alpha (1 + n_null), equality included; refusals added, a NeedConfig outside its ranges among them; ties stated. Evidence: the implementer's, reproduced. |
| 2027-01-01 | v4. Contract amendment 2 (D-361, `[orchestrator]`), Block 1: the grid's error in log Z is second order with a heavy tail and near 0 on average; oracle 7 tests the order, the median and the mean, no longer a maximum; oracle 5's bound 3e-4; sec. 4's statement on the bias corrected (about 0.001 nats, not 0.03). Blocks 1 and 2: the implementers' stated choices entered (refusals, attributes, the patience rule, theta in the widened box for `fit` and `hpd`). Evidence: the implementers', reproduced. |
| 2027-01-01 | v5. Contract amendment 3 (D-362, `[orchestrator]`, correcting v4 in two points), Block 1: oracle 7(a) tests the order on five fixed windows without noise, interval [3.5, 5]; the largest single-window difference seen is 0.35 and 0.18 (1,280 windows per group), and an average over 240 windows carries a bias of a few thousandths of a nat, not about 0.001. Evidence: the implementer's, the order and the failing seed reproduced. |
| 2027-01-01 | v6. Blocks 1 to 3 merged after the gate (34eaa90) and smoke-tested; Blocks 4 and 5 written by the orchestrator. Block 4: its five oracles measured with the rule as built at seeds 0 to 3, every bound held; the corner node's excess bound 0.08 -> 0.05 = delta (D-363); a note in (PT-NEED-01) on the excess when the bulk is small. Block 5 as built: `normalised` public, the key `unreadable`, two revisions of one code in force as a further failure; `specs/REGISTER.md` written (15 codes). |
| 2027-01-01 | v7. The final check (an independent tester, `specs/test_reports/2027-01-01_1443_incremental.md`: PASS WITH ISSUES, 8 findings) settled, contract amendment 4 (D-364, `[orchestrator]`). Block 3: "as the bulk" when g_R + s - g_B <= delta, no longer e + s <= delta (PT-NEED-02, PT-VERDICT-02; sec. 4 gives what each rule does). Block 5: the fingerprint keeps each line's nesting depth and cuts docstrings exactly (REG-FINGERPRINT-02); a row of an area not scanned is a problem (REG-CHECK-02); constants can be symbols. New codes for the configuration defaults, the prior and the corner. Block 2: the configs' ranges checked, float32 required. Block 1: a negative weight refused. |
| 2027-01-01 | v8. Amendment 4 built: Blocks 1 to 3 amended by their agents, gated and merged (0a54d82); Blocks 4 and 5 amended by the orchestrator; the register renewed (19 codes). Each block's Change scope for amendment 4 written, for the change audit. Block 2: `train_last` is always a float. |
| 2027-01-01 | v9. Amendment 5 (D-365): the second final check (report 2027-01-01 15:25: PASS WITH ISSUES, 2 MINOR and 4 NOTE, no BLOCKER or MAJOR) and the change audit of amendment 4 (4 MINOR and 4 NOTE undeclared differences; outputs bit-identical) settled. What "as the bulk" excludes is stated with the bulk's size (sec. 4, a new table; the rule unchanged). Block 2: a diverging training raises with the best state restored; a hook result of another type is refused with ValueError. Block 5: every definition of a scanned source file is in a registered region or listed as not registered (REG-CHECK-03); markers of areas not scanned and citations across areas are reported. Block 4: two printed numbers restored. The auditor's other differences are declared in the change scopes of amendment 4. Sec. 2 names the revisions in force and has the bound b. |
| 2027-01-01 | v10. Amendment 5 built: Block 2 amended by its agent, gated and merged (ce3de02); Blocks 4 and 5 amended by the orchestrator; the register renewed (19 codes, the regions of 13 extended, 3 definitions listed as not registered). As-built notes of Blocks 2 and 5; statuses. |
| 2027-01-01 | v11. The change audit of amendment 5 (`specs/change_audits/2027-01-01_1618_posttrain-amendment5.md`: UNDECLARED DIFFERENCES, 3 MINOR and 3 NOTE, all in the register's check, Blocks 2 and 4 only the declared change) settled (D-366): revision 02's code for markers and for the scan is restored as it was, and what revision 03 adds runs after it, so every problem of revision 02 is produced as before (A1, A2, A4, A5); a scanned source file that cannot be parsed is declared as a new problem (A3). Also declared here, since v10 said only "statuses": Block 4's oracle 4 and status give the bounds of seeds 0 to 3 after amendment 4, from the run of seeds 2 and 3 made on 2027-01-01 (A6). The third final check (`specs/test_reports/2027-01-01_1618_incremental.md`: PASS WITH ISSUES, 2 MINOR and 3 NOTE, no BLOCKER or MAJOR) settled (D-366): what "as the bulk" lets through is stated for one node and for the limit of a large family (sec. 4, a new table; the rule unchanged); the training loop's code is raised to PT-TOY-FIT-02; the limits of the register's coverage are stated (imports, statements that are not definitions); two questions added to sec. 8. |
| 2027-01-01 | v12. The change audit of the settlement of amendment 5 (`specs/change_audits/2027-01-01_1711_posttrain-amendment5-settlement.md`): ONLY THE DECLARED CHANGE, five notes, all on wording. The change scope of the settlement is made exact (B1 to B3: a row of sec. 5 that begins with "Code", the reproducing setting, a retired code at the head of a comment). Named here because v11 did not: v11 added to Block 2's outputs the clause on how a hook's result is tested, which describes unchanged code (B5). The register records that REG-CHECK-03 was corrected before the wave closed (B4). No code changes. **Wave 1 is closed**: three rounds of the final check (the last two PASS WITH ISSUES without a BLOCKER or MAJOR finding) and three change audits, the last with only the declared change. |
| 2027-01-01 | v13. Sec. 8: the user's answers of 2027-01-01 19:29 (D-368). Point 5 waits, with a standing requirement: the approach is tested on real simulated data, by a test defined and agreed before it is built. Point 7: the register's check keeps its stated limit. Point 6 stays open (the user asked what delta is). No code changes. |
| 2027-01-01 | v14. Sec. 8: the user's message of 2027-01-01 19:38 (D-370). Point 6: delta and the smallest bulk stay unchanged for now. Point 4: by the user's new directives every equation and block of the scripts gets an identification code; the register, so far for the post-training's files only, is to be extended, in blocks of their own. Point 2: the sentence on what delta excludes marked as corrected. (PT-GAP-01): why 19 levels, with a check of what a finer grid changes (`levels_check.py`). No code changes. |

Roadmap: `specs/roadmap/posttrain.yaml` (steps S1 to S5; theory topics T3 and T4, D-356). Branch: `sci/posttrain`, from
`sci/tool` c758364. This file is the subproject's specification; its blocks are numbered here (Block 1, 2, ...),
apart from the blocks of `specs/SPEC.md`. Decisions: `docs/project/SBI_decisions_and_ideas_log.md` on `main`.

Tags: `[user D-n]` a decision of the user; `[proposal]` Claude's, accepted with the plan unless marked open;
`[toy]` measured on `rare_windows_check.py` (sec. 4); `[SPEC]` `specs/SPEC.md` on this branch.

## 1. Goal

- `[user D-352]` After the joint training of an ensemble (encoder and flow), a post-training step retrains the
  posterior estimator alone where the simulated windows are sparse, so that the posteriors of the recordings that
  fall there are better constrained.
- `[user D-353]` It is general: no data set is named in the code or in its defaults. The target is a set of nodes
  the user chooses at one level of the project's hierarchy (window, region, well, batch, or a level the user
  defined: `[SPEC]` block 89.1, `sbitool/nodes.py`); the aimed windows are those nodes' windows. Windows the gate
  flags (p(x) < alpha_gate, `[SPEC]` sec. 2.6, (R8)) are left out of the aim.
- `[user D-353]` The order: (a) a check at the chosen nodes; where the simulations are dense enough nothing more is
  done; (b) where they are sparse, the post-training on the existing bank; (c) new simulations only where (b) alone
  is not enough.
- What it cannot do `[told to the user 2026-12-29]`: repair what the frozen encoder lost; windows the simulator
  hardly makes (the flagged ones); the rows near a box edge, where the flow's support ends.

## 2. Notation

| Symbol | Meaning |
|---|---|
| x, theta, pi(theta) | a window (simulated or recorded); the parameters, in the bank's unit coordinates, of dimension p; the prior the bank's labels are read under |
| m = 1, ..., M | an ensemble member; each has its own encoder h_m and flow |
| z_m(x) = h_m(x) | member m's embedding of x, in R^{d_z} |
| Z_{h,m}(z) | the density of the simulated windows' embeddings z_m(x), x ~ the simulator under pi |
| q_m(theta \| z), q_bar(theta \| x) | member m's posterior given an embedding; the ensemble's mixture (1 / M) sum_m q_m(theta \| z_m(x)) |
| p(theta \| x) | the exact posterior under pi (never computed on real data; known in the toy) |
| t_m(x), r_m(x), T(x), p(x) | the gate's member statistic (R6), its rank among simulated windows, the ensemble mean of the ranks (R7), the gate's p-value (R8); `[SPEC]` sec. 2.6 |
| a node n, W_n | a node of the chosen level; the recorded windows of n that the gate does not flag |
| lambda in [0, 1], k | the share of each batch aimed at the nodes; the number of nearest simulated windows taken per recorded window |
| S | a set of held-out simulated pairs (theta_i, x_i): the bulk (all of them) or a region (those near a node) |
| R_S(q) | the score of S: the mean over the pairs of S of -log q(theta_i \| x_i), in nats |
| HPD(theta; x) | under q(. \| x), the mass of { theta' : q(theta' \| x) >= q(theta \| x) }, in [0, 1] |
| c_S(a), g_S | the coverage of S at level a: the share of the pairs of S with HPD(theta_i; x_i) <= a; the calibration gap of S: the mean of \|c_S(a) - a\| over a = 0.05, 0.10, ..., 0.95 |
| a row r, its donor d(r) | one simulated window of a bank; the simulated network it was cut from (rows of one donor share theta) |
| R, B, n_r, n_b | a node's region and the bulk: two sets of held-out rows, one row per donor, no donor in both (Block 3) |
| g_j, p, e, s, b | the gaps of the null's sets, the node's p-value, its excess, its sensitivity and its bound b = g_R + s - g_B (PT-NULL-01, PT-NEED-02) |
| q, J | the p-value adjusted over the J nodes tested together (PT-VERDICT-02) |
| KL_hat(x), H_hat(x) | in the toy: the estimates of KL(p(. \| x) \|\| q(. \| x)) and of the entropy of p(. \| x) from weighted draws (PT-TOY-ERR-01) |

## 3. The rules agreed so far

1. **A weight on the window keeps the posterior** `[proposal; preprint, full text: Kelly et al. 2026, arXiv
   2602.18004; the identity behind eq. (5.25) of course module 05]`. If simulated pairs are drawn with a
   probability that depends on x alone, the loss's minimiser stays p(theta | x) wherever that probability is
   positive. The weight 1 / Z_h is not used `[toy]`.
2. **The aim** `[proposal; toy]`. Per member m, a share lambda of each batch is drawn as: one window of the union
   of the aimed nodes' W_n, uniformly; then one of its k nearest simulated training windows in z_m, uniformly.
   This draws a simulated window with probability proportional to p_rec(z) / Z_{h,m}(z) (p_rec the density of the
   aimed windows' embeddings) without estimating either density. The share 1 - lambda is drawn as in the joint
   training. Only the flow is trained; the encoder is frozen and each member's embeddings are computed once.
   Early stopping on held-out pairs mixed the same way. The result is a new bundle beside the original.
3. **Does a node need it?** (step S2) `[user 2026-12-31, D-354; toy]`. The difference between the region's
   calibration and the bulk's, at every level, with its noise: g_region - g_bulk on held-out simulated pairs.
   T(x) is the screen: it says which nodes lie where the simulations are sparse, and where the region holds too few
   held-out pairs for the difference to be measured. Not the score: R_region - R_bulk mixes the posterior's own
   entropy with the flow's error (rule 5).
4. **What did it gain?** (step S4) `[user 2026-12-31, D-354; toy]`. The change of the score on the SAME held-out
   pairs near the node, after minus before, against the bulk's change, with its noise; and rule 3's difference
   again. The overall calibration must not get worse.
5. **The score is entropy plus error.** For each fixed set S, in expectation over the pairs,
   R_S(q) = E_{x in S}[ H(p(. | x)) ] + E_{x in S}[ KL(p(. | x) || q(. | x)) ]. The first term does not depend
   on q, so it cancels in a difference over the same S and not in a difference between two sets.
6. **New simulations** (step S5) `[proposal; KB: Deistler et al. 2022, TSNPE, sec. 2, 3.1, 3.3]`. New theta are
   drawn from pi restricted to a region that holds the aimed windows' posteriors; trained on pooled pairs of
   density rho(theta), a flow learns p(theta | x) rho(theta) / pi(theta), so each pair carries the weight
   pi(theta) / rho(theta). The pooled campaigns already in a bank stay as the user decided (D-078, D-268, D-283).

Where each open point stands (v1, 2026-12-31). Which held-out pairs are "near a node": Block 3,
(PT-REGION-01) `[proposal]`. The estimator of the noise: Block 3, (PT-NULL-01) `[proposal]`; one row per simulated
network makes the rows independent. Still open: lambda and k of the aim, their defaults and how they are chosen
(step S3's block); the rule that calls for new simulations (calibration cannot: rule 3's difference can vanish
while the error is still large `[toy]`; candidate: the score on the region's training pairs against its held-out
ones, not tested yet; step S4's block); the region's rule in step S5; where the first real run happens (sec. 8,
point 5).

## 4. The toy's numbers `[toy]`

`rare_windows_check.py` (sent to the user in the chat of 2026-12-29 to 2026-12-31; it enters the repository with
step S1, whose block fixes the tolerances). Three parameters, the exact posterior on a grid, 20,000 simulated
windows, 4 seeds, a region of the prior of mass 0.3 % as "the recordings". Error = mean KL(p || q) in nats.

| Post-training of the flow | Error near the recordings | Error on common windows |
|---|---|---|
| before | 2.82 | 0.36 |
| batches as in the joint training | 2.32 | 0.30 |
| weight 1 / Z_h | 2.69 | 0.33 |
| lambda = 0.1, kernel estimate of p_rec / Z_h | 1.44 | 0.32 |
| lambda = 0.1, k = 32 nearest (rule 2) | 1.00 (0.85 to 1.07) | 0.31 |
| lambda = 0.1, k = 8; k = 2 | 1.22; 1.64 | 0.32; 0.33 |
| lambda = 1, kernel estimate | 1.54 | 2.53 |
| 2,000 new simulations pooled, no aim | 1.14 (0.52 to 1.87) | 0.30 |
| 2,000 new, lambda = 0.1 (kernel estimate) | 0.50 | 0.30 |
| the same with the weight pi / rho | 0.61 | 0.30 |
| new simulations from too narrow a region, lambda = 0.1; with the weight | 1.98; 1.48 | 0.32; 0.31 |

Rules 3 to 5, before the post-training (240 held-out pairs per set and seed): score -4.11 (bulk) and -4.78
(region), the exact entropies -4.45 and -7.72, the errors 0.36 and 2.82: the region's score is lower in every seed
(by 0.37 to 1.04) while its error is larger. Calibration gap 0.03 (bulk) and 0.23 (region; 0.15 to 0.28); coverage
at the single level 0.90 differed clearly in 2 seeds of 4. After rule 2's post-training: the score near the
recordings changed by -1.46 to -2.12 and the error by -1.49 to -2.10; the gap was 0.08 (region) and 0.06 (bulk)
while the error was 0.99 against 0.32.

**Rule 3 as a test** `[toy; run 2026-12-31: rare_windows_check.py --schemes none --need, 4 seeds, before any
post-training]`. A node of 60 windows; its region: the 8 nearest of 40,000 held-out simulated windows to each of
them in the embedding (one member); the bulk: 2,000 of the other held-out windows; the null: 2,000 sets of the
region's size drawn from the bulk (Block 3 draws them from region and bulk together; Block 4 re-measures).

| Node | Region rows | Gap g_R | Null's median; 0.95 quantile | p |
|---|---|---|---|---|
| 60 corner windows | 186 to 211 | 0.14 to 0.20 | 0.020 to 0.035; 0.043 to 0.068 | 0.0005 in 4 seeds of 4 (the smallest 2,000 draws allow) |
| 60 prior windows | 471 to 477 | 0.008 to 0.037 | 0.016 to 0.041; 0.032 to 0.060 | 0.10, 0.76, 0.84, 1.00 |

Of the corner node's region rows, 48 to 57 % have theta in the corner: the region is defined by the windows'
embeddings, not by theta.

**The rule on simulated HPD values** `[run 2026-12-31: need_rule_check.py; scipy.stats.permutation_test, the
bulk 1,000 calibrated rows]`. Size, region calibrated: the share of p <= 0.05 was 0.0535, 0.0520 and 0.0465 at
30, 60 and 200 region rows (2,000 trials each, one standard error 0.0049). Power, region overconfident with a
population gap of 0.225: 0.997, 1.000, 1.000; with a population gap of 0.068: 0.21, 0.46, 0.89 (300 trials each).
A calibrated region's gap by chance (the null's median; its 0.95 quantile; their difference, the sensitivity s):

| Region rows | 20 | 30 | 45 | 60 | 120 | 200 | 400 |
|---|---|---|---|---|---|---|---|
| median | 0.066 | 0.053 | 0.043 | 0.039 | 0.027 | 0.021 | 0.015 |
| 0.95 quantile | 0.137 | 0.111 | 0.089 | 0.085 | 0.059 | 0.044 | 0.033 |
| s | 0.071 | 0.058 | 0.046 | 0.046 | 0.032 | 0.023 | 0.018 |

s is the excess at which one node's p reaches 0.05: p <= 0.05 exactly when g_R is at or above the null's 0.95
quantile (up to the null's Monte Carlo error).

**The verdict "as the bulk", two rules** `[run 2027-01-01: verdict_rule_check.py; 300 trials per case, n_null 499,
one node, delta 0.05; HPD = u^(1 / b) with b chosen for the population gap]`. Rule A (v1 to v6): e + s <= delta.
Rule B (v7): g_R + s - g_B <= delta. Share of trials called "as the bulk", A then B, by region rows:

| Bulk | Region truly worse by | 60 rows | 120 rows | 200 rows | 400 rows |
|---|---|---|---|---|---|
| calibrated, 2,000 rows | 0 | 0.71; 0.02 | 0.89; 0.56 | 0.94; 0.87 | 0.96; 0.96 |
| calibrated, 2,000 rows | 0.03 | 0.54; 0.03 | 0.69; 0.31 | 0.70; 0.56 | 0.50; 0.50 |
| calibrated, 2,000 rows | 0.05 | 0.39; 0.00 | 0.46; 0.13 | 0.38; 0.19 | 0.07; 0.06 |
| calibrated, 2,000 rows | 0.068 | 0.25; 0.01 | 0.21; 0.03 | 0.11; 0.05 | 0.00; 0.00 |
| calibrated, 2,000 rows | 0.08 | 0.13; 0.00 | 0.11; 0.01 | 0.02; 0.01 | 0.00; 0.00 |
| calibrated, 500 rows | 0 | 0.68; 0.14 | 0.91; 0.72 | 0.96; 0.95 | 0.94; 0.94 |
| calibrated, 500 rows | 0.05 | 0.37; 0.09 | 0.43; 0.24 | 0.41; 0.31 | 0.17; 0.16 |
| calibrated, 500 rows | 0.08 | 0.13; 0.01 | 0.10; 0.05 | 0.03; 0.02 | 0.01; 0.01 |
| gap 0.03, 2,000 rows | 0 | 0.55; 0.27 | 0.70; 0.65 | 0.85; 0.80 | 0.95; 0.95 |
| gap 0.03, 2,000 rows | 0.05 | 0.12; 0.03 | 0.12; 0.08 | 0.10; 0.07 | 0.08; 0.07 |
| gap 0.03, 2,000 rows | 0.08 | 0.02; 0.00 | 0.00; 0.00 | 0.00; 0.00 | 0.00; 0.00 |

Rule A passed a region truly worse by delta in about 40 % of cases up to 200 rows: e subtracts the null's median,
which a miscalibrated region's gap does not carry in full (the tester's finding F3). Rule B passes it in 0 to
19 % (up to 31 % with a bulk of 500 rows) [corrected 2027-01-01, D-366: these are 300 trials, one node and
regions too narrow only; the table "What the verdict lets through" below gives up to 24 % for one node and
28 % in a large family (31 % and 44 % with a bulk of 500 rows)] and, with a bulk of 2,000 rows, a region worse by 0.068 in at most
5 % [corrected 2027-01-01, D-365: v7 and v8 gave this 5 % without the bulk's size; the next table]; it needs
about 200 region rows before a region that is as the bulk is usually called so. Neither is an equivalence test
at delta.

**The same verdict for a region truly worse by 0.07, by the bulk's size** `[run 2027-01-01 with need.py as built
(Claude Science, 311 s): 1,000 trials per case, n_null 499, one node, delta 0.05; a calibrated bulk; the region's
HPD = u^(1 / c), c chosen for a population gap of 0.07: c > 1, the values pushed towards 1 (posteriors too
narrow), or c < 1 (too wide)]`. Share of trials called "as the bulk":

| Bulk rows | Region's posteriors | 60 rows | 120 rows | 200 rows | 400 rows |
|---|---|---|---|---|---|
| 500 | too narrow | 0.021 | 0.076 | 0.055 | 0.027 |
| 500 | too wide | 0.040 | 0.105 | 0.064 | 0.030 |
| 2,000 | too narrow | 0.006 | 0.048 | 0.036 | 0.006 |
| 2,000 | too wide | 0.005 | 0.049 | 0.050 | 0.007 |

The standard error of each share is at most 0.010. With a bulk of 2,000 rows a region worse by 0.07 passes in at
most 5 % of cases; with a bulk of 500 rows in up to about 10 % (the second tester's finding F2: 7.4 to 9.3 % at
120 and 200 region rows in its own runs). The reason: b subtracts the bulk's own gap g_B, and a calibrated
bulk's gap is its chance level, larger for a smaller bulk. The check on a real bank records the bulk's size
with every verdict; its entry sets a smallest bulk, or gives the rate by size (D-365). These shares are those
of one node tested alone [corrected 2027-01-01, D-366: not said in v9 and v10; the next table].

**What the verdict lets through, for one node and in a large family** `[run 2027-01-01 with need.py as built
(Claude Science; as_bulk_rate_check.py, seed 20270102): 1,000 trials per case, n_null 499, delta 0.05,
alpha 0.05; a calibrated bulk; the region's HPD = u^(1 / c) with c chosen for its population gap]`. In a
family of J nodes q >= p, so fewer nodes are called "worse" and a node that is no longer called worse gets
"as the bulk" when b <= delta (the third tester's finding F1). The share of a node with a given true excess
that gets "as the bulk" therefore lies between the share for one node (p >= alpha and b <= delta) and the
share in the limit of a large family (b <= delta alone). Each cell: one node; large family.

| Region truly worse by | Region's posteriors | Bulk rows | 60 rows | 120 rows | 200 rows | 400 rows |
|---|---|---|---|---|---|---|
| 0.00 | calibrated | 500 | 0.162; 0.162 | 0.791; 0.791 | 0.908; 0.931 | 0.965; 0.997 |
| 0.00 | calibrated | 2,000 | 0.029; 0.029 | 0.554; 0.554 | 0.891; 0.891 | 0.964; 0.993 |
| 0.05 | too narrow | 500 | 0.072; 0.072 | 0.254; 0.254 | 0.312; 0.381 | 0.217; 0.435 |
| 0.05 | too narrow | 2,000 | 0.011; 0.011 | 0.136; 0.136 | 0.186; 0.186 | 0.105; 0.281 |
| 0.05 | too wide | 500 | 0.079; 0.079 | 0.281; 0.281 | 0.292; 0.345 | 0.221; 0.428 |
| 0.05 | too wide | 2,000 | 0.011; 0.011 | 0.162; 0.162 | 0.242; 0.242 | 0.115; 0.282 |
| 0.07 | too narrow | 500 | 0.029; 0.029 | 0.077; 0.077 | 0.070; 0.103 | 0.023; 0.068 |
| 0.07 | too narrow | 2,000 | 0.005; 0.005 | 0.043; 0.043 | 0.034; 0.034 | 0.007; 0.031 |
| 0.07 | too wide | 500 | 0.037; 0.037 | 0.111; 0.111 | 0.080; 0.120 | 0.028; 0.083 |
| 0.07 | too wide | 2,000 | 0.007; 0.007 | 0.037; 0.037 | 0.051; 0.051 | 0.010; 0.042 |

The standard error of each share is at most 0.016. A region truly worse by 0.07 (1.4 delta) gets "as the
bulk" in at most 5.1 % (one node) to 5.1 % (large family) of cases with a bulk of 2,000 rows, and in at most
11 % to 12 % with a bulk of 500 rows. One worse by exactly delta gets it in up to 24 % to 28 %
(bulk of 2,000 rows) and 31 % to 44 % (bulk of 500 rows). So delta is the threshold of the bound, not the
excess the verdict excludes: what it excludes with an error of about 5 % is an excess of about 1.4 delta,
with a bulk of at least 2,000 rows. Which delta would exclude an excess of 0.05 at that error was not
measured; it is smaller than 0.05, since b does not depend on delta (sec. 8, point 6).

**The grid's accuracy** `[toy, the same run]`. | log Z_grid(x) on (96, 96, 32) - log Z_grid(x) on (192, 192, 64) |,
12 windows per group and seed: at most 0.029 nats for corner windows and 0.007 for prior windows. [corrected
2027-01-01, D-361: those were the largest of 48 windows per group, not bounds, and the bias of this section's
errors is not of that order.] With d1 that difference, over 224 windows per group (7 seeds, 32 each) `[run
2027-01-01 on Block 1's code]`: corner windows: median of |d1| 0.0042, 0.99 quantile 0.083, largest 0.110, signed
mean -0.0005; prior windows: median 0.0001, 0.99 quantile 0.0073, largest 0.075, signed mean -0.00001. The large
values belong to windows whose theta lies near an edge of the box `[the implementer's inference]`. Halving the
cells again divides the difference by 3.97 to 4.43 (the worst window of each group and seed, 14 cases): the error
is second order, and the true error of log Z_grid is about 4/3 of d1. [corrected 2027-01-01, D-362: the next
sentence of v4 read "a bias of about 0.001 nats; a single window's error can be off by up to about 0.15".] Over
1,280 windows per group (40 more seeds) the largest |d1| was 0.353 (corner) and 0.178 (prior) `[the
implementer's run]`: a single window's log Z_grid can be off by almost half a nat, and there is no bound. The
mean of d1 over 32 windows stayed within 0.015 of 0 at 49 seeds, so the errors of this section, averages over
240 windows, carry a bias of a few thousandths of a nat `[inference: the spread of a mean falls as the square
root of the number of windows]`. The difference between two estimators' errors on the same windows and draws
carries none of it: log Z_grid(x) cancels.

## 5. Conventions of the blocks

- Where the code lives: `hpc/posttrain/` (new; pipeline code that imports nothing of `sbitool/`), its tests in
  `hpc/posttrain/tests/`. Every file pure ASCII with LF line ends, as all code under `hpc/`.
- Units: theta in unit coordinates (dimensionless; the box (0, 1)^p); embeddings dimensionless, on the unit
  sphere of R^{d_z}; log densities, scores, entropies and KL divergences in nats; HPD values, coverages, gaps,
  shares and p-values dimensionless, in [0, 1].
- Precision: numpy float64 for every statistic; torch float32 for the toy's networks and windows; float64 for
  the toy's log posterior.
- Randomness: a `numpy.random.Generator` or a `torch.Generator` is passed in, or an integer seed where a library
  reads torch's global generator (then inside `torch.random.fork_rng()`, which restores the global state). Seeds
  are set in config objects and scripts only.
- Rows and donors: a row is one simulated window of a bank; its donor is the simulated network it was cut from
  (the bank index's `donor`). The rows of one donor share theta, so their HPD values are not independent; rows of
  different donors are. Index base 0.
- Two levels, kept apart: c_S(a), g_S, the null's gaps and p are numbers computed from finite sets of rows; "the
  flow is as well calibrated near the node as in the bulk" is a statement about q_bar and the simulator, which
  those numbers test and never prove.
- Identification codes: `PT-<OBJECT>-<NN>`, written in the block's entry, at the equation in the source, in the
  symbol the contract's stub names (a
  comment that starts with the code, `# PT-...`) and, once records exist, in the records. The register is
  `specs/REGISTER.md`, started for the area PT only (D-358); Block 5 is its check.
- Binding decisions: D-352 (the post-training exists, the flow alone); D-353 (general: nodes of a chosen level;
  no data set named in code or defaults; flagged windows left out; the order check, post-training, new
  simulations); D-354 (need = calibration near the node against the bulk's, at all levels, with its noise; gain
  = the score's change on the same held-out pairs against the bulk's change; T(x) only a screen).

## 6. Blocks

### Block 1: the toy problem and its exact posterior

- Module: `hpc/posttrain/toy.py`
- Step: S1. Purpose: a problem small enough that p(theta | x) is known, with a region of the prior where
  simulated windows are sparse (the "corner"). Later blocks are tested on it; it is never run on real data.
- Mathematics. p = 3; pi is the uniform density on (0, 1)^3; D = dim_x; sigma > 0 the noise's standard deviation.
  - (PT-TOY-SIG-01) The signals f : (0, 1)^3 -> R^5. With g(u) = 6 (exp(3 u) - 1) / (exp(3) - 1),
    a = g(theta_1), b = g(theta_2), c = 2 theta_3 - 1:
    f(theta) = ( a, b, 1.5 sin(a - b), 2 c cos(pi (a + b) / 6), sin(2 a) cos(b) ).
    g is steep near 1, so equal steps of theta_1 or theta_2 near 1 move the signals most: windows from the
    corner are spread thinly.
  - (PT-TOY-SIM-01) The simulator: x | theta = B f(theta) + sigma eps, eps ~ N(0, I_D). B in R^{D x 5} has
    orthonormal columns: the first five columns of the Q factor of a D x D matrix of standard normal entries
    drawn in float64 from the simulator's generator; stored float32.
  - (PT-TOY-POST-01) The posterior. For each fixed x, with the log likelihood up to a term without theta
    l(theta; x) = - | B^T x - f(theta) |_2^2 / (2 sigma^2)   (it holds because B^T B = I_5),
    p(theta | x) = exp(l(theta; x)) / Z(x) on (0, 1)^3, Z(x) = the integral of exp(l(theta; x)) over (0, 1)^3.
    On the midpoint grid of G = n_1 n_2 n_3 cells with centres theta_c: the cell probabilities
    P_c(x) = exp(l(theta_c; x)) / sum_{c'} exp(l(theta_{c'}; x)) and log Z_grid(x) = log sum_c exp(l(theta_c; x))
    - log G. A draw s = 1, ..., n_post: a cell c(s) ~ P(x), then theta_s uniform in that cell; its weight
    w_s = exp(l(theta_s; x) - l(theta_{c(s)}; x)) / sum_{s'} exp(l(theta_{s'}; x) - l(theta_{c(s')}; x)); its
    log density log p_hat(theta_s | x) = l(theta_s; x) - log Z_grid(x). The weighted draws target p(. | x)
    itself (self-normalised importance sampling from the piecewise-constant density G P_c); the grid enters the
    log density through Z_grid alone.
  - (PT-TOY-ERR-01) The errors. For each fixed x and any density q(. | x) on a set containing (0, 1)^3:
    KL_hat(x) = sum_s w_s ( log p_hat(theta_s | x) - log q(theta_s | x) ), an estimate of KL(p(. | x) || q(. | x));
    H_hat(x) = - sum_s w_s log p_hat(theta_s | x), an estimate of the entropy of p(. | x). Each carries a bias of
    size | log Z_grid(x) - log Z(x) | and the noise of n_post draws. That bias is second order in the cell size
    (oracle 7); for one window it is typically 0.004 nats in the corner and 0.0001 elsewhere, with no bound (up
    to almost half a nat seen near an edge of the box), and a few thousandths of a nat once averaged over 240
    windows; it cancels in the difference of two estimators' errors on the same windows (sec. 4, D-361, D-362).
  - The corner: C = { theta : theta_1 > kappa and theta_2 > kappa }; pi(C) = (1 - kappa)^2 (0.003249 at
    kappa = 0.943).
- Public API:
  - `ToyConfig` (frozen dataclass): `dim_x`, `sigma`, `grid`, `kappa`
  - `signals(theta) -> Tensor`
  - `Simulator(cfg: ToyConfig, gen: torch.Generator)` with the attribute `B` and the methods
    `sample(theta, gen) -> x`, `log_lik(theta, x) -> Tensor`, `log_evidence(x, grid=None) -> float`,
    `posterior_draws(x, n_post, gen) -> (theta, log_p, w)`
  - `prior_draws(n, gen) -> theta`, `corner_draws(n, cfg, gen) -> theta`, `in_corner(theta, cfg) -> BoolTensor`
  - `kl_and_entropy(log_p, log_q, w) -> (kl, entropy)`
- Inputs: `theta`: float32 tensor (n, 3) or (..., 3) for `signals`, every entry in (0, 1), dimensionless; `x`:
  float32 tensor (dim_x,) for the posterior's methods, one window; `gen`: a torch.Generator; `grid`: three ints
  >= 1 or None for `cfg.grid`; `n_post`: int >= 1; `log_p`, `log_q`, `w`: arrays (n, S) with the rows of `w`
  summing to 1.
- Outputs: `signals`: (..., 5) in the dtype of theta (the posterior's methods cast theta and x up to float64);
  `Simulator.B`: float32 (dim_x, 5); `sample`: float32 (n, dim_x);
  `log_lik`: float64 (g,) nats, for theta (g, 3); `log_evidence`: log Z_grid(x), a float, nats;
  `posterior_draws`: theta_s float32 (n_post, 3) in (0, 1)^3, log p_hat(theta_s | x) float64 (n_post,) nats, w
  float64 (n_post,) summing to 1; `prior_draws`: float32 (n, 3) uniform on (0, 1)^3; `corner_draws`: float32
  (n, 3), theta_1 and theta_2 uniform on (kappa, 1), theta_3 uniform on (0, 1); `in_corner`: bool (n,);
  `kl_and_entropy`: two numpy float64 arrays (n,), nats. A theta outside (0, 1), a non-finite input, a wrong
  shape or a negative weight raises ValueError (the last added 2027-01-01 on the tester's finding F8). Every theta the block itself draws (prior, corner, posterior) is kept inside the
  open box: its float32 entries are clamped to [2^-24, 1 - 2^-24], since a cast can round a draw to 0 or 1.
  As built: `in_corner` refuses a theta outside (0, 1) like every other function (it is for true parameters,
  not for a flow's draws in the widened box) and compares in float64; `prior_draws` and `corner_draws` refuse
  n < 1; a theta that is neither float32 nor float64 is refused; `Simulator` keeps its `cfg` as an attribute.
  `posterior_draws` needs a `cfg.grid` of at most 2^24 cells (`torch.multinomial`).
- Parameters: `dim_x` = 16 [int >= 6]; `sigma` = 0.3 [> 0]; `grid` = (96, 96, 32) [ints >= 1]; `kappa` = 0.943
  [in (0, 1)].
- Library calls relied on: `torch.linalg.qr`, `torch.logsumexp`, `torch.softmax`, `torch.multinomial`,
  `torch.meshgrid`; numpy.
- Custom code: the grid posterior with its draws and weights. No library gives the posterior of this simulator;
  checked: `scipy.integrate.nquad` (the evidence of one window, no draws; it is the kind of reference oracle 7
  replaces by a finer grid).
- Identification codes: PT-TOY-SIG-01, PT-TOY-SIM-01, PT-TOY-POST-01, PT-TOY-ERR-01; and, added 2027-01-01 on
  the tester's finding F2 (D-364), PT-TOY-CFG-01 (the parameters and their defaults: `ToyConfig`) and
  PT-TOY-PRIOR-01 (the prior's draws, the corner and its draws: `prior_draws`, `corner_draws`, `in_corner`).
- Change scope: none (new files only). The mathematics is that of `rare_windows_check.py`, the script the
  numbers of sec. 4 were made with, unchanged; the posterior is evaluated in float64 where the script summed
  in float32.
  **Change scope of amendment 4 (D-364; old 5da3bfb).** Changes: `kl_and_entropy` raises ValueError for a
  negative weight; two marker comments are added (PT-TOY-CFG-01 in `ToyConfig`, PT-TOY-PRIOR-01 in
  `prior_draws`); docstrings; in the smoke test, two cases added to oracle 10: a negative weight is refused and
  a zero weight is accepted (wording corrected after the change audit, A6; D-365). Must not change: every
  output of every function of `toy.py` for inputs that were accepted before and still are (all weights >= 0);
  the random numbers drawn and their order; every other refusal. Reproducing setting: any call with weights
  >= 0 gives identical outputs.
- Test oracles (`hpc/posttrain/tests/test_smoke_toy.py`; about half a minute on one core):
  1. Analytic values: f(0, 0, 1/2) = (0, 0, 0, 0, 0) and f(1, 1, 1) = (6, 6, 0, 2, sin(12) cos(6)) evaluated at
     points 1e-6 inside the box, within 1e-3 (the points are not the vertices: g's slope is at most 18.95).
  2. B^T B = I_5 within 1e-6 (float32 storage).
  3. The simulator's moments at one fixed theta, 20,000 draws: every coordinate of the mean of x within
     5 sigma / sqrt(20000) of B f(theta); every coordinate's variance within 5 % of sigma^2 (five standard
     errors, sigma^2 sqrt(2 / 20000) each).
  4. The cell probabilities and the weights each sum to 1 within 1e-12; every draw lies in (0, 1)^3.
  5. Analytic limit: with sigma = 10^4 the posterior is the prior within the test's reach: | H_hat(x) | <= 3e-4
     and | KL_hat(x) | <= 3e-4 against the uniform density (log q = 0), for 8 windows and 256 draws (the noise of
     the draws, which falls as 1 / sigma: over 300 seeds the largest value was 9.8e-5 and the median 3.1e-5;
     the bound is three times the largest, D-361).
  6. Identities: KL_hat(x) = 0 exactly when log q = log p_hat; KL_hat(x) = - H_hat(x) when log q = 0, within
     1e-12.
  7. The grid's accuracy (D-361, D-362). d1 = log Z_grid(x) on (96, 96, 32) - log Z_grid(x) on (192, 192, 64),
     d2 = log Z_grid(x) on (192, 192, 64) - on (384, 384, 128). (a) The order, on five fixed windows without
     noise, x = B f(theta*) in float64, theta* = (0.97, 0.99, 0.8), (0.99, 0.95, 0.5), (0.95, 0.995, 0.9),
     (0.99, 0.99, 0.5), (0.98, 0.98, 0.9): the ratio d1 / d2 lies in [3.5, 5] (the midpoint rule is second
     order, ratio 4; observed 4.129, 4.141, 4.314, 4.349, 3.994, the same at every seed since B^T x = f(theta*)
     whatever B). Not on the worst random window: the ratio is 4 only once the cells are small, and for such a
     window they may not be (up to 8.46 seen). (b) The size, for 32 corner windows and 32 prior windows: the
     median of |d1| is at most 0.015 in the corner and 0.001 for prior windows (observed over 49 seeds at most
     0.0067 and 0.0003). (c) No drift: | mean d1 | <= 0.02 in the corner and <= 0.01 for prior windows (observed
     over 49 seeds at most 0.0147 and 0.0060). The largest |d1| is not bounded: 0.353 and 0.178 were seen in
     1,280 windows per group.
  8. Two estimators of one number: H_hat(x) from 4,096 draws against the grid's entropy
     - sum_c P_c(x) log(G P_c(x)), for 12 prior windows: their mean difference within 0.03 nats and every
     window's within 0.15 (observed over 4 seeds: -0.003 to 0.007, and at most 0.058; with 256 draws a single
     window differs by up to 0.17, which is the noise the errors of sec. 4 average over 240 windows).
  9. The corner: the share of 10^6 prior draws with `in_corner` within 5 standard errors (0.00029) of 0.003249;
     every row of `corner_draws` is in the corner.
  10. Contract and determinism: shapes and dtypes as above, every output finite; the same generator seed gives
     identical tensors; inputs are not modified; the refusals raise ValueError.
- Data flow: consumes nothing. Feeds Block 2's use in the reference test (sec. 7) and the reference tests of
  the later steps.
- Confirmed: put to the user 2026-12-31; the plan approved 2027-01-01 with no objection (D-358).
- Status: smoke-tested 2027-01-01 (14 of 14 checks, `test_smoke_toy.py`, rerun by the orchestrator at the gate after amendment 4; an implementer agent, `7ef8ea0` then `4898214`; not run: Python 3.9, older torch)

### Block 2: the toy's estimator

- Module: `hpc/posttrain/toy_net.py`
- Step: S1. Purpose: a small copy of the project's estimator (an encoder onto the unit sphere, a conditional
  flow, joint training with early stopping), trained in minutes on one core, so that the rules of steps S2 to S5
  can be measured against Block 1's exact posterior. Its interface is the one step S3's post-training will train
  through: `embed`, `log_q` on a stored embedding, `draw`, `flow_parameters`.
- Mathematics.
  - (PT-TOY-ENC-01) z = h(x) / | h(x) |_2 in R^{dim_z}; h is a multilayer perceptron dim_x -> hidden -> hidden
    -> dim_z with ReLU.
  - (PT-TOY-FLOW-01) For each fixed z, with t_j = (theta_j + pad) / (1 + 2 pad) and u_j = log t_j - log(1 - t_j)
    for j = 1, 2, 3: log q(theta | z) = log q_u(u | z) - sum_j [ log t_j + log(1 - t_j) ] - 3 log(1 + 2 pad),
    where q_u(. | z) is a neural spline flow on R^3 conditioned on z (`zuko.flows.NSF`). The support of q(. | z)
    is the widened box (-pad, 1 + pad)^3: a logit of the box itself starves its edges. The mass q(. | z) puts
    outside (0, 1)^3 is part of its error; draws are returned where they fall, never clipped.
  - (PT-TOY-FIT-02) Training minimises the mean over a batch of - log q(theta_i | h(x_i)) with Adam and gradient
    clipping. One epoch is floor(n / batch) batches; a batch is `batch` consecutive rows of a fresh permutation
    of the n training rows or, when `draw_batch` is given, the rows it returns. Before the first epoch and
    after each one the selection loss, the mean (weighted by `w_sel` when given) of - log q on the selection pairs, is computed; the state
    with the smallest selection loss is kept, and training stops after `patience` epochs without a decrease of
    more than 1e-6 below the loss that last reset that count, or after `epochs`. With `train_encoder` False only the flow's parameters are optimised and
    the embeddings of the training and selection rows are computed once.
    Divergence (amendment 5, D-365): when an embedding that `fit` computes (of a training batch or of the
    selection rows, `train_encoder` True) has a non-finite entry, or a batch's training loss is not finite,
    the training has diverged: `fit` loads the state of the smallest selection loss so far into the net, puts
    it in eval mode and raises RuntimeError naming the epoch. A selection loss that is NaN while the
    embeddings are finite still counts as no improvement. Before amendment 5 the flow-only stage went on and
    returned that state with `train_last` NaN (at worst the untrained net, silently), and the joint stage
    raised ValueError from `log_q` and left the net diverged. Revision 02 (D-366; the third tester's S2): v9
    and v10 kept revision 01 and recorded this as a rewrite; a training that diverges now ends differently,
    so it is a revision of the code.
  - (PT-TOY-HPD-01) For each fixed pair (theta_i, x_i): hpd_i = the share of n_draws draws theta' ~ q(. | z_i)
    with log q(theta' | z_i) >= log q(theta_i | z_i), by `npe_local.hpd_values`; an estimate, from n_draws
    draws, of HPD(theta_i; x_i) of sec. 2.
- Public API:
  - `NetConfig`, `FitConfig` (frozen dataclasses)
  - `ToyNet(cfg: NetConfig)` (a torch.nn.Module) with `embed(x) -> z`, `log_q(theta, z) -> Tensor`,
    `draw(z, n, seed) -> theta`, `flow_parameters()`, `encoder_parameters()`
  - `fit(net, theta, x, theta_sel, x_sel, cfg: FitConfig, gen, train_encoder, draw_batch=None, w_sel=None) -> dict`
  - `hpd(net, x, theta, n_draws, seed) -> ndarray`
- Inputs: `x`: float32 (n, dim_x); `theta`: float32 (n, 3) in the widened box for `log_q`, `fit` and `hpd`
  (the toy's own pairs lie in (0, 1)^3; oracle 4 passes `hpd` the flow's own draws); `z`: float32 (n, dim_z) for `log_q`, (dim_z,) for `draw`; `n`, `n_draws`: ints >= 1; `seed`:
  int; `gen`: torch.Generator (the permutations); `train_encoder`: bool; `draw_batch`: None or a callable
  `(gen) -> int64 torch tensor (batch,)` of training-row indices; `w_sel`: None or float (n_sel,) >= 0 with a positive
  sum.
- Outputs: `embed`: float32 (n, dim_z), every row of norm 1; `log_q`: float32 (n,) nats; `draw`: float32 (n, 3)
  in the widened box; `fit`: {"best_epoch": int, "epochs": int, "train_last": float, "sel_best": float}
  and the net left in its best state; `hpd`: numpy float64 (n,) in [0, 1]. A theta outside the widened box, a
  non-finite input, a wrong shape, or an x, theta or z that is not a float32 tensor raises ValueError naming
  the argument (the dtype added 2027-01-01, finding F5); so do an empty selection set, a batch < 1 or > n, a
  `w_sel` that is negative, non-finite or sums to 0, a `draw_batch` result that is not a torch int64 tensor
  (batch,) within 0 to n - 1 (a list, None and a numpy array included; before amendment 5 a list or None ended
  in AttributeError, the second tester's F4; as built, the test is that the result has no `shape` or no
  `dtype`, and an array keeps the refusal it had), and n or n_draws < 1. A training that diverges raises
  RuntimeError (PT-TOY-FIT-02). As built (amendment 5): an embedding of the selection rows that is not
  finite before any training (joint stage; it takes an overflowing x or a net given with non-finite weights)
  raises that RuntimeError naming epoch 0, where `log_q` raised ValueError before. In the flow-only stage the
  embeddings are computed once, and a non-finite one is still refused by `log_q` with ValueError, for a
  training row when that row is first drawn. A ValueError raised during training (an invalid hook result,
  such an embedding) leaves the net as trained so far: only a divergence loads the best state. A selection
  loss that is NaN in the last epoch run ends the training without an error: the best state is returned,
  and `best_epoch` says which it is (0: no epoch improved on the state given). As built: the net's submodules are `encoder` and `flow`, its config `cfg`;
  `hpd` evaluates the flow in passes of 32,768 draws (memory only; the pass size decides which random draws a
  row gets, not their distribution); a selection loss that is NaN counts as no improvement.
- Parameters: NetConfig: `dim_x` = 16, `dim_z` = 8, `hidden` = 128, `flow_hidden` = 128, `transforms` = 4,
  `bins` = 8 [each an int >= 1], `pad` = 0.02 [finite, > 0]. FitConfig: `batch` = 256 [int, 1 to n], `lr` =
  1e-3 [finite, > 0; the joint training; 3e-4 for a flow-only stage], `epochs` = 80 [int >= 1], `patience` = 8
  [int >= 1], `clip` = 5.0 [finite, > 0]. A field outside its range raises ValueError naming it: NetConfig in
  `ToyNet(cfg)`, FitConfig in `fit` (the ranges and the check added 2027-01-01 on the tester's finding F4: a
  negative `clip` had trained uphill without an error). A bool, or a tensor (0-dimensional included), given
  for a field, for `n` or for `n_draws` is refused as well: these take Python ints and floats (declared after
  the change audit, A1).
- Library calls relied on: `zuko.flows.NSF` (zuko 1.6.0, the pipeline's pin), `torch.optim.Adam`,
  `torch.nn.utils.clip_grad_norm_`, `torch.random.fork_rng`; `npe_local.hpd_values` (this repository, `hpc/`).
- Custom code: none beyond the change of variables (PT-TOY-FLOW-01) and the loop (PT-TOY-FIT-02); the pipeline's
  own `train_joint` was considered and needs the pipeline's batcher, shards and config, which a toy has not.
- Identification codes: PT-TOY-ENC-01, PT-TOY-FLOW-01, PT-TOY-FIT-02 (raised from 01 by amendment 5, D-366), PT-TOY-HPD-01; and, added 2027-01-01 on
  the tester's finding F2 (D-364), PT-TOY-NETCFG-01 (the sizes and the training's parameters with their
  defaults: `NetConfig`, `FitConfig`).
- Change scope: none (new files only). One difference from `rare_windows_check.py`, declared: that script
  clipped the flow's draws to [0, 1]^3 before computing HPD values; here they are not clipped (PT-TOY-FLOW-01).
  The errors KL_hat do not use those draws and are unaffected; the gaps of sec. 4 are re-measured by the
  reference test.
  **Change scope of amendment 4 (D-364; old 5da3bfb).** Changes: `ToyNet(cfg)` checks the ranges of NetConfig
  and `fit` those of FitConfig (ValueError naming the field; the ranges of "Parameters"); x, theta and z must
  be float32 torch tensors and n, n_draws ints >= 1 in `embed`, `log_q`, `draw`, `fit` and `hpd` (ValueError
  naming the argument); private helpers for these checks; `_edge_distances` takes the argument's name for its
  message; one marker comment (PT-TOY-NETCFG-01 in `NetConfig`); docstrings; in the smoke test, two checks
  added (the configs' refusals, the types' refusals) and the case epochs = 0 removed from the contract check.
  No longer accepted, declared: epochs < 1, patience < 1, clip <= 0 or not finite, lr <= 0 or not finite, a
  size < 1, a tensor that is not float32, a non-integer n or n_draws. Must not change: for every input still
  accepted, the outputs of `embed`, `log_q`, `draw`, `fit` (the trained parameters and the returned dict) and
  `hpd`, bit for bit on the same seeds; the random numbers drawn and their order; the refusals that existed.
  Reproducing setting: the default configs.
  Declared after the change audit of amendment 4 (D-365): a bool or a tensor (0-dimensional included)
  given for a config field, for `n` or for `n_draws` is no longer accepted either (A1); the wording of the
  refusals of `n`, `n_draws` and `batch` changed, their type and condition did not (A4).
  **Change scope of amendment 5 (D-365; old 430159c).** Changes: a `draw_batch` result that is not a torch
  tensor raises ValueError naming `draw_batch` (before: AttributeError for a list or None); a training that
  diverges raises RuntimeError with the best state loaded, as (PT-TOY-FIT-02) states (before: the flow-only
  stage returned with `train_last` NaN; the joint stage raised ValueError from `log_q` and left the net
  diverged); a non-finite embedding of the selection rows before training, joint stage, raises that
  RuntimeError naming epoch 0 (before: ValueError from `log_q`); the docstring of `fit`; in the smoke test,
  oracles 9 and 10 (three checks); the code is raised to PT-TOY-FIT-02, in its marker and where it is cited
  (added after the third final check, D-366). Must not change: for every call in
  which every embedding and every training loss is finite and the hook, if given, returns valid tensors: the
  trained parameters and the returned dict, bit for bit on the same seeds, and the random numbers drawn and
  their order; `embed`, `log_q`, `draw`, `hpd` and the checks of the configs, entirely; every refusal that
  exists, its type, condition and wording (a hook result that is a tensor or an array of a wrong dtype, shape
  or range included). Reproducing setting: the default configs on data that trains normally.
- Test oracles (`hpc/posttrain/tests/test_smoke_toy_net.py`; under two minutes on one core; inputs are synthetic
  tensors, Block 1 is not imported; the gradient clipping has no oracle of its own and was checked by reading):
  1. Every row of `embed(x)` has norm 1 within 1e-5.
  2. Normalisation: for an untrained net and 4 values of z, the midpoint sum of exp(log_q(theta | z)) over a
     64^3 grid of the widened box, times the cell volume, is within 0.01 of 1 (observed 1.0000 to 1.0004 for
     two untrained nets).
  3. The change of variables against an independent reference: log_q(theta | z) - log q_u(u | z) equals the log
     absolute determinant of d u / d theta computed by `torch.autograd.functional.jacobian`, within 1e-4, for 16
     points.
  4. Draws and density agree: for 2,000 synthetic windows x_i, z_i = embed(x_i) and one theta_i ~ q(. | z_i)
     each (`draw`), the values `hpd` returns are uniform: Kolmogorov-Smirnov p > 0.001 (`scipy.stats.kstest`; observed
     0.12 and 0.24 for two untrained nets); every draw lies in the widened box, and of 500,000 draws of an
     untrained net at least one lies outside (0, 1)^3 (observed 166 and 243: no clipping).
  5. Training: on synthetic pairs whose x carries theta, 3 epochs lower the selection loss below its value at
     epoch 0; the net returned has selection loss `sel_best` within 1e-6.
  6. The frozen encoder: after `fit(..., train_encoder=False)` every encoder parameter is bit-identical and at
     least one flow parameter has changed.
  7. The hook: `draw_batch` is called floor(n / batch) times per epoch, and a hook that returns only rows of a
     subset makes the training use no other training row (each row's index is encoded in its theta and a
     wrapper of `log_q` records the theta it is given).
  8. Contract and determinism: shapes, dtypes, finiteness; two runs with the same seeds on one thread are
     identical; inputs are not modified; `draw` and `hpd` leave torch's global generator as they found it.
  9. The hook's result (amendment 5): a `draw_batch` that returns a list, None, a numpy int64 array, a float
     tensor, an int64 tensor of another length, or a row outside 0 to n - 1 raises ValueError each.
  10. Divergence (amendment 5): with `lr` = 1e30, `fit` raises RuntimeError with `train_encoder` True and with
     False; afterwards every parameter of the net is finite and bit-identical to the state of the smallest
     selection loss reached before the divergence (the state before training, when it comes in the first
     epoch), and the net is in eval mode.
- Data flow: consumes nothing at import. In the reference test (sec. 7) it is trained on pairs made by Block 1,
  and its HPD values feed Block 3.
- Confirmed: put to the user 2026-12-31; the plan approved 2027-01-01 with no objection (D-358).
- Status: smoke-tested 2027-01-01 (17 of 17 checks, 1 skipped as not a discretisation, `test_smoke_toy_net.py`, rerun by the orchestrator after the code was raised to PT-TOY-FIT-02; an implementer agent, `ad5800f`, `c09d6dc`, then `998a760`; not run: Python 3.9, older torch and zuko)

### Block 3: the rule of need

- Module: `hpc/posttrain/need.py`
- Step: S2. Purpose: rule 3 of sec. 3 made exact, on arrays. Given the HPD values of held-out simulated rows
  near a node and of the other held-out rows, it says whether the flow is calibrated worse near the node than
  in the bulk, by how much, and whether the region is large enough to tell. It reads no file and no model; the
  block that computes its inputs on a bank is the next one (sec. 7).
- Mathematics. One node; M members; the node's aimed windows w = 1, ..., n_w (its windows the gate does not
  flag); held-out rows r = 0, ..., n_pool - 1 with donors d(r).
  - (PT-REGION-01) The region. For each member m and aimed window w, N_k(m, w) = the k eligible rows r with
    the smallest Euclidean distance | z_m(x_r) - z_m(x_w) |_2 in R^{d_z}. hits(r) = the number of pairs (m, w)
    with r in N_k(m, w). The region holds, for each donor with a row of hits >= 1, that donor's row with the most
    hits (ties: the smallest row index). One row per donor makes the region's HPD values independent of each
    other. "Near" is meant in the embeddings, never in theta.
  - (PT-GAP-01) The calibration gap. For a finite set S of n HPD values h_i in [0, 1] and levels a_1 < ... < a_L
    in (0, 1): c_S(a) = (1 / n) #{ i : h_i <= a } and g_S = (1 / L) sum_l | c_S(a_l) - a_l |. For a calibrated
    flow c_S(a) estimates a at every level, yet g_S is not near 0 for a small S: a calibrated set of n rows has
    a gap of about 0.05 at n = 30 and 0.02 at n = 200 by chance (sec. 4). That is why g_R is never compared
    with the bulk's gap directly.
    The grid. The 19 default levels are a convention: steps of 0.05 without 0 and 1, where every set has
    the right coverage trivially. As the grid gets finer g_S tends to the area between the coverage curve
    and the diagonal, the integral over a in (0, 1) of | c_S(a) - a |. `[run 2027-01-01, levels_check.py,
    Claude Science: 2,000 sets per case, 30 to 2,000 rows, calibrated or with an area of 0.05; then 300
    trials per case with 200 region rows and a bulk of 2,000]` the mean of the 19-level gap exceeds the mean
    of the exact area by at most 0.0029 (0.0525 against 0.0501 at 2,000 rows and an area of 0.05), and the
    verdicts with 19 and with 99 levels, on the same data and null draws, agree in 95.7 to 98.3 % of
    trials. The existing tools use other grids for their curves (51 levels in `sbitool/diagnostics.py`, 101
    in `ev_metrics.py`); `levels` is a parameter.
  - (PT-NULL-01) The null. R = the region's n_r values, B = the bulk's n_b values (one row per donor, no donor
    of the region), U = the n_r + n_b values together. For j = 1, ..., n_null: U_j = n_r values drawn from U
    uniformly without replacement, g_j = g_{U_j}. p = ( 1 + #{ j : g_j >= g_R } ) / ( 1 + n_null ). If the
    n_r + n_b values are exchangeable (the flow is calibrated near the node exactly as in the bulk), then for
    each fixed alpha in (0, 1): P(p <= alpha) <= alpha. One-sided: a region better calibrated than the bulk
    gives a large p. Gaps equal up to roundoff count as g_j >= g_R. The sets are drawn, never enumerated: when
    region and bulk admit no more than n_null distinct partitions (or either holds fewer than two values) the
    call is refused, since the null would be shorter than n_null and p would lose its "+ 1" (D-360).
  - (PT-NEED-02) Three sizes beside p: the excess e = g_R - median_j g_j, the region's gap beyond what a set of
    its size shows by chance; the sensitivity s = quantile_{0.95}(g_j) - median_j g_j, the excess at which one
    node's p reaches 0.05 (g_R at the null's 0.95 quantile), used as the noise margin of g_R; and the bound
    b = g_R + s - g_B, with g_B the bulk's own gap: how much larger than the bulk's the region's gap can be,
    its noise margin included. e is what to read for a node that is worse; b is what the verdict "as the bulk"
    uses. e is not an estimate of the difference of the true gaps: a miscalibrated region's gap does not carry
    the null's median in full, so e is too small for it (sec. 4, "two rules"; revision 02, D-364). The null's
    sets are drawn from region and bulk together: when the bulk is not much larger than the region they hold
    many region rows and e shrinks further (p is exact all the same); and a small bulk's own gap g_B has a
    chance level that makes b lenient. The caller keeps the bulk several times the region (D-363).
  - (PT-VERDICT-02) Over the J nodes with n_r >= n_min, q = the Benjamini-Hochberg adjustment of their p-values
    (plain; the nodes' regions may share rows, a positive dependence). For each node, the first that
    applies: n_r < n_min -> "too few to tell"; q < alpha -> "worse than the bulk"; b <= delta -> "as the bulk";
    otherwise -> "too few to tell" (not shown worse, and a gap larger than the bulk's by delta not excluded).
    What "as the bulk" states, measured (sec. 4, "What the verdict lets through"), depends on the bulk's
    size and on the number of nodes tested together: in a family q >= p, so fewer nodes are called worse,
    and the share of truly worse regions that get "as the bulk" rises from its value for one node towards
    that of b <= delta alone. A region whose true gap exceeds the bulk's by 1.4 delta (0.07) gets it in at
    most 5.1 % (one node) to 5.1 % (large family) of cases with a bulk of 2,000 rows, 11 % to 12 % with
    a bulk of 500 rows; one that exceeds it by exactly delta in up to 24 % to 28 %, and 31 % to 44 %
    [corrected 2027-01-01, D-365: v7 and v8 gave the 5 % without the bulk's size; corrected again, D-366:
    v9 and v10 gave one node's shares without saying so, and "up to a fifth" and "up to a third" at delta
    were too low]. delta is the threshold of the bound; it is not an
    equivalence test at delta. Revision 02 (D-364): revision
    01 used e + s <= delta, which passed a region worse by delta in about 40 % of cases.
    The smallest p the null can give is 1 / (1 + n_null). With one bad node at that p and the others large,
    q = J / (1 + n_null), and the node is found only when q < alpha: the call is refused when
    J >= alpha (1 + n_null), equality included (tested with a relative tolerance of 1e-12) (D-360).
- Public API:
  - `LEVELS`: the tuple (0.05, 0.10, ..., 0.95)
  - `NeedConfig` (frozen dataclass)
  - `region_rows(z_node, z_pool, donor, k, eligible=None) -> dict`
  - `calibration_gap(hpd, levels=LEVELS) -> float`
  - `null_test(hpd_region, hpd_bulk, n_null, rng, levels=LEVELS) -> (p, null)`
  - `node_need(hpd_region, hpd_bulk, cfg: NeedConfig, rng) -> dict`
  - `verdicts(needs, cfg: NeedConfig) -> list`
- Inputs: `z_node`: float array (M, n_w, d_z), n_w >= 1, the aimed windows in each member's embedding,
  dimensionless; `z_pool`: float array (M, n_pool, d_z), the held-out rows in each member's embedding; `donor`:
  int64 (n_pool,); `k`: int in [1, number of eligible rows]; `eligible`: bool (n_pool,) or None for all rows
  (the caller passes: held out, theta inside the box); `hpd`, `hpd_region`, `hpd_bulk`: float64 (n,), (n_r,),
  (n_b,) in [0, 1], one row per donor, no donor in both; `rng`: numpy.random.Generator; `needs`: a sequence of
  `node_need` outputs, one per node.
- Outputs: `region_rows`: {"rows": int64 (n_r,) ascending, of distinct donors; "hits": int64 (n_r,) >= 1;
  "radius": float64 (M, n_w), the distance from each aimed window to its k-th nearest eligible row;
  "n_candidates": int, the rows with hits >= 1 before the one-per-donor rule}. `calibration_gap`: g_S, a float
  in [0, 1]. `null_test`: p of (PT-NULL-01), a float in (0, 1], and the null's gaps g_j, float64 (n_null,).
  `node_need`: {"n_region", "n_bulk": ints; "gap_region", "gap_bulk": floats; "null_median",
  "null_q95", "excess", "sensitivity", "bound", "p": floats, or None for all six when n_region < n_min}. `verdicts`: the
  same dicts in the same order, each with "q" (float, or None where p is None) and "verdict" (one of the three
  strings). An empty or non-finite array, an HPD value outside [0, 1], mismatched shapes, a k out of range,
  levels not increasing in (0, 1), a `donor` that is not an integer array, an `eligible` that is not boolean,
  a `k` or `n_null` that is not an integer >= 1, a NeedConfig field outside its range (checked by `node_need`
  and `verdicts`), too few partitions for the null, or an n_null too small for J and alpha raises ValueError
  naming the argument. Rows at exactly equal distance at the k-th place are taken as scikit-learn returns
  them.
- Parameters (NeedConfig): `k` = 8 [1 to 100]; `levels` = LEVELS; `n_null` = 2000 [>= 199]; `alpha` = 0.05
  [in (0, 0.5]]; `delta` = 0.05 [in (0, 0.5); a node is "as the bulk" when its bound b is at most delta]; `n_min` = 30 [>= 10]. All are proposals (sec. 8, question 2).
- Library calls relied on: `sklearn.neighbors.NearestNeighbors(algorithm="brute", metric="euclidean")`
  (scikit-learn >= 1.3, `hpc/requirements.txt`); `scipy.stats.permutation_test(permutation_type="independent",
  alternative="greater", vectorized=True, random_state=rng)` (SciPy >= 1.10: it permutes the two samples
  together and returns p of (PT-NULL-01) and the null's gaps; checked here on SciPy 1.18.1);
  `npe_local.benjamini_hochberg` (this repository); numpy.
- Custom code: the gap (PT-GAP-01), three lines of numpy. Checked: `ev_metrics.coverage_curve` of the
  evaluation computes the same curve but importing it pulls in the pipeline's configuration; it is the
  independent reference of oracle 3 instead.
- Identification codes: PT-REGION-01, PT-GAP-01, PT-NULL-01, PT-NEED-02, PT-VERDICT-02 (the last two raised
  from 01 by D-364); and, added 2027-01-01 on the tester's finding F2, PT-NEED-CFG-01 (the parameters with
  their defaults, the levels and the three verdict strings: `NeedConfig`, `LEVELS`, `WORSE`, `AS_BULK`,
  `TOO_FEW`).
- Change scope: none (new files only).
  **Change scope of amendment 4 (D-364; old 5da3bfb).** Changes: `node_need` returns the new key "bound" =
  gap_region + sensitivity - gap_bulk (None with the other five when n_region < n_min); `verdicts` gives
  AS_BULK when bound <= delta, no longer when excess + sensitivity <= delta; the marker comments of the two
  functions are renamed to PT-NEED-02 and PT-VERDICT-02; one marker comment added (PT-NEED-CFG-01 in
  `NeedConfig`); docstrings and the comment of `delta`; in the smoke test, oracle 7 restated and oracle 11
  added. Must not change: `region_rows`, `calibration_gap`, `null_test` and the config check, entirely; in
  `node_need`, every other key's value and the random numbers drawn; in `verdicts`, q, the verdict WORSE, the
  verdict TOO_FEW of a node without p, and the refusal. Reproducing setting: for needs in which bound <= delta
  and excess + sensitivity <= delta agree, the verdicts are identical.
  Declared after the change audit of amendment 4 (D-365): in the smoke test, oracle 2 is computed through
  a helper, with the same value (A5); a record made before amendment 4, which has no "bound", is not accepted
  by `verdicts` when its q >= alpha: KeyError (A8). `verdicts` takes the records `node_need` returns in this
  revision.
- Test oracles (`hpc/posttrain/tests/test_smoke_need.py`; under two minutes on one core; simulated HPD values):
  1. Analytic: every HPD value 0.5 gives g = 5 / 19 within 1e-12 (the coverage is 0 below 0.5 and 1 from 0.5
     on).
  2. Analytic limit: HPD = u^(1 / 2.5), u uniform: the gap of 200,000 rows is within 0.005 of the population
     value (1 / 19) sum_l ( a_l - a_l^2.5 ) = 0.225015 (twice the spread seen at that size).
  3. Independent reference: `calibration_gap` equals the mean absolute deviation of
     `ev_metrics.coverage_curve(hpd, LEVELS)` from the levels within 1e-12 (skipped, with the reason, where the
     evaluation cannot be imported).
  4. Size: region and bulk both uniform, n_b = 1000, n_null = 199, 2,000 trials each at n_r = 30, 60, 200: the
     share of p <= 0.05 lies in [0.035, 0.065] (0.05 and three standard errors of 0.0049).
  5. Power: region HPD = u^(1 / 2.5), bulk uniform, n_r = 30, 300 trials: the share of p <= 0.05 is at least
     0.95 (sec. 4).
  6. `region_rows` against brute force (numpy argsort) on a random case, M = 2, n_w = 5, n_pool = 200, k = 4,
     donors of 3 rows each: the same rows, hits and n_candidates, the radii within 1e-6; no donor twice, each
     donor's row being its row with the most hits; an ineligible row is never returned.
  7. The verdicts on hand-made needs: n_r below n_min; a small p; a large p with b <= delta; a large p
     with b > delta (and e + s <= delta, so that the old rule would have passed it): the four expected strings;
     `node_need` returns b = g_R + s - g_B within 1e-15; the adjusted values of (0.001, 0.02, 0.04, 0.5) are (0.004, 0.04,
     0.0533..., 0.5) within 1e-12.
  8. Invariance: permuting the rows of a set leaves its gap unchanged within 1e-15; with n_null = 1999 and the
     same generator seed, p before and after permuting the rows of both sets differs by at most 0.05 (three
     times the Monte Carlo spread of the difference, 0.016 at p = 0.5).
  9. The refusals of the Outputs line, each raising ValueError.
  10. Contract and determinism: types and ranges as above; the same generator seed gives the same p; inputs are
     not modified.
  11. What "as the bulk" states (D-364), bulk uniform with 2,000 rows, n_null = 199, one node, 200 trials each:
     a region of 200 rows with HPD = u^(1 / b), b chosen for a population gap of 0.08, is called "as the bulk"
     in at most 5 % of trials (observed 1.5 %); a uniform region of 400 rows in at least 85 % (observed 93 %).
     This oracle does not tell the two rules apart at these sizes (the old rule gives 3 % and 93 %): oracle 7
     does, exactly.
- Data flow: consumes HPD values (in the reference test from Block 2; on a bank from the next block) and
  embeddings. Feeds the next block (the check on a bank and the tool's step) and step S4, which applies the
  same rule after the post-training.
- Confirmed: put to the user 2026-12-31; the plan approved 2027-01-01 with no objection (D-358).
- Status: smoke-tested 2027-01-01 (11 of 11 checks, 1 skipped as not a discretisation, `test_smoke_need.py`, rerun by the orchestrator at the gate after amendment 4; an implementer agent, `d39f877` then `bc1e27f`; not run: Python 3.9, SciPy 1.10, scikit-learn 1.3)

### Block 4: the reference test of steps S1 and S2 on the toy

- Module: `hpc/posttrain/tests/test_reference_toy.py`
- Step: S2 (it closes S1 as well). Purpose: Blocks 1 to 3 together at the toy's reference size, against the
  numbers of sec. 4. A slow test (about two minutes per seed on one core: 88 to 112 s), apart from the three
  smoke tests; written by the orchestrator once the first wave was merged.
- What it runs, per seed (seeds 0 and 1): Block 1's simulator; 20,000 training pairs and 4,000 selection pairs
  from the prior; Block 2's joint training (`train_encoder` True, the defaults); 240 corner windows and 240
  prior windows with 256 draws of their exact posteriors; the rule of need (Block 3, the defaults, one member)
  for two nodes, 60 corner windows and 60 prior windows, with a pool of 40,000 held-out pairs from the prior
  and a bulk of 2,000 pool rows outside the region.
- Public API: none (a test script: `python3 hpc/posttrain/tests/test_reference_toy.py`, exit 0 and a PASS
  table).
- Inputs: none. Outputs: the table of the measured values beside their bounds, printed.
- Parameters: `seeds` = (0, 1); the sizes above, in one config block at the top of the script.
- Library calls relied on: Blocks 1 to 3.
- Custom code: none.
- Identification codes: none of its own; it reports the codes of the blocks it exercises.
- Change scope: none (new file only).
  **Change scope of amendment 4 (D-364; old 5da3bfb).** Changes: oracle 4 tests the node's "bound" against
  0.05, no longer excess + sensitivity, and prints the sensitivity and the bulk's gap; the docstring cites the
  codes in force; comments of the bounds. Must not change: everything that is computed (sizes, seeds, the
  order of the random draws) and oracles 1, 2, 3 and 5: their measured values at seeds 0 and 1 are identical
  to those before.
  Found by the change audit of amendment 4 (A3): the printed line of oracle 4 had lost the null's median and
  the excess of the prior node, which the change scope did not declare.
  **Change scope of amendment 5 (D-365; old 430159c).** Changes: the printed line of oracle 4 shows again
  the null's median and the excess, next to the sensitivity, the bulk's gap and the bound. Must not change:
  everything that is computed, and every oracle's condition and measured value.
- Test oracles (each for every seed; observed = this test at seeds 0 to 3, with Blocks 1 to 3 as built, D-363):
  1. The estimator learned the bulk: the mean KL_hat over the prior windows is at most 0.60 nats (observed 0.28
     to 0.37).
  2. The corner is where it fails: the mean KL_hat over the corner windows minus that over the prior windows is
     at least 1.5 nats (observed 1.90 to 2.37; corner 2.21 to 2.74).
  3. The rule finds the corner node: p <= 0.005 and excess >= delta = 0.05 (observed p = 0.0005, the smallest
     2,000 draws allow; excess 0.086 to 0.156; region rows 187 to 227, gap 0.124 to 0.182, null median 0.027 to
     0.048); alone in its family (J = 1) its verdict is "worse than the bulk".
  4. The rule leaves a node of prior windows alone: its bound b = g_R + s - g_B <= 0.05 (observed 0.024,
     0.030, 0.025 and 0.040 at seeds 0 to 3, this test after amendment 4), p > 0.05 (observed 0.10 to 0.42), verdict "as the bulk" (region rows 471 to 480).
  5. The corner node's region is not the corner: between 0.3 and 0.8 of its rows have theta in the corner
     (observed 0.50 to 0.59), since nearness is in the embedding.
  The bound 0.08 of v1 on the corner node's excess was read off `rare_windows_check.py` (0.12 to 0.18), whose
  null drew from the bulk alone and whose draws were clipped; with the rule as built the excess is lower, and
  the bound is stated by its meaning. A bound that fails is an issue for the orchestrator, never a number to
  re-tune silently.
- Data flow: consumes Blocks 1, 2 and 3. Feeds nothing; steps S3 and S4 extend it with their own oracles.
- Confirmed: put to the user 2026-12-31; the plan approved 2027-01-01 with no objection (D-358).
- Status: smoke-tested 2027-01-01 (5 of 5 oracles at seeds 0 to 3 after amendment 4; at seeds 0 and 1 after amendment 5, with the same values; run by the orchestrator, who wrote it)

### Block 5: the register of the identification codes and its check

- Module: `specs/register_check.py`
- Step: S1 (scaffolding of the subproject; no theory). Purpose: `specs/REGISTER.md` holds every PT code with
  what it names, where it lives and a fingerprint of that region of the source; this script recomputes the
  fingerprints and compares source and register, so that a changed equation whose code was not raised is
  found by a test and not by a reader. Written by the orchestrator once Blocks 1 to 3 are merged; the rest
  of the repository is not registered (D-358).
- Definitions.
  - A code: `<AREA>-<OBJECT>-<NN>`, capitals, digits and hyphens, NN the two-digit revision from 01.
  - A region: one or more symbols of one file, named in the register's column "Where" as `file`, `symbol`[,
    `symbol` ...]. A symbol is a module-level function, class or assigned name (a constant), or `Class.method`,
    or `Class.NAME` for a name assigned in a class body (the last declared after the change audit, A2).
  - A definition: a function, a class or an assigned name that is a statement of a module (also inside an
    `if`, `try`, `with`, `for` or `while` at module level) or of a class body. What is inside a function is
    part of that function; an import is not a definition. A name assigned twice is two definitions.
  - A marker: a comment whose first token is a code (`# PT-GAP-01` or `# PT-GAP-01: ...`). Any other occurrence
    of a code in a source file is a citation.
  - (REG-FINGERPRINT-02) The fingerprint of a region: for each symbol in the order listed, its source lines
    (decorators included) with comments removed and docstrings cut out exactly (not as whole lines), every run
    of whitespace inside a line collapsed to one space, each line stripped and empty lines dropped; each kept
    line is then prefixed by four spaces per level of block nesting below the symbol's first line (the depth
    the tokenizer gives it, so that re-indenting a body consistently changes nothing, and moving a statement
    into or out of a loop or a branch does); the lines joined by newlines; the symbols' texts joined by a
    newline; the first 16 hexadecimal digits of the SHA-256 of the UTF-8 bytes. It is built from the source
    text, its tokens and line numbers alone, so that it does not depend on the Python version that computes it.
    Revision 02 (2027-01-01, D-364): revision 01 stripped every line, so a statement moved out of its loop
    kept the fingerprint, and it dropped the whole line of a docstring, code on that line included (the
    tester's findings F1 and F7).
    A stated limit (D-365; the second tester's F6): whitespace is collapsed inside string literals too, so
    a string constant that changes only in its inner spacing keeps the fingerprint. Left as it is: it is not
    a change of an equation.
  - (REG-CHECK-03) The check fails, naming the code and the file, when: a region's fingerprint differs from the
    register's; a code in force has no marker, or more than one, or its marker is not inside its region; a
    marker's code is not in force, or belongs to an area that the check does not scan; a citation names a code
    that is not in the register (in force or retired) or a revision other than the one in force; the history
    of a code does not run 01, 02, ... without a gap, in order, ending at the revision in force (or at the
    retired one); a retired code is still in force; two revisions of one code are in force; a row of the
    register cannot be read; a code of the register belongs to an area that the check does not scan; a
    definition of a scanned source file is neither in a region nor listed as not registered.
    Markers and citations: markers are looked for, as in revision 02, in the files scanned for the code's own
    area. Any other occurrence of a code of a scanned area is a citation, in whichever scanned file it
    stands; in a file that is not scanned for the code's area that holds at the head of a comment too. A
    comment that begins with a word of the form of a code whose area is not scanned at all is reported, so
    a comment must not begin with such a word for another reason (`# ISO-8859-15 ...`); elsewhere in a line
    such a word is not taken for a code. A scanned source file that cannot be parsed is a problem of its own:
    its definitions cannot be listed.
    Coverage: a definition is in a region when its lines lie within the lines of a symbol of a code in force
    in the same file; a class is also in a region when every definition of its body is (its header, that is
    its name, bases and decorators, is then in none: a stated limit). The rule holds for every scanned file
    except those in a folder named `tests` and those named `test_*.py`, which hold citations and no equation.
    Sec. 5 of the register ("Not registered") lists the definitions that deliberately have no code, each with
    its file, its name and the reason; a row there is a problem when its file is not a scanned source file,
    its definition does not exist, its definition is in a region, or its reason is empty.
    Stated limits of the coverage (D-366; the third tester's F2 to F5). An import is in no region, so a
    registered function that is handed another function under the same name by an import is not seen; nor
    is a statement of a module or of a class body that is neither a definition nor an import (an assignment
    to an attribute or an item, a call, a name bound by `for`, `with` or `:=`). The change audit reads these
    hunk by hunk; this check does not. A class listed in sec. 5 covers every definition of its body. A name
    assigned by unpacking, and a definition inside an `if` or `try` at module level, cannot be named as a
    symbol: they can be listed, or rewritten. A scanned file that is not UTF-8 ends `check` with
    UnicodeDecodeError, not with a problem in the list (the command still fails); the sources are pure
    ASCII by the cluster's rules.
    Revision 02 (D-364): revision 01 skipped a row of an area that is not scanned in silence. Revision 03
    (D-365; the second tester's F1 and F3): under revision 02 a helper or a constant that a registered
    function computes with could be in no region (`_checked_hpd`, `_checked_levels`, `_EDGE`: changing them
    gave no problem), a marker of an area that is not scanned was skipped, and each area's files were
    searched for that area's codes alone.
    What the register does not cover is stated in `specs/REGISTER.md`: code outside `hpc/posttrain/` that the
    blocks call (`npe_local.hpd_values`, `npe_local.benjamini_hochberg`) is guarded by the blocks' tests only.
- Public API:
  - `normalised(path, symbols) -> str` (the text a fingerprint is taken of)
  - `fingerprint(path, symbols) -> str`
  - `read_register(path) -> dict`
  - `check(root, register="specs/REGISTER.md", areas=None) -> list` (the problems found, empty when none)
  - command line: `python3 specs/register_check.py [--root DIR] [--register FILE] [--print]`; exit 0 when the
    list is empty, 1 otherwise; `--print` prints each region's fingerprint (to fill or renew the register).
- Inputs: `path`: a Python source file; `symbols`: a sequence of names; `root`: the repository's top folder;
  `areas`: None for the table at the top of the script, or {area: tuple of folders scanned for markers and
  citations}.
- Outputs: `fingerprint`: 16 lower-case hexadecimal characters; `read_register`: {"in_force": {code: {"names",
  "where": (file, symbols), "fingerprint", "since", "block"}}, "history": {stem: [revisions in file order]},
  "retired": [codes], "unregistered": [(file, definition, reason)], "unreadable": [rows]}; `normalised` and `fingerprint` raise FileNotFoundError or KeyError
  (the missing symbol); a pipe inside a cell of the register is written with a backslash before it; `check`: a list of strings, one per problem, each naming the code and the file. A
  missing file or symbol is a problem in the list, not an exception.
- Parameters: `AREAS` = {"PT": ("hpc/posttrain",), "REG": ("specs/register_check.py",)} (the folders or files
  scanned, per area); `DIGITS` = 16.
- Library calls relied on: the standard library only (`ast` for the symbols' line ranges and docstrings,
  `tokenize` for the comments, `hashlib`, `re`, `argparse`).
- Custom code: the whole script. Checked: no library keeps a register of equations; `ast.unparse` was
  considered for the normalisation and set aside because its output changes between Python versions.
- Identification codes: REG-FINGERPRINT-02, REG-CHECK-03 (the register registers its own check; both raised
  from 01 on the tester's findings, D-364; the check raised to 03 on the second tester's, D-365).
- Change scope: none (new files only: `specs/register_check.py`, `specs/test_register_check.py`,
  `specs/REGISTER.md`).
  **Change scope of amendment 4 (D-364; old 5da3bfb).** Changes: `normalised` prefixes each kept line with
  its block-nesting depth below the symbol's first line and cuts docstrings out exactly (REG-FINGERPRINT-02);
  `_find_symbol` also finds module-level assigned names; `check` reports a code whose area is not scanned
  (REG-CHECK-02); the helpers `_comment_columns` and `_docstring_lines` are replaced by `_scan_tokens` and
  `_docstring_cuts`, and `_assigns` is new; `specs/REGISTER.md` is renewed (every fingerprint; PT-NEED-02,
  PT-VERDICT-02, REG-FINGERPRINT-02, REG-CHECK-02; four new codes; five rewrites recorded); the smoke test is
  extended to the new rules. Must not change: `read_register`; every other problem the check reports, its
  condition and its wording; the command line; the fingerprint's other rules (comments and docstrings do not
  count, whitespace inside a line is collapsed, the first 16 digits of the SHA-256). Reproducing setting: on
  a tree whose register holds each version's own fingerprints, the old and the new `check` return the same
  problems.
  Declared after the change audit of amendment 4 (D-365): `_find_symbol` also resolves `Class.NAME`, a
  name assigned in a class body (A2).
  **Change scope of amendment 5 (D-365; old 430159c).** Changes: `check` reports a definition of a
  scanned source file that is in no region and not listed as not registered, a wrong row of sec. 5, a marker
  of an area that is not scanned, and a citation, in any scanned file, of any scanned area's code that is
  not in force (REG-CHECK-03); `read_register` also reads sec. 5 and returns "unregistered"; `_occurrences`
  takes the areas and returns the markers of areas that are not scanned as well; two helpers, `_definitions`
  (a file's definitions) and `_is_test_file`; `specs/REGISTER.md`: REG-CHECK-03, sec. 5, the regions of twelve PT codes and of
  REG-FINGERPRINT-02 extended to the helpers and constants they are changed with (their fingerprints
  renewed; no source line of `toy.py` or `need.py` changes), PT-TOY-FIT raised to revision 02 for Block 2's amendment 5
  (D-366; its region's fingerprint renewed); the smoke test extended. Must not change: `normalised` and `fingerprint` (the fingerprint
  of a given file and list of symbols is the same); every problem revision 02 reports, its condition and its
  wording, and the order of those problems in the list; the keys `read_register` returned; the command line.
  Reproducing setting: on a tree in which every definition is in a region or listed, with no marker of an
  area that is not scanned and no citation across areas, the old and the new `check` return the same list.
  Consequences, declared: a tree in which a code's file or symbol is missing, or a code was retired while
  its function stays, now also gets the problem of the definition left without a region.
  After the change audit of amendment 5 (D-366): the code of revision 02 for the markers and for the scan of
  the files (`_occurrences` and the loop over areas and files) is as it was at 430159c, and everything
  revision 03 adds runs after it, so that every problem of revision 02 is produced as before, in the same
  order and number, also with areas that hold the same files (the audit's A2, A4, A5: the first build
  matched markers across areas, which removed the problem "0 markers" of a code marked in another area's
  file). The new problems follow in this order: per file, the markers of areas that are not scanned and the
  citations of other scanned areas' codes (a new helper, `_foreign`); the rows of sec. 5; the definitions
  without a region. A row of sec. 1, 2 or 4 that does not begin with a code is unreadable whatever its first
  word (A1: the first build skipped one that began with "File"). A scanned source file that cannot be
  parsed is a new problem (A3). The region of REG-CHECK-03 holds `check`, `_occurrences` and
  `read_register` as before, the new `_definitions`, `_is_test_file` and `_foreign`, and eight names that
  existed in no region: `_source_files`, `_cells`, `_split`, `_area`, `AREAS`, `_CODE`, `_CODE_RE`, `_TICK_RE`.
  **Change scope of the settlement of amendment 5 (D-366; old 437b44d).** Changes, in `specs/register_check.py`:
  `_occurrences` is revision 02's again (one area; markers and citations of that area's codes); the loop of
  `check` over areas and files is revision 02's again, and also keeps the files of each area and those
  that could not be scanned; a new helper `_foreign` gives, per file, the occurrences of the codes of
  scanned areas the file is not scanned for (citations, also at the head of a comment) and the comments
  that begin with a code of an area that is not scanned; `check` reports both after the problems of
  revision 02 and before those of sec. 5 and of the coverage; `read_register` skips the header "Code" in
  sec. 1, 2 and 4 and the header "File" in sec. 5 only. Against 437b44d this means: a comment that begins
  with another scanned area's code, in a file not scanned for that area, is a citation and no longer a
  marker (so a second such marker is no longer "2 markers", a code marked only there has "0 markers", and
  the last revision of a retired code there gives no problem where 437b44d said "marked ... but not in
  force");
  a row of sec. 1, 2 or 4 that begins with "File" is unreadable; the problems about other areas' codes and
  about markers of areas not scanned come later in the list; with areas that hold the same files, the
  problems of revision 02 come per area, as under revision 02. In `specs/REGISTER.md`: REG-CHECK-03's
  region gains `_foreign` and its fingerprint is renewed; PT-TOY-FIT-02 in force with its history row, the
  sec. 3 row of the same change marked as corrected; the text on what is registered and the limits. In
  `hpc/posttrain/toy_net.py`, `tests/test_smoke_toy_net.py` and `tests/test_reference_toy.py`: the marker
  and the citations of PT-TOY-FIT-02, in one comment and three docstring lines. The register's smoke test
  is adapted and extended. Must not change: `normalised`, `fingerprint`, `_find_symbol`, `_definitions`,
  `_is_test_file`, the coverage rule with its problems and their wording, the reading of sec. 5 (except
  that a row there that begins with "Code" is no longer skipped: it is unreadable), the command line; the wording of every problem; everything `toy_net.py` computes and every fingerprint of a
  PT code (PT-TOY-FIT's region has the same fingerprint under its new revision). Reproducing setting: on a
  tree with one area, or whose files hold no code of an area they are not scanned for, with no row that
  begins with "File" or "Code" and no marker of an area that is not scanned, 437b44d and the new commit
  return the same list; with such a marker they return the same problems in another order (wording made
  exact after the audit of this change: its notes B1 to B3).
- Test oracles (`specs/test_register_check.py`; seconds; a small source tree and register built in a temporary
  folder):
  1. Known answer: the normalised text of a six-line function written in the test equals a string written by
     hand, and its fingerprint equals `hashlib.sha256` of that string, first 16 digits.
  2. A consistent tree and register give no problem.
  3. What must not change the fingerprint: a comment added or removed, the docstring reworded, a body
     re-indented consistently (8 spaces for 4), blank lines changed, a trailing space, the whole symbol moved
     one level deeper (into a class).
  4. What must change it, and be reported with the code's name: a constant, an operator, a renamed variable, a
     statement added, a statement moved out of its loop or branch by indentation alone, code on the same line
     as a docstring changed, in a registered symbol; a module-level constant's value; the value of a name
     assigned in a class body and registered as `Class.NAME`.
  5. Each failure of (REG-CHECK-03) is raised by its own minimal case and by no other: marker missing; marker
     twice; marker outside its region; marker of an unregistered code; marker of an area that is not scanned;
     citation of an unregistered code; citation of an old revision; citation, in one area's file, of an old
     revision of another scanned area's code, inside a line and at the head of a comment; a code marked only
     in another area's file (no marker, as under revision 02); history 01 then 03; history out of order; a
     retired code in force; an unreadable row, also one whose first word is "File"; a row of an area that is
     not scanned. Two areas that hold the same files give no problem twice and none new.
  6. Determinism and contract: two calls give the same list; the files are not modified; a missing file or
     symbol is reported, not raised.
  7. The repository itself: `python3 specs/register_check.py` exits 0 on this branch once the register is
     written; and on a copy of it, each of three changes is reported with the code whose region holds it:
     `_checked_hpd` squaring its values, `_checked_levels` halving its levels, `_EDGE` set to 2^-3 (the second
     tester's reproducer for F1).
  8. Coverage: a helper function, a module-level constant, a method or a class-level constant added to a
     scanned source file outside every region is reported, each by its name; it is no longer reported once
     it is listed in sec. 5, or once it is added to a code's region; a class whose every member is in a
     region is not reported; a file in a folder named `tests` or named `test_*.py` is not subject to the
     rule; a definition inside an `if` at module level is reported; a second definition of a registered
     name outside its region is reported, and listing the name does not hide it; a row of sec. 5 whose definition does not
     exist, or is in a region, or whose reason is empty, or whose file is not a scanned source file, is
     reported; a scanned source file that cannot be parsed is reported.
- Data flow: consumes the source files of Blocks 1 to 3 and `specs/REGISTER.md`. Feeds check 2 of every later
  block, the tester's regression suite and, from step S3 on, the start of every entry point that produces
  results.
- Confirmed: the user let the proposal stand with the plan's approval (D-358).
- Status: smoke-tested 2027-01-01 (9 of 9 checks, 1 skipped as not a discretisation, `test_register_check.py`, on Python 3.11 and 3.13, after the settlement of amendment 5; run by the orchestrator, who wrote it)

## 7. The plan

**First wave**, after the user's approval (the `scientific-coding` skill, "Fan-out"). The contract commit holds
the stubs of the three modules, their smoke-test skeletons and `hpc/posttrain/_ptpath.py` (it puts `hpc/` on
sys.path, as `hpc/pipeline/evaluation/_evalpath.py` does, so that `npe_local` is importable).

| Block | Its files | Written by |
|---|---|---|
| 1 | `hpc/posttrain/toy.py`, `hpc/posttrain/tests/test_smoke_toy.py` | an implementer agent |
| 2 | `hpc/posttrain/toy_net.py`, `hpc/posttrain/tests/test_smoke_toy_net.py` | an implementer agent |
| 3 | `hpc/posttrain/need.py`, `hpc/posttrain/tests/test_smoke_need.py` | an implementer agent |
| 4 | `hpc/posttrain/tests/test_reference_toy.py` | the orchestrator, after the merge |
| 5 | `specs/register_check.py`, `specs/test_register_check.py`, `specs/REGISTER.md` | the orchestrator, after the merge |

Then the final check by an independent tester agent. No change audit: the wave changes no existing file.
Nothing of it needs the bank, a GPU or real data; everything runs here.

**Next block, not specified yet: the check on a bank, and the tool's step.** For a project, its model bundle,
a bank and a set of nodes of one level: embed the bank's held-out rows with every member; `region_rows` per
node; sample q_bar on the region rows and take their HPD values (the evaluation's own calls, as
`sbitool/diagnostics.py` does for its `heldout` record); the bulk = that record's calibration rows (one per
donor, inside the box) whose donors are in no region; `node_need` and `verdicts`; one record with, per node,
the verdict, p, q, the excess, the sensitivity, the region's size and radii, and beside them the node's mean
T(x) and its number of flagged windows (the screen). It changes existing files of `sbitool/` (a step of the
layout Posteriors, its configuration keys, the sources list), so its entry carries a Change scope and it gets a
change audit. Before it is written: this branch takes in `sci/tool` as it is now (cb3dfdf, which holds the steps
of Posteriors on a set of nodes, D-350 and D-351), and the user says where the first real run happens
(sec. 8, point 5).

## 8. Questions for the user

Proposals the first wave rests on; each stands unless the user says otherwise. **2027-01-01: the user approved
the plan and objected to none (D-358); points 1 to 4 are in force. Point 5 is still to be answered.**

1. **One row per simulated network, and a permutation null** (Block 3). The alternative read and set aside:
   every row near the node, with whole networks resampled (the evaluation's donor bootstrap): more rows, but
   dependent ones, and a null that is no longer exact.
2. **The defaults**: k = 8 nearest rows per aimed window and member; the 19 levels 0.05 to 0.95; alpha = 0.05
   over the nodes (Benjamini-Hochberg); delta = 0.05, the excess that has to be excluded before a node is called "as the
   bulk" [corrected 2027-01-01, D-366: delta is the threshold of the bound b = g_R + s - g_B; the excess the
   verdict excludes at an error of about 5 % is about 1.4 delta, with a bulk of at least 2,000 rows: point 6]; n_min = 30; 2,000 null draws. With delta = 0.05 a calibrated region is called "as the bulk" only when
   its excess is below 0.004 at 60 rows, 0.018 at 120 and 0.027 at 200 (delta minus sec. 4's s): small nodes
   mostly end "too few to tell". k is the toy's value and is to be looked at again on the first bank.
   [corrected 2027-01-01, D-364: the criterion is now b = g_R + s - g_B <= delta; a region that is as the bulk
   is usually called so from about 200 rows (sec. 4, "two rules").]
3. **A node "too few to tell"** is aimed at in step S3 like a node "worse than the bulk", and reported as not
   verified. The other way: leave it out until a coarser level or a larger k gives a verdict.
4. **The identification codes' register**: `specs/REGISTER.md` and its check script do not exist in this
   repository. Proposal: start them on this branch for the PT codes only, with the contract commit; the rest of
   the repository is not touched.
   **2027-01-01 (D-370):** by the user's new directives every equation and block of the scripts is to
   carry an identification code, and the assignment is to start. The register stays one document; its
   extension to the existing code (about 140,000 lines on several branches) is made in blocks of their
   own, each of which changes no result and is audited as such. Order, branch and grain: to be settled
   with the user before any file is touched.
5. For the next block, no answer needed for the wave: on which project and bank the check runs first, and
   where (the projects on the cluster live on `sci/coarse`, which this branch does not contain).
   **Answered 2027-01-01 (D-368): it waits.** No block that needs it starts until the user says so. A
   standing requirement comes with it: the approach must be tested on real simulated data, and how it is
   tested must be defined first. Read here as the project's own bank of simulated networks, whose
   parameters are known, not the toy (a reading, to be confirmed). So the entry of the check on a real
   bank, and those of steps S3 to S5, each state how the step is tested on real simulated data and what
   counts as passing, agreed with the user before any code; the toy's reference test (Block 4) stays the
   unit-level oracle and is not the evidence for the approach.
6. **What delta means** (Block 3; raised by the final checks, D-366). With delta = 0.05 the verdict "as the
   bulk" excludes, with an error of about 5 %, an excess of about 0.07 of the region's calibration gap over
   the bulk's, when the bulk has at least 2,000 rows; an excess of exactly 0.05 is let through in up to
   28 % of cases (44 % with a bulk of 500 rows). Proposal: keep the rule and the default, read delta as the
   threshold of the bound, and fix delta and the smallest bulk with point 5, on the first bank's numbers.
   The other way: an equivalence test at delta (another rule, to be specified before the check on a bank).
   **Open (D-368):** the user asked what delta is before deciding.
   **Answered 2027-01-01 (D-370): keep unchanged for now.** The rule and delta = 0.05 stay, no smallest
   bulk is set; both are taken up again on the first bank's numbers.
7. **How far the register's check reaches** (Block 5; raised by the final checks, D-366). It now demands
   that every definition be registered or listed. Imports, and statements that are not definitions, stay
   outside it and are left to the change audit, which reads every hunk. Proposal: keep that limit. The
   other way: a further revision of the check that holds the imports in a region and refuses any other
   statement (its own block, with its own change audit).
   **Answered 2027-01-01 (D-368): keep.** The limit stands; no further revision of the check is planned.
