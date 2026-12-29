#!/usr/bin/env python3
"""Smoke test of block 93: the server over a project (specs/SPEC.md block 93,
section 93.11, checks T93*, and wave E3's rulings).

Flask's test client, real projects in temporary folders, fake engines through
`factory` where a run must wait for the test; a real socket in T93i, T93j and
T93m. Every comparison is exact (arrays bit for bit): no tolerance is used.

Checks
    test_t93a_project      no project open; create with its refusals, open, close; the
                           epoch and a stale X-Sbitool-Project; a server of block 50's
                           engines refuses a project
    test_t93b_folders      names only; hidden ones absent; files=model, project, exe
    test_t93c_access       token, Host, Origin, body limit, the headers of every answer; the
                           server's arguments; METHODS against the adapters' signatures; the
                           modules that are not there
    test_t93d_records      64 / 65 / 8192 / 8193 elements, an i4, a bool, NaN: inline, base64,
                           reference; /api/array bit for bit; 404, 409, after a restart
    test_t93e_jobs         the run lane with a fake engine that waits on events: queued,
                           running, done, busy, cancel and the run queued behind it, failures,
                           logs/runs.jsonl; a finished job forgotten
    test_t93f_meanwhile    what is answered and what is refused during a run
    test_te1_exclusions     block E1: the lists of one recording set, shown, sent and reset
    test_te2_left_out       block E2: the same mechanism for the subregions left out of the posterior
    test_t93g_set_value    another section's span beyond the recording; a refused value
    test_t93h_dynamics     dyn_engine's two steps as jobs on written Processing records
    test_t93i_ptrain       a ptrain recording over a real socket: prepare, filt, ref, det,
                           metadata; win refused (the check SKIPs without the extractor)
    test_t93j_main         the command
    test_t93k_uploads      a PNG kept, refusals, the folder removed; an export with a fake
                           exporting module (the real one is in T93m)
    test_t93l_generators   block 89's fixture (a real bundle file): every read, write and
                           short method leaves torch's and NumPy's global generators alone;
                           the contexts of `params`; a node by its description
    test_t93m_processing   the Processing suite's raw recording over a real socket: a run, its
                           progress, its record through the three transports; busy, cancel,
                           a page that reloads; an export (block 94) with an uploaded figure
    test_t93n_jobs         block 91's module on the Processing suite's recording: the cluster, a job
                           folder, its plan and cost, its tasks run in a copy elsewhere, loaded
    test_t93o_context_without_sample   a model file whose manifest lacks its sampling entries: the
                           context `bundle_sample` is None, the server raises nothing

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor flock /tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_server_project.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored.

Not run here: a real bundle of a real model, a raw recording at scale, a browser.

Pure ASCII, LF only.
"""

import contextlib
import http.client
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import signal
import sys
import tempfile
import threading
import time
import traceback
import types
import unittest
import unittest.mock as mock
import urllib.parse

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

import sbitool  # noqa: E402
from sbitool import progress as PG  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import server_project as SP  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.problems import Cancelled, Refusal  # noqa: E402

SEED = 20261222
TOKEN = "t0ken-of-the-test"
PORT = 8765                     # the port the test client's requests name (no socket)
WAIT_S = 20.0                   # the longest wait for a thread's step
SUBJ = "b/r1"
TIMING = {"started_utc": "2026-12-22T00:00:00Z", "finished_utc": "2026-12-22T00:00:01Z",
          "elapsed_s": 1.0}
PNG = SP.PNG_SIGNATURE + b"\x00\x00\x00\rIHDR" + b"\x00\x00\x00\x01" * 2 + b"\x08\x00\x00\x00\x00"
PROBLEM_KEYS = {"severity", "name", "line", "what", "key"}
_TMP, _CLEAN = [], []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for fn in _CLEAN:
        fn()
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


def _until(cond, what):
    t_end = time.time() + WAIT_S
    while not cond():
        if time.time() > t_end:
            raise AssertionError("timed out waiting for %s" % what)
        time.sleep(0.005)


# ------------------------------------------------------------------ the clients
class Client(object):
    """The HTTP surface over Flask's test client. Each verb returns (status,
    decoded JSON body, response headers); `raw` the bytes."""

    def __init__(self, app, port=PORT):
        self.app, self.port, self.c = app, port, app.test_client()

    def _headers(self, extra):
        h = {"X-Sbitool-Token": TOKEN, "Host": "127.0.0.1:%d" % self.port}
        h.update(extra or {})
        return {k: v for k, v in h.items() if v is not None}

    def raw(self, verb, url, data=None, headers=None):
        r = self.c.open(url, method=verb, data=data, headers=self._headers(headers))
        return r.status_code, r.get_data(), dict(r.headers)

    def ask(self, verb, url, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        code, out, h = self.raw(verb, url, data, headers)
        return code, json.loads(out.decode()), h

    def get(self, url, **kw):
        return self.ask("GET", url, **kw)

    def post(self, url, body=None, **kw):
        return self.ask("POST", url, {} if body is None else body, **kw)

    def call(self, engine, method, status=200, **args):
        code, body, _h = self.post("/api/call/%s/%s" % (engine, method), args)
        assert code == status, (engine, method, code, body)
        return body["result"] if status == 200 else body

    def job(self, engine, method, status=202, **args):
        code, body, _h = self.post("/api/jobs", {"engine": engine, "method": method, "args": args})
        assert code == status, (engine, method, code, body)
        return body["job"] if status == 202 else body

    def look(self, jid):
        return self.get("/api/jobs/%s" % jid)[1]

    def wait(self, jid, *states):
        states = states or ("done", "failed", "cancelled")
        _until(lambda: self.look(jid)["state"] in states, "job %s: %s" % (jid, states))
        return self.look(jid)

    def done(self, engine, method, **args):
        j = self.wait(self.job(engine, method, **args))
        assert j["state"] == "done", j
        return j

    def array(self, ref, layout, subject, step, status=200, **change):
        q = {"layout": layout, "subject": subject, "step": step, "name": ref["name"],
             "digest": ref["digest"]}
        q.update((k.strip("_"), v) for k, v in change.items())
        q = {k: v for k, v in q.items() if v is not None}
        code, data, h = self.raw("GET", "/api/array?" + urllib.parse.urlencode(q))
        assert code == status, (code, data[:300])
        if status != 200:
            return json.loads(data.decode())
        assert h["Content-Type"] == "application/octet-stream", h
        shape = [int(n) for n in h["X-Sbitool-Shape"].split(",")]
        a = np.frombuffer(data, dtype=h["X-Sbitool-Dtype"]).reshape(shape)
        return a.astype(bool) if h["X-Sbitool-Dtype"] == "|u1" else a


class Socket(Client):
    """The same over a real server on 127.0.0.1."""

    def __init__(self, app):
        with contextlib.redirect_stderr(io.StringIO()):
            self.server, _url = S.serve(app)
        self.app, self.port = app, self.server.server_port
        self.server.RequestHandlerClass.log = lambda *_a, **_k: None    # no line per request
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def raw(self, verb, url, data=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            c.request(verb, url, body=data, headers=self._headers(headers))
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        finally:
            c.close()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(WAIT_S)


def _open(prj=None, factory=None, cls=Client):
    app = S.create_app({}, TOKEN, port=PORT if cls is Client else None, project=prj,
                       factory=factory)
    return cls(app)


def _problem(body, name=None, line=None, key=None):
    """The body's problem, in the one form, with what is expected of it."""
    p = body["problem"]
    # the five keys, and `values` (the numbers the line names) only where the engine gives them
    assert set(p) - {"values"} == PROBLEM_KEYS and isinstance(body["problems"], list), body
    assert "values" not in p or (isinstance(p["values"], dict) and p["values"]), p
    for got, want in ((p["name"], name), (p["line"], line), (p["key"], key)):
        assert want is None or got == want, (got, want)
    return p


def _project(tag, names=("r1",)):
    """A project whose source "b" lists recordings of a few bytes (never opened)."""
    top = _tmpdir(tag)
    data = os.path.join(top, "data")
    os.makedirs(data)
    for n in names:
        with open(os.path.join(data, n + ".dat"), "wb") as f:
            f.write(n.encode() * 20)
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="b", adapter="spikeinterface", pattern="*.dat",
                   options={"reader": "binary"})
    return prj


def _write(prj, layout, subject, step, arrays=None, summary=None):
    return R.write(prj, layout, subject, step, arrays or {}, summary or {}, {}, {}, {}, "local",
                   TIMING)


def _snapshot(folder):
    out = {}
    for d, _dirs, files in os.walk(folder):
        for f in files:
            with open(os.path.join(d, f), "rb") as h:
                out[os.path.relpath(os.path.join(d, f), folder)] = h.read()
    return out


def _bits(a, b, what=""):
    a, b = np.asarray(a), np.asarray(b)
    assert a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), (
        what, a.dtype, b.dtype, a.shape, b.shape)


def _equal_record(c, got, want, layout, subject, step):
    """A record as it travelled equals results.read's; returns {array: its transport}."""
    assert "path" not in got
    for k in set(want) - {"path", "arrays"}:
        assert got[k] == S.encode(want[k]), k
    assert set(got["arrays"]) == set(want["arrays"])
    how = {}
    for n, a in want["arrays"].items():
        v = got["arrays"][n]
        if isinstance(v, dict) and v.get("__array_ref__"):
            how[n], back = "reference", c.array(v, layout, subject, step)
            assert v["shape"] == list(a.shape) and v["bytes"] == back.nbytes, v
        elif isinstance(v, dict):
            how[n], back = "base64", S.decode(v)
        else:                       # nested lists: JSON has no dtype, NaN is null
            how[n] = "inline"
            back = np.array(v, dtype=np.float64 if a.dtype.kind == "f" else a.dtype)
            back = back.astype(a.dtype).reshape(a.shape)
            if a.dtype.kind == "f":     # compared as values: a NaN's bits are not sent
                assert np.array_equal(back, a, equal_nan=True), n
                continue
        _bits(back, a.astype(back.dtype), n)
    return how


# ------------------------------------------------------------------ fake engines
class Waiting(object):
    """A layout's stand-in whose `run` reports and waits for the test."""

    def __init__(self):
        self.go, self.started, self.calls = {}, {}, []

    def gate(self, tag):
        self.go[tag], self.started[tag] = threading.Event(), threading.Event()

    def title(self, method, step=None):
        return "Fake layout, %s" % (step or method)

    def run(self, subject, step, params=None, progress=None, cancel=None):
        self.calls.append(step)
        rep = PG.Reporter("fake", ("a", "b"), callback=progress, min_interval_s=0.0)
        rep.start("a", total=3)
        self.started[step].set()
        for _i in range(3):
            rep.update(advance=1)
        t_end = time.time() + WAIT_S
        while not self.go[step].is_set():
            if step != "deaf" and cancel():
                raise Cancelled("Fake: cancelled", "The parts already there are kept.")
            if time.time() > t_end:
                raise RuntimeError("never let go")
            time.sleep(0.002)
        rep.start("b", total=1)
        rep.finish()
        if step == "refused":
            raise Refusal("Too few", "2 of 3", "Add one.", key="a.b", problems=[])
        if step == "broken":
            raise RuntimeError("a bug\nsecond line")
        if step == "exit":
            raise SystemExit("a script's exit")
        return {"step": step, "big": np.arange(100.0)}

    def expected_cost(self, subject, step, params=None, progress=None):
        self.started["cost"].set()
        assert self.go["cost"].wait(WAIT_S)
        return {"seconds": 1.0}

    def states(self, subject=None, params=None):
        return {"s": {"state": "done", "reasons": []}}

    def read(self, subject, step):
        return None

    def view(self, subject, t0, t1, n_px, electrodes=None, stage="raw", progress=None):
        self.started["view"].set()
        assert self.go["view"].wait(WAIT_S)
        return {"t0": t0}

    def compliance(self, subject, simulations=None):
        return {"state": "none"}


def _faked(*names):
    """(factory, {name: Waiting}): the real adapters, those of `names` replaced."""
    fakes, real = {n: Waiting() for n in names}, SP.engines
    return (lambda prj: dict(real(prj), **fakes)), fakes


# ------------------------------------------------------------------ the checks
def test_t93a_project():
    c = _open()
    assert c.get("/api/project")[1] == {"epoch": 0, "project": None}
    assert c.get("/api/info")[1]["project"] is None
    _problem(c.call("project", "describe", 409), "No project", "no project is open")
    _problem(c.job("processing", "run", 409, subject=SUBJ, step="filt"), "No project")
    _problem(c.ask("POST", "/api/uploads", {})[1], "No project")
    assert c.raw("GET", "/api/array?layout=processing")[0] == 409
    assert c.get("/api/folders")[0] == 200
    top = _tmpdir("t93a")
    # the frame's refusals, one problem per field
    code, body, _h = c.post("/api/project/create", {"parent": top + "/none", "name": "a/b",
                                                    "from_file": "x.json"})
    assert code == 400 and _problem(body, "New project")["key"] == "from_file", body
    assert [p["key"] for p in body["problems"]] == ["from_file", "name", "parent"], body
    assert c.get("/api/project")[1]["epoch"] == 0
    code, body, _h = c.post("/api/project/create", {"parent": top, "name": "one"})
    assert code == 200 and body["epoch"] == 1 and body["project"]["name"] == "one", body
    assert body["project"]["folder"] == os.path.join(top, "one")
    old = {"X-Sbitool-Project": "1"}
    assert c.get("/api/project", headers=old)[0] == 200
    code, body, _h = c.post("/api/project/create", {
        "parent": top, "name": "two", "from_file": os.path.join(top, "one", "project.json")})
    assert code == 200 and body["epoch"] == 2, body
    # the other tab: its page still shows the first project
    code, body, _h = c.post("/api/call/project/set_route", {"route": "hpc"}, headers=old)
    assert code == 409 and body["error"] == "another project" and _problem(body), body
    assert P.open(os.path.join(top, "two")).describe()["route"] == "local"
    for bad in ("0", "3", "x", ""):
        assert c.get("/api/project", headers={"X-Sbitool-Project": bad})[0] == 409, bad
    code, body, _h = c.post("/api/project/open", {"path": top})
    assert code == 400 and _problem(body, "Open a project")["key"] == "folder"
    assert c.get("/api/project")[1]["project"]["name"] == "two", "a refused open closed it"
    for bad in ({}, {"path": top, "more": 1}):
        code, body, _h = c.post("/api/project/open", bad)
        assert code == 400 and _problem(body, "The request"), body
    code, body, _h = c.post("/api/project/open", {"path": os.path.join(top, "one")})
    assert code == 200 and body["epoch"] == 3 and body["project"]["name"] == "one"
    info = c.get("/api/info")[1]
    assert info["project"] == {"epoch": 3, "name": "one", "folder": os.path.join(top, "one")}
    assert info["engines"] == dict({"workbench": False, "session": False},
                                   **dict.fromkeys(SP.ACCESS, True))
    assert info["access"] == SP.ACCESS and "run" in info["cancellable"]["posteriors"]
    assert c.post("/api/project/close")[1] == {"epoch": 4, "project": None}
    c.call("project", "settings", 409)
    # block 50's engines never share a server with a project
    prj = P.open(os.path.join(top, "one"))
    app = S.create_app({"session": object()}, TOKEN, port=PORT)
    code, body, _h = Client(app).post("/api/project/open", {"path": prj.folder})
    assert code == 409 and _problem(body, "No project here"), body
    try:
        S.create_app({"session": object()}, TOKEN, project=prj)
    except S.ServerError:
        pass
    else:
        raise AssertionError("a session and a project on one server")
    print("[T93a] no project: 409; create refused with 3 problems; epochs 0 to 4; a stale epoch "
          "409, nothing written; a refused open leaves the project open")


def test_t93b_folders():
    top = _tmpdir("t93b")
    for d in ("sub", ".hidden", "folder.json"):
        os.makedirs(os.path.join(top, d))
    for f in ("m.sbibundle", "a.sbibundle", "p.json", "notes.txt", ".s.sbibundle"):
        with open(os.path.join(top, f), "w") as h:
            h.write("secret")
    P.create(top, "prj")
    c = _open()

    def ask(**q):
        code, body, _h = c.get("/api/folders?" + urllib.parse.urlencode(q))
        assert "secret" not in json.dumps(body)
        return code, body
    code, body = ask(path=top)
    assert code == 200 and set(body) == {"path", "parent", "entries"}, body
    assert body["entries"] == [{"name": "folder.json", "kind": "empty"},
                               {"name": "prj", "kind": "project"}, {"name": "sub", "kind": "empty"}]
    assert ask(path=top, files="model")[1]["files"] == ["a.sbibundle", "m.sbibundle"]
    assert ask(path=top, files="project")[1]["files"] == ["p.json"]
    assert ask()[1]["path"] == os.path.abspath(os.path.expanduser("~"))
    for q, key in ((dict(path="sub"), "folder"), (dict(path=top + "/none"), "folder"),
                   (dict(path=""), "folder"), (dict(path=os.path.join(top, "p.json")), "folder"),
                   (dict(path=top, files="exe"), "files")):
        code, body = ask(**q)
        assert code == 400 and _problem(body, "Folders", key=key), (q, body)
    print("[T93b] folders by name and kind, hidden ones absent; .sbibundle and .json names only "
          "when asked; 5 refusals 400")


def test_t93c_access():
    prj = _project("t93c")
    c = _open(prj)
    want = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    ok = "http://127.0.0.1:%d" % PORT
    for verb, url in (("GET", "/api/info"), ("GET", "/api/project"), ("GET", "/api/folders"),
                      ("POST", "/api/project/close"), ("POST", "/api/call/project/describe"),
                      ("POST", "/api/jobs"), ("GET", "/api/jobs"), ("GET", "/api/jobs/1"),
                      ("DELETE", "/api/jobs/1"), ("GET", "/api/array"), ("POST", "/api/uploads"),
                      ("PUT", "/api/uploads/1?name=x"), ("GET", "/api/none")):
        for headers, status in (({"X-Sbitool-Token": None}, 401), ({"X-Sbitool-Token": "x"}, 401),
                                ({"Host": "evil.example:%d" % PORT}, 403),
                                ({"Host": "127.0.0.1:%d" % (PORT + 1)}, 403),
                                ({"Origin": "http://evil.example"}, 403),
                                ({"Origin": "null"}, 403), ({"Origin": ok + "1"}, 403),
                                ({"Origin": ok.replace("http", "https")}, 403),
                                ({"X-Sbitool-Project": "7"}, 409)):
            code, body, h = c.ask(verb, url, {} if verb == "POST" else None, headers=headers)
            assert code == status, (verb, url, headers, code)
            assert set(body) == {"error", "problem", "problems"}, body
            assert want.items() <= h.items(), h
    assert c.get("/api/project")[1]["epoch"] == 1, "a refused request closed the project"
    for o in (ok, ok.replace("127.0.0.1", "localhost")):
        code, _b, h = c.get("/api/project", headers={"Origin": o})
        assert code == 200 and want.items() <= h.items()
    code, body, h = c.get("/api/none")
    assert code == 404 and want.items() <= h.items() and "error" in body
    # the body's limit, said and not said beforehand
    big = b'{"a": "' + b"x" * S.BODY_MAX + b'"}'
    assert c.raw("POST", "/api/call/project/describe", big)[0] == 413
    r = c.c.open("/api/call/project/describe", method="POST", input_stream=io.BytesIO(big),
                 headers=c._headers({"Transfer-Encoding": "chunked"}),
                 environ_overrides={"wsgi.input_terminated": True})
    assert r.status_code == 413, r.status_code
    assert c.raw("POST", "/api/call/project/describe", b"[]")[0] == 400
    # the server's own arguments
    for a in SP.SERVER_ARGS:
        for body in (c.call("config", "diff", 400, **{a: 1}),
                     c.job("dynamics", "run", 400, subject=SUBJ, step="rates", **{a: 1})):
            _problem(body, "The request", "%s is the server's argument, not the client's" % a)
    assert c.call("project", "set_route", route="hpc") is None
    assert c.call("project", "describe")["route"] == "hpc"
    # what METHODS does not hold, the adapters' other attributes included
    for e, m in (("project", "path_for"), ("project", "_project"), ("processing", "_engine"),
                 ("posteriors", "run_part"), ("posteriors", "merge"), ("export", "uploads"),
                 ("diagnostics", "local_calibration"), ("nothing", "read"), ("project", "title")):
        _problem(c.call(e, m, 404), "The request")
        assert c.job(e, m, 404)["problem"]
    _problem(c.call("dynamics", "run", 400, subject=SUBJ, step="rates"), "The request")
    _problem(c.job("dynamics", "states", 400, subject=SUBJ), "The request")
    _problem(c.call("dynamics", "states", 400, subject=SUBJ, params={}), "The request")
    # every method of METHODS is on its adapter, with the entry's arguments
    args = {
        "project": {"describe": "list_sources=True", "settings": "", "recordings": "label=None",
                    "set_settings": "changes", "set_route": "route", "add_source": "kind path "
                    "label=None adapter=None pattern=None options=None", "rename_source":
                    "kind old new", "remove_source": "kind label", "move_source":
                    "kind label index", "set_model": "path", "prepare": "subject=None"},
        "config": {"values": "section=None subject=None node=None",
                   "params": "section subject=None node=None", "diff": "",
                   "set_value": "key value subject=None node=None", "stored": "",
                   "reset": "key subject=None node=None"},
        "processing": {"view": "subject t0 t1 n_px electrodes=None stage='raw'",
                       "compliance": "subject simulations=None", "metadata": "subject"},
        "dynamics": {"overview": "subject"},
        "diagnostics": {"load_evaluation": "path", "compute_heldout":
                        "simulations rows_per_network=2 params=None", "training": "", "model": ""},
        "posteriors": {"expected_cost": "subject step params=None", "parts":
                       "subject step params=None", "needs_on_disk": "step", "job_plan":
                       "subject step params=None n_parts=None",
                       "states": "subject=None params=None"},
        "nodes": {"levels": "", "nodes_of": "level", "default_node": "subject", "resolve": "spec",
                  "read_hierarchy": "", "save_hierarchy": "data", "propose_level": "field"},
        "embeddings": {"overlay": "subject other", "neighbour_parameters": "subject",
                       "verdict": "subject"},
        "results": {"entries": "layout=None", "load_folder": "path"},
        "export": {"summary": "", "sets": "", "plan": "set panels=None", "save_summary": "changes",
                   "save_sets": "sets", "write": "set upload=None panels=None plan_digest=None "
                   "stale='refuse'"},
        "jobs": {"write": "layout subjects steps params=None heldout=None n_parts=None",
                 "expected": "layout subject steps params=None", "progress": "folder",
                 "read_plan": "folder", "load": "folder", "read_cluster": "",
                 "save_cluster": "data", "cluster_from_pipeline": "config_path"},
        "builder": {"architecture": "", "validate_search": "ranges", "space": "shape=None",
                    "read_search": "", "save_search": "block", "write_pipeline": "base_path"},
        "pipeline": {"describe": "", "estimate": "", "problems": "route='local'",
                     "start": "route='local' until='evaluation' cores=None", "stop": "",
                     "job_folder": "dest", "load": "folder model=None"}}
    for layout in R.LAYOUTS:
        args[layout] = dict({"steps": "", "states": "subject=None", "read": "subject step",
                             "problems": "subject=None params=None",
                             "run": "subject step params=None"}, **args[layout])
    engines, n = SP.engines(prj), 0
    assert set(engines) == set(SP.ACCESS) and set(S.METHODS) == set(S.OLD_METHODS) | set(engines)
    for e, methods in SP.ACCESS.items():
        assert set(args[e]) == set(methods) == set(S.METHODS[e]), e
        for m, kind in methods.items():
            sig = inspect.signature(getattr(engines[e], m)).parameters
            got = " ".join(str(p) for k, p in sig.items() if k not in ("progress", "cancel"))
            assert got == args[e][m], (e, m, got)
            assert ("progress" in sig) == (kind in SP.LANES) == (m in S.LONG[e]), (e, m)
            assert ("cancel" in sig) == (m in SP.CANCELLABLE.get(e, ())), (e, m)
            n += 1
    # the modules of blocks 91, 94, 95: named when they are not there
    for e, m, a in (("export", "sets", {}), ("jobs", "write", dict(
            layout="dynamics", subjects=[SUBJ], steps=["rates"])), ("builder", "architecture", {})):
        with mock.patch.dict(sys.modules, {"sbitool." + engines[e].MODULE: None}):
            _problem(c.call(e, m, 409, **a), "Not available yet",
                     "%s: its module is not written" % e)
    with mock.patch.dict(sys.modules, {"sbitool.exporting": None}):
        _problem(c.job("export", "write", 409, set={}), "Not available yet")
    print("[T93c] 13 routes x 9 refused requests (401, 403, 409); 413 with and without a length; "
          "the server's 4 arguments 400; %d methods with the entry's arguments" % n)


def test_t93d_records():
    prj = _project("t93d")
    rng = np.random.default_rng(SEED)
    f8 = {n: rng.standard_normal(n) for n in (64, 65, 8192, 8193)}
    f8[64][3] = f8[8193][7] = np.nan
    arrays = {"n%d" % n: a for n, a in f8.items()}
    arrays.update(i4=rng.integers(-9, 9, (100, 100), dtype=np.int32), b=rng.random(70000) < 0.5,
                  f4=np.asfortranarray(rng.standard_normal((130, 140, 2)).astype(np.float32)),
                  none=np.zeros((0, 9)), scalar=np.array(2.5))
    _write(prj, "dynamics", SUBJ, "rates", arrays, {"rec": SUBJ, "x": 1})
    c = _open(prj)
    got, want = c.call("dynamics", "read", subject=SUBJ, step="rates"), \
        R.read(prj, "dynamics", SUBJ, "rates")
    how = _equal_record(c, got, want, "dynamics", SUBJ, "rates")
    assert how == {"n65": "base64", "n8192": "base64", "n8193": "reference", "i4": "reference",
                   "b": "reference", "f4": "reference", "none": "inline", "scalar": "inline",
                   "n64": "inline"} or how == {
        k: v for k, v in (("n65", "base64"), ("n8192", "base64"), ("n8193", "reference"),
                          ("i4", "reference"), ("b", "reference"), ("f4", "reference"))}, how
    assert got["arrays"]["n64"][3] is None and got["arrays"]["none"] == []
    ref = got["arrays"]["n8193"]
    assert ref == {"__array_ref__": True, "name": "n8193", "dtype": "<f8", "shape": [8193],
                   "bytes": 65544, "digest": want["digest"]}
    a = c.array(ref, "dynamics", SUBJ, "rates")
    assert a.tobytes() == f8[8193].tobytes() and np.isnan(a[7])
    assert got["arrays"]["i4"]["dtype"] == "<i8" and got["arrays"]["i4"]["bytes"] == 80000
    # a small one can be asked for too; what is not there; what is missing or wrong
    assert c.array(dict(ref, name="n64"), "dynamics", SUBJ, "rates").shape == (64,)
    _problem(c.array(ref, "dynamics", SUBJ, "rates", 404, name="nope"), "The request")
    _problem(c.array(ref, "dynamics", SUBJ, "rates", 404, layout_="nope"), "The request")
    _problem(c.array(ref, "dynamics", SUBJ, "rates", 400, digest=""), "The request")
    _problem(c.array(ref, "dynamics", None, "rates", 400), "Results")
    changed = "The result changed"
    for kw in (dict(digest="0" * 64), dict(step_="pca"), dict(subject_="b/r2")):
        _problem(c.array(ref, "dynamics", SUBJ, "rates", 409, **kw), changed)
    # no path leads outside
    for kw in (dict(subject_="../x"), dict(subject_="b/.."), dict(subject_="/etc/passwd"),
               dict(step_="../rates", digest="0" * 64), dict(step_="/etc/passwd", digest="0" * 64)):
        c.array(ref, "dynamics", SUBJ, "rates", 400, **kw)
    c.array(ref, "dynamics", SUBJ, "rates", 409, step_="../dynamics/rates")
    # a step without a record; a damaged one
    assert c.call("dynamics", "read", subject=SUBJ, step="pca") is None
    # another server (a restart): the first request verifies the record again
    c2 = _open(prj)
    assert c2.array(ref, "dynamics", SUBJ, "rates").tobytes() == f8[8193].tobytes()
    # recomputed: the old digest is refused, on both, also with the same arrays
    _write(prj, "dynamics", SUBJ, "rates", arrays, {"rec": SUBJ, "x": 2})
    for x in (c, c2, _open(prj)):
        _problem(x.array(ref, "dynamics", SUBJ, "rates", 409), changed, "dynamics:rates")
    # the npz alone replaced under the same JSON
    got = c.call("dynamics", "read", subject=SUBJ, step="rates")
    ref = got["arrays"]["n8193"]
    npz = os.path.join(R.record_dir(prj, "dynamics", SUBJ), "rates.npz")
    np.savez(npz, n8193=np.zeros(8193))
    _problem(c.array(ref, "dynamics", SUBJ, "rates", 409), changed)
    # a pickle is never loaded
    with open(npz, "wb") as f:
        np.savez(f, n8193=np.array([{"a": 1}], dtype=object))
    c.array(ref, "dynamics", SUBJ, "rates", 409)
    # a record replaced while its arrays are read is read again
    _write(prj, "dynamics", SUBJ, "rates", arrays, {"rec": SUBJ, "x": 3})
    real, times = R.read_record, []

    def replaced(*a):
        rec = real(*a)
        times.append(1)
        if len(times) == 1:
            _write(prj, "dynamics", SUBJ, "rates", arrays, {"rec": SUBJ, "x": 4})
        return rec
    with mock.patch.object(R, "read_record", replaced):
        got = c.call("dynamics", "read", subject=SUBJ, step="rates")
    assert len(times) == 2 and got["summary"]["x"] == 4, (times, got["summary"])
    # the model's records have no subject
    _write(prj, "diagnostics", None, "heldout", {"draws": f8[8193]}, {"n_post": 100})
    got = c.call("diagnostics", "read", subject=None, step="heldout")
    _bits(c.array(got["arrays"]["draws"], "diagnostics", None, "heldout"), f8[8193])
    print("[T93d] 64 inline, 65 and 8192 base64, 8193 reference; NaN, i4, bool, Fortran order bit "
          "for bit; 404, 409 (recomputed, the npz replaced, a wrong step or digest); a restart")


def test_t93e_jobs():
    prj = _project("t93e")
    factory, fakes = _faked("dynamics", "posteriors", "processing")
    f, q, pr = fakes["dynamics"], fakes["posteriors"], fakes["processing"]
    c = _open(prj, factory)
    for tag in ("one", "two", "three", "deaf", "refused", "broken", "exit", "cost", "view"):
        for x in (f, q, pr):
            x.gate(tag)

    def run(step, status=202, engine="dynamics"):
        return c.job(engine, "run", status, subject=SUBJ, step=step, params={"k": 1})
    a = run("one")
    j = c.wait(a, "running")
    assert f.started["one"].wait(WAIT_S)
    _until(lambda: c.look(a)["progress"]["done"] == 3, "three units")
    j = c.look(a)
    assert set(j["progress"]) == set(PG.RECORD_KEYS) and j["progress"]["stage"] == "a"
    assert {k: j[k] for k in ("job", "engine", "method", "lane", "about", "cancelling")} == {
        "job": a, "engine": "dynamics", "method": "run", "lane": "run", "cancelling": False,
        "about": {"layout": "dynamics", "subject": SUBJ, "step": "one", "params": {"k": 1}}}
    assert j["submitted_utc"] and j["started_utc"] and j["finished_utc"] is None
    # one run at a time, whatever the engine
    for engine in ("dynamics", "posteriors"):
        b = run("two", 409, engine)
        assert b["error"] == "busy" and b["job"] == a, b
        _problem(b, "A run is in progress", "Fake layout, one")
    # a job of the lane "show" is not a run
    v = c.job("processing", "view", subject=SUBJ, t0=0, t1=1, n_px=10)
    assert pr.started["view"].wait(WAIT_S)
    v2 = c.job("processing", "view", subject=SUBJ, t0=1, t1=2, n_px=10)
    assert c.look(v2)["state"] == "queued"
    code, body, _h = c.ask("DELETE", "/api/jobs/%s" % v)
    assert code == 409 and _problem(body, line="this cannot be stopped") and body["job"] == v
    code, body, _h = c.ask("DELETE", "/api/jobs/%s" % v2)
    assert (code, body) == (200, {"job": v2, "state": "cancelled"})
    pr.go["view"].set()
    assert c.wait(v)["result"] == {"t0": 0}
    f.go["one"].set()
    j = c.wait(a)
    assert j["state"] == "done" and j["finished_utc"] and j["progress"]["stage"] == "b"
    _bits(S.decode(j["result"])["big"], np.arange(100.0))
    # cancel, then run again behind it
    b = run("two")
    assert f.started["two"].wait(WAIT_S)
    for _i in range(2):
        code, body, _h = c.ask("DELETE", "/api/jobs/%s" % b)
        assert code in (200, 202)
        if _i == 0:
            assert code == 202 and body == {"job": b, "state": "running", "cancelling": True,
                                            "line": SP.CANCEL_LINE}, body
            break
    j = c.wait(b)
    assert j["state"] == "cancelled" and "result" not in j and j["cancelling"], j
    assert _problem(j, "Cancelled", "Fake: cancelled")["what"] == \
        "The parts already there are kept."
    # a step that no longer looks: the next one waits, a third is refused; it ends "done"
    b = run("deaf")
    assert f.started["deaf"].wait(WAIT_S)
    first = c.ask("DELETE", "/api/jobs/%s" % b)
    assert first[0] == 202 and c.ask("DELETE", "/api/jobs/%s" % b)[:2] == first[:2]
    d = run("three")
    assert c.look(d)["state"] == "queued" and run("one", 409)["job"] == d
    f.go["deaf"].set()
    j = c.wait(b)
    assert j["state"] == "done" and j["cancelling"] is True, j
    assert f.started["three"].wait(WAIT_S) and c.look(d)["state"] == "running"
    f.go["three"].set()
    c.wait(d)
    # a queued run taken off
    f.gate("deaf")
    b = run("deaf")
    assert f.started["deaf"].wait(WAIT_S)
    c.ask("DELETE", "/api/jobs/%s" % b)
    d = run("one")
    n = len(f.calls)
    assert c.ask("DELETE", "/api/jobs/%s" % d)[1] == {"job": d, "state": "cancelled"}
    j = c.look(d)
    assert j["started_utc"] is None and _problem(j, "Cancelled", "Fake layout, one: cancelled")
    f.go["deaf"].set()
    c.wait(b)
    assert len(f.calls) == n
    # a refusal, a bug, a script's exit: the three fields, no status
    for step, name, line in (("refused", "Too few", "2 of 3"),
                             ("broken", "The step failed", "RuntimeError: a bug"),
                             ("exit", "The step failed", "SystemExit: a script's exit")):
        f.go[step].set()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            j = c.wait(run(step))
        assert j["state"] == "failed" and "result" not in j, j
        _problem(j, name, line, "a.b" if step == "refused" else None)
        assert ("Traceback" in err.getvalue()) == (step != "refused")
        assert j["error"] == ("2 of 3: Add one." if step == "refused" else line)
    # a method that takes no cancel
    e = c.job("posteriors", "expected_cost", subject="node:well:" + SUBJ, step="sample")
    assert q.started["cost"].wait(WAIT_S)
    code, body, _h = c.ask("DELETE", "/api/jobs/%s" % e)
    assert code == 409 and _problem(body, line="this cannot be stopped")
    q.go["cost"].set()
    assert c.wait(e)["result"] == {"seconds": 1.0}
    # the log: a line per ended run, in the order they ended
    with open(os.path.join(prj.folder, "logs", "runs.jsonl"), encoding="ascii") as h:
        log = [json.loads(x) for x in h]
    assert [(x["about"]["step"], x["state"]) for x in log] == [
        ("one", "done"), ("two", "cancelled"), ("deaf", "done"), ("three", "done"),
        ("one", "cancelled"), ("deaf", "done"), ("refused", "failed"), ("broken", "failed"),
        ("exit", "failed"), ("sample", "done")], log
    assert set(log[0]) == {"started_utc", "finished_utc", "engine", "method", "about", "state",
                           "problem"} and log[6]["problem"]["line"] == "2 of 3"
    # the listing has no results; a finished job is forgotten
    jobs = c.get("/api/jobs")[1]["jobs"]
    assert len(jobs) == 12 and not any("result" in x for x in jobs)
    assert c.ask("DELETE", "/api/jobs/%s" % a)[1] == {"job": a, "forgotten": True}
    assert c.get("/api/jobs/%s" % a)[0] == 404 and c.ask("DELETE", "/api/jobs/%s" % a)[0] == 404
    # a log that cannot be written does not fail the run; a finished job keeps no engine
    shutil.rmtree(os.path.join(prj.folder, "logs"))
    open(os.path.join(prj.folder, "logs"), "w").close()
    f.gate("one")
    f.go["one"].set()
    with contextlib.redirect_stderr(io.StringIO()) as err:
        a = run("one")
        assert c.wait(a)["state"] == "done"
    assert "runs.jsonl was not written" in err.getvalue()
    desk = c.app.extensions["sbitool"].desk
    assert all(x.view is None and x.args is None for x in desk.jobs.values())
    _until(lambda: desk.workers == {"run": None, "show": None}, "the workers' end")
    print("[T93e] 1 run at a time; the show lane beside it; cancel 202, the next run queued "
          "behind it, one more 409; a deaf step done with cancelling; 3 failures; %d log lines"
          % len(log))


def test_t93f_meanwhile():
    prj = _project("t93f")
    prj.add_source("recordings", _project("t93f2").describe()["sources"]["recordings"][0]["path"],
                   label="other", adapter="spikeinterface", pattern="*.dat",
                   options={"reader": "binary"})
    _write(prj, "dynamics", SUBJ, "rates", {"x": np.arange(5.0)})
    # Processing itself runs: its own short methods are refused, the others' are not concerned
    factory, fakes = _faked("processing")
    pr = fakes["processing"]
    c = _open(prj, factory)
    for tag in ("det", "view"):
        pr.gate(tag)
    a = c.job("processing", "run", subject=SUBJ, step="det")
    assert pr.started["det"].wait(WAIT_S)
    t0 = time.time()
    assert c.call("processing", "states", subject=SUBJ)
    assert c.call("dynamics", "states", subject=SUBJ)["rates"]["state"] in R.STATES
    assert c.call("dynamics", "read", subject=SUBJ, step="rates")["arrays"]["x"] == [0, 1, 2, 3, 4]
    assert c.call("config", "set_value", key="dynamics.pca.n_components", value=4)[
        "dynamics.pca.n_components"] == 4
    assert c.call("project", "set_settings", changes={"layer": "expert"})["layer"] == "expert"
    assert c.get("/api/project")[0] == 200
    model = os.path.join(_tmpdir("m"), "m.sbibundle")
    h = {"schema": "sbitool_hierarchy/1", "default_level": "well", "levels": []}
    held = (("project", "set_model", {"path": model}),
            ("project", "rename_source", {"kind": "recordings", "old": "b", "new": "c"}),
            ("project", "add_source", {"kind": "simulations", "path": prj.folder}),
            ("project", "move_source", {"kind": "recordings", "label": "b", "index": 1}),
            ("project", "remove_source", {"kind": "recordings", "label": "b"}),
            ("nodes", "save_hierarchy", {"data": h}),
            ("processing", "compliance", {"subject": SUBJ}))
    before = _snapshot(prj.folder)
    for e, m, args in held:
        b = c.call(e, m, 409, **args)
        assert b["error"] == "busy" and b["job"] == a and _problem(b, "A run is in progress")
    for what, body in (("open", {"path": prj.folder}), ("close", {}),
                       ("create", {"parent": prj.folder + "/..", "name": "x"})):
        code, b, _h = c.post("/api/project/" + what, body)
        assert code == 409 and b["error"] == "busy", (what, b)
    assert c.job("processing", "view", 409, subject=SUBJ, t0=0, t1=1, n_px=9)["job"] == a
    _problem(c.call("jobs", "write", 400, layout="dynamics", subjects=[SUBJ], steps=["rates"]),
             "The cluster")         # answered: it is the job's own refusal, not "busy"
    assert c.job("jobs", "load", 409, folder=prj.folder)["job"] == a
    assert time.time() - t0 < WAIT_S / 2, "an answer waited for the run"
    assert _snapshot(prj.folder) == before
    pr.go["det"].set()
    c.wait(a)
    # a view holds Processing's lock: its run waits, queued, and can be taken off
    v = c.job("processing", "view", subject=SUBJ, t0=0, t1=1, n_px=9)
    assert pr.started["view"].wait(WAIT_S)
    pr.gate("det")
    a = c.job("processing", "run", subject=SUBJ, step="det")
    time.sleep(3 * S._POLL_S)
    assert c.look(a)["state"] == "queued" and not pr.started["det"].is_set()
    c.call("processing", "compliance", 409, subject=SUBJ)
    c.call("project", "set_model", 409, path=model)
    pr.go["view"].set()
    c.wait(v)
    assert pr.started["det"].wait(WAIT_S)
    pr.go["det"].set()
    c.wait(a)
    # free again
    for e, m, args in held:
        if m != "add_source":
            c.call(e, m, **dict(args, **({"label": "c"} if "label" in args else {})))
    d = c.call("project", "describe")
    assert d["model"]["path"] == model and [s["label"] for s in d["sources"]["recordings"]] == \
        ["other"], d["sources"]
    assert c.post("/api/project/close")[0] == 200
    print("[T93f] during a run: 6 answers; %d holds, a short, a view, open, close and create 409, "
          "nothing written; a run waits for the view that holds Processing" % (len(held) - 1))


def test_t93g_set_value():
    prj = _project("t93g")
    _write(prj, "processing", SUBJ, "det", summary={"T_rec_s": 12.0})
    T.set_value(prj, "inference.span.end_s", 900.0)     # another recording is longer
    c = _open(prj)
    got = c.call("config", "set_value", key="dynamics.pca.n_components", value=2, subject=SUBJ)
    assert got["dynamics.pca.n_components"] == 2 and set(got) == set(T.keys("dynamics"))
    path = os.path.join(prj.folder, "config", "sbitool.json")
    with open(path, "rb") as f:
        before = f.read()
    b = c.call("config", "set_value", 400, key="dynamics.pca.variance_fraction", value=95,
               subject=SUBJ)
    _problem(b, "Configuration", key="dynamics.pca.variance_fraction")
    assert len(b["problems"]) >= 1
    with open(path, "rb") as f:
        assert f.read() == before
    for bad in (dict(key="no.key", value=1), dict(key="dynamics.pca.n_components", value="x")):
        _problem(c.call("config", "set_value", 400, **bad), key=bad["key"])
    # the same section: the span is stored, shown as it is, and the range says the recording's end
    got = c.call("config", "set_value", key="inference.span.start_s", value=1.0, subject=SUBJ)
    assert (got["inference.span.start_s"], got["inference.span.end_s"]) == (1.0, 900.0)
    rows = {r["key"]: r for r in c.call("config", "params", section="inference", subject=SUBJ)}
    assert rows["inference.span.end_s"]["range"][1] == 12.0
    rows = {r["key"]: r for r in c.call("config", "params", section="inference")}
    assert rows["inference.span.end_s"]["range"][1] is None
    # without a file, the default end is the recording's
    prj2 = _project("t93g2")
    _write(prj2, "posteriors", SUBJ, "windows", summary={"T_rec": 11.0})
    c2 = _open(prj2)
    assert c2.call("config", "values", section="inference", subject=SUBJ)[
        "inference.span.end_s"] == 11.0
    assert c2.call("config", "values", section="inference")["inference.span.end_s"] is None
    T.set_value(prj, "inference.span.end_s", None)
    assert set(c.call("config", "values")) == set(T.keys())
    assert set(c.call("config", "diff")) == {"dynamics.pca.n_components",
                                             "inference.span.start_s"}
    # what was set, and a key that follows its default again
    held = c.call("config", "stored")
    assert held == T.stored(prj) and held["dynamics.pca.n_components"] == 2, held
    got = c.call("config", "reset", key="dynamics.pca.n_components")
    assert got["dynamics.pca.n_components"] == T.defaults()["dynamics.pca.n_components"]
    assert "dynamics.pca.n_components" not in c.call("config", "stored")
    _problem(c.call("config", "reset", 400, key="no.key"), key="no.key")
    # the bundle's own sample stays the default after an unrelated key was set
    prj3, model = _project("t93g3"), os.path.join(_tmpdir("m"), "m.sbibundle")
    open(model, "w").close()
    prj3.set_model(model)
    c3 = _open(prj3)
    man = {"sample": {"n_post": 500, "seed": 7}, "M": 5}
    from sbitool import bundle
    with mock.patch.object(bundle, "read", lambda _p: types.SimpleNamespace(manifest=man)):
        def sample():
            v = c3.call("config", "values", section="inference")
            return v["inference.n_post"], v["inference.seed"]
        assert sample() == (500, 7)
        c3.call("config", "set_value", key="dynamics.pca.n_components", value=2)
        assert sample() == (500, 7) and c3.call("config", "stored") == {
            "dynamics.pca.n_components": 2}
        assert c3.call("config", "set_value", key="inference.n_post", value=400)[
            "inference.n_post"] == 400
        assert sample() == (400, 7)
        assert c3.call("config", "reset", key="inference.n_post")["inference.n_post"] == 500
    # the held-out arrays bound the draws, for that key alone
    key = "diagnostics.draws.per_observation"
    c.call("config", "set_value", 400, key=key, value=150)
    _write(prj, "diagnostics", None, "heldout", summary={"n_post": 200})
    assert c.call("config", "set_value", key=key, value=150)[key] == 150
    print("[T93g] a span of 900 s stored, a recording of 12 s: other keys are set; 95 for a "
          "fraction 400, the file bit for bit as it was; contexts from the records; the bundle's "
          "500 draws and seed 7 kept after another key was set; stored, reset")


def test_t93h_dynamics():
    from sbitool import dyn_engine as DE
    from sbitool.tests import test_smoke_tool_dyn_engine as TD
    _CLEAN.append(TD._cleanup)
    with TD._Faked():
        prj = TD._project("t93h")
        TD._synthetic()
        TD._process(prj)
        c = _open(prj, lambda p: {k: SP.ADAPTERS[k](p) for k in ("dynamics", "config", "results")})
        steps = c.call("dynamics", "steps")
        assert [(s["id"], s["name"], s["subject"], s["parts"], s["route"]) for s in steps] == [
            ("rates", DE.STEPS[0].name, "recording", False, "both"),
            ("pca", DE.STEPS[1].name, "recording", False, "both")]
        for s in ("rates", "pca"):
            j = c.done("dynamics", "run", subject=TD.SUBJ, step=s,
                       params={"dynamics.pca.n_components": 2})
            assert set(j["progress"]) == set(PG.RECORD_KEYS), j["progress"]
            assert "arrays" not in j["result"] and "path" not in j["result"]
            assert j["result"]["route"] == "local" and j["result"]["digest"] == R.digest(
                prj, "dynamics", TD.SUBJ, s)
            how = _equal_record(c, c.call("dynamics", "read", subject=TD.SUBJ, step=s),
                                DE.read(prj, TD.SUBJ, s), "dynamics", TD.SUBJ, s)
            assert s == "pca" or how["x"] == "reference", how
        c.call("config", "set_value", key="dynamics.pca.n_components", value=2)
        assert {k: v["state"] for k, v in c.call("dynamics", "states", subject=TD.SUBJ).items()} \
            == {"rates": "done", "pca": "done"}
        want = S.encode(DE.overview(prj, TD.SUBJ))
        assert c.call("dynamics", "overview", subject=TD.SUBJ) == want
        assert c.call("dynamics", "problems", subject=TD.SUBJ) == DE.problems(prj, TD.SUBJ)
        j = c.wait(c.job("dynamics", "run", subject=TD.SUBJ, step="nope"))
        assert j["state"] == "failed" and _problem(j, "Unknown step")
        assert {e["step"] for e in c.call("results", "entries", layout="dynamics")} == \
            {"rates", "pca"}
    print("[T93h] rates and pca as jobs: done, equal to dyn_engine.read bit for bit (x by "
          "reference); overview and problems the engine's")


def _need_extractor():
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent: %s" % exc)


def test_t93i_ptrain():
    _need_extractor()
    from sbitool.tests import test_smoke_tool_cache as TC
    rng = np.random.default_rng(SEED)
    top = _tmpdir("t93i")
    trains = {e: np.sort(rng.choice(TC.NSAMP, size=20 + e, replace=False))
              for e in range(TC.BASE, TC.BASE + TC.GW ** 2)}
    TC._write_raster(os.path.join(top, "data", "well_A1"), trains)
    c, subj = _open(cls=Socket), "b1/well_A1"
    try:
        assert c.post("/api/project/create", {"parent": top, "name": "prj"})[0] == 200
        d = c.call("project", "add_source", kind="recordings", path=os.path.join(top, "data"),
                   label="b1", adapter="ptrain", options={
                       "fs_raw_hz": TC.FS, "grid_width": TC.GW, "index_base": TC.BASE,
                       "pitch_um": 60.0})
        assert d["sources"]["recordings"][0]["label"] == "b1"
        prj = P.open(os.path.join(top, "prj"))
        path = prj.recordings()[0]["path"]
        assert [r["subject"] for r in c.call("project", "recordings")] == [subj]
        j = c.done("project", "prepare", subject=subj)
        assert j["result"] == {"source": R.digest_source(prj, path), "model": None}
        assert (j["progress"]["stage"], j["progress"]["n_stages"]) == ("model", 2)
        j = c.wait(c.job("project", "prepare", subject="b1/none"))
        assert _problem(j, "Unknown recording") and j["state"] == "failed"
        for s in ("filt", "ref", "det"):
            assert c.done("processing", "run", subject=subj, step=s)["result"]["step"] == s
        got = c.call("processing", "read", subject=subj, step="det")
        _equal_record(c, got, R.read(prj, "processing", subj, "det"), "processing", subj, "det")
        assert got["summary"]["given"] is True
        assert S.decode(got["arrays"]["samples"]).tolist() == np.concatenate(
            [trains[e] for e in sorted(trains)]).tolist()
        assert c.call("processing", "metadata", subject=subj)
        j = c.wait(c.job("processing", "run", subject=subj, step="win"))
        assert j["state"] == "failed" and _problem(
            j, "The subregions cannot be formed", "0 of 9 subregions of 9 electrodes")
        assert c.call("processing", "states", subject=subj)["win"]["state"] == "not_run"
        assert [p for p in c.call("processing", "problems", subject=subj)
                if p["severity"] == "refuse"]
    finally:
        c.close()
    print("[T93i] a project created, a ptrain source added and filt, ref, det run over a socket: "
          "the record equal; win refused on 4 electrodes, named")


def _main(argv, serve=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        # the port's choice is the kithost suite's (T96); here it is fixed, so that the lines on
        # stderr do not depend on whether the default port is taken on this machine
        with mock.patch.object(S, "serve", serve) if serve else contextlib.nullcontext(), \
                mock.patch.object(S, "_choose_port", lambda: S.DEFAULT_PORT):
            code = S.main(argv)
    return code, out.getvalue(), err.getvalue()


def test_t93j_main():
    prj, seen = _project("t93j"), []

    class Server(object):
        during = staticmethod(lambda app: None)

        def __init__(self, app):
            self.app = app

        def serve_forever(self):
            self.during(self.app)
            raise KeyboardInterrupt

        def server_close(self):
            seen.append("closed")

    def serve(app, host, port):
        seen.append(app.extensions["sbitool"].desk.shown())
        return Server(app), "http://127.0.0.1:5"
    code, out, err = _main(["--no-browser"], serve)
    assert code == 0 and seen == [{"epoch": 0, "project": None}, "closed"] and not err, err
    code, out, err = _main(["--no-browser", "--project", prj.folder], serve)
    assert code == 0 and seen[2]["epoch"] == 1 and seen[2]["project"]["name"] == "prj", err
    # a relative folder
    with contextlib.chdir(os.path.dirname(prj.folder)) if hasattr(contextlib, "chdir") else \
            contextlib.nullcontext():
        code, out, err = _main(["--no-browser", "--project", os.path.relpath(prj.folder)], serve)
    assert code == 0 and seen[4]["project"]["folder"] == prj.folder, err
    for more in (["--bundle", "b", "--recording", "r"], ["--recordings", "d"], ["--adapter", "x"],
                 ["--option", "a=1"], ["--recording-option", "a=1"]):
        code, out, err = _main(["--project", prj.folder] + more)
        assert code == 2 and err == "sbitool view: --project does not go with --recordings or " \
            "--bundle\n", (more, code, err)
    empty = _tmpdir("empty")
    code, out, err = _main(["--project", empty])
    assert code == 3 and err == "sbitool view: refused: Folder: no project.json in %s/\n" % empty
    # interrupted during a run: it is asked to stop, and said so
    for step, wait_s in (("one", S.STOP_WAIT_S), ("deaf", 0.2)):
        factory, fakes = _faked("dynamics")
        f = fakes["dynamics"]
        f.gate(step)

        def during(app):
            Client(app).job("dynamics", "run", subject=SUBJ, step=step)
            assert f.started[step].wait(WAIT_S)
        with mock.patch.object(Server, "during", staticmethod(during)), \
                mock.patch.object(SP, "engines", factory), \
                mock.patch.object(S.secrets, "token_urlsafe", lambda _n: TOKEN), \
                mock.patch.object(S, "STOP_WAIT_S", wait_s):
            code, out, err = _main(["--no-browser", "--project", prj.folder], serve)
        assert code == 0 and err == "Fake layout, %s was stopped; nothing of it is recorded\n" \
            % step, (code, err)
        f.go[step].set()
    # the command itself, on a socket
    p = subprocess.Popen([sys.executable, "-m", "sbitool", "view", "--no-browser", "--project",
                          prj.folder], cwd=_REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    try:
        line = p.stdout.readline()
        m = re.fullmatch(r"sbitool view: http://127\.0\.0\.1:(\d+)/\?token=(\S+)\n", line)
        assert m, line
        h = http.client.HTTPConnection("127.0.0.1", int(m.group(1)), timeout=WAIT_S)
        h.request("GET", "/api/project", headers={"X-Sbitool-Token": m.group(2)})
        r = h.getresponse()
        assert r.status == 200 and json.loads(r.read())["project"]["folder"] == prj.folder
        h.close()
        p.send_signal(signal.SIGINT)
        assert p.wait(WAIT_S) == 0
    finally:
        if p.poll() is None:
            p.kill()
        p.communicate()
    print("[T93j] no argument: no project, 0; --project 0, with another option 2, without a "
          "project file 3; a run stopped at the interrupt is named; the command on a socket")


def test_t93k_uploads():
    prj = _project("t93k")
    top = os.path.dirname(prj.folder)
    outside = {k: v for k, v in _snapshot(top).items() if not k.startswith("prj")}
    c = _open(prj)
    exports = os.path.join(prj.folder, "exports")
    fig, fig2 = "dynamics/b/r1/rates-1", "diagnostics/coverage"
    drawn = {"dynamics:rates": "a" * 64}

    def put(uid, name, data=PNG, **headers):
        return c.raw("PUT", "/api/uploads/%s?%s" % (uid, urllib.parse.urlencode({"name": name})),
                     data, {k.replace("_", "-"): v for k, v in headers.items()})
    uid = c.post("/api/uploads")[1]["upload"]
    code, body, _h = put(uid, fig, X_Sbitool_Drawn_From=json.dumps(drawn))
    assert code == 200 and json.loads(body) == {"name": fig, "bytes": len(PNG)}, body
    assert put(uid, fig2)[0] == 200 and put(uid, fig2, PNG + b"again")[0] == 200
    assert os.listdir(exports) == [".upload-" + uid]
    folder = os.path.join(exports, ".upload-" + uid)
    assert len(os.listdir(folder)) == 2
    bad = [("text", b"not a png"), (fig2, b"not a png"), (fig2, b""), (fig2, PNG[:8])]
    bad += [(n, PNG) for n in ("", "../x", "dynamics/../r1/p", "dynamics/b/../p", "/etc/passwd",
                               "dynamics/b/r1/a.png", "nodes/xyz/p", "diagnostics/b/r1/p", "x/p",
                               "dynamics/b/r1", "diagnostics/a\n")]
    for name, data in bad:
        code, body, _h = put(uid, name, data)
        assert code == 400 and _problem(json.loads(body), "Export set"), (name, code)
    for text in ("[1]", "{", '{"a": 1}'):
        assert put(uid, fig, X_Sbitool_Drawn_From=text)[0] == 400, text
    assert put("0" * 16, fig)[0] == 404 and put("..", fig)[0] in (404, 405)
    with mock.patch.dict(c.app.config, MAX_CONTENT_LENGTH=len(PNG) + 5):
        assert put(uid, fig, PNG + b"x" * 6)[0] == 413
    assert len(os.listdir(folder)) == 2
    # an export through a stand-in for block 94: it is given the files and what they draw
    fake, got = types.ModuleType("sbitool.exporting"), []

    def write(project, set, figures=None, drawn_from=None, panels=None,     # noqa: A002
              plan_digest=None, stale="refuse", progress=None, cancel=None):
        read = {}
        for n, p in (figures or {}).items():
            with open(p, "rb") as f:
                read[n] = f.read()
        got.append((project.folder, set, read, drawn_from, panels, plan_digest, stale))
        assert callable(progress) and cancel() is False
        if set == {"bad": 1}:
            raise Refusal("Export set", "no", "No.")
        return [project.path_for("exports", "s")]
    fake.write, fake.read_sets = write, lambda project: [{"name": "s"}]
    fake.read_summary = lambda project: {}
    fake.plan = lambda project, set, panels=None: {"digest": "d", "panels": panels}  # noqa: A002
    fake.save_sets = lambda project, sets: sets
    fake.save_summary = lambda project, changes: changes
    with mock.patch.dict(sys.modules, {"sbitool.exporting": fake}), \
            mock.patch.object(sbitool, "exporting", fake, create=True):
        assert c.call("export", "sets") == [{"name": "s"}] and c.call("export", "summary") == {}
        assert c.call("export", "plan", set={}, panels={"a": 1})["panels"] == {"a": 1}
        assert c.call("export", "save_sets", sets=[1]) == [1]
        assert c.call("export", "save_summary", changes={"show": "both"}) == {"show": "both"}
        j = c.done("export", "write", set={"name": "s"}, upload=uid, plan_digest="d")
        assert j["result"] == [os.path.join(exports, "s")] and j["about"]["layout"] is None
        assert got[0] == (prj.folder, {"name": "s"}, {fig: PNG, fig2: PNG + b"again"},
                          {fig: drawn}, None, "d", "refuse"), got[0]
        assert not os.path.exists(folder), "the upload outlived its export"
        assert put(uid, fig)[0] == 404
        j = c.wait(c.job("export", "write", set={}, upload=uid))
        assert _problem(j, "Export set", key="upload") and len(got) == 1
        # a refused export removes its upload too
        uid = c.post("/api/uploads")[1]["upload"]
        put(uid, fig)
        assert c.wait(c.job("export", "write", set={"bad": 1}, upload=uid))["state"] == "failed"
        assert os.listdir(exports) == []
    # closing the project, and the server's end; a folder it did not make stays
    mine = os.path.join(exports, ".upload-mine")
    os.mkdir(mine)
    for end in (lambda: c.post("/api/project/close"), c.app.extensions["sbitool"].desk.stop):
        if c.get("/api/project")[1]["project"] is None:
            c.post("/api/project/open", {"path": prj.folder})
        uid = c.post("/api/uploads")[1]["upload"]
        assert put(uid, fig)[0] == 200 and len(os.listdir(exports)) == 2
        end()
        assert os.listdir(exports) == [".upload-mine"]
    assert {k: v for k, v in _snapshot(top).items() if not k.startswith("prj")} == outside
    print("[T93k] 2 figures kept and given to the export with what they draw; %d refused; the "
          "folder gone after the export, after a refused one, at close and at the end; nothing "
          "outside the project" % (len(bad) + 6))


def test_t93l_generators():
    from sbitool.tests import test_smoke_tool_posteriors as TP
    _CLEAN.append(TP._cleanup)
    x = TP.ctx()                    # SKIP without the extractor or torch
    import torch
    prj = TP.clone("t93l")
    c, man, well = _open(prj), x.b.manifest, TP.WELL
    short = TP.SHORT
    c.done("posteriors", "run", subject=well, step="node", params=short)
    nid = "node:" + c.call("nodes", "resolve", spec=well)["id"]
    before = torch.get_rng_state(), np.random.get_state()
    # a node by its description and by its id: the same record, its arrays too
    a, b = (c.call("posteriors", "read", subject=s, step="node") for s in (well, nid))
    assert a == b and a["subject"] == nid
    with mock.patch.object(S, "B64_MAX", 0):
        a = c.call("posteriors", "read", subject=well, step="node")
        how = _equal_record(c, a, R.read(prj, "posteriors", nid, "node"), "posteriors", well,
                            "node")
    assert "reference" in how.values(), how
    assert c.call("posteriors", "states", subject=well, params=short)["node"]["state"] == "done"
    assert c.call("posteriors", "states", subject=TP.A1)["windows"]["state"] == "done"
    assert [s["id"] for s in c.call("posteriors", "steps")][:2] == ["windows", "draws"]
    assert isinstance(c.call("posteriors", "problems", subject=well), list)
    assert c.call("posteriors", "parts", subject=well, step="sample", params=short)["done"] == 0
    assert c.call("posteriors", "needs_on_disk", step="node")
    assert c.call("posteriors", "job_plan", subject=well, step="sample", params=short)["array"]
    # the bundle's own sample completes the defaults and bounds the rows
    rows = {r["key"]: r for r in c.call("config", "params", section="inference", subject=TP.A1,
                                        node=well)}
    assert rows["inference.n_post"]["step"] == man["M"]
    assert rows["inference.n_post"]["default"] == man["sample"]["n_post"]
    T_rec = R.read_record(prj, "posteriors", TP.A1, "windows")["summary"]["T_rec"]
    assert rows["inference.span.end_s"]["range"][1] == T_rec
    for m, a in (("levels", {}), ("nodes_of", {"level": "well"}), ("default_node",
                 {"subject": TP.A1}), ("read_hierarchy", {})):
        assert c.call("nodes", m, **a), m
    assert c.call("nodes", "save_hierarchy", data=c.call("nodes", "read_hierarchy"))["levels"] == []
    for e in R.LAYOUTS:
        c.call(e, "steps")
        c.call(e, "states", subject=None if e == "diagnostics" else TP.A1)
        assert isinstance(c.call(e, "problems", subject=None if e == "diagnostics" else TP.A1),
                          list), e
    assert c.call("diagnostics", "model")
    c.call("diagnostics", "training")
    assert c.call("embeddings", "verdict", subject=TP.A1) is None
    assert c.call("embeddings", "neighbour_parameters", subject=TP.A1) is None
    c.call("embeddings", "overlay", 400, subject=TP.A1, other=TP.A2)
    assert len(c.call("results", "entries")) >= 9
    assert c.call("processing", "metadata", subject=TP.A1)
    c.call("processing", "compliance", subject=TP.A1)
    j = c.done("project", "prepare", subject=TP.A1)
    assert j["result"]["model"] == R.digest_file(prj.describe()["model"]["path"])
    c.done("nodes", "propose_level", field="n_samples")
    after = torch.get_rng_state(), np.random.get_state()
    assert torch.equal(before[0], after[0]), "torch's global generator moved"
    assert all(np.array_equal(p, q) for p, q in zip(before[1], after[1])), "NumPy's moved"
    # the time asked for loads the processor: a run, and nothing written
    j = c.done("posteriors", "expected_cost", subject=nid, step="sample", params=short)
    assert j["result"]["seconds"] > 0 and j["lane"] == "run"
    # a node's job: `write` times the node's density itself, and may do so beside a run
    from sbitool.tests import test_smoke_tool_jobs as TJ
    _CLEAN.append(TJ.TS.cleanup)
    c.call("jobs", "save_cluster", data=TJ.cluster_of("/there", ["b"]))
    j = c.done("jobs", "expected", layout="posteriors", subject=nid, steps=["sample", "cond"],
               params=short)
    assert [e["stage"] for e in j["result"]] == ["sample", "cond"] and j["result"][0][
        "seconds"] > 0 and j["about"]["layout"] == "posteriors", j
    TP.PO._TIMED.clear()            # else `write` finds the time `expected` has just measured
    before = torch.get_rng_state()
    r = c.call("jobs", "write", layout="posteriors", subjects=[nid], steps=["sample", "cond"],
               params=short)
    assert [x["name"] for x in r["stages"]] == ["check", "sample", "sample_merge", "cond"], r
    assert TP.PO._TIMED and torch.equal(before, torch.get_rng_state()), "jobs.write moved it"
    # the bundle's sample lets a value outside the table's range be set: its own n_post
    n_post = man["sample"]["n_post"]
    assert c.call("config", "set_value", key="inference.n_post", value=n_post)[
        "inference.n_post"] == n_post
    c.call("config", "set_value", 400, key="inference.n_post", value=n_post + 1)    # M = 2
    # a refusal inside a job
    j = c.wait(c.job("posteriors", "run", subject=well, step="ppc"))
    assert j["state"] == "failed" and _problem(j), j
    print("[T93l] a node by description and id; contexts from the bundle and the records; the "
          "read, write, short and show calls left both global generators as they were, "
          "jobs.write of a node too")


def test_t93m_processing():
    from sbitool import workbench as WB
    from sbitool.tests import test_smoke_tool_processing as TP
    _CLEAN.append(TP._cleanup if hasattr(TP, "_cleanup") else lambda: [
        shutil.rmtree(d, ignore_errors=True) for d in TP._TMP])
    TP._need(True)
    top, data, subj = _tmpdir("t93m"), TP._data(), "batch1/rec_A"
    c, go, inside = _open(cls=Socket), threading.Event(), threading.Event()
    real_detect, real_view = WB.Workbench.detect, WB.Workbench.raw_view

    def held(fn):
        """The engine's own call, once the test lets it go on."""
        def call(*a, **k):
            inside.set()
            assert go.wait(WAIT_S)
            return fn(*a, **k)
        return call
    try:
        assert c.post("/api/project/create", {"parent": top, "name": "prj"})[1]["epoch"] == 1
        c.call("project", "add_source", kind="recordings", path=data, label="batch1",
               adapter="spikeinterface", pattern="rec_[AB]", options=TP.RAW_OPT)
        for k, v in TP.SETTINGS.items():
            c.call("config", "set_value", key=k, value=v)
        prj = P.open(os.path.join(top, "prj"))
        for s in ("filt", "ref"):
            c.done("processing", "run", subject=subj, step=s)
        # ---- the detection, held inside: busy, reads and a parameter meanwhile, a reload
        go.clear()
        inside.clear()
        with mock.patch.object(WB.Workbench, "detect", held(real_detect)):
            a = c.job("processing", "run", subject=subj, step="det")
            assert inside.wait(WAIT_S)
            b = c.job("processing", "run", 409, subject="batch1/rec_B", step="filt")
            assert b["job"] == a and _problem(b, "A run is in progress", "Processing, Detection")
            assert c.job("processing", "view", 409, subject=subj, t0=0, t1=1, n_px=50)["job"] == a
            assert c.call("processing", "states", subject=subj)["ref"]["state"] == "done"
            assert c.call("processing", "read", subject=subj, step="filt")["step"] == "filt"
            assert c.call("config", "set_value", key=TP.THR, value=6.0)[TP.THR] == 6.0
            c.call("project", "set_model", 409, path="/x.sbibundle")
            c.call("processing", "metadata", 409, subject=subj)
            page = Client(c.app, c.port)        # a page loaded now: it knows nothing
            mine = [j for j in page.get("/api/jobs")[1]["jobs"] if j["state"] == "running"]
            assert [(j["job"], j["about"]["step"]) for j in mine] == [(a, "det")], mine
            go.set()
            j = page.wait(a)
        assert j["state"] == "done" and j["progress"]["operation"] == "detect", j
        assert set(j["progress"]) == set(PG.RECORD_KEYS) and not j["cancelling"]
        # the parameter changed meanwhile: the record has the value of its start, and is stale
        assert j["result"]["params"][TP.THR] == 5.0
        assert c.call("processing", "states", subject=subj)["det"]["state"] == "stale"
        c.call("config", "set_value", key=TP.THR, value=5.0)
        # ---- cancelled: the detection runs to its end, nothing is recorded
        before = R.digest(prj, "processing", subj, "det")
        go.clear()
        inside.clear()
        with mock.patch.object(WB.Workbench, "detect", held(real_detect)):
            a = c.job("processing", "run", subject=subj, step="det", params={TP.THR: 7.0})
            assert inside.wait(WAIT_S)
            code, body, _h = c.ask("DELETE", "/api/jobs/%s" % a)
            assert code == 202 and "SpikeInterface's detection is one call" in body["line"], body
            b = c.job("processing", "run", subject=subj, step="det")    # the next, behind it
            assert c.look(b)["state"] == "queued"
            go.set()
            j = c.wait(a)
        assert j["state"] == "cancelled" and _problem(j, "Cancelled", "Detection: cancelled")
        assert c.wait(b)["state"] == "done" and R.digest(prj, "processing", subj, "det") != before
        # ---- a view cannot be stopped
        go.clear()
        inside.clear()
        with mock.patch.object(WB.Workbench, "raw_view", held(real_view)):
            v = c.job("processing", "view", subject=subj, t0=0.0, t1=1.0, n_px=80)
            assert inside.wait(WAIT_S)
            code, body, _h = c.ask("DELETE", "/api/jobs/%s" % v)
            assert code == 409 and _problem(body, line="this cannot be stopped")
            go.set()
            assert c.wait(v)["state"] == "done"
        # ---- the rest of the layout, each record through the three transports
        how = {}
        with mock.patch.object(S, "B64_MAX", 1000):     # these records are small
            for s in ("det", "win", "rates", "bursts", "stats", "hist"):
                if s != "det":
                    c.done("processing", "run", subject=subj, step=s)
                got = c.call("processing", "read", subject=subj, step=s)
                want = R.read(prj, "processing", subj, s)
                for n, w in _equal_record(c, got, want, "processing", subj, s).items():
                    how.setdefault(w, []).append("%s.%s" % (s, n))
        assert set(how) == {"inline", "base64", "reference"}, how
        assert "det.samples" in how["reference"] and "win.traces" in how["reference"], how
        assert {v["state"] for v in c.call("processing", "states", subject=subj).values()} == \
            {"done"}
        # ---- block 94 itself: the set, its plan, one uploaded figure, the export
        one = {"name": "s", "batches": ["batch1"], "contents": ["processing"], "formats": {
            "figures": "png", "tables": "csv", "arrays": "npz"}, "with_config": True,
            "with_project_file": False, "destination": None}
        assert c.call("export", "save_sets", sets=[one]) == c.call("export", "sets") == [one]
        assert c.call("export", "save_summary", changes={"show": "side"})["show"] == "side"
        panels = {"processing": [{"id": "map", "title": "Map", "step": "rates"}]}
        plan = c.call("export", "plan", set=one, panels=panels)
        assert plan["problems"] == [] and not plan["outside"], plan["problems"]
        fig = plan["figures"][0]
        assert fig["name"] == "processing/batch1/rec_A/map" and fig["digests"] == {
            "processing:rates": R.digest(prj, "processing", subj, "rates")}, fig
        for drawn, digest, state in (({"processing:rates": "0" * 64}, None, "failed"),
                                     (fig["digests"], "0" * 64, "failed"),
                                     (fig["digests"], plan["digest"], "done")):
            uid = c.post("/api/uploads")[1]["upload"]
            code, _b, _h = c.raw("PUT", "/api/uploads/%s?%s" % (uid, urllib.parse.urlencode(
                {"name": fig["name"]})), PNG, {"X-Sbitool-Drawn-From": json.dumps(drawn)})
            assert code == 200
            j = c.wait(c.job("export", "write", set=one, upload=uid, panels=panels,
                             plan_digest=digest))
            assert j["state"] == state, j
            assert state == "done" or _problem(j, "Export set"), j
            assert not [n for n in os.listdir(os.path.join(prj.folder, "exports"))
                        if n.startswith(SP.UPLOAD_PREFIX)]
        assert j["result"][-1].endswith("/export.json") and j["progress"]["stage"] == "manifest"
        png = [p for p in j["result"] if p.endswith("map.png")]
        with open(png[0], "rb") as f:
            assert len(png) == 1 and f.read() == PNG
        # ---- a refusal, over the wire
        j = c.wait(c.job("processing", "run", subject="batch1/none", step="filt"))
        assert j["state"] == "failed" and _problem(j), j
    finally:
        go.set()
        c.close()
    print("[T93m] rec_A over a socket: the eight steps; reads, a parameter and a reload during "
          "the detection; busy, cancelled with the next queued; arrays bit for bit: %s"
          % {k: len(v) for k, v in how.items()})


def test_t93n_jobs():
    from sbitool import jobs as J
    from sbitool.tests import test_smoke_tool_jobs as TJ
    from sbitool.tests import test_smoke_tool_processing as TP
    TP._need(True)
    _CLEAN.append(TJ.TS.cleanup)
    prj, subj, there = TP._project("t93n"), "batch1/rec_A", os.path.join(_tmpdir("t93n"), "there")
    shutil.copytree(TP._data(), os.path.join(there, "data"))
    c = _open(prj)
    ask = dict(layout="processing", subjects=[subj], steps=["filt", "ref", "det"])
    assert c.call("jobs", "read_cluster") is None
    _problem(c.call("jobs", "write", 400, **ask), "The cluster")
    cluster = TJ.cluster_of(there, ["batch1"])
    cluster["paths"]["model"] = None
    b = c.call("jobs", "save_cluster", 400, data=dict(cluster, queue=""))
    assert _problem(b, "The cluster") and c.call("jobs", "read_cluster") is None
    assert c.call("jobs", "save_cluster", data=cluster) == cluster == J.read_cluster(prj)
    assert c.call("jobs", "cluster_from_pipeline", config_path=TJ.LINDDUP) == \
        J.cluster_from_pipeline(TJ.LINDDUP)
    for path in (None, "", "linddup.json", os.path.relpath(TJ.LINDDUP), "/etc/passwd", there,
                 os.path.join(there, "none.json")):
        _problem(c.call("jobs", "cluster_from_pipeline", 400, config_path=path), "The cluster",
                 key="config_path")
    r = c.call("jobs", "write", **ask)
    assert set(r) == {"folder", "file", "text", "stages", "problems"}
    assert os.path.dirname(r["folder"]) == os.path.join(prj.folder, "jobs")
    with open(r["file"]) as f:
        assert f.read() == r["text"] and r["text"].startswith("#!/bin/bash")
    assert c.call("jobs", "read_plan", folder=r["folder"]) == S.encode(J.read_plan(r["folder"]))
    j = c.done("jobs", "expected", layout="processing", subject=subj, steps=ask["steps"])
    assert j["result"] == J.expected(prj, "processing", subj, ask["steps"]) and j["lane"] == "run"
    assert {x["not_started"] for x in c.call("jobs", "progress", folder=r["folder"])["stages"]} \
        == {1}
    # copied to the cluster, run there task by task, copied back somewhere else
    back = os.path.join(there, "back", os.path.basename(r["folder"]))
    shutil.copytree(r["folder"], back)
    for st in r["stages"]:
        TJ.TS.steps("task", "--job", back, "--stage", st["name"], "--task", 0)
    assert [x["fraction"] for x in c.call("jobs", "progress", folder=back)["stages"]] == [1.0, 1.0]
    plain = os.path.join(there, "data")
    for folder in (None, "", 3, "jobs", "../x", os.path.join(back, "plan.json"), back + "/none",
                   plain):
        for m in ("read_plan", "progress"):
            _problem(c.call("jobs", m, 400, folder=folder))
        j = c.wait(c.job("jobs", "load", folder=folder))
        assert j["state"] == "failed" and _problem(j), j
    assert c.call("processing", "states", subject=subj)["det"]["state"] == "not_run"
    before = _snapshot(back)
    j = c.done("jobs", "load", folder=back)
    assert len(j["result"]["loaded"]) == 3 and j["result"]["refused"] == [], j
    assert _snapshot(back) == before, "the folder copied back was changed"
    assert {c.call("processing", "states", subject=subj)[x]["state"] for x in ask["steps"]} == \
        {"done"}
    got = c.call("processing", "read", subject=subj, step="det")
    assert got["route"] == "hpc"
    _equal_record(c, got, R.read(prj, "processing", subj, "det"), "processing", subj, "det")
    print("[T93n] the cluster saved, a job written, its text and plan; run task by task in a copy "
          "elsewhere and loaded: 3 records done; 8 folders and 7 files refused")


def test_t93o_context_without_sample():
    """T93o. The context `bundle_sample` of the configuration ({"n_post", "seed", "M"} of the
    model file's manifest) cannot be had from a model file whose manifest does not hold them:
    it is None, as for a project without a model, and the server raises nothing (found
    2026-12-23: the Posteriors page asked it of a stand-in model and the server answered 500)."""
    from sbitool import bundle, server_project as SP
    eng = SP.ConfigEngine.__new__(SP.ConfigEngine)
    eng._project = types.SimpleNamespace(
        describe=lambda list_sources=False: {"model": {"found": True, "path": "model.sbi"}})
    cases = (({"M": 2, "sample": {"batch_rows": 7}}, None),
             ({"M": 2}, None),
             ({"sample": {"n_post": 40, "seed": 7}}, None),
             ({"M": 2, "sample": {"n_post": 40, "seed": 7}}, {"n_post": 40, "seed": 7, "M": 2}))
    for man, want in cases:
        with mock.patch.object(bundle, "read", lambda path, man=man: types.SimpleNamespace(manifest=man)):
            got = eng._context("bundle_sample", None, None)
        assert got == want, (man, got)


def test_te1_exclusions():
    """block E1 over the server: `set_value` with a subject writes that recording's list only;
    the kit's rows and values; `reset`; the list a page sends with a run."""
    H, D, other = T.EXCLUDED_HERE, T.DROPPED_HERE, "b/r2"
    prj = _project("te1", names=("r1", "r2"))
    c = _open(prj)
    got = c.call("config", "set_value", key=H, value=[5, 2], subject=SUBJ)
    assert got[H] == [2, 5] and got[D] == [], got
    got = c.call("config", "set_value", key=H, value=[7], subject=other)
    assert got[H] == [7] and T.stored(prj) == {H: {SUBJ: [2, 5], other: [7]}}, T.stored(prj)
    c.call("config", "set_value", key=D, value=[4], subject=other)
    path = os.path.join(prj.folder, "config", "sbitool.json")
    with open(path) as f:
        data = json.load(f)["processing"]
    assert data == {"excluded_electrodes_by_recording": {SUBJ: [2, 5], other: [7]},
                    "excluded_subregions_by_recording": {other: [4]}}, data
    before = _snapshot(prj.folder)
    for bad in ({SUBJ: [1]}, "3", [-1], [1.5], 3):
        _problem(c.call("config", "set_value", 400, key=H, value=bad, subject=SUBJ), key=H)
    _problem(c.call("config", "set_value", 400, key=H, value=[1], subject="no recording"), key=H)
    _problem(c.call("config", "set_value", 400, key=H, value=[1]), key=H)     # whose list?
    assert _snapshot(prj.folder) == before
    rows = {r["id"]: r for r in c.call("config", "params", section="processing", subject=SUBJ)}
    assert [(rows[i]["key"], rows[i]["kind"], rows[i]["default"]) for i in
            ("excluded_here", "dropped_here")] == [(H, "ids", []), (D, "ids", [])], rows
    for subject, want in ((SUBJ, ([2, 5], [])), (other, ([7], [4]))):
        v = c.call("config", "values", section="processing", subject=subject)
        assert (v[H], v[D]) == want, (subject, v)
    v = c.call("config", "values", section="processing")
    assert (v[H], v[D]) == ({SUBJ: [2, 5], other: [7]}, {other: [4]})
    # what a page sends with a run: its own list, or the stored mapping; the engine gets the mapping
    eng, seen = SP.engines(prj)["processing"], []

    def run(subject, step, params=None, **_k):
        seen.append(params)
        return {}
    with mock.patch.object(eng._engine, "run", run), \
            mock.patch.object(eng._engine, "problems", lambda s, params=None: [params]):
        for sent, want in (([9], {SUBJ: [9], other: [7]}), ([], {other: [7]}),
                           ({SUBJ: [1]}, {SUBJ: [1]})):
            eng.run(SUBJ, "win", params={H: sent, "processing.windows.window_bins": 64})
            assert seen[-1] == {H: want, "processing.windows.window_bins": 64}, seen[-1]
            assert eng.problems(SUBJ, params={H: sent}) == [{H: want}]
    assert [p["key"] for p in eng.problems(SUBJ, params={H: [-1]})] == [H]
    from sbitool import jobs
    with mock.patch.object(jobs, "write", lambda *a, params=None, **k: params):
        j = SP.engines(prj)["jobs"]
        assert j.write("processing", [SUBJ], ["win"], params={H: [9]}) == {
            H: {SUBJ: [9], other: [7]}}
    # reset: this recording's list alone, and the key itself when nothing is left
    assert c.call("config", "reset", key=H, subject=SUBJ)[H] == []
    assert T.stored(prj) == {H: {other: [7]}, D: {other: [4]}}
    assert c.call("config", "reset", key=H, subject=other)[H] == [] and T.stored(prj) == {
        D: {other: [4]}}
    print("[TE1] two recordings' lists set, shown and reset one by one; 7 refusals, the file as it "
          "was; a page's list becomes the mapping for the run and the job")


def test_te2_left_out():
    """block E2 over the server: `left_out_here` is one more by_recording row, set, shown, sent
    with a run and reset for one recording by block E1's code."""
    L, other = T.LEFT_OUT_HERE, "b/r2"
    prj = _project("te2", names=("r1", "r2"))
    c = _open(prj)
    assert c.call("config", "set_value", key=L, value=[5, 2], subject=SUBJ)[L] == [2, 5]
    assert c.call("config", "set_value", key=L, value=[7], subject=other)[L] == [7]
    assert T.stored(prj) == {L: {SUBJ: [2, 5], other: [7]}}, T.stored(prj)
    _problem(c.call("config", "set_value", 400, key=L, value=[1]), key=L)     # whose list?
    r, = [r for r in c.call("config", "params", section="inference", subject=SUBJ)
          if r["id"] == "left_out_here"]
    assert (r["key"], r["kind"], r["default"]) == (L, "ids", []), r
    for subject, want in ((SUBJ, [2, 5]), (other, [7]), ("b/r3", [])):
        assert c.call("config", "values", section="inference", subject=subject)[L] == want
    eng, seen = SP.engines(prj)["posteriors"], []

    def run(project, subject, step, params=None, **_k):
        seen.append(params)
        return {}
    with mock.patch.object(eng._module(), "run", run):
        eng.run(SUBJ, "windows", params={L: [9]})
    assert seen == [{L: {SUBJ: [9], other: [7]}}], seen
    # every other call of a page that sends its values; of a node, the file's mapping is read
    # (the page's list is that of the recording it shows, which the file holds already)
    sent, whole = {L: [9], "inference.seed": 7}, {L: {SUBJ: [9], other: [7]}, "inference.seed": 7}
    of_node = {"inference.seed": 7}
    named = ("node:well:" + SUBJ, "node:region:%s:1" % SUBJ, "node:batch:b",
             "node:0123456789abcdef")
    for fn, call in (("run", lambda s: eng.run(s, "node", params=sent)),
                     ("problems", lambda s: eng.problems(s, params=sent)),
                     ("states", lambda s: eng.states(s, params=sent)),
                     ("expected_cost", lambda s: eng.expected_cost(s, "cond", params=sent)),
                     ("parts", lambda s: eng.parts(s, "ccorr", params=sent)),
                     ("job_plan", lambda s: eng.job_plan(s, "ccorr", params=sent))):
        for s in (SUBJ,) + named:
            got = []
            with mock.patch.object(eng._module(), fn, lambda *a, **k: got.append(
                    k["params"] if "params" in k else next(x for x in a if isinstance(x, dict)))
                    or {}):
                call(s)
            assert got == [whole if s == SUBJ else of_node], (fn, s, got)
    from sbitool import jobs
    j = SP.engines(prj)["jobs"]
    with mock.patch.object(jobs, "write", lambda *a, params=None, **k: params):
        for subjects, want in (([SUBJ], whole), ([SUBJ, named[0]], whole),
                               ([named[2], SUBJ], whole), ([named[2]], of_node),
                               (list(named), of_node), ([SUBJ, other], sent)):
            assert j.write("posteriors", subjects, ["node"], params=sent) == want, subjects
    assert c.call("config", "reset", key=L, subject=SUBJ)[L] == []
    assert T.stored(prj) == {L: {other: [7]}}


CHECKS = [(k, v) for k, v in list(globals().items())
          if k.startswith(("test_t93", "test_te1", "test_te2"))]


def main():
    rows, bad, t0 = [], 0, time.time()
    only = set(sys.argv[1:])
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
