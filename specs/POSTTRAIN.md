# POSTTRAIN -- the flow retrained for chosen nodes: specification

| Date | Change |
|---|---|
| 2026-12-31 | v0. The frame only: what the user decided (D-352, D-353, D-354), the notation, the rules agreed so far, the plan's five steps, the toy's numbers. No block is specified yet and nothing here is code. |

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

Open, to be settled in the blocks' entries with the user: lambda and k (their defaults and how they are chosen);
which held-out pairs are "near a node", per member and for the ensemble; the estimator of the noise (the pairs of
one simulated network are not independent); the rule that calls for new simulations (calibration cannot: rule 3's
difference can vanish while the error is still large `[toy]`; candidate: the score on the region's training pairs
against its held-out ones, not tested yet); the region's rule in step S5; where the first real run happens
(`linddupn` and `dup15div35` live on `sci/coarse`, which this branch does not contain).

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

## 5. Blocks

None yet. The first to be specified: step S1 (the toy in the repository, as the tests' reference) and step S2
(the check).
