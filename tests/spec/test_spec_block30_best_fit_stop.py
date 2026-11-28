"""Block 30, amendment 6 (D-185): a best fit stopped by hand (specs/SPEC.md
block 30, "A best fit stopped by hand"; oracles O30.1-O30.22 of the report
specs/test_reports/2026-11-28_1351_incremental.md).

The stage is driven in this process with a recorder written here (not the
smoke suite's): it records every submission, deletion and log line, answers
`status` from a table the test sets, and answers `delete` from a plan. The
tuner is never run: `common.run_tuner` is replaced by a stub that writes the
member's argv file, and `envs.run_in_env` (the ensemble tool) by a recorder,
so a call of the ensemble tool is seen. The command is run through
`pipeline.py stop-best-fit` in a subprocess (the real entry point) with the
fake PBS first on PATH, so that a submission would be seen in its spool.

Expected values come from the spec's text (the paths, keys, line texts and
counts), from hashlib (the configuration's sha256) and from the scenario's
own bookkeeping; never from the code under test.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

import _spec_util as U

import config as C                     # noqa: E402
import envs as E                       # noqa: E402
import pbs as PBS                      # noqa: E402
import pipeline as P                   # noqa: E402
import stages as S                     # noqa: E402
import stages.best_fit as BF           # noqa: E402
import stages.best_fit_stop as BFS     # noqa: E402
import stages.common as CM             # noqa: E402
import state as STT                    # noqa: E402
from stages import runs as RU          # noqa: E402

TID = "a1b2c3d4e5f6" + "0" * 16          # the search's finalist (28 hex, as the tuner's ids)
OTHER = "ffeeddccbbaa" + "1" * 16
UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")   # ISO 8601, UTC ("Z")
TAIL = ("at its next tick (every driver.poll_seconds) the sequencer deletes the running member "
        "jobs, submits none and ends the stage without an ensemble")
STOP_KILLED = "stopped by the user (stop-best-fit)"                 # the spec's two reasons
STOP_ENDED = "ended without a record after a stop request"


# ------------------------------------------------------------------ fixtures ---

def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _identity():
    return {"n_train": 12, "split_hash": "ab" * 8, "contract_digest": "cd" * 8}


def _write_sc(path, campaign, tid=TID, ended_by="rounds"):
    U.write_json(path, {"campaign": campaign, "ended_by": ended_by,
                        "finalist": {"trial_id": tid, "nll": 1.25, "config": {"lr": 1e-3}},
                        "identity": _identity(), "n_trials": {"ok": 3}})
    return path


class Proj(object):
    """A copy of the committed linddup.json (or giulia.json) under a
    temporary folder, its config loaded, the paths the spec names."""

    def __init__(self, kind="linddup", mutate=None):
        self.root = U.tmpdir("spec_bfs_")
        if kind == "linddup":
            self.path, self.d = U.linddup_copy(self.root, mutate)
        else:
            self.path, self.d = U.giulia_copy(self.root, mutate)
        self.cfg = C.load_config(self.path)
        self.dataset = self.d["dataset"]

    def q(self, name):
        """(campaign, search folder, best-fit root) of search `name` (sec. 2.1:
        <tune_root>/<q>/<campaign>, <runs_root>/<q>/<dataset>_best); name None:
        the single search of a null configuration."""
        p = self.d["paths"]
        if name is None:
            camp = self.d["search"]["campaign"]
            return (camp, os.path.join(p["tune_root"], camp),
                    os.path.join(p["runs_root"], self.dataset + "_best"))
        camp = [s["campaign"] for s in self.d["searches"] if s["name"] == name][0]
        return (camp, os.path.join(p["tune_root"], name, camp),
                os.path.join(p["runs_root"], name, self.dataset + "_best"))

    def stage(self, name):
        return [s for s in S.default_graph(self.cfg) if s.name == name][0]

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


@pytest.fixture
def lind():
    p = Proj("linddup")
    yield p
    p.close()


@pytest.fixture
def giul():
    p = Proj("giulia")
    yield p
    p.close()


class Rec(object):
    """The sequencer's recorder as the stage sees it (pipeline.Submitter's
    methods), written for these tests: `room` submissions fit, `status`
    answers from `self.states`, `delete` from `self.plan` (default True)."""

    def __init__(self, st, room=99):
        self.st = st
        self.room = room
        self.n = 0
        self.submitted, self.deleted, self.logs = [], [], []
        self.states, self.plan = {}, {}

    def fits(self, n):
        return self.room > 0

    def check(self, n):
        return True

    def submit(self, argv, role, log_path=None, cwd=None, env=None, ncpus=None, after=None):
        assert self.room > 0, "submitted past the room the recorder gave"
        self.room -= 1
        self.n += 1
        jid = "%d.fake" % (1000 + self.n)
        self.st["jobs"].append({"id": jid, "role": role, "cmd": list(argv), "log": log_path,
                                "ncpus": 48, "submitted_utc": CM.utc_now()})
        self.submitted.append((jid, role))
        self.states[jid] = ("R", None)
        return jid

    def status(self, jid):
        s, e = self.states.get(jid, ("R", None))
        return PBS.JobStatus(jid, s, exit_status=e)

    def log(self, text):
        self.logs.append(str(text))

    def delete(self, jid):
        self.deleted.append(jid)
        plan = self.plan.get(jid)
        return plan.pop(0) if plan else True

    def end(self, jid, exit_status):
        self.states[jid] = ("F", exit_status)


@pytest.fixture
def no_tools(monkeypatch):
    """The tuner's `argv` stubbed (it writes the argv file), the ensemble tool
    recorded (never expected under a stop)."""
    calls = []

    def fake_tuner(cfg, args, log_path=None, timeout=None):
        args = [str(a) for a in args]
        if "--argv-file" in args:
            f = args[args.index("--argv-file") + 1]
            with open(f, "w") as fh:
                fh.write(json.dumps(args) + "\n")
        return ""

    def fake_env(env_name, argv, cwd=None, log_path=None, timeout=None):
        calls.append(list(argv))
        return 99, "the ensemble tool was called"

    monkeypatch.setattr(CM, "run_tuner", fake_tuner)
    monkeypatch.setattr(E, "run_in_env", fake_env)
    return calls


def _new_st():
    return {"status": "pending", "jobs": [], "sub": {}, "resubmits": 0}


def _record(root, seed, L):
    """A member's runner record `<root>/member_seed<k>/<stem>.json`, the stem
    ending `_seed<k>` (block 6's naming, which block 7 reads)."""
    return U.write_json(os.path.join(root, "member_seed%d" % seed,
                                     "A2_split1_seed%d.json" % seed), {"L": L, "arm": "A2"})


def _spool_jobs(spool):
    """The fake PBS's job records (`<n>.json`): one per qsub."""
    if not os.path.isdir(spool):
        return []
    return sorted(f for f in os.listdir(spool) if re.match(r"^\d+\.json$", f))


def _cli(proj, search):
    """`pipeline.py stop-best-fit` through the real entry point; (rc, last line,
    the fake PBS's spool listing)."""
    spool = os.path.join(proj.root, "spool")
    env = U.env_with_fake_pbs(spool)
    argv = [U.PYTHON, os.path.join(U.PIPE, "pipeline.py"), "stop-best-fit", "--config", proj.path]
    if search is not None:
        argv += ["--search", search]
    rc, out = U.run(argv, env=env, cwd=proj.root, timeout=120)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    return rc, (lines[-1] if lines else ""), _spool_jobs(spool), out


# -------------------------------------------------------------- the command ---

def test_command_refusals_write_nothing(lind):
    """O30.1, O30.2: each refusal exits 2 with `REFUSED: ...; nothing was
    written` as its last line and leaves every file (bytes and mtime) as it
    was; the best fit's root is not created."""
    camp, sfold, root = lind.q("A2")
    sc = os.path.join(sfold, "SEARCH_COMPLETE.json")

    def check(search, why):
        before = U.tree_snapshot(lind.root)
        root_there = os.path.lexists(root)
        rc, last, jobs, out = _cli(lind, search)
        assert rc == 2, (why, rc, out)
        assert last.startswith("REFUSED: ") and last.endswith("; nothing was written"), (why, last)
        after = U.tree_snapshot(lind.root)
        after.pop(os.path.relpath(lind.path, lind.root), None)
        before.pop(os.path.relpath(lind.path, lind.root), None)
        assert {k: v for k, v in after.items() if not k.startswith("spool")} == \
            {k: v for k, v in before.items() if not k.startswith("spool")}, why
        assert os.path.lexists(root) == root_there, (why, "the root was created")
        assert jobs == [], (why, jobs)
        return last

    check(None, "a list configuration without --search")
    check("A9", "an unknown search")
    last = check("A2", "the search has not ended")
    assert "has not ended" in last or "SEARCH_COMPLETE" in last, last
    os.makedirs(sfold)
    with open(sc, "wb") as fh:
        fh.write(b"{not json")
    check("A2", "SEARCH_COMPLETE.json unreadable")
    U.write_json(sc, {"campaign": camp, "ended_by": "rounds", "finalist": None})
    check("A2", "SEARCH_COMPLETE.json naming no finalist (null)")
    U.write_json(sc, {"campaign": camp, "ended_by": "rounds", "finalist": {"nll": 1.0}})
    check("A2", "SEARCH_COMPLETE.json naming no finalist (no trial_id)")
    _write_sc(sc, camp)
    U.write_json(os.path.join(root, "BEST_FIT_COMPLETE.json"), {"finalist": {"trial_id": TID}})
    check("A2", "BEST_FIT_COMPLETE.json naming the finalist")
    os.remove(os.path.join(root, "BEST_FIT_COMPLETE.json"))
    U.write_json(os.path.join(root, "BEST_FIT_STOPPED.json"), {"finalist": {"trial_id": TID}})
    check("A2", "BEST_FIT_STOPPED.json naming the finalist")


def test_command_refusals_null_and_synthetic(giul):
    """O30.2: --search on a null configuration; a synthetic configuration."""
    camp, sfold, root = giul.q(None)
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    before = U.tree_snapshot(giul.root)
    rc, last, jobs, out = _cli(giul, "A1")
    assert rc == 2 and last.startswith("REFUSED: ") and last.endswith("; nothing was written"), out
    assert not os.path.lexists(root) and jobs == []
    assert U.tree_snapshot(giul.root) == before
    sroot = U.tmpdir("spec_bfs_syn_")
    try:
        path, d = U.synth_copy(sroot)
        for q in d["synthetic"]["searches"]:
            _write_sc(os.path.join(d["paths"]["tune_root"], q["name"], q["campaign"],
                                   "SEARCH_COMPLETE.json"), q["campaign"])
        before = U.tree_snapshot(sroot)
        for search in (None, d["synthetic"]["searches"][0]["name"]):
            argv = [U.PYTHON, os.path.join(U.PIPE, "pipeline.py"), "stop-best-fit", "--config",
                    path] + ([] if search is None else ["--search", search])
            rc, out = U.run(argv, env=U.env_with_fake_pbs(os.path.join(sroot, "spool")),
                            cwd=sroot)
            last = out.strip().splitlines()[-1]
            assert rc == 2 and last.startswith("REFUSED: ") and "synthetic" in last, out
            assert last.endswith("; nothing was written"), last
        after = U.tree_snapshot(sroot)
        assert {k: v for k, v in after.items() if not k.startswith("spool")} == before
    finally:
        shutil.rmtree(sroot, ignore_errors=True)


def test_command_writes_the_request(lind):
    """O30.3-O30.7: the request's place and content, the root created, the
    line; the repeat unchanged; another trial's and an unreadable request
    replaced; a complete fit of another trial does not refuse; nothing
    submitted."""
    camp, sfold, root = lind.q("A5")
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    assert not os.path.lexists(root)
    rc, last, jobs, out = _cli(lind, "A5")
    assert rc == 0, out
    assert last == "STOP REQUESTED: best fit of search A5 (finalist %s); %s" % (TID, TAIL), last
    req = os.path.join(root, "STOP_REQUEST.json")
    raw = open(req, "rb").read()
    raw.decode("ascii")                                       # pure ASCII
    obj = json.loads(raw.decode("ascii"))
    assert sorted(obj) == ["finalist", "host", "requested_utc", "schema", "user"], obj
    assert obj["schema"] == "best_fit_stop/1" and obj["finalist"] == TID
    assert UTC_RE.match(obj["requested_utc"]), obj
    assert isinstance(obj["user"], str) and isinstance(obj["host"], str) and obj["host"]
    assert list(json.loads(raw.decode("ascii"), object_pairs_hook=lambda kv: [k for k, _ in kv])) \
        == sorted(obj), "keys not sorted"
    assert os.listdir(root) == ["STOP_REQUEST.json"], os.listdir(root)   # no temporary file
    assert jobs == [], jobs                                   # D-098: nothing submitted
    # the repeat: exit 0, the file's bytes and mtime unchanged
    st0 = os.stat(req)
    rc, last, jobs, out = _cli(lind, "A5")
    assert rc == 0 and last.endswith("(already requested %s; unchanged)" % obj["requested_utc"]), last
    assert last.startswith("STOP REQUESTED: best fit of search A5 (finalist %s); " % TID), last
    st1 = os.stat(req)
    assert open(req, "rb").read() == raw and st1.st_mtime_ns == st0.st_mtime_ns
    # a request naming another trial: replaced, and the line says so
    U.write_json(req, {"schema": "best_fit_stop/1", "requested_utc": "2026-01-01T00:00:00Z",
                       "finalist": OTHER, "user": "u", "host": "h"})
    rc, last, jobs, out = _cli(lind, "A5")
    assert rc == 0 and json.load(open(req))["finalist"] == TID, out
    assert "replace" in last and OTHER in last, last
    # a request that cannot be read: replaced, and the line says so
    with open(req, "wb") as fh:
        fh.write(b"\x00\x00\x00")
    rc, last, jobs, out = _cli(lind, "A5")
    assert rc == 0 and json.load(open(req))["finalist"] == TID, out
    assert "replace" in last, last
    # a complete fit of ANOTHER trial does not refuse (block 7 (i) sets that root aside)
    camp2, sfold2, root2 = lind.q("A2")
    _write_sc(os.path.join(sfold2, "SEARCH_COMPLETE.json"), camp2)
    U.write_json(os.path.join(root2, "BEST_FIT_COMPLETE.json"), {"finalist": {"trial_id": OTHER}})
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0 and last.startswith("STOP REQUESTED: best fit of search A2"), out
    assert jobs == []


def test_command_on_a_null_configuration(giul):
    """O30.4, O30.6 on a configuration whose `searches` is null: the root
    `<runs_root>/<dataset>_best`, the line naming the campaign."""
    camp, sfold, root = giul.q(None)
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    rc, last, jobs, out = _cli(giul, None)
    assert rc == 0, out
    assert last == "STOP REQUESTED: best fit of search %s (finalist %s); %s" % (camp, TID, TAIL)
    assert json.load(open(os.path.join(root, "STOP_REQUEST.json")))["finalist"] == TID


# ---------------------------------------------------------------- the stage ---

def _started(lind, no_tools, name="best_fit_A2", room=3):
    """The stage started without a request: `room` members submitted, the
    others waiting."""
    camp, sfold, root = lind.q(None if name == "best_fit" else name.split("_")[-1])
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    stage = lind.stage(name)
    st = _new_st()
    rec = Rec(st, room=room)
    stage.start(lind.cfg, st, rec)
    st["status"] = "running"
    return stage, st, rec, root


def test_poll_under_a_request(lind, no_tools):
    """O30.8-O30.15 on F_q (best_fit_A2 of linddup): members ok, failed
    (refused before the request), running and waiting; deletions asked once,
    a refused deletion asked again at each poll until accepted; nothing
    submitted; the poll running while a member runs; the stopped record."""
    stage, st, rec, root = _started(lind, no_tools, room=3)
    assert [r for _, r in rec.submitted] == ["member seed 1", "member seed 2", "member seed 3"]
    m = st["sub"]["members"]
    # before the request: seed 1 ends with its record; seed 2 refuses (a traceback, exit 1)
    _record(root, 1, 2.5)
    rec.end("1001.fake", 0)
    with open(st["jobs"][1]["log"], "w") as fh:
        fh.write("Traceback (most recent call last):\nValueError: bad\nRUN_ARGV EXIT: 1\n")
    rec.end("1002.fake", 1)
    rec.room = 1
    assert stage.poll(lind.cfg, st, rec) == "running"
    assert m["1"]["status"] == "ok" and m["2"]["status"] == "failed", (m["1"], m["2"])
    assert [r for _, r in rec.submitted][-1] == "member seed 4"     # 1004.fake
    n_sub = len(rec.submitted)
    # the request, through the real entry point
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0, out
    req_raw = json.load(open(os.path.join(root, "STOP_REQUEST.json")))
    rec.room = 10                                   # room enough: still nothing may start
    rec.plan = {"1003.fake": [False, False, True], "1004.fake": [True]}
    n_logs = len(rec.logs)
    assert stage.poll(lind.cfg, st, rec) == "running"
    new = rec.logs[n_logs:]
    want = ("best_fit_A2: stop requested %s (stop-best-fit): the best fit of trial %s is "
            "abandoned: 2 running member job(s) to delete, nothing submitted, no ensemble"
            % (req_raw["requested_utc"], TID))
    assert want in new, new
    assert rec.deleted == ["1003.fake", "1004.fake"], rec.deleted
    assert st["sub"]["stop_request"] == req_raw                    # O30.9: kept in the state
    os.remove(os.path.join(root, "STOP_REQUEST.json"))            # the stop goes on without it
    assert stage.poll(lind.cfg, st, rec) == "running"
    assert rec.deleted == ["1003.fake", "1004.fake", "1003.fake"]   # the refused one, again
    assert stage.poll(lind.cfg, st, rec) == "running"
    assert rec.deleted[-1] == "1003.fake" and len(rec.deleted) == 4   # accepted at attempt 3
    assert stage.poll(lind.cfg, st, rec) == "running"
    assert len(rec.deleted) == 4                                     # deleted once, when accepted
    sd3 = m["3"]["stop_deleted"]
    assert sd3["job"] == "1003.fake" and sd3["accepted"] is True and sd3["attempts"] == 3, sd3
    assert UTC_RE.match(sd3["utc"]), sd3
    # the jobs end: seed 3 without a record (deleted); seed 4 with the record it wrote
    # before the deletion took effect
    rec.end("1003.fake", 271)
    _record(root, 4, 3.5)
    rec.end("1004.fake", 0)
    assert stage.poll(lind.cfg, st, rec) == "finished"
    assert len(rec.submitted) == n_sub, rec.submitted[n_sub:]      # nothing submitted, ever
    assert m["3"]["status"] == "killed" and STOP_KILLED in m["3"]["why"], m["3"]
    assert m["4"]["status"] == "ok" and m["4"]["L"] == 3.5, m["4"]
    assert m["2"]["status"] == "failed"                            # failed before: stays failed
    assert [m[str(k)]["status"] for k in range(5, 11)] == ["cancelled"] * 6
    assert no_tools == [], no_tools                                # O30.13: no ensemble tool
    assert not os.path.exists(os.path.join(root, "BEST_FIT_COMPLETE.json"))
    assert not os.path.exists(os.path.join(root, "ensemble_nll.json"))
    stopped = os.path.join(root, "BEST_FIT_STOPPED.json")
    want_end = ("best_fit_A2: BEST FIT STOPPED (stop-best-fit): members ok 2, killed 1, "
                "cancelled 6, failed 1; no ensemble; %s" % stopped)
    assert want_end in rec.logs, rec.logs[-6:]
    # O30.15: the stopped record
    raw = open(stopped, "rb").read()
    raw.decode("ascii")
    obj = json.loads(raw.decode("ascii"))
    assert sorted(obj) == sorted(["schema", "dataset", "finalist", "stop_request", "members",
                                  "stopped_utc", "config_sha256"]), sorted(obj)
    assert obj["schema"] == "best_fit_stopped/1" and obj["dataset"] == "linddup"
    assert obj["finalist"] == st["sub"]["finalist"] and obj["finalist"]["trial_id"] == TID
    assert obj["stop_request"] == req_raw
    assert obj["config_sha256"] == _sha256(lind.path)
    assert UTC_RE.match(obj["stopped_utc"])
    assert [x["seed"] for x in obj["members"]] == list(range(1, 11))
    assert [x["status"] for x in obj["members"]] == \
        ["ok", "failed", "killed", "ok"] + ["cancelled"] * 6
    for x in obj["members"]:
        assert set(["seed", "status", "jobs", "resubmits", "record", "L", "stop_deleted"]) \
            <= set(x), x
    assert obj["members"][0]["L"] == 2.5 and obj["members"][3]["L"] == 3.5
    assert obj["members"][2]["jobs"] == ["1003.fake"]
    assert not [f for f in os.listdir(root) if f.endswith(".tmp")], os.listdir(root)
    # verify ends the stage done with the spec's reason (O30.16)
    ok, why = stage.verify(lind.cfg, st)
    assert ok, why
    assert why == ("stopped by hand (stop-best-fit, requested %s): no ensemble; %s"
                   % (req_raw["requested_utc"], stopped)), why


def test_stop_deleted_keys_are_the_specs(lind, no_tools):
    """O30.11: `stop_deleted` = {job, utc, accepted, attempts} (the spec's
    four keys), also for a deletion accepted at a later attempt."""
    stage, st, rec, root = _started(lind, no_tools, room=2)
    camp, sfold, root = lind.q("A2")
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0
    rec.plan = {"1001.fake": [False, True]}
    stage.poll(lind.cfg, st, rec)
    stage.poll(lind.cfg, st, rec)
    m = st["sub"]["members"]
    for k in ("1", "2"):
        assert sorted(m[k]["stop_deleted"]) == ["accepted", "attempts", "job", "utc"], \
            (k, m[k]["stop_deleted"])


def test_why_when_the_deletion_was_not_accepted(lind, no_tools):
    """O30.12: a member whose last job ended without a record is killed with
    why `stopped by the user (stop-best-fit)` when the stop deleted its job,
    `ended without a record after a stop request` otherwise. Here the
    scheduler does not accept the deletion of seed 1's job (it had ended by
    itself, pbs.delete's False) and the job is then seen ended: the stop did
    not delete it."""
    stage, st, rec, root = _started(lind, no_tools, room=2)
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0
    rec.plan = {"1001.fake": [False, False, False]}
    assert stage.poll(lind.cfg, st, rec) == "running"
    m = st["sub"]["members"]
    assert m["1"]["stop_deleted"]["accepted"] is False
    rec.end("1001.fake", 1)            # it ended on its own: not the stop's deletion
    rec.end("1002.fake", 271)          # deleted by the stop
    assert stage.poll(lind.cfg, st, rec) == "finished"
    assert STOP_KILLED in m["2"]["why"], m["2"]
    assert STOP_ENDED in m["1"]["why"], m["1"]["why"]


def test_start_under_a_request(lind, no_tools):
    """O30.10: the root created by the command (it holds only the request)
    and then the root holding the finalist's finalist_config.json and one
    member record: nothing submitted, members without a record cancelled,
    the one with a record ok, the stopped record, the poll finished, done."""
    camp, sfold, root = lind.q("A2")
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0 and os.listdir(root) == ["STOP_REQUEST.json"]
    stage = lind.stage("best_fit_A2")
    st = _new_st()
    rec = Rec(st, room=10)
    stage.start(lind.cfg, st, rec)
    assert rec.submitted == [] and rec.deleted == []
    m = st["sub"]["members"]
    assert all(m[str(k)]["status"] == "cancelled" for k in range(1, 11)), m
    assert os.path.isfile(os.path.join(root, "BEST_FIT_STOPPED.json"))
    assert os.path.isdir(root + "") and not os.path.lexists(root + ".set_aside1")  # O30.17
    st["status"] = "running"
    assert stage.poll(lind.cfg, st, rec) == "finished"
    ok, why = stage.verify(lind.cfg, st)
    assert ok and why.startswith("stopped by hand (stop-best-fit, requested "), why
    assert no_tools == []
    # the same with the finalist's own root and one member record
    shutil.rmtree(root)
    U.write_json(os.path.join(root, "finalist_config.json"), {"trial_id": TID, "config": {}})
    _record(root, 7, 4.25)
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0
    st = _new_st()
    rec = Rec(st, room=10)
    stage.start(lind.cfg, st, rec)
    m = st["sub"]["members"]
    assert rec.submitted == []
    assert m["7"]["status"] == "ok" and m["7"]["L"] == 4.25
    assert [m[str(k)]["status"] for k in range(1, 11) if k != 7] == ["cancelled"] * 9
    assert not os.path.lexists(root + ".set_aside1")
    obj = json.load(open(os.path.join(root, "BEST_FIT_STOPPED.json")))
    assert [x["status"] for x in obj["members"]][6] == "ok"


def test_request_of_another_trial_not_acted_on(lind, no_tools):
    """O30.8: a request naming another trial is not acted on (one line over
    two polls; the waiting members still submitted); replaced by the
    command, it is acted on at the next poll."""
    stage, st, rec, root = _started(lind, no_tools, room=2)
    U.write_json(os.path.join(root, "STOP_REQUEST.json"),
                 {"schema": "best_fit_stop/1", "requested_utc": "2026-11-28T10:00:00Z",
                  "finalist": OTHER, "user": "u", "host": "h"})
    rec.room = 1
    n_logs = len(rec.logs)
    stage.poll(lind.cfg, st, rec)
    stage.poll(lind.cfg, st, rec)
    want = ("best_fit_A2: the stop request %s names trial %s, not the finalist %s this best fit "
            "fits: not acted on" % (os.path.join(root, "STOP_REQUEST.json"), OTHER, TID))
    assert rec.logs[n_logs:].count(want) == 1, rec.logs[n_logs:]
    assert rec.deleted == [] and [r for _, r in rec.submitted][-1] == "member seed 3"
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0 and "replace" in last
    stage.poll(lind.cfg, st, rec)
    assert sorted(rec.deleted) == ["1001.fake", "1002.fake", "1003.fake"], rec.deleted


def test_unreadable_request_is_acted_on(lind, no_tools):
    """O30.8: a request that cannot be read is taken as one for the trial the
    stage fits."""
    stage, st, rec, root = _started(lind, no_tools, room=1)
    with open(os.path.join(root, "STOP_REQUEST.json"), "wb") as fh:
        fh.write(b"\x00" * 16)
    stage.poll(lind.cfg, st, rec)
    assert rec.deleted == ["1001.fake"], rec.deleted
    rec.end("1001.fake", 271)
    assert stage.poll(lind.cfg, st, rec) == "finished"
    assert stage.verify(lind.cfg, st)[0]


def test_regression_without_a_request(lind, no_tools):
    """O30.21 (the part this process can see): without a request, a member
    ended without a record is resubmitted (with --resume), the waiting ones
    are submitted as room comes, nothing is deleted, and no stopped record is
    written."""
    stage, st, rec, root = _started(lind, no_tools, room=2)
    rec.end("1001.fake", 271)
    rec.room = 5
    assert stage.poll(lind.cfg, st, rec) == "running"
    roles = [r for _, r in rec.submitted]
    assert roles[:2] == ["member seed 1", "member seed 2"]
    assert "member seed 1 resume" in roles, roles
    assert rec.deleted == []
    assert not os.path.exists(os.path.join(root, "BEST_FIT_STOPPED.json"))


# ------------------------------------------------------ done(s) and the root ---

def test_done_table(lind, giul):
    """O30.16: done(S8) and done(F_q) with BEST_FIT_STOPPED.json."""
    for proj, qname, stage_name in ((lind, "A2", "best_fit_A2"), (giul, None, "best_fit")):
        camp, sfold, root = proj.q(qname)
        stage = proj.stage(stage_name)
        sp = os.path.join(root, "BEST_FIT_STOPPED.json")
        req = {"schema": "best_fit_stop/1", "requested_utc": "2026-11-28T09:00:00Z",
               "finalist": TID, "user": "u", "host": "h"}
        U.write_json(sp, {"schema": "best_fit_stopped/1", "finalist": {"trial_id": TID},
                          "stop_request": req, "members": []})
        ok, why = stage.is_done(proj.cfg)
        assert not ok, (stage_name, why)                    # no SEARCH_COMPLETE.json yet
        _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
        ok, why = stage.is_done(proj.cfg)
        assert ok, (stage_name, why)
        assert why == "stopped by hand (stop-best-fit, requested 2026-11-28T09:00:00Z): no " \
                      "ensemble; %s" % sp, why
        U.write_json(sp, {"schema": "best_fit_stopped/1", "finalist": {"trial_id": OTHER},
                          "stop_request": req, "members": []})
        ok, why = stage.is_done(proj.cfg)
        assert not ok and OTHER in why and TID in why, why
        with open(sp, "wb") as fh:
            fh.write(b"garbage")
        ok, why = stage.is_done(proj.cfg)
        assert not ok and "BEST_FIT_STOPPED.json" in why, why
        # the artefact of record comes first (block 7 (i)): a complete fit of the finalist
        U.write_json(os.path.join(root, "BEST_FIT_COMPLETE.json"), {"finalist": {"trial_id": TID}})
        assert stage.is_done(proj.cfg)[0]


def test_root_followed(lind, no_tools):
    """O30.17: a stopped record of another trial, or an unreadable one, makes
    the root another finalist's (moved aside whole, every file kept); a
    STOP_REQUEST.json alone never does."""
    camp, sfold, root = lind.q("A2")
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    stage = lind.stage("best_fit_A2")
    for k, content in ((1, json.dumps({"finalist": {"trial_id": OTHER}}).encode()),
                       (2, b"\x00\x00")):
        os.makedirs(root)
        with open(os.path.join(root, "BEST_FIT_STOPPED.json"), "wb") as fh:
            fh.write(content)
        # the finalist's own finalist_config.json beside its member record, so that only
        # the stopped record can make the root another finalist's
        U.write_json(os.path.join(root, "finalist_config.json"), {"trial_id": TID})
        _record(root, 1, 9.0)
        before = dict((p, _sha256(os.path.join(root, p))) for p in
                      ("BEST_FIT_STOPPED.json", os.path.join("member_seed1", "A2_split1_seed1.json")))
        st = _new_st()
        rec = Rec(st, room=10)
        stage.start(lind.cfg, st, rec)
        aside = root + ".set_aside%d" % k
        assert os.path.isdir(aside), (k, os.listdir(os.path.dirname(root)))
        for p, h in before.items():
            assert _sha256(os.path.join(aside, p)) == h, p
        assert len(rec.submitted) == 10, rec.submitted        # fitted again (no request)
        shutil.rmtree(root)
    # the control: the same root with a stopped record of the FINALIST is kept
    os.makedirs(root)
    U.write_json(os.path.join(root, "BEST_FIT_STOPPED.json"), {"finalist": {"trial_id": TID}})
    U.write_json(os.path.join(root, "finalist_config.json"), {"trial_id": TID})
    assert stage.is_done(lind.cfg)[0]
    shutil.rmtree(root)
    # a request alone: kept, and acted on
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0
    st = _new_st()
    rec = Rec(st, room=10)
    stage.start(lind.cfg, st, rec)
    assert not os.path.lexists(root + ".set_aside3") and rec.submitted == []


def test_request_into_another_finalists_root(lind, no_tools):
    """The command accepts a request while the root holds a complete fit of
    another trial ("one naming another trial does not refuse: the start sets
    that root aside") and promises that the sequencer submits no member; the
    stage's start then moves that root aside. Spec reading: the request
    stands for the search's finalist, so the start submits nothing."""
    camp, sfold, root = lind.q("A2")
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    U.write_json(os.path.join(root, "BEST_FIT_COMPLETE.json"), {"finalist": {"trial_id": OTHER}})
    U.write_json(os.path.join(root, "finalist_config.json"), {"trial_id": OTHER})
    rc, last, jobs, out = _cli(lind, "A2")
    assert rc == 0 and last.startswith("STOP REQUESTED: best fit of search A2 (finalist %s)" % TID)
    stage = lind.stage("best_fit_A2")
    st = _new_st()
    rec = Rec(st, room=10)
    stage.start(lind.cfg, st, rec)
    assert os.path.isdir(root + ".set_aside1")                   # block 7 (i): moved aside
    assert rec.submitted == [], ("%d member job(s) submitted after a STOP REQUESTED"
                                 % len(rec.submitted))


def test_g_q_unchanged(no_tools, monkeypatch):
    """O30.18: G_q (best_fit_alt_<q>) does not act on a request in its root
    and is not done by a stopped record; its members are submitted."""
    sroot = U.tmpdir("spec_bfs_gq_")
    try:
        def mutate(d):
            q = d["synthetic"]["searches"][1]
            q["campaign"] = "S-A2"
            q["alt_best_fit"] = True
            d["synthetic"]["searches"] = [d["synthetic"]["searches"][0], q]
        path, d = U.synth_copy(sroot, mutate)
        cfg = C.load_config(path, synthetic_ok=True)
        q = d["synthetic"]["searches"][1]
        sfold = os.path.join(d["paths"]["tune_root"], q["name"], q["campaign"])
        _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), q["campaign"])
        alt_root = os.path.join(d["paths"]["runs_root"], q["name"], d["dataset"] + "_best_alt")

        def fake_tuner(cfg_, args, log_path=None, timeout=None):
            args = [str(a) for a in args]
            if args[0] == "finalists":
                arm = args[args.index("--arm") + 1]
                tid = TID if arm == "A2" else OTHER
                U.write_json(args[args.index("--out") + 1],
                             {"arm": arm, "finalists": [{"trial_id": tid, "config": {"lr": 1e-3},
                                                         "nll_rank_split": 1.0}]})
            if "--argv-file" in args:
                with open(args[args.index("--argv-file") + 1], "w") as fh:
                    fh.write("x\n")
            return ""

        monkeypatch.setattr(CM, "run_tuner", fake_tuner)
        stage = [s for s in S.default_graph(cfg) if s.name == "best_fit_alt_" + q["name"]][0]
        req = {"schema": "best_fit_stop/1", "requested_utc": "2026-11-28T09:00:00Z",
               "finalist": OTHER, "user": "u", "host": "h"}
        U.write_json(os.path.join(alt_root, "STOP_REQUEST.json"), req)
        U.write_json(os.path.join(alt_root, "BEST_FIT_STOPPED.json"),
                     {"finalist": {"trial_id": OTHER, "search_finalist": {"trial_id": TID}},
                      "stop_request": req})
        assert not stage.is_done(cfg)[0]
        st = _new_st()
        rec = Rec(st, room=99)
        stage.start(cfg, st, rec)
        n = len(d["best_fit"]["member_seeds"])
        assert len(rec.submitted) == n and rec.deleted == [], (rec.submitted, rec.logs[-5:])
    finally:
        shutil.rmtree(sroot, ignore_errors=True)


# ------------------------------------------------------------- the cores ---

def test_cores_after_the_stop(lind):
    """O30.22, O29.3, O1.3: the T30l arithmetic with the committed caps
    (A1 440, A2 and A5 148; resources.max_cores 444, driver 4): A1 holds 3
    trial jobs of 48 beside A2's and A5's three members each; once both best
    fits are done, A1 fits 9 jobs (432 cores) and not a tenth."""
    d = lind.d
    share = d["resources"]["max_cores"] - d["driver"]["ncpus"]
    assert share == 440
    caps = dict((q["name"], q["max_cores"]) for q in d["searches"])
    assert caps == {"A1": 440, "A2": 148, "A5": 148}
    work = d["paths"]["work_root"]
    os.makedirs(work)
    state = STT.State.new(work, d["dataset"], lind.path, _sha256(lind.path))
    n = [0]

    def add(stage, k):
        state.set_status(stage, "running")
        for _ in range(k):
            n[0] += 1
            state.add_job(stage, "%d.x" % n[0], "job", ["qsub"], ncpus=48)

    add("best_fit_A2", 3)
    add("best_fit_A5", 3)
    add("search_A1", 3)
    graph = dict((s.name, s) for s in S.default_graph(lind.cfg))
    grp = graph["search_A1"].core_group
    assert grp == (440, ("search_A1", "best_fit_A1"))
    sub = P.Submitter(PBS, state, "search_A1", lambda t: None, lind.cfg, group=grp)
    assert P.cores_in_flight(state)[0] == 9 * 48
    assert not sub.fits(48)                              # 432 + 48 > 440
    state.set_status("best_fit_A2", "done", "stopped by hand")
    state.set_status("best_fit_A5", "done", "stopped by hand")
    assert P.cores_in_flight(state)[0] == 3 * 48           # a done stage's jobs hold no cores
    k = 0
    while sub.fits(48):
        add("search_A1", 1)
        k += 1
        assert k < 20
    assert 3 + k == 9 and P.cores_in_flight(state)[0] == 432, (k, P.cores_in_flight(state))
    assert P.cores_in_flight(state, names=grp[1])[0] == 432


# --------------------------------------------------------- the status lines ---

def test_status_line(lind):
    """O30.19: best_fit_stop.status_line on A2's view."""
    view = dict(RU.search_views(lind.cfg))["A2"]
    camp, sfold, root = lind.q("A2")
    assert BFS.status_line(view) is None
    _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
    rc, last, jobs, out = _cli(lind, "A2")
    utc = json.load(open(os.path.join(root, "STOP_REQUEST.json")))["requested_utc"]
    assert BFS.status_line(view) == "stop requested %s (finalist %s)" % (utc, TID)
    U.write_json(os.path.join(root, "BEST_FIT_STOPPED.json"), {"finalist": {"trial_id": OTHER}})
    assert BFS.status_line(view) == "stop requested %s (finalist %s)" % (utc, TID)
    U.write_json(os.path.join(root, "BEST_FIT_STOPPED.json"), {"finalist": {"trial_id": TID}})
    assert BFS.status_line(view) == ("stop requested %s (finalist %s); stopped "
                                     "(BEST_FIT_STOPPED.json)" % (utc, TID))
    with open(os.path.join(root, "STOP_REQUEST.json"), "wb") as fh:
        fh.write(b"[1, 2]")
    line = BFS.status_line(view)
    assert line.startswith("stop requested ") and "not a JSON object" in line, line


def _running_state(proj, names):
    """A state in which the best fits of `names` run three members each
    (seeds 1-3 running, the others waiting), their searches done."""
    d = proj.d
    work = d["paths"]["work_root"]
    if not os.path.isdir(work):
        os.makedirs(work)
    state = STT.State.new(work, d["dataset"], proj.path, _sha256(proj.path))
    k = 0
    for q in names:
        camp, sfold, root = proj.q(q)
        _write_sc(os.path.join(sfold, "SEARCH_COMPLETE.json"), camp)
        U.write_json(os.path.join(root, "finalist_config.json"), {"trial_id": TID})
        state.set_status("search_" + q, "done", "SEARCH_COMPLETE")
        bf = "best_fit_" + q
        state.set_status(bf, "running")
        st = state.stage(bf)
        members = {}
        for seed in d["best_fit"]["member_seeds"]:
            members[str(seed)] = {"jobs": [], "resubmits": 0, "status": "waiting"}
        for seed in (1, 2, 3):
            k += 1
            jid = "%d.fake" % (5000 + k)
            state.add_job(bf, jid, "member seed %d" % seed, ["qsub"], ncpus=48)
            members[str(seed)]["jobs"] = [jid]
            members[str(seed)]["status"] = "running"
        st["sub"] = {"phase": "members", "members": members,
                     "finalist": {"trial_id": TID, "nll_search": 1.25, "identity": _identity(),
                                  "config_file": os.path.join(root, "finalist_config.json")}}
    state.save()
    return state


def test_status_and_dry_run_lines(lind):
    """O30.19, O30.20, O29.4, and the README's M5/M6 conditions: with the
    best fits of A2 and A5 running and a request for each, `status` and the
    dry run print `best fit <q>: stop requested ...` after the search lines,
    the dry run one `stop (block 30, amendment 6):` line per stopped best
    fit, A1's 440 and 9; no REFUSE, STOP: or FAILED line; nothing submitted;
    nothing moved."""
    _running_state(lind, ("A2", "A5"))
    for q in ("A2", "A5"):
        rc, last, jobs, out = _cli(lind, q)
        assert rc == 0, out
    spool = os.path.join(lind.root, "spool")
    env = U.env_with_fake_pbs(spool)
    before = U.tree_snapshot(lind.root)
    rc, out = U.run([U.PYTHON, os.path.join(U.PIPE, "pipeline.py"), "run", "--config", lind.path,
                     "--dry-run"], env=env, cwd=lind.root)
    assert rc == 0, out[-3000:]
    # the sequencer's log lines carry a local time prefix (`YYYY-mm-dd HH:MM:SS `)
    lines = [re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ", "", ln) for ln in out.splitlines()]
    for q in ("A2", "A5"):
        utc = json.load(open(os.path.join(lind.q(q)[2], "STOP_REQUEST.json")))["requested_utc"]
        assert "best fit %s: stop requested %s (finalist %s)" % (q, utc, TID) in lines, q
    stops = [ln for ln in lines if ln.strip().startswith("stop (block 30, amendment 6):")]
    assert len(stops) == 2, stops
    assert sum("a stop request stands" in ln for ln in lines) == 2
    assert "cores of search A1: at most 440 (searches[].max_cores); in flight 0 in 0 job(s)" in lines
    assert sum(("share at most 440 cores" in ln and ln.endswith("at most 9 job(s) of 48 cores at once"))
               for ln in lines) == 2, [ln for ln in lines if "440" in ln]
    assert not re.search(r"REFUSE|STOP:|FAILED", out), [l for l in lines
                                                         if re.search("REFUSE|STOP:|FAILED", l)]
    # the order: each best fit's line after its search's lines (search_lines)
    k_a2 = [i for i, ln in enumerate(lines) if ln.startswith("best fit A2: ")][0]
    k_c2 = [i for i, ln in enumerate(lines) if ln.startswith("cores of search A2: ")][0]
    assert k_a2 > k_c2
    after = U.tree_snapshot(lind.root)
    assert {k: v for k, v in after.items() if not k.startswith("spool")
            and not k.startswith("work_root")} == \
        {k: v for k, v in before.items() if not k.startswith("spool")
         and not k.startswith("work_root")}
    rc, out = U.run([U.PYTHON, os.path.join(U.PIPE, "pipeline.py"), "status", "--config",
                     lind.path], env=env, cwd=lind.root)
    assert rc == 0, out[-3000:]
    slines = [re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ", "", ln) for ln in out.splitlines()]
    assert sum(ln.startswith("best fit A") and "stop requested" in ln for ln in slines) == 2, \
        out[-3000:]
    assert _spool_jobs(spool) == []                         # nothing submitted


# ---------------------------------------------------------- swappability ---

def test_swappability_other_seeds_cores_and_a_null_configuration(no_tools):
    """Directive 2: the stop follows the configuration -- three member seeds
    in another order, 16-core members and A2 capped at 96 on a linddup copy;
    and S8 of a null configuration (a giulia copy): the members in
    `best_fit.member_seeds` order in the stopped record, the deletions, the
    end line of S8 under its own name `best_fit`."""
    def mutate(d):
        d["best_fit"]["member_seeds"] = [9, 2, 5]
        d["best_fit"]["ncpus"] = 16
        d["searches"][1]["max_cores"] = 96
    proj = Proj("linddup", mutate)
    try:
        stage, st, rec, root = _started(proj, no_tools, room=2)
        assert [r for _, r in rec.submitted] == ["member seed 9", "member seed 2"]
        rc, last, jobs, out = _cli(proj, "A2")
        assert rc == 0
        stage.poll(proj.cfg, st, rec)
        assert rec.deleted == ["1001.fake", "1002.fake"]
        rec.end("1001.fake", 271)
        rec.end("1002.fake", 271)
        assert stage.poll(proj.cfg, st, rec) == "finished"
        obj = json.load(open(os.path.join(root, "BEST_FIT_STOPPED.json")))
        assert [(m["seed"], m["status"]) for m in obj["members"]] == \
            [(9, "killed"), (2, "killed"), (5, "cancelled")]
    finally:
        proj.close()
    proj = Proj("giulia")
    try:
        stage, st, rec, root = _started(proj, no_tools, name="best_fit", room=1)
        rc, last, jobs, out = _cli(proj, None)
        assert rc == 0, out
        stage.poll(proj.cfg, st, rec)
        rec.end(rec.submitted[0][0], 271)
        assert stage.poll(proj.cfg, st, rec) == "finished"
        n = len(proj.d["best_fit"]["member_seeds"])
        ends = [ln for ln in rec.logs if ln.startswith("best_fit: BEST FIT STOPPED (stop-best-fit): ")]
        assert ends == ["best_fit: BEST FIT STOPPED (stop-best-fit): members ok 0, killed 1, "
                        "cancelled %d; no ensemble; %s" % (n - 1, os.path.join(root,
                                                                         "BEST_FIT_STOPPED.json"))]
        assert stage.verify(proj.cfg, st)[0]
    finally:
        proj.close()
