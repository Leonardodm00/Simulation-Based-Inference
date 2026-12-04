#!/usr/bin/env python3
"""Block W3 (specs/LINDDUP_WINDOW_TEST.md sec. 3 and 6): the window test's
recording banks -- the raw recordings of LindDUP's wells through W1's patches
and W2's windows into one arm-R bank per variant, with the configs the first
look runs on and the provenance tables (D-257).

    python3 wt_bank.py --wt-config <wt_config.json> [--ncpus N] [--wells i,j]
                       [--check-against <existing real shard_0000.npz>]
    python3 wt_bank.py --wt-config <wt_config.json> --submit [--dry-run]

Last line `WT BANK OK` (exit 0) or `REFUSED: <reason>` (exit 3); exit 2 on
bad arguments.

CONTRACT (wave 1): the signatures below are fixed.

Pure ASCII, LF only.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402


def build(wt, ncpus=None, wells=None, check_against=None, log=print):
    """Builds every variant's bank, the configs and the tables (sec. 6,
    Block W3, steps 1-5); returns the report dict. wt: wt_common.load's
    dict. WtRefuse on any refusal (nothing written before the checks)."""
    raise NotImplementedError


def submit(wt, dry_run=False, out=print):
    """Submits the build as one job (or prints the qsub line); returns the
    exit code."""
    raise NotImplementedError


def main(argv=None):
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
