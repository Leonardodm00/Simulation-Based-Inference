#!/usr/bin/env python3
"""Smoke test of block E5: the pipeline from the tool (sbitool/pipeline_run.py;
specs/SPEC.md block E5, "Tests").

The runs are REAL: the pipeline's own entry point, sequencer and stages on
rec_fixture's reduced synthetic project, through the local runner. The default
mode stops the chain while it builds the banks (no training); the whole chain,
stopped once half way, gone on with, evaluated and loaded, runs with
SBITOOL_REAL_CHAIN=1.

Checks
    test_te5a_never_run    describe, estimate, problems, stop without a configuration, with one,
                           with one the pipeline refuses; without the evaluation's; the shipped linddup.json (its counts by
                           hand, its paths, the advice); nothing is written
    test_te5b_finished     describe and estimate on the fixture's finished run, against its files;
                           no time from another computer, configuration or an unfinished trial
    test_te5c_half_way     a state edited to a failed search and to a search half way
    test_te5l_starting     a live run that has begun no stage: the stage it is about to begin
    test_te5m_stop_early   stop while the sequencer has not reached its lock, and when it removed
                           the request as an old one
    test_te5d_dry          start until "dry": the report, a refusal of the pipeline raised
    test_te5e_detached     start from a process that then ends; found again here and through a new
                           engine; a second start refused, two at once too; stop: the sequencer
                           ends, what waits is deleted; a start stopped at once
    test_te5f_not_ours     a sequencer the tool did not start: asked, never killed; one elsewhere
    test_te5k_evaluation   the evaluation's stage in each state (never run, done, failed, half way,
                           running through the runner), the Problem of its missing or wrong
                           configuration, which prevents it alone; no marker leaves this computer
    test_te5g_job_folder   the bytes, the commands (each accepted by the pipeline), the refusals
    test_te5h_load         the fixture's run evaluated and loaded: bundle-check, the training step
                           of Network diagnostics; the same model again; a folder with its model
                           file; what is refused leaves the project as it was
    test_te5i_server       the seven methods through the server, `start` as a job
    test_te5j_chain        (SBITOOL_REAL_CHAIN=1) the chain alone, stopped once half way; then,
                           on a second project, everything to the evaluation's end, loaded with
                           no step in between

Run
    REC_FIXTURE=<a kept fixture> PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 \\
        flock /tmp/heavy.lock python3 -m sbitool.tests.test_smoke_tool_pipeline_run [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then every failure. Exit 1
        if a check failed or errored.

Not run here: a cluster; a computer with conda; a recorded data set's chain.

Pure ASCII, LF only.
"""

import json
import os
import re
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
for _p in (os.path.join(_REPO, "hpc", "pipeline", "evaluation"),
           os.path.join(_REPO, "hpc", "pipeline", "tests"), _REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import rec_fixture  # noqa: E402

from sbitool import pipeline_run as X  # noqa: E402
from sbitool import progress as PG  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import server_project as SP  # noqa: E402

LINDDUP = os.path.join(_REPO, "hpc", "pipeline", "projects", "linddup", "linddup.json")
SWITCH = "SBITOOL_REAL_CHAIN"
# The one limit of every wait for a real process: a machine under load is slow, not wrong. The
# module's own limits are raised to it (main), so that no check depends on them.
WAIT_S = 3600.0
DESCRIBE_KEYS = {"config", "work_root", "stages", "search", "running", "model", "last_report",
                 "models"}
_TMP, _RUNS = [], []


# ------------------------------------------------------------------ helpers
def _tmpdir(tag):
    d = os.path.realpath(tempfile.mkdtemp(prefix="sbitool_%s_" % tag))
    _TMP.append(d)
    return d


def _cleanup():
    for prj in _RUNS:                       # only what these checks started
        try:
            X.stop(prj)
            X._until(lambda: not _live_jobs(prj), WAIT_S)
        except Exception:
            traceback.print_exc()
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    rec_fixture.cleanup()


def _json(path):
    with open(path) as fh:
        return json.load(fh)


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="\n") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
    return path


def _files(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder)
                  for d, _s, fs in os.walk(folder) for f in fs)


def _new(tag, config=None):
    """A project, `config` (a path or a dict) as its config/pipeline.json."""
    prj = P.create(_tmpdir(tag), "prj")
    if isinstance(config, str):
        shutil.copyfile(config, prj.path_for("config", "pipeline.json"))
    elif config is not None:
        _write(prj.path_for("config", "pipeline.json"), config)
    return prj


def _with_eval(prj, out_root, **over):
    """The evaluation's configuration written into the project's config/ (the fixture's reduced
    values, a synthetic project read as recorded)."""
    d = rec_fixture.rec_eval_dict(out_root, **dict(dict(as_recorded=True,
                                                        sim_draw_rows_per_donor=None), **over))
    _write(prj.path_for("config", "synth_rec_eval.json"), d)
    return prj


def _tiny(root, one_search=True):
    """The fixture's configuration with its folders in `root` and this checkout's code."""
    d = _json(rec_fixture.fixture()["cfg"])
    d["paths"] = {k: _REPO if k == "sbi_dir" else os.path.join(root, k) for k in d["paths"]}
    if one_search:
        d["synthetic"]["searches"] = d["synthetic"]["searches"][:1]
    return d


def _copied_run(tag, edit=None):
    """(project, state): the fixture's state and trials copied to a folder of this test, the
    configuration's paths theirs, the state edited by edit(state)."""
    fix = _json(rec_fixture.fixture()["cfg"])["paths"]
    root = _tmpdir(tag)
    prj = _new(tag, _tiny(root, one_search=False))
    state = _json(os.path.join(fix["work_root"], "state.json"))
    state["config_sha256"] = X._sha256(X.config_path(prj))
    state["host"] = socket.gethostname()
    if edit:
        edit(state)
    _write(os.path.join(root, "work_root", "state.json"), state)
    shutil.copytree(fix["tune_root"], os.path.join(root, "tune_root"))
    return prj, state


def _refused(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except X.PipelineRefused as exc:
        return exc
    raise AssertionError("%s was not refused" % fn.__name__)


def _live_jobs(prj):
    return X._scheduler(prj, "qselect").split()


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def _wait(test, what):
    got = X._until(test, WAIT_S)
    assert got, "after %g s: %s" % (WAIT_S, what)
    return got


def _wait_end(prj):
    _wait(lambda: X._held_file(prj) is None, "the run has not ended")


def _wait_jobs(prj):
    _wait(lambda: not _live_jobs(prj), "a job that ran has not ended")


# ------------------------------------------------------------------ the checks
def test_te5a_never_run():
    prj = _new("te5a")
    before = _files(prj.folder)
    d = X.describe(prj)
    assert d == {"config": None, "work_root": None, "stages": [], "search": None,
                 "running": None, "last_report": None, "models": [],
                 "model": {"found": False, "path": None, "exported_utc": None}}, d
    e = X.estimate(prj)
    assert e["trials"] is None and e["seconds"] is None and "no pipeline file" in e["why_none"]
    for route in X.ROUTES:
        assert [p["severity"] for p in X.problems(prj, route)] == ["refuse"]
    assert _refused(X.start, prj).name == "Pipeline file"
    assert X.stop(prj) == {"stopped": False}
    assert _refused(X.problems, prj, "hpc").key == "route"
    assert _files(prj.folder) == before, "something was written"
    # the tiny project, never run
    root = _tmpdir("te5a_root")
    prj = _new("te5a", _tiny(root, one_search=False))
    before = _files(prj.folder)
    d = X.describe(prj)
    assert set(d) == DESCRIBE_KEYS and d["search"] is None and d["running"] is None
    assert [s["name"] for s in d["stages"]] == [
        "sim_bank", "real_bank_R0", "real_bank_R3", "search_S-A1", "best_fit_S-A1",
        "search_S-A2-R0", "best_fit_S-A2-R0", "best_fit_alt_S-A2-R0", "evaluation"], d["stages"]
    assert all((s["state"], s["jobs_done"], s["jobs_total"]) == ("not run", 0, 0)
               for s in d["stages"])
    # without the evaluation's configuration: named, with where it is looked for
    for route in X.ROUTES:
        p = X.problems(prj, route)[0]
        assert (p["name"], p["severity"], p["key"]) == (
            "The evaluation has no configuration", "refuse", X.EVAL_KEY), p
        assert prj.path_for("config", "synth_rec_eval.json") in p["what"], p
    assert os.path.isfile(os.path.join(_REPO, X.EVAL_EXAMPLE))
    assert _refused(X.start, prj).key == X.EVAL_KEY and X._out_dirs(prj) == []
    _with_eval(prj, os.path.join(root, "eval"))
    before = _files(prj.folder)
    probs = X.problems(prj)
    assert [(p["name"], p["severity"]) for p in probs] == [(X.ADVICE, "advise")], probs
    assert probs[0]["values"] == {"trials": 6, "epochs": 24, "seconds": None,
                                  "cores": max(1, os.cpu_count() - 1)}, probs[0]
    assert X.problems(prj, "cluster") == [] and os.listdir(root) == []
    assert _files(prj.folder) == before, "something was written"
    # the pipeline's own refusal, and a folder no one can make
    bad = _tiny(root)
    bad["search"]["gp_rounds"] = 0
    prj = _new("te5a", bad)
    probs = X.problems(prj)
    assert probs[0]["key"] == "search.gp_rounds" and probs[0]["severity"] == "refuse", probs
    assert X.describe(prj)["stages"] == [] and _refused(X.start, prj).key == "search.gp_rounds"
    # a saved search the pipeline refuses
    from sbitool import builder
    prj = _new("te5a", LINDDUP)
    s = _json(LINDDUP)
    block = {"searches": s["searches"], "search": {
        k: {i: v for i, v in s["search"][k].items() if not i.startswith("_")}
        if isinstance(s["search"][k], dict) else s["search"][k] for k in builder.SEARCH_KEYS}}
    builder.save_search(prj, block)
    path = prj.path_for("config", "search.json")
    saved = _json(path)
    saved["block"]["search"]["space_overrides"]["depth_exponent"] = [5, 3]
    _write(path, saved)
    want = builder.validate_search(prj, saved["block"])
    assert want and want[0] in X.problems(prj, "cluster"), X.problems(prj, "cluster")
    # the shipped recorded configuration: 3 searches of 50 + 20 x 10 trials of 20 epochs, 3
    # best fits of 10 members of 40 epochs
    e = X.estimate(prj)
    assert (e["trials"], e["epochs"], e["simulations"]) == (750, 750 * 20 + 3 * 10 * 40, None), e
    s["paths"]["sbix_dir"] = _tmpdir("sbix")        # once its bank is planned, the plan's count
    _write(os.path.join(s["paths"]["sbix_dir"], "export_windows", "linddup", "bank_plan.json"),
           {"n_rows": 442473})
    assert X.estimate(_new("te5a", s))["simulations"] == 442473
    if not os.path.exists("/davinci-1"):
        keys = {p["key"] for p in X.problems(prj) if p["name"] == "Paths"}
        assert {"paths.sbix_dir", "paths.work_root", "sim.sim_main", "real.cohort_map"} <= keys
    assert not [p for p in X.problems(prj, "cluster") if p["name"] == "Paths"]
    print("[TE5a] never run: nothing written; linddup.json 750 trials, 16200 epochs")


def test_te5b_finished():
    F = rec_fixture.fixture()
    prj = _new("te5b", F["cfg"])
    paths = _json(F["cfg"])["paths"]
    d = X.describe(prj)
    state = _json(os.path.join(paths["work_root"], "state.json"))
    assert [s["state"] for s in d["stages"]] == ["done"] * 8 + ["not run"], d["stages"]
    assert d["models"] == [{"name": n, "evaluated": False, "bundle": None}
                           for n in ("S-A1:A1", "S-A2-R0:A2", "S-A2-R0:A1")], d["models"]
    for s in d["stages"][:-1]:
        n = len(state["stages"][s["name"]]["jobs"])
        assert (s["jobs_done"], s["jobs_total"]) == (n, n), s
    nll = []
    for top, _dirs, files in os.walk(paths["tune_root"]):
        if os.path.basename(top) == "trials":
            nll += [_json(os.path.join(top, f))["nll"] for f in files]
    assert d["search"] == {"trials_done": len(nll), "trials_total": 6, "best": min(nll)}, d
    assert len(nll) == 6 and d["running"] is None and d["work_root"] == paths["work_root"]
    # the time, by hand on one core: every job after the other
    prj, state = _copied_run("te5b")
    w = {r: [j["walltime_s"] for s in state["stages"].values() for j in s["jobs"]
             if j["role"].startswith(r)] for r in ("trial ", "member ")}
    info = X._inspect(X.config_path(prj))
    est = X._estimate(info, 1)
    t, m = statistics.median(w["trial "]), statistics.median(w["member "])
    assert est == {"trials": 6, "epochs": 6 * 2 + 3 * 2 * 2, "simulations": 320, "cores": 1,
                   "seconds": 6 * t + 6 * m, "why_none": None}, est
    # on two: rounds of 2 and 1 trials take 2 turns, a best fit 1
    assert X._estimate(info, 2)["seconds"] == 2 * 2 * t + 3 * m
    assert "About" in X.problems(prj)[-1]["what"]

    def untimed(s):
        for st in s["stages"].values():
            for j in st["jobs"]:
                j["exit_status"] = 1
    for edit, why in ((lambda s: s.update(host="elsewhere"), "another computer"),
                      (lambda s: s.update(config_sha256="0" * 64), "configuration changed"),
                      (untimed, "no trial")):
        e = X.estimate(_copied_run("te5b", edit)[0])
        assert e["seconds"] is None and why in e["why_none"], e
    print("[TE5b] finished run: 8 stages, 6 trials, best %.4f; %g s on one core" % (
        min(nll), est["seconds"]))


def test_te5c_half_way():
    def failed(s):
        s["stages"]["search_S-A1"].update(status="failed", note="every trial failed")
        s["stages"].pop("best_fit_S-A1")

    def half(s):
        st = s["stages"]["search_S-A1"]
        st["status"] = "running"
        st["jobs"][-1].update(finished=False, exit_status=None)
        s["stages"].pop("best_fit_S-A1")
    prj, _s = _copied_run("te5c", failed)
    rows = {s["name"]: s for s in X.describe(prj)["stages"]}
    assert rows["search_S-A1"]["state"] == "failed"
    assert "every trial failed" in rows["search_S-A1"]["detail"]
    adv = [p for p in X.problems(prj) if p["name"] == "A stage failed"]
    assert len(adv) == 1 and "--retry search_S-A1" in adv[0]["what"]
    prj, _s = _copied_run("te5c", half)
    root = os.path.dirname(X.describe(prj)["work_root"])
    trials = os.path.join(root, "tune_root", "S-A1", "S-A1", "trials")
    os.remove(os.path.join(trials, sorted(os.listdir(trials))[0]))
    d = X.describe(prj)
    row = next(s for s in d["stages"] if s["name"] == "search_S-A1")
    # no sequencer and no job: it does not run, whatever the state file says
    assert (row["state"], row["jobs_done"], row["jobs_total"]) == ("not run", 4, 5), row
    assert "2 of 3 trials" in row["detail"] and "Stopped half way" in row["detail"], row
    assert d["search"]["trials_done"] == 5
    exc = _refused(X.load, prj, _run_folder(prj))
    assert exc.line == "the run is not finished" and "search_S-A1" in exc.what, exc
    # the same state with a sequencer that ticks
    lock = os.path.join(root, "work_root", "pipeline.lock")
    with open(lock, "w") as fh:
        fh.write("pid:%d %s 2026-01-01T00:00:00Z\n" % (os.getpid(), socket.gethostname()))
    d = X.describe(prj)
    assert next(s for s in d["stages"] if s["name"] == "search_S-A1")["state"] == "running"
    assert d["running"] == {"route": "local", "pid": os.getpid(), "out_dir": None,
                            "started_utc": "2026-01-01T00:00:00Z"}, d["running"]
    rec = X.progress_record(d)
    assert tuple(rec) == PG.RECORD_KEYS and rec["stage"] == "search_S-A1"
    assert (rec["stage_index"], rec["n_stages"], rec["done"], rec["total"]) == (4, 9, 5, 6), rec
    print("[TE5c] a failed stage, a search half way with and without its sequencer")


def _held_as(prj, until):
    """running.json locked by this process, as the detached run holds it."""
    fh = X._take(prj)
    fh.write(json.dumps({"route": "local", "pid": os.getpid(), "until": until, "cores": 1,
                         "started_utc": "2026-01-01T00:00:00Z", "out_dir": prj.folder}))
    fh.flush()
    return fh


def test_te5l_starting():
    def states(prj, until):
        with _held_as(prj, until):
            d = X.describe(prj)
        assert d["running"]["pid"] == os.getpid(), d["running"]
        assert X.describe(prj)["running"] is None
        return [(s["name"], s["detail"]) for s in d["stages"] if s["state"] == "running"], d
    never = _new("te5l", _tiny(_tmpdir("te5l_root")))
    for until in ("chain", "evaluation"):
        got, d = states(never, until)
        assert got == [("sim_bank", "starting")], got
        assert X.progress_record(d)["stage"] == "sim_bank"
    assert states(never, "dry")[0] == [], "a dry run begins no stage"
    assert "running" not in {s["state"] for s in X.describe(never)["stages"]}

    def half(s):
        s["stages"]["search_S-A1"]["status"] = "running"
        s["stages"].pop("best_fit_S-A1")
    assert states(_copied_run("te5l", half)[0], "chain")[0] == [("search_S-A1", "starting")]
    failed = _copied_run("te5l", lambda s: s["stages"]["search_S-A1"].update(status="failed"))[0]
    got, d = states(failed, "chain")
    assert got == [] and "failed" in {s["state"] for s in d["stages"]}, got
    done = _with_eval(_copied_run("te5l")[0], os.path.join(_tmpdir("te5l_eval"), "out"))
    assert states(done, "evaluation")[0] == [("evaluation", "starting")]
    assert states(done, "chain")[0] == [], "the evaluation was not asked for"
    print("[TE5l] a live run with no stage begun shows the one it is about to begin")


def test_te5m_stop_early():
    # a stand-in sequencer: it takes its lock late, removes the first request, obeys the second
    prj, _s = _copied_run("te5m")
    work = X.describe(prj)["work_root"]
    lock, req = os.path.join(work, "pipeline.lock"), os.path.join(work, "STOP_REQUEST")
    code = ("import os, socket, sys, time\nlock, req = sys.argv[1:]\ntime.sleep(8)\n"
            "open(lock, 'w').write('pid:%d %s 2026-01-01T00:00:00Z' % (os.getpid(), "
            "socket.gethostname()))\nfor k in range(2):\n    while not os.path.isfile(req):\n"
            "        time.sleep(0.05)\n    time.sleep(0.2)\n    os.remove(req)\nos.remove(lock)\n")
    fh = _held_as(prj, "chain")
    proc = subprocess.Popen([sys.executable, "-c", code, lock, req])

    def follow():                       # as the detached run: it ends when its sequencer has
        proc.wait()
        fh.close()
    t = threading.Thread(target=follow)
    try:
        with open(os.path.join(prj.folder, "sequencer.pid"), "w") as pid:
            pid.write("%d\n" % proc.pid)
        t.start()
        with mock.patch.object(X, "_end_own", side_effect=AssertionError("it was not asked")), \
                mock.patch.object(X, "STOP_AGAIN_S", 1.0):
            assert X.stop(prj) == {"stopped": True}
        assert proc.poll() == 0, "the sequencer survived the stop"
    finally:
        if proc.poll() is None:
            proc.kill()
        t.join()
    print("[TE5m] a sequencer slow to its lock, and one that dropped the request, both stopped")


def _run_folder(prj):
    d = _tmpdir("folder")
    shutil.copyfile(X.config_path(prj), os.path.join(d, "run.json"))
    return d


def test_te5d_dry():
    root = _tmpdir("te5d_root")
    prj = _new("te5d", _tiny(root))
    _RUNS.append(prj)
    seen = []
    got = X.start(prj, until="dry", cores=1, progress=seen.append)
    assert set(got) == {"route", "pid", "started_utc", "out_dir"} and got["route"] == "local"
    assert seen and all(tuple(r) == PG.RECORD_KEYS for r in seen)
    _wait_end(prj)
    d = X.describe(prj)
    rep = d["last_report"]
    assert d["running"] is None and rep["result"] == "PASS" and rep["local"] is True, rep
    assert [(s["name"], s["result"]) for s in rep["stages"]] == [
        ("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "NOT RUN")], rep
    assert not os.path.exists(os.path.join(root, "work_root")), "a dry run made the work root"
    # the pipeline's own refusal comes back from start: the configuration changed under a state
    prj, _s = _copied_run("te5d", lambda s: s.update(config_sha256="0" * 64))
    _RUNS.append(prj)
    exc = _refused(X.start, prj, until="chain", cores=1)    # its evaluation is not asked for
    assert exc.line.startswith("REFUSE: the configuration changed"), exc
    assert os.path.isfile(exc.what.split(": ")[-1])
    for kw, key in ((dict(until="smoke"), "until"), (dict(cores=0), "cores"),
                    (dict(cores=True), "cores"), (dict(route="cluster"), "route")):
        assert _refused(X.start, prj, **kw).key == key, kw
    print("[TE5d] the dry run in %.1f s; the pipeline's REFUSE line raised by start"
          % rep["stages"][1]["seconds"])


_STARTER = ("import json, sys\nfrom sbitool import project, pipeline_run\n"
            "print(json.dumps(pipeline_run.start(project.open(sys.argv[1]), 'local', 'chain', 1)))\n")


def test_te5e_detached():
    root = _tmpdir("te5e_root")
    prj = _new("te5e", _tiny(root))
    _RUNS.append(prj)
    # the "server" that starts it is a process that ends
    r = subprocess.run([sys.executable, "-c", _STARTER, prj.folder], cwd=_REPO, encoding="utf-8",
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=WAIT_S)
    assert r.returncode == 0, r.stderr[-3000:]
    run = json.loads(r.stdout)
    engine = SP.engines(P.open(prj.folder))["pipeline"]
    d = engine.describe()
    assert d["running"] == run and _pid_alive(run["pid"]), (d["running"], run)
    # whatever the sequencer has reached by now, a live run shows a stage that runs
    assert [s["state"] for s in d["stages"]].count("running") >= 1, d["stages"]
    _wait(lambda: any(s["jobs_total"] for s in engine.describe()["stages"]), "no job submitted")
    _wait(lambda: X._read_text(os.path.join(run["out_dir"], "sequencer.pid")).strip(), "no pid")
    seq = int(X._read_text(os.path.join(run["out_dir"], "sequencer.pid")))
    assert _pid_alive(seq) and os.getsid(seq) == seq
    assert os.getsid(run["pid"]) == run["pid"], "it shares its starter's terminal and signals"
    exc = _refused(X.start, prj, until="chain")
    assert exc.name == "A run is in progress" and len(X._out_dirs(prj)) == 1, exc
    # past the problems too: the lock itself refuses
    assert _refused(X._take, prj).name == "A run is in progress"
    _wait(lambda: X._scheduler(prj, "qselect", "-s", "Q").split(), "no job waits on 1 core")
    t0 = time.time()
    assert engine.stop() == {"stopped": True}
    dt = time.time() - t0
    assert not _pid_alive(seq) and X._held_file(prj) is None
    assert X._scheduler(prj, "qselect", "-s", "QHW").split() == [], "a job still waits"
    log = X._read_text(os.path.join(root, "work_root", "pipeline.log"))
    assert "stopped on request (STOP_REQUEST" in log and "PIPELINE DONE" not in log, log[-1500:]
    _wait_jobs(prj)
    d = X.describe(prj)
    assert d["running"] is None and "running" not in {s["state"] for s in d["stages"]}, d
    assert any("Stopped half way" in s["detail"] for s in d["stages"]), d["stages"]
    assert X.stop(prj) == {"stopped": False} and os.path.isdir(run["out_dir"])
    # stopped at once, wherever it is by then: no sequencer survives; two at once: one starts
    out = []

    def go():
        try:
            out.append(X._launch(prj, X.config_path(prj), None, "chain", 1))
        except X.PipelineRefused as exc:
            out.append(exc.name)
    threads = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(type(o).__name__ for o in out) == ["dict", "str"], out
    assert X.stop(prj) == {"stopped": True}
    # no sequencer is left to come up later; what already ran ends by itself
    assert not any(X._sequencer_alive(o) for o in X._out_dirs(prj))
    assert X._scheduler(prj, "qselect", "-s", "QHW").split() == []
    _wait_jobs(prj)
    assert X.describe(prj)["running"] is None
    print("[TE5e] a detached run found again after its starter ended; stopped in %.1f s" % dt)


def test_te5f_not_ours():
    prj, _s = _copied_run("te5f")
    work = X.describe(prj)["work_root"]
    other = subprocess.Popen(["sleep", "300"])
    try:
        lock = os.path.join(work, "pipeline.lock")
        with open(lock, "w") as fh:
            fh.write("pid:%d %s 2026-01-01T00:00:00Z\n" % (other.pid, socket.gethostname()))
        assert _refused(X.start, prj, until="chain").name == "A run is in progress"
        with mock.patch.object(X, "STOP_WAIT_S", 1.0):
            assert X.stop(prj) == {"stopped": False}
        assert other.poll() is None, "a process the tool did not start was killed"
        assert os.path.isfile(os.path.join(work, "STOP_REQUEST"))
        # a sequencer elsewhere: neither asked from here nor touched
        os.remove(os.path.join(work, "STOP_REQUEST"))
        with open(lock, "w") as fh:
            fh.write("job:12.server node7 2026-01-01T00:00:00Z\n")
        assert X.describe(prj)["running"]["route"] == "cluster"
        assert "not on this computer" in _refused(X.stop, prj).line
        assert not os.path.exists(os.path.join(work, "STOP_REQUEST"))
        assert not os.path.exists(os.path.join(work, "driver"))
        assert [(p["severity"], p["key"]) for p in X.problems(prj, "cluster")] == [
            ("advise", None), ("refuse", X.EVAL_KEY)]
        # its state not written for longer than the pipeline's own limit: it is gone
        old = time.time() - X.HEARTBEAT_S - 5
        os.utime(os.path.join(work, "state.json"), (old, old))
        assert X.describe(prj)["running"] is None
    finally:
        other.kill()
        other.wait()
    print("[TE5f] a foreign sequencer is asked, not killed; one on a cluster is left alone")


def test_te5g_job_folder():
    root = _tmpdir("te5g_root")
    cfg = _tiny(root)
    prj = _new("te5g", cfg)
    dest = os.path.join(_tmpdir("te5g_out"), "to cluster")
    paths = X.job_folder(prj, dest)
    assert paths == [os.path.join(dest, n) for n in ("synth.json", "COMMANDS.txt")], paths
    assert sorted(os.listdir(dest)) == ["COMMANDS.txt", "synth.json"]
    assert _json(paths[0]) == cfg
    shutil.copyfile(rec_fixture.fixture()["ecfg_as"],
                    prj.path_for("config", "synth_rec_eval.json"))
    more = X.job_folder(prj, dest + "2")
    assert [os.path.basename(p) for p in more] == ["synth.json", "synth_rec_eval.json",
                                                   "COMMANDS.txt"]
    for p in paths + more:
        with open(p, "rb") as fh:
            data = fh.read()
        assert max(data) < 128 and b"\r" not in data and data.endswith((b"\n", b"}")), p
    text = X._read_text(more[-1])
    run = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    at = [k for k, ln in enumerate(run) if "run_pipeline.sh" in ln]
    assert "--dry-run" in run[at[0]] and run[at[1]] == run[at[0]][:-len(" --dry-run")], run
    assert subprocess.run(["bash", "-n", more[-1]]).returncode == 0
    # the first commands, as the user runs them (the dry run; no cluster, no conda here)
    env = dict(os.environ, SKIP_CONDA="1")
    r = subprocess.run(["bash", "-c", "\n".join(run[:at[0] + 1])], cwd=dest + "2", env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    assert r.returncode == 0 and "DRY RUN -- nothing is submitted" in r.stdout, r.stdout[-2000:]
    # CRLF becomes LF; nothing is written over; what cannot travel is refused
    with open(X.config_path(prj), "rb") as fh:
        data = fh.read()
    with open(X.config_path(prj), "wb") as fh:
        fh.write(data.replace(b"\n", b"\r\n"))
    with open(X.job_folder(prj, dest + "3")[0], "rb") as fh:
        assert fh.read() == data
    before = _files(dest)
    for bad in (dest, "relative", None, os.path.join(dest, "a", "b")):
        assert _refused(X.job_folder, prj, bad).key == "dest", bad
    assert _files(dest) == before
    cfg["paths"]["sbi_dir"] = "/home/caf\u00e9/SBI"
    prj = _new("te5g", cfg)                      # ASCII in the file (an escape), not in the commands
    assert "plain ASCII" in _refused(X.job_folder, prj, dest + "4").line
    assert not os.path.exists(dest + "4")
    print("[TE5g] %d commands, ASCII and LF; the dry run accepted as written" % len(run))


def _evaluated(folder, cfg, names):
    """The pipeline's evaluation (blocks 35, 36) of the run of `cfg`, its configuration in `folder`."""
    import ev_rec_metrics
    import ev_rec_sample
    ecfg = rec_fixture.rec_eval_dict(os.path.join(_tmpdir("eval"), "out"), as_recorded=True,
                                     sim_draw_rows_per_donor=None)
    path = _write(os.path.join(folder, "synth_rec_eval.json"), ecfg)
    for name in names:
        ev_rec_sample.run(cfg, path, name, log=lambda t: None)
    lines = []
    ev_rec_metrics.compute(cfg, path, ncpus=1, log=lines.append)
    assert lines[-1].startswith("REC METRICS OK: "), lines[-5:]


def _check_loaded(prj, got, name, trials):
    from sbitool import bundle, diagnostics
    m = got["model"]
    assert m["ensemble"] == name and bundle.check(m["path"]) == [], got
    d = X.describe(prj)["model"]
    assert d["found"] and d["path"] == m["path"] and d["exported_utc"], d
    tr = diagnostics.training(prj)
    assert len(tr["members"]) == 2 and all(len(q["npe"]) == 2 for q in tr["members"])
    assert tr["search"]["n_trials"] == trials
    assert got["records"] == {"training": {"members": 2, "epochs": [2, 2]}, "search": {
        "trials": trials, "chosen": tr["search"]["chosen"]}}, got["records"]


def test_te5h_load():
    F = rec_fixture.fixture()
    prj = _new("te5h", F["cfg"])
    folder = _tmpdir("te5h_run")
    shutil.copyfile(F["cfg"], os.path.join(folder, "synth.json"))
    exc = _refused(X.load, prj, folder)
    assert exc.line == "the run has not been evaluated" and X.EVALUATION in exc.what, exc
    _evaluated(folder, F["cfg"], ["S-A1:A1", "S-A2-R0:A2"])
    before, seen = _files(folder), []
    exc = _refused(X.load, prj, folder, model="S-A2-R0:A1")     # there, not evaluated
    assert exc.key == "model" and exc.what == "The run has: S-A1:A1, S-A2-R0:A2.", exc
    assert X.describe(prj)["model"]["path"] is None
    got = X.load(prj, folder, progress=seen.append)
    assert _files(folder) == before and seen[-1]["stage"] == "records", "the folder is only read"
    assert got["model"]["exported"] and got["model"]["path"] == os.path.join(
        prj.folder, "exports", "synth_S-A1_A1.sbibundle"), got["model"]
    _check_loaded(prj, got, "S-A1:A1", 3)
    assert {p["severity"] for p in got["problems"]} == {"report"} and len(got["problems"]) == 2
    assert "1 more model: S-A2-R0:A2" in got["problems"][0]["line"], got["problems"]
    assert got["others"] == ["S-A2-R0:A2"]
    # the same run again: the same file, not a second one
    sha = X._sha256(got["model"]["path"])
    assert X.load(prj, folder)["model"]["path"] == got["model"]["path"]
    assert os.listdir(os.path.join(prj.folder, "exports")) == ["synth_S-A1_A1.sbibundle"]
    assert X._sha256(got["model"]["path"]) == sha
    # the other one, by its name; describe says which file is whose
    two = X.load(prj, folder, model="S-A2-R0:A2")
    _check_loaded(prj, two, "S-A2-R0:A2", 3)
    assert two["others"] == ["S-A1:A1"] and two["model"]["path"] != got["model"]["path"]
    shutil.copyfile(os.path.join(folder, "synth_rec_eval.json"),
                    prj.path_for("config", "synth_rec_eval.json"))
    assert X.describe(prj)["models"] == [
        {"name": "S-A1:A1", "evaluated": True, "bundle": got["model"]["path"]},
        {"name": "S-A2-R0:A2", "evaluated": True, "bundle": two["model"]["path"]},
        {"name": "S-A2-R0:A1", "evaluated": False, "bundle": None}], X.describe(prj)["models"]
    # the cluster's folder copied back: configuration, state and model file, no other path there
    back = _tmpdir("te5h_back")
    cfg = _json(F["cfg"])
    state = _json(os.path.join(cfg["paths"]["work_root"], "state.json"))
    cfg["paths"] = {k: "/no-such-cluster/" + k for k in cfg["paths"]}
    state["config_sha256"] = X._sha256(_write(os.path.join(back, "synth.json"), cfg))
    _write(os.path.join(back, "state.json"), state)
    prj2 = _new("te5h2")
    exc = _refused(X.load, prj2, back)
    assert exc.name == "The model file" and X.describe(prj2)["model"]["path"] is None, exc
    model = shutil.copy(got["model"]["path"], back)
    got2 = X.load(prj2, back)
    assert got2["model"]["path"] == model and got2["model"]["exported"] is False
    _check_loaded(prj2, got2, "S-A1:A1", 3)
    second = shutil.copy(two["model"]["path"], os.path.join(back, "a_first_by_name.sbibundle"))
    assert X.load(prj2, back, model="S-A2-R0:A2")["model"]["path"] == second
    assert "The run has: S-A1:A1, S-A2-R0:A2." == _refused(X.load, prj2, back, model="x").what
    got2 = X.load(prj2, back)           # the configuration's order, not the files'
    assert got2["model"]["path"] == model and got2["others"] == ["S-A2-R0:A2"], got2
    os.remove(second)
    # refused, the project's model as it was
    with open(os.path.join(back, "synth.json"), "a") as fh:
        fh.write("\n")
    assert "configuration is not in" in _refused(X.load, prj2, back).line
    assert "no pipeline run" in _refused(X.load, prj2, _tmpdir("te5h_empty")).line
    assert _refused(X.load, prj2, "relative").key == "folder"
    _write(os.path.join(back, "synth.json"), cfg)
    with open(model, "r+b") as fh:
        fh.seek(200)
        fh.write(b"\0" * 50)
    prj3 = _new("te5h3")
    assert "cannot be read" in _refused(X.load, prj3, back).line
    assert X.describe(prj3)["model"]["path"] is None
    print("[TE5h] exported, bundle-check without a problem, 2 members and 3 trials in Network "
          "diagnostics; loaded again, and from a cluster's folder")


def test_te5i_server():
    root = _tmpdir("te5i_root")
    prj = _new("te5i", _tiny(root))
    _RUNS.append(prj)
    token = "t" * 32
    app = S.create_app({}, token, port=5000, project=prj)
    c = app.test_client()
    head = {"X-Sbitool-Token": token, "Host": "127.0.0.1:5000", "X-Sbitool-Project": "1"}

    def ask(method, path, body=None, code=200):
        r = c.open(path, method=method, json=body, headers=head)
        assert r.status_code == code, (path, r.status_code, r.get_data(as_text=True)[:800])
        return r.get_json()

    def call(m, code=200, **a):
        got = ask("POST", "/api/call/pipeline/" + m, a, code)
        return got["result"] if code == 200 and "result" in got else got
    assert set(SP.ACCESS["pipeline"]) == {"describe", "estimate", "problems", "start", "stop",
                                          "job_folder", "load"}
    assert set(S.LONG["pipeline"]) == {"start", "load"}
    assert set(call("describe")) == DESCRIBE_KEYS and call("estimate")["trials"] == 3
    assert [p["severity"] for p in call("problems", route="local")] == ["refuse", "advise"]
    assert call("stop") == {"stopped": False}
    assert len(call("job_folder", dest=os.path.join(root, "out"))) == 2
    call("start", 400)

    def job(m, **a):
        got = ask("POST", "/api/jobs", {"engine": "pipeline", "method": m, "args": a}, 202)
        return _wait(lambda: (lambda j: j if j["state"] not in ("queued", "running") else None)(
            ask("GET", "/api/jobs/" + got["job"])), "the job")
    j = job("start", route="local", until="dry", cores=1)
    assert j["state"] == "done" and j["result"]["pid"], j
    assert tuple(sorted(j["progress"])) == tuple(sorted(PG.RECORD_KEYS)), j["progress"]
    j = job("load", folder=root)
    assert j["state"] == "failed" and j["problem"]["name"] == "The run's folder", j
    print("[TE5i] seven methods through the server; start and load are jobs")


def _exited(prj, code):
    """The id of a job of the project's own spool that ended with `code`."""
    env = X._runner_environment(prj, 1)
    script = os.path.join(_tmpdir("job"), "job.sh")
    with open(script, "w") as fh:
        fh.write("exit %d\n" % code)
    r = subprocess.run(["qsub", "-j", "oe", "-o", script + ".log", script], env=env,
                       stdout=subprocess.PIPE, encoding="utf-8", check=True)
    _wait_jobs(prj)
    return r.stdout.strip()


def test_te5k_evaluation():
    F = rec_fixture.fixture()
    prj = _new("te5k", F["cfg"])
    out = os.path.join(_tmpdir("te5k_eval"), "out")

    def row():
        d = X.describe(prj)
        assert d["stages"][-1]["name"] == "evaluation"
        return d["stages"][-1]
    assert row()["detail"] == "The evaluation has no configuration."
    # a configuration that would fail after the training is refused before it, and it alone
    for over, word in ((dict(n_post=41), "n_post must be a multiple of the 2 members"),
                       (dict(as_recorded=False), "as_recorded must be true"),
                       (dict(level=2), "level must be"), (dict(out_root="/no-such/x"), "out_root")):
        bad = dict(over)
        _with_eval(prj, bad.pop("out_root", out), **bad)
        probs = [p for p in X.problems(prj) if p["severity"] == "refuse"]
        assert probs and all(p["key"] == X.EVAL_KEY for p in probs), probs
        assert word in probs[0]["line"], (over, probs)
    _with_eval(prj, out)
    assert X.problems(prj)[0]["severity"] == "advise"
    assert (row()["state"], row()["jobs_total"], row()["detail"]) == ("not run", 0, "")
    # a sampling that failed, by its job's own exit status; one deleted before it started
    ledger = os.path.join(out, "jobs", "ledger.json")
    log = os.path.join(out, "jobs", "logs", "sample_S-A1_A1.log")
    os.makedirs(os.path.dirname(log))
    with open(log, "w") as fh:
        fh.write("EVAL JOB: x\nREFUSE: the oracle differs\n")
    _write(ledger, {"sample:S-A1:A1": {"job_id": _exited(prj, 3), "log": log}})
    r = row()
    assert (r["state"], r["jobs_done"], r["jobs_total"]) == ("failed", 1, 1), r
    assert "sample:S-A1:A1" in r["detail"] and "the oracle differs" in r["detail"], r
    _write(ledger, {"sample:S-A1:A1": {"job_id": "999.local", "log": log}})
    r = row()
    assert r["state"] == "not run" and "0 of 3 models sampled" in r["detail"], r
    # the real evaluation: the fixture's chain is done, so the detached run goes straight to it
    # (a copy of its state, for the chain's own part to write in)
    root = _tmpdir("te5k_root")
    fix = _json(F["cfg"])
    shutil.copytree(fix["paths"]["work_root"], os.path.join(root, "work_root"))
    fix["paths"]["work_root"] = os.path.join(root, "work_root")
    prj = _with_eval(_new("te5k", fix), out + "2")
    _RUNS.append(prj)
    state = _json(os.path.join(root, "work_root", "state.json"))
    state["config_sha256"] = X._sha256(X.config_path(prj))
    _write(os.path.join(root, "work_root", "state.json"), state)
    seen = []
    with mock.patch.dict(os.environ, {"ROADMAP_DISABLE": "0"}):
        run = X.start(prj, cores=1, progress=seen.append)
    assert row()["state"] == "running", row()      # "starting" at the least
    _wait(lambda: row()["jobs_total"] == 4, "3 samplings and the report submitted")
    assert _refused(X.start, prj).name == "A run is in progress"
    qsub = [v["qsub"] for v in _json(os.path.join(out + "2", "jobs", "ledger.json")).values()]
    assert all("ROADMAP_DISABLE=1" in ",".join(q) for q in qsub), "a marker would be pushed"
    # stopped: what waits is deleted, the sampling that runs ends, nothing is lost
    assert X.stop(prj) == {"stopped": True} and X._held_file(prj) is None
    assert X._scheduler(prj, "qselect", "-s", "QHW").split() == []
    _wait_jobs(prj)
    r = row()
    assert r["state"] == "not run" and "A new start goes on" in r["detail"], r
    run = X.start(prj, cores=2)
    _wait_end(prj)
    d = X.describe(prj)
    assert d["stages"][-1]["state"] == "done", d["stages"][-1]
    assert [(s["name"], s["result"]) for s in d["last_report"]["stages"]] == [
        ("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "PASS"), ("evaluation", "PASS")]
    assert d["last_report"]["result"] == "PASS" and all(m["evaluated"] for m in d["models"])
    got = X.load(prj, run["out_dir"], model="S-A2-R0:A1")       # with no step in between
    _check_loaded(prj, got, "S-A2-R0:A1", 3)
    assert got["others"] == ["S-A1:A1", "S-A2-R0:A2"]
    print("[TE5k] the evaluation: not run, refused, failed, running, stopped, done in %.0f s"
          % d["last_report"]["stages"][-1]["seconds"])


def _followed(prj):
    """The names of the stages seen running until the run ended."""
    seen = set()

    def ended():
        d = X.describe(prj)
        seen.update(s["name"] for s in d["stages"] if s["state"] == "running")
        return d["running"] is None
    _wait(ended, "the run has not ended")
    return seen


def test_te5j_chain():
    if os.environ.get(SWITCH) != "1":
        raise unittest.SkipTest("minutes: set %s=1" % SWITCH)
    cores = os.cpu_count()
    # (a) the chain alone, stopped once half way; no evaluation's configuration
    prj = _new("te5j", _tiny(_tmpdir("te5j_root")))
    _RUNS.append(prj)
    t0 = time.time()
    X.start(prj, until="chain", cores=cores)
    _wait(lambda: (X.describe(prj)["search"] or {}).get("trials_done"), "no trial")
    assert X.stop(prj) == {"stopped": True}
    mid = X.describe(prj)
    assert mid["running"] is None and 1 <= mid["search"]["trials_done"] <= 3, mid
    run = X.start(prj, until="chain", cores=cores)             # goes on from there
    assert "best_fit_S-A1" in _followed(prj)
    ta = time.time() - t0
    d = X.describe(prj)
    assert [s["name"] for s in d["last_report"]["stages"]] == ["smoke", "dry", "chain"]
    assert d["last_report"]["result"] == "PASS", d["last_report"]
    assert [s["state"] for s in d["stages"]] == ["done"] * (len(d["stages"]) - 1) + ["not run"]
    assert d["search"]["trials_done"] == 3 and not os.path.exists(
        os.path.join(run["out_dir"], X.EVAL_LOG)), "the evaluation ran unasked"
    est = X.estimate(prj)
    assert est["seconds"] and est["why_none"] is None, est
    assert "evaluated" in _refused(X.load, prj, run["out_dir"]).line
    # (b) everything, one start, then load
    root = _tmpdir("te5j_root")
    prj = _with_eval(_new("te5j", _tiny(root)), os.path.join(root, "evaluation"))
    _RUNS.append(prj)
    t0 = time.time()
    run = X.start(prj, cores=cores)
    seen = _followed(prj)
    tb = time.time() - t0
    assert {"search_S-A1", "evaluation"} <= seen, seen
    d = X.describe(prj)
    assert {s["state"] for s in d["stages"]} == {"done"}, d["stages"]
    _check_loaded(prj, X.load(prj, run["out_dir"]), "S-A1:A1", 3)
    assert X.describe(prj)["models"][0]["bundle"] == X.describe(prj)["model"]["path"]
    print("[TE5j] the chain, stopped and gone on with: %.0f s; one start to the evaluation's end: "
          "%.0f s (evaluation %.0f s), loaded at once; %d cores"
          % (ta, tb, d["last_report"]["stages"][-1]["seconds"], cores))


CHECKS = [(n, f) for n, f in sorted(globals().items()) if re.match(r"test_te5[a-z]_", n)]


def main():
    rows, bad, t0 = [], 0, time.time()
    only = set(sys.argv[1:])
    X.START_WAIT_S = X.STOP_WAIT_S = WAIT_S
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(1))
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-4000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-4000:], time.time() - t1))
    finally:
        _cleanup()
    print("| check | result | seconds |\n|---|---|---|")
    for name, res, _msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, _dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(r[1] == "PASS" for r in rows), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
