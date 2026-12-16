#!/usr/bin/env python3
"""timed_run.py -- Block T of specs/GCREDITS_TIMINGS.md: run
hpc/joint/stage3/run_joint_arms.py in this process with its training and its
selection-split scoring timed, and write the timing JSON (gc_timing/1).

    python3 timed_run.py --timing-json <path> -- <run_joint_arms.py> <its arguments...>

The runner itself is not changed. Before it runs (runpy.run_path as
__main__, sys.argv = [runner] + its arguments), its import folders are put on
sys.path as `python3 <runner>` and its header (run_joint_arms.py lines 48-53)
put them; the module `joint_train` is imported by that name from there, and
its `train_joint`, `evaluate_npe` and `evaluate_npe_shards` are replaced by
timed wrappers. The runner binds those names at its import, after the
replacement, and `train_joint` looks `evaluate_npe` up in its own module at
each call, so both scorings go through a wrapper: the streamed runner's
(val_eval -> evaluate_npe_shards) and the in-memory one (train_joint ->
evaluate_npe). Each time stamp is taken after a CUDA synchronisation (when
torch has initialised CUDA), so asynchronous GPU work is charged to the phase
that queued it.

The JSON (sec. 4 T). Times in seconds of time.perf_counter, relative to the
start: the start of main once its arguments are read, so the imports of
joint_train and torch are part of the setup.
  schema "gc_timing/1"; argv (the runner's: [runner] + its arguments);
  runner (absolute path); exit_code (this process's exit status); error
  (None; "<type>: <message>" of an exception; "SystemExit: <code>" for a
  non-zero exit); t_start_utc, t_end_utc (YYYY-MM-DDTHH:MM:SSZ, as
  harvest.py); total_s; setup_s (start to the first train_joint call);
  train_joint_s (sum over the train_joint calls), train_joint_calls (their
  count); scoring_calls [{"start_s", "end_s", "dur_s"}] (the scoring calls
  made inside train_joint); scoring_total_s (their sum); training_s =
  train_joint_s - scoring_total_s; post_s (end of the last train_joint call
  to the end); epochs_scored (the scoring calls inside train_joint that
  returned); scoring_calls_outside (scoring calls outside any train_joint
  call, e.g. the probe's validation rows: in none of the sums above);
  host_maxrss_gib (ru_maxrss of this process at the end, KiB / 1024^2, as
  the runner's probe); torch_threads; device ("cuda" when CUDA was
  initialised, else "cpu"); gpu_name, gpu_peak_allocated_gib,
  gpu_peak_reserved_gib (bytes / 2^30); cuda_visible_devices (at the start).
  Not measured is None (sec. 2): without a train_joint call, setup_s,
  train_joint_s, scoring_total_s, training_s and post_s; without torch,
  torch_threads; on the CPU, the GPU fields.

The JSON is written (temporary file, then rename) whatever the runner does.
The last line printed is
  TIMED RUN OK: total <s> s, training <s> s, scoring <s> s (<p> %), epochs <n>, host peak <g> GiB, gpu peak <g> GiB
(p = 100 * scoring_total_s / train_joint_s; gpu peak = the allocated peak;
"-" = not measured), or `TIMED RUN FAILED: <exit code or exception>`. The
exit status is the runner's: 0 on a normal end; the code of its SystemExit
(a message is printed on stderr and gives 1, as the interpreter does); an
exception is re-raised after the JSON is written (status 1). A usage error
exits 2 before anything runs, with no JSON.

Pure ASCII, LF only; Python 3.8 syntax; stdlib only. torch is never imported
here: it is read from sys.modules, where the runner's own modules put it.
"""

import argparse
import datetime
import functools
import importlib
import json
import os
import resource
import runpy
import sys
import time

SCHEMA = "gc_timing/1"
TRAIN = "train_joint"
SCORING = ("evaluate_npe", "evaluate_npe_shards")
GIB = 2.0 ** 30


# ------------------------------------------------------------ the runner ---

def runner_import_dirs(runner):
    """The folders run_joint_arms.py's header puts on sys.path (lines 48-53),
    in its order: ../stage1, ../stage2, .., and the runner's own folder."""
    here = os.path.dirname(os.path.abspath(runner))
    return [os.path.abspath(os.path.join(here, d))
            for d in (os.path.join("..", "stage1"), os.path.join("..", "stage2"), "..", ".")]


def put_runner_paths(runner):
    """sys.path as `python3 <runner>` has it once the header has run: the
    runner's folder first (the interpreter's script folder), then each header
    folder inserted at 0 unless already there (the header's own rule).
    Returns the header's folders."""
    dirs = runner_import_dirs(runner)
    for d in [dirs[-1]] + dirs:
        if d not in sys.path:
            sys.path.insert(0, d)
    return dirs


def import_joint_train(dirs):
    """The module `joint_train` the runner will import by that name: from one
    of its import folders (RuntimeError when the name is taken by a module
    from elsewhere, or a function to time is missing)."""
    module = sys.modules.get("joint_train") or importlib.import_module("joint_train")
    path = getattr(module, "__file__", None)
    folders = set(os.path.realpath(d) for d in dirs)
    if not path or os.path.dirname(os.path.realpath(path)) not in folders:
        raise RuntimeError("joint_train is %r, not a module of the runner's import folders %s"
                           % (path, dirs))
    missing = [n for n in (TRAIN,) + SCORING if not callable(getattr(module, n, None))]
    if missing:
        raise RuntimeError("joint_train (%s) has no %s" % (path, ", ".join(missing)))
    return module


# ------------------------------------------------------------- the clock ---

def _attempt(fn):
    """fn(), or None when it raises: a fact that cannot be read is not
    recorded (sec. 2) and the JSON is written all the same."""
    try:
        return fn()
    except Exception:
        return None


def cuda_initialised():
    """True when the runner's modules have imported torch and it has
    initialised CUDA."""
    torch = sys.modules.get("torch")
    return torch is not None and bool(_attempt(lambda: torch.cuda.is_initialized()))


def sync_cuda():
    """Wait for the work queued on the current CUDA device, when CUDA is
    initialised. A failing synchronisation is left to the runner's next CUDA
    call to raise (CUDA errors are sticky): the clock never changes what the
    runner does."""
    if cuda_initialised():
        _attempt(lambda: sys.modules["torch"].cuda.synchronize())


# Custom: no library times named inner calls of another script, in its own
# process, with a CUDA synchronisation before each stamp. Checked: cProfile
# and profile (every call, with overhead, no CUDA synchronisation),
# torch.profiler (operators and kernels, not the runner's phases), timeit (a
# statement it runs itself).
class PhaseClock(object):
    """The stamps of one run, in seconds since t0 (time.perf_counter), each
    taken after sync_cuda. A call nested in a call of the same kind is part
    of the outer call's time and is not recorded again."""

    def __init__(self, t0):
        self.t0 = t0
        self.train_calls = []          # [(start_s, end_s)] of the train_joint calls
        self.scoring_in = []           # scoring calls inside train_joint
        self.scoring_out = []          # scoring calls outside any train_joint call
        self.epochs_scored = 0         # scoring calls inside train_joint that returned
        self._in_train = 0
        self._in_scoring = 0

    def stamp(self):
        sync_cuda()
        return time.perf_counter() - self.t0

    def timed_train(self, original):
        clock = self

        def wrapper(*args, **kwargs):
            if clock._in_train:
                return original(*args, **kwargs)
            start = clock.stamp()
            clock._in_train += 1
            try:
                return original(*args, **kwargs)
            finally:
                clock._in_train -= 1
                clock.train_calls.append((start, clock.stamp()))
        return functools.update_wrapper(wrapper, original)

    def timed_scoring(self, original):
        clock = self

        def wrapper(*args, **kwargs):
            if clock._in_scoring:
                return original(*args, **kwargs)
            inside = clock._in_train > 0
            start = clock.stamp()
            clock._in_scoring += 1
            returned = False
            try:
                result = original(*args, **kwargs)
                returned = True
                return result
            finally:
                clock._in_scoring -= 1
                end = clock.stamp()
                call = {"start_s": start, "end_s": end, "dur_s": end - start}
                (clock.scoring_in if inside else clock.scoring_out).append(call)
                if inside and returned:
                    clock.epochs_scored += 1
        return functools.update_wrapper(wrapper, original)

    def install(self, module):
        """Replace the three functions of `module` by timed wrappers; returns
        the originals (restored by the caller)."""
        originals = dict((n, getattr(module, n)) for n in (TRAIN,) + SCORING)
        setattr(module, TRAIN, self.timed_train(originals[TRAIN]))
        for n in SCORING:
            setattr(module, n, self.timed_scoring(originals[n]))
        return originals

    def phases(self, total_s):
        """(setup_s, train_joint_s, scoring_total_s, training_s, post_s); all
        None without a train_joint call."""
        if not self.train_calls:
            return None, None, None, None, None
        train_s = sum((e - s for s, e in self.train_calls), 0.0)
        scoring_s = sum((c["dur_s"] for c in self.scoring_in), 0.0)
        setup_s = min(s for s, _ in self.train_calls)
        post_s = total_s - max(e for _, e in self.train_calls)
        return setup_s, train_s, scoring_s, train_s - scoring_s, post_s


def host_and_device():
    """host_maxrss_gib and, from torch when the runner imported it, the
    threads, the device and the GPU's name and peaks (current device)."""
    out = {"host_maxrss_gib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0 ** 2,
           "torch_threads": None, "device": "cpu", "gpu_name": None,
           "gpu_peak_allocated_gib": None, "gpu_peak_reserved_gib": None}
    torch = sys.modules.get("torch")
    if torch is None:
        return out
    out["torch_threads"] = _attempt(lambda: int(torch.get_num_threads()))
    if cuda_initialised():
        out["device"] = "cuda"
        out["gpu_name"] = _attempt(lambda: str(torch.cuda.get_device_name()))
        out["gpu_peak_allocated_gib"] = _attempt(lambda: torch.cuda.max_memory_allocated() / GIB)
        out["gpu_peak_reserved_gib"] = _attempt(lambda: torch.cuda.max_memory_reserved() / GIB)
    return out


# ------------------------------------------------------------- plumbing ---

def utc_now():
    """YYYY-MM-DDTHH:MM:SSZ, the form of harvest.py's created_utc."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def describe(exc):
    text = str(exc)
    return "%s: %s" % (type(exc).__name__, text) if text else type(exc).__name__


def one_line(text, limit=300):
    return " ".join(str(text).split())[:limit]


def exit_of(exc):
    """(status, error, message) of a SystemExit, as the interpreter turns it
    into the exit status: None -> 0; an int -> itself; anything else -> 1,
    with the value printed on stderr (message)."""
    code = exc.code
    if code is None:
        return 0, None, None
    if isinstance(code, int):
        return int(code), (None if code == 0 else "SystemExit: %d" % code), None
    return 1, "SystemExit: %s" % (code,), str(code)


def write_json_atomic(path, obj):
    """`path` holds the whole JSON or is left as it was: `<path>.tmp`,
    flushed and synced, then renamed."""
    tmp = path + ".tmp"
    try:
        with open(tmp, "w") as fh:
            json.dump(obj, fh, indent=1, default=str)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            _attempt(lambda: os.remove(tmp))


def _num(value, spec="%.2f"):
    return "-" if value is None else spec % value


def last_line(rec, failure, write_error):
    """`TIMED RUN OK: ...` or `TIMED RUN FAILED: ...` (sec. 4 T)."""
    if failure is None and write_error is None:
        share = (100.0 * rec["scoring_total_s"] / rec["train_joint_s"]
                 if rec["train_joint_s"] else None)
        return ("TIMED RUN OK: total %s s, training %s s, scoring %s s (%s %%), epochs %d, "
                "host peak %s GiB, gpu peak %s GiB"
                % (_num(rec["total_s"]), _num(rec["training_s"]), _num(rec["scoring_total_s"]),
                   _num(share, "%.1f"), rec["epochs_scored"], _num(rec["host_maxrss_gib"]),
                   _num(rec["gpu_peak_allocated_gib"])))
    parts = [] if failure is None else [one_line(failure)]
    if write_error is not None:
        parts.append("the timing JSON was not written (%s)" % one_line(describe(write_error)))
    return "TIMED RUN FAILED: " + "; ".join(parts)


def parse_cli(argv):
    """(timing_json, runner, runner_args). Makes the timing JSON's folder
    when it is missing. A usage error exits 2 (argparse) before anything
    runs."""
    argv = list(sys.argv[1:] if argv is None else argv)
    k = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(
        prog="timed_run.py", usage="%(prog)s --timing-json PATH -- RUNNER [ARG ...]",
        description="Run run_joint_arms.py in this process, its training and "
                    "selection-split scoring timed (specs/GCREDITS_TIMINGS.md, block T).")
    parser.add_argument("--timing-json", required=True, help="the timing JSON (gc_timing/1)")
    opts = parser.parse_args(argv[:k])
    command = argv[k + 1:]
    if not command:
        parser.error("the runner and its arguments follow '--'")
    if not os.path.isfile(command[0]):
        parser.error("the runner %r is not a file" % command[0])
    folder = os.path.dirname(os.path.abspath(opts.timing_json))
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError as exc:
        parser.error("the timing JSON's folder %s cannot be made: %s" % (folder, exc))
    if not os.access(folder, os.W_OK):
        parser.error("the timing JSON's folder %s is not writable" % folder)
    return opts.timing_json, command[0], command[1:]


# ----------------------------------------------------------------- main ---

def main(argv=None):
    """Parse `--timing-json <path> -- <runner> <args...>`, run the runner
    timed, write the JSON (always, even on failure), print the last line,
    and return the runner's exit status (0 on a normal end)."""
    timing_json, runner, runner_args = parse_cli(argv)
    t0 = time.perf_counter()
    t_start_utc = utc_now()
    cuda_visible = os.environ.get("CUDA_VISIBLE_DEVICES")
    clock = PhaseClock(t0)
    print("timed run        : %s -> %s" % (runner, timing_json), flush=True)

    status, error, message, raised = 0, None, None, None
    module, originals, saved_argv = None, None, sys.argv
    try:
        module = import_joint_train(put_runner_paths(runner))
        originals = clock.install(module)
        sys.argv = [runner] + list(runner_args)
        runpy.run_path(runner, run_name="__main__")
    except SystemExit as exc:
        status, error, message = exit_of(exc)
    except BaseException as exc:          # re-raised once the JSON is written
        status = 130 if isinstance(exc, KeyboardInterrupt) else 1
        error, raised = describe(exc), exc
    finally:
        sys.argv = saved_argv
        if originals:
            for name, fn in originals.items():
                setattr(module, name, fn)
    total_s = clock.stamp()
    t_end_utc = utc_now()

    setup_s, train_s, scoring_s, training_s, post_s = clock.phases(total_s)
    rec = {"schema": SCHEMA, "argv": [runner] + list(runner_args),
           "runner": os.path.abspath(runner), "exit_code": status, "error": error,
           "t_start_utc": t_start_utc, "t_end_utc": t_end_utc, "total_s": total_s,
           "setup_s": setup_s, "train_joint_s": train_s,
           "train_joint_calls": len(clock.train_calls), "scoring_calls": clock.scoring_in,
           "scoring_total_s": scoring_s, "training_s": training_s, "post_s": post_s,
           "epochs_scored": clock.epochs_scored, "scoring_calls_outside": clock.scoring_out}
    rec.update(host_and_device())
    rec["cuda_visible_devices"] = cuda_visible

    write_error = None
    try:
        write_json_atomic(timing_json, rec)
    except OSError as exc:
        write_error = exc
    if raised is not None:
        failure = describe(raised)
    elif status != 0:
        failure = "exit code %d%s" % (status, " (%s)" % message if message else "")
    else:
        failure = None
    if message is not None:
        sys.stderr.write(message + "\n")
        sys.stderr.flush()
    print(last_line(rec, failure, write_error), flush=True)
    if raised is not None:
        raise raised
    return 1 if (write_error is not None and status == 0) else status


if __name__ == "__main__":
    sys.exit(main())
