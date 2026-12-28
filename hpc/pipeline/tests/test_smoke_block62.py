#!/usr/bin/env python3
"""Smoke test for block 62c of specs/SPEC.md (D-216): the configuration's
`search.space_overrides` (a list of one value is a hold; an empty list is
refused) and `search.flow.num_bins` (only FLOW_NUM_BINS = 10, the value the
joint space holds fixed).

The configuration's other half of block 62c, the inputs check's row `search
space <name>`, is tested in test_smoke_inputs_check.py (test_search_space,
test_search_space_real).

Checks (specs/SPEC.md block 62, 62c "Test oracles")
    test_known_answer   validate accepts {"block_family": [0]} and {"margin":
                        [0.3, 0.3]}, refuses {"margin": []} naming the key and
                        the axis; refuses num_bins 12 (and 10.0, true, 8)
                        naming search.flow.num_bins and 10; accepts 10
    test_reference      every committed project file under
                        hpc/pipeline/projects/ gives exactly the problems list
                        of config.py at the contract commit ecb8c3d (loaded
                        from `git show` as a module; SPEC names a231a68, whose
                        config.py is the same blob: asserted), and the same
                        loaded data
    test_convergence    skipped (not a discretisation)
    test_invariants     a differential against ecb8c3d's config.py on the
                        committed files' variants: every override of two or
                        more values (ranges, levels, lo > hi, bad names, not
                        an object) gives the same problems list; a value
                        that is no list of numbers or strings is refused by
                        both with one problem, reworded (it names the hold);
                        the two only differ otherwise where block 62c says: a
                        one-value list (accepted now, refused before), an
                        empty list (refused by both, the message now names
                        the hold), num_bins other than 10 (refused now)
    test_contract       FLOW_NUM_BINS = joint_space.default_joint_space(p, E,
                        d_theta).fixed["num_bins"] for d_theta in {10, 26, 40,
                        90}; config.py imports the standard library only; the
                        four files of block 62c are ASCII with LF line ends;
                        config.py and tools/inputs_check.py parse at Python
                        3.6's grammar
    test_downstream     what reads space_overrides downstream of validate: the
                        search's identity (stages/search.py config_identity)
                        and the tuner's command line (stages/common.py
                        tuner_common_args) carry the list as the file gives
                        it; a two-value list's --space-overrides argument is
                        byte-identical to the JSON of the committed
                        configuration; a one-value list there reaches the
                        tuner's joint_space as a pin (default_joint_space on
                        the argument's JSON: the axis leaves every campaign's
                        free axes and holds the value)
    test_determinism    validate twice on one dict: the same list, the dict
                        unchanged
    test_edge_cases     the space_overrides kind on its own: a hold of a
                        string (["triplet"]), [v, v], three levels; [],
                        [None], a non-list, a bad axis name, lo > hi (both
                        versions), each with its message

Run
    python3 hpc/pipeline/tests/test_smoke_block62.py [check ...]
        About 1 s. Needs git (the contract commit ecb8c3d in this checkout:
        test_reference and test_invariants SKIP without it) and numpy (the
        joint space, test_contract and test_downstream).

Pure ASCII, LF only.
"""

import ast
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
import types
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_PIPE = os.path.abspath(os.path.join(_HERE, ".."))
_REPO = os.path.abspath(os.path.join(_PIPE, "..", ".."))
if _PIPE not in sys.path:
    sys.path.insert(0, _PIPE)

import config as C      # noqa: E402

CONTRACT = "ecb8c3d"          # the contract commit of block 62
SPEC_BASE = "a231a68"         # the commit SPEC's oracle names (its config.py: the same blob)
PROJECTS = os.path.join(_PIPE, "projects")
JOINT_SPACE = os.path.join(_REPO, "hpc", "joint", "stage4", "joint_space.py")
OWN_FILES = ("hpc/pipeline/config.py", "hpc/pipeline/tools/inputs_check.py",
             "hpc/pipeline/tests/test_smoke_inputs_check.py", "hpc/pipeline/tests/test_smoke_block62.py")
_STDLIB = frozenset(("hashlib", "json", "os", "re"))       # config.py's imports at the contract commit


# ---------------------------------------------------------------- helpers ---

def _git(*args):
    return subprocess.run(["git", "-C", _REPO] + list(args), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)


_OLD = {}


def old_config():
    """config.py at the contract commit, loaded as a module from `git show`."""
    if "mod" in _OLD:
        return _OLD["mod"]
    r = _git("show", "%s:hpc/pipeline/config.py" % CONTRACT)
    if r.returncode != 0:
        raise unittest.SkipTest("git show %s:hpc/pipeline/config.py failed (no git, or the commit "
                                "is not in this checkout): %s" % (CONTRACT, r.stderr.strip()[:300]))
    blobs = [_git("rev-parse", "%s:hpc/pipeline/config.py" % c).stdout.strip() for c in (CONTRACT,
                                                                                         SPEC_BASE)]
    assert blobs[0] and blobs[0] == blobs[1], ("config.py differs between %s and %s: %r"
                                               % (CONTRACT, SPEC_BASE, blobs))
    mod = types.ModuleType("config_at_%s" % CONTRACT)
    exec(compile(r.stdout, "config.py@%s" % CONTRACT, "exec"), mod.__dict__)
    _OLD["mod"] = mod
    return mod


def committed_projects():
    """The committed project JSON files (git ls-files), else the folder's."""
    r = _git("ls-files", "hpc/pipeline/projects/*.json")
    if r.returncode == 0 and r.stdout.strip():
        return [os.path.join(_REPO, p) for p in r.stdout.split()]
    return sorted(os.path.join(dp, n) for dp, _d, fns in os.walk(PROJECTS) for n in fns
                  if n.endswith(".json"))


def stripped(path):
    with open(path, "rb") as fh:
        return C._strip_docs(json.loads(fh.read().decode("ascii")))


def recorded():
    """The committed recorded configuration with a single search (giulia)."""
    return stripped(os.path.join(PROJECTS, "giulia", "giulia.json"))


def with_overrides(data, ov):
    d = copy.deepcopy(data)
    d["search"]["space_overrides"] = ov
    return d


def with_bins(data, v):
    d = copy.deepcopy(data)
    d["search"]["flow"]["num_bins"] = v
    return d


def load_joint_space():
    """joint_space from its file, a new module object, no bytecode written."""
    name = "block62_joint_space"
    spec = importlib.util.spec_from_file_location(name, JOINT_SPACE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                 # a dataclass looks its module up by name
    old = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = old
        sys.modules.pop(name, None)
    return mod


# ----------------------------------------------------------------- checks ---

def test_known_answer():
    base = recorded()
    assert C.validate(base) == [], C.validate(base)
    for ov in ({"block_family": [0]}, {"margin": [0.3, 0.3]},
               {"block_family": [0], "margin": [0.3, 0.3], "head_pool_ops": [0, 1]}):
        assert C.validate(with_overrides(base, ov)) == [], (ov, C.validate(with_overrides(base, ov)))
    probs = C.validate(with_overrides(base, {"margin": []}))
    assert len(probs) == 1 and probs[0].startswith("search.space_overrides: margin must be a "
                                                   "non-empty list"), probs
    assert C.FLOW_NUM_BINS == 10
    assert C.validate(with_bins(base, 10)) == []
    for v in (12, 8, 10.0, True, "10", None):
        probs = C.validate(with_bins(base, v))
        assert len(probs) == 1 and probs[0].startswith("search.flow.num_bins: must be 10, the value "
                                                       "the joint space holds fixed"), (v, probs)
        assert "D-038 F-a" in probs[0] and probs[0].endswith("got %r" % (v,)), probs
    # the synthetic kind shares the key (SCHEMA_SYNTHETIC is SCHEMA's search.* keys)
    syn = stripped(os.path.join(PROJECTS, "synth", "synth.json"))
    assert C.validate(syn) == [] and C.validate(with_bins(syn, 12))[0].startswith(
        "search.flow.num_bins: must be 10"), C.validate(with_bins(syn, 12))


def test_reference():
    old = old_config()
    files = committed_projects()
    assert len(files) >= 4, files          # giulia, linddup, synth, synth_eval at the contract commit
    for path in files:
        with open(path, "rb") as fh:
            raw = json.loads(fh.read().decode("ascii"))
        new_p = C.validate(C._strip_docs(raw)) if isinstance(raw, dict) else None
        old_p = old.validate(old._strip_docs(raw)) if isinstance(raw, dict) else None
        assert new_p == old_p, (path, new_p, old_p)
        if new_p == []:
            a = C.load_config(path, synthetic_ok=True)
            b = old.load_config(path, synthetic_ok=True)
            assert (a.data, a.sha256, a.path) == (b.data, b.sha256, b.path), path


def test_convergence():
    raise unittest.SkipTest("not a discretisation")


# variants of the space_overrides value on which the two versions must agree exactly
SAME = ({"depth_exponent": [3, 5]}, {"margin": [0.3, 0.6]}, {"block_family": [0, 1]},
        {"loss_type": ["triplet", "joint", "joint_sep"]}, {"batch_size_npe": [16, 32, 64]},
        {"margin": [0.6, 0.3]}, {"Margin": [0.3, 0.6]}, {"no_such_axis": [0, 1]}, [], "x", None, {},
        {"head_pool_ops": [0, 1], "embedding_size": [16, 64]})
# values that are no list of numbers or strings: refused by both, one problem of the key, the
# message reworded (it names the one-value hold)
REWORDED = ({"margin": "0.3"}, {"margin": [0.3, None]}, {"margin": [True, 1]},
            {"margin": [float("nan"), 1.0]}, {"margin": 0.3})


def test_invariants():
    old = old_config()
    bases = [stripped(p) for p in committed_projects()]
    bases = [b for b in bases if C.validate(b) == []]
    assert len(bases) == 3, len(bases)          # giulia, linddup, synth
    for base in bases:
        for ov in SAME:
            d = with_overrides(base, ov)
            assert C.validate(d) == old.validate(d), (ov, C.validate(d), old.validate(d))
        for ov in REWORDED:
            d = with_overrides(base, ov)
            a, b = C.validate(d), old.validate(d)
            assert a == ["search.space_overrides: margin must be a non-empty list of values ([lo, "
                         "hi], [levels], or one value to hold the axis), got %r" % (ov["margin"],)], a
            assert b == ["search.space_overrides: margin must be a list of at least two values, got "
                         "%r" % (ov["margin"],)], b
        for v in (10, 1, 0, -3, 2.5):           # num_bins: the same where 10 or not an int >= 1
            d = with_bins(base, v)
            if v == 10:
                assert C.validate(d) == old.validate(d) == []
            elif old.validate(d):
                assert len(C.validate(d)) == 1 and len(old.validate(d)) == 1
        # where they differ, exactly as block 62c says
        for ov in ({"block_family": [0]}, {"margin": [0.3]}, {"loss_type": ["triplet"]}):
            d = with_overrides(base, ov)
            assert C.validate(d) == [] and old.validate(d) == [
                "search.space_overrides: %s must be a list of at least two values, got %r"
                % (list(ov)[0], list(ov.values())[0])], (ov, old.validate(d))
        d = with_overrides(base, {"margin": []})
        assert old.validate(d) and C.validate(d) == [
            "search.space_overrides: margin must be a non-empty list of values ([lo, hi], [levels], "
            "or one value to hold the axis), got []"], C.validate(d)
        for v in (8, 12, 64):
            d = with_bins(base, v)
            assert old.validate(d) == [] and len(C.validate(d)) == 1, (v, C.validate(d))


def test_contract():
    JS = load_joint_space()
    for p, e, d_theta in ((10, 64, 10), (26, 64, 26), (40, 32, 40), (90, 8, 90)):
        fixed = JS.default_joint_space(p, e, d_theta).fixed
        assert fixed["num_bins"] == C.FLOW_NUM_BINS, (d_theta, fixed)
    # config.py: the standard library only, Python 3.6's grammar
    for rel in ("hpc/pipeline/config.py", "hpc/pipeline/tools/inputs_check.py"):
        with open(os.path.join(_REPO, rel), "rb") as fh:
            src = fh.read().decode("ascii")
        tree = ast.parse(src, filename=rel, feature_version=(3, 6))
        if rel.endswith("config.py"):
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom):
                    names.add((node.module or "").split(".")[0])
            assert names <= _STDLIB, sorted(names - _STDLIB)
    for rel in OWN_FILES:
        with open(os.path.join(_REPO, rel), "rb") as fh:
            blob = fh.read()
        blob.decode("ascii")
        assert b"\r" not in blob, "%s: a CR byte" % rel


def test_downstream():
    from stages import common as CM, search as SS      # noqa: E402 -- the sequencer's stages
    ident = {"n_train": 1000, "split_hash": "0" * 16, "contract_digest": "1" * 16}
    base = recorded()
    tmp = tempfile.mkdtemp(prefix="block62_")
    try:
        def cfg_of(ov):
            d = with_overrides(base, ov)
            path = os.path.join(tmp, "giulia.json")
            with open(path, "w") as fh:
                json.dump(d, fh)
            return C.load_config(path)

        def arg(cfg):
            a = CM.tuner_common_args(cfg, ident)
            return a[a.index("--space-overrides") + 1]

        committed = base["search"]["space_overrides"]
        cfg = cfg_of(committed)
        assert arg(cfg) == json.dumps(committed, sort_keys=True, separators=(",", ":")), arg(cfg)
        assert arg(cfg) == '{"depth_exponent":[3,5],"embedding_size":[16,128],"head_pool_ops":[0,1]}'
        assert SS.config_identity(cfg)["space_overrides"] == committed
        held = dict(committed, block_family=[0], margin=[0.3, 0.3])
        cfg = cfg_of(held)
        assert SS.config_identity(cfg)["space_overrides"] == held
        text = arg(cfg)
        assert json.loads(text) == held, text
        JS = load_joint_space()                 # the tuner's reading: default_joint_space on it
        spec = JS.default_joint_space(23, 64, 23, overrides=json.loads(text))
        assert spec.block_family == (0,) and tuple(spec.margin) == (0.3, 0.3), (spec.block_family,
                                                                                spec.margin)
        for name in JS.CAMPAIGNS:
            c = JS.campaign(name)
            assert "block_family" not in c.free() and c.pinned["block_family"] == 0, name
            assert "margin" not in c.free(), name
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_determinism():
    for d in (recorded(), with_overrides(recorded(), {"margin": []}), with_bins(recorded(), 12)):
        before = json.dumps(d, sort_keys=True)
        a, b = C.validate(d), C.validate(d)
        assert a == b and json.dumps(d, sort_keys=True) == before, (a, b)


def test_edge_cases():
    k = "search.space_overrides"
    ok = ({"loss_type": ["triplet"]}, {"margin": [0.3, 0.3]}, {"block_family": [0]},
          {"loss_type": ["triplet", "joint", "joint_sep"]}, {})
    for ov in ok:
        assert C._check_value(k, "space_overrides", ov) is None, ov
    bad = (({"margin": []}, "margin must be a non-empty list of values"),
           ({"margin": [None]}, "margin must be a non-empty list of values"),
           ({"margin": 0.3}, "margin must be a non-empty list of values"),
           ({"Margin": [0.3]}, "axis name 'Margin' is not [a-z0-9_]+"),
           ({"margin": [0.6, 0.3]}, "margin: lo > hi in [0.6, 0.3]"),
           ([], "must be an object axis -> [lo, hi] or [levels]"))
    for ov, text in bad:
        p = C._check_value(k, "space_overrides", ov)
        assert p is not None and p.startswith(k + ": ") and text in p, (ov, p)


CHECKS = [("test_known_answer", test_known_answer), ("test_reference", test_reference),
          ("test_convergence", test_convergence), ("test_invariants", test_invariants),
          ("test_contract", test_contract), ("test_downstream", test_downstream),
          ("test_determinism", test_determinism), ("test_edge_cases", test_edge_cases)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    for name, fn in CHECKS:
        if only and name not in only:
            continue
        t1 = time.time()
        try:
            fn()
            rows.append((name, "PASS", "", time.time() - t1))
        except unittest.SkipTest as exc:
            rows.append((name, "SKIP", str(exc), time.time() - t1))
        except AssertionError as exc:
            bad += 1
            rows.append((name, "FAIL", str(exc)[:2500], time.time() - t1))
        except Exception:
            bad += 1
            rows.append((name, "ERROR", traceback.format_exc()[-2500:], time.time() - t1))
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
