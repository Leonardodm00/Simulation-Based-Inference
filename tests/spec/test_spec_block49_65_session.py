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
