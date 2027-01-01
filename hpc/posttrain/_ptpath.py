"""sys.path for the modules of hpc/posttrain/: this folder first, then `hpc/`
(npe_local, npe_diagnostics). Imported for its side effect:

    import _ptpath  # noqa: F401

Pure ASCII, LF only.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HPC = os.path.abspath(os.path.join(HERE, ".."))

for _p in (HPC, HERE):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)
