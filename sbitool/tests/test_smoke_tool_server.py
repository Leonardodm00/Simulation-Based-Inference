#!/usr/bin/env python3
"""Smoke test of block 50: the server and the command `view` (specs/SPEC.md
block 50, "Test oracles", checks T50*).

Every check is written from the oracles of the entry, with fake engines
defined here (plain objects with a few methods): no real engine, bundle or
recording is opened. Flask's test client is used throughout, a real socket
once (T50g). Comparisons are exact: the codec must give arrays back bit for
bit, and every other value is a status code, a string or a JSON value.

Every check ends by waiting for the threads it started (the job worker, the
server's thread) and asserts that only the main thread is left; T50g also
asserts that the server's socket is closed.

Checks
    test_t50a_codec      encode / decode: the four dtypes bit for bit, inline arrays, NaN to
                         None, keys, tuples, numpy scalars, the refusals
    test_t50b_access     the token (401), the Host (403), a body that is not an object (400),
                         /api/info
    test_t50c_calls      a call's result through decode; the 404s, the 409 without an engine,
                         ValueError and TypeError to 400, another error to 500
    test_t50d_jobs       queued, running with its progress records in order, done; a job
                         queued behind it and cancelled; the running one not deleted; a call
                         during a job 409 busy; a failed job; the refusals at the POST;
                         KEEP_JOBS
    test_t50e_static     the index without a token, /web/ files, traversals refused
    test_t50f_main       the command's argument errors (2), an engine's refusal (3), a
                         normal start and stop (0)
    test_t50g_socket     serve on port 0: urllib on /api/info with the token, a wrong Host
                         and no token refused, a host other than 127.0.0.1 refused, shutdown
    test_t73c_histogram  block 73: "histogram" in METHODS["workbench"] and /api/info; a
                         call to a fake workbench's histogram gives block 67's result
                         (inline and as an int64 array), its refusal 400
    test_t74d_methods    block 74: "status" and "burst_sizes" in METHODS["workbench"] and
                         /api/info (not long); calls to a fake workbench give its results
                         (the sizes as an int64 array bit for bit) with the arguments sent;
                         a refusal 400
    test_t76e_session_methods
                         block 76: the five new session methods in METHODS["session"] and
                         /api/info (not long), called through the API on block 49's REAL
                         session (its fixture; the one check that opens a real engine,
                         skipped without the Sbi-extractor's checkout): each result the
                         direct call's through the codec; the refusals 400

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_server.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import base64
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import types
import unittest
import urllib.error
import urllib.request

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from sbitool import progress as P      # noqa: E402
from sbitool import server as S        # noqa: E402

SEED = 20261130  # every random number of this file derives from it
TOKEN = "t0ken-of-the-test"
PORT = 8765      # the port the Host check is given in the test client (no socket)
HOST = "127.0.0.1:%d" % PORT
WAIT_S = 10.0    # the longest wait for a thread's step; a pass takes milliseconds
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _no_threads():
    """Waits until only the main thread is left, and asserts it."""
    t_end = time.time() + WAIT_S
    while threading.active_count() > 1 and time.time() < t_end:
        time.sleep(0.01)
    left = [t.name for t in threading.enumerate() if t is not threading.main_thread()]
    assert not left, "threads left: %s" % left


def _until(cond, what):
    t_end = time.time() + WAIT_S
    while not cond():
        if time.time() > t_end:
            raise AssertionError("timed out waiting for %s" % what)
        time.sleep(0.005)


# ------------------------------------------------------------ fake engines

class FakeSession:
    """A session engine's stand-in: a few of METHODS, a private method, and
    methods that block on events the test sets (for the jobs)."""

    def __init__(self):
        rng = np.random.default_rng(SEED)
        self.big = rng.standard_normal(1000).astype(np.float32)
        self.big[7] = np.nan
        self.gates = {}        # (tag, i) -> Event the test sets
        self.started = {}      # tag -> Event the method sets
        self.ends = {}         # tag -> Event the test sets to let it return

    def _events(self, tag, n):
        for i in range(n):
            self.gates[(tag, i)] = threading.Event()
        self.started[tag] = threading.Event()
        self.ends[tag] = threading.Event()

    def describe(self):
        return {"recording": {"electrodes": [{"id": 3, "x": 1.5, "y": float("nan")}]},
                "W": np.int64(40), "window_s": np.float64(0.5), "ok": np.bool_(True),
                "pair": (1, 2.0, None), "small": np.array([[1.0, np.nan], [np.inf, 4.0]]),
                "big": self.big, "rates": {np.int64(12): 1.25, 7: float("-inf")}}

    def spikes(self, t0=None, t1=None, electrodes=None):
        if t0 is not None and t1 is not None and t1 <= t0:
            raise ValueError("the span [%s, %s) is empty\nsecond line" % (t0, t1))
        return {0: [0.1, 0.2]}

    def statistics(self, t0=None, t1=None):
        raise RuntimeError("an engine's bug\nsecond line")

    def excluded(self):
        return [object()]     # a value the codec refuses: a server-side failure

    def _secret(self):
        return "never served"

    def windows(self, tag, n=2, progress=None):
        """Reports n units through a block-71 Reporter, one per gate."""
        clock = [0.0]
        rep = P.Reporter("windows", ["cut", "write"], callback=progress, min_interval_s=0.0,
                         clock=lambda: clock[0])
        rep.start("cut", total=n)       # the first record reaches the job before `started`
        self.started[tag].set()
        for i in range(n):
            if not self.gates[(tag, i)].wait(WAIT_S):
                raise RuntimeError("gate %s %d never opened" % (tag, i))
            clock[0] += 1.0
            rep.update(advance=1, detail={"tag": tag})
        if not self.ends[tag].wait(WAIT_S):
            raise RuntimeError("end %s never set" % tag)
        rep.start("write", total=1)
        rep.finish()
        return {"tag": tag, "big": self.big}

    def infer(self, i=0, fail=False, progress=None):
        if fail:
            raise ValueError("the windows are not made: call windows")
        assert callable(progress)
        return i


class FakeWorkbench:
    def recordings(self):
        return [{"name": "a", "open": False}]


def _app(session=True, workbench=False, port=PORT, web_root=None):
    eng = {"session": FakeSession() if session else None,
           "workbench": FakeWorkbench() if workbench else None}
    app = S.create_app(eng, TOKEN, web_root=web_root, port=port)
    return app, app.test_client(), eng


def _hdr(token=TOKEN, host=HOST):
    h = {}
    if token is not None:
        h["X-Sbitool-Token"] = token
    if host is not None:
        h["Host"] = host
    return h


def _post(c, url, body, **kw):
    return c.post(url, data=json.dumps(body), content_type="application/json",
                  headers=_hdr(**kw))


def _get(c, url, **kw):
    return c.get(url, headers=_hdr(**kw))


def _body(r):
    return json.loads(r.get_data(as_text=True))


# ------------------------------------------------------------------ checks

def test_t50a_codec():
    rng = np.random.default_rng(SEED)
    n = 3 * S.INLINE_MAX
    arrays = {
        "float32": rng.standard_normal((3, n // 3)).astype(np.float32),
        "float64": rng.standard_normal(n),
        "int64": rng.integers(-2**62, 2**62, size=n, dtype=np.int64),
        "bool": rng.random((n // 2, 2)) < 0.5,
    }
    arrays["float32"][0, 1] = np.nan
    arrays["float64"][5] = -np.inf
    wire = {"float32": "<f4", "float64": "<f8", "int64": "<i8", "bool": "|u1"}
    for name, a in arrays.items():
        e = S.encode(a)
        text = json.dumps(e, allow_nan=False)
        assert e["__ndarray__"] is True and e["dtype"] == wire[name], (name, e["dtype"])
        assert e["shape"] == list(a.shape), name
        back = S.decode(json.loads(text))
        assert back.dtype == a.dtype and back.shape == a.shape, (name, back.dtype, back.shape)
        assert back.tobytes() == a.tobytes(), "%s not bit for bit" % name
        assert back.flags.writeable, name
    # NaN kept in the bytes of a large float array
    assert np.isnan(S.decode(S.encode(arrays["float32"]))[0, 1])
    # the other dtypes travel in the four wire dtypes
    for a, d in ((np.arange(n, dtype=np.int16), "<i8"), (np.arange(n, dtype=np.uint32), "<i8"),
                 (np.linspace(0, 1, n).astype(np.float16), "<f8"),
                 (np.arange(n, dtype=">f8"), "<f8")):
        e = S.encode(a)
        assert e["dtype"] == d, (a.dtype, e["dtype"])
        assert np.array_equal(S.decode(e), a.astype(np.dtype(d))), a.dtype
    # the bytes are C-order little-endian (an F-order input is sent as C order)
    f = np.asfortranarray(np.arange(n, dtype=np.float64).reshape(3, n // 3))
    raw = base64.b64decode(S.encode(f)["b64"])
    assert raw == np.ascontiguousarray(f).astype("<f8").tobytes()
    # inline: at most INLINE_MAX elements; NaN and inf to None
    assert S.encode(np.arange(S.INLINE_MAX, dtype=float)) == [float(i) for i in range(S.INLINE_MAX)]
    assert isinstance(S.encode(np.arange(S.INLINE_MAX + 1)), dict)
    assert S.encode(np.array([[1.0, np.nan], [2.0, 4.0]])) == [[1.0, None], [2.0, 4.0]]
    # a small float array that holds an infinity: base64, so that +inf, -inf and NaN stay apart
    small = np.array([[1.0, np.nan], [np.inf, -np.inf]])
    e = S.encode(small)
    assert isinstance(e, dict) and e["dtype"] == "<f8" and e["shape"] == [2, 2], e
    back = S.decode(e)
    assert back[1, 0] == np.inf and back[1, 1] == -np.inf and np.isnan(back[0, 1]) and back[0, 0] == 1.0
    assert S.encode(np.array([1, 2])) == [1, 2] and S.encode(np.array([np.inf], dtype=np.float32))["dtype"] == "<f4"
    assert S.encode(np.array([True, False])) == [True, False]
    assert S.encode(np.float32(2.5)) == 2.5 and type(S.encode(np.float32(2.5))) is float
    assert S.encode(np.int32(-3)) == -3 and type(S.encode(np.int32(-3))) is int
    assert S.encode(np.bool_(True)) is True
    assert S.encode(np.float64("nan")) is None and S.encode(float("-inf")) is None
    x = {1: (np.int64(2), {"a": [float("nan"), np.uint8(7)]}), "k": None, np.int64(5): "s"}
    e = S.encode(x)
    assert e == {"1": [2, {"a": [None, 7]}], "k": None, "5": "s"}, e
    json.dumps(e, allow_nan=False)
    assert S.decode(e) == e
    # refusals
    refused = [object(), {1.5: 1}, {(1, 2): 1}, {True: 1}, {1, 2}, b"bytes", 1 + 2j,
               np.zeros(S.INLINE_MAX + 1, dtype=complex), np.array(["x"] * (S.INLINE_MAX + 1)),
               np.full(S.INLINE_MAX + 1, 2**64 - 1, dtype=np.uint64), [np.datetime64("2026")]]
    for bad in refused:
        try:
            S.encode(bad)
        except S.ServerError:
            pass
        else:
            raise AssertionError("encode accepted %r" % (bad,))
    assert issubclass(S.ServerError, ValueError)
    good = S.encode(arrays["float64"])
    bad_decodes = [dict(good, dtype="<f2"), dict(good, shape=[n + 1]), dict(good, shape="x"),
                   dict(good, b64="***"), dict(good, shape=[-1])]
    for bad in bad_decodes:
        try:
            S.decode(bad)
        except S.ServerError:
            pass
        else:
            raise AssertionError("decode accepted %r" % ({k: bad[k] for k in ("dtype", "shape")},))
    _no_threads()
    print("[T50a] 4 dtypes bit for bit (NaN, inf kept), 4 more dtypes to the wire's, C order; "
          "inline at <= %d with NaN/inf to None; keys, tuples, scalars; %d encode and %d decode "
          "refusals" % (S.INLINE_MAX, len(refused), len(bad_decodes)))


def test_t50b_access():
    app, c, _ = _app(session=True, workbench=False)
    assert _get(c, "/api/info", token=None).status_code == 401
    assert _get(c, "/api/info", token="wrong").status_code == 401
    assert _get(c, "/api/info", token=TOKEN + "x").status_code == 401
    assert _get(c, "/api/info", token="").status_code == 401
    assert _get(c, "/api/nothing", token=None).status_code == 401     # before any routing
    assert _post(c, "/api/call/session/spikes", {}, token=None).status_code == 401
    r = _get(c, "/api/info", host="evil.example:%d" % PORT)
    assert r.status_code == 403, r.status_code
    assert _get(c, "/api/info", host="127.0.0.1:%d" % (PORT + 1)).status_code == 403
    assert _get(c, "/api/info", host="127.0.0.1").status_code == 403
    assert _get(c, "/api/info", host=None).status_code == 403       # the client's own "localhost"
    assert _get(c, "/api/info", host="localhost:%d" % PORT).status_code == 200
    r = _get(c, "/api/info")
    assert r.status_code == 200 and r.mimetype == "application/json"
    info = _body(r)
    from sbitool import __version__
    from sbitool import server_project as SP
    assert info == {"version": __version__, "engines": {"workbench": False, "session": True},
                    "methods": {k: list(v) for k, v in S.METHODS.items()},
                    "long": {k: list(v) for k, v in S.LONG.items()},
                    "access": SP.ACCESS,        # block 93's three
                    "cancellable": {k: list(v) for k, v in SP.CANCELLABLE.items()},
                    "project": None}, info
    # without a port, no Host check
    _, c2, _ = _app(port=None)
    assert _get(c2, "/api/info", host="anything:1").status_code == 200
    # a POST body that is not a JSON object
    for data in ("[1, 2]", "3", "not json", ""):
        r = c.post("/api/call/session/spikes", data=data, content_type="application/json",
                   headers=_hdr())
        assert r.status_code == 400, (data, r.status_code)
        assert "JSON object" in _body(r)["error"]
    r = c.post("/api/jobs", data="[]", headers=_hdr())
    assert r.status_code == 400
    _no_threads()
    print("[T50b] 401 x6 (missing, wrong, longer, empty token; before routing; on a POST); "
          "403 x4 (foreign name, other port, no port, the client's default Host); info as "
          "written; no Host check without a port; 400 x5 on bodies that are not objects")


def test_t50c_calls():
    app, c, eng = _app(session=True, workbench=False)
    sess = eng["session"]
    r = _post(c, "/api/call/session/describe", {})
    assert r.status_code == 200, r.get_data(as_text=True)
    got = S.decode(_body(r))["result"]
    assert got["big"].dtype == np.float32 and got["big"].tobytes() == sess.big.tobytes()
    assert got["small"].shape == (2, 2) and got["small"][1, 0] == np.inf and np.isnan(got["small"][0, 1])
    assert got["small"][0, 0] == 1.0 and got["small"][1, 1] == 4.0
    assert got["recording"] == {"electrodes": [{"id": 3, "x": 1.5, "y": None}]}
    assert got["W"] == 40 and got["window_s"] == 0.5 and got["ok"] is True
    assert got["pair"] == [1, 2.0, None]
    assert got["rates"] == {"12": 1.25, "7": None}
    r = _post(c, "/api/call/session/spikes", {"t0": 0.0, "t1": 1.0})
    assert r.status_code == 200 and _body(r) == {"result": {"0": [0.1, 0.2]}}
    # 404: unknown engine, a method outside METHODS (a private one included), a listed one
    # the engine does not have
    for url in ("/api/call/nothing/describe", "/api/call/session/_secret",
                "/api/call/session/__init__", "/api/call/session/recordings",
                "/api/call/session/bursts"):
        r = _post(c, url, {})
        assert r.status_code == 404, (url, r.status_code)
        assert "error" in _body(r)
    # 409: no workbench
    r = _post(c, "/api/call/workbench/recordings", {})
    assert r.status_code == 409 and _body(r) == {"error": "no workbench is open"}, _body(r)
    # ValueError -> 400 with its first line; TypeError -> 400
    r = _post(c, "/api/call/session/spikes", {"t0": 2.0, "t1": 1.0})
    assert r.status_code == 400 and _body(r) == {"error": "the span [2.0, 1.0) is empty"}
    r = _post(c, "/api/call/session/spikes", {"nope": 1})
    assert r.status_code == 400 and "nope" in _body(r)["error"], _body(r)
    # another exception -> 500 "<type>: <first line>", traceback on stderr
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        r = _post(c, "/api/call/session/statistics", {})
        r2 = _post(c, "/api/call/session/excluded", {})
    assert r.status_code == 500 and _body(r) == {"error": "RuntimeError: an engine's bug"}
    assert "Traceback" in err.getvalue() and "an engine's bug" in err.getvalue()
    assert r2.status_code == 500 and _body(r2)["error"].startswith("ServerError: ")
    _no_threads()
    print("[T50c] describe through decode: float32 x1000 bit for bit, inline 2x2 with NaN/inf "
          "to None, int keys to str, nested, tuple; 404 x5; 409 no workbench; 400 ValueError "
          "(first line) and TypeError; 500 RuntimeError with traceback on stderr; an unsendable "
          "result 500")


def test_t50d_jobs():
    app, c, eng = _app(session=True, workbench=False)
    sess = eng["session"]
    for tag in ("A", "B", "C"):
        sess._events(tag, 2)

    def job(jid):
        r = _get(c, "/api/jobs/%s" % jid)
        assert r.status_code == 200, r.status_code
        return _body(r)

    # refusals at the POST
    assert _post(c, "/api/jobs", {"engine": "session", "method": "_secret"}).status_code == 404
    assert _post(c, "/api/jobs", {"engine": "x", "method": "windows"}).status_code == 404
    assert _post(c, "/api/jobs", {"engine": "workbench", "method": "detect"}).status_code == 409
    assert _post(c, "/api/jobs", {"engine": "session"}).status_code == 400
    assert _post(c, "/api/jobs", {"engine": "session", "method": "windows",
                                  "args": [1]}).status_code == 400
    assert _post(c, "/api/jobs", {"engine": "session", "method": "windows",
                                  "args": {"progress": 1}}).status_code == 400
    assert _get(c, "/api/jobs/999").status_code == 404
    assert c.delete("/api/jobs/999", headers=_hdr()).status_code == 404

    r = _post(c, "/api/jobs", {"engine": "session", "method": "windows", "args": {"tag": "A"}})
    assert r.status_code == 202, r.status_code
    a = _body(r)["job"]
    assert sess.started["A"].wait(WAIT_S)
    ja = job(a)
    assert ja["state"] == "running" and ja["engine"] == "session" and ja["method"] == "windows"
    seen = [ja["progress"]]
    assert seen[0]["stage"] == "cut" and seen[0]["done"] == 0, seen[0]
    b = _body(_post(c, "/api/jobs", {"engine": "session", "method": "windows",
                                     "args": {"tag": "B"}}))["job"]
    cc = _body(_post(c, "/api/jobs", {"engine": "session", "method": "windows",
                                      "args": {"tag": "C"}}))["job"]
    assert job(b)["state"] == "queued" and job(cc)["state"] == "queued"
    assert job(b)["progress"] is None
    # a call during a job: 409 busy with the running job's id
    r = _post(c, "/api/call/session/spikes", {})
    assert r.status_code == 409 and _body(r) == {"error": "busy", "job": a}, _body(r)
    # the running one cannot be deleted; a queued one is cancelled
    r = c.delete("/api/jobs/%s" % a, headers=_hdr())
    assert r.status_code == 409 and _body(r)["job"] == a and "running" in _body(r)["error"]
    r = c.delete("/api/jobs/%s" % cc, headers=_hdr())
    assert r.status_code == 200 and job(cc)["state"] == "cancelled"
    # progress records in order
    for i in range(2):
        sess.gates[("A", i)].set()
        _until(lambda: job(a)["progress"]["done"] == i + 1, "A's unit %d" % (i + 1))
        seen.append(job(a)["progress"])
    assert [s["done"] for s in seen] == [0, 1, 2] and all(s["total"] == 2 for s in seen)
    assert seen[-1]["detail"] == {"tag": "A"} and seen[-1]["remaining_s"] == 0.0
    sess.ends["A"].set()
    _until(lambda: job(a)["state"] == "done", "A done")
    ja = job(a)
    assert ja["progress"]["stage"] == "write" and ja["progress"]["stage_index"] == 2
    res = S.decode(ja["result"])
    assert res["tag"] == "A" and res["big"].tobytes() == sess.big.tobytes()
    # B now runs (C was cancelled: never started)
    assert sess.started["B"].wait(WAIT_S)
    assert job(b)["state"] == "running"
    for i in range(2):
        sess.gates[("B", i)].set()
    sess.ends["B"].set()
    _until(lambda: job(b)["state"] == "done", "B done")
    assert not sess.started["C"].is_set()
    # the listing: no results
    listing = _body(_get(c, "/api/jobs"))["jobs"]
    assert [j["job"] for j in listing] == [a, b, cc]
    assert [j["state"] for j in listing] == ["done", "done", "cancelled"]
    assert all("result" not in j for j in listing)
    # a finished job is forgotten
    assert c.delete("/api/jobs/%s" % a, headers=_hdr()).status_code == 200
    assert _get(c, "/api/jobs/%s" % a).status_code == 404
    # a failed job: its error's first line
    f = _body(_post(c, "/api/jobs", {"engine": "session", "method": "infer",
                                     "args": {"fail": True}}))["job"]
    _until(lambda: job(f)["state"] == "failed", "the failed job")
    assert job(f)["error"] == "the windows are not made: call windows" and "result" not in job(f)
    # the call is free again once no job is queued or running
    _no_threads()
    assert _post(c, "/api/call/session/spikes", {}).status_code == 200
    # KEEP_JOBS: the last 32 finished are kept
    ids = [_body(_post(c, "/api/jobs", {"engine": "session", "method": "infer",
                                        "args": {"i": i}}))["job"]
           for i in range(S.KEEP_JOBS + 2)]
    _until(lambda: _get(c, "/api/jobs/%s" % ids[-1]).status_code == 200
           and job(ids[-1])["state"] == "done", "the last quick job")
    kept = [j["job"] for j in _body(_get(c, "/api/jobs"))["jobs"]]
    assert kept == ids[-S.KEEP_JOBS:], (len(kept), kept[:3])
    assert job(ids[-1])["result"] == S.KEEP_JOBS + 1
    _no_threads()
    print("[T50d] 6 POST refusals; A running with records done 0,1,2 (then stage 2 at the "
          "end), done with its float32 result bit for bit; B queued behind it then done; C "
          "cancelled and never run; running A not deleted (409); a call during A 409 busy "
          "with A's id; a finished job forgotten; a failed job's first line; %d quick jobs, "
          "the last %d kept; worker thread gone" % (S.KEEP_JOBS + 2, S.KEEP_JOBS))


def test_t50e_static():
    root = _tmpdir("web")
    web = os.path.join(root, "web")
    os.makedirs(os.path.join(web, "js"))
    with open(os.path.join(web, "index.html"), "w") as fh:
        fh.write("<p>the index</p>\n")
    with open(os.path.join(web, "js", "app.js"), "w") as fh:
        fh.write("var x = 1;\n")
    with open(os.path.join(root, "secret.txt"), "w") as fh:
        fh.write("secret\n")
    _, c, _ = _app(web_root=web)
    r = c.get("/")
    assert r.status_code == 200 and r.get_data(as_text=True) == "<p>the index</p>\n"
    r.close()
    r = c.get("/web/js/app.js")
    assert r.status_code == 200 and r.get_data(as_text=True) == "var x = 1;\n"
    r.close()
    for url in ("/web/../secret.txt", "/web/%2e%2e/secret.txt", "/web/..%2fsecret.txt",
                "/web/js/../../secret.txt", "/web/missing.js", "/static/x"):
        r = c.get(url, follow_redirects=True)
        assert r.status_code == 404, (url, r.status_code)
        assert b"secret" not in r.get_data()
    # the package's own web/ folder by default
    _, c2, _ = _app()
    r = c2.get("/")
    assert r.status_code == 200 and b"sbitool" in r.get_data()
    r.close()
    _no_threads()
    print("[T50e] index and /web/js/app.js without a token; 6 paths refused 404 (4 traversals, "
          "a missing file, Flask's /static); the package's index by default")


class _Refusing:
    def __init__(self, *a, **k):
        raise ValueError("the folder holds no recording the adapter reads")


class _Built:
    calls = []

    def __init__(self, *a, **k):
        _Built.calls.append((a, k))


class _FakeServer:
    def __init__(self):
        self.closed = False

    def serve_forever(self):
        raise KeyboardInterrupt

    def server_close(self):
        self.closed = True


def _run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = S.main(argv)
    return code, out.getvalue(), err.getvalue()


def test_t50f_main():
    import sbitool
    from sbitool import session
    # no engine at all is no longer an error (block 93: no project open yet)
    errors = [["--port", "x"], ["--adapter", "x"], ["--recordings", "d"], ["--bundle", "b.zip"],
              ["--bundle", "b.zip", "--recording", "r"],
              ["--recording", "r", "--recordings", "d", "--adapter", "x"],
              ["--recordings", "d", "--adapter", "x", "--port", "70000"],
              ["--recordings", "d", "--adapter", "x", "--port", "nan"],
              ["--recordings", "d", "--adapter", "x", "--option", "noequals"],
              ["--recordings", "d", "--adapter", "x", "--unknown"],
              ["--bundle", "b", "--recording", "r", "--adapter", "x", "--option", "k=1"]]
    for argv in errors:
        code, out, err = _run_main(argv)
        assert code == 2, (argv, code, err)
        assert err.startswith("sbitool view: "), (argv, err)
    fake_wb = types.ModuleType("sbitool.workbench")
    saved = (sys.modules.get("sbitool.workbench"), getattr(sbitool, "workbench", None),
             session.Session, S.serve)
    served = []

    def fake_serve(app, host="127.0.0.1", port=0):
        served.append((app, host, port))
        return _FakeServer(), "http://127.0.0.1:5"

    try:
        sys.modules["sbitool.workbench"] = fake_wb
        sbitool.workbench = fake_wb
        fake_wb.Workbench = _Refusing
        code, out, err = _run_main(["--recordings", "d", "--adapter", "x", "--no-browser"])
        assert code == 3 and "no recording" in err, (code, err)
        session.Session = _Refusing
        fake_wb.Workbench = _Built
        code, out, err = _run_main(["--recordings", "d", "--adapter", "x", "--bundle", "b",
                                    "--recording", "r", "--no-browser"])
        assert code == 3, (code, err)
        # a normal start: the engines built with their arguments, the line printed, 0 at the end
        session.Session = _Built
        S.serve = fake_serve
        _Built.calls[:] = []
        code, out, err = _run_main(["--recordings", "d", "--adapter", "x", "--pattern", "*.h5",
                                    "--option", "grid=[2,3]", "--bundle", "b", "--recording",
                                    "r", "--recording-option", "a=1", "--port", "0",
                                    "--no-browser"])
        assert code == 0, (code, err)
        assert _Built.calls == [(("d", "x"), {"pattern": "*.h5", "options": {"grid": (2, 3)}}),
                                (("b", "r", "x"), {"options": {"a": 1}})], _Built.calls
        assert served[0][1:] == ("127.0.0.1", 0)
        token = served[0][0].extensions["sbitool"].token.decode()
        assert out == "sbitool view: http://127.0.0.1:5/?token=%s\n" % token, out
        assert len(token) >= 43, token      # token_urlsafe(32): 32 bytes, 43 characters
        # the browser opened unless --no-browser
        import webbrowser
        opened = []
        saved_open = webbrowser.open
        webbrowser.open = opened.append
        try:
            code, out, err = _run_main(["--bundle", "b", "--recording", "r",
                                        "--recording-adapter", "y"])
        finally:
            webbrowser.open = saved_open
        assert code == 0 and opened == [out.split(": ", 1)[1].strip()], (opened, out)
        assert _Built.calls[-1] == (("b", "r", "y"), {"options": {}})
        assert served[-1][0].extensions["sbitool"].engines["workbench"] is None
    finally:
        if saved[0] is None:
            sys.modules.pop("sbitool.workbench", None)
        else:
            sys.modules["sbitool.workbench"] = saved[0]
        if saved[1] is None:
            if hasattr(sbitool, "workbench"):
                del sbitool.workbench
        else:
            sbitool.workbench = saved[1]
        session.Session, S.serve = saved[2], saved[3]
    # through python3 -m sbitool's dispatcher
    from sbitool import __main__ as cli
    with contextlib.redirect_stderr(io.StringIO()):
        assert cli.main(["view", "--recordings", "d"]) == 2
    _no_threads()
    print("[T50f] %d argument errors exit 2; a workbench's and a session's refusal exit 3; a "
          "normal start builds both engines with their arguments (options parsed as `windows` "
          "parses them), prints the address with a 43-character token, opens the browser only "
          "without --no-browser, exits 0" % len(errors))


def test_t50g_socket():
    app, _, _ = _app(session=True, port=None)
    for bad in ("0.0.0.0", "192.168.1.2", "example.org"):
        try:
            S.serve(app, host=bad)
        except S.ServerError:
            pass
        else:
            raise AssertionError("serve accepted the host %r" % bad)
    server, url = S.serve(app, "127.0.0.1", 0)
    port = server.server_port
    assert port > 0 and url == "http://127.0.0.1:%d" % port
    assert app.extensions["sbitool"].port == port
    t = threading.Thread(target=server.serve_forever, name="test-server")
    t.start()
    codes = {}
    try:
        def fetch(headers):
            req = urllib.request.Request(url + "/api/info", headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=WAIT_S) as r:
                    return r.status, json.loads(r.read().decode())
            except urllib.error.HTTPError as exc:
                exc.close()
                return exc.code, None
        codes["token"], info = fetch({"X-Sbitool-Token": TOKEN})
        codes["no token"], _ = fetch({})
        codes["wrong Host"], _ = fetch({"X-Sbitool-Token": TOKEN, "Host": "evil.example:%d" % port})
        codes["localhost Host"], _ = fetch({"X-Sbitool-Token": TOKEN, "Host": "localhost:%d" % port})
        with urllib.request.urlopen(url + "/", timeout=WAIT_S) as r:
            codes["index"] = r.status
    finally:
        server.shutdown()
        server.server_close()
        t.join(WAIT_S)
    assert codes == {"token": 200, "no token": 401, "wrong Host": 403, "localhost Host": 200,
                     "index": 200}, codes
    assert info["engines"] == {"workbench": False, "session": True}
    assert server.socket.fileno() == -1, "the socket is still open"
    _no_threads()
    print("[T50g] 3 hosts refused; served on port %d: info 200 with the token, 401 without, "
          "403 for a foreign Host, 200 for localhost:<port>, the index 200; shut down, socket "
          "closed, no thread left" % port)


def test_t73c_histogram():
    from sbitool import analysis as AN
    rng = np.random.default_rng([SEED, 73])
    values = list(rng.lognormal(0.0, 1.0, size=500)) + [None]

    class FakeHistWorkbench:
        """A workbench's stand-in for the histogram: block 67's function on fixed values."""
        def __init__(self):
            self.calls = []

        def histogram(self, stat, t0=None, t1=None, bins=20):
            self.calls.append((stat, t0, t1, bins))
            if stat != "rate_hz":
                raise ValueError("unknown statistic %r\nsecond line" % (stat,))
            return AN.histogram(values, bins=bins)

    assert "histogram" in S.METHODS["workbench"] and "histogram" not in S.LONG["workbench"]
    fake = FakeHistWorkbench()
    app = S.create_app({"workbench": fake, "session": None}, TOKEN, port=PORT)
    c = app.test_client()
    info = _body(_get(c, "/api/info"))
    assert "histogram" in info["methods"]["workbench"], info["methods"]
    sent = []
    for body in ({"stat": "rate_hz"}, {"stat": "rate_hz", "t0": 0.5, "t1": 2.0, "bins": 100}):
        r = _post(c, "/api/call/workbench/histogram", body)
        assert r.status_code == 200, r.get_data(as_text=True)
        got = S.decode(_body(r))["result"]
        want = AN.histogram(values, bins=body.get("bins", 20))
        assert got["n"] == want["n"] == 500
        if body.get("bins", 20) > S.INLINE_MAX:       # sent as arrays: bit for bit
            assert got["counts"].dtype == np.int64 and got["edges"].dtype == np.float64
            assert got["counts"].tobytes() == want["counts"].tobytes()
            assert got["edges"].tobytes() == want["edges"].tobytes()
        else:                                          # inline: JSON numbers, equal values
            assert got["counts"] == want["counts"].tolist()
            assert got["edges"] == want["edges"].tolist()
        sent.append(len(want["counts"]))
    assert fake.calls == [("rate_hz", None, None, 20), ("rate_hz", 0.5, 2.0, 100)], fake.calls
    r = _post(c, "/api/call/workbench/histogram", {"stat": "nope"})
    assert r.status_code == 400 and _body(r) == {"error": "unknown statistic 'nope'"}, _body(r)
    _no_threads()
    print("[T73c] histogram listed in METHODS and /api/info; called with %s bins equal to block "
          "67's (inline, then int64 / float64 bit for bit); its ValueError 400" % sent)


def test_t74d_methods():
    rng = np.random.default_rng([SEED, 74])
    sizes = {e: rng.integers(3, 30, size=k).astype(np.int64) for e, k in ((1, 4), (2, 0), (5, 300))}
    status = {"scope": "span", "span": [0.5, 2.0], "status": {1: "ok", 2: "hand", 5: "above"},
              "rate_hz": {1: 2.0, 2: 0.0, 5: 40.5}, "counts": {"ok": 1, "hand": 1, "below": 0,
                                                              "above": 1}}

    class FakeStatusWorkbench:
        """A workbench's stand-in for block 74's two methods."""
        def __init__(self):
            self.calls = []

        def status(self):
            self.calls.append(("status",))
            return {k: (dict(v) if isinstance(v, dict) else v) for k, v in status.items()}

        def burst_sizes(self, t0=None, t1=None, electrodes=None):
            self.calls.append(("burst_sizes", t0, t1, electrodes))
            if electrodes == [99]:
                raise ValueError("the recording 'r' has no electrode(s) [99]")
            return {e: v for e, v in sizes.items() if electrodes is None or e in electrodes}

    for m in ("status", "burst_sizes"):
        assert m in S.METHODS["workbench"] and m not in S.LONG["workbench"], m
    fake = FakeStatusWorkbench()
    app = S.create_app({"workbench": fake, "session": None}, TOKEN, port=PORT)
    c = app.test_client()
    info = _body(_get(c, "/api/info"))
    for m in ("status", "burst_sizes"):
        assert m in info["methods"]["workbench"], info["methods"]
    r = _post(c, "/api/call/workbench/status", {})
    assert r.status_code == 200, r.get_data(as_text=True)
    got = S.decode(_body(r))["result"]
    want = S.decode(json.loads(json.dumps(S.encode(status))))
    assert got == want, (got, want)
    assert got["scope"] == "span" and got["span"] == [0.5, 2.0] and got["counts"]["above"] == 1
    assert {str(k): v for k, v in got["status"].items()} == {"1": "ok", "2": "hand",
                                                              "5": "above"}, got["status"]
    r = _post(c, "/api/call/workbench/burst_sizes", {"t0": 0.5, "t1": 2.0})
    assert r.status_code == 200, r.get_data(as_text=True)
    got = {str(k): v for k, v in S.decode(_body(r))["result"].items()}
    assert set(got) == {"1", "2", "5"}, got
    for e, v in sizes.items():
        g = got[str(e)]
        if v.size > S.INLINE_MAX:
            assert g.dtype == np.int64 and g.tobytes() == v.tobytes()
        else:
            assert list(g) == v.tolist()
    r = _post(c, "/api/call/workbench/burst_sizes", {"electrodes": [99]})
    assert r.status_code == 400 and "99" in _body(r)["error"], _body(r)
    assert fake.calls == [("status",), ("burst_sizes", 0.5, 2.0, None),
                          ("burst_sizes", None, None, [99])], fake.calls
    _no_threads()
    print("[T74d] status and burst_sizes listed in METHODS and /api/info (not long); called "
          "through the API with their arguments, results as sent (300 sizes int64 bit for bit); "
          "a refusal 400")


def _same(a, b, where="result"):
    """a and b equal: arrays by dtype, shape and bytes; dicts and lists
    element by element; everything else by ==."""
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        a, b = np.asarray(a), np.asarray(b)
        assert a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), where
    elif isinstance(a, dict):
        assert isinstance(b, dict) and sorted(map(str, a)) == sorted(map(str, b)), where
        bb = {str(k): v for k, v in b.items()}
        for k, v in a.items():
            _same(v, bb[str(k)], "%s.%s" % (where, k))
    elif isinstance(a, (list, tuple)):
        assert isinstance(b, (list, tuple)) and len(a) == len(b), where
        for i, (u, v) in enumerate(zip(a, b)):
            _same(u, v, "%s[%d]" % (where, i))
    else:
        assert a == b, (where, a, b)


def test_t76e_session_methods():
    """T76e (block 76): the five methods in METHODS["session"] and
    /api/info (not long), called through the API on the real session of
    block 49's fixture: each result is the direct call's through the codec;
    without an inference 400 with the session's refusal."""
    new = ("inferred", "window_posteriors", "window_posterior", "model", "reproduce")
    for m in new:
        assert m in S.METHODS["session"] and m not in S.LONG["session"], m
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or "
                                "SBIX_CLONE): %s" % exc)
    from sbitool.tests import test_smoke_tool_session as T49
    try:
        sess = T49._session()
        app = S.create_app({"workbench": None, "session": sess}, TOKEN, port=PORT)
        c = app.test_client()
        info = _body(_get(c, "/api/info"))
        for m in new:
            assert m in info["methods"]["session"], info["methods"]
        r = _post(c, "/api/call/session/inferred", {})
        assert r.status_code == 200 and S.decode(_body(r))["result"] is None, _body(r)
        for m, args in (("window_posteriors", {}), ("window_posterior", {"row": 0}),
                        ("reproduce", {})):
            r = _post(c, "/api/call/session/" + m, args)
            assert r.status_code == 400, (m, r.status_code)
            assert "no inference: run infer first" in _body(r)["error"], _body(r)
        # `excluded` is a property of the session: read as a value, no argument
        r = _post(c, "/api/call/session/excluded", {})
        assert r.status_code == 200 and S.decode(_body(r))["result"] == sess.excluded == [], _body(r)
        r = _post(c, "/api/call/session/excluded", {"ids": [1]})
        assert r.status_code == 400 and "takes no argument" in _body(r)["error"], (r.status_code, _body(r))
        M = int(sess._bundle.manifest["M"])
        sess.infer(n_post=2 * M, seed=3)
        calls = (("inferred", {}, sess.inferred),
                 ("window_posteriors", {}, sess.window_posteriors),
                 ("window_posterior", {"row": 1, "max_draws": 3},
                  lambda: sess.window_posterior(1, max_draws=3)),
                 ("model", {}, sess.model),
                 ("reproduce", {"out_dir": "X"}, lambda: sess.reproduce(out_dir="X")))
        for m, args, direct in calls:
            r = _post(c, "/api/call/session/" + m, args)
            assert r.status_code == 200, (m, r.status_code, r.get_data(as_text=True)[:500])
            got = S.decode(_body(r))["result"]
            want = S.decode(json.loads(json.dumps(S.encode(direct()))))
            _same(got, want, m)
        r = _post(c, "/api/call/session/window_posterior", {"row": 99})
        assert r.status_code == 400 and "99" in _body(r)["error"], _body(r)
        _no_threads()
    finally:
        T49._cleanup()
    print("[T76e] inferred, window_posteriors, window_posterior, model, reproduce listed in "
          "METHODS and /api/info (not long); on block 49's real session each call through the "
          "API equals the direct call through the codec; without an inference and for a bad "
          "row: 400 with the session's refusal")


CHECKS = [("test_t50a_codec", test_t50a_codec),
          ("test_t50b_access", test_t50b_access),
          ("test_t50c_calls", test_t50c_calls),
          ("test_t50d_jobs", test_t50d_jobs),
          ("test_t50e_static", test_t50e_static),
          ("test_t50f_main", test_t50f_main),
          ("test_t50g_socket", test_t50g_socket),
          ("test_t73c_histogram", test_t73c_histogram),
          ("test_t74d_methods", test_t74d_methods),
          ("test_t76e_session_methods", test_t76e_session_methods)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except NotImplementedError as exc:
                bad += 1
                rows.append((name, "TODO", str(exc), time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError as exc:
                bad += 1
                rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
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
