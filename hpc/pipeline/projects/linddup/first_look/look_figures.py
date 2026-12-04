#!/usr/bin/env python3
"""Block L3 of specs/LINDDUP_FIRST_LOOK.md (D-252): the figures of the first
look -- the embeddings (each member's PCA, control and DUP windows over
held-out simulations), the per-well posteriors in physical units with the
vectors J and S, and the vectors by condition.

    python3 look_figures.py --look-config <look_config.json> --control-cls C
        [--config ... --eval-config ...]   (accepted and ignored)

Writes <out_root>/figures/<name>.png and .pdf and FIGURES.md. Pass line:
LOOK FIGURES OK: <n> figure(s); exit 2 on the arguments, 3 on a refusal
(REFUSE: <why>).

Pure ASCII, LF only.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

FIGURES = ("look_emb_pca", "look_posteriors_wells", "look_vectors_by_condition")
CONTROL_LABEL = "control (unreliable, D-171)"


def run(look_path, control_cls, log=print):
    """Draws the three figures and FIGURES.md; returns [(name, caption)].
    LC.LookRefuse when an input is missing or inconsistent."""
    raise NotImplementedError("block L3")


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    raise NotImplementedError("block L3")


if __name__ == "__main__":
    sys.exit(main())
