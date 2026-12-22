# HANDOFF 2026-12-22 -- the course "Comparing pathological and control posteriors": write module 05

| Date | Change |
|---|---|
| 2026-12-22 | v1. Written by the chat that wrote module 04 and answered the user's questions on it (2026-12-15 to 2026-12-22), at the user's request ("write down the handoff and deliver all the document needed for another chat to write the module 5"). Replaces the course chat's handoff of 2026-12-15, whose standing content is carried over here (that file never reached `main`). |

Reader: the chat that writes module 05, "Amortized simulation-based inference". Tags: `[READ]` read today in the file
named; `[RUN]` run today in this chat; `[CARRIED]` taken over from the handoff of 2026-12-15 or from this chat's earlier
turns, not re-checked today; `[SUGGESTION]` this chat's idea, the user has not seen it.

## 1. What to do

1. Load the skills `learning-mode`, `explanation-modes`, and the "main body" section of `topic-document`. If one cannot
   be loaded, say so in the first line and stop. Check the version in `learning-mode`'s title: v6 is in force; v7 was
   proposed on 2026-12-22 and was not yet saved when this was written. If the title says v6, apply Annex A as well: it is
   the user's request, whatever the state of the skill.
2. Get the two attached files of sec. 2. Without the course zip, stop and ask the user for it: the course is not in the
   repository.
3. Read the course map in full, then module 04 in full (the latest model of form), and modules 02 and 03 at least at
   sec. 2.1, 2.3 and 3.3, on which module 05 leans.
4. Read secs. 3 to 6 below before planning the lessons.
5. Write module 05 only (one module per turn): `05_<name>.md`, its scripts, its figures; update the map; rebuild the zip;
   send the module, the zip, and the scripts.
6. Put the open questions of sec. 9 to the user once, in the reply that delivers the module or earlier if one blocks.
   None of them blocks module 05.

Do not rewrite modules 02 to 04 unless the user says so.

## 2. The files

| File | Holds |
|---|---|
| `course_comparing_posteriors_2026-12-22.zip` | the course map v1.6; modules 02, 03, 04; `scripts/`; `figures/`; `pending/apply_module04_corrections.py`; `reading_for_05/`, copies of the repository documents of sec. 4.1 and of the A1 commentary handoff and first-look specification (from `main` 6be6df2 and `sci/linddup` 52ee89f), for a chat without repository access. Where the repository can be read, it wins |
| `Comparing_pathological_and_control_posteriors.zip` | the comparison document of 2026-12-04 with its scripts and figures. The course takes its notation and cites it as `[CODE: comparison document sec. N]` |
| this handoff | also on `main`, `docs/project/HANDOFF_2026-12-22_course_module_05.md` |

Keep the zip's layout: `NN_<name>.md` at the top, then `scripts/`, `figures/`, `pending/`; `reading_for_05/` can be dropped once module 05 is written. Scripts run from the course
folder (`python3 scripts/<name>.py`).

| Course file | State |
|---|---|
| `00_comparing_posteriors_course_map.md` | v1.6, 2026-12-22 |
| `02_bayesian_inference.md`, `03_multivariate_and_coordinates.md` | written 2026-12-05 under learning-mode v5; `check_m02.py` 13 of 13, `check_m03.py` 14 of 14 `[RUN]` |
| `04_monte_carlo_with_draws.md` | written 2026-12-15 under v5; `check_m04.py` 24 of 24 `[RUN]`; seven corrections pending (sec. 7) |
| `scripts/tcm.py` | the toy culture model, eq. (0.1): true u = (0.30, 0.45, 0.62), sigma_1 = sigma_2 = 0.10, 20 windows, data seed 20261205; exact posteriors and exact samplers. Every module's scripts import it |
| `scripts/pilot_npe_toy.py` | new: trains a small flow on the toy (sec. 5) |
| 01, 05 to 19 | not written; 01 was skipped at the user's request |

All 39 `check_*.py` were run once today `[RUN]`: every one completes. Two end with one FAIL each, on purpose, because a
claim of this chat was wrong and the answer said so: `check_expansion_terms.py` (3 of 4) and `check_hdi_limits.py` (4 of 5).

## 3. What module 05 must do

From the map (sec. 3, module 05): objective, "explain how a neural posterior estimator trained on simulated pairs
approximates the posterior for every window, what a normalizing flow, an embedding network and an ensemble add, and where
the estimator fails". Rests on 02, 03, 04; makes possible 12, 13, 18. Rating 2: everything is built from scratch.
Lessons: 5.1 from a simulator and a prior to a posterior without a likelihood; 5.2 normalizing flows and embedding
networks; 5.3 ensembles and mixtures, and windows unlike the training simulations.

Earlier modules have promised the reader that module 05 will show `[READ]`:

| Promise | Where |
|---|---|
| how q_E, the average of ten estimators' densities, is learned | 02, sec. 2.1 |
| that a normalizing flow is a change of variables, eq. (3.8) applied to a composed map | 03, header and sec. 3.3 |
| why training on simulated pairs gives a density that approximates the posterior | 04, sec. 10 |
| how a flow makes that density both computable and easy to sample, "which is what made every estimate in this module possible" | 04, sec. 10 |
| "where the approximation fails, which is the error that no number of draws removes" | 04, sec. 10 |

Leave to module 13: calibration tests, the misspecification gate, contraction. Module 05 says that and why the estimator
can fail; module 13 shows how to detect it.

## 4. What to read for it

### 4.1 The project's own documents (repository, `main`)

They cover this module's subject at the user's level and are written about this stack. All in `hpc/joint/docs/`. Their
notation is theta, z, q_omega, h_psi, d_theta; the course's is u, q_m, q_E, p (see sec. 6 for the clashes).

| Lesson | Document and section | Holds |
|---|---|---|
| 5.1 | `E2_NPE_AND_FLOWS.md` 3.1-3.3, 3.8 | the joint law read in two orders (E2.1); expected loss = entropy of the posterior + expected KL of the flow (E2.2); its minimizer; what the loss value measures; what it cannot separate |
| 5.2 | `E2` 3.4-3.7; `P4_FLOW_AXES.md` 3.2 | composition, autoregressive and coupling flows, splines, the logit map onto the box, what sbi and zuko provide |
| 5.2 | `E3_THE_SUMMARY_NETWORK.md` 3.2-3.3 | why a learned summary, sufficiency (E3.1), the encoder as built |
| all | `E0_READERS_GUIDE_NOTATION.md` | the notation of the set |

`E2` cites the knowledge-base PDFs by page. Its page references are `[CARRIED]`: re-read each passage before citing it.

### 4.2 Knowledge-base PDFs (Projects tool)

| Text | For |
|---|---|
| *Simulation Based Inference A Practical Guide* (sec. 2-3; the map's anchor for this module) | all lessons |
| *Normalizing Flows for Probabilistic Modeling and Inference* (sec. 2-3) | 5.2 |
| *BayesFlow* | 5.1 (the objective), 5.2 (summary network, coupling flow) |
| *Automatic Posterior Transformation* | 5.1 (NPE as conditional density estimation; mass leaking out of the prior's support) |
| *Training deep neural density estimators ...* (Goncalves et al. 2020) | 5.1, 5.2; the neuroscience use |
| *The frontier of simulation based inference* | 5.1 (intractable likelihood), 5.2 (curse of dimensionality) |
| *A Trust Crisis In Simulation Based Inference* | 5.3: ensembles against single estimators |
| *Detecting Model Misspecification in Amortized Bayesian Inference* | 5.3: windows unlike the simulations |
| *Flow Matching for Scalable Simulation Based Inference* | 5.2, one paragraph: the alternative |
| *Truncated proposals ...*, *sbi reloaded* | amortized against sequential; what the library does |

Not in the knowledge base and probably needed, named from memory, to find and read in full before citing: Durkan et al.
2019 on neural spline flows (the spline of LindDUP's flow); Lakshminarayanan et al. 2017 on deep ensembles. The learning-mode
skill no longer caps the anchor texts at three.

Access, as seen from this chat `[RUN]`: PyPI is reachable; `download.pytorch.org` is refused; arXiv full texts were
downloaded for module 04 `[CARRIED]`. BDA3 could not be reached in any course chat `[CARRIED]`.

## 5. Facts to build on

### 5.1 LindDUP's estimator (A1), for the general-to-real parts

| Item | Value | Source |
|---|---|---|
| Forward map | u in the unit box (14 axes) -> the ANN simulator `LindaColloDUP` (159 excitatory CAdEx neurons, 180 s) -> spikes at 3 x 3 virtual electrodes -> one rate trace x | D-138; `linddup.json` `[READ]` |
| The window x | spike counts of 9 electrodes in 0.01 s bins, Gaussian smoothing of width 0.02 s, divided by 9: 18,000 samples | `E1_THE_PROBLEM.md` 3.2 `[READ]` |
| Axes | 13 network parameters and `conn_prob`; `Sigma` and `conn_prob` linear, the other 12 log axes | comparison document 3.1 `[READ]` |
| Training pairs | 476,005 simulated windows before the activity floor, 5,984 network topologies; split by topology 85 / 10 / 5 %; no recording enters A1's training | `HANDOFF_2026-12-04_linddup_A1_results_commentary.md` sec. 3 `[READ]` |
| Encoder | one-dimensional residual convolutional network, pooling over time, 64 numbers, scaled to unit length | `E3` 3.3; `top5_A1.json` (embedding_size 64) `[READ]` |
| Flow | zuko's neural spline flow: masked autoregressive, 12 transforms, conditioners of 2 hidden layers of 512 units, 10 bins, splines on [-5, 5] after a logit of the unit box | `top5_A1.json`, `linddup.json` `search.flow`, `P4` 3.2 `[READ]` |
| Loss | -log q_m(u \| x) averaged over simulated pairs; encoder and flow trained together (`dsn_on = rep_on = 0`) | D-106, `top5_A1.json` `[READ]` |
| Search | configured for 250 trials, ranked on the held-out loss; finalist 8c07ad448fc3, round 16 of 20 | `linddup.json`; commentary handoff `[READ]` |
| Ensemble | M = 10 members, same data and same split (split seed 1), differing only in the training seed 1 to 10; 40 passes, patience 10; q_E is their equal-weight average | `linddup.json` `best_fit`; first-look spec (E1) `[READ]` |

### 5.2 There are two LindDUP ensembles: say which one a number belongs to

| | A1 of 2026-12-04 (`linddup`) | `linddupn`, 2026-12-19 (D-293) |
|---|---|---|
| Training simulations | campaign n01 | n01 and n02 pooled, larger boxes, each electrode normalized |
| Held-out loss, ensemble (nats per row) | -7.156; members -6.264 to -6.055 | -8.566; members -7.684 to -7.515 |
| Interior / edge rows | -9.722 / +6.063 | -10.852 / +5.026 |
| Coverage of the 90% region, all / interior | 0.782 / 0.951 | 0.812 / 0.962 |
| Coverage on edge rows | 0 at every level | 0 at every level |
| Recorded windows flagged as unlike the simulations | 760 of 1,620 (control 736 of 918, DUP 24 of 702) | 126 of 540, all in class 0 |
| Source | commentary handoff sec. 2, 10 `[READ]` | log v1.329, v1.330 `[READ]` |

Modules 02 to 04 and the comparison document use A1 of 2026-12-04. `[SUGGESTION]` Keep A1 as the course's LindDUP case,
so that its numbers stay comparable across modules, and give `linddupn` in one sentence as the current ensemble. The two
losses are not comparable with each other: data, boxes and inputs differ (log v1.330). The DUP15 DIV 35 recordings
(D-302 to D-313) are a separate, running piece of work.

Three facts that lesson 5.3 can use, all A1 `[READ, commentary handoff 10.1]`: the average of the ten densities beats the
mean member by 1.007 nats per row, and the best member by 0.892; the gain comes from many rows a little, not from a few a
lot; it is a Jensen gap of the members' log densities.

### 5.3 The toy can carry the module `[RUN]`

`scripts/pilot_npe_toy.py` (seed 5; 100,000 simulated pairs; 3,000 steps; 27,087 weights) trains in about 40 s on two CPU
cores and is compared with the exact posterior:

| Quantity | Flow | Exact |
|---|---|---|
| window 1, posterior mean of u_3 | 0.6590 | 0.6589 |
| window 1, posterior SD of u_3 | 0.1013 | 0.0998 |
| window 1, correlation of (u_1, u_2) | -0.914 | -0.920 |
| held-out loss (nats per row) | -1.938 | -2.493 |

The excess loss, 0.556 nats, is an estimate of the expected KL of E2's eq. (E2.2). Its first check (below 0.05 over all
rows) FAILED, and splitting the rows explained it: 3.9% of rows have a true coordinate within 0.0067 of the box's edge,
where the splines end; they cost 14.78 nats each on average and carry the whole excess. On the other rows the excess is
-0.015 (an average over selected rows is not a KL, so it can be slightly negative). This is LindDUP's edge strip in
miniature (D-163), and the project's call on it is still open (log, open calls, "The flow's edge support").

To run it: add `pkg:pypi/torch` and `pkg:pypi/zuko@1.6.0` with the compute tool's `packages` tool, then submit a cell.
`sbi` does not install there: its dependency `nflows` has no ready-built file for that Python. So write the training loop
by hand in the module's scripts, and say that the project's stack uses sbi 0.27.0 with zuko 1.6.0.

`[SUGGESTION]` for the toy: (a) 5.1, the excess loss falling as the number of simulated pairs grows; (b) 5.2, one spline
on one axis drawn by hand, then why the ridge of (u_1, u_2) needs an autoregressive step; an embedding that keeps only
y_1, and what is lost about u_3; (c) 5.3, five members with different seeds, their average, and a window outside the range of the
training simulations.

## 6. Traps

| Trap | What to do |
|---|---|
| Letters already taken in the course's cumulative table | h(u) is a combination of the parameters (02), psi a coordinate map and z_k a logit (03), phi and Phi the normal density and CDF (02), phi_c the population's hyperparameters, w a well, W a window's length, L the width of a log axis (04), f a density (04), lambda_j and e_j eigenvalue and eigenvector (03). The project's h_psi, z, L (loss) and omega (kept for module 15) therefore need other letters: choose them once, put them in the map, flag the translation from E2 and E3 |
| "Loss" and "posterior" on two levels | the expected loss over simulated pairs and its average over held-out rows; the exact posterior and q_m. One symbol each (R8) |
| "The estimator learns the posterior of the culture" | it learns the posterior under the simulator and the prior. Whether the simulator describes the culture is another matter (S6 in the map) |
| Embedding-size range | LindDUP searched 16 to 64 and its finalist sits at 64. The 8 to 16 is only the code's default; this chat misquoted it once (D-301) |
| Stratified draws | the first look takes 100 draws from each member: a stratified sample of q_E, not independent draws (sec. 7) |
| "Mixture" | two senses: over members (q_E, a posterior estimate for one window) and over windows (not a posterior of the well; module 02, sec. 2.2) |
| Numbers of the posterior-checks tool | needs at least 50 effective draws; well-level products are expected to fall below it (module 04, sec. 4.2) |

## 7. Module 04: corrections ready, not applied

The user was asked several times whether to apply them and has not answered. `python3 pending/apply_module04_corrections.py`
checks that every passage is still found (it is, `[RUN]`); `--apply` writes them. Tested on a copy `[RUN]`.

| # | Passage | Correction |
|---|---|---|
| 1 | sec. 4.1, LindDUP's draws "satisfy the hypothesis of eq. (4.2) by construction" | they are a stratified sample of q_E; eq. (4.2) overstates the variance by 1 + V_b/V_w, so its MCSE is an upper bound |
| 2 | "To halve the error" | "To halve the MCSE" |
| 3 | the central limit theorem applied to the estimate itself | it applies to the rescaled error |
| 4-5 | "when N P is below 1 most sets of draws contain none" | only below ln 2 = 0.69; and in a set with no hit the plug-in error is 0, which misleads |
| 6 | bias "typically at order 1/N" | for a smooth function; for eigenvalues that coincide it is of order 1/sqrt(N) |
| 7 | eq. (4.7) written as the MCSE | it is an estimate of it from one set of draws |

Beyond these, module 04 does not meet v6 and v7 of the skill (openings, paragraph leads, equations under quantities
described in words). The user's complaint that led to v6 was about lesson 4.3's opening. A rewrite was offered on
2026-12-22 and not answered. Three wordings to fix in it: "units" (lesson 4.3, "the variability between units") is used
before it is defined; the standard error of the Welch test is described with an ambiguous grouping; the count of informed
axes from the marginal contraction can miss an informed direction on a ridge.

## 8. How the user works, and what the user has stumbled on

### 8.1 How a module is written

| Rule | Source |
|---|---|
| One module per turn; one Markdown file, built like a textbook chapter: header, objectives, warm-up, what you need, notation, key terms, lessons, recall, summary, exercises (A concepts, B standard, C transfer), "can you now", references | `learning-mode`; map sec. 5 |
| A lesson opens by saying plainly what it is for: the question, why it matters, its result in one sentence, its route, what it leaves out; everything it mentions is said in full, never hinted at | v6, 2026-12-22 |
| Every part and every paragraph opens with a plain sentence or clause that says why it is there | v6 |
| Every quantity the argument uses has its equation where it is first used, and the description names the equation's symbols | v7, Annex A |
| Theory in general first, then the toy as its example, then what the real case changes (S1 to S7), LindDUP included | v5 |
| Continuous prose: no run-in labels, no bulleted readings or derivations; `####` subheadings name the moves | v4 |
| Every number from a script (seed stated, tolerances fixed before running); every claim tagged and key claims rated | project instructions |
| Answers folded in `<details>` | map sec. 5 |
| After the module: update the map (notation, key terms, changelog), rebuild the zip, send | practice |
| Figures: `sci-core-figure-style`, 7.2 in wide, smallest text 7 pt, looked at before sending | practice |

### 8.2 Points to rebuild in a line or two when module 05 leans on them

Questions come as short messages on a quoted passage, usually "briefly"; confirmation questions are often half right and
are answered by naming the wrong half first. They are answered in chat, each testable claim with a small script.

From module 04 (2026-12-15 to 2026-12-22):

| Point | Script |
|---|---|
| Three objects: the variance of T under the posterior, the variance of the estimate over repeated sets, the MCSE computed from one set | `check_mcse_vs_posterior_variance.py` |
| Why a nonlinear function is not applied draw by draw; bias of nonlinear summaries; the inverse covariance | `check_per_draw_vs_summary.py`, `check_nonlinear_bias.py`, `check_expansion_terms.py`, `check_inverse_cov_factor.py`, `check_fourteen_axes.py` |
| Rare events: relative error, coefficient of variation, the 1/N grid, "enough draws" for what | `check_probability_mcse.py`, `check_relative_mcse_cv.py`, `check_cv_definition.py`, `check_rare_event_grid.py` |
| Stability of the limits of highest-density intervals | `check_hdi_limits.py` |
| Why draws at all, if the estimator gives the density: integrals in 14 dimensions; no sampler for the product over windows. **Module 05 should answer this fully** | -- |
| The normalizing constant: imposing a unit integral means computing it; why it cancels | `check_is_bias.py` |
| Bias of self-normalized weights, derived step by step; why pooling helps and averaging ratios does not | `check_sn_is_bias_derivation.py`, `check_ratio_of_pooled_averages.py` |
| Effective sample size: definition per statistic, weights and correlations, Kish's special case | `check_ess_decomposition.py`, `check_stratified_as_negative_correlation.py`, `check_stratified_member_draws.py` |
| Eq. (4.9): shares multiply across informed directions; the intrinsic dimension is set by the problem, **not by the training of the network** (asked twice; module 05 is the place to settle it) | `check_eq49.py`, `check_factorization.py` |
| What the forward map is, and that it links parameters to data, not data to features | sec. 5.1 above |
| Resampling: what it is for, how it works, that it adds noise | `check_sir_adds_noise.py`, `check_sir_pool_size.py` |
| Contraction is a marginal quantity | -- |
| A two-sample test on draws; its p-value goes to zero for any difference, relevant or not | `check_m04.py` |

From modules 02 and 03 `[CARRIED]`:

| Point | Script or figure |
|---|---|
| Product of window posteriors against their mixture; error accumulation in the product. **Relevant to 5.3** | `check_product_vs_mixture.py`, `check_error_accumulation.py`, `chat_error_accumulation.png` |
| Degenerate ridge, level sets | `fig_check_degeneracy.py`, `fig_check_sheet_dimension.py`, `fig_level_set_theorem.py` |
| Credible against confidence intervals | `check_confidence_vs_credible.py`, `check_neyman_calibration.py`, `check_edge_spaces.py` |
| Marginal against conditional correlation; dependence beyond Pearson | `check_marginal_vs_conditional_corr.py`, `fig_conditional_correlation.py`, `check_dependence_measures.py` |
| gamma^T Sigma gamma; Sigma as a sum over eigenvectors; covariance, not correlation, is decomposed | `fig_projection_variance.py`, `check_dot_product_projection.py`, `check_spectral_sum.py`, `check_parts_along_eigenvectors.py`, `check_eigen_cov_vs_corr.py` |
| What the summary sees is pinned, what it does not see is sloppy. **Relevant to embedding networks in 5.2** | `check_summary_sees.py` |
| Curved ridges; coordinates that straighten them; the median under a monotone map | `check_curved_ridge.py`, `check_level_set_coordinates.py`, `check_median_equivariance.py` |

## 9. Open with the user

1. Apply the seven corrections to module 04 (sec. 7), and rewrite it under v6 and v7?
2. Is module 01 written, and when?
3. C7's rating (module 18); 2 is a provisional default.
4. Should the course live in the repository? It would spare the user re-attaching the zip at every chat. Never asked.
5. The level and the pace: the skill asks to check them early; no explicit answer so far.

## 10. Decision log

`main` is at log v1.348 (2026-12-22); the newest decision is D-313, so the next free number was D-314 when this was
written: read the top rows before taking one. This chat logged D-301 (LindDUP's embedding-size range stays 16 to 64).

The course chat's entries of 2026-12-15 are still not on `main`: its D-289 (conditional correlation matrix as the default
dependence analysis) and I-004 to I-006. The user holds them as patches 0007 and 0008. `main` has since given D-289 to
another decision (the ln axes), so that entry needs a new number; I-004 to I-006 are still free `[READ]`. The map's notes say so.

## 11. Not checked

- The page references that E2, E3 and P4 give for the PDFs; the PDFs were not re-read for this handoff.
- What inside a member's training the seed controls: the runner passes it to torch's generator and to the row stream
  (`run_joint_arms.py:572, 1017`), but the initialization was not traced line by line.
- `linddupn`'s `REC_REPORT.md` and first look: read in the log only.
- Modules 02 and 03 were not re-read in full today; the promises of sec. 3 come from a search for "module 05".

## Annex A -- learning-mode v7, the rule as proposed on 2026-12-22

To apply even if the skill's title still says v6.

- **Every quantity the argument uses is shown as an equation, and its description is grounded on it.** This holds for the
  supporting quantities as much as for the lesson's main statement: a named statistic, an estimator, a standard error, a
  test, a distance, a loss, a rate, a limit (examples; the rule is for anything that has a formula). A description in words
  is welcome and stays, but it never stands in for the formula. Where the quantity is first used, its defining equation is
  displayed and numbered, in the course's notation, with every symbol defined. The description then refers to that equation
  term by term: it writes the symbol next to the words, so that each phrase can be matched to a piece of the formula. What a
  quantity converges to, or is approximated by, is written as an equation too, with its condition. Where a quantity exists
  on two levels, such as a standard error and its estimate from data, both formulas are shown and the step from one to the
  other is named. An equation already displayed in the course is cited by number, and shown again when the paragraph argues
  from its form or when it comes from another module.
- **Three limits.** The lesson's opening stays in plain sentences; the equation comes in the part that uses the quantity. A
  quantity only named in passing needs no equation. Where this meets the formalism cap of `explanation-modes`, this rule
  wins: the cap limits how far a derivation is carried, not whether a quantity in use is defined by its formula.
- **Pre-send check 11.** Go through each lesson and mark every quantity described in words and used in the argument. Is its
  equation displayed or cited by number? Does the description name its symbols? Could any phrase be read with two different
  formulas? Where it exists on two levels, are both formulas there?
