"""Smoke test for timed_run -- Block T in specs/GCREDITS_TIMINGS.md.

Every run goes through the command line, `python3 timed_run.py --timing-json
<path> -- <runner> <args...>`, in a child process (as on davinci), on:
  - stand-ins in a temporary tree laid out as hpc/joint/: a runner
    (stage3/run_joint_arms.py, the real runner's header and import) and a
    `joint_train` (stage2/joint_train.py) that sleep known times, plus a
    stand-in `torch` whose CUDA is "initialised" and whose kernels are
    asynchronous (synchronize() waits for the work queued);
  - the real runner of this checkout on a toy bank written with
    latent_bank.write_shard (when torch, sbi and zuko import).

Checks, from the strongest oracle to the weakest
    test_known_answer   stand-ins, known sleeps (setup 0.3 s; per epoch
                        training 0.25 s, scoring 0.2 s; post 0.3 s; 2 epochs):
                        every phase within 0.05 s of its sleeps (spec, oracle
                        1), streamed (val_eval -> evaluate_npe_shards), in
                        memory (train_joint -> evaluate_npe) and a probe's
                        two train_joint calls; with the CUDA stand-in each
                        phase is charged the GPU work it queued
    test_reference      the real runner on a toy bank, with and without
                        timed_run: the same record, per-row arrays and model
                        digest (the wrapper changes nothing in the run)
    test_real_runner    spec oracle 2: 2 epochs streamed through timed_run:
                        epochs_scored == 2, scoring and training positive,
                        the runner's record written; the JSON's identities
    test_convergence    skipped: not a discretisation
    test_invariants     total = setup + train_joint + post; training =
                        train_joint - scoring; scoring = the calls' sum;
                        the calls inside train_joint's span; each stamped
                        interval encloses the stand-in's own clock reading;
                        total inside the child's wall time
    test_contract       the JSON's fields and types; the last line and its
                        numbers; no temporary file left; what the runner sees
                        (__main__, sys.argv, joint_train of its own folder,
                        wrapped functions); device fields without torch and
                        with the CUDA stand-in; CUDA_VISIBLE_DEVICES
    test_determinism    skipped: timed_run draws nothing at random; the
                        runner's numerics under it are test_reference's
    test_edge_cases     a runner that raises, one that calls sys.exit(3),
                        a SystemExit message, a run with no train_joint call
                        (a dry run), timed_run's own setup failing (no
                        joint_train: JSON written, status 1), usage errors
                        (exit 2, no JSON), the JSON's folder made when missing

Run
    cd <repo> && python3 hpc/gcredits/tests/test_smoke_timed_run.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO. About 15 s on stand-ins only (no
        torch: the real runner's two checks are SKIPPED and say why), about
        45 s with torch, sbi and zuko (sbi_env, or a venv of torch 2.10 CPU,
        sbi 0.27, zuko 1.6).
    python3 -m pytest hpc/gcredits/tests/test_smoke_timed_run.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/gcredits/tests/artifacts/<check name>.npz
    Inspect it with
        d = np.load("hpc/gcredits/tests/artifacts/<check name>.npz")
        diff = d["actual"] - d["expected"]
        np.unravel_index(np.argmax(np.abs(diff)), diff.shape)
    Set KEEP_TMP=1 to keep the temporary tree (its path is printed).

Pure ASCII, LF only.
"""
from __future__ import annotations

import atexit
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

HERE = Path(__file__).resolve().parent
GCREDITS = HERE.parent
TIMED_RUN = GCREDITS / "timed_run.py"
JOINT = GCREDITS.parent / "joint"
RUNNER = JOINT / "stage3" / "run_joint_arms.py"
STAGE1 = JOINT / "stage1"

SEED = 0                    # the real runner's --seed
BANK_SEED = 7               # the toy bank's generator
REPORT_PACKAGES = ("numpy", "torch", "sbi", "zuko")
ARTIFACT_DIR = HERE / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run

# The stand-ins' known sleeps, s (the spec: each at least 0.2 s), 2 epochs.
SLEEP = {"setup": 0.3, "train": 0.25, "score": 0.2, "post": 0.3}
EPOCHS = 2
# The spec's tolerance for a measured phase against its sleeps: timer
# resolution (perf_counter, ns) plus scheduling (sleep never returns early;
# it overshoots by the scheduler's latency, ms on an idle node).
TOL_S = 0.05
# Identities between stamps written to the JSON: float64 sums and
# differences of values of order 1 s, exact to ~1e-15 s; 1e-9 s leaves room
# for the order of summation.
TOL_ID = 1e-9
# The CUDA stand-in's asynchronous work per epoch, s: queued by training and
# by each scoring call, done when synchronize() is called.
GPU_WORK = {"train": 0.3, "score": 0.25}
# Interpreter start and exit around main(): the child's wall time exceeds
# total_s by this much at most (stand-ins import nothing heavy).
STARTUP_S = 1.0

OK_LINE = re.compile(
    r"^TIMED RUN OK: total (\S+) s, training (\S+) s, scoring (\S+) s \((\S+) %\), "
    r"epochs (\d+), host peak (\S+) GiB, gpu peak (\S+) GiB$")
UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure.

    On failure both arrays are saved to ARTIFACT_DIR/<name>.npz before the
    AssertionError propagates. Justify rtol and atol at the call site
    (float64 roundoff, discretisation-error estimate, statistical spread).
    """
    actual = np.asarray(actual)
    expected = np.asarray(expected)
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
    """Least-squares slope p of log e(h) = log C + p * log h (template
    helper; unused: no discretisation here)."""
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


# ------------------------------------------------------------ stand-ins ---

STANDIN_JOINT_TRAIN = '''"""Stand-in for hpc/joint/stage2/joint_train.py (test_smoke_timed_run.py):
the three functions timed_run wraps, sleeping known times; no torch."""
import time

# the stand-in's own clock readings around its sleeps
INNER = {"train": [], "score": []}


def _sleep(key, seconds):
    t = time.perf_counter()
    time.sleep(seconds)
    INNER[key].append(time.perf_counter() - t)


def _score(model):
    _sleep("score", model["t_score"])
    if model["torch"] is not None:
        model["torch"].cuda.queue(model["gpu_score"])     # returns at once
    return 1.0


def evaluate_npe(model, theta, x, batch_size=512):
    return _score(model)


def evaluate_npe_shards(model, index, row_mask, batch_size=512):
    return _score(model)


def train_joint(model, batcher, cfg, val_theta=None, val_x=None, val_eval=None, **kwargs):
    history = []
    for epoch in range(cfg["epochs"]):
        _sleep("train", cfg["t_train"])
        if model["torch"] is not None:
            model["torch"].cuda.queue(cfg["gpu_train"])   # returns at once
        rec = {"epoch": epoch}
        if val_eval is not None:
            rec["val_npe"] = val_eval()
        elif val_theta is not None:
            # as joint_train.train_joint: this module's evaluate_npe, looked
            # up at the call
            rec["val_npe"] = evaluate_npe(model, val_theta, val_x)
        history.append(rec)
    return history
'''

STANDIN_RUNNER = '''#!/usr/bin/env python3
"""Stand-in for hpc/joint/stage3/run_joint_arms.py (test_smoke_timed_run.py):
the real runner's header and import, known sleeps, the endings under test,
and a report of what it saw."""
import argparse
import json
import os
import resource
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(_HERE, "..", "stage1"), os.path.join(_HERE, "..", "stage2"),
           os.path.join(_HERE, ".."), _HERE):
    _p = os.path.abspath(_p)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import joint_train as JT                                                  # noqa: E402
from joint_train import evaluate_npe, evaluate_npe_shards, train_joint   # noqa: E402

MODES = ("streamed", "memory", "probe", "raise", "exit3", "exit_message", "no_train")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--mode", required=True, choices=MODES)
    p.add_argument("--epochs", type=int, default=2)
    for name in ("t-setup", "t-train", "t-score", "t-post", "gpu-train", "gpu-score"):
        p.add_argument("--" + name, type=float, default=0.0)
    p.add_argument("--fake-cuda", default=None, help="folder of the stand-in torch")
    p.add_argument("--report", required=True)
    a = p.parse_args(argv)
    torch = None
    if a.fake_cuda:
        sys.path.insert(0, a.fake_cuda)
        import torch
    time.sleep(a.t_setup)
    model = {"t_score": a.t_score, "gpu_score": a.gpu_score, "torch": torch}
    cfg = {"epochs": a.epochs, "t_train": a.t_train, "gpu_train": a.gpu_train}
    if a.mode in ("streamed", "raise", "exit3"):
        train_joint(model, None, cfg, val_eval=lambda: evaluate_npe_shards(model, None, None))
    elif a.mode == "memory":
        train_joint(model, None, cfg, val_theta=[0.0], val_x=[0.0])
    elif a.mode == "probe":
        one = dict(cfg, epochs=1)
        train_joint(model, None, one)
        train_joint(model, None, one)
        evaluate_npe_shards(model, None, None)
    elif a.mode == "exit_message":
        raise SystemExit("stand-in refusal: nothing trained")
    time.sleep(a.t_post)
    report = {"name": __name__, "argv": list(sys.argv),
              "joint_train_file": os.path.realpath(JT.__file__),
              "wrapped": dict((f.__name__, hasattr(f, "__wrapped__"))
                              for f in (evaluate_npe, evaluate_npe_shards, train_joint)),
              "inner": JT.INNER,
              "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "syncs": None if torch is None else torch.cuda.syncs()}
    with open(a.report, "w") as fh:
        json.dump(report, fh)
    if a.mode == "raise":
        raise RuntimeError("stand-in failure after training")
    if a.mode == "exit3":
        sys.exit(3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

STANDIN_TORCH = '''"""Stand-in for torch (test_smoke_timed_run.py): CUDA initialised, kernels
asynchronous: queue() returns at once and synchronize() waits for the work
queued so far."""
import time

_STATE = {"pending": 0.0, "syncs": 0}
GIB = 2 ** 30


class _Cuda(object):
    @staticmethod
    def is_initialized():
        return True

    @staticmethod
    def synchronize(device=None):
        _STATE["syncs"] += 1
        if _STATE["pending"] > 0.0:
            time.sleep(_STATE["pending"])
            _STATE["pending"] = 0.0

    @staticmethod
    def queue(seconds):
        _STATE["pending"] += seconds

    @staticmethod
    def syncs():
        return _STATE["syncs"]

    @staticmethod
    def get_device_name(device=None):
        return "StandIn GPU"

    @staticmethod
    def max_memory_allocated(device=None):
        return 3 * GIB

    @staticmethod
    def max_memory_reserved(device=None):
        return 4 * GIB


cuda = _Cuda()


def get_num_threads():
    return 12
'''

# The stand-in runs: name -> (mode, the runner's extra arguments, environment
# changes, whether the stand-in torch is used). Sleeps of 0 where only the
# ending is under test.
_KNOWN = ["--epochs", str(EPOCHS), "--t-setup", str(SLEEP["setup"]),
          "--t-train", str(SLEEP["train"]), "--t-score", str(SLEEP["score"]),
          "--t-post", str(SLEEP["post"])]
STANDIN_RUNS = {
    "streamed": ("streamed", _KNOWN, {"CUDA_VISIBLE_DEVICES": "7"}, False),
    "memory": ("memory", _KNOWN, {}, False),
    "probe": ("probe", _KNOWN, {}, False),
    "cuda": ("streamed", _KNOWN + ["--gpu-train", str(GPU_WORK["train"]),
                                   "--gpu-score", str(GPU_WORK["score"])], {}, True),
    "raise": ("raise", ["--epochs", str(EPOCHS)], {}, False),
    "exit3": ("exit3", ["--epochs", str(EPOCHS)], {}, False),
    "exit_message": ("exit_message", [], {}, False),
    "no_train": ("no_train", ["--t-setup", str(SLEEP["setup"]), "--t-post", str(SLEEP["post"])],
                 {}, False),
}

_TMP = {}
_RUNS = {}
_REAL = {}


def tmp_root():
    """The test's temporary tree (made once; removed at exit unless KEEP_TMP)."""
    if "root" not in _TMP:
        root = Path(tempfile.mkdtemp(prefix="timed_run_smoke_"))
        _TMP["root"] = root
        if os.environ.get("KEEP_TMP"):
            print("-- temporary tree kept: %s" % root)
        else:
            atexit.register(shutil.rmtree, str(root), True)
    return _TMP["root"]


def standin_tree():
    """<tmp>/standin/hpc/joint/{stage2/joint_train.py, stage3/run_joint_arms.py}
    and <tmp>/standin/fake_torch/torch.py; returns the runner's path."""
    base = tmp_root() / "standin"
    runner = base / "hpc" / "joint" / "stage3" / "run_joint_arms.py"
    if not runner.exists():
        for rel, text in (("hpc/joint/stage2/joint_train.py", STANDIN_JOINT_TRAIN),
                          ("fake_torch/torch.py", STANDIN_TORCH),
                          ("hpc/joint/stage3/run_joint_arms.py", STANDIN_RUNNER)):
            path = base / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    return runner


def run_timed(command, timing_json, env_extra=None, timeout=120):
    """`python3 timed_run.py --timing-json <json> -- <command...>` in a child
    process; returns (CompletedProcess, wall seconds around it).
    CUDA_VISIBLE_DEVICES is removed unless env_extra sets it."""
    env = dict(os.environ)
    env.pop("CUDA_VISIBLE_DEVICES", None)
    env.update(env_extra or {})
    cmd = [sys.executable, str(TIMED_RUN), "--timing-json", str(timing_json), "--"] + [
        str(c) for c in command]
    t = time.perf_counter()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, env=env, timeout=timeout)
    return r, time.perf_counter() - t


def _load(path):
    path = Path(path)
    if not path.is_file():
        return None
    with open(path) as fh:
        return json.load(fh)


def _last_line(text):
    lines = [l for l in text.splitlines() if l.strip()]
    return lines[-1] if lines else ""


def standin(name):
    """One stand-in run (made once per name): {"rc", "stdout", "stderr",
    "wall", "timing", "report", "json", "argv", "folder"}."""
    if name in _RUNS:
        return _RUNS[name]
    mode, extra, env_extra, cuda = STANDIN_RUNS[name]
    runner = standin_tree()
    folder = tmp_root() / "runs" / name
    folder.mkdir(parents=True)
    report = folder / "report.json"
    args = ["--mode", mode, "--report", str(report)] + list(extra)
    if cuda:
        args += ["--fake-cuda", str(tmp_root() / "standin" / "fake_torch")]
    timing = folder / "timing.json"
    r, wall = run_timed([runner] + args, timing, env_extra)
    _RUNS[name] = {"rc": r.returncode, "stdout": r.stdout, "stderr": r.stderr, "wall": wall,
                   "timing": _load(timing), "report": _load(report), "json": timing,
                   "argv": [str(runner)] + args, "folder": folder, "runner": runner}
    return _RUNS[name]


def ok_run(name):
    """A stand-in run that must have ended normally, with its JSON."""
    r = standin(name)
    assert r["rc"] == 0 and r["timing"] is not None, (
        "%s: exit %s\n%s\n%s" % (name, r["rc"], r["stdout"][-800:], r["stderr"][-1500:]))
    return r


# ------------------------------------------------------------- toy bank ---

def write_toy_bank(root):
    """A campaign-style simulated bank (unit-box prior, D-078) of 3 shards x
    80 rows, W 64, p 5, 5 rows per donor (48 donors: about 34/7/7 donors in
    the 0.7/0.15/0.15 split), written with latent_bank.write_shard; the
    window carries a signal about theta, as smoke_test_blocks_4_6.py's.
    W 64 is the device suite's (smoke_test_device.py: --T-win 1.28 --fs 50),
    which the DSN encoder takes. Returns the shards' glob."""
    if str(STAGE1) not in sys.path:
        sys.path.insert(0, str(STAGE1))
    import latent_bank as LB
    p, w, fs = 5, 64, 50.0
    names = ["p%02d" % i for i in range(p)]
    latent = {"kind": "campaign", "bank": "timed_run_smoke", "param_names": names,
              "coord_physical": "unit", "units": ["-"] * p, "theta_map": "identity",
              "prior": "uniform on the unit box", "n_windows_per_trace": 1,
              "T_win": w / fs, "fs": fs}
    side = LB.build_sidecar(param_names=names, bounds_theta=[[0.0, 1.0]] * p, coord="unit_box",
                            fs=fs, w_size=1.0 / fs, T_win=w / fs, W=w,
                            scale_convention="per_electrode_mean", latent_spec=latent,
                            nuisance_spec={"kind": "none"}, realisation_spec={"kind": "none"},
                            gap_spec={"kind": "none"}, generator_sha256="1" * 64,
                            theta_withheld=False, arm="S")
    rng = np.random.default_rng(BANK_SEED)
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)
    donor0 = 0
    for k, n in enumerate((80, 80, 80)):
        theta = rng.uniform(0.05, 0.95, size=(n, p)).astype(np.float32)
        x = (theta[:, :1] * 3.0 + theta[:, 1:2] * np.sin(2 * np.pi * (2 + 6 * theta[:, 2:3]) * t)
             + 0.1 * rng.standard_normal((n, w))).astype(np.float32)
        donor = (donor0 + np.arange(n) // 5).astype(np.int64)
        donor0 = int(donor[-1]) + 1
        arrays = {"x": x, "theta": theta, "cls": -np.ones(n, dtype=np.int64),
                  "nu": np.zeros((n, 3), dtype=np.float32),
                  "realisation_id": np.arange(n, dtype=np.uint64),
                  "donor": donor, "well": donor.copy(),
                  "batch": np.zeros(n, dtype=np.int64), "subregion": np.zeros(n, dtype=np.int64),
                  "window_idx": np.arange(n, dtype=np.int64),
                  "contaminated": np.zeros(n, dtype=bool)}
        LB.write_shard(str(root / "S" / ("shard_%04d.npz" % k)), arrays, side)
    return str(root / "S" / "*.npz")


def real_runs():
    """The real runner on the toy bank, 2 epochs, streamed (buffer 1 of 3
    shards), CPU, 1 thread: once through timed_run, once directly (made once).
    SkipTest when torch, sbi or zuko does not import."""
    if "skip" in _REAL:
        raise unittest.SkipTest(_REAL["skip"])
    if "timed" in _REAL:
        return _REAL
    try:
        import sbi    # noqa: F401
        import torch  # noqa: F401
        import zuko   # noqa: F401
    except ImportError as exc:
        _REAL["skip"] = ("torch, sbi and zuko do not all import (%s): the real runner's "
                         "check needs them (sbi_env)" % exc)
        raise unittest.SkipTest(_REAL["skip"])
    root = tmp_root() / "real"
    sim = write_toy_bank(root)

    def args(out):
        return ["--arm", "A1", "--seed", str(SEED), "--sim-shards", sim, "--out-dir", str(out),
                "--epochs", "2", "--steps-per-epoch", "3", "--b-sim", "24",
                "--n-posterior-draws", "16", "--threads", "1", "--buffer-shards", "1",
                "--embedding-size", "8", "--hidden-features", "16", "--num-transforms", "2"]

    env = {"OMP_NUM_THREADS": "1"}
    timing = root / "timed" / "timing.json"
    r, wall = run_timed([RUNNER] + args(root / "timed"), timing, env, timeout=600)
    plain_env = dict(os.environ)
    plain_env.pop("CUDA_VISIBLE_DEVICES", None)
    plain_env.update(env)
    p = subprocess.run([sys.executable, str(RUNNER)] + args(root / "plain"),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, env=plain_env, timeout=600)
    _REAL.update({"timed": r, "wall": wall, "timing": _load(timing), "plain": p,
                  "out_timed": root / "timed", "out_plain": root / "plain",
                  "argv": [str(RUNNER)] + args(root / "timed")})
    return _REAL


def _runner_result(out):
    """(record without its config, per-row arrays, model digest) of
    A1_seed<SEED> in `out`."""
    import torch
    stem = out / ("A1_seed%d" % SEED)
    rec = _load(str(stem) + ".json")
    rec.pop("config")
    with np.load(str(stem) + "_perrow.npz") as z:
        arrays = dict((k, z[k]) for k in z.files)
    ck = torch.load(str(stem) + "_ckpt.pt", map_location="cpu", weights_only=False)
    return rec, arrays, ck["model_sha256"]


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    """Spec oracle 1: the measured phases match the stand-ins' sleeps within
    TOL_S; the CUDA stand-in's queued work is charged to the phase that
    queued it (training's by the scoring wrapper's first stamp, scoring's by
    its last)."""
    s, e = SLEEP, EPOCHS
    for name in ("streamed", "memory"):
        t = ok_run(name)["timing"]
        assert t["epochs_scored"] == e and len(t["scoring_calls"]) == e, (name, t)
        check_close(name + " setup_s", t["setup_s"], s["setup"], rtol=0, atol=TOL_S)
        check_close(name + " training_s", t["training_s"], e * s["train"], rtol=0, atol=TOL_S)
        check_close(name + " scoring per call", [c["dur_s"] for c in t["scoring_calls"]],
                    [s["score"]] * e, rtol=0, atol=TOL_S)
        check_close(name + " scoring_total_s", t["scoring_total_s"], e * s["score"],
                    rtol=0, atol=TOL_S)
        check_close(name + " train_joint_s", t["train_joint_s"], e * (s["train"] + s["score"]),
                    rtol=0, atol=TOL_S)
        check_close(name + " post_s", t["post_s"], s["post"], rtol=0, atol=TOL_S)
        check_close(name + " total_s", t["total_s"],
                    s["setup"] + e * (s["train"] + s["score"]) + s["post"], rtol=0, atol=TOL_S)

    # a probe: train_joint twice (one epoch each, no scoring), then the
    # validation rows scored outside train_joint
    t = ok_run("probe")["timing"]
    assert t["train_joint_calls"] == 2, t["train_joint_calls"]
    assert t["scoring_calls"] == [] and t["scoring_total_s"] == 0.0 and t["epochs_scored"] == 0, t
    check_close("probe train_joint_s", t["train_joint_s"], 2 * s["train"], rtol=0, atol=TOL_S)
    check_close("probe training_s", t["training_s"], 2 * s["train"], rtol=0, atol=TOL_S)
    check_close("probe scoring outside", [c["dur_s"] for c in t["scoring_calls_outside"]],
                [s["score"]], rtol=0, atol=TOL_S)
    check_close("probe post_s", t["post_s"], s["score"] + s["post"], rtol=0, atol=TOL_S)

    # asynchronous GPU work: training queues GPU_WORK["train"] per epoch and
    # each scoring call GPU_WORK["score"]
    t = ok_run("cuda")["timing"]
    check_close("cuda training_s", t["training_s"], e * (s["train"] + GPU_WORK["train"]),
                rtol=0, atol=TOL_S)
    check_close("cuda scoring per call", [c["dur_s"] for c in t["scoring_calls"]],
                [s["score"] + GPU_WORK["score"]] * e, rtol=0, atol=TOL_S)
    check_close("cuda post_s", t["post_s"], s["post"], rtol=0, atol=TOL_S)


def test_reference():
    """The real runner with and without timed_run: the same record (config
    aside: its out_dir differs), per-row arrays and model digest, bit for bit
    (one thread, one seed)."""
    real = real_runs()
    for key in ("timed", "plain"):
        r = real[key]
        assert r.returncode == 0, "%s run: exit %d\n%s" % (key, r.returncode, r.stderr[-2000:])
    rec_t, arr_t, sha_t = _runner_result(real["out_timed"])
    rec_p, arr_p, sha_p = _runner_result(real["out_plain"])
    assert json.dumps(rec_t, sort_keys=True) == json.dumps(rec_p, sort_keys=True), (
        "records differ: L %r vs %r" % (rec_t.get("L"), rec_p.get("L")))
    assert sorted(arr_t) == sorted(arr_p), (sorted(arr_t), sorted(arr_p))
    for k in arr_t:
        assert_array_equal(arr_t[k], arr_p[k], err_msg="per-row array " + k)
    assert sha_t == sha_p, (sha_t, sha_p)


def test_real_runner():
    """Spec oracle 2: the real runner, 2 epochs streamed, through timed_run."""
    real = real_runs()
    r, t = real["timed"], real["timing"]
    assert r.returncode == 0, "exit %d\n%s" % (r.returncode, r.stderr[-2000:])
    assert t is not None, "no timing JSON"
    assert t["epochs_scored"] == 2, t["epochs_scored"]
    assert t["scoring_total_s"] > 0.0 and t["training_s"] > 0.0, t
    stem = real["out_timed"] / ("A1_seed%d.json" % SEED)
    rec = _load(stem)
    assert rec is not None, "the runner's record %s is missing" % stem
    assert len(rec["history"]) == 2 and all("val_npe" in h for h in rec["history"]), rec["history"]
    assert t["exit_code"] == 0 and t["error"] is None and t["train_joint_calls"] == 1, t
    assert t["argv"] == real["argv"], t["argv"]
    assert t["device"] == "cpu" and t["torch_threads"] == 1, (t["device"], t["torch_threads"])
    assert t["gpu_name"] is None and t["gpu_peak_allocated_gib"] is None, t
    assert t["cuda_visible_devices"] is None, t["cuda_visible_devices"]
    assert 0.0 < t["host_maxrss_gib"] < 64.0, t["host_maxrss_gib"]
    check_close("real total = setup + train_joint + post", t["total_s"],
                t["setup_s"] + t["train_joint_s"] + t["post_s"], rtol=0, atol=TOL_ID)
    check_close("real training = train_joint - scoring", t["training_s"],
                t["train_joint_s"] - t["scoring_total_s"], rtol=0, atol=TOL_ID)
    assert t["setup_s"] > 0.0 and t["post_s"] > 0.0, t
    assert 0.0 < t["total_s"] < real["wall"], (t["total_s"], real["wall"])
    m = OK_LINE.match(_last_line(r.stdout))
    assert m and int(m.group(5)) == 2, _last_line(r.stdout)
    print("   real runner: total %.2f s, setup %.2f s, training %.3f s, scoring %.3f s, "
          "post %.2f s, host peak %.3f GiB (child wall %.2f s)"
          % (t["total_s"], t["setup_s"], t["training_s"], t["scoring_total_s"], t["post_s"],
             t["host_maxrss_gib"], real["wall"]))


def test_convergence():
    raise unittest.SkipTest("not a discretisation: timing has no step size")


def test_invariants():
    """Identities between the JSON's numbers, and the enclosure of each
    stamped interval around the stand-in's own clock reading inside it."""
    for name in ("streamed", "memory", "probe", "cuda"):
        r = ok_run(name)
        t, inner = r["timing"], r["report"]["inner"]
        span_lo, span_hi = t["setup_s"], t["total_s"] - t["post_s"]
        check_close(name + " training = train_joint - scoring", t["training_s"],
                    t["train_joint_s"] - t["scoring_total_s"], rtol=0, atol=TOL_ID)
        check_close(name + " scoring = sum of the calls", t["scoring_total_s"],
                    sum(c["dur_s"] for c in t["scoring_calls"]), rtol=0, atol=TOL_ID)
        if t["train_joint_calls"] == 1:
            check_close(name + " total = setup + train_joint + post", t["total_s"],
                        t["setup_s"] + t["train_joint_s"] + t["post_s"], rtol=0, atol=TOL_ID)
        else:      # gaps between the calls belong to no call
            assert t["setup_s"] + t["train_joint_s"] + t["post_s"] <= t["total_s"] + TOL_ID, t
        prev_end = span_lo
        for c in t["scoring_calls"]:
            check_close(name + " dur = end - start", c["dur_s"], c["end_s"] - c["start_s"],
                        rtol=0, atol=TOL_ID)
            assert prev_end - TOL_ID <= c["start_s"] < c["end_s"] <= span_hi + TOL_ID, (name, c)
            prev_end = c["end_s"]
        for c in t["scoring_calls_outside"]:
            assert c["start_s"] >= span_hi - TOL_ID, (name, c, span_hi)
        assert t["epochs_scored"] == len(t["scoring_calls"]), t
        # enclosure (an independent clock reading inside each stamped
        # interval; time.sleep never returns early)
        scored = t["scoring_calls"] + t["scoring_calls_outside"]
        assert len(scored) == len(inner["score"]), (len(scored), inner)
        for c, own in zip(scored, inner["score"]):
            assert c["dur_s"] >= own >= SLEEP["score"], (name, c["dur_s"], own)
        assert t["training_s"] >= sum(inner["train"]) >= len(inner["train"]) * SLEEP["train"], (
            name, t["training_s"], inner["train"])
        assert t["setup_s"] >= SLEEP["setup"] and t["post_s"] >= SLEEP["post"], t
        # total_s is a part of the child's life
        assert 0.0 < r["wall"] - t["total_s"] < STARTUP_S, (name, r["wall"], t["total_s"])
    # one synchronisation before each stamp the runner's calls took: two per
    # train_joint call, two per scoring call
    syncs = ok_run("cuda")["report"]["syncs"]
    assert syncs == 2 * 1 + 2 * EPOCHS, syncs


FIELDS = {"schema": str, "argv": list, "runner": str, "exit_code": int, "error": (type(None), str),
          "t_start_utc": str, "t_end_utc": str, "total_s": float, "setup_s": float,
          "train_joint_s": float, "train_joint_calls": int, "scoring_calls": list,
          "scoring_total_s": float, "training_s": float, "post_s": float,
          "epochs_scored": int, "scoring_calls_outside": list, "host_maxrss_gib": float,
          "torch_threads": (type(None), int), "device": str, "gpu_name": (type(None), str),
          "gpu_peak_allocated_gib": (type(None), float),
          "gpu_peak_reserved_gib": (type(None), float),
          "cuda_visible_devices": (type(None), str)}


def test_contract():
    """The JSON's fields and types; the last line; what the runner sees."""
    r = ok_run("streamed")
    t = r["timing"]
    assert sorted(t) == sorted(FIELDS), sorted(set(t) ^ set(FIELDS))
    for key, kind in FIELDS.items():
        assert isinstance(t[key], kind) and not isinstance(t[key], bool), (key, t[key])
    assert t["schema"] == "gc_timing/1"
    assert t["argv"] == r["argv"], t["argv"]
    assert t["runner"] == os.path.abspath(str(r["runner"])), t["runner"]
    assert UTC.match(t["t_start_utc"]) and UTC.match(t["t_end_utc"]), t
    assert t["t_start_utc"] <= t["t_end_utc"], t
    for c in t["scoring_calls"]:
        assert sorted(c) == ["dur_s", "end_s", "start_s"] and all(
            isinstance(v, float) for v in c.values()), c
    # no torch imported by the stand-ins: the torch fields are not measured
    assert t["device"] == "cpu" and t["torch_threads"] is None and t["gpu_name"] is None, t
    assert t["gpu_peak_allocated_gib"] is None and t["gpu_peak_reserved_gib"] is None, t
    assert t["cuda_visible_devices"] == "7", t["cuda_visible_devices"]
    # ru_maxrss is monotone: the end's reading is at least the stand-in's own
    assert t["host_maxrss_gib"] >= r["report"]["maxrss_kib"] / 1024.0 ** 2 > 0.0, t
    # the last line, its numbers the JSON's
    line = _last_line(r["stdout"])
    m = OK_LINE.match(line)
    assert m, line
    share = 100.0 * t["scoring_total_s"] / t["train_joint_s"]
    want = ("%.2f" % t["total_s"], "%.2f" % t["training_s"], "%.2f" % t["scoring_total_s"],
            "%.1f" % share, str(t["epochs_scored"]), "%.2f" % t["host_maxrss_gib"], "-")
    assert m.groups() == want, (m.groups(), want)
    assert "timed run        : " in r["stdout"], r["stdout"][:300]
    # atomic write: nothing left beside the JSON
    left = sorted(p.name for p in r["folder"].iterdir())
    assert left == ["report.json", "timing.json"], left
    # what the runner saw
    rep = r["report"]
    assert rep["name"] == "__main__", rep["name"]
    assert rep["argv"] == r["argv"], rep["argv"]
    want_jt = os.path.realpath(str(r["runner"].parent.parent / "stage2" / "joint_train.py"))
    assert rep["joint_train_file"] == want_jt, rep["joint_train_file"]
    assert rep["wrapped"] == {"evaluate_npe": True, "evaluate_npe_shards": True,
                              "train_joint": True}, rep["wrapped"]
    # with the CUDA stand-in
    c = ok_run("cuda")
    t = c["timing"]
    assert t["device"] == "cuda" and t["gpu_name"] == "StandIn GPU" and t["torch_threads"] == 12, t
    check_close("cuda peaks", [t["gpu_peak_allocated_gib"], t["gpu_peak_reserved_gib"]],
                [3.0, 4.0], rtol=0, atol=0)          # exact: integer GiB / 2^30
    m = OK_LINE.match(_last_line(c["stdout"]))
    assert m and m.group(7) == "3.00", _last_line(c["stdout"])


def test_determinism():
    raise unittest.SkipTest("timed_run draws nothing at random; the runner's numerics "
                            "under it are compared bit for bit in test_reference")


def test_edge_cases():
    """The endings, and the usage errors."""
    # a runner that raises after training: JSON written, status 1, error set,
    # the timing up to the failure kept, the traceback on stderr
    r = standin("raise")
    t = r["timing"]
    assert r["rc"] == 1 and t is not None, (r["rc"], r["stderr"][-500:])
    assert t["exit_code"] == 1 and t["error"] == "RuntimeError: stand-in failure after training", t
    assert t["train_joint_calls"] == 1 and t["epochs_scored"] == EPOCHS, t
    assert _last_line(r["stdout"]) == "TIMED RUN FAILED: RuntimeError: stand-in failure after training", (
        _last_line(r["stdout"]))
    assert "Traceback" in r["stderr"] and "stand-in failure after training" in r["stderr"], r["stderr"]
    # sys.exit(3) after training
    r = standin("exit3")
    t = r["timing"]
    assert r["rc"] == 3 and t is not None and t["exit_code"] == 3, (r["rc"], t)
    assert t["error"] == "SystemExit: 3" and t["epochs_scored"] == EPOCHS, t
    assert _last_line(r["stdout"]) == "TIMED RUN FAILED: exit code 3", _last_line(r["stdout"])
    # a SystemExit carrying a message (the runner's refusals): status 1, the
    # message on stderr as the interpreter prints it; nothing trained
    r = standin("exit_message")
    t = r["timing"]
    msg = "stand-in refusal: nothing trained"
    assert r["rc"] == 1 and t is not None and t["exit_code"] == 1, (r["rc"], t)
    assert t["error"] == "SystemExit: " + msg and msg in r["stderr"], (t["error"], r["stderr"])
    assert _last_line(r["stdout"]) == "TIMED RUN FAILED: exit code 1 (%s)" % msg, (
        _last_line(r["stdout"]))
    assert t["train_joint_calls"] == 0 and t["setup_s"] is None, t
    # a run without train_joint (a dry run): exit 0, the phases not measured
    r = standin("no_train")
    t = r["timing"]
    assert r["rc"] == 0 and t is not None and t["exit_code"] == 0 and t["error"] is None, (r["rc"], t)
    assert t["train_joint_calls"] == 0 and t["epochs_scored"] == 0 and t["scoring_calls"] == [], t
    for key in ("setup_s", "train_joint_s", "scoring_total_s", "training_s", "post_s"):
        assert t[key] is None, (key, t[key])
    check_close("no_train total_s", t["total_s"], SLEEP["setup"] + SLEEP["post"], rtol=0, atol=TOL_S)
    m = OK_LINE.match(_last_line(r["stdout"]))
    assert m and m.groups()[1:5] == ("-", "-", "-", "0") and m.group(7) == "-", _last_line(r["stdout"])
    # the JSON's folder is made when it does not exist
    runner = standin_tree()
    deep = tmp_root() / "runs" / "new" / "sub" / "timing.json"
    rep = tmp_root() / "runs" / "new_report.json"
    r2, _wall = run_timed([runner, "--mode", "no_train", "--report", rep], deep)
    assert r2.returncode == 0 and _load(deep) is not None, (r2.returncode, r2.stderr[-500:])
    # timed_run's own setup fails (no joint_train in the runner's import
    # folders, as when torch or the checkout is broken on a node): the JSON
    # is written all the same, status 1, nothing run
    lonely = tmp_root() / "lonely" / "joint" / "stage3" / "run_joint_arms.py"
    lonely.parent.mkdir(parents=True)
    lonely.write_text("raise SystemExit('the runner must not run')\n")
    js_lonely = tmp_root() / "runs" / "lonely" / "timing.json"
    r3, _wall = run_timed([lonely], js_lonely)
    t = _load(js_lonely)
    assert r3.returncode == 1 and t is not None, (r3.returncode, r3.stderr[-500:])
    assert t["exit_code"] == 1 and t["error"].startswith("ModuleNotFoundError: "), t["error"]
    assert t["train_joint_calls"] == 0 and "the runner must not run" not in r3.stderr, t
    assert _last_line(r3.stdout).startswith("TIMED RUN FAILED: ModuleNotFoundError"), r3.stdout
    # usage errors: exit 2, nothing run, no JSON
    bad = tmp_root() / "runs" / "usage"
    bad.mkdir(parents=True)
    rep = bad / "report.json"
    js = bad / "timing.json"
    cases = {
        "no '--'": [str(TIMED_RUN), "--timing-json", str(js), str(runner), "--mode", "no_train",
                    "--report", str(rep)],
        "no runner": [str(TIMED_RUN), "--timing-json", str(js), "--"],
        "no --timing-json": [str(TIMED_RUN), "--", str(runner), "--mode", "no_train",
                             "--report", str(rep)],
        "a runner that is not a file": [str(TIMED_RUN), "--timing-json", str(js), "--",
                                        str(bad / "absent.py")],
    }
    for label, argv in cases.items():
        u = subprocess.run([sys.executable] + argv, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
        assert u.returncode == 2, (label, u.returncode, u.stderr)
        assert not js.exists() and not rep.exists(), (label, "something ran")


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
            status, detail = "FAIL", str(exc)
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
