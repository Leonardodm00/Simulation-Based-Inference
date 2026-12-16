#!/usr/bin/env python3
"""make_runs.py -- Block K of specs/GCREDITS_TIMINGS.md: the window subset,
the argv conversion and the run folders of the new measurements (G2, G3,
sigma_trial, G5, G8). D-294 (2), (3), (5).

    python3 make_runs.py --config gc_davinci.json plan [--only NAME ...]
    python3 make_runs.py --config gc_davinci.json show [--only NAME ...]

`plan` writes $GC_ROOT/subset_<N>/ (symlinks; once) and, per run,
$GC_ROOT/runs/<name>/{run.argv, run.json}; it submits nothing. `show`
prints what plan would write. Exit 2 on a refusal (a `[to verify` value, a
subset that differs, a source that is not a runner command).

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import sys

RUN_NAMES = ("g2_c12", "g2_c24", "g2_c48", "g2_c12_mem", "g3_c12",
             "sigma_seed1", "sigma_seed2", "sigma_seed3", "sigma_seed4", "sigma_seed5",
             "g5", "g8_hd")


def make_subset(bank_glob, n_target, out_dir):
    """The N ~ n_target subset (sec. 4 K): whole shards in name order until
    the cumulative row count reaches n_target; symlinks to each shard and its
    sidecar in out_dir; SUBSET.json written. Returns the SUBSET.json dict.
    Refuses (SystemExit 2) an out_dir whose SUBSET.json lists other shards."""
    raise NotImplementedError


def convert_argv(source, out_dir, device, threads, sim_shards=None, seed=None,
                 split_seed=None, buffer_shards=None, runner=None, python="python3",
                 wrapper=None, timing_json=None):
    """A run_joint_arms.py command (a list of arguments) turned into a full
    run as sec. 4 K states. source: list of str. Returns a new list.
    ValueError for a source that is not a runner command or an out_dir equal
    to the source's."""
    raise NotImplementedError


def plan_runs(cfg, only=None, write=True):
    """The run folders (sec. 4 K): a list of run.json dicts, written to
    $GC_ROOT/runs/<name>/ when write is True. only: run names or None (all
    of RUN_NAMES)."""
    raise NotImplementedError


def main(argv=None):
    """The CLI above; returns the exit status."""
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
