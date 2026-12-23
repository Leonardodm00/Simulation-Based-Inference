"""Block 87: the Neuronal dynamics engine (specs/SPEC.md block 87; D-244, D-280 answers 10 (a)
and 11 (a), ruling O13).

The two steps of the Neuronal dynamics layout, `rates` (Smoothed rates) and `pca` (PCA), as
result records, computed by block 83's functions (sbitool/dynamics.py) on the spikes that
Processing detected. This module computes no statistic of its own and opens no recording:
spikes, statuses, bursts and window bands are read from Processing's RECORDS, so a rewritten
Processing record makes these steps stale by its digest. The sequence of a step (values, needs,
digests, record) is sbitool/stepping.py's.

Notation: block 83's (sbitool/dynamics.py: dt, sigma, K, E, X, p, y_j, lambda_j, F_j, h_j, k*, V),
and (units in brackets; shapes in parentheses)
    E_0          the recording's electrodes, in increasing id
    fs_raw       the raw sampling rate [Hz] (`fs_hz` of the record processing:det)
    N_e          the number of spikes of electrode e
    s_{e,i}      sample index / fs_raw [s], i = 1..N_e: the spike times of electrode e
    T_rec        the recording's duration [s] (`T_rec_s` of processing:det)
    A            the active electrodes: status "ok" in processing:win (one rule, O13)
    chosen       `dynamics.electrodes` restricted to the recording's ids, in increasing id,
                 whatever their status; A when that list is empty
    n            `dynamics.pca.n_components`; q = min(K, E)
    B_net        the number of network bursts (block 83's rule, on A)

The rates here are per electrode, with this layout's own bins and smoothing. They are NOT the
model's input, which is the extractor's trace per subregion (D-280 answer 10).

Pure ASCII, LF only.
"""

import math

import numpy as np

from sbitool import cache, dynamics, panels, results, stepping, toolconfig
from sbitool.problems import problem
from sbitool.progress import Reporter

LAYOUT_ID = "dynamics"
UPSTREAM_ID = "processing"
KEY_TO_END = "dynamics.span.to_end"     # the one key of this layout that block 83 does not name
ACTIVE_STATUS = "ok"            # the status that makes an electrode active (ruling O13)
ACTIVITY_DT_S = 0.1             # the bins of `overview`'s activity [s] (dyn_data.py ACT_DT)
FLOAT_BYTES = 8                 # one float64 entry of X
MS_PER_S = 1000.0

NAME_TOO_LARGE = "The rates are too large"
NAME_NARROW = "Smoothing narrower than a bin"
NAME_NO_PROCESSING = "Processing has not been run for this recording"
NAME_OLD_PROCESSING = "Processing is out of date for this recording"

STEPS = (
    stepping.Step("rates", "Smoothed rates",
                  ((UPSTREAM_ID, "det"), (UPSTREAM_ID, "win"), (UPSTREAM_ID, "bursts")),
                  (dynamics.KEY_BIN, dynamics.KEY_SMOOTH, dynamics.KEY_SPAN_START,
                   KEY_TO_END, dynamics.KEY_SPAN_END, dynamics.KEY_ELECTRODES,
                   dynamics.KEY_MIN_FRACTION)),
    stepping.Step("pca", "PCA", ((LAYOUT_ID, "rates"),),
                  (dynamics.KEY_STANDARDISE, dynamics.KEY_N_COMPONENTS, dynamics.KEY_FRACTION)))

# Processing's names, for the refusal "Processing, Detection: not run"
NEED_NAMES = {(UPSTREAM_ID, "det"): ("Processing", "Detection"),
              (UPSTREAM_ID, "win"): ("Processing", "Subregions and windows"),
              (UPSTREAM_ID, "bursts"): ("Processing", "Bursts")}


# ------------------------------------------------------------------ Processing's records
def _processing():
    """Block 86's module, imported only when a function needs it."""
    from sbitool import processing
    return processing


def _inputs(project, subject):
    """{"source": sha256 hex}: Processing's own inputs (results.load_folder needs the digest)."""
    return _processing().LAYOUT.inputs(project, subject)


def _upstream(project, subject, cfg):
    return stepping.own_upstream(_processing().LAYOUT, project, subject, cfg)


def _by_electrode(electrodes, counts, values):
    """{e: values[c_{e-1}:c_e]}: `values` stored electrode after electrode, counts[i] entries
    (along axis 0) for electrodes[i]."""
    return dict(zip(electrodes.tolist(), np.split(values, np.cumsum(counts)[:-1])))


def _spike_times(det):
    """{e: (N_e,) float64 [s]} of the record processing:det: sample index / fs_raw."""
    a = det["arrays"]
    return _by_electrode(a["electrodes"], a["counts"],
                         a["samples"].astype(np.float64) / float(det["summary"]["fs_hz"]))


def _active(win):
    """A, in increasing id: the electrodes whose status in processing:win is "ok"."""
    a = win["arrays"]
    return a["electrodes"][a["status"] == panels.STATUSES.index(ACTIVE_STATUS)].tolist()


def _chosen(listed, ids, active):
    """The chosen electrodes: the ids of the recording that are in `listed`, in increasing id;
    `active` when `listed` is empty."""
    if not listed:
        return list(active)
    want = set(listed)
    return [e for e in ids if e in want]


def _span(cfg, T_rec):
    """dynamics.span of the configuration: (t_0, t_end) [s]."""
    return dynamics.span(cfg[dynamics.KEY_SPAN_START], cfg[dynamics.KEY_SPAN_END],
                         cfg[KEY_TO_END], T_rec)


# ------------------------------------------------------------------ the steps
def _check_size(t0, t_end, bin_s, n_electrodes):
    """Refuses rates X (K, E) of more than cache.MAX_ARRAY_BYTES bytes, with K =
    floor((t_end - t_0) / dt + 1e-9) and E the number of CHOSEN electrodes (those that
    dynamics.rates leaves out are not known before computing)."""
    K = int(math.floor((t_end - t0) / bin_s + dynamics.BIN_COUNT_EPS))
    if FLOAT_BYTES * K * n_electrodes > cache.MAX_ARRAY_BYTES:
        raise dynamics.DynamicsRefused(
            NAME_TOO_LARGE, "%d bins x %d electrodes" % (K, n_electrodes),
            "The rates would take %d bytes, above the %d a result may hold. Use wider bins, a "
            "shorter span or fewer electrodes."
            % (FLOAT_BYTES * K * n_electrodes, cache.MAX_ARRAY_BYTES), key=dynamics.KEY_BIN)


def _compute_rates(ctx):
    """dynamics.span, dynamics.rates (the chosen electrodes), dynamics.network_bursts (A)."""
    p = ctx.params
    det, win, bur = (ctx.need(UPSTREAM_ID, s) for s in ("det", "win", "bursts"))
    T_rec = float(det["summary"]["T_rec_s"])
    active = _active(win)
    chosen = _chosen(p[dynamics.KEY_ELECTRODES], det["arrays"]["electrodes"].tolist(), active)
    rep = Reporter(ctx.step_name, ("Smoothed rates", "Network bursts"), callback=ctx.progress)
    rep.start("Smoothed rates")
    t0, t_end = _span(p, T_rec)
    _check_size(t0, t_end, p[dynamics.KEY_BIN], len(chosen))
    r = dynamics.rates(_spike_times(det), chosen, t0, t_end, p[dynamics.KEY_BIN],
                       p[dynamics.KEY_SMOOTH])
    ctx.check()
    rep.start("Network bursts")
    b = bur["arrays"]
    nb = dynamics.network_bursts(_by_electrode(b["electrodes"], b["burst_counts"],
                                               b["burst_times"]),
                                 active, T_rec, p[dynamics.KEY_MIN_FRACTION])
    rep.finish()
    arrays = {"t": r["t"], "x": r["x"], "pop": r["pop"],
              "electrodes": np.array(r["electrodes"], dtype=np.int64),
              "dropped": np.array(r["dropped"], dtype=np.int64), "network_bursts": nb["bursts"]}
    summary = {"rec": ctx.subject, "K": r["K"], "E": r["E"], "dt": r["dt"], "t0": r["t0"],
               "t1": r["t1"], "T_rec": T_rec, "n_chosen": len(chosen),
               "n_dropped": len(r["dropped"]), "radius_bins": r["radius_bins"],
               "kernel_exceeds_span": r["kernel_exceeds_span"], "n_active": nb["n_active"],
               "burst_need": nb["need"], "min_fraction": p[dynamics.KEY_MIN_FRACTION]}
    return arrays, summary, ()


def _compute_pca(ctx):
    """dynamics.pca on the record's X; dynamics.interval_means over the network bursts;
    dynamics.inside_outside of y_1 over them."""
    p = ctx.params
    r = ctx.need(LAYOUT_ID, "rates")["arrays"]
    rep = Reporter(ctx.step_name, ("PCA", "Burst means"), callback=ctx.progress)
    rep.start("PCA")
    P = dynamics.pca(r["x"], p[dynamics.KEY_STANDARDISE], p[dynamics.KEY_N_COMPONENTS],
                     p[dynamics.KEY_FRACTION])
    ctx.check()
    rep.start("Burst means")
    Y, bursts = P["scores"], r["network_bursts"]
    m = dynamics.interval_means(Y, r["t"], bursts)
    io = dynamics.inside_outside(Y[:, 0], r["t"], bursts)
    n = Y.shape[1]
    burst_mean = np.full((len(bursts), n), np.nan)      # NaN: no bin centre inside the burst
    for i, v in enumerate(m["means"]):
        if v is not None:
            burst_mean[i] = v
    rep.finish()
    arrays = {k: P[k] for k in ("scores", "loadings", "lambda", "cum", "held", "mean")}
    if P["sd"] is not None:
        arrays["sd"] = P["sd"]
    arrays["burst_mean"] = burst_mean
    arrays["burst_n"] = np.array(m["n"], dtype=np.int64)
    summary = {"rec": ctx.subject, "K": P["K"], "E": P["E"], "q": P["q"], "n": n,
               "k_star": P["k_star"], "total": P["total"], "inside": io["inside"],
               "outside": io["outside"], "n_inside": io["n_inside"],
               "standardised": P["sd"] is not None}
    return arrays, summary, ()


LAYOUT = stepping.Layout(LAYOUT_ID, "Neuronal dynamics", STEPS, _inputs,
                         {"rates": _compute_rates, "pca": _compute_pca}, _upstream, NEED_NAMES)


# ------------------------------------------------------------------ the engine's functions
def run(project, subject, step, params=None, progress=None, cancel=None, route="local"):
    """Runs one step ("rates" or "pca") and writes its record: stepping.run. Returns
    results.read_record. No context is given to toolconfig: a span that does not fit the
    recording is refused by dynamics.span, and a key of another layout cannot block a step."""
    return stepping.run(LAYOUT, project, subject, step, params, progress, cancel, route)


def states(project, subject):
    """{"rates", "pca": {"state": "not_run" | "done" | "stale", "reasons": [str]}}."""
    return stepping.states(LAYOUT, project, subject)


def read(project, subject, step):
    """results.read of the step's record (arrays included), or None."""
    return results.read(project, LAYOUT_ID, subject, step)


def problems(project, subject, params=None):
    """[problems.problem dict]: what `run` would refuse and can be told without a run, with
    `params` ({key: value}) laid over the project's configuration.

    A refused configuration alone (toolconfig's problems, no context); else, in this order,
    "Processing has not been run for this recording" (without a key: the steps that `rates`
    needs and that have not run), "Too few electrodes", "Span too short", "More components than
    electrodes" (severity "refuse") and "Smoothing narrower than a bin" ("advise"). The checks
    of the values that need a Processing step that is not done (T_rec and the ids: Detection;
    A: Subregions and windows) are not made. A STALE Processing step is told after the missing
    ones, as "Processing is out of date for this recording" with the reason of each
    (orchestrator, 2026-12-23: the run refuses it, so Run must not look ready)."""
    try:
        cfg = stepping.config(project, params)
        st = stepping.states(_processing().LAYOUT, project, subject, cfg)
    except toolconfig.ConfigRefused as exc:
        return list(exc.problems) or [exc.as_problem()]
    det = results.read(project, UPSTREAM_ID, subject, "det") \
        if st["det"]["state"] == "done" else None
    out, missing = [], [name for (_l, s), (_p, name) in NEED_NAMES.items()
                        if st[s]["state"] == "not_run"]
    if missing:
        out.append(problem(NAME_NO_PROCESSING, "not run: " + ", ".join(missing),
                           "The rates are made of the spikes that Detection finds; which "
                           "electrodes are active comes from Subregions and windows, and the "
                           "recording's bursts from each electrode's Bursts. Run them in "
                           "Processing first."))
    old = ["%s (%s)" % (name, st[s]["reasons"][0]) for (_l, s), (_p, name) in NEED_NAMES.items()
           if st[s]["state"] == "stale"]
    if old:
        # `run` refuses a stale need as it refuses a missing one (stepping.check): told before
        out.append(problem(NAME_OLD_PROCESSING, "out of date: " + "; ".join(old),
                           "A value these steps ran with has changed since, so their records "
                           "no longer belong to the configuration. Run them again in Processing."))

    def told(fn, *args):
        try:
            fn(*args)
        except dynamics.DynamicsRefused as exc:
            out.append(exc.as_problem())

    n_chosen, listed = None, cfg[dynamics.KEY_ELECTRODES]
    if det is not None and listed:
        n_chosen = len(_chosen(listed, det["arrays"]["electrodes"].tolist(), ()))
    elif det is not None and st["win"]["state"] == "done":
        n_chosen = len(_active(results.read(project, UPSTREAM_ID, subject, "win")))
    if n_chosen is not None and n_chosen < dynamics.MIN_ELECTRODES:
        # refused by block 83 on the number alone, before any other argument is read
        told(dynamics.rates, {}, range(n_chosen), 0.0, 0.0, 0.0, 0.0)
    if det is not None:
        told(_span, cfg, float(det["summary"]["T_rec_s"]))
    n = cfg[dynamics.KEY_N_COMPONENTS]
    if n_chosen is not None and dynamics.MIN_ELECTRODES <= n_chosen < n:
        out.append(problem(dynamics.NAME_MORE, "%d components from %d electrodes" % (n, n_chosen),
                           "PCA of %d electrodes has at most %d components; %d are asked for."
                           % (n_chosen, n_chosen, n), key=dynamics.KEY_N_COMPONENTS,
                           values={"components": n, "electrodes": n_chosen}))
    sigma, dt = cfg[dynamics.KEY_SMOOTH], cfg[dynamics.KEY_BIN]
    if sigma < dt:
        out.append(problem(NAME_NARROW, "%.1f ms against bins of %.1f ms"
                           % (MS_PER_S * sigma, MS_PER_S * dt),
                           "The kernel barely reaches the next bin: the rates are nearly the raw "
                           "counts, the trajectory becomes jagged. The run accepts it.",
                           key=dynamics.KEY_SMOOTH, severity="advise",
                           values={"smoothing_s": sigma, "bin_s": dt}))
    return out


def overview(project, subject):
    """What the layout shows before any run, from the records processing:det and processing:win
    (no record is written, nothing is read from the recording):

    rec            the subject
    T_rec          the duration [s]
    electrodes     (E_0,) int64, the ids in increasing order
    positions      `positions_um` of processing:det, as recorded there [um], or None
    status         (E_0,) int8, the index in panels.STATUSES
    subregions     {"center": (C,) int64, "members": (C, n_e) int64}, electrode ids
    window_bands   (n_w, 2) float64 [s]
    activity       (floor(T_rec / 0.1 + 1e-9),) int64: the spikes of A in the bins
                   [0.1 i, 0.1 (i + 1)) s, the last one closed (numpy.histogram)
    activity_dt    0.1 [s]
    processing     {"det", "win": {"state", "reasons"}}: a stale record is shown and said so

    stepping.StepRefused when Detection or Subregions and windows has not run."""
    st = stepping.states(_processing().LAYOUT, project, subject)
    recs = {}
    for s in ("det", "win"):
        recs[s] = results.read(project, UPSTREAM_ID, subject, s)
        if recs[s] is None:
            raise stepping.StepRefused(LAYOUT.name, "%s, %s: not run"
                                       % NEED_NAMES[(UPSTREAM_ID, s)], "Run that step first.")
    det, w = recs["det"], recs["win"]["arrays"]
    T_rec = float(det["summary"]["T_rec_s"])
    times = _spike_times(det)
    n_bins = int(math.floor(T_rec / ACTIVITY_DT_S + dynamics.BIN_COUNT_EPS))
    spikes = np.concatenate([times[e] for e in _active(recs["win"])] or [np.zeros(0)])
    activity = np.histogram(spikes, bins=np.arange(n_bins + 1) * ACTIVITY_DT_S)[0]
    return {"rec": subject, "T_rec": T_rec, "electrodes": det["arrays"]["electrodes"],
            "positions": det["summary"]["positions_um"], "status": w["status"],
            "subregions": {"center": w["sub_center"], "members": w["sub_members"]},
            "window_bands": w["window_bands"], "activity": activity.astype(np.int64),
            "activity_dt": ACTIVITY_DT_S, "processing": {s: st[s] for s in ("det", "win")}}
