"""Smoke test for make_runs -- Block K in specs/GCREDITS_TIMINGS.md.

The run kit: make_runs.py (subset, argv conversion, run folders),
gc_measure.py, runs_summary.py and jobs/launch_runs.sh, checked on a fake
davinci tree built in a temp dir: the configuration is the real
gc_davinci.json with every path re-rooted from /davinci-1/home/ldellamea to
<tmp>/home (n_target lowered to the toy bank's 100), a toy bank of real
shards (latent_bank.write_shard), the sources shaped as their writers write
them (file and line cited at each builder), and fake `qsub`, `pbsnodes`,
`qmgr`, `qstat` and `nvidia-smi` first on PATH: no real scheduler command is
ever called. Planned jobs are run the way PBS would run their qsub line: the
`-v` variables of run.json's qsub argv in the environment, the real
hpc/joint/stage3/jobs/device_check.pbs (MODE=argv, SKIP_CONDA=1), its output
to the `-o` log; the programs those jobs call are test doubles that keep
their writers' CLI and output formats (the runner's double is the real
runner's own build_parser, lifted by AST, with a stub main). No module of
another block of this wave (timed_run.py, traces.py, records.py) is imported.

Checks, from the strongest oracle to the weakest
    test_known_answer   the subset's N for the toy bank; gc_measure.py on
                        `sleep 0.3`; runs_summary's ratios (u_N, u_train,
                        scoring share, s_per_sim, core seconds, PBS wall) on
                        runs executed end to end with known numbers
    test_reference      the converted commands parsed by the runner's own
                        argparse parser (AST-lifted): only the dests the spec
                        changes differ, every other argument kept in order;
                        the subset opened by latent_bank.ShardIndex; the GPU
                        summary against a brute-force mean
    test_convergence    not a discretisation (skipped)
    test_invariants     the source shards never written; show writes
                        nothing; plan only under $GC_ROOT; no qsub call by
                        plan, show or check; runs_summary writes nothing
    test_contract       run.json fields of the twelve runs, the qsub lines,
                        SUBSET.json, gc_measure/1, the summary and the rows
    test_determinism    convert_argv pure; plan and make_subset idempotent
    test_edge_cases     refusals (subset, argv, `[to verify`, --only);
                        launch_runs.sh submit (DRYRUN=1, the fake qsub, a
                        second submission, a failing qsub) and check
                        (CHECK OK; CHECK FAILED for a missing source);
                        gc_measure.py on failing commands; runs_summary on
                        missing files
    test_amendment2_device_and_g5_env
                        --device only for cuda or a source that carries it;
                        a sigma job on a runner without --device; G5 in
                        runs.g5.env, the key required
    test_amendment2_check_sigma_checkout
                        check prints the sigma source checkout's HEAD, its
                        changes under hpc/ and its HEAD moves since
                        2026-11-20 (a git repository built in the tree),
                        as information; nothing written there
    test_amendment3_per_pass
                        passes_run, wall per pass and u over passes run: an
                        early stop (G2 cut record, G3 by patience) and a run
                        of all its epochs (passes_run == passes); None with
                        a why for a missing input

Run
    python3 hpc/gcredits/tests/test_smoke_make_runs.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python3 -m pytest hpc/gcredits/tests/test_smoke_make_runs.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/gcredits/tests/artifacts/<check name>.npz
    Set GCK_KEEP=1 to keep the temp trees (their paths are printed).

Keep this file pure ASCII so it survives transfer to the cluster.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

sys.dont_write_bytecode = True
TESTS = Path(__file__).resolve().parent
KIT = TESTS.parent
REPO = KIT.parent.parent
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))

import gc_common as GC          # noqa: E402
import make_runs as MR          # noqa: E402
import runs_summary as RS       # noqa: E402

LB = MR.LB                      # latent_bank of this checkout, as make_runs loads it

SEED = 12345
REPORT_PACKAGES = ("numpy",)
ARTIFACT_DIR = TESTS / "artifacts"
_SAVED_ARTIFACTS = []

LAUNCHER = KIT / "jobs" / "launch_runs.sh"
GC_MEASURE = KIT / "gc_measure.py"
MAKE_RUNS = KIT / "make_runs.py"
REAL_CONFIG = KIT / "gc_davinci.json"
RUNNER = REPO / "hpc" / "joint" / "stage3" / "run_joint_arms.py"
DEVICE_CHECK = REPO / "hpc" / "joint" / "stage3" / "jobs" / "device_check.pbs"
ACTIVATE_ENV = REPO / "hpc" / "pipeline" / "jobs" / "activate_env.sh"
DAVINCI_HOME = "/davinci-1/home/ldellamea"

SHARD_ROWS = (30, 40, 50, 60, 70)    # the toy bank, unequal on purpose
W, P = 16, 3
N_TARGET = 100                       # 30 + 40 + 50 = 120 >= 100: three shards, N = 120
TRIAL_ID = "8c07ad448fc3d1e2f3a4b5c6"
RUN_KEYS = {"schema", "name", "item", "kind", "config_label", "device", "queue", "ncpus", "ngpus",
            "mem", "walltime", "env", "repo", "argv_file", "log", "timing_json", "measure_json",
            "gpu_util_csv", "source", "N", "subset", "buffer_shards", "seed", "split_seed",
            "passes", "epochs", "patience", "b_sim", "qsub", "created_utc"}
SET_VALUED = ("--out-dir", "--device", "--threads", "--sim-shards", "--buffer-shards", "--seed",
              "--split-seed")
DROP_VALUED = ("--stop-after-epoch", "--probe-steps", "--probe-val-rows")
DROP_BOOLEAN = ("--resume", "--dry-run", "--probe-full-loss")


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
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


def observed_order(h, err):
    """Least-squares slope p of log e(h) = log C + p * log h (unused here)."""
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


def _write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    if mode is not None:
        os.chmod(path, mode)


def listing(root):
    """{relative path: fingerprint} of everything under root: links by target,
    files by size, mtime and sha256, folders as such."""
    out = {}
    for d, dirs, files in os.walk(root):
        for name in dirs + files:
            p = os.path.join(d, name)
            rel = os.path.relpath(p, root)
            if os.path.islink(p):
                out[rel] = ("link", os.readlink(p))
            elif os.path.isdir(p):
                out[rel] = ("dir",)
            else:
                st = os.stat(p)
                with open(p, "rb") as fh:
                    out[rel] = ("file", st.st_size, st.st_mtime_ns,
                                hashlib.sha256(fh.read()).hexdigest())
    return out


def runner_parser(text=None):
    """run_joint_arms.build_parser lifted by AST without importing torch, as
    SBI hpc/joint/stage4/smoke_test_joint_tune.py _runner_parser (lines
    99-124) does: the runner's own parser, not a copy."""
    text = RUNNER.read_text() if text is None else text
    tree = ast.parse(text)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
              and n.name == "build_parser")
    arms = next(n for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") == "ARMS")
    ns = {"argparse": argparse, "__doc__": ""}
    exec(compile(ast.Module(body=[arms, fn], type_ignores=[]), "<runner>", "exec"), ns)
    return ns["build_parser"]()


def strip_flags(args, valued, boolean):
    """args without every occurrence of the given flags (and their values)."""
    out, i = [], 0
    while i < len(args):
        if args[i] in valued:
            i += 2
            continue
        if args[i] in boolean:
            i += 1
            continue
        out.append(args[i])
        i += 1
    return out


# ----------------------------------------------------- the toy bank -------

def _sidecar():
    """A sidecar from latent_bank.build_sidecar (latent_bank.py lines
    91-119), as SBI hpc/joint/stage3/smoke_test_blocks_4_6.py
    _campaign_sidecar (lines 66-83) builds one."""
    names = ["p%d" % i for i in range(P)]
    return LB.build_sidecar(param_names=names, bounds_theta=[[0.0, 1.0]] * P, coord="unit_box",
                            fs=100.0, w_size=0.01, T_win=W / 100.0, W=W,
                            scale_convention="per_electrode_mean",
                            latent_spec={"kind": "campaign", "bank": "toy"},
                            nuisance_spec={"kind": "none", "components": ["a", "b", "c"]},
                            realisation_spec={"kind": "simulator_seed_run"},
                            gap_spec={"kind": "none"}, generator_sha256="1" * 64,
                            theta_withheld=False, arm="S")


def _rows(rng, n, start):
    """The per-row arrays of latent_bank.ROW_ARRAYS (lines 27-39), as
    smoke_test_blocks_4_6._rows (lines 86-102) builds them."""
    donor = (start + np.arange(n)) // 5
    return {"x": rng.standard_normal((n, W)).astype(np.float32),
            "theta": rng.uniform(0.05, 0.95, size=(n, P)).astype(np.float32),
            "cls": np.zeros(n, dtype=np.int64), "nu": np.zeros((n, 3), dtype=np.float32),
            "realisation_id": np.arange(start, start + n, dtype=np.uint64),
            "donor": donor.astype(np.int64), "well": donor.astype(np.int64),
            "batch": np.zeros(n, dtype=np.int64), "subregion": np.zeros(n, dtype=np.int64),
            "window_idx": np.arange(n, dtype=np.int64), "contaminated": np.zeros(n, dtype=bool)}


def write_bank(folder, rng):
    """shard_<k>.npz plus its sidecar shard_<k>.json (latent_bank.write_shard,
    lines 157-182; the sidecar is splitext(path)[0] + '.json', line 177)."""
    side = _sidecar()
    paths, start = [], 0
    for k, n in enumerate(SHARD_ROWS):
        p = os.path.join(folder, "shard_%04d.npz" % k)
        LB.write_shard(p, _rows(rng, n, start), side)
        paths.append(p)
        start += n
    return paths


# ------------------------------------------------------- the sources ------

def _axis_flags(b_sim, lr="0.001"):
    """The searched axes' flags as npe_tune_joint.build_argv writes them
    (lines 215-222; AXIS_TO_FLAG, lines 89-110)."""
    return ["--depth-exponent", "3", "--width-multiplier", "2.0", "--block-family", "0",
            "--embedding-size", "10", "--head-fusion", "0", "--dropout", "0.0",
            "--head-pool-ops", "0", "--warmup-frac-rep", "0.3", "--n-posterior-draws", "128",
            "--hidden-features", "48", "--num-transforms", "3", "--lr", lr,
            "--weight-decay", "0.0", "--b-sim", str(b_sim), "--one-minus-beta1", "0.1",
            "--loss-type", "joint_sep", "--mining-strategy", "easy_pos_semihard_neg",
            "--margin", "0.2", "--angular-alpha-deg", "18.0", "--lambda-sep", "0.1"]


def gate_argv(python, runner, bank_glob, out_dir):
    """jobs/gate_b512.argv: SBI hpc/pipeline/stages/search.py _start_gate
    (lines 344-358) has the tuner's `argv` command write it, one argument per
    line (npe_tune_joint.py cmd_argv, lines 532-545); npe_tune_joint.build_argv
    (lines 205-264): interpreter, runner, --arm .. --steps-per-epoch, the
    axes, --strict-semihard, --num-bins, --flow-hidden-layers, --split-fracs,
    --passes, --patience 99, --buffer-shards, --threads, --lambda-dsn,
    --lambda-rep, then --runner-extra (line 263): the probe flags (search.py
    line 356) and the replicate flags (stages/replicate.py runner_extra,
    lines 20-42)."""
    return ([python, runner, "--arm", "A1", "--sim-shards", bank_glob, "--out-dir", out_dir,
             "--seed", "0", "--epochs", "20", "--steps-per-epoch", "25"] + _axis_flags(512)
            + ["--strict-semihard", "1", "--num-bins", "8", "--flow-hidden-layers", "2",
               "--split-fracs", "0.85", "0.1", "0.05", "--passes", "6.0", "--patience", "99",
               "--buffer-shards", "4", "--threads", "48", "--lambda-dsn", "0.0",
               "--lambda-rep", "0.0", "--probe-steps", "200", "--probe-val-rows", "2000",
               "--rep-pairs", "cross_well", "--rep-group-key", "donor"])


def member_argv(python, runner, bank_glob, out_dir, lr="0.001"):
    """member_seed1.<n>.argv: SBI hpc/pipeline/stages/best_fit.py
    _member_argv_file (lines 447-488): the tuner's `argv` with --seed set to
    the member's seed (line 462), --epochs 40 --passes 40.0 --patience 10
    --split-seed 1 (line 468), --buffer-shards, --threads 48, --resume (line
    479, before the lambdas in build_argv), then --runner-extra:
    --n-posterior-draws 512 (a second occurrence; _runner_extra lines
    490-499) and the replicate flags."""
    return ([python, runner, "--arm", "A1", "--sim-shards", bank_glob, "--out-dir", out_dir,
             "--seed", "1", "--epochs", "40", "--steps-per-epoch", "25"] + _axis_flags(256, lr)
            + ["--strict-semihard", "1", "--num-bins", "8", "--flow-hidden-layers", "2",
               "--split-fracs", "0.85", "0.1", "0.05", "--split-seed", "1", "--passes", "40.0",
               "--patience", "10", "--buffer-shards", "4", "--threads", "48", "--resume",
               "--lambda-dsn", "0.0", "--lambda-rep", "0.0", "--n-posterior-draws", "512",
               "--rep-pairs", "cross_well", "--rep-group-key", "donor"])


def ledger_argv(python, runner, bank_glob, out_dir):
    """A ledger record's `argv`: SBI hpc/joint/stage4/npe_tune_joint.py
    cmd_evaluate (lines 565-591, `"argv": argv` line 591): build_argv with
    --out-dir <runs>/<trial id>, the search's --seed 0, no --split-seed,
    --resume (the trial's command always passes it: search.py _trial_argv,
    lines 488-493), then --runner-extra (the replicate flags)."""
    return ([python, runner, "--arm", "A1", "--sim-shards", bank_glob, "--out-dir", out_dir,
             "--seed", "0", "--epochs", "20", "--steps-per-epoch", "25"] + _axis_flags(384)
            + ["--strict-semihard", "1", "--num-bins", "8", "--flow-hidden-layers", "2",
               "--split-fracs", "0.85", "0.1", "0.05", "--passes", "6.0", "--patience", "99",
               "--buffer-shards", "4", "--threads", "48", "--resume", "--lambda-dsn", "0.0",
               "--lambda-rep", "0.0", "--rep-pairs", "cross_well", "--rep-group-key", "donor"])


# the extraction flags file as Sbi-extractor's list_extraction_jobs.py writes
# it (extractor/list_extraction_jobs.py lines 190-195; the tracked file
# extractor/extraction_flags.sh at sci/coarse 220d97f, lines 1-3)
FLAGS_FILE_TEXT = ("# generated by list_extraction_jobs.py -- do not edit by hand;\n"
                   "# re-run the generator if cohort.* changes in the config.\n"
                   "EXTRA_FLAGS=\"--fs-raw 10110.09 --base 1 --grid-width 48 --n-subsets 9 "
                   "--electrodes-per-subset 9 --mfr-threshold 0.1 --w-size 0.01 "
                   "--gaussian-window 0.02\"\n")
EXTRA_FLAGS = ["--fs-raw", "10110.09", "--base", "1", "--grid-width", "48", "--n-subsets", "9",
               "--electrodes-per-subset", "9", "--mfr-threshold", "0.1", "--w-size", "0.01",
               "--gaussian-window", "0.02"]

# ------------------------------------------------ the test doubles --------

# the runner's double: the real runner's ARMS and build_parser (lifted from
# hpc/joint/stage3/run_joint_arms.py), and a main that writes a record shaped
# like the runner's (lines 1258-1291: seed, split_seed, loader, threads,
# steps_per_epoch_effective, passes, n_train, n_sel, n_report, L, history,
# config = vars(args)) under the runner's stem rule (lines 881-882), with
# history entries as joint_train.train_joint's (stage2/joint_train.py lines
# 353-394: epoch, npe, val_npe)
FAKE_RUNNER_HEAD = '''#!/usr/bin/env python3
"""Test double of run_joint_arms.py: its own parser, a stub main."""
import argparse
import json
import math
import os
import sys


'''
FAKE_RUNNER_MAIN = '''


def main():
    a = build_parser().parse_args()
    split = a.seed if a.split_seed is None else a.split_seed
    stem = ("%s_seed%d" % (a.arm, a.seed) if split == a.seed
            else "%s_split%d_seed%d" % (a.arm, split, a.seed))
    os.makedirs(a.out_dir, exist_ok=True)
    n_train = 100
    steps = (int(math.ceil(a.passes / a.epochs * n_train / float(a.b_sim)))
             if a.passes is not None else a.steps_per_epoch)
    # joint_train.train_joint's rule (stage2/joint_train.py lines 236,
    # 366-369, 394, 419-423): the best score starts at inf and improves by
    # more than 1e-6; after an epoch's record, stop when epoch - best_epoch
    # >= patience. This score falls to epoch 19 and rises after it, so a
    # patience below the epochs left stops the run early.
    hist, best, best_e = [], float("inf"), -1
    for e in range(a.epochs):
        v = float("nan") if e == 5 else (1.0 - 0.01 * e if e <= 19 else 0.81 + 0.01 * (e - 19))
        hist.append({"epoch": e, "npe": 0.0, "val_npe": v})
        if v < best - 1e-6:
            best, best_e = v, e
        if a.patience > 0 and e - best_e >= a.patience:
            break
    rec = {"arm": a.arm, "seed": a.seed, "split_seed": split, "passes": a.passes,
           "n_train": n_train, "n_sel": 12, "n_report": 8, "steps_per_epoch_effective": steps,
           "L": -1.5, "threads": a.threads,
           "loader": {"buffer_shards": a.buffer_shards, "streamed": a.buffer_shards >= 1},
           "history": hist, "config": vars(a)}
    with open(os.path.join(a.out_dir, stem + ".json"), "w") as fh:
        json.dump(rec, fh, default=str)
    print("written          : %s.json" % os.path.join(a.out_dir, stem))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

# Block T's double (its contract, spec sec. 4 T lines 312-340): the runner as
# a child, then a gc_timing/1 JSON with fixed phases (the known answers)
FAKE_TIMED_RUN = '''#!/usr/bin/env python3
"""Test double of timed_run.py: the contract's CLI and JSON, fixed numbers."""
import json
import subprocess
import sys

a = sys.argv[1:]
k = a.index("--")
timing = a[a.index("--timing-json") + 1]
rc = subprocess.call([sys.executable] + a[k + 1:])
args = a[k + 2:]
buf = int(args[args.index("--buffer-shards") + 1]) if "--buffer-shards" in args else 0
doc = {"schema": "gc_timing/1", "argv": a[k + 1:], "runner": a[k + 1], "exit_code": rc,
       "error": None if rc == 0 else "runner exited %d" % rc,
       "t_start_utc": "2026-12-17T10:00:00Z", "t_end_utc": "2026-12-17T12:00:00Z",
       "total_s": 7200.0, "setup_s": 100.0, "train_joint_s": 6800.0, "train_joint_calls": 1,
       "scoring_calls": [{"start_s": 150.0, "end_s": 235.0, "dur_s": 85.0}] * 20,
       "scoring_total_s": 1700.0, "training_s": 5100.0, "post_s": 300.0, "epochs_scored": 20,
       "host_maxrss_gib": 3.25 if buf else 14.5,
       "torch_threads": int(args[args.index("--threads") + 1]), "device": "cuda",
       "gpu_name": "NVIDIA A100-SXM4-40GB", "gpu_peak_allocated_gib": 27.1,
       "gpu_peak_reserved_gib": 28.7, "cuda_visible_devices": "2"}
with open(timing, "w") as fh:
    json.dump(doc, fh)
print("TIMED RUN OK: total 7200.0 s, training 5100.0 s, scoring 1700.0 s (25.0 %), epochs 20")
sys.exit(rc)
'''

# ANN's process_campaign.py: its CLI (hpc/MEA Traces/process_campaign.py
# lines 573-604) and its last line `[mea] %d topos, %d/%d iters processed in
# %.1f s` (lines 469-470); here the seconds are 2.0 * n_side
FAKE_PROCESS_CAMPAIGN = '''#!/usr/bin/env python3
"""Test double of process_campaign.py."""
import argparse
import os

p = argparse.ArgumentParser()
for f in ("--campaign", "--out", "--library"):
    p.add_argument(f)
for f in ("--workers", "--limit_iters", "--limit_topos", "--n_side"):
    p.add_argument(f, type=int)
for f in ("--pitch", "--edge", "--fs"):
    p.add_argument(f, type=float)
a = p.parse_args()
assert os.path.isfile(a.library), a.library
assert any(n.startswith("topo_") for n in os.listdir(a.campaign)), a.campaign
os.makedirs(a.out, exist_ok=True)
print("[mea] 1 topo(s) found, dispatching over %d worker(s)" % a.workers)
print("[mea] %d topos, %d/%d iters processed in %.1f s"
      % (1, a.limit_iters, a.limit_iters, 2.0 * a.n_side))
'''

# Sbi-extractor's extractor/run_channel_subset_extraction.py: its CLI (lines
# 147-185) and its fragment traces_meta.json (lines 240-243; source_folder
# line 121, argv line 122)
FAKE_EXTRACTOR = '''#!/usr/bin/env python3
"""Test double of run_channel_subset_extraction.py."""
import argparse
import json
import os
import sys

p = argparse.ArgumentParser()
p.add_argument("folder")
p.add_argument("--out-dir", required=True)
p.add_argument("--mode", default="multichannel")
for f, t in (("--n-subsets", int), ("--electrodes-per-subset", int), ("--mfr-threshold", float),
             ("--mfr-max", float), ("--fs-raw", float), ("--base", int), ("--grid-width", int),
             ("--w-size", float), ("--gaussian-window", float)):
    p.add_argument(f, type=t)
p.add_argument("--centre-rule")
p.add_argument("--no-plots", action="store_true")
a = p.parse_args()
os.makedirs(a.out_dir, exist_ok=True)
meta = {"T_rec": 600.0, "n_present": 2304, "extractor_commit": "abc1234",
        "source_folder": os.path.abspath(a.folder), "argv": " ".join(sys.argv), "mode": a.mode}
with open(os.path.join(a.out_dir, "traces_meta.json"), "w") as fh:
    json.dump(meta, fh)
print("mode=%s  X.shape=(9, 60000)" % a.mode)
'''

FAKE_QSUB = '''#!/bin/bash
# fake qsub (test): records its arguments, prints a job id; never a real one
log="${FAKE_QSUB_LOG:?}"
n=$(( $(cat "$log.count" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$log.count"
{ echo "CALL $n"; printf '%s\\n' "$@"; echo "END"; } >> "$log"
if [ -n "${FAKE_QSUB_FAIL:-}" ]; then echo "qsub: fake failure" >&2; exit 1; fi
echo "${n}000.fakepbs"
'''
FAKE_PBSNODES = '''#!/bin/bash
# fake pbsnodes -a (test), PBS Pro's layout
cat <<'EOF'
gpu01
     Mom = gpu01.cluster
     state = free
     pcpus = 48
     resources_available.mem = 1048576000kb
     resources_available.ncpus = 48
     resources_available.ngpus = 4
     resources_assigned.ncpus = 12
     resources_assigned.ngpus = 1

cpu01
     Mom = cpu01.cluster
     state = job-busy
     resources_available.mem = 395964mb
     resources_available.ncpus = 48
     resources_assigned.ncpus = 48
EOF
'''
FAKE_QMGR = '''#!/bin/bash
# fake qmgr -c "list queue <q>" (test): gpu and intel listed, cpu refused
case "${2:-}" in
  "list queue gpu") printf 'Queue gpu\\n    queue_type = Execution\\n    resources_max.walltime = 24:00:00\\n    resources_max.ngpus = 4\\n    max_run = [u:PBS_GENERIC=4]\\n    enabled = True\\n    started = True\\n' ;;
  "list queue intel") printf 'Queue intel\\n    queue_type = Execution\\n    resources_max.walltime = 240:00:00\\n    enabled = True\\n    started = True\\n' ;;
  *) echo "qmgr obj= svr=default: Unauthorized Request" >&2; exit 1 ;;
esac
'''
FAKE_QSTAT = '''#!/bin/bash
# fake qstat (test): knows no job
echo "qstat: Unknown Job Id ${1:-}" >&2
exit 1
'''
FAKE_NVIDIA_SMI = '''#!/bin/bash
# fake nvidia-smi (test): a node without a GPU (no line); never the real one
exit 0
'''


def fake_runner_source(device_flag=True):
    """The runner's double: the real runner's ARMS and build_parser, with the
    stub main above. device_flag False renames --device, as a runner that
    predates block 39 (SBI sci/pipeline b4584cf) declares none."""
    text = RUNNER.read_text()
    tree = ast.parse(text)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
              and n.name == "build_parser")
    arms = next(n for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", "") == "ARMS")
    src = ast.get_source_segment(text, arms) + "\n\n\n" + ast.get_source_segment(text, fn)
    if not device_flag:
        src = src.replace('"--device"', '"--no-such-device-flag"')
    return FAKE_RUNNER_HEAD + src + FAKE_RUNNER_MAIN


class Tree(object):
    """A fake davinci tree in a temp dir (see the module docstring)."""

    def __init__(self, search_runner_device=True, edit=None, search_runner_text=None):
        self.tmp = tempfile.mkdtemp(prefix="gck_")
        self.home = os.path.join(self.tmp, "home")
        self.bin = os.path.join(self.tmp, "bin")
        self.qsub_log = os.path.join(self.tmp, "qsub.log")
        text = REAL_CONFIG.read_text().replace(DAVINCI_HOME, self.home)
        cfg = json.loads(text)
        cfg["runs"]["n_target"] = N_TARGET
        if edit is not None:
            edit(cfg)
        self.cfg_path = os.path.join(self.tmp, "gc_test.json")
        _write(self.cfg_path, json.dumps(cfg, indent=1))
        self.cfg = GC.load_config(self.cfg_path)
        R = self.cfg["runs"]
        self.gc_root = self.cfg["gc_root"]
        rx = 0o755
        for name, text_ in (("qsub", FAKE_QSUB), ("pbsnodes", FAKE_PBSNODES), ("qmgr", FAKE_QMGR),
                            ("qstat", FAKE_QSTAT), ("nvidia-smi", FAKE_NVIDIA_SMI)):
            _write(os.path.join(self.bin, name), text_, rx)
        # the gcredits checkout (runs.checkout)
        self.checkout = R["checkout"]
        self.runner = os.path.join(self.checkout, MR.RUNNER_REL)
        _write(self.runner, fake_runner_source(True), rx)
        _write(os.path.join(self.checkout, MR.TIMED_RUN_REL), FAKE_TIMED_RUN, rx)
        for rel, real in ((MR.GC_MEASURE_REL, GC_MEASURE), (MR.DEVICE_CHECK_REL, DEVICE_CHECK),
                          (os.path.join("hpc", "pipeline", "jobs", "activate_env.sh"),
                           ACTIVATE_ENV)):
            p = os.path.join(self.checkout, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            os.symlink(str(real), p)
        self.device_check = os.path.join(self.checkout, MR.DEVICE_CHECK_REL)
        # the search's checkout: the runner the ledger record names
        self.search_checkout = os.path.join(self.home, "SBI")
        self.search_runner = os.path.join(self.search_checkout, MR.RUNNER_REL)
        _write(self.search_runner, search_runner_text or fake_runner_source(search_runner_device),
               rx)
        os.makedirs(os.path.join(self.search_checkout, "hpc", "pipeline", "jobs"))
        os.symlink(str(ACTIVATE_ENV), os.path.join(self.search_checkout, "hpc", "pipeline",
                                                   "jobs", "activate_env.sh"))
        # the bank
        self.bank_glob = R["bank_glob"]
        self.bank_dir = os.path.dirname(self.bank_glob)
        self.shards = write_bank(self.bank_dir, make_rng())
        py = os.path.join(self.home, ".conda", "envs", "sbi_env", "bin", "python")
        # G2: the gate's argv
        self.gate = R["g2"]["source_argv"]
        search_dir = os.path.dirname(os.path.dirname(self.gate))
        _write(self.gate, "\n".join(gate_argv(py, self.search_runner, self.bank_glob,
                                              os.path.join(search_dir, "gate", "b512"))) + "\n")
        # G3: three member argv files; the newest is .10 (numerically, not by name)
        jobs = os.path.dirname(R["g3"]["source_argv_glob"])
        member_dir = os.path.join(os.path.dirname(jobs), "member_seed1")
        for n, lr in ((0, "0.001"), (2, "0.002"), (10, "0.003")):
            _write(os.path.join(jobs, "member_seed1.%d.argv" % n),
                   "\n".join(member_argv(py, self.search_runner, self.bank_glob, member_dir,
                                         lr)) + "\n")
        self.member_newest = os.path.join(jobs, "member_seed1.10.argv")
        # SIGMA: the finalist's ledger record, a record set aside, another trial
        trials = os.path.dirname(R["sigma"]["source_record_glob"])
        self.ledger = os.path.join(trials, TRIAL_ID + ".json")
        rec = {"trial_id": TRIAL_ID, "tag": None, "config": {"batch_size_npe": 384}, "arm": "A1",
               "seeds": [0], "argv": ledger_argv(py, self.search_runner, self.bank_glob,
                                                 os.path.join(search_dir, "runs", TRIAL_ID)),
               "status": "ok", "nll": -1.2}
        _write(self.ledger, json.dumps(rec))
        _write(self.ledger + ".set_aside1", json.dumps(rec))
        _write(os.path.join(trials, "0123456789ab.json"), json.dumps(rec))
        # G5: the ANN tools, a task without topo_* first, then one with
        g5 = R["g5"]
        self.tools = g5["tools"]
        _write(os.path.join(self.tools, "process_campaign.py"), FAKE_PROCESS_CAMPAIGN, rx)
        _write(os.path.join(self.tools, "eap_library.npz"), "library\n")
        camp = os.path.dirname(g5["campaign_glob"])
        os.makedirs(os.path.join(camp, "sweep_00_task0"))
        os.makedirs(os.path.join(camp, "sweep_01_task1", "topo_00000"))
        os.makedirs(os.path.join(camp, "sweep_02_task2", "topo_00000"))
        self.task = os.path.join(camp, "sweep_01_task1")
        # G8: the extractor, its flags, the cohort manifest and the first well's fragment
        g8 = R["g8"]
        self.sbix = g8["sbix"]
        _write(os.path.join(self.sbix, MR.EXTRACTOR_REL), FAKE_EXTRACTOR, rx)
        _write(g8["flags_file"], FLAGS_FILE_TEXT)
        root = os.path.dirname(g8["cohort_manifest"])
        self.well = os.path.join(self.home, "LindDUP15HD", "plate1", "ptrain_A1")
        os.makedirs(self.well)
        # the manifest's well entries: Sbi-extractor cohort_manifest.py lines 375-392, 416
        _write(g8["cohort_manifest"], json.dumps({
            "manifest_version": 1, "extract_root": root,
            "wells": [{"culture": "plate1_A1", "out_dir": "dup/plate1_A1", "n_archives": 9,
                       "T_rec": 600.0, "n_present": 2304, "n_samples_raw": 6066054},
                      {"culture": "plate1_B2", "out_dir": "dup/plate1_B2", "n_archives": 9,
                       "T_rec": 600.0, "n_present": 2200, "n_samples_raw": 6066054}]}))
        self.fragment = os.path.join(root, "dup", "plate1_A1", "traces_meta.json")
        _write(self.fragment, json.dumps({"source_folder": self.well, "T_rec": 600.0}))

    # ----------------------------------------------------------- helpers ---
    def env(self, **extra):
        e = dict(os.environ)
        for k in ("DRYRUN", "FAKE_QSUB_FAIL", "PBS_JOBID", "PBS_QUEUE", "CUDA_VISIBLE_DEVICES"):
            e.pop(k, None)
        e["PATH"] = self.bin + os.pathsep + e.get("PATH", "")
        e["PYTHONDONTWRITEBYTECODE"] = "1"
        e["GC_CONFIG"] = self.cfg_path
        e["GC_PYTHON"] = sys.executable
        e["FAKE_QSUB_LOG"] = self.qsub_log
        e["GIT_CONFIG_NOSYSTEM"] = "1"
        e["GIT_CEILING_DIRECTORIES"] = os.path.dirname(self.tmp)
        e.update(extra)
        return e

    def run(self, argv, **extra):
        return subprocess.run(argv, env=self.env(**extra), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True, timeout=600)

    def make_runs(self, *args):
        return self.run([sys.executable, str(MAKE_RUNS), "--config", self.cfg_path] + list(args))

    def launcher(self, *args, **extra):
        return self.run(["bash", str(LAUNCHER)] + list(args), **extra)

    def run_dir(self, name):
        return os.path.join(self.gc_root, "runs", name)

    def run_json(self, name):
        with open(os.path.join(self.run_dir(name), "run.json")) as fh:
            return json.load(fh)

    def qsub_calls(self):
        if not os.path.isfile(self.qsub_log):
            return []
        calls, cur = [], None
        with open(self.qsub_log) as fh:
            for line in fh.read().splitlines():
                if line.startswith("CALL "):
                    cur = []
                elif line == "END":
                    calls.append(cur)
                    cur = None
                elif cur is not None:
                    cur.append(line)
        return calls

    def emulate_pbs(self, name, job_id):
        """Run a planned job as PBS runs its qsub line: the -v variables in
        the environment, the script, stdout and stderr to the -o file (-j
        oe); PBS_JOBID set; SKIP_CONDA=1 (activate_env.sh: nothing
        activated)."""
        q = self.run_json(name)["qsub"]
        variables = dict(kv.split("=", 1) for kv in q[q.index("-v") + 1].split(","))
        log = q[q.index("-o") + 1]
        variables.update(SKIP_CONDA="1", PBS_JOBID=job_id, PBS_QUEUE=q[q.index("-q") + 1])
        with open(log, "w") as fh:
            rc = subprocess.run(["bash", q[-1]], env=self.env(**variables), stdout=fh,
                                stderr=subprocess.STDOUT, timeout=600).returncode
        return rc, log

    def close(self):
        if os.environ.get("GCK_KEEP"):
            print("kept: %s" % self.tmp)
            return
        shutil.rmtree(self.tmp, ignore_errors=True)


def _assert_ok(proc, what):
    assert proc.returncode == 0, "%s exited %d:\n%s" % (what, proc.returncode, proc.stdout[-3000:])


def _last_line(proc):
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _measure(tmp, cmd, label="m"):
    js = os.path.join(tmp, "measure_%s.json" % label)
    proc = subprocess.run([sys.executable, str(GC_MEASURE), "--json", js, "--label", label, "--"]
                          + cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, timeout=120)
    with open(js) as fh:
        return proc, json.load(fh)


def _executed_tree():
    """A planned tree whose g2_c12, g2_c12_mem, g3_c12, sigma_seed1, g5 and
    g8_hd jobs ran through device_check.pbs (emulate_pbs); sigma_seed2
    submitted (marker only); the rest planned."""
    t = Tree()
    _assert_ok(t.make_runs("plan"), "make_runs.py plan")
    jobs = {"g2_c12": "5001.fakepbs", "g2_c12_mem": "5002.fakepbs", "g3_c12": "5003.fakepbs",
            "sigma_seed1": "5004.fakepbs", "g5": "5005.fakepbs", "g8_hd": "5006.fakepbs"}
    for name, jid in sorted(jobs.items()):
        with open(os.path.join(t.run_dir(name), MR.SUBMIT_MARKER), "w") as fh:
            fh.write("%s\t2026-12-17T09:00:00Z\n" % jid)
        rc, log = t.emulate_pbs(name, jid)
        assert rc == 0, "%s: device_check.pbs exited %d:\n%s" % (name, rc, open(log).read()[-3000:])
    with open(os.path.join(t.run_dir("sigma_seed2"), MR.SUBMIT_MARKER), "w") as fh:
        fh.write("5007.fakepbs\t2026-12-17T09:00:00Z\n")
    return t, jobs


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    t = Tree()
    try:
        # (a) the subset: whole shards in name order until >= n_target
        for n_target, n_shards, n in ((100, 3, 120), (120, 3, 120), (121, 4, 180), (1, 1, 30),
                                      (250, 5, 250)):
            out = os.path.join(t.tmp, "subset_%d" % n_target)
            doc = MR.make_subset(t.bank_glob, n_target, out)
            assert doc["n"] == n and len(doc["shards"]) == n_shards, (n_target, doc)
            assert [s["rows"] for s in doc["shards"]] == list(SHARD_ROWS[:n_shards]), doc
            assert [s["name"] for s in doc["shards"]] == ["shard_%04d.npz" % k
                                                          for k in range(n_shards)]
            names = sorted(os.listdir(out))
            want = sorted(["SUBSET.json"] + ["shard_%04d.npz" % k for k in range(n_shards)]
                          + ["shard_%04d.json" % k for k in range(n_shards)])
            assert names == want, names
            for k in range(n_shards):
                for ext in (".npz", ".json"):
                    p = os.path.join(out, "shard_%04d%s" % (k, ext))
                    assert os.path.islink(p) and os.readlink(p) == os.path.splitext(
                        t.shards[k])[0] + ext, p
        # (b) gc_measure.py on `sleep 0.3`: sleep guarantees >= 0.3 s; spawning
        # and reaping one small process costs milliseconds, and 0.3 s more
        # covers a loaded machine
        proc, m = _measure(t.tmp, ["sleep", "0.3"], "sleep")
        assert proc.returncode == 0 and m["exit_code"] == 0, (proc.returncode, m)
        assert 0.3 <= m["wall_s"] < 0.6, m["wall_s"]
        assert m["user_s"] + m["sys_s"] < 0.1, m        # sleep burns no CPU
        # a child that burns 0.3 s of CPU and holds 200 MiB: user + sys >= 0.3
        # (the burn is measured by the child's own process_time); 200 MiB =
        # 0.1953 GiB, the interpreter adds tens of MiB (below 0.6)
        code = ("import time\nb = b'1' * (200 * 1024 * 1024)\nt = time.process_time()\n"
                "while time.process_time() - t < 0.3:\n    pass\n")
        proc, m = _measure(t.tmp, [sys.executable, "-c", code], "burn")
        assert proc.returncode == 0, proc.stderr
        assert m["user_s"] + m["sys_s"] >= 0.3 - 0.01, m          # 10 ms: rusage rounding
        assert 0.195 <= m["maxrss_gib_children"] < 0.6, m["maxrss_gib_children"]
    finally:
        t.close()

    # (c) runs_summary on runs executed end to end, with known numbers
    t, jobs = _executed_tree()
    try:
        qstat = {"5004.fakepbs": GC.parse_qstat_text(
            "Job Id: 5004.fakepbs\n    resources_used.walltime = 01:30:00\n"
            "    resources_used.cput = 70:00:00\n    resources_used.mem = 10485760kb\n"
            "    Exit_status = 0\n")}
        S = dict((s["name"], s) for s in RS.summarise(t.gc_root, t.cfg, qstat))
        g2 = S["g2_c12"]
        # the double: total 7200 s = 2 h; record passes 6.0, n_train 100; N = 120
        check_close("u_N", g2["derived"]["u_N"], 2.0 / (6.0 * 120))
        check_close("u_train", g2["derived"]["u_train"], 2.0 / (6.0 * 100))
        check_close("scoring share", g2["timing"]["scoring_share"], 1700.0 / 6800.0)
        assert g2["record"]["epochs_run"] == 20 and g2["record"]["best_epoch"] == 19, g2["record"]
        check_close("l_sel", g2["record"]["l_sel"], 1.0 - 0.01 * 19)
        assert g2["record"]["epochs"] == 20 and g2["record"]["b_sim"] == 512, g2["record"]
        assert g2["job_ids"] == ["5001.fakepbs"] and g2["status"] == "ok", g2
        assert S["g2_c12_mem"]["timing"]["host_maxrss_gib"] == 14.5
        assert S["g2_c12"]["timing"]["host_maxrss_gib"] == 3.25
        # G5: [mea] seconds 2.0 * n_side over 20 simulations (limit_iters 20)
        g5 = S["g5"]
        assert [m["n_side"] for m in g5["measures"]] == [1, 3, 4, 5, 8], g5["measures"]
        for m in g5["measures"]:
            check_close("s_per_sim n_side %d" % m["n_side"], m["s_per_sim"],
                        float("%.1f" % (2.0 * m["n_side"])) / 20)
            assert m["electrodes"] == m["n_side"] ** 2 and m["workers"] == 1, m
            assert m["mea"]["done"] == 20 and m["exit_code"] == 0, m
        # G8: core seconds = user + sys; the double's fragment
        g8 = S["g8_hd"]["measures"][0]
        check_close("g8 core_s", g8["core_s"], g8["user_s"] + g8["sys_s"])
        assert S["g8_hd"]["fragment"]["T_rec"] == 600.0
        assert S["g8_hd"]["fragment"]["n_present"] == 2304
        assert S["g8_hd"]["commit"] == "abc1234", S["g8_hd"]["commit"]
        # SIGMA: the record H1 reads, the PBS wall 01:30:00 = 1.5 h
        assert os.path.isfile(os.path.join(t.run_dir("sigma_seed1"), "A1_split0_seed1.json"))
        assert S["sigma_seed1"]["record"]["split_seed"] == 0, S["sigma_seed1"]["record"]
        rows = RS.rows_runs(list(S.values()))
        wall = [r for r in rows if r["item"] == "SIGMA" and r["quantity"].startswith(
            "sigma_seed1: wall")]
        assert len(wall) == 1, wall
        check_close("sigma wall", wall[0]["value"], 1.5)
        u = [r for r in rows if r["quantity"].startswith("g2_c12 (") and "u_N" in r["quantity"]]
        assert len(u) == 1 and u[0]["unit"] == RS.U_UNIT, u
        check_close("u_N row", u[0]["value"], 2.0 / (6.0 * 120))
        s5 = [r for r in rows if r["item"] == "G5" and "n_side 4 " in r["quantity"]
              and "seconds per simulation" in r["quantity"]]
        assert len(s5) == 1, s5
        check_close("g5 row", s5[0]["value"], 8.0 / 20)
    finally:
        t.close()


def test_reference():
    # (a) the converted commands parsed by the runner's own parser
    p = runner_parser()
    py, runner, bank = "/e/bin/python", "/h/SBI/hpc/joint/stage3/run_joint_arms.py", "/b/shard_*.npz"
    gc_runner = "/g/SBI_gcredits/hpc/joint/stage3/run_joint_arms.py"
    cases = [
        ("gate -> g2_c24", gate_argv(py, runner, bank, "/t/S-A1/gate/b512"),
         dict(out_dir="/gc/runs/g2_c24", device="cuda", threads=24, sim_shards="/gc/sub/s_*.npz",
              runner=gc_runner, wrapper="/g/t.py", timing_json="/gc/runs/g2_c24/timing.json"),
         dict(out_dir="/gc/runs/g2_c24", device="cuda", threads=24, sim_shards="/gc/sub/s_*.npz",
              buffer_shards=4, seed=0, split_seed=None)),
        ("gate -> g2_c12_mem", gate_argv(py, runner, bank, "/t/S-A1/gate/b512"),
         dict(out_dir="/gc/runs/m", device="cuda", threads=12, buffer_shards=0),
         dict(buffer_shards=0, threads=12, seed=0, split_seed=None)),
        ("member -> g3", member_argv(py, runner, bank, "/r/best/member_seed1"),
         dict(out_dir="/gc/runs/g3_c12", device="cuda", threads=12),
         dict(seed=1, split_seed=1, threads=12, device="cuda", passes=40.0, patience=10)),
        ("member, new seed", member_argv(py, runner, bank, "/r/best/member_seed1"),
         dict(out_dir="/gc/runs/x", device="cpu", threads=8, seed=7),
         dict(seed=7, split_seed=1)),
        ("ledger -> sigma_seed3", ledger_argv(py, runner, bank, "/t/S-A1/runs/" + TRIAL_ID),
         dict(out_dir="/gc/runs/sigma_seed3", device="cpu", threads=48, seed=3),
         dict(seed=3, split_seed=0, device="cpu", threads=48, sim_shards=bank)),
        ("ledger, explicit split seed", ledger_argv(py, runner, bank, "/t/r/" + TRIAL_ID),
         dict(out_dir="/gc/runs/y", device="cpu", threads=4, seed=3, split_seed=5),
         dict(seed=3, split_seed=5)),
    ]
    changeable = {"out_dir", "device", "threads", "sim_shards", "buffer_shards", "seed",
                  "split_seed", "resume", "dry_run", "stop_after_epoch", "probe_steps",
                  "probe_val_rows", "probe_full_loss"}
    for label, src, kw, expect in cases:
        out = MR.convert_argv(list(src), **kw)
        r, args = MR.runner_part(out)
        assert r == kw.get("runner", runner), (label, r)
        assert out[0] == "python3", (label, out[0])
        if kw.get("wrapper"):
            assert out[:5] == ["python3", kw["wrapper"], "--timing-json", kw["timing_json"], "--"], out
        a_src, a_out = vars(p.parse_args(src[2:])), vars(p.parse_args(args))
        changed = set(k for k in a_src if a_src[k] != a_out[k])
        assert changed <= changeable, (label, changed - changeable)
        for k, v in expect.items():
            assert a_out[k] == v, (label, k, a_out[k], v)
        assert a_out["probe_steps"] is None and not a_out["resume"] and not a_out["dry_run"], label
        assert not a_out["probe_full_loss"] and a_out["stop_after_epoch"] is None, label
        # every other argument kept, in its order
        assert (strip_flags(args, SET_VALUED + DROP_VALUED, DROP_BOOLEAN)
                == strip_flags(src[2:], SET_VALUED + DROP_VALUED, DROP_BOOLEAN)), label
    # (b) the subset as the runner's streaming loader opens it
    t = Tree()
    try:
        out = os.path.join(t.tmp, "sub")
        doc = MR.make_subset(t.bank_glob, N_TARGET, out)
        links = sorted(os.path.join(out, s["name"]) for s in doc["shards"])
        idx = LB.ShardIndex(links)
        ref = LB.ShardIndex(t.shards[:3])
        assert idx.n_rows == doc["n"] == 120, (idx.n_rows, doc["n"])
        assert_array_equal(idx.offsets, np.concatenate([[0], np.cumsum(SHARD_ROWS[:3])]))
        assert_array_equal(idx.theta, ref.theta)
        assert_array_equal(idx.load_x(2), ref.load_x(2))
    finally:
        t.close()
    # (c) the GPU summary for the log's index against a brute-force mean
    tmp = tempfile.mkdtemp(prefix="gck_")
    try:
        log = os.path.join(tmp, "run.log")
        # device_check.pbs lines 60-64 (job line) and 97 (gpu choice)
        _write(log, "host             : gpu01\njob              : 77.fakepbs  queue gpu\n"
                    "repo             : /x/SBI_gcredits (abc1234)\n"
                    "gpu choice       : index 2 (GPU-b): 0 other process(es), 3 MiB in use, 0 %"
                    " busy at the start -> idle; CUDA_VISIBLE_DEVICES=2\nDEVICE_CHECK EXIT: 0\n")
        rows = [(0, 90, 37000), (2, 10, 500), (2, 50, 20000), (0, 95, 37100), (2, 60, 27000),
                (2, 80, 26000)]
        csv = os.path.join(tmp, "run.gpu_util.csv")
        # device_check.pbs line 132: nvidia-smi --query-gpu=timestamp,index,
        # utilization.gpu,memory.used --format=csv -l 5
        _write(csv, "timestamp, index, utilization.gpu [%], memory.used [MiB]\n" + "".join(
            "2026/12/17 10:00:%02d.000, %d, %d %%, %d MiB\n" % (5 * k, i, u, mm)
            for k, (i, u, mm) in enumerate(rows)))
        f = RS.log_facts(log)
        assert f["gpu_index"] == 2 and f["job_ids"] == ["77.fakepbs"] and f["exit"] == 0, f
        assert f["repo_commit"] == "abc1234", f
        g = GC.gpu_util_summary(csv, f["gpu_index"])
        want = [u for i, u, _m in rows if i == 2]
        check_close("gpu mean", g["mean_util"], sum(want) / float(len(want)))
        assert g["max_mem_mib"] == 27000.0, g
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_convergence():
    raise unittest.SkipTest("not a discretisation: nothing is refined")


def test_invariants():
    t = Tree()
    try:
        bank_before = listing(t.bank_dir)
        everything = listing(t.tmp)
        # show writes nothing anywhere, calls no qsub
        proc = t.make_runs("show")
        _assert_ok(proc, "make_runs.py show")
        assert _last_line(proc) == "SHOW OK: 12 run(s); nothing written", _last_line(proc)
        assert listing(t.tmp) == everything, "show wrote something"
        # plan writes only under $GC_ROOT, never the sources; no qsub
        proc = t.make_runs("plan")
        _assert_ok(proc, "make_runs.py plan")
        after = listing(t.tmp)
        gc_rel = os.path.relpath(t.gc_root, t.tmp)
        outside = dict((k, v) for k, v in after.items()
                       if not (k == gc_rel or k.startswith(gc_rel + os.sep)))
        assert outside == everything, sorted(set(outside.items()) ^ set(everything.items()))[:5]
        assert listing(t.bank_dir) == bank_before, "a source shard or sidecar was written"
        # launch_runs.sh check reads only
        before = listing(t.tmp)
        proc = t.launcher("check")
        _assert_ok(proc, "launch_runs.sh check")
        assert listing(t.tmp) == before, "check wrote something"
        assert t.qsub_calls() == [], "plan, show or check called qsub"
        # every planned command: nothing dropped remains, the out-dir is the run folder
        for doc in MR.plan_runs(t.cfg, write=False):
            with open(doc["argv_file"]) as fh:
                argv = fh.read().splitlines()
            r, args = MR.runner_part(argv)
            if r is None:
                continue
            for flag in DROP_VALUED + DROP_BOOLEAN:
                assert flag not in args, (doc["name"], flag)
            for flag in ("--out-dir", "--threads", "--seed"):
                assert args.count(flag) == 1, (doc["name"], flag)
            # --device only on a cuda run: the fake sources carry none (amendment 2)
            assert args.count("--device") == (1 if doc["device"] == "cuda" else 0), doc["name"]
            assert MR.flag_value(args, "--out-dir") == t.run_dir(doc["name"]), doc["name"]
    finally:
        t.close()
    # runs_summary and rows_runs write nothing
    t, _jobs = _executed_tree()
    try:
        before = listing(t.tmp)
        RS.rows_runs(RS.summarise(t.gc_root, t.cfg, None))
        assert listing(t.tmp) == before, "runs_summary wrote something"
    finally:
        t.close()


def test_contract():
    t = Tree()
    try:
        proc = t.make_runs("plan")
        _assert_ok(proc, "make_runs.py plan")
        assert _last_line(proc) == "PLAN OK: 12 run(s)", _last_line(proc)
        R = t.cfg["runs"]
        sub = os.path.join(t.gc_root, "subset_%d" % N_TARGET)
        with open(os.path.join(sub, "SUBSET.json")) as fh:
            sj = json.load(fh)
        assert set(sj) == {"schema", "source_glob", "n_target", "n", "shards", "created_utc"}, sj
        assert sj["schema"] == "gc_subset/1" and sj["n"] == 120 and sj["n_target"] == N_TARGET
        assert all(set(s) == {"name", "source", "rows"} for s in sj["shards"]), sj["shards"]
        dev = os.path.join(t.checkout, MR.DEVICE_CHECK_REL)
        expect = {
            "g2_c12": ("G2", "trial", "cuda", "gpu", 12, 1, "120gb", "08:00:00", "sbi_gpu"),
            "g2_c24": ("G2", "trial", "cuda", "gpu", 24, 1, "120gb", "08:00:00", "sbi_gpu"),
            "g2_c48": ("G2", "trial", "cuda", "gpu", 48, 1, "120gb", "08:00:00", "sbi_gpu"),
            "g2_c12_mem": ("G2", "trial", "cuda", "gpu", 12, 1, "120gb", "08:00:00", "sbi_gpu"),
            "g3_c12": ("G3", "member", "cuda", "gpu", 12, 1, "120gb", "24:00:00", "sbi_gpu"),
            "g5": ("G5", "redetect", "cpu", "cpu", 1, None, "16gb", "06:00:00", "sbi_export"),
            "g8_hd": ("G8", "extract", "cpu", "cpu", 1, None, "32gb", "06:00:00", "sbi_export"),
        }
        for k in range(1, 6):
            expect["sigma_seed%d" % k] = ("SIGMA", "seed_repeat", "cpu", "intel", 48, None,
                                          "160gb", "120:00:00", "sbi_env")
        assert sorted(os.listdir(os.path.join(t.gc_root, "runs"))) == sorted(MR.RUN_NAMES)
        for name in MR.RUN_NAMES:
            d = t.run_dir(name)
            doc = t.run_json(name)
            assert set(doc) == RUN_KEYS, (name, set(doc) ^ RUN_KEYS)
            assert sorted(os.listdir(d)) == ["run.argv", "run.json"], os.listdir(d)
            item, kind, device, queue, ncpus, ngpus, mem, wall, env = expect[name]
            got = (doc["item"], doc["kind"], doc["device"], doc["queue"], doc["ncpus"],
                   doc["ngpus"], doc["mem"], doc["walltime"], doc["env"])
            assert got == expect[name], (name, got)
            assert doc["schema"] == "gc_run/1" and doc["name"] == name
            assert doc["argv_file"] == os.path.join(d, "run.argv")
            assert doc["log"] == os.path.join(d, "run.log")
            assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", doc["created_utc"])
            assert doc["gpu_util_csv"] == (os.path.join(d, "run.gpu_util.csv")
                                           if device == "cuda" else None), name
            training = item in ("G2", "G3", "SIGMA")
            assert doc["timing_json"] == (os.path.join(d, "timing.json")
                                          if item in ("G2", "G3") else None), name
            assert (doc["N"] == 120 and doc["subset"] == sub) if item in ("G2", "G3") else (
                doc["N"] is None and doc["subset"] is None), name
            for f in ("seed", "split_seed", "buffer_shards", "epochs", "patience", "b_sim"):
                assert isinstance(doc[f], int) if training else doc[f] is None, (name, f)
            assert isinstance(doc["passes"], float) if training else doc["passes"] is None
            # the qsub line: device_check.pbs, MODE=argv, the run's variables
            repo_q = t.search_checkout if item == "SIGMA" else t.checkout
            select = "select=1:ncpus=%d%s:mem=%s" % (ncpus, ":ngpus=%d" % ngpus if ngpus else "",
                                                      mem)
            want = ["qsub", "-N", ("gc_" + name)[:15], "-q", queue, "-l", select,
                    "-l", "walltime=" + wall, "-j", "oe", "-o", os.path.join(d, "run.log"), "-v",
                    "MODE=argv,ENV_NAME=%s,REPO=%s,ARGV_FILE=%s,WORKDIR=%s"
                    % (env, repo_q, os.path.join(d, "run.argv"), d), dev]
            assert doc["qsub"] == want, (name, doc["qsub"], want)
            # run.argv: one argument per line, as device_check.pbs reads it (line 129)
            with open(doc["argv_file"]) as fh:
                text = fh.read()
            assert text.endswith("\n") and "\r" not in text and "\n\n" not in text, name
        g2, g3 = t.run_json("g2_c12"), t.run_json("g3_c12")
        assert (g2["buffer_shards"], g2["seed"], g2["split_seed"], g2["passes"], g2["epochs"],
                g2["patience"], g2["b_sim"]) == (4, 0, 0, 6.0, 20, 99, 512), g2
        assert t.run_json("g2_c12_mem")["buffer_shards"] == 0
        assert g2["source"] == t.gate and g2["repo"] == t.checkout
        assert g3["source"] == t.member_newest, g3["source"]        # .10, not .2
        assert (g3["seed"], g3["split_seed"], g3["passes"], g3["epochs"], g3["patience"],
                g3["b_sim"]) == (1, 1, 40.0, 40, 10, 256), g3
        for k in range(1, 6):
            s = t.run_json("sigma_seed%d" % k)
            assert (s["seed"], s["split_seed"], s["buffer_shards"], s["passes"], s["epochs"]) == (
                k, 0, 4, 6.0, 20), s
            assert s["source"] == t.ledger and s["repo"] == t.search_checkout, s
        with open(t.run_json("sigma_seed4")["argv_file"]) as fh:
            sa = fh.read().splitlines()
        assert sa[:2] == ["python3", t.search_runner], sa[:2]
        assert MR.flag_value(sa, "--sim-shards") == t.bank_glob          # its own bank
        assert "--device" not in sa, sa                       # cpu, the source has none
        g2a = open(g2["argv_file"]).read().splitlines()
        assert g2a[:6] == ["python3", os.path.join(t.checkout, MR.TIMED_RUN_REL), "--timing-json",
                           g2["timing_json"], "--", t.runner], g2a[:6]
        assert MR.flag_value(g2a, "--sim-shards") == os.path.join(sub, "shard_*.npz")
        assert g2a.count("--device") == 1 and MR.flag_value(g2a, "--device") == "cuda"
        # G5: one job, the five commands through gc_measure.py
        g5 = t.run_json("g5")
        assert g5["source"] == t.task and g5["repo"] == t.tools
        assert g5["measure_json"] == [os.path.join(t.run_dir("g5"), "measure_nside%d.json" % k)
                                      for k in (1, 3, 4, 5, 8)], g5["measure_json"]
        argv = open(g5["argv_file"]).read().splitlines()
        assert argv[:2] == ["bash", "-c"] and len(argv) == 3, argv[:2]
        script = argv[2]
        assert script.startswith("rc=0; ") and script.endswith("; exit $rc"), script[-40:]
        steps = script[len("rc=0; "):-len("; exit $rc")].split("; ")
        assert len(steps) == 5, len(steps)
        g = R["g5"]
        for k, step in zip((1, 3, 4, 5, 8), steps):
            assert step.endswith(" || rc=$?"), step[-20:]
            # ANN process_campaign.py's CLI, lines 573-604
            want = ["python3", os.path.join(t.checkout, MR.GC_MEASURE_REL), "--json",
                    os.path.join(t.run_dir("g5"), "measure_nside%d.json" % k), "--label",
                    "nside%d" % k, "--", "python3", os.path.join(t.tools, "process_campaign.py"),
                    "--campaign", t.task, "--out", os.path.join(t.run_dir("g5"), "out_nside%d" % k),
                    "--library", os.path.join(t.tools, "eap_library.npz"), "--workers", "1",
                    "--limit_topos", "1", "--limit_iters", "20", "--n_side", str(k),
                    "--pitch", "60.0", "--edge", "25.0", "--fs", "10110.09"]
            assert shlex.split(step[:-len(" || rc=$?")]) == want, (k, step)
        # G8: the per-well command of run_extractor_array_mea.pbs (lines 171-172)
        g8 = t.run_json("g8_hd")
        assert g8["source"] == t.fragment and g8["repo"] == t.sbix
        assert g8["measure_json"] == os.path.join(t.run_dir("g8_hd"), "measure_extract.json")
        argv = open(g8["argv_file"]).read().splitlines()
        assert argv == (["python3", os.path.join(t.checkout, MR.GC_MEASURE_REL), "--json",
                         g8["measure_json"], "--label", "extract", "--", "python3",
                         os.path.join(t.sbix, MR.EXTRACTOR_REL), t.well, "--out-dir",
                         os.path.join(t.run_dir("g8_hd"), "out"), "--mode", "per_region_single"]
                        + EXTRA_FLAGS), argv
        # the two RUN_NAMES are one
        assert RS.RUN_NAMES == MR.RUN_NAMES
    finally:
        t.close()
    # gc_measure/1, the summary, the rows
    tmp = tempfile.mkdtemp(prefix="gck_")
    try:
        _proc, m = _measure(tmp, ["true"], "true")
        assert set(m) == {"schema", "label", "argv", "exit_code", "t_start_utc", "t_end_utc",
                          "wall_s", "user_s", "sys_s", "maxrss_gib_children", "stdout_tail"}, m
        assert m["schema"] == "gc_measure/1" and m["argv"] == ["true"] and m["label"] == "true"
        assert isinstance(m["stdout_tail"], list)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    t, jobs = _executed_tree()
    try:
        summary = RS.summarise(t.gc_root, t.cfg, None)
        assert [s["name"] for s in summary] == list(MR.RUN_NAMES), [s["name"] for s in summary]
        for s in summary:
            assert isinstance(s["job_ids"], list) and isinstance(s["why"], dict), s["name"]
            assert s["job_ids"] == ([jobs[s["name"]]] if s["name"] in jobs else
                                    (["5007.fakepbs"] if s["name"] == "sigma_seed2" else [])), s
        rows = RS.rows_runs(summary)
        keys = {"item", "quantity", "value", "unit", "source", "commit", "date", "note"}
        assert all(set(r) == keys for r in rows), rows[0]
        order = ["G2", "G3", "G4", "G5", "G8", "SIGMA"]
        ranks = [order.index(r["item"]) for r in rows]
        assert ranks == sorted(ranks) and set(r["item"] for r in rows) == set(order), ranks
        for r in rows:
            assert r["value"] is None or isinstance(r["value"], (int, float, str)), r
            assert r["date"] == "" or re.match(r"^\d{4}-\d{2}-\d{2}$", r["date"]), r
    finally:
        t.close()


def test_determinism():
    src = ledger_argv("/e/bin/python", "/h/SBI/hpc/joint/stage3/run_joint_arms.py", "/b/*.npz",
                      "/t/r/" + TRIAL_ID)
    copy = list(src)
    a = MR.convert_argv(src, out_dir="/o", device="cpu", threads=4, seed=2)
    b = MR.convert_argv(src, out_dir="/o", device="cpu", threads=4, seed=2)
    assert a == b and src == copy, "convert_argv is not pure"
    t = Tree()
    try:
        out = os.path.join(t.tmp, "sub")
        d1 = MR.make_subset(t.bank_glob, N_TARGET, out)
        l1 = listing(out)
        time.sleep(1.1)                       # a rewrite would change created_utc
        d2 = MR.make_subset(t.bank_glob, N_TARGET, out)
        assert d1 == d2 and listing(out) == l1, "make_subset is not idempotent"
        # a removed link is put back on reuse
        os.remove(os.path.join(out, "shard_0001.json"))
        MR.make_subset(t.bank_glob, N_TARGET, out)
        assert listing(out) == l1
        _assert_ok(t.make_runs("plan"), "plan")
        first = listing(t.gc_root)
        time.sleep(1.1)
        proc = t.make_runs("plan")
        _assert_ok(proc, "plan again")
        assert listing(t.gc_root) == first, "plan is not idempotent"
        states = [ln.split()[1] for ln in proc.stdout.splitlines() if ln.split()
                  and ln.split()[0] in MR.RUN_NAMES]
        assert states == ["unchanged"] * 12, states
    finally:
        t.close()


def test_edge_cases():
    t = Tree()
    try:
        # --- make_subset refusals
        out = os.path.join(t.tmp, "sub")
        MR.make_subset(t.bank_glob, N_TARGET, out)
        for bad in (121, 1000, 0):
            try:
                MR.make_subset(t.bank_glob, bad, out)
            except SystemExit as exc:
                assert exc.code == 2, exc.code
            else:
                raise AssertionError("make_subset(%d) on another subset's folder" % bad)
        _write(os.path.join(t.tmp, "other", "notes.txt"), "x")
        try:
            MR.make_subset(t.bank_glob, N_TARGET, os.path.join(t.tmp, "other"))
        except SystemExit as exc:
            assert exc.code == 2 and "notes.txt" in str(exc), str(exc)
        else:
            raise AssertionError("a folder with a foreign file was used")
        try:
            MR.make_subset(os.path.join(t.tmp, "none", "*.npz"), 10, os.path.join(t.tmp, "s2"))
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError("an empty glob was accepted")
        os.remove(os.path.splitext(t.shards[0])[0] + ".json")
        try:
            MR.make_subset(t.bank_glob, 10, os.path.join(t.tmp, "s3"))
        except SystemExit as exc:
            assert exc.code == 2 and "sidecar" in str(exc), str(exc)
        else:
            raise AssertionError("a shard without its sidecar was accepted")
        assert not os.path.exists(os.path.join(t.tmp, "s3")), "a refused subset was written"
    finally:
        t.close()

    # --- convert_argv refusals
    src = gate_argv("/e/py", "/h/r/run_joint_arms.py", "/b/*.npz", "/t/gate/b512")
    for label, s, kw in (
            ("not a runner command", ["python3", "train.py", "--out-dir", "/x"], {}),
            ("runner not first or second", ["a", "b", "run_joint_arms.py", "--out-dir", "/x"], {}),
            ("first argument not python", ["bash", "/h/run_joint_arms.py", "--out-dir", "/x"], {}),
            ("same --out-dir", src, {"out_dir": "/t/gate/b512"}),
            ("no --out-dir", ["python3", "/h/run_joint_arms.py", "--arm", "A1"], {}),
            ("a string", "python3 run_joint_arms.py", {}),
            ("wrapper without timing_json", src, {"wrapper": "/w.py"}),
            ("--seed twice", src + ["--seed", "5"], {"seed": 2}),
            ("bad device", src, {"device": "gpu"})):
        kw2 = dict(out_dir="/new", device="cpu", threads=2)
        kw2.update(kw)
        try:
            MR.convert_argv(s, **kw2)
        except ValueError:
            pass
        else:
            raise AssertionError("convert_argv accepted: %s" % label)
    # a runner given without an interpreter is run by `python`
    out = MR.convert_argv(["/h/run_joint_arms.py", "--out-dir", "/a", "--seed", "4"],
                          out_dir="/b", device="cpu", threads=1, seed=9)
    assert out[:2] == ["python3", "/h/run_joint_arms.py"] and MR.flag_value(
        out, "--split-seed") == "4", out
    # without --seed or --split-seed the effective split seed is the runner's default 0
    out = MR.convert_argv(["python", "/h/run_joint_arms.py", "--out-dir", "/a"], out_dir="/b",
                          device="cpu", threads=1, seed=9)
    assert MR.flag_value(out, "--split-seed") == "0", out

    # --- `[to verify` and --only
    def tv(cfg):
        cfg["runs"]["g8"]["ptrain_folder"] = "[to verify: the high-density well]"
    t = Tree(edit=tv)
    try:
        proc = t.make_runs("plan")
        assert proc.returncode == 2, proc.stdout
        assert "runs.g8.ptrain_folder" in proc.stdout, proc.stdout
        assert not os.path.exists(os.path.join(t.gc_root, "runs")), "a refused plan wrote runs"
        assert not os.path.exists(t.gc_root), "a refused plan wrote under $GC_ROOT"
        proc = t.make_runs("plan", "--only", "g2_c12", "sigma_seed2")
        _assert_ok(proc, "plan --only")
        assert sorted(os.listdir(os.path.join(t.gc_root, "runs"))) == ["g2_c12", "sigma_seed2"]
        proc = t.make_runs("plan", "--only", "g9")
        assert proc.returncode == 2 and "unknown run" in proc.stdout, proc.stdout
    finally:
        t.close()

    # --- launch_runs.sh submit: DRYRUN=1, the fake qsub, never twice
    t = Tree()
    try:
        proc = t.launcher("plan")
        _assert_ok(proc, "launch_runs.sh plan")
        assert _last_line(proc) == "PLAN OK: 12 run(s)", _last_line(proc)
        before = listing(t.gc_root)
        proc = t.launcher("submit", "g2_c12", "g5", DRYRUN="1")
        _assert_ok(proc, "DRYRUN=1 submit")
        lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("DRYRUN ")]
        assert [ln.split(":")[0] for ln in lines] == ["DRYRUN g2_c12", "DRYRUN g5"], lines
        assert shlex.split(lines[0].split(": ", 1)[1]) == t.run_json("g2_c12")["qsub"], lines[0]
        assert t.qsub_calls() == [] and listing(t.gc_root) == before, "DRYRUN submitted"
        proc = t.launcher("submit", "g2_c12")
        _assert_ok(proc, "submit g2_c12")
        assert "SUBMITTED g2_c12 1000.fakepbs" in proc.stdout.splitlines(), proc.stdout
        calls = t.qsub_calls()
        assert calls == [t.run_json("g2_c12")["qsub"][1:]], calls
        with open(os.path.join(t.run_dir("g2_c12"), "run.jobid")) as fh:
            assert fh.read().split("\t")[0] == "1000.fakepbs"
        proc = t.launcher("submit", "g2_c12")
        assert proc.returncode == 2 and "REFUSE g2_c12" in proc.stdout, proc.stdout
        assert len(t.qsub_calls()) == 1, "submitted twice"
        # a folder with a log; an unknown name; then everything else in one call
        _write(os.path.join(t.run_dir("g3_c12"), "run.log"), "job : 1.x\n")
        proc = t.launcher("submit", "g3_c12", "nosuchrun")
        assert proc.returncode == 2 and "REFUSE g3_c12" in proc.stdout
        assert "REFUSE nosuchrun" in proc.stdout and len(t.qsub_calls()) == 1, proc.stdout
        proc = t.launcher("submit")
        assert proc.returncode == 2, proc.stdout          # g2_c12 and g3_c12 refused
        sub = [ln.split()[1] for ln in proc.stdout.splitlines() if ln.startswith("SUBMITTED")]
        assert sub == [n for n in MR.RUN_NAMES if n not in ("g2_c12", "g3_c12")], sub
        assert len(t.qsub_calls()) == 11
        # plan after submission keeps the submitted runs as they are
        g2 = open(os.path.join(t.run_dir("g2_c12"), "run.json")).read()
        proc = t.launcher("plan")
        _assert_ok(proc, "plan after submit")
        assert open(os.path.join(t.run_dir("g2_c12"), "run.json")).read() == g2
        assert re.search(r"^g2_c12\s+kept", proc.stdout, re.M), proc.stdout
        assert len(t.qsub_calls()) == 11, "plan called qsub"
    finally:
        t.close()
    t = Tree()
    try:
        _assert_ok(t.launcher("plan", "g8_hd", "g5"), "plan two")
        proc = t.launcher("submit", "g5", "g8_hd", FAKE_QSUB_FAIL="1")
        assert proc.returncode == 1 and "SUBMIT FAILED g5" in proc.stdout, proc.stdout
        assert len(t.qsub_calls()) == 1, "a run after the failure was tried"
        assert not os.path.exists(os.path.join(t.run_dir("g5"), "run.jobid"))
        proc = t.launcher("bogus")
        assert proc.returncode == 2
    finally:
        t.close()

    # --- launch_runs.sh check
    t = Tree()
    try:
        proc = t.launcher("check")
        _assert_ok(proc, "check")
        assert _last_line(proc) == "CHECK OK", proc.stdout
        assert re.search(r"^\s+gpu01\s", proc.stdout, re.M), proc.stdout
        assert not re.search(r"^\s+cpu01\s", proc.stdout, re.M), proc.stdout
        assert "resources_max.walltime = 24:00:00" in proc.stdout, proc.stdout
        assert "queue cpu: not listed" in proc.stdout, proc.stdout
        os.remove(t.gate)
        proc = t.launcher("check")
        assert proc.returncode == 1 and _last_line(proc).startswith("CHECK FAILED"), proc.stdout
        assert "g2 source argv" in proc.stdout, proc.stdout
    finally:
        t.close()

    # --- gc_measure.py on failing commands; the tail; the stdout passed through
    tmp = tempfile.mkdtemp(prefix="gck_")
    try:
        proc, m = _measure(tmp, ["sh", "-c", "echo a; echo b 1>&2; echo c; exit 3"], "fail")
        assert proc.returncode == 3 and m["exit_code"] == 3, (proc.returncode, m)
        assert m["stdout_tail"] == ["a", "c"], m["stdout_tail"]
        assert proc.stdout.splitlines()[:2] == ["a", "c"] and "b" in proc.stderr.splitlines()
        assert proc.stdout.splitlines()[-1].startswith("GC_MEASURE fail: exit 3"), proc.stdout
        proc, m = _measure(tmp, ["sh", "-c", "for i in $(seq 1 50); do echo line$i; done"], "tail")
        assert m["stdout_tail"] == ["line%d" % i for i in range(11, 51)], m["stdout_tail"]
        proc, m = _measure(tmp, [os.path.join(tmp, "no_such_program")], "missing")
        assert proc.returncode == 127 and m["exit_code"] == 127, (proc.returncode, m)
        proc, m = _measure(tmp, ["sh", "-c", "kill -TERM $$"], "signal")
        assert m["exit_code"] == -15 and proc.returncode == 143, (m["exit_code"], proc.returncode)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # --- runs_summary: missing files give None and a why, never an exception
    t = Tree()
    try:
        assert RS.summarise(t.gc_root, t.cfg) == []          # no runs folder yet
        assert RS.rows_runs([])[0]["value"] == GC.NOT_MEASURED
        _assert_ok(t.make_runs("plan"), "plan")
        S = dict((s["name"], s) for s in RS.summarise(t.gc_root, t.cfg, {}))
        assert S["g2_c12"]["status"] == "planned" and S["g2_c12"]["timing"] is None
        assert "timing" in S["g2_c12"]["why"] and "record" in S["g2_c12"]["why"]
        rows = RS.rows_runs(list(S.values()))
        nm = [r for r in rows if r["item"] == "G2" and r["quantity"].startswith("g2_c12: ")]
        assert len(nm) == 1 and nm[0]["value"] == GC.NOT_MEASURED, nm
        # a log without its gpu choice line, a timing JSON of a failed runner
        _write(os.path.join(t.run_dir("g3_c12"), "run.log"),
               "job              : 9.fakepbs  queue gpu\nDEVICE_CHECK EXIT: 1\n")
        _write(os.path.join(t.run_dir("g3_c12"), "timing.json"),
               json.dumps({"schema": "gc_timing/1", "exit_code": 1, "error": "RuntimeError: x",
                           "total_s": 30.0, "t_start_utc": "2026-12-17T10:00:00Z"}))
        s = RS.summarise_run(t.run_dir("g3_c12"), t.cfg, None)
        assert s["status"] == "failed (exit 1)" and s["gpu"] is None and "gpu" in s["why"], s
        assert s["record"] is None and "record" in s["why"], s["why"]
        assert s["job_ids"] == ["9.fakepbs"], s["job_ids"]
        rows = RS._training_rows("G3", "g3_c12", s)
        wall = [r for r in rows if "wall of the run" in r["quantity"]][0]
        check_close("failed run wall", wall["value"], 30.0 / 3600)
        assert "exit code 1" in wall["note"], wall
        assert [r for r in rows if "n_train" in r["quantity"]][0]["value"] is None
        # a G5 measure without its [mea] line
        _write(os.path.join(t.run_dir("g5"), "measure_nside3.json"),
               json.dumps({"schema": "gc_measure/1", "label": "nside3", "exit_code": 1,
                           "argv": ["python3", "/x/process_campaign.py", "--n_side", "3",
                                    "--workers", "1"], "wall_s": 2.0, "user_s": 1.0,
                           "sys_s": 0.5, "maxrss_gib_children": 0.1,
                           "stdout_tail": ["Traceback (most recent call last):"]}))
        m = RS.measure_facts(os.path.join(t.run_dir("g5"), "measure_nside3.json"))
        assert m["s_per_sim"] is None and "[mea]" in m["why"] and m["electrodes"] == 9, m
        bad = os.path.join(t.gc_root, "runs", "broken")
        _write(os.path.join(bad, "run.json"), "{not json")
        s = RS.summarise_run(bad, t.cfg)
        assert s["status"] == "no readable run.json" and "run_json" in s["why"], s
    finally:
        t.close()


def make_git_checkout(path):
    """The search's checkout made a small git repository (the files the tree
    put there): an initial commit dated 2026-11-10, a second dated
    2026-12-01, a branch checkout on 2026-12-05 (the reflog entries carry
    GIT_COMMITTER_DATE); then one tracked file changed under hpc/, one
    untracked file under hpc/ and one tracked file changed outside hpc/ (the
    last two not counted). Returns HEAD's short sha."""
    def git(*args, **kw):
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1")
        if kw.get("date"):
            env.update(GIT_AUTHOR_DATE=kw["date"], GIT_COMMITTER_DATE=kw["date"])
        return subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=master",
                               "-C", path] + list(args), env=env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True).stdout
    _write(os.path.join(path, "hpc", "README.txt"), "the search's code\n")
    _write(os.path.join(path, "notes.txt"), "notes\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "first", date="2026-11-10T10:00:00+01:00")
    _write(os.path.join(path, "hpc", "README.txt"), "the search's code, v2\n")
    git("commit", "-q", "-am", "second", date="2026-12-01T09:30:00+01:00")
    git("checkout", "-q", "-b", "other", date="2026-12-05T08:00:00+01:00")
    _write(os.path.join(path, "hpc", "README.txt"), "edited after the search\n")
    _write(os.path.join(path, "hpc", "untracked.txt"), "x\n")
    _write(os.path.join(path, "notes.txt"), "edited\n")
    return git("rev-parse", "--short", "HEAD").strip()


def test_amendment2_device_and_g5_env():
    # --device: only for cuda, or when the source carries it (amendment 2)
    p = runner_parser()
    py, runner, bank = "/e/bin/python", "/h/SBI/hpc/joint/stage3/run_joint_arms.py", "/b/*.npz"
    led = ledger_argv(py, runner, bank, "/t/S-A1/runs/" + TRIAL_ID)
    assert "--device" not in led
    out = MR.convert_argv(led, out_dir="/gc/runs/sigma_seed1", device="cpu", threads=48, seed=1)
    assert "--device" not in out, out
    assert vars(p.parse_args(MR.runner_part(out)[1]))["device"] == "cpu"   # the runner's default
    out = MR.convert_argv(led, out_dir="/gc/runs/x", device="cuda", threads=12)
    assert out.count("--device") == 1 and MR.flag_value(out, "--device") == "cuda", out
    # a GPU best fit's member argv ends with --device cuda (best_fit.py
    # _runner_extra, lines 490-499); converted for cpu it says cpu, once
    gpu = member_argv(py, runner, bank, "/r/best/member_seed1") + ["--device", "cuda"]
    out = MR.convert_argv(gpu, out_dir="/gc/runs/y", device="cpu", threads=8)
    assert out.count("--device") == 1 and MR.flag_value(out, "--device") == "cpu", out
    assert vars(p.parse_args(MR.runner_part(out)[1]))["device"] == "cpu"
    # the search's runner declares no --device (sci/pipeline b4584cf): check
    # is OK, and a sigma job runs on it (through device_check.pbs)
    t = Tree(search_runner_device=False)
    try:
        proc = t.launcher("check")
        _assert_ok(proc, "check, a search runner without --device")
        assert _last_line(proc) == "CHECK OK", proc.stdout
        _assert_ok(t.make_runs("plan", "--only", "sigma_seed2"), "plan sigma_seed2")
        with open(t.run_json("sigma_seed2")["argv_file"]) as fh:
            assert "--device" not in fh.read().splitlines()
        rc, log = t.emulate_pbs("sigma_seed2", "6002.fakepbs")
        assert rc == 0, open(log).read()[-2000:]
        assert os.path.isfile(os.path.join(t.run_dir("sigma_seed2"), "A1_split0_seed2.json"))
    finally:
        t.close()
    # the flag guard still names a flag a runner does not declare
    t = Tree(search_runner_text=fake_runner_source(True).replace('"--threads"',
                                                                 '"--no-threads-flag"'))
    try:
        proc = t.launcher("check")
        assert proc.returncode == 1 and _last_line(proc).startswith("CHECK FAILED"), proc.stdout
        assert re.search(r"sigma_seed1: the runner \S+ declares no --threads", proc.stdout), \
            proc.stdout
    finally:
        t.close()
    # G5 runs in runs.g5.env (sbi_export in the configuration, D-298)
    t = Tree()
    try:
        _assert_ok(t.make_runs("plan", "--only", "g5"), "plan g5")
        g5 = t.run_json("g5")
        assert g5["env"] == "sbi_export" == t.cfg["runs"]["g5"]["env"], g5["env"]
        assert g5["qsub"][g5["qsub"].index("-v") + 1].startswith(
            "MODE=argv,ENV_NAME=sbi_export,"), g5["qsub"]
    finally:
        t.close()

    def no_env(cfg):
        del cfg["runs"]["g5"]["env"]
    t = Tree(edit=no_env)
    try:
        proc = t.make_runs("plan")
        assert proc.returncode == 2 and "runs.g5.env" in proc.stdout, proc.stdout
        assert not os.path.exists(os.path.join(t.gc_root, "runs")), "a refused plan wrote runs"
        _assert_ok(t.make_runs("plan", "--only", "g2_c12", "g8_hd"), "plan without g5")
    finally:
        t.close()


def test_amendment2_check_sigma_checkout():
    t = Tree()
    try:
        head = make_git_checkout(t.search_checkout)
        before = listing(t.search_checkout)
        proc = t.launcher("check")
        _assert_ok(proc, "check, a git search checkout")
        assert _last_line(proc) == "CHECK OK", proc.stdout
        sec = proc.stdout[proc.stdout.index("sigma runs' source checkout"):]
        assert "checkout   : %s\n" % t.search_checkout in sec, sec
        assert "HEAD       : %s 2026-12-01 09:30:00 +0100 second\n" % head in sec, sec
        assert "changed    : 1 tracked file(s) under hpc/" in sec, sec
        assert re.search(r"HEAD moves since 2026-11-20 \(git reflog --date=iso, newest first; "
                         r"the A1 search ended 2026-12-03 03:55\): 2\n", sec), sec
        lines = [ln.strip() for ln in sec.splitlines()]
        moves = [ln for ln in lines if "HEAD@{" in ln]
        assert [m.split(" ", 1)[1] for m in moves] == [
            "HEAD@{2026-12-05 08:00:00 +0100}: checkout: moving from master to other",
            "HEAD@{2026-12-01 09:30:00 +0100}: commit: second"], moves
        assert "2026-11-10" not in sec, sec
        assert listing(t.search_checkout) == before, "check wrote into the search's checkout"
    finally:
        t.close()
    # not a git checkout: said, and nothing fails; a source not found: said
    t = Tree()
    old = os.environ.get("GIT_CEILING_DIRECTORIES")
    try:
        proc = t.launcher("check")
        _assert_ok(proc, "check, a search checkout that is not a git checkout")
        assert _last_line(proc) == "CHECK OK", proc.stdout
        sec = proc.stdout[proc.stdout.index("sigma runs' source checkout"):]
        assert "HEAD       : not known" in sec and "git        : HEAD: git log exited" in sec, sec
        os.environ["GIT_CEILING_DIRECTORIES"] = os.path.dirname(t.tmp)
        f = MR.checkout_facts(t.search_checkout)
        assert f["head"] is None and f["n_changed_hpc"] is None and f["reflog"] is None, f
        assert len(f["why"]) == 3, f["why"]
        os.remove(t.ledger)
        proc = t.launcher("check")
        assert proc.returncode == 1, proc.stdout          # the ledger record is a source
        assert re.search(r"^  not known: 0 ledger record\(s\) match", proc.stdout, re.M), proc.stdout
    finally:
        if old is None:
            os.environ.pop("GIT_CEILING_DIRECTORIES", None)
        else:
            os.environ["GIT_CEILING_DIRECTORIES"] = old
        t.close()


def test_amendment3_per_pass():
    t, _jobs = _executed_tree()
    try:
        # a record with epochs_run < epochs for a G2 run: g2_c12_mem's own
        # record cut to the first 15 of its 20 epochs (an early stop)
        rp = os.path.join(t.run_dir("g2_c12_mem"), "A1_seed0.json")
        with open(rp) as fh:
            rec = json.load(fh)
        rec["history"] = rec["history"][:15]
        with open(rp, "w") as fh:
            json.dump(rec, fh)
        S = dict((s["name"], s) for s in RS.summarise(t.gc_root, t.cfg, None))
        # every epoch run (G2, patience 99): passes_run == passes
        d = S["g2_c12"]["derived"]
        assert d["epochs_run"] == d["epochs"] == 20 and d["passes_run"] == d["passes"] == 6.0, d
        check_close("g2 wall per pass", d["wall_per_pass_s"], 7200.0 / 6.0)
        check_close("g2 u_N", d["u_N"], 2.0 / (6.0 * 120))
        check_close("g2 u_train", d["u_train"], 2.0 / (6.0 * 100))
        # the early stop: 15 of 20 epochs of 6.0 passes = 4.5 passes made
        d = S["g2_c12_mem"]["derived"]
        check_close("passes_run", d["passes_run"], 15 * 6.0 / 20)
        check_close("wall per pass", d["wall_per_pass_s"], 7200.0 / 4.5)
        check_close("u_N, early stop", d["u_N"], 2.0 / (4.5 * 120))
        check_close("u_train, early stop", d["u_train"], 2.0 / (4.5 * 100))
        # G3, stopped by the runner double's patience rule (patience 10):
        # best at epoch 19, stop after epoch 29: 30 of 40 epochs of 40 passes
        d = S["g3_c12"]["derived"]
        assert (d["epochs_run"], d["epochs"], d["passes"]) == (30, 40, 40.0), d
        check_close("g3 passes_run", d["passes_run"], 30.0)
        check_close("g3 wall per pass", d["wall_per_pass_s"], 7200.0 / 30.0)
        assert "u_N" not in d and "u_train" not in d, d                  # u is G2's
        rows = RS.rows_runs(list(S.values()))
        g3 = [r for r in rows if r["item"] == "G3"]
        pr = [r for r in g3 if "passes run (epochs_run x passes / epochs)" in r["quantity"]]
        assert len(pr) == 1 and "passes before early stopping" in pr[0]["quantity"], pr
        assert pr[0]["unit"] == "passes", pr
        check_close("g3 passes row", pr[0]["value"], 30.0)
        assert "30 of 40 epochs run, 40.0 passes requested; stopped early" in pr[0]["note"], pr
        wp = [r for r in g3 if "wall per pass (the timed runner's total / passes run)"
              in r["quantity"]]
        assert len(wp) == 1 and "wall time per pass" in wp[0]["quantity"], wp
        assert wp[0]["unit"] == "s", wp
        check_close("g3 wall per pass row", wp[0]["value"], 240.0)
        mem = [r for r in rows if r["item"] == "G2" and r["quantity"].startswith("g2_c12_mem (")]
        u = [r for r in mem if "u_N = wall_h / (passes_run x N)" in r["quantity"]]
        assert len(u) == 1 and "stopped early" in u[0]["note"], u
        check_close("u_N row", u[0]["value"], 2.0 / (4.5 * 120))
        full = [r for r in rows if r["item"] == "G2" and r["quantity"].startswith("g2_c12 (")
                and "passes run (epochs_run x passes / epochs)" in r["quantity"]]
        assert len(full) == 1 and full[0]["value"] == 6.0, full
        assert "stopped early" not in full[0]["note"], full
        assert "passes before" not in full[0]["quantity"], full       # G3's wording only
    finally:
        t.close()
    # a missing input, or a divisor 0: None with a why, never an exception
    run = {"item": "G2", "kind": "trial", "N": 120}
    rec = {"passes": 6.0, "epochs": 20, "epochs_run": 20, "n_train": 100}
    every = ("passes_run", "wall_per_pass_s", "u_N", "u_train")
    for label, timing, record, nones in (
            ("no record", {"total_s": 3600.0}, None, every),
            ("no passes", {"total_s": 3600.0}, dict(rec, passes=None), every),
            ("epochs 0", {"total_s": 3600.0}, dict(rec, epochs=0), every),
            ("no epochs", {"total_s": 3600.0}, dict(rec, epochs=None), every),
            ("no timing", None, rec, ("wall_per_pass_s", "u_N", "u_train")),
            ("no epoch run", {"total_s": 3600.0}, dict(rec, epochs_run=0),
             ("wall_per_pass_s", "u_N", "u_train"))):
        why = {}
        d = RS.per_pass(run, timing, record, why)
        for k in nones:
            assert d[k] is None and why.get(k), (label, k, d, why)
    why = {}
    d = RS.per_pass(run, {"total_s": 3600.0}, dict(rec, epochs_run=0), why)
    assert d["passes_run"] == 0.0 and "passes_run" not in why, (d, why)
    why = {}
    d = RS.per_pass(dict(run, N=None), {"total_s": 3600.0}, rec, why)
    assert d["u_N"] is None and "N (run.json)" in why["u_N"] and d["u_train"] is not None, why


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
            status, detail = "FAIL", traceback.format_exc()
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[-1] if (lines and status == "FAIL") else (lines[0] if lines else "")
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline[:120]}".rstrip())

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
