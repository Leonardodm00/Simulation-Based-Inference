"""Block 88: the Network diagnostics engine (specs/SPEC.md, "Block 88" with
the orchestrator's rulings of 2026-12-22; D-280 answers 6, 7, 12; D-306).

The checks of a model on simulations held out from its training. The held-out
arrays come from the model's evaluation (load_evaluation, the default) or are
computed here from a bank of simulations (compute_heldout); both write the
record `heldout`, which the eleven steps read. The records are the model's:
subject None. The numbers are the pipeline's own functions' (npe_diagnostics,
npe_local, joint_diagnostics, replicate_statistic, ev_metrics, ev_sample),
imported through sbitool._sources; what is written here is marked `# Custom:`.

Notation
    M, p        the model's networks (members); its parameters, in the prior's
                unit box, on which the prior is uniform (dimensionless)
    x, theta*   a held-out window and the parameters it was simulated with
    n, n_d      all held-out rows; the DRAW rows, those with stored draws
    n_post      the stored posterior draws of a draw row, n_post / M of each
                member
    i = 1..N    the CALIBRATION rows: the first row of each simulated network
                ("donor"), theta*_i in the open box (0, 1)^p. One row per
                network, because rows that share theta* are not independent
                and every band below is for independent rows (D-306)
    S           `diagnostics.draws.per_observation`: theta_i^(s), s = 1..S,
                the first S / M stored draws of each member, distributed as
                q_E(theta | x_i), the equal-weight mixture of the members'
                q_m(theta | x_i); log densities in nats
    k = 1..p    a parameter; theta*_ik its true value for row i
    G           the 51 levels 0, 0.02, ..., 1 (GRID)
    L           a level in (0, 1)
    eps(N, L)   sqrt(ln(2 / (1 - L)) / (2 N)), the Dvoretzky-Kiefer-Wolfowitz
                half-width of a simultaneous band at level L for the empirical
                distribution of N independent values
    z_i         (d_z,) the embedding of x_i by member MEMBER + 1

Only the step `replicate` uses a network's second draw row.

Array shapes and units: HELDOUT_ARRAYS for the record `heldout`, each step's
docstring for its own. NaN in an array and None in a summary stand for a value
that does not exist.

Pure ASCII, LF only.
"""

import glob
import json
import os
import types
import zipfile
import zlib

import numpy as np

from sbitool import _sources, results, stepping, toolconfig
from sbitool import cache
from sbitool import progress as PG
from sbitool.problems import Refusal, problem

LAYOUT_ID, LAYOUT_NAME = "diagnostics", "Network diagnostics"
HELDOUT = "heldout"
MEMBER = 0                       # the network whose embedding is shown and used (ruling P6)
SEED = 0                         # the pipeline functions' own default seed
GRID = np.round(np.linspace(0.0, 1.0, 51), 10)          # G, the curves' levels (the frame's)
DIFF_GRID = np.round(np.linspace(0.0, 1.0, 101), 10)    # where F_k(u) - u is given (the frame's)
RECOVERY_QUANTILES = (0.1, 0.5, 0.9)
SPREAD_QUANTILES = (0.1, 0.9)    # contraction's spread over the rows
LOCAL_N_NULL = 200               # null replicates of local_coverage_test (its default)
LOCAL_K_MIN = 5                  # local_coverage_test refuses a smaller neighbourhood
N_COMPONENTS = 3                 # principal components of the embedding
N_THIRDS = 3                     # classes made of a parameter when the bank has none
REPLICATE_BINS, REPLICATE_RANGE = 24, (-1.5, 1.5)       # histogram of log10(T / p_eff)
T_FLOOR = 1e-12                  # T <= 0 (after the correction) enters the logarithm as this
FLOAT_TOL = 1e-12                # equality of shares and of counts / k, roundoff only
ROWS_PER_BIN = 20                # advice: fewer rows per rank bin
LOCAL_SHARE = 4                  # advice: a neighbourhood above N / LOCAL_SHARE
# the words of a failed rank test, by the thresholds of npe_diagnostics._rank_uniformity:
# the mean rank fraction, then the mean distance of u from 1/2
SHAPE_MEAN_LOW, SHAPE_MEAN_HIGH = 0.40, 0.60
SHAPE_CENTRE_NARROW, SHAPE_CENTRE_BROAD = 0.27, 0.23

BY_SPLIT, BY_OTHER = "report split", "another bank"     # the summary's heldout_by

# the arrays of the record `heldout`: name -> (shape, dtype); both routes
HELDOUT_ARRAYS = {
    "rows": ("(n_d,)", "int64"),                 # the bank's rows
    "donor": ("(n_d,)", "int64"), "well": ("(n_d,)", "int64"), "cls": ("(n_d,)", "int64"),
    "calib": ("(n_d,)", "bool"),                 # the first row of its network
    "in_box": ("(n_d,)", "bool"),                # theta* in the open box
    "theta": ("(n_d, p)", "float64"),            # theta*, unit box
    "logq_ref": ("(n_d,)", "float64"),           # log q_E(theta* | x) [nats], -inf out of the box
    "logq_ref_members": ("(n_d, M)", "float64"),
    "draws": ("(n_d, n_post, p)", "float32"),    # unit box
    "draw_member": ("(n_post,)", "int64"),       # the member that made each draw
    "logq_draws": ("(n_d, n_post)", "float32"),      # log q_E at each draw [nats]
    "logq_draws_own": ("(n_d, n_post)", "float32"),  # log q_m of the member that made it [nats]
    "stats": ("(n_d, 8)", "float32"),            # the window's eight statistics
    "z": ("(M, n_d, d_z)", "float32"),           # the members' embeddings
    "all_logq_ref": ("(n,)", "float64"),         # as logq_ref, for every held-out row
    "all_logq_ref_members": ("(n, M)", "float64"),
    "all_in_box": ("(n,)", "bool"),
}
# from an evaluation only (for block 90): theta* of the bundle's gate rows, in the gate sets'
# own order; name -> the role in the evaluation's gate_role (ev_gate.ROLE_REF, RANK, NULL)
GATE_ARRAYS = (("gate_theta_ref", "ROLE_REF"), ("gate_theta_rank", "ROLE_RANK"),
               ("gate_theta_null", "ROLE_NULL"))

K_SET = "diagnostics.heldout.set"
K_DRAWS = "diagnostics.draws.per_observation"
K_COVERAGE = "diagnostics.coverage.band_level"
K_SBC_BINS = "diagnostics.sbc.bins"
K_SBC_LEVEL = "diagnostics.sbc.band_level"
K_SBC_FAMILY = "diagnostics.sbc.family_level"
K_TARP = "diagnostics.tarp.band_level"
K_CONTRACTION = "diagnostics.contraction.threshold"
K_LOCAL_K = "diagnostics.local.n_neighbors"
K_LOCAL_LEVEL = "diagnostics.local.band_level"
K_VARIANCE = "diagnostics.embedding.variance_fraction"
K_INFO = "diagnostics.information.threshold"
K_CORRECT = "diagnostics.replicate.correct_mc"


class DiagnosticsRefused(Refusal):
    """What the Network diagnostics engine refuses (block 88)."""


# ------------------------------------------------------------------ sources
def _pipeline():
    """The pipeline's modules, through _sources (model and evaluation groups)."""
    _sources.use("model", "evaluation")
    import _evalpath  # noqa: F401  (the pipeline's config and stages on sys.path)
    import ev_gate
    import ev_metrics
    import ev_plan
    import ev_rec_data
    import ev_rec_sample
    import ev_sample
    import ev_simulate
    import joint_diagnostics
    import npe_diagnostics
    import npe_local
    import replicate_statistic
    import run_joint_arms
    return types.SimpleNamespace(
        ev_gate=ev_gate, ev_metrics=ev_metrics, ev_plan=ev_plan, ev_rec_data=ev_rec_data,
        ev_rec_sample=ev_rec_sample, ev_sample=ev_sample, ev_simulate=ev_simulate,
        JD=joint_diagnostics, ND=npe_diagnostics, NL=npe_local, RS=replicate_statistic,
        R=run_joint_arms)


def _model_path(project):
    """The path of the project's model file; refused "No model" without one."""
    m = project.describe(list_sources=False)["model"]
    if m["path"] is None:
        what = "Choose the model file of this project first."
    elif not m["found"]:
        what = "%s, the model file the project names, does not exist." % m["path"]
    else:
        return m["path"]
    raise DiagnosticsRefused("No model", "the project has no model file", what)


def _bundle(project):
    """The project's model, a bundle.Bundle; a file that is not one is refused."""
    from sbitool import bundle
    path = _model_path(project)
    try:
        return bundle.read(path)
    except (bundle.BundleError, OSError) as exc:
        raise DiagnosticsRefused("The model file", "the project's model file cannot be read",
                                 str(exc))


def _simulations_path(project, label):
    """The folder of the simulations source `label`, or None."""
    for s in project.describe(list_sources=False)["sources"]["simulations"]:
        if s["label"] == label:
            return s["path"]
    return None


def _model_inputs(project):
    return {"model": results.digest_source(project, _model_path(project))}


def _inputs(project, subject):
    """{"model": sha256} and, when the held-out arrays were computed from a
    bank, {"sim:<label>": sha256} of that bank. A bank that is no longer in the
    project or on the disk is not compared (the arrays do not need it), and
    neither is an evaluation's folder."""
    out = _model_inputs(project)
    rec = results.read_record(project, LAYOUT_ID, None, HELDOUT)
    for name in (rec["inputs"] if rec is not None else ()):
        if name.startswith(results.SIM_PREFIX):
            path = _simulations_path(project, name[len(results.SIM_PREFIX):])
            if path is not None and os.path.exists(path):
                out[name] = results.digest_source(project, path)
    return out


# ------------------------------------------------------------------ helpers
def _num(v):
    """float(v), None when it is not finite (summaries are plain JSON)."""
    v = float(v)
    return v if np.isfinite(v) else None


def _nums(a):
    return [_num(v) for v in np.asarray(a).ravel()]


def dkw_halfwidth(n, level):
    """eps(n, level) = sqrt(ln(2 / (1 - level)) / (2 n)), n >= 1 independent
    values, level in (0, 1); dimensionless."""
    # Custom: one line; no pipeline function gives it and statsmodels is not a dependency.
    # scipy.stats.kstwo.ppf(level, n) is the exact, slightly narrower half-width (ruling P12).
    return float(np.sqrt(np.log(2.0 / (1.0 - level)) / (2.0 * n)))


def _curve_summary(curve, eps):
    """{"dev": max |C - g|, "signed": mean(C - g), "inside": dev <= eps} of a
    curve C on GRID."""
    d = np.asarray(curve) - GRID
    dev = float(np.max(np.abs(d)))
    return {"dev": dev, "signed": float(np.mean(d)), "inside": bool(dev <= eps)}


def _reporter(ctx, stages):
    return PG.Reporter(ctx.step_name, stages, callback=ctx.progress)


def _draw_columns(draw_member, M, S):
    """(S,) int64: the columns of the first S / M stored draws of each member,
    member after member."""
    per = S // M
    return np.concatenate([np.flatnonzero(draw_member == m)[:per] for m in range(M)])


def _n_pairs(donor):
    """The number of simulated networks with at least two of the rows."""
    return int(np.sum(np.unique(donor, return_counts=True)[1] >= 2))


# ------------------------------------------------------------------ the held-out set
def _check_calibration(calib, in_box):
    """N, the number of calibration rows; refused below two."""
    N = int(np.sum(calib & in_box))
    if N < 2:
        raise DiagnosticsRefused(
            "Held-out set", "%d held-out network(s) with parameters inside the prior's box" % N,
            "Every check compares the posteriors of several independent simulated networks.")
    return N


def _heldout_summary(b, arrays, source, path, label, stem, heldout_by):
    """The summary of the record `heldout` (block 88, "The held-out set")."""
    n_d, n_post, p = arrays["draws"].shape
    par = b.manifest["parameters"]
    donor = arrays["donor"]
    out = {"rec": None, "source": source, "path": path, "label": label, "stem": stem,
           "n": int(arrays["all_in_box"].size), "n_d": int(n_d),
           "N": _check_calibration(arrays["calib"], arrays["in_box"]),
           "n_post": int(n_post), "M": int(arrays["z"].shape[0]), "p": int(p),
           "names": list(par["names"]), "units": list(par["units"]), "bounds": par["bounds"],
           "rows_per_network": int(np.unique(donor, return_counts=True)[1].max()),
           "n_pairs": _n_pairs(donor), "member": MEMBER + 1, "heldout_by": heldout_by}
    out["refused_steps"] = refused_steps(out)
    return out


def refused_steps(info):
    """{step: {"name", "line", "what"}}: the steps that the held-out arrays of
    the summary `info` can never serve, whatever the parameters, each with the
    refusal its run would give (the step's own check, asked at the parameters
    that ask least: every row as a neighbour, every stored draw). It is in the
    summary of `heldout`, so that a page can leave such a step out before a
    run; records written before 2026-12-23 do not have it. Not here: what only
    a step's computation finds (a singular covariance of a network's draws)."""
    most = info["n_post"] - info["n_post"] % info["M"]      # the largest S of `_check_draws`
    out = {}
    for step, check, args in (("local", _check_neighbours, (info["N"], info["N"])),
                              ("info", _check_spectrum, (info["N"], info["p"])),
                              ("replicate", _check_replicate, (most, info))):
        try:
            check(*args)
        except DiagnosticsRefused as exc:
            q = exc.as_problem()
            out[step] = dict((k, q[k]) for k in ("name", "line", "what"))
    return out


def _run_heldout(project, inputs, compute, params, progress, cancel, route):
    """The record `heldout` through stepping.run, with this call's inputs and
    compute."""
    layout = LAYOUT._replace(inputs=lambda _p, _s: dict(inputs),
                             compute=dict(LAYOUT.compute, **{HELDOUT: compute}))
    return stepping.run(layout, project, None, HELDOUT, params=params, progress=progress,
                        cancel=cancel, route=route)


def _damaged(line, what="Copy the evaluation's samples folder back again."):
    return DiagnosticsRefused("Damaged evaluation", line, what)


def _read_sim(npz, js, SIM_ARRAYS):
    """The arrays of <stem>_sim.npz (block 35's SIM_ARRAYS), their shapes and
    dtypes checked, n, M, n_post and p against the evaluation's JSON `js`."""
    name = os.path.basename(npz)
    if not os.path.isfile(npz):
        raise _damaged("%s is not in %s" % (name, os.path.dirname(npz)))
    try:
        with np.load(npz, allow_pickle=False) as f:
            missing = [k for k in SIM_ARRAYS if k not in f.files]
            if missing:
                raise _damaged("%s has no %s" % (name, ", ".join(missing)))
            A = dict((k, f[k]) for k in SIM_ARRAYS)
    except (OSError, ValueError, EOFError, zipfile.BadZipFile, zlib.error) as exc:
        if isinstance(exc, Refusal):
            raise
        raise _damaged("%s cannot be read" % name, str(exc))
    axes = dict((k, [t.strip() for t in shape.strip("()").split(",") if t.strip()])
                for k, (shape, _dtype) in SIM_ARRAYS.items())
    for k, ax in axes.items():
        if A[k].ndim != len(ax):
            raise _damaged("%s: %s has shape %s, not %s" % (name, k, A[k].shape, SIM_ARRAYS[k][0]))
    dims = {"n": A["rows"].shape[0], "M": A["z"].shape[0], "n_post": A["draws"].shape[1],
            "p": A["theta_ref"].shape[1], "n_d": A["draw_idx"].shape[0],
            "n_z": A["z_idx"].shape[0], "d_z": A["z"].shape[2], "8": 8}
    for k in ("n", "M", "n_post", "p"):
        if js.get(k) != dims[k]:
            raise _damaged("%s has %s = %d, its JSON %s" % (name, k, dims[k], js.get(k)))
    for k, (_shape_text, dtype) in SIM_ARRAYS.items():
        want = tuple(dims[t] for t in axes[k])
        if A[k].shape != want or str(A[k].dtype) != dtype:
            raise _damaged("%s: %s is %s %s, not %s %s" % (name, k, A[k].dtype, A[k].shape,
                                                           dtype, want))
    return A


def _arrays_of_sim(A, P, name):
    """HELDOUT_ARRAYS and GATE_ARRAYS from an evaluation's arrays A."""
    d, zi = A["draw_idx"], A["z_idx"]
    n = A["rows"].shape[0]
    if not np.array_equal(np.flatnonzero(A["draw"]), d) \
            or (zi.size and (zi.min() < 0 or zi.max() >= n)):
        raise _damaged("%s: its row indices do not fit its rows" % name)
    pos = np.full(n, -1, dtype=np.int64)
    pos[zi] = np.arange(zi.size)
    if np.any(pos[d] < 0):
        raise _damaged("%s: %d draw row(s) have no embedding" % (name, int(np.sum(pos[d] < 0))))
    out = dict((k, A[k][d]) for k in ("rows", "donor", "well", "cls", "calib", "in_box",
                                      "logq_ref", "logq_ref_members"))
    out["theta"] = A["theta_ref"][d]
    for k in ("draws", "draw_member", "logq_draws", "logq_draws_own", "stats"):
        out[k] = A[k]
    out["z"] = A["z"][:, pos[d]]
    for k in ("logq_ref", "logq_ref_members", "in_box"):
        out["all_" + k] = A[k]
    for k, role in GATE_ARRAYS:
        out[k] = A["theta_ref"][np.flatnonzero(A["gate_role"] == getattr(P.ev_gate, role))]
    return out


def load_evaluation(project, path, progress=None, cancel=None):
    """Fills the record `heldout` from the model's evaluation (the default
    source; route "hpc") and returns it without its arrays.

    path  the evaluation's `samples/` folder, copied back by the user; it is
          only read and need not stay. Its ensemble is the <stem>_sample.json
          whose sha256 is the one the bundle was exported from
          (manifest["provenance"]["sample_json_sha256"]).

    DiagnosticsRefused: "No model"; "Another model's evaluation"; "Damaged
    evaluation" (its arrays unreadable, or n, M, n_post, p not the JSON's);
    "Held-out set" (fewer than two calibration rows)."""
    b = _bundle(project)
    path = os.path.abspath(os.path.expanduser(str(path)))
    want = b.manifest["provenance"]["sample_json_sha256"]
    jpath = next((j for j in sorted(glob.glob(os.path.join(glob.escape(path), "*_sample.json")))
                  if results.digest_file(j) == want), None)
    if jpath is None:
        raise DiagnosticsRefused(
            "Another model's evaluation",
            "no <stem>_sample.json in %s is the one this model was exported from" % path,
            "Give the `samples` folder of the evaluation the model file was exported from.")
    stem = os.path.basename(jpath)[:-len("_sample.json")]
    npz = os.path.join(path, stem + "_sim.npz")
    try:
        with open(jpath, encoding="utf-8") as fh:
            js = json.load(fh)
    except ValueError as exc:
        raise _damaged("%s is not JSON" % os.path.basename(jpath), str(exc))
    if not os.path.isfile(npz):
        raise _damaged("%s is not in %s" % (os.path.basename(npz), path))
    inputs = dict(_model_inputs(project), evaluation=results.digest_source(project, npz))

    def compute(ctx):
        rep = _reporter(ctx, ("read",))
        rep.start("read", total=1)
        P = _pipeline()
        A = _read_sim(npz, js, P.ev_rec_sample.SIM_ARRAYS)
        ctx.check()
        arrays = _arrays_of_sim(A, P, os.path.basename(npz))
        summary = _heldout_summary(b, arrays, "evaluation", path, None, stem, BY_SPLIT)
        rep.finish()
        return arrays, summary, ()

    return _run_heldout(project, inputs, compute, None, progress, cancel, "hpc")


def _split_of(b):
    """(fracs, seed, hash) of the members' split: the fractions from the card,
    the seed and the hash from the manifest."""
    from sbitool import card, schema
    name = "The split is unknown"
    splits = set((m["split_seed"], m["split_hash"]) for m in b.manifest["members"])
    if len(splits) != 1:
        raise DiagnosticsRefused(name, "the model's networks were trained on %d splits"
                                 % len(splits), "No row is held out from all of them for sure.")
    try:
        fracs = card.parse(b.card)[0]["training"]["split_fracs"]
    except (card.CardError, KeyError, TypeError):
        fracs = schema.TODO
    if fracs == schema.TODO:
        raise DiagnosticsRefused(
            name, "the model's card does not give its split_fracs",
            "Without them nothing says which simulations the networks were trained on. Load the "
            "model's evaluation, or export the model again with a complete card.")
    seed, digest = splits.pop()
    return tuple(float(f) for f in fracs), int(seed), digest


def _bank_index(P, path, b):
    """The bank's index (run_joint_arms.load_arm_index), its windows and
    parameters checked against the model's."""
    name = "The simulations"
    try:
        index, _paths = P.R.load_arm_index(os.path.join(glob.escape(path), "*.npz"))
    except (SystemExit, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        raise DiagnosticsRefused(name, "%s holds no readable bank of simulations" % path,
                                 str(exc) or type(exc).__name__)
    man = b.manifest
    p = int(index.theta.shape[1])
    for what, got, want in (("samples per window", int(index.W), int(man["W"])),
                            ("parameters", p, int(man["p"]))):
        if got != want:
            raise DiagnosticsRefused(name, "the bank has %d %s, the model %d" % (got, what, want),
                                     "The simulations must be made as the model's were.")
    names, bounds = P.ev_rec_data.axes_of(index.sidecar, p)
    par = man["parameters"]
    if bounds is not None and (names != list(par["names"]) or (
            par["bounds"] is not None and not np.array_equal(bounds, par["bounds"]))):
        raise DiagnosticsRefused(name, "the bank's parameters or their ranges are not the model's",
                                 "The same number of the unit box would mean another value.")
    return index


def compute_heldout(project, simulations, rows_per_network=2, params=None, progress=None,
                    cancel=None, route="local"):
    """Fills the record `heldout` by sampling the model on a bank of
    simulations, and returns it without its arrays.

    simulations       the label of a simulations source of the project
    rows_per_network  the draw rows of each simulated network: its first ones,
                      an int >= 1, or None for every row
    params            flat configuration values, validated; none changes the
                      result (n_post, seed and batch_rows are the bundle's)

    When the model's split, recomputed on the bank, has the members' hash, the
    bank is the training bank and ONLY its report rows are used. Otherwise
    every row is used and `heldout_by` is "another bank": nothing here can
    prove that the networks were not trained on it.

    DiagnosticsRefused: "No model", "The simulations", "The split is unknown",
    "Rows per network", "Held-out set"."""
    b = _bundle(project)
    path = _simulations_path(project, simulations)
    if path is None or not os.path.isdir(path):
        raise DiagnosticsRefused(
            "The simulations", "%s is not a simulations folder of this project" % (simulations,),
            "Give the label of a simulations source whose folder exists.")
    if rows_per_network is not None and (
            isinstance(rows_per_network, bool)
            or not isinstance(rows_per_network, (int, np.integer)) or rows_per_network < 1):
        raise DiagnosticsRefused("Rows per network", "%r is not a whole number of at least 1"
                                 % (rows_per_network,), "None uses every row.")
    fracs, split_seed, split_hash = _split_of(b)
    inputs = _model_inputs(project)
    inputs[results.SIM_PREFIX + simulations] = results.digest_source(project, path)

    def compute(ctx):
        rep = _reporter(ctx, ("bank", "draws", "densities"))
        rep.start("bank", total=1)
        P = _pipeline()
        index = _bank_index(P, path, b)
        same = P.R.grouped_split(index.donor, fracs=fracs, seed=split_seed)[1] == split_hash
        rows = np.asarray(P.ev_rec_data.report_rows(index, fracs, split_seed, split_hash)
                          if same else np.arange(index.n_rows), dtype=np.int64)
        arrays = _sample_bank(P, b, index, rows, rows_per_network, ctx, rep)
        summary = _heldout_summary(b, arrays, "bank", path, simulations, None,
                                   BY_SPLIT if same else BY_OTHER)
        # what was asked (None: every row), beside the most rows a network has here: a job sent
        # again recognises its own record by it (block 91)
        summary["rows_per_network_asked"] = None if rows_per_network is None \
            else int(rows_per_network)
        rep.finish()
        return arrays, summary, ()

    return _run_heldout(project, inputs, compute, params, progress, cancel, route)


def _sample_bank(P, b, index, rows, rows_per_network, ctx, rep):
    """HELDOUT_ARRAYS on the bank rows `rows` (ascending), by the evaluation's
    own calls (ev_rec_sample.run's, block 35: one sample_set over the draw
    rows, then the densities of the other rows shard by shard), so that the
    same rows, values and seed give the evaluation's numbers: bit for bit on
    the same machine and libraries WITH THE EVALUATION'S NUMBER OF TORCH
    THREADS; with another number of threads the embeddings can differ in their
    last float32 digits (one convolution of the encoder, on some CPUs), and the
    draws and densities with them (measured 2026-12-23, 1 against 2 threads:
    6e-7 in a draw of the unit box, 2e-5 nats in a log density). This function
    sets no thread count: the engines change no global setting."""
    from sbitool import model as model_mod
    smp = b.manifest["sample"]
    n_post, batch = int(smp["n_post"]), int(smp["batch_rows"])
    theta = np.asarray(index.theta, dtype=np.float64)[rows]
    in_box = np.all((theta > 0.0) & (theta < 1.0), axis=1)
    donor = np.asarray(index.donor, dtype=np.int64)[rows]
    calib = P.ev_rec_data.calibration_rows(donor)
    _check_calibration(calib, in_box)
    draw = P.ev_rec_data.draw_rows(donor, rows_per_network)
    d, rest = np.flatnonzero(draw), np.flatnonzero(~draw)
    size = d.size * n_post * theta.shape[1] * np.dtype(np.float32).itemsize
    if size > cache.MAX_ARRAY_BYTES:          # results.write would refuse it after the sampling
        raise DiagnosticsRefused(
            "Rows per network", "%d draw rows need %d bytes, above %d"
            % (d.size, size, cache.MAX_ARRAY_BYTES), "Use fewer rows per network.")
    models = model_mod.load(b)
    x = P.R._rows_x(index, rows[d]).numpy()
    rep.update(done=1)
    ctx.check()
    rep.start("draws", total=1)
    s = P.ev_sample.sample_set(models, x, theta[d], in_box[d], n_post,
                               P.ev_plan.seed_of(smp["seed"], "sim"), batch,
                               lambda _text: ctx.check())
    stats = P.ev_simulate.fixed_stats(x)
    del x
    rep.update(done=1)
    rep.start("densities", total=int(rest.size))
    lq = np.full((rows.size, len(models)), -np.inf, dtype=np.float64)
    lq[d] = s["logq_ref_members"]
    for pos, bank_rows in P.ev_rec_sample._shard_blocks(index, rows[rest]):
        ctx.check()
        i = rest[pos]
        xb = P.R._rows_x(index, bank_rows).numpy()
        for m, net in enumerate(models):
            lq[i, m] = P.ev_sample.logq_at(net, theta[i], xb, in_box[i], batch)
        rep.update(advance=int(i.size))
    mix = P.ev_rec_sample._log_mixture(lq, in_box)
    out = dict((k, s[k]) for k in ("draws", "draw_member", "logq_draws", "logq_draws_own", "z"))
    out.update(rows=rows[d], donor=donor[d], calib=calib[d], in_box=in_box[d], theta=theta[d],
               well=np.asarray(index.well, dtype=np.int64)[rows[d]],
               cls=np.asarray(index.cls, dtype=np.int64)[rows[d]],
               logq_ref=mix[d], logq_ref_members=lq[d], stats=stats,
               all_logq_ref=mix, all_logq_ref_members=lq, all_in_box=in_box)
    return out


# ------------------------------------------------------------------ what a step reads
def _check_set(value):
    """`diagnostics.heldout.set`: only the report split exists (ruling P7)."""
    if value != "test":
        raise DiagnosticsRefused(
            "Held-out set", "the evaluation holds the report split only",
            "The calibration split has no stored posterior draws; choose the test split.",
            key=K_SET)


def _check_draws(S, info):
    """S against the held-out arrays: a multiple of M, at most n_post."""
    if S % info["M"]:
        line = "%d is not a multiple of the %d networks" % (S, info["M"])
        what = "Each network of the ensemble gives the same number of draws."
    elif S > info["n_post"]:
        line = "%d is above the %d draws the arrays hold" % (S, info["n_post"])
        what = "Choose at most the stored number."
    else:
        return
    raise DiagnosticsRefused("Draws per observation", line, what, key=K_DRAWS,
                             values={"draws": S, "M": info["M"], "n_post": info["n_post"]})


def _check_replicate(S, info):
    """The step `replicate`: a pair of rows, and S > p for a covariance."""
    if not info["n_pairs"]:
        raise DiagnosticsRefused(
            "No replicate pairs", "one row per simulated network",
            "Replicate consistency compares two simulated recordings of one network; compute the "
            "held-out arrays from a bank with two rows per network.")
    if S <= info["p"]:
        raise DiagnosticsRefused(
            "Too few draws", "%d draws for %d parameters" % (S, info["p"]),
            "The covariance of a posterior needs more draws than parameters.", key=K_DRAWS,
            values={"draws": S, "p": info["p"], "M": info["M"], "n_post": info["n_post"]})


def _check_neighbours(k, N):
    """The step `local`: k neighbours of N rows, at least LOCAL_K_MIN."""
    if k < LOCAL_K_MIN:
        raise DiagnosticsRefused(
            "Too few neighbours", "%d held-out simulations around a point" % k,
            "The local check needs at least %d." % LOCAL_K_MIN, key=K_LOCAL_K,
            values={"k": k, "min": LOCAL_K_MIN, "N": N})


def _check_spectrum(N, p):
    """The step `info`: N rows enough for a p x p covariance
    (joint_diagnostics.spectrum_is_estimable)."""
    if not _pipeline().JD.spectrum_is_estimable(N, p):
        raise DiagnosticsRefused(
            "Too few held-out networks", "%d simulated networks for %d parameters" % (N, p),
            "The covariance of the parameters cannot be estimated from so few.")


def _calibration(ctx):
    """(arrays, summary, sel) of the record `heldout`: sel the (N,) indices of
    the calibration rows among the draw rows."""
    if K_SET in ctx.params:
        _check_set(ctx.params[K_SET])
    H = ctx.need(LAYOUT_ID, HELDOUT)
    A = H["arrays"]
    return A, H["summary"], np.flatnonzero(A["calib"] & A["in_box"])


def _with_draws(ctx):
    """(A, info, sel, S, cols): `_calibration`, S and the S columns used."""
    A, info, sel = _calibration(ctx)
    S = ctx.params[K_DRAWS]
    _check_draws(S, info)
    return A, info, sel, S, _draw_columns(A["draw_member"], info["M"], S)


# ------------------------------------------------------------------ the steps
def _coverage(ctx):
    """Expected coverage. h_i = (1/S) #{s : log q_E(theta_i^(s) | x_i) >=
    log q_E(theta*_i | x_i)} (npe_local.hpd_values), the credibility at which
    the highest-density region reaches the truth; C(g) = (1/N) #{i : h_i <= g}
    on G (ev_metrics.coverage_curve). A member's curve uses its own S / M
    draws and its own density. C below the diagonal: overconfident.

    Arrays: hpd (N,), grid (51,), curve (51,), curve_members (M, 51)."""
    A, info, sel, S, cols = _with_draws(ctx)
    P = _pipeline()
    hpd = P.NL.hpd_values(A["logq_ref"][sel], A["logq_draws"][sel][:, cols])
    curve = P.ev_metrics.coverage_curve(hpd, GRID)
    own, member = A["logq_draws_own"][sel][:, cols], A["draw_member"][cols]
    members = []
    for m in range(info["M"]):
        ctx.check()
        members.append(P.ev_metrics.coverage_curve(
            P.NL.hpd_values(A["logq_ref_members"][sel, m], own[:, member == m]), GRID))
    level = ctx.params[K_COVERAGE]
    eps = dkw_halfwidth(sel.size, level)
    summary = dict(_curve_summary(curve, eps), rec=None, eps=eps, level=level, N=int(sel.size), S=S)
    return {"hpd": hpd, "grid": GRID.copy(), "curve": curve,
            "curve_members": np.stack(members)}, summary, ()


def rank_bins(S, B):
    """(bin, prob): the bin b = floor(r B / (S + 1)) of each rank r = 0..S, and
    prob (B,), prob_b = #{r in bin b} / (S + 1), the probability of bin b under
    uniform ranks. The bins differ when S + 1 is not a multiple of B (D-306)."""
    b = np.arange(S + 1) * B // (S + 1)
    return b, np.bincount(b, minlength=B) / float(S + 1)


def _shape(mean_frac, centre):
    """The frame's word for a failed rank test."""
    if mean_frac < SHAPE_MEAN_LOW:
        return "biased high"
    if mean_frac > SHAPE_MEAN_HIGH:
        return "biased low"
    if centre > SHAPE_CENTRE_NARROW:
        return "too narrow"
    if centre < SHAPE_CENTRE_BROAD:
        return "too broad"
    return "not uniform"


def _sbc(ctx):
    """Simulation-based calibration. r_ik = #{s : theta_ik^(s) < theta*_ik} in
    0..S (npe_diagnostics.simulation_based_calibration), u_ik = (r_ik + 1/2) /
    (S + 1), F_k their empirical distribution, D_k = sup_u |F_k(u) - u|.
    Parameter k is outside its band when D_k > eps(N, L), and fails as one of
    the family of p when D_k > sqrt(ln(2 p / (1 - L_f)) / (2 N)) (Bonferroni).
    Histogram: B bins (`rank_bins`), band per bin the 1/2 -+ L/2 quantiles of
    Bin(N, prob_b).

    Arrays: ranks (N, p) int64, diff (p, 101) = F_k(u) - u on DIFF_GRID, counts
    (p, B) int64, lo and hi (B,) in counts. Summary `per`, one entry per
    parameter: D, out, fam, shape (None when neither out nor fam), verdict (the
    pipeline's own text, by its own KS test). `bin_prob` (B values): prob_b, the
    probability of each bin under uniform ranks, so that N prob_b is the count
    expected."""
    from scipy.stats import binom, kstest
    A, info, sel, S, cols = _with_draws(ctx)
    P = _pipeline()
    N, p = int(sel.size), info["p"]
    B, level, family = (ctx.params[k] for k in (K_SBC_BINS, K_SBC_LEVEL, K_SBC_FAMILY))
    res = P.ND.simulation_based_calibration(A["theta"][sel], A["draws"][sel][:, cols],
                                            param_names=info["names"], seed=SEED)
    ctx.check()
    ranks = np.stack([r.ranks for r in res], axis=1).astype(np.int64)
    eps, eps_family = dkw_halfwidth(N, level), dkw_halfwidth(N, 1.0 - (1.0 - family) / p)
    bin_of, prob = rank_bins(S, B)
    per, diff, counts = [], [], []
    for k in range(p):
        u = (ranks[:, k] + 0.5) / (S + 1)
        D = float(kstest(u, "uniform").statistic)
        out, fam = D > eps, D > eps_family
        shape = _shape(res[k].mean_rank_frac, float(np.mean(np.abs(u - 0.5))))
        per.append({"D": D, "out": bool(out), "fam": bool(fam),
                    "shape": shape if out or fam else None, "verdict": res[k].verdict})
        diff.append(P.ev_metrics.coverage_curve(u, DIFF_GRID) - DIFF_GRID)
        counts.append(np.bincount(bin_of[ranks[:, k]], minlength=B))
    a = (1.0 - level) / 2.0
    arrays = {"ranks": ranks, "diff": np.stack(diff), "counts": np.stack(counts),
              "lo": binom.ppf(a, N, prob), "hi": binom.ppf(1.0 - a, N, prob)}
    summary = {"rec": None, "per": per, "eps": eps, "eps_family": eps_family, "level": level,
               "family_level": family, "bins": B, "N": N, "S": S,
               "bin_prob": [float(v) for v in prob],
               "n_out": sum(q["out"] for q in per), "n_family": sum(q["fam"] for q in per)}
    return arrays, summary, ()


def _tarp(ctx):
    """TARP coverage. f_i = (1/S) #{s : |theta_i^(s) - r_i| < |theta*_i - r_i|}
    (npe_diagnostics.tarp), r_i a reference point: drawn uniformly on the box
    ("random", the frame's; it cannot see a posterior that ignores the data),
    or read out linearly from the window's eight statistics ("x", the
    evaluation's primary). The curves are the share of f_i <= g on G.

    Arrays: curve_random, curve_x (51,). Summary: eps, and for each mode dev,
    signed, inside, ks_p, reference_mode (the pipeline's; "random" when the
    readout could not be fitted), notes."""
    A, info, sel, S, cols = _with_draws(ctx)
    P = _pipeline()
    theta, draws = A["theta"][sel], A["draws"][sel][:, cols]
    level = ctx.params[K_TARP]
    eps = dkw_halfwidth(sel.size, level)
    refs = np.random.default_rng(SEED).uniform(0.0, 1.0, theta.shape)
    arrays, summary = {}, {"rec": None, "eps": eps, "level": level, "N": int(sel.size), "S": S}
    for mode, kw in (("random", {"reference_points": refs}), ("x", {"Z": A["stats"][sel]})):
        ctx.check()
        r = P.ND.tarp(theta, draws, reference_mode=mode, seed=SEED, **kw)
        curve = P.ev_metrics.coverage_curve(r.ecdf_x, GRID)
        arrays["curve_" + mode] = curve
        summary[mode] = dict(_curve_summary(curve, eps), ks_p=float(r.ks_pvalue),
                             reference_mode=r.reference_mode, notes=list(r.notes))
    return arrays, summary, ()


def _recovery(ctx):
    """Parameter recovery. The 10, 50 and 90 % quantiles of the S draws
    (numpy.quantile, linear); per parameter, with sigma_0 = 1 / sqrt(12) the
    prior's standard deviation: bias = mean_i(q50 - theta*) / sigma_0, rmse =
    sqrt(mean_i (q50 - theta*)^2) / sigma_0, inside = the share of theta* in
    [q10, q90] (0.8 when calibrated).

    Arrays: q10, q50, q90, theta (N, p), unit box."""
    A, _info, sel, S, cols = _with_draws(ctx)
    theta = A["theta"][sel]
    q = np.quantile(A["draws"][sel][:, cols].astype(np.float64), RECOVERY_QUANTILES, axis=1)
    sigma0 = _prior_sd()
    err = (q[1] - theta) / sigma0
    inside = np.mean((theta >= q[0]) & (theta <= q[2]), axis=0)
    return ({"q10": q[0], "q50": q[1], "q90": q[2], "theta": theta},
            {"rec": None, "inside": _nums(inside), "bias": _nums(err.mean(axis=0)),
             "rmse": _nums(np.sqrt(np.mean(err ** 2, axis=0))), "N": int(sel.size), "S": S}, ())


def _prior_sd():
    """sigma_0: a parameter's standard deviation under the unit box prior."""
    return float(np.sqrt(_pipeline().RS.box_prior_covariance([0.0], [1.0])[0, 0]))


def _contraction(ctx):
    """Contraction per parameter: c_k = 1 - mean_i Var_s(theta_ik^(s)) /
    Var_i(theta*_ik) (npe_diagnostics.posterior_contraction; variances with
    denominators S and N): 0 as wide as the prior, 1 fully determined. Spread:
    the 10 and 90 % quantiles over i of 1 - Var_s(theta_ik^(s)) /
    Var_i(theta*_ik). Informed: c_k >= thr.

    Arrays: c, p10, p90 (p,)."""
    A, info, sel, S, cols = _with_draws(ctx)
    theta, draws = A["theta"][sel], A["draws"][sel][:, cols].astype(np.float64)
    c = _pipeline().ND.posterior_contraction(theta, draws, info["names"]).contraction
    prior = theta.var(axis=0)
    each = 1.0 - draws.var(axis=1) / np.where(prior > 0.0, prior, np.nan)
    p10, p90 = np.quantile(each, SPREAD_QUANTILES, axis=0)
    thr = ctx.params[K_CONTRACTION]
    return ({"c": c, "p10": p10, "p90": p90},
            {"rec": None, "n_informed": int(np.sum(c >= thr)), "thr": thr, "N": int(sel.size),
             "S": S}, ())


def _classes(A, info, sel):
    """((N,) int64 classes, how, k): the bank's `cls` when it takes at least two
    values on the calibration rows (k None), else the thirds [0, 1/3), [1/3, 2/3),
    [2/3, 1) of the true value of the parameter with the largest contraction
    (over every stored draw, so that the classes do not depend on S), k its index
    from 0, the summaries' `class_parameter`."""
    cls = A["cls"][sel]
    if np.unique(cls).size >= 2:
        return cls.astype(np.int64), "the bank's classes", None
    theta = A["theta"][sel]
    c = _pipeline().ND.posterior_contraction(theta, A["draws"][sel]).contraction
    k = int(np.nanargmax(c))
    third = np.minimum(N_THIRDS - 1, np.floor(theta[:, k] * N_THIRDS)).astype(np.int64)
    return third, "thirds of %s" % info["names"][k], k


def _local_at(hpd, z_cal, z_eval, n_neighbors, band_level):
    """`local_calibration` on arrays: hpd (N,), z_cal (N, d_z) and z_eval
    (n, d_z), all of member MEMBER."""
    from scipy.stats import binom
    N = int(hpd.size)
    k = min(int(n_neighbors), N)      # local_coverage_test's own rule
    _check_neighbours(k, N)
    r = _pipeline().NL.local_coverage_test(hpd, z_cal, z_eval, n_null=LOCAL_N_NULL,
                                           n_neighbors=k, seed=SEED)
    tail = (1.0 - band_level) / 2.0 / r.alpha_grid.size
    lo = binom.ppf(tail, k, r.alpha_grid) / k
    hi = binom.ppf(1.0 - tail, k, r.alpha_grid) / k
    inside = np.all((r.coverage_curves >= lo - FLOAT_TOL)
                    & (r.coverage_curves <= hi + FLOAT_TOL), axis=1)
    return {"alpha_grid": r.alpha_grid, "curves": r.coverage_curves, "lo": lo, "hi": hi,
            "p_value": r.pvalues, "inside": inside, "k": k, "N": N, "level": float(band_level),
            "n_null": LOCAL_N_NULL, "member": MEMBER + 1, "experimental": True}


def local_calibration(project, z_eval, n_neighbors, band_level):
    """The local calibration of the model at given embeddings (EXPERIMENTAL).

    project      a project.Project whose steps `heldout` and `coverage` are done
    z_eval       (M, n, d_z) float: the embeddings of n windows by the M
                 members (infer.run's `z`); member MEMBER's are used
    n_neighbors  k, the nearest calibration rows averaged over (at most N)
    band_level   L in (0, 1)

    For each window o and each level alpha of a grid of 11 (npe_local.
    local_coverage_test's): r_alpha(z_o) = the share, among the k calibration
    rows nearest to z_o (Euclidean), of h_i < alpha, h_i the step `coverage`'s
    HPD values. alpha when the posterior is calibrated around z_o; below it,
    overconfident there. Band at each alpha: the (1 - L) / 2 / 11 quantiles of
    Bin(k, alpha) / k in each tail (Bonferroni over the 11 levels). p_value:
    the function's Monte Carlo test of all levels together, LOCAL_N_NULL null
    replicates.

    Returns {"alpha_grid" (11,), "curves" (n, 11), "lo", "hi" (11,), "p_value"
    (n,), "inside" (n,) bool: numpy arrays; "k" (the number used), "N",
    "level", "n_null", "member" (from 1), "experimental": True}.

    DiagnosticsRefused: "No held-out arrays"; "Expected coverage" not run or
    stale under the project's configuration; "Embeddings" of another shape or
    not finite; "Local band level"; "Too few neighbours"."""
    if results.read_record(project, LAYOUT_ID, None, HELDOUT) is None:
        raise _no_heldout()
    st = states(project)["coverage"]
    if st["state"] != "done":
        why = "not run" if st["state"] == "not_run" else "stale (%s)" % st["reasons"][0]
        raise DiagnosticsRefused("Expected coverage", "%s, Expected coverage: %s"
                                 % (LAYOUT_NAME, why), "Run that step first.")
    k = toolconfig.normalise(K_LOCAL_K, n_neighbors)
    level = toolconfig.normalise(K_LOCAL_LEVEL, band_level)
    if not 0.0 < level < 1.0:
        raise DiagnosticsRefused("Local band level", "%s is not a fraction in (0, 1)" % level,
                                 "A level is a fraction: 0.95, not 95.", key=K_LOCAL_LEVEL)
    A = read(project, None, HELDOUT)["arrays"]
    z = np.asarray(z_eval)
    M, _n, d_z = A["z"].shape
    if z.ndim != 3 or z.shape[0] != M or z.shape[2] != d_z or z.shape[1] < 1 \
            or not np.all(np.isfinite(z)):
        raise DiagnosticsRefused(
            "Embeddings", "shape %s, expected (%d, n, %d) finite numbers" % (z.shape, M, d_z),
            "One embedding per network of the model and window.")
    sel = np.flatnonzero(A["calib"] & A["in_box"])
    hpd = read(project, None, "coverage")["arrays"]["hpd"]
    return _local_at(hpd, A["z"][MEMBER, sel], z[MEMBER], k, level)


def _local(ctx):
    """Local calibration (EXPERIMENTAL): `local_calibration` at one calibration
    row per class (`_classes`), the one nearest to the mean embedding of its
    class.

    Arrays: alpha_grid (11,), curves (C_l, 11), lo, hi (11,), p_value (C_l,),
    picks (C_l,) int64, indices into the N calibration rows. Summary: inside
    per pick, classes, class_from, class_parameter (`_classes`), k, N, level, member, experimental."""
    A, info, sel = _calibration(ctx)
    hpd = ctx.need(LAYOUT_ID, "coverage")["arrays"]["hpd"]
    z = A["z"][MEMBER, sel]
    cls, how, class_k = _classes(A, info, sel)
    values = np.unique(cls)
    picks = []
    for c in values:
        i = np.flatnonzero(cls == c)
        picks.append(i[np.argmin(np.linalg.norm(z[i] - z[i].mean(axis=0), axis=1))])
    picks = np.asarray(picks, dtype=np.int64)
    r = _local_at(hpd, z, z[picks], ctx.params[K_LOCAL_K], ctx.params[K_LOCAL_LEVEL])
    arrays = dict((k, r[k]) for k in ("alpha_grid", "curves", "lo", "hi", "p_value"))
    arrays["picks"] = picks
    summary = dict((k, r[k]) for k in ("k", "N", "level", "n_null", "member", "experimental"))
    summary.update(rec=None, inside=[bool(v) for v in r["inside"]], class_from=how,
                   class_parameter=class_k, classes=[int(c) for c in values])
    return arrays, summary, ()


def _logprob(ctx):
    """Held-out log-probability [nats, density on the unit box]: log
    q_E(theta* | x) and log q_m(theta* | x) at EVERY held-out row in the box
    (ev_metrics.nll_block, whose sign is turned).

    Arrays: ens (n_in,), members (n_in, M). Summary: their means, n_in,
    n_out_of_box, n_nonfinite (rows in the box whose log q_E is not finite,
    left out)."""
    A, _info, _sel = _calibration(ctx)
    lq, lm, box = A["all_logq_ref"], A["all_logq_ref_members"], A["all_in_box"]
    # one "donor" for all rows: only the per-row values and the means over rows are used
    s, a = _pipeline().ev_metrics.nll_block(lq, lm, box, np.zeros(lq.size, dtype=np.int64))
    ok = np.isfinite(a["nll_rows"])
    n_out = int(np.sum(~box))
    return ({"ens": -a["nll_rows"][ok], "members": lm[ok]},
            {"rec": None, "mean_ens": None if s["mean"] is None else _num(-s["mean"]),
             "mean_members": _nums(-np.asarray(s["members"], dtype=np.float64)),
             "n_in": int(ok.sum()), "n_out_of_box": n_out,
             "n_nonfinite": int(s["n_out_of_box"]) - n_out}, ())


def _spectrum(ctx):
    """Effective rank of the embedding: l_1 >= ... >= l_d_z the eigenvalues of
    Cov_i(z_i); share_j = l_j / sum l; r_eff = (sum l)^2 / sum l^2
    (joint_diagnostics.effective_rank), 1 for a cloud on a line, d_z for a
    round one; n the least number of directions whose shares add up to v.

    Arrays: share (d_z,), NaN when every embedding is the same (n None)."""
    A, _info, sel = _calibration(ctx)
    z = A["z"][MEMBER, sel].astype(np.float64)
    ev = np.clip(np.linalg.eigvalsh(np.atleast_2d(np.cov(z, rowvar=False))), 0.0, None)[::-1]
    total = float(ev.sum())
    share = ev / total if total > 0.0 else np.full(ev.size, np.nan)
    v = ctx.params[K_VARIANCE]
    reached = np.flatnonzero(np.cumsum(share) >= v - FLOAT_TOL)
    return ({"share": share},
            {"rec": None, "r_eff": _num(_pipeline().JD.effective_rank(z)),
             "n": int(reached[0]) + 1 if reached.size else None, "variance_fraction": v,
             "d_z": int(ev.size), "N": int(sel.size), "member": MEMBER + 1}, ())


def _embedding(ctx):
    """The embeddings of the calibration rows on their first three principal
    components (scikit-learn's PCA, svd_solver "full"; the largest |loading| of
    each positive), and how well k-means finds the classes
    (joint_diagnostics.cluster_scores: adjusted Rand index, silhouette).

    Arrays: scores (N, 3), 0 on a component that does not exist, cls (N,).
    Summary: held (3) the shares of variance, ari, silhouette, classes,
    class_from, class_parameter (`_classes`)."""
    from sklearn.decomposition import PCA
    A, info, sel = _calibration(ctx)
    z = A["z"][MEMBER, sel].astype(np.float64)
    cls, how, class_k = _classes(A, info, sel)
    q = min(N_COMPONENTS, *z.shape)
    pca = PCA(n_components=q, svd_solver="full").fit(z)
    top = np.argmax(np.abs(pca.components_), axis=1)
    sign = np.where(pca.components_[np.arange(q), top] < 0.0, -1.0, 1.0)
    scores = np.zeros((z.shape[0], N_COMPONENTS))
    scores[:, :q] = pca.transform(z) * sign
    held = np.zeros(N_COMPONENTS)
    held[:q] = pca.explained_variance_ratio_
    ctx.check()
    cs = _pipeline().JD.cluster_scores(z, cls, seed=SEED)
    return ({"scores": scores, "cls": cls},
            {"rec": None, "held": _nums(held), "ari": cs["ari"], "silhouette": cs["silhouette"],
             "classes": [int(c) for c in np.unique(cls)], "class_from": how,
             "class_parameter": class_k, "N": int(sel.size), "member": MEMBER + 1}, ())


def _info(ctx):
    """Information spectrum: mu_1 >= ... >= mu_p, the generalised eigenvalues
    of Cov_i(E_s[theta_i^(s)]) against Cov_i(theta*_i)
    (npe_diagnostics.information_spectrum): the share of the prior's variance
    explained along each direction. n_above = #{j : mu_j > thr}. Refused when
    N is too small for the p x p covariances (joint_diagnostics.
    spectrum_is_estimable).

    Arrays: eig (p,)."""
    A, info, sel, S, cols = _with_draws(ctx)
    P = _pipeline()
    _check_spectrum(int(sel.size), info["p"])
    thr = ctx.params[K_INFO]
    r = P.ND.information_spectrum(A["theta"][sel], A["draws"][sel][:, cols], info["names"],
                                  threshold=thr)
    return ({"eig": r.eigenvalues},
            {"rec": None, "n_above": int(r.effective_rank), "thr": thr, "N": int(sel.size),
             "S": S}, ())


def replicate_pairs(donor):
    """(a, b), each (n_pairs,) int64: the first and the second row of every
    simulated network with at least two rows, in the order of b."""
    P = _pipeline()
    first = P.ev_rec_data.draw_rows(donor, 1)
    b = np.flatnonzero(P.ev_rec_data.draw_rows(donor, 2) & ~first)
    networks, a = np.unique(donor, return_index=True)
    return a[np.searchsorted(networks, donor[b])], b


def _replicate(ctx):
    """Replicate consistency. For each network with two draw rows a, b (two
    simulated recordings of one theta*), with m and C the mean and covariance
    of a row's S draws (replicate_statistic.posterior_moments): Delta = m_a -
    m_b, Cbar = (C_a + C_b) / 2, T = Delta^T (2 Cbar)^-1 Delta, minus p / S (the
    part due to the finite number of draws) when `correct_mc`; its target p_eff
    = p - tr(Sigma_0^-1 Cbar), Sigma_0 = I / 12 the box prior's covariance.

    Arrays: T, p_eff, log10_ratio (n_pairs,), counts (24,) int64, edges (25,).
    log10_ratio = log10(max(T, T_FLOOR) / p_eff), NaN when p_eff <= 0; counts
    hold it clipped to [-1.5, 1.5]. Summary: median of log10_ratio, n_pairs,
    n_nonpositive = #{T <= 0 or p_eff <= 0}, corrected."""
    A, info, _sel, S, cols = _with_draws(ctx)
    _check_replicate(S, info)
    RS = _pipeline().RS
    p, correct = info["p"], ctx.params[K_CORRECT]
    sigma0 = RS.box_prior_covariance(np.zeros(p), np.ones(p))
    T, p_eff = [], []
    for i, j in zip(*replicate_pairs(A["donor"])):
        ctx.check()
        m_a, C_a, _ = RS.posterior_moments(A["draws"][i][cols])
        m_b, C_b, _ = RS.posterior_moments(A["draws"][j][cols])
        try:
            T.append(RS.replicate_statistic(m_a, m_b, C_a, C_b, n_draws=S, correct_mc=correct))
        except np.linalg.LinAlgError:
            raise DiagnosticsRefused(
                "Replicate consistency", "the draws of network %d have a singular covariance"
                % A["donor"][i], "Its posterior does not vary in some direction.")
        p_eff.append(RS.p_eff_from_trace(sigma0, 0.5 * (C_a + C_b)))
    T, p_eff = np.asarray(T), np.asarray(p_eff)
    lr = np.full(T.size, np.nan)
    ok = p_eff > 0.0
    lr[ok] = np.log10(np.maximum(T[ok], T_FLOOR) / p_eff[ok])
    counts, edges = np.histogram(np.clip(lr[ok], *REPLICATE_RANGE), bins=REPLICATE_BINS,
                                 range=REPLICATE_RANGE)
    return ({"T": T, "p_eff": p_eff, "log10_ratio": lr, "counts": counts.astype(np.int64),
             "edges": edges},
            {"rec": None, "median": _num(np.median(lr[ok])) if ok.any() else None,
             "n_pairs": int(T.size), "n_nonpositive": int(np.sum((T <= 0.0) | ~ok)),
             "corrected": correct, "S": S}, ())


# ------------------------------------------------------------------ the layout
def _no_heldout():
    return DiagnosticsRefused(
        "No held-out arrays", "load the evaluation or give a held-out bank",
        "Every check of this layout compares the model with simulations held out from its "
        "training.")


def _heldout_needs_a_source(ctx):
    """The step `heldout` has no values of its own: load_evaluation and
    compute_heldout fill it."""
    raise _no_heldout()


def _reported(fn):
    """`fn` with block 71's record: one stage, the step's name."""
    def compute(ctx):
        rep = _reporter(ctx, (ctx.step_name,))
        rep.start(ctx.step_name, total=1)
        out = fn(ctx)
        rep.finish()
        return out
    compute.__doc__ = fn.__doc__
    return compute


_NEED = ((LAYOUT_ID, HELDOUT),)
_DRAWS = (K_SET, K_DRAWS)
STEPS = (
    stepping.Step(HELDOUT, "Held-out simulations", (), ()),
    stepping.Step("coverage", "Expected coverage", _NEED, _DRAWS + (K_COVERAGE,)),
    stepping.Step("sbc", "SBC", _NEED, _DRAWS + (K_SBC_BINS, K_SBC_LEVEL, K_SBC_FAMILY)),
    stepping.Step("tarp", "TARP coverage", _NEED, _DRAWS + (K_TARP,)),
    stepping.Step("recovery", "Parameter recovery", _NEED, _DRAWS),
    stepping.Step("contraction", "Contraction per parameter", _NEED, _DRAWS + (K_CONTRACTION,)),
    stepping.Step("local", "Local calibration", _NEED + ((LAYOUT_ID, "coverage"),),
                  (K_LOCAL_K, K_LOCAL_LEVEL)),
    stepping.Step("logprob", "Held-out log-probability", _NEED, (K_SET,)),
    stepping.Step("spectrum", "Effective rank", _NEED, (K_SET, K_VARIANCE)),
    stepping.Step("embedding", "Embedding of held-out simulations", _NEED, (K_SET,)),
    stepping.Step("info", "Information spectrum", _NEED, _DRAWS + (K_INFO,)),
    stepping.Step("replicate", "Replicate consistency", _NEED, _DRAWS + (K_CORRECT,)),
)
_COMPUTE = {"coverage": _coverage, "sbc": _sbc, "tarp": _tarp, "recovery": _recovery,
            "contraction": _contraction, "local": _local, "logprob": _logprob,
            "spectrum": _spectrum, "embedding": _embedding, "info": _info,
            "replicate": _replicate}
LAYOUT = stepping.Layout(
    LAYOUT_ID, LAYOUT_NAME, STEPS, _inputs,
    dict([(k, _reported(f)) for k, f in _COMPUTE.items()], heldout=_heldout_needs_a_source),
    None)


def _value(project, key, params):
    """The value of `key` in force: of `params`, else the project's file's."""
    if params and key in params:
        return toolconfig.normalise(key, params[key])
    return toolconfig.read(project)[key]


def run(project, subject, step, params=None, progress=None, cancel=None, route="local"):
    """Runs one step (stepping.run) and returns its record without arrays.

    subject   None (the records are the model's)
    params    None or {key: value} laid over the project's configuration
    progress  None or a callable given block 71's record
    cancel    None or a callable returning bool
    route     "local" | "hpc"

    The held-out set and the draws per observation are judged against the
    held-out arrays first (DiagnosticsRefused); a step that uses the draws
    then runs with toolconfig's context `heldout_arrays`."""
    s = next((x for x in STEPS if x.id == step), None)
    context = None
    if s is not None and s.id != HELDOUT:
        _model_path(project)
        rec = results.read_record(project, LAYOUT_ID, None, HELDOUT)
        if rec is None:
            raise _no_heldout()
        info = rec["summary"]
        if K_SET in s.keys:
            _check_set(_value(project, K_SET, params))
        if K_DRAWS in s.keys:
            S = _value(project, K_DRAWS, params)
            _check_draws(S, info)
            if s.id == "replicate":
                _check_replicate(S, info)
            context = {"heldout_arrays": {"n_post": info["n_post"]}}
    return stepping.run(LAYOUT, project, subject, step, params=params, progress=progress,
                        cancel=cancel, route=route, context=context)


def states(project, subject=None):
    """{step id: {"state", "reasons"}} of `heldout` and the eleven steps."""
    return stepping.states(LAYOUT, project, subject)


def read(project, subject, step):
    """results.read of a step's record (arrays included), None when absent."""
    return results.read(project, LAYOUT_ID, subject, step)


def problems(project, subject=None, params=None):
    """[problems.problem dicts] of the values in force, without running a step:
    "refuse" for what stops every step, or every step that uses the draws;
    "advise" for the rest (the frame's two advices, a bank that may be the
    training's, and why Replicate consistency alone will be refused)."""
    try:
        cfg = stepping.config(project, params)
        S = cfg[K_DRAWS]
    except toolconfig.ConfigRefused as exc:
        return exc.problems or [exc.as_problem()]
    try:
        _model_path(project)
        rec = results.read_record(project, LAYOUT_ID, None, HELDOUT)
        if rec is None:
            raise _no_heldout()
    except DiagnosticsRefused as exc:
        return [exc.as_problem()]
    info, out = rec["summary"], []

    def collect(check, *args, **over):
        try:
            check(*args)
        except DiagnosticsRefused as exc:
            out.append(dict(exc.as_problem(), **over))

    collect(_check_set, cfg[K_SET])
    collect(_check_draws, S, info)
    collect(_check_replicate, S, info, severity="advise")
    N, B, k = info["N"], cfg[K_SBC_BINS], cfg[K_LOCAL_K]
    if info["heldout_by"] == BY_OTHER:
        out.append(problem("Another bank", "the held-out simulations are not the training bank's",
                           "Nothing in the model file can prove that its networks were not "
                           "trained on them.", severity="advise"))
    if N / float(B) < ROWS_PER_BIN:
        out.append(problem("Few observations per bin", "about %d per rank bin" % round(N / B),
                           "With %d bins the %d held-out networks leave few in each: the "
                           "histogram shows noise. The curve beside it does not depend on the "
                           "bins." % (B, N), key=K_SBC_BINS, severity="advise",
                           values={"bins": B, "N": N, "rows_per_bin": ROWS_PER_BIN}))
    if k > N / float(LOCAL_SHARE):
        out.append(problem("A wide neighbourhood", "%d of %d observations per local estimate"
                           % (k, N), "A neighbourhood of more than a quarter of the held-out set "
                           "is no longer local.", key=K_LOCAL_K, severity="advise",
                           values={"k": k, "N": N, "share": LOCAL_SHARE}))
    return out


# ------------------------------------------------------------------ without a step
def training(project):
    """The model's training as its file holds it (Bundle.training(), block 48):
    {"members": [{"epoch", "npe", "val_npe", ...}], "search": dict | None}, or
    None: "not in this model file"."""
    return _bundle(project).training()


def model(project):
    """The model for the Model page: session.model_of of the project's bundle."""
    from sbitool import session
    return session.model_of(_bundle(project))
