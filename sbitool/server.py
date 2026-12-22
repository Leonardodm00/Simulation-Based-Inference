"""Blocks 50 and 93: the engines over HTTP on 127.0.0.1, and the command
`view` (specs/SPEC.md blocks 50 and 93; sec. 2.9, D-190, D-242, D-311).

Thin: a request names an engine and one of its methods (METHODS), sends the
keyword arguments as a JSON object, and gets back what the method returned,
through `encode`. No number is computed here. A server shows EITHER a project
(block 93: the engines of sbitool.server_project, classes `_Desk` and `_Job`)
OR the two engines of block 50 ("workbench", block 68; "session", block 49;
class `_State`), which behave as before.

Routes (create_app)
    GET  /, GET /web/<path>     the front end's files (no token)
    GET  /api/info              version, engines open, METHODS, LONG, ACCESS,
                                CANCELLABLE, the project open
    GET  /api/project           the project open, or null, and its epoch
    POST /api/project/open, /create, /close
    GET  /api/folders           names of folders (and of model or project files)
    POST /api/call/<e>/<m>      a call made at once
    POST /api/jobs              a call run by a worker thread
    GET  /api/jobs[/<id>]       the jobs / one job (state, progress, result)
    DELETE /api/jobs/<id>       cancel a job, forget a finished one
    GET  /api/array             one large array of a record, as raw bytes
    POST /api/uploads, PUT /api/uploads/<id>    an export's figures

Every /api/ request carries the header X-Sbitool-Token (else 401); once the
port is known, a Host header 127.0.0.1:<port> or localhost:<port> and, when it
has an Origin, that of one of the two (else 403). A page may send the epoch of
the project it shows in X-Sbitool-Project: 409 when another one is open now.

The locks. Block 50's two engines are not thread-safe: calls and the worker
take one lock in turn, and a call made while a job is queued or running is
refused (409 "busy"). A project's methods follow their access class
(server_project.ACCESS): reading and changing a parameter are answered during
a run; one run at a time for all engines, in a worker thread.

Pure ASCII, LF only.
"""

import argparse
import base64
import collections
import datetime
import hashlib
import hmac
import itertools
import json
import math
import os
import secrets
import socket
import sys
import threading
import time
import traceback
import urllib.parse
import zipfile

import numpy as np

from sbitool import project as project_mod
from sbitool import results
from sbitool import server_project as SP
from sbitool.problems import Cancelled, Refusal, problem

INLINE_MAX = 64                 # elements: an array up to this travels as nested lists
B64_MAX = 65536                 # bytes: a record's array up to this travels in the JSON
KEEP_JOBS = 32
# the records whose arrays /api/array gives without reading them again
SERVED_MAX = 256
BODY_MAX = 16 * 1024 * 1024     # bytes of a JSON body
PNG_MAX = 64 * 1024 * 1024      # bytes of one uploaded figure
DEFAULT_PORT = 8765             # `view` without --port: a browser keeps its saved choices per port
PORT_TRIES = 20                 # when it is taken: the next free one of these, then any
STOP_WAIT_S = 5                 # at an interrupt, the wait for the active run to stop [s]

# block 50's engines, never on one server with a project
OLD_METHODS = {
    "workbench": ("recordings", "open", "describe", "metadata", "chain", "settings",
                  "set_settings", "raw_view", "detect", "spikes", "statistics", "bursts", "isi",
                  "kde", "histogram", "map", "boxes", "regions", "trace", "window_bands",
                  "configuration", "compliance", "state", "status", "burst_sizes"),
    "session": ("describe", "spikes", "statistics", "bursts", "set_excluded", "excluded",
                "subregions", "traces", "windows", "infer",
                "inferred", "window_posteriors", "window_posterior", "model", "reproduce"),
}
OLD_LONG = {"workbench": ("detect", "raw_view"), "session": ("windows", "infer")}
METHODS = dict(OLD_METHODS, **{e: tuple(m) for e, m in SP.ACCESS.items()})
LONG = dict(OLD_LONG, **{e: tuple(k for k, c in m.items() if c in SP.LANES)
                         for e, m in SP.ACCESS.items()})

TOKEN_HEADER = "X-Sbitool-Token"
PROJECT_HEADER = "X-Sbitool-Project"
DRAWN_HEADER = "X-Sbitool-Drawn-From"
DTYPE_HEADER, SHAPE_HEADER = "X-Sbitool-Dtype", "X-Sbitool-Shape"
RUNS_LOG = ("logs", "runs.jsonl")
HOSTS = ("127.0.0.1", "localhost")
EXIT_OK, EXIT_ARGS, EXIT_REFUSE = 0, 2, 3

_WEB_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
_EXT = "sbitool"                 # the app's key in app.extensions
_POLL_S = 0.05                   # a call's wait between two looks at the engine lock
_READ_TRIES = 3                  # a record replaced while its arrays are read is read again
_CHUNK = 1 << 20                 # bytes of a large array sent at once

# the dtypes a large array is sent in (SPEC block 50)
_WIRE = {"<f4", "<f8", "<i8", "|u1"}


class ServerError(ValueError):
    """A value that cannot be sent, or arguments the server refuses."""


# ------------------------------------------------------------------ codec

def _key(k):
    if isinstance(k, str):
        return k
    if isinstance(k, (int, np.integer)) and not isinstance(k, (bool, np.bool_)):
        return str(int(k))
    raise ServerError("a dict key of type %s cannot be sent (str or int keys only)"
                      % type(k).__name__)


def _wire_dtype(a):
    """The dtype a large array is sent in, or ServerError."""
    if a.dtype.kind == "f":
        return "<f4" if a.dtype == np.float32 else "<f8"
    if a.dtype.kind == "i":
        return "<i8"
    if a.dtype.kind == "u":
        if a.dtype.itemsize == 8 and a.size and int(a.max()) > np.iinfo(np.int64).max:
            raise ServerError("a uint64 array holds values beyond int64: it cannot be sent")
        return "<i8"
    if a.dtype.kind == "b":
        return "|u1"
    raise ServerError("an array of dtype %s and more than %d elements cannot be sent"
                      % (a.dtype, INLINE_MAX))


def encode(obj):
    """A JSON-serialisable copy of `obj` (json.dumps(..., allow_nan=False)
    succeeds on it): dict keys become str (str or int keys only); tuples
    become lists; numpy scalars become Python numbers; a float that is NaN or
    infinite becomes None; a numpy array of at most INLINE_MAX elements
    becomes nested lists (NaN becomes None), unless it is a float array that
    holds an infinity: then it travels in the base64 form, where +inf, -inf
    and NaN stay what they are (as nested lists the three would all arrive
    as None); a larger array becomes
    {"__ndarray__": True, "dtype": d, "shape": [...], "b64": ...}, the base64
    of its C-order little-endian bytes in d = "<f4" (float32), "<f8" (other
    floats), "<i8" (integers), "|u1" (bool), NaN kept in the bytes. None,
    bool, int and str are unchanged. Anything else: ServerError."""
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        return f if math.isfinite(f) else None
    if isinstance(obj, dict):
        return {_key(k): encode(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [encode(v) for v in obj]
    if isinstance(obj, np.ndarray):
        if obj.size <= INLINE_MAX and not (obj.dtype.kind == "f" and np.isinf(obj).any()):
            return encode(obj.tolist())
        d = _wire_dtype(obj)
        a = np.ascontiguousarray(obj, dtype=np.dtype(d))
        return {"__ndarray__": True, "dtype": d, "shape": [int(n) for n in obj.shape],
                "b64": base64.b64encode(a.tobytes()).decode("ascii")}
    raise ServerError("a value of type %s cannot be sent" % type(obj).__name__)


def _array(d):
    dtype, shape, b64 = d.get("dtype"), d.get("shape"), d.get("b64")
    if dtype not in _WIRE:
        raise ServerError("an encoded array's dtype must be one of %s, got %r"
                          % (sorted(_WIRE), dtype))
    if (not isinstance(shape, list)
            or not all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in shape)):
        raise ServerError("an encoded array's shape must be a list of integers >= 0, got %r"
                          % (shape,))
    if not isinstance(b64, str):
        raise ServerError("an encoded array's b64 must be a str")
    try:
        raw = base64.b64decode(b64.encode("ascii"), validate=True)
    except (ValueError, UnicodeEncodeError) as exc:
        raise ServerError("an encoded array's b64 is not base64: %s" % exc)
    dt = np.dtype(dtype)
    n = int(np.prod(shape, dtype=np.int64))
    if len(raw) != n * dt.itemsize:
        raise ServerError("an encoded array of shape %s and dtype %s needs %d bytes, got %d"
                          % (shape, dtype, n * dt.itemsize, len(raw)))
    a = np.frombuffer(raw, dtype=dt).reshape(shape).copy()
    # "|u1" is only ever sent for a bool array: decode is its inverse
    return a.astype(bool) if dtype == "|u1" else a


def decode(obj):
    """`obj` (as encode gives it, e.g. after json.loads) with every
    {"__ndarray__": True, ...} dict turned back into a numpy array of its
    dtype and shape ("|u1" back to bool): the inverse of encode on arrays.
    For Python clients and the tests. ServerError on a malformed array."""
    if isinstance(obj, dict):
        if obj.get("__ndarray__") is True:
            return _array(obj)
        return {k: decode(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [decode(v) for v in obj]
    return obj


# ------------------------------------------------------------- the jobs

def _first_line(exc):
    text = str(exc).strip()
    return text.splitlines()[0] if text else type(exc).__name__


def _outcome(exc):
    """(status, error text) of an exception raised by an engine's method."""
    if isinstance(exc, (ValueError, TypeError)) and not isinstance(exc, ServerError):
        return 400, _first_line(exc)
    traceback.print_exception(type(exc), exc, exc.__traceback__, file=sys.stderr)
    return 500, "%s: %s" % (type(exc).__name__, _first_line(exc))


class _State:
    """Block 50's engines, their job table, their lock and their worker."""

    def __init__(self, engines, token, port):
        self.engines = engines
        self.token = token.encode("utf-8")
        self.port = port
        self.lock = threading.Lock()          # guards the fields below
        self.engine_lock = threading.Lock()   # one thread on the engines at a time
        self.jobs = collections.OrderedDict()     # id -> public dict
        self.args = {}                            # id -> the call's arguments
        self.queue = collections.deque()          # ids queued, in order
        self.finished = collections.deque()       # ids finished, in finishing order
        self.worker = None
        self.ids = itertools.count(1)
        self.desk = None                          # the project's side (`_Desk`)

    # under self.lock
    def active(self):
        for jid, job in self.jobs.items():
            if job["state"] == "running":
                return jid
        return self.queue[0] if self.queue else None

    # under self.lock
    def finish(self, jid):
        self.finished.append(jid)
        self.args.pop(jid, None)
        while len(self.finished) > KEEP_JOBS:
            old = self.finished.popleft()
            self.jobs.pop(old, None)

    def submit(self, engine, method, args):
        with self.lock:
            jid = str(next(self.ids))
            self.jobs[jid] = {"job": jid, "engine": engine, "method": method,
                              "state": "queued", "progress": None}
            self.args[jid] = args
            self.queue.append(jid)
            if self.worker is None:
                self.worker = threading.Thread(target=self.work, name="sbitool-jobs",
                                               daemon=True)
                self.worker.start()
        return jid

    def work(self):
        """The one worker: runs the queued jobs in order, ends when the queue
        is empty (the next submit starts a new one)."""
        while True:
            with self.lock:
                if not self.queue:
                    self.worker = None
                    return
                jid = self.queue.popleft()
                job = self.jobs[jid]
                job["state"] = "running"
                args = self.args[jid]

            def progress(record, _job=job):
                rec = encode(record)
                with self.lock:
                    _job["progress"] = rec

            obj = self.engines[job["engine"]]
            if callable(getattr(obj, job["method"])):
                args = dict(args, progress=progress)
            with self.engine_lock:
                try:
                    value = encode(_invoke(obj, job["method"], args))
                    state, key = "done", "result"
                except Exception as exc:      # every outcome is the job's, reported on it
                    value = _outcome(exc)[1]
                    state, key = "failed", "error"
            with self.lock:
                job["state"] = state
                job[key] = value
                self.finish(jid)


# ------------------------------------------------------- the project: its answers

QUEUED, RUNNING, DONE, FAILED, CANCELLED = "queued", "running", "done", "failed", "cancelled"
_NO_ARGS = "The tool does not accept these arguments."


class _Refused(Exception):
    """An answer other than a result: its status and block 93's error body."""

    def __init__(self, status, prob, error=None, problems=(), job=None):
        super().__init__(error or prob["line"])
        self.status = status
        self.body = {"error": error or prob["line"], "problem": prob, "problems": list(problems)}
        if job is not None:
            self.body["job"] = job


def _request_refused(line, what=_NO_ARGS, status=400):
    return _Refused(status, problem("The request", line, what))


def _no_project():
    return _Refused(409, problem("No project", "no project is open",
                                 "Create a project or open one first."))


def _busy(title, jid):
    return _Refused(409, problem("A run is in progress", title,
                                 "Cancel it to start another, or wait until it ends."),
                    error="busy", job=jid)


def _changed(layout, step):
    return _Refused(409, problem("The result changed", "%s:%s" % (layout, step), "It was computed "
                                 "again after this page read it: read it again."))


def _another_project():
    return _Refused(409, problem("Another project", "another project is open now",
                                 "It was opened after this page was loaded: load the page again."),
                    error="another project")


def _outcome_of(exc):
    """The _Refused that says what the exception `exc` of a project's method
    is; one that is not a refusal also leaves its traceback on stderr."""
    if isinstance(exc, _Refused):
        return exc
    if isinstance(exc, SP.NotAvailable):
        return _Refused(409, problem("Not available yet", exc.line,
                                     "This part of the tool is still to be built."))
    if isinstance(exc, Refusal):
        return _Refused(400, exc.as_problem(), _first_line(exc), exc.problems)
    if isinstance(exc, (ValueError, TypeError)) and not isinstance(exc, ServerError):
        return _request_refused(_first_line(exc))
    traceback.print_exception(type(exc), exc, exc.__traceback__, file=sys.stderr)
    line = "%s: %s" % (type(exc).__name__, _first_line(exc))
    return _Refused(500, problem("The step failed", line, "This is an error of the tool, not a "
                                 "refusal; the terminal has the details."))


# ------------------------------------------------------- the project: its records

# a record given to a page: its JSON's path, its npz (None without one), the npz's (size, mtime_ns)
_Served = collections.namedtuple("_Served", "jpath npath stat")


def _npz_stat(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


class _Records:
    """The records one open project gave to its pages: which files a digest
    stands for, so that /api/array answers with the arrays of the very record
    the page read, or not at all."""

    def __init__(self):
        self.lock = threading.Lock()
        self.served = collections.OrderedDict()     # digest -> _Served, the last SERVED_MAX

    def keep(self, rec):
        """The _Served of a record as results.read_record gives it."""
        npz = rec["outputs"]["npz"]
        npath = None if npz is None else os.path.join(os.path.dirname(rec["path"]), npz)
        s = _Served(rec["path"], npath, None if npath is None else _npz_stat(npath))
        with self.lock:
            self.served[rec["digest"]] = s
            self.served.move_to_end(rec["digest"])
            while len(self.served) > SERVED_MAX:
                self.served.popitem(last=False)
        return s

    def get(self, digest):
        with self.lock:
            return self.served.get(digest)

    @staticmethod
    def current(served, digest):
        """Whether the files are still the record `digest`. results.write
        removes the old JSON before it replaces the npz, so a look before and
        one after reading the npz are enough."""
        try:
            with open(served.jpath, "rb") as f:
                same = hashlib.sha256(f.read()).hexdigest() == digest
            return same and (served.npath is None or _npz_stat(served.npath) == served.stat)
        except OSError:
            return False

    def travel(self, read):
        """The JSON form of the record read() gives (results.read_record's, or
        None): without "path", with "arrays" {name: nested lists | base64 |
        {"__array_ref__": True, "name", "dtype", "shape", "bytes", "digest"}}
        by their size (INLINE_MAX elements, B64_MAX bytes as sent). The arrays
        behind a reference are not loaded."""
        for _try in range(_READ_TRIES):
            rec = read()
            if not isinstance(rec, dict) or "outputs" not in rec or "path" not in rec:
                return encode(rec)
            try:
                served = self.keep(rec)
                arrays = self._arrays(rec, served)
            except (OSError, KeyError, zipfile.BadZipFile):     # replaced meanwhile
                continue
            if self.current(served, rec["digest"]):
                return dict(encode({k: v for k, v in rec.items() if k != "path"}), arrays=arrays)
        raise _changed(rec["layout"], rec["step"])

    @staticmethod
    def _arrays(rec, served):
        out, small = {}, []
        for name, a in rec["outputs"]["arrays"].items():
            size = int(np.prod(a["shape"], dtype=np.int64))
            if size > INLINE_MAX:
                d = _wire_dtype(np.empty(0, dtype=np.dtype(a["dtype"])))
                n_bytes = size * np.dtype(d).itemsize
                if n_bytes > B64_MAX:
                    out[name] = {"__array_ref__": True, "name": name, "dtype": d,
                                 "shape": a["shape"], "bytes": n_bytes, "digest": rec["digest"]}
                    continue
            small.append(name)
        if small:
            with np.load(served.npath, allow_pickle=False) as z:
                out.update((n, encode(z[n])) for n in small)
        return out

    def array(self, obj, project, layout, subject, step, name, digest):
        """(array, wire dtype) of one array of the record `digest` of (layout,
        subject, step); `obj` the layout's adapter. 409 when the record there
        is no longer that one, 404 when it has no such array."""
        subject = obj.record_subject(subject)
        jpath = os.path.join(results.record_dir(project, layout, subject), "%s.json" % step)
        served = self.get(digest)
        if served is None:                  # after a restart, or long ago: verified again
            rec = obj.read(subject, step)
            if rec is None or rec["digest"] != digest:
                raise _changed(layout, step)
            try:
                served = self.keep(rec)
            except OSError:
                raise _changed(layout, step) from None
        if served.jpath != jpath or not self.current(served, digest):
            raise _changed(layout, step)
        a = None
        if served.npath is not None:
            try:
                with np.load(served.npath, allow_pickle=False) as z:
                    a = z[name] if name in z.files else None
            except (OSError, KeyError, zipfile.BadZipFile):
                raise _changed(layout, step) from None
        if not self.current(served, digest):
            raise _changed(layout, step)
        if a is None:
            raise _request_refused("%s:%s has no array %r" % (layout, step, name), status=404)
        d = _wire_dtype(a)
        return np.ascontiguousarray(a, dtype=np.dtype(d)).reshape(a.shape), d


# ------------------------------------------------------- the project: its jobs

# the project open: `epoch` grows at each open, create and close
_View = collections.namedtuple("_View", "epoch project engines records")


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class _Job:
    """One call of a method of the class "run" or "show"; its fields are
    written under the desk's lock."""

    def __init__(self, jid, lane, view, engine, method, args, title):
        self.id, self.lane, self.view = jid, lane, view
        self.engine, self.method, self.args, self.title = engine, method, args, title
        self.about = {"layout": engine if engine in results.LAYOUTS else args.get("layout")}
        self.about.update((k, args.get(k)) for k in ("subject", "step", "params"))
        # its is_set is the engine's `cancel`; set on a queued job: it was taken off its queue
        self.stop = threading.Event()
        self.cancellable = method in SP.CANCELLABLE.get(engine, ())
        self.state, self.progress, self.outcome = QUEUED, None, {}
        self.submitted, self.started, self.finished = _now_utc(), None, None

    def public(self, with_result=True):
        out = {"job": self.id, "engine": self.engine, "method": self.method, "lane": self.lane,
               "about": self.about, "state": self.state, "cancelling": self.stop.is_set(),
               "progress": self.progress, "submitted_utc": self.submitted,
               "started_utc": self.started, "finished_utc": self.finished}
        out.update((k, v) for k, v in self.outcome.items() if with_result or k != "result")
        return out


class _Desk:
    """The project's side of one app: the project open, the access classes of
    its methods (server_project.ACCESS) and the jobs' two lanes.

    Locks, always taken in this order: `write_lock` (one writer at a time; a
    job is submitted and the project is replaced under it too, so that no job
    starts while something of the class "hold" is under way); an engine's own
    (Processing's); `lock`, which guards the fields and is held for moments."""

    def __init__(self, factory, project, ids):
        self.factory = factory
        self.lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.engine_locks = {"processing": threading.Lock()}    # its Workbenches are kept
        self.ids = ids
        self.jobs = collections.OrderedDict()               # id -> _Job
        self.finished = collections.deque()                 # ids, in finishing order
        self.queues = {lane: collections.deque() for lane in SP.LANES}
        self.workers = dict.fromkeys(SP.LANES)              # the thread of each lane, or None
        self.view = _View(0, None, {}, _Records())
        if project is not None:
            self.view = _View(1, project, factory(project), _Records())

    # -------------------------------------------------------- the project
    def replace(self, make):
        """Opens the project make() returns, or none when it returns None. A
        refusal of make() leaves the open one open."""
        with self.write_lock:
            self._idle()
            project = make()
            engines = {} if project is None else self.factory(project)
            with self.lock:
                old, self.view = self.view, _View(self.view.epoch + 1, project, engines,
                                                  _Records())
        self._release(old)

    @staticmethod
    def _release(view):
        for obj in view.engines.values():
            close = getattr(obj, "close", None)
            if close is not None:
                close()

    def shown(self):
        """{"epoch", "project"} as the front page asks for it."""
        view = self.view
        return {"epoch": view.epoch, "project": None if view.project is None else
                view.project.describe(list_sources=False)}

    def _is_current(self, view):
        if view.epoch != self.view.epoch:
            raise _another_project()

    # -------------------------------------------------------- what is active
    # under self.lock
    def _active(self, lane=None, engine=None):
        return [j for j in self.jobs.values() if j.state in (QUEUED, RUNNING)
                and (lane is None or j.lane == lane) and (engine is None or j.engine == engine)]

    def _idle(self, engine=None):
        with self.lock:
            active = self._active(engine=engine)
        if active:
            raise _busy(active[0].title, active[0].id)

    # -------------------------------------------------------- a method
    def target(self, view, engine, method, args):
        """(the engine's adapter, the method's class); _Refused otherwise."""
        kind = SP.ACCESS.get(engine, {}).get(method)
        if kind is None:
            raise _request_refused("no method %r of an engine %r" % (method, engine),
                                   "The page asked for something this tool does not have.", 404)
        if view.project is None:
            raise _no_project()
        own = SP.OWN_ARGS.get((engine, method), ())
        bad = [a for a in SP.SERVER_ARGS if a in args and a not in own]
        if bad:
            raise _request_refused("%s is the server's argument, not the client's" % bad[0])
        obj = view.engines.get(engine)
        if not hasattr(obj, method):
            raise _request_refused("the engine %r has no method %r" % (engine, method),
                                   "The page asked for something this tool does not have.", 404)
        load = getattr(obj, "load_module", None)
        if load is not None:
            load()
        return obj, kind

    def call(self, view, engine, method, args):
        """The JSON form of what the method returns, under its class's rule."""
        obj, kind = self.target(view, engine, method, args)
        if kind in SP.LANES:
            raise _request_refused("%s.%s runs as a job" % (engine, method),
                                   "It takes time: ask for it at /api/jobs.")

        def answer():
            if method == "read" and engine in results.LAYOUTS:
                return view.records.travel(lambda: obj.read(**args))
            return encode(getattr(obj, method)(**args))

        if kind == SP.READ:
            return answer()
        if kind == SP.SHORT:
            lock = self.engine_locks[engine]
            while True:
                self._idle(engine)
                if lock.acquire(timeout=_POLL_S):
                    break
            try:
                return answer()
            finally:
                lock.release()
        with self.write_lock:
            self._is_current(view)
            if kind == SP.HOLD:
                self._idle()
            return answer()

    # -------------------------------------------------------- the jobs
    def submit(self, view, engine, method, args):
        """The id of the job. One run at a time for all engines; behind a run
        that was asked to stop, one more may wait. Of the lane "show", jobs
        queue in order, but not for an engine whose run holds its lock."""
        obj, kind = self.target(view, engine, method, args)
        if kind not in SP.LANES:
            raise _request_refused("%s.%s is not a job" % (engine, method),
                                   "It answers at once: ask for it at /api/call.")
        title = getattr(obj, "title", None)
        title = "%s, %s" % (engine, args.get("step", method)) if title is None else \
            title(method, args.get("step"))
        with self.write_lock:
            self._is_current(view)
            with self.lock:
                if kind == SP.RUN:
                    a = self._active(SP.RUN)
                    stopping = len(a) == 1 and a[0].state == RUNNING and a[0].stop.is_set()
                    if a and not stopping:
                        raise _busy(a[-1].title, a[-1].id)
                elif engine in self.engine_locks:
                    a = self._active(SP.RUN, engine)
                    if a:
                        raise _busy(a[0].title, a[0].id)
                job = _Job(str(next(self.ids)), kind, view, engine, method, args, title)
                self.jobs[job.id] = job
                self.queues[kind].append(job)
                if self.workers[kind] is None:
                    self.workers[kind] = threading.Thread(
                        target=self._work, args=(kind,), name="sbitool-%s" % kind, daemon=True)
                    self.workers[kind].start()
        return job.id

    def _work(self, lane):
        """A lane's worker: runs its jobs in order, ends when none is left
        (the next submit starts a new one). A job waits, queued, for its
        engine's lock."""
        while True:
            with self.lock:
                if not self.queues[lane]:
                    self.workers[lane] = None
                    return
                job = self.queues[lane][0]
            lock = self.engine_locks.get(job.engine)
            held = False
            while lock is not None and not held and not job.stop.is_set():
                held = lock.acquire(timeout=_POLL_S)
            try:
                with self.lock:
                    go = not job.stop.is_set()      # else cancelled while it waited
                    if go:
                        self.queues[lane].popleft()
                        job.state, job.started = RUNNING, _now_utc()
                if go:
                    self._execute(job)
            finally:
                if held:
                    lock.release()

    def _execute(self, job):
        def progress(record):
            rec = encode(record)
            with self.lock:
                job.progress = rec
        args = dict(job.args, progress=progress)
        if job.cancellable:
            args["cancel"] = job.stop.is_set
        try:
            obj = job.view.engines[job.engine]
            state, out = DONE, {"result": encode(getattr(obj, job.method)(**args))}
        except Cancelled as exc:
            state, out = CANCELLED, _outcome_of(exc).body
        except BaseException as exc:    # also the SystemExit of a pipeline's script
            state, out = FAILED, _outcome_of(exc).body
        self._finish(job, state, out)

    def _finish(self, job, state, outcome):
        """Ends a job: its upload removed and its line in the log written
        before its state says so."""
        finished = _now_utc()
        uploads = getattr(job.view.engines.get(job.engine), "uploads", None)
        if uploads is not None:
            uploads.remove(job.args.get("upload"))
        if job.lane == SP.RUN:
            self._log(job, state, finished, outcome.get("problem"))
        with self.lock:
            job.state, job.outcome, job.finished = state, outcome, finished
            job.view = job.args = None      # a closed project's engines are not kept by its jobs
            self.finished.append(job.id)
            while len(self.finished) > KEEP_JOBS:
                self.jobs.pop(self.finished.popleft(), None)

    @staticmethod
    def _log(job, state, finished, prob):
        line = {"started_utc": job.started, "finished_utc": finished, "engine": job.engine,
                "method": job.method, "about": job.about, "state": state, "problem": prob}
        try:
            path = job.view.project.path_for(*RUNS_LOG, parents=True)
            with open(path, "a", encoding="ascii", newline="\n") as f:
                f.write(json.dumps(line, sort_keys=True, ensure_ascii=True) + "\n")
        except (OSError, ValueError) as exc:        # the run's own outcome does not change
            sys.stderr.write("sbitool view: %s was not written: %s\n"
                             % ("/".join(RUNS_LOG), _first_line(exc)))

    def job(self, jid):
        """The job's public form, or None."""
        with self.lock:
            job = self.jobs.get(jid)
            return None if job is None else job.public()

    def listing(self):
        with self.lock:
            return [j.public(with_result=False) for j in self.jobs.values()]

    def delete(self, jid):
        """(body, status) of a DELETE: a queued job is cancelled, a running
        one asked to stop, a finished one forgotten. None: no such job."""
        with self.lock:
            job = self.jobs.get(jid)
            if job is None:
                return None
            if job.state == RUNNING:
                if not job.cancellable:
                    raise _Refused(409, problem(job.title, "this cannot be stopped",
                                                "It runs to its end."), job=jid)
                job.stop.set()
                line = SP.CANCEL_LINES.get((job.engine, str(job.args.get("step"))),
                                           SP.CANCEL_LINE)
                return {"job": jid, "state": RUNNING, "cancelling": True, "line": line}, 202
            if job.state != QUEUED:
                del self.jobs[jid]
                self.finished.remove(jid)
                return {"job": jid, "forgotten": True}, 200
            if job.stop.is_set():               # another request is cancelling it
                return {"job": jid, "state": CANCELLED}, 200
            job.stop.set()
            self.queues[job.lane].remove(job)
        self._finish(job, CANCELLED, _outcome_of(Cancelled("%s: cancelled" % job.title)).body)
        return {"job": jid, "state": CANCELLED}, 200

    # -------------------------------------------------------- the end
    def stop(self, wait_s=None):
        """At the server's end: asks the active run to stop, waits for it at
        most `wait_s` s (None: STOP_WAIT_S), removes the uploads. Returns the
        run's title when it did not finish, else None."""
        wait_s = STOP_WAIT_S if wait_s is None else wait_s
        with self.lock:
            active = self._active(SP.RUN)
            for job in active:
                job.stop.set()
            self.queues[SP.RUN].clear()         # what never started
        t_end = time.monotonic() + wait_s
        while active and active[0].state == RUNNING and time.monotonic() < t_end:
            time.sleep(_POLL_S)
        self._release(self.view)
        return active[0].title if active and active[0].state != DONE else None


# ------------------------------------------------------------------ the app

def _json(obj, status=200):
    import flask
    return flask.Response(json.dumps(obj, allow_nan=False), status=status,
                          mimetype="application/json")


def _target(state, engine, method):
    """None when the engine's method may be called, else (status, body)."""
    if method not in OLD_METHODS[engine]:
        return 404, {"error": "the %s has no method %r" % (engine, method)}
    obj = state.engines.get(engine)
    if obj is None:
        return 409, {"error": "no %s is open" % engine}
    if not hasattr(obj, method):
        return 404, {"error": "the %s has no method %r" % (engine, method)}
    return None


def _invoke(obj, method, args):
    """What the engine's `method` returns for the keyword arguments `args`;
    a name of METHODS that is a value on the engine (a property, e.g. the
    session's `excluded`) is read, and takes no argument (TypeError)."""
    attr = getattr(obj, method)
    if callable(attr):
        return attr(**args)
    if args:
        raise TypeError("%r is a value and takes no argument (got %s)"
                        % (method, ", ".join(sorted(args))))
    return attr


def _array_body(a):
    """The C-order bytes of a contiguous array, in chunks (a whole copy of a
    large one would double its memory)."""
    flat = a.reshape(-1)
    n = max(1, _CHUNK // max(1, a.itemsize))
    for i in range(0, flat.size, n):
        yield flat[i:i + n].tobytes()


def create_app(engines, token, web_root=None, port=None, project=None, factory=None):
    """The Flask application, with the access token `token` (str).

    engines   {"workbench": object or None, "session": object or None}, block
              50's, or {}
    web_root  the folder of the front end's files (default: the package's web/)
    port      int or None: when set (here or by `serve`, which sets the port it
              bound), every /api/ request needs a Host header 127.0.0.1:<port>
              or localhost:<port>, and an Origin, when it has one, of the same
    project   a project.Project opened from the start, or None; never together
              with an engine of block 50 (ServerError)
    factory   factory(project) -> {engine name: object}, called at every open
              and create; default server_project.engines

    Routes and status codes: the module's docstring and SPEC blocks 50 and 93."""
    import flask
    from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

    if not isinstance(token, str) or not token:
        raise ServerError("the token must be a non-empty str")
    unknown = set(engines) - set(OLD_METHODS)
    if unknown:
        raise ServerError("unknown engines %s (the engines: %s)"
                          % (sorted(unknown), ", ".join(OLD_METHODS)))
    engines = {name: engines.get(name) for name in OLD_METHODS}
    has_old = any(obj is not None for obj in engines.values())
    if has_old and project is not None:
        raise ServerError("a server shows a project, or a workbench and a session, not both")
    root = os.path.abspath(web_root if web_root is not None else _WEB_ROOT)
    state = _State(engines, token, port)
    desk = state.desk = _Desk(SP.engines if factory is None else factory, project, state.ids)

    app = flask.Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = PNG_MAX      # the largest body of any route
    app.extensions[_EXT] = state

    def refused(exc):
        return _json(exc.body, exc.status)

    def plain(text, status):
        return _json({"error": text, "problem": None, "problems": []}, status)

    def answered(fn):
        """fn()'s Response, or block 93's error."""
        try:
            return fn()
        except (Exception, SystemExit) as exc:      # every outcome is mapped to a status
            return refused(_outcome_of(exc))

    @app.before_request
    def _guard():
        req = flask.request
        if not req.path.startswith("/api/"):
            return None
        given = req.headers.get(TOKEN_HEADER)
        if given is None or not hmac.compare_digest(given.encode("utf-8"), state.token):
            return plain("a missing or wrong %s header" % TOKEN_HEADER, 401)
        if state.port is not None:
            allowed = ["%s:%d" % (h, state.port) for h in HOSTS]
            if req.headers.get("Host") not in allowed:
                return plain("the Host must be one of %s" % ", ".join(allowed), 403)
            origin = req.headers.get("Origin")
            if origin is not None and origin not in ["http://" + h for h in allowed]:
                return plain("a request of another origin", 403)
        if req.method == "POST":
            if (req.content_length or 0) > BODY_MAX or len(req.get_data()) > BODY_MAX:
                return plain("the body is larger than %d bytes" % BODY_MAX, 413)
            if not isinstance(req.get_json(force=True, silent=True), dict):
                return plain("the body must be a JSON object", 400)
        flask.g.view = desk.view        # the project this request is about, to its end
        epoch = req.headers.get(PROJECT_HEADER)
        if epoch is not None and epoch != str(flask.g.view.epoch):
            return refused(_another_project())
        return None

    @app.after_request
    def _headers(response):
        if flask.request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(HTTPException)
    def _http_error(exc):
        if not flask.request.path.startswith("/api/"):
            return exc
        return plain("%s: %s" % (exc.name, exc.description), exc.code)

    @app.get("/")
    def _index():
        return flask.send_from_directory(root, "index.html")

    @app.get("/web/<path:path>")
    def _web(path):
        return flask.send_from_directory(root, path)    # NotFound (404) outside root

    @app.get("/api/info")
    def _info():
        from sbitool import __version__
        view = flask.g.view
        is_open = {name: obj is not None for name, obj in engines.items()}
        is_open.update(dict.fromkeys(view.engines, True))
        return _json({"version": __version__,
                      "engines": is_open,
                      "methods": {k: list(v) for k, v in METHODS.items()},
                      "long": {k: list(v) for k, v in LONG.items()},
                      "access": SP.ACCESS,
                      "cancellable": {k: list(v) for k, v in SP.CANCELLABLE.items()},
                      "project": None if view.project is None else
                      {"epoch": view.epoch, "name": view.project.name,
                       "folder": view.project.folder}})

    # -------------------------------------------------- the project and the folders
    @app.get("/api/project")
    def _project():
        return answered(lambda: _json(desk.shown()))

    def _replace(make):
        def do():
            if has_old:
                raise _Refused(409, problem(
                    "No project here", "this server shows recordings or a model file",
                    "Start `view` without --recordings and --bundle to work on a project."))
            desk.replace(lambda: make(**flask.request.get_json(force=True)))
            return _json(desk.shown())
        return answered(do)

    @app.post("/api/project/open")
    def _open():
        def make(path):
            return project_mod.open(path)
        return _replace(make)

    @app.post("/api/project/create")
    def _create():
        def make(parent, name, from_file=None):
            return project_mod.create(parent, name, from_file=from_file)
        return _replace(make)

    @app.post("/api/project/close")
    def _close():
        def make():
            return None
        return _replace(make)

    @app.get("/api/folders")
    def _folders():
        q = flask.request.args
        return answered(lambda: _json(SP.folder_listing(q.get("path"), q.get("files"))))

    # -------------------------------------------------- calls and jobs
    @app.post("/api/call/<engine>/<method>")
    def _call(engine, method):
        args = flask.request.get_json(force=True)
        if engine not in OLD_METHODS:
            return answered(lambda: _json({"result": desk.call(flask.g.view, engine, method,
                                                               args)}))
        no = _target(state, engine, method)
        if no:
            return _json(no[1], no[0])
        while True:
            with state.lock:
                busy = state.active()
            if busy is not None:
                return _json({"error": "busy", "job": busy}, 409)
            if state.engine_lock.acquire(timeout=_POLL_S):
                break
        try:
            value = encode(_invoke(engines[engine], method, args))
        except Exception as exc:     # every outcome is mapped to a status (SPEC block 50)
            status, text = _outcome(exc)
            return _json({"error": text}, status)
        finally:
            state.engine_lock.release()
        return _json({"result": value})

    @app.post("/api/jobs")
    def _submit():
        body = flask.request.get_json(force=True)
        engine, method = body.get("engine"), body.get("method")
        args = body.get("args", {})
        if not isinstance(engine, str) or not isinstance(method, str):
            return refused(_request_refused("a job needs engine and method, two str"))
        if not isinstance(args, dict):
            return refused(_request_refused("a job's args must be a JSON object"))
        if engine not in OLD_METHODS:
            return answered(lambda: _json({"job": desk.submit(flask.g.view, engine, method,
                                                              args)}, 202))
        if "progress" in args:
            return _json({"error": "progress is the server's argument, not the client's"}, 400)
        no = _target(state, engine, method)
        if no:
            return _json(no[1], no[0])
        return _json({"job": state.submit(engine, method, args)}, 202)

    @app.get("/api/jobs")
    def _jobs():
        with state.lock:
            jobs = [{k: v for k, v in job.items() if k != "result"}
                    for job in state.jobs.values()]
        return _json({"jobs": jobs + desk.listing()})

    @app.get("/api/jobs/<jid>")
    def _job(jid):
        with state.lock:
            job = state.jobs.get(jid)
            job = dict(job) if job is not None else None
        if job is None:
            job = desk.job(jid)
        if job is None:
            return plain("no job %r" % jid, 404)
        return _json(job)

    @app.delete("/api/jobs/<jid>")
    def _delete(jid):
        with state.lock:
            job = state.jobs.get(jid)
            if job is not None:
                if job["state"] == "running":
                    return _json({"error": "job %s is running: a running job cannot be "
                                           "interrupted" % jid, "job": jid}, 409)
                if job["state"] == "queued":
                    state.queue.remove(jid)
                    job["state"] = "cancelled"
                    state.finish(jid)
                    return _json({"job": jid, "state": "cancelled"})
                del state.jobs[jid]
                state.finished.remove(jid)
                return _json({"job": jid, "forgotten": True})

        def do():
            done = desk.delete(jid)
            return plain("no job %r" % jid, 404) if done is None else _json(*done)
        return answered(do)

    # -------------------------------------------------- arrays and figures
    @app.get("/api/array")
    def _get_array():
        def do():
            q, view = flask.request.args, flask.g.view
            if view.project is None:
                raise _no_project()
            missing = [k for k in ("layout", "step", "name", "digest") if not q.get(k)]
            if missing:
                raise _request_refused("%s is missing" % missing[0], "An array is asked for by "
                                       "its layout, subject, step, name and its record's digest.")
            layout = q["layout"]
            if layout not in results.LAYOUTS or layout not in view.engines:
                raise _request_refused("no layout %r" % layout, status=404)
            a, d = view.records.array(view.engines[layout], view.project, layout,
                                      q.get("subject"), q["step"], q["name"], q["digest"])
            return flask.Response(_array_body(a), mimetype="application/octet-stream", headers={
                "Content-Length": str(a.nbytes), DTYPE_HEADER: d,
                SHAPE_HEADER: ",".join(str(n) for n in a.shape)})
        return answered(do)

    def _uploads():
        if flask.g.view.project is None:
            raise _no_project()
        return flask.g.view.engines["export"].uploads

    @app.post("/api/uploads")
    def _new_upload():
        return answered(lambda: _json({"upload": _uploads().new()}))

    @app.put("/api/uploads/<uid>")
    def _put_upload(uid):
        def do():
            req, up = flask.request, _uploads()
            if not up.has(uid):
                raise _request_refused("no upload %r" % uid, status=404)
            try:
                data = req.get_data(cache=False)
            except RequestEntityTooLarge:
                return plain("a figure is at most %d bytes" % PNG_MAX, 413)
            try:
                return _json(up.put(uid, req.args.get("name"), data,
                                    req.headers.get(DRAWN_HEADER)))
            except KeyError:                    # removed meanwhile
                raise _request_refused("no upload %r" % uid, status=404) from None
        return answered(do)

    return app


# ---------------------------------------------------------------- serving

def serve(app, host="127.0.0.1", port=0):
    """(server, url): Werkzeug's threaded server for `app` bound to
    host:port (port 0: a free one), not yet serving (server.serve_forever()
    is the caller's), and its base URL "http://<host>:<port>". The host is
    127.0.0.1 or localhost; anything else is a ServerError (a cluster is
    reached through an SSH tunnel, sec. 2.9). For an app made by create_app,
    the port bound becomes the one its Host check requires."""
    from werkzeug.serving import make_server

    if host not in HOSTS:
        raise ServerError("the host must be 127.0.0.1 or localhost, got %r (on a cluster, use "
                          "an SSH tunnel)" % (host,))
    server = make_server(host, port, app, threaded=True)
    state = app.extensions.get(_EXT)
    if state is not None:
        state.port = server.server_port
    return server, "http://%s:%d" % (host, server.server_port)


def _port_is_free(port, host="127.0.0.1"):
    """Whether `port` can be bound now. Asked before `serve`, because Werkzeug ends the process
    when its own bind finds the port taken."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)     # as Werkzeug's server binds
        try:
            s.bind((host, port))
        except OSError:
            return False
    return True


def _choose_port():
    """DEFAULT_PORT, or when it is taken the next free one of PORT_TRIES, else 0 (any)."""
    for port in range(DEFAULT_PORT, DEFAULT_PORT + PORT_TRIES + 1):
        if _port_is_free(port):
            return port
    return 0


class _ArgsError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _ArgsError(message)


def _parser():
    from sbitool.windows import parse_option
    p = _Parser(prog="python3 -m sbitool view",
                description="The viewer: a project (or none yet), or recordings and a model "
                            "bundle, served on 127.0.0.1 and opened in the browser.")
    p.add_argument("--project", metavar="DIR", help="the folder of the project to open")
    p.add_argument("--recordings", metavar="FOLDER", help="a folder of recordings (the workbench)")
    p.add_argument("--adapter", metavar="NAME", help="the recordings' adapter")
    p.add_argument("--pattern", metavar="GLOB", help="the recordings' file pattern")
    p.add_argument("--option", action="append", default=[], type=parse_option,
                   metavar="KEY=VALUE", help="an adapter option (repeatable)")
    p.add_argument("--bundle", metavar="FILE", help="a model bundle (the session)")
    p.add_argument("--recording", metavar="PATH", help="the recording the bundle is applied to")
    p.add_argument("--recording-adapter", metavar="NAME",
                   help="its adapter (default: --adapter)")
    p.add_argument("--recording-option", action="append", default=[], type=parse_option,
                   metavar="KEY=VALUE", help="its adapter's option (repeatable)")
    p.add_argument("--port", type=int, default=None, metavar="N",
                   help="the port (default: %d, or the next free one; 0: any free one)"
                        % DEFAULT_PORT)
    p.add_argument("--no-browser", action="store_true", help="print the address only")
    return p


def _check(args):
    """The first rule the arguments break, or None."""
    old = (args.recordings, args.bundle, args.adapter, args.pattern, args.recording,
           args.recording_adapter)
    if args.project is not None and (any(v is not None for v in old) or args.option
                                     or args.recording_option):
        return "--project does not go with --recordings or --bundle"
    if args.adapter is not None and args.recordings is None and args.bundle is None:
        return "--adapter belongs to --recordings or --recording"
    if args.recordings is not None and args.adapter is None:
        return "--recordings needs --adapter"
    if args.recordings is None and (args.pattern is not None or args.option):
        return "--pattern and --option belong to --recordings"
    if args.bundle is not None:
        if args.recording is None:
            return "--bundle needs --recording"
        if args.recording_adapter is None and args.adapter is None:
            return "--recording needs --recording-adapter (or --adapter)"
    elif args.recording is not None or args.recording_adapter is not None or args.recording_option:
        return "--recording, --recording-adapter and --recording-option belong to --bundle"
    if args.port is not None and not 0 <= args.port <= 65535:
        return "--port must be in 0..65535, got %d" % args.port
    return None


def main(argv=None):
    """`python3 -m sbitool view ...` (SPEC blocks 50 and 93): opens the project
    or builds block 50's engines (neither: no project is open yet), serves
    them on 127.0.0.1 and opens the browser; serves until interrupted. A run
    still active then is asked to stop and waited for at most STOP_WAIT_S s;
    its thread is a daemon and a record's JSON is written last, so a run cut
    short leaves no half record. 0 at a normal end, 2 on the arguments, 3
    when the project or an engine refuses what it was given."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _parser().parse_args(argv)
    except _ArgsError as exc:
        sys.stderr.write("sbitool view: %s\n" % exc)
        return EXIT_ARGS
    except SystemExit as exc:          # --help
        return exc.code if isinstance(exc.code, int) else EXIT_ARGS
    problem = _check(args)
    if problem:
        sys.stderr.write("sbitool view: %s\n" % problem)
        return EXIT_ARGS

    engines, project = {"workbench": None, "session": None}, None
    try:
        if args.project is not None:
            project = project_mod.open(os.path.abspath(os.path.expanduser(args.project)))
        if args.recordings is not None:
            try:
                from sbitool import workbench
            except ImportError as exc:
                sys.stderr.write("sbitool view: the workbench is not available: %s\n"
                                 % _first_line(exc))
                return EXIT_REFUSE
            engines["workbench"] = workbench.Workbench(args.recordings, args.adapter,
                                                       pattern=args.pattern,
                                                       options=dict(args.option))
        if args.bundle is not None:
            from sbitool import session
            engines["session"] = session.Session(args.bundle, args.recording,
                                                 args.recording_adapter or args.adapter,
                                                 options=dict(args.recording_option))
    except (ValueError, OSError) as exc:      # the engines' refusals (ValueErrors), unreadable paths
        line = exc.line if isinstance(exc, project_mod.ProjectRefused) else _first_line(exc)
        sys.stderr.write("sbitool view: refused: %s\n" % line)
        return EXIT_REFUSE

    token = secrets.token_urlsafe(32)
    app = create_app(engines, token, project=project)
    port = _choose_port() if args.port is None else args.port
    try:
        server, url = serve(app, "127.0.0.1", port)
    except OSError as exc:                    # the port is taken or not ours
        sys.stderr.write("sbitool view: cannot listen on port %d: %s\n"
                         % (port, _first_line(exc)))
        return EXIT_ARGS
    if args.port is None and port != DEFAULT_PORT:
        sys.stderr.write("sbitool view: port %d is taken; the browser's saved choices are those "
                         "of port %d\n" % (DEFAULT_PORT, urllib.parse.urlsplit(url).port))
    address = "%s/?token=%s" % (url, token)
    sys.stdout.write("sbitool view: %s\n" % address)
    sys.stdout.flush()
    if not args.no_browser:
        import webbrowser
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stopped = app.extensions[_EXT].desk.stop()
        if stopped is not None:
            sys.stderr.write("%s was stopped; nothing of it is recorded\n" % stopped)
        server.server_close()
    return EXIT_OK
