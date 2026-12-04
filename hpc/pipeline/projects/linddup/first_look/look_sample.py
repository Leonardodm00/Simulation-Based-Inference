#!/usr/bin/env python3
"""Block L1 of specs/LINDDUP_FIRST_LOOK.md (D-252): the sampling of one shard
of LindDUP's real bank under A1's ensemble -- draws, mixture densities,
embeddings, the candidates of each well's joint MAP and their joint scores
(E1)-(E2), and (shard 0) the embeddings of held-out simulated rows.

    python3 look_sample.py --config <pipeline config> --eval-config <rec eval
        config> --look-config <look_config.json> --shard k [--ncpus N]

Writes <out_root>/samples/look_sample_s<k>.npz and .json (the json last).
Pass line: LOOK SAMPLE OK: shard <k>/<n_shards>: ...; exit 2 on the
arguments, 3 on a refusal (REFUSE: <why>, nothing written).

Pure ASCII, LF only.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

LC.eval_imports()

SCHEMA = "linddup_look_sample/1"


def run(cfg_path, ecfg_path, look_path, shard, ncpus=None, log=print):
    """Samples shard `shard` (0 <= shard < n_shards) per the Block L1 entry;
    returns the provenance dict written to the json. LC.LookRefuse on a
    refusal, nothing written."""
    raise NotImplementedError("block L1")


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    raise NotImplementedError("block L1")


if __name__ == "__main__":
    sys.exit(main())
