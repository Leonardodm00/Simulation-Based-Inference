#!/usr/bin/env python3
"""Block L0 of specs/LINDDUP_FIRST_LOOK.md (D-252): the finish job of the
first look -- look_vectors.py (L2), then look_figures.py (L3), with the same
arguments.

    python3 look_finish.py --config <pipeline config> --eval-config <rec eval
        config> --look-config <look_config.json> --control-cls C

Exit: the first non-zero exit of the two, else 0. Pass lines: theirs
(LOOK VECTORS OK, LOOK FIGURES OK), then LOOK FINISH OK.

Pure ASCII, LF only.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    import look_vectors
    rc = look_vectors.main(argv)
    if rc:
        print("LOOK FINISH: look_vectors exited %d; the figures are not drawn" % rc, flush=True)
        return rc
    import look_figures
    rc = look_figures.main(argv)
    if rc:
        print("LOOK FINISH: look_figures exited %d" % rc, flush=True)
        return rc
    print("LOOK FINISH OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
