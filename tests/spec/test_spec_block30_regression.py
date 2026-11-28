"""O30.21 and O1.2: without a best fit's stop request, the code at 89ecffe
behaves as the base commit 6c6c297 did -- the best fit stage (every
submission, log line, poll answer, state, verify, artefact and dry-run line
of a scripted fit) and the dry runs of the three committed projects; with a
request, the dry run differs from the base's by the two lines amendment 6
adds and nothing else.

The base tree: `git archive 6c6c297 hpc | tar -x -C /tmp/base_6c6c297`
(skipped without it). Both trees run in subprocesses on the same files.
"""

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess

import pytest

import _spec_util as U

BASE = "/tmp/base_6c6c297/hpc"
BASE_PIPE = os.path.join(BASE, "pipeline")
DRIVER = os.path.join(U.HERE, "_bf_regress_driver.py")
TS = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ")

pytestmark = pytest.mark.skipif(not os.path.isdir(BASE_PIPE),
                                reason="no base tree (git archive 6c6c297 hpc | tar -x -C "
                                       "/tmp/base_6c6c297)")


def _driver(pipe, scratch):
    if os.path.isdir(scratch):
        shutil.rmtree(scratch)
    os.makedirs(scratch)
    path, d = U.linddup_copy(scratch)
    rc, out = U.run([U.PYTHON, DRIVER, pipe, scratch, path], env=dict(os.environ,
                    PYTHONDONTWRITEBYTECODE="1", PIPELINE_SKIP_CONDA="1"), timeout=300)
    assert rc == 0, out[-3000:]
    return out


def test_stage_without_a_request_equals_the_base():
    scratch = os.path.join(U.tmpdir("spec_bfreg_"), "s")
    try:
        head = _driver(U.PIPE, scratch)
        base = _driver(BASE_PIPE, scratch)
        doc = json.loads(head)
        # the scenario did what it was written for (so the comparison is not vacuous)
        roles = [r for _, r in doc["submitted"]]
        assert roles[:3] == ["member seed 1", "member seed 2", "member seed 3"], roles
        assert "member seed 2 resume" in roles and "member seed 3 resume" in roles, roles
        assert doc["polls"][-1] == "finished" and doc["verify"][0] is True, doc["verify"]
        assert doc["ensemble_calls"] and doc["deleted"] == []
        assert "BEST_FIT_STOPPED.json" not in doc["files"]
        assert head == base, "\n".join(difflib.unified_diff(base.splitlines(), head.splitlines(),
                                                             "base", "head", lineterm="", n=1))
    finally:
        shutil.rmtree(os.path.dirname(scratch), ignore_errors=True)


def _dry(tree, config, spool, extra=()):
    env = U.env_with_fake_pbs(spool, {"SKIP_CONDA": "1"})
    rc, out = U.run(["bash", os.path.join(tree, "pipeline", "run_pipeline.sh"), "--config", config,
                     "--dry-run"] + list(extra), env=env, timeout=600)
    text = "\n".join(TS.sub("", ln) for ln in out.splitlines())
    return rc, text.replace(BASE, os.path.join(U.REPO, "hpc"))


@pytest.mark.parametrize("project", ["giulia", "synth", "linddup"])
def test_committed_dry_runs_equal_the_base(project):
    """sec. 6's dry runs of the committed files (davinci paths need not exist),
    the head's and the base's code on the same file."""
    spool = U.tmpdir("spec_bfreg_spool_")
    try:
        cfg = os.path.join(U.PIPE, "projects", project, project + ".json")
        rc_h, head = _dry(os.path.join(U.REPO, "hpc"), cfg, spool)
        rc_b, base = _dry(BASE, cfg, spool)
        assert rc_h == 0 and rc_b == 0, (rc_h, rc_b, head[-2000:])
        assert not re.search(r"^REFUSE|STOP:|FAILED", head, re.M), head[-3000:]
        assert head == base, "\n".join(difflib.unified_diff(base.splitlines(), head.splitlines(),
                                                             "base", "head", lineterm="", n=1))
        assert not [f for f in os.listdir(spool) if re.match(r"^\d+\.json$", f)]  # no submission
    finally:
        shutil.rmtree(spool, ignore_errors=True)


def test_dry_run_with_a_request_adds_only_the_stop_lines():
    """With A2's best fit running (three members) and a request: the head's
    dry run is the base's plus `best fit A2: stop requested ...` and the
    stage's `stop (block 30, amendment 6): ...` line, and nothing else."""
    import test_spec_block30_best_fit_stop as T
    proj = T.Proj("linddup")
    try:
        T._running_state(proj, ("A2",))
        rc, last, jobs, out = T._cli(proj, "A2")
        assert rc == 0, out
        spool = os.path.join(proj.root, "spool2")
        rc_h, head = _dry(os.path.join(U.REPO, "hpc"), proj.path, spool)
        rc_b, base = _dry(BASE, proj.path, spool)
        assert rc_h == 0 and rc_b == 0
        added = [ln for ln in difflib.ndiff(base.splitlines(), head.splitlines())
                 if ln.startswith("+ ")]
        removed = [ln for ln in difflib.ndiff(base.splitlines(), head.splitlines())
                   if ln.startswith("- ")]
        assert removed == [], removed
        assert len(added) == 2, added
        utc = json.load(open(os.path.join(proj.q("A2")[2], "STOP_REQUEST.json")))["requested_utc"]
        # the spec gives the stage's line its head only ("adds one line on what the next
        # tick does (`stop (block 30, amendment 6): ...`)"): its head, the request's time
        # and the finalist are checked
        assert added[0].startswith("+     stop (block 30, amendment 6): "), added
        assert utc in added[0] and T.TID in added[0], added
        assert added[1] == "+ best fit A2: stop requested %s (finalist %s)" % (utc, T.TID), added
    finally:
        proj.close()
