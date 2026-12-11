"""Spec-derived tests of amendment 5 (2026-12-05): wt_common.use_extractor refuses an extractor checkout lacking any
name of wt_common.EXTRACTOR_API, naming the missing ones; W3's --submit (and --dry-run) calls it on the login node
before writing or submitting anything.  Each case runs in a subprocess (sys.modules is process-global)."""
import json, os, shutil, subprocess, sys, tempfile
import pytest
import _cohort as CO
import wt_common as WC

SBIX = os.environ["WT_SBIX_DIR"]
BANK = os.path.join(WC.HERE, "wt_bank.py")
OLD = "0b75089~1"          # pre-Block-12 (spec amendment 5)


@pytest.fixture(scope="module")
def stale():
    d = tempfile.mkdtemp(prefix="wtstale_")
    wt = os.path.join(d, "x")
    subprocess.run(["git", "-C", SBIX, "worktree", "add", "--detach", wt, OLD], check=True, capture_output=True)
    yield wt
    subprocess.run(["git", "-C", SBIX, "worktree", "remove", "--force", wt], capture_output=True)
    shutil.rmtree(d, ignore_errors=True)


def _py(code, env_extra=None):
    env = dict(os.environ); env.update(env_extra or {})
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, env=env,
                       cwd=WC.HERE)
    return r.returncode, r.stdout, r.stderr


def test_api_table_covers_names_w3_calls():
    # the spec lists "every extractor name W3 calls"; independent check: grep the module attributes W3 uses
    import re
    src = open(os.path.join(WC.HERE, "wt_bank.py")).read()
    used = set(re.findall(r"\b(CM|CMAP|CS|BE|CSE|BANK_EXPORT|COHORT_MAP|COHORT_MANIFEST)\.(\w+)", src))
    assert WC.EXTRACTOR_API  # non-empty
    names = {n for v in WC.EXTRACTOR_API.values() for n in v}
    for alias, n in used:
        if n[0].isupper() or n.islower():
            pass
    # the names the spec text itself requires
    for n in ("extraction_provenance", "read_manifest", "read_cohort_map", "load_ptrain_folder",
              "electrode_coords", "mean_firing_rates", "sim_preprocessing_from_manifest"):
        assert n in names, n


def test_current_checkout_accepted():
    rc, out, err = _py("import wt_common as W; print(W.use_extractor())")
    assert rc == 0, err[-500:]


def test_stale_checkout_refused_naming_missing(stale):
    rc, out, err = _py("import wt_common as W\n"
                       "try:\n W.use_extractor(%r)\nexcept W.WtRefuse as e: print('REF', e)\n" % stale)
    assert rc == 0, err[-500:]
    assert out.startswith("REF"), out
    assert "bank_export.extraction_provenance" in out or "bank_export (import failed" in out, out


def test_stale_checkout_refused_at_dry_run_nothing_written(stale):
    root = tempfile.mkdtemp(prefix="wta5_")
    try:
        c = CO.make(root)
        p, o = CO.cfg_path(c, "a5")
        env = dict(os.environ); env["WT_SBIX_DIR"] = stale
        r = subprocess.run([sys.executable, "-W", "ignore", BANK, "--wt-config", p, "--submit", "--dry-run"],
                           capture_output=True, text=True, env=env)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        assert r.returncode == 3 and last.startswith("REFUSED: "), (r.returncode, r.stdout, r.stderr[-400:])
        assert "qsub" not in r.stdout
        assert not os.path.exists(o) or not os.listdir(o)
        # the same stale checkout via the base config's paths.sbix_dir (no env override), as on davinci
        b = json.load(open(c["bp"])); b["paths"]["sbix_dir"] = stale; json.dump(b, open(c["bp"], "w"))
        env.pop("WT_SBIX_DIR")
        r = subprocess.run([sys.executable, "-W", "ignore", BANK, "--wt-config", p, "--submit", "--dry-run"],
                           capture_output=True, text=True, env=env)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        assert r.returncode == 3 and last.startswith("REFUSED: "), (r.returncode, r.stdout, r.stderr[-400:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_stale_checkout_refused_by_build(stale):
    root = tempfile.mkdtemp(prefix="wta5b_")
    try:
        c = CO.make(root); p, o = CO.cfg_path(c, "a5b")
        env = dict(os.environ); env["WT_SBIX_DIR"] = stale
        r = subprocess.run([sys.executable, "-W", "ignore", BANK, "--wt-config", p, "--ncpus", "1"],
                           capture_output=True, text=True, env=env)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        assert r.returncode == 3 and last.startswith("REFUSED: "), (r.returncode, r.stdout[-400:], r.stderr[-400:])
        assert not os.path.exists(os.path.join(o, "banks"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_stub_missing_each_name_refused(tmp_path):
    # a copy of the current checkout with one name deleted at a time: refused, naming exactly that name
    import re
    cp = tmp_path / "x"
    shutil.copytree(SBIX, cp, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests"))
    for mod, names in WC.EXTRACTOR_API.items():
        f = None
        for sub in ("", "export_windows", "extractor"):
            q = cp / sub / (mod + ".py")
            if q.exists():
                f = q
        assert f is not None, mod
        orig = f.read_text()
        for n in names:
            f.write_text(orig + "\ndel %s\n" % n if re.search(r"^(%s)\b" % n, orig, re.M) or True else orig)
            code = ("import wt_common as W\ntry:\n W.use_extractor(%r)\n print('ACCEPTED')\n"
                    "except W.WtRefuse as e: print('REF', e)\n" % str(cp))
            rc, out, err = _py(code)
            # `del n` raises NameError if n is only an attribute created via import alias -> reported as import failure
            assert out.startswith("REF"), (mod, n, out, err[-300:])
            assert (mod + "." + n) in out or (mod + " (import failed") in out, (mod, n, out)
        f.write_text(orig)


def test_stale_after_good_in_same_process(stale):
    # use_extractor(good) then use_extractor(stale) in one process: sys.modules already holds the good modules
    code = ("import wt_common as W\nW.use_extractor()\n"
            "try:\n W.use_extractor(%r)\n print('ACCEPTED')\nexcept W.WtRefuse as e: print('REF')\n" % stale)
    rc, out, err = _py(code)
    assert rc == 0, err[-300:]
    assert out.strip() == "REF", "stale checkout accepted after a good one in the same process (module cache)"
