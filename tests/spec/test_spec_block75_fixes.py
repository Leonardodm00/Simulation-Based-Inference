"""Spec tests for block 75 (the fixes after the check of 2026-12-01_0052),
written from its SPEC entry. F1 is tested in test_spec_block49_65_session.py
(it needs the bundle fixture); S5 in test_spec_block73_74_engine.py.

Oracles:
- F2: list_recordings never lists a path whose base name is
  cache.STORE_DIR == "sbitool_cache", for both adapters; default_root uses it.
- F3: test_smoke_tool_web._heavy wraps in flock only with SBITOOL_TEST_LOCK
  set and SBITOOL_TEST_LOCK_HELD unset.
- F4: hpc/pipeline/README.md's T3 pass line is "6 of 6 checks pass" and the
  schema suite prints that line (run here).
- F7: sbitool/requirements.txt names every third-party top-level module
  imported in sbitool/ (by its distribution name), one per line, unpinned,
  each with a "tested with" version equal to the installed one.

Run: SBIX_CLONE=<sbix> python3 -m pytest -q tests/spec/test_spec_block75_fixes.py
"""

import ast
import importlib
import importlib.metadata as md
import os
import re
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)
os.environ.setdefault("SBIX_CLONE", "/home/claude/sbix")


# ------------------------------------------------------------------ F2

def test_store_dir_constant_and_default_root():
    from sbitool import cache
    assert cache.STORE_DIR == "sbitool_cache"
    assert cache.default_root("/a/b", "w1") == os.path.join("/a/b", "sbitool_cache", "w1")


def test_listing_skips_store_spikeinterface(tmp_path):
    pytest.importorskip("spikeinterface")
    from spikeinterface.core import NumpyRecording
    from sbitool.recordings import listing
    rec = NumpyRecording([np.zeros((100, 2), dtype=np.float32)], sampling_frequency=1000.0)
    rec.save(folder=str(tmp_path / "well1"), n_jobs=1, progress_bar=False, verbose=False)
    st = tmp_path / "sbitool_cache" / "well1"
    st.mkdir(parents=True)
    (st / "spikes-0123456789abcdef.json").write_text("{}")
    got = [e["name"] for e in listing.list_recordings(str(tmp_path), "spikeinterface",
                                                      pattern="*", reader="binaryfolder")]
    assert got == ["well1"], got


def test_listing_skips_store_ptrain(tmp_path):
    import _tool_util as U
    from sbitool.recordings import listing
    U.write_ptrain(str(tmp_path / "well1"), {0: [1, 5], 1: [2]}, 50)
    U.write_ptrain(str(tmp_path / "sbitool_cache"), {0: [1, 5]}, 50)   # looks like a recording
    got = [e["name"] for e in listing.list_recordings(str(tmp_path), "ptrain")]
    assert got == ["well1"], got


# ------------------------------------------------------------------ F3

def test_heavy_lock_only_by_environment(monkeypatch):
    import shutil
    sys.path.insert(0, os.path.join(REPO, "sbitool", "tests"))
    import test_smoke_tool_web as W
    monkeypatch.delenv("SBITOOL_TEST_LOCK", raising=False)
    monkeypatch.delenv("SBITOOL_TEST_LOCK_HELD", raising=False)
    assert W._heavy(["node", "x"]) == ["node", "x"]
    monkeypatch.setenv("SBITOOL_TEST_LOCK", "/tmp/some.lock")
    if shutil.which("flock"):
        assert W._heavy(["node", "x"]) == ["flock", "/tmp/some.lock", "node", "x"]
    monkeypatch.setenv("SBITOOL_TEST_LOCK_HELD", "1")
    assert W._heavy(["node", "x"]) == ["node", "x"]
    src = open(os.path.join(REPO, "sbitool", "tests", "test_smoke_tool_web.py")).read()
    src += open(os.path.join(REPO, "sbitool", "tests", "test_smoke_tool_draw.py")).read()
    assert "/tmp/heavy.lock" not in src


# ------------------------------------------------------------------ F4

def test_readme_t3_pass_line_and_schema_suite():
    txt = open(os.path.join(REPO, "hpc", "pipeline", "README.md")).read()
    line = [l for l in txt.splitlines() if l.startswith("# T3. the cluster-side check of the tool")]
    assert line and '"6 of 6 checks pass"' in line[0], line
    r = subprocess.run([sys.executable, os.path.join(REPO, "sbitool", "tests",
                                                     "test_smoke_tool_schema.py")],
                       capture_output=True, text=True, timeout=300, cwd=REPO)
    last = [l for l in r.stdout.splitlines() if l.strip()][-1]
    assert re.match(r"6 of 6 checks pass", last), last


# ------------------------------------------------------------------ F7

DIST = {"yaml": "PyYAML", "flask": "Flask", "werkzeug": "Werkzeug", "sklearn": "scikit-learn",
        "skopt": "scikit-optimize"}


def _third_party_imports():
    root = os.path.join(REPO, "sbitool")
    mods = set()
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ("tests", "__pycache__", "web")]
        for f in fn:
            if not f.endswith(".py"):
                continue
            tree = ast.parse(open(os.path.join(dp, f)).read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        mods.add(a.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    mods.add(node.module.split(".")[0])
    std = set(sys.stdlib_module_names)
    local = {"sbitool", "hpc", "cohort_config", "export_windows", "extractor"}
    return sorted(m for m in mods if m not in std and m not in local and not m.startswith("_"))


def test_requirements_cover_imports():
    lines = [l.strip() for l in open(os.path.join(REPO, "sbitool", "requirements.txt"))
             if l.strip() and not l.strip().startswith("#")]
    names = {}
    for l in lines:
        name, _, comment = l.partition("#")
        name = name.strip()
        assert re.fullmatch(r"[A-Za-z0-9_.\-]+", name), "pinned or malformed: %r" % l
        m = re.search(r"tested with (\S+)", comment)
        assert m, "no 'tested with' comment: %r" % l
        names[name.lower()] = m.group(1)
    missing = []
    for mod in _third_party_imports():
        dist = DIST.get(mod, mod)
        try:
            md.version(dist)
        except md.PackageNotFoundError:
            # a module of a local checkout (the extractor's), not a distribution
            continue
        if dist.lower() not in names:
            missing.append((mod, dist))
    assert not missing, "imported, not in requirements.txt: %s" % missing
    for name, ver in names.items():
        assert md.version(name) == ver, (name, md.version(name), ver)
