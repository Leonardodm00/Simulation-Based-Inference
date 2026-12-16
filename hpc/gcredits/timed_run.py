#!/usr/bin/env python3
"""timed_run.py -- Block T of specs/GCREDITS_TIMINGS.md: run
hpc/joint/stage3/run_joint_arms.py in this process with its training and its
selection-split scoring timed, and write the timing JSON (gc_timing/1).

    python3 timed_run.py --timing-json <path> -- <run_joint_arms.py> <its arguments...>

The runner itself is not changed: before it is run (runpy.run_path, as
__main__), the module `joint_train` it imports by that name has its
`evaluate_npe_shards`, `evaluate_npe` and `train_joint` replaced by timed
wrappers; the runner binds those names at its import, after the
replacement. Sec. 4 T of the spec gives the JSON's fields and the last line
printed (`TIMED RUN OK: ...` or `TIMED RUN FAILED: ...`).

Pure ASCII, LF only; Python 3.8 syntax; torch imported only through the
runner.
"""

import sys


def main(argv=None):
    """Parse `--timing-json <path> -- <runner> <args...>`, run the runner
    timed, write the JSON (always, even on failure), print the last line,
    and return the runner's exit status (0 on a normal end)."""
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
