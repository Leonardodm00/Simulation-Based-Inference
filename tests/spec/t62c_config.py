#!/usr/bin/env python3
"""Independent tests of SPEC block 62c (config.py's two rules; the inputs
check's `search space <name>` row) and of the committed project files
against config.py at a231a68 (extracted to BASE_ROOT).

Run:  PYTHONDONTWRITEBYTECODE=1 python3 tests/spec/t62c_config.py [BASE_ROOT]
"""
import copy
import glob
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE_ROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/base62"
sys.dont_write_bytecode = True
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print("%s  %s  %s" % ("PASS" if ok else "FAIL", name, detail))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


CH = load(os.path.join(REPO, "hpc", "pipeline", "config.py"), "cfg_head")
CB = load(os.path.join(BASE_ROOT, "hpc", "pipeline", "config.py"), "cfg_base")
sys.path.insert(0, os.path.join(REPO, "hpc", "pipeline"))
IC = load(os.path.join(REPO, "hpc", "pipeline", "tools", "inputs_check.py"), "ic_head")


def raw(path):
    with open(path) as fh:
        return json.load(fh)


def stripped(mod, path):
    return mod._strip_docs(raw(path))


def main():
    files = sorted(glob.glob(os.path.join(REPO, "hpc", "pipeline", "projects", "*", "*.json")))
    # ---- every committed project file validates as before ---------------
    same = []
    for f in files:
        d = raw(f)
        ph = CH.validate(CH._strip_docs(copy.deepcopy(d)))
        pb = CB.validate(CB._strip_docs(copy.deepcopy(d)))
        same.append((os.path.relpath(f, REPO), ph == pb, len(ph)))
    record("62c committed project files: validate's problems == a231a68's",
           all(s for _, s, _ in same), "; ".join("%s %s (%d problems)" % (n, "same" if s else "DIFF", k)
                                                 for n, s, k in same))
    giulia = CH._strip_docs(raw(os.path.join(REPO, "hpc/pipeline/projects/giulia/giulia.json")))
    assert CH.validate(giulia) == [], CH.validate(giulia)

    def val(mod, ov=None, nb=None):
        d = copy.deepcopy(giulia)
        if ov is not None:
            d["search"]["space_overrides"] = ov
        if nb is not None:
            d["search"]["flow"]["num_bins"] = nb
        return mod.validate(d)

    # ---- space_overrides --------------------------------------------------
    record("62c validate accepts {'block_family': [0]}", val(CH, {"block_family": [0]}) == [])
    record("62c validate accepts {'margin': [0.3, 0.3]}", val(CH, {"margin": [0.3, 0.3]}) == [])
    p = val(CH, {"margin": []})
    record("62c validate refuses {'margin': []}", bool(p) and "space_overrides" in p[0], str(p)[:160])
    record("62c validate accepts one numeric value {'margin': [0.3]} (left to apply_overrides, "
           "per the gate note)", val(CH, {"margin": [0.3]}) == [])
    # ---- num_bins -----------------------------------------------------------
    for nb in (12, 8, 1, 0, 10.0, True, "10"):
        p = val(CH, nb=nb)
        ok = bool(p) and "search.flow.num_bins" in p[0] and "10" in p[0]
        record("62c validate refuses num_bins %r naming the key and 10" % (nb,), ok, str(p)[:140])
    record("62c validate accepts num_bins 10", val(CH, nb=10) == [])
    record("62c FLOW_NUM_BINS == default_joint_space(...).fixed['num_bins']",
           _space_num_bins() == CH.FLOW_NUM_BINS, "%r vs %r" % (_space_num_bins(), CH.FLOW_NUM_BINS))
    # config.py imports the standard library only
    p = subprocess.run([sys.executable, "-c",
                        "import sys; sys.dont_write_bytecode=True; sys.path.insert(0,%r); "
                        "import config; mods=set(sys.modules); "
                        "print(sorted(m for m in mods if m.split('.')[0] in "
                        "('numpy','torch','skopt','joint_space','scipy')))"
                        % os.path.join(REPO, "hpc", "pipeline")], capture_output=True, text=True)
    record("62c config.py imports no third-party module", p.stdout.strip() == "[]", p.stdout.strip())

    # ---- counter-example search: valid at a231a68, refused now ---------------
    cand = {
        "num_bins 8": dict(nb=8), "num_bins 12": dict(nb=12),
        "two-value overrides": dict(ov={"margin": [0.3, 0.6]}),
        "levels": dict(ov={"loss_type": ["joint", "joint_sep"], "mining_strategy": ["hard", "easy_positive"]}),
        "draws below 4 d": dict(ov={"n_posterior_draws": [30, 300]}),
        "unknown axis": dict(ov={"no_such_axis": [0, 1]}),
        "hold [v,v]": dict(ov={"dropout": [0.1, 0.1]}),
    }
    for name, kw in cand.items():
        b, h = val(CB, **kw), val(CH, **kw)
        print("INFO  validate %-20s a231a68: %-8s HEAD: %s" % (name, "ok" if not b else "refused",
                                                             "ok" if not h else "refused: " + h[0][:90]))

    # ---- the inputs check's row per search -------------------------------
    def row(d, name=None, camp=None, path_override=None):
        buf = io.StringIO()
        F = IC.Findings(out=buf)
        old = IC.joint_space_path
        if path_override is not None:
            IC.joint_space_path = lambda: path_override
        try:
            for n, c in IC.search_spaces(d):
                IC.check_search_space(F, d, n, c)
        finally:
            IC.joint_space_path = old
        return F.rows

    r = row(giulia)
    record("62c inputs check: committed giulia -> one OK row 'search space S-A1'",
           len(r) == 1 and r[0]["status"] == "OK" and r[0]["check"] == "search space S-A1"
           and "free axes" in r[0]["text"], str(r)[:200])
    linddup = CH._strip_docs(raw(os.path.join(REPO, "hpc/pipeline/projects/linddup/linddup.json")))
    r = row(linddup)
    record("62c inputs check: linddup -> rows A1, A2, A5 all OK",
           [x["check"] for x in r] == ["search space A1", "search space A2", "search space A5"]
           and all(x["status"] == "OK" for x in r), "; ".join("%s %s %s" % (x["status"], x["check"], x["text"]) for x in r))
    # free-axis count against an independent count: 24 axes minus the pins (head_pool_ops freed)
    d = copy.deepcopy(linddup)
    d["search"]["space_overrides"]["margin"] = [0.3, 0.6]
    r = row(d)
    st = dict((x["check"], (x["status"], x["text"])) for x in r)
    record("62c inputs check: margin [0.3,0.6] -> FAIL on A2 (S-A2-only) naming margin, OK on A1 and A5",
           st["search space A2"][0] == "FAIL" and "margin" in st["search space A2"][1]
           and st["search space A1"][0] == "OK" and st["search space A5"][0] == "OK",
           st["search space A2"][1][:160])
    d = copy.deepcopy(linddup)
    d["search"]["space_overrides"]["n_posterior_draws"] = [20, 300]
    d["search"]["space_overrides"]["margin"] = [0.3, 0.6]
    r = row(d)
    st = dict((x["check"], (x["status"], x["text"])) for x in r)
    record("62c inputs check: draws [20,300] at d_theta 14 -> FAIL on A5 naming n_posterior_draws",
           st["search space A5"][0] == "FAIL" and "n_posterior_draws" in st["search space A5"][1],
           st["search space A5"][1][:160])
    d = copy.deepcopy(giulia)
    d["search"]["space_overrides"] = {"no_such_axis": [0, 1]}
    r = row(d)
    record("62c inputs check: override naming no axis -> FAIL with apply_overrides' message",
           r[0]["status"] == "FAIL" and "no_such_axis" in r[0]["text"], r[0]["text"][:160])
    d = copy.deepcopy(giulia)
    d["search"]["space_overrides"] = {"margin": [0.3]}
    r = row(d)
    record("62c inputs check: numeric one value [0.3] -> FAIL ('a numeric override is [lo, hi]')",
           r[0]["status"] == "FAIL" and "[lo, hi]" in r[0]["text"], r[0]["text"][:160])
    tmpd = tempfile.mkdtemp()
    bad = os.path.join(tmpd, "joint_space.py")
    with open(bad, "w") as fh:
        fh.write("def broken(:\n")
    for label, pth in (("syntax error", bad), ("absent", os.path.join(tmpd, "nope.py"))):
        r = row(giulia, path_override=pth)
        record("62c inputs check: joint_space unloadable (%s) -> WARN 'not checked here'" % label,
               len(r) == 1 and r[0]["status"] == "WARN" and "not checked here" in r[0]["text"],
               r[0]["text"][:140])
    shutil.rmtree(tmpd)
    # fresh import per search: the tool's own modules and CAMPAIGNS are untouched
    record("62c inputs check leaves no 'inputs_check_joint_space' in sys.modules",
           "inputs_check_joint_space" not in sys.modules)

    nfail = sum(1 for _, ok, _ in RESULTS if not ok)
    print("SUMMARY t62c: %d checks, %d failed" % (len(RESULTS), nfail))
    return 1 if nfail else 0


def _space_num_bins():
    sys.path.insert(0, os.path.join(REPO, "hpc", "joint", "stage4"))
    import joint_space as JS
    return JS.default_joint_space(10, 64, 10).fixed["num_bins"]


if __name__ == "__main__":
    sys.exit(main())
