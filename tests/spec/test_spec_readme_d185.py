"""The README's run sheet "LindDUP: A2's and A5's best fits stopped, A1 on 440
cores (2026-11-28, D-185)", M1-M7 (hpc/pipeline/README.md; sec. 0 covers the
README). The sheet's rule: the pass condition of each line is a line that
must APPEAR. Here each line the sheet states is looked for in what its
command prints on a copy of the committed linddup.json with its paths moved
under a temporary folder (davinci itself is not here, sec. 7):

  OM.1 M2's cluster-side check, extracted from the README and run on a copy of
       hpc/pipeline: `PIPELINE CODE OK`.
  OM.2 M4's pass line for A2 and A5 (the command as the sheet writes it).
  OM.3 M5's lines and M6's three conditions on the dry run with
       `--accept-config-change` (the state written under another digest, as
       on davinci after the cap's change); without the flag, a REFUSE.
  OM.4 M7's log lines, in their order, on A2's best fit with three running
       members of ten (the stage in this process, the deleted jobs ending with
       271 as on PBS Pro); nothing deleted on disk ("Nothing is deleted on
       disk: the members' checkpoints and logs stay").
"""

import json
import os
import re
import shutil
import subprocess

import pytest

import _spec_util as U
import test_spec_block30_best_fit_stop as T

README = os.path.join(U.PIPE, "README.md")
TS = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ")


def _sheet():
    t = open(README, "rb").read().decode("ascii")
    i = t.index("### LindDUP: A2's and A5's best fits stopped, A1 on 440 cores")
    j = t.find("\n## ", i)
    return t[i:j]


def _cmd(label):
    s = _sheet()
    i = s.index("# %s." % label)
    for line in s[i:].splitlines()[1:]:
        if line.startswith(("cd ", "bash ")):
            return line
    raise AssertionError(label)


def test_m2_cluster_side_check_on_a_copy(tmp_path):
    line = _cmd("M2")
    inner = re.search(r"bash -c '(.*)'$", line).group(1).replace("'\"'\"'", "'")
    copy = str(tmp_path / "SBI")
    shutil.copytree(os.path.join(U.REPO, "hpc"), os.path.join(copy, "hpc"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    r = subprocess.run(["bash", "-c", inner], cwd=copy, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=600)
    assert r.returncode == 0 and r.stdout.strip().splitlines()[-1] == "PIPELINE CODE OK", \
        r.stdout[-3000:]


def test_m4_m5_m6_on_a_moved_copy():
    proj = T.Proj("linddup")
    try:
        state = T._running_state(proj, ("A2", "A5"))
        # the state written under the configuration before D-185 (another digest)
        sp = os.path.join(proj.d["paths"]["work_root"], "state.json")
        doc = json.load(open(sp))
        doc["config_sha256"] = "0" * 64
        with open(sp, "w") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
        # M4, as the sheet writes it (the configuration's path the copy's)
        m4 = _cmd("M4")
        assert "stop-best-fit --config hpc/pipeline/projects/linddup/linddup.json --search A2" in m4
        lines4 = []
        for q in ("A2", "A5"):
            rc, last, jobs, out = T._cli(proj, q)
            assert rc == 0, out
            tid = T.TID
            assert last == ("STOP REQUESTED: best fit of search %s (finalist %s); at its next tick "
                            "(every driver.poll_seconds) the sequencer deletes the running member "
                            "jobs, submits none and ends the stage without an ensemble" % (q, tid))
            lines4.append(last)
        spool = os.path.join(proj.root, "spool")
        env = U.env_with_fake_pbs(spool, {"SKIP_CONDA": "1"})
        rc, out = U.run(["bash", os.path.join(U.PIPE, "run_pipeline.sh"), "--config", proj.path,
                         "--dry-run"], env=env, cwd=proj.root)
        assert rc == 2 and "REFUSE" in out, out[-2000:]           # the change needs the flag
        rc, out = U.run(["bash", os.path.join(U.PIPE, "run_pipeline.sh"), "--config", proj.path,
                         "--dry-run", "--accept-config-change"], env=env, cwd=proj.root)
        lines = [TS.sub("", ln) for ln in out.splitlines()]
        assert rc == 0, out[-3000:]
        # M5
        assert any(ln.startswith("cores of search A1: at most 440 (searches[].max_cores); in flight ")
                   for ln in lines), out[-3000:]
        for q in ("A2", "A5"):
            assert any(ln.startswith("best fit %s: stop requested " % q) and
                       ln.endswith("(finalist %s)" % T.TID) for ln in lines), q
        stands = [ln for ln in lines if ln.strip().startswith("stop (block 30, amendment 6): a stop "
                                                              "request stands (")]
        assert len(stands) == 2, stands
        share = [ln for ln in lines if "cores (block 29, D-141): the jobs of search_A1, best_fit_A1 "
                 "share at most 440 cores" in ln and ln.endswith("at most 9 job(s) of 48 cores at once")]
        assert len(share) == 2, share
        # M6's three conditions, as its grep reads them
        assert "cores of search A1: at most 440" in out
        assert out.count("a stop request stands") == 2
        assert not re.search(r"REFUSE|STOP:|FAILED", out), \
            [ln for ln in lines if re.search(r"REFUSE|STOP:|FAILED", ln)]
        assert not T._spool_jobs(spool)
    finally:
        proj.close()


def test_m7_log_lines_in_order(no_tools):
    proj = T.Proj("linddup")
    try:
        stage, st, rec, root = T._started(proj, no_tools, name="best_fit_A2", room=3)
        assert len(rec.submitted) == 3 and len(proj.d["best_fit"]["member_seeds"]) == 10
        for jid, role in rec.submitted:          # a log and a checkpoint per running member
            seed = int(role.split()[2])
            md = os.path.join(root, "member_seed%d" % seed)
            os.makedirs(md)
            with open(os.path.join(md, "A2_split1_seed%d_train_ckpt.pt" % seed), "wb") as fh:
                fh.write(b"ckpt")
        before = set(U.tree_snapshot(root))
        rc, last, jobs, out = T._cli(proj, "A2")
        assert rc == 0
        utc = json.load(open(os.path.join(root, "STOP_REQUEST.json")))["requested_utc"]
        n0 = len(rec.logs)
        assert stage.poll(proj.cfg, st, rec) == "running"
        for jid, _ in rec.submitted:
            rec.end(jid, 271)
        assert stage.poll(proj.cfg, st, rec) == "finished"
        ok, why = stage.verify(proj.cfg, st)
        assert ok
        logs = rec.logs[n0:]
        stopped = os.path.join(root, "BEST_FIT_STOPPED.json")
        want = [r"^best_fit_A2: stop requested %s \(stop-best-fit\): the best fit of trial %s is "
                r"abandoned: 3 running member job\(s\) to delete, nothing submitted, no ensemble$"
                % (re.escape(utc), T.TID)]
        want += [r"^best_fit_A2: member seed %d: its job %s deleted \(stop-best-fit\)$"
                 % (k, re.escape(jid)) for k, (jid, _) in zip((1, 2, 3), rec.submitted)]
        want += [r"^best_fit_A2: member seed %d stopped by the user \(stop-best-fit\) \(job %s exit "
                 r"271\): killed, not resubmitted$" % (k, re.escape(jid))
                 for k, (jid, _) in zip((1, 2, 3), rec.submitted)]
        want += [r"^best_fit_A2: BEST FIT STOPPED \(stop-best-fit\): members ok 0, killed 3, "
                 r"cancelled 7; no ensemble; .*/A2/linddup_best/BEST_FIT_STOPPED\.json$"]
        k = 0
        for ln in logs:
            if k < len(want) and re.match(want[k], ln):
                k += 1
        assert k == len(want), (want[k] if k < len(want) else None, logs)
        assert why.startswith("stopped by hand (stop-best-fit, requested %s): no ensemble; " % utc)
        assert why.endswith(stopped)
        after = set(U.tree_snapshot(root))
        assert before <= after, sorted(before - after)        # nothing deleted on disk
    finally:
        proj.close()


@pytest.fixture
def no_tools(monkeypatch):
    return _no_tools(monkeypatch)


def _no_tools(monkeypatch):
    calls = []

    def fake_tuner(cfg, args, log_path=None, timeout=None):
        args = [str(a) for a in args]
        if "--argv-file" in args:
            with open(args[args.index("--argv-file") + 1], "w") as fh:
                fh.write("x\n")
        return ""

    def fake_env(env_name, argv, cwd=None, log_path=None, timeout=None):
        calls.append(list(argv))
        return 99, ""

    monkeypatch.setattr(T.CM, "run_tuner", fake_tuner)
    monkeypatch.setattr(T.E, "run_in_env", fake_env)
    return calls
