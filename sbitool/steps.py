"""Block 91: the layouts' steps as a command, `python3 -m sbitool steps <form>`
(specs/SPEC.md block 91 and the rulings of wave E3; D-206, D-242, D-280 Q13 and
Q15, D-305).

The cluster runs the SAME engine code as this computer: every form calls an
engine's own function (`run`, `run_part`, `merge`, `load_evaluation`,
`compute_heldout`) and writes what that function writes. No step, unit,
estimate or estimator is defined here. The job folder is block 91's other
module, sbitool/jobs.py.

What samples or embeds with torch gives this computer's record bit for bit only
on the same kind of machine, with the same libraries and the same number of
torch threads (--threads, $NCPUS, else OMP_NUM_THREADS): otherwise the last
float32 digits can differ (sbitool.infer.run; D-325).

    steps run <layout> --project DIR [--subject S] --steps a,b [--params FILE]
              [--route hpc|local] [--again] [--threads N]
              [--evaluation DIR | --simulations LABEL [--rows-per-network N|all]]
    steps part <layout> --project DIR --subject S --step X --part k --n-parts K
    steps merge <layout> --project DIR --subject S --step X
    steps task --job JOBDIR --stage NAME --task k
    steps check --job JOBDIR
    steps status --job JOBDIR

Pass lines (standard output; the pass condition is that the line APPEARS)
    STEPS OK: <layout> <subject>: <k> run, <m> already done
    STEPS PART OK: <step> part <k> of <K>: <done> of <n_units> units there
    STEPS MERGE OK: <step>
    STEPS TASK OK: <stage> <k>
    STEPS CHECK OK: <n> source(s), model <12 hex | none>
    STEPS STATUS OK

Exit codes
    0  the pass line was printed
    1  an exception, with its traceback
    2  the arguments
    3  a refusal: "STEPS REFUSE: <name>: <line>: <what>" for every problem, on
       standard error
    4  stopped by SIGTERM or SIGINT, can go on: "STEPS STOPPED: <step>: <what>"
       on standard error. The engine stops at its next unit of work; the units
       finished before (and block 84's checkpoint of a group of chains) stay

A task also writes <job>/progress/<stage>-<task>.json (TASK_SCHEMA), at every
step's start and end and at most every STATUS_EVERY_S seconds between.

Nothing but the standard library is imported before the packages were looked
for, so that the stage `check` can name a missing one.

Pure ASCII, LF only.
"""

import argparse
import datetime
import importlib
import json
import os
import signal
import socket
import sys
import threading
import time
import traceback
from contextlib import contextmanager

from sbitool.problems import Cancelled, Refusal, problem

EXIT_FAILED, EXIT_ARGS, EXIT_REFUSE, EXIT_STOPPED = 1, 2, 3, 4
# layout -> its engine's module
ENGINES = {"processing": "sbitool.processing", "dynamics": "sbitool.dyn_engine",
           "diagnostics": "sbitool.diagnostics", "posteriors": "sbitool.posteriors",
           "embeddings": "sbitool.embeddings"}
PARTS_LAYOUTS = ("posteriors",)                 # the engines with run_part and merge
MODEL_LAYOUTS = ("diagnostics",)                # results.MODEL_LAYOUTS: no subject
TORCH_LAYOUTS = ("diagnostics", "posteriors", "embeddings")
HELDOUT = "heldout"                             # diagnostics' step that needs a source
ROUTES = ("hpc", "local")
ROWS_PER_NETWORK = 2                            # compute_heldout's own default
PRINT_EVERY_S = 30.0                            # between two progress lines of one stage
STATUS_EVERY_S = 30.0                           # between two writes of a status file
TASK_SCHEMA = "sbitool_task/1"
TASK_STATES = ("running", "done", "stopped", "refused", "failed")
SHORT_HEX = 12

# What the stage `check` imports: (the package's name for pip, the module). The packages are
# sbitool/requirements.txt's and, for the model, those the pipeline's modules import.
_BASE = (("numpy", "numpy"), ("scipy", "scipy"), ("tqdm", "tqdm"))
_MODEL = (("torch", "torch"), ("sbi", "sbi"), ("zuko", "zuko"), ("safetensors", "safetensors"),
          ("PyYAML", "yaml"), ("scikit-learn", "sklearn"), ("matplotlib", "matplotlib"))
_SI = (("spikeinterface", "spikeinterface"), ("probeinterface", "probeinterface"))
PACKAGES = {"processing": _BASE, "dynamics": _BASE, "diagnostics": _BASE + _MODEL,
            "posteriors": _BASE + _MODEL, "embeddings": _BASE + _MODEL}
# the pipeline's modules the engines import through _sources ("model", "evaluation"), in order
_EVALUATION = ("_evalpath", "ev_gate", "ev_rec_metrics", "ev_sample")
PIPELINE = {"diagnostics": ("_evalpath", "ev_gate", "ev_metrics", "ev_plan", "ev_rec_data",
                            "ev_rec_sample", "ev_sample", "ev_simulate", "joint_diagnostics",
                            "npe_diagnostics", "npe_local", "replicate_statistic",
                            "run_joint_arms"),
            "posteriors": _EVALUATION,
            "embeddings": _EVALUATION + ("joint_diagnostics", "npe_misspec")}
EXTRACTOR = ("channel_subset_extraction", "bank_real")


class StepsRefused(Refusal):
    """Something the command refuses itself (the rest are the engines' refusals)."""


class _Arguments(Exception):
    """The arguments do not make a call: exit 2."""


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _first_line(exc):
    return (str(exc).splitlines() or [""])[0].strip() or type(exc).__name__


# ------------------------------------------------------------------ the engines
def engine(layout):
    """The layout's engine module."""
    return importlib.import_module(ENGINES[layout])


def step_ids(layout):
    """The ids of the layout's steps, in its order."""
    return [s.id for s in engine(layout).LAYOUT.steps]


def states(project, layout, subject, params=None):
    """{step id: {"state", "reasons"}} of a layout's steps for the values a run with `params`
    would use: the engine's `states`, which only Posteriors gives `params`; for the others
    stepping.states on the same configuration."""
    from sbitool import stepping
    mod = engine(layout)
    if layout == "posteriors":
        return mod.states(project, subject, params)
    cfg = stepping.config(project, params, None, stepping.layout_keys(mod.LAYOUT))
    return stepping.states(mod.LAYOUT, project, subject, cfg)


def _heldout_there(project, heldout):
    """Whether the record `heldout`, done for this model, was filled from the source named by
    `heldout`, with the same number of rows asked for. A record that does not say what was asked
    is filled again."""
    from sbitool import results as R
    s = R.read_record(project, "diagnostics", None, HELDOUT)
    if s is None:
        return False
    inputs, s = s["inputs"], s["summary"]
    if "evaluation" in heldout:
        path = os.path.abspath(os.path.expanduser(heldout["evaluation"]))
        npz = os.path.join(path, "%s_sim.npz" % s["stem"])
        return s["source"] == "evaluation" and s["path"] == path and os.path.isfile(npz) \
            and inputs.get("evaluation") == R.digest_source(project, npz)
    return s["source"] == "bank" and s["label"] == heldout["simulations"] \
        and "rows_per_network_asked" in s \
        and s["rows_per_network_asked"] == heldout["rows_per_network"]


def _done(project, layout, subject, step, params, heldout=None):
    """Whether the step is done for these values. What `states` refuses, the run refuses by the
    engine's own name: not done."""
    try:
        st = states(project, layout, subject, params).get(step)
        return st is not None and st["state"] == "done" and (
            heldout is None or step != HELDOUT or _heldout_there(project, heldout))
    except Refusal:
        return False


# ------------------------------------------------------------------ what is told while it runs
class _Watch(object):
    """Progress lines on standard output and, for a task, its status file.

    path    the status file, or None
    about   {"stage", "task"} of the file
    """

    def __init__(self, path=None, about=None):
        self.path, self.about = path, about
        self.step, self.call, self.record = None, 0, None
        self._shown, self._t_shown, self._t_wrote = None, 0.0, 0.0
        self._started = now_utc()

    def begin(self, step):
        """A step (or a part of one) starts."""
        self.step, self.record, self._shown = step, None, None
        self.write("running")

    def end(self):
        self.write("running")

    def progress(self, record):
        """The engines' `progress`: block 71's record."""
        self.record, now = record, time.monotonic()
        stage = (self.step, record["stage"])
        if stage != self._shown or now - self._t_shown >= PRINT_EVERY_S:
            self._shown, self._t_shown = stage, now
            left = record["remaining_s"]
            print("[%s] %s: %s of %s, %.0f s%s"
                  % (self.step, record["stage"], record["done"],
                     "?" if record["total"] is None else record["total"], record["elapsed_s"],
                     "" if left is None else ", about %.0f s left" % left), flush=True)
        if now - self._t_wrote >= STATUS_EVERY_S:
            self.write("running")

    def write(self, state, prob=None):
        if self.path is None:
            return
        self._t_wrote = time.monotonic()
        body = dict(self.about, schema=TASK_SCHEMA, state=state, call=self.call,
                    record=self.record, host=socket.gethostname(),
                    problem=None if prob is None else {k: prob[k] for k in ("name", "line",
                                                                           "what")},
                    job_id=os.environ.get("PBS_JOBID"), started_utc=self._started,
                    updated_utc=now_utc())
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        # Custom: results._write_atomic imports numpy, which may be the package that is missing
        tmp = "%s.tmp-%d" % (self.path, os.getpid())
        with open(tmp, "w", encoding="ascii", newline="\n") as fh:
            fh.write(json.dumps(body, sort_keys=True, indent=1, allow_nan=False) + "\n")
        os.replace(tmp, self.path)


@contextmanager
def _stopping():
    """cancel(): True once SIGTERM or SIGINT has come. The handlers can only be set from the main
    thread; elsewhere nothing asks to stop."""
    asked, old = [], {}
    if threading.current_thread() is threading.main_thread():
        for s in (signal.SIGTERM, signal.SIGINT):
            old[s] = signal.signal(s, lambda *_a: asked.append(1))
    try:
        yield lambda: bool(asked)
    finally:
        for s, h in old.items():
            signal.signal(s, h)


def _err(text):
    sys.stdout.flush()
    sys.stderr.write(text + "\n")
    sys.stderr.flush()


def _outcome(fn, watch):
    """fn() with the exit codes of the module docstring; the status file's last word."""
    try:
        fn()
    except Cancelled as exc:
        _err("STEPS STOPPED: %s: %s" % (watch.step, exc.what))
        code, state, prob = EXIT_STOPPED, "stopped", exc.as_problem()
    except Refusal as exc:
        probs = exc.problems or [exc.as_problem()]
        for p in probs:
            _err("STEPS REFUSE: %s: %s: %s" % (p["name"], p["line"], p["what"]))
        code, state, prob = EXIT_REFUSE, "refused", probs[0]
    except _Arguments as exc:
        _err("steps: %s" % exc)
        return EXIT_ARGS
    except (Exception, SystemExit) as exc:      # SystemExit: the pipeline's programs raise it
        sys.stdout.flush()
        traceback.print_exc()
        code, state = EXIT_FAILED, "failed"
        prob = problem(type(exc).__name__, _first_line(exc), "The traceback is in the task's log.")
    else:
        code, state, prob = 0, "done", None
    watch.write(state, prob)
    return code


# ------------------------------------------------------------------ the forms, in process
def set_threads(layout, n):
    """torch's threads for the layouts that compute with it; None: left as they are."""
    if n is not None and layout in TORCH_LAYOUTS:
        import torch
        torch.set_num_threads(n)


def run_steps(project, layout, subject, steps, params=None, route="hpc", again=False,
              heldout=None, cancel=None, watch=None):
    """The steps `steps` in the layout's order by the engine's `run`; those already done for these
    values are left out and named, unless `again`. heldout: None or {"evaluation": folder} or
    {"simulations": label, "rows_per_network": int | None}, the source of diagnostics' step
    `heldout`. Returns (run, already done)."""
    mod, watch = engine(layout), watch or _Watch()
    k = m = 0
    for step in (s for s in step_ids(layout) if s in steps):
        watch.begin(step)
        if not again and _done(project, layout, subject, step, params, heldout):
            print("[%s] already done" % step, flush=True)
            m += 1
        else:
            told = {"progress": watch.progress, "cancel": cancel}
            if step == HELDOUT and heldout is not None:
                if "evaluation" in heldout:
                    mod.load_evaluation(project, heldout["evaluation"], **told)
                else:
                    mod.compute_heldout(project, heldout["simulations"],
                                        heldout["rows_per_network"], params=params,
                                        route=route, **told)
            else:
                mod.run(project, subject, step, params, route=route, **told)
            print("[%s] done" % step, flush=True)
            k += 1
        watch.end()
    print("STEPS OK: %s %s: %d run, %d already done"
          % (layout, "model" if subject is None else subject, k, m), flush=True)
    return k, m


def run_part(project, layout, subject, step, part, n_parts, params=None, route="hpc", cancel=None,
             watch=None):
    """The engine's `run_part`; its dict."""
    watch = watch or _Watch()
    watch.begin(step)
    r = engine(layout).run_part(project, subject, step, part, n_parts, params=params,
                                progress=watch.progress, cancel=cancel, route=route)
    watch.end()
    print("STEPS PART OK: %s part %d of %d: %d of %d units there"
          % (step, part, n_parts, r["done"], r["n_units"]), flush=True)
    return r


def merge(project, layout, subject, step, params=None, route="hpc", cancel=None, watch=None):
    """The engine's `merge`. A record already done for these values is kept: written again it would
    be another file, and make the steps computed from it stale."""
    from sbitool import stepping
    watch = watch or _Watch()
    watch.begin(step)
    stepping.check(cancel, step)
    if _done(project, layout, subject, step, params):
        print("[%s] already done" % step, flush=True)
    else:
        engine(layout).merge(project, subject, step, params=params, route=route)
    watch.end()
    print("STEPS MERGE OK: %s" % step, flush=True)


# ------------------------------------------------------------------ a job's task
def _call(project, call, params, cancel, watch):
    form, where = call["form"], (project, call["layout"], call["subject"])
    told = {"params": params, "cancel": cancel, "watch": watch}
    if form == "run":
        run_steps(*where, call["steps"], heldout=call.get("heldout"), **told)
    elif form == "part":
        run_part(*where, call["step"], call["part"], call["n_parts"], **told)
    else:
        merge(*where, call["step"], **told)


def _open(folder):
    from sbitool import project
    return project.open(os.path.abspath(folder))


def task(folder, stage, k, threads=None):
    """Task k (0-based) of a stage of the job in `folder`: its calls in order, in process. Returns
    the exit code."""
    from sbitool import jobs
    folder = os.path.abspath(folder)
    found = {}

    def look():
        plan = jobs.read_plan(folder)
        st = next((s for s in plan["stages"] if s["name"] == stage), None)
        if st is None:
            raise _Arguments("%s is not a stage of this job; its stages are %s"
                             % (stage, ", ".join(s["name"] for s in plan["stages"])))
        if not 0 <= k < len(st["tasks"]):
            raise _Arguments("--task %d: the stage %s has the tasks 0 to %d"
                             % (k, stage, len(st["tasks"]) - 1))
        found.update(plan=plan, stage=st)
    code = _outcome(look, _Watch())
    if code:
        return code
    plan, st = found["plan"], found["stage"]
    watch = _Watch(os.path.join(folder, jobs.PROGRESS, "%s-%d.json" % (stage, k)),
                   {"stage": stage, "task": k})

    def work():
        with _stopping() as cancel:
            watch.step = stage
            watch.write("running")
            if st["kind"] == "check":
                check(folder, plan)
            else:
                project = _open(os.path.join(folder, jobs.PROJECT))
                set_threads(plan["layout"], threads)
                for i, call in enumerate(st["tasks"][k]):
                    watch.call = i
                    _call(project, call, plan["params"], cancel, watch)
        print("STEPS TASK OK: %s %d" % (stage, k), flush=True)
    return _outcome(work, watch)


# ------------------------------------------------------------------ the stage `check`
def missing_packages(plan):
    """[problem]: every package, module of the pipeline or of the extractor that the job's steps
    import and that cannot be imported here. Imports them."""
    layout, out, seen = plan["layout"], [], set()
    env = os.environ.get("CONDA_DEFAULT_ENV")
    where = "the environment %s" % env if env else "this python (%s)" % sys.executable

    def attempt(name, module):
        try:
            importlib.import_module(module)
        except Exception as exc:        # absent, or there and broken
            gone = isinstance(exc, ModuleNotFoundError) and exc.name
            name = exc.name.split(".")[0] if gone and exc.name != module else name
            if name not in seen:
                seen.add(name)
                out.append(problem("A package is missing", "%s: %s" % (name, _first_line(exc)),
                                   "The steps of this job import it: install it in %s, on the "
                                   "computer that runs the job." % where))
    for name, module in PACKAGES[layout] + (_SI if plan["reads"]["spikeinterface"] else ()):
        attempt(name, module)
    from sbitool import _sources
    for groups, modules in ((("model", "evaluation"), PIPELINE.get(layout, ())),
                            (("extractor",), EXTRACTOR if plan["reads"]["extractor"] else ())):
        if not modules:
            continue
        try:
            _sources.use(*groups)
        except _sources.SourceError as exc:
            out.append(problem("A checkout is missing", _first_line(exc), "The steps of this job "
                               "import its modules."))
            continue
        for module in modules:
            attempt(module, module)
    return out


def _subjects_of(plan):
    """{subject: set of its steps in the job}: the recordings, the nodes (as the calls name them)
    and None, the model."""
    out = {}
    for st in plan["stages"]:
        for t in st["tasks"]:
            for c in t:
                out.setdefault(c["subject"], set()).update(c.get("steps") or [c["step"]])
    return out


def _check_sources(project, plan):
    """([problem], how many sources were opened, the model's digest or None)."""
    from sbitool import results as R
    out, n = [], 0
    listed = {e["subject"]: e for e in project.recordings()}
    where = {s["label"]: s["path"] for kind in ("recordings", "simulations")
             for s in project.describe(list_sources=False)["sources"][kind]}

    def bad(name, line, what):
        out.append(problem(name, line, what))
    # every recording of the job that is here is hashed now, once: the tasks find it in the memo
    for s, digest in sorted(plan["digests"]["recordings"].items()):
        if s not in listed:
            if s in plan["reads"]["recordings"]:
                bad("The recordings", "%s: not in %s" % (s, where.get(s.split("/")[0])),
                    "The job reads it. Correct the path in config/cluster.json and write the job "
                    "again, or copy the recording there.")
            continue
        n += 1
        if R.digest_source(project, listed[s]["path"]) != digest:
            bad("The recordings", "%s: another content than where the job was written" % s,
                "Its results would not be loaded back: they are of another recording.")
    held = plan["heldout"] or {}
    if "evaluation" in held:
        n += 1
        if not os.path.isdir(held["evaluation"]):
            bad("The evaluation", "%s is not a folder" % held["evaluation"],
                "The held-out arrays are read from it.")
    if "simulations" in held:
        n += 1
        path = where.get(held["simulations"])
        if path is None or not os.path.isdir(path):
            bad("The simulations", "%s: %s is not a folder" % (held["simulations"], path),
                "The held-out arrays are computed from them.")
        else:
            R.digest_source(project, path)
    model = None
    if plan["digests"]["model"] is not None:
        from sbitool import bundle
        path = project.describe(list_sources=False)["model"]["path"]
        if path is None or not os.path.isfile(path):
            bad("No model", "%s does not exist" % path, "Every step of this job reads it.")
        else:
            model = R.digest_source(project, path)
            if model != plan["digests"]["model"]:
                bad("The model", "%s: another file than where the job was written" % path,
                    "Its results would not be loaded back: they are of another model.")
            try:
                bundle.read(path)
            except (bundle.BundleError, OSError) as exc:
                bad("The model", _first_line(exc), "The file cannot be read here.")
    return out, n, model


def _check_given(folder, plan):
    """[problem]: a record sent along that is missing or not the one that was sent."""
    from sbitool import jobs
    from sbitool import results as R
    out = []
    for rel, digest in sorted(plan["given"].items()):
        if rel.split("/")[0] not in ("analysis", "results") or jobs.is_part(rel):
            continue            # the parts go on being computed; the paths may be corrected by hand
        p = os.path.join(folder, jobs.PROJECT, *rel.split("/"))
        if not os.path.isfile(p) or R.digest_file(p) != digest:
            out.append(problem("The job's files", "%s: missing, or not as it was sent" % rel,
                               "Copy the job's folder again."))
    return out


def _check_engines(project, plan):
    """[problem]: a node that is not the same here, and what the engines' `problems` refuse for
    the job's values, less what the job itself settles before (its members' draws, the held-out
    arrays, the draws the conditions are taken from)."""
    from sbitool import conditionals, nodes
    layout, params, out = plan["layout"], plan["params"], []
    mod, work = engine(layout), _subjects_of(plan)
    drawn = [s for s, steps in work.items() if s is not None and "draws" in steps]
    title = {s.id: s.name for s in mod.LAYOUT.steps}
    for spec, nid in sorted(plan["nodes"].items()):
        try:
            if nodes.resolve(project, spec)["id"] != nid:
                out.append(problem("The node", "%s: other recordings here than where the job was "
                                   "written" % spec, "The same description gives another set of "
                                   "windows on this computer."))
        except Refusal as exc:
            out.append(exc.as_problem())
    if out:
        return out
    # a node once, by its description: the step `node` is called with it, the others with the id
    spec_of = {nodes.PREFIX + nid: spec for spec, nid in plan["nodes"].items()}
    merged = {}
    for subject, steps in work.items():
        merged.setdefault(spec_of.get(subject, subject), set()).update(steps)
    for subject, steps in merged.items():
        try:
            found = mod.problems(project, subject, params=params)
        except Refusal as exc:
            found = exc.problems or [exc.as_problem()]
        for p in found:
            if p["severity"] != "refuse" or p in out \
                    or (HELDOUT in steps and p["name"] == "No held-out arrays") \
                    or ("sample" in steps and p["name"] == conditionals.NAME_DRAWS) \
                    or any(p["line"].startswith("%s: %s " % (s, title["draws"])) for s in drawn):
                continue
            out.append(p)
    return out


def check(folder, plan=None):
    """The stage `check`: the packages, the sources and their contents, the model, the records sent
    along, the engines' problems. StepsRefused with every problem at once."""
    from sbitool import jobs
    plan = jobs.read_plan(folder) if plan is None else plan
    probs = missing_packages(plan)
    if not probs:                       # with a package missing the rest cannot be imported
        project = _open(os.path.join(folder, jobs.PROJECT))
        more, n, model = _check_sources(project, plan)
        probs = more + _check_given(folder, plan)
        if not probs:
            probs = _check_engines(project, plan)
    if probs:
        raise StepsRefused(probs[0]["name"], probs[0]["line"], probs[0]["what"], problems=probs)
    print("STEPS CHECK OK: %d source(s), model %s"
          % (n, "none" if model is None else model[:SHORT_HEX]), flush=True)


# ------------------------------------------------------------------ status
def print_status(folder):
    from sbitool import jobs
    got = jobs.progress(folder)
    cols = ("not_started", "running", "done", "stopped", "refused", "failed")
    print("job %s, last written %s" % (got["id"], got["updated_utc"] or "never"))
    print("%-13s %5s %s %6s  %s" % ("stage", "tasks", " ".join("%11s" % c.replace("_", " ")
                                                              for c in cols), "share",
                                    "running tasks last heard of"))
    for s in got["stages"]:
        print("%-13s %5d %s %6s  %s" % (
            s["name"], s["n_tasks"], " ".join("%11d" % s[c] for c in cols),
            "-" if s["fraction"] is None else "%.0f %%" % (100 * s["fraction"]),
            s["updated_utc"] or "-"))
    for s in got["stages"]:
        for p in s["problems"]:
            print("%s %d: %s: %s: %s" % (s["name"], p["task"], p["name"], p["line"], p["what"]))
    print("STEPS STATUS OK")


# ------------------------------------------------------------------ the command
def _parser():
    ap = argparse.ArgumentParser(prog="python3 -m sbitool steps",
                                 description="The layouts' steps, as the cluster runs them.")
    sub = ap.add_subparsers(dest="form", required=True, metavar="form")

    def threads(p):
        p.add_argument("--threads", type=int, default=None,
                       help="torch's threads (default: $NCPUS, else unchanged)")

    def common(name, text):
        p = sub.add_parser(name, help=text)
        p.add_argument("layout", choices=sorted(ENGINES))
        p.add_argument("--project", required=True, help="the project's folder")
        p.add_argument("--subject", default=None, help="<label>/<name>, or node:...")
        p.add_argument("--params", default=None,
                       help="a JSON object {key: value} laid over the project's configuration")
        p.add_argument("--route", choices=ROUTES, default="hpc")
        threads(p)
        return p
    p = common("run", "run steps")
    p.add_argument("--steps", required=True, help="step ids, separated by commas")
    p.add_argument("--again", action="store_true", help="also those already done")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--evaluation", default=None, help="diagnostics, step heldout: the "
                   "evaluation's samples/ folder")
    g.add_argument("--simulations", default=None, help="diagnostics, step heldout: a simulations "
                   "source's label")
    p.add_argument("--rows-per-network", default=None, help="with --simulations: N or all "
                   "(default %d)" % ROWS_PER_NETWORK)
    p = common("part", "one part of a step computed in parts")
    p.add_argument("--step", required=True)
    p.add_argument("--part", type=int, required=True, help="0-based")
    p.add_argument("--n-parts", type=int, required=True)
    p = common("merge", "the record of a step from its parts")
    p.add_argument("--step", required=True)
    p = sub.add_parser("task", help="one task of a job's stage")
    p.add_argument("--job", required=True, help="the job's folder")
    p.add_argument("--stage", required=True)
    p.add_argument("--task", type=int, required=True, help="0-based")
    threads(p)
    for name, text in (("check", "what a job needs, before it runs"), ("status", "how far it is")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--job", required=True, help="the job's folder")
    return ap


def _read_params(path):
    if path is None:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            v = json.load(fh)
    except (OSError, ValueError) as exc:
        raise _Arguments("--params %s: %s" % (path, _first_line(exc)))
    if not isinstance(v, dict):
        raise _Arguments("--params %s: not a JSON object" % path)
    return v


def _heldout_of(a, steps):
    """The `heldout` argument of run_steps from the options."""
    if a.evaluation is None and a.simulations is None:
        if a.rows_per_network is not None:
            raise _Arguments("--rows-per-network goes with --simulations")
        return None
    if a.layout != "diagnostics" or HELDOUT not in steps:
        raise _Arguments("--evaluation and --simulations go with diagnostics' step %s" % HELDOUT)
    if a.evaluation is not None:
        if a.rows_per_network is not None:
            raise _Arguments("--rows-per-network goes with --simulations")
        return {"evaluation": a.evaluation}
    rows = ROWS_PER_NETWORK if a.rows_per_network is None else a.rows_per_network
    if rows != "all":
        try:
            rows = int(rows)
        except ValueError:
            raise _Arguments("--rows-per-network %s: a whole number, or all" % rows)
    return {"simulations": a.simulations, "rows_per_network": None if rows == "all" else rows}


def _threads(a):
    n = a.threads
    if n is None:
        v = os.environ.get("NCPUS", "")
        n = int(v) if v.isdigit() and int(v) > 0 else None
    elif n < 1:
        raise _Arguments("--threads %d: at least 1" % n)
    return n


def _command(a, watch):
    """The forms run, part and merge."""
    known = step_ids(a.layout)
    steps = [s.strip() for s in a.steps.split(",")] if a.form == "run" else [a.step]
    for s in steps:
        if s not in known:
            raise _Arguments("%r is not a step of %s; its steps are %s"
                             % (s, a.layout, ", ".join(known)))
    if (a.subject is None) != (a.layout in MODEL_LAYOUTS):
        raise _Arguments("--subject: %s" % ("needed for %s" % a.layout if a.subject is None else
                                            "%s has none, its records are the model's" % a.layout))
    if a.form != "run" and a.layout not in PARTS_LAYOUTS:
        raise _Arguments("%s has no step computed in parts" % a.layout)
    if a.form == "part" and not 0 <= a.part < a.n_parts:
        raise _Arguments("--part %d is not in [0, %d)" % (a.part, a.n_parts))
    heldout = _heldout_of(a, steps) if a.form == "run" else None
    params, threads = _read_params(a.params), _threads(a)
    project = _open(a.project)
    set_threads(a.layout, threads)
    with _stopping() as cancel:
        told = {"params": params, "route": a.route, "cancel": cancel, "watch": watch}
        if a.form == "run":
            run_steps(project, a.layout, a.subject, steps, again=a.again, heldout=heldout, **told)
        elif a.form == "part":
            run_part(project, a.layout, a.subject, a.step, a.part, a.n_parts, **told)
        else:
            merge(project, a.layout, a.subject, a.step, **told)


def main(argv=None):
    """`python3 -m sbitool steps ...`; returns the exit code."""
    try:
        a = _parser().parse_args(argv)
    except SystemExit as exc:               # argparse: 2, or 0 for --help
        return int(exc.code or 0)
    watch = _Watch()
    if a.form == "task":
        got = []
        code = _outcome(lambda: got.append(_threads(a)), watch)
        return code or task(a.job, a.stage, a.task, got[0])
    if a.form == "check":
        watch.step = "check"
        return _outcome(lambda: check(os.path.abspath(a.job)), watch)
    if a.form == "status":
        return _outcome(lambda: print_status(a.job), watch)
    return _outcome(lambda: _command(a, watch), watch)
