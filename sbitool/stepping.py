"""Block 86a: the sequence the layouts' engines share (specs/SPEC.md, "Blocks
86 to 90, section 0", rulings P2 and P3).

Every engine (Processing, Neuronal dynamics, Network diagnostics, Embeddings)
describes itself as one `Layout`; this module reads the values, checks the
needed steps, takes the digests BEFORE computing, computes, and writes one
record (block 82). Written once, so that "this computer" (route "local") and
the cluster's command (route "hpc") cannot differ. It computes no result.

Every engine module exposes its Layout as the module constant LAYOUT
(processing.LAYOUT, dyn_engine.LAYOUT, diagnostics.LAYOUT, embeddings.LAYOUT);
the upstream mapping of another layout is
own_upstream(<that module>.LAYOUT, project, subject, cfg).

Notation
    cfg       the flat configuration {key: value} of block 81, normalised
    subject   "<label>/<name>" of a recording, or None for a layout whose
              records are the model's (results.MODEL_LAYOUTS)
    need      (layout id, step id), a step whose record another step reads;
              its subject is the same, or None in a model layout
    upstream  {need: {"params_now": {key: value}, "inputs_now": {name: sha256
              hex}, "needs": (need, ...)}}, the current values results.state
              judges a step's needed steps by, at any depth

Three rules
    - The record's `params`, `inputs` and `needs` are the values as they were
      before `compute` was called: a file or a record that changes meanwhile
      leaves the new record stale, never silently "done".
    - A refusal, a cancel or an exception writes no record and leaves the
      older one as it was. What `compute` itself wrote is not undone.
    - `cancel` is polled before and after `compute`, and wherever `compute`
      calls ctx.check() between its units of work. The one cancel exception
      of every engine is problems.Cancelled, re-exported here.

Pure ASCII, LF only.
"""

import copy
import datetime
import time
from collections import namedtuple

from sbitool import results, toolconfig
from sbitool.problems import CANCELLED_WHAT, Cancelled, Refusal    # noqa: F401 (re-exported)

# id, name: the frame's; needs: ((layout id, step id), ...), other layouts
# allowed; keys: the toolconfig keys the step depends on, FIXED ones left out
Step = namedtuple("Step", "id name needs keys")

# layout      the layout's id (one of results.LAYOUTS)
# name        its name on the page ("Processing")
# steps       (Step, ...) in the page's order
# inputs      inputs(project, subject) -> {name: sha256 hex}
# compute     {step id: fn(ctx) -> (arrays, summary, files)}, the last three
#             arguments as results.write takes them; ctx: `Context`
# upstream    upstream(project, subject, cfg) -> upstream mapping of every step
#             of OTHER layouts its steps need, at any depth; None: there is none
# need_names  (an addition to the entry, optional) {need: (layout name, step
#             name)} for those steps, used in the refusal of `run` only;
#             without it the ids are shown
Layout = namedtuple("Layout", "layout name steps inputs compute upstream need_names",
                    defaults=(None,))


class StepRefused(Refusal):
    """A step cannot start."""


class Context(object):
    """What `compute` receives (ctx).

    project, subject  as given to `run`
    step, step_name   the step's id and its name
    cfg               the whole configuration in force (flat, a dict)
    params            {key: value} of the step's own keys, as recorded: for a
                      by_recording key the LIST of `subject`, not the mapping of
                      every recording, which `cfg` holds (step_params)
    progress          None or a callable given block 71's record: pass it as
                      progress.Reporter(..., callback=ctx.progress)
    cancel            None or a callable returning bool
    check()           polls `cancel` (call it between units of work): raises
                      Cancelled with the line "<step name>: cancelled"
    record_dir        the absolute path of the step's record folder. It may not
                      exist yet: a `compute` that writes files creates it,
                      writes them under temporary names and renames them as
                      its last act, so that a cancel leaves the older ones
    need(layout, step)  results.read of a needed step's record, arrays included
    """

    def __init__(self, project, subject, step, step_name, cfg, params, progress, cancel,
                 record_dir):
        self.project = project
        self.subject = subject
        self.step = step
        self.step_name = step_name
        self.cfg = cfg
        self.params = params
        self.progress = progress
        self.cancel = cancel
        self.record_dir = record_dir

    def check(self):
        check(self.cancel, self.step_name)

    def need(self, layout, step):
        return results.read(self.project, layout, _need_subject(layout, self.subject), step)


# ------------------------------------------------------------------ helpers
def _need_subject(layout, subject):
    """The subject of a needed step: None in a model layout, else the same."""
    return None if layout in results.MODEL_LAYOUTS else subject


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _need_title(layout, need):
    """"<layout name>, <step name>" of a needed step."""
    if need[0] == layout.layout:
        for s in layout.steps:
            if s.id == need[1]:
                return "%s, %s" % (layout.name, s.name)
    return "%s, %s" % tuple((layout.need_names or {}).get(need, need))


def _state(project, need, subject, up):
    """results.state of the step `need` = (layout id, step id) by the mapping."""
    e = up[need]
    return results.state(project, need[0], _need_subject(need[0], subject), need[1],
                         e["params_now"], e["inputs_now"], e["needs"], upstream=up)


# ------------------------------------------------------------------ the values
def layout_keys(layout):
    """The set of the keys of all the layout's steps: those a context binds
    when the layout runs."""
    return {k for s in layout.steps for k in s.keys}


def config(project, params=None, context=None, keys=None):
    """The configuration in force: the file's values, completed with the
    context's defaults, `params` ({key: value}, flat, any subset of the keys)
    normalised and laid over them, and the result validated once with the
    context: a file value that does not fit the context does not matter when
    `params` replaces it. ConfigRefused as toolconfig raises it (every
    problem in exc.problems), also for a file that toolconfig.read refuses
    without any context, whatever `params`. Writes nothing.

    keys   None: every key is held to the context. Else the keys the
           context's ranges bind (`layout_keys` of the layout that runs); the
           others are still validated, without the context, so that a value
           of another layout, stored for another recording, cannot block a
           step that does not use it (D-307 (6)). Context-dependent defaults
           are completed either way."""
    only = None if keys is None else set(keys)
    if not params:
        return toolconfig.read(project, context, only=only)
    free = toolconfig.read(project)                     # refused when unreadable by itself
    cfg = toolconfig.read(project, context, only=())    # the context's defaults, not its ranges
    new = {k: toolconfig.normalise(k, v) for k, v in params.items()}
    free.update(new)
    cfg.update(new)
    if only is None:
        probs = toolconfig.validate(cfg, context)
    else:
        probs = toolconfig.validate_only(free, cfg, context, only)
    if probs:
        p0 = probs[0]
        raise toolconfig.ConfigRefused(p0["name"], p0["line"], p0["what"], key=p0["key"],
                                       problems=probs)
    return cfg


def step_params(step, cfg, subject=None):
    """{key: value} of step.keys (copies): what the record keeps. For a key of
    kind by_recording (block E1) and a subject, that recording's own list ([]
    when the mapping has none for it), so that a record says what ITS recording
    was computed with and another recording's list does not make it stale;
    without a subject, the mapping."""
    return {k: copy.deepcopy(toolconfig.of_subject(k, cfg[k], subject)) for k in step.keys}


def own_upstream(layout, project, subject, cfg):
    """The upstream mapping of the layout: one entry for each of its steps,
    merged with layout.upstream(project, subject, cfg). ValueError when a
    needed step has no entry (a mistake of the layout's author: results.state
    would otherwise not see a changed parameter of that step)."""
    up = dict(layout.upstream(project, subject, cfg)) if layout.upstream is not None else {}
    inputs = layout.inputs(project, subject)
    for s in layout.steps:
        up[(layout.layout, s.id)] = {"params_now": step_params(s, cfg, subject),
                                     "inputs_now": dict(inputs),
                                     "needs": tuple(tuple(n) for n in s.needs)}
    for k, e in up.items():
        for n in e.get("needs") or ():
            if tuple(n) not in up:
                raise ValueError("layout %s: the step %s:%s needs %s:%s, which has no entry in "
                                 "the upstream mapping" % ((layout.layout,) + tuple(k) + tuple(n)))
    return up


def states(layout, project, subject, cfg=None, context=None):
    """{step id: {"state": "not_run" | "done" | "stale", "reasons": [str]}} of
    the layout's steps by results.state; cfg None: config(project,
    context=context, keys=layout_keys(layout)), the values `run` uses."""
    if cfg is None:
        cfg = config(project, context=context, keys=layout_keys(layout))
    up = own_upstream(layout, project, subject, cfg)
    return {s.id: _state(project, (layout.layout, s.id), subject, up) for s in layout.steps}


# ------------------------------------------------------------------ the sequence
def _cancelled_line(step_name):
    return "%s: cancelled" % step_name


def check(cancel, step_name="Step"):
    """Raises Cancelled("<step_name>: cancelled") when `cancel` is not None and
    cancel() is true."""
    if cancel is not None and cancel():
        raise Cancelled(_cancelled_line(step_name))


def run(layout, project, subject, step, params=None, progress=None, cancel=None, route="local",
        context=None):
    """Runs one step and writes its record; returns results.read_record (no
    arrays).

    layout    a Layout; step: the id of one of its steps
    params    None or {key: value} laid over the project's configuration
    progress  None or a callable given block 71's record
    cancel    None or a callable returning bool
    route     "local" | "hpc", recorded
    context   toolconfig's context (toolconfig.CONTEXTS) or None; its ranges
              bind the keys of this layout's steps only (`config`)

    In order: (1) the step and the route are known; (2) the configuration;
    (3) every needed step is done, else StepRefused; (4) the needed records'
    digests, the inputs' digests, the start; (5) check(cancel), compute,
    check(cancel); (6) results.write; (7) results.read_record."""
    s = next((x for x in layout.steps if x.id == step), None)
    if s is None:
        raise StepRefused("Unknown step", "%s is not a step of %s" % (step, layout.name),
                          "Its steps are %s." % ", ".join(x.id for x in layout.steps))
    if route not in results.ROUTES:     # results.write would refuse it only after computing
        raise StepRefused("Unknown route", "%s is not one of %s"
                          % (route, ", ".join(results.ROUTES)),
                          "The route is where the step is computed.")
    compute = layout.compute[s.id]
    cfg = config(project, params, context, layout_keys(layout))
    up = own_upstream(layout, project, subject, cfg)
    own = up[(layout.layout, s.id)]
    needs = {}
    for need in own["needs"]:
        st = _state(project, need, subject, up)
        dg = results.digest(project, need[0], _need_subject(need[0], subject), need[1])
        if st["state"] == "stale":
            why = "stale (%s)" % st["reasons"][0]
        elif st["state"] == "not_run" or dg is None:
            why = "not run"
        else:
            needs["%s:%s" % need] = dg
            continue
        raise StepRefused(s.name, "%s: %s" % (_need_title(layout, need), why),
                          "Run that step first.")
    ctx = Context(project, subject, s.id, s.name, cfg, step_params(s, cfg, subject), progress,
                  cancel, results.record_dir(project, layout.layout, subject))
    started_utc, t0 = _now_utc(), time.monotonic()
    try:
        ctx.check()
        arrays, summary, files = compute(ctx)
        ctx.check()
    except Cancelled as exc:
        if exc.line == _cancelled_line(s.name):
            raise
        raise Cancelled(_cancelled_line(s.name), exc.what) from None    # raised with another line
    timing = {"started_utc": started_utc, "finished_utc": _now_utc(),
              "elapsed_s": time.monotonic() - t0}
    results.write(project, layout.layout, subject, s.id, arrays, summary, own["params_now"],
                  own["inputs_now"], needs, route, timing, files=files)
    return results.read_record(project, layout.layout, subject, s.id)
