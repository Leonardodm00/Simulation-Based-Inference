#!/usr/bin/env python3
"""Block W5 (specs/LINDDUP_WINDOW_TEST.md sec. 9): the retraining of A1's
network on the normalised banks, on davinci's GPUs (D-262) -- the bank
profile, the members' jobs, their status, and the best-fit folder the
evaluation and the first look read.

    python3 wt_retrain.py --wt-config <wt_config.json> profile
    python3 wt_retrain.py --wt-config <wt_config.json> submit [--dry-run] [--seeds k,...]
    python3 wt_retrain.py --wt-config <wt_config.json> status
    python3 wt_retrain.py --wt-config <wt_config.json> finish

CONTRACT (wave 2): the signatures below are fixed.

Pure ASCII, LF only.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402


def transform_argv(argv, seed, wt, checkout=None):
    """list of str: (T1)-(T7) of sec. 9 on A1's member argv `argv` (a list of
    str) for member seed `seed`; checkout None = WC.CHECKOUT. WtRefuse on a
    refusal of (T2), (T3), (T6) or (T7)."""
    raise NotImplementedError


def write_profile(wt, out=print):
    """The `profile` command: writes the new bank profile; returns its path."""
    raise NotImplementedError


def submit(wt, dry_run=False, seeds=None, out=print):
    """The `submit` command; returns the exit code."""
    raise NotImplementedError


def status(wt, out=print):
    """The `status` command; returns the exit code."""
    raise NotImplementedError


def finish(wt, out=print):
    """The `finish` command; returns the exit code."""
    raise NotImplementedError


def main(argv=None):
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
