"""Spec tests for block 49 (the session engine) with blocks 64, 60 and 70's
statistics, and its boundary with block 50 (the server), written from their
SPEC entries on a bundle of block 41's spec test (ctx()) and a ptrain folder
written here. Oracles: numpy on the planted trains; windows.cut filtered by
the entry's rule; infer.run on the same windows (bit for bit).

Run: REC_FIXTURE=<tree> REC_SPEC_OUT=<dir> SBIX_CLONE=<sbix> python3 -m pytest -q \
     tests/spec/test_spec_block49_65_session.py
"""

import json
import os
import sys
import time

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _tool_util as U  # noqa: E402
import test_spec_block41_45_bundle as T  # noqa: E402

pytestmark = T.pytestmark
N = 40000
FS = 1000.0


@pytest.fixture(scope="module")
def sess(tmp_path_factory):
    c = T.ctx()
    rng = np.random.default_rng(4)
    spikes = {}
    for e in range(36):
        rate = rng.uniform(1.0, 15.0)
        spikes[e] = np.unique(rng.integers(0, N, size=rng.poisson(rate * N / FS)))
    folder = str(tmp_path_factory.mktemp("pt") / "well1")
    U.write_ptrain(folder, spikes, N)
    from sbitool import session
    s = session.Session(c["bundles"][T.ENSEMBLES[0]], folder, "ptrain",
                        options={"fs_raw_hz": FS, "grid_width": 6, "index_base": 0,
                                 "pitch_um": 60.0})
    return s, spikes, c


def test_describe_spikes_statistics(sess):
    s, spikes, _c = sess
    d = s.describe()
    json.dumps(d, allow_nan=False)
    assert d["recording"]["n_electrodes"] == 36 and d["W"] == 128
    assert d["window_s"] == pytest.approx(12.8, rel=0, abs=1e-12)
    assert d["signal_unit"] is None and d["detection_applied"] is None
    assert d["preprocessing_applied"] is None
    sp = s.spikes(3.0, 7.5)
    for e, t in sp.items():
        tt = spikes[e] / FS
        assert t == tt[(tt >= 3.0) & (tt < 7.5)].tolist()
    st = s.statistics(3.0, 7.5)
    from sbitool import session
    keys = session.STAT_KEYS + session.BURST_STAT_KEYS + session.SIGNAL_STAT_KEYS
    for e, v in st.items():
        assert tuple(v) == keys
        tt = spikes[e] / FS
        x = tt[(tt >= 3.0) & (tt < 7.5)]
        assert v["n"] == x.size and v["rate_hz"] == x.size / 4.5
        if x.size >= 4:
            isi = np.diff(x)
            assert abs(v["isi_cv"] - np.std(isi) / np.mean(isi)) < 1e-12
        assert all(v[k] is None for k in session.SIGNAL_STAT_KEYS)
    with pytest.raises(session.SessionError):
        s.statistics(5.0, 5.0)


def test_windows_rule_and_infer_equal(sess):
    s, _spikes, c = sess
    from sbitool import bundle as B, infer, windows as WIN
    s.set_excluded([])
    full = s.windows()
    t0, t1 = 10.0, 33.0
    w = s.windows(t0, t1)
    ts = np.array(full["t_start_s"])
    sel = (ts >= t0) & (ts + 12.8 <= t1)
    assert w["n"] == int(sel.sum()) and w["t_start_s"] == ts[sel].tolist()
    assert s.windows(0.0, 12.0)["n"] == 0
    res = s.infer(t0, t1)
    json.dumps(res, allow_nan=False)
    assert tuple(res) == ("n", "n_post", "seed", "batch_rows", "span", "excluded", "parameters",
                          "coordinate", "gate", "windows", "files")
    # oracle: block 45 on the same windows
    rec = s._recording
    subs = WIN.subregions(rec, s._extraction)
    x, fs = WIN.traces(rec, subs, s._extraction)
    win, ids = WIN.cut(x, 128, fs)
    m = (ids["t_start_s"] >= t0) & (ids["t_start_s"] + 128 / fs <= t1)
    r = infer.run(B.read(c["bundles"][T.ENSEMBLES[0]]), win[m],
                  ids={k: v[m] for k, v in ids.items()}, log=lambda *a: None)
    A = r["arrays"]
    assert res["gate"]["flag"] == A["gate_flag"].tolist()
    for j, p in enumerate(res["parameters"]):
        assert p["pooled"]["q50"] == float(A["mix_q50"][j])   # unit box (no bounds here)
        assert p["windows_q50"] == A["q50"][:, j].astype(np.float64).tolist()
    with pytest.raises(Exception):
        s.infer(0.0, 5.0)


def test_session_jobs_through_the_server(sess):
    """Boundary 49 -> 50: the session's LONG methods (server.LONG) as jobs."""
    s, _spikes, _c = sess
    from sbitool import server as SV
    app = SV.create_app({"session": s}, "t")
    cl = app.test_client()
    h = {SV.TOKEN_HEADER: "t"}
    r = cl.post("/api/call/session/windows", data=json.dumps({"t0": 10.0, "t1": 33.0}),
                headers=h, content_type="application/json")
    assert r.status_code == 200
    out = {}
    for m, args in (("windows", {"t0": 10.0, "t1": 33.0}), ("infer", {"t0": 10.0, "t1": 33.0})):
        jid = cl.post("/api/jobs", data=json.dumps({"engine": "session", "method": m, "args": args}),
                      headers=h, content_type="application/json").get_json()["job"]
        for _ in range(600):
            st = cl.get("/api/jobs/" + jid, headers=h).get_json()
            if st["state"] in ("done", "failed"):
                break
            time.sleep(0.1)
        out[m] = (st["state"], st.get("error"))
    assert out == {"windows": ("done", None), "infer": ("done", None)}, out


# ---------------------------------------------------------------------------
# 2026-12-01 (tester d226b): block 75 F1 -- block 49's amendment 2 built.
# Oracle (SPEC block 75 F1 and its "Settled at the gate"): operation
# "windows" with the stages "regions", "trace", "cut" in that order, each of
# total 1; operation "infer" with one stage per member, "member k of M",
# each of total 1; values bit for bit those returned without `progress`; a
# refused span emits no record; the records have exactly block 71's keys.

def test_progress_records_windows_and_infer(sess):
    s, _spikes, c = sess
    from sbitool import progress as PG
    s.set_excluded([])
    recs = []
    plain = s.windows(10.0, 33.0)
    w = s.windows(10.0, 33.0, progress=recs.append)
    assert w == plain                                   # value unchanged (lists: exact)
    assert recs, "no record emitted"
    for r in recs:
        assert tuple(r) == PG.RECORD_KEYS
        json.dumps(r, allow_nan=False)
        assert r["operation"] == "windows"
    stages = [r["stage"] for r in recs]
    seen = [x for i, x in enumerate(stages) if i == 0 or stages[i - 1] != x]
    assert seen == ["regions", "trace", "cut"], seen
    assert all(r["total"] == 1 for r in recs)
    assert recs[-1]["done"] == 1 and recs[-1]["stage"] == "cut"
    # a refused span: no record
    bad = []
    with pytest.raises(Exception):
        s.windows(5.0, 5.0, progress=bad.append)
    assert bad == []
    # infer
    M = int(s._bundle.manifest["M"])
    recs = []
    a = s.infer(10.0, 33.0, seed=3)
    b = s.infer(10.0, 33.0, seed=3, progress=recs.append)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    names = [r["stage"] for r in recs]
    seen = [x for i, x in enumerate(names) if i == 0 or names[i - 1] != x]
    assert seen == ["member %d of %d" % (k, M) for k in range(1, M + 1)], seen
    assert all(r["operation"] == "infer" and r["n_stages"] == M for r in recs)
    assert recs[-1]["done"] == 1


def test_infer_job_result_equals_direct_call(sess):
    """Boundary 49 -> 50 (block 75 F1's oracle): a job through block 50's
    app on the real session ends "done" with the result a direct call gives
    (same seed), and its progress record is block 71's."""
    s, _spikes, _c = sess
    from sbitool import server as SV
    s.set_excluded([])
    direct = s.infer(10.0, 33.0, seed=11)
    app = SV.create_app({"session": s}, "t")
    cl = app.test_client()
    h = {SV.TOKEN_HEADER: "t"}
    jid = cl.post("/api/jobs", data=json.dumps({"engine": "session", "method": "infer",
                                                 "args": {"t0": 10.0, "t1": 33.0, "seed": 11}}),
                  headers=h, content_type="application/json").get_json()["job"]
    for _ in range(600):
        st = cl.get("/api/jobs/" + jid, headers=h).get_json()
        if st["state"] in ("done", "failed"):
            break
        time.sleep(0.1)
    assert st["state"] == "done", st
    assert SV.decode(st["result"]) == json.loads(json.dumps(SV.encode(direct)))
    assert st["progress"]["operation"] == "infer"
