"""Smoke test for records -- Block H2 in specs/GCREDITS_TIMINGS.md.

The readers of hpc/gcredits/records.py run on a synthetic davinci tree built
in a temporary folder from the formats their writers use (each file below
cites the writer's file and line), first without PBS records (qstat None)
and then with records parsed from synthetic `qstat -x -f` texts, as
harvest.py calls them. A check that does not apply raises
unittest.SkipTest("<reason>"), so the summary shows why it was skipped.

Checks, from the strongest oracle to the weakest
    test_known_answer   the sums and ratios of the synthetic tree, by hand
    test_reference      the same quantities by an independent route
                        (brute-force job selection, csv + numpy, datetime
                        arithmetic with fixed offsets, numpy statistics)
    test_convergence    skipped: not a discretisation
    test_invariants     ratios times denominators give numerators; every
                        None has a why; min <= median <= max; read-only
                        (the trees before and after are the same)
    test_contract       the keys of every report, of stage_jobs and of the
                        rows; the rows' item order G3, G5, G6, G7, G8
    test_determinism    two harvests of one tree give identical output
    test_edge_cases     missing and malformed files: None plus a why, never
                        an exception; PBS records purged; keep_root

Run
    python3 hpc/gcredits/tests/test_smoke_records.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest hpc/gcredits/tests -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/gcredits/tests/artifacts/<check name>.npz

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import csv
import datetime
import importlib.metadata
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))

import gc_common as GC  # noqa: E402
import records as H2  # noqa: E402

SEED = 12345  # no randomness in the readers; kept for the template's runner
REPORT_PACKAGES = ("numpy",)
ARTIFACT_DIR = HERE / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run

# float64 sums of at most a few dozen values of order 1e5: exact to ~1e-12
RTOL = 1e-12

# fixed epoch times (no clock in the tree): the bank's two rounds
T_ROUND0 = 1793000000.0
T_ROUND1 = T_ROUND0 + 86400.0


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=RTOL, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure."""
    actual = np.asarray(actual, dtype=float)
    expected = np.asarray(expected, dtype=float)
    try:
        assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    except AssertionError:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        path = ARTIFACT_DIR / f"{safe_name}.npz"
        np.savez(path, actual=actual, expected=expected)
        _SAVED_ARTIFACTS.append(path)
        raise


def _write(path, text, mtime=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def _write_json(path, obj, mtime=None):
    return _write(path, json.dumps(obj, indent=1, sort_keys=True) + "\n", mtime)


def _qsub_line(name, queue, ncpus, mem, walltime, log, argv_file, workdir):
    """hpc/pipeline/stages/common.py:179-191 (qsub_line): run_argv.pbs."""
    v = ("ARGV_FILE=%s,ENV_NAME=sbi_env,WORKDIR=%s,SKIP_CONDA=0,JOBS_DIR=/x/jobs,"
         "WORK_ROOT=/x/work,CHAIN_NAME=pl_x,ROLE=stage,AVOID_FILE=/x/avoid,AVOID_HOLD_S=600"
         % (argv_file, workdir))
    return ["qsub", "-N", name, "-q", queue, "-l", "select=1:ncpus=%d:mem=%s" % (ncpus, mem),
            "-l", "walltime=%s" % walltime, "-j", "oe", "-o", log, "-v", v,
            "/x/SBI/hpc/pipeline/jobs/run_argv.pbs"]


def _qsub_line_device(name, ncpus, ngpus, mem, walltime, log, argv_file, workdir):
    """hpc/pipeline/stages/common.py:218-223 (qsub_line_device): device_check.pbs."""
    v = ("MODE=argv,ENV_NAME=sbi_gpu,REPO=/x/SBI,ARGV_FILE=%s,WORKDIR=%s,SKIP_CONDA=0,"
         "WORK_ROOT=/x/work" % (argv_file, workdir))
    return ["qsub", "-N", name, "-q", "gpu", "-l",
            "select=1:ncpus=%d:ngpus=%d:mem=%s" % (ncpus, ngpus, mem),
            "-l", "walltime=%s" % walltime, "-j", "oe", "-o", log, "-v", v,
            "/x/SBI/hpc/joint/stage3/jobs/device_check.pbs"]


def _job(jid, role, cmd, log, finished=True, exit_status=0, walltime_s=None, host=None,
         ncpus=None):
    """One job record: hpc/pipeline/state.py:153-167 (add_job: id, role,
    submitted_utc, cmd, log, finished, exit_status, walltime_s, ncpus), then
    the poll's fields (stages/__init__.py:228-242; best_fit.py:813-822,
    bank.py:533-546, inputs.py:144-156: finished, exit_status, walltime_s,
    state, host)."""
    j = {"id": jid, "role": role, "submitted_utc": "2026-11-20T08:00:00Z", "cmd": list(cmd),
         "log": log, "finished": bool(finished), "exit_status": exit_status if finished else None,
         "walltime_s": walltime_s if finished else None}
    if ncpus is not None:
        j["ncpus"] = int(ncpus)
    if finished:
        j["state"] = "F"
        j["host"] = host
    return j


def _runner_record(seed, split_seed, passes, epochs, vals, n_train, n_sel, L):
    """hpc/joint/stage3/run_joint_arms.py:1258-1293 (the record), :1291
    ("config": vars(args), whose `epochs` is --epochs, :255); the history
    entries of hpc/joint/stage2/joint_train.py:353-366."""
    hist = []
    for e, v in enumerate(vals):
        hist.append({"epoch": e, "npe": v + 0.1, "dsn": 0.1, "rep": 0.05, "T": float("nan"),
                     "p_eff": float("nan"), "n_p_eff_invalid": 0, "ramp": None, "val_npe": v})
    return {"arm": "A1", "seed": seed, "split_seed": split_seed, "split_fracs": [0.85, 0.1, 0.05],
            "passes": passes, "n_train": n_train, "n_sel": n_sel, "n_report": 900, "L": L,
            "L0": 5.0, "val_npe": vals[-1], "threads": 48, "steps_per_epoch_effective": 100,
            "loader": {"buffer_shards": 4, "n_shards": 10, "streamed": True},
            "history": hist,
            "config": {"epochs": epochs, "passes": passes, "seed": seed, "split_seed": split_seed}}


def _epoch_lines(epochs):
    """hpc/joint/stage2/joint_train.py:396-400 (printed by the runner)."""
    return "".join("epoch %2d | npe %.4f | dsn %.4f | rep %.4f | T %.3f vs p_eff %.3f | "
                   "ramp %s | val %s\n" % (e, 3.0, 0.1, 0.05, float("nan"), float("nan"),
                                          None, "%.4f" % 2.5) for e in epochs)


def _device_check_log(host, jid, choice_line):
    """hpc/joint/stage3/jobs/device_check.pbs:60-64 (host, job), :97 or :81
    (the gpu choice), :50 (the last line)."""
    return ("host             : %s\n"
            "job              : %s  queue gpu\n"
            "mode             : argv\n"
            "%s\n"
            "conda env        : sbi_gpu  (/x/bin/python3)\n"
            "command          : 30 argument(s) from /x.argv\n"
            "%s"
            "gpu at the end   : 0 other process(es) on GPU-abc\n"
            "DEVICE_CHECK EXIT: 0\n" % (host, jid, choice_line, _epoch_lines(range(2))))


def _gpu_csv(rows):
    """device_check.pbs:132: nvidia-smi --query-gpu=timestamp,index,
    utilization.gpu,memory.used --format=csv -l 5 (every GPU of the node)."""
    out = ["timestamp, index, utilization.gpu [%], memory.used [MiB]"]
    for i, (idx, u, m) in enumerate(rows):
        out.append("2026/11/27 10:%02d:%02d.000, %d, %d %%, %d MiB"
                   % (i // 12, (i % 12) * 5, idx, u, m))
    return "\n".join(out) + "\n"


def _qstat_text(jid, walltime=None, cput=None, mem=None, ncpus_used=None, ncpus_req=None,
                exit_status=None):
    """A `qstat -x -f` record (parsed by gc_common.parse_qstat_text, as
    hpc/pipeline/pbs.py parse_qstat parses it)."""
    lines = ["Job Id: %s" % jid, "    job_state = F"]
    for k, v in (("resources_used.cput", cput), ("resources_used.mem", mem),
                 ("resources_used.ncpus", ncpus_used), ("resources_used.walltime", walltime),
                 ("Resource_List.ncpus", ncpus_req), ("Exit_status", exit_status)):
        if v is not None:
            lines.append("    %s = %s" % (k, v))
    return "\n".join(lines) + "\n"


# ------------------------------------------------------- the davinci tree ---

def build_tree(base):
    """The synthetic davinci tree under `base` (a temporary folder): returns
    {"cfg", "state", "paths", "qstat"}; the expected values are in the
    checks below. Paths are rooted at <base>/home as davinci's at
    /davinci-1/home/ldellamea; the LindDUPCoarse best fit sits under
    keep_root only (gc_common.resolve, sec. 2)."""
    home = os.path.join(base, "home")
    keep = os.path.join(home, "gcredits", "keep")
    cfg = {"home": home, "keep_root": keep}
    P = {"home": home, "keep": keep}

    # ---- the search (stage search_A1): sub.trials, search.py:461 and :517-521
    camp = os.path.join(home, "tune_joint_linddup", "A1", "S-A1")
    tj = os.path.join(camp, "jobs")
    A, B, C, D, E = ("a" * 32, "b" * 32, "c" * 32, "d" * 32, "e" * 32)

    def tjob(jid, tid, n, **kw):
        log = os.path.join(tj, "%s.%d.log" % (tid, n))
        line = _qsub_line("t_" + tid[:12], "cpu", 48, "160gb", "120:00:00", log,
                          os.path.join(tj, "%s.%d.argv" % (tid, n)), "/x/stage4")
        return _job(jid, "trial %s%s" % (tid[:12], " resume" if n else ""), line, log, **kw)

    search_jobs = [
        _job("100.pbs", "gate_b512", ["qsub", "-l", "select=1:ncpus=48:mem=160gb"], None,
             walltime_s=50.0, host="n0"),
        tjob("101.pbs", A, 0, walltime_s=1000.0, host="n1"),
        tjob("102.pbs", A, 1, walltime_s=2500.0, host="n2"),
        tjob("103.pbs", B, 0, walltime_s=None, host="n3", exit_status=None),
        tjob("104.pbs", C, 0, finished=False),
        tjob("105.pbs", E, 1, walltime_s=700.0, host="n5"),
    ]
    trials = {A: {"round": 0, "jobs": ["101.pbs", "102.pbs"], "resubmits": 1, "status": "ok"},
              B: {"round": 0, "jobs": ["103.pbs"], "resubmits": 0, "status": "failed"},
              C: {"round": 1, "jobs": ["104.pbs"], "resubmits": 0, "status": "running"},
              D: {"round": 1, "jobs": [], "resubmits": 0, "status": "cancelled"},
              E: {"round": 1, "jobs": [], "resubmits": 0, "status": "ok"}}

    # ---- the CPU best fit (stage best_fit_A1): best_fit.py:447-533, 776-789
    bf = os.path.join(home, "runs", "linddup", "A1", "linddup_best")
    bj = os.path.join(bf, "jobs")
    P["bf_cpu"] = bf

    def mjob(jid, k, n, **kw):
        log = os.path.join(bj, "member_seed%d.%d.log" % (k, n))
        line = _qsub_line("bf_linddu_s%d" % k, "cpu", 48, "160gb", "120:00:00", log,
                          os.path.join(bj, "member_seed%d.%d.argv" % (k, n)), "/x/stage4")
        return _job(jid, "member seed %d%s" % (k, " resume" if n else ""), line, log, **kw)

    _write_json(os.path.join(bf, "member_seed1", "joint_A1_seed1.json"),
                _runner_record(1, 0, 20.0, 10, [5.0, 4.0, 3.5, 3.2, 3.0, 3.1, 3.05, 3.3],
                               100000, 12000, 3.1))
    _write(os.path.join(bf, "member_seed1", "joint_A1_seed1_probe.json"), "{}\n")
    _write_json(os.path.join(bf, "member_seed2", "joint_A1_seed2.json"),
                _runner_record(2, 0, 20.0, 10, [6.0, 5.0, float("nan"), 4.0, 3.9, 3.8, 3.7,
                                                3.6, 3.5, 3.4], 100000, 12000, 3.4))
    os.makedirs(os.path.join(bf, "member_seed3"))            # stopped: no record
    _write(os.path.join(bj, "member_seed3.0.log"),
           "RUN_ARGV: host n13, job 204.pbs, env sbi_env\n" + _epoch_lines(range(0, 3)) +
           "=>> PBS: job killed: walltime exceeded limit\n")
    _write(os.path.join(bj, "member_seed3.1.log"),
           "resumed from x_train_ckpt.pt: 2 epoch(s) done, best val 2.5000 at epoch 1\n" +
           _epoch_lines(range(2, 5)))
    cpu_jobs = [
        mjob("199.pbs", 2, 0, walltime_s=11111.0, host="old"),   # an earlier finalist's
        mjob("201.pbs", 1, 0, walltime_s=7200.0, host="n11"),
        mjob("202.pbs", 1, 1, walltime_s=3600.0, host="n12"),
        mjob("206.pbs", 2, 1, walltime_s=600.0, host="bad", exit_status=94),
        mjob("203.pbs", 2, 2, walltime_s=9000.0, host="n14"),
        mjob("204.pbs", 3, 0, walltime_s=3000.0, host="n13", exit_status=271),
        mjob("207.pbs", 3, 1, walltime_s=2000.0, host="n15", exit_status=271),
    ]
    cpu_members = {"1": {"jobs": ["201.pbs", "202.pbs"], "resubmits": 1, "status": "ok"},
                   "2": {"jobs": ["206.pbs", "203.pbs"], "resubmits": 0, "status": "ok"},
                   "3": {"jobs": ["204.pbs", "207.pbs"], "resubmits": 1, "status": "failed"}}

    # ---- the GPU best fit (stage best_fit), under keep_root only (D-293/D-294):
    # device_check.pbs with MODE=argv (best_fit.py:501-512; common.py:201-223)
    gf = os.path.join(home, "runs", "linddupcoarse", "linddupcoarse_best")
    gk = os.path.join(keep, "runs", "linddupcoarse", "linddupcoarse_best")
    gj = os.path.join(gf, "jobs")                          # as recorded on davinci
    P["bf_gpu"] = gf

    def gjob(jid, k, n, **kw):
        log = os.path.join(gj, "member_seed%d.%d.log" % (k, n))
        line = _qsub_line_device("bf_linddu_s%d" % k, 12, 1, "120gb", "24:00:00", log,
                                 os.path.join(gj, "member_seed%d.%d.argv" % (k, n)), "/x/stage4")
        return _job(jid, "member seed %d%s" % (k, " resume" if n else ""), line, log, **kw)

    _write_json(os.path.join(gk, "member_seed1", "joint_A1_seed1.json"),
                _runner_record(1, 0, 8.0, 4, [2.0, 1.5, 1.4, 1.45], 50000, 6000, 1.42))
    _write_json(os.path.join(gk, "member_seed2", "joint_A1_seed2.json"),
                _runner_record(2, 0, 12.0, 6, [2.0, 1.9, 1.8, 1.7, 1.6, 1.5], 50000, 6000, 1.5))
    choice = ("gpu choice       : index %d (GPU-abc): 0 other process(es), 3 MiB in use, "
              "0 %% busy at the start -> idle; CUDA_VISIBLE_DEVICES=%d")
    gkj = os.path.join(gk, "jobs")
    _write(os.path.join(gkj, "member_seed1.0.log"),
           _device_check_log("g1", "301.pbs", choice % (2, 2)))
    _write(os.path.join(gkj, "member_seed1.0.gpu_util.csv"),
           _gpu_csv([(0, 10, 37000), (2, 80, 20000), (0, 10, 37000), (2, 90, 30000),
                     (0, 10, 37000), (2, 100, 25000)]))
    _write(os.path.join(gkj, "member_seed2.0.log"),
           _device_check_log("g2", "302.pbs", choice % (1, 1)))
    _write(os.path.join(gkj, "member_seed2.0.gpu_util.csv"),
           _gpu_csv([(1, 50, 1000), (1, 70, 2000), (3, 99, 39000)]))
    _write(os.path.join(gkj, "member_seed2.1.log"), _device_check_log(
        "g3", "303.pbs", "gpu choice       : CUDA_VISIBLE_DEVICES=0 was set before this "
                         "script; kept"))
    gpu_jobs = [gjob("301.pbs", 1, 0, walltime_s=4000.0, host="g1"),
                gjob("302.pbs", 2, 0, walltime_s=1000.0, host="g2"),
                gjob("303.pbs", 2, 1, walltime_s=2000.0, host="g3")]
    gpu_members = {"1": {"jobs": ["301.pbs"], "resubmits": 0, "status": "ok"},
                   "2": {"jobs": ["302.pbs", "303.pbs"], "resubmits": 1, "status": "ok"}}

    # ---- the bank (stage sim_bank): bank.py:625, 681-685 (pbs.record with the
    # launcher's argv), 739-743 (verify, qsub_line), 688-690 (array_submitted)
    logs = os.path.join(home, "repos", "Sbi-extractor", "export_windows", "linddup", "logs")
    broot = os.path.join(home, "banks", "linddup_sim")
    P["bank_logs"], P["bank_root"] = logs, broot

    def task_log(i, body, host, started):
        """run_bank_task.pbs:85-94 around bank_task.py:50-63."""
        return ("RUN_ARGV: host %s, job 403[%d].pbs, env sbi_export (the pipeline's job "
                "protocol, D-113)\n[job] host=%s started=%s task=%d\n[job] tree=/x  git=abc\n"
                "[task] plan /x/bank_plan.json  sha256 0123456789abcdef\n"
                "[task] %d: task%d  (7 simulations, 1 shard(s)) -> /x/banks\n%s"
                "[job] bank_task_exit=0 finished=%s\n"
                % (host, i, host, started, i, i, i, body, started))

    done = "[task] already complete for this plan: nothing to do\nTASK %d OK\n"
    read = "[task] read %d, kept %d, dropped by the floor %d (%.1f%% kept), %.0f s\nTASK %d OK\n"
    r1 = T_ROUND1 + 600.0
    plan_sha, other_sha = "1" * 64, "2" * 64

    def marker(i, read_, kept, started, finished, host, sha=plan_sha):
        """The completion marker, export_windows/bank_export.py:409-418 (path
        :248-249 marker_path); its stamps .astimezone().isoformat(
        timespec="seconds"), :333 and :411."""
        _write_json(os.path.join(broot, "tasks", "task_%04d.json" % i), {
            "plan_sha256": sha, "task": "task%d" % i, "task_index": i,
            "shards": [{"shard": i, "start": 0, "stop": read_, "read": read_, "kept": kept,
                        "dropped_floor": read_ - kept, "snapped": 0, "file": "shard_%04d.npz" % i,
                        "sha256": "0" * 64, "json": "shard_%04d.json" % i,
                        "json_sha256": "0" * 64}],
            "totals": {"read": read_, "kept": kept, "dropped_floor": read_ - kept, "snapped": 0},
            "started": started, "finished": finished, "host": host, "python": "3.11.9",
            "numpy": "1.26.4", "export_version": 3})

    # tasks 0, 1: their markers, and a rerun round's logs without a read line; task 1's
    # span crosses the end of summer time (02:59:30+02:00 -> 02:01:00+01:00 = 90 s)
    marker(0, 100, 80, "2026-10-29T12:00:00+01:00", "2026-10-29T12:01:00+01:00", "m0")
    marker(1, 120, 100, "2026-10-25T02:59:30+02:00", "2026-10-25T02:01:00+01:00", "m1")
    # task 2: marker 48 s, its log's S 50 s (the plan's loading), the same R
    marker(2, 100, 90, "2026-10-30T12:05:02+01:00", "2026-10-30T12:05:50+01:00", "m2")
    # task 3: its log reads 199, the marker 200: noted, the marker stands
    marker(3, 200, 150, "2026-10-30T12:10:00+01:00", "2026-10-30T12:12:05+01:00", "m3")
    # task 7: a marker of another plan, not counted
    marker(7, 999, 999, "2026-10-01T12:00:00+01:00", "2026-10-01T13:00:00+01:00", "m7",
           other_sha)
    _write(os.path.join(logs, "bank_task_0.log"),
           task_log(0, done % 0, "b0", "2026-10-30T12:00:00+01:00"), r1)
    _write(os.path.join(logs, "bank_task_1.log"),
           task_log(1, done % 1, "b1", "2026-10-30T12:00:00+01:00"), r1)
    _write(os.path.join(logs, "bank_task_2.log"),
           task_log(2, read % (100, 90, 10, 90.0, 50, 2), "b2", "2026-10-30T12:05:00+01:00"), r1)
    _write(os.path.join(logs, "bank_task_3.log"),
           task_log(3, read % (199, 150, 49, 75.4, 130, 3), "b3", "2026-10-30T12:10:00+01:00"),
           r1)
    _write(os.path.join(logs, "bank_task_4.log"),                     # round 0's: ignored
           task_log(4, read % (300, 300, 0, 100.0, 200, 4), "b4", "2026-10-29T12:00:00+01:00"),
           T_ROUND0 + 600.0)
    _write(os.path.join(logs, "bank_task_5.log"),
           task_log(5, "FAILED: the plan's shard 7 is missing\n", "b5",
                    "2026-10-30T12:20:00+01:00"), r1)
    # task 6: no marker, a read line in its newest-round log: counted from the log
    _write(os.path.join(logs, "bank_task_6.log"),
           task_log(6, read % (50, 40, 10, 80.0, 30, 6), "b6", "2026-10-30T13:00:00+01:00"), r1)
    _write(os.path.join(logs, "bank_test_0.log"), task_log(0, read % (7, 7, 0, 100.0, 9, 0), "bt",
                                                         "2026-10-28T12:00:00+01:00"))
    _write(os.path.join(logs, "bank_gate.log"), "wrote x/BANK_RECORD.json  sha256 0123\n")
    # the plan (export_windows/bank_plan.py:376-379: "git" = git_commit(), :104-110)
    plan_path = os.path.join(home, "repos", "Sbi-extractor", "export_windows", "linddup",
                             "bank_plan.json")
    P["bank_plan"] = plan_path
    _write_json(plan_path, {"plan": "giulia_window_bank", "plan_version": 1,
                            "created": "2026-10-28T10:00:00+01:00", "git": "f00dbee",
                            "tasks": [], "n_rows": 1200})
    _write_json(os.path.join(broot, "BANK_RECORD.json"), {       # bank_gate.py:172-195
        "record": "giulia_window_bank", "record_version": 1,
        "written": "2026-10-31T09:00:00+01:00", "plan": plan_path, "plan_sha256": plan_sha,
        "counts": {"tasks": 6, "shards": 6, "rows_read": 1200, "rows_kept": 1000,
                   "rows_dropped_floor": 200, "kept_share": 0.8333, "bytes": 123},
        "tasks": []})
    vlog = os.path.join(home, "pipeline", "linddup", "bank_verify", "round1_try1.log")
    bank_jobs = [
        _job("400.pbs", "bank test task 0", ["launch_bank.sh", "test"],
             os.path.join(logs, "bank_test_0.log"), walltime_s=20.0, host="bt", ncpus=1),
        _job("401[].pbs", "bank array", ["launch_bank.sh", "array"],
             os.path.join(logs, "bank_task_<index>.log"), walltime_s=None, ncpus=40),
        _job("402.pbs", "bank gate", ["launch_bank.sh", "array"],
             os.path.join(logs, "bank_gate.log"), walltime_s=300.0, ncpus=8),
        _job("404.pbs", "bank verify (round 0, try 1)",
             _qsub_line("bank_verify", "cpu", 8, "32gb", "04:00:00", vlog + "0", "/x.argv", "/x"),
             vlog + "0", walltime_s=900.0, host="v0"),
        _job("403[].pbs", "bank array (rerun round 1)", ["launch_bank.sh", "array"],
             os.path.join(logs, "bank_task_<index>.log"), walltime_s=None, ncpus=40),
        _job("405.pbs", "bank verify (round 1, try 1)",
             _qsub_line("bank_verify", "cpu", 8, "32gb", "04:00:00", vlog, "/x.argv", "/x"),
             vlog, walltime_s=1800.0, host="v1"),
    ]
    bank_sub = {"round": 1, "array_job": "403[].pbs", "gate_job": "402.pbs",
                "array_submitted": T_ROUND1, "phase": "done", "verify_job": "405.pbs"}

    # ---- the recordings evaluation: ev_rec_submit.py:402-404 (logs), eval_run.pbs:88-91,
    # ev_rec_sample.py:320-340 (the provenance, its pass line), ev_rec_report.py:492-510
    ev = os.path.join(home, "runs", "linddup", "evaluation_rec")
    P["eval"] = ev

    def prov(ens, stem, banks, n, n_draw, M, n_post, seconds, ncpus):
        return {"schema": "rec_eval_sample/1", "ensemble": ens, "stem": stem, "search": "S1",
                "campaign": "S-A1", "arm": "A1", "folder": "/x", "view_kind": "recorded",
                "members": [], "banks": banks, "bank_globs": {}, "sim_bank": [],
                "best_fit_complete_sha256": "0" * 64, "sample_params": {}, "seeds": {},
                "oracle_max_abs_nats": [1e-5], "oracle_mean_abs_nats": [1e-6],
                "oracle_tol": 1e-3, "gate": {}, "n": n, "n_draw": n_draw, "n_z": 10,
                "n_out_of_box": 0, "M": M, "n_post": n_post, "p": 3, "axes": {},
                "files": [], "eval_config": "/x", "config": "/x", "config_sha256": "0" * 64,
                "seconds": seconds, "ncpus": ncpus, "torch_threads": ncpus}

    def eval_log(host, jid, ncpus, stage, body):
        return ("EVAL JOB: host %s, job %s, ncpus %s, env sbi_env, stage %s\n"
                "EVAL JOB: /x/python3 /x/ev_rec_sample.py --config /x\n%sEVAL JOB EXIT: 0\n"
                % (host, jid, ncpus, stage, body))

    _write_json(os.path.join(ev, "samples", "S1_A1_sample.json"),
                prov("S1:A1", "S1_A1", ["linddup_real"], 5000, 300, 5, 1000, 7200.0, 12))
    _write_json(os.path.join(ev, "samples", "best_A1_sample.json"),
                prov("best:A1", "best_A1", ["linddup_real", "linddup_r2"], 4000, 200, 3, 600,
                     3600.0, 8))
    _write(os.path.join(ev, "samples", "S1_A1_sample.json.tmp"), "{bad")
    _write(os.path.join(ev, "jobs", "logs", "sample_S1_A1.log"), eval_log(
        "e1", "501.pbs", 12, "I35",
        "ensemble S1:A1 (recorded view): 5 member(s) in /x; recording bank(s) linddup_real\n"
        "  bank linddup_real: 2400 window(s) of 40 well(s)\n"
        "  linddup_real: 2400 window(s) -> /x/S1_A1_linddup_real.npz\n"
        "REC SAMPLE OK: S1_A1 (3 file(s), M=5, n_post=1000, 300 draw row(s) of 5000, oracle "
        "max 1e-05 nats, 7200 s)\n"))
    _write(os.path.join(ev, "jobs", "logs", "sample_best_A1.log"), eval_log(
        "e2", "502.pbs", 8, "I35",
        "  bank linddup_real: 1000 window(s) of 20 well(s)\n"
        "  bank linddup_r2: 500 window(s) of 10 well(s)\n"
        "REC SAMPLE OK: best_A1 (4 file(s), M=3, n_post=600, 200 draw row(s) of 4000, oracle "
        "max 1e-05 nats, 3600 s)\n"))
    _write(os.path.join(ev, "jobs", "logs", "report.log"), eval_log(
        "e3", "503.pbs", 4, "I37",
        "REC METRICS OK: x\nREC FIGURES OK: x\nREC REPORT OK: 2 ensemble(s), 1 comparison(s), "
        "3 figure(s), 0 left out; /x/REC_REPORT.md\n"))
    _write_json(os.path.join(ev, "REC_REPORT_COMPLETE.json"), {
        "schema": "rec_eval_report/1", "inputs": {}, "ensembles": ["S1:A1", "best:A1"],
        "seconds": {"metrics": 100.5, "figures": 20.0, "report": 3.5},
        "finished": "2026-12-01T10:00:00"})

    # ---- the re-detection: sim_reextract_gate.py:314-335 (record), sim_reextract_plan.py
    # :883-884 (extra_args), submit_mea_array.sh:266-289 (mea_env.json),
    # process_campaign.py:474-484 (mea_manifest.json)
    mo = os.path.join(home, "ANN", "MEA_analysis", "mea_out_linddup_lcdup15")
    P["mea"] = mo
    start = datetime.datetime(2026, 10, 5, 10, 0, 0,
                              tzinfo=datetime.timezone(datetime.timedelta(hours=2)))
    t_start = start.timestamp()
    sweeps = [("sweep_a", 4, 4, 40, 1000.0, True), ("sweep_b", 4, 2, 10, 500.0, True),
              ("sweep_c", 4, 3, 12, None, False)]
    rec_tasks = []
    for sw, workers, topos, iters, secs, finished in sweeps:
        od = os.path.join(mo, "campaign_lcdup15", sw)
        rec_tasks.append({"campaign": "campaign_lcdup15", "sweep": sw, "campaign_dir": "/x/" + sw,
                          "out_dir": od, "n_topos": topos, "n_iters": iters,
                          "contract_sig": "0"})
        _write(os.path.join(od, "mea_env.json"), json.dumps({
            "record": "mea_env", "version": 1, "written": start.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "host": "m_" + sw, "pbs_jobid": "601[%d].pbs" % len(rec_tasks),
            "array_index": len(rec_tasks) - 1, "campaign": "/x/" + sw, "out": od,
            "workers": workers, "extra_args": "--n_side 3 --pitch 60.0 --edge 25.0 --fs 10110.09",
            "python": "3.11.9", "numpy": "1.26", "scipy": "1.13"}, indent=2, sort_keys=True) + "\n")
        if finished:
            _write(os.path.join(od, "mea_manifest.json"), json.dumps({
                "n_topos": topos, "total_iters": iters, "total_done": iters, "config": {},
                "created": "2026-10-05T10:16:40"}, indent=2), t_start + secs)
    _write(os.path.join(mo, "REEXTRACTION_RECORD.json"), json.dumps({
        "record": "sim_reextraction", "record_version": 1, "written": "2026-10-10T12:00:00+02:00",
        "geometry": {"n_side": 3, "n_e": 9}, "extra_args": "--n_side 3 --pitch 60.0 --edge "
        "25.0 --fs 10110.09", "out_root": mo, "tasks": rec_tasks,
        "counts": {"tasks": 3}}, indent=2, sort_keys=True) + "\n")

    # ---- the real extraction (stage real_extraction): inputs.py:216 (sub.cores),
    # :240-244 (the jobs), launch_stage_d.sh:162 (-o pattern), run_extractor_array_mea.pbs
    # :137-174, stage_job.sh:45, cohort_manifest.py:373-419, run_channel_subset_extraction.py
    # :233-243 (traces_meta.json)
    xr = os.path.join(home, "LindDUP12Electrodes", "extracted_linddupcoarse")
    xo = os.path.join(home, "repos", "Sbi-extractor", "extractor", "out")
    P["extract"] = xr
    wells = [("c1", "batch1/w1", 600.0, 12), ("c2", "batch1/w2", 300.0, 10),
             ("c3", "batch2/w1", 900.0, 11)]
    for i, (cult, rel, trec, npres) in enumerate(wells):
        _write_json(os.path.join(xr, rel, "traces_meta.json"), {
            "fs_ifr": 50.0, "mode": "per_region_single", "T_rec": trec, "fs_raw": 10000.0,
            "n_present": npres, "n_samples_raw": int(trec * 10000), "extractor_commit": "abc1234"})
        if i < 2:
            _write(os.path.join(xo, "chsub_mea_array_linddupcoarse_%d.log" % i),
                   "RUN_ARGV: host x%d, job 701[%d].pbs, env sbi_export (the pipeline's job "
                   "protocol, D-113)\n[array %d] SBI_HPC_DIR = /x\n[array %d] culture = %s\n"
                   "[array %d] folder  = /raw/%s\n[array %d] out_dir = %s\n"
                   "[array %d] flags   = --fs-raw 10000\nwrote x\n[array %d] done -> %s\n"
                   % (i, i, i, i, cult, i, cult, i, os.path.join(xr, rel), i, i,
                      os.path.join(xr, rel)))
    _write(os.path.join(xr, "cohort_manifest.json"), json.dumps({
        "manifest_version": 1, "created_utc": "2026-11-25T09:00:00+00:00", "extract_root": xr,
        "preprocessing": {"fs_raw": 10000.0, "w_size": 0.02, "electrodes_per_subset": 9},
        "extractor_commit": "abc1234", "n_wells": 3,
        "wells": [{"culture": c, "out_dir": r, "n_archives": 9, "T_rec": t, "n_present": n,
                   "n_samples_raw": int(t * 10000)} for c, r, t, n in wells]},
        indent=2, sort_keys=True) + "\n")
    x_jobs = [_job("701[].pbs", "extraction array", ["launch_stage_d.sh", xr],
                   os.path.join(xo, "chsub_mea_array_linddupcoarse_<index>.log"),
                   walltime_s=None, ncpus=6),
              _job("702.pbs", "cohort manifest", ["launch_stage_d.sh", xr],
                   os.path.join(xo, "cohort_manifest_linddupcoarse.log"), walltime_s=120.0,
                   host="x9", ncpus=4)]

    # ---- the state (state.py:50-64, _new_stage :31-33) and the search without sub
    def stage(jobs, sub):
        return {"status": "done", "started_utc": None, "finished_utc": None, "jobs": jobs,
                "resubmits": 0, "note": "", "sub": sub}

    state = {"schema": "pipeline_state/1", "dataset": "linddup", "events": [], "stages": {
        "search_A1": stage(search_jobs, {"trials": trials, "rounds": []}),
        "search_A5": {"status": "done", "jobs": [tjob("110.pbs", "f" * 32, 0, walltime_s=60.0,
                                                      host="n9")]},
        "best_fit_A1": stage(cpu_jobs, {"members": cpu_members, "phase": "done"}),
        "best_fit": stage(gpu_jobs, {"members": gpu_members, "phase": "done"}),
        "sim_bank": stage(bank_jobs, bank_sub),
        "real_extraction": stage(x_jobs, {"cores": {"elements": 3, "per": 2, "array": 6,
                                                    "agg": 4}, "agg_job": "702.pbs",
                                          "phase": "complete"})}}
    _write_json(os.path.join(home, "pipeline", "linddup", "state.json"), state)

    # ---- PBS's records, as `qstat -x -f` prints them
    texts = {
        "201.pbs": _qstat_text("201.pbs", "02:00:00", "100:00:00", "10485760kb", 48, 48, 0),
        "202.pbs": _qstat_text("202.pbs", "01:00:00", "50:00:00", "20971520kb", 48, 48, 0),
        "203.pbs": _qstat_text("203.pbs", "02:30:00", "10:00:00", "4194304kb", 48, 48, 0),
        "301.pbs": _qstat_text("301.pbs", "01:06:40", "01:00:00", "3670016kb", 12, 12, 0),
        "401[].pbs": _qstat_text("401[].pbs", ncpus_req=2),
        "403[].pbs": _qstat_text("403[].pbs", ncpus_req=2),
        "405.pbs": _qstat_text("405.pbs", "00:30:00", "02:00:00", "1048576kb", 8, 8, 0),
        "501.pbs": _qstat_text("501.pbs", "02:01:00", "20:00:00", "8388608kb", 12, 12, 0),
        "503.pbs": _qstat_text("503.pbs", "00:02:10", "00:05:00", "1048576kb", 4, 4, 0),
        "701[0].pbs": _qstat_text("701[0].pbs", "00:10:00", "00:15:00", "2097152kb", 2, 2, 0),
        "701[1].pbs": _qstat_text("701[1].pbs", "00:20:00", "00:30:00", "1048576kb", None, 2, 0),
    }
    qstat = dict((k, GC.parse_qstat_text(v)) for k, v in texts.items())
    qstat["206.pbs"] = {"_error": "qstat: Unknown Job Id 206.pbs"}      # purged history
    return {"cfg": cfg, "state": state, "paths": P, "qstat": qstat}


def _job_ids(obj):
    """Every `job_ids` list in a nested report (harvest.py:118-130)."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "job_ids" and isinstance(v, (list, tuple)):
                out.extend(str(x) for x in v if x)
            else:
                out.extend(_job_ids(v))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out.extend(_job_ids(v))
    return out


def harvest(t, qstat=None):
    """The reports as harvest.py _records (lines 133-154) builds them; the
    second project's bank, evaluation and re-detection are absent."""
    P, cfg, st = t["paths"], t["cfg"], t["state"]
    gone = os.path.join(P["home"], "nowhere")
    return {
        "members": {"linddup": H2.members_report(P["bf_cpu"], st, "best_fit_A1", "cpu", cfg,
                                                 qstat),
                    "linddupcoarse": H2.members_report(P["bf_gpu"], st, "best_fit", "cuda", cfg,
                                                       qstat)},
        "bank": {"linddup": H2.bank_report(P["bank_logs"], P["bank_root"], st, "sim_bank", cfg,
                                           qstat),
                 "linddupcoarse": H2.bank_report(gone, gone, st, "sim_bank_x", cfg, qstat)},
        "eval": {"linddup": H2.eval_report(P["eval"], cfg, qstat),
                 "linddupcoarse": H2.eval_report(gone, cfg, qstat)},
        "redetect": {"linddup": H2.redetect_report(P["mea"], cfg),
                     "linddupcoarse": H2.redetect_report(gone, cfg)},
        "extract": {"linddupcoarse": H2.extract_report(st, "real_extraction", P["extract"], cfg,
                                                       qstat)}}


def _run_both(t):
    """Once without PBS, then with the records of every job id the first pass
    named (harvest.py:225-236)."""
    first = harvest(t, None)
    ids = sorted(set(_job_ids(first)))
    q = dict((i, t["qstat"].get(i, {"_error": "qstat: Unknown Job Id %s" % i})) for i in ids)
    second = harvest(t, q)
    return first, second, ids


class _TempTree(object):
    def __enter__(self):
        self.base = tempfile.mkdtemp(prefix="gc_h2_")
        self.tree = build_tree(self.base)
        return self.tree

    def __exit__(self, *exc):
        shutil.rmtree(self.base, ignore_errors=True)
        return False


def _member(rep, proj, seed):
    return [m for m in rep["members"][proj] if m["seed"] == seed][0]


def _ens(rep, name):
    return [e for e in rep["eval"]["linddup"]["ensembles"] if e["ensemble"] == name][0]


def _well(rep, culture):
    return [w for w in rep["extract"]["linddupcoarse"]["wells"] if w["culture"] == culture][0]


def _rows_by_quantity(rows):
    return dict((r["quantity"], r) for r in rows)


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    with _TempTree() as t:
        st = t["state"]
        # the trials (sub.trials joined with the jobs by id; the role fallback)
        A, B, C, D, E = ("a" * 32, "b" * 32, "c" * 32, "d" * 32, "e" * 32)
        assert H2.trial_status(st, "search_A1") == {A: "ok", B: "failed", C: "running",
                                                     D: "cancelled", E: "ok"}
        w = H2.trial_walltimes(st, "search_A1")
        check_close("trial A wall_s", w[A]["wall_s"], 3500.0)
        assert w[A]["n_jobs"] == 2 and w[A]["hosts"] == ["n1", "n2"], w[A]
        assert w[B]["wall_s"] is None and "without a walltime" in w[B]["why"], w[B]
        assert w[C]["wall_s"] is None and "no finished job" in w[C]["why"], w[C]
        assert w[D]["wall_s"] is None and w[D]["n_jobs"] == 0, w[D]
        check_close("trial E wall_s (role)", w[E]["wall_s"], 700.0)
        assert "matched by role" in w[E]["why"], w[E]

        first, second, ids = _run_both(t)
        # G3, CPU: seed 1 stopped early: 8 of 10 epochs, 20 passes in 10 epochs
        m1 = _member(first, "linddup", 1)
        assert (m1["epochs_run"], m1["best_epoch"], m1["epochs"]) == (8, 4, 10), m1
        check_close("m1 passes_per_epoch", m1["passes_per_epoch"], 2.0)
        check_close("m1 passes_run", m1["passes_run"], 16.0)
        check_close("m1 wall_s", m1["wall_s"], 7200.0 + 3600.0)
        check_close("m1 wall_per_pass_s", m1["wall_per_pass_s"], 10800.0 / 16.0)
        assert (m1["ncpus"], m1["ngpus"], m1["split_seed"], m1["n_train"], m1["n_sel"]) == \
            (48, None, 0, 100000, 12000), m1
        assert m1["record"].endswith("joint_A1_seed1.json"), m1["record"]
        # seed 2: the earlier finalist's job 199 not counted; the held slot (exit 94) counted
        m2 = _member(first, "linddup", 2)
        check_close("m2 wall_s", m2["wall_s"], 600.0 + 9000.0)
        check_close("m2 wall_per_pass_s", m2["wall_per_pass_s"], 9600.0 / 20.0)
        assert m2["best_epoch"] == 9 and "199.pbs" in m2["why"]["wall_s"], m2["why"]
        assert "exit 94" in m2["why"]["wall_s"], m2["why"]
        # seed 3: no record; epochs from two logs, epoch 2 printed twice -> 5 distinct
        m3 = _member(first, "linddup", 3)
        assert m3["record"] is None and m3["epochs_run"] == 5, m3
        check_close("m3 wall_s", m3["wall_s"], 5000.0)
        assert m3["wall_per_pass_s"] is None and "record" in m3["why"], m3["why"]
        # G3, GPU (under keep_root): seed 1 on GPU 2; seed 2's last job has no index
        g1 = _member(first, "linddupcoarse", 1)
        check_close("g1 wall_per_pass_s", g1["wall_per_pass_s"], 4000.0 / 8.0)
        assert (g1["gpu_index"], g1["ncpus"], g1["ngpus"], g1["best_epoch"]) == (2, 12, 1, 2), g1
        check_close("g1 gpu", [g1["gpu"]["mean_util"], g1["gpu"]["median_util"],
                               g1["gpu"]["max_util"], g1["gpu"]["max_mem_mib"],
                               g1["gpu"]["n_samples"]], [90.0, 90.0, 100.0, 30000.0, 3.0])
        g2 = _member(first, "linddupcoarse", 2)
        check_close("g2 wall_per_pass_s", g2["wall_per_pass_s"], 3000.0 / 12.0)
        assert g2["gpu_index"] is None and g2["gpu"] is None and "CUDA_VISIBLE" in g2["why"]["gpu"]
        assert [e["gpu_index"] for e in g2["gpu_by_job"]] == [1, None], g2["gpu_by_job"]
        check_close("g2 first job gpu", g2["gpu_by_job"][0]["gpu"]["mean_util"], 60.0)
        # with PBS's records: memory max and CPU time sum over the member's jobs
        s1 = _member(second, "linddup", 1)
        check_close("m1 mem_gib", s1["mem_gib"], 20.0)
        check_close("m1 cput_s", s1["cput_s"], 540000.0)
        s2 = _member(second, "linddup", 2)
        assert s2["mem_gib"] is None and "Unknown Job" in s2["why"]["mem_gib"], s2["why"]
        check_close("g1 mem_gib", _member(second, "linddupcoarse", 1)["mem_gib"], 3.5)

        # G6 (amendment 2, D-295): tasks 0-3 from their markers (0 and 1 under a rerun
        # round's logs that have no read line), 6 from its log; 4 (only an earlier
        # round's log), 5 (failed) and 7 (a marker of another plan) not counted
        b = first["bank"]["linddup"]
        src = dict((x["index"], x["source"]) for x in b["tasks"])
        assert src == {0: "marker", 1: "marker", 2: "marker", 3: "marker", 4: None, 5: None,
                       6: "log", 7: None}, src
        assert (b["n_logs"], b["n_markers"], b["n_from_logs"], b["n_tasks_counted"]) == \
            (7, 4, 1, 5), b
        assert (b["rows_read"], b["rows_kept"]) == (570, 460), b
        secs = dict((x["index"], x["seconds"]) for x in b["tasks"])
        # task 1 crosses the end of summer time: 90 s, not 90 - 3600
        check_close("bank task seconds", [secs[0], secs[1], secs[2], secs[3], secs[6]],
                    [60.0, 90.0, 48.0, 125.0, 30.0])
        check_close("bank task_seconds", b["task_seconds"], 353.0)
        check_close("bank process_s_per_window", b["process_s_per_window"], 353.0 / 570.0)
        check_close("bank process_s_per_window_kept", b["process_s_per_window_kept"],
                    353.0 / 460.0)
        t3 = [x for x in b["tasks"] if x["index"] == 3][0]
        assert t3["rows_read"] == 200 and "199" in t3["why"]["rows_read"], t3
        t7 = [x for x in b["tasks"] if x["index"] == 7][0]
        assert t7["rows_read"] is None and "another plan" in t7["why"]["rows_read"], t7
        assert [x for x in b["tasks"] if x["index"] == 2][0]["why"] == {}, b["tasks"]
        assert ("5 task(s) counted: 4 from their markers" in b["counting"] and
                "1 from a newest-round log" in b["counting"] and "3 not counted, among them 1 "
                "with a marker of another plan, 1 with only an earlier round's log, 1 failed"
                in b["counting"]), b["counting"]
        assert b["commit"] == "f00dbee" and "commit" not in b["why"], b["why"]
        assert b["ncpus_per_task"] is None and b["core_s_per_window"] is None, b
        assert b["core_s_per_window_kept"] is None, b
        assert b["rows_written"] == 1000 and b["last_task_started"] == "2026-10-30T13:00:00+01:00"
        v = b["verify"]
        assert (v["job"], v["ncpus"]) == ("405.pbs", 8), v
        check_close("verify core_h", v["core_h"], 1800.0 * 8 / 3600.0)
        b2 = second["bank"]["linddup"]
        assert b2["ncpus_per_task"] == 2, b2
        check_close("bank core_s_per_window (read, kept)",
                    [b2["core_s_per_window"], b2["core_s_per_window_kept"]],
                    [2 * 353.0 / 570.0, 2 * 353.0 / 460.0])

        # G7
        e1 = _ens(first, "S1:A1")
        check_close("S1 core_h", e1["core_h_allocated"], 7200.0 * 12 / 3600.0)
        assert (e1["n_post"], e1["n_draw_rows"], e1["n_rows_sim"], e1["M"], e1["n_windows_real"],
                e1["job_id"], e1["torch_threads"]) == (1000, 300, 5000, 5, 2400, "501.pbs", 12), e1
        e2 = _ens(first, "best:A1")
        assert e2["n_windows_real"] == 1500 and e2["windows_by_bank"] == {
            "linddup_real": 1000, "linddup_r2": 500}, e2
        r = first["eval"]["linddup"]["report"]
        check_close("report seconds", r["seconds"], 124.0)
        check_close("report core_h", r["core_h_allocated"], 124.0 * 4 / 3600.0)
        se1 = _ens(second, "S1:A1")
        check_close("S1 PBS", [se1["walltime_s"], se1["cput_s"], se1["mem_gib"]],
                    [7260.0, 72000.0, 8.0])
        assert _ens(second, "best:A1")["walltime_s"] is None
        check_close("report PBS walltime", second["eval"]["linddup"]["report"]["walltime_s"],
                    130.0)

        # G5: 1000 s x 4 / 40 = 100; 500 s x 4 / 10 = 200; sweep_c unfinished
        g5 = first["redetect"]["linddup"]
        assert (g5["n_side"], g5["electrodes"], len(g5["tasks"])) == (3, 9, 3), g5
        per = dict((x["task"].split("/")[1], x["s_per_sim_per_worker"]) for x in g5["tasks"])
        check_close("G5 per task", [per["sweep_a"], per["sweep_b"]], [100.0, 200.0])
        assert per["sweep_c"] is None
        s = g5["summary"]
        check_close("G5 summary", [s["n"], s["median"], s["min"], s["max"]],
                    [2, 150.0, 100.0, 200.0])

        # G8: without PBS the ncpus of record (2) and no walltime; with PBS core hours
        x1 = first["extract"]["linddupcoarse"]
        assert (x1["n_wells"], x1["fs_hz"]) == (3, 10000.0), x1
        assert [(w["ncpus"], w["walltime_s"]) for w in x1["wells"]] == [(2, None)] * 3
        # a derived None names its cause, down to the source
        assert _well(first, "c1")["why"]["core_h"] == "walltime_s: " + H2.NOT_QUERIED
        assert m3["why"]["wall_per_pass_s"] == ("passes_run: passes_per_epoch: passes: no "
                                                "runner record"), m3["why"]
        x2 = second["extract"]["linddupcoarse"]
        check_close("G8 core_h", [_well(second, "c1")["core_h"], _well(second, "c2")["core_h"]],
                    [600.0 * 2 / 3600.0, 1200.0 * 2 / 3600.0])
        assert _well(second, "c3")["job_id"] is None and _well(second, "c3")["core_h"] is None
        sm = x2["summary"]["core_h"]
        check_close("G8 core_h summary", [sm["n"], sm["median"], sm["min"], sm["max"], sm["sum"]],
                    [2, 0.5, 1.0 / 3.0, 2.0 / 3.0, 1.0])
        ee = x2["summary"]["electrodes"]
        check_close("G8 electrodes", [ee["median"], ee["min"], ee["max"]], [11.0, 10.0, 12.0])
        check_close("G8 mem max, cput median", [x2["summary"]["mem_gib"]["max"],
                                                x2["summary"]["cput_s"]["median"]],
                    [2.0, 1350.0])

        # the rows carry the values
        rows = _rows_by_quantity(H2.rows_records(second))
        q = "existing best fit linddup (cpu), member seed 1: wall time per pass"
        check_close("row G3", rows[q]["value"], 675.0)
        assert rows[q]["item"] == "G3" and rows[q]["unit"] == "s"
        assert "start-up" in rows[q]["note"]
        q = "bank linddup: process seconds per window read (task seconds / rows read)"
        check_close("row G6", rows[q]["value"], 353.0 / 570.0)
        assert rows[q]["commit"] == "f00dbee" and "4 from their markers" in rows[q]["note"], rows[q]
        assert "1 from a newest-round log" in rows[q]["note"], rows[q]
        q = ("bank linddup: process seconds per window kept (task seconds / rows kept: the "
             "bank's windows)")
        check_close("row G6 kept", rows[q]["value"], 353.0 / 460.0)
        q = "bank linddup: core seconds per window kept"
        check_close("row G6 core kept", rows[q]["value"], 2 * 353.0 / 460.0)
        assert rows["bank linddup: verification job core hours"]["commit"] == ""
        q = ("existing re-detection linddup (n_side 3, 9 electrodes): seconds per simulation "
             "per worker, median over tasks")
        check_close("row G5", rows[q]["value"], 150.0)
        assert rows[q]["date"] == "2026-10-10"
        q = "linddupcoarse real extraction: core hours (PBS walltime x ncpus) per well, sum"
        check_close("row G8", rows[q]["value"], 1.0)
        assert rows[q]["commit"] == "abc1234" and rows[q]["date"] == "2026-11-25"


def test_reference():
    with _TempTree() as t:
        first, second, _ids = _run_both(t)
        st = t["state"]
        # walltimes: brute force over every raw job record of the stage
        raw = st["stages"]["best_fit_A1"]["jobs"]
        mem = st["stages"]["best_fit_A1"]["sub"]["members"]
        for k in (1, 2, 3):
            ref = sum(j["walltime_s"] for j in raw if j["id"] in mem[str(k)]["jobs"])
            check_close("ref wall seed %d" % k, _member(first, "linddup", k)["wall_s"], ref)
        trials = st["stages"]["search_A1"]["sub"]["trials"]
        ref = sum(j["walltime_s"] for j in st["stages"]["search_A1"]["jobs"]
                  if j["id"] in trials["a" * 32]["jobs"])
        check_close("ref trial A", H2.trial_walltimes(st, "search_A1")["a" * 32]["wall_s"], ref)
        # best_epoch: traces.members_sigma (block H1, merged) on the same member records
        import traces as H1                                  # noqa: E402
        for root in (t["paths"]["bf_cpu"], t["paths"]["bf_gpu"]):
            ref = H1.members_sigma(root, t["cfg"])
            mine = H2.members_report(root, st, "x", "cpu", t["cfg"])
            assert dict(zip(ref["seeds"], ref["best_epoch"])) == dict(
                (m["seed"], m["best_epoch"]) for m in mine), (ref["best_epoch"], mine)
        # the GPU summary: the csv module and numpy on the file itself
        g = _member(first, "linddupcoarse", 1)
        path = GC.resolve(g["gpu_by_job"][0]["csv"], t["cfg"])
        with open(path) as fh:
            rows = list(csv.reader(fh, skipinitialspace=True))[1:]
        u = np.array([float(r[2].split()[0]) for r in rows if int(r[1]) == 2])
        mm = np.array([float(r[3].split()[0]) for r in rows if int(r[1]) == 2])
        check_close("ref gpu", [g["gpu"]["mean_util"], g["gpu"]["median_util"],
                                g["gpu"]["max_util"], g["gpu"]["max_mem_mib"]],
                    [u.mean(), np.median(u), u.max(), mm.max()])
        # the bank ratios: the markers read with json and datetime.fromisoformat, then
        # the newest round's logs split by hand for the tasks without a marker
        broot = t["paths"]["bank_root"]
        with open(os.path.join(broot, "BANK_RECORD.json")) as fh:
            plan_sha = json.load(fh)["plan_sha256"]
        tot_s, tot_r, tot_k, have = 0.0, 0, 0, set()
        for name in sorted(os.listdir(os.path.join(broot, "tasks"))):
            with open(os.path.join(broot, "tasks", name)) as fh:
                mk = json.load(fh)
            have.add(int(name[len("task_"):-len(".json")]))
            if mk["plan_sha256"] != plan_sha:
                continue
            d0 = datetime.datetime.fromisoformat(mk["started"])
            d1 = datetime.datetime.fromisoformat(mk["finished"])
            tot_s += (d1 - d0).total_seconds()
            tot_r += mk["totals"]["read"]
            tot_k += mk["totals"]["kept"]
        logs = t["paths"]["bank_logs"]
        for name in sorted(os.listdir(logs)):
            p = os.path.join(logs, name)
            if not name.startswith("bank_task_") or os.path.getmtime(p) < T_ROUND1 - 60.0:
                continue
            if int(name[len("bank_task_"):-len(".log")]) in have:
                continue
            for line in open(p):
                if line.startswith("[task] read "):
                    words = line.replace(",", "").split()
                    tot_r += int(words[2])
                    tot_k += int(words[4])
                    tot_s += float(words[-2])
        bb = first["bank"]["linddup"]
        check_close("ref bank", [bb["process_s_per_window"], bb["process_s_per_window_kept"]],
                    [tot_s / tot_r, tot_s / tot_k])
        # the re-detection seconds: the manifest's mtime less 10:00:00 at UTC+2
        utc = datetime.datetime(2026, 10, 5, 8, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        for task in first["redetect"]["linddup"]["tasks"]:
            mp = os.path.join(task["out_dir"], "mea_manifest.json")
            if os.path.isfile(mp):
                check_close("ref seconds %s" % task["task"], task["seconds"],
                            os.path.getmtime(mp) - utc)
        # the summaries: numpy's statistics on the per-entry values
        vals = [x["s_per_sim_per_worker"] for x in first["redetect"]["linddup"]["tasks"]
                if x["s_per_sim_per_worker"] is not None]
        s = first["redetect"]["linddup"]["summary"]
        check_close("ref G5 summary", [s["median"], s["min"], s["max"], s["sum"]],
                    [np.median(vals), np.min(vals), np.max(vals), np.sum(vals)])
        for key, sm in second["extract"]["linddupcoarse"]["summary"].items():
            vals = [w[key] for w in second["extract"]["linddupcoarse"]["wells"]
                    if w[key] is not None]
            if vals:
                check_close("ref G8 %s" % key, [sm["median"], sm["min"], sm["max"], sm["sum"]],
                            [np.median(vals), np.min(vals), np.max(vals), np.sum(vals)])
        # PBS's units: GiB from kb (binary), seconds from hh:mm:ss
        w1 = _well(second, "c1")
        check_close("ref G8 units", [w1["mem_gib"], w1["cput_s"], w1["walltime_s"]],
                    [2097152 * 1024 / 2.0 ** 30, 15 * 60, 10 * 60])


def test_convergence():
    raise unittest.SkipTest("not a discretisation: readers of records")


def _quantity_keys(entry):
    return [k for k in entry if k not in ("why", "sources", "job_ids", "jobs", "gpu_by_job",
                                          "windows_by_bank", "seconds_parts", "summary",
                                          "tasks", "wells", "ensembles", "report", "verify",
                                          "log", "marker", "started", "finished",
                                          "mtime")]


def _every_none_has_a_why(entry, label):
    why = entry.get("why") or {}
    for k in _quantity_keys(entry):
        if entry[k] is None and k not in why:
            raise AssertionError("%s: %s is None without a why (%s)" % (label, k, sorted(why)))


def _snapshot(root, skip=("__pycache__",)):
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in skip)
        out[os.path.relpath(dp, root) + "/"] = "dir"
        for f in fn:
            p = os.path.join(dp, f)
            s = os.lstat(p)
            out[os.path.relpath(p, root)] = (s.st_size, s.st_mtime_ns)
    return out


def test_invariants():
    with _TempTree() as t:
        before = (_snapshot(t["paths"]["home"]), _snapshot(str(KIT), ("__pycache__",
                                                                     "artifacts")),
                  sorted(os.listdir(os.getcwd())))
        first, second, _ids = _run_both(t)
        H2.rows_records(first)
        H2.rows_records(second)
        after = (_snapshot(t["paths"]["home"]), _snapshot(str(KIT), ("__pycache__",
                                                                    "artifacts")),
                 sorted(os.listdir(os.getcwd())))
        assert before[0] == after[0], "the synthetic tree changed (a reader wrote)"
        assert before[1] == after[1], "hpc/gcredits changed (a reader wrote)"
        assert before[2] == after[2], "the working folder changed (a reader wrote)"
        for rep in (first, second):
            for proj, members in rep["members"].items():
                for m in members:
                    _every_none_has_a_why(m, "member %s %s" % (proj, m["seed"]))
                    if m["wall_per_pass_s"] is not None:
                        check_close("wall = per pass x passes", m["wall_per_pass_s"] *
                                    m["passes_run"], m["wall_s"])
                        check_close("passes_run", m["passes_run"],
                                    m["epochs_run"] * m["passes"] / m["epochs"])
                    js = [j["walltime_s"] for j in m["jobs"] if j["walltime_s"] is not None]
                    if m["wall_s"] is not None:
                        assert m["wall_s"] >= max(js), m
            b = rep["bank"]["linddup"]
            _every_none_has_a_why(b, "bank")
            for task in b["tasks"]:
                _every_none_has_a_why(task, "bank task %d" % task["index"])
            counted = [x for x in b["tasks"] if x["source"] is not None]
            assert all(x["rows_read"] is not None for x in counted)
            assert b["rows_read"] == sum(x["rows_read"] for x in counted)
            assert b["n_tasks_counted"] == len(counted) == b["n_markers"] + b["n_from_logs"]
            check_close("bank ratio x rows", b["process_s_per_window"] * b["rows_read"],
                        b["task_seconds"])
            check_close("bank kept ratio x rows", b["process_s_per_window_kept"] * b["rows_kept"],
                        b["task_seconds"])
            assert all(x["rows_kept"] <= x["rows_read"] for x in counted)
            for e in rep["eval"]["linddup"]["ensembles"]:
                _every_none_has_a_why(e, "ensemble %s" % e["ensemble"])
                check_close("core_h_allocated", e["core_h_allocated"],
                            e["seconds"] * e["ncpus"] / 3600.0)
                assert e["n_windows_real"] == sum(e["windows_by_bank"].values())
            _every_none_has_a_why(rep["eval"]["linddup"]["report"], "report")
            for task in rep["redetect"]["linddup"]["tasks"]:
                _every_none_has_a_why(task, "task %s" % task["task"])
            for w in rep["extract"]["linddupcoarse"]["wells"]:
                _every_none_has_a_why(w, "well %s" % w["culture"])
                if w["core_h"] is not None:
                    check_close("core_h", w["core_h"], w["walltime_s"] * w["ncpus"] / 3600.0)
            for s in list(rep["extract"]["linddupcoarse"]["summary"].values()) + [
                    rep["redetect"]["linddup"]["summary"]]:
                if s["n"]:
                    assert s["min"] <= s["median"] <= s["max"] <= s["sum"] or s["min"] < 0, s
            for kind in ("bank", "eval", "redetect", "extract"):
                for proj, r in rep[kind].items():
                    for p in r["sources"]:
                        assert os.path.isfile(p) and p.startswith(t["paths"]["home"]), p
                    assert all(isinstance(i, str) and i for i in r["job_ids"]), r["job_ids"]
        # the second pass only adds PBS fields: what the first found stays
        for k in (1, 2, 3):
            a, b2 = _member(first, "linddup", k), _member(second, "linddup", k)
            assert a["wall_s"] == b2["wall_s"] and a["passes_run"] == b2["passes_run"]


STAGE_JOB_KEYS = {"id", "role", "submitted_utc", "finished", "exit_status", "walltime_s", "host",
                  "ncpus", "ngpus", "mem_gib", "log"}


def test_contract():
    with _TempTree() as t:
        jobs = H2.stage_jobs(t["state"], "best_fit")
        assert len(jobs) == 3 and all(set(j) == STAGE_JOB_KEYS for j in jobs), jobs
        assert (jobs[0]["ncpus"], jobs[0]["ngpus"], jobs[0]["mem_gib"]) == (12, 1, 120.0), jobs[0]
        bank = H2.stage_jobs(t["state"], "sim_bank")
        assert [j["ncpus"] for j in bank if j["role"] == "bank array"] == [None], bank
        for tid, w in H2.trial_walltimes(t["state"], "search_A1").items():
            assert set(w) == {"wall_s", "n_jobs", "hosts", "why"}, w
        first, second, ids = _run_both(t)
        for rep in (first, second):
            for proj, members in rep["members"].items():
                for m in members:
                    assert tuple(m) == H2.MEMBER_KEYS, (proj, sorted(m))
                    assert isinstance(m["why"], dict) and isinstance(m["sources"], list)
            for proj, b in rep["bank"].items():
                assert {"tasks", "n_markers", "n_tasks_counted", "rows_read", "rows_kept",
                        "task_seconds", "process_s_per_window", "process_s_per_window_kept",
                        "ncpus_per_task", "core_s_per_window", "core_s_per_window_kept",
                        "rows_written", "verify", "commit", "why", "sources",
                        "job_ids"} <= set(b), b
                assert {"walltime_s", "ncpus", "core_h", "why"} <= set(b["verify"])
                for task in b["tasks"]:
                    assert {"index", "rows_read", "rows_kept", "seconds", "host",
                            "source"} <= set(task), task
                    assert task["source"] in (None, "marker", "log"), task
            for proj, e in rep["eval"].items():
                assert {"ensembles", "report", "why", "sources", "job_ids"} <= set(e), e
                for x in e["ensembles"]:
                    assert {"seconds", "ncpus", "torch_threads", "core_h_allocated", "n_post",
                            "n_draw_rows", "n_rows_sim", "n_windows_real", "M", "cput_s",
                            "mem_gib", "walltime_s", "why"} <= set(x), sorted(x)
            for proj, g in rep["redetect"].items():
                assert {"tasks", "summary", "n_side", "electrodes", "why", "sources",
                        "job_ids"} <= set(g), g
                assert set(g["summary"]) == {"n", "median", "min", "max", "sum"}
            x = rep["extract"]["linddupcoarse"]
            assert {"wells", "jobs", "summary", "fs_hz", "why", "sources", "job_ids"} <= set(x)
            for w in x["wells"]:
                assert {"walltime_s", "ncpus", "core_h", "mem_gib", "cput_s", "electrodes",
                        "duration_s", "fs_hz", "why"} <= set(w), sorted(w)
            json.dumps(rep, allow_nan=False, default=None)        # plain JSON, no NaN
        # the harvest queried exactly the ids the reports named
        assert "201.pbs" in ids and "701[1].pbs" in ids and "401[].pbs" in ids, ids
        assert "199.pbs" not in ids, "an earlier finalist's job was named"
        # the rows
        order = {"G3": 0, "G5": 1, "G6": 2, "G7": 3, "G8": 4}
        for rows in (H2.rows_records(first), H2.rows_records(second), H2.rows_records({})):
            assert rows, "no row"
            ranks = [order[r["item"]] for r in rows]
            assert ranks == sorted(ranks), "rows out of the order G3, G5, G6, G7, G8"
            assert set(r["item"] for r in rows) == set(order), set(r["item"] for r in rows)
            for r in rows:
                assert set(r) == {"item", "quantity", "value", "unit", "source", "commit",
                                  "date", "note"}, r
                assert r["value"] is None or isinstance(r["value"], (int, float, str)), r
                assert isinstance(r["value"], bool) is False, r
                assert re.match(r"^(\d{4}-\d{2}-\d{2})?$", r["date"]), r
                if r["value"] is None:
                    assert r["note"], "a 'not recorded' row without a note: %r" % r
                assert all(ord(c) < 128 for c in json.dumps(r)), r


def test_determinism():
    with _TempTree() as t:
        a = _run_both(t)
        b = _run_both(t)
        ja = json.dumps([a[0], a[1], H2.rows_records(a[1])], sort_keys=True)
        jb = json.dumps([b[0], b[1], H2.rows_records(b[1])], sort_keys=True)
        assert ja == jb, "two harvests of one tree differ"
        assert a[2] == b[2]


def test_edge_cases():
    base = tempfile.mkdtemp(prefix="gc_h2_edge_")
    try:
        gone = os.path.join(base, "nowhere")
        # no state, no stage, a garbled state
        for st in (None, {}, {"stages": {"x": {"jobs": "bad", "sub": []}}}, "bad",
                   {"stages": [1, 2]}, {"stages": {"x": [1]}}, {"stages": {"x": {"sub": 3}}}):
            assert H2.stage_jobs(st, "x") == [] and H2.trial_status(st, "x") == {}
            assert H2.trial_walltimes(st, "x") == {}
        st = {"stages": {"x": {"jobs": [1, "x", {"id": 5, "cmd": "qsub -l select=1:ncpus=4",
                                                  "finished": "yes", "walltime_s": "10",
                                                  "role": ["trial a"]}],
                               "sub": {"members": {"1": {"jobs": "abc"}},
                                       "trials": {"t": {"jobs": "abc"}, "u": 3}}}}}
        assert [j["ncpus"] for j in H2.stage_jobs(st, "x")] == [4]
        w = H2.trial_walltimes(st, "x")
        assert w["t"]["wall_s"] is None and "not in the stage" in w["t"]["why"], w
        assert H2.trial_status(st, "x") == {}
        # every reader on missing sources: None plus a why, never an exception
        m = H2.members_report(gone, None, "best_fit", "cuda")
        assert len(m) == 1 and m[0]["seed"] is None and "absent" in m[0]["why"]["seed"], m
        b = H2.bank_report(gone, gone, None, "sim_bank")
        assert b["process_s_per_window"] is None and "absent" in b["why"]["tasks"], b["why"]
        assert b["rows_written"] is None and "absent" in b["why"]["rows_written"]
        assert b["verify"]["core_h"] is None and b["verify"]["why"]["core_h"]
        e = H2.eval_report(gone)
        assert e["ensembles"] == [] and e["report"] is None and "absent" in e["why"]["report"]
        g = H2.redetect_report(gone)
        assert g["tasks"] == [] and g["summary"]["n"] == 0 and g["why"]["summary"], g
        x = H2.extract_report(None, "real_extraction", gone)
        assert x["wells"] == [] and x["n_wells"] is None and x["why"]["manifest"], x["why"]
        rows = H2.rows_records({"members": {"linddup": None}, "bank": None})
        assert all(r["value"] is None for r in rows) and all(r["note"] for r in rows)
        assert H2.rows_records(None) and H2.rows_records("bad")

        # malformed files
        bf = os.path.join(base, "best")
        os.makedirs(os.path.join(bf, "member_seed4"))
        with open(os.path.join(bf, "member_seed4", "r_seed4.json"), "w") as fh:
            fh.write("{bad")
        os.makedirs(os.path.join(bf, "member_seed5x"))                # not a member folder
        m = H2.members_report(bf, None, "best_fit", "cpu")
        assert [x["seed"] for x in m] == [4] and m[0]["record"] is None, m
        assert "unreadable" in m[0]["why"]["record"] and m[0]["wall_s"] is None, m[0]["why"]
        # final check F5: the best entry (least finite val_npe, the first on an exact
        # tie) without an integer epoch field gives None plus a why, never its position;
        # traces.py (block H1, merged) reads the same records alike
        no_epoch = "history entry %d has no integer epoch field"
        cases = [([{"val_npe": 2.0}, {"val_npe": 1.0}], None, no_epoch % 1),   # the reproducer
                 ([{"val_npe": 2.0}, {"epoch": 1, "val_npe": 1.0}], 1, None),
                 ([{"epoch": 0, "val_npe": 1.0}, {"epoch": 1, "val_npe": 1.0}], 0, None),
                 ([{"epoch": "1", "val_npe": 1.0}], None, no_epoch % 0),
                 ([{"epoch": 1.5, "val_npe": 1.0}], None, no_epoch % 0),
                 ([{"epoch": True, "val_npe": 1.0}], None, no_epoch % 0),
                 ([{"epoch": 3.0, "val_npe": 1.0}], 3, None),
                 ([{"epoch": 0, "val_npe": float("nan")}], None,
                  "no finite val_npe in the history")]
        f5 = os.path.join(base, "f5")
        for k, (hist, _want, _text) in enumerate(cases, start=1):
            _write_json(os.path.join(f5, "member_seed%d" % k, "A1_seed%d.json" % k),
                        {"history": hist})
        got = H2.members_report(f5, {}, "b", "cpu")
        assert [m["seed"] for m in got] == list(range(1, len(cases) + 1)), got
        for m, (hist, want, text) in zip(got, cases):
            assert m["best_epoch"] == want and m["why"].get("best_epoch") == text, \
                (hist, m["best_epoch"], m["why"].get("best_epoch"))
        import traces as H1                                  # noqa: E402 (block H1, merged)
        ref = H1.members_sigma(f5)
        assert dict(zip(ref["seeds"], ref["best_epoch"])) == \
            dict((m["seed"], m["best_epoch"]) for m in got), (ref["best_epoch"], got)
        ev = os.path.join(base, "ev")
        os.makedirs(os.path.join(ev, "samples"))
        with open(os.path.join(ev, "samples", "x_sample.json"), "w") as fh:
            fh.write("[1, 2]")
        e = H2.eval_report(ev)
        assert len(e["ensembles"]) == 1 and e["ensembles"][0]["seconds"] is None
        assert e["ensembles"][0]["why"]["sample_json"], e["ensembles"][0]["why"]
        mo = os.path.join(base, "mea", "camp", "sweep_z")
        os.makedirs(mo)
        with open(os.path.join(mo, "mea_env.json"), "w") as fh:
            json.dump({"written": "not a time", "workers": 2}, fh)
        g = H2.redetect_report(os.path.join(base, "mea"))
        assert len(g["tasks"]) == 1 and g["tasks"][0]["seconds"] is None, g["tasks"]
        assert "no record" in g["why"]["tasks"] and g["n_side"] is None and g["why"]["n_side"]

        # the extraction without its manifest: the wells from traces_meta.json
        with _TempTree() as t:
            os.remove(os.path.join(t["paths"]["extract"], "cohort_manifest.json"))
            x = H2.extract_report(t["state"], "real_extraction", t["paths"]["extract"], t["cfg"])
            assert x["n_wells"] == 3 and "traces_meta" in x["why"]["wells"], x["why"]
            assert sorted(w["electrodes"] for w in x["wells"]) == [10, 11, 12]
            assert [w["job_id"] for w in x["wells"]].count(None) == 1, x["wells"]
            # a stage with no sub.trials: keyed by the 12-character role prefix
            w = H2.trial_walltimes(t["state"], "search_A5")
            assert list(w) == ["f" * 12] and w["f" * 12]["wall_s"] == 60.0, w
            assert "12-character" in w["f" * 12]["why"], w
            # without keep_root the LindDUPCoarse best fit is not found
            m = H2.members_report(t["paths"]["bf_gpu"], t["state"], "best_fit", "cuda", None)
            assert m[0]["seed"] is None and "absent" in m[0]["why"]["seed"], m
            # a running job PBS gives an exit status: finished for the sum
            st = json.loads(json.dumps(t["state"]))
            for j in st["stages"]["best_fit_A1"]["jobs"]:
                if j["id"] == "202.pbs":
                    j.update(finished=False, walltime_s=None, exit_status=None)
            q = {"201.pbs": t["qstat"]["201.pbs"], "202.pbs": t["qstat"]["202.pbs"]}
            m1 = [x for x in H2.members_report(t["paths"]["bf_cpu"], st, "best_fit_A1", "cpu",
                                               t["cfg"], None) if x["seed"] == 1][0]
            assert m1["wall_s"] == 7200.0 and "not finished" in m1["why"]["wall_s"], m1["why"]
            m1 = [x for x in H2.members_report(t["paths"]["bf_cpu"], st, "best_fit_A1", "cpu",
                                               t["cfg"], q) if x["seed"] == 1][0]
            check_close("qstat walltime of a job the state has running", m1["wall_s"], 10800.0)
            # a bank whose state has no array_submitted: every log read (round 0's too)
            st2 = json.loads(json.dumps(t["state"]))
            st2["stages"]["sim_bank"]["sub"].pop("array_submitted")
            b = H2.bank_report(t["paths"]["bank_logs"], t["paths"]["bank_root"], st2, "sim_bank",
                               t["cfg"])
            assert b["n_tasks_counted"] == 6 and b["rows_read"] == 570 + 300, b
            assert [x["source"] for x in b["tasks"] if x["index"] == 4] == ["log"], b["tasks"]
            # the rows of a report with no PBS: 'not recorded' with the reason
            rows = _rows_by_quantity(H2.rows_records(_run_both(t)[0]))
            r = rows["existing best fit linddup (cpu), member seed 1: peak host memory (PBS "
                     "resources_used.mem)"]
            assert r["value"] is None and H2.NOT_QUERIED in r["note"], r
            # PBS records of another shape than gc_common.qstat_fields': None plus a why
            q = {"201.pbs": "garbage", "202.pbs": ["x"]}
            m1 = [x for x in H2.members_report(t["paths"]["bf_cpu"], t["state"], "best_fit_A1",
                                               "cpu", t["cfg"], q) if x["seed"] == 1][0]
            assert m1["mem_gib"] is None and "not a record" in m1["why"]["mem_gib"], m1["why"]
        # the bank's markers and plan (amendment 2): the commit absent or "unknown"; no
        # BANK_RECORD.json (the markers' plan not checked); a marker without a stamp
        with _TempTree() as t:
            P, st = t["paths"], t["state"]

            def bank():
                return H2.bank_report(P["bank_logs"], P["bank_root"], st, "sim_bank", t["cfg"])

            _write_json(P["bank_plan"], {"git": "unknown"})       # bank_plan.py:109-110
            b = bank()
            assert b["commit"] is None and "'unknown'" in b["why"]["commit"], b["why"]
            rows = _rows_by_quantity(H2.rows_records({"bank": {"linddup": b}}))
            r = rows["bank linddup: process seconds per window read (task seconds / rows read)"]
            assert r["commit"] == "" and "commit:" in r["note"], r
            os.remove(P["bank_plan"])
            b = bank()
            assert b["commit"] is None and "absent" in b["why"]["commit"], b["why"]
            mk = os.path.join(P["bank_root"], "tasks", "task_0002.json")
            with open(mk) as fh:
                m2 = json.load(fh)
            m2.pop("finished")
            _write_json(mk, m2)
            b = bank()
            t2 = [x for x in b["tasks"] if x["index"] == 2][0]
            assert t2["source"] == "log" and t2["seconds"] == 50.0, t2
            assert "no seconds" in t2["why"]["source"], t2["why"]
            m2["finished"] = "2026-10-30T12:05:50"                    # no UTC offset
            _write_json(mk, m2)
            t2 = [x for x in bank()["tasks"] if x["index"] == 2][0]
            assert t2["source"] == "log" and "no UTC offset" in t2["why"]["source"], t2["why"]
            os.remove(os.path.join(P["bank_root"], "BANK_RECORD.json"))
            b = bank()
            assert b["rows_written"] is None and "not checked" in b["why"]["plan_sha256"], b
            assert [x["source"] for x in b["tasks"] if x["index"] == 7] == ["marker"], b["tasks"]
            assert b["commit"] is None and "no plan path" in b["why"]["commit"], b["why"]
            assert b["n_markers"] == 4 and b["n_from_logs"] == 2, b      # 0, 1, 3, 7; 2, 6
        # rows of reports of the wrong type
        assert H2.rows_records({"members": {"linddup": {"a": 1}}, "bank": {"linddup": [1]},
                                "eval": {"linddup": "x"}, "extract": {"linddupcoarse": 3}})

        # a garbled tree: every JSON file and log replaced; no reader raises
        garbles = ("{bad", "[1, 2]", "null", json.dumps({
            "counts": [1], "tasks": {"a": 1}, "wells": "x", "history": 5, "config": [],
            "seconds": "x", "banks": {"a": 1}, "extra_args": 7, "written": 3, "workers": "x",
            "preprocessing": [], "stages": [], "members": [], "trials": [3]}), "\x00\xff garbage")
        for g in garbles:
            with _TempTree() as t:
                for dp, _dn, fn in os.walk(t["paths"]["home"]):
                    for f in fn:
                        if f.endswith((".json", ".log", ".csv")):
                            with open(os.path.join(dp, f), "w", errors="replace") as fh:
                                fh.write(g)
                try:
                    st = json.loads(g)
                except ValueError:
                    st = None
                t["state"] = st if isinstance(st, dict) else t["state"]
                for rep in _run_both(t)[:2]:
                    H2.rows_records(rep)
                    json.dumps(rep, allow_nan=False)
    finally:
        shutil.rmtree(base, ignore_errors=True)


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = [f"python {platform.python_version()}"]
    for package in REPORT_PACKAGES:
        try:
            parts.append(f"{package} {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            parts.append(f"{package} (not installed)")
    parts.append(platform.platform())
    parts.append(f"seed {SEED}")
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print(f"== {Path(__file__).name}")
    print(_environment())

    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc) or traceback.format_exc()
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[0] if lines else ""
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline}".rstrip())

    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print(f"\n---- {status}: {name}\n{detail.strip()}")

    counts = {s: sum(1 for r in results if r[1] == s)
              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
