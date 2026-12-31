#!/usr/bin/env python3
"""Smoke test of block 89's engine (sbitool/posteriors.py; specs/SPEC.md block 89 and the rulings).

The project: two ptrain folders of 2 subregions x 2 windows (test_smoke_tool_infer's), and block
41's fixture bundle with their extraction (2 tiny untrained-size networks, p = 10, n_post 40, W =
128), everything through the real session, inference, gate and records.

What the tests override
    - the density of `sample` and of `ccorr` (checks h, i, j, p, and only there) is a stand-in with
      NodeDensity's interface: a product over the node's windows of truncated Gaussians in u, which
      counts its evaluations. The fixture's flows take about 0.05 to 0.1 s per call here and the
      shortest run makes about 7600; block 84's own suite tests the sampler on NodeDensity's rules.
      Check g starts the sampler on the real flows and cancels it.
    - in test_te2_regions `windows` cuts 3 subregions of 2 electrodes instead of the fixture's 2 of
      4, smoothed over 0.2 s instead of 0.3 s (`three`).
    - poststruct.GROUP is 2 there (6 chains = 3 groups); chains 4 to 6 (default 10), warm-up 25
      (300), draws per chain 50 to 100 (400), candidates 5 (20), grid 16 or 60 (50), conditioning
      draws 5 to 7 (500), bins 10 (25); inference.ppc_draws 40 (100: above the bundle's n_post).

Tolerances and seeds are fixed here, before any run. TOL_J = 1e-3 nats (J_best against
ev_sample.logq_draws_of); COST_FACTOR = 2 (the entry's); CALLS_TOL = 0.10 (calls predicted against
calls counted, a short run on a target whose brackets are not block 84's); the rest is exact.

Checks
    test_t89e_windows     `windows` = Session.windows and windows.cut; the span; an excluded and an
                          absent electrode; extraction_differs
    test_t89q_clipped     a span's end beyond a short recording is clipped at its end; a node over it
                          and a long one; another end beyond it makes its windows stale
    test_t89f_draws       `draws` = infer.run bit for bit at the bundle's defaults; `gate` = the
                          draws record's gate arrays; T_crit by hand; `summaries`
    test_t89g_node        nodes at every built-in level and at a user's: the windows used; J_best
                          recomputed; best_theta; flagged windows out, then in; one window: the
                          sample is infer.run's draws; the sampler on the real flows
    test_t89h_parts       run = run_part in turn + merge, for sample and ccorr; cancel and resume;
                          extending the draws and N; a part run in a folder that holds only what
                          needs_on_disk names (no recording, no draws), merged there, loaded back
    test_t89i_states      a changed key makes exactly the dependent steps stale; a member's draws run
                          again make the node's steps stale with their reasons; a run refuses then;
                          the inputs of every node record; a copied results folder loads
    test_t89j_cost        expected_cost: the calls against those counted; the seconds of `cond` (real
                          flows; those of a small sample are printed, not asserted: on the stand-in
                          density the sampler's own overhead counts); what is left after a cancel;
                          writes nothing
    test_t89k_refusals    every refusal's name and line; ppc; problems(); nothing outside the project
    test_t89l_local       `local` = diagnostics.local_calibration at the recording's embeddings, and
                          stale when the held-out arrays change
    test_t89o_whiten      inference.node.whiten: run = parts + merge; cancelled inside the whitened
                          warm-up and resumed; the key makes `sample` stale and has its own parts;
                          `whitened` per group; the calls; a warm-up too short
    test_t89m_structure   `structure` and `cond` against blocks 84 and 85 called directly
    test_t89r_at_a_draw   (block E3) `cond` at its default: the first conditioning draw of `ccorr`,
                          the grid over the draws; draws that do not mix are said, not refused;
                          the records written before: read with the limits 0 and 1, out of date
    test_t89s_real_node   (block E3) the real flows: a node of 8 windows, and the same node repeated
                          8 times (64 windows), on the new grid against the prior's range. SKIP
                          unless SBITOOL_REAL_NODES=1 (about 5 minutes)
    test_t89u_narrow_node (block E3) the same claim where the truth is known and the draws mix: 45
                          of 45 pairs unresolved over the prior's range, 0 over the draws'
    test_t89t_sentences   (block E3) no grid above the largest one is printed; numbers with %g; the
                          time of a call
    test_te2_regions      (block E2) `windows` on a partition of 3 subregions: nothing listed, one
                          left out, one discarded, both lists; state, n_windows, n_span; the ids
                          that are no centre; the refusal; the recording's own electrodes, against
                          Processing's partition
    test_te2_states       (block E2) a recording's lists make that recording's steps stale only; a
                          record written before the block is done while the lists are empty
    test_te2_nodes        (block E2) a node on a removed subregion, and one on a kept one
    test_te7_foreseen     (block E7) problems() gives the refusal "No subregion is left" that the
                          run gives, word for word, of the step `windows`, from the record
                          `windows` or Processing's `win`, no recording opened; nothing
                          where no record tells
    test_te7_probe        (block E7) the record's `probe` = panels.grid of the recording, excluded
                          electrodes too; positions alone; no lattice: None and the reason; a record
                          written before the block
    test_te8_one          (block E8) a set of one node is that node: every call, every record's bytes
    test_te8_average      (block E8) three regions: every average against numpy on the records; the
                          pairs against pair_hists on the common limits; the conditionals against
                          numpy.interp and bilinear interpolation by hand; a pair withheld; a cell
                          missing in one node; draws that do not mix; the worst diagnostics; through
                          the server
    test_te8_steps        (block E8) run, skip, progress, cancel after the second of four, a refusal
                          named; the state's rule; a stale node withdraws the average; cost, parts,
                          problems, plan
    test_te8_real         (block E8) three regions on the real flows. SKIP unless
                          SBITOOL_REAL_NODES=1
    test_t89n_coarse      (ruling P15) sci/coarse's node code gives the same best vector and J_n on
                          the same windows and draws. SKIP unless SCI_COARSE=<a checkout of it>

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<Sbi-extractor> \\
        flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_posteriors.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. REC_FIXTURE=<dir> reuses a kept fixture tree.

Not run here: a real recording, the cluster, a full-length sample on real flows (T89s: a short one).

Pure ASCII, LF only.
"""

import dataclasses
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import types
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import bundle as BM  # noqa: E402
from sbitool import conditionals as CO  # noqa: E402
from sbitool import nodes as N  # noqa: E402
from sbitool import posteriors as PO  # noqa: E402
from sbitool import poststruct as PS  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import toolconfig as TC  # noqa: E402

SEED = 20261222
TOL_J, COST_FACTOR, CALLS_TOL = 1e-3, 2.0, 0.10
A1, A2 = "b/A1", "b/A2"
WELL = "node:well:" + A1
SHORT = {PO.K_FLAGGED: False, PO.K_CANDIDATES: 5, PO.K_CHAINS: 6, PO.K_WARMUP: 25, PO.K_KEEP: 50,
         PO.K_GRID: 16, PO.K_N: 5, PO.K_BINS: 10,
         PO.K_POINT: "best"}        # not the default, a draw: T89r and T89u test that
TIMES = ("elapsed_s", "seconds_per_call")       # the summary's timing
_TMP, _CTX, _T45 = [], {}, []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if _T45:
        _T45[0]._cleanup()


# ------------------------------------------------------------------ the project
def ctx():
    """The project with every step of its two recordings done, once per process."""
    if _CTX:
        return types.SimpleNamespace(**_CTX)
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent: %s" % exc)
    from sbitool.tests import test_smoke_tool_infer as T45
    _T45.append(T45)
    side = T45._sim_sidecar()                    # builds block 41's fixture; SKIP without torch
    top = _tmpdir("t89")
    data = os.path.join(top, "data")
    for i, name in enumerate(("A1", "A2")):
        T45._ptrain_folder(os.path.join(data, name), np.random.default_rng(SEED + i),
                           T45._n_samples(side))
    model = os.path.join(top, "m.sbibundle")
    shutil.copy(T45._bundle_with_extraction(T45._extraction(side)), model)
    options = {"fs_raw_hz": T45.FS, "grid_width": T45.GW, "index_base": T45.BASE,
               "pitch_um": T45.PITCH}
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="b", adapter="ptrain", options=options)
    prj.set_model(model)
    b = BM.read(model)
    man = b.manifest
    TC.set_value(prj, "inference.ppc_draws", 40, context={"bundle_sample": {
        "n_post": man["sample"]["n_post"], "seed": man["sample"]["seed"], "M": man["M"]}})
    for s in (A1, A2):
        for step in ("windows", "draws", "gate", "summaries"):
            PO.run(prj, s, step, {PO.K_BINS: 10})
    _CTX.update(top=top, data=data, model=model, options=options, prj=prj, b=b, T45=T45,
                n=T45.NSUB * T45.N_PER)
    return types.SimpleNamespace(**_CTX)


def clone(tag):
    """A copy of the shared project's folder, open."""
    d = os.path.join(_tmpdir(tag), "prj")
    shutil.copytree(ctx().prj.folder, d)
    return P.open(d)


def clone_of(project, tag):
    d = os.path.join(_tmpdir(tag), "prj")
    shutil.copytree(project.folder, d)
    return P.open(d)


class Cheap(object):
    """NodeDensity's interface on J(u) = sum_i -|u - mu_i|^2 / (2 SD^2) in the box, mu_i in
    [0.3, 0.7]^p from member 0's embedding of window i."""
    SD = 0.3
    made = []

    def __init__(self, models, Z, max_pairs=PS.MAX_PAIRS):
        Z = np.asarray(Z, dtype=np.float64)
        self.p, self.M, self.n_used = 10, Z.shape[0], Z.shape[1]
        W = np.random.default_rng(3).normal(size=(Z.shape[2], self.p))
        self.mu = 0.5 + 0.2 * np.tanh(Z[0] @ W)
        self.offset, self.evaluations, self.n_nan, self.max_pairs = 0.0, 0, 0, max_pairs
        self.calls = 0
        Cheap.made.append(self)

    def logq_windows(self, U):
        U = np.asarray(U, dtype=np.float32).astype(np.float64)
        ok = np.all((U > 0) & (U < 1), axis=1)
        out = np.full((len(U), self.n_used), -np.inf)
        out[ok] = -0.5 / self.SD ** 2 * ((U[ok, None, :] - self.mu[None]) ** 2).sum(axis=2)
        self.evaluations += int(ok.sum()) * self.n_used
        self.calls += 1
        return out

    def log_joint(self, U):
        return self.logq_windows(U).sum(axis=1)

    def log_prob(self, theta):
        import torch
        return torch.from_numpy(self.log_joint(torch.atleast_2d(theta).numpy()) - self.offset)


def cheap(group=2):
    """The stand-in density (no network loaded) and groups of `group` chains."""
    m = mock.patch.multiple(PS, NodeDensity=Cheap, GROUP=group)
    k = mock.patch.object(PO, "_models", lambda b: [])

    class Both(object):
        def __enter__(self):
            m.start(), k.start()
            Cheap.made.clear()

        def __exit__(self, *_a):
            m.stop(), k.stop()
    return Both()


def usable():
    """The mixing rule's two thresholds lifted, so that the record of a short sample is `mixed`."""
    return mock.patch.multiple(PS, RHAT_MAX=np.inf, ESS_MIN=0.0)


def bits(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def same(r1, r2, but=()):
    """Two records equal but for timing, route and software."""
    assert set(r1["arrays"]) == set(r2["arrays"])
    for k in r1["arrays"]:
        assert bits(r1["arrays"][k], r2["arrays"][k]), k
    for k in ("params", "inputs", "needs", "step"):
        assert r1[k] == r2[k], (k, r1[k], r2[k])
    s1, s2 = ({k: v for k, v in r["summary"].items() if k not in TIMES + tuple(but)}
              for r in (r1, r2))
    assert s1 == s2, (s1, s2)


def refused(fn, name, line=None):
    from sbitool.problems import Refusal
    try:
        fn()
    except Refusal as exc:
        assert exc.name == name and (line is None or exc.line == line), (exc.name, exc.line)
        return exc
    raise AssertionError("not refused: %s, %s" % (name, line))


def snapshot(folder, skip=None):
    out = {}
    for d, dirs, files in os.walk(folder):
        dirs[:] = [x for x in dirs if os.path.join(d, x) != skip]
        for f in files:
            st = os.stat(os.path.join(d, f))
            out[os.path.join(d, f)] = (st.st_size, st.st_mtime_ns)
    return out


# ------------------------------------------------------------------ T89e
def test_t89e_windows():
    from sbitool import session, windows
    c = ctx()
    s = session.Session(c.model, os.path.join(c.data, "A1"), "ptrain", c.options)
    r = PO.read(c.prj, A1, "windows")
    a, q = r["arrays"], r["summary"]
    ref = s.windows()
    x, ids = windows.cut(s.traces()["x"], c.b.manifest["W"], s.traces()["fs_ifr_hz"])
    assert bits(a["x"], x) and bits(a["trace"], s.traces()["x"]) and q["n"] == ref["n"] == c.n
    for k in ("subregion", "window_idx", "t_start_s"):
        assert bits(a[k], ids[k]) and a[k].tolist() == ref[k]
    assert q["per_subregion"] == ref["per_subregion"]
    assert [{k: v[k] for k in ("index", "center", "members")} for v in q["subregions"]] == \
        [{k: v[k] for k in ("index", "center", "members")} for v in s.subregions()]
    assert (q["T_rec"], q["window_s"]) == (s.describe()["recording"]["duration_s"],
                                           s.describe()["window_s"])
    differ = {d["key"]: (d["project"], d["bundle"]) for d in q["extraction_differs"]}
    ext = c.b.manifest["extraction"]
    assert differ["processing.extraction.n_subsets"] == (9, ext["n_subsets"])
    assert differ["processing.windows.window_bins"] == (256, c.b.manifest["W"])
    assert set(r["inputs"]) == {"source", "model"} and r["inputs"]["model"] == \
        R.digest_file(c.model)
    # the span and the exclusion, in a copy
    prj, w = clone("t89e"), q["window_s"]
    for t0, t1 in ((0.0, w), (0.5 * w, None), (w, 2 * w)):
        PO.run(prj, A1, "windows", {PO.K_START: t0, PO.K_END: t1})
        got, ref = PO.read(prj, A1, "windows"), s.windows(t0, t1)
        assert got["summary"]["n"] == ref["n"] > 0
        assert got["arrays"]["window_idx"].tolist() == ref["window_idx"]
        assert got["arrays"]["trace"].shape == a["trace"].shape, "the navigator keeps the whole"
    PO.run(prj, A1, "windows", {PO.K_EXCLUDED: [c.T45.BASE + 1, 777]})
    got = PO.read(prj, A1, "windows")
    s.set_excluded([c.T45.BASE + 1])
    assert bits(got["arrays"]["trace"], s.traces()["x"]) and not bits(got["arrays"]["x"], a["x"])
    assert (got["summary"]["excluded"], got["summary"]["excluded_absent"]) == \
        ([c.T45.BASE + 1], [777])


# ------------------------------------------------------------------ T89q
def test_t89q_clipped():
    c = ctx()
    top = _tmpdir("t89q")
    data = os.path.join(top, "data")
    n_long = c.T45._n_samples(c.T45._sim_sidecar())
    w = PO.read(c.prj, A1, "windows")["summary"]["window_s"]
    n_short = int(round(1.5 * w * c.T45.FS))        # one window per subregion, against two
    for i, (name, n) in enumerate((("long", n_long), ("short", n_short))):
        c.T45._ptrain_folder(os.path.join(data, name), np.random.default_rng(SEED + 9 + i), n)
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="b", adapter="ptrain", options=c.options)
    prj.set_model(c.model)
    T_short, T_long = n_short / c.T45.FS, n_long / c.T45.FS
    end = T_long - 1.0                              # inside the long one, beyond the short one
    assert T_short < end and 2 * w <= end
    p = {PO.K_END: end, "inference.ppc_draws": 40, PO.K_FLAGGED: False, PO.K_CANDIDATES: 5}
    for s in ("b/long", "b/short"):
        for step in ("windows", "draws"):
            PO.run(prj, s, step, p)
    lon, sho = (PO.read(prj, s, "windows") for s in ("b/long", "b/short"))
    assert (lon["summary"]["span_s"], lon["summary"]["span_clipped"]) == ([0.0, end], False)
    assert (sho["summary"]["span_s"], sho["summary"]["span_clipped"]) == ([0.0, T_short], True)
    assert (lon["summary"]["n"], sho["summary"]["n"]) == (4, 2)
    assert sho["params"][PO.K_END] == end, "the record keeps the key's value"
    # the clipped span is the whole recording
    whole = dict(p, **{PO.K_END: None})
    other = clone_of(prj, "t89q_whole")
    PO.run(other, "b/short", "windows", whole)
    q = PO.read(other, "b/short", "windows")
    assert q["summary"]["span_clipped"] is False and set(q["arrays"]) == set(sho["arrays"])
    assert all(bits(q["arrays"][k], sho["arrays"][k]) for k in q["arrays"])
    # a node over both: the short one's windows are those of its clipped span
    r = PO.run(prj, "node:batch:b", "node", p)["summary"]
    a = PO.read(prj, "node:batch:b", "node")["arrays"]
    rows = [(r["subjects"][i], int(j)) for i, j in zip(a["used_subject"], a["used_row"])]
    assert sorted(rows) == [("b/long", i) for i in range(4)] + [("b/short", i) for i in range(2)]
    for j, (s, i) in enumerate(rows):
        rec = {"b/long": lon, "b/short": sho}[s]["arrays"]
        assert a["t_start_s"][j] == rec["t_start_s"][i] and a["subregion"][j] == \
            rec["subregion"][i]
    assert abs(_J_by_hand(c, prj, rows, a["best_u"]) - r["J_best"]) <= TOL_J
    assert PO.state(prj, "node:batch:b", "node", p)["state"] == "done"
    # another end, also beyond the short one: stale by the key's value (accepted)
    st = PO.state(prj, "b/short", "windows", dict(p, **{PO.K_END: end + 0.5}))
    assert st["state"] == "stale" and st["reasons"][0].startswith(PO.K_END + ": ran with")


# ------------------------------------------------------------------ T89f
def test_t89f_draws():
    from sbitool import infer
    c = ctx()
    w, d = PO.read(c.prj, A1, "windows")["arrays"], PO.read(c.prj, A1, "draws")
    ids = {k: w[k] for k in ("subregion", "window_idx", "t_start_s")}
    ref = infer.run(c.b, w["x"], ids, log=lambda *a: None)
    assert set(d["arrays"]) == set(ref["arrays"])
    for k, v in ref["arrays"].items():
        assert bits(d["arrays"][k], v), k
    assert d["summary"] == dict(ref["json"], rec=A1)
    smp = c.b.manifest["sample"]
    assert d["params"] == {PO.K_N_POST: smp["n_post"], PO.K_SEED: smp["seed"]}
    g = PO.read(c.prj, A1, "gate")
    for k in ("gate_T", "gate_p", "gate_flag", "gate_t", "gate_r", "gate_p_member"):
        assert bits(g["arrays"][k], d["arrays"][k]), k
    s, alpha = g["summary"], c.b.manifest["gate"]["alpha"]
    assert (s["n_flagged"], s["share_flagged"]) == (d["summary"]["gate"]["n_flagged"],
                                                    d["summary"]["gate"]["share_flagged"])
    share = s["share_flagged"]
    assert s["verdict"] == ("above" if share > s["size_hi"] else
                            "below" if share < s["size_lo"] else "within")
    levels = c.b.manifest["M"] * c.b.gate_sets()["z_rank"].shape[1]
    T_null = np.random.default_rng(SEED).integers(0, 41, size=99) / 40.0
    for nulls, lev, al in ((g["arrays"]["T_null"], levels, alpha), (T_null, 40, 0.05),
                           (T_null, 40, 0.005)):
        hand = [k / float(lev) for k in range(lev + 1)
                if (1 + sum(v >= k / float(lev) for v in nulls)) / (1.0 + len(nulls)) < al]
        assert PO._critical(nulls, lev, al) == (hand[0] if hand else None)
    assert PO._critical(T_null, 40, 0.005) is None and s["T_crit"] is not None
    q = PO.read(c.prj, A1, "summaries")
    U = d["arrays"]["draws"]
    for k in ("q05", "q50", "q95", "contraction", "mix_q50"):
        assert bits(q["arrays"][k], d["arrays"][k])
    assert q["arrays"]["mix_counts"].shape == (10, 10)
    for k in range(10):
        assert np.array_equal(q["arrays"]["mix_counts"][k],
                              np.histogram(U[:, :, k], bins=10, range=(0, 1))[0])
    for m in range(2):
        mine = U[:, d["arrays"]["draw_member"] == m].reshape(-1, 10).astype(np.float64)
        assert np.array_equal(q["arrays"]["member_q50"][m], np.quantile(mine, 0.5, axis=0))
    assert q["summary"]["mixture_note"] == infer.MIXTURE_NOTE


# ------------------------------------------------------------------ T89g
def _flag(prj, subject, rows):
    """The recording's draws record written again with the windows `rows` flagged."""
    r = PO.read(prj, subject, "draws")
    a = dict(r["arrays"], gate_flag=np.isin(np.arange(r["summary"]["n"]), rows))
    R.write(prj, "posteriors", subject, "draws", a, r["summary"], r["params"], r["inputs"],
            r["needs"], "local", r["timing"])


def _J_by_hand(c, prj, members, u):
    """sum over the windows [(subject, row)] of log q_E(u | x), by ev_sample.logq_draws_of."""
    from scipy.special import logsumexp
    from sbitool import infer, model
    E = infer._evaluation().ev_sample
    x = np.stack([PO.read(prj, s, "windows")["arrays"]["x"][i] for s, i in members])
    rep = np.repeat(np.asarray(u, dtype=np.float32)[None, None], len(x), axis=0)
    lq = np.stack([E.logq_draws_of(m, rep, x, 16)[:, 0] for m in model.load(c.b)])
    return float((logsumexp(lq, axis=0) - math.log(len(lq))).sum())


def test_t89g_node():
    from sbitool import infer
    c = ctx()
    prj = clone("t89g")
    N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "mix", "levels": [
        {"name": "mix", "nodes": {"m": [A2 + ":1:0", A1 + ":0"]}}]})
    p = {PO.K_FLAGGED: False, PO.K_CANDIDATES: 5}
    want = {"node:window:%s:1:0" % A1: [(A1, 2)], "node:region:%s:1" % A1: [(A1, 2), (A1, 3)],
            WELL: [(A1, i) for i in range(4)],
            "node:batch:b": [(s, i) for s in (A1, A2) for i in range(4)],
            "node:mix:m": [(A1, 0), (A1, 1), (A2, 2)]}
    for spec, rows in want.items():
        r = PO.run(prj, spec, "node", p)
        a, s = PO.read(prj, spec, "node")["arrays"], r["summary"]
        got = [(s["subjects"][i], int(j)) for i, j in zip(a["used_subject"], a["used_row"])]
        assert sorted(got) == rows, (spec, got)
        assert r["subject"] == "node:" + s["id"] == "node:" + N.resolve(prj, spec)["id"]
        assert (s["spec"], s["n_used"], s["n_windows"]) == (spec, len(rows), len(rows))
        assert s["absent"] == [] and a["cand_u"].shape == (5 * len(rows), 10)
        d = {t: PO.read(prj, t, "draws") for t in s["subjects"]}
        assert set(r["inputs"]) == {"model"} | {"draws:" + d[t]["inputs"]["source"][:12] for t in d}
        assert all(r["inputs"]["draws:" + q["inputs"]["source"][:12]] == q["outputs"]["npz_sha256"]
                   for q in d.values())
        for j, (t, i) in enumerate(got):
            assert bits(a["z"][:, j], d[t]["arrays"]["z"][:, i])
        assert abs(_J_by_hand(c, prj, got, a["best_u"]) - s["J_best"]) <= TOL_J, spec
        assert s["J_best"] == a["cand_J"].max() == a["cand_J"][s["best_index"]]
        assert abs(a["logq_at_best"].sum() - s["J_best"]) <= TOL_J
        assert s["J_best_per_window"] == s["J_best"] / len(rows)
        j = int(a["cand_window"][s["best_index"]])
        assert s["best_window"]["subject"] == got[j][0]
        i_draw = int(a["cand_draw"][s["best_index"]])
        assert np.array_equal(a["best_u"].astype(np.float32),
                              d[got[j][0]]["arrays"]["draws"][got[j][1], i_draw])
        med = np.stack([d[t]["arrays"]["q50"][i] for t, i in got]).astype(np.float64)
        if len(rows) > 1:
            assert np.array_equal(a["window_q50_sd"], med.std(axis=0, ddof=1)) and "x" not in a
        else:
            assert np.isnan(a["window_q50_sd"]).all()
            assert bits(a["x"], PO.read(prj, A1, "windows")["arrays"]["x"][2:3])
    assert N.default_node(prj, A2) == "node:mix:m"
    assert np.array_equal(PS.to_physical(a["best_u"][None], c.b.manifest["parameters"]["bounds"])[0],
                          a["best_theta"])
    # one window: independent draws, 4 chains x 50 = 200 of 2 members, no diagnostic of chains
    one = "node:window:%s:1:0" % A1
    q = dict(p, **{PO.K_CHAINS: 5, PO.K_KEEP: 75})
    assert PO.parts(prj, one, "sample", q) == {"n_units": 1, "done": 0, "max_parts": 1}
    r = PO.run(prj, one, "sample", q)
    x = PO.read(prj, A1, "windows")["arrays"]["x"][2:3]
    ref = infer.run(c.b, x, None, 376, c.b.manifest["sample"]["seed"],
                    log=lambda *a: None)["arrays"]
    a, s = PO.read(prj, one, "sample")["arrays"], r["summary"]
    assert bits(a["u"], ref["draws"][0]) and s["method"] == "exact" and s["S"] == 376
    assert np.array_equal(a["log_joint"], ref["logq_draws"][0].astype(np.float64))
    assert s["mixed"] is True and np.isnan(a["rhat"]).all() and (a["ess"] == 376).all()
    assert PO.job_plan(prj, one, "sample", q)["array"] == 1
    r = PO.run(prj, one, "sample", dict(q, **{PO.K_KEEP: 50}))
    assert r["summary"]["S"] == 250, "another length is drawn again, not cut"
    # flagged windows: out by default, then in; none left
    _flag(prj, A1, [1, 2])
    a = PO.run(prj, WELL, "node", {PO.K_CANDIDATES: 5})["summary"]
    assert (a["n_used"], a["n_flagged"], a["n_windows"]) == (2, 2, 4)
    assert PO.read(prj, WELL, "node")["arrays"]["used_row"].tolist() == [0, 3]
    a = PO.run(prj, WELL, "node", p)["summary"]
    assert (a["n_used"], a["n_flagged"]) == (4, 2)
    refused(lambda: PO.run(prj, one, "node", {PO.K_FLAGGED: True}), "No window left in the node",
            "all 1 windows are flagged by the gate")
    # a member of which nothing was drawn is named; a node of nothing is refused
    N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "well", "levels": [
        {"name": "mix", "nodes": {"m": [A2 + ":1:9", A1 + ":0"], "none": [A2 + ":7"]}}]})
    a = PO.run(prj, "node:mix:m", "node", p)["summary"]
    assert [(q["subject"], q["window_idx"]) for q in a["absent"]] == [(A2, [9])]
    refused(lambda: PO.run(prj, "node:mix:none", "node", p), "The node", "Node: empty")
    # the sampler on the real flows: it starts, evaluates and is cancelled; nothing is recorded
    n_calls = [0]

    def cancel():
        n_calls[0] += 1
        return n_calls[0] > 25
    exc = refused(lambda: PO.run(prj, WELL, "sample", SHORT, cancel=cancel), "Cancelled",
                  "Draws of the node: cancelled")
    assert "parts" in exc.what and PO.read(prj, WELL, "sample") is None and n_calls[0] == 26


# ------------------------------------------------------------------ T89h
def _node(prj, spec=WELL, p=SHORT):
    """The node's record by the stand-in density, so that J_best belongs to it."""
    return PO.run(prj, spec, "node", p)


def _only(prj, step, nid, tag):
    """A copy of the project's folder with only what needs_on_disk(step) names, the recordings'
    folder being absent there."""
    import glob
    d = os.path.join(_tmpdir(tag), "prj")
    shutil.copytree(prj.folder, d, ignore=lambda f, names: [
        n for n in names if os.path.isfile(os.path.join(f, n))])
    shutil.rmtree(os.path.join(d, "results"))
    os.makedirs(os.path.join(d, "results"))
    for pat in PO.needs_on_disk(step):
        if pat in (PO.MODEL_FILE, PO.RECORDING_FILE):
            continue
        for f in glob.glob(os.path.join(prj.folder, pat.replace("<id>", nid))):
            to = os.path.join(d, os.path.relpath(f, prj.folder))
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(f, to)
    path = os.path.join(d, "project.json")
    with open(path) as fh:
        text = fh.read()
    data = ctx().data
    assert data in text
    with open(path, "w") as fh:
        fh.write(text.replace(data, "/not/on/this/disk"))
    return P.open(d)


def test_t89h_parts():
    prj = clone("t89h")
    with cheap():
        nid = _node(prj)["summary"]["id"]
        other = _only(prj, "sample", nid, "t89h_min")
        d = os.path.join(_tmpdir("t89h_stop"), "prj")
        shutil.copytree(prj.folder, d)
        stop = P.open(d)                            # the same node record, nothing sampled
        by_id = "node:" + nid
        plan = PO.job_plan(prj, WELL, "sample", SHORT)
        assert plan == {"array": 3, "call": ["run_part", by_id, "sample", "{part}", 3],
                        "merge": ["merge", by_id, "sample"], "depends": "all parts",
                        "params": SHORT, "calls_per_unit": PS.sampler_calls(10, 25, 50)}
        assert PO.job_plan(prj, WELL, "sample", SHORT, n_parts=2)["array"] == 2
        assert PO.parts(prj, WELL, "sample", SHORT) == {"n_units": 3, "done": 0, "max_parts": 3}
        seen = []
        PO.run(prj, WELL, "sample", SHORT, progress=seen.append)
        whole = PO.read(prj, WELL, "sample")
        assert seen[-1]["stage"] == "group 3 of 3" and seen[-1]["done"] == 75
        s = whole["summary"]
        assert (s["S"], s["method"], s["warmup"]) == (300, "slice", 25)
        assert whole["arrays"]["chain"].tolist() == np.repeat(np.arange(6), 50).tolist()
        made = Cheap.made[-1]
        assert s["evaluations"] == made.evaluations and s["calls"] <= made.calls
        J = Cheap(None, PO.read(prj, WELL, "node")["arrays"]["z"]).log_joint(
            whole["arrays"]["u"])
        assert np.abs(J - whole["arrays"]["log_joint"]).max() < 1e-4
        # in the float64 of the parts: the record's float32 breaks the tie of the two middle draws
        # around their median, which the folded ranks see
        kept = []
        for f in PO.run_part(prj, WELL, "sample", 0, 1, SHORT)["files"]:
            with np.load(f, allow_pickle=False) as q:
                kept.append((q["draws"], q["log_joint"]))
        U = np.concatenate([q[0] for q in kept])
        mix = PS.mixing(U, np.concatenate([q[1] for q in kept]))
        assert bits(U.reshape(-1, 10).astype(np.float32), whole["arrays"]["u"])
        assert bits(mix["rhat"], whole["arrays"]["rhat"]) and bits(mix["ess"],
                                                                   whole["arrays"]["ess"])
        assert s["mixed"] is mix["mixed"] is False and s["reasons"], "150 + 150 draws are too few"
        # in parts, where only the node's record is; the last part first, one part twice
        assert not os.path.exists(os.path.join(other.folder, "results", "posteriors"))
        refused(lambda: PO.merge(other, by_id, "sample", SHORT), "Draws of the node",
                "3 of 3 parts are not there")
        got = [PO.run_part(other, plan["call"][1], "sample", k, 3, SHORT, route="hpc")
               for k in (2, 0, 1, 0)]
        assert [g["done"] for g in got] == [1, 2, 3, 3] and len(got[0]["files"]) == 1
        assert PO.run_part(other, by_id, "sample", 4, 5, SHORT)["files"] == []
        assert PO.read(other, by_id, "sample") is None, "a part writes no record"
        assert PO.merge(other, by_id, "sample", SHORT, route="hpc")["route"] == "hpc"
        same(whole, PO.read(other, by_id, "sample"))
        # brought back
        back = clone("t89h_back")
        _node(back)
        out = R.load_folder(back, other.folder)
        assert out["refused"] == [] and {q["step"] for q in out["loaded"]} == {"node", "sample"}
        same(whole, PO.read(back, WELL, "sample"))
        assert PO.state(back, WELL, "sample", SHORT)["state"] == "done"
        # cancelled inside the second group, then resumed
        n = [0]

        def cancel():
            n[0] += 1
            return n[0] > 1.5 * s["calls"] / 3
        refused(lambda: PO.run(stop, WELL, "sample", SHORT, cancel=cancel), "Cancelled")
        assert PO.parts(stop, WELL, "sample", SHORT)["done"] == 1
        assert PO.read(stop, WELL, "sample") is None
        PO.run(stop, WELL, "sample", SHORT)
        same(whole, PO.read(stop, WELL, "sample"))
        # longer: the draws there are each chain's first; shorter again: the same record
        longer = dict(SHORT, **{PO.K_KEEP: 100})
        assert PO.parts(stop, WELL, "sample", longer)["done"] == 0
        PO.run(stop, WELL, "sample", longer)
        more = PO.read(stop, WELL, "sample")["arrays"]
        assert bits(more["u"].reshape(6, 100, 10)[:, :50], whole["arrays"]["u"].reshape(6, 50, 10))
        PO.run(stop, WELL, "sample", SHORT)
        same(whole, PO.read(stop, WELL, "sample"), but=("calls", "evaluations"))
        # ccorr
        p7 = dict(SHORT, **{PO.K_N: 7})
        r5 = PO.run(prj, WELL, "ccorr", SHORT)
        five = PO.read(prj, WELL, "ccorr")
        assert five["summary"]["narrow_min"] == PO.CO.NARROW_MIN
        small = _only(prj, "ccorr", nid, "t89h_cc")
        plan = PO.job_plan(small, by_id, "ccorr", SHORT, n_parts=3)
        assert plan["array"] == 3 and r5["summary"]["N"] == 5
        for k in range(3):
            PO.run_part(small, by_id, "ccorr", k, 3, SHORT, route="hpc")
        PO.merge(small, by_id, "ccorr", SHORT, route="hpc")
        same(five, PO.read(small, by_id, "ccorr"))
        U = whole["arrays"]["u"].astype(np.float64)
        idx = CO.condition_indices(300, 5, five["params"][PO.K_SEED])
        dens = Cheap(None, PO.read(prj, WELL, "node")["arrays"]["z"])
        dens.offset = five["summary"] and PO.read(prj, WELL, "node")["summary"]["J_best"]
        lim = PS.limits(whole["arrays"]["u"])
        assert bits(whole["arrays"]["limits"], lim) and bits(five["arrays"]["limits"], lim)
        assert (five["summary"]["limits_from"], five["summary"]["draws_sha256"]) == \
            ("draws", whole["outputs"]["npz_sha256"])
        ref = CO.correlations_at(dens, U[idx], 16, lo=lim[:, 0], hi=lim[:, 1])
        a = five["arrays"]
        assert bits(a["condition"], idx) and bits(a["r"], ref["r"]) and \
            bits(a["narrow"], ref["narrow"])
        avg = CO.average(ref["r"], ref["narrow"], s["ess_min"])
        assert bits(a["Rc"], avg["R"]) and bits(a["se"], avg["se"])
        n[0] = 0

        def cancel2():
            n[0] += 1
            return n[0] > 60                        # inside the second of the two new conditions
        refused(lambda: PO.run(prj, WELL, "ccorr", p7, cancel=cancel2), "Cancelled",
                "Conditional correlations: cancelled")
        assert PO.parts(prj, WELL, "ccorr", p7) == {"n_units": 7, "done": 6, "max_parts": 7}
        same(five, PO.read(prj, WELL, "ccorr"))     # the older record stands
        PO.run(prj, WELL, "ccorr", p7)
        assert bits(PO.read(prj, WELL, "ccorr")["arrays"]["r"][:5], a["r"])


# ------------------------------------------------------------------ T89o
def test_t89o_whiten():
    prj = clone("t89o")
    p = dict(SHORT, **{PO.K_WHITEN: True, PO.K_WARMUP: 150})
    off = dict(p, **{PO.K_WHITEN: False})
    with cheap(group=3):                            # 6 chains, 2 groups; 75 draws give (c, L)
        nid = _node(prj)["summary"]["id"]
        copies = []
        for tag in ("parts", "stop"):
            d = os.path.join(_tmpdir("t89o_" + tag), "prj")
            shutil.copytree(prj.folder, d)
            copies.append(P.open(d))
        exc = refused(lambda: PO.run(prj, WELL, "sample", dict(p, **{PO.K_WARMUP: 125})),
                      "Invalid setting")
        assert exc.key == PO.K_WARMUP
        assert exc.line in [q["line"] for q in PO.problems(prj, WELL,
                                                           dict(p, **{PO.K_WARMUP: 125}))]
        c = PO.expected_cost(prj, WELL, "sample", p)
        want = PS.sampler_calls(10, 150, 50, whiten=True)
        assert abs(c["basis"]["calls"] - 2 * want) <= 1
        assert PO.job_plan(prj, WELL, "sample", p)["calls_per_unit"] == want
        PO.run(prj, WELL, "sample", p)
        whole = PO.read(prj, WELL, "sample")
        s = whole["summary"]
        assert s["whitened"] == [True, True] and s["sampler"]["options"]["whiten"] is True
        assert whole["params"][PO.K_WHITEN] is True
        rel = c["basis"]["calls"] / s["calls"] - 1
        print("[T89o] whitened: %d calls predicted, %d counted (%.1f %%)"
              % (c["basis"]["calls"], s["calls"], 100 * rel))
        for k in (1, 0):
            PO.run_part(copies[0], "node:" + nid, "sample", k, 2, p)
        PO.merge(copies[0], WELL, "sample", p)
        same(whole, PO.read(copies[0], WELL, "sample"))
        # cancelled in the first group's whitened warm-up, then in the second's kept draws
        stop, seen = copies[1], []
        for frac in (0.75, 0.6):
            n = [0]

            def cancel():
                n[0] += 1
                return n[0] > frac * s["calls"] / 2
            refused(lambda: PO.run(stop, WELL, "sample", p, cancel=cancel), "Cancelled")
            units = PO._under_checks(stop, WELL, "sample", p, PO._units)
            states = [PO._Part(units.file(u)).load() for u in range(2)]
            seen.append([None if q is None else str(q["phase"]) for q in states])
            left = PO.expected_cost(stop, WELL, "sample", p)["basis"]["calls"]
            assert 0 < left < c["basis"]["calls"]
        assert seen[0][0] == "warmup_w", seen
        PO.run(stop, WELL, "sample", p)
        same(whole, PO.read(stop, WELL, "sample"))
        # the key switched: stale, other parts
        st = PO.state(prj, WELL, "sample", off)
        assert st == {"state": "stale", "reasons": [PO.K_WHITEN + ": ran with true, now false"]}
        assert PO.parts(prj, WELL, "sample", off)["done"] == 0
        r = PO.run(prj, WELL, "sample", off)
        assert r["summary"]["whitened"] == [False, False]
        folder = os.path.join(prj.folder, "results", "nodes", nid, "parts")
        assert len([f for f in os.listdir(folder) if f.startswith("sample-")]) == 2
        assert PO.parts(prj, WELL, "sample", p)["done"] == 2, "the first parts are kept"
        # a group whose covariance is singular goes on in u, and the record says which
        with mock.patch.object(PS, "_whitening", lambda pool: None):
            q = dict(p, **{PO.K_SEED: 5})
            PO.run(prj, A1, "draws", q)
            _node(prj, p=q)
            assert PO.run(prj, WELL, "sample", q)["summary"]["whitened"] == [False, False]


# ------------------------------------------------------------------ T89i
def test_t89i_states():
    prj = clone("t89i")

    def st(subject, p=None):
        return {k: v["state"] for k, v in PO.states(prj, subject, p).items()}
    base = {PO.K_BINS: 10}
    assert st(A1, base) == {"windows": "done", "draws": "done", "gate": "done",
                            "summaries": "done", "local": "not_run", "ppc": "not_run"}
    for over, stale in (({PO.K_START: 0.1}, {"windows", "draws", "gate", "summaries"}),
                        ({PO.K_SEED: 7}, {"draws", "summaries"}), ({PO.K_BINS: 11}, {"summaries"}),
                        ({PO.K_LOCAL_K: 20}, set())):
        got = st(A1, dict(base, **over))
        assert {k for k, v in got.items() if v == "stale"} == stale, (over, got)
    with cheap():
        assert set(st(WELL, SHORT).values()) == {"not_run"}
        for step in ("node", "sample", "structure", "cond", "ccorr"):
            PO.run(prj, WELL, step, SHORT)
        assert set(st(WELL, SHORT).values()) == {"done"}
        every = {"node", "sample", "structure", "cond", "ccorr"}
        for over, stale in (({PO.K_CANDIDATES: 6}, every), ({PO.K_FLAGGED: True}, every),
                            ({PO.K_KEEP: 75}, {"sample", "structure", "ccorr"}),
                            ({PO.K_BINS: 11}, {"structure"}), ({PO.K_GRID: 17}, {"cond", "ccorr"}),
                            ({PO.K_WHITEN: True}, {"sample", "structure",
                                                                           "ccorr"}),
                            ({PO.K_N: 6}, {"ccorr"}), ({PO.K_POINT: "draw"}, {"cond"})):
            got = st(WELL, dict(SHORT, **over))
            assert {k for k, v in got.items() if v == "stale"} == stale, (over, got)
        names = {tuple(sorted(PO.read(prj, WELL, k)["inputs"])) for k in every}
        assert len(names) == 1 and len(names.pop()) == 2, "each has the model and its draws"
        # the member's draws under another seed: not run again yet, then run again
        other = dict(SHORT, **{PO.K_SEED: 7})
        why = "%s: Posterior draws stale" % A1
        assert PO.state(prj, WELL, "cond", other) == {"state": "stale", "reasons": [why]}
        refused(lambda: PO.run(prj, WELL, "sample", other), "Draws of the node", why)
        assert why in [q["line"] for q in PO.problems(prj, WELL, other)]
        # block 107e, item 35: that refusal names its step, so that a page with stages gives it
        # to the stage of the node alone and the member's own stages can still be run
        mine = [q for q in PO.problems(prj, WELL, other) if q["line"] == why]
        assert mine == [dict(mine[0], severity="refuse", key=None, step="node")]
        PO.run(prj, A1, "draws", other)
        got = PO.state(prj, WELL, "node", other)
        src = PO.read(prj, A1, "draws")["inputs"]["source"][:12]
        assert got == {"state": "stale", "reasons": ["draws:%s: the input changed" % src]}, got
        assert set(st(WELL, other).values()) == {"stale"}
        exc = refused(lambda: PO.run(prj, WELL, "sample", other), "Draws of the node")
        assert exc.line.startswith("Posteriors, Node: stale (draws:")
        PO.run(prj, WELL, "node", other)
        assert st(WELL, other) == dict.fromkeys(every, "stale", ) | {"node": "done"}
        # the record itself: gone
        shutil.rmtree(os.path.join(prj.folder, "results", "posteriors", "b", "A1"))
        assert PO.state(prj, WELL, "node", other)["reasons"][0] == "%s: Posterior draws not run" % A1
        # another project of the same recordings: the results folder loads, but for the changed ones
        good = clone("t89i_good")
        for step in ("node", "sample"):
            PO.run(good, WELL, step, SHORT)
        fresh = clone("t89i_fresh")
        shutil.rmtree(os.path.join(fresh.folder, "results"))
        os.makedirs(os.path.join(fresh.folder, "results"))
        away = os.path.join(_tmpdir("t89i_away"), "job")
        shutil.copytree(good.folder, away)
        out = R.load_folder(fresh, away)
        assert out["refused"] == [] and len(out["loaded"]) == 10
        assert PO.state(fresh, WELL, "sample", SHORT)["state"] == "done"
        PO.run(fresh, A1, "draws", {PO.K_SEED: 8})
        away2 = os.path.join(_tmpdir("t89i_away2"), "job")
        shutil.copytree(os.path.join(good.folder, "results", "nodes"),
                        os.path.join(away2, "results", "nodes"))
        assert {q["line"] for q in R.load_folder(fresh, away2)["refused"]} == \
            {"computed on other windows"}


# ------------------------------------------------------------------ T89j
def test_t89j_cost():
    prj = clone("t89j")
    PO.run(prj, WELL, "node", SHORT)
    p60 = dict(SHORT, **{PO.K_GRID: 60})
    PO.expected_cost(prj, WELL, "cond", p60)            # the digests' memo is written once
    before = snapshot(prj.folder)
    PO._TIMED.clear()
    c = PO.expected_cost(prj, WELL, "cond", p60)
    n = PO.expected_cost(prj, WELL, "node", SHORT)
    assert snapshot(prj.folder) == before, "expected_cost wrote"
    assert set(c) == {"seconds", "parts", "seconds_per_part", "basis", "note"}
    assert c["basis"]["n_used"] == 4 and c["basis"]["p"] == 10
    assert c["basis"]["points_per_call"] == 3600 and \
        c["basis"]["calls"] == math.ceil(CO.evaluations(10, 60) / 3600)
    assert n["basis"]["calls"] == 1 and n["basis"]["points_per_call"] == 20 and n["seconds"] > 0
    d, na = PS.NodeDensity(PO._models(ctx().b), PO.read(prj, WELL, "node")["arrays"]["z"]), \
        PO.read(prj, WELL, "node")
    t0 = time.monotonic()                               # 9 of the 45 pairs, to keep it short
    CO.distributions(d, na["arrays"]["best_u"], 60, subset=[0, 1, 2, 3])
    took = time.monotonic() - t0
    pred = c["seconds"] * CO.evaluations(4, 60) / CO.evaluations(10, 60)
    print("[T89j] cond, 4 axes at G = 60: %.1f s predicted, %.1f s measured" % (pred, took))
    assert pred / COST_FACTOR <= took <= pred * COST_FACTOR, (pred, took)
    assert PO.expected_cost(prj, A1, "draws")["seconds"] is None
    assert PO.expected_cost(prj, A1, "gate")["note"] == "not estimated"
    with cheap():
        PO._TIMED.clear()
        _node(prj)
        lon = dict(SHORT, **{PO.K_WARMUP: 100, PO.K_KEEP: 200})
        c = PO.expected_cost(prj, WELL, "sample", lon)
        assert c["parts"] == 3 and abs(c["seconds_per_part"] * 3 - c["seconds"]) < 1e-9
        assert c["note"] == PO.NOTE_SAMPLE and c["basis"]["points_per_call"] == 2
        assert abs(c["basis"]["calls"] - 3 * PS.sampler_calls(10, 100, 200)) <= 1
        n = [0]

        def cancel():
            n[0] += 1
            return n[0] > c["basis"]["calls"] / 2
        refused(lambda: PO.run(prj, WELL, "sample", lon, cancel=cancel), "Cancelled")
        half = PO.expected_cost(prj, WELL, "sample", lon)
        assert half["parts"] == 2 and 0.35 < half["seconds"] / c["seconds"] < 0.75
        PO.run(prj, WELL, "sample", lon)
        s = PO.read(prj, WELL, "sample")["summary"]
        # the density counts its evaluations: 2 chains x 4 windows a call, the points outside the
        # box not counted
        assert s["evaluations"] <= 8 * s["calls"] + 8 * 3 * 100
        rel = c["basis"]["calls"] / s["calls"] - 1
        print("[T89j] sample: %d calls predicted, %d counted (%.1f %%); %.2f s predicted, %.2f s "
              "measured (stand-in density)" % (c["basis"]["calls"], s["calls"], 100 * rel,
                                               c["seconds"], s["elapsed_s"]))
        assert abs(rel) <= CALLS_TOL
        assert PO.expected_cost(prj, WELL, "sample", lon)["seconds"] == 0.0
        cc = PO.expected_cost(prj, WELL, "ccorr", lon)
        assert cc["parts"] == 5 and cc["basis"]["calls"] == 5 * 45
        prj.set_route("hpc")
        assert PO.NOTE_HPC in PO.expected_cost(prj, WELL, "ccorr", lon)["note"]
        one = "node:window:%s:0:0" % A1
        _node(prj, one)
        assert PO.expected_cost(prj, one, "sample", SHORT)["seconds"] is None


# ------------------------------------------------------------------ T89k
def test_t89k_refusals():
    c = ctx()
    prj = clone("t89k")
    outside = snapshot(c.top, skip=c.prj.folder)

    def run(subject, step, **over):
        return lambda: PO.run(prj, subject, step, over.get("p"))
    refused(run(A1, "windows", p={PO.K_START: 12, PO.K_END: 5}), "The span ends before it starts",
            "end 5 s, start 12 s")
    w = PO.read(prj, A1, "windows")["summary"]["window_s"]
    exc = refused(run(A1, "windows", p={PO.K_START: 1, PO.K_END: 2}),
                  "No whole window in the span", "a window is %g s long" % w)
    assert exc.key == PO.K_START and exc.values["window_s"] == w and exc.values["end_s"] == 2
    T = PO.read(prj, A1, "windows")["summary"]["T_rec"]
    for start, end in ((T, 1000), (T + 5, 1000), (T, None)):
        refused(run(A1, "windows", p={PO.K_START: start, PO.K_END: end}),
                "The span starts after the recording's end",
                "start %g s, the recording lasts %g s" % (start, T))
    refused(run(A1, "windows", p={PO.K_START: T - 1, PO.K_END: 1000}), "No whole window in the "
            "span", "a window is %g s long, the recording lasts %g s" % (w, T))
    refused(run("b/none", "windows"), "Unknown recording",
            "b/none is not a recording of the project")
    refused(run("node:well:b/none", "node"), "The node",
            "Node: b/none is not a recording of this project")
    refused(run(A1, "nope"), "Unknown step", "nope is not a step of Posteriors")
    refused(run(A1, "sample"), "Draws of the node", "a step of a node, not of " + A1)
    refused(run(WELL, "draws"), "Posterior draws", "a step of a recording, not of " + WELL)
    refused(lambda: PO.run(prj, A1, "windows", route="moon"), "Unknown route")
    ppc = "not available yet on either route"
    refused(run(A1, "ppc"), "Posterior predictive check", ppc)
    refused(lambda: PO.job_plan(prj, A1, "ppc"), "Posterior predictive check", ppc)
    refused(run(A1, "local"), "No held-out simulations",
            "load the evaluation's arrays in Network diagnostics first")
    refused(run(WELL, "sample"), "Draws of the node", "Posteriors, Node: not run")
    refused(run(WELL, "ccorr"), "Conditional correlations", "Posteriors, Draws of the node: not "
            "run")
    refused(lambda: PO.run_part(prj, WELL, "cond", 0, 1), "Parts", "cond has no parts")
    refused(lambda: PO.expected_cost(prj, A1, "nope"), "Unknown step")
    refused(lambda: PO.state(prj, A1, "node"), "Unknown step", "node is not a step of a recording")
    PO.run(prj, A1, "windows", {PO.K_START: 0.1})
    exc = refused(run(A1, "gate"), "Misspecification check")
    assert exc.line.startswith("Posteriors, Windows of the span: stale (inference.span.start_s")
    refused(run(WELL, "node"), "Node", A1 + ": Posterior draws stale")
    PO.run(prj, A1, "windows")
    refused(run(WELL, "node"), "Node", A1 + ": Posterior draws stale")
    PO.run(prj, A1, "draws")
    with cheap():
        _node(prj)
        PO.run(prj, WELL, "sample", SHORT)
        refused(run(WELL, "ccorr", p=dict(SHORT, **{PO.K_N: 301})), "More conditioning draws than "
                "draws", "301 conditioning draws of 300")
        refused(run(WELL, "cond", p=dict(SHORT, **{PO.K_POINT: "draw", PO.K_DRAW: 300})),
                "Configuration")
        at299 = dict(SHORT, **{PO.K_POINT: "draw", PO.K_DRAW: 299})
        PO.run(prj, WELL, "cond", at299)
        r = PO.read(prj, WELL, "cond")
        u = PO.read(prj, WELL, "sample")["arrays"]["u"][299]
        assert np.array_equal(r["arrays"]["u_star"], u.astype(np.float64))
        assert set(r["needs"]) == {"posteriors:node", "posteriors:sample"}
        refused(lambda: PO.run(prj, WELL, "cond", SHORT, cancel=lambda: True), "Cancelled",
                "Conditional distributions: cancelled")
        # SD 0.01 in u over the 4 windows; the grid's step is a 15th of the candidates' range
        with mock.patch.object(Cheap, "SD", 0.02):
            q = PO.run(prj, WELL, "cond", SHORT)["summary"]
        assert q["n_unresolved"] == q["n_pairs"] == 45
        assert q["grid_exceeds"] or 16 < q["grid_needed"] <= 200, q
        found = PO.problems(prj, WELL, dict(SHORT, **{PO.K_N: 301}))
        assert {"The draws cannot be used yet", "More conditioning draws than draws"} <= \
            {q["name"] for q in found}
        assert "The grid is too coarse" in {q["name"] for q in found}, found
        by = {p["name"]: p.get("values") for p in found}
        assert by["The grid is too coarse"] == {"grid": q["G"], "grid_needed": q["grid_needed"]}
        assert by["More conditioning draws than draws"] == {"N": 301, "S": 300}, by
        assert q["narrow_min"] == PO.CO.NARROW_MIN
    found = PO.problems(prj, A1)
    assert [q["severity"] for q in found].count("report") == len(found) - 1 == \
        len(PO.read(prj, A1, "windows")["summary"]["extraction_differs"])
    assert (found[-1]["name"], found[-1]["severity"]) == (PO.NAME_NO_LOCAL, "advise")
    assert [q["name"] for q in PO.problems(prj, A1, {PO.K_START: 9, PO.K_END: 3})] == \
        ["The span ends before it starts"]
    # another span: the model
    man = dict(c.b.manifest, extraction=None)
    fake = types.SimpleNamespace(manifest=man, path=c.model)
    with mock.patch.object(PO, "_bundle", lambda project: fake):
        refused(run(A1, "windows"), "The model takes no recording", "the bundle has no extraction")
    prj.set_model(os.path.join(c.top, "absent.sbibundle"))
    refused(run(A1, "windows"), "No model", "the project has no model file")
    assert PO.state(prj, A1, "windows")["reasons"] == ["model: the model file changed"]
    assert [q["name"] for q in PO.problems(prj, A1)] == ["No model"]
    assert [q["id"] for q in PO.steps() if q["route"] == "hpc"] == ["ppc"]
    assert snapshot(c.top, skip=c.prj.folder) == outside, "written outside the project"


# ------------------------------------------------------------------ T89l
def test_t89l_local():
    from sbitool import diagnostics as D
    c = ctx()
    prj = clone("t89l")

    def lacks(params=None):                         # what `problems` says of it before a run
        q = [v for v in PO.problems(prj, A1, params) if v["name"] == PO.NAME_NO_LOCAL]
        assert all(v["severity"] == "advise" and v["step"] == "local" for v in q) and len(q) < 2
        assert not [v for v in PO.problems(prj, WELL, params) if v["name"] == PO.NAME_NO_LOCAL]
        return q[0]["line"] if q else None
    held = next(s.name for s in D.STEPS if s.id == "heldout")
    assert lacks() == "Network diagnostics, %s: not run" % held
    T41 = c.T45._t41()
    ev = os.path.join(T41._ctx()["out_root"], "samples")
    rec = D.load_evaluation(prj, ev)
    n_post = rec["summary"]["n_post"]
    TC.set_value(prj, D.K_DRAWS, n_post, context={"heldout_arrays": {"n_post": n_post}})
    refused(lambda: PO.run(prj, A1, "local"), "Local calibration",
            "Network diagnostics, Expected coverage: not run")
    assert lacks() == "Network diagnostics, Expected coverage: not run"
    D.run(prj, None, "coverage")
    assert lacks() is None
    r = PO.run(prj, A1, "local", {PO.K_LOCAL_K: 10})
    ref = D.local_calibration(prj, PO.read(prj, A1, "draws")["arrays"]["z"], 10, 0.95)
    a = PO.read(prj, A1, "local")["arrays"]
    assert set(a) == {"alpha_grid", "curves", "lo", "hi", "p_value", "inside"}
    assert all(np.array_equal(a[k], ref[k]) for k in a) and a["curves"].shape == (c.n, 11)
    assert r["summary"]["experimental"] is True and r["summary"]["N"] == ref["N"]
    assert set(r["needs"]) == {"posteriors:draws", "diagnostics:coverage"}
    p = {PO.K_LOCAL_K: 10}
    assert PO.state(prj, A1, "local", p)["state"] == "done"
    D.load_evaluation(prj, ev)                      # loaded again: other timing, another record
    assert PO.state(prj, A1, "local", p)["state"] == "stale"
    assert PO.state(prj, A1, "draws", p)["state"] == "done"
    assert lacks().startswith("Network diagnostics, Expected coverage: out of date (")
    refused(lambda: PO.run(prj, A1, "local", p), "Local calibration")


# ------------------------------------------------------------------ T89m
def test_t89m_structure():
    prj = clone("t89m")
    c = ctx()
    with cheap():
        _node(prj)
        PO.run(prj, WELL, "sample", SHORT)
        PO.run(prj, WELL, "structure", SHORT)
        PO.run(prj, WELL, "cond", SHORT)
        n, s, t, d = (PO.read(prj, WELL, k) for k in ("node", "sample", "structure", "cond"))
        U = s["arrays"]["u"].astype(np.float64)
        a, bounds = t["arrays"], c.b.manifest["parameters"]["bounds"]
        for k, v in PS.quantiles(U).items():
            assert bits(a[k], v), k
        assert bits(a["counts"], PS.marginals(U, 10)["counts"]) and bits(a["lim"], PS.limits(U))
        assert bits(a["pair_hist"], PS.pair_hists(U, PS.limits(U)))
        co = PS.correlation(U, s["arrays"]["ess"])
        assert bits(a["r"], co["r"]) and bits(a["r_se"], co["se"])
        st = PS.stiff_sloppy(U, bounds)
        assert bits(a["lambda"], st["lambda"]) and bits(a["V"], st["V"])
        assert a["order_angular"].tolist() == PS.order_angular(co["r"]).tolist()
        pooled = PO.read(prj, A1, "draws")["arrays"]["draws"].reshape(-1, 10).astype(np.float64)
        assert np.array_equal(a["mix_q50"], np.quantile(pooled, 0.5, axis=0))
        assert a["mix_counts"].sum() == pooled.size
        q = t["summary"]
        assert q["stiff_note"] == PS.STIFF_NOTE and q["mixed"] is s["summary"]["mixed"]
        assert (q["level"], q["name"], q["n_used"]) == ("well", A1, 4)
        dens = Cheap(None, n["arrays"]["z"])
        dens.offset = n["summary"]["J_best"]
        lim = PS.limits(n["arrays"]["cand_u"])          # at the best vector: the candidates' range
        assert bits(d["arrays"]["limits"], lim) and d["summary"]["limits_from"] == "candidates"
        assert d["summary"]["draws_sha256"] is None and set(d["needs"]) == {"posteriors:node"}
        ref = CO.distributions(dens, n["arrays"]["best_u"], 16, lo=lim[:, 0], hi=lim[:, 1])
        for k in ("grid", "one", "two", "narrow_one", "narrow_two"):
            assert bits(d["arrays"][k], ref[k]), k
        assert bits(d["arrays"]["u_star"], n["arrays"]["best_u"])
        # Cheap's J at the best vector is the node's J_best
        assert abs(d["summary"]["J_at_point"] - n["summary"]["J_best"]) < 1e-4
        assert d["summary"]["n_unresolved"] == int((ref["narrow_two"] < 0.6).sum())


# ------------------------------------------------------------------ T89r
def _as_before_e3(prj, step):
    """The record of `cond` or `ccorr` written again as before block E3: no grid named in it."""
    r = R.read(prj, "posteriors", _id(prj), step)
    a = {k: v for k, v in r["arrays"].items() if k != "limits"}
    s = {k: v for k, v in r["summary"].items()
         if k not in ("limits_from", "draws_sha256", "grid_exceeds")}
    R.write(prj, "posteriors", _id(prj), step, a, s, r["params"], r["inputs"], r["needs"],
            "local", r["timing"])


def _id(prj):
    return "node:" + N.resolve(prj, WELL)["id"]


def test_t89r_at_a_draw():
    """Block E3: `cond` at its default point, the grid over the draws, the records before it."""
    prj = clone("t89r")
    p = {k: v for k, v in SHORT.items() if k != PO.K_POINT}     # the point: the default
    with cheap():
        _node(prj, p=p)
        PO.run(prj, WELL, "sample", p)
        s = PO.read(prj, WELL, "sample")
        # draws that do not mix: `cond` runs, marked, with the engine's reasons, as `ccorr` does
        why = s["summary"]["reasons"]
        assert s["summary"]["mixed"] is False and len(why) >= 1
        PO.run(prj, WELL, "cond", p)
        PO.run(prj, WELL, "ccorr", p)
        for step in ("cond", "ccorr"):
            q = PO.read(prj, WELL, step)["summary"]
            assert (q["draws_usable"], q["mixed"], q["reasons"]) == (False, False, why), (step, q)

        def advice(q):
            return [v for v in PO.problems(prj, WELL, q) if v["name"] == PO.NAME_POINT]
        v = advice(p)
        assert len(v) == 1 and (v[0]["severity"], v[0]["key"], v[0]["line"]) == \
            ("advise", PO.K_POINT, "; ".join(why)), v
        assert "best candidate" in v[0]["what"] and "may not be typical" in v[0]["what"], v
        assert not [q for q in PO.problems(prj, WELL, p) if q["severity"] == "refuse"]
        assert advice(SHORT) == [], "at the best candidate no draw is needed"
        PO.run(prj, WELL, "cond", SHORT)
        q = PO.read(prj, WELL, "cond")["summary"]
        assert (q["draws_usable"], q["reasons"]) == (None, []), q
        # usable draws: the first of the conditioning draws of `ccorr`, on the grid over the draws
        with usable():
            PO.run(prj, WELL, "sample", p)
        s = PO.read(prj, WELL, "sample")
        U, S = s["arrays"]["u"], s["summary"]["S"]
        lo, hi = U.min(axis=0).astype(np.float64), U.max(axis=0).astype(np.float64)
        hand = np.stack([np.maximum(0, lo - 0.05 * (hi - lo)), np.minimum(1, hi + 0.05 * (hi - lo))],
                        axis=1)
        assert np.allclose(s["arrays"]["limits"], hand, rtol=0, atol=1e-15)
        assert (hand[:, 1] - hand[:, 0]).max() < 0.95, "the draws span the box: nothing is tested"
        PO.run(prj, WELL, "cond", p)
        PO.run(prj, WELL, "ccorr", p)
        c, cc = PO.read(prj, WELL, "cond"), PO.read(prj, WELL, "ccorr")
        assert c["summary"]["draws_usable"] is cc["summary"]["draws_usable"] is True
        assert advice(p) == []
        j = int(CO.condition_indices(S, 5, s["params"][PO.K_SEED])[0])
        assert c["summary"]["draw"] == j == cc["arrays"]["condition"][0] and j != 0
        assert (c["params"][PO.K_POINT], c["params"][PO.K_DRAW]) == ("draw", None)
        assert bits(c["arrays"]["u_star"], U[j].astype(np.float64))
        for q in (c, cc):
            assert bits(q["arrays"]["limits"], s["arrays"]["limits"])
            assert (q["summary"]["limits_from"], q["summary"]["draws_sha256"]) == \
                ("draws", s["outputs"]["npz_sha256"])
        g = c["arrays"]["grid"]
        assert np.allclose(g[:, [0, -1]], np.clip(hand, CO.EPS, 1 - CO.EPS), atol=1e-7)
        # the same conditionals as the averaged matrix' first condition, r recomputed from `two`
        assert bits(c["arrays"]["narrow_two"].astype(np.float32), cc["arrays"]["narrow"][0])
        r = [CO._corr(w.astype(np.float64)) for w in c["arrays"]["two"]]
        assert np.abs(np.array(r) - cc["arrays"]["r"][0]).max() < 1e-5      # float32 densities
        dens = Cheap(None, PO.read(prj, WELL, "node")["arrays"]["z"])
        at = CO.correlations_at(dens, U[j:j + 1].astype(np.float64), 16, lo=hand[:, 0],
                                hi=hand[:, 1])
        assert np.abs(at["r"][0] - cc["arrays"]["r"][0]).max() < 1e-5
        # another N keeps the point; another chosen draw changes the point, not the grid
        PO.run(prj, WELL, "cond", dict(p, **{PO.K_N: 200}))
        assert PO.read(prj, WELL, "cond")["summary"]["draw"] == j
        PO.run(prj, WELL, "cond", dict(p, **{PO.K_DRAW: 0}))
        q = PO.read(prj, WELL, "cond")
        assert q["summary"]["draw"] == 0 and bits(q["arrays"]["limits"], c["arrays"]["limits"])
        # a sample's record without `limits`: the same rule on its draws
        old = {k: v for k, v in s["arrays"].items() if k != "limits"}
        assert bits(PO._draws_limits(old), s["arrays"]["limits"])
        # conditionals written before block E3 with the settings in force: they load, their limits
        # read 0 and 1, and they are out of date for that reason alone
        PO.run(prj, WELL, "cond", p)
        assert {PO.state(prj, WELL, k, p)["state"] for k in ("cond", "ccorr")} == {"done"}
        for step in ("cond", "ccorr"):
            _as_before_e3(prj, step)
            q = PO.read(prj, WELL, step)
            assert q["arrays"]["limits"].tolist() == [[0.0, 1.0]] * 10, step
            assert q["summary"]["limits_from"] == "prior"
            assert PO.state(prj, WELL, step, p) == {"state": "stale", "reasons": [
                "the grid: ran over the range of the prior, now over that of the node's draws"]}
            PO.run(prj, WELL, step, p)
            assert PO.state(prj, WELL, step, p)["state"] == "done"
        # and one with the old defaults, "best" and draw 0: also out of date by its settings
        PO.run(prj, WELL, "cond", dict(p, **{PO.K_POINT: "best", PO.K_DRAW: 0}))
        _as_before_e3(prj, "cond")
        why = PO.state(prj, WELL, "cond", p)["reasons"]
        assert [w.split(":")[0] for w in why] == [PO.K_DRAW, PO.K_POINT, "posteriors",
                                                     "the grid"], why      # it needs `sample` now


def test_t89s_real_node():
    """Block E3 on the real flows, about 5 minutes, only with SBITOOL_REAL_NODES=1: the node of the
    project's 8 windows, and the same node with every window repeated 8 times (J -> 8 J: 64
    windows, an extrapolation, not data). These short chains do not mix, so their draws
    depend on where each chain starts, and that depends on the ORDER of the node's two recordings:
    nodes.py sorts them by the digest of their files, and scipy's savemat writes the time into the
    header of each .mat file of this suite's project. So a run gives one of two results; the counts
    are printed, only their order is asserted."""
    if os.environ.get("SBITOOL_REAL_NODES", "").strip() != "1":
        raise unittest.SkipTest("set SBITOOL_REAL_NODES=1 (about 5 minutes)")
    prj = clone("t89s")
    p = dict(SHORT, **{PO.K_POINT: "draw", PO.K_GRID: 50})
    spec, real = "node:batch:b", PS.NodeDensity

    class Repeated(real):
        def log_joint(self, U):
            return 8 * real.log_joint(self, U)
    for density, windows in ((real, 8), (Repeated, 64)):
        with mock.patch.object(PS, "NodeDensity", density):
            for step in ("node", "sample", "cond"):
                PO.run(prj, spec, step, p)
            n, s, c = (PO.read(prj, spec, k) for k in ("node", "sample", "cond"))
            d = density(PO._models(ctx().b), n["arrays"]["z"])
            d.offset = n["summary"]["J_best"]
            before = CO.distributions(d, c["arrays"]["u_star"], 50)     # over the prior's range
        q, J = c["summary"], s["arrays"]["log_joint"]
        was = int((~CO.resolved(before["narrow_two"])).sum())
        print("[T89s] %d windows, G = 50, at draw %d: %d of %d pairs unresolved over the draws' "
              "range, %d over the prior's; J there %.1f nats, at the best vector %.1f, median draw "
              "%.1f; the draws usable: %s" % (windows, q["draw"], q["n_unresolved"], q["n_pairs"],
                                              was, q["J_at_point"], n["summary"]["J_best"],
                                              np.median(J), q["draws_usable"]))
        assert q["n_pairs"] == 45 and abs(q["J_at_point"] - J[q["draw"]]) < TOL_J * windows
        assert bits(c["arrays"]["limits"], PS.limits(s["arrays"]["u"]))
        assert q["draws_usable"] is s["summary"]["mixed"]
        assert q["n_unresolved"] == 0 if windows == 8 else q["n_unresolved"] < was, (q, was)


# ------------------------------------------------------------------ T89u
class Narrow(Cheap):
    """Cheap with fixed centres: J(u) = sum_i -|u - mu_i|^2 / (2 SD^2) over n_used windows. In the
    box's interior its posterior is N(mean of mu_i, SD^2 / n_used I): every conditional's standard
    deviation is SD / sqrt(n_used) exactly, 0.01 for the well's 4 windows."""
    SD = 0.02

    def __init__(self, models, Z, max_pairs=PS.MAX_PAIRS):
        Cheap.__init__(self, models, Z, max_pairs)
        self.mu = 0.5 + 0.1 * np.random.default_rng(5).uniform(-1, 1, size=self.mu.shape)


def test_t89u_narrow_node():
    """Block E3's claim where the truth is known and the draws mix: a node whose conditionals are
    0.49 steps of the grid over the prior's range (G = 50, a step of 1 / 49) has none of its 45
    pairs resolved there, and all of them on the grid over its own draws."""
    prj = clone("t89u")
    p = dict(SHORT, **{PO.K_POINT: "draw", PO.K_GRID: 50, PO.K_WARMUP: 100, PO.K_KEEP: 400})
    sd = Narrow.SD / 2                                              # 4 windows
    with cheap(), mock.patch.object(PS, "NodeDensity", Narrow):
        for step in ("node", "sample", "cond", "ccorr"):
            PO.run(prj, WELL, step, p)
        n, s, c, cc = (PO.read(prj, WELL, k) for k in ("node", "sample", "cond", "ccorr"))
        assert s["summary"]["mixed"] is True, s["summary"]["reasons"]
        assert c["summary"]["draws_usable"] is cc["summary"]["draws_usable"] is True
        lim, u = c["arrays"]["limits"], c["arrays"]["u_star"]
        dens = Narrow(None, n["arrays"]["z"])
        before = CO.distributions(dens, u, 50)
    new, was = c["arrays"]["narrow_two"], before["narrow_two"]
    print("[T89u] SD 0.01, G = 50: widths %.3f to %.3f steps over the prior's range, %.2f to %.2f "
          "over the draws'" % (was.min(), was.max(), new.min(), new.max()))
    assert int((~CO.resolved(was)).sum()) == 45 and int((~CO.resolved(new)).sum()) == 0
    assert (c["summary"]["n_unresolved"], c["summary"]["n_pairs"]) == (0, 45)
    assert cc["summary"]["unresolved_share"] == 0
    # the counts have room: no width near NARROW_MIN = 0.6 steps
    assert was.max() < 0.55 and new.min() > 3
    # and the new grid's widths are the truth, in u: a grid that ends 2.5 SD from the centre on both
    # sides cuts 5 % of the SD, one that ends at 2.8 SD (the range of 2400 draws goes beyond) 2 %
    one = c["arrays"]["narrow_one"] * (lim[:, 1] - lim[:, 0]) / 49
    assert np.abs(one / sd - 1).max() < 0.04, one / sd
    mean = dens.mu.mean(axis=0)
    assert np.abs(s["arrays"]["u"].mean(axis=0) - mean).max() < 5 * sd / math.sqrt(400)


def test_t89t_sentences():
    """Block E3, items 3 and 4: the grid's problem, the settings' numbers, a call's time."""
    prj = clone("t89t")

    def coarse():
        return [q for q in PO.problems(prj, WELL, SHORT) if q["name"] == "The grid is too coarse"]
    with cheap():
        _node(prj)
        PO.run(prj, WELL, "cond", SHORT)
        rec = R.read(prj, "posteriors", _id(prj), "cond")
        for more, word, need in (
                (dict(grid_needed=None, grid_exceeds=True),
                 "more than the largest grid (200 points) is needed", None),
                (dict(grid_needed=90, grid_exceeds=False), "at least about 90 points", 90),
                (dict(grid_needed=6950725066), "more than the largest grid (200 points)", None),
                (dict(grid_needed=None, grid_exceeds=False), "steps there.", None)):
            s = {k: v for k, v in rec["summary"].items() if k != "grid_exceeds"}
            R.write(prj, "posteriors", _id(prj), "cond", rec["arrays"],
                    dict(s, n_unresolved=3, **more), rec["params"], rec["inputs"], rec["needs"],
                    "local", rec["timing"])
            q = coarse()
            assert len(q) == 1 and word in q[0]["what"] and "69507" not in str(q), q
            assert q[0]["values"] == {"grid": 16, "grid_needed": need}, q
    # one conditional that asks for more than the largest grid decides; else the largest number
    n = np.array([0.3, 1e-3, 0.9])
    assert PO._grid_needed(n, None, 50) == {"grid_needed": None, "grid_exceeds": True}
    assert PO._grid_needed(n[[0, 2]], None, 50) == {"grid_needed": 99, "grid_exceeds": False}
    assert PO._grid_needed(n[2:], None, 50) == {"grid_needed": None, "grid_exceeds": False}
    with mock.patch.object(PO, "_extraction_differs", lambda cfg, man: [
            {"key": "a.b", "project": 0.1 + 0.2, "bundle": None},
            {"key": "a.c", "project": 128, "bundle": "median"}]):
        lines = [q["line"] for q in PO.problems(prj, A1) if q["severity"] == "report"]
    assert lines == ["a.b: 0.3 here, None in the model", "a.c: 128 here, median in the model"], lines
    # the time of a call: the least of three of this process's CPU time, per thread; a machine
    # that waits (a sleep: elapsed time, no CPU time) does not enter
    import torch
    clock, took = [0.0], [9.0, 4.0, 2.0, 7.0]       # CPU seconds: the untimed call, then three

    class Slow(object):
        def __init__(self, models, Z):
            self.left = list(took)

        def log_joint(self, U):
            clock[0] += self.left.pop(0)
            time.sleep(0.02)
    fake = types.SimpleNamespace(process_time=lambda: clock[0])
    z = np.zeros((2, 4, 3), dtype=np.float32)
    with mock.patch.object(PS, "NodeDensity", Slow), mock.patch.object(PO, "time", fake), \
            mock.patch.object(PO, "_models", lambda b: []), mock.patch.dict(PO._TIMED, clear=True), \
            mock.patch.object(torch, "get_num_threads", lambda: 4):
        sec, _when, threads = PO._seconds_per_call(None, "x", z, np.zeros((2, 10)), 2)
    assert (sec, threads) == (2.0 / 4, 4), (sec, threads)


# ------------------------------------------------------------------ T89n
_COARSE = r'''
import sys
repo, coarse, model, npz, out, K = sys.argv[1:7]
sys.path.insert(0, repo)
import numpy as np
from sbitool import bundle, model as MM
models = MM.load(bundle.read(model))
sys.path.insert(0, coarse + "/hpc/pipeline/projects/linddup/first_look")
import look_hier as H
import look_hier_terms as HT
import look_common
assert look_common.__file__.startswith(coarse) and HT.ev_sample.__file__.startswith(coarse), \
    HT.ev_sample.__file__
f = np.load(npz)
win, draw, rank = HT.candidates(f["logq"], int(K))
u = f["draws"][win, draw]
T = HT.terms(models, f["x"], u, 16)
n = len(f["x"])
J, n_i = H.node_scores(T, win, np.ones(n, bool), np.zeros(n, int), 0)
i = H.select(J, win, rank)
np.savez(out, J=J, i=i, u=u[i], win=win, draw=draw, n=n_i)
'''


def test_t89n_coarse():
    coarse = os.environ.get("SCI_COARSE", "").strip()
    if not os.path.isdir(os.path.join(coarse, "hpc", "pipeline", "projects", "linddup",
                                      "first_look")):
        raise unittest.SkipTest("set SCI_COARSE to a checkout of the branch sci/coarse")
    c = ctx()
    prj, spec, K = clone("t89n"), "node:batch:b", 5
    PO.run(prj, spec, "node", {PO.K_FLAGGED: False, PO.K_CANDIDATES: K})
    r = PO.read(prj, spec, "node")
    rows = [(r["summary"]["subjects"][s], i) for s, i in zip(r["arrays"]["used_subject"],
                                                             r["arrays"]["used_row"])]
    top = _tmpdir("t89n_io")
    npz, out, script = (os.path.join(top, f) for f in ("in.npz", "out.npz", "node.py"))

    def of(step, name):
        return np.stack([PO.read(prj, s, step)["arrays"][name][i] for s, i in rows])
    np.savez(npz, x=of("windows", "x"), draws=of("draws", "draws"), logq=of("draws", "logq_draws"))
    with open(script, "w") as fh:
        fh.write(_COARSE)
    q = subprocess.run([sys.executable, script, _REPO, os.path.abspath(coarse), c.model, npz, out,
                        str(K)], capture_output=True, text=True)
    assert q.returncode == 0, q.stderr[-3000:]
    with np.load(out) as f:
        a = r["arrays"]
        assert int(f["n"]) == len(rows) == 8
        assert np.array_equal(f["win"], a["cand_window"]) and np.array_equal(f["draw"],
                                                                            a["cand_draw"])
        d = np.abs(f["J"] - a["cand_J"]).max()
        print("[T89n] %d candidates over %d windows: largest |J_n difference| %.2g nats; best "
              "candidate %d and %d" % (len(f["J"]), len(rows), d, int(f["i"]),
                                       r["summary"]["best_index"]))
        assert int(f["i"]) == r["summary"]["best_index"] and d <= TOL_J
        assert np.array_equal(f["u"], a["best_u"].astype(np.float32))


# ------------------------------------------------------------------ TE2
class three(object):
    """The bundle's extraction with 3 subregions of 2 electrodes instead of its 2 of 4, for the
    engine and for the session (which reads the bundle itself): a recording from which one, two or
    all subregions can be removed. The step `windows` runs no network, so nothing else reads it."""

    def __enter__(self):
        from sbitool import session
        c = ctx()
        self.ext = ext = dict(c.b.manifest["extraction"], n_subsets=3, electrodes_per_subset=2,
                                   gaussian_window_s=0.2)      # 0.3 is beyond Processing's range

        class Session(session.Session):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                self._extraction = ext
        self.Session = Session
        fake = types.SimpleNamespace(manifest=dict(c.b.manifest, extraction=ext), path=c.model)
        self.all = [mock.patch.object(session, "Session", Session),
                    mock.patch.object(PO, "_bundle", lambda project: fake)]
        for m in self.all:
            m.start()
        return self

    def __exit__(self, *_a):
        for m in reversed(self.all):
            m.stop()


def _windows(prj, subject=A1, **over):
    PO.run(prj, subject, "windows", {getattr(PO, k): v for k, v in over.items()})
    r = PO.read(prj, subject, "windows")
    return r, r["arrays"], r["summary"]


OLD_FIELDS = ("rec", "n", "n_sub", "per_subregion", "T_rec", "window_s", "fs_ifr_hz", "W", "span_s",
              "span_clipped", "excluded", "excluded_absent", "extraction_differs")


def test_te2_regions():
    from sbitool import processing
    from sbitool import windows as WIN
    from sbitool.embeddings import model_values
    c, prj, w = ctx(), clone("te2"), None
    with three() as t:
        r0, a0, q0 = _windows(prj)
        # nothing listed: the record of before the block, from the session and windows.cut alone
        s = t.Session(c.model, os.path.join(c.data, "A1"), "ptrain", c.options)
        subs, tr, w = s.subregions(), s.traces(), q0["window_s"]
        x, ids = WIN.cut(tr["x"], q0["W"], tr["fs_ifr_hz"])
        assert set(a0) == {"x", "trace"} | set(ids)
        assert bits(a0["x"], x) and bits(a0["trace"], tr["x"]) and all(bits(a0[k], ids[k])
                                                                       for k in ids)
        T_rec = s.describe()["recording"]["duration_s"]
        old = {"rec": A1, "n": 6, "n_sub": 3, "per_subregion": [2, 2, 2], "T_rec": T_rec,
               "window_s": s.describe()["window_s"], "fs_ifr_hz": tr["fs_ifr_hz"],
               "W": c.b.manifest["W"], "span_s": [0.0, T_rec], "span_clipped": False,
               "excluded": [], "excluded_absent": []}
        assert {k: q0[k] for k in old} == old and set(OLD_FIELDS) <= set(q0)
        assert [{k: v[k] for k in ("index", "center", "members")} for v in q0["subregions"]] == \
            [{k: v[k] for k in ("index", "center", "members")} for v in subs]
        assert [(v["state"], v["n_windows"]) for v in q0["subregions"]] == [("fed", 2)] * 3
        assert q0["n_span"] == 6 and all(q0[k] == [] for k in (
            "discarded", "discarded_absent", "left_out", "left_out_absent"))
        same(r0, _windows(prj, K_LEFT_OUT={}, K_DISCARDED={}, K_EXCLUDED_HERE={})[0])
        cen = [v["center"] for v in subs]
        none, = [e for e in range(1, 10) if e not in {m for v in subs for m in v["members"]}][:1]

        def check(a, q, gone, states, D=(), L=()):
            """The windows are the old ones without those of the subregions `gone`."""
            keep = ~np.isin(a0["subregion"], gone)
            assert all(bits(a[k], a0[k][keep]) for k in ("x", "subregion", "window_idx",
                                                         "t_start_s")), (gone, q)
            assert set(a["subregion"].tolist()) == set(range(3)) - set(gone)
            assert bits(a["trace"], a0["trace"]), "the traces are the whole partition's"
            n = [0 if j in gone else 2 for j in range(3)]
            assert (q["n"], q["n_span"], q["n_sub"], q["per_subregion"]) == (sum(n), 6, 3, n), q
            assert [v["n_windows"] for v in q["subregions"]] == n
            assert [v["state"] for v in q["subregions"]] == states, q["subregions"]
            assert [(v["index"], v["center"], v["members"]) for v in q["subregions"]] == \
                [(v["index"], v["center"], v["members"]) for v in q0["subregions"]]
            assert (q["discarded"], q["left_out"]) == (sorted(D), sorted(L)), q
            assert q["partition_of"] == q0["partition_of"]
            assert {k: q[k] for k in OLD_FIELDS if k not in ("n", "per_subregion")} == \
                {k: q0[k] for k in OLD_FIELDS if k not in ("n", "per_subregion")}
        F, LO, DI = "fed", "left_out", "discarded"
        for j in range(3):
            st = [F] * 3
            st[j] = LO
            r, a, q = _windows(prj, K_LEFT_OUT={A1: [cen[j]], A2: [cen[0], cen[1], cen[2]]})
            check(a, q, [j], st, L=[cen[j]])
            assert r["params"][PO.K_LEFT_OUT] == [cen[j]], "its own recording's list only"
            st[j] = DI
            r, a, q = _windows(prj, K_DISCARDED={A1: [cen[j]]})
            check(a, q, [j], st, D=[cen[j]])
        _r, a, q = _windows(prj, K_DISCARDED={A1: [cen[0]]}, K_LEFT_OUT={A1: [cen[2]]})
        check(a, q, [0, 2], [DI, F, LO], [cen[0]], [cen[2]])
        _r, a, q = _windows(prj, K_DISCARDED={A1: [cen[1]]}, K_LEFT_OUT={A1: [cen[1], cen[2]]})
        check(a, q, [1, 2], [F, DI, LO], [cen[1]], [cen[1], cen[2]])
        # with a span: n_span counts what is whole in it before the removal
        _r, a, q = _windows(prj, K_START=w, K_LEFT_OUT={A1: [cen[0]]})
        assert (q["n"], q["n_span"], q["per_subregion"]) == (2, 3, [0, 1, 1])
        assert a["window_idx"].tolist() == [1, 1] and a["subregion"].tolist() == [1, 2]
        # a listed id that is the centre of no subregion: advice, by list; nothing is removed for it
        TC.set_value(prj, PO.K_DISCARDED, {A1: [none]})
        TC.set_value(prj, PO.K_LEFT_OUT, {A1: [cen[1], none, 77]})
        _r, a, q = _windows(prj)
        check(a, q, [1], [F, LO, F], [], [cen[1]])
        assert (q["discarded_absent"], q["left_out_absent"]) == ([none], [none, 77])

        def advice(params=None):
            return [(p["name"], p["line"], p["key"], p["severity"]) for p in
                    PO.problems(prj, A1, params) if "no longer exists" in p["name"]]
        told = [("A discarded subregion no longer exists", "no subregion has the centre %d" % none,
                 PO.K_DISCARDED, "advise"), ("A subregion left out no longer exists",
                 "no subregion has the centre %d, 77" % none, PO.K_LEFT_OUT, "advise")]
        assert advice() == told, advice()
        assert "Remove it from the list" in [p for p in PO.problems(prj, A1)
                                             if p["key"] == PO.K_LEFT_OUT][0]["what"]
        assert advice({PO.K_LEFT_OUT: {A1: [cen[1]]}}) == [], "of a record that is out of date"
        _windows(prj, K_LEFT_OUT={A1: [none]})
        assert advice({PO.K_LEFT_OUT: {A1: [none]}})[0] == told[0]
        TC.set_value(prj, PO.K_DISCARDED, {})
        TC.set_value(prj, PO.K_LEFT_OUT, {})
        # nothing left: refused before a trace is computed, the key that of the last list
        for D, L, key, line in (
                (cen, [], PO.K_DISCARDED, "all 3 subregions are discarded"),
                (cen, cen, PO.K_DISCARDED, "all 3 subregions are discarded"),
                ([], cen, PO.K_LEFT_OUT, "all 3 subregions are left out"),
                (cen[:1], cen[1:], PO.K_LEFT_OUT, "all 3 subregions are discarded or left out")):
            with mock.patch.object(t.Session, "traces", lambda self: 1 / 0):
                exc = refused(lambda: _windows(prj, K_DISCARDED={A1: D}, K_LEFT_OUT={A1: L}),
                              "No subregion is left", line)
            assert exc.key == key and exc.values == {"subregions": 3}, (exc.key, exc.values)
        # E_r: the recording's own list too; the partition is then Processing's for that recording
        own = {PO.K_EXCLUDED: [none, 77], PO.K_EXCLUDED_HERE: {A1: [cen[0]], A2: [cen[1]]}}
        r, a, q = _windows(prj, K_EXCLUDED=own[PO.K_EXCLUDED],
                           K_EXCLUDED_HERE=own[PO.K_EXCLUDED_HERE])
        assert (q["excluded"], q["excluded_absent"]) == (sorted([none, cen[0]]), [77])
        assert q["partition_of"] != q0["partition_of"] and r["params"][PO.K_EXCLUDED_HERE] == \
            [cen[0]]
        same_as = dict(own, **model_values({"extraction": t.ext, "W": q["W"]}))
        for step in ("filt", "ref", "det", "win"):
            processing.run(prj, A1, step, same_as)
        p = processing.read(prj, A1, "win")["arrays"]
        got = [v["center"] for v in q["subregions"]]
        assert p["sub_center"].tolist() == got != cen, (got, cen)
        assert p["sub_members"].tolist() == [v["members"] for v in q["subregions"]]
        assert bits(p["traces"], a["trace"])
        exc = refused(lambda: _windows(prj, K_EXCLUDED_HERE={A1: [99]}), PO.NAME_RECORDING)
        assert "99" in exc.line
    print("[TE2] centres %s: each left out, then discarded, then two at once: the other "
          "subregions' windows bit for bit under their old index; %s with %d excluded, as in "
          "Processing" % (cen, got, cen[0]))


def _as_before_e2(prj, subject):
    """The record `windows` written again as before block E2: none of the three lists per
    recording among its parameters, none of the summary's new fields."""
    r = R.read(prj, "posteriors", subject, "windows")
    params = {k: v for k, v in r["params"].items()
              if k not in (PO.K_EXCLUDED_HERE, PO.K_DISCARDED, PO.K_LEFT_OUT)}
    s = {k: r["summary"][k] for k in OLD_FIELDS}
    s["subregions"] = [{k: q[k] for k in ("index", "center", "members")}
                       for q in r["summary"]["subregions"]]
    assert set(params) == {PO.K_START, PO.K_END, PO.K_EXCLUDED}
    R.write(prj, "posteriors", subject, "windows", r["arrays"], s, params, r["inputs"],
            r["needs"], "local", r["timing"])


def test_te2_states():
    prj = clone("te2s")

    def st(subject):
        return [PO.states(prj, subject, {PO.K_BINS: 10})[k]["state"] for k in
                ("windows", "draws", "gate", "summaries")]
    done, stale = ["done"] * 4, ["stale"] * 4
    for k in (PO.K_EXCLUDED_HERE, PO.K_DISCARDED, PO.K_LEFT_OUT):
        TC.set_value(prj, k, {A1: [6]})
        assert (st(A1), st(A2)) == (stale, done), (k, st(A1), st(A2))
        TC.set_value(prj, k, {A1: [6], A2: [2]})
        assert (st(A1), st(A2)) == (stale, stale), k
        TC.set_value(prj, k, {})
        assert (st(A1), st(A2)) == (done, done), k
    # a project of before the block: its record is done, no advice, and what follows runs on it
    _as_before_e2(prj, A1)
    assert PO.state(prj, A1, "windows")["state"] == "done"
    for step in ("draws", "gate", "summaries"):
        PO.run(prj, A1, step, {PO.K_BINS: 10})
        same(PO.read(prj, A1, step), dict(PO.read(ctx().prj, A1, step),
                                          needs=PO.read(prj, A1, step)["needs"]))
    assert st(A1) == done
    assert not [p for p in PO.problems(prj, A1) if "no longer exists" in p["name"]]
    TC.set_value(prj, PO.K_LEFT_OUT, {A2: [2]})
    assert st(A1) == done
    TC.set_value(prj, PO.K_LEFT_OUT, {A1: [6]})
    assert PO.state(prj, A1, "windows") == {"state": "stale", "reasons": [
        "%s: not recorded, now [6]" % PO.K_LEFT_OUT]}


def _foreseen(prj, params=None):
    """problems()' refusals named "No subregion is left", no recording being opened."""
    from sbitool import recordings, session
    with mock.patch.object(session, "Session", lambda *a, **k: 1 / 0), \
            mock.patch.object(recordings, "read", lambda *a, **k: 1 / 0):
        return [p for p in PO.problems(prj, A1, params) if p["name"] == "No subregion is left"]


def test_te7_foreseen():
    from sbitool import processing
    from sbitool.embeddings import model_values
    prj = clone("te7")
    with three() as t:
        _r, _a, q0 = _windows(prj)
        cen = [v["center"] for v in q0["subregions"]]

        def values(D=(), L=(), who=A1):
            return {PO.K_DISCARDED: {who: list(D)}, PO.K_LEFT_OUT: {who: list(L)}}

        def refusals():
            """Every way to remove all: foreseen as the run refuses it."""
            for D, L, key in ((cen, [], PO.K_DISCARDED), (cen, cen, PO.K_DISCARDED),
                              ([], cen, PO.K_LEFT_OUT), (cen[:1], cen[1:], PO.K_LEFT_OUT),
                              (cen[1:], cen[:2] + [77], PO.K_LEFT_OUT)):
                p = values(D, L)
                exc = refused(lambda: PO.run(prj, A1, "windows", p), "No subregion is left")
                assert _foreseen(prj, p) == [dict(exc.as_problem(), step="windows")], (D, L)
                assert (exc.key, exc.as_problem()["severity"]) == (key, "refuse")
        refusals()
        for p in (None, values(cen[:1], cen[:2]), values(cen, cen, A2), values([77], [78, 79, 80])):
            assert _foreseen(prj, p) == [], p
        # the file's lists too, and the span does not matter
        TC.set_value(prj, PO.K_LEFT_OUT, {A1: cen})
        assert len(_foreseen(prj)) == len(_foreseen(prj, {PO.K_START: q0["window_s"]})) == 1
        TC.set_value(prj, PO.K_LEFT_OUT, {})
        # other electrodes excluded: the record's partition is not the one a run would form
        assert _foreseen(prj, dict(values(cen), **{PO.K_EXCLUDED_HERE: {A1: [cen[0]]}})) == []
        assert _foreseen(prj, dict(values(cen), **{PO.K_EXCLUDED: [cen[0]]})) == []
        # a record written before block E2 names the centres as well
        _as_before_e2(prj, A1)
        refusals()
        # no record `windows`: nothing tells; then Processing's, one subregion discarded in it
        for ext in ("json", "npz"):
            os.remove(os.path.join(R.record_dir(prj, "posteriors", A1), "windows." + ext))
        assert _foreseen(prj, values(cen)) == []
        same_as = model_values({"extraction": t.ext, "W": q0["W"]})
        for step in ("filt", "ref", "det", "win"):
            processing.run(prj, A1, step, dict(same_as, **{PO.K_DISCARDED: {A1: cen[1:2]}}))
        assert PO.read(prj, A1, "windows") is None
        refusals()
        assert _foreseen(prj, values(cen[:2])) == []
        # Processing's partition is another than the model's
        processing.run(prj, A1, "win", dict(same_as, **{
            "processing.extraction.n_subsets": 2}))
        two = processing.read(prj, A1, "win")["arrays"]["sub_center"].tolist()
        assert _foreseen(prj, values(two + cen)) == []


def test_te7_probe():
    from sbitool import panels, session
    c, prj = ctx(), clone("te7p")
    s = session.Session(c.model, os.path.join(c.data, "A1"), "ptrain", c.options)
    rec, ids = s._recording, {q["id"] for q in s.describe()["recording"]["electrodes"]}
    out = sorted(ids)[:1]
    r, _a, q = _windows(prj, K_EXCLUDED=out)
    g = panels.grid(rec)
    assert q["excluded"] == out and q["probe_why_none"] is None
    assert q["probe"] == {"rows": g["rows"], "cols": g["cols"], "pitch_um": g["pitch_um"],
                          "cell": {str(e): rc for e, rc in g["cell"].items()}}
    assert {int(e) for e in q["probe"]["cell"]} == ids > {m for v in q["subregions"]
                                                         for m in v["members"]}
    W, B = c.options["grid_width"], c.options["index_base"]
    assert all(q["probe"]["cell"][str(e)] == list(divmod(e - B, W)) for e in ids)
    assert (q["probe"]["cols"], q["probe"]["pitch_um"]) == (W, c.options["pitch_um"])
    pitch = float(c.options["pitch_um"])

    def placed(shift):
        """The session on the same recording with positions [um] in the place of its grid, one
        electrode moved by `shift` um: within the extractor's tolerance (1 um), not panels'."""
        class Session(session.Session):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                pos = {e: (cc * pitch, rr * pitch) for e, (rr, cc) in g["cell"].items()}
                e = max(pos)
                pos[e] = (pos[e][0] + shift, pos[e][1])
                self._recording = dataclasses.replace(self._recording, grid=None,
                                                      positions_um=pos)
        with mock.patch.object(session, "Session", Session):
            return _windows(prj, K_EXCLUDED=out)
    r1, _a, q1 = placed(0.0)
    assert q1["probe"]["cell"] == {str(e): [rc[0] - min(v[0] for v in g["cell"].values()),
                                            rc[1] - min(v[1] for v in g["cell"].values())]
                                   for e, rc in g["cell"].items()}
    assert q1["probe"]["pitch_um"] == pitch and q1["probe_why_none"] is None
    r2, _a, q2 = placed(0.5)
    assert q2["probe"] is None and "its positions are not a lattice" in q2["probe_why_none"] and \
        "\n" not in q2["probe_why_none"], q2["probe_why_none"]
    assert all(bits(r["arrays"][k], x["arrays"][k]) for x in (r1, r2) for k in r["arrays"])
    # a record written before the block: done, without the two fields, and what follows runs on it
    _windows(prj)
    r = R.read(prj, "posteriors", A1, "windows")
    R.write(prj, "posteriors", A1, "windows", r["arrays"], {
        k: v for k, v in r["summary"].items() if not k.startswith("probe")}, r["params"],
        r["inputs"], r["needs"], "local", r["timing"])
    assert PO.state(prj, A1, "windows")["state"] == "done"
    assert not {"probe", "probe_why_none"} & set(PO.read(prj, A1, "windows")["summary"])
    PO.run(prj, A1, "draws")
    assert PO.state(prj, A1, "draws")["state"] == "done"
    print("[TE7] %d electrodes on %d x %d, pitch %g um; no lattice: %s"
          % (len(ids), g["rows"], g["cols"], pitch, q2["probe_why_none"]))


# ------------------------------------------------------------------ TE8
NODE_STEPS = ("node", "sample", "structure", "cond", "ccorr")
AT_A_DRAW = {k: v for k, v in SHORT.items() if k != PO.K_POINT}
REGIONS = [A1 + ":0", A1 + ":1", A2 + ":0", A2 + ":1"]


def _set(names, level="region"):
    return {"level": level, "names": list(names)}


def _means_differ():
    """The stand-in density with a node's centre moved by its first embedding, so that the nodes'
    posteriors lie apart by a good part of their width."""
    class Apart(Cheap):
        SD = 0.08

        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.mu = 0.5 + 6.0 * (self.mu.mean(axis=0) - 0.5) + 0.02 * (self.mu - 0.5)
            self.mu = np.clip(self.mu, 0.25, 0.75)
    return mock.patch.object(PS, "NodeDensity", Apart)


def test_te8_one():
    one, two = clone("te8a"), clone("te8b")
    spec, of = "node:region:" + REGIONS[1], _set(REGIONS[1:2])
    with cheap():
        for step in NODE_STEPS:
            assert PO.states(one, spec, AT_A_DRAW) == PO.states(two, of, AT_A_DRAW), step
            c1, c2 = (PO.expected_cost(q, s, step, AT_A_DRAW) for q, s in ((one, spec), (two, of)))
            assert c1 == c2, step                   # timed once, the same key
            a = PO.run(one, spec, step, AT_A_DRAW)
            b = PO.run(two, "nodes:region:" + json.dumps(REGIONS[1:2]), step, AT_A_DRAW)
            assert (a["subject"], set(a)) == (b["subject"], set(b)), step
            r1, r2 = PO.read(one, spec, step), PO.read(two, of, step)
            same(dict(r1, needs=0), dict(r2, needs=0), but=("draws_sha256",))
            assert a["outputs"]["npz_sha256"] == b["outputs"]["npz_sha256"] or step == "node"
        assert PO.problems(one, spec, AT_A_DRAW) == PO.problems(two, of, AT_A_DRAW)
        for step in PO.STEPS_WITH_PARTS:
            assert PO.parts(one, spec, step, AT_A_DRAW) == PO.parts(two, of, step, AT_A_DRAW)
            assert PO.job_plan(one, spec, step, AT_A_DRAW) == PO.job_plan(two, of, step, AT_A_DRAW)
    assert N.saved_sets(two) == [] and not os.path.exists(two.path_for("config", N.SETS_FILE))


def _by_hand(knots, grids, curves):
    return np.mean([np.interp(knots, g, f, left=0, right=0) for g, f in zip(grids, curves)], axis=0)


def _check_average(prj, names, p):
    """Every average of the set against its definition, from the nodes' own records."""
    K, of, got = len(names), _set(names), {}
    recs = {s: [PO.read(prj, "node:region:" + n, s) for n in names] for s in NODE_STEPS}
    for step in NODE_STEPS:
        q = got[step] = PO.read(prj, of, step, p)
        assert (q["state"], q["done"], q["of"], q["refused"]) == ("done", K, K, None), step
        assert [n["name"] for n in q["nodes"]] == list(names) == q["average"]["names"]
        for n, r in zip(q["nodes"], recs[step]):
            assert n["record"]["digest"] == r["digest"] and all(
                bits(n["record"]["arrays"][k], r["arrays"][k]) for k in r["arrays"])
    A = {s: got[s]["average"]["results"] for s in NODE_STEPS}

    def number(res, values, holes=False):
        v = np.stack([np.asarray(x, dtype=np.float64) for x in values])
        assert res["kind"] == "number" and bits(res["mean"], v.mean(axis=0))
        assert bits(res["min"], v.min(axis=0)) and bits(res["max"], v.max(axis=0))
        sd = np.sqrt(((v - v.mean(axis=0)) ** 2).sum(axis=0) / (K - 1))
        assert np.array_equal(np.isnan(res["sd"]), np.isnan(sd)) and np.nanmax(
            np.abs(res["sd"] - sd)) < 1e-14
    st = [r["arrays"] for r in recs["structure"]]
    for k in ("q05", "q50", "q95", "sd", "contraction", "r"):
        number(A["structure"][k], [a[k] for a in st])
    R_bar = A["structure"]["r"]["mean"]
    assert np.abs(np.diag(R_bar) - 1).max() < 1e-12 and np.linalg.eigvalsh(R_bar).min() > -1e-12
    U = [r["arrays"]["u"].astype(np.float64) for r in recs["sample"]]
    f = np.stack([PS.marginals(u, p[PO.K_BINS])["density"] for u in U])
    m = A["structure"]["marginals"]
    assert bits(m["mean"], f.mean(axis=0)) and bits(m["min"], f.min(axis=0)) and \
        bits(m["max"], f.max(axis=0)) and "sd" not in m
    # the pairs: counted again on the common limits
    lim = np.stack([np.min([a["lim"][:, 0] for a in st], axis=0),
                    np.max([a["lim"][:, 1] for a in st], axis=0)], axis=1)
    side, (a, b) = (lim[:, 1] - lim[:, 0]) / PS.PAIR_BINS, np.triu_indices(10, 1)
    g = np.stack([PS.pair_hists(u, lim) / (len(u) * (side[a] * side[b])[:, None, None])
                  for u in U])
    pairs = A["structure"]["pairs"]
    assert bits(pairs["lim"], lim) and bits(pairs["mean"], g.mean(axis=0)) and \
        bits(pairs["max"], g.max(axis=0))
    assert not np.array_equal(st[0]["lim"], st[1]["lim"]), "else nothing is tested"
    assert np.abs(pairs["mean"].sum(axis=(1, 2)) * side[a] * side[b] - 1).max() < 1e-12
    assert not {"lambda", "V", "prior_var"} & set(A["structure"])
    assert set(got["structure"]["per_node"]) == {"lambda", "V", "prior_var"}
    # conditionals, one dimension
    c = [r["arrays"] for r in recs["cond"]]
    one = A["cond"]["one"]
    for k in range(10):
        grids, curves = [q["grid"][k] for q in c], [q["one"][k] for q in c]
        knots, lack = one["knots"][k], sum(not CO.resolved(q["narrow_one"][k]) for q in c)
        assert one["n_unresolved"][k] == lack and bool(one["withheld"][k]) is (lack > 0)
        if lack:
            assert np.isnan(one["mean"][k]).all()
            continue
        assert np.all(np.diff(knots) > 0) and np.isin(np.concatenate(grids), knots).all()
        assert bits(one["mean"][k], _by_hand(knots, grids, curves))
        own = [np.trapezoid(f.astype(np.float64), g) for g, f in zip(grids, curves)]
        assert abs(np.trapezoid(one["mean"][k], knots) - np.mean(own)) < 1e-9
        for g, f, area in zip(grids, curves, own):      # the engine's rule: the sum, not trapezoids
            h = (g[-1] - g[0]) / (g.size - 1)
            assert abs(f.astype(np.float64).sum() * h - 1) < 1e-5
            assert abs(area - (1 - h * (float(f[0]) + float(f[-1])) / 2)) < 1e-5
    # two dimensions
    two, n_ok = A["cond"]["two"], 0
    for i, (a, b) in enumerate(CO.pairs(10)):
        ga, gb = two["grid"][a], two["grid"][b]
        ha, hb = ga[1] - ga[0], gb[1] - gb[0]
        few = min((q["grid"][x][-1] - q["grid"][x][0]) / h for q in c for x, h in ((a, ha), (b, hb)))
        lack = sum(not CO.resolved(q["narrow_two"][i]) for q in c)
        assert two["n_unresolved"][i] == lack
        assert bool(two["withheld"][i]) is bool(few < CO.MIN_COMMON_CELLS or lack), (i, few, lack)
        if two["withheld"][i]:
            assert np.isnan(two["mean"][i]).all()
            continue
        n_ok += 1
        v = []
        for q in c:         # bilinear: linear along b, then along a
            t = np.stack([np.interp(gb, q["grid"][b], row, left=0, right=0) for row in q["two"][i]])
            t = np.stack([np.interp(ga, q["grid"][a], t[:, j], left=0, right=0)
                          for j in range(gb.size)], axis=1)
            v.append(t / (t.sum() * ha * hb))
        assert np.abs(two["mean"][i] - np.mean(v, axis=0)).max() < 1e-9 * np.max(v)
        assert abs(two["mean"][i].sum() * ha * hb - 1) < 1e-9
    V = got["cond"]["average"]
    assert bits(V["points"], np.stack([q["u_star"] for q in c]).astype(np.float64)) and \
        V["points"].shape == (K, 10) and V["point"] == [r["summary"]["point"] for r in recs["cond"]]
    number(A["ccorr"]["unresolved_share"],
           [r["summary"]["unresolved_share"] for r in recs["ccorr"]])
    number(A["node"]["best_u"], [r["arrays"]["best_u"] for r in recs["node"]])
    return got, recs, n_ok


def test_te8_average():
    from sbitool import node_sets as NS
    prj, names = clone("te8c"), REGIONS[:3]
    p, of = dict(AT_A_DRAW, **{PO.K_KEEP: 100}), _set(names)
    assert PO.read(prj, of, "node", p) is None
    with cheap(), _means_differ():
        for step in NODE_STEPS:
            PO.run(prj, of, step, p)
        got, recs, n_ok = _check_average(prj, names, p)
        assert n_ok > 0 and not got["cond"]["average"]["results"]["one"]["withheld"].all()
    # the user's choice: not the correlation of the pooled draws, whose means differ
    U = [r["arrays"]["u"].astype(np.float64) for r in recs["sample"]]
    far = np.abs(got["structure"]["average"]["results"]["r"]["mean"]
                 - np.corrcoef(np.concatenate(U), rowvar=False)).max()
    assert far > 0.2, far
    # draws that do not mix are in the average, and named
    bad = [n for n, r in zip(names, recs["sample"]) if not r["summary"]["mixed"]]
    q = got["structure"]["average"]["not_mixed"]
    assert q["names"] == bad and q["count"] == len(bad) and q["line"] == \
        "the draws of %d of 3 nodes do not mix: %s" % (len(bad), ", ".join(bad))
    some = [dict(r, summary=dict(r["summary"], mixed=k == 1)) for k, r in enumerate(recs["ccorr"])]
    q = NS.average("ccorr", names, some)
    assert q["not_mixed"]["line"] == "the draws of 2 of 3 nodes do not mix: %s, %s" % (
        names[0], names[2]) and "Rc" in q["results"]
    some = [dict(r, summary=dict(r["summary"], mixed=True)) for r in some]
    assert NS.average("ccorr", names, some)["not_mixed"] is None
    w = got["sample"]["average"]["worst"]
    rh, es = (np.stack([r["arrays"][k] for r in recs["sample"]]) for k in ("rhat", "ess"))
    assert bits(w["rhat"]["value"], rh.max(axis=0)) and bits(w["ess"]["value"], es.min(axis=0))
    assert got["sample"]["average"]["results"] == {}
    # a cell of one C_k that its grid does not resolve; a pair of a node with a very narrow range
    cc = [dict(r, arrays=dict(r["arrays"])) for r in recs["ccorr"]]
    R0 = [r["arrays"]["Rc"].copy() for r in cc]
    R0[1][2, 5] = R0[1][5, 2] = np.nan
    for r, m in zip(cc, R0):
        r["arrays"]["Rc"] = m
    q = NS.average("ccorr", names, cc)
    C, full = q["results"]["Rc"], got["ccorr"]["average"]["results"]["Rc"]
    assert np.isnan(C["mean"][2, 5]) and C["n_missing"][2, 5] == C["n_missing"][5, 2] == 1
    ok = np.isfinite(C["mean"]) & np.isfinite(full["mean"])
    assert np.array_equal(C["mean"][ok], full["mean"][ok]) and ok.sum() >= 50
    assert q["problems"]["Rc"]["key"] == PO.K_GRID and " of 45 pairs" in q["problems"]["Rc"]["line"]
    co = [dict(r, arrays=dict(r["arrays"])) for r in recs["cond"]]
    g = co[2]["arrays"]["grid"].copy()
    g[4] = g[4].mean() + (g[4] - g[4].mean()) * 0.05
    co[2]["arrays"]["grid"] = g
    q = NS.average("cond", names, co)
    held = q["results"]["two"]["withheld"]
    assert {i for i, ab in enumerate(CO.pairs(10)) if 4 in ab} <= set(np.flatnonzero(held).tolist())
    v = q["problems"]["two"]
    assert (v["key"], v["severity"], v["values"]["withheld"]) == (PO.K_GRID, "report", held.sum())
    assert "not resolved on the common grid" in v["line"] and "fewer nodes" in v["what"]
    # a conditional that ONE node's own grid does not resolve: empty, counted, never a mean of two
    co = [dict(r, arrays=dict(r["arrays"])) for r in recs["cond"]]
    for k, at in (("narrow_one", 3), ("narrow_two", 7)):
        co[0]["arrays"][k] = co[0]["arrays"][k].copy()
        co[0]["arrays"][k][at] = 0.5 * CO.NARROW_MIN
    q, was = NS.average("cond", names, co), got["cond"]["average"]["results"]
    one, two = q["results"]["one"], q["results"]["two"]
    assert one["withheld"][3] and np.isnan(one["mean"][3]).all() and \
        one["n_unresolved"][3] == was["one"]["n_unresolved"][3] + 1
    assert two["withheld"][7] and np.isnan(two["mean"][7]).all() and \
        two["n_unresolved"][7] == was["two"]["n_unresolved"][7] + 1
    assert np.array_equal(np.delete(two["mean"], 7, 0), np.delete(was["two"]["mean"], 7, 0),
                          equal_nan=True)
    assert "not resolved in every node" in q["problems"]["one"]["line"] and \
        "not resolved in every node" in q["problems"]["two"]["line"]
    # through the server: the average's arrays, the nodes' records without theirs
    from sbitool import server as SV, server_project as SP
    eng = SP.engines(prj)["posteriors"]
    with cheap(), _means_differ():
        spec = SP.engines(prj)["nodes"].resolve_set("region", names)["spec"]
        for s in (of, spec):
            t = eng.read(s, "structure", p)
            assert all("arrays" not in n["record"] and "path" not in n["record"] for n in t["nodes"])
            assert bits(t["average"]["results"]["r"]["mean"],
                        got["structure"]["average"]["results"]["r"]["mean"])
            json.dumps(SV.encode(t), allow_nan=False)
        assert eng.states(of, p)["ccorr"]["line"] == "3 of 3 nodes computed"
        # block E8b: the tables over pairs of parameters are not sent whole
        t, whole = eng.read(of, "cond", p), got["cond"]["average"]["results"]["two"]
        two = t["average"]["results"]["two"]
        assert not {"mean", "min", "max"} & set(two) and two["shape"] == list(whole["mean"].shape)
        assert all(np.array_equal(two[k], whole[k]) for k in ("grid", "withheld", "n_unresolved"))
        ask = [[4, 7], [0, 1]]
        q, at = eng.average_pairs(of, ask, p), [CO.pairs(10).tolist().index(ab) for ab in ask]
        assert q["pairs"] == ask and bits(q["mean"], whole["mean"][at].astype(np.float32))
        assert np.array_equal(q["withheld"], whole["withheld"][at])
        assert q["digests"] == [n["record"]["digest"] for n in t["nodes"]]
        json.dumps(SV.encode(q), allow_nan=False)
        s, full = (v["average"]["results"]["pairs"] for v in (eng.read(of, "structure", p),
                                                              got["structure"]))
        assert set(s) == {"kind", "lim", "mean"} and bits(s["mean"], full["mean"].astype("f4"))
        for wrong in ([], [[1, 0]], [[0, 10]], "0,1", [0, 1]):
            refused(lambda: eng.average_pairs(of, wrong, p), "The pairs")
        refused(lambda: eng.average_pairs(_set(names[:1]), ask, p), "No average")
        refused(lambda: eng.average_pairs(of, ask, dict(p, **{PO.K_GRID: 17})), NS.NAME_INCOMPLETE,
                "0 of 3 nodes computed")
        # an empty set: the step `node` alone, whoever is asked
        none = _set([])
        for call in (lambda: SP.engines(prj)["nodes"].resolve_set("region", []),
                     lambda: eng.states(none, p), lambda: eng.read(none, "node", p),
                     lambda: eng.run(none, "node", p), lambda: eng.expected_cost(none, "node", p),
                     lambda: eng.parts(none, "sample", p), lambda: eng.job_plan(none, "node", p),
                     lambda: eng.average_pairs(none, ask, p)):
            assert refused(call, "No node is chosen").as_problem()["step"] == "node"
        assert [(v["name"], v["step"]) for v in eng.problems(none, p)] == [
            ("No node is chosen", "node")]
    print("[TE8] 3 regions: R_bar and the pooled draws' correlation differ by up to %.2f; %d of 45 "
          "pairs on the common grid; not mixed: %d" % (far, n_ok, len(bad)))


def test_te8_steps():
    from sbitool import node_sets as NS
    # the state's rule
    for states, want in (("done done", ("done", 2)), ("done failed stale", ("failed", 1)),
                         ("done stale not_run", ("stale", 1)), ("not_run done", ("not_run", 1)),
                         ("not_run not_run", ("not_run", 0))):
        assert NS.state_of(states.split()) == want, states
    prj, p, four = clone("te8d"), AT_A_DRAW, _set(REGIONS)

    def digest(name, step="node"):
        r = R.read_record(prj, "posteriors", "node:" + N.resolve(prj, "node:region:" + name)["id"],
                          step)
        return r and r["digest"]
    with cheap():
        assert PO.problems(prj, _set([])) == [dict(PO.problem(
            "No node is chosen", "level region", "Choose at least one node of this level."),
            step="node")]
        # one node is computed alone; in a set it is not computed again
        PO.run(prj, "node:region:" + REGIONS[1], "node", p)
        d1, seen, n = digest(REGIONS[1]), [], [0]
        assert NS.state_of([v["state"] for v in PO.state(prj, four, "node", p)["nodes"]]) == \
            ("not_run", 1)
        cost = PO.expected_cost(prj, four, "node", p)
        assert [q["name"] for q in cost["nodes"]] == [REGIONS[i] for i in (0, 2, 3)]
        assert cost["seconds"] == sum(q["seconds"] for q in cost["nodes"])
        # cancelled at the third of the four: the two before it are kept
        real = PO._compute_node

        def compute(c, node):
            n[0] += 1
            return real(c, node)
        stop = lambda: n[0] >= 2                                # noqa: E731
        with mock.patch.object(PO, "_compute_node", compute):
            exc = refused(lambda: PO.run(prj, four, "node", p, progress=seen.append, cancel=stop),
                          "Cancelled")
        assert "Stopped at %s, 3 of 4" % REGIONS[2] in exc.what
        assert [digest(q) is not None for q in REGIONS] == [True, True, False, False]
        assert digest(REGIONS[1]) == d1, "computed again"
        assert {(q["detail"]["node"], q["detail"]["line"]) for q in seen} == {
            (REGIONS[0], REGIONS[0] + ", 1 of 4"), (REGIONS[2], REGIONS[2] + ", 3 of 4")}
        q = PO.read(prj, four, "node", p)
        assert q["average"] is None and q["refused"]["line"] == "2 of 4 nodes computed"
        assert (q["state"], q["line"]) == ("not_run", "2 of 4 nodes computed")
        assert [v["record"] is None for v in q["nodes"]] == [False, False, True, True]
        PO.run(prj, four, "node", p)
        assert digest(REGIONS[1]) == d1 and PO.state(prj, four, "node", p)["state"] == "done"
        # the set by its id, kept when it was run; another order of the names is the same set
        sid = N.SET_PREFIX + N.resolve_set(prj, four)["id"]
        assert PO.read(prj, sid, "node", p)["subject"] == sid == \
            PO.read(prj, _set(REGIONS[::-1]), "node", p)["subject"]
        # parts, plan
        each = [PO.parts(prj, "node:region:" + r, "sample", p) for r in REGIONS]
        assert PO.parts(prj, four, "sample", p) == {k: sum(e[k] for e in each) for k in each[0]}
        plan = PO.job_plan(prj, four, "sample", p)
        assert plan["array"] == sum(e["array"] for e in plan["nodes"]) == 12
        refused(lambda: PO.run_part(prj, four, "sample", 0, 1, p), "Parts")
        # a node refused stops the set, named; what is after it is not computed
        two = _set(REGIONS[:2] + REGIONS[3:])

        def broken(ctx):
            if ctx.subject.endswith(N.resolve(prj, "node:region:" + REGIONS[1])["id"]):
                raise PO.PosteriorsRefused("Made to fail", "a line", "What to do.", key=PO.K_SEED)
            return PO._units(ctx).compute(ctx, None) or PO._units(ctx).merge(ctx)
        with mock.patch.dict(PO.LAYOUT.compute, sample=broken):
            exc = refused(lambda: PO.run(prj, two, "sample", p), "Made to fail",
                          "%s: a line" % REGIONS[1])
        assert exc.key == PO.K_SEED
        assert [digest(q, "sample") is not None for q in REGIONS] == [True, False, False, False]
        PO.run(prj, four, "sample", p)
        PO.run(prj, four, "structure", p)
        assert PO.read(prj, four, "structure", p)["average"]["K"] == 4
        # one node out of date: the average is withdrawn; the others are not computed again
        kept = [digest(q, "structure") for q in REGIONS]
        PO.run(prj, "node:region:" + REGIONS[2], "sample", dict(p, **{PO.K_KEEP: 75}))
        q = PO.read(prj, four, "structure", p)
        assert (q["state"], q["average"], q["line"]) == ("stale", None, "3 of 4 nodes computed")
        assert all(t.startswith(REGIONS[2] + ": ") for t in q["reasons"]) and q["reasons"]
        assert q["refused"]["name"] == NS.NAME_INCOMPLETE
        PO.run(prj, four, "sample", p)
        PO.run(prj, four, "structure", p)
        now = [digest(q, "structure") for q in REGIONS]
        assert [a == b for a, b in zip(kept, now)] == [True, True, False, True]
        # the problems: one node's own with its name, the common ones once
        ps = PO.problems(prj, four, p)
        mine = [q for q in ps if q["name"] == PO.NAME_UNUSABLE]
        assert mine and all(q["line"].split(": ")[0] in REGIONS for q in mine), ps
        assert PO.expected_cost(prj, four, "sample", p)["seconds"] == 0.0
    refused(lambda: PO.run(prj, four, "draws", p), "Posterior draws")


def test_te8_real():
    if os.environ.get("SBITOOL_REAL_NODES", "").strip() != "1":
        raise unittest.SkipTest("set SBITOOL_REAL_NODES=1")
    prj = clone("te8r")
    for step in NODE_STEPS:
        PO.run(prj, _set(REGIONS[:3]), step, AT_A_DRAW)
    got, _recs, n_ok = _check_average(prj, REGIONS[:3], AT_A_DRAW)
    print("[TE8r] the real flows, 3 regions: %d of 45 pairs on the common grid; %s; C_bar: %d cells "
          "missing" % (n_ok, got["structure"]["average"]["not_mixed"],
                       (got["ccorr"]["average"]["results"]["Rc"]["n_missing"] > 0).sum()))


def test_te2_nodes():
    """A node on a removed subregion, and one on a subregion that is kept."""
    prj, p = clone("te2n"), {PO.K_FLAGGED: False, PO.K_CANDIDATES: 5}
    c0 = PO.read(prj, A1, "windows")["summary"]["subregions"][0]["center"]
    N.save_hierarchy(prj, {"schema": N.HIERARCHY_SCHEMA, "default_level": "well", "levels": [
        {"name": "mix", "nodes": {"m": [A1 + ":0", A2 + ":0"]}}]})
    first, second = ("node:region:%s:%d" % (A1, j) for j in (0, 1))

    def node(spec):
        PO.run(prj, spec, "node", p)
        r = PO.read(prj, spec, "node")
        return r["summary"], r["arrays"]
    s0, a0 = node(second)
    d0 = PO.read(prj, A1, "draws")["arrays"]
    for k in (PO.K_LEFT_OUT, PO.K_DISCARDED):
        TC.set_value(prj, PO.K_LEFT_OUT, {})
        TC.set_value(prj, PO.K_DISCARDED, {})
        TC.set_value(prj, k, {A1: [c0]})
        for step in ("windows", "draws", "gate", "summaries"):
            PO.run(prj, A1, step)
        d = PO.read(prj, A1, "draws")["arrays"]
        assert d["subregion"].tolist() == [1, 1] and d["z"].shape[1] == 2
        s, a = node(second)
        assert (s["id"], s["n_used"], s["absent"]) == (s0["id"], 2, []) and s0["n_used"] == 2
        for name in ("subregion", "window_idx", "t_start_s"):
            assert bits(a[name], a0[name]), name
        assert np.abs(a["z"] - a0["z"]).max() <= 1e-5 * np.abs(a0["z"]).max(), "other windows"
        refused(lambda: node(first), "The node", "Node: empty")
        s, a = node("node:mix:m")
        assert [(q["subject"], q["subregion"]) for q in s["absent"]] == [(A1, 0)], s["absent"]
        assert s["n_used"] == 2 and {s["subjects"][i] for i in a["used_subject"]} == {A2}
        s, a = node(WELL)
        assert (s["n_used"], s["absent"], set(a["subregion"].tolist())) == (2, [], {1})
    print("[TE2] subregion 0 of A1 removed: node:region 1 has the same windows; their draws equal "
          "to those before: %s; embeddings bit for bit: %s" % (
              np.array_equal(d["draws"], d0["draws"][2:]), bits(d["z"], d0["z"][:, 2:])))


CHECKS = [(n, f) for n, f in sorted(globals().items())
          if n.startswith(("test_t89", "test_te2", "test_te7", "test_te8"))]


def main():
    rows, bad = [], 0
    t0, only = time.time(), set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
            print("%s %s" % (name, rows[-1][1]), flush=True)
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
