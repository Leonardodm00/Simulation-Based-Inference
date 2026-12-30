"""Block 90: the Embeddings engine (specs/SPEC.md block 90 and the rulings
P1, P6, P9, P10, P11, P13 of blocks 86 to 90; D-243 (3), D-280 answers 8, 9,
16, 21).

Where a recording's windows sit among the simulated embeddings the model file
carries, and whether they differ from them. Five steps (LAYOUT): `load`,
`test`, `witness`, `nullmap`, `nbrs`; their sequence, staleness and records
are sbitool.stepping's and sbitool.results'. The kernels, bandwidths,
p-values, witness maps, the per-window statistic, the size band, the
effective rank and the networks' embeddings are the pipeline's functions
(npe_misspec, ev_gate, ev_rec_metrics, joint_diagnostics, ev_sample), called
and never re-implemented; t-SNE, the trustworthiness and the neighbours are
scikit-learn's. No posterior is drawn and no encoder is changed.

Notation
    m         the network shown, MEMBER = 0; M the ensemble's networks
    d         the embedding's size; every z a row of R^d
    n         the recording's windows, j = 1..n; z_j the embedding of window j
    g(j)      the subregion of window j: its index 0 .. C - 1 in the recording's
              partition of C subregions BEFORE any is discarded, the number that
              Processing and Posteriors give it (blocks E2, E7); R the subregions
              with a window
    Z_real    (n, d) the rows z_j of network m
    Z_ref, Z_rank, Z_null   (N_ref, d), (N_rank, d), (N_null, d): network m's
              rows of the model file's gate sets, whose simulated networks are
              disjoint
    Z_sim     (N_sim, d) those three stacked in that order
    Z_r       the first min(embeddings.gate.n_reference, N_ref) rows of Z_ref
    c_s       the factors embeddings.gate.factors, s = 1..S; sigma_s = c_s x
              the median distance among the rows of Z_r
    k(z, z')  sum_s exp(-|z - z'|^2 / (2 sigma_s^2))
    MMD^2(A, B)  mean_{a,a'} k(a, a') + mean_{b,b'} k(b, b') - 2 mean_{a,b}
              k(a, b), the biased estimator (npe_misspec.mmd2_multiscale)

The windows are cut by the BUNDLE's extraction (answer 16), never by the
project's Processing settings; `problems` names the settings that differ.

Pure ASCII, LF only.
"""

import math
import os
import re
import shutil
import tempfile
import types

import numpy as np

from sbitool import _sources, stepping, toolconfig
from sbitool import progress as PG
from sbitool import results as R
from sbitool.problems import Refusal, problem

MEMBER = 0                      # the network shown (ruling P6): the ensemble's first
SEED = 0                        # t-SNE, the group test's draws, the witness functions
VERDICT_FROM = "p_one"          # ruling P1: "p_one" (the recording as one group) or
                                # "p_group" (its subregions as groups); both are recorded
# The null map's groups (ruling of 2026-12-22): "one", the recording as one group, or
# "subregions", its subregions. As VERDICT_FROM, and as the frame's own data script did: the
# null draws R INDEPENDENT simulated networks, which the subregions of one culture are not.
# Measured on cultures drawn from the simulator (the smoke test's toy; 40 repetitions, plane
# pca, level 0.95, B = 200, grid 16): the share with a cell below -t_neg / a cell above t_pos
# / a group flagged
#     window noise   "subregions"          "one"
#     0.5            1.00 / 1.00 / 1.00    0.575 / 0.10 / 0.05
#     2              0.95 / 0.95 / 0.95    0.125 / 0.05 / 0.00
#     6              0.35 / 0.45 / 0.175   0.00 / 0.00 / 0.00
# With "one" the marked CELLS still exceed their nominal 0.05 (each side): t_neg and t_pos
# are quantiles of the null's maximum over the grid, but the plane is fitted on simulations
# AND the recording, which therefore lies closer to it than a null window does. Below -t_neg,
# 80 repetitions, noise 0.5 / 2 / 6: pca 0.525 / 0.138 / 0.00, contrast 0.800 / 0.163 / 0.00;
# pca fitted on the simulations alone 0.037 / 0.00 / 0.00.
NULLMAP_GROUPS = "one"
N_PCA, N_CONTRAST, N_TSNE = 4, 3, 3
MEANS_COINCIDE = 1e-12          # npe_misspec._project_2d's rule for the contrast axis
TRUST_AXES = ((0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2))
GROUP_NULL_DRAWS = 500          # misspecification_gate's n_null
GROUP_CHOICES = 20              # misspecification_gate's n_window_choices
SIZE_LEVEL = 0.95               # the level of the size's band (ev_rec_metrics.gate_size)
SPACES = ("pca", "contrast")    # the planes of the witness and of the null map
FAITHFUL_RHO, RESOLVED = 0.9, 1.0       # witness_run._verdict's criterion
MIN_WITNESS_ROWS = 4            # witness_function's least number of simulated rows
MIN_BEYOND = 5                  # the two advices' least count
_COUNT_EPS = 1e-9               # binary roundoff of (n_null + 1) alpha and B (1 - level)
FIGURES = "figures"
_NO_FILE = "0" * 64             # `inputs`' digest of a model that is not set or not there

DIFFERS = ("The model's own gate judges each window, with every network of the ensemble and "
           "settings fixed in the model file. This test judges the recording, with one network "
           "and the settings chosen here. With the recording as one group, an outcome of no "
           "discrepancy is weak evidence: in a toy model with embeddings of length 1 (16 "
           "dimensions, 9 subregions of 4 windows, 200 reference and 200 null windows, level "
           "0.05), recordings moved by about 1 sd of the simulated cloud were rejected in 0.675, "
           "0.15 and 0.075 of 40 repetitions at window noise 0.5, 2 and 6.")
NO_PARAMETERS = ("The neighbours' parameters need the model's evaluation (Network diagnostics, "
                 "Load results)")

_P, _E = "processing.", "embeddings."
K_EXCLUDED = toolconfig.EXCLUDED
K_EXCLUDED_HERE, K_DROPPED = toolconfig.EXCLUDED_HERE, toolconfig.DROPPED_HERE
K_PERPLEXITY, K_TRUST = _E + "tsne.perplexity", _E + "tsne.trustworthiness_k"
K_FACTORS, K_N_REF = _E + "gate.factors", _E + "gate.n_reference"
K_N_NULL, K_ALPHA = _E + "gate.n_null", _E + "gate.alpha"
K_GRID, K_DRAWS, K_LEVEL = _E + "witness.grid", _E + "witness.n_null_draws", _E + "witness.level"
K_NEIGHBOURS = _E + "neighbours.k"


class EmbeddingsRefused(Refusal):
    """Something the Embeddings layout cannot do."""


# ------------------------------------------------------------------ the sources
def _pipeline():
    """The pipeline's modules, through _sources and the evaluation's _evalpath."""
    _sources.use("model", "evaluation")
    import _evalpath  # noqa: F401  (hpc/, the joint stages and the pipeline on sys.path)
    import ev_gate
    import ev_rec_metrics
    import ev_sample
    import joint_diagnostics
    import npe_misspec
    return types.SimpleNamespace(ev_gate=ev_gate, ev_rec_metrics=ev_rec_metrics,
                                 ev_sample=ev_sample, joint_diagnostics=joint_diagnostics,
                                 npe_misspec=npe_misspec)


def _first_line(exc):
    return (str(exc).splitlines() or [""])[0].strip() or type(exc).__name__


def _entry(project, subject):
    """The project's listing of the recording `subject`."""
    e = next((x for x in project.recordings() if x["subject"] == subject), None)
    if e is None:
        raise EmbeddingsRefused("Unknown recording", "%s is not a recording of the project"
                                % (subject,), "Its source may have been removed, renamed or "
                                "disconnected.")
    return e


def _model_path(project):
    """The bundle's path; EmbeddingsRefused "No model" without one."""
    m = project.describe(list_sources=False)["model"]
    if not m["path"]:
        raise EmbeddingsRefused("No model", "the project has no model",
                                "Choose the model's file on the front page.")
    if not m["found"]:
        raise EmbeddingsRefused("No model", "%s does not exist" % m["path"],
                                "The model's file was moved or deleted: choose it again.")
    return m["path"]


def _bundle(project):
    """The project's open bundle, one that takes recordings."""
    from sbitool import bundle as bundle_mod
    path = _model_path(project)
    try:
        b = bundle_mod.read(path)
    except (bundle_mod.BundleError, OSError) as exc:
        raise EmbeddingsRefused("The model cannot be read", _first_line(exc),
                                " ".join(str(exc).split()) or "The file is damaged.") from exc
    if b.manifest.get("extraction") is None:
        raise EmbeddingsRefused("The model takes no recording", "its file has no extraction",
                                "Such a model accepts windows only: nothing in it says how to "
                                "cut them from a recording.")
    return b


def _sim_sets(bundle):
    """(Z_ref, Z_rank, Z_null) of network MEMBER, float64."""
    g = bundle.gate_sets()
    return tuple(np.asarray(g[k][MEMBER], dtype=np.float64)
                 for k in ("z_ref", "z_rank", "z_null"))


def _inputs(project, subject):
    """{"source", "model"}: sha256. A model that is not set or not there has the
    digest _NO_FILE, so that existing records are stale and `states` still
    answers; `load` then refuses with "No model"."""
    m = project.describe(list_sources=False)["model"]
    return {"source": R.digest_source(project, _entry(project, subject)["path"]),
            "model": R.digest_source(project, m["path"]) if m["found"] else _NO_FILE}


# ------------------------------------------------------------------ the windows
def _windows(entry, manifest, cfg):
    """The recording cut by the bundle's extraction: {"windows" (n, W) f4, "ids",
    "T_rec" [s], "window_s" [s], "excluded", "excluded_absent", "dropped",
    "drop_absent", "subregion", "centres"}.

    entry: the project's listing of the recording r; cfg: the configuration in
    force, from which toolconfig.exclusions gives what r leaves out: the
    electrodes E_r ("excluded") before the partition (windows.subregions(exclude=)),
    the windows of the subregions whose centre is in D_r after it, as Posteriors
    removes them (windows.kept_subregions on the partition's centres, block E2).
    excluded_absent: the ids of the project's list r does not hold; "dropped":
    the centres of the subregions removed; drop_absent: the ids of D_r that are
    no centre. ids["subregion"] is j, the subregion's index in the partition before
    the removal (block E7); "subregion" and "centres", two lists of one length, the
    indices j of the subregions kept, increasing, and the ids of their centre
    electrodes."""
    from sbitool import recordings
    from sbitool import windows as WIN
    W = int(manifest["W"])
    try:
        r = WIN.from_file(manifest, entry["path"], entry["adapter"], dict(entry["options"]))
        rec, x, fs = r["recording"], r["x"], r["fs_ifr_hz"]
        win, ids, subs = r["windows"], r["ids"], r["subregions"]
        left_out = toolconfig.exclusions(cfg, entry["subject"], rec.spikes)
        out, drop = left_out["excluded"], left_out["dropped"]
        if out:
            ext = manifest["extraction"]
            subs = WIN.subregions(rec, ext, exclude=out)
            x, fs = WIN.traces(rec, subs, ext)
            win, ids = WIN.cut(x, W, fs)
        centres = [int(s.center) for s in subs]
        kept, drop_absent = WIN.kept_subregions(centres, drop)
        keep = np.isin(ids["subregion"], kept)
        win, ids = win[keep], {k: v[keep] for k, v in ids.items()}
    except WIN.NoWindow as exc:
        # from_file's message is the only place that gives K
        k = re.search(r"K = (\d+)", str(exc))
        raise _no_window(W, k.group(1) if k else "fewer") from exc
    except WIN.NoSubregion as exc:
        raise EmbeddingsRefused("No subregion is left", "every subregion is discarded",
                                "No other subregion is formed in the place of a discarded one, so "
                                "this recording has no window: keep at least one.",
                                key=K_DROPPED) from exc
    except WIN.WindowsError as exc:
        raise EmbeddingsRefused("The recording does not fit the model", _first_line(exc),
                                "The model's file says how a recording is cut into windows; "
                                "this one cannot be cut so.") from exc
    except (recordings.RecordingError, _sources.SourceError, OSError, TypeError) as exc:
        raise EmbeddingsRefused("The recording cannot be read", _first_line(exc),
                                "The file, its format or the source's options are not what "
                                "the reader expects.") from exc
    if win.shape[0] == 0:
        raise _no_window(W, x.shape[1])
    return {"windows": win, "ids": ids, "T_rec": float(rec.duration_s),
            "window_s": W / float(fs), "excluded": out,
            "excluded_absent": left_out["excluded_absent"],
            "dropped": sorted(set(drop) - set(drop_absent)), "drop_absent": drop_absent,
            "subregion": kept, "centres": [centres[j] for j in kept]}


def _no_window(W, K):
    return EmbeddingsRefused("No window fits the recording",
                             "W = %d bins, the recording has %s" % (W, K),
                             "The recording is shorter than one window of the model.")


# ------------------------------------------------------------------ the projections
def _signed(axes):
    """Each row with its entry of largest absolute value positive."""
    big = axes[np.arange(axes.shape[0]), np.argmax(np.abs(axes), axis=1)]
    return axes * np.where(big < 0, -1.0, 1.0)[:, None]


def linear_axes(z_sim, z_real):
    """The linear axes of the pooled cloud P = [Z_sim; Z_real] - mean.

    Returns {"mean" (d,), "pca_axes" (4, d), "contrast_axes" (3, d),
    "contrast_is_pca" bool}, rows orthonormal. PCA: the four leading right
    singular vectors of P. Contrast: a_1 = Delta / |Delta|, Delta =
    mean(Z_sim) - mean(Z_real); a_2, a_3 the two leading directions of P with
    a_1 projected out. |Delta| <= MEANS_COINCIDE: the first three PCA axes.
    Sign: the largest |entry| of each axis positive, a_1 excepted."""
    # Custom: npe_misspec._project_2d gives two axes and does not return them; the
    # third contrast axis is this tool's own extension (D-280 answer 21). The first
    # two equal the function's up to sign (T90e). numpy.linalg.svd does the work.
    pooled = np.concatenate([z_sim, z_real])
    mean = pooled.mean(axis=0)
    P = pooled - mean
    pca = _signed(np.linalg.svd(P, full_matrices=False)[2][:N_PCA])
    delta = z_sim.mean(axis=0) - z_real.mean(axis=0)
    size = float(np.linalg.norm(delta))
    if size <= MEANS_COINCIDE:
        return {"mean": mean, "pca_axes": pca, "contrast_axes": pca[:N_CONTRAST].copy(),
                "contrast_is_pca": True}
    a1 = delta / size
    rest = np.linalg.svd(P - np.outer(P @ a1, a1), full_matrices=False)[2][:N_CONTRAST - 1]
    return {"mean": mean, "pca_axes": pca, "contrast_axes": np.vstack([a1, _signed(rest)]),
            "contrast_is_pca": False}


def _held(Y, P):
    """The share of P's total variance on each axis of Y = P axes^T."""
    return (np.sum(Y ** 2, axis=0) / np.sum(P ** 2)).tolist()


def _spectrum(pipe, z):
    """(rank, share): the participation ratio of the covariance's eigenvalues
    (joint_diagnostics.effective_rank) and the eigenvalues' shares, decreasing;
    (None, NaN) for fewer than two rows, which have no covariance."""
    if z.shape[0] < 2:
        return None, np.full(z.shape[1], np.nan)
    ev = np.clip(np.linalg.eigvalsh(np.cov(z, rowvar=False))[::-1], 0.0, None)
    tot = ev.sum()
    return (float(pipe.joint_diagnostics.effective_rank(z)),
            ev / tot if tot > 0 else np.full(z.shape[1], np.nan))


def _check_sizes(perplexity, k, points):
    """The refusals of t-SNE's and the trustworthiness' own limits."""
    if not perplexity < points:
        raise EmbeddingsRefused("Perplexity too large", "%d for %d points" % (perplexity, points),
                                "t-SNE needs a perplexity below the number of points.",
                                key=K_PERPLEXITY,
                                values={"perplexity": perplexity, "points": points})
    if not k < points / 2:
        raise EmbeddingsRefused("Too many neighbours", "%d for %d points" % (k, points),
                                "The trustworthiness needs fewer neighbours than half the "
                                "points.", key=K_TRUST, values={"k": k, "points": points})


# ------------------------------------------------------------------ step `load`
def _reporter(ctx, *stages):
    return PG.null() if ctx.progress is None else \
        PG.Reporter("embeddings:" + ctx.step, stages, callback=ctx.progress)


def _compute_load(ctx):
    """The windows, their embeddings by every network, the projections of
    network MEMBER's with the simulations, the effective ranks.

    The array `subregion` (n,) i8 is g(j). In the summary, `subregion` (a list of R
    integers, increasing) the indices g of the subregions kept and `centres` (a list
    of R electrode ids) their centres: centres[i] is that of subregion[i]. The
    partition had R + len(`dropped`) subregions. A record written before block E7
    has neither list, and its array numbers the subregions that were LEFT: the same
    numbers when its `dropped` is empty, others when not. It stays done; no step
    here reads more of the array than which windows share a subregion."""
    from sbitool import bundle as bundle_mod
    from sbitool import model
    b = _bundle(ctx.project)
    man = b.manifest
    M = int(man["M"])
    rep = _reporter(ctx, "windows", "networks", "projections")
    rep.start("windows", total=1)
    w = _windows(_entry(ctx.project, ctx.subject), man, ctx.cfg)
    rep.update(done=1)
    ctx.check()
    z_ref, z_rank, z_null = _sim_sets(b)
    z_sim = np.concatenate([z_ref, z_rank, z_null])
    n, N_sim, d = w["windows"].shape[0], z_sim.shape[0], z_sim.shape[1]
    perplexity, k = ctx.params[K_PERPLEXITY], ctx.params[K_TRUST]
    _check_sizes(perplexity, k, N_sim + n)
    if d < N_PCA:
        raise EmbeddingsRefused("Embedding too small", "%d dimensions, the map needs %d"
                                % (d, N_PCA), "The map shows four principal axes.")

    pipe = _pipeline()
    rep.start("networks", total=M)
    try:
        members = model.load(b)
    except bundle_mod.BundleError as exc:
        raise EmbeddingsRefused("The model cannot be read", _first_line(exc),
                                "A network's saved state does not fit the model's file."
                                ) from exc
    z = []
    for member in members:
        ctx.check()
        z.append(pipe.ev_sample.embed(member, w["windows"], int(man["sample"]["batch_rows"])))
        rep.update(advance=1)
    z = np.stack(z)
    ctx.check()

    from sklearn.manifold import TSNE, trustworthiness
    rep.start("projections", total=2)
    z_real = z[MEMBER].astype(np.float64)
    ax = linear_axes(z_sim, z_real)
    P = np.concatenate([z_sim, z_real]) - ax["mean"]
    Y_pca, Y_con = P @ ax["pca_axes"].T, P @ ax["contrast_axes"].T
    rep.update(done=1)
    Y_tsne = TSNE(n_components=N_TSNE, perplexity=perplexity, init="pca",
                  random_state=SEED).fit_transform(P).astype(np.float64)
    ctx.check()
    trust = {"".join(map(str, c)): float(trustworthiness(P, Y_tsne[:, c], n_neighbors=k))
             for c in TRUST_AXES}
    rank_sim, share_sim = _spectrum(pipe, z_sim)
    rank_real, share_real = _spectrum(pipe, z_real)
    ids = w["ids"]
    arrays = {"z": z, "subregion": ids["subregion"], "window_idx": ids["window_idx"],
              "t_start_s": ids["t_start_s"], "mean": ax["mean"], "pca_axes": ax["pca_axes"],
              "contrast_axes": ax["contrast_axes"], "share_sim": share_sim,
              "share_real": share_real}
    for name, Y in (("pca", Y_pca), ("contrast", Y_con), ("tsne", Y_tsne)):
        arrays[name + "_sim"], arrays[name + "_real"] = Y[:N_sim], Y[N_sim:]
    summary = {"rec": ctx.subject, "member": MEMBER, "M": M, "d": d, "n": n,
               "R": int(np.unique(ids["subregion"]).size), "W": int(man["W"]),
               "window_s": w["window_s"], "T_rec": w["T_rec"],
               "N_ref": len(z_ref), "N_rank": len(z_rank), "N_null": len(z_null),
               "held_pca": _held(Y_pca, P), "held_contrast": _held(Y_con, P),
               "contrast_is_pca": ax["contrast_is_pca"], "trust": trust,
               "rank_sim": rank_sim, "rank_real": rank_real, "extraction": man["extraction"],
               "excluded": w["excluded"], "excluded_absent": w["excluded_absent"],
               "dropped": w["dropped"], "drop_absent": w["drop_absent"],
               "subregion": w["subregion"], "centres": w["centres"]}
    rep.finish()
    return arrays, summary, ()


# ------------------------------------------------------------------ step `test`
def group_test(reference, pool, z_real, groups, bandwidths, rng, n_null=GROUP_NULL_DRAWS,
               n_choices=GROUP_CHOICES):
    """The recording-level test with groups (npe_misspec._one_gate's group-aware
    part, given the two simulated sets).

    reference (N_r, d), pool (N_0, d): simulated rows of disjoint networks;
    z_real (n, d), groups (n,): the windows and their group, R distinct groups;
    bandwidths (S,): the kernel's sigma_s; rng a numpy Generator.

    One choice = one window drawn at random from each group; its statistic is
    MMD^2(those R rows, reference). Null: n_null draws of R rows of the pool
    (with replacement only when N_0 < R). Returns (null (n_null,), mmd
    (n_choices,), p (n_choices,)), p = (1 + #{null >= mmd}) / (1 + n_null)."""
    # Custom: a composition of npe_misspec._self_term, mmd2_multiscale and _pvalue, not a
    # call of misspecification_gate: that function takes no bandwidth factors, splits ONE
    # simulated set at random (which would mix networks between reference and null, kept
    # disjoint in the model file) and does not return its null, which the panel draws. The
    # draws of rng come in _one_gate's order: given its split, its numbers exactly (T90b).
    NM = _pipeline().npe_misspec
    groups = np.asarray(groups)
    rows = [np.flatnonzero(groups == g) for g in dict.fromkeys(groups.tolist())]
    n_groups, n_pool = len(rows), pool.shape[0]
    kaa = NM._self_term(reference, bandwidths)
    null = np.array([NM.mmd2_multiscale(
        reference, pool[rng.choice(n_pool, size=n_groups, replace=n_pool < n_groups)],
        bandwidths, kaa) for _ in range(n_null)])
    mmd = np.empty(n_choices)
    for c in range(n_choices):
        pick = np.array([g[rng.integers(0, g.size)] for g in rows])
        mmd[c] = NM.mmd2_multiscale(reference, z_real[pick], bandwidths, kaa)
    return null, mmd, np.array([NM._pvalue(v, null) for v in mmd])


def discrepancy(z_ref, z_null, z_real, groups, factors, alpha, seed=SEED):
    """The discrepancy test of a recording, both forms (ruling P1).

    z_ref = Z_r (N_r, d); z_null (n_null, d); z_real (n, d); groups (n,) the
    subregion g(j); factors (S,) the c_s; alpha the level. Returns (arrays,
    summary).

    Per window: t_j = MMD^2({z_j}, Z_r) (ev_gate.member_statistic), t_b the
    same for each null row, p_j = (1 + #{b : t_b >= t_j}) / (1 + n_null),
    flagged when p_j < alpha.
    The recording as one group: T = median_j t_j, p_one = median_j p_j.
    Its subregions as groups: `group_test`; mmd_group, p_group the medians over
    the choices, reject_fraction the share of choices with p < alpha.
    k_flag the flagged windows, k_crit the 1 - alpha quantile of Bin(n, alpha),
    size_lo, size_hi the band of the per-window size (None when n_null is too
    small for one): recorded beside the count, no verdict is read from it
    (ruling P11: windows of one culture are not independent)."""
    from scipy.stats import binom
    pipe = _pipeline()
    n, n_null = z_real.shape[0], z_null.shape[0]
    t_all, bw, med = pipe.ev_gate.member_statistic(z_ref, np.concatenate([z_null, z_real]),
                                                   factors)
    t_null, t = t_all[:n_null], t_all[n_null:]
    p = np.array([pipe.npe_misspec._pvalue(v, t_null) for v in t])
    flag = p < alpha
    g_null, g_mmd, g_p = group_test(z_ref, z_null, z_real, groups, bw,
                                    np.random.default_rng(seed))
    size = pipe.ev_rec_metrics.gate_size(alpha, n_null, SIZE_LEVEL)
    arrays = {"t": t, "p": p, "flag": flag, "t_null": t_null, "bandwidths": bw,
              "group_null": g_null, "group_mmd": g_mmd, "group_p": g_p}
    summary = {"med": med, "T": float(np.median(t)), "p_one": float(np.median(p)),
               "mmd_group": float(np.median(g_mmd)), "p_group": float(np.median(g_p)),
               "reject_fraction": float(np.mean(g_p < alpha)),
               "R": int(np.unique(groups).size), "n": n, "k_flag": int(flag.sum()),
               "share_flagged": float(flag.mean()), "k_crit": int(binom.ppf(1 - alpha, n, alpha)),
               "size_lo": size["size_lo"], "size_hi": size["size_hi"],
               "crit": float(np.quantile(t_null, 1 - alpha)), "alpha": float(alpha),
               "n_reference_used": int(z_ref.shape[0]), "n_null_used": n_null}
    return arrays, summary


def verdict(summary):
    """The recording's verdict of a `test` record's summary, read through
    VERDICT_FROM: {"from", "p", "alpha", "discrepant"}, discrepant iff p <
    alpha. Not recorded: a change of the constant needs no new run.

    With the recording as one group, "not discrepant" is weak evidence: in the smoke
    test's toy model (unit vectors in R^16, one culture of 9 subregions x 4 windows,
    N_r = n_null = 200, alpha = 0.05), a recording shifted by 2 u, |u| = 1, and put back
    on the sphere (its mean displaced by about 1 sd of the cloud) had p_one < alpha in
    0.675, 0.15 and 0.075 of 40 repetitions at window noise 0.5, 2 and 6."""
    p, alpha = summary[VERDICT_FROM], summary["alpha"]
    return {"from": VERDICT_FROM, "p": p, "alpha": alpha, "discrepant": bool(p < alpha)}


def _factors(params):
    return [float(c) for c in params[K_FACTORS].split(",")]


def _real(ctx):
    """(Z_real (n, d) f8, g (n,)) of the `load` record."""
    a = ctx.need("embeddings", "load")["arrays"]
    return a["z"][MEMBER].astype(np.float64), a["subregion"]


def _compute_test(ctx):
    rep = _reporter(ctx, "test")
    rep.start("test")
    z_ref, _z_rank, z_null = _sim_sets(_bundle(ctx.project))
    z_real, sub = _real(ctx)
    ctx.check()
    arrays, summary = discrepancy(z_ref[:ctx.params[K_N_REF]], z_null[:ctx.params[K_N_NULL]],
                                  z_real, sub, _factors(ctx.params), ctx.params[K_ALPHA])
    summary.update(rec=ctx.subject, member=MEMBER, differs=DIFFERS)
    rep.finish()
    return arrays, summary, ()


# ------------------------------------------------------------------ steps `witness`, `nullmap`
def _check_witness_rows(n):
    if n < MIN_WITNESS_ROWS:
        raise EmbeddingsRefused("Too few simulations", "%d in the model file" % n,
                                "The witness splits the simulated windows in two halves and "
                                "needs at least %d." % MIN_WITNESS_ROWS)


def _witness_sets(ctx, params):
    """(Z_w, Z_real, g, bandwidths). Z_w = [Z_rank; Z_null]: both functions split
    it at random into a reference and a pool, and these two sets hold at most
    rows_per_donor rows of a simulated network, while Z_ref may hold several,
    which the split would put on both sides. The bandwidths are the test's."""
    z_ref, z_rank, z_null = _sim_sets(_bundle(ctx.project))
    z_w = np.concatenate([z_rank, z_null])
    _check_witness_rows(z_w.shape[0])
    z_r = z_ref[:params[K_N_REF]]
    bw = _pipeline().npe_misspec.bandwidth_grid(z_r, z_r[:0], factors=_factors(params))
    z_real, sub = _real(ctx)
    return z_w, z_real, sub, bw


def _with_figures(ctx, draw):
    """draw(folder) -> (arrays, summary, [PNG paths]) in a temporary folder inside
    the record's, then the PNGs renamed into <record dir>/figures/ as the last
    act: a cancel or an exception leaves the older ones."""
    os.makedirs(ctx.record_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".tmp-", dir=ctx.record_dir)
    try:
        arrays, summary, pngs = draw(tmp)
        ctx.check()
        os.makedirs(os.path.join(ctx.record_dir, FIGURES), exist_ok=True)
        files = []
        for p in pngs:
            files.append(os.path.join(ctx.record_dir, FIGURES, os.path.basename(p)))
            os.replace(p, files[-1])
        return arrays, summary, files
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _finite(x):
    x = float(x)
    return x if math.isfinite(x) else None


def _compute_witness(ctx):
    """npe_misspec.witness_heatmaps as it is (field "lift"), for the planes SPACES.
    `<sp>_g` (grid, grid), row = y, column = x, on the axes `<sp>_x`, `<sp>_y`;
    `<sp>_sim`, `<sp>_real` the points' coordinates on THAT plane (fitted on half of
    Z_w and the recording, so not `load`'s). rho: the correlation over the points of
    the field at their projection with the field at themselves; scope: the median
    off-plane distance over each sigma_s; faithful iff rho >= FAITHFUL_RHO and
    min(scope) <= RESOLVED."""
    rep = _reporter(ctx, "witness")
    rep.start("witness")
    z_w, z_real, _sub, bw = _witness_sets(ctx, ctx.params)
    ctx.check()

    def draw(folder):
        saved = _pipeline().npe_misspec.witness_heatmaps(
            z_w, z_real, folder, bandwidths=bw, methods=SPACES, field="lift",
            grid=ctx.params[K_GRID], seed=SEED, n_fit_max=ctx.params[K_N_REF])
        arrays, spaces = {}, {}
        with np.load(saved["arrays"], allow_pickle=False) as f:
            for sp in SPACES:
                XX, Y = f[sp + "_XX"], f[sp + "_coords"]
                n_sim = Y.shape[0] - z_real.shape[0]
                arrays.update({sp + "_g": f[sp + "_field_sum"].reshape(XX.shape),
                               sp + "_x": XX[0], sp + "_y": f[sp + "_YY"][:, 0],
                               sp + "_sim": Y[:n_sim], sp + "_real": Y[n_sim:]})
                rho, scope = _finite(f[sp + "_rho_sum"]), f[sp + "_resid_over_sigma"]
                spaces[sp] = {"rho": rho, "scope": scope.tolist(),
                              "faithful": bool(rho is not None and rho >= FAITHFUL_RHO
                                               and scope.min() <= RESOLVED),
                              "var_frac": _finite(f[sp + "_var_frac"])}
        summary = dict(spaces, rec=ctx.subject, member=MEMBER, bandwidths=bw.tolist())
        return arrays, summary, [saved["heat_" + sp] for sp in SPACES]

    out = _with_figures(ctx, draw)
    rep.finish()
    return out


def _compute_nullmap(ctx):
    """npe_misspec.witness_null_map as it is, for the planes SPACES, with the
    witness's own settings (same plane and grid) and the groups NULLMAP_GROUPS,
    named in the summary's `groups`.

    `<sp>_obs` the observed field, `<sp>_z` its standardised form, `<sp>_rel` =
    obs / t_neg where obs < 0, obs / t_pos elsewhere, t_neg and t_pos the
    family-wise thresholds of max(-g) and max(g) at witness.level; n_neg, n_pos the
    cells with obs < -t_neg, obs > t_pos; subregions: each group's mean value over
    the window choices and its flag, value < -point_t_neg; with the recording as one
    group a single entry, whose `subregion` is None; with its subregions as groups
    `subregion` is g and the summary has `centres`, the `load` record's (None from a
    record written before block E7). No verdict is taken from the map:
    its plane is fitted on the recording too, so well-specified recordings have marked
    cells more often than 1 - level (see NULLMAP_GROUPS)."""
    rep = _reporter(ctx, "maps")
    rep.start("maps", total=len(SPACES))
    wit = ctx.need("embeddings", "witness")["params"]
    z_w, z_real, sub, bw = _witness_sets(ctx, wit)
    one = {"one": True, "subregions": False}[NULLMAP_GROUPS]
    groups = np.zeros_like(sub) if one else sub

    def draw(folder):
        arrays, spaces, pngs = {}, {}, []
        for sp in SPACES:
            ctx.check()
            _res, saved = _pipeline().npe_misspec.witness_null_map(
                z_w, z_real, folder, groups=groups, method=sp, bandwidths=bw,
                n_null=ctx.params[K_DRAWS], grid=wit[K_GRID], level=ctx.params[K_LEVEL],
                seed=SEED, n_fit_max=wit[K_N_REF])
            pngs.append(saved["null_map"])
            with np.load(saved["arrays"], allow_pickle=False) as f:
                XX, obs = f["XX"], f["obs"]
                t_neg, t_pos = float(f["t_neg"]), float(f["t_pos"])
                arrays.update({sp + "_obs": obs.reshape(XX.shape),
                               sp + "_rel": np.where(obs < 0, obs / t_neg,
                                                     obs / t_pos).reshape(XX.shape),
                               sp + "_z": f["zmap"].reshape(XX.shape),
                               sp + "_x": XX[0], sp + "_y": f["YY"][:, 0]})
                spaces[sp] = {"t_neg": t_neg, "t_pos": t_pos,
                              "n_neg": int(np.sum(obs < -t_neg)),
                              "n_pos": int(np.sum(obs > t_pos)),
                              "point_t_neg": float(f["point_t_neg"]),
                              "subregions": [{"subregion": None if one else int(g),
                                              "value": float(v),
                                              "flag": bool(b)} for g, v, b in
                                             zip(f["group_names"], f["group_v"],
                                                 f["group_flag"])]}
            rep.update(advance=1)
        summary = dict(spaces, rec=ctx.subject, member=MEMBER, groups=NULLMAP_GROUPS)
        if not one:
            summary["centres"] = ctx.need("embeddings", "load")["summary"].get("centres")
        return arrays, summary, pngs

    out = _with_figures(ctx, draw)
    rep.finish()
    return out


# ------------------------------------------------------------------ step `nbrs`
def _compute_nbrs(ctx):
    """`index` (n, k) the rows of Z_sim nearest to each window, `distance` (n, k)
    Euclidean in all d dimensions, increasing; ref = median_i min_{i' != i}
    |z_i - z_i'| over Z_sim."""
    from sklearn.neighbors import NearestNeighbors
    z_sim = np.concatenate(_sim_sets(_bundle(ctx.project)))
    k = ctx.params[K_NEIGHBOURS]
    if z_sim.shape[0] < max(k, 2):
        raise EmbeddingsRefused("Too few simulations", "%d in the model file" % z_sim.shape[0],
                                "%d nearest simulations were asked for." % k, key=K_NEIGHBOURS)
    nn = NearestNeighbors(n_neighbors=k).fit(z_sim)
    distance, index = nn.kneighbors(_real(ctx)[0])
    own = nn.kneighbors(n_neighbors=1)[0]           # each simulation's nearest OTHER one
    return ({"index": index.astype(np.int64), "distance": distance},
            {"rec": ctx.subject, "member": MEMBER, "k": k, "ref": float(np.median(own))}, ())


# ------------------------------------------------------------------ the layout
_LOAD = ("embeddings", "load")
LAYOUT = stepping.Layout(
    "embeddings", "Embeddings",
    (stepping.Step("load", "Embeddings and projections", (),
                   (K_PERPLEXITY, K_TRUST, K_EXCLUDED, K_EXCLUDED_HERE, K_DROPPED)),
     stepping.Step("test", "Discrepancy test", (_LOAD,),
                   (K_FACTORS, K_N_REF, K_N_NULL, K_ALPHA)),
     stepping.Step("witness", "Witness", (_LOAD,), (K_FACTORS, K_N_REF, K_GRID)),
     stepping.Step("nullmap", "Null-referenced map", (("embeddings", "witness"),),
                   (K_DRAWS, K_LEVEL)),
     stepping.Step("nbrs", "Nearest simulations", (_LOAD,), (K_NEIGHBOURS,))),
    _inputs,
    {"load": _compute_load, "test": _compute_test, "witness": _compute_witness,
     "nullmap": _compute_nullmap, "nbrs": _compute_nbrs},
    None)


def run(project, subject, step, params=None, progress=None, cancel=None, route="local"):
    """Runs one step and writes its record (stepping.run)."""
    return stepping.run(LAYOUT, project, subject, step, params, progress, cancel, route)


def states(project, subject):
    """{step id: {"state", "reasons"}} (stepping.states)."""
    return stepping.states(LAYOUT, project, subject)


def read(project, subject, step):
    """The step's record with its arrays, or None (results.read)."""
    return R.read(project, LAYOUT.layout, subject, step)


# ------------------------------------------------------------------ joined at reading
def neighbour_parameters(project, subject):
    """(n, k, p) f8: the parameters, in the unit box, of the neighbours of the
    `nbrs` record, from the record diagnostics:heldout (gate_theta_ref, _rank,
    _null, the parameters of the rows of Z_sim in its order). None without
    either record, when the held-out set holds no gate rows (computed from a
    bank), or when the two records are of different models: the panel then shows
    the distances and says NO_PARAMETERS."""
    nbrs = read(project, subject, "nbrs")
    held = R.read(project, "diagnostics", None, "heldout")
    if nbrs is None or held is None or held["inputs"].get("model") != nbrs["inputs"]["model"]:
        return None
    parts = [held["arrays"].get("gate_theta_" + s) for s in ("ref", "rank", "null")]
    if any(a is None for a in parts):
        return None
    return np.concatenate(parts)[nbrs["arrays"]["index"]]


def overlay(project, subject, other):
    """{"pca": (n', 4), "contrast": (n', 3)}: the n' windows of the recording
    `other` on the linear axes of `subject` (ruling P10), (z - mean) axes^T.
    t-SNE has none: it cannot place new points."""
    recs = []
    for s in (subject, other):
        r = read(project, s, "load")
        if r is None:
            raise EmbeddingsRefused(LAYOUT.steps[0].name, "%s: not run" % s,
                                    "Run that step for both recordings first.")
        recs.append(r)
    if recs[0]["inputs"]["model"] != recs[1]["inputs"]["model"]:
        raise EmbeddingsRefused(LAYOUT.steps[0].name, "%s: run with another model" % other,
                                "Embeddings of two models have no common axes.")
    a, z = recs[0]["arrays"], recs[1]["arrays"]["z"][MEMBER].astype(np.float64)
    return {sp: (z - a["mean"]) @ a[sp + "_axes"].T for sp in SPACES}


# ------------------------------------------------------------------ problems
def model_values(manifest):
    """{processing key: the value the bundle's extraction gives it}, in
    toolconfig's stored form. The detection and the preprocessing only when the
    bundle has a detection: without one it takes spike trains and says nothing
    of them. The band-pass's order and the reference's grouping only when the
    step is there."""
    ext, x = manifest["extraction"], _P + "extraction."
    out = {x + k: ext.get(k) for k in ("mfr_threshold_hz", "mfr_max_hz", "n_subsets",
                                       "electrodes_per_subset", "w_size_s", "gaussian_window_s")}
    out[_P + "windows.window_bins"] = manifest["W"]
    if ext["detection"] is not None:
        out.update({x + "detection." + k: v for k, v in ext["detection"].items()})
        steps = {s["name"]: s["params"] for s in ext.get("preprocessing") or ()}
        band, ref = steps.get("bandpass_filter"), steps.get("common_reference")
        out[x + "preprocessing.bandpass_filter"] = toolconfig.BANDPASS_OFF if band is None \
            else "%g-%g" % (band["freq_min"], band["freq_max"])
        out[x + "preprocessing.common_reference.operator"] = toolconfig.REFERENCE_NONE \
            if ref is None else ref["operator"]
        if band is not None:
            out[x + "preprocessing.bandpass_filter.filter_order"] = band["filter_order"]
        if ref is not None:
            out[x + "preprocessing.common_reference.by"] = ref["by"]
    return out


def _shown(v):
    return "none" if v is None else str(v)


def problems(project, subject, params=None):
    """The problems of the current values (problems.problem dicts), no step run:
    the refusals known beforehand; the
    advices on the two nulls; one advice per processing key whose value is not
    the bundle's (answer 16); the discarded subregions that no longer exist
    (block E1), known from the record of `load` when it is done: no recording
    is opened here. `params` as `run` takes them."""
    cfg = stepping.config(project, params)
    out, b, n_null = [], None, cfg[K_N_NULL]
    try:
        _entry(project, subject)
        b = _bundle(project)
    except EmbeddingsRefused as exc:
        out.append(exc.as_problem())
    if b is not None:
        z_ref, z_rank, z_null = _sim_sets(b)
        n_null = min(n_null, len(z_null))
        done = R.read_record(project, LAYOUT.layout, subject, "load")
        n = done["summary"]["n"] if done else 1         # at least one window, until it has run
        for check in (lambda: _check_sizes(cfg[K_PERPLEXITY], cfg[K_TRUST],
                                           len(z_ref) + len(z_rank) + len(z_null) + n),
                      lambda: _check_witness_rows(len(z_rank) + len(z_null))):
            try:
                check()
            except EmbeddingsRefused as exc:
                out.append(exc.as_problem())
        absent = done["summary"].get("drop_absent") if done else None
        if absent and stepping.states(LAYOUT, project, subject, cfg)["load"]["state"] == "done":
            out.append(toolconfig.drop_absent_problem(absent))
    if (n_null + 1) * cfg[K_ALPHA] < MIN_BEYOND - _COUNT_EPS:
        out.append(problem("Small null for the level", "fewer than 5 null values beyond the level",
                           "The p-value of a window near the level rests on few simulated "
                           "windows: use more of them, or a higher level.", key=K_N_NULL,
                           severity="advise", values={"n_null": n_null, "alpha": cfg[K_ALPHA],
                                                      "min_beyond": MIN_BEYOND}))
    if cfg[K_DRAWS] * (1 - cfg[K_LEVEL]) < MIN_BEYOND - _COUNT_EPS:
        out.append(problem("Few draws for the threshold",
                           "fewer than 5 draws beyond the family-wise level",
                           "The map's thresholds rest on few null draws: use more draws, or a "
                           "lower level.", key=K_DRAWS, severity="advise",
                           values={"draws": cfg[K_DRAWS], "level": cfg[K_LEVEL],
                                   "min_beyond": MIN_BEYOND}))
    if b is not None:
        for key, theirs in model_values(b.manifest).items():
            ours, theirs = cfg[key], toolconfig.normalise(key, theirs)
            if ours != theirs:
                out.append(problem("Processing differs from the model", "%s: %s here, %s in the "
                                   "model" % (key, _shown(ours), _shown(theirs)),
                                   "The windows embedded here are cut with the model's value, "
                                   "not with Processing's.", key=key, severity="advise"))
    return out
