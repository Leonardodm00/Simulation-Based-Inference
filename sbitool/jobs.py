"""Block 91: the job folder of the cluster route (specs/SPEC.md block 91 and the
rulings of wave E3; D-206, D-242, D-280 Q13 and Q15, D-305).

A job is ONE folder of the project, <project>/jobs/<job id>/, that the user
copies to the cluster, submits there (`bash submit.sh`), copies back and loads
(`load`). The tool never connects to the cluster.

A task runs with its stage's `ncpus` threads: a record that torch computed there
equals this computer's bit for bit only at the same number of torch threads, on
the same kind of machine and with the same libraries (sbitool.infer.run; D-325).

    plan.json      the stages, their tasks and calls (JOB_SCHEMA)
    project/       the project as the cluster sees it: project.json with the
                   cluster's paths, config/, the records the job's steps read and
                   do not compute, the parts already computed here
    run_task.pbs   one task of one stage (sbitool/steps.py, `steps task`)
    submit.sh      qsub of every stage, each after the one before
    logs/, progress/, jobs.ids      written there
    loaded.json    written here by `load`, in the project's own copy of the folder

plan.json: {"schema", "id", "layout", "created_utc", "sbitool_version",
"subjects", "steps", "params", "heldout", "stages", "given", "digests", "nodes",
"reads"}
    stages   [{"name", "kind": one of KINDS, "tasks": [[call, ...], ...],
             "resources", "expected"}]; the array's index is the task's
    call     {"form": "run" | "part" | "merge", "layout", "subject", "steps" (run)
             or "step", and "part", "n_parts" (part), "heldout" (diagnostics)}
    given    {path relative to project/: sha256} of every file sent
    digests  {"model": sha256 | None, "recordings": {subject: sha256}}: what the
             results will be compared with by results.load_folder, so that the
             stage `check` refuses another file before anything is computed
    nodes    {description: id}
    reads    {"recordings": [subject], "spikeinterface": bool, "extractor": bool}

The configuration is copied when the job is written. This computer's
project.json and configuration are never changed, and nothing is deleted.

The modules that need numpy are imported inside the functions: `read_plan` and
`progress` run where a package is missing.

Pure ASCII, LF only.
"""

import copy
import hashlib
import json
import os
import re
import secrets
import shutil
import time

from sbitool import steps as ST
from sbitool.problems import Refusal, problem

CLUSTER_SCHEMA = "sbitool_cluster/1"
JOB_SCHEMA = "sbitool_job/1"
CLUSTER_FILE = "cluster.json"
PLAN, PROJECT, SCRIPT, SUBMIT = "plan.json", "project", "run_task.pbs", "submit.sh"
PROGRESS, LOGS = "progress", "logs"
LOADED, LOADED_SCHEMA = "loaded.json", "sbitool_loaded/1"
KINDS = ("check", "run", "part", "merge")
CLUSTER_KEYS = ("schema", "name", "sbi_dir", "sbix_dir", "env", "queue", "max_running", "paths",
                "resources", "roadmap_stage")
PATHS_KEYS = ("model", "recordings", "simulations")
RESOURCE_KEYS = ("ncpus", "mem", "walltime", "rounds")
SENT_CONFIG = ("sbitool.json", "hierarchy.json", "node_sets.json")        # of config/

NAME_JOB, NAME_CLUSTER, NAME_LOAD = "The job", "The cluster", "Load results"
NAME_NOT_YET = "Not available yet"
NAME_EARLIER = "Run the earlier step first"
NOTE_NONE = "not estimated"
SECONDS_PER_HOUR = 3600.0

# hpc/pipeline/evaluation/ev_config.py's _MEM and _WALL, restated (private names of the pipeline)
_MEM = re.compile(r"[1-9][0-9]*[kmgt]?b")
_WALL = re.compile(r"([0-9]+):([0-5][0-9]):([0-5][0-9])")
_WORD = re.compile(r"[A-Za-z0-9._-]+")          # an environment, a queue, a roadmap stage
# what a path may hold to stand between double quotes in submit.sh and in `qsub -v`
_SHELL_PATH = re.compile(r"/[A-Za-z0-9._/+@:=~-]*")
_PART_FILE = re.compile(r"results/nodes/([0-9a-f]{16})/parts/([A-Za-z0-9_-]+)/(part-[0-9]+\.npz)")


class JobsRefused(Refusal):
    """What block 91 refuses to write or to load."""


def _refuse(line, what, name=NAME_JOB, key=None):
    raise JobsRefused(name, line, what, key=key)


def _dump(data):
    return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=True, allow_nan=False)
            + "\n").encode("ascii")


# ------------------------------------------------------------------ config/cluster.json
def _is_int(v, least):
    return isinstance(v, int) and not isinstance(v, bool) and v >= least


def _cluster_problems(data):
    """[(key, reason or None, whole line or None)] of a cluster.json's value."""
    if not isinstance(data, dict):
        return [("cluster.json", "not a JSON object", None)]
    out = []

    def keys(d, want, where):
        if not isinstance(d, dict):
            out.append((where, "not a JSON object", None))
            return False
        pre = where + "." if where else ""
        out.extend((pre + k, "missing", None) for k in want if k not in d)
        out.extend((pre + str(k), "unknown key", None) for k in d if k not in want)
        return all(k in d for k in want)

    def absolute(key, v):
        if not isinstance(v, str) or not v.startswith("/"):
            out.append((key, "not an absolute path", None))
            return False
        return True
    if not keys(data, CLUSTER_KEYS, ""):
        return out
    if data["schema"] != CLUSTER_SCHEMA:
        out.append(("schema", "%r is not %s" % (data["schema"], CLUSTER_SCHEMA), None))
    if not isinstance(data["name"], str) or not data["name"].strip():
        out.append(("name", "empty", None))
    for k in ("sbi_dir", "sbix_dir"):
        v = data[k]
        if (v is None and k == "sbix_dir") or not absolute(k, v):
            continue
        if "," in v or any(c.isspace() for c in v):
            out.append((k, None, "%s: a path with a comma or a blank cannot be passed to the job"
                        % v))
        elif _SHELL_PATH.fullmatch(v) is None:
            out.append((k, "only letters, digits and . _ / + @ : = ~ - can stand in the job's "
                        "script", None))
    for k in ("env", "queue", "roadmap_stage"):
        v = data[k]
        if not (v is None and k == "roadmap_stage") and (
                not isinstance(v, str) or _WORD.fullmatch(v) is None):
            out.append((k, "a name of letters, digits, '.', '_' and '-'", None))
    if not _is_int(data["max_running"], 1):
        out.append(("max_running", "not a whole number of at least 1", None))
    if keys(data["paths"], PATHS_KEYS, "paths"):
        if data["paths"]["model"] is not None:
            absolute("paths.model", data["paths"]["model"])
        for kind in ("recordings", "simulations"):
            d = data["paths"][kind]
            if not isinstance(d, dict):
                out.append(("paths." + kind, "not a JSON object", None))
                continue
            for label, v in d.items():
                absolute("paths.%s.%s" % (kind, label), v)
    if keys(data["resources"], KINDS, "resources"):
        for kind in KINDS:
            r, where = data["resources"][kind], "resources." + kind
            if not keys(r, RESOURCE_KEYS, where):
                continue
            for k in ("ncpus", "rounds"):
                if not _is_int(r[k], 1):
                    out.append(("%s.%s" % (where, k), "not a whole number of at least 1", None))
            if not isinstance(r["mem"], str) or _MEM.fullmatch(r["mem"]) is None:
                out.append((where + ".mem", "not a size such as 32gb", None))
            if not isinstance(r["walltime"], str) or _WALL.fullmatch(r["walltime"]) is None:
                out.append((where + ".walltime", "not hh:mm:ss", None))
    return out


def _check_cluster(data):
    probs = [problem(NAME_CLUSTER, line or "%s: %s" % (key, reason),
                     "config/cluster.json describes the cluster the jobs are written for.", key=key)
             for key, reason, line in _cluster_problems(data)]
    if probs:
        raise JobsRefused(NAME_CLUSTER, probs[0]["line"], probs[0]["what"], key=probs[0]["key"],
                          problems=probs)


def read_cluster(project):
    """The project's config/cluster.json, checked; None without the file."""
    path = project.path_for("config", CLUSTER_FILE)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        _refuse("cluster.json: not a readable JSON file", str(exc) or type(exc).__name__,
                NAME_CLUSTER)
    _check_cluster(data)
    return data


def save_cluster(project, data):
    """Checks `data` and writes config/cluster.json; returns its path. JobsRefused, name "The
    cluster", with every problem; the file is then left as it was."""
    from sbitool import results
    _check_cluster(data)
    path = project.path_for("config", CLUSTER_FILE, parents=True)
    results._write_atomic(path, _dump(data))
    return path


def cluster_from_pipeline(config_path):
    """{"sbi_dir", "sbix_dir", "env", "queue"} from a configuration of the pipeline (its
    paths.sbi_dir, paths.sbix_dir, envs.train, driver.queue): a start for cluster.json, which the
    user completes. A value the file does not hold is None; nothing else is guessed."""
    try:
        with open(config_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        _refuse("%s: not a readable JSON file" % config_path, str(exc) or type(exc).__name__,
                NAME_CLUSTER)

    def at(section, key):
        d = data.get(section) if isinstance(data, dict) else None
        return d.get(key) if isinstance(d, dict) else None
    return {"sbi_dir": at("paths", "sbi_dir"), "sbix_dir": at("paths", "sbix_dir"),
            "env": at("envs", "train"), "queue": at("driver", "queue")}


# ------------------------------------------------------------------ what a job holds
class _Draft(object):
    """A job being worked out on this project: nothing is written."""

    def __init__(self, project, layout, params):
        self.project, self.layout, self.params = project, layout, params
        self.mod = ST.engine(layout)
        self._states = {}
        self.runs = {}          # {recording's subject or None: [its steps in the layout's order]}
        self.nodes = {}         # {id: (description, resolved node)}
        self.sets = []          # the sets of nodes asked for (nodes.resolve_set's dicts)
        self.node_steps = []
        self.asked = []         # the subjects as the plan names them
        self.recordings_asked = False
        self.own = set()        # {(layout, subject, step)} computed by the job
        self.sent = {}          # {(layout, subject, step): None}, the records sent, in order

    # -------------------------------------------------------- the steps' needs
    def state(self, layout, subject, step):
        k = (layout, subject)
        if k not in self._states:
            self._states[k] = ST.states(self.project, layout, subject, self.params)
        return self._states[k][step]

    def title(self, layout, step):
        lay = ST.engine(layout).LAYOUT
        return "%s, %s" % (lay.name, next(s.name for s in lay.steps if s.id == step))

    def needs(self, layout, subject, step):
        """[(layout, subject, step)] the step reads."""
        s = next(x for x in ST.engine(layout).LAYOUT.steps if x.id == step)
        out = [(n[0], None if n[0] in ST.MODEL_LAYOUTS else subject, n[1]) for n in s.needs]
        if (layout, step) == ("posteriors", "cond") and self._at_a_draw():
            out.append((layout, subject, "sample"))     # PO.steps: when its point is a draw
        return out

    def _at_a_draw(self):
        from sbitool import posteriors as PO, toolconfig
        v = (self.params or {}).get(PO.K_POINT)
        if v is None:
            v = toolconfig.read(self.project)[PO.K_POINT]
        return v == "draw"

    def require(self, layout, subject, step):
        """The record of a step the job does not compute, and those it needs in turn: done here,
        and still so once the job's own steps have run; else the job is refused."""
        k = (layout, subject, step)
        if k in self.own or k in self.sent:
            return
        st = self.state(*k)["state"]
        of = "of the model" if subject is None else "of %s" % subject
        if st != "done":
            _refuse("%s: %s" % (self.title(layout, step), st.replace("_", " ")),
                    "The job reads this record %s: run it here first, or add the step to the job."
                    % of, NAME_EARLIER)
        for n in self.needs(*k):
            if n in self.own:
                _refuse("%s: stale" % self.title(layout, step),
                        "It is computed from %s %s, which this job computes again: add the step to "
                        "the job." % (self.title(n[0], n[2]), of), NAME_EARLIER)
            self.require(*n)
        self.sent[k] = None

    # -------------------------------------------------------- the subjects
    def subjects(self, subjects, steps):
        """Which steps each subject has."""
        from sbitool import nodes, posteriors as PO
        order = ST.step_ids(self.layout)
        if not steps:
            _refuse("no step chosen", "A job computes at least one step.")
        if self.layout == "posteriors" and "ppc" in steps:
            _refuse("the predictive check is not built", "Leave this step out: neither this "
                    "computer nor the cluster can compute it yet.", NAME_NOT_YET)   # block 92
        asked = [None] if self.layout in ST.MODEL_LAYOUTS else \
            list(dict.fromkeys(self._without_sets(subjects or (), steps)))
        if not asked:
            _refuse("nothing chosen", "A job is for at least one recording or node.")

        def no_step(subject, step):
            _refuse("%s: %s has no such step: %s"
                    % ("the model" if subject is None else subject, self.layout, step),
                    "The steps of a recording are asked for on a recording, those of a node on a "
                    "node.")
        for s in steps:
            if s not in order:
                no_step(asked[0], s)
        steps = [s for s in order if s in steps]
        self.node_steps = [s for s in steps if self.layout == "posteriors" and s in PO.NODE_STEPS]
        rec_steps = [s for s in steps if s not in self.node_steps]
        known = None if asked == [None] else nodes.recordings(self.project)
        specs = [s for s in asked if self.layout == "posteriors" and isinstance(s, str)
                 and s.startswith(nodes.PREFIX)]
        recs = [s for s in asked if s not in specs]
        for mine, theirs, others in ((recs, rec_steps, specs), (specs, self.node_steps, recs)):
            if mine and not theirs:
                no_step(mine[0], steps[0])
            if theirs and not mine:
                no_step(others[0], theirs[0])
        for s in recs:
            if s is not None and s not in known:
                _refuse("%s: not a recording of this project" % s,
                        "Its source may have been removed, renamed or disconnected.")
            self.runs[s] = list(rec_steps)
        for s in specs:
            node = nodes.resolve(self.project, s)
            if "node" in self.node_steps:
                # the step `node` finds it there from its description, which must still name it
                s = node["spec"]
                if nodes.resolve(self.project, s)["id"] != node["id"]:
                    _refuse("node:%s: \"%s\" no longer names it" % (node["id"], s),
                            "The project's hierarchy changed: choose the node again.")
            self.nodes.setdefault(node["id"], (s, node))
        self.asked = [s for s in recs if s is not None] + [v[0] for v in self.nodes.values()]
        self.recordings_asked = bool(recs)
        return steps

    def _without_sets(self, subjects, steps):
        """The subjects, a set of nodes (block E8) replaced by its nodes that are still to run: the
        job's tasks are theirs, and there the set needs no name."""
        from sbitool import node_sets, nodes
        for s in subjects:
            if self.layout == "posteriors" and nodes.is_set(s):
                chosen = nodes.resolve_set(self.project, s)
                self.sets.append(chosen)
                yield from node_sets.nodes_to_run(self.project, chosen, steps, self.params)
            else:
                yield s

    def members(self, node):
        return list(dict.fromkeys(m["subject"] for m in node["members"]))

    def collect(self):
        """The members' draws that the job has to compute, then every record it reads."""
        from sbitool import nodes
        lay = self.layout
        members = [m for _spec, node in self.nodes.values() for m in self.members(node)]
        if "node" in self.node_steps:
            for m in dict.fromkeys(members):
                have = self.runs.get(m, [])
                more = [s for s in ("windows", "draws")
                        if s in have or self.state(lay, m, s)["state"] != "done"
                        or (s == "draws" and "windows" in have)]
                if more:
                    self.runs[m] = [s for s in ST.step_ids(lay) if s in set(have) | set(more)]
        self.own = {(lay, s, step) for s, v in self.runs.items() for step in v}
        by_id = {nid: nodes.PREFIX + nid for nid in self.nodes}
        self.own |= {(lay, by_id[nid], step) for nid in self.nodes for step in self.node_steps}
        for _lay, subject, step in sorted(self.own, key=lambda k: (k[1] or "", k[2])):
            for n in self.needs(lay, subject, step):
                self.require(*n)
        for m in dict.fromkeys(members):
            if "node" not in self.node_steps and m in self.runs:
                _refuse("%s: stale" % self.title(lay, "node"), "It is made of the posterior draws "
                        "of %s, which this job computes again: add the step to the job." % m,
                        NAME_EARLIER)
            self.require(lay, m, "draws")   # a member whose source is found there is judged there


def _posteriors_nodes(draft):
    return [("node:" + nid, spec) for nid, (spec, _node) in draft.nodes.items()]


def _stages(draft, heldout, n_parts):
    """[{"name", "kind", "tasks"}] after `check`: the recordings' (or the model's) steps, then the
    node's, step after step."""
    lay, out = draft.layout, []

    def call(form, subject, **more):
        return dict({"form": form, "layout": lay, "subject": subject}, **more)

    def stage(name, kind, tasks):
        out.append({"name": name, "kind": kind, "tasks": tasks})
    if draft.runs:
        more = {} if heldout is None else {"heldout": heldout}
        name = "model" if None in draft.runs else \
            "recordings" if draft.recordings_asked else "draws"
        stage(name, "run", [[call("run", s, steps=v, **more)] for s, v in draft.runs.items()])
    for step in draft.node_steps:
        both = _posteriors_nodes(draft)
        if step == "structure" and "sample" in draft.node_steps:
            continue                                    # in the merge task of `sample`
        if step not in draft.mod.STEPS_WITH_PARTS:
            stage(step, "run", [[call("run", spec if step == "node" else nid, steps=[step])]
                                for nid, spec in both])
            continue
        tasks, merges = [], []
        for nid, spec in both:
            K = draft.mod.job_plan(draft.project, spec, step, draft.params, n_parts)["array"]
            tasks += [[call("part", nid, step=step, part=k, n_parts=K)] for k in range(K)]
            merges.append([call("merge", nid, step=step)])
            if step == "sample" and "structure" in draft.node_steps:
                merges[-1].append(call("run", nid, steps=["structure"]))
        stage(step, "part", tasks)
        stage(step + "_merge", "merge", merges)
    return out


def _draft(project, layout, subjects, steps, params):
    if layout not in ST.ENGINES:
        _refuse("%s is not a layout" % (layout,), "The layouts are %s." % ", ".join(ST.ENGINES))
    d = _Draft(project, layout, params)
    return d, d.subjects(subjects, list(steps or ()))


# ------------------------------------------------------------------ the cost
def _estimate(project, stage, step, subject, params):
    """One entry of `expected`: posteriors.expected_cost of a node's step, None without one."""
    from sbitool import posteriors as PO
    out = {"stage": stage, "seconds": None, "parts": 1, "seconds_per_part": None, "basis": None,
           "note": NOTE_NONE}
    if step is None:
        return out
    try:
        c = PO.expected_cost(project, subject, step, params)
    except Refusal as exc:
        return dict(out, note=exc.line)
    if c["seconds"] is not None and PO.NOTE_HPC not in c["note"]:
        c["note"] = "; ".join(t for t in (c["note"], PO.NOTE_HPC) if t)
    return dict(out, **c)


def expected(project, layout, subject, steps, params=None):
    """[{"stage", "seconds", "parts", "seconds_per_part", "basis", "note"}], one entry for each
    stage of a job of these steps on ONE subject that computes one of them: for a node's step
    posteriors.expected_cost, the seconds left on THIS computer (the units already there are not
    counted), with its refusal's line as the note before the earlier step has run; None, "not
    estimated", for every other layout and step. Writes nothing."""
    from sbitool import nodes, posteriors as PO
    order = [s for s in ST.step_ids(layout) if s in steps]
    is_node = nodes.is_set(subject) or \
        isinstance(subject, str) and subject.startswith(nodes.PREFIX)
    if layout != "posteriors" or not is_node:
        name = "model" if layout in ST.MODEL_LAYOUTS else "recordings"
        return [_estimate(project, name, None, subject, params)]
    return [_estimate(project, "sample_merge" if s == "structure" and "sample" in order else s, s,
                      subject, params) for s in order if s in PO.NODE_STEPS]


def _seconds(walltime):
    h, m, s = (int(v) for v in _WALL.fullmatch(walltime).groups())
    return 3600 * h + 60 * m + s


def _add_expected(draft, stages, n_parts):
    """Fills stages[]["expected"] (an entry per node, with its "subject"); returns the advice."""
    advice = []
    both = _posteriors_nodes(draft)
    for st in stages:
        st["expected"] = []
        step = "structure" if st["name"] == "sample_merge" else st["name"]
        if step not in draft.node_steps:
            continue
        for _nid, spec in both:
            e = _estimate(draft.project, st["name"], step, spec, draft.params)
            st["expected"].append(dict(e, subject=spec))
            per_task, rounds = e["seconds_per_part"], 1
            if st["kind"] == "part":
                rounds = st["resources"]["rounds"]      # each goes on from the one before
                whole, asked = (draft.mod.job_plan(draft.project, spec, step, draft.params, n)
                                for n in (None, n_parts))
                units, K = whole["array"], asked["array"]
                # calls_per_unit None: a node of one window, whose draws take no chain
                if step == "sample" and units == 1 and whole["calls_per_unit"] is not None:
                    advice.append(problem("One part", "the draws of the node run as one task: 10 "
                                          "chains or fewer are one group", "An array does not "
                                          "shorten it; more chains run beside each other, each "
                                          "with its own warm-up.", severity="advise"))
                if per_task is not None:
                    per_task *= -(-units // K)          # a task's units
            wall = st["resources"]["walltime"]
            if per_task is not None and per_task > rounds * _seconds(wall):
                advice.append(problem(
                    "The walltime may be too short", "about %.1f h for one part on this computer, "
                    "%s asked" % (per_task / SECONDS_PER_HOUR, wall),
                    "%s of %s. The cluster's own speed is not known here." % (st["name"], spec),
                    key="resources.%s.walltime" % st["kind"], severity="advise"))
    return advice


# ------------------------------------------------------------------ writing
def _check_heldout(layout, steps, heldout, project, cluster):
    """The `heldout` of the diagnostics' call, checked: {"evaluation": abs path there} or
    {"simulations": label, "rows_per_network": int | None}."""
    wanted = layout == "diagnostics" and ST.HELDOUT in steps
    if not wanted:
        if heldout is not None:
            _refuse("held-out arrays given without their step",
                    "They go with Network diagnostics' step %s." % ST.HELDOUT)
        return None
    if isinstance(heldout, dict) and set(heldout) == {"evaluation"}:
        p = heldout["evaluation"]
        if not isinstance(p, str) or not p.startswith("/"):
            _refuse("heldout.evaluation: not an absolute path", "Give the evaluation's samples "
                    "folder on the cluster.")
        return dict(heldout)
    if not isinstance(heldout, dict) or "simulations" not in heldout \
            or not set(heldout) <= {"simulations", "rows_per_network"}:
        _refuse("the held-out arrays need a source", "Give the evaluation's samples folder on the "
                "cluster, or the label of a simulations source.")
    label, rows = heldout["simulations"], heldout.get("rows_per_network", ST.ROWS_PER_NETWORK)
    if rows is not None and not _is_int(rows, 1):
        _refuse("heldout.rows_per_network: not a whole number of at least 1", "None: every row.")
    sims = project.describe(list_sources=False)["sources"]["simulations"]
    if label not in [s["label"] for s in sims]:
        _refuse("%s: not a simulations source of this project" % (label,),
                "Add the source, or choose another.")
    _path_there(cluster, "simulations", label)
    return {"simulations": label, "rows_per_network": rows}


def _path_there(cluster, kind, label):
    if label not in cluster["paths"][kind]:
        _refuse("%s: no path on the cluster" % label, "The job reads this source: give its folder "
                "there in config/cluster.json.")


def _reads(draft, cluster):
    """What the job opens besides its folder; refused when the cluster has no path for it."""
    lay, project = draft.layout, draft.project
    readers = [s for s, v in draft.runs.items()
               if s is not None and (lay != "posteriors" or "windows" in v)]

    def label(subject):
        return subject.split("/")[0]
    for s in readers:
        _path_there(cluster, "recordings", label(s))
    if lay in ST.TORCH_LAYOUTS and cluster["paths"]["model"] is None:
        _refuse("the model file has no path on the cluster", "Every step of this layout reads it: "
                "give its path there in config/cluster.json.")
    adapter = {s["label"]: s["adapter"]
               for s in project.describe(list_sources=False)["sources"]["recordings"]}
    used = {label(s) for s in draft.runs if s is not None} | {
        label(m) for _spec, n in draft.nodes.values() for m in draft.members(n)}
    # a ptrain folder is listed by the extractor's own rule; cutting windows is the extractor's
    extractor = any(adapter[x] == "ptrain" and x in cluster["paths"]["recordings"] for x in used) \
        or bool(readers) and (lay in ("posteriors", "embeddings") or lay == "processing" and any(
            set(v) - {"filt", "ref", "det"} for v in draft.runs.values()))
    if extractor and cluster["sbix_dir"] is None:
        _refuse("sbix_dir: empty, and the job needs the Sbi-extractor", "Give its checkout on the "
                "cluster in config/cluster.json.", NAME_CLUSTER, "sbix_dir")
    return {"recordings": sorted(readers), "extractor": bool(extractor),
            "spikeinterface": any(adapter[label(s)] == "spikeinterface" for s in readers)}


def _digests(draft):
    from sbitool import nodes, results as R
    out = {"model": None, "recordings": {}}
    if draft.layout in ST.TORCH_LAYOUTS:
        m = draft.project.describe(list_sources=False)["model"]
        if not m["found"]:
            _refuse("the project has no model file", "Choose the model's file first.")
        out["model"] = R.digest_source(draft.project, m["path"])
    known = nodes.recordings(draft.project)
    for s in draft.runs:
        if s is not None:
            out["recordings"][s] = nodes.source_digest(draft.project, s, known)
    for _spec, node in draft.nodes.values():
        out["recordings"].update({m["subject"]: m["source"] for m in node["members"]})
    return out


def _project_there(project, cluster):
    """project.json's value with the cluster's paths, valid."""
    from sbitool import project as P
    with open(project.file, encoding="utf-8") as fh:
        data = json.load(fh)
    d, paths = data["data"], cluster["paths"]
    for kind in ("recordings", "simulations"):
        for src in d[kind]:
            src["path"] = paths[kind].get(src["label"], src["path"])
    d["model"] = paths["model"] or d["model"]
    probs = P.validate(data)
    if probs:
        raise JobsRefused(NAME_CLUSTER, probs[0]["line"], "With the paths of config/cluster.json "
                          "the project file is not valid.", key=probs[0]["key"], problems=probs)
    return data


def _files_of(draft):
    """[path relative to the project]: the files of the records the job is sent, and the parts of
    its nodes' steps already computed here."""
    from sbitool import results as R
    project, out = draft.project, []

    def rel(p):
        return os.path.relpath(p, project.folder).replace(os.sep, "/")
    for layout, subject, step in draft.sent:
        rec = R.read_record(project, layout, subject, step)
        d = os.path.dirname(rec["path"])
        out += [rel(rec["path"])] + [rel(os.path.join(d, *f.split("/")))
                                     for f in ([rec["outputs"]["npz"]] if rec["outputs"]["npz"]
                                               else []) + rec["outputs"]["files"]]
    # Every settings' units of these steps: the folder's name says which settings a unit is of, and
    # the engine gives no name before the node's records are there; it reads the right ones.
    for nid in draft.nodes:
        top = project.path_for("results", "nodes", nid, "parts")
        for d in sorted(os.listdir(top)) if os.path.isdir(top) else ():
            if d.rpartition("-")[0] in draft.node_steps:
                units = [rel(os.path.join(top, d, f)) for f in sorted(os.listdir(
                    os.path.join(top, d)))]
                out += [r for r in units if is_part(r)]
    return out


def is_part(rel):
    """Whether a path relative to a project is the file of a unit of a step computed in parts."""
    return _PART_FILE.fullmatch(rel) is not None


def write(project, layout, subjects, steps, params=None, heldout=None, n_parts=None):
    """Writes <project>/jobs/<job id>/ (module docstring); submits nothing.

    layout    one of the four layouts
    subjects  recordings "<label>/<name>" and, for Posteriors, nodes (a description or "node:<id>")
              and sets of nodes (nodes.py), each replaced by its nodes that are still to run;
              None for Network diagnostics
    steps     step ids, in any order. For the step `node`, the draws of its members that are not
              done here are added
    params    None or {key: value} laid over the project's configuration
    heldout   for diagnostics' step `heldout`: {"evaluation": its samples folder ON THE CLUSTER} or
              {"simulations": label, "rows_per_network": int | None (every row)}
    n_parts   the most tasks of an array for one node; None: a task for every unit

    Returns {"folder", "file" (submit.sh's path), "text" (its content), "stages", "problems": [the
    advice]}. JobsRefused, or a refusal of an engine or of a node, before anything is written."""
    from sbitool import __version__, nodes, results as R
    cluster = read_cluster(project)
    if cluster is None:
        _refuse("config/cluster.json is not there", "Describe the cluster first: its checkouts, "
                "environment, queue, paths and resources.", NAME_CLUSTER)
    params = None if params is None else json.loads(json.dumps(params, allow_nan=False))
    draft, ordered = _draft(project, layout, subjects, steps, params)
    heldout = _check_heldout(layout, ordered, heldout, project, cluster)
    draft.collect()
    reads = _reads(draft, cluster)
    digests, there = _digests(draft), _project_there(project, cluster)
    stages = [{"name": "check", "kind": "check", "tasks": [[]]}] + _stages(draft, heldout, n_parts)
    for st in stages:
        st["resources"] = copy.deepcopy(cluster["resources"][st["kind"]])
    advice = _add_expected(draft, stages, n_parts)
    files = _files_of(draft)
    for chosen in draft.sets:
        nodes.save_set(project, chosen)         # before config/ is copied

    job = "%s-%s-%s" % (layout, time.strftime("%Y%m%dT%H%M%S", time.gmtime()),
                        secrets.token_hex(2))
    folder = project.path_for("jobs", job, parents=True)
    os.makedirs(folder)
    inner = os.path.join(folder, PROJECT)
    for d in (inner, os.path.join(inner, "config"), os.path.join(folder, LOGS),
              os.path.join(folder, PROGRESS)):
        os.makedirs(d)
    R._write_atomic(os.path.join(inner, "project.json"), _dump(there))
    given = ["project.json"]
    for rel in ["config/" + f for f in SENT_CONFIG
                if os.path.isfile(project.path_for("config", f))] + files:
        to = os.path.join(inner, *rel.split("/"))
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copyfile(os.path.join(project.folder, *rel.split("/")), to)
        given.append(rel)
    plan = {"schema": JOB_SCHEMA, "id": job, "layout": layout, "created_utc": ST.now_utc(),
            "sbitool_version": __version__, "steps": ordered, "params": params,
            "subjects": draft.asked, "heldout": heldout, "stages": stages,
            "digests": digests, "reads": reads,
            "nodes": {spec: nid for nid, (spec, _n) in draft.nodes.items()},
            "given": {rel: R.digest_file(os.path.join(inner, *rel.split("/"))) for rel in given}}
    R._write_atomic(os.path.join(folder, PLAN), _dump(plan))
    R._write_atomic(os.path.join(folder, SCRIPT), RUN_TASK.encode("ascii"))
    text = _submit_text(cluster, stages)
    path = os.path.join(folder, SUBMIT)         # the last file: a job without it is not whole
    R._write_atomic(path, text.encode("ascii"))
    return {"folder": folder, "file": path, "text": text, "stages": copy.deepcopy(stages),
            "problems": advice}


# ------------------------------------------------------------------ reading a job
def read_plan(folder, name=NAME_JOB):
    """plan.json of a job's folder; JobsRefused without a readable one."""
    path = os.path.join(folder, PLAN)
    if not os.path.isfile(path):
        _refuse("no %s in %s" % (PLAN, folder), "Give the folder of a job, as it was written.",
                name)
    try:
        with open(path, encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, ValueError) as exc:
        _refuse("%s cannot be read" % PLAN, str(exc) or type(exc).__name__, name)
    if not isinstance(plan, dict) or plan.get("schema") != JOB_SCHEMA:
        _refuse("%s is not a %s" % (PLAN, JOB_SCHEMA), "The job was written by another version of "
                "the tool.", name)
    return plan


def _task_file(folder, stage, k):
    """A task's status, or None without a readable file of it."""
    try:
        with open(os.path.join(folder, PROGRESS, "%s-%d.json" % (stage, k)),
                  encoding="utf-8") as fh:
            t = json.load(fh)
    except (OSError, ValueError):
        return None
    ok = isinstance(t, dict) and t.get("schema") == ST.TASK_SCHEMA \
        and t.get("state") in ST.TASK_STATES
    return t if ok else None


def progress(folder):
    """How far a job is, from its progress/ files only (where they are: on the cluster, or in the
    folder copied back): {"id", "stages": [{"name", "kind", "n_tasks", "not_started", "running",
    "done", "stopped", "refused", "failed": counts, "fraction": (the tasks done + the sum of the
    running tasks' done / total) / n_tasks, None before any task started, "problems": [{"task",
    "name", "line", "what"}], "updated_utc": when the running task silent for longest last wrote,
    None without one}], "updated_utc": the last write of all, or None}.

    A task that was killed without a last word stays "running": no guess is made."""
    plan = read_plan(folder)
    out, last = [], None
    for st in plan["stages"]:
        tasks = [_task_file(folder, st["name"], k) for k in range(len(st["tasks"]))]
        there = [t for t in tasks if t is not None]
        row = {"name": st["name"], "kind": st["kind"], "n_tasks": len(tasks),
               "not_started": len(tasks) - len(there)}
        row.update((s, sum(t["state"] == s for t in there)) for s in ST.TASK_STATES)
        running = [t for t in there if t["state"] == "running"]
        share = sum((t["record"]["done"] / t["record"]["total"]) for t in running
                    if t.get("record") and t["record"].get("total"))
        row["fraction"] = (row["done"] + share) / len(tasks) if there else None
        row["problems"] = [dict(t["problem"], task=k) for k, t in enumerate(tasks)
                           if t is not None and t.get("problem")]
        row["updated_utc"] = min((t["updated_utc"] for t in running), default=None)
        last = max([t["updated_utc"] for t in there] + ([last] if last else []), default=None)
        out.append(row)
    return {"id": plan["id"], "stages": out, "updated_utc": last}


def _read_loaded(path):
    """{path relative to a project: sha256} of loaded.json; {} without a readable one, so that
    nothing is taken for a copy of the job's."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    ok = isinstance(data, dict) and data.get("schema") == LOADED_SCHEMA \
        and isinstance(data.get("files"), dict)
    return data["files"] if ok else {}


def _ran_since(path, plan):
    """Whether the record at `path` was computed after the job was written."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)["timing"]["finished_utc"] > plan["created_utc"]
    except (OSError, ValueError, KeyError, TypeError):
        return False                        # no record: nothing of the user's to keep


def load(project, folder):
    """Loads a job's folder copied back, from anywhere, also while the job still runs and again
    later: the records the job computed, by results.load_folder (those whose file is not one that
    was sent: a record made here meanwhile is not replaced by the older one sent along), and the
    units of its steps in parts, so that an unfinished array can be finished here.

    What is not here is copied. A file here is replaced by the job's when it is still the one that
    was sent, or the one an earlier load of this job copied; one that a run here changed since is
    kept, and named: a unit equal to neither; a record equal to neither that an earlier load had
    copied, or that was computed after the job was written (an older one is what the job was asked
    to compute again, and is replaced).

    The copies are remembered in the project's own copy of the job, <project>/jobs/<id>/
    loaded.json (LOADED_SCHEMA; "files": {path relative to the project: sha256}). Without that
    folder nothing can be remembered: a file here is then the job's only when it is the one that
    was sent, and "problems" says so.

    Returns load_folder's dict with "parts" (the units copied), "kept" ([path relative to the
    project]), "problems" ([advice]) and "progress". Refused, name "Load results": no plan.json."""
    from sbitool import results as R
    folder = os.path.abspath(folder) if isinstance(folder, str) and folder else "."
    plan, inner = read_plan(folder, NAME_LOAD), os.path.join(folder, PROJECT)
    own = project.path_for("jobs", plan["id"], LOADED)
    remembers = os.path.isdir(os.path.dirname(own))
    before = _read_loaded(own) if remembers else {}

    def places(rel):
        top, *rest = rel.split("/")
        return os.path.join(inner, *rel.split("/")), project.path_for(top, *rest)
    records, units, kept, copied, n = {}, [], [], {}, 0
    for top in ("analysis", "results"):
        for d, _dirs, names in os.walk(os.path.join(inner, top)):
            for f in names:
                rel = os.path.relpath(os.path.join(d, f), inner).replace(os.sep, "/")
                if is_part(rel):
                    units.append(rel)
                elif f.endswith(".json") and not f.startswith("."):
                    theirs = R.digest_file(os.path.join(d, f))
                    if plan["given"].get(rel) != theirs:
                        records[rel] = theirs
    for rel, theirs in sorted(records.items()):
        here = places(rel)[1]
        if os.path.isfile(here) and R.digest_file(here) not in (
                theirs, plan["given"].get(rel), before.get(rel)) \
                and (rel in before or _ran_since(here, plan)):
            kept.append(rel)
    out = R.load_folder(project, inner, only=set(records) - set(kept))
    for rel, theirs in records.items():
        here = places(rel)[1]
        if os.path.isfile(here) and R.digest_file(here) == theirs:
            copied[rel] = theirs            # not those that load_folder refused
    for rel in sorted(units):
        src, to = places(rel)
        with open(src, "rb") as fh:
            data = fh.read()
        theirs = hashlib.sha256(data).hexdigest()
        here = R.digest_file(to) if os.path.lexists(to) else None
        if here not in (None, theirs, plan["given"].get(rel), before.get(rel)):
            kept.append(rel)
            continue
        if here != theirs:
            os.makedirs(os.path.dirname(to), exist_ok=True)
            R._write_atomic(to, data)
            n += 1
        copied[rel] = theirs
    advice = []
    if remembers:
        R._write_atomic(own, _dump({"schema": LOADED_SCHEMA, "id": plan["id"],
                                    "files": dict(before, **copied)}))
    else:
        advice.append(problem(
            "The project has no copy of this job", "jobs/%s is not there" % plan["id"],
            "What is loaded now cannot be remembered: a unit loaded unfinished will not be "
            "replaced by a later load. Copy the job's folder there to change that.",
            severity="advise"))
    return dict(out, parts=n, kept=kept, problems=advice, progress=progress(folder))


# ------------------------------------------------------------------ the scripts
def _submit_text(cluster, stages):
    """submit.sh. Every value is checked by _cluster_problems to stand between double quotes."""
    rows = "\n".join("sub %s %d %d %s %s %d %d" % (
        st["name"], len(st["tasks"]), st["resources"]["ncpus"], st["resources"]["mem"],
        st["resources"]["walltime"], st["resources"]["rounds"], st is stages[-1])
        for st in stages)
    text = SUBMIT_SH
    for mark, value in (("@SBI_DIR@", cluster["sbi_dir"]), ("@SBIX_DIR@", cluster["sbix_dir"]),
                        ("@ENV@", cluster["env"]), ("@QUEUE@", cluster["queue"]),
                        ("@MAX_RUNNING@", cluster["max_running"]),
                        ("@ROADMAP_STAGE@", cluster["roadmap_stage"]), ("@STAGES@", rows)):
        text = text.replace(mark, "" if value is None else str(value))
    return text


RUN_TASK = r'''#!/bin/bash
#PBS -j oe
# Written by sbitool (block 91). One task of one stage of the job in JOB_DIR.
# PASS CONDITION: the line "STEPS TASK OK: <stage> <task>" appears in the log; the last line is
# "STEPS JOB EXIT: <n>" (0 done, 3 refused, 4 stopped and can go on, 96 no environment).
set -euo pipefail
: "${JOB_DIR:?}" "${STAGE:?}" "${SBI_DIR:?}" "${ENV_NAME:?}"
N_TASKS="${N_TASKS:-1}"
JOBS_DIR="$SBI_DIR/hpc/pipeline/jobs"
if [ "${SKIP_CONDA:-0}" != "1" ]; then
    if [ -f "$JOBS_DIR/activate_env.sh" ]; then
        # the pipeline's activation: set +u across the hook and the activate, then its fallback
        . "$JOBS_DIR/activate_env.sh"
        pipeline_activate "$ENV_NAME" || { echo "STEPS JOB EXIT: 96"; exit 96; }
    else
        set +u
        eval "$(conda shell.bash hook)"
        conda activate "$ENV_NAME"
        set -u
    fi
fi
cd "$SBI_DIR"
export OMP_NUM_THREADS="${NCPUS:-1}" MKL_NUM_THREADS="${NCPUS:-1}" PYTHONDONTWRITEBYTECODE=1
if [ -n "${SBIX_DIR:-}" ]; then export SBIX_DIR; fi
# The roadmap's markers, only for a job whose cluster.json names a stage. Every stage writes
# "running" when it starts; "done" is written by the last round of the job's last stage alone
# (ROADMAP_LAST=1); a stage before it writes its end only when it failed.
if [ -n "${ROADMAP_STAGE:-}" ] && [ -f "$SBI_DIR/specs/roadmap/hpc_status.sh" ]; then
    export ROADMAP_STAGE ROADMAP_N_TASKS="$N_TASKS"
    . "$SBI_DIR/specs/roadmap/hpc_status.sh" || true     # its own lookups must not end the job
    roadmap_job_start
    if [ "${ROADMAP_LAST:-0}" = "1" ]; then trap 'roadmap_job_end $?' EXIT
    else trap 'end=$?; if [ "$end" != "0" ]; then roadmap_job_end "$end"; fi' EXIT; fi
fi
TASK="${PBS_ARRAY_INDEX:-0}"
echo "STEPS JOB: host $(hostname), job ${PBS_JOBID:-none}, stage $STAGE, task $TASK of $N_TASKS, ncpus ${NCPUS:-unset}, env $ENV_NAME"
# PBS signals every process of the job: this shell must outlive python, which stops at its next
# unit of work and says so
trap ':' TERM
rc=0
python3 -m sbitool steps task --job "$JOB_DIR" --stage "$STAGE" --task "$TASK" || rc=$?
echo "STEPS JOB EXIT: $rc"
exit "$rc"
'''

SUBMIT_SH = r'''#!/bin/bash
# Written by sbitool (block 91). On the cluster: bash submit.sh [--dry-run | --stop]
# Again after a stop or a failure: what is done is skipped (stop the first submission before).
set -euo pipefail
JOB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
MODE="${1:-submit}"
SBI_DIR="@SBI_DIR@"; SBIX_DIR="@SBIX_DIR@"; ENV_NAME="@ENV@"; QUEUE="@QUEUE@"; MAX_RUNNING="@MAX_RUNNING@"; ROADMAP_STAGE="@ROADMAP_STAGE@"
case "$MODE" in submit|--dry-run|--stop) ;; *) echo "usage: bash submit.sh [--dry-run | --stop]"; exit 2 ;; esac
case "$JOB_DIR$SBI_DIR$SBIX_DIR" in *,*|*" "*) echo "STEPS SUBMIT REFUSE: a path with a comma or a blank cannot go through qsub -v"; exit 3 ;; esac
IDS="$JOB_DIR/jobs.ids"
if [ "$MODE" = "--stop" ]; then
    if [ -f "$IDS" ]; then while read -r _s id; do qdel "$id" || true; done < "$IDS"; fi
    echo "STEPS STOP OK"; exit 0
fi
LAST=""
sub() {    # <stage> <tasks> <ncpus> <mem> <walltime> <rounds> <1 for the last stage>
    local stage="$1" n="$2" r id last; local -a cmd
    for ((r = 1; r <= $6; r++)); do
        last=0; if [ "$7" -eq 1 ] && [ "$r" -eq "$6" ]; then last=1; fi
        cmd=(qsub -N "sb_$stage" -q "$QUEUE" -l "select=1:ncpus=$3:mem=$4" -l "walltime=$5" -j oe)
        # PBS Pro refuses an array of one: one task is a plain job
        if [ "$n" -gt 1 ]; then cmd+=(-J "0-$((n - 1))%$MAX_RUNNING" -o "$JOB_DIR/logs/$stage.$r.^array_index^.log")
        else cmd+=(-o "$JOB_DIR/logs/$stage.$r.log"); fi
        # rounds of a plain job go on whatever the one before ended with; all else after success
        if [ "$r" -gt 1 ] && [ "$n" -eq 1 ]; then cmd+=(-W "depend=afterany:$LAST")
        elif [ -n "$LAST" ]; then cmd+=(-W "depend=afterok:$LAST"); fi
        cmd+=(-v "JOB_DIR=$JOB_DIR,STAGE=$stage,N_TASKS=$n,SBI_DIR=$SBI_DIR,SBIX_DIR=$SBIX_DIR,ENV_NAME=$ENV_NAME,ROADMAP_STAGE=$ROADMAP_STAGE,ROADMAP_LAST=$last${SKIP_CONDA:+,SKIP_CONDA=$SKIP_CONDA}" "$JOB_DIR/run_task.pbs")
        if [ "$MODE" = "--dry-run" ]; then echo "${cmd[*]}"; LAST="<$stage.$r>"
        else id="$("${cmd[@]}")"; echo "$stage $id" >> "$IDS"; echo "STEPS SUBMIT: $stage $id"; LAST="$id"; fi
    done
}
if [ "$MODE" = "submit" ]; then mkdir -p "$JOB_DIR/logs" "$JOB_DIR/progress"; : > "$IDS"; fi
@STAGES@
if [ "$MODE" = "--dry-run" ]; then echo "STEPS DRY RUN OK: nothing submitted"; else echo "STEPS SUBMIT OK"; fi
'''
