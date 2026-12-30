"""Refusals and problems of the tool's engines (SPEC block 80-83, section 0).

One shape for everything an engine refuses or reports, so that a page can show
it as the kit's Problem (name, line, what) without knowing which engine spoke.
Owned by the orchestrator: no block edits this file; blocks subclass Refusal.
"""

import math
import numbers

SEVERITIES = ("refuse", "advise", "report")


def problem(name, line, what, key=None, severity="refuse", values=None, step=None):
    """A problem as a plain dict.

    name: short title (the kit's Problem title); line: one line naming the cause;
    what: the explanation, a sentence or two; key: the dotted configuration key
    or field id concerned, or None; severity: one of SEVERITIES; values: None or
    {name: number, or None where there is none}, the numbers the line or the
    explanation names, for a page that offers a fix (ruling P98-2 of wave P: no
    page reads a number out of a sentence). The dict has "values" only when they
    are given. step: None, or the id of the one step of the layout that the
    problem concerns when no configuration key says so (a page with stages then
    gives it to that step's stage alone, specs/SPEC.md block 107e, item 35); the
    dict has "step" only when it is given.
    """
    if severity not in SEVERITIES:
        raise ValueError("severity must be one of %s, got %r" % (SEVERITIES, severity))
    for label, value in (("name", name), ("line", line), ("what", what)):
        if not isinstance(value, str) or not value:
            raise ValueError("%s must be a non-empty string, got %r" % (label, value))
    if key is not None and not isinstance(key, str):
        raise ValueError("key must be a string or None, got %r" % (key,))
    out = {"severity": severity, "name": name, "line": line, "what": what, "key": key}
    if values is not None:
        out["values"] = _values(values)
    if step is not None:
        if not isinstance(step, str) or not step:
            raise ValueError("step must be a non-empty string or None, got %r" % (step,))
        out["step"] = step
    return out


def _values(values):
    """A copy of `values` with Python's own numbers; a name that is not a str or a
    value that is no finite number is refused."""
    out = {}
    if not isinstance(values, dict) or not values:
        raise ValueError("values must be a non-empty dict, got %r" % (values,))
    for k, v in values.items():
        if not isinstance(k, str) or not k:
            raise ValueError("values: a name must be a non-empty string, got %r" % (k,))
        if v is not None:
            if isinstance(v, bool) or not isinstance(v, numbers.Real) or not math.isfinite(v):
                raise ValueError("values: %s must be a finite number or None, got %r" % (k, v))
            v = int(v) if isinstance(v, numbers.Integral) else float(v)
        out[k] = v
    return out


class Refusal(ValueError):
    """An engine refuses to go on. str(exc) == line + ": " + what."""

    def __init__(self, name, line, what, key=None, problems=None, values=None):
        self._problem = problem(name, line, what, key=key, severity="refuse", values=values)
        self.name = name
        self.line = line
        self.what = what
        self.key = key
        self.values = self._problem.get("values")
        self.problems = list(problems) if problems else []
        super().__init__("%s: %s" % (line, what))

    def as_problem(self):
        """The refusal as the dict `problem` returns (a copy)."""
        out = dict(self._problem)
        if self.values is not None:
            out["values"] = dict(self.values)
        return out


CANCELLED_WHAT = "Nothing of this step was recorded; the steps before it stay done."


class Cancelled(Refusal):
    """A caller's cancel() returned True (SPEC blocks 86 to 90, section 0; ruling of 2026-12-22).

    One class for every engine: name "Cancelled", line "<step name>: cancelled".
    A step that keeps finished parts (Posteriors' sampling) passes its own `what`.
    """

    def __init__(self, line, what=CANCELLED_WHAT):
        super().__init__("Cancelled", line, what)

