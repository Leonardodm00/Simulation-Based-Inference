#!/usr/bin/env python3
"""gc_measure.py -- part of Block K of specs/GCREDITS_TIMINGS.md: run one
command as a child process and record its wall time, user and system CPU
time and peak resident memory (gc_measure/1).

    python3 gc_measure.py --json <path> [--label L] -- <command...>

Exits with the child's status; the JSON is written whatever the status.

Pure ASCII, LF only; stdlib only; Python 3.8 syntax.
"""

import sys


def main(argv=None):
    """Run the command, write the JSON (sec. 4 K, Measure), return the
    child's exit status."""
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
