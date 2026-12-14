"""Refusals and problems of the tool's engines (SPEC block 80-83, section 0).

One shape for everything an engine refuses or reports, so that a page can show
it as the kit's Problem (name, line, what) without knowing which engine spoke.
Owned by the orchestrator: no block edits this file; blocks subclass Refusal.
"""

SEVERITIES = ("refuse", "advise", "report")


def problem(name, line, what, key=None, severity="refuse"):
    """A problem as a plain dict.

    name: short title (the kit's Problem title); line: one line naming the cause;
    what: the explanation, a sentence or two; key: the dotted configuration key
    or field id concerned, or None; severity: one of SEVERITIES.
    """
    if severity not in SEVERITIES:
        raise ValueError("severity must be one of %s, got %r" % (SEVERITIES, severity))
    for label, value in (("name", name), ("line", line), ("what", what)):
        if not isinstance(value, str) or not value:
            raise ValueError("%s must be a non-empty string, got %r" % (label, value))
    if key is not None and not isinstance(key, str):
        raise ValueError("key must be a string or None, got %r" % (key,))
    return {"severity": severity, "name": name, "line": line, "what": what, "key": key}


class Refusal(ValueError):
    """An engine refuses to go on. str(exc) == line + ": " + what."""

    def __init__(self, name, line, what, key=None, problems=None):
        self._problem = problem(name, line, what, key=key, severity="refuse")
        self.name = name
        self.line = line
        self.what = what
        self.key = key
        self.problems = list(problems) if problems else []
        super().__init__("%s: %s" % (line, what))

    def as_problem(self):
        """The refusal as the dict `problem` returns (a copy)."""
        return dict(self._problem)
