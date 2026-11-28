"""End to end through the real entry point (step 6 of the tester's procedure)
for block 30's amendment 6: `pipeline.py run` on the stand-in davinci
(hpc/pipeline/tests/standin.py: the Sbi-extractor checkout's real bank tools,
the fake PBS; the real tuner and runner in the jobs) with a recorded
configuration v11 whose `searches` list holds A1 (S-A1) and A2 (S-A2-only),
each capped at one core (block 29's suite's stand-in project); while A2's
best fit has a member job queued or running, `pipeline.py stop-best-fit
--search A2`. Trains: run it alone.

Oracles (from the spec; the report's O30.x):
  E6.1 the run ends PIPELINE DONE (exit 0); best_fit_A2 `done` with the
       reason `stopped by hand (stop-best-fit, requested <utc>): no ensemble;
       <root>/BEST_FIT_STOPPED.json`; no BEST_FIT_COMPLETE.json and no
       ensemble_nll.json in A2's root (O30.13, O30.16);
  E6.2 BEST_FIT_STOPPED.json: the search's finalist, the request acted on,
       the two members in seed order, each with at most one job (nothing
       resubmitted), the waiting one cancelled; the counts of the end line
       those of the members' statuses (O30.12, O30.14, O30.15);
  E6.3 A1's search and best fit unaffected: ended_by rounds, M = 2, L_bar
       finite and equal to -(1/n) sum_i [logsumexp_m(-l_{m,i}) - log M] of
       the members' per-row NLLs (sec. 2.3), recomputed here with scipy;
  E6.4 `status` prints `best fit A2: stop requested <utc> (finalist <tid>);
       stopped (BEST_FIT_STOPPED.json)` and A2's cores in flight 0; a second
       `stop-best-fit --search A2` is refused with nothing written; a re-run
       submits nothing and ends PIPELINE DONE (O30.2, O30.16, O30.19);
  E6.5 every number in the outputs finite; the files pure ASCII.
"""

import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
import pytest

import _spec_util as U

pytest.importorskip("torch")
pytest.importorskip("sbi")
pytest.importorskip("skopt")

sys.path.insert(0, U.PTESTS)

TS = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ")


def _strip(out):
    return [TS.sub("", ln) for ln in out.splitlines()]


def _spool_jobs(spool):
    return sorted(f for f in os.listdir(spool) if re.match(r"^\d+\.json$", f)) \
        if os.path.isdir(spool) else []


def _l_bar_from_members(bf_root):
    from scipy.special import logsumexp
    files = sorted(glob.glob(os.path.join(bf_root, "member_seed*", "*_perrow.npz")))
    ls = []
    for f in files:
        with np.load(f, allow_pickle=False) as z:
            ls.append(np.asarray(z["nll"], dtype=np.float64))
    L = np.stack(ls)
    M = L.shape[0]
    return float(-np.mean(logsumexp(-L, axis=0) - math.log(M))), M, L.shape[1]


def test_e6_stop_best_fit_through_the_entry_point():
    import test_smoke_runs as TR
    root = U.tmpdir("spec_e2e_bfs_")
    try:
        path, cfg, env = TR._standin_project(root)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        p = cfg["paths"]
        ds = cfg["dataset"]
        spool = env["FAKE_PBS_SPOOL"]
        a2_fold = os.path.join(p["tune_root"], "A2", "S-A2-only")
        a2_root = os.path.join(p["runs_root"], "A2", ds + "_best")
        a1_root = os.path.join(p["runs_root"], "A1", ds + "_best")
        state_path = os.path.join(p["work_root"], "state.json")
        pl = [U.PYTHON, os.path.join(U.PIPE, "pipeline.py")]
        proc = subprocess.Popen(pl + ["run", "--config", path, "--poll-seconds", "0.5"],
                                cwd=root, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True)
        t0 = time.time()
        stop_out = None
        seen = None
        while time.time() - t0 < 2400 and proc.poll() is None:
            try:
                stt = json.load(open(state_path))
            except (OSError, ValueError):
                stt = None
            bf = (stt or {}).get("stages", {}).get("best_fit_A2", {})
            mem = (bf.get("sub") or {}).get("members", {})
            run = [k for k, m in mem.items() if m.get("status") == "running" and m.get("jobs")]
            if bf.get("status") == "running" and run:
                seen = dict((k, dict(m)) for k, m in mem.items())
                r = subprocess.run(pl + ["stop-best-fit", "--config", path, "--search", "A2"],
                                   cwd=root, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
                stop_out = r.stdout
                assert r.returncode == 0, stop_out
                break
            time.sleep(0.3)
        out, _ = proc.communicate(timeout=3000)
        assert stop_out is not None, "A2's best fit was never seen running:\n" + out[-4000:]
        lines = _strip(out)
        # E6.1
        assert proc.returncode == 0 and "PIPELINE DONE: every stage done or skipped" in out, \
            out[-6000:]
        sc = json.load(open(os.path.join(a2_fold, "SEARCH_COMPLETE.json")))
        tid = sc["finalist"]["trial_id"]
        assert _strip(stop_out)[-1] == (
            "STOP REQUESTED: best fit of search A2 (finalist %s); at its next tick (every "
            "driver.poll_seconds) the sequencer deletes the running member jobs, submits none and "
            "ends the stage without an ensemble" % tid), stop_out
        req = json.load(open(os.path.join(a2_root, "STOP_REQUEST.json")))
        stopped = os.path.join(a2_root, "BEST_FIT_STOPPED.json")
        stt = json.load(open(state_path))
        bf = stt["stages"]["best_fit_A2"]
        assert bf["status"] == "done", bf["status"]
        want = ("stopped by hand (stop-best-fit, requested %s): no ensemble; %s"
                % (req["requested_utc"], stopped))
        assert bf["note"] == want, bf["note"]
        assert "best_fit_A2: done: " + want in lines
        assert not os.path.exists(os.path.join(a2_root, "BEST_FIT_COMPLETE.json"))
        assert not os.path.exists(os.path.join(a2_root, "ensemble_nll.json"))
        # E6.2
        raw = open(stopped, "rb").read()
        raw.decode("ascii")
        rec = json.loads(raw.decode("ascii"))
        assert rec["schema"] == "best_fit_stopped/1" and rec["finalist"]["trial_id"] == tid
        assert rec["stop_request"] == req and rec["dataset"] == ds
        members = rec["members"]
        assert [m["seed"] for m in members] == cfg["best_fit"]["member_seeds"]
        statuses = [m["status"] for m in members]
        assert set(statuses) <= set(["ok", "killed", "cancelled"]), statuses
        assert all(len(m["jobs"]) <= 1 for m in members), members      # nothing resubmitted
        waiting_then = [k for k, m in seen.items() if m.get("status") == "waiting"]
        for k in waiting_then:
            assert statuses[int(k) - 1] == "cancelled", (k, statuses)
        for m in members:
            if m["status"] == "killed":
                assert m["stop_deleted"] and m["stop_deleted"]["job"] == m["jobs"][-1], m
        end = [ln for ln in lines if ln.startswith("best_fit_A2: BEST FIT STOPPED (stop-best-fit): ")]
        assert len(end) == 1, end
        assert end[0] == ("best_fit_A2: BEST FIT STOPPED (stop-best-fit): members ok %d, killed %d, "
                          "cancelled %d; no ensemble; %s"
                          % (statuses.count("ok"), statuses.count("killed"),
                             statuses.count("cancelled"), stopped)), end
        assert sum(ln.startswith("best_fit_A2: stop requested ") for ln in lines) == 1
        # the fake PBS: every A2 member job recorded once; a deleted job ended (271 or unrun)
        recs = [json.load(open(os.path.join(spool, f))) for f in _spool_jobs(spool)]
        a2_jobs = [r for r in recs if a2_root in json.dumps(r)]
        assert len(a2_jobs) == sum(len(m["jobs"]) for m in members), (len(a2_jobs), members)
        # E6.3
        sc1 = json.load(open(os.path.join(p["tune_root"], "A1", "S-A1", "SEARCH_COMPLETE.json")))
        bf1 = json.load(open(os.path.join(a1_root, "BEST_FIT_COMPLETE.json")))
        assert sc1["ended_by"] == "rounds" and bf1["finalist"]["trial_id"] == \
            sc1["finalist"]["trial_id"]
        lb, M, n = _l_bar_from_members(a1_root)
        assert M == 2 and math.isfinite(lb)
        # 1e-9: float64 sums of the same per-row float64 NLLs, in another order
        assert abs(lb - bf1["ensemble"]["L_bar"]) < 1e-9, (lb, bf1["ensemble"]["L_bar"])
        assert stt["stages"]["best_fit_A1"]["status"] == "done"
        # E6.4
        r = subprocess.run(pl + ["status", "--config", path], cwd=root, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=300)
        slines = _strip(r.stdout)
        assert ("best fit A2: stop requested %s (finalist %s); stopped (BEST_FIT_STOPPED.json)"
                % (req["requested_utc"], tid)) in slines, r.stdout[-3000:]
        assert "cores of search A2: at most 1 (searches[].max_cores); in flight 0 in 0 job(s)" \
            in slines, r.stdout[-3000:]
        n_jobs = len(_spool_jobs(spool))
        before = U.tree_snapshot(a2_root)
        r = subprocess.run(pl + ["stop-best-fit", "--config", path, "--search", "A2"], cwd=root,
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        last = r.stdout.strip().splitlines()[-1]
        assert r.returncode == 2 and last.startswith("REFUSED: ") and \
            last.endswith("; nothing was written"), r.stdout
        assert U.tree_snapshot(a2_root) == before
        r = subprocess.run(pl + ["run", "--config", path, "--poll-seconds", "0.5"], cwd=root,
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=600)
        assert r.returncode == 0 and "PIPELINE DONE" in r.stdout, r.stdout[-3000:]
        assert len(_spool_jobs(spool)) == n_jobs                 # nothing submitted again
        # E6.5
        for f in (stopped, os.path.join(a2_root, "STOP_REQUEST.json"), state_path):
            open(f, "rb").read().decode("ascii")
        for m in members:
            if m["L"] is not None:
                assert math.isfinite(m["L"]), m
        print("E6: members %s; deleted %s; A1 L_bar %.12f (n %d)"
              % (statuses, [m.get("stop_deleted") for m in members], bf1["ensemble"]["L_bar"], n))
    finally:
        shutil.rmtree(root, ignore_errors=True)
