"""Block 89: the Posteriors engine (specs/SPEC.md block 89, the rulings of blocks 84, 85, 89 and
"Wave E2 as built"; D-206, D-266, D-278, D-280 (1), (3), (4), (6), (16), (17), D-305).

The steps of the Posteriors layout on a project, per RECORDING (windows, draws, gate, summaries,
local) and per NODE of the hierarchy (node, sample, structure, cond, ccorr; nodes.py says which
windows form a node), each written as a block 82 record. This module holds no estimator: the
windows are block 44's through the session (49), the draws and the gate block 45's and ev_gate's,
the node's density, candidates, sampler, mixing diagnostic and structure block 84's (poststruct),
the conditionals block 85's (conditionals), the local calibration block 88's (diagnostics). The
sequence of a step (values, needs, digests, record) is sbitool.stepping's, for every step.

Notation (block 84's; units in brackets; shapes in parentheses; axes 0-based in arrays)
    p, M, d_z     parameters; members of the ensemble; the embedding's size
    W, fs_ifr     a window's length [bins]; the trace's rate [Hz]; W / fs_ifr a window's length [s]
    u             (p,) a point of the open unit box, the coordinate of every density and draw;
                  theta_k = lo_k + u_k (hi_k - lo_k) the physical value [the parameter's unit]
    r, C, j, c_j  a recording; the number of subregions of its partition, the bundle's n_subsets;
                  j = 0 .. C - 1 a subregion's index there, in the extractor's order; the id of its
                  centre electrode
    E_r, D_r      r's electrodes excluded before the partition; the centres of its subregions
                  discarded after it, in every layout (toolconfig.exclusions, block E1)
    L_r           the centres of r's subregions left out of the posterior: the other layouts keep
                  them, no network here is given their windows (block E2)
    x_i, z_{m,i}  (W,) window i [spikes per bin per electrode]; (d_z,) member m's embedding of it
    log q_E       logsumexp_m log q_m(u | x_i) - log M [nats]
    I_n, |I_n|    the node's used windows and their number `n_used`
    J_n(u)        sum_{i in I_n} log q_E(u | x_i) [nats]; pi_n = exp(J_n) / Z_n on the box, the
                  posterior given all windows of n if they share one u and are independent given it
    C_n, u_n      the candidates (each window's K_h draws of highest log q_E); the best of them
    S             the draws of pi_n: chains x draws per chain
    G, N          the conditionals' grid [points per axis]; the conditioning draws
    U             (S, p) the kept draws of pi_n(u) = p(u | x_i, i in I_n), the record `sample`'s
    [lo_k, hi_k]  the conditionals' grid on axis k, in u: poststruct.limits(U)[k], the range of
                  the draws widened by 5 % of it on each side, within [0, 1] (computed level: it
                  depends on the draws, not on pi_n alone); for `cond` at the best vector, which
                  needs no draws of pi_n, the same rule on C_n's points

Parts. `sample` (one part's unit: a group of chains, poststruct.group_slices) and `ccorr` (one
condition) are computed unit by unit into files results/nodes/<id>/parts/<step>-<key>/
part-<unit>.npz, <key> the first 16 hex digits of the sha256 of what fixes their numbers. `run`
is every unit still missing, then the merge; `run_part` some of the units; `merge` the record from
the files. A cancelled or longer run goes on from them; this module deletes none.

Several nodes (block E8, D-350). Wherever a public function takes a node it also takes a SET of
nodes of one level (nodes.py: "nodes:<level>:<names>", "nodes:<id>", {level, names}). A set of one
is that node; of two or more it is node_sets.py's, which calls these same functions node by node.

A node's records name in `inputs` the model and, for every member recording, "draws:<first 12 hex
digits of its source digest>" = the npz sha256 of its record `draws`.

Pure ASCII, LF only.
"""

import datetime
import functools
import hashlib
import io
import math
import os
import re
import time

import numpy as np

from sbitool import cache, node_sets, nodes, stepping, toolconfig
from sbitool import conditionals as CO
from sbitool import poststruct as PS
from sbitool import progress as PG
from sbitool import results as R
from sbitool.problems import Refusal, problem

LAYOUT_ID, LAYOUT_NAME = "posteriors", "Posteriors"
SUBJECT = {True: "a node", False: "a recording"}

_I, _N, _C = "inference.", "inference.node.", "inference.conditional."
K_START, K_END = _I + "span.start_s", _I + "span.end_s"
K_EXCLUDED, K_EXCLUDED_HERE = toolconfig.EXCLUDED, toolconfig.EXCLUDED_HERE     # E_r's two lists
K_DISCARDED, K_LEFT_OUT = toolconfig.DROPPED_HERE, toolconfig.LEFT_OUT_HERE     # D_r, L_r
K_N_POST, K_SEED, K_BINS = _I + "n_post", _I + "seed", _I + "summaries.bins"
K_LOCAL_K, K_LOCAL_LEVEL = "diagnostics.local.n_neighbors", "diagnostics.local.band_level"
K_FLAGGED, K_CANDIDATES = _N + "exclude_flagged", _N + "candidates_per_window"
K_CHAINS, K_WARMUP, K_KEEP = _N + "chains", _N + "warmup", _N + "draws_per_chain"
K_WHITEN = _N + "whiten"
K_POINT, K_DRAW, K_N, K_GRID = _C + "point", _C + "draw", _C + "n_draws", _C + "grid"

GRID_LO, GRID_HI = 0.0, 1.0     # in u: the grid of the conditionals' records written before block
                                # E3, the prior's bounds (ruling P7); no new record uses them
FROM_DRAWS, FROM_CANDIDATES, FROM_PRIOR = "draws", "candidates", "prior"    # `limits_from`
_RANGE_OF = {FROM_DRAWS: "the node's draws", FROM_CANDIDATES: "the windows' candidates",
             FROM_PRIOR: "the prior"}
BEAT_NATS = 1.0                 # a draw this much above u_n is said in the record
SRC_DIGITS = 12                 # of a source digest, in the name "draws:<...>"
KEY_DIGITS = 16                 # of a parts folder's key
PARTS = "parts"
STEPS_WITH_PARTS = ("sample", "ccorr")
FED, LEFT_OUT, DISCARDED = "fed", "left_out", "discarded"      # a subregion's `state`
TIMED_WINDOWS = 50              # above it a call is timed on this many windows and scaled
TIMED_CALLS = 3                 # of which the least is kept
_NO_FILE = "0" * 64             # the digest of a model or a record that is not there

NOTE_SAMPLE = ("the length of the run is fixed; how many EFFECTIVE draws it gives depends on how "
               "correlated the parameters are, and is known only afterwards")
NOTE_NONE = "not estimated"
NOTE_HPC = "this is this computer's time, not the cluster's; one part takes seconds_per_part"
NAME_RECORDING = "The recording cannot be used"
NAME_NO_LOCAL = "The local calibration cannot run"
NAME_UNUSABLE = "The draws cannot be used yet"
NAME_POINT = "The conditioning point may not be typical"


class PosteriorsRefused(Refusal):
    """Something the Posteriors layout cannot do."""


def _first_line(exc):
    return (str(exc).splitlines() or [""])[0].strip() or type(exc).__name__


def _quiet(*_a, **_k):
    return None


def _num(v):
    """A float for a summary, None when it is not finite (plain JSON)."""
    v = float(v)
    return v if math.isfinite(v) else None


def _shown(v):
    """A setting's value in a sentence: a float with %g (0.3, not 0.30000000000000004)."""
    return "%g" % v if isinstance(v, float) else "%s" % (v,)


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ the model
_OPEN = {}                      # the last bundle read: {(path, size, mtime_ns): Bundle}


def _model_digest(project):
    m = project.describe(list_sources=False)["model"]
    return R.digest_source(project, m["path"]) if m["found"] else _NO_FILE


def _bundle(project):
    """The project's bundle, read again only when its file changes."""
    from sbitool import bundle as bundle_mod
    m = project.describe(list_sources=False)["model"]
    if not m["found"]:
        raise PosteriorsRefused("No model", "the project has no model file",
                                "Choose the model's file on the front page%s."
                                % (": %s is not there" % m["path"] if m["path"] else ""))
    st = os.stat(m["path"])
    key = (m["path"], st.st_size, st.st_mtime_ns)
    b = _OPEN.get(key)      # a local name: another thread may clear _OPEN (states during a run)
    if b is None:
        try:
            b = bundle_mod.read(m["path"])
        except (bundle_mod.BundleError, OSError) as exc:
            raise PosteriorsRefused("The model cannot be read", _first_line(exc),
                                    "The file is damaged or is not a model file.") from exc
        _OPEN.clear()
        _OPEN[key] = b
    return b


def _models(bundle):
    from sbitool import bundle as bundle_mod
    from sbitool import model
    try:
        return model.load(bundle)
    except bundle_mod.BundleError as exc:
        raise PosteriorsRefused("The model cannot be read", _first_line(exc), "A network's saved "
                                "state does not fit the model's file.") from exc


def _parameters(bundle):
    """(names, bounds or None) of the manifest."""
    par = bundle.manifest["parameters"]
    return list(par["names"]), par["bounds"]


def _infer(bundle, x, ids, n_post, seed):
    """infer.run, its refusals named."""
    from sbitool import infer
    try:
        return infer.run(bundle, x, ids=ids, n_post=n_post, seed=seed, log=_quiet)
    except infer.InferRefused as exc:
        raise PosteriorsRefused("The inference is refused", _first_line(exc),
                                "The windows or the settings do not fit the model.") from exc


# ------------------------------------------------------------------ the values
_SPAN_RE = re.compile(re.escape(K_END) + r": (\S+) is not after the start (\S+)")


def context(project):
    """toolconfig's context from the project's model: {"bundle_sample": {"n_post", "seed", "M"}}
    (the bundle's sample gives the defaults of inference.n_post and inference.seed, D-280 (17));
    {} when the project has no readable model. It validates nothing: pass it to toolconfig.read
    (with only=() to take the defaults without holding the file to the context's ranges)."""
    out = {}
    try:
        man = _bundle(project).manifest
        out["bundle_sample"] = {"n_post": man["sample"]["n_post"],
                                "seed": man["sample"]["seed"], "M": man["M"]}
    except PosteriorsRefused:
        pass                        # the step that needs the model refuses it by name
    return out


def _config(project, params, step=None, subject=None):
    """(cfg, context): stepping.config with the bundle's sample as context (D-280 (17)), and for a
    conditional at a chosen draw the number S of the node's draws."""
    ctx = context(project)
    keys = stepping.layout_keys(LAYOUT)
    try:
        cfg = stepping.config(project, params, ctx, keys)
        if step == "cond" and cfg[K_POINT] == "draw":
            rec = R.read_record(project, LAYOUT_ID, subject, "sample")
            if rec is not None:
                ctx["draws"] = rec["summary"]["S"]
                cfg = stepping.config(project, params, ctx, keys)
    except toolconfig.ConfigRefused as exc:
        for p in exc.problems or [exc.as_problem()]:
            m = _SPAN_RE.search(p["line"])
            if m:
                raise PosteriorsRefused("The span ends before it starts", "end %s s, start %s s"
                                        % m.groups(), "No window lies in an empty span.",
                                        key=K_END) from exc
        raise
    return cfg, ctx


# ------------------------------------------------------------------ the subject
def _is_node(subject):
    return isinstance(subject, str) and subject.startswith(nodes.PREFIX)


def _subject(project, subject):
    """(the records' subject, the resolved node or None)."""
    if _is_node(subject):
        node = nodes.resolve(project, subject)
        return nodes.PREFIX + node["id"], node
    if subject not in nodes.recordings(project):
        raise PosteriorsRefused("Unknown recording", "%s is not a recording of the project"
                                % (subject,), "Its source may have been removed, renamed or "
                                "disconnected.")
    return subject, None


def _draws_name(source):
    return R.DRAWS_PREFIX + source[:SRC_DIGITS]


def _recording_inputs(project, subject):
    return {"source": nodes.source_digest(project, subject), "model": _model_digest(project)}


def _node_inputs(project, node):
    """{"model", "draws:<12 hex>" per member recording}: the npz sha256 of its record `draws` as it
    is now, _NO_FILE without one. A member whose source and record are both not on this disk (the
    cluster holds the node's record only) keeps the digest the node's record names: nothing here
    can contradict it."""
    known = nodes.recordings(project)
    recorded = None
    out = {"model": _model_digest(project)}
    for m in node["members"]:
        name = _draws_name(m["source"])
        if name in out:
            continue
        s, where = nodes.place(project, m, known)
        if where == nodes.AWAY:
            if recorded is None:
                r = R.read_record(project, LAYOUT_ID, nodes.PREFIX + node["id"], "node")
                recorded = {} if r is None else r["inputs"]
            out[name] = recorded.get(name, _NO_FILE)
            continue
        rec = R.read_record(project, LAYOUT_ID, s, "draws") if where == nodes.HERE else None
        out[name] = _NO_FILE if rec is None else rec["outputs"]["npz_sha256"]
    return out


def _member_reasons(project, node, cfg):
    """One reason per member recording whose posterior draws are not done under cfg."""
    known, out, seen = nodes.recordings(project), [], set()
    for m in node["members"]:
        s, where = nodes.place(project, m, known)
        if s in seen:
            continue
        seen.add(s)
        if where == nodes.GONE:
            out.append("%s: no longer a recording of this project with the same content" % s)
        elif where == nodes.HERE:
            st = stepping.states(_layout(None, "draws"), project, s, cfg)["draws"]["state"]
            if st != "done":
                out.append("%s: Posterior draws %s" % (s, st.replace("_", " ")))
    return out


# ------------------------------------------------------------------ steps of a recording
def _reporter(ctx, *stages):
    return PG.null() if ctx.progress is None else \
        PG.Reporter("%s:%s" % (LAYOUT_ID, ctx.step), stages, callback=ctx.progress)


def _need(ctx, step):
    """The arrays and the summary of a needed record of the same subject."""
    r = ctx.need(LAYOUT_ID, step)
    return r["arrays"], r["summary"]


def _extraction_differs(cfg, manifest):
    """[{"key", "project", "bundle"}]: the Processing settings that differ from the bundle's
    extraction, which alone governs the windows (D-280 (16))."""
    from sbitool.embeddings import model_values
    out = []
    for key, theirs in model_values(manifest).items():
        theirs = toolconfig.normalise(key, theirs)
        if cfg[key] != theirs:
            out.append({"key": key, "project": cfg[key], "bundle": theirs})
    return out


def _kept(centers, discarded, left_out):
    """(kept, absent) of windows.kept_subregions for the partition with the centres c_j =
    centers[j], D_r = `discarded` and L_r = `left_out`: the indices j whose centre is in neither;
    the listed ids that are the centre of no subregion. Refused when no subregion is kept, with
    the key of the list that removes the last one: D_r is applied first, so L_r's unless D_r
    alone holds every centre."""
    from sbitool import windows
    try:
        return windows.kept_subregions(centers, set(discarded) | set(left_out))
    except windows.NoSubregion as exc:
        alone = set(centers) <= set(discarded)
        raise PosteriorsRefused("No subregion is left", "all %d subregions are %s"
                                % (len(centers), "discarded" if alone else
                                   "discarded or left out" if set(centers) & set(discarded) else
                                   "left out"), "No window of this recording would be given to "
                                "the networks: keep at least one subregion.",
                                key=K_DISCARDED if alone else K_LEFT_OUT,
                                values={"subregions": len(centers)}) from exc


def _probe(s):
    """(probe, why_none) of the Session `s`: its `grid` as plain JSON and None, or None and the
    reason in one line."""
    from sbitool import session, windows
    try:
        return windows._jsonable(s.grid()), None
    except session.SessionError as exc:
        return None, _first_line(exc)


def _compute_windows(ctx):
    """The windows given to the encoder and the NPE; no network is run here.

    x (n, W) f4 and trace (C, K) f4 [spikes per bin per electrode], K the recording's bins, the
    traces of the whole partition; subregion, window_idx (n,) i8; t_start_s (n,) f8 [s]: the
    windows of the bundle's extraction with t_start >= t_a and t_start + W / fs_ifr <= t_b, the
    span [t_a, t_b] [s], whose subregion's centre is in neither D_r nor L_r. The partition is
    formed with E_r left out, and D_r and L_r remove WINDOWS from it: `subregion` is j, the index
    in the partition before any removal, so a node that names subregion j means the same one
    whatever is discarded or left out. (It does change with the partition: `partition_of`.)

    In the summary: `subregions`, for every j its index, center, members, state (FED, LEFT_OUT or
    DISCARDED; DISCARDED for a centre in both lists) and n_windows; per_subregion (C,), the same
    numbers; n the windows kept, n_span those whole in the span before the removal; excluded = E_r;
    discarded, left_out: the centres of D_r and of L_r that are the centre of a subregion, and
    discarded_absent, left_out_absent those that are not; partition_of: the digest of E_r and the
    bundle's extraction (what the partition of r is formed with): two records of r with one digest
    number the same subregions.

    `probe`: where EVERY electrode of r is (members of subregions, of none, and E_r), panels.grid's
    {"rows", "cols": int, the numbers of rows and columns; "pitch_um": float [um] between two
    neighbouring rows or columns, None when not known; "cell": {"<electrode id>": [row, column]},
    0-based, the row along y and the column along x, in units of the pitch}; None when r has no
    such place, `probe_why_none` then the reason in one line (None otherwise). A record written
    before block E7 has neither key.

    t_b = min(`inference.span.end_s`, T_rec), T_rec the recording's duration [s] (None: T_rec):
    one span serves the whole project, so an end beyond a shorter recording is clipped, not
    refused. The summary holds the span as used, `span_s`, and
    `span_clipped`. The record's params hold the key's value, not the clipped one: changing the
    end between two values that are both beyond T_rec makes this record stale although the same
    windows would come out (accepted: results.state compares the values)."""
    from sbitool import session, windows
    b = _bundle(ctx.project)
    if b.manifest.get("extraction") is None:
        raise PosteriorsRefused("The model takes no recording", "the bundle has no extraction",
                                "Nothing in the model's file says how to cut a recording into "
                                "windows.")
    entry = nodes.recordings(ctx.project)[ctx.subject]
    if entry is None:
        raise PosteriorsRefused(NAME_RECORDING, "%s: its source's folder is not on this disk"
                                % ctx.subject, "Connect the disk, or run the step where the "
                                "recording is.")
    W = int(b.manifest["W"])
    rep = _reporter(ctx, "recording", "windows")
    rep.start("recording", total=1)
    try:
        s = session.Session(b.path, entry["path"], entry["adapter"], entry["options"])
        ctx.check()
        desc = s.describe()
        held = {e["id"] for e in desc["recording"]["electrodes"]}
        out = toolconfig.exclusions(ctx.cfg, ctx.subject, held)
        discarded, left_out = out["dropped"], ctx.params[K_LEFT_OUT]
        s.set_excluded(out["excluded"])
        rep.start("windows", total=1)
        subs = s.subregions()           # the whole partition: the session is told of no discard
        kept, absent = _kept([q["center"] for q in subs], discarded, left_out)
        tr = s.traces()
        T_rec, window_s, fs = desc["recording"]["duration_s"], desc["window_s"], tr["fs_ifr_hz"]
        a, e = ctx.params[K_START], ctx.params[K_END]
        clipped = e is not None and float(e) > T_rec
        a, e = float(a), T_rec if e is None or clipped else float(e)
        if a >= T_rec:
            raise PosteriorsRefused("The span starts after the recording's end", "start %g s, the "
                                    "recording lasts %g s" % (a, T_rec), "Start the span earlier: "
                                    "nothing of this recording lies in it.", key=K_START,
                                    values={"start_s": a, "T_rec_s": T_rec})
        s.windows(a, e)                 # the session's own checks of the span
        x, ids = windows.cut(tr["x"], W, fs)
    except (session.SessionError, windows.WindowsError) as exc:
        raise PosteriorsRefused(NAME_RECORDING, _first_line(exc), "The recording, its source's "
                                "options or the span do not fit what the model's file asks "
                                "for.") from exc
    whole = (ids["t_start_s"] >= a) & (ids["t_start_s"] + window_s <= e)
    if not whole.any():
        raise PosteriorsRefused("No whole window in the span", "a window is %g s long%s"
                                % (window_s, ", the recording lasts %g s" % T_rec if clipped
                                   else ""), "Widen the span, or use a longer recording.", key=K_START,
                                values={"start_s": a, "end_s": e, "window_s": window_s,
                                        "T_rec_s": T_rec})
    keep = whole & np.isin(ids["subregion"], kept)
    arrays = {"x": x[keep], "trace": np.asarray(tr["x"], dtype=np.float32)}
    arrays.update((k, ids[k][keep]) for k in session.WINDOW_KEYS)
    per = np.bincount(arrays["subregion"], minlength=len(subs)).tolist()
    probe, why_none = _probe(s)
    summary = {"rec": ctx.subject, "n": int(keep.sum()), "n_span": int(whole.sum()),
               "n_sub": len(subs), "per_subregion": per,
               "T_rec": T_rec, "window_s": window_s, "fs_ifr_hz": fs, "W": W, "span_s": [a, e],
               "span_clipped": clipped,
               "excluded": s.excluded, "excluded_absent": out["excluded_absent"],
               "discarded": [c for c in discarded if c not in absent],
               "discarded_absent": [c for c in discarded if c in absent],
               "left_out": [c for c in left_out if c not in absent],
               "left_out_absent": [c for c in left_out if c in absent],
               "partition_of": cache.key("partition", {"excluded": s.excluded,
                                                       "extraction": b.manifest["extraction"]}),
               "subregions": [dict({k: q[k] for k in ("index", "center", "members")},
                                   state=DISCARDED if q["center"] in discarded else
                                   LEFT_OUT if q["center"] in left_out else FED,
                                   n_windows=per[q["index"]]) for q in subs],
               "probe": probe, "probe_why_none": why_none,
               "extraction_differs": _extraction_differs(ctx.cfg, b.manifest)}
    rep.finish()
    return arrays, summary, ()


def _compute_draws(ctx):
    """infer.run on the record's windows: its arrays (infer.ARRAYS, rows, the ids) and its JSON."""
    from sbitool import session
    a, _s = _need(ctx, "windows")
    rep = _reporter(ctx, "draws")
    rep.start("draws")
    res = _infer(_bundle(ctx.project), a["x"], {k: a[k] for k in session.WINDOW_KEYS},
                 ctx.params[K_N_POST], ctx.params[K_SEED])
    rep.finish()
    return res["arrays"], dict(res["json"], rec=ctx.subject), ()


def _critical(T_null, n_levels, alpha):
    """The smallest T = c / n_levels, c = 0..n_levels, whose p = (1 + #{T_null >= T}) / (1 +
    N_null) is below alpha; None when none is. Counted on the integers c, as ev_gate forms T."""
    c_null = np.sort(np.rint(np.asarray(T_null) * n_levels).astype(np.int64))
    c = np.arange(n_levels + 1)
    p = (1.0 + c_null.size - np.searchsorted(c_null, c, side="left")) / (1.0 + c_null.size)
    ok = np.flatnonzero(p < alpha)
    return None if ok.size == 0 else float(c[ok[0]] / float(n_levels))


def _compute_gate(ctx):
    """The model's own gate on the windows (ev_gate.gate, as infer.run calls it), without waiting
    for the draws, and the null values T_null (N_null,) of its statistic."""
    from sbitool import infer
    b = _bundle(ctx.project)
    man, x = b.manifest, _need(ctx, "windows")[0]["x"]
    P, g, gman = infer._evaluation(), b.gate_sets(), man["gate"]
    rep = _reporter(ctx, "networks", "gate")
    models = _models(b)
    rep.start("networks", total=len(models))
    z = []
    for m in models:
        ctx.check()
        z.append(P.ev_sample.embed(m, x, int(man["sample"]["batch_rows"])))
        rep.update(advance=1)
    rep.start("gate", total=1)
    r = P.ev_gate.gate(g["z_ref"], g["z_rank"], g["z_null"], np.stack(z), list(gman["factors"]))
    alpha = float(gman["alpha"])
    flag = np.asarray(r["p"] < alpha, dtype=bool)
    share = float(flag.mean())
    lo, hi = gman["size_lo"], gman["size_hi"]
    summary = {k: gman[k] for k in infer.JSON_GATE_KEYS[:7]}
    summary.update(rec=ctx.subject, n=int(flag.size), n_flagged=int(flag.sum()),
                   share_flagged=share,
                   T_crit=_critical(r["T_null"], int(man["M"]) * g["z_rank"].shape[1], alpha),
                   verdict=None if lo is None or hi is None else
                   "above" if share > hi else "below" if share < lo else "within")
    rep.finish()
    return {"gate_T": r["T"], "gate_p": r["p"], "gate_flag": flag, "gate_t": r["t"],
            "gate_r": r["r"], "gate_p_member": r["p_member"], "T_null": r["T_null"]}, summary, ()


def _compute_summaries(ctx):
    """Of the windows' OWN draws, no product: per window (copied from the draws' record), of their
    mixture over the windows (infer.MIXTURE_NOTE), and per member of the ensemble."""
    from sbitool import infer
    a, s = _need(ctx, "draws")
    p, bins = s["p"], ctx.params[K_BINS]
    mem = PS.members(a["draws"], a["draw_member"], s["M"])
    arrays = {k: a[k] for k in ("q05", "q50", "q95", "contraction", "mix_q05", "mix_q50",
                                "mix_q95")}
    arrays["mix_counts"] = PS.marginals(a["draws"].reshape(-1, p), bins)["counts"]
    arrays.update(("member_" + k, v) for k, v in mem.items())
    return arrays, {"rec": ctx.subject, "n": s["n"], "n_post": s["n_post"], "M": s["M"],
                    "bins": bins, "mixture_note": infer.MIXTURE_NOTE}, ()


def _no_heldout():
    return PosteriorsRefused("No held-out simulations",
                             "load the evaluation's arrays in Network diagnostics first",
                             "The local calibration compares the model with simulations held out "
                             "from its training.")


def _compute_local(ctx):
    """diagnostics.local_calibration at this recording's embeddings (EXPERIMENTAL)."""
    from sbitool import diagnostics
    r = diagnostics.local_calibration(ctx.project, _need(ctx, "draws")[0]["z"],
                                      ctx.params[K_LOCAL_K], ctx.params[K_LOCAL_LEVEL])
    arrays = {k: np.asarray(r[k]) for k in ("alpha_grid", "curves", "lo", "hi", "p_value",
                                            "inside")}
    summary = {k: r[k] for k in ("k", "N", "level", "n_null", "member", "experimental")}
    return arrays, dict(summary, rec=ctx.subject), ()


def _refuse_ppc(ctx=None):
    raise PosteriorsRefused("Posterior predictive check", "not available yet on either route",
                            "The predictive check needs the simulator of recordings on the "
                            "cluster; it is not built yet (block 92).")


# ------------------------------------------------------------------ step `node`
def _used_windows(project, node, exclude_flagged):
    """The node's windows read from its members' records `draws`, in the node's order.

    Returns (rows, arrays, facts): rows [(subject, row in its record)] of I_n; arrays of the used
    windows, along the windows' axis: draws, logq_draws, z, q50, subregion, window_idx, t_start_s;
    facts {subjects, n_windows, n_flagged, absent: the members of which no window was drawn}."""
    known = nodes.recordings(project)
    rows, subjects, absent, n_windows, n_flagged, recs = [], [], [], 0, 0, {}
    for m in node["members"]:
        s, _where = nodes.place(project, m, known)
        if s not in recs:
            r = R.read(project, LAYOUT_ID, s, "draws")
            if r is None:
                raise stepping.StepRefused(_step("node").name, "%s: Posterior draws not run" % s,
                                           "Run that step first.")
            recs[s] = r["arrays"]
            subjects.append(s)
        a = recs[s]
        mine = np.ones(a["subregion"].size, dtype=bool)
        if m["subregion"] is not None:
            mine &= a["subregion"] == m["subregion"]
        if m["window_idx"] is not None:
            mine &= np.isin(a["window_idx"], m["window_idx"])
        n_found = int(mine.sum())
        if n_found < (1 if m["window_idx"] is None else len(m["window_idx"])):
            absent.append(dict(m, subject=s))
        n_windows += n_found
        n_flagged += int((mine & a["gate_flag"]).sum())
        if exclude_flagged:
            mine &= ~a["gate_flag"]
        rows += [(s, int(i)) for i in np.flatnonzero(mine)]
    if n_windows == 0:
        raise nodes.NodeRefused(nodes.NAME, "Node: empty", "None of its windows is among the "
                                "windows drawn: check the span, the region and the window.")
    if not rows:
        raise PosteriorsRefused("No window left in the node", "all %d windows are flagged by the "
                                "gate" % n_windows, "Include flagged windows, or choose another "
                                "node.", key=K_FLAGGED, values={"windows": n_windows})

    def of(name):
        return np.stack([recs[s][name][i] for s, i in rows])
    arrays = {k: of(k) for k in ("draws", "logq_draws", "q50", "subregion", "window_idx",
                                 "t_start_s")}
    arrays["z"] = np.stack([recs[s]["z"][:, i] for s, i in rows], axis=1)
    return rows, arrays, {"subjects": subjects, "n_windows": n_windows, "n_flagged": n_flagged,
                          "absent": absent}


def _compute_node(ctx, node):
    """I_n, C_n and u_n: see the arrays' names; z (M, n_used, d_z), best_u, best_theta (p,),
    logq_at_best (n_used,) [nats], cand_u (n_c, p), cand_J (n_c,) [nats], cand_window (n_c,) into
    the used windows, window_q50_sd (p,): SD (ddof 1) over the used windows of their medians, in
    u: how much the windows disagree (NaN for one window). x (1, W): the window itself when
    n_used = 1, so that `sample` can draw from it without another record."""
    b = _bundle(ctx.project)
    _names, bounds = _parameters(b)
    rep = _reporter(ctx, "windows", "candidates")
    rep.start("windows", total=1)
    rows, w, facts = _used_windows(ctx.project, node, ctx.params[K_FLAGGED])
    n_used, subjects = len(rows), facts["subjects"]
    cand = PS.candidates(w["draws"], w["logq_draws"], ctx.params[K_CANDIDATES])
    density = PS.NodeDensity(_models(b), w["z"])
    ctx.check()
    rep.start("candidates", total=len(cand["u"]))
    best = PS.best_vector(density, cand, progress=lambda done, total: rep.update(done=done),
                          cancel=ctx.cancel)
    i = int(cand["window"][best["index"]])
    arrays = {"used_subject": np.array([subjects.index(s) for s, _i in rows], dtype=np.int64),
              "used_row": np.array([k for _s, k in rows], dtype=np.int64),
              "subregion": w["subregion"], "window_idx": w["window_idx"],
              "t_start_s": w["t_start_s"], "z": w["z"], "best_u": best["u"],
              "best_theta": PS.to_physical(best["u"][None], bounds)[0],
              "logq_at_best": best["logq_at_best"], "cand_u": cand["u"], "cand_J": best["J_all"],
              "cand_window": cand["window"], "cand_draw": cand["draw"],
              "window_q50_sd": w["q50"].astype(np.float64).std(axis=0, ddof=1) if n_used > 1
              else np.full(w["q50"].shape[1], np.nan)}
    if n_used == 1:
        s, k = rows[0]
        win = R.read(ctx.project, LAYOUT_ID, s, "windows")
        arrays["x"] = win["arrays"]["x"][k:k + 1]
    known = nodes.recordings(ctx.project)
    members = [dict(m, subject=nodes.place(ctx.project, m, known)[0]) for m in node["members"]]
    summary = dict(facts, spec=node["spec"], level=node["level"], name=node["name"],
                   id=node["id"], members=members, n_used=n_used, J_best=best["J"],
                   J_best_per_window=best["J"] / n_used, best_index=best["index"],
                   best_window={"subject": rows[i][0], "subregion": int(w["subregion"][i]),
                                "window_idx": int(w["window_idx"][i]),
                                "t_start_s": float(w["t_start_s"][i])})
    rep.finish()
    return arrays, summary, ()


def _titled(node_summary, **more):
    """What every panel of a node shows, with `more`."""
    return dict({k: node_summary[k] for k in ("spec", "level", "name", "id", "n_used")}, **more)


# ------------------------------------------------------------------ parts
def _sha(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        h.update(repr((a.shape, a.dtype.str)).encode("ascii") + np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


class _Part(object):
    """One unit's file; the checkpoint object of poststruct.sample_group and
    conditionals.correlations_at (load() -> dict | None, save(dict)). A file that cannot be read
    counts as absent. `density`: its `evaluations` are kept in the file too, over all the runs
    that wrote it."""

    def __init__(self, path, density=None):
        self.path, self._density = path, density
        self._before = 0
        self._start = 0 if density is None else density.evaluations

    def load(self):
        try:
            with np.load(self.path, allow_pickle=False) as f:
                state = {k: f[k] for k in f.files}
        except FileNotFoundError:
            return None
        except Exception:           # half-copied or damaged: computed again
            return None
        self._before = int(state.get("evaluations", 0))
        return state

    def save(self, state):
        if self._density is not None:
            state = dict(state, evaluations=self._before + self._density.evaluations
                         - self._start)
        buf = io.BytesIO()
        np.savez(buf, **state)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        R._write_atomic(self.path, buf.getvalue())


class _Units(object):
    """The units of a step with parts, for the values and the records as they are now.

    n            how many units; key: the parts folder's
    file(u)      the path of unit u's file; done(u): it is complete
    compute(ctx, units, rep)   computes the units given, those done left out
    """

    def __init__(self, project, nid, step, n, fixed):
        self.project, self.nid, self.n = project, nid, n
        text = cache.canonical_json(fixed, "parts")
        self.key = hashlib.sha256(text.encode("utf-8")).hexdigest()[:KEY_DIGITS]
        self._folder = "%s-%s" % (step, self.key)

    def file(self, u):
        return self.project.path_for("results", R.NODES_FOLDER, self.nid, PARTS, self._folder,
                                     "part-%d.npz" % u)

    def missing(self, units=None):
        return [int(u) for u in (range(self.n) if units is None else units) if not self.done(u)]


def _group_calls(bundle, cfg):
    """The expected density calls of one group of chains (poststruct.sampler_calls); its refusal
    of a warm-up too short to whiten names the key."""
    try:
        return PS.sampler_calls(int(bundle.manifest["p"]), cfg[K_WARMUP], cfg[K_KEEP],
                                whiten=cfg[K_WHITEN])
    except PS.PostStructRefused as exc:
        raise PosteriorsRefused(exc.name, exc.line, exc.what, key=K_WARMUP) from exc


class _SampleUnits(_Units):
    """`sample`: a unit is a group of chains, its file block 84's checkpoint; for a node of one
    window there is one unit, infer.run's independent draws."""

    def __init__(self, project, node_rec, cfg, bundle):
        a = self.a = node_rec["arrays"]
        self.cfg, self.bundle, self.info = cfg, bundle, node_rec["summary"]
        self.exact = a["z"].shape[1] == 1
        chains, M = cfg[K_CHAINS], int(bundle.manifest["M"])
        self.groups = PS.group_slices(chains)
        self.starts = None
        if not self.exact:
            _group_calls(bundle, cfg)           # refuses a warm-up too short to whiten
            self.starts = PS.chain_starts({"u": a["cand_u"], "window": a["cand_window"]},
                                          {"index": self.info["best_index"],
                                           "J_all": a["cand_J"]}, chains)["u"]
        S = chains * cfg[K_KEEP]
        self.S = M * -(-S // M) if self.exact else S
        _Units.__init__(self, project, node_rec["summary"]["id"], "sample",
                        1 if self.exact else len(self.groups),
                        {"z": _sha(a["z"]), "model": node_rec["inputs"]["model"],
                         "seed": cfg[K_SEED], "chains": chains, "warmup": cfg[K_WARMUP],
                         "whiten": cfg[K_WHITEN],
                         "candidates": _sha(a["cand_u"], a["cand_window"], a["cand_J"]),
                         "starts": None if self.exact else _sha(self.starts),
                         "sampler": [PS.GROUP, PS.PART, PS.TUNING, PS.INIT_WIDTH, PS.INIT_WIDTH_W,
                                     PS.JITTER, PS.START_EPS]})

    def iterations(self, u):
        """(iterations done, calls so far) of unit u's file, the tuning ones counted."""
        st = _Part(self.file(u)).load()
        if st is None:
            return 0, 0
        phase, done = str(st["phase"]), int(st["done"])
        warmup, keep = self.cfg[K_WARMUP], self.cfg[K_KEEP]
        if phase == "keep":
            done = warmup + min(done, keep)
        elif phase == "warmup_w":       # whitened: W_u in u and a second tuning came before
            done += PS.whiten_schedule(warmup)[0] + PS.TUNING
        return PS.TUNING + done, int(st["calls"])

    def done(self, u):
        if self.exact:
            st = _Part(self.file(u)).load()
            return st is not None and st["draws"].shape[0] == self.S
        return self.iterations(u)[0] == PS.TUNING + self.cfg[K_WARMUP] + self.cfg[K_KEEP]

    def compute(self, ctx, units):
        units = self.missing(units)
        if not units:
            return
        cfg = self.cfg
        if self.exact:
            rep = _reporter(ctx, "draws")
            rep.start("draws")
            t0 = time.monotonic()
            r = _infer(self.bundle, self.a["x"], None, self.S, cfg[K_SEED])["arrays"]
            _Part(self.file(0)).save({"draws": r["draws"][0], "log_joint": r["logq_draws"][0],
                                      "elapsed_s": time.monotonic() - t0})
            rep.finish()
            return
        density = PS.NodeDensity(_models(self.bundle), self.a["z"])
        title = {u: "group %d of %d" % (u + 1, self.n) for u in units}
        rep = _reporter(ctx, *title.values())
        for u in units:
            ctx.check()
            sl = self.groups[u]
            rep.start(title[u], total=cfg[K_WARMUP] + cfg[K_KEEP])
            PS.sample_group(density, self.starts[sl], u, sl.stop - sl.start, cfg[K_SEED],
                            cfg[K_WARMUP], cfg[K_KEEP],
                            checkpoint=_Part(self.file(u), density),
                            progress=lambda done, total: rep.update(done=done),
                            cancel=ctx.cancel, whiten=cfg[K_WHITEN])
        rep.finish()

    def merge(self, ctx):
        """u (S, p) f4 chain by chain, log_joint (S,) f8 [nats], chain (S,) i8, rhat, ess (p,),
        limits (p, 2) f8: the range of these draws (`_draws_limits`), the grid of `cond` and `ccorr`.
        Summary `whitened`: per group, whether its kept draws were made in whitened coordinates (a
        group whose covariance does not allow it goes on in u); None for exact draws."""
        names, _bounds = _parameters(self.bundle)
        parts = [_Part(self.file(u)).load() for u in range(self.n)]
        J_best, keep = self.info["J_best"], self.cfg[K_KEEP]
        elapsed = float(sum(float(q["elapsed_s"]) for q in parts))
        summary = _titled(self.info, S=self.S, seed=self.cfg[K_SEED], J_best=J_best)
        if self.exact:
            # Independent draws of the ensemble's own density: there is no chain, so R-hat has no
            # meaning (NaN) and every draw is an effective one.
            U, J = parts[0]["draws"], parts[0]["log_joint"].astype(np.float64)
            chain, p = np.zeros(self.S, dtype=np.int64), U.shape[1]
            rhat, ess = np.full(p, np.nan), np.full(p, float(self.S))
            summary.update(method="exact", whitened=None, warmup=None, calls=None, evaluations=None,
                           seconds_per_call=None, elapsed_s=elapsed, mixed=True, rhat_max=None,
                           ess_min=float(self.S), rhat_J=None, ess_J=None, worst_axis=None,
                           worst_name=None, reasons=[],
                           sampler={"library": "sbitool", "version": R.software()["sbitool"],
                                    "class": "infer.run", "options": {}})
        else:
            import sbi
            D = np.concatenate([q["draws"][:, :keep] for q in parts])           # (C, K, p)
            L = np.concatenate([q["log_joint"][:, :keep] for q in parts])       # (C, K)
            C, _K, p = D.shape
            mix = PS.mixing(D, L, names)
            U, J = D.reshape(-1, p).astype(np.float32), L.reshape(-1)
            chain, rhat, ess = np.repeat(np.arange(C), keep), mix["rhat"], mix["ess"]
            calls = sum(int(q["calls"]) for q in parts)
            summary.update(
                method="slice", warmup=self.cfg[K_WARMUP], calls=calls,
                whitened=[bool(q.get("whitened", False)) for q in parts],
                evaluations=sum(int(q["evaluations"]) for q in parts),
                seconds_per_call=elapsed / calls, elapsed_s=elapsed, mixed=mix["mixed"],
                rhat_max=_num(mix["rhat_max"]), ess_min=_num(mix["ess_min"]),
                rhat_J=_num(mix["rhat_J"]), ess_J=_num(mix["ess_J"]),
                worst_axis=mix["worst_axis"], worst_name=names[mix["worst_axis"]],
                reasons=list(mix["reasons"]),
                sampler={"library": "sbi", "version": str(sbi.__version__),
                         "class": "SliceSamplerVectorized",
                         "options": {"group": PS.GROUP, "part": PS.PART, "tuning": PS.TUNING,
                                     "init_width": PS.INIT_WIDTH, "jitter": PS.JITTER,
                                     "whiten": self.cfg[K_WHITEN],
                                     "init_width_whitened": PS.INIT_WIDTH_W,
                                     "chains": C, "draws_per_chain": keep}})
        top = float(np.max(J))
        summary.update(J_max_draw=top, draw_beats_best=bool(top > J_best + BEAT_NATS))
        return {"u": U, "log_joint": J, "chain": chain, "rhat": rhat, "ess": ess,
                "limits": PS.limits(U)}, summary, ()


def _draws_limits(sample_arrays):
    """(p, 2) f8, in u: [lo_k, hi_k] of the node's draws, as its record `sample` holds them; of a
    record written before block E3, by the same rule from its draws."""
    lim = sample_arrays.get("limits")
    return PS.limits(sample_arrays["u"]) if lim is None else np.asarray(lim, dtype=np.float64)


class _CcorrUnits(_Units):
    """`ccorr`: a unit is one condition, its file block 85's checkpoint of that condition."""

    def __init__(self, project, node_rec, sample_rec, cfg, bundle):
        self.a, self.info, self.cfg, self.bundle = node_rec["arrays"], node_rec["summary"], cfg, \
            bundle
        self.sample = sample_rec
        N, S = cfg[K_N], sample_rec["summary"]["S"]
        self.index = CO.condition_indices(S, N, cfg[K_SEED])    # refuses N > S
        self.limits = _draws_limits(sample_rec["arrays"])
        _Units.__init__(self, project, node_rec["summary"]["id"], "ccorr", N,
                        {"sample": sample_rec["outputs"]["npz_sha256"], "G": cfg[K_GRID],
                         "subset": None, "seed": cfg[K_SEED], "limits": self.limits.tolist()})

    def done(self, u):
        st = _Part(self.file(u)).load()
        return st is not None and int(st["done"]) == 1

    def compute(self, ctx, units):
        units = self.missing(units)
        if not units:
            return
        density = PS.NodeDensity(_models(self.bundle), self.a["z"])
        density.offset = self.info["J_best"]
        U = self.sample["arrays"]["u"].astype(np.float64)
        per = len(CO.pairs(U.shape[1]))
        rep = _reporter(ctx, "pairs")
        rep.start("pairs", total=per * len(units))
        for k, u in enumerate(units):
            CO.correlations_at(density, U[self.index[u:u + 1]], self.cfg[K_GRID],
                               lo=self.limits[:, 0], hi=self.limits[:, 1],
                               checkpoint=_Part(self.file(u)), cancel=ctx.cancel,
                               progress=None if ctx.progress is None else
                               lambda r: rep.update(done=k * per + r["done"]))
        rep.finish()

    def merge(self, ctx):
        """Rc, se (p, p) f8, n_resolved (p, p) i8, condition (N,) i8 into the sample's draws,
        r, narrow (N, n_pairs) f4: block 85's correlations_at, unresolved ones included; limits
        (p, 2) f8: the grid, over the node's draws. `draws_sha256`: the digest of these draws;
        `draws_usable`: False when they do not mix, `reasons` then says why."""
        parts = [_Part(self.file(u)).load() for u in range(self.n)]
        r, narrow = (np.concatenate([q[k] for q in parts]) for k in ("r", "narrow"))
        s = self.sample["summary"]
        avg = CO.average(r, narrow, max(s["ess_min"] or 0.0, 1.0))
        summary = _titled(self.info, N=self.n, G=self.cfg[K_GRID], S=s["S"],
                          unresolved_share=avg["unresolved_share"], ess=s["ess_min"],
                          narrow_min=CO.NARROW_MIN, limits_from=FROM_DRAWS,
                          draws_sha256=self.sample["outputs"]["npz_sha256"],
                          **_grid_needed(narrow, r, self.cfg[K_GRID]),
                          mixed=s["mixed"], draws_usable=s["mixed"], reasons=s["reasons"])
        return {"Rc": avg["R"], "se": avg["se"], "n_resolved": avg["n_resolved"],
                "condition": self.index, "r": r, "narrow": narrow, "limits": self.limits}, \
            summary, ()


def _grid_needed(narrow, r, G):
    """{"grid_needed", "grid_exceeds"} over the unresolved conditionals. grid_exceeds: at least one
    asks for more points than the largest grid that can be set (CO.MAX_G); grid_needed is then
    None. Else grid_needed is the largest of conditionals.grid_needed, "at least about" this grid;
    None when all are resolved or nothing can be said."""
    bad = np.asarray(narrow)[~CO.resolved(narrow, r)].ravel()
    beyond = any(CO.grid_exceeds(v, G) for v in bad)
    need = [] if beyond else [g for g in (CO.grid_needed(v, G) for v in bad) if g is not None]
    return {"grid_needed": max(need) if need else None, "grid_exceeds": beyond}


def _units(ctx):
    """The units of ctx.step, from the records as they are."""
    b = _bundle(ctx.project)
    node_rec = ctx.need(LAYOUT_ID, "node")
    if ctx.step == "sample":
        return _SampleUnits(ctx.project, node_rec, ctx.cfg, b)
    return _CcorrUnits(ctx.project, node_rec, ctx.need(LAYOUT_ID, "sample"), ctx.cfg, b)


def _compute_parts(ctx):
    """Every unit still missing, then the merge."""
    units = _units(ctx)
    units.compute(ctx, None)
    ctx.check()
    return units.merge(ctx)


def _merge_only(ctx):
    units = _units(ctx)
    left = units.missing()
    if left:
        raise PosteriorsRefused(ctx.step_name, "%d of %d parts are not there" % (len(left),
                                                                               units.n),
                                "Run the missing parts first: those of this node with these "
                                "settings.")
    return units.merge(ctx)


# ------------------------------------------------------------------ steps on the node's draws
def _compute_structure(ctx, node):
    """Of pi_n, from its draws (block 84's functions): marginals, pairs, correlations with their
    errors, orders, stiff and sloppy directions; mix_*: the used windows' pooled MIXTURE, for
    comparison only."""
    from sbitool import infer
    b = _bundle(ctx.project)
    a, s = _need(ctx, "sample")
    ns = _need(ctx, "node")[1]
    U, bins = a["u"].astype(np.float64), ctx.params[K_BINS]
    q, lim = PS.quantiles(U), PS.limits(U)
    corr = PS.correlation(U, a["ess"])
    st = PS.stiff_sloppy(U, _parameters(b)[1])
    ctx.check()
    _rows, w, _facts = _used_windows(ctx.project, node, ctx.cfg[K_FLAGGED])
    pooled = w["draws"].reshape(-1, U.shape[1])
    mq = PS.quantiles(pooled)
    arrays = dict(q, counts=PS.marginals(U, bins)["counts"], lim=lim,
                  pair_hist=PS.pair_hists(U, lim), r=corr["r"], r_se=corr["se"],
                  order_contraction=PS.order_contraction(q["contraction"]),
                  order_angular=PS.order_angular(corr["r"]), V=st["V"],
                  prior_var=st["prior_var"], mix_counts=PS.marginals(pooled, bins)["counts"],
                  mix_q05=mq["q05"], mix_q50=mq["q50"], mix_q95=mq["q95"])
    arrays["lambda"] = st["lambda"]
    return arrays, _titled(ns, S=s["S"], bins=bins, y_kind=st["y_kind"],
                           stiff_note=PS.STIFF_NOTE, mixture_note=infer.MIXTURE_NOTE,
                           mixed=s["mixed"], reasons=s["reasons"]), ()


def _compute_cond(ctx):
    """conditionals.distributions of p(u | x_i, i in I_n) at u*: a draw of it, or the best vector.

    Point "draw": u* = u^(j), j = `inference.conditional.draw`, or, when that is None, the FIRST of
    the conditioning draws of `ccorr`, condition_indices(S, N, seed)[0] (it does not depend on N),
    so that what is shown is one of the conditions the averaged matrix holds; the grid spans the
    node's draws (`_draws_limits`).
    Point "best": u* = u_n; the node's draws are not read, and the grid spans C_n's points by the
    same rule.
    Given u*, the conditionals are evaluations of pi_n on the grid, exact up to it whatever the
    draws: draws that do not mix are no reason to refuse. What depends on them is how typical u* is
    of pi_n, and the grid's limits: `draws_usable` is then False (None at "best", which uses no
    draws) and `reasons` says why, as in `ccorr`.
    limits (p, 2) f8 in the arrays; `limits_from` and `draws_sha256` (None at "best") say of what."""
    b = _bundle(ctx.project)
    na, ns = _need(ctx, "node")
    G, chosen = ctx.params[K_GRID], ctx.params[K_POINT] == "draw"
    draw, more = None, {"mixed": None, "draws_usable": None, "reasons": []}
    if chosen:
        rec = ctx.need(LAYOUT_ID, "sample")
        sa, ss = rec["arrays"], rec["summary"]
        draw = ctx.params[K_DRAW]
        if draw is None:
            draw = int(CO.condition_indices(ss["S"], 1, ctx.cfg[K_SEED])[0])
        u_star, lim = sa["u"][draw].astype(np.float64), _draws_limits(sa)
        more = {"mixed": ss["mixed"], "draws_usable": ss["mixed"], "reasons": ss["reasons"]}
    else:
        u_star, lim = na["best_u"], PS.limits(na["cand_u"])
    density = PS.NodeDensity(_models(b), na["z"])
    density.offset = ns["J_best"]
    d = CO.distributions(density, u_star, G, lo=lim[:, 0], hi=lim[:, 1], progress=ctx.progress,
                         cancel=ctx.cancel)
    arrays = {k: d[k] for k in ("grid", "one", "two", "narrow_one", "narrow_two")}
    arrays.update(u_star=u_star, theta_star=PS.to_physical(u_star[None], _parameters(b)[1])[0],
                  limits=lim)
    every = np.concatenate([d["narrow_one"], d["narrow_two"]])
    return arrays, _titled(ns, point=ctx.params[K_POINT], draw=draw, G=G,
                           J_at_point=_num(d["log_joint_at_point"] + ns["J_best"]),
                           n_unresolved=int((~CO.resolved(d["narrow_two"])).sum()),
                           n_unresolved_one=int((~CO.resolved(d["narrow_one"])).sum()),
                           n_pairs=len(d["narrow_two"]), narrow_min=CO.NARROW_MIN,
                           limits_from=FROM_DRAWS if chosen else FROM_CANDIDATES,
                           draws_sha256=rec["outputs"]["npz_sha256"] if chosen else None,
                           **_grid_needed(every, None, G), **more), ()


# ------------------------------------------------------------------ the layout
def _nd(step):
    return (LAYOUT_ID, step)


_COVERAGE = ("diagnostics", "coverage")
RECORDING_STEPS = ("windows", "draws", "gate", "summaries", "local", "ppc")
NODE_STEPS = ("node", "sample", "structure", "cond", "ccorr")
STEPS = (
    stepping.Step("windows", "Windows of the span", (),
                  (K_START, K_END, K_EXCLUDED, K_EXCLUDED_HERE, K_DISCARDED, K_LEFT_OUT)),
    stepping.Step("draws", "Posterior draws", (_nd("windows"),), (K_N_POST, K_SEED)),
    stepping.Step("gate", "Misspecification check", (_nd("windows"),), ()),
    stepping.Step("summaries", "Summaries", (_nd("draws"),), (K_BINS,)),
    stepping.Step("local", "Local calibration", (_nd("draws"), _COVERAGE),
                  (K_LOCAL_K, K_LOCAL_LEVEL)),
    stepping.Step("ppc", "Posterior predictive check", (_nd("draws"),),
                  (_I + "ppc_draws", _I + "ppc.alpha")),
    stepping.Step("node", "Node", (), (K_FLAGGED, K_CANDIDATES)),
    stepping.Step("sample", "Draws of the node", (_nd("node"),),
                  (K_CHAINS, K_WARMUP, K_KEEP, K_WHITEN, K_SEED)),
    stepping.Step("structure", "Structure of the node's posterior", (_nd("sample"),), (K_BINS,)),
    stepping.Step("cond", "Conditional distributions", (_nd("node"),), (K_POINT, K_DRAW, K_GRID)),
    stepping.Step("ccorr", "Conditional correlations", (_nd("sample"),), (K_N, K_GRID, K_SEED)),
)


def _step(step):
    return next(s for s in STEPS if s.id == step)


def _inputs(project, subject):
    subject, node = _subject(project, subject)
    return _recording_inputs(project, subject) if node is None else _node_inputs(project, node)


def _diagnostics_upstream(project, subject, cfg):
    """Block 88's steps, for `local`; without a model nothing there can be current."""
    from sbitool import diagnostics
    if _model_digest(project) == _NO_FILE:
        return {_COVERAGE: {"params_now": None, "inputs_now": {"model": _NO_FILE}, "needs": ()}}
    return stepping.own_upstream(diagnostics.LAYOUT, project, None, cfg)


def _with_node(fn):
    """A compute that also takes the resolved node, for the layout's own table."""
    return lambda ctx: fn(ctx, nodes.resolve(ctx.project, ctx.subject))


# The whole layout. `run` and `states` use the part of it that the subject and the step need
# (`_layout`): a recording has no node steps, and the diagnostics' records are looked at for
# `local` only (they are large).
LAYOUT = stepping.Layout(
    LAYOUT_ID, LAYOUT_NAME, STEPS, _inputs,
    {"windows": _compute_windows, "draws": _compute_draws, "gate": _compute_gate,
     "summaries": _compute_summaries, "local": _compute_local, "ppc": _refuse_ppc,
     "node": _with_node(_compute_node), "sample": _compute_parts,
     "structure": _with_node(_compute_structure), "cond": _compute_cond,
     "ccorr": _compute_parts},
    _diagnostics_upstream, {_COVERAGE: ("Network diagnostics", "Expected coverage")})


def _layout(node, step=None, cfg=None, compute=None):
    """LAYOUT for one subject: `node` the resolved node, None for a recording. `local` only when
    `step` is "local"; `cond` needs the draws when its point is one of them. compute: replaces the
    step's own."""
    if node is None:
        ids = [s for s in RECORDING_STEPS if s != "local" or step == "local"]
        out = LAYOUT._replace(steps=tuple(_step(s) for s in ids),
                              upstream=LAYOUT.upstream if step == "local" else None)
    else:
        steps = [_step(s) for s in NODE_STEPS]
        if cfg is not None and cfg[K_POINT] == "draw":
            steps = [s._replace(needs=(_nd("node"), _nd("sample"))) if s.id == "cond" else s
                     for s in steps]
        out = LAYOUT._replace(
            steps=tuple(steps), upstream=None, inputs=lambda p, _s: _node_inputs(p, node),
            compute=dict(LAYOUT.compute, node=lambda c: _compute_node(c, node),
                         structure=lambda c: _compute_structure(c, node)))
    if compute is not None:
        out = out._replace(compute=dict(out.compute, **{step: compute}))
    return out


def _run(project, subject, step, params, progress, cancel, route, compute=None):
    """stepping.run of one step after this layout's own refusals; `compute` replaces the step's."""
    if step not in {s.id for s in STEPS}:       # stepping's refusal, for any subject
        return stepping.run(LAYOUT, project, subject, step)
    if _is_node(subject) != (step in NODE_STEPS):
        raise PosteriorsRefused(_step(step).name, "a step of %s, not of %s"
                                % (SUBJECT[step in NODE_STEPS], subject),
                                "Choose %s." % SUBJECT[step in NODE_STEPS])
    if step == "ppc":
        _refuse_ppc()
    subject, node = _subject(project, subject)
    _bundle(project)                            # "No model" before anything else
    cfg, context = _config(project, params, step, subject)
    if step == "local" and R.read_record(project, "diagnostics", None, "heldout") is None:
        raise _no_heldout()
    if node is not None:
        for line in _member_reasons(project, node, cfg):
            raise stepping.StepRefused(_step(step).name, line, "Run that step first.")
    return stepping.run(_layout(node, step, cfg, compute), project, subject, step, params,
                        progress, cancel, route, context)


# ------------------------------------------------------------------ public: running
def _or_of_a_set(fn):
    """fn(project, subject, ...), which for a set of nodes is node_sets' function of that name, or
    fn itself for the node of a set of one."""
    @functools.wraps(fn)
    def of(project, subject, *args, **kwargs):
        if nodes.is_set(subject):
            chosen = nodes.resolve_set(project, subject)
            if len(chosen["nodes"]) > 1:
                return getattr(node_sets, fn.__name__)(project, chosen, *args, **kwargs)
            subject = chosen["nodes"][0]["spec"]
        return fn(project, subject, *args, **kwargs)
    return of


@_or_of_a_set
def run(project, subject, step, params=None, progress=None, cancel=None, route="local"):
    """Runs one step and writes its record; returns results.read_record (no arrays).

    subject  "<label>/<name>" for a step of a recording; a node's description or "node:<id>" for a
             step of a node (nodes.py)
    params   None or {key: value} laid over the project's configuration
    progress, cancel, route  as stepping.run's
    `sample` and `ccorr` compute the units that are missing, then merge them: cancelled, they keep
    the finished ones."""
    return _run(project, subject, step, params, progress, cancel, route)


class _Answer(Exception):
    """Carries a value out of stepping.run before a record is written."""


def _under_checks(project, subject, step, params, fn, progress=None, cancel=None, route="local"):
    """fn(ctx), called where a run of the step would compute: after the same values, needs and
    refusals, and with no record written."""
    def compute(ctx):
        raise _Answer(fn(ctx))
    try:
        _run(project, subject, step, params, progress, cancel, route, compute)
    except _Answer as exc:
        return exc.args[0]


def _parts_only(step):
    if step not in STEPS_WITH_PARTS:
        raise PosteriorsRefused("Parts", "%s has no parts" % step, "Only %s are computed in parts."
                                % " and ".join(STEPS_WITH_PARTS))


def _parts_of(units):
    return {"n_units": units.n, "done": units.n - len(units.missing()), "max_parts": units.n}


@_or_of_a_set
def run_part(project, subject, step, part, n_parts, params=None, progress=None, cancel=None,
             route="local"):
    """Computes the units conditionals.part_of(n_units, part, n_parts) of "sample" or "ccorr",
    those already there left out, and writes no record. Returns `parts`' dict with "files": the
    paths of this part's units (none when part >= n_units)."""
    _parts_only(step)

    def compute(ctx):
        units = _units(ctx)
        mine = CO.part_of(units.n, part, n_parts)
        units.compute(ctx, mine)
        return dict(_parts_of(units), files=[units.file(int(u)) for u in mine])
    return _under_checks(project, subject, step, params, compute, progress, cancel, route)


@_or_of_a_set
def merge(project, subject, step, params=None, route="local"):
    """The record of "sample" or "ccorr" from the units' files; refused while one is missing.
    Equal to `run`'s apart from timing, route and software."""
    _parts_only(step)
    return _run(project, subject, step, params, None, None, route, _merge_only)


@_or_of_a_set
def parts(project, subject, step, params=None):
    """{"n_units", "done", "max_parts"} of "sample" or "ccorr": what is already there."""
    _parts_only(step)
    return _under_checks(project, subject, step, params, lambda ctx: _parts_of(_units(ctx)))


# ------------------------------------------------------------------ public: states and results
def _other_grid(project, subject, step, cfg):
    """The reason why a record of `cond` or `ccorr` is out of date although its settings are the
    current ones: it was written before block E3, on the grid over the prior's range. None when it
    was not, or when there is no record."""
    rec = R.read_record(project, LAYOUT_ID, subject, step)
    if rec is None or "limits_from" in rec["summary"]:
        return None
    now = FROM_CANDIDATES if step == "cond" and cfg[K_POINT] == "best" else FROM_DRAWS
    return "the grid: ran over the range of %s, now over that of %s" % (_RANGE_OF[FROM_PRIOR],
                                                                       _RANGE_OF[now])


@_or_of_a_set
def states(project, subject, params=None):
    """{step id: {"state", "reasons"}} of the steps of a recording or of a node. For a node also
    the members' draws count: one not done makes every step with a record stale, reason
    "<subject>: Posterior draws <not run | stale>"; and a record of `cond` or `ccorr` on the
    prior's range (written before block E3) is stale, whatever its settings."""
    subject, node = _subject(project, subject)
    cfg, _context = _config(project, params)
    if node is None:
        # `local` is judged (the held-out arrays are hashed for it) only when it has a record
        have = R.read_record(project, LAYOUT_ID, subject, "local") is not None
        out = stepping.states(_layout(None, "local" if have else None), project, subject, cfg)
        out.setdefault("local", {"state": "not_run", "reasons": []})
        return {s: out[s] for s in RECORDING_STEPS}
    out = stepping.states(_layout(node, None, cfg), project, subject, cfg)
    for step in ("cond", "ccorr"):
        why = _other_grid(project, subject, step, cfg)
        if why is not None:
            out[step] = {"state": "stale", "reasons": out[step]["reasons"] + [why]}
    extra = _member_reasons(project, node, cfg)
    if extra:
        for st in out.values():
            st["reasons"] = extra + st["reasons"]
            if st["state"] == "done":
                st["state"] = "stale"
    return out


@_or_of_a_set
def state(project, subject, step, params=None):
    """{"state", "reasons"} of one step (`states`)."""
    out = states(project, subject, params)
    if step not in out:
        raise stepping.StepRefused("Unknown step", "%s is not a step of %s"
                                   % (step, SUBJECT[_is_node(subject)]),
                                   "Its steps are %s." % ", ".join(out))
    return out[step]


@_or_of_a_set
def read(project, subject, step, params=None):
    """Of a set of nodes: node_sets.read (its state is judged under `params`, which no other
    subject uses). Else the step's record with its arrays, or None (results.read); a node by its
    description or its id. A record of `cond` or `ccorr` written before block E3 names no grid: its
    limits are read as 0 and 1 on every axis, `limits_from` "prior" (`states` says that it is out
    of date)."""
    if _is_node(subject):
        subject = _subject(project, subject)[0]
    rec = R.read(project, LAYOUT_ID, subject, step)
    if rec is not None and step in ("cond", "ccorr") and "limits_from" not in rec["summary"]:
        p = rec["arrays"]["u_star" if step == "cond" else "Rc"].shape[0]
        rec["arrays"]["limits"] = np.tile([GRID_LO, GRID_HI], (p, 1))
        rec["summary"]["limits_from"] = FROM_PRIOR
    return rec


results = read                  # the entry's name of it


def steps():
    """[{"id", "name", "subject": "recording" | "node", "needs": [[layout, step]], "keys",
    "parts": bool, "route": "both" | "hpc"}] in the page's order. A node's step also needs each
    member's `draws`; `cond` needs `sample` when its point is a draw."""
    return [{"id": s.id, "name": s.name,
             "subject": "node" if s.id in NODE_STEPS else "recording",
             "needs": [list(n) for n in s.needs], "keys": list(s.keys),
             "parts": s.id in STEPS_WITH_PARTS, "route": "hpc" if s.id == "ppc" else "both"}
            for s in STEPS]


# ------------------------------------------------------------------ public: problems
def _local_lacks(project, cfg):
    """Why the step `local` would be refused for want of Network diagnostics' records, in one line
    per run order (the held-out arrays, then Expected coverage), or None. States only."""
    from sbitool import diagnostics
    st = stepping.states(diagnostics.LAYOUT, project, None, cfg)
    for step in ("heldout", "coverage"):
        if st[step]["state"] != "done":
            return "Network diagnostics, %s: %s" % (
                next(s.name for s in diagnostics.STEPS if s.id == step),
                "not run" if st[step]["state"] == "not_run" else
                "out of date (%s)" % st[step]["reasons"][0])
    return None


def _absent_subregions(project, subject, cfg, s):
    """The advices on the centres of D_r and L_r that name no subregion of the partition, from
    the summary `s` of the record `windows` (None without one). Nothing when that record is not
    done, its partition or its lists being then others, or was written before block E2."""
    if not s or not (s.get("discarded_absent") or s.get("left_out_absent")) or stepping.states(
            _layout(None, "windows"), project, subject, cfg)["windows"]["state"] != "done":
        return []
    out = []
    if s["discarded_absent"]:
        out.append(toolconfig.drop_absent_problem(s["discarded_absent"]))
    if s["left_out_absent"]:
        out.append(problem("A subregion left out no longer exists", "no subregion has the centre "
                           "%s" % ", ".join(str(c) for c in s["left_out_absent"]),
                           "The partition has changed since it was left out: nothing is left out "
                           "for it. Remove it from the list.", key=K_LEFT_OUT, severity="advise"))
    return out


# what an extraction fixes the partition with, beside the recording and E_r
_PARTITION = ("n_subsets", "electrodes_per_subset", "mfr_threshold_hz", "mfr_max_hz")
_DETECTION = ("detection", "preprocessing")


def _known_centres(project, subject, manifest, now):
    """The centres c_j of the recording's partition as a run of `windows` would form it now, from
    the records alone, or None when none tells: no recording is opened here. `now`: the step's
    parameters in force. The record `windows`, or else Processing's `win` (its subregions kept and
    those discarded), if it was made from the same recording and E_r and with what the bundle's
    extraction fixes the partition with; D_r, L_r and the span do not change it."""
    inputs, ext = _recording_inputs(project, subject), manifest["extraction"]

    def same(rec, names):
        return rec is not None and all(rec["inputs"].get(n) == inputs[n] for n in names) and all(
            rec["params"].get(k, []) == now[k] for k in (K_EXCLUDED, K_EXCLUDED_HERE))
    rec = R.read_record(project, LAYOUT_ID, subject, "windows")
    if same(rec, ("source", "model")):
        return [q["center"] for q in rec["summary"]["subregions"]]
    rec = R.read(project, "processing", subject, "win")
    if not same(rec, ("source",)):
        return None
    # a recording of spike trains has no detection there, and the bundle's is not applied to it
    theirs = rec["summary"]["extraction"]
    names = _PARTITION + (_DETECTION if theirs.get("detection") is not None else ())
    if any((theirs.get(k) or None) != (ext.get(k) or None) for k in names):
        return None
    return rec["arrays"]["sub_center"].tolist() + rec["summary"].get("dropped", [])


def _none_left(project, subject, cfg, manifest):
    """[the refusal "No subregion is left"] that a run of `windows` would raise with D_r and L_r as
    they are now, `_kept`'s own with step "windows"; [] when it would not, or when no record tells
    the partition (`_known_centres`): the run then refuses by itself."""
    now = stepping.step_params(_step("windows"), cfg, subject)
    if not (now[K_DISCARDED] or now[K_LEFT_OUT]):
        return []
    centres = _known_centres(project, subject, manifest, now)
    if not centres:
        return []
    try:
        _kept(centres, now[K_DISCARDED], now[K_LEFT_OUT])
    except PosteriorsRefused as exc:
        return [problem(exc.name, exc.line, exc.what, key=exc.key, values=exc.values,
                        step="windows")]
    return []


def problems(project, subject, params=None):
    """`_problems` of a recording, a node or a set of nodes; a set that names nothing ("No node is
    chosen") is a refusal of the step `node`."""
    try:
        return _problems(project, subject, params)
    except nodes.NodeRefused as exc:
        return [dict(exc.as_problem(), step="node")]


@_or_of_a_set
def _problems(project, subject, params=None):
    """[problems.problem] of the values in force, without running a step: what a run would refuse
    ("refuse"), what the existing records advise ("advise"), and the Processing settings that
    differ from the model's extraction ("report": never applied). Of a recording also "No subregion
    is left" when its records tell the partition ("refuse", of the step `windows`), the centres
    listed in D_r and L_r that are no longer the centre of a subregion, known from its record
    `windows` when that is done ("advise"), and what `local` lacks in Network diagnostics
    ("advise": it stops that step alone, never the others)."""
    out = []
    try:
        subject, node = _subject(project, subject)
        b = _bundle(project)
        cfg, _context = _config(project, params)
    except toolconfig.ConfigRefused as exc:
        return exc.problems or [exc.as_problem()]
    except Refusal as exc:
        return [exc.as_problem()]

    def summary(step):
        rec = R.read_record(project, LAYOUT_ID, subject, step)
        return None if rec is None else rec["summary"]

    def advise(name, line, what, key=None, severity="advise", values=None, step=None):
        out.append(problem(name, line, what, key=key, severity=severity, values=values,
                           step=step))

    if node is None:
        if b.manifest.get("extraction") is None:
            advise("The model takes no recording", "the bundle has no extraction", "Nothing in the "
                   "model's file says how to cut a recording into windows.", severity="refuse")
        else:
            for d in _extraction_differs(cfg, b.manifest):
                advise("Processing differs from the model", "%s: %s here, %s in the model"
                       % (d["key"], _shown(d["project"]), _shown(d["bundle"])), "The windows are "
                       "cut with the model's value, not with Processing's.", d["key"], "report")
            out += _none_left(project, subject, cfg, b.manifest)
        out += _absent_subregions(project, subject, cfg, summary("windows"))
        g = summary("gate")
        if g is not None and g["verdict"] == "above":
            advise("Many windows are flagged", "%d of %d windows" % (g["n_flagged"], g["n"]),
                   "More than a calibrated gate flags by chance: the recording may differ from the "
                   "simulations, and its posteriors may not be trusted.",
                   values={"flagged": g["n_flagged"], "n": g["n"]})
        line = _local_lacks(project, cfg)
        if line is not None:
            advise(NAME_NO_LOCAL, line, "It compares the model with simulations held out from its "
                   "training: Network diagnostics loads or computes them, and its Expected "
                   "coverage gives their credibility levels. The other steps do not need them.",
                   step="local")
        return out
    try:
        _group_calls(b, cfg)
    except PosteriorsRefused as exc:
        out.append(exc.as_problem())
    for line in _member_reasons(project, node, cfg):
        advise(_step("node").name, line, "Run that step first.", severity="refuse", step="node")
    s = summary("sample")
    if s is not None:
        if not s["mixed"]:
            advise(NAME_UNUSABLE, s["reasons"][0], "Draw more per chain, or run "
                   "it on the cluster. Chains that agree would still not exclude a mode that none "
                   "of them started near.", K_KEEP,
                   values={"draws_per_chain": cfg[K_KEEP]})
            if cfg[K_POINT] == "draw":
                advise(NAME_POINT, "; ".join(s["reasons"]), "The conditionals are exact at their "
                       "point, but the point is one of draws that do not mix yet: it may not be "
                       "typical of the node's posterior, and the grid spans these draws. The best "
                       "candidate needs no draws and can be chosen instead.", K_POINT)
        if s["draw_beats_best"]:
            advise("A draw is better than the best vector", "%.1f nats above it"
                   % (s["J_max_draw"] - s["J_best"]), "The best vector is the best of the "
                   "windows' candidates only: use more candidates per window.", K_CANDIDATES,
                   values={"above_nats": s["J_max_draw"] - s["J_best"],
                           "candidates": cfg[K_CANDIDATES]})
        if cfg[K_N] > s["S"]:
            advise(CO.NAME_DRAWS, "%d conditioning draws of %d" % (cfg[K_N], s["S"]),
                   "Each draw is used once: ask for fewer, or draw more from the posterior "
                   "first.", K_N, "refuse", {"N": cfg[K_N], "S": s["S"]})
    for step, line in (("cond", lambda q: (q["n_unresolved"] > 0, "%d of %d pairs"
                                           % (q["n_unresolved"], q["n_pairs"]))),
                       ("ccorr", lambda q: (q["unresolved_share"] > 0, "%.3g %% of the "
                                            "conditionals" % (100 * q["unresolved_share"])))):
        q = summary(step)
        if q is not None and line(q)[0]:
            # a record written before block E3 may hold a number above the largest grid
            need = q["grid_needed"]
            beyond = q.get("grid_exceeds", need is not None and need > CO.MAX_G)
            need = None if beyond else need
            advise("The grid is too coarse", "%s: %s not resolved" % (_step(step).name, line(q)[1]),
                   "The posterior is narrower than the grid's steps there%s."
                   % (": more than the largest grid (%d points) is needed" % CO.MAX_G if beyond
                      else "" if need is None else ": a grid of at least about %d points is "
                      "needed" % need), K_GRID, values={"grid": q["G"], "grid_needed": need})
    return out


# ------------------------------------------------------------------ public: the cost
_TIMED = {}         # {(model digest, n_used, points, threads): (seconds per call, timed_utc)}


def _seconds_per_call(bundle, digest, z, cand_u, points):
    """(seconds of one call of the node's log_joint at `points` points, when it was timed, the
    threads): one untimed call, then the least of TIMED_CALLS; above TIMED_WINDOWS windows on the
    first TIMED_WINDOWS, scaled by their number.

    A call is timed by this process's own CPU time, so that the time it spends waiting for a
    processor does not enter. That time adds up the threads of torch; divided by their number it is
    the elapsed time of a call on an idle machine as long as all of them are busy. Measured on
    2026-12-29, 2 threads, 8 windows, least of 9 calls: at 2500 points 446.4 ms elapsed, 892.8 ms
    of CPU time (/ 2 = 446.4); at 500 points 88.2 and 176.1 (88.1); at 10 points 6.5 and 10.5
    (5.3). So a call of few points, which leaves threads idle part of the time, is underestimated,
    by a factor of at most the number of threads: expected (not measured) to matter more on a
    machine with many. A loaded machine can still enter: one sampling run beside other work
    took about 155 ms a call of 6 points, in elapsed and in CPU time alike, against 10 ms idle (why
    was not established); the least of the calls is kept for that. What other threads of this
    process compute meanwhile enters too."""
    import torch
    n, threads = z.shape[1], torch.get_num_threads()
    key = (digest, n, points, threads)
    if key not in _TIMED:
        density = PS.NodeDensity(_models(bundle), z[:, :TIMED_WINDOWS])
        U = np.resize(cand_u, (points, cand_u.shape[1])).astype(np.float64)
        density.log_joint(U)
        took = []
        for _k in range(TIMED_CALLS):
            t0 = time.process_time()
            density.log_joint(U)
            took.append((time.process_time() - t0) / threads)
        _TIMED[key] = (min(took) * max(1.0, n / TIMED_WINDOWS), _now_utc())
    return _TIMED[key] + (threads,)


def average_pairs(project, subject, pairs, params=None):
    """node_sets.average_pairs of a set of two nodes or more; one node has no average."""
    chosen = nodes.resolve_set(project, subject) if nodes.is_set(subject) else {"nodes": []}
    if len(chosen["nodes"]) < 2:
        raise PosteriorsRefused("No average", "one node", "An average is over two nodes or more: "
                                "read the node's own conditionals.")
    return node_sets.average_pairs(project, chosen, pairs, params)


@_or_of_a_set
def expected_cost(project, subject, step, params=None):
    """{"seconds", "parts", "seconds_per_part", "basis": {"n_used", "p", "calls",
    "points_per_call", "seconds_per_call", "threads", "timed_utc"}, "note"}: what is LEFT to
    compute, on this computer, from a timing of the node's own density; the units already there
    are not counted. For the steps without a density, and for a node of one window's `sample`,
    seconds is None. Writes no record and no part.

    sample: the density's calls = calls per coordinate update x p x the iterations left; calls per
    update CALLS_PER_UPDATE, or those counted in the files of a run already begun. node, cond,
    ccorr: (points left) / (points per call), a call holding at most MAX_PAIRS pairs."""
    if step not in ("node", "sample", "cond", "ccorr"):
        _step_known(step)
        return _cost(None, 1, None, NOTE_NONE)

    def compute(ctx):
        b = _bundle(ctx.project)
        cfg, p, n_parts, note = ctx.cfg, int(b.manifest["p"]), 1, ""
        if step == "node":
            node = nodes.resolve(ctx.project, subject)
            rows, w, _f = _used_windows(ctx.project, node, cfg[K_FLAGGED])
            n, z = len(rows), w["z"]
            cand_u = PS.candidates(w["draws"], w["logq_draws"], cfg[K_CANDIDATES])["u"]
            left, per_call = len(cand_u), max(1, PS.MAX_PAIRS // n)
            per_call = min(per_call, left)
        else:
            a = ctx.need(LAYOUT_ID, "node")["arrays"]
            z, cand_u, n = a["z"], a["cand_u"], a["z"].shape[1]
        if step == "sample":
            units = _units(ctx)
            if units.exact:
                return _cost(None, 1, None, "one window: independent draws, " + NOTE_NONE)
            had = [units.iterations(u) for u in range(units.n)]
            whole = PS.TUNING + cfg[K_WARMUP] + cfg[K_KEEP]
            it, calls = sum(h[0] for h in had), sum(h[1] for h in had)
            # a longer run cut short holds more calls than its iterations counted here: use the
            # measured rate only when no file holds more than asked
            rate = calls / it if it and all(h[0] < whole for h in had if h[0]) else \
                _group_calls(b, cfg) / whole
            per_call = min(PS.GROUP, cfg[K_CHAINS])
            n_calls = rate * sum(whole - h[0] for h in had)
            n_parts, note = max(1, len(units.missing())), NOTE_SAMPLE
        else:
            if step == "cond":
                left = CO.evaluations(p, cfg[K_GRID])
            elif step == "ccorr":
                units = _units(ctx)
                todo = len(units.missing())
                left, n_parts = CO.evaluations(p, cfg[K_GRID], todo), max(1, todo)
            if step != "node":
                per_call = max(1, min(cfg[K_GRID] ** 2, PS.MAX_PAIRS // n))
            n_calls = left / per_call
        sec, when, threads = _seconds_per_call(b, _model_digest(ctx.project), z, cand_u, per_call)
        return _cost(n_calls * sec, n_parts,
                     {"n_used": n, "p": p, "calls": int(math.ceil(n_calls)),
                      "points_per_call": per_call, "seconds_per_call": sec, "threads": threads,
                      "timed_utc": when}, note)
    out = _under_checks(project, subject, step, params, compute)
    if project.describe(list_sources=False)["route"] == "hpc" and out["seconds"] is not None:
        out["note"] = "; ".join(t for t in (out["note"], NOTE_HPC) if t)
    return out


def _cost(seconds, n_parts, basis, note):
    return {"seconds": seconds, "parts": n_parts,
            "seconds_per_part": None if seconds is None else seconds / n_parts,
            "basis": basis or dict.fromkeys(("n_used", "p", "calls", "points_per_call",
                                             "seconds_per_call", "threads", "timed_utc")),
            "note": note}


def _step_known(step):
    if step not in {s.id for s in STEPS}:
        raise stepping.StepRefused("Unknown step", "%s is not a step of %s" % (step, LAYOUT_NAME),
                                   "Its steps are %s." % ", ".join(s.id for s in STEPS))


# ------------------------------------------------------------------ public: the cluster
MODEL_FILE, RECORDING_FILE = "<model>", "<recording>"
_REC, _MEMBER = "results/posteriors/<label>/<name>/", "results/posteriors/<member>/"
_NODE = "results/nodes/<id>/"
_ON_DISK = {
    "windows": (RECORDING_FILE,),
    "draws": (_REC + "windows.*",), "gate": (_REC + "windows.*",),
    "summaries": (_REC + "windows.*", _REC + "draws.*"),
    "local": (_REC + "windows.*", _REC + "draws.*", "results/diagnostics/model/heldout.*",
              "results/diagnostics/model/coverage.*"),
    "ppc": (_REC + "windows.*", _REC + "draws.*"),
    "node": (_MEMBER + "windows.*", _MEMBER + "draws.*"),
    "sample": (_NODE + "node.*",),
    "structure": (_NODE + "node.*", _NODE + "sample.*", _MEMBER + "windows.*",
                  _MEMBER + "draws.*"),
    "cond": (_NODE + "node.*", _NODE + "sample.*"),
    "ccorr": (_NODE + "node.*", _NODE + "sample.*"),
}


def needs_on_disk(step):
    """What a run of the step reads, as patterns: MODEL_FILE and RECORDING_FILE, the files the
    project names; the others relative to the project's folder, <label>/<name> the recording,
    <member> each member recording of the node, <id> the node's. `cond` reads `sample` only when
    its point is a draw; a merge reads the node's parts/ besides."""
    _step_known(step)
    return ["project.json", "config/*", MODEL_FILE] + list(_ON_DISK[step])


@_or_of_a_set
def job_plan(project, subject, step, params=None, n_parts=None):
    """What block 91 writes into the job texts: {"array": K tasks, "call": [function of this module,
    subject, step, then for a step with parts "{part}" (0..K-1, the task's index) and K], "merge":
    [function, subject, step] or [], "depends": "all parts" (of the merge; "" without one),
    "params": the flat values laid over the configuration, for every call, "calls_per_unit": the
    density calls expected of one unit of `sample` (poststruct.sampler_calls), None otherwise}.

    A node is named by its id, except for the step `node`, which finds it from its description.
    K = min(n_parts, the step's units); every unit when n_parts is None. The needed steps need not
    have run yet (a node of one window is one unit once its `node` record is there)."""
    _step_known(step)
    if step == "ppc":
        _refuse_ppc()               # block 92 writes its own
    records, node = _subject(project, subject)
    cfg, _context = _config(project, params)
    if step not in STEPS_WITH_PARTS:
        return {"array": 1, "call": ["run", subject if step == "node" else records, step],
                "merge": [], "depends": "", "params": params, "calls_per_unit": None}
    calls = None
    if step == "ccorr":
        units = cfg[K_N]
    else:
        rec = R.read_record(project, LAYOUT_ID, records, "node")
        if rec is not None and rec["summary"]["n_used"] == 1:
            units = 1
        else:
            units, calls = len(PS.group_slices(cfg[K_CHAINS])), _group_calls(_bundle(project), cfg)
    K = units if n_parts is None else min(int(n_parts), units)
    if K < 1:
        raise PosteriorsRefused("Parts", "%r parts" % (n_parts,), "A job has at least one part.")
    return {"array": K, "call": ["run_part", records, step, "{part}", K],
            "merge": ["merge", records, step], "depends": "all parts", "params": params,
            "calls_per_unit": calls}
