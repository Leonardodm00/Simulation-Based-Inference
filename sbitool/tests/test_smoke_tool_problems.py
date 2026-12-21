"""Smoke test of sbitool/problems.py (the engines' shared refusals).

Run:  python3 -m sbitool.tests.test_smoke_tool_problems
"""
import sys

from sbitool.problems import (CANCELLED_WHAT, SEVERITIES, Cancelled, Refusal,
                              problem)


def main():
    checks = []

    def ok(name, cond):
        checks.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    p = problem("No recording", "batch1/a", "The file is missing.", key="a.b")
    ok("TP1 problem dict", p == {"severity": "refuse", "name": "No recording",
                                 "line": "batch1/a", "what": "The file is missing.",
                                 "key": "a.b"})
    try:
        problem("n", "l", "w", severity="fatal")
        ok("TP2 unknown severity refused", False)
    except ValueError:
        ok("TP2 unknown severity refused", True)
    ok("TP3 severities", SEVERITIES == ("refuse", "advise", "report"))
    r = Refusal("Unknown step", "x is not a step of Processing", "Choose a step.")
    ok("TP4 refusal text", str(r) == "x is not a step of Processing: Choose a step."
       and r.as_problem()["name"] == "Unknown step" and isinstance(r, ValueError))
    c = Cancelled("Detect bursts: cancelled")
    ok("TP5 cancelled is a refusal", isinstance(c, Refusal) and c.name == "Cancelled"
       and c.line == "Detect bursts: cancelled" and c.what == CANCELLED_WHAT
       and str(c) == "Detect bursts: cancelled: " + CANCELLED_WHAT)
    c2 = Cancelled("Sample the node: cancelled", "The finished parts are kept.")
    ok("TP6 cancelled with its own text", c2.what == "The finished parts are kept."
       and c2.as_problem()["severity"] == "refuse")
    bad = [n for n, good in checks if not good]
    print("%d of %d passed" % (len(checks) - len(bad), len(checks)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
