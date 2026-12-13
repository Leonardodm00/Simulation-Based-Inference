"""Tester's spec tests for the orchestrator's parts of
specs/LINDDUP_FIRST_LOOK.md sec. 7: the hier helpers of look_common
(hier_nodes, _check_hier through load, hier_of, hier_paths,
hier_terms_paths, node_label), the `hier` block of the shipped
look_config.json (sec. 7.3's table) and the launcher `submit_look.py --hier`
(dry run, refusals, a submission under a fake qsub), including the boundary
launcher -> L4 / L5: the command lines the dry run prints are executed as
printed and give the files of the chain.

Run: REC_FIXTURE=<dir> python3 -m pytest -q hpc/pipeline/tests/spec/test_spec_blockL0_hier_launcher.py

Pure ASCII, LF only.
"""

import itertools
import json
import os
import re
import shlex
import stat
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _hier_chain as H  # noqa: E402
import _hier_reference as R  # noqa: E402
import look_common as LC  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def _clean():
    yield
    H.cleanup()


# ------------------------------------------------------------ hier_nodes

def _rand_ids(rng, n):
    """Nested synthetic ids: donor -> well -> subregion; cls by donor."""
    donor = rng.integers(0, 4, n)
    well = donor * 10 + rng.integers(0, 3, n)
    sub = rng.integers(0, 3, n)
    cls = donor % 2
    return {"cls": cls, "donor": donor, "well": well, "subregion": sub,
            "batch": np.zeros(n, dtype=np.int64), "rep_group": cls * 7 - 1,
            "window_idx": np.arange(n)}


def test_hier_nodes_against_hand_enumeration():
    rng = np.random.default_rng(1)
    levels = [{"name": "region", "by": ["well", "subregion"]}, {"name": "well", "by": ["well"]},
              {"name": "donor", "by": ["donor"]}, {"name": "cond", "by": ["rep_group"]}]
    for trial in range(20):
        n = int(rng.integers(1, 40))
        ids = _rand_ids(rng, n)
        got = LC.hier_nodes(ids, levels)
        win = dict(ids, rows=np.arange(n))
        want = R.enumerate_levels(win, levels)
        assert len(got) == len(want)
        for a, b in zip(got, want):
            assert a["name"] == b["name"] and list(a["by"]) == b["by"]
            assert [tuple(k) for k in a["keys"]] == b["keys"]
            assert list(a["labels"]) == b["labels"]
            assert np.asarray(a["node"]).tolist() == b["node_of"]
            assert np.asarray(a["parent"]).tolist() == b["parent"]
            assert np.asarray(a["cls"]).tolist() == b["cls"]
            assert np.asarray(a["node"]).dtype == np.int64


def test_hier_nodes_refusals_and_empty():
    rng = np.random.default_rng(2)
    ids = _rand_ids(rng, 30)
    # not nested: well above donor's coarser partition reversed
    with pytest.raises(ValueError):
        LC.hier_nodes(ids, [{"name": "a", "by": ["donor"]}, {"name": "b", "by": ["well"]}])
    # a node of two classes: batch is constant over the two classes
    with pytest.raises(ValueError):
        LC.hier_nodes(ids, [{"name": "a", "by": ["batch"]}])
    # subregion alone spans donors (and classes): refused
    with pytest.raises(ValueError):
        LC.hier_nodes(ids, [{"name": "s", "by": ["subregion"]}, {"name": "d", "by": ["donor"]}])
    empty = dict((k, np.zeros(0, dtype=np.int64)) for k in ids)
    out = LC.hier_nodes(empty, [{"name": "w", "by": ["well"]}, {"name": "d", "by": ["donor"]}])
    assert [len(x["keys"]) for x in out] == [0, 0]


def test_node_label_and_paths():
    assert LC.node_label(("well", "subregion"), (3, 1)) == "well=3;subregion=1"
    assert LC.node_label(("rep_group",), (-1,)) == "rep_group=-1"
    cfg = {"out_root": "/x/y"}
    assert LC.hier_terms_paths(cfg, 7) == ("/x/y/hier/terms_g0007.npz", "/x/y/hier/terms_g0007.json")
    hp = LC.hier_paths(cfg)
    assert hp["nodes"] == "/x/y/hier/hier_nodes.csv" and hp["windows"] == "/x/y/hier/hier_windows.csv"
    assert hp["sets"] == "/x/y/hier/hier_parameter_sets.csv" and hp["json"] == "/x/y/hier/hier.json"


def _cfg_with(tmp_path, hier):
    d = json.load(open(LC.DEFAULT_CONFIG))
    if hier is None:
        d.pop("hier", None)
    else:
        d["hier"] = hier
    p = tmp_path / ("c%d.json" % len(list(tmp_path.iterdir())))
    p.write_text(json.dumps(d))
    return str(p)


def test_shipped_hier_block_matches_spec_table():
    c = LC.load()
    h = LC.hier_of(c)
    assert h["levels"] == [{"name": "region", "by": ["well", "subregion"]},
                           {"name": "well", "by": ["well"]},
                           {"name": "group", "by": ["rep_group"]}]
    assert h["candidates_per_window"] == 20 and h["exclude_flagged"] is True
    assert h["eval_sim_npz"].endswith("/A1_A1_sim.npz") and os.path.isabs(h["eval_sim_npz"])
    assert h["replay_levels"] == ["region", "well", "group"] and h["replay_seeds"] == 1
    assert h["jobs"]["terms"] == {"ncpus": 48, "mem": "96gb", "walltime": "12:00:00"}
    assert h["jobs"]["finish"] == {"ncpus": 4, "mem": "32gb", "walltime": "02:00:00"}
    assert 1 <= h["candidates_per_window"] <= c["n_post"]


def test_check_hier_refusals(tmp_path):
    base = json.load(open(LC.DEFAULT_CONFIG))["hier"]
    assert LC.load(_cfg_with(tmp_path, None)).get("hier") is None   # sec. 1-6 unchanged

    def bad(**kw):
        h = json.loads(json.dumps(base))
        for k, v in kw.items():
            if v is KeyError:
                h.pop(k)
            else:
                h[k] = v
        with pytest.raises(LC.LookRefuse):
            LC.load(_cfg_with(tmp_path, h))

    for k in ("levels", "candidates_per_window", "exclude_flagged", "eval_sim_npz",
              "replay_levels", "replay_seeds", "jobs"):
        bad(**{k: KeyError})
    bad(levels=[])
    bad(levels=[{"name": "a", "by": ["sweep"]}])
    bad(levels=[{"name": "a", "by": ["well", "well"]}])
    bad(levels=[{"name": "a", "by": ["well"]}, {"name": "a", "by": ["donor"]}])
    bad(levels=[{"name": "window", "by": ["well"]}])
    bad(candidates_per_window=0)
    bad(candidates_per_window=2.5)
    bad(exclude_flagged="yes")
    bad(eval_sim_npz="relative/sim.npz")
    bad(replay_levels=["nope"])
    bad(replay_seeds=0)
    bad(jobs={"terms": {"ncpus": 1, "mem": "1gb", "walltime": "00:01:00"}})
    with pytest.raises(LC.LookRefuse):
        LC.hier_of({"_path": "x"})


def test_check_hier_kh_above_n_post_not_refused_by_load(tmp_path):
    """Sec. 7.1 types K_h as 1 <= K_h <= n_post; sec. 7.3 says load checks
    the block. Recorded: whether load refuses K_h > n_post (L4 and L5 do)."""
    h = json.loads(json.dumps(json.load(open(LC.DEFAULT_CONFIG))["hier"]))
    h["candidates_per_window"] = 100000
    try:
        LC.load(_cfg_with(tmp_path, h))
        refused = False
    except LC.LookRefuse:
        refused = True
    print("[tester] load refuses K_h > n_post: %s" % refused)


# ------------------------------------------------------------ the launcher

def _submit(F, look, *extra):
    import contextlib
    import io
    import submit_look
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = submit_look.main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                               "--look-config", look] + list(extra))
    return rc, buf.getvalue()


def _prepared(tag):
    """The chain's inputs (L1 shards, gate npz, campaign, look config) but
    no terms yet."""
    F = H.fixture()
    d = H.tmpdir(tag)
    out_root = os.path.join(d, "out")
    H.copy_samples(H.l1_samples(), out_root)
    sim = H.write_gate_npz(os.path.join(d, "eval_sim.npz"))
    js0 = json.load(open(os.path.join(out_root, "samples", "look_sample_s0.json")))
    camp = os.path.join(d, "campaign")
    ann = H.write_campaign(camp, js0["axes"]["names"], js0["axes"]["bounds"])
    look = H.look_config(d, out_root, sim, camp)
    return F, d, out_root, look, ann


def _files(d):
    return sorted(os.path.relpath(os.path.join(a, f), d) for a, _b, fs in os.walk(d) for f in fs)


def test_dry_run_lines_and_running_its_commands():
    """The dry run: one terms job per group then the finish job afterok on
    them all, hier.jobs' resources, jobs.queue, nothing written; then the
    printed commands run as printed: L4 for every g, then L5, exit 0 and
    the four files of L5 (the boundary launcher -> L4, L5)."""
    F, d, out_root, look, ann = _prepared("dry")
    before = _files(d)
    rc, out = _submit(F, look, "--control-cls", "0", "--hier", "--dry-run")
    assert rc == 0, out
    assert _files(d) == before, "a dry run wrote"
    assert out.strip().splitlines()[-1] == \
        "LOOK HIER DRY RUN: 4 job(s) would be submitted; nothing written", out
    assert "region (12) -> well (12) -> donor (6) -> group (3)" in out, out
    qsubs = [l.strip() for l in out.splitlines() if l.strip().startswith("qsub ")]
    cmds = [l.strip()[len("command: "):] for l in out.splitlines()
            if l.strip().startswith("command: ")]
    assert len(qsubs) == 4 and len(cmds) == 4
    for g in range(3):
        q = qsubs[g]
        assert "-N lk_hg%04d" % g in q and "-q testq" in q, q
        assert "select=1:ncpus=2:mem=3gb" in q and "walltime=00:11:00" in q, q
        assert "depend" not in q
        a = shlex.split(cmds[g])
        assert a[1].endswith("look_hier_terms.py")
        assert a[a.index("--group") + 1] == str(g) and a[a.index("--ncpus") + 1] == "2"
    q = qsubs[3]
    assert "-N lk_hier" in q and "select=1:ncpus=1:mem=1gb" in q and "walltime=00:12:00" in q
    assert "depend=afterok:<lk_hg0000>:<lk_hg0001>:<lk_hg0002>" in q, q
    a = shlex.split(cmds[3])
    assert a[1].endswith("look_hier.py") and a[a.index("--control-cls") + 1] == "0"
    # run the printed commands (the interpreter replaced by this one)
    import subprocess
    for c in cmds:
        a = shlex.split(c)
        r = subprocess.run([sys.executable] + a[1:], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=900)
        assert r.returncode == 0, r.stdout
    hp = LC.hier_paths(LC.load(look))
    for k in ("nodes", "windows", "sets", "json"):
        assert os.path.isfile(hp[k]), k


def test_refusals():
    F, d, out_root, look, ann = _prepared("ref")
    hier = ["--hier", "--dry-run"]
    L = json.load(open(look))

    def variant(**kw):
        x = json.loads(json.dumps(L))
        for k, v in kw.items():
            if k == "hier" and v is None:
                x.pop("hier")
            elif k.startswith("h_"):
                x["hier"][k[2:]] = v
            else:
                x[k] = v
        p = os.path.join(d, "v%d.json" % len(os.listdir(d)))
        json.dump(x, open(p, "w"))
        return p

    cases = [
        (variant(hier=None), "0", "hier"),
        (variant(h_levels=[{"name": "b", "by": ["batch"]}], h_replay_levels=["b"]), "0", None),
        (variant(h_levels=[H.LEVELS4[3], H.LEVELS4[1]], h_replay_levels=["well"]), "0", "nested"),
        (look, "7", "not a class"),
        (variant(h_eval_sim_npz=os.path.join(d, "absent.npz")), "0", "eval_sim_npz"),
    ]
    for p, c, word in cases:
        rc, out = _submit(F, p, "--control-cls", c, *hier)
        assert rc == 3 and "REFUSE" in out, out
        if word:
            assert word in out, out
    os.remove(os.path.join(out_root, "samples", "look_sample_s1.json"))
    rc, out = _submit(F, look, "--control-cls", "0", *hier)
    assert rc == 3 and "not sampled" in out, out


def test_existing_terms_and_force_and_fake_qsub():
    F, d, out_root, look, ann = _prepared("fq")
    js = LC.hier_terms_paths(LC.load(look), 2)[1]
    os.makedirs(os.path.dirname(js))
    open(js, "w").write("{}")
    rc, out = _submit(F, look, "--control-cls", "1", "--hier", "--dry-run")
    assert rc == 3 and "already" in out, out
    qsub = os.path.join(d, "qsub")
    rec = os.path.join(d, "calls.txt")
    open(qsub, "w").write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"77$n.srv\"\n"
                          % (rec, rec))
    os.chmod(qsub, os.stat(qsub).st_mode | stat.S_IEXEC)
    import pbs
    old = pbs.QSUB
    pbs.QSUB = qsub
    try:
        rc, out = _submit(F, look, "--control-cls", "1", "--hier", "--force")
    finally:
        pbs.QSUB = old
    assert rc == 0, out
    assert out.strip().splitlines()[-1] == "LOOK HIER SUBMIT OK: 4 job(s) submitted", out
    calls = open(rec).read().splitlines()
    assert len(calls) == 4
    assert "depend=afterok:771.srv:772.srv:773.srv" in calls[3], calls[3]
    jd = LC.paths(LC.load(look))["jobs"]
    sub = json.load(open(os.path.join(jd, "submitted_hier.json")))
    assert sub["terms_jobs"] == ["771.srv", "772.srv", "773.srv"] and sub["control_cls"] == 1
    for g in range(3):
        a = open(os.path.join(jd, "lk_hg%04d.argv" % g)).read().splitlines()
        assert a[-4:] == ["--group", str(g), "--ncpus", "2"]
        assert a[a.index("--look-config") + 1] == look
