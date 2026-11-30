"""Block 55: `python3 -m sbitool run <configuration>.json` (specs/SPEC.md
block 55; D-206).

CONTRACT (wave I): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

START_WAIT_S = 5.0


class RunError(ValueError):
    """A configuration or an entry point that cannot be run."""


def stages():
    """("smoke", "dry", "chain")."""
    return ("smoke", "dry", "chain")


def run(config, out_dir, local=False, cores=None, spool=None, until="chain", skip=(),
        follow=False, poll_s=60.0, timeout_s=None, with_pipeline=False, passthrough=(),
        log=print):
    """The three stages in order; the report (block 55)."""
    raise NotImplementedError


def main(argv=None):
    """run <config> [--out DIR] [--local] [--cores N] [--spool DIR] [--until STAGE]
    [--skip STAGE ...] [--follow] [--poll-seconds S] [--timeout S] [--with-pipeline]
    [-- <arguments for the entry point>] -> exit code."""
    raise NotImplementedError
