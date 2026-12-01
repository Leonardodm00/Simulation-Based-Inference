"""Spec tests for block 50 (sbitool.server), written from SPEC block 50 before
the module was read, with Flask's test client and fake engines, plus the
boundary with the real engines' signatures (blocks 49 and 68): every method
in LONG is run by the job worker with `progress=` (SPEC block 50, "made with
progress= a callable"), so every LONG method of the real engine classes must
accept that argument.

Run: python3 -m pytest -q tests/spec/test_spec_block50_server.py
"""

import base64
import inspect
import json
import os
import sys
import threading
import time

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

flask = pytest.importorskip("flask")

from sbitool import server as SV  # noqa: E402

TOKEN = "tok-123"


class Fake:
    def __init__(self):
        self.release = threading.Event()
        self.started = threading.Event()
        self.calls = 0

    def describe(self):
        self.calls += 1
        return {"a": np.arange(1000, dtype=np.float32) / 7, 3: (1, np.float64(np.nan)),
                "small": np.array([1.0, np.nan, 2.0])}

    def statistics(self, t0=None, t1=None):
        raise ValueError("a refusal\nsecond line")

    def spikes(self, t0=None, t1=None, electrodes=None):
        raise RuntimeError("internal")

    def infer(self, x=1, progress=None):
        self.started.set()
        progress({"operation": "infer", "done": 1})
        self.release.wait(10)
        progress({"operation": "infer", "done": 2})
        return {"x": x}

    def windows(self, progress=None):
        return {"n": 0}

    def _private(self):
        return 1


def _client(engines, port=None):
    app = SV.create_app(engines, TOKEN, port=port)
    return app, app.test_client()


def _post(c, path, body, token=TOKEN, host=None):
    headers = {SV.TOKEN_HEADER: token} if token is not None else {}
    if host:
        headers["Host"] = host
    return c.post(path, data=json.dumps(body), headers=headers, content_type="application/json")


def test_token_and_host():
    app, c = _client({"session": Fake()}, port=5555)
    assert c.get("/api/info").status_code == 401
    assert c.get("/api/info", headers={SV.TOKEN_HEADER: "wrong"}).status_code == 401
    r = c.get("/api/info", headers={SV.TOKEN_HEADER: TOKEN, "Host": "evil.com:5555"})
    assert r.status_code == 403
    r = c.get("/api/info", headers={SV.TOKEN_HEADER: TOKEN, "Host": "127.0.0.1:5555"})
    assert r.status_code == 200
    info = r.get_json()
    assert info["engines"] == {"workbench": False, "session": True}
    assert info["long"]["session"] == ["windows", "infer"]
    r = c.get("/api/info", headers={SV.TOKEN_HEADER: TOKEN, "Host": "localhost:5555"})
    assert r.status_code == 200


def test_call_codec_and_statuses():
    fake = Fake()
    app, c = _client({"session": fake})
    r = _post(c, "/api/call/session/describe", {})
    assert r.status_code == 200
    val = SV.decode(r.get_json()["result"])
    np.testing.assert_array_equal(val["a"], np.arange(1000, dtype=np.float32) / 7)
    assert val["a"].dtype == np.float32
    assert val["3"] == [1, None]
    assert val["small"] == [1.0, None, 2.0]
    assert _post(c, "/api/call/session/statistics", {}).status_code == 400
    assert _post(c, "/api/call/session/statistics", {}).get_json()["error"] == "a refusal"
    assert _post(c, "/api/call/session/describe", {"bogus": 1}).status_code == 400   # TypeError
    r = _post(c, "/api/call/session/spikes", {})
    assert r.status_code == 500 and r.get_json()["error"].startswith("RuntimeError")
    assert _post(c, "/api/call/session/_private", {}).status_code == 404
    assert _post(c, "/api/call/session/nope", {}).status_code == 404
    assert _post(c, "/api/call/nope/describe", {}).status_code == 404
    assert _post(c, "/api/call/workbench/describe", {}).status_code == 409
    r = c.post("/api/call/session/describe", data="[1]", headers={SV.TOKEN_HEADER: TOKEN},
               content_type="application/json")
    assert r.status_code == 400


def test_jobs_progress_busy_cancel():
    fake = Fake()
    app, c = _client({"session": fake})
    r = _post(c, "/api/jobs", {"engine": "session", "method": "infer", "args": {"x": 5}})
    assert r.status_code == 202
    j1 = r.get_json()["job"]
    assert fake.started.wait(5)
    r2 = _post(c, "/api/jobs", {"engine": "session", "method": "windows", "args": {}})
    j2 = r2.get_json()["job"]
    st = c.get("/api/jobs/" + j1, headers={SV.TOKEN_HEADER: TOKEN}).get_json()
    assert st["state"] == "running" and st["progress"]["done"] == 1
    r = _post(c, "/api/call/session/describe", {})
    assert r.status_code == 409 and r.get_json()["job"] == j1
    assert c.delete("/api/jobs/" + j1, headers={SV.TOKEN_HEADER: TOKEN}).status_code == 409
    d = c.delete("/api/jobs/" + j2, headers={SV.TOKEN_HEADER: TOKEN})
    assert d.status_code == 200 and d.get_json()["state"] == "cancelled"
    fake.release.set()
    for _ in range(200):
        st = c.get("/api/jobs/" + j1, headers={SV.TOKEN_HEADER: TOKEN}).get_json()
        if st["state"] == "done":
            break
        time.sleep(0.02)
    assert st["state"] == "done" and st["result"] == {"x": 5} and st["progress"]["done"] == 2
    assert _post(c, "/api/jobs", {"engine": "session", "method": "infer",
                                  "args": {"progress": 1}}).status_code == 400


def test_web_files_and_traversal():
    app, c = _client({"session": Fake()})
    assert c.get("/").status_code == 200
    assert c.get("/web/index.html").status_code == 200
    assert c.get("/web/../server.py").status_code == 404
    assert c.get("/web/%2e%2e/server.py").status_code == 404


def test_encode_decode_dtypes_and_refusals():
    for a in (np.arange(100, dtype=np.float32), np.arange(100, dtype=np.float64) / 3,
              np.arange(100, dtype=np.int64) - 50, np.arange(100) % 2 == 0):
        enc = SV.encode(a)
        json.dumps(enc, allow_nan=False)
        b = SV.decode(json.loads(json.dumps(enc)))
        np.testing.assert_array_equal(a, b)
        assert b.dtype == (a.dtype if a.dtype != np.int64 else np.int64)
    nan = np.full(100, np.nan, dtype=np.float32)
    raw = base64.b64decode(SV.encode(nan)["b64"])
    assert np.all(np.isnan(np.frombuffer(raw, dtype="<f4")))
    for bad in (object(), {(1, 2): 3}, np.array(["a"] * 100), {1.5: 1}):
        with pytest.raises(SV.ServerError):
            SV.encode(bad)


def test_long_methods_of_the_real_engines_accept_progress():
    """Boundary 50 -> 49 / 68: the worker calls fn(**args, progress=...)."""
    from sbitool import session, workbench
    classes = {"session": session.Session, "workbench": workbench.Workbench}
    missing = []
    for eng, methods in SV.LONG.items():
        for m in methods:
            sig = inspect.signature(getattr(classes[eng], m))
            if "progress" not in sig.parameters and not any(
                    p.kind == p.VAR_KEYWORD for p in sig.parameters.values()):
                missing.append("%s.%s" % (eng, m))
    assert missing == [], "LONG methods without a progress argument: %s" % missing


def test_session_long_method_as_a_job():
    """The reproducer of the boundary finding: a real Session's `windows` run
    as a job (the way block 51's api.job runs every LONG method) ends
    failed before the method's body runs."""
    from sbitool import session
    eng = object.__new__(session.Session)          # the method fails at binding, before its body
    app, c = _client({"session": eng})
    jid = _post(c, "/api/jobs", {"engine": "session", "method": "windows", "args": {}}).get_json()["job"]
    for _ in range(200):
        st = c.get("/api/jobs/" + jid, headers={SV.TOKEN_HEADER: TOKEN}).get_json()
        if st["state"] in ("done", "failed"):
            break
        time.sleep(0.02)
    # the engine here is not opened, so its body would fail too; what must not
    # happen is a failure at the call itself, on the server's own argument
    assert "progress" not in st.get("error", ""), st


def test_serve_real_socket():
    import urllib.error
    import urllib.request
    app = SV.create_app({"session": Fake()}, TOKEN)
    server, url = SV.serve(app, "127.0.0.1", 0)
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    try:
        req = urllib.request.Request(url + "/api/info", headers={SV.TOKEN_HEADER: TOKEN})
        assert json.loads(urllib.request.urlopen(req, timeout=5).read())["engines"]["session"]
        port = int(url.rsplit(":", 1)[1])
        req = urllib.request.Request("http://127.0.0.1:%d/api/info" % port,
                                     headers={SV.TOKEN_HEADER: TOKEN, "Host": "attacker:%d" % port})
        with pytest.raises(urllib.error.HTTPError) as ei:
            urllib.request.urlopen(req, timeout=5)
        assert ei.value.code == 403
    finally:
        server.shutdown()
    with pytest.raises(SV.ServerError):
        SV.serve(app, "0.0.0.0", 0)


def test_main_argument_errors():
    assert SV.main([]) == 2
    assert SV.main(["--recordings", "/tmp"]) == 2
    assert SV.main(["--bundle", "x.sbibundle"]) == 2
    assert SV.main(["--recordings", "/nonexistent_dir_d226", "--adapter", "ptrain",
                    "--no-browser"]) == 3
