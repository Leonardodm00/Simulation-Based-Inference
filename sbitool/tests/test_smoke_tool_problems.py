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
    q = problem("Node", "a: Posterior draws not run", "Run that step first.", step="node")
    ok("TP1b a problem names its step only when one is given (block 107e, item 35)",
       q["step"] == "node" and q["key"] is None and "step" not in p)
    try:
        problem("n", "l", "w", step="")
        ok("TP1c an empty step refused", False)
    except ValueError:
        ok("TP1c an empty step refused", True)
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
    q = problem("n", "2 of 9", "w", values={"made": 2, "wanted": 9.5, "none": None})
    r = Refusal("n", "2 of 9", "w", values={"made": 2})
    given = r.as_problem()
    given["values"]["made"] = 5
    ok("TP7 the numbers a line names", q["values"] == {"made": 2, "wanted": 9.5, "none": None}
       and r.values == {"made": 2} and r.as_problem()["values"] == {"made": 2}
       and "values" not in p and "values" not in c.as_problem() and c.values is None)
    refused = 0
    for v in ({}, [1], {"a": "2"}, {"a": True}, {"a": float("nan")}, {"a": float("inf")}, {1: 2}):
        try:
            problem("n", "l", "w", values=v)
        except ValueError:
            refused += 1
    ok("TP8 values that are no numbers refused", refused == 7)
    bad = [n for n, good in checks if not good]
    print("%d of %d passed" % (len(checks) - len(bad), len(checks)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
