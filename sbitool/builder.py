"""Block 95: the model builder's engine (specs/SPEC.md block 95 and the
rulings of wave S; D-205, D-232, D-235, D-237, D-280 (14), (19), D-315).

What only the pipeline's own code can say to the builder page: the search
space's default ranges (`space`), the verdict on a set of ranges
(`validate_search`), the architecture of the project's model
(`architecture`); and the user's search kept as files of the project
(`read_search`, `save_search`, `write_pipeline`).

Notation
    p, d_theta  the number of parameters; d_theta is the pipeline's second
                name for it, given apart in `shape_anchors`
    E_a         `shape_anchors.embedding_dim`, the embedding size at which the
                flow's width rule is resolved (an integer >= 1, no unit)
    s = max(p, E_a);  l0 = max(32, 2 s);  h0 = max(2 l0, 8 s)
    hidden features: [min(l0, 64), max(h0, 256)]
    posterior draws: [4 d_theta, 400], refused when 4 d_theta > 400
A search is a campaign (which axes are free, which are held) over the space
S(p, E_a, d_theta, O), O the overrides: axis -> [lo, hi], [levels], or one
value to hold the axis. No rule is restated here: every range, verdict and
message is that of hpc/joint/stage4/joint_space.py and hpc/pipeline/config.py,
and, for a trial that no training arm runs, of hpc/joint/stage4/npe_tune_joint.py.

The BLOCK, a search as the page writes it (_spJson of the builder's frame):
    {"searches": null | [{"name", "campaign", "max_cores"}],
     "search": {<SEARCH_KEYS>, and "campaign", "arm" when searches is null}}

How the pipeline's modules are loaded
    joint_space.apply_overrides changes the module's table CAMPAIGNS in
    place, so each call executes the file into a NEW module object that no
    other call sees, and drops it. Both files are loaded by their paths under
    private names, taken off sys.modules at once: `config` is also the name
    of hpc/dsn/config.py, and hpc/pipeline is never put on sys.path. One lock
    covers a load and what is computed with it (the server's `read` calls run
    in parallel). As in the pipeline, joint_space puts hpc/joint and hpc/dsn
    on sys.path, and npe_tune_joint (loaded only for a campaign that can have
    both terms on) hpc/, its stage4 and stage3 folders; it also imports a
    joint_space of its own, whose table is never used here. No bytecode is
    written; neither torch nor scikit-optimize is imported by it (bundle.read
    does import torch).

Files written: config/search.json and config/pipeline.json of the project,
nothing else. Nothing is submitted, started or copied to the cluster.

Pure ASCII, LF only.
"""

import contextlib
import copy
import hashlib
import importlib.util
import json
import os
import sys
import threading

from sbitool import _sources, bundle, results
from sbitool import project as project_mod
from sbitool.problems import Refusal, problem

SEARCH_SCHEMA = "sbitool_search/1"
SEARCH_FILE = ("config", "search.json")            # passed to Project.path_for
PIPELINE_FILE = ("config", "pipeline.json")
SEARCH_KEYS = ("shape_anchors", "space_overrides", "flow", "n_initial_points", "gp_rounds",
               "trials_per_round")

_TOP_KEYS = ("searches", "search")
_SINGLE = ("campaign", "arm")               # of `search`, only when `searches` is null
_INNER = {"shape_anchors": ("p", "d_theta", "embedding_dim"),
          "flow": ("conditioner_hidden_layers", "num_bins")}
_FILE_KEYS = ("schema", "saved_utc", "block", "pipeline")
_PIPELINE_KEYS = ("base", "base_sha256", "sha256")     # as read_search returns it; the file's
_RECORD_KEYS = _PIPELINE_KEYS + ("block_sha256", "written_utc")     # record holds two more
_REPLACED = ("searches",) + tuple("search." + k for k in _SINGLE + SEARCH_KEYS)
_OVERRIDES = "search.space_overrides"

JOINT_SPACE = "hpc/joint/stage4/joint_space.py"
PIPELINE_CONFIG = "hpc/pipeline/config.py"
TUNER = "hpc/joint/stage4/npe_tune_joint.py"
CONDITION_SPACE = "hpc/dsn/condition_space.py"
E_ANCHOR_DEFAULT = 64                       # E_a without a saved search: the project files' value
DRAWN_BACKBONE = "dsn"                      # the encoder the page's drawing shows
# arch.js's names of the hyper-parameters -> schema.ARCHITECTURE_KEYS'
HP_KEYS = {"d": "depth_exponent", "wm": "width_multiplier", "fam": "block_family",
           "E": "embedding_size", "fus": "head_fusion", "pool": "head_pool_ops", "drop": "dropout",
           "K": "num_transforms", "hf": "hidden_features", "hl": "hidden_layers",
           "bins": "num_bins"}

NAME, NAME_PIPELINE = "Search ranges", "Pipeline configuration"
NAME_BOTH = "Both terms in one trial"
_SWITCHES = ("dsn_on", "rep_on")
REFUSED_WHAT = "The pipeline refuses this configuration."
_FORM_WHAT = "A search holds exactly the keys that it replaces in the pipeline's configuration."
_LOCK = threading.Lock()


class BuilderRefused(Refusal):
    """Anything block 95 refuses (a problems.Refusal)."""


# ------------------------------------------------------------------ the pipeline's modules
def _load(rel):
    """The file `rel` of this repository as a new module object, under a
    private name that sys.modules holds only while the file is executed (a
    dataclass looks its module up there)."""
    name = "_sbitool_builder_" + os.path.basename(rel)[:-len(".py")]
    spec = importlib.util.spec_from_file_location(name, os.path.join(_sources.REPO, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        del sys.modules[name]
    return mod


@contextlib.contextmanager
def _pipeline():
    """(joint_space, config), new, for the duration of the block; the calls
    too must be made inside it: joint_space imports condition_space when its
    functions are called."""
    with _LOCK:
        old = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            yield _load(JOINT_SPACE), _load(PIPELINE_CONFIG)
        finally:
            sys.dont_write_bytecode = old


def _message(exc):
    """The code's message, without the quotes str() puts around a KeyError's."""
    return exc.args[0] if isinstance(exc, KeyError) and exc.args else str(exc)


def _refused(line, key, name=NAME, what=REFUSED_WHAT):
    return problem(name, line, what, key=key)


def _refuse(probs):
    p = probs[0]
    raise BuilderRefused(p["name"], p["line"], p["what"], key=p["key"], problems=probs)


# ------------------------------------------------------------------ the block's checks
def _keys_problems(obj, prefix, keys):
    """The problems of `obj` as an object with exactly `keys`; `prefix` its
    dotted name and a dot, or ""."""
    if not isinstance(obj, dict):
        name = prefix[:-1] or "the search"
        return [_refused("%s: must be an object" % name, prefix[:-1] or None, what=_FORM_WHAT)]
    return [_refused("%s%s: %s" % (prefix, k, word), prefix + str(k), what=_FORM_WHAT)
            for word, ks in (("missing", [k for k in keys if k not in obj]),
                             ("unknown", [k for k in obj if k not in keys])) for k in ks]


def _form_problems(block):
    probs = _keys_problems(block, "", _TOP_KEYS)
    if probs:
        return probs
    s = block["search"]
    probs = _keys_problems(s, "search.", SEARCH_KEYS + (_SINGLE if block["searches"] is None
                                                       else ()))
    for k, inner in _INNER.items():
        if isinstance(s, dict) and k in s:
            probs += _keys_problems(s[k], "search.%s." % k, inner)
    return probs


def _axis_key(overrides, message, refusal):
    """The dotted key of the axis whose override alone is refused with
    `message`; that of the overrides when none is. refusal: overrides -> the
    code's message or None."""
    if isinstance(overrides, dict):
        for axis, v in overrides.items():
            if refusal({axis: v}) == message:
                return "%s.%s" % (_OVERRIDES, axis)
    return _OVERRIDES


def _value_problems(C, block):
    """Each value of the block through the pipeline's own check of its key.
    C._check_value is private to the pipeline's config.py (ruling P16)."""
    kinds, s = dict(C.SCHEMA), block["search"]
    values = [("searches", block["searches"])]
    for k in (_SINGLE if block["searches"] is None else ()) + SEARCH_KEYS:
        values += [("search.%s.%s" % (k, i), s[k][i]) for i in _INNER[k]] if k in _INNER \
            else [("search." + k, s[k])]
    out = []
    for key, v in values:
        line = C._check_value(key, kinds[key], v)
        if line and key == _OVERRIDES:
            out.append(_refused(line, _axis_key(
                v, line, lambda o: C._check_value(key, kinds[key], o))))
        elif line:
            out.append(_refused(line, key))
    return out


def _not_runnable(JS, spec, campaign):
    """Why the tuner cannot run every trial of the campaign over `spec`: the
    message npe_tune_joint.arm_for_config raises for a configuration of that
    space with both terms on (dsn_on = rep_on = 1); None when the space holds
    no such configuration, or when an arm trains it."""
    pins = JS.resolved_pins(campaign, spec)
    if any(1 not in ((pins[a],) if a in pins else spec.range_of(a)) for a in _SWITCHES):
        return None
    point = [1 if a in _SWITCHES else spec.range_of(a)[0] for a in JS.free_axes(campaign)]
    try:
        _load(TUNER).arm_for_config(JS.config_from_point(point, campaign, spec=spec))
    except ValueError as exc:
        return _message(exc)
    return None


def _space_problems(JS, block, searches):
    """The space of the block as the tuner builds it: the first refusal of
    default_joint_space or apply_overrides, else, for the searches [(its name
    as the line gives it, the key of its campaign, the campaign)],
    override_problems of each (it is pure, so one loaded table serves them
    all), then the trials no arm trains."""
    s = block["search"]
    sa, overrides = s["shape_anchors"], s["space_overrides"]
    shape = (sa["p"], sa["embedding_dim"], sa["d_theta"])
    try:
        spec = JS.default_joint_space(*shape)
    except ValueError as exc:
        return [_refused(_message(exc), "search.shape_anchors.d_theta")]

    def refusal(o):
        try:
            JS.apply_overrides(JS.default_joint_space(*shape), copy.deepcopy(o))
        except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
            return _message(exc)
        return None
    try:
        JS.apply_overrides(spec, copy.deepcopy(overrides))
    except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
        return [_refused(_message(exc), _axis_key(overrides, _message(exc), refusal))]
    if not hasattr(JS, "override_problems"):
        return [problem(NAME, "the tuner's own check is not in this copy of the pipeline",
                        "The tuner makes this check itself when it starts.", severity="report")]
    probs = [_refused("%s: %s: %s" % (c, axis, msg), "%s.%s" % (_OVERRIDES, axis))
             for _n, _k, c in searches for axis, msg in JS.override_problems(spec, c)]
    for name, key, c in searches:
        why = _not_runnable(JS, spec, c)
        if why is not None:
            probs.append(_refused("%s: a trial can have both terms on (dsn_on = rep_on = 1)"
                                  % name, key, NAME_BOTH, why))
    return probs


def validate_search(project, ranges):
    """The problems of the block `ranges`, [] when the pipeline would accept
    it; `line` holds the pipeline's own message, word for word.

    In this order: the block's form (nothing further when it is wrong); each
    value by config._check_value; the space by default_joint_space and
    apply_overrides, unless the anchors or the overrides were already
    refused; override_problems of each search's campaign, "<campaign>:
    <axis>: <message>", unless the campaigns were; a search whose space holds
    a trial with both terms on, refused with the trainer's sentence as its
    `what` while no arm trains both. The rules between a list
    of searches and the job sizes need a whole configuration: write_pipeline
    checks them. The training rows are not known here, and the tuner may trim
    the batch sizes with them."""
    probs = _form_problems(ranges)
    if probs:
        return probs
    with _pipeline() as (JS, C):
        probs = _value_problems(C, ranges)
        bad = tuple(p["key"] for p in probs)
        if any(k.startswith(("search.shape_anchors", _OVERRIDES)) for k in bad):
            return probs
        qs = ranges["searches"]
        searches = [] if {"searches", "search.campaign"} & set(bad) else \
            [("search.campaign: " + c, "search.campaign", c)
             for c in [ranges["search"]["campaign"]]] if qs is None else \
            [("searches: " + q["name"], "searches", q["campaign"]) for q in qs]
        return probs + _space_problems(JS, ranges, searches)


# ------------------------------------------------------------------ the model
def _bundle(project):
    """The project's model file, a bundle.Bundle."""
    m = project.describe(list_sources=False)["model"]
    if m["path"] is None:
        raise BuilderRefused("No model", "the project has no model",
                             "Choose the model file on the front page.", key="model")
    try:
        return bundle.read(m["path"])
    except (bundle.BundleError, OSError) as exc:
        raise BuilderRefused("The model file", "the project's model file cannot be read",
                             str(exc), key="model") from exc


def architecture(project):
    """The architecture of the project's model, from its manifest and its
    training files; no network is built.

    {"model": {"name", "sha256"}, "backbone",
     "hp": {d, wm, fam, E, fus, pool, drop, K, hf, hl, bins, M, D, W} under
         arch.js's names (HP_KEYS; hl 0 when the manifest's is null: the
         library's default, as many layers as transforms; M members, D = p
         parameters, W bins of a window), or None when the backbone is not
         DRAWN_BACKBONE,
     "chosen": the configuration of the trial the search chose, one value per
         axis, or None: not in this model file,
     "objective": {"arm", "dsn_on", "rep_on"}, the last two from `chosen`,
         None without it,
     "z_score": {"theta", "x"}, "parameters": the manifest's}"""
    b = _bundle(project)
    man = b.manifest
    a = man["architecture"]
    hp = None
    if a["backbone"] == DRAWN_BACKBONE:
        hp = {k: a[name] for k, name in HP_KEYS.items()}
        hp["hl"] = hp["hl"] or 0
        hp.update(M=man["M"], D=man["p"], W=man["W"])
    search = (b.training() or {}).get("search")
    chosen = None
    if search is not None and search["chosen"] is not None:
        chosen = next(t["config"] for t in search["trials"] if t["trial_id"] == search["chosen"])
    return {"model": {"name": man["name"], "sha256": b.sha256}, "backbone": a["backbone"],
            "hp": hp, "chosen": chosen,
            "objective": {"arm": man["arm"], "dsn_on": (chosen or {}).get("dsn_on"),
                          "rep_on": (chosen or {}).get("rep_on")},
            "z_score": {"theta": a["z_score_theta"], "x": a["z_score_x"]},
            "parameters": man["parameters"]}


# ------------------------------------------------------------------ the space
def _default_shape(project):
    saved = read_search(project)
    if saved is not None:
        return saved["block"]["search"]["shape_anchors"]
    p = _bundle(project).manifest["p"]
    return {"p": p, "embedding_dim": E_ANCHOR_DEFAULT, "d_theta": p}


def space(project, shape=None):
    """The space's defaults for `shape` {"p", "embedding_dim", "d_theta"}, or,
    for None, the shape of config/search.json, else p of the project's model
    with E_a = E_ANCHOR_DEFAULT.

    {"shape", "order": [the axes], "blocks": {block: [axes]}, "ranges": {axis:
    [lo, hi] | [levels]}, "provenance": {axis: str}, "campaigns": {name:
    {"pinned", "free", "note", "runnable", "why"}} (a pin None: the axis's
    lower end; runnable False: a trial can have both terms on, `why` the
    trainer's sentence, else None), "fixed",
    "inactive": INACTIVE_CANONICAL, "source": {relative file: sha256}}, no
    override applied. Refused with the code's own message."""
    if shape is None:
        shape = _default_shape(project)
    probs = _keys_problems(shape, "search.shape_anchors.", _INNER["shape_anchors"])
    if probs:
        _refuse(probs)
    with _pipeline() as (JS, C):
        kinds = dict(C.SCHEMA)
        for k in _INNER["shape_anchors"]:
            key = "search.shape_anchors." + k
            line = C._check_value(key, kinds[key], shape[k])
            if line:
                probs.append(_refused(line, key))
        if probs:
            _refuse(probs)
        try:
            spec = JS.default_joint_space(shape["p"], shape["embedding_dim"], shape["d_theta"])
        except ValueError as exc:
            _refuse([_refused(_message(exc), "search.shape_anchors.d_theta")])
        campaigns = {}
        for n, c in JS.CAMPAIGNS.items():
            why = _not_runnable(JS, spec, n)
            campaigns[n] = dict({k: c.to_dict()[k] for k in ("pinned", "free", "note")},
                                runnable=why is None, why=why)
        return {"shape": dict(shape), "order": list(JS.JOINT_KNOB_ORDER),
                "blocks": {k: list(v) for k, v in JS.BLOCKS.items()},
                "ranges": {a: list(spec.range_of(a)) for a in JS.JOINT_KNOB_ORDER},
                "provenance": dict(JS.RANGE_PROVENANCE),
                "campaigns": campaigns,
                "fixed": dict(spec.fixed), "inactive": dict(JS.INACTIVE_CANONICAL),
                "source": {rel: results.digest_file(os.path.join(_sources.REPO, rel))
                           for rel in (JOINT_SPACE, PIPELINE_CONFIG, CONDITION_SPACE, TUNER)}}


# ------------------------------------------------------------------ config/search.json
def _parse(blob):
    """The JSON value of ASCII bytes; ValueError naming what is wrong. A key
    written twice in an object is refused: the one before would be lost."""
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            ks = [k for k, _v in items]
            raise ValueError("the key %r is written twice"
                             % next(k for k in ks if ks.count(k) > 1))
        return out

    def constant(c):
        raise ValueError("%s is not a JSON number" % c)
    return json.loads(blob.decode("ascii"), object_pairs_hook=pairs, parse_constant=constant)


def _dump(data, indent):
    return (json.dumps(data, indent=indent, ensure_ascii=True, allow_nan=False)
            + "\n").encode("ascii")


def _file_reason(data):
    """Why `data` is not the content of a search.json, or None."""
    if not isinstance(data, dict):
        return "not an object"
    if data.get("schema") != SEARCH_SCHEMA:
        return "schema %r, not %r" % (data.get("schema"), SEARCH_SCHEMA)
    probs = _keys_problems(data, "", _FILE_KEYS)
    if not probs:
        probs = _form_problems(data["block"])
        if data["pipeline"] is not None:
            probs += _keys_problems(data["pipeline"], "pipeline.", _RECORD_KEYS)
    return probs[0]["line"] if probs else None


def _block_digest(block):
    """sha256 hex of the block's canonical JSON (keys sorted, no spaces)."""
    return hashlib.sha256(json.dumps(block, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode("ascii")).hexdigest()


def read_search(project):
    """The project's saved search, or None: {"block", "saved_utc", "pipeline":
    None | {"base", "base_sha256", "sha256"}, "pipeline_current",
    "pipeline_written_utc"}. `pipeline`: the last file write_pipeline wrote,
    and from what; pipeline_current: None when it wrote none, True when
    config/pipeline.json is there and was written from the block now saved,
    else False; pipeline_written_utc: when, or None. The form is checked, not
    the values: validate_search judges those."""
    data = _read_file(project)
    if data is None:
        return None
    out = {k: data[k] for k in ("block", "saved_utc")}
    rec = data["pipeline"]
    out["pipeline"] = rec and {k: rec[k] for k in _PIPELINE_KEYS}
    out["pipeline_current"] = None if rec is None else \
        rec["block_sha256"] == _block_digest(data["block"]) \
        and os.path.isfile(project.path_for(*PIPELINE_FILE))
    out["pipeline_written_utc"] = rec and rec["written_utc"]
    return out


def _read_file(project):
    """The checked content of config/search.json, or None without one."""
    path = project.path_for(*SEARCH_FILE)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            data = _parse(f.read())
        why = _file_reason(data)
    except (OSError, ValueError) as exc:
        why = " ".join(str(exc).split())
    if why:
        raise BuilderRefused(NAME, "%s: %s" % ("/".join(SEARCH_FILE), why),
                             "The saved search cannot be read. Correct the file, or move it away "
                             "and save the search again.", key="search")
    return data


def _write_search(project, block, saved_utc, pipeline):
    data = {"schema": SEARCH_SCHEMA, "saved_utc": saved_utc, "block": block, "pipeline": pipeline}
    results._write_atomic(project.path_for(*SEARCH_FILE, parents=True), _dump(data, 1))


def save_search(project, block):
    """Writes the block to config/search.json and returns read_search's
    answer. Refused, with every problem of validate_search and the file left
    as it was, when one of them is a refusal. What write_pipeline recorded is
    kept: config/pipeline.json is still the file it wrote, of the search
    saved then."""
    probs = validate_search(project, block)
    refused = [p for p in probs if p["severity"] == "refuse"]
    if refused:
        p = refused[0]
        raise BuilderRefused(p["name"], p["line"], p["what"], key=p["key"], problems=probs)
    old = _read_file(project)
    _write_search(project, block, project_mod._now_utc(), old and old["pipeline"])
    return read_search(project)


# ------------------------------------------------------------------ config/pipeline.json
def _is_note(k):
    return k.startswith("_")


def _put(old, new):
    """`new` in the place of `old`, with the notes (keys starting with "_")
    that old's objects hold, in their places; the objects of a list are
    matched by their "name"."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = {k: v if _is_note(k) else _put(v, new[k])
               for k, v in old.items() if _is_note(k) or k in new}
        out.update((k, v) for k, v in new.items() if k not in out)
        return out
    if isinstance(old, list) and isinstance(new, list):
        named = {o["name"]: o for o in old
                 if isinstance(o, dict) and isinstance(o.get("name"), str)}
        return [_put(named.get(n.get("name")), n) if isinstance(n, dict) else n for n in new]
    return copy.deepcopy(new)


def _merged(base, block):
    """The base with the block's keys in the place of its own; with a list of
    searches search.campaign and search.arm go (each search names its own)."""
    out = copy.deepcopy(base)
    out["searches"] = _put(base.get("searches"), block["searches"])
    s = out["search"]
    for k in _SINGLE:
        s.pop(k, None)
    for k, v in block["search"].items():
        s[k] = _put(base["search"].get(k), v)
    if block["searches"] is None:       # the order of the base, where it has the keys
        s = {k: s[k] for k in list(base["search"]) + list(s) if k in s}
    out["search"] = s
    return out


def _at(data, key):
    for k in key.split("."):
        if not isinstance(data, dict) or k not in data:
            return None
        data = data[k]
    return data


def _note_of(base, key):
    """The dotted name of the note that documents `key`: "_<key>" beside it,
    else the nearest note above it in its object, else its object's own; None
    without one."""
    head, _dot, last = key.rpartition(".")
    obj = _at(base, head) if head else base
    if isinstance(obj, dict):
        ks = list(obj)
        above = [k for k in ks[:ks.index(last)] if _is_note(k)] if last in ks else []
        name = "_" + last if "_" + last in obj else above[-1] if above else None
        if name is not None:
            return (head + "." if head else "") + name
    return _note_of(base, head) if head else None


def _read_base(base_path):
    """(absolute path, its bytes, its JSON object) of the base."""
    def no(line, what):
        raise BuilderRefused(NAME_PIPELINE, "Base: " + line, what, key="base_path")
    path = os.path.expanduser(base_path) if isinstance(base_path, str) else ""
    ask = "Give the absolute path of a configuration of the pipeline."
    if not os.path.isabs(path):
        no("not an absolute path", ask)
    if not path.endswith(".json"):
        no("not a .json file", ask)
    if not os.path.isfile(path):
        no("%s does not exist" % path, ask)
    try:
        with open(path, "rb") as f:
            blob = f.read()
        data = _parse(blob)
    except (OSError, ValueError) as exc:
        no("%s cannot be read" % path, " ".join(str(exc).split()))
    if not isinstance(data, dict):
        no("%s is not an object" % path, "A configuration of the pipeline is a JSON object.")
    return os.path.abspath(path), blob, data


def write_pipeline(project, base_path):
    """Writes config/pipeline.json: the configuration at `base_path` with the
    saved search's keys in the place of its own, every other key and every
    note as it is; nothing is filled in or corrected. Returns {"path",
    "changed": [{"key", "old", "new"}] (None where one side has no such key),
    "notes": [{"key", "text"}], the notes that document a changed key: they
    may describe the old value}.

    Refused, nothing written: no saved search, or one validate_search
    refuses; a base that is not an absolute path of an ASCII .json object, is
    a synthetic data set's (ruling P15), or has a problem outside the keys
    replaced; a result that the pipeline's config.validate refuses; a
    config/pipeline.json that is not the one this tool wrote last, unless it
    is itself the base (its other keys are then all kept)."""
    saved = read_search(project)
    if saved is None:
        raise BuilderRefused(NAME_PIPELINE, "no search is saved", "Save the search first: its "
                             "values take the place of the base's.", key="search")
    block = saved["block"]
    probs = [p for p in validate_search(project, block) if p["severity"] == "refuse"]
    if probs:
        _refuse(probs)
    path, blob, base = _read_base(base_path)
    out = project.path_for(*PIPELINE_FILE, parents=True)
    with _pipeline() as (_JS, C):
        if C.is_synthetic(base):
            raise BuilderRefused(NAME_PIPELINE, "Base: a synthetic data set's configuration",
                                 "Its searches have another form. Name the configuration of a "
                                 "recorded data set.", key="base_path")

        # C._strip_docs and _walk are private to the pipeline's config.py, as _check_value (P16)
        def refusals(data):
            return [_refused(line, line.split(":")[0], NAME_PIPELINE)
                    for line in C.validate(C._strip_docs(data))]
        probs = [p for p in refusals(base)
                 if not any(p["key"] == k or p["key"].startswith(k + ".") for k in _REPLACED)]
        if probs:
            _refuse(probs)
        merged = _merged(base, block)
        probs = refusals(merged)
        if probs:
            _refuse(probs)
        a, b = C._strip_docs(base), C._strip_docs(merged)
        keys = [k for k in dict.fromkeys([k for k, _kind in C.SCHEMA] + list(C._walk(a)))
                if k.startswith(_REPLACED)]
    if os.path.exists(out) and not os.path.samefile(out, path) and (
            saved["pipeline"] is None or results.digest_file(out) != saved["pipeline"]["sha256"]):
        raise BuilderRefused(NAME_PIPELINE, "%s was changed since the tool wrote it"
                             % "/".join(PIPELINE_FILE), "Move it, or name it as the base.",
                             key="base_path")
    data = _dump(merged, 2)
    results._write_atomic(out, data)
    _write_search(project, block, saved["saved_utc"],
                  {"base": path, "base_sha256": hashlib.sha256(blob).hexdigest(),
                   "sha256": hashlib.sha256(data).hexdigest(),
                   "block_sha256": _block_digest(block), "written_utc": project_mod._now_utc()})
    changed = [{"key": k, "old": _at(a, k), "new": _at(b, k)} for k in keys
               if _at(a, k) != _at(b, k)]
    notes = dict.fromkeys(_note_of(base, c["key"]) for c in changed)
    return {"path": out, "changed": changed,
            "notes": [{"key": n, "text": _at(base, n)} for n in notes if n is not None]}
