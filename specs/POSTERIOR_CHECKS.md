# POSTERIOR CHECKS -- a general tool on the posteriors of recorded windows

| Date | Change |
|---|---|
| 2026-12-14 | v3. Amendment 2, after the independent check of c0267b6 (`specs/test_reports/2026-12-14_1430_incremental.md`: PASS WITH ISSUES, no BLOCKER or MAJOR, three MINOR): (M1)'s comparison made explicit and fixed; `logdens_a` stores a_s; `ess_min` must be finite; the physical mean on a log axis stated. |
| 2026-12-14 | v2. Amendment 1, at the gate of blocks N1 (21ed155), N2 (163db7e), N3 (7c09d7e), N4 (d34b5a9), N5 (a572da6): the points the implementers left open are settled below; (X5) gets a tie band; the launcher specified. |
| 2026-12-14 | v1. Written before the code (D-285, the user: "Conditional correlations, cross-conditionals (the DUP posterior conditioned on a control reference), contraction per axis, member-by-member repeat. Let's implement this. It must be a general flexible tool agnostic of the specific dataset we use"; the comparison of two chosen nodes' marginals: the product posterior; median shift, overlap, P(A > B), 1-D Wasserstein; unit box and physical; nodes chosen by label). The plan and its six defaults approved by the user 2026-12-14 13:17. Branch `sci/coarse`. |

Coverage: this file is the specification of `hpc/pipeline/posterior_checks/`
and of its tests. It rests on `specs/LINDDUP_FIRST_LOOK.md` (the first
look's sampling, block L1, whose files it reads; sec. 7's hierarchy, whose
node enumeration and flags it reuses) and on the evaluation's modules.

## 1. Goal

Given a trained ensemble and the first look's posterior draws of every
recorded window of a bank, compute, for nodes the user names (a window, or
any node of the configured levels: region, well, group, ...):

1. the node's product posterior as weighted draws (block N1);
2. the comparison of two nodes' marginals, the contraction per axis, and
   both repeated member by member (block N2);
3. the conditional correlations of a node's posterior (block N3);
4. the cross-conditionals of a target node at reference points drawn from
   another node (block N4);
5. the figures (block N5).

Nothing names a data set: the levels are bank columns given in the
configuration, the axes come from the bank's sidecar through the first
look's json, the physical scale from the configuration.

## 2. Mathematics

### 2.1 Symbols

| Symbol | Meaning | Type, domain | Units |
|---|---|---|---|
| p | number of inferred axes | int | -- |
| u = (u_1..u_p) | a parameter vector in the unit box | (0, 1)^p | -- |
| t_k = lo_k + u_k (hi_k - lo_k) | axis k in the bank's coordinate (the first look's (E5)); lo_k, hi_k the bank's bounds | real | the bank's (linear or ln) |
| v_k | axis k's physical value: exp(t_k) on the configuration's `physical.log_axes`, t_k elsewhere ((E6)) | real | `physical.units` |
| i | a recorded window (a bank row of the first look), x_i its trace | -- | -- |
| M | number of ensemble members; m = 0..M-1 | int | -- |
| q_m(u \| x_i) | member m's posterior density of u given window i | density on (0, 1)^p | -- |
| n | a node: a window (`window:row=<bank row>`) or a node of a configured level (`<level>:<col>=<int>[;...]`, the labels of `look_common.hier_nodes`) | set of windows | -- |
| I_n | the USED windows of n: not contaminated and, when `exclude_flagged`, not flagged by the gate ((C1) of `specs/LINDDUP_WINDOW_TEST.md`) | set | -- |
| n_post | draws per window in the first look; draw j of every window came from member `draw_member[j]` | int | -- |
| c | an index into a node's pool of draws; o(c) its window, m(c) its member | int | -- |
| G, G_1 | grid sizes (`conditional.grid`; `*.grid_1d`); g_a = (a + 1/2) / G, a = 0..G-1 | int | -- |
| S | number of fixed points (`conditional.n_points`, `cross.n_ref`) | int | -- |

### 2.2 Densities

(D1) The ensemble's density, for each fixed window i:

    q_E(u | x_i) = (1/M) sum over m of q_m(u | x_i).

(D2) The product posterior of node n, for I_n non-empty (D-266; D-285 (3)),
up to a constant that does not depend on u:

    log pi_n(u) = sum over i in I_n of log q_E(u | x_i).

Reading: one parameter vector shared by the windows of n, the windows
conditionally independent given it, the prior uniform on the box; then the
posterior given all windows of n is proportional to the product of the
windows' posteriors. For a window, pi_n = q_E(. | x_i).

(D3) The same for member m alone: log pi_{n,m}(u) = sum over i in I_n of
log q_m(u | x_i).

`pc_model.log_q_members` and `pc_model.node_logdensity` compute these.

### 2.3 The product posterior as weighted draws (block N1)

(P1) The pool of node n: the first look's draws of its used windows,
N = |I_n| r M points, r draws per window and member (all, or the first r of
each member when the cap `max_pool` binds; sec. "Block N1"). A pool point
drawn for window o(c) is a draw of q_E(. | x_{o(c)}), so the pool is a
sample of the equal-weight mixture

    g_n(u) = (1/|I_n|) sum over i in I_n of q_E(u | x_i).

(P2) With T[c, i] = log q_E(u_c | x_i):

    J_n(c)     = sum over i in I_n of T[c, i]                 (= log pi_n(u_c))
    log g_n(c) = logsumexp over i in I_n of T[c, i] - log |I_n|
    log w_c    = J_n(c) - log g_n(c),   -inf when J_n(c) is not finite.

(P3) Normalised weights wbar_c = w_c / sum over c' of w_c'. For any function
h, sum over c of wbar_c h(u_c) estimates the expectation of h under pi_n
(self-normalised importance sampling: target pi_n, proposal g_n).

(P4) Effective number of draws (Kish): ESS_n = 1 / sum over c of wbar_c^2,
between 1 and N. For a window every weight is equal and ESS_n = N. The
product sharpens with |I_n|, so ESS_n falls as windows are added; a node
with ESS_n < `ess_min` is marked unreliable everywhere it appears.

(P5) Member by member: for the pool points with m(c) = m, the proposal is
g_{n,m}(u) = (1/|I_n|) sum over i of q_m(u | x_i) and the target pi_{n,m}:

    log w^m_c = sum_i L[m, c, i] - (logsumexp_i L[m, c, i] - log |I_n|),
    L[m, c, i] = log q_m(u_c | x_i),

with weights normalised over the points of member m, and ESS_{n,m}.

### 2.4 Marginals, contraction, comparison (block N2)

For a weighted sample {(u_c, wbar_c)} of a node (the mixture's (P3), or one
member's (P5)) and each axis k:

(M1) Weighted quantile Q_k(q): with the points sorted by u_{c,k} and W the
running sum of their weights, the first u_{c,k} with W >= q (the inverse of
the weighted empirical distribution function). The median is Q_k(0.5).

(M2) Contraction: kappa_k = 1 - Var_w(u_k) / (1/12), Var_w(u_k) = sum_c
wbar_c (u_{c,k} - mean_k)^2, mean_k = sum_c wbar_c u_{c,k}; 1/12 is the
variance of the uniform prior on (0, 1).

Reading: kappa_k near 0, the posterior is as wide as the prior on axis k
(the data do not inform it); near 1, much narrower. It can be negative (a
posterior piled at both edges). For a bank whose prior is only TREATED as
uniform on the box (a pooled bank, D-268) it is approximate.

For two nodes A and B and each axis k:

(M3) Shift of the medians: dmed_k = Q^A_k(0.5) - Q^B_k(0.5).

(M4) 1-D Wasserstein distance:

    W1_k = integral over (0, 1) of |F^A_k(u) - F^B_k(u)| du,

F the weighted empirical distribution functions; computed by
`scipy.stats.wasserstein_distance(u_A, u_B, w_A, w_B)`. In the units of the
coordinate it is computed in (unit box: between 0 and 1).

(M5) Overlap: OVL_k = sum over the `marginals.bins` equal bins of [0, 1] of
min(h^A_k[b], h^B_k[b]), h the weighted mass per bin (each summing to 1);
between 0 and 1.

(M6) Probability of superiority: P_k(A > B) = sum over a, b of wbar^A_a
wbar^B_b (1[u_{a,k} > u_{b,k}] + 1/2 1[u_{a,k} = u_{b,k}]).

(M7) Coordinates. dmed and W1 are also given in the bank's coordinate
(dmed_t = dmed (hi_k - lo_k), W1_t = W1 (hi_k - lo_k): exact, the map is
affine) and, when `physical` is set, in physical values: the medians are
mapped (v of the median is the median of v, the map being increasing) and
W1_v is `wasserstein_distance` on the mapped points. OVL (in its continuous
limit) and P(A > B) do not depend on the coordinate and are given once.

(M8) Member by member (`marginals.member_repeat`): (M1)-(M6) with each
member's weighted sample; per pair and axis, `sign_agree` = the number of
members whose dmed has the mixture's sign (a zero counts as agreeing), and
the least and greatest W1 over the members.

### 2.5 Conditional correlations (block N3)

After Goncalves et al. 2020 (eLife 9:e56261), Methods, "Identifying
conditional correlations" `[KB, read 2026-12-14]`: all other parameters
fixed at a posterior sample, the pair on an evenly spaced grid over the
prior range (theirs 50 x 50), the Pearson correlation of that slice,
averaged over posterior samples (theirs 500). Deviations here: defaults
30 x 30 and 100 (configurable); the grid is the cells' midpoints; for a
node of several windows the density is the product (D2).

(C1) Fixed points: theta^(s), s = 1..S, drawn from the node's product
posterior by `pc_common.reference_points(node, S, conditional.seed)`.

(C2) The slice of the pair (j, k), j < k, at fixed point s: for a, b in
0..G-1, u^(s,a,b) = theta^(s) with u_j = g_a and u_k = g_b;

    f_s[a, b] = exp(log pi_n(u^(s,a,b))) / sum over a', b' of the same,

a non-finite log density counting as mass 0.

(C3) Conditional correlation at s: with E_s[.] the expectation over the
grid under f_s,

    rho_s(j, k) = (E_s[g_a g_b] - E_s[g_a] E_s[g_b])
                  / sqrt(Var_s(g_a) Var_s(g_b)),

NaN when a variance is 0 (all the mass in one row or column) or no grid
point has a finite density.

(C4) rho_mean(j, k) = the mean of rho_s(j, k) over the s where it is finite
(their number rho_n; NaN when 0), rho_sd its standard deviation (ddof 1;
NaN for rho_n < 2). Symmetric; the diagonal is 1.

(C5) The ordinary (marginal) correlation, for comparison: the weighted
Pearson correlation of the node's pool under wbar ((P3)).

(C6) 1-D conditionals: for each axis k and fixed point s, c_{s,k}[a]
proportional to exp(log pi_n(theta^(s) with u_k = g_a)) on the G_1
midpoints, summing to 1; its mean mu_{s,k} and standard deviation
sd_{s,k}; `cond_sd_mean`_k = mean over s of sd_{s,k}; `marg_sd`_k =
sqrt(Var_w(u_k)) of (M2). A conditional much narrower than the marginal is
the mark of compensation between axes.

(C7) Member by member (`conditional.member_repeat`, default off: it
multiplies the cost by M): (C1)-(C4) with pi_{n,m} and member m's fixed
points (`reference_points(..., member=m)`).

Cost: S (p (p - 1) / 2 G^2 + p G_1) points, each evaluated under |I_n|
windows and M members.

### 2.6 Cross-conditionals (block N4)

For a pair (A, B) of the configuration: A the target, B the reference.

(X1) Fixed points theta^(s), s = 1..S, from B's product posterior:
`reference_points(node_B, cross.n_ref, cross.seed)`.

(X2) For each axis k and s, the 1-D conditionals of BOTH nodes at the same
fixed point, on the G_1 midpoints: c^A_{s,k} from pi_A, c^B_{s,k} from pi_B
(as (C6)). Like is compared with like: only the data differ.

(X3) Per (s, k): the means mu^A, mu^B and standard deviations; the shift
delta_{s,k} = mu^A_{s,k} - mu^B_{s,k}; and W1 between the two conditionals,
`wasserstein_distance(g, g, c^A_{s,k}, c^B_{s,k})`.

(X4) Over s: the mean and standard deviation (ddof 1) of delta_{s,k}, the
share of s with delta_{s,k} > 0, the mean of W1; the averaged curves
cbar^A_k[a] = mean over s of c^A_{s,k}[a], cbar^B_k likewise. A (s, k)
whose slice has no finite density in A or in B is left out and counted.

(X5) Support of the target at the reference points: a_s = log pi_A(theta^(s))
/ |I_A|, and e_s = sum over A's pool points c with J_A(c) / |I_A| <= a_s of
wbar^A_c: the share of A's own product-posterior mass that lies at a density
no higher than the reference point's. e_s near 0: the reference point is
where A has almost no mass, and the flow is asked to extrapolate; reported
per s, with its mean, minimum and the share of s with e_s < 0.01.

Reading of the result: delta_k says which way axis k alone has to move, from
B's setting, to fit A's data; with compensation several axes can each do it
alone, so it ranks "can explain it alone", not "which axis changed"
`[own reasoning]`.

## 3. Configuration: the checks file (`pc_common.load`)

| Key | Meaning | Default |
|---|---|---|
| `look_config` | absolute path of the first look's configuration (ensemble, bank, n_post, its out_root with `samples/`, batch_rows, the queue) | required |
| `out_root` | absolute path of this tool's outputs | required |
| `levels` | the levels, fine to coarse: [{`name`, `by`: bank columns}] (as `hier.levels`) | required |
| `nodes` | the node labels to prepare | required |
| `pairs` | [[A, B], ...], labels of `nodes`: compared in N2, and A's cross-conditionals at B's points in N4 | required (may be empty) |
| `exclude_flagged` | leave the gate's flagged windows out of every I_n | true |
| `eval_sim_npz` | the evaluation's samples file with the gate's rows; null = no flags (then `exclude_flagged` must be false) | null |
| `physical` | null, or {`log_axes`: [axis names whose bank coordinate is ln], `units`: {axis: unit}} | null |
| `ess_min` | below it a node is unreliable | 50 |
| `max_pool` | cap on a node's pool size N | 20000 |
| `max_points` | points per density call | 65536 |
| `marginals` | `bins` 50, `quantiles` [0.05, 0.5, 0.95], `member_repeat` true | |
| `conditional` | `grid` 30, `n_points` 100, `grid_1d` 200, `member_repeat` false, `seed` 0 | |
| `cross` | `grid_1d` 200, `n_ref` 100, `seed` 0 | |
| `jobs` | resources per kind (launcher) | optional |

Keys starting with `_` are comments. Unknown keys are refused.

## 4. Shared modules (orchestrator; implemented with this spec)

`posterior_checks/pc_common.py` (no torch): `load`, `parse_label`, `slug`,
`paths`, `node_paths`, `sha256`, `windows(cfg, ecfg_path)` (the look's
windows in bank order with `rows`, the bank columns, `contaminated`,
`flag`, `gate_p`, `used`, `draws`, `draw_member`, `z`, `levels`, `js`,
`shards`), `node_windows(W, label) -> (positions, used positions)`,
`axes(cfg, js)`, `to_bank`, `to_physical`, `grid`, `normalised`, `ess`,
`reference_points(node, S, seed, member=None)`, `read_node(cfg, label)`,
`NODE_KEYS`, `NODE_SCHEMA`, `PCRefuse`, `EXIT_ARGS` 2, `EXIT_REFUSE` 3, the
atomic writers.

`posterior_checks/pc_model.py` (torch): `context(cfg, cfg_path, ecfg_path,
W, ncpus)`, `log_q_members(models, x, U, batch, max_points) -> (M, n_pts,
n_w) float64`, `node_logdensity(models, x, U, batch, max_points,
member=None) -> (n_pts,) float64`.

`tests/pc_fixture.py`: the shared fixture (`fixture()`, `checks_config(dir,
nodes, pairs, **over)`, `WELL`, `GROUP`, `WINDOW`); tests
`tests/test_smoke_pc_common.py` (4 pass on 2026-12-14: configuration and
labels; windows, nodes and the gate; axes and maps; the densities against
`estimator.log_prob` pair by pair, max 1.1e-5 nats, against block L4's
terms and against the first look's stored densities).

Conventions of every block: argparse; exit 0 pass, 2 bad arguments, 3 a
refusal (`REFUSE: <why>` on stdout, nothing written); a pass line; outputs
written atomically, the json last; strict JSON (no NaN: null); CSVs with
`repr` floats, `nan` for NaN, `True` / `False`; pure ASCII, LF.

## 5. Blocks

Data flow: first look `samples/` -> N1 (`nodes/`) -> N2 (`marginals/`), N3
(`conditional/`), N4 (`cross/`) -> N5 (`figures/`).

### Block N1: `pc_nodes.py`, a node's product posterior as weighted draws (model)

- Module `posterior_checks/pc_nodes.py`; test `tests/test_smoke_pc_nodes.py`.
- Entry: `python3 pc_nodes.py --config <pipeline config> --eval-config <rec
  eval config> --checks <checks.json> (--node LABEL | --all) [--ncpus N]`;
  `main(argv=None) -> int`; `run(cfg_path, ecfg_path, checks_path, label,
  ncpus=None, log=print, ctx=None, W=None) -> dict` (one node; `ctx`, `W`
  reuse a loaded context). `--all` runs every label of `nodes`, loading the
  members once. LABEL must be one of the configuration's `nodes`.
- Pure functions (for the tests):
  `pool_index(used_pos, draw_member, M, max_pool) -> (pool_win (N,) int64
  index into used_pos, pool_draw (N,) int64, pool_member (N,) int64, r)`:
  r = the draws per window and member, all of them (n_post / M) when
  |I_n| n_post <= max_pool, else floor(max_pool / (|I_n| M)), the first r
  of each member in stored order; ValueError when r < 1. Order: window
  ascending, then draw index ascending.
  `weights(L, pool_member) -> dict` with `joint`, `log_g`, `logw` ((P2))
  and `joint_member`, `logw_member` ((P5)), each (N,) float64, from
  L (M, N, n_w) float64.
- Steps: `PC.load`, `PC.windows`, `PM.context`; `PC.node_windows`; refuse a
  node with I_n empty; the pool from the look's `draws`; L by
  `PM.log_q_members` on x of the used windows (in chunks of pool points if
  needed: only the sums of (P2), (P5) and the own terms have to be kept);
  the own-term check: T[c, o(c)] against the first look's `logq_draws` of
  that draw (read from the shards), largest |difference| over the pairs
  finite on both sides <= the look's `oracle_tol`, a pair finite on one
  side only refused (as block L4, amendment 2).
- Output `nodes/node_<slug>.npz`: `rows` (n_used,) int64 bank rows of I_n;
  `pool_win` (N,) int64 index into `rows`; `pool_draw`, `pool_member` (N,)
  int64; `pool_u` (N, p) float32; `joint`, `log_g`, `logw`, `joint_member`,
  `logw_member` (N,) float32; `ess_member` (M,) float32.
  `.json` (last): `schema` `"posterior_checks_node/1"`, `label`, `level`,
  `ensemble`, `bank`, `M`, `n_post`, `p`, `n_windows` (the node's windows
  in the look), `n_contaminated`, `n_flagged` (among the non-contaminated),
  `n_used`, `exclude_flagged`, `N`, `draws_per_window_member` r, `ess`,
  `ess_min`, `reliable` (ess >= ess_min), `ess_member`, `own_max_abs_nats`
  (null when no finite pair), `nonfinite_joint`, `axes` ({`names`,
  `bounds`, `log_axes` (names, or null), `units` (list or null)} from
  `PC.axes`), `shards` (the look's files read, sha256), `checks`,
  `config`, `eval_config`, `seconds`, `ncpus`.
- Pass line: `PC NODE OK: <label>: <n_used> window(s), N <N>, ESS <x>
  (<reliable|UNRELIABLE>), own-term max <y> nats, <s> s`.
- Test oracles (`pc_fixture`; nodes a window, a well, a group):
  - NN1 contract: keys, shapes, dtypes, json keys, pass line, exit codes,
    `--all`.
  - NN2 known answer (pure): L built from 1-D normal densities N(mu_i,
    sigma^2) for 3 "windows" and M = 1, pool drawn from them: the weighted
    mean and variance of the pool equal the closed form of the product of
    normals (mean of the mu_i, sigma^2 / 3) within Monte Carlo error; a
    one-window node has equal weights and ESS = N.
  - NN3 brute force: for a well, `joint`, `log_g`, `logw` recomputed by
    loops from `PM.log_q_members` agree (1e-4 nats); `joint_member`
    likewise.
  - NN4 against L1: for a window node `joint` equals the first look's
    `logq_draws` (the look's `oracle_tol`).
  - NN5 `pool_index`: the cap (r, order, equal counts per window and
    member), r < 1 refused.
  - NN6 flags: with the fixture's gate file and `exclude_flagged` true a
    flagged window is not in `rows`; a node all of whose windows are
    flagged or contaminated is refused.
  - NN7 determinism; refusals (a label not in `nodes`, a missing shard,
    the own-term check on a copied shard with one density moved by 0.01).
- Files: `posterior_checks/pc_nodes.py`, `tests/test_smoke_pc_nodes.py`.
- Status: implemented (21ed155): test_smoke_pc_nodes 8 pass.

### Block N2: `pc_marginals.py`, marginals, contraction, comparison (analysis)

- Module `posterior_checks/pc_marginals.py`; test
  `tests/test_smoke_pc_marginals.py`. numpy, scipy; no torch.
- Entry: `python3 pc_marginals.py --checks <checks.json>`; `main`,
  `run(checks_path, log=print) -> dict`. Reads every node file of `nodes`
  (`PC.read_node`); the axes from the node jsons (refuse when they differ
  between nodes).
- Pure functions: `wquantile(u, w, q)` (M1); `contraction(u, w)` (M2);
  `hist(u, w, bins)`; `w1(ua, wa, ub, wb)` (M4); `overlap(ha, hb)` (M5);
  `p_superior(ua, wa, ub, wb)` (M6, O((Na + Nb) log) by sorting, not the
  double sum); `node_stats(...)`, `pair_stats(...)`.
- Output `marginals/marginals_nodes.csv`, one row per node, set and axis
  (set: `member` -1 for the mixture, then 0..M-1 when `member_repeat`):
  `node`, `level`, `member`, `axis`, `n_used`, `N`, `ess`, `reliable`,
  `mean_u`, `var_u`, `contraction`, then `q<100q>_u` for each configured
  quantile (e.g. `q5_u`, `q50_u`, `q95_u`), the same `_t` (bank
  coordinate; omitted when the bounds are null) and `_v` with `unit`
  (only when `physical`).
- Output `marginals/marginals_pairs.csv`, one row per pair, set and axis:
  `a`, `b`, `member`, `axis`, `ess_a`, `ess_b`, `reliable` (both),
  `dmed_u`, `w1_u`, `overlap`, `p_a_gt_b`, `dmed_t`, `w1_t`, `dmed_v`,
  `w1_v`, `unit`, and on the mixture's rows `sign_agree`, `w1_u_member_min`,
  `w1_u_member_max` (M8; empty on member rows or without the repeat).
- Output `marginals/marginals_hist.npz`: `hist` (n_nodes, M + 1, p, bins)
  float32 (index 0 the mixture, 1 + m member m; NaN rows without the
  repeat), `edges` (bins + 1,), `median_u` (n_nodes, M + 1, p).
- Output `marginals/marginals.json` (last): `schema`
  `"posterior_checks_marginals/1"`, `nodes` (labels, the order of the
  arrays), `pairs`, `axes`, `M`, `bins`, `quantiles`, `member_repeat`,
  `ess_min`, `unreliable_nodes`, `node_files` (sha256), `checks`,
  `seconds`.
- Pass line: `PC MARGINALS OK: <n> node(s), <m> pair(s), <u> unreliable
  node(s), member repeat <on|off>`.
- Test oracles (node files written by the test in block N1's format --
  no torch):
  - NM1 contract.
  - NM2 known answers: equal weights, B = A shifted by 0.1: dmed 0.1, W1
    0.1 exactly; P(A > B) of two uniform samples on disjoint intervals 0
    or 1, of a sample against itself 0.5; contraction of a large uniform
    sample 0 within Monte Carlo error; importance weights that turn a
    uniform pool into a Beta(a, b): quantiles, variance and contraction
    equal scipy's Beta within Monte Carlo error.
  - NM3 reference: loops for (M1), (M5), (M6) (the double sum) agree
    (1e-12).
  - NM4 invariants: W1 symmetric, P(A > B) + P(B > A) = 1, overlap
    symmetric and 1 for identical samples, W1_t = W1_u (hi - lo); the
    physical median equals the mapped median.
  - NM5 member repeat: each member's rows use only its draws and
    `logw_member`; `sign_agree` and the W1 range from the member rows.
  - NM6 an unreliable node (ess < ess_min) is flagged on its rows and its
    pairs; determinism; refusals (a missing node file, axes that differ).
- Files: `posterior_checks/pc_marginals.py`,
  `tests/test_smoke_pc_marginals.py`.
- Status: implemented (163db7e): test_smoke_pc_marginals 6 pass.

### Block N3: `pc_conditional.py`, conditional correlations (model)

- Module `posterior_checks/pc_conditional.py`; test
  `tests/test_smoke_pc_conditional.py`.
- Entry: `python3 pc_conditional.py --config .. --eval-config .. --checks ..
  (--node LABEL | --all) [--ncpus N]`; `main`, `run(cfg_path, ecfg_path,
  checks_path, label, ncpus=None, log=print, ctx=None, W=None)`.
- Pure functions: `slice_correlation(logf (G, G), g) -> float` (C2)-(C3);
  `conditional_1d(logc (G1,), g) -> (mean, sd, masses)` (C6);
  `weighted_corr(u (N, p), w) -> (p, p)` (C5); `pair_points(theta (p,), j,
  k, g) -> (G*G, p)` (row a*G + b has u_j = g_a, u_k = g_b).
- Steps: the node file (`PC.read_node`), W, the context; the fixed points
  (C1); for each s the points of all pairs and of all 1-D conditionals,
  evaluated by `PM.node_logdensity` on x of the node's `rows` (in calls of
  at most `max_points`); (C3)-(C6); (C7) when asked. The run logs the
  number of density evaluations (points x windows x members) before
  starting.
- Output `conditional/cond_<slug>.npz`: `ref_idx` (S,) int64, `ref_u` (S,
  p) float64, `rho` (S, p, p) float32 (symmetric, diagonal 1, NaN where
  undefined), `rho_mean`, `rho_sd` (p, p) float32, `rho_n` (p, p) int64,
  `r_marginal` (p, p) float32, `cond_mean`, `cond_sd` (S, p) float32,
  `cond_sd_mean`, `marg_sd` (p,) float32, and with (C7) `rho_mean_member`
  (M, p, p), `rho_n_member` (M, p, p).
  `conditional/cond_<slug>.csv`: one row per pair j < k: `axis_j`,
  `axis_k`, `r_marginal`, `rho_mean`, `rho_sd`, `rho_n`.
  `.json` (last): `schema` `"posterior_checks_conditional/1"`, `label`,
  `S`, `grid`, `grid_1d`, `seed`, `member_repeat`, `p`, `n_used`, `M`,
  `evaluations`, `nan_slices`, `ess`, `reliable`, `axes`, `node_file`
  (sha256), `checks`, `seconds`, `ncpus`.
- Pass line: `PC CONDITIONAL OK: <label>: S <S>, <pairs> pair(s), grid
  <G>, <e> density evaluation(s), <k> undefined slice(s), <s> s`.
- Test oracles:
  - NC1 contract.
  - NC2 known answers (pure): `slice_correlation` on the log density of a
    bivariate normal with correlation rho, centred in the box and narrow
    (sd 0.08), G = 200: rho within 1e-3; independent axes 0; all the mass
    in one row NaN; `conditional_1d` on a normal: its mean and sd within
    1e-3; `weighted_corr` against `numpy.cov(..., aweights=)`.
  - NC3 brute force: for one node, one s and two pairs, the slice
    recomputed point by point with `PM.node_logdensity` and the reference
    formulas equals `rho[s, j, k]` (1e-5); the fixed points equal
    `PC.reference_points`.
  - NC4 invariants: `rho` symmetric with unit diagonal, |rho| <= 1,
    `rho_mean` the mean of the finite `rho[s]`, `rho_n` their count.
  - NC5 a well against its windows: for a window node the densities are
    q_E of that window (the node density equals the first look's stored
    density at a pool point).
  - NC6 member repeat on (C7): `rho_mean_member[m]` equals a run of the
    pure functions on pi_{n,m}; determinism; refusals (a missing node
    file, a label not in `nodes`).
- Files: `posterior_checks/pc_conditional.py`,
  `tests/test_smoke_pc_conditional.py`.
- Status: implemented (7c09d7e): test_smoke_pc_conditional 9 pass.

### Block N4: `pc_cross.py`, cross-conditionals (model)

- Module `posterior_checks/pc_cross.py`; test
  `tests/test_smoke_pc_cross.py`.
- Entry: `python3 pc_cross.py --config .. --eval-config .. --checks ..
  (--pair A B | --all) [--ncpus N]`; `main`, `run(cfg_path, ecfg_path,
  checks_path, a, b, ncpus=None, log=print, ctx=None, W=None)`. (A, B)
  must be one of the configuration's `pairs`, in that order.
- Pure functions: `conditional_1d(logc, g) -> (mean, sd, masses)` (its own
  copy: blocks do not import each other); `axis_points(theta (p,), k, g)
  -> (G1, p)`; `support(a_s, joint_over_n (N,), w (N,)) -> e_s` (X5);
  `summarise(...)` (X4).
- Steps: both node files, W, the context; (X1); for each s and k the G_1
  points, evaluated under A's used windows and under B's (`PM.
  node_logdensity`); (X3)-(X5).
- Output `cross/cross_<slugA>__vs__<slugB>.npz`: `ref_idx` (S,), `ref_u`
  (S, p), `mean_a`, `mean_b`, `sd_a`, `sd_b`, `delta`, `w1` (S, p)
  float32 (NaN where left out), `curve_a`, `curve_b` (p, G1) float32
  (X4's averages), `grid` (G1,), `support` (S,) float32, `logdens_a` (S,)
  float32 (a_s).
  `.csv`: one row per axis: `axis`, `n_s`, `delta_mean_u`, `delta_sd_u`,
  `share_positive`, `w1_mean_u`, `mean_a_u`, `mean_b_u` (the means over s
  of mu^A, mu^B), `delta_mean_t`, `mean_a_t`, `mean_b_t`, `mean_a_v`,
  `mean_b_v`, `unit` (v = to_physical of the `_t` value; when
  `physical`).
  `.json` (last): `schema` `"posterior_checks_cross/1"`, `a`, `b`, `S`,
  `grid_1d`, `seed`, `p`, `n_used_a`, `n_used_b`, `M`, `evaluations`,
  `left_out`, `support_mean`, `support_min`, `support_share_below_0.01`,
  `ess_a`, `ess_b`, `reliable`, `axes`, `node_files` (sha256), `checks`,
  `seconds`, `ncpus`.
- Pass line: `PC CROSS OK: <A> | <B>: S <S>, grid <G1>, support min <x>,
  <k> slice(s) left out, <s> s`.
- Test oracles:
  - NX1 contract.
  - NX2 known answers (pure): `conditional_1d` on normals; `support` on a
    hand case; identical log densities for A and B give delta 0 and W1 0.
  - NX3 brute force: for one pair, one s, one axis, the two conditionals
    recomputed point by point (`PM.node_logdensity`) equal `mean_a`,
    `mean_b`, `delta`, `w1` (1e-5); the fixed points equal
    `PC.reference_points(node_B, ...)`.
  - NX4 invariants: `delta` = `mean_a` - `mean_b`; the curves sum to 1;
    the CSV's means equal the arrays' nan-means; `support` in [0, 1].
  - NX5 the reference's own conditional: at B's fixed points B's support of
    itself (computed by the test with `support` on B's node) is not
    systematically 0; determinism; refusals (a pair not in `pairs`, the
    reversed pair, a missing node file).
- Files: `posterior_checks/pc_cross.py`, `tests/test_smoke_pc_cross.py`.
- Status: implemented (d34b5a9, amendment 1): test_smoke_pc_cross 8 pass.

### Block N5: `pc_figures.py`, the figures (plotting)

- Module `posterior_checks/pc_figures.py`; test
  `tests/test_smoke_pc_figures.py`. matplotlib (Agg), numpy; no torch;
  computes nothing scientific: every number drawn is read from the files of
  N2-N4.
- Entry: `python3 pc_figures.py --checks <checks.json>`; `main`,
  `run(checks_path, log=print)`. A check whose files are absent is skipped
  and named in the log (the marginals' files are required).
- Figures (PNG, dpi 150, under `figures/`):
  - `marginals_<slugA>__vs__<slugB>.png`, one per pair: a grid of p panels,
    one per axis; the two mixtures' histograms as step lines (A and B in
    two colours that differ in lightness, a legend naming the labels), a
    vertical line at each median; the panel title `<axis>: W1 <x>, P(A>B)
    <y>`; the x axis the unit box (0 to 1); a visible "unreliable (ESS
    <x>)" note on the figure when either node is unreliable. With the
    member repeat, each member's histogram as a thin, light line of its
    node's colour behind.
  - `contraction.png`: one panel per node (at most 12 per file, then
    `contraction_2.png`, ...): bars of the mixture's contraction per axis,
    the members' values as dots; y from min(0, the least value) to 1.
  - `conditional_<slug>.png`, one per node with N3's files: two heat maps
    side by side on one diverging colour scale from -1 to 1 with a colour
    bar (`r_marginal`, `rho_mean`; NaN cells grey), the axes' names as
    ticks; a third panel with `marg_sd` and `cond_sd_mean` per axis as
    paired bars.
  - `cross_<slugA>__vs__<slugB>.png`, one per pair with N4's files: p
    panels, `curve_a` and `curve_b` against `grid`; the panel title
    `<axis>: delta <mean> +- <sd>`; the figure title with the support's
    mean and minimum.
- Output `figures/figures.json`: `schema` `"posterior_checks_figures/1"`,
  `figures` (name, sha256), `skipped` (what and why), `checks`.
- Pass line: `PC FIGURES OK: <n> figure(s), <k> skipped`.
- Legibility rules: every axis labelled; a legend or direct labels on
  every panel with two series; text at least 7 pt at the saved size; no
  title or label cut by the figure's edge (`constrained_layout`); colours
  distinguishable without relying on hue alone.
- Test oracles (inputs written by the test in the formats of N2-N4):
  - NF1 contract: the file names, non-empty valid PNGs (PIL opens them),
    the json, the pass line.
  - NF2 what is drawn: the functions that build each figure return the
    matplotlib Figure; the test reads back the plotted lines' data and
    checks them against the input arrays (a histogram's step values, a
    median's x, a curve's y, the heat map's array, the bars' heights).
  - NF3 skipping: without N3's or N4's files those figures are skipped and
    named; without the marginals' files a refusal.
  - NF4 the unreliable note appears exactly when a node is unreliable;
    determinism of the names and of the drawn data.
- Files: `posterior_checks/pc_figures.py`, `tests/test_smoke_pc_figures.py`.
- Status: implemented (a572da6): test_smoke_pc_figures 9 pass.

### The launcher: `submit_checks.py` (orchestrator)

`python3 submit_checks.py --config .. --eval-config .. --checks ..
(--list-nodes | [--dry-run] [--force] [--skip-conditional] [--skip-cross])`.
`--list-nodes` reads the first look's shards only and prints every label
(per level, with windows, contaminated, flagged, used; then the windows),
ending `PC LIST OK: <n> label(s)`. Otherwise, through the evaluation's
`jobs/eval_run.pbs`: `pc_n<kkk>` per node (N1); `pc_marg` (N2) `afterok` on
them all; `pc_c<kkk>` per node (N3) after its node's job; `pc_x<kkk>` per
pair (N4) after its two nodes' jobs; `pc_fig` (N5) after everything; the
resources of the configuration's `jobs` (kinds nodes, marginals,
conditional, cross, figures: all five required), the first look's queue.
The run prints, per node, its used windows and the density evaluations of
its conditional correlations. Refuses: `jobs` lacking a kind; the look's
shards made with another ensemble or bank; a node with no used window; a
node file that already exists (unless `--force`). `--dry-run` writes
nothing (`PC DRY RUN: <n> job(s) would be submitted; nothing written`); a
submission ends `PC SUBMIT OK: <n> job(s) submitted` and writes
`jobs/submitted.json`. Test `tests/test_smoke_pc_submit.py` (4 checks).

### Amendment 2 (2026-12-14, after the independent check; D-287 [orchestrator])

- S1, S5, (M1): "the first u with W >= q" is taken with an absolute
  tolerance of 1e-10 on the running sum W (`pc_marginals.QUANTILE_TOL`), so
  that N equal weights give the order statistic ceil(q N) exactly. Before,
  the rounding of the running sum could return the next order statistic
  (on the fixture, 140 quantile cells, among them the member medians of the
  window nodes).
- S2: `logdens_a` in N4's npz is a_s = log pi_A(theta^(s)) / |I_A|, as
  (X5) defines it (the code stored log pi_A; the support was right).
- S3: `ess_min` must be finite (a NaN marked every node unreliable).
- S4: in N4's CSV, `mean_a_v` and `mean_b_v` are to_physical of the `_t`
  mean: on a log axis the exponential of the mean of ln, a geometric mean,
  not the mean of the physical values.
- Not independently re-checked: these three fixes (the blocks' suites and
  the tester's failing tests' reproducers were rerun by the orchestrator).

### Amendment 1 (2026-12-14, at the gate; D-287 [orchestrator])

- (X5), changed: e_s counts the pool points with J_A(c) / |I_A| <= a_s +
  1e-5 (1 + |a_s|) (`pc_cross.SUPPORT_TIE`). When B's windows contain A's,
  a reference point can be one of A's own pool points; the stored joint is
  float32 and batching moves a density by about 1e-6 nats, so the plain
  `<=` went either way and moved e_s by that point's weight. With the band
  the point always counts itself.
- N1: refuses a node none of whose pool points has a finite product
  density; a member without a finite weight has `ess_member` NaN (null in
  the json). `--all` stops at the first refused node. The pool points are
  evaluated in chunks so that the (M, points, n_w) float64 array stays
  under 1 GiB (`pc_nodes.L_BYTES_MAX`; results identical with or without).
- N2: `ess` is block N1's stored value; `reliable` on a node's rows is the
  node's ESS >= `ess_min` (the configuration's), on a member's rows also
  that member's ESS, on a pair's rows both sides; `sign_agree` counts a
  member with dmed_m dmed_mix >= 0; a set with no point or no finite weight
  is refused. The pairs CSV always has the `_t`, `_v`, `unit` columns (nan
  or empty when not available); the nodes CSV omits them.
  `median_u` and `edges` are float64. Quantile columns are named
  `q<%g of 100 q>_<coordinate>`.
- N3: `cond_sd_mean` is over the s with a finite sd; the diagonal of
  `rho_n` is S and of `rho_sd` 0; `nan_slices` counts the mixture's
  undefined slices; `evaluations` adds M S (pairs) G^2 n_used with the
  member repeat (no 1-D conditionals per member); `rho` and `r_marginal`
  are clipped to [-1, 1]; an axis constant over the points of positive
  weight has NaN in `r_marginal`. Refuses a stale node file (its `rows` are
  not the label's used windows now) and a node json whose M or p differ.
- N4: a left-out (s, k) is NaN in every per-(s, k) array; the CSV omits
  the `_t` columns when the bounds are null and has `_v`, `unit` only with
  `physical`; `evaluations` = (S p G1 + S) |I_A| M + S p G1 |I_B| M;
  refuses a stale node file, M or axes that differ, `--all` without pairs.
- N5: an N3 or N4 output with a file missing is skipped and named; present
  but malformed is refused; every configured node and pair must be in the
  marginals' files. The unreliable note is also put on a node's
  conditional figure and contraction panel.
- The blocks' CSV cells and strict JSON follow the first look's writer
  (`look_vectors`), imported (N2) or copied (N4).

## 6. Tests

`REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 hpc/pipeline/tests/
test_smoke_pc_<block>.py`. Blocks N1, N3, N4 use `pc_fixture` (torch, sbi;
the first look's sampling runs once into PC_FIXTURE). Blocks N2 and N5 write
their inputs themselves and need neither.
