# The three results layouts: what the literature says to show

| Date | Change |
|---|---|
| 2026-12-01 | v1.1. TARP: the pipeline has `npe_diagnostics.tarp` (found by the Diagnostics frame's implementer, verified by grep); the two lines that said otherwise are corrected in place. Parameter names: the three frames show theta 1..d on the 0-to-1 scale because no repository holds the simulator's names, units and ranges (the model file does). |
| 2026-12-01 | v1. Written for D-238 (network diagnostics, posteriors, embeddings: one layout each). Sources searched: the project's knowledge base (full texts), PubMed, bioRxiv, the project's own pipeline documents. Feeds rule V10 of `prototype/frames/shared/CONTRACT.md`. |

Reader: the chat that designs or implements the three layouts. Tags: [KB full text] = a PDF of the project's
knowledge base, read; [PubMed, abstract only] = flagged, no number taken; [pipeline doc] = the project's own
documents (`SBI_PIPELINE.md`, `HPC_PATHS.md`, `witness_usage.md`, the deck pack); [reasoning] = Claude's own.
No numeric result of any paper is used here.

## What was searched, and what came back
| Source | Query | Outcome |
|---|---|---|
| Knowledge base | diagnostics (SBC, expected coverage, TARP, L-C2ST, PPC); what to plot for a posterior; embeddings and misspecification; our pipeline's diagnostics | the sources below |
| PubMed | "simulation-based inference posterior calibration diagnostics" | 3 hits; two applications that validate with SBC / coverage and PPC (abstract only) |
| PubMed | "simulation-based calibration" | 16 hits; Modrak et al. 2025 on SBC test quantities (abstract only; in PMC, not read) |
| PubMed | dimensionality reduction, trustworthiness, t-SNE, UMAP, misleading | 1 hit, Zhao et al. 2024 (abstract only) |
| PubMed | amortized inference + workflow / misspecification / embeddings (three phrasings) | 0 hits each |
| bioRxiv | neuroscience, last 20 days (the connector has no keyword search) | 30 listed, none on this topic |
Not searched: arXiv / proceedings beyond what the knowledge base holds (the ML literature on representation
quality, e.g. alignment and uniformity of contrastive embeddings, is NOT grounded here: [not verified]).

## 1. Network diagnostics (needs only the model; computed on simulated, held-out pairs)
| Show | Why | Source | In our code today |
|---|---|---|---|
| Expected coverage: credibility level against empirical coverage, with the diagonal; the ensemble and each member | says whether the joint posterior is on average too narrow or too broad; cannot say which parameter | Deistler et al., practical guide, sec. 3.4, Fig. 7c, App. A5; Hermans et al. "A trust crisis" (coverage as the criterion; ensembles more reliable) [KB full text] | `npe_diagnostics.py` (SBC / expected coverage) [pipeline doc] |
| SBC per parameter: rank histogram or the rank ECDF against the uniform band | says which marginal is too narrow, too broad or skewed; passes when only correlations are wrong | practical guide Fig. 7c, A5 [KB full text]; the choice of test quantities changes what SBC can detect, the prior passes plain SBC: Modrak et al. 2025, doi:10.1214/23-ba1404 [PubMed, abstract only] | as above |
| TARP coverage curve | coverage from samples alone with random reference points; with data-dependent reference points it detects an uninformative estimator, which HPD coverage does not | Lemos et al. (TARP), sec. 3, 4.3, Fig. 4-5 [KB full text] | the function exists: `npe_diagnostics.tarp` (random and data-dependent reference points) [code, sci/pipeline@f9fce91, line 599]; whether runs record the curve: [not verified] [corrected 2026-12-01: v1 said the pipeline's computing it was not verified] |
| Parameter recovery: posterior median with interval against the true value, per parameter | the plain reading of accuracy next to calibration | practical guide Fig. 8-10 (worked examples) [KB full text]; [reasoning] for the layout | the bundle's simulated metrics (`sim_metrics`) [code, sci/tool] |
| Posterior contraction per parameter, 1 - Var[theta_k given z] / Var_prior[theta_k] | which parameters the data inform at all | [pipeline doc] `SBI_PIPELINE.md` sec. 10; practical guide Fig. 10g orders marginals by spread relative to the prior [KB full text] | `npe_diagnostics.py`; per window in the tool |
| Local calibration at chosen observations (local coverage test with P-P plots, L-C2ST) | global checks average errors out; local ones say where and how | Zhao, Dalmasso et al., "Diagnostics for conditional density models" (GCT, LCT, P-P plots) [KB full text]; practical guide sec. 3.4, Fig. 7d, 10e [KB full text] | `npe_local.py`, with two checks open (L7, L8) [pipeline doc]: show as experimental |
| Held-out log-probability per member; the training and validation curves | the search's objective is the held-out NLL; the curves are what the removed Training step showed | [pipeline doc] deck pack G.6; D-238 | run records |
| ENCODER: effective rank and the spectrum of explained variance of the embedding | a collapsed embedding passes other diagnostics vacuously | Schmitt et al., Fig. 8b (cumulative explained variance of the summary space) [KB full text]; [pipeline doc] `witness_usage.md` sec. 10 | `joint_diagnostics.py` (`effective_rank`) |
| ENCODER: the embedding of held-out simulations coloured by a parameter or by class; ARI and silhouette as logged, never optimised | whether the embedding orders the simulations by what is inferred | [pipeline doc] deck pack G.6 | logged |
| ENCODER: the information spectrum; replicate consistency | how many directions of theta the embedding carries; culture-invariance | [pipeline doc] `SBI_PIPELINE.md` sec. 10, deck pack sec. D | `npe_diagnostics.py`, `replicate_statistic.py` |
Caution to print in the layout: every global check is a necessary condition only; passing all of them does
not prove the posterior right (practical guide, "Key considerations") [KB full text].

## 2. Posteriors (needs a recording processed into the IFR)
| Show | Why | Source | In our code today |
|---|---|---|---|
| The misspecification check first: the recording's statistic against its null distribution, the p-value, flagged windows | a posterior for data the simulator cannot produce can be silently wrong; check before reading it | practical guide sec. 3.4 "Checking for model misspecification" (out-of-distribution detection in the embedding's space); Schmitt et al., sec. 3.4, Fig. 8a [KB full text] | the gate (`npe_misspec.py`); per-window flags in the tool |
| 1-D marginals per parameter over the prior's range, with median and interval, ordered by contraction | first reading of what is constrained | practical guide sec. 3.5, Fig. 10g [KB full text] | the tool (blocks 76, 54) |
| 2-D marginals of pairs, and the correlation matrix | interactions between parameters | Goncalves et al. 2020, Fig. 6a-b [KB full text] | pairs in the tool; the matrix from the draws |
| Conditional distributions (all but one or two parameters fixed at a posterior sample) and the conditional correlation matrix | broad marginals do not mean untuned parameters; compensation shows only conditionally | Goncalves et al. 2020, Fig. 6c-d and text; practical guide sec. 3.5, Fig. 10h [KB full text] | not computed (needs the flow's density on a grid) |
| The stiff and sloppy directions: eigenvalues and eigenvectors of the posterior's covariance in log-parameters | which combinations the data fix and which they leave free | Transtrum et al., "Sloppiness ...", Fig. 7 [KB full text]; [reasoning] for using the posterior's covariance in place of the Fisher matrix | from the draws |
| The windows along the recording: each window's interval per parameter, the pooled posterior beside it | how the posterior varies across observations | practical guide sec. 3.5 [KB full text]; the tool's own pooling (D-123) | the tool |
| The ensemble's members side by side | member disagreement is honest extra width | practical guide sec. 4.3 [KB full text]; `SBI_PIPELINE.md` sec. 10 | the tool |
| Posterior predictive check: simulations from posterior draws against the recording's IFR and summary features, with prior predictives | a failed PPC is a strong sign of trouble; a passed one is not proof | practical guide sec. 3.4, Fig. 7b, 10f [KB full text] | NOT available in the viewer: it needs the simulator (cluster) |
| Local calibration at this recording | as in 1 | as in 1 | experimental |

## 3. Embeddings (needs a recording processed into the IFR)
| Show | Why | Source | In our code today |
|---|---|---|---|
| The real windows on the cloud of simulated embeddings, in a linear plane (PCA; the contrast plane) and, optionally, t-SNE | where the recording sits in what the networks were trained on | Schmitt et al., Fig. 1, Fig. 3 [KB full text]; [pipeline doc] `witness_usage.md` | `witness_run.py` maps |
| With every 2-D map, its fidelity: the variance the plane holds; for a non-linear map a neighbourhood-preservation score | non-linear maps can create false neighbourhoods; a map without its fidelity invites over-reading | Zhao et al. 2024, doi:10.1016/j.compbiomed.2024.109105 [PubMed, abstract only]; `witness_usage.md` sec. 10 (slice fidelity; agreement under collapse is not evidence) [pipeline doc] | slice fidelity in the witness code |
| Pair plots of the leading embedding coordinates, simulated against real | anomalies invisible in one plane | Schmitt et al., Fig. G.2 [KB full text] | from the arrays |
| The discrepancy with its null: the statistic of the recording against simulated-vs-simulated draws | turns "looks different" into a test | Schmitt et al., sec. 3.4, Fig. 8a [KB full text] | the gate |
| The witness function over the map, and the null-referenced map with its thresholds | where the disagreement lives (bulk displacement or a support failure) | [pipeline doc] `SBI_PIPELINE.md` sec. 9, `witness_usage.md`; the kernel two-sample witness is Gretton et al. 2012 as cited by Schmitt et al. [KB full text for the citation only] | `npe_misspec.py` |
| Effective rank and explained variance, real against simulated | a collapsed space makes every picture agree for no reason | Schmitt et al., Fig. 8b [KB full text]; [pipeline doc] | yes |
| The windows' path through the embedding over the recording's time; markers by culture or condition | drift within a recording; replicate structure | [reasoning]; replicate consistency [pipeline doc] | from the arrays |
| For a chosen real window, its nearest simulated neighbours: their traces and parameters | makes "similar to the encoder" inspectable | [reasoning] | not computed |
Every embedding figure is conditional on the encoder that produced it: the layout names the checkpoint
([pipeline doc] `HPC_PATHS.md` sec. 5b).

## Open
- The representation-quality literature outside the knowledge base (contrastive alignment / uniformity, intrinsic
  dimension estimators) was not searched in a source that indexes it; nothing here rests on it.
- Modrak et al. 2025 is in PMC (PMC12490788) and was not read in full: before SBC test quantities beyond the
  marginals are implemented, read it.
- TARP: the function is in `npe_diagnostics.py`; whether the runs' records hold its curve is not verified. [corrected 2026-12-01]
