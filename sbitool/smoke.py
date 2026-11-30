"""Block 57: `python3 -m sbitool smoke` (specs/SPEC.md block 57).

CONTRACT (wave G): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

DEFAULT_TIMEOUT_S = 900.0


class SmokeError(ValueError):
    """An unknown suite, or arguments that cannot be run."""


def suites(with_pipeline=False, root=None):
    """[{"name", "path", "group"}], sorted by group then name (block 57)."""
    raise NotImplementedError


def run_suite(suite, timeout_s=DEFAULT_TIMEOUT_S, env=None):
    """One suite as a subprocess; {"name", "group", "result", "passed",
    "total", "skipped", "seconds", "tail"} (block 57)."""
    raise NotImplementedError


def run(names=None, with_pipeline=False, timeout_s=DEFAULT_TIMEOUT_S, out=None):
    """The suites named (all when None), one after the other, and the table."""
    raise NotImplementedError


def main(argv=None):
    """smoke [--list] [--with-pipeline] [--timeout S] [SUITE ...] -> exit code."""
    raise NotImplementedError
