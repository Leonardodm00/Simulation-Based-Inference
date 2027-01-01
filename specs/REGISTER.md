# Register of identification codes -- Simulation-Based-Inference

Every equation and every implementation of an algorithm registered here has an identification code
(`scientific-coding`, section 12). This file is the only place where the codes and their history are kept. It is
updated in the commit that changes the code it describes. Rows are appended, never edited or deleted.

Format of a code: `<AREA>-<OBJECT>-<NN>` (capitals, digits and hyphens; `<NN>` is the revision, two digits, from
`01`). In the source a code is marked once, by a comment that starts with it, inside its region; any other
occurrence is a citation. A pipe inside a cell of these tables is written with a backslash before it.

**What is registered.** Inside the scanned files, every definition (function, class, method, assigned name)
is in a region or in section 5 (REG-CHECK-03). Imports, and statements that are not definitions, are in no
region: the limits are stated at the end of section 5. The register was started on 2027-01-01 for the post-training subproject only (D-358):
the rest of the repository has no codes and is not checked. Two functions outside the scanned folder that
the blocks call, `npe_local.hpd_values` and `npe_local.benjamini_hochberg` (`hpc/npe_local.py`), are therefore
not covered: they are guarded by the blocks' tests (an independent reference for each), and registering them
would mean changing an existing file.

Areas:

| Area | What it covers | Scanned |
|---|---|---|
| PT | the post-training aimed at chosen nodes (`specs/POSTTRAIN.md`): the toy, the rule of need, and what follows | `hpc/posttrain/` |
| REG | the check of this register | `specs/register_check.py` |

Adopted at commit: 34eaa90b (the merge of Blocks 1 to 3), 2027-01-01. Codes at revision `01` describe the code as
it was at the commit named in their row.

## 1. Codes in force

One row per code, at its current revision. The check (`python3 specs/register_check.py`; `--print` prints the
fingerprints) compares this table with the source.

| Code | Names | Statement | Where | Fingerprint | Since | Block |
|---|---|---|---|---|---|---|
| PT-TOY-CFG-01 | the toy's parameters and their defaults | dim_x = 16, sigma = 0.3, grid = (96, 96, 32), kappa = 0.943; `specs/POSTTRAIN.md`, Block 1, Parameters | `hpc/posttrain/toy.py`, `ToyConfig`, `_check_count`, `_check_grid`, `_check_cfg` | a1f6bb18ccf0f16c | 2027-01-01, 8b068417 | 1 |
| PT-TOY-PRIOR-01 | the prior's draws, the corner and its draws | pi uniform on (0, 1)^3; C = {theta : theta_1 > kappa and theta_2 > kappa}; draws kept inside the open box; `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `prior_draws`, `corner_draws`, `in_corner`, `_EDGE` | d779dc99aeeb9e5e | 2027-01-01, 8b068417 | 1 |
| PT-TOY-SIG-01 | the toy's signals f(theta) | f(theta) = (a, b, 1.5 sin(a - b), 2 c cos(pi (a + b) / 6), sin(2 a) cos(b)), a = g(theta_1), b = g(theta_2), c = 2 theta_3 - 1, g(u) = 6 (exp(3 u) - 1) / (exp(3) - 1); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `signals`, `_g`, `_check_theta` | cf96045441f17a34 | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-SIM-01 | the toy's simulator | x \| theta = B f(theta) + sigma eps, eps ~ N(0, I_D); B the first five columns of the Q factor of a D x D standard normal matrix; `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `Simulator.__init__`, `Simulator.sample` | 5a666a957d78ce02 | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-POST-01 | the toy's exact posterior on the midpoint grid: cell probabilities, log Z_grid, weighted draws | l(theta; x) = - \| B^T x - f(theta) \|^2 / (2 sigma^2); P_c(x) = softmax_c l(theta_c; x); log Z_grid(x) = logsumexp_c l(theta_c; x) - log G; draws uniform in a cell c ~ P(x) with weights proportional to exp(l(theta_s; x) - l(theta_c; x)); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `Simulator.posterior_draws`, `Simulator.log_lik`, `Simulator.log_evidence`, `Simulator._log_lik_of`, `Simulator._cells_log_lik`, `Simulator._signals_by_chunk`, `Simulator._project`, `_to_open_box`, `_CHUNK_CELLS` | c39117eab572ceb4 | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-ERR-01 | the errors against the exact posterior | KL_hat(x) = sum_s w_s (log p_hat(theta_s \| x) - log q(theta_s \| x)); H_hat(x) = - sum_s w_s log p_hat(theta_s \| x); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `kl_and_entropy`, `_W_SUM_TOL` | 98bb17d81e464403 | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-NETCFG-01 | the toy estimator's sizes and training parameters, with their defaults | NetConfig and FitConfig; `specs/POSTTRAIN.md`, Block 2, Parameters | `hpc/posttrain/toy_net.py`, `NetConfig`, `FitConfig`, `_check_int`, `_check_positive`, `_check_net_config`, `_check_fit_config` | 2a9938630104fb9c | 2027-01-01, 8b068417 | 2 |
| PT-TOY-ENC-01 | the toy's encoder onto the unit sphere | z = h(x) / \| h(x) \|_2, h a multilayer perceptron dim_x -> hidden -> hidden -> dim_z with ReLU; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `ToyNet.embed`, `ToyNet.__init__`, `ToyNet.encoder_parameters`, `_check_float32`, `_check_matrix`, `_check_pairs` | 834801f5ef07d637 | 2027-01-01, ad5800f9 | 2 |
| PT-TOY-FLOW-01 | the flow's density on the widened box, and its draws | log q(theta \| z) = log q_u(u \| z) - sum_j [log t_j + log(1 - t_j)] - 3 log(1 + 2 pad), t_j = (theta_j + pad) / (1 + 2 pad), u_j = log t_j - log(1 - t_j); draws never clipped; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `ToyNet.log_q`, `ToyNet.draw`, `ToyNet._sample`, `ToyNet._edge_distances`, `ToyNet.flow_parameters` | 06b835c1e074cf3d | 2027-01-01, ad5800f9 | 2 |
| PT-TOY-FIT-02 | the training loop with early stopping and the batch hook | minimise the batch mean of - log q(theta_i \| h(x_i)); floor(n / batch) batches per epoch; the state of the smallest selection loss kept; stop after `patience` epochs without a decrease of more than 1e-6; a training that diverges raises with the best state loaded; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `fit`, `_epoch_batches`, `_check_weights` | 67f2005be39c86b2 | 2027-01-01, 998a7604 | 2 |
| PT-TOY-HPD-01 | HPD values of the true parameters from the flow's draws | hpd_i = the share of n_draws draws theta' ~ q(. \| z_i) with log q(theta' \| z_i) >= log q(theta_i \| z_i); `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `hpd`, `_HPD_CHUNK` | d7263c1126bd70f8 | 2027-01-01, ad5800f9 | 2 |
| PT-NEED-CFG-01 | the rule of need's parameters with their defaults, the levels, the verdict strings | k = 8, the 19 levels 0.05 to 0.95, n_null = 2000, alpha = 0.05, delta = 0.05, n_min = 30; `specs/POSTTRAIN.md`, Block 3, Parameters | `hpc/posttrain/need.py`, `NeedConfig`, `LEVELS`, `WORSE`, `AS_BULK`, `TOO_FEW`, `_is_int`, `_check_config` | 03bdc3e1469563b5 | 2027-01-01, 8b068417 | 3 |
| PT-REGION-01 | the held-out rows near a node, one per donor | N_k(m, w) = the k eligible rows nearest to aimed window w in member m's embedding; hits(r) = #{(m, w) : r in N_k(m, w)}; per donor with a hit, its row with the most hits; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `region_rows` | 1055b08c2ad5d15d | 2027-01-01, d39f877a | 3 |
| PT-GAP-01 | the calibration gap of a set of HPD values | g_S = (1 / L) sum_l \| c_S(a_l) - a_l \|, c_S(a) = (1 / n) #{i : h_i <= a}; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `calibration_gap`, `_gap`, `_checked_levels`, `_checked_hpd` | 771e05ff92b58af1 | 2027-01-01, d39f877a | 3 |
| PT-NULL-01 | the permutation null of the region's gap | p = (1 + #{j : g_j >= g_R}) / (1 + n_null), g_j the gap of n_r values drawn without replacement from region and bulk together; refused when the sets cannot be drawn; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `null_test`, `_BATCH_VALUES` | ecfc8ca3e24902ed | 2027-01-01, d39f877a | 3 |
| PT-NEED-02 | the excess, the sensitivity and the bound of a node | e = g_R - median_j g_j; s = quantile_0.95(g_j) - median_j g_j; b = g_R + s - g_B; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `node_need` | 48b4a7e9fb951b7f | 2027-01-01, bc1e27f9 | 3 |
| PT-VERDICT-02 | the verdict of every node of a family | q = Benjamini-Hochberg over the J tested nodes; n_r < n_min: too few to tell; q < alpha: worse than the bulk; b <= delta: as the bulk; else too few to tell; refused when J >= alpha (1 + n_null); `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `verdicts` | 5f56390968835ab0 | 2027-01-01, bc1e27f9 | 3 |
| REG-FINGERPRINT-02 | the fingerprint of a region of the source | the first 16 hexadecimal digits of the SHA-256 of the region's lines with comments and docstrings removed, whitespace collapsed, and each line prefixed by its block-nesting depth below the symbol's first line; `specs/POSTTRAIN.md`, Block 5 | `specs/register_check.py`, `fingerprint`, `normalised`, `_docstring_cuts`, `_scan_tokens`, `_symbol_span`, `_find_symbol`, `_assigns`, `DIGITS` | 5eb218449890f587 | 2027-01-01, Block 5's second commit | 5 |
| REG-CHECK-03 | the comparison of the source with this register | the failures listed in `specs/POSTTRAIN.md`, Block 5, (REG-CHECK-03) | `specs/register_check.py`, `check`, `_occurrences`, `read_register`, `_definitions`, `_is_test_file`, `_foreign`, `_source_files`, `_cells`, `_split`, `_area`, `AREAS`, `_CODE`, `_CODE_RE`, `_TICK_RE` | 09619e889cb6ee47 | 2027-01-01, Block 5's third commit | 5 |

Fingerprints renewed on 2027-01-01 under REG-FINGERPRINT-02 (the definition changed: D-364). On the same day
(D-365) the regions of thirteen codes were extended to the helpers and constants they are changed with, so that
every definition of the scanned files is in a region or in section 5; their fingerprints were renewed, and
section 3 records that their source did not change.

## 2. History

One row per revision of every code, the first included. A retired code keeps its rows and gets a last row saying
when and why it was retired.

| Code | Date | Commit | Decision | What changed from the previous revision, and why | Evidence | Results produced with it |
|---|---|---|---|---|---|---|
| PT-TOY-SIG-01 | 2027-01-01 | 7ef8ea01 | D-358 | first revision: the five signals of the toy, as in `rare_windows_check.py` | test_smoke_toy.py (oracle 1) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-SIM-01 | 2027-01-01 | 7ef8ea01 | D-358 | first revision: the simulator, as in `rare_windows_check.py` | test_smoke_toy.py (oracles 2, 3) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-POST-01 | 2027-01-01 | 7ef8ea01 | D-358, D-361, D-362 | first revision: the grid posterior, as in `rare_windows_check.py`, evaluated in float64; draws kept inside the open box | test_smoke_toy.py (oracles 4 to 8, the reference check) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-ERR-01 | 2027-01-01 | 7ef8ea01 | D-358 | first revision: the weighted estimates of KL and entropy, as in `rare_windows_check.py` | test_smoke_toy.py (oracles 5, 6, 8) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-ENC-01 | 2027-01-01 | ad5800f9 | D-358 | first revision: the encoder, as in `rare_windows_check.py` | test_smoke_toy_net.py (oracle 1) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-FLOW-01 | 2027-01-01 | ad5800f9 | D-358 | first revision: the flow on the widened box, as in `rare_windows_check.py`, except that draws are no longer clipped to the unit box | test_smoke_toy_net.py (oracles 2, 3, 4) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-FIT-01 | 2027-01-01 | ad5800f9 | D-358 | first revision: the loop of `rare_windows_check.py` with the selection loss also taken before the first epoch and a hook for the batches | test_smoke_toy_net.py (oracles 5, 6, 7) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-TOY-FIT-02 | 2027-01-01 | 998a7604 | D-366 | a training that diverges (a non-finite embedding or training loss inside `fit`) loads the best state and raises RuntimeError naming the epoch: under revision 01 the flow-only stage went on and returned that state with a NaN training loss, and the joint stage raised ValueError from `log_q` and left the net diverged; a hook result that is not a tensor is refused with ValueError (01: AttributeError for a list or None). Raised to 02, and not recorded as a rewrite, because a training that diverges now ends differently (the third tester's S2) | for every training without a non-finite embedding or loss, the file at 430159c and the new one give bit-identical parameters, returned records, HPD values and generator states on the same seeds, joint and flow-only, with and without a hook (8 cases by the implementer, 4 by the orchestrator, again by the change auditor); test_smoke_toy_net.py (oracles 9, 10) | none yet |
| PT-TOY-HPD-01 | 2027-01-01 | ad5800f9 | D-358 | first revision: HPD values by `npe_local.hpd_values` on unclipped draws | test_smoke_toy_net.py (oracle 4) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-REGION-01 | 2027-01-01 | d39f877a | D-358 | first revision: the region of a node, one row per donor | test_smoke_need.py (oracle 6) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-GAP-01 | 2027-01-01 | d39f877a | D-358 | first revision: the mean absolute deviation of the coverage from the level, over the 19 levels | test_smoke_need.py (oracles 1, 2, 3) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-NULL-01 | 2027-01-01 | d39f877a | D-358, D-360 | first revision: the permutation null from region and bulk together (the toy script drew from the bulk alone); refusals of contract amendment 1 | test_smoke_need.py (oracles 4, 5, 8, 9) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-NEED-01 | 2027-01-01 | d39f877a | D-358 | first revision: the excess and the sensitivity | test_smoke_need.py (oracle 10); test_reference_toy.py | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-VERDICT-01 | 2027-01-01 | d39f877a | D-358, D-360 | first revision: the three verdicts; the refusal at J >= alpha (1 + n_null) of contract amendment 1 | test_smoke_need.py (oracles 7, 9); test_reference_toy.py | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| REG-FINGERPRINT-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the fingerprint, from the source text and line numbers alone | test_register_check.py (oracles 1, 3, 4) | this register |
| REG-CHECK-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the check's failures | test_register_check.py (oracles 2, 5, 6, 7) | this register |
| PT-TOY-CFG-01 | 2027-01-01 | 8b068417 | D-364 | first revision: a code for the defaults of `ToyConfig`, which existed since Block 1 without one (the tester's finding F2) | test_smoke_toy.py (oracle 10); test_reference_toy.py | none yet |
| PT-TOY-PRIOR-01 | 2027-01-01 | 8b068417 | D-364 | first revision: a code for the prior's draws, the corner and its draws, which existed since Block 1 without one (F2) | test_smoke_toy.py (oracle 9) | none yet |
| PT-TOY-NETCFG-01 | 2027-01-01 | 8b068417 | D-364 | first revision: a code for the defaults of `NetConfig` and `FitConfig`, which existed since Block 2 without one (F2) | test_smoke_toy_net.py (the configs' refusals) | none yet |
| PT-NEED-CFG-01 | 2027-01-01 | 8b068417 | D-364 | first revision: a code for the defaults of `NeedConfig`, the levels and the verdict strings, which existed since Block 3 without one (F2) | test_smoke_need.py (oracles 9, 10) | none yet |
| PT-NEED-02 | 2027-01-01 | bc1e27f9 | D-364 | the bound b = g_R + s - g_B is added to the excess and the sensitivity: it is what the verdict "as the bulk" uses; e and s are unchanged | test_smoke_need.py (oracles 7, 10); verdict_rule_check.py (`specs/POSTTRAIN.md` sec. 4) | none yet |
| PT-VERDICT-02 | 2027-01-01 | bc1e27f9 | D-364 | "as the bulk" when b <= delta, no longer when e + s <= delta: the old rule passed a region truly worse than the bulk by delta in about 40 % of cases (the tester's finding F3) | test_smoke_need.py (oracles 7, 11); verdict_rule_check.py | none yet |
| REG-FINGERPRINT-02 | 2027-01-01 | Block 5's second commit | D-364 | each line keeps its block-nesting depth, and docstrings are cut exactly: revision 01 stripped every line, so a statement moved out of its loop kept the fingerprint, and dropped code that shared a line with a docstring (the tester's findings F1, F7) | test_register_check.py (oracles 1, 3, 4) | this register |
| REG-CHECK-02 | 2027-01-01 | Block 5's second commit | D-364 | a code of an area that is not scanned is a problem (revision 01 skipped such a row in silence: F2); module-level assigned names can be symbols | test_register_check.py (oracles 2, 5, 6, 7) | this register |
| REG-CHECK-03 | 2027-01-01 | Block 5's third commit | D-365 | every definition of a scanned source file must be in a region or listed in section 5 (under revision 02 a helper or a constant that a registered function computes with could be in none: `_checked_hpd`, `_checked_levels`, `_EDGE`, the second tester's finding F1); a marker of an area that is not scanned is a problem, and every scanned file is searched for the codes of every scanned area (F3) | test_register_check.py (oracles 5, 7, 8) | this register |

## 3. Rewrites without a new revision

A rewrite that leaves every result identical keeps its code. It is recorded here with the evidence, and the
fingerprint in section 1 is renewed.

| Code | Date | Commit | What was rewritten | Evidence that no result changed |
|---|---|---|---|---|
| PT-TOY-ERR-01 | 2027-01-01 | 4898214f | `kl_and_entropy` refuses a negative weight (the tester's finding F8) | a refusal only: no valid input is treated differently; test_smoke_toy.py 14 of 14 with the same measured values |
| PT-TOY-ENC-01 | 2027-01-01 | c09d6dcf | `ToyNet.__init__` checks the ranges of `NetConfig`; `embed` requires float32 (F4, F5) | refusals only; the implementer compared fit, log_q, draw and hpd before and after on the same seeds: bit-identical; test_smoke_toy_net.py with the same measured values |
| PT-TOY-FLOW-01 | 2027-01-01 | c09d6dcf | `log_q` and `draw` require float32 tensors and an int n; the refusal names its argument (F5) | as for PT-TOY-ENC-01 |
| PT-TOY-FIT-01 | 2027-01-01 | c09d6dcf | `fit` checks the ranges of `FitConfig` before training (F4) | as for PT-TOY-ENC-01 |
| PT-TOY-HPD-01 | 2027-01-01 | c09d6dcf | `hpd` requires an int n_draws >= 1 (F5) | as for PT-TOY-ENC-01 |
| PT-TOY-CFG-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_check_count`, `_check_grid`, `_check_cfg`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy.py` at 430159c and now (a1f6bb18ccf0f16c) |
| PT-TOY-SIG-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_check_theta`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy.py` at 430159c and now (cf96045441f17a34) |
| PT-TOY-PRIOR-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_EDGE`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy.py` at 430159c and now (d779dc99aeeb9e5e) |
| PT-TOY-POST-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_CHUNK_CELLS`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy.py` at 430159c and now (c39117eab572ceb4) |
| PT-TOY-ERR-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_W_SUM_TOL`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy.py` at 430159c and now (98bb17d81e464403) |
| PT-TOY-NETCFG-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_check_int`, `_check_positive`, `_check_net_config`, `_check_fit_config`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy_net.py` at 430159c and now (2a9938630104fb9c) |
| PT-TOY-ENC-01 | 2027-01-01 | Block 5's third commit | the region is extended to `ToyNet.encoder_parameters`, `_check_float32`, `_check_matrix`, `_check_pairs`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy_net.py` at 430159c and now (834801f5ef07d637) |
| PT-TOY-FLOW-01 | 2027-01-01 | Block 5's third commit | the region is extended to `ToyNet.flow_parameters`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy_net.py` at 430159c and now (06b835c1e074cf3d) |
| PT-TOY-HPD-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_HPD_CHUNK`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/toy_net.py` at 430159c and now (d7263c1126bd70f8) |
| PT-NEED-CFG-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_is_int`, `_check_config`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/need.py` at 430159c and now (03bdc3e1469563b5) |
| PT-GAP-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_checked_levels`, `_checked_hpd`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/need.py` at 430159c and now (771e05ff92b58af1) |
| PT-NULL-01 | 2027-01-01 | Block 5's third commit | the region is extended to `_BATCH_VALUES`; no line of the source changes for it | the fingerprint of the extended region is the same on `hpc/posttrain/need.py` at 430159c and now (ecfc8ca3e24902ed) |
| REG-FINGERPRINT-02 | 2027-01-01 | Block 5's third commit | the region is extended to `DIGITS`; no line of the source changes for it | the fingerprint of the extended region is the same on `specs/register_check.py` at 430159c and now (5eb218449890f587) |
| PT-TOY-FIT-01 | 2027-01-01 | 998a7604 | `fit` refuses a hook result that is not a tensor with ValueError (a list or None ended in AttributeError: the second tester's F4); a training that diverges raises RuntimeError with the best state loaded (the flow-only stage returned with a NaN training loss, the joint stage raised from `log_q` and left the net diverged: F5) | for every training without a non-finite embedding or loss: the file at 430159c and the new one on the same seeds, joint and flow-only, with and without a hook, give bit-identical parameters, returned dicts, HPD values and generator states (8 cases by the implementer, 4 by the orchestrator at the gate); test_smoke_toy_net.py 17 of 17 [corrected 2027-01-01, D-366: this change is revision 02 of the code, recorded in section 2; it is not a rewrite, since a training that diverges now ends differently] |
| REG-CHECK-03 | 2027-01-01 | 4f8da96d, then 150af6e3 | revision 03 was built twice on the same day, before the wave that introduced it was closed: its first build (4f8da96d) matched markers across areas and skipped a row that began with "File", which lost two problems of revision 02; the change audit found it and the second build (150af6e3) put revision 02's code for the markers and the scan back and runs the additions after it. The revision in force is the second build | not a rewrite with identical results: the two builds differ in the cases the audits name (`specs/change_audits/2027-01-01_1618_posttrain-amendment5.md`, A1, A2, A4, A5; `2027-01-01_1711_posttrain-amendment5-settlement.md`). The number was kept because no result was produced with the first build: the repository's own register gives 0 problems under both. D-366 |

## 4. Retired codes

| Code (last revision) | Retired on | Commit | Decision | What replaced it, or why it went |
|---|---|---|---|---|
| | | | | |

## 5. Not registered

Every function, class, method and assigned name of a scanned source file (test files apart) lies in the region
of a code in force, or is listed here with the reason why it has no code. The check fails on a definition that
is in neither place, and on a row here whose definition does not exist or is in a region.

| File | Definition | Why it has no code |
|---|---|---|
| `hpc/posttrain/_ptpath.py` | `HERE` | the folder of the module, for the import path; no result depends on it |
| `hpc/posttrain/_ptpath.py` | `HPC` | the repository's `hpc/` folder, put on the import path; no result depends on it |
| `specs/register_check.py` | `main` | the command line: it prints what `check` and `fingerprint` return |

Limits of the check, stated (`specs/POSTTRAIN.md`, Block 5):

- An import is in no region: a registered function that is handed another function under the same name by an
  import is not seen. Nor is a statement of a module or class body that is neither a definition nor an import
  (an assignment to an attribute or an item, a call, a name bound by `for`, `with` or `:=`). The change audit
  reads these hunk by hunk; this check does not.
- A class listed above covers every definition of its body.
- The header of a class that is registered through its members only (its name, bases and decorators) is in no
  region.
- A name assigned by unpacking, and a definition inside an `if` or `try` at module level, cannot be named as a
  symbol: they can be listed above, or rewritten.
- Whitespace inside a string literal is collapsed like any other, so a string constant that changes only in
  its inner spacing keeps its fingerprint.
- A scanned file that is not UTF-8 ends the check with an error, not with a problem in its list.
