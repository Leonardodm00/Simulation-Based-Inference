# Register of identification codes -- Simulation-Based-Inference

Every equation and every implementation of an algorithm registered here has an identification code
(`scientific-coding`, section 12). This file is the only place where the codes and their history are kept. It is
updated in the commit that changes the code it describes. Rows are appended, never edited or deleted.

Format of a code: `<AREA>-<OBJECT>-<NN>` (capitals, digits and hyphens; `<NN>` is the revision, two digits, from
`01`). In the source a code is marked once, by a comment that starts with it, inside its region; any other
occurrence is a citation. A pipe inside a cell of these tables is written with a backslash before it.

**What is registered.** The register was started on 2027-01-01 for the post-training subproject only (D-358):
the rest of the repository has no codes and is not checked.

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
| PT-TOY-SIG-01 | the toy's signals f(theta) | f(theta) = (a, b, 1.5 sin(a - b), 2 c cos(pi (a + b) / 6), sin(2 a) cos(b)), a = g(theta_1), b = g(theta_2), c = 2 theta_3 - 1, g(u) = 6 (exp(3 u) - 1) / (exp(3) - 1); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `signals`, `_g` | e5614d9b511451de | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-SIM-01 | the toy's simulator | x \| theta = B f(theta) + sigma eps, eps ~ N(0, I_D); B the first five columns of the Q factor of a D x D standard normal matrix; `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `Simulator.__init__`, `Simulator.sample` | d6fbb40add9a116c | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-POST-01 | the toy's exact posterior on the midpoint grid: cell probabilities, log Z_grid, weighted draws | l(theta; x) = - \| B^T x - f(theta) \|^2 / (2 sigma^2); P_c(x) = softmax_c l(theta_c; x); log Z_grid(x) = logsumexp_c l(theta_c; x) - log G; draws uniform in a cell c ~ P(x) with weights proportional to exp(l(theta_s; x) - l(theta_c; x)); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `Simulator.posterior_draws`, `Simulator.log_lik`, `Simulator.log_evidence`, `Simulator._log_lik_of`, `Simulator._cells_log_lik`, `Simulator._signals_by_chunk`, `Simulator._project`, `_to_open_box` | 8e413b4b7a025dab | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-ERR-01 | the errors against the exact posterior | KL_hat(x) = sum_s w_s (log p_hat(theta_s \| x) - log q(theta_s \| x)); H_hat(x) = - sum_s w_s log p_hat(theta_s \| x); `specs/POSTTRAIN.md`, Block 1 | `hpc/posttrain/toy.py`, `kl_and_entropy` | 248d6dea7f4ad5e8 | 2027-01-01, 7ef8ea01 | 1 |
| PT-TOY-ENC-01 | the toy's encoder onto the unit sphere | z = h(x) / \| h(x) \|_2, h a multilayer perceptron dim_x -> hidden -> hidden -> dim_z with ReLU; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `ToyNet.embed`, `ToyNet.__init__` | 509fbf4c6eb52ba4 | 2027-01-01, ad5800f9 | 2 |
| PT-TOY-FLOW-01 | the flow's density on the widened box, and its draws | log q(theta \| z) = log q_u(u \| z) - sum_j [log t_j + log(1 - t_j)] - 3 log(1 + 2 pad), t_j = (theta_j + pad) / (1 + 2 pad), u_j = log t_j - log(1 - t_j); draws never clipped; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `ToyNet.log_q`, `ToyNet.draw`, `ToyNet._sample`, `ToyNet._edge_distances` | 307a92ff0ac9547d | 2027-01-01, ad5800f9 | 2 |
| PT-TOY-FIT-01 | the training loop with early stopping and the batch hook | minimise the batch mean of - log q(theta_i \| h(x_i)); floor(n / batch) batches per epoch; the state of the smallest selection loss kept; stop after `patience` epochs without a decrease of more than 1e-6; `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `fit`, `_epoch_batches`, `_check_weights` | 9c6f504dac866e9e | 2027-01-01, ad5800f9 | 2 |
| PT-TOY-HPD-01 | HPD values of the true parameters from the flow's draws | hpd_i = the share of n_draws draws theta' ~ q(. \| z_i) with log q(theta' \| z_i) >= log q(theta_i \| z_i); `specs/POSTTRAIN.md`, Block 2 | `hpc/posttrain/toy_net.py`, `hpd` | 45418be56e1222f5 | 2027-01-01, ad5800f9 | 2 |
| PT-REGION-01 | the held-out rows near a node, one per donor | N_k(m, w) = the k eligible rows nearest to aimed window w in member m's embedding; hits(r) = #{(m, w) : r in N_k(m, w)}; per donor with a hit, its row with the most hits; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `region_rows` | 7f5049fb852d7ba2 | 2027-01-01, d39f877a | 3 |
| PT-GAP-01 | the calibration gap of a set of HPD values | g_S = (1 / L) sum_l \| c_S(a_l) - a_l \|, c_S(a) = (1 / n) #{i : h_i <= a}; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `calibration_gap`, `_gap` | d4736237a812e040 | 2027-01-01, d39f877a | 3 |
| PT-NULL-01 | the permutation null of the region's gap | p = (1 + #{j : g_j >= g_R}) / (1 + n_null), g_j the gap of n_r values drawn without replacement from region and bulk together; refused when the sets cannot be drawn; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `null_test` | 1578df3b11a18975 | 2027-01-01, d39f877a | 3 |
| PT-NEED-01 | the excess and the sensitivity of a node | e = g_R - median_j g_j; s = quantile_0.95(g_j) - median_j g_j; `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `node_need` | 8e7b29f6ed9303ba | 2027-01-01, d39f877a | 3 |
| PT-VERDICT-01 | the verdict of every node of a family | q = Benjamini-Hochberg over the J tested nodes; n_r < n_min: too few to tell; q < alpha: worse than the bulk; e + s <= delta: as the bulk; else too few to tell; refused when J >= alpha (1 + n_null); `specs/POSTTRAIN.md`, Block 3 | `hpc/posttrain/need.py`, `verdicts` | f1c62eaa800f25a9 | 2027-01-01, d39f877a | 3 |
| REG-FINGERPRINT-01 | the fingerprint of a region of the source | the first 16 hexadecimal digits of the SHA-256 of the region's lines with comments and docstrings removed and whitespace collapsed; `specs/POSTTRAIN.md`, Block 5 | `specs/register_check.py`, `fingerprint`, `normalised`, `_docstring_lines`, `_comment_columns`, `_symbol_span`, `_find_symbol` | 655d6c5fd8e81d80 | 2027-01-01, Block 5's commit | 5 |
| REG-CHECK-01 | the comparison of the source with this register | the failures listed in `specs/POSTTRAIN.md`, Block 5, (REG-CHECK-01) | `specs/register_check.py`, `check`, `_occurrences`, `read_register` | 4e25e3417cb0492f | 2027-01-01, Block 5's commit | 5 |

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
| PT-TOY-HPD-01 | 2027-01-01 | ad5800f9 | D-358 | first revision: HPD values by `npe_local.hpd_values` on unclipped draws | test_smoke_toy_net.py (oracle 4) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-REGION-01 | 2027-01-01 | d39f877a | D-358 | first revision: the region of a node, one row per donor | test_smoke_need.py (oracle 6) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-GAP-01 | 2027-01-01 | d39f877a | D-358 | first revision: the mean absolute deviation of the coverage from the level, over the 19 levels | test_smoke_need.py (oracles 1, 2, 3) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-NULL-01 | 2027-01-01 | d39f877a | D-358, D-360 | first revision: the permutation null from region and bulk together (the toy script drew from the bulk alone); refusals of contract amendment 1 | test_smoke_need.py (oracles 4, 5, 8, 9) | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-NEED-01 | 2027-01-01 | d39f877a | D-358 | first revision: the excess and the sensitivity | test_smoke_need.py (oracle 10); test_reference_toy.py | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| PT-VERDICT-01 | 2027-01-01 | d39f877a | D-358, D-360 | first revision: the three verdicts; the refusal at J >= alpha (1 + n_null) of contract amendment 1 | test_smoke_need.py (oracles 7, 9); test_reference_toy.py | none yet (the toy's numbers of `specs/POSTTRAIN.md` sec. 4 were made with `rare_windows_check.py`, before the codes) |
| REG-FINGERPRINT-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the fingerprint, from the source text and line numbers alone | test_register_check.py (oracles 1, 3, 4) | this register |
| REG-CHECK-01 | 2027-01-01 | Block 5's commit | D-358 | first revision: the check's failures | test_register_check.py (oracles 2, 5, 6, 7) | this register |

## 3. Rewrites without a new revision

A rewrite that leaves every result identical keeps its code. It is recorded here with the evidence, and the
fingerprint in section 1 is renewed.

| Code | Date | Commit | What was rewritten | Evidence that no result changed |
|---|---|---|---|---|
| | | | | |

## 4. Retired codes

| Code (last revision) | Retired on | Commit | Decision | What replaced it, or why it went |
|---|---|---|---|---|
| | | | | |
