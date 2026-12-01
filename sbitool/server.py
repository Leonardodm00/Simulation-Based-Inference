"""Block 50: the engines over HTTP on 127.0.0.1, and the command `view`
(specs/SPEC.md block 50; sec. 2.9, D-190).

Thin: a request names an engine ("workbench", block 68; "session", block 49)
and one of its methods (METHODS), sends the keyword arguments as a JSON
object, and gets back what the method returned, through `encode`. No number
is computed here.

Routes (create_app)
    GET  /, GET /web/<path>     the front end's files (no token)
    GET  /api/info              version, engines open, METHODS, LONG
    POST /api/call/<e>/<m>      a call made at once
    POST /api/jobs              a call queued for the one worker thread
    GET  /api/jobs[/<id>]       the jobs / one job (state, progress, result)
    DELETE /api/jobs/<id>       cancel a queued job, forget a finished one

Every /api/ request carries the header X-Sbitool-Token (else 401) and, once
the port is known, a Host header 127.0.0.1:<port> or localhost:<port> (else
403). The engines are not thread-safe: calls and the worker take one lock in
turn, and a call made while a job is queued or running is refused (409
"busy"), so that the client shows its waiting mark instead of hanging.

Pure ASCII, LF only.
"""

import argparse
import base64
import collections
import hmac
import itertools
import json
import math
import os
import secrets
import sys
import threading
import traceback

import numpy as np

INLINE_MAX = 64
KEEP_JOBS = 32

METHODS = {
    "workbench": ("recordings", "open", "describe", "metadata", "chain", "settings",
                  "set_settings", "raw_view", "detect", "spikes", "statistics", "bursts", "isi",
                  "kde", "histogram", "map", "boxes", "regions", "trace", "window_bands",
                  "configuration", "compliance", "state", "status", "burst_sizes"),
    "session": ("describe", "spikes", "statistics", "bursts", "set_excluded", "excluded",
                "subregions", "traces", "windows", "infer",
                "inferred", "window_posteriors", "window_posterior", "model", "reproduce"),
}
LONG = {"workbench": ("detect", "raw_view"), "session": ("windows", "infer")}

TOKEN_HEADER = "X-Sbitool-Token"
HOSTS = ("127.0.0.1", "localhost")
EXIT_OK, EXIT_ARGS, EXIT_REFUSE = 0, 2, 3

_WEB_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
_EXT = "sbitool"                 # the app's key in app.extensions
_POLL_S = 0.05                   # a call's wait between two looks at the engine lock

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
    becomes nested lists (same NaN rule); a larger array becomes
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
        if obj.size <= INLINE_MAX:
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
    """The engines, the job table, the engine lock and the worker of one app."""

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


# ------------------------------------------------------------------ the app

def _json(obj, status=200):
    import flask
    return flask.Response(json.dumps(obj, allow_nan=False), status=status,
                          mimetype="application/json")


def _target(state, engine, method):
    """None when the engine's method may be called, else (status, body)."""
    if engine not in METHODS:
        return 404, {"error": "no engine %r (the engines: %s)" % (engine, ", ".join(METHODS))}
    if method not in METHODS[engine]:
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


def create_app(engines, token, web_root=None, port=None):
    """The Flask application serving `engines` ({"workbench": object or None,
    "session": object or None}) with the access token `token` (str). The
    front end's files come from `web_root` (default: the package's web/
    folder). `port` (int or None): when set (here or by `serve`, which sets
    the port it bound), every /api/ request needs a Host header
    127.0.0.1:<port> or localhost:<port>. Routes and status codes: the
    module's docstring and SPEC block 50."""
    import flask

    if not isinstance(token, str) or not token:
        raise ServerError("the token must be a non-empty str")
    unknown = set(engines) - set(METHODS)
    if unknown:
        raise ServerError("unknown engines %s (the engines: %s)"
                          % (sorted(unknown), ", ".join(METHODS)))
    engines = {name: engines.get(name) for name in METHODS}
    root = os.path.abspath(web_root if web_root is not None else _WEB_ROOT)
    state = _State(engines, token, port)

    app = flask.Flask(__name__, static_folder=None)
    app.extensions[_EXT] = state

    @app.before_request
    def _guard():
        req = flask.request
        if not req.path.startswith("/api/"):
            return None
        given = req.headers.get(TOKEN_HEADER)
        if given is None or not hmac.compare_digest(given.encode("utf-8"), state.token):
            return _json({"error": "a missing or wrong %s header" % TOKEN_HEADER}, 401)
        if state.port is not None:
            allowed = ["%s:%d" % (h, state.port) for h in HOSTS]
            if req.headers.get("Host") not in allowed:
                return _json({"error": "the Host must be one of %s" % ", ".join(allowed)}, 403)
        if req.method == "POST" and not isinstance(req.get_json(force=True, silent=True), dict):
            return _json({"error": "the body must be a JSON object"}, 400)
        return None

    @app.get("/")
    def _index():
        return flask.send_from_directory(root, "index.html")

    @app.get("/web/<path:path>")
    def _web(path):
        return flask.send_from_directory(root, path)    # NotFound (404) outside root

    @app.get("/api/info")
    def _info():
        from sbitool import __version__
        return _json({"version": __version__,
                      "engines": {name: obj is not None for name, obj in engines.items()},
                      "methods": {k: list(v) for k, v in METHODS.items()},
                      "long": {k: list(v) for k, v in LONG.items()}})

    @app.post("/api/call/<engine>/<method>")
    def _call(engine, method):
        refused = _target(state, engine, method)
        if refused:
            return _json(refused[1], refused[0])
        args = flask.request.get_json(force=True)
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
            return _json({"error": "a job needs engine and method, two str"}, 400)
        if not isinstance(args, dict):
            return _json({"error": "a job's args must be a JSON object"}, 400)
        if "progress" in args:
            return _json({"error": "progress is the server's argument, not the client's"}, 400)
        refused = _target(state, engine, method)
        if refused:
            return _json(refused[1], refused[0])
        return _json({"job": state.submit(engine, method, args)}, 202)

    @app.get("/api/jobs")
    def _jobs():
        with state.lock:
            jobs = [{k: v for k, v in job.items() if k != "result"}
                    for job in state.jobs.values()]
        return _json({"jobs": jobs})

    @app.get("/api/jobs/<jid>")
    def _job(jid):
        with state.lock:
            job = state.jobs.get(jid)
            job = dict(job) if job is not None else None
        if job is None:
            return _json({"error": "no job %r" % jid}, 404)
        return _json(job)

    @app.delete("/api/jobs/<jid>")
    def _delete(jid):
        with state.lock:
            job = state.jobs.get(jid)
            if job is None:
                return _json({"error": "no job %r" % jid}, 404)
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


class _ArgsError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _ArgsError(message)


def _parser():
    from sbitool.windows import parse_option
    p = _Parser(prog="python3 -m sbitool view",
                description="The viewer: the engines served on 127.0.0.1, opened in the browser.")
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
    p.add_argument("--port", type=int, default=0, metavar="N", help="the port (default: a free one)")
    p.add_argument("--no-browser", action="store_true", help="print the address only")
    return p


def _check(args):
    """The first rule the arguments break, or None."""
    if args.recordings is None and args.bundle is None:
        return "at least one of --recordings (the workbench) and --bundle (the session) is needed"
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
    if not 0 <= args.port <= 65535:
        return "--port must be in 0..65535, got %d" % args.port
    return None


def main(argv=None):
    """`python3 -m sbitool view ...` (SPEC block 50): builds the engines,
    serves them on 127.0.0.1 and opens the browser; serves until
    interrupted. 0 at a normal end, 2 on the arguments, 3 when an engine
    refuses what it was given."""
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

    engines = {"workbench": None, "session": None}
    try:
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
        sys.stderr.write("sbitool view: refused: %s\n" % _first_line(exc))
        return EXIT_REFUSE

    token = secrets.token_urlsafe(32)
    app = create_app(engines, token)
    try:
        server, url = serve(app, "127.0.0.1", args.port)
    except OSError as exc:                    # the port is taken or not ours
        sys.stderr.write("sbitool view: cannot listen on port %d: %s\n"
                         % (args.port, _first_line(exc)))
        return EXIT_ARGS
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
        server.server_close()
    return EXIT_OK
