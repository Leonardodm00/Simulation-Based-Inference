#!/usr/bin/env python3
"""Smoke test of block 71: the progress record (specs/SPEC.md block 71,
"Test oracles", checks T71*; sec. 2.8, "Progress while something runs",
D-192).

Every check is written from the block's oracles. The clock is injected (a
counter the test moves), so nothing sleeps. A check that cannot run here is
not deleted: it raises unittest.SkipTest("<reason>"), so the summary shows
why. remaining_s is compared with an oracle computed with tqdm.std.EMA
directly, on the same (units, seconds) pairs, with the same arithmetic; the
comparison is exact (==), since both sides do the same float operations in
the same order.

Checks
    test_t71a_two_stages    the record's keys and values through two stages
    test_t71b_callback      the callback: always at start and finish, rate-limited between;
                            given a copy; its exception not swallowed
    test_t71c_remaining     remaining_s: None before two units, then (total - done) / the rate
                            of a tqdm.std.EMA pair; 0.0 at completion; None without a total
    test_t71d_bound         a bound total: total_is_bound kept, finish ends below it
    test_t71e_json          json.dumps(record, allow_nan=False) at every step
    test_t71f_misuse        every misuse refused with ProgressError (a ValueError)
    test_t71g_null          null() accepts every call

Run
    PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/test_smoke_tool_progress.py [check ...]
        (needs tqdm only; under a second)
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import json
import os
import sys
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from tqdm.std import EMA  # noqa: E402

from sbitool import progress as P  # noqa: E402


class _Clock:
    """An injected clock: returns self.t; the test moves it."""

    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


def _raises(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except P.ProgressError as exc:
        assert isinstance(exc, ValueError)
        return str(exc)
    raise AssertionError("no ProgressError from %s(%r, %r)" % (fn.__name__, args, kwargs))


# ------------------------------------------------------------------- T71a
def test_t71a_two_stages():
    clk = _Clock(10.0)
    r = P.Reporter("infer", ["windows", "sampling"], clock=clk)
    rec = r.record()
    assert tuple(rec) == P.RECORD_KEYS, tuple(rec)
    r.start("windows", total=4)
    rec = r.record()
    assert tuple(rec) == P.RECORD_KEYS
    assert rec == {"operation": "infer", "stage": "windows", "stage_index": 1, "n_stages": 2,
                   "done": 0, "total": 4, "total_is_bound": False, "elapsed_s": 0.0,
                   "remaining_s": None, "detail": {}}, rec
    clk.t = 11.0
    r.update(advance=1, detail={"flagged": 0})
    clk.t = 12.0
    r.update(done=3, detail={"flagged": 1, "rows_per_s": 2.5})
    rec = r.record()
    assert rec["done"] == 3 and rec["elapsed_s"] == 2.0, rec
    assert rec["detail"] == {"flagged": 1, "rows_per_s": 2.5}, rec
    clk.t = 13.5
    r.start("sampling")
    rec = r.record()
    assert rec["stage"] == "sampling" and rec["stage_index"] == 2 and rec["n_stages"] == 2
    assert rec["done"] == 0 and rec["total"] is None and rec["detail"] == {}, rec
    assert rec["elapsed_s"] == 3.5, rec
    clk.t = 14.0
    r.update(advance=7)
    r.finish()
    rec = r.record()
    assert rec["done"] == 7 and rec["total"] is None, rec
    clk.t = 99.0
    assert r.record()["elapsed_s"] == 4.0, "elapsed_s not frozen at finish"
    # the record is a copy
    rec["detail"]["x"] = 1
    assert r.record()["detail"] == {}
    print("[T71a] keys in order; values through 'windows' (total 4) and 'sampling' "
          "(unknown total); elapsed 0.0 -> 2.0 -> 3.5 -> 4.0 frozen at finish")


# ------------------------------------------------------------------- T71b
def test_t71b_callback():
    clk = _Clock(0.0)
    calls = []
    r = P.Reporter("analysis", ["a", "b"], callback=calls.append, min_interval_s=1.0, clock=clk)
    r.start("a", total=100)
    assert len(calls) == 1 and calls[0]["stage"] == "a"
    times = [0.2, 0.5, 0.9, 1.0, 1.3, 1.9, 2.0, 2.05, 3.5]
    for i, t in enumerate(times):
        clk.t = t
        r.update(advance=1)
    # calls at updates: t=1.0 (1.0 after 0.0), 2.0 (1.0 after 1.0), 3.5 (1.5 after 2.0)
    got = [c["elapsed_s"] for c in calls]
    assert got == [0.0, 1.0, 2.0, 3.5], got
    assert [c["done"] for c in calls] == [0, 4, 7, 9], [c["done"] for c in calls]
    clk.t = 3.6
    r.start("b", total=2)           # always called, even 0.1 s after the last
    clk.t = 3.7
    r.update(advance=1)             # rate-limited: not called
    clk.t = 3.8
    r.finish()                      # always called
    assert len(calls) == 6, len(calls)
    assert calls[4]["stage"] == "b" and calls[4]["done"] == 0
    assert calls[5]["done"] == 2 and calls[5]["remaining_s"] == 0.0, calls[5]
    # a copy: mutating what the callback got does not touch the reporter
    calls[5]["detail"]["x"] = 1
    calls[5]["done"] = -1
    assert r.record()["detail"] == {} and r.record()["done"] == 2
    # min_interval_s 0: every update calls
    n = []
    r2 = P.Reporter("x", ["s"], callback=n.append, min_interval_s=0, clock=_Clock(0.0))
    r2.start("s")
    for _ in range(5):
        r2.update(advance=1)
    r2.finish()
    assert len(n) == 7, len(n)
    # no callback: nothing called, the record kept
    r3 = P.Reporter("x", ["s"], clock=_Clock(0.0))
    r3.start("s", total=3)
    r3.update(done=2)
    assert r3.record()["done"] == 2

    # the callback's exception is not swallowed
    class Boom(RuntimeError):
        pass

    def bad(rec):
        raise Boom("reader failed")

    r4 = P.Reporter("x", ["s"], callback=bad, clock=_Clock(0.0))
    try:
        r4.start("s")
    except Boom:
        pass
    else:
        raise AssertionError("the callback's exception was swallowed")
    print("[T71b] calls at start, at updates t = 1.0, 2.0, 3.5 of 9 (min_interval_s 1.0), "
          "at the next start and at finish; 0 s interval calls every update; copies; "
          "exception propagates")


# ------------------------------------------------------------------- T71c
def test_t71c_remaining():
    clk = _Clock(50.0)
    r = P.Reporter("statistics", ["rows"], clock=clk)
    total = 40
    r.start("rows", total=total)
    # (time, done) of each update; one update at the same instant (dt = 0) and
    # one that adds no unit (dn = 0): both leave the EMAs unfed and the
    # reference point where it was.
    steps = [(50.0, 1), (50.4, 1), (51.0, 1), (51.0, 3), (51.7, 3), (52.2, 6), (53.9, 7),
             (54.0, 11), (55.5, 20), (56.1, 22), (58.0, 31)]
    ema_dn, ema_dt = EMA(0.3), EMA(0.3)     # the oracle: the library's class directly
    ref_n, ref_t = 0, 50.0
    seen_numbers = 0
    for t, d in steps:
        clk.t = t
        r.update(done=d)
        dn, dt = d - ref_n, t - ref_t
        if dn and dt:                       # tqdm.std.tqdm.update: `if self.smoothing and dt and dn`
            ema_dn(dn)
            ema_dt(dt)
            ref_n, ref_t = d, t
        got = r.record()["remaining_s"]
        rate = ema_dn() / ema_dt() if ema_dt() else None   # tqdm's format_dict['rate']
        if d < P.MIN_UNITS or rate is None:
            assert got is None, (t, d, got)
        else:
            want = (total - d) / rate
            assert got == want, (t, d, got, want)
            seen_numbers += 1
    assert seen_numbers >= 6, seen_numbers
    # reached the total -> 0.0, before finish and after it
    clk.t = 59.0
    r.update(done=total)
    assert r.record()["remaining_s"] == 0.0
    r.finish()
    assert r.record()["remaining_s"] == 0.0
    # no time has passed: two units at the start's instant -> None
    r2 = P.Reporter("x", ["s"], clock=_Clock(5.0))
    r2.start("s", total=10)
    r2.update(done=5)
    assert r2.record()["remaining_s"] is None
    # without a total: None throughout, also after finish
    clk3 = _Clock(0.0)
    r3 = P.Reporter("x", ["s"], clock=clk3)
    r3.start("s")
    for k in range(1, 6):
        clk3.t = float(k)
        r3.update(advance=1)
        assert r3.record()["remaining_s"] is None
    r3.finish()
    assert r3.record()["remaining_s"] is None
    # the estimate is the current stage's: a new stage starts with a new rate
    clk4 = _Clock(0.0)
    r4 = P.Reporter("x", ["a", "b"], clock=clk4)
    r4.start("a", total=10)
    clk4.t = 1.0
    r4.update(done=5)
    r4.start("b", total=10)
    clk4.t = 1.0
    r4.update(done=3)
    assert r4.record()["remaining_s"] is None, "stage b reused stage a's rate"
    clk4.t = 2.0
    r4.update(done=4)
    e1, e2 = EMA(0.3), EMA(0.3)
    e1(4)
    e2(1.0)
    assert r4.record()["remaining_s"] == (10 - 4) / (e1() / e2())
    # a complete stage with a zero total: 0.0
    r5 = P.Reporter("x", ["s"], clock=_Clock(0.0))
    r5.start("s", total=0)
    assert r5.record()["remaining_s"] == 0.0
    print("[T71c] %d values equal (==) to the EMA-pair oracle over %d updates (dt = 0 and "
          "dn = 0 included); None before 2 units, without time, without a total; 0.0 at "
          "the total and after finish; a new stage a new rate" % (seen_numbers, len(steps)))


# ------------------------------------------------------------------- T71d
def test_t71d_bound():
    clk = _Clock(0.0)
    r = P.Reporter("training", ["epochs"], clock=clk)
    r.start("epochs", total=200, total_is_bound=True)
    for e in range(1, 6):
        clk.t = 2.0 * e
        r.update(done=e, detail={"loss": [1.0 / k for k in range(1, e + 1)], "best_epoch": e})
        rec = r.record()
        assert rec["total_is_bound"] is True and rec["total"] == 200
    # 5 epochs in 10 s at a constant 2 s per epoch: the EMA ratio is exactly 0.5 per s
    assert rec["remaining_s"] == (200 - 5) / 0.5, rec["remaining_s"]
    clk.t = 11.0
    r.finish()                              # early stop: ends below the bound
    rec = r.record()
    assert rec["done"] == 5 and rec["total"] == 200 and rec["total_is_bound"] is True, rec
    assert rec["remaining_s"] == 0.0, rec
    assert rec["detail"]["best_epoch"] == 5 and len(rec["detail"]["loss"]) == 5
    print("[T71d] bound total 200 kept through 5 epochs; remaining %.1f s (an upper bound); "
          "finish leaves done 5 below it, remaining 0.0" % ((200 - 5) / 0.5))


# ------------------------------------------------------------------- T71e
def test_t71e_json():
    clk = _Clock(0.0)
    seen = []
    r = P.Reporter("simulation", ["networks", "write"], callback=seen.append,
                   min_interval_s=0.0, clock=clk)
    seen.append(r.record())
    r.start("networks", total=6)
    for k in range(1, 7):
        clk.t = 0.3 * k
        r.update(advance=1, detail={"sims_per_s": 3.3, "log": ["line %d" % k]})
        seen.append(r.record())
    r.start("write")
    clk.t = 3.0
    r.update(done=1)
    r.finish()
    seen.append(r.record())
    for rec in seen:
        s = json.dumps(rec, allow_nan=False)
        assert json.loads(s) == rec
    print("[T71e] %d records (callbacks and record()) dump with allow_nan=False and load back "
          "equal" % len(seen))


# ------------------------------------------------------------------- T71f
def test_t71f_misuse():
    clk = _Clock(0.0)
    msgs = []
    # the constructor
    msgs.append(_raises(P.Reporter, "op", []))
    msgs.append(_raises(P.Reporter, "op", "abc"))
    msgs.append(_raises(P.Reporter, "op", ["a", 3]))
    msgs.append(_raises(P.Reporter, "", ["a"]))
    msgs.append(_raises(P.Reporter, "op", ["a"], callback=3))
    msgs.append(_raises(P.Reporter, "op", ["a"], min_interval_s=-1))
    msgs.append(_raises(P.Reporter, "op", ["a"], min_interval_s=float("nan")))
    r = P.Reporter("op", ["a", "b", "c"], clock=clk)
    # an update before start; a finish before start
    msgs.append(_raises(r.update, advance=1))
    msgs.append(_raises(r.finish))
    # an unknown stage; out of order
    msgs.append(_raises(r.start, "z"))
    msgs.append(_raises(r.start, "b"))
    # a bad total
    msgs.append(_raises(r.start, "a", total=-1))
    msgs.append(_raises(r.start, "a", total=2.5))
    msgs.append(_raises(r.start, "a", total=True))
    msgs.append(_raises(r.start, "a", total=None, total_is_bound=True))
    assert r.record()["stage_index"] == 0, "a refused start changed the state"
    r.start("a", total=5)
    msgs.append(_raises(r.start, "a"))     # the same stage again
    msgs.append(_raises(r.start, "c"))     # skipping one
    # both or neither of done and advance
    msgs.append(_raises(r.update))
    msgs.append(_raises(r.update, done=1, advance=1))
    msgs.append(_raises(r.update, detail={"x": 1}))
    # a done that decreases or passes the total
    r.update(done=3)
    msgs.append(_raises(r.update, done=2))
    msgs.append(_raises(r.update, advance=-1))
    msgs.append(_raises(r.update, done=6))
    msgs.append(_raises(r.update, advance=3))
    msgs.append(_raises(r.update, done=3.5))
    # detail not a dict, or not JSON
    msgs.append(_raises(r.update, advance=0, detail=[1]))
    msgs.append(_raises(r.update, advance=0, detail={"x": float("nan")}))
    msgs.append(_raises(r.update, advance=0, detail={"x": object()}))
    assert r.record()["done"] == 3 and r.record()["detail"] == {}, "a refused update changed it"
    # finish outside the last stage; after finish
    msgs.append(_raises(r.finish))
    r.start("b")
    r.start("c", total=1)
    r.finish()
    msgs.append(_raises(r.finish))
    msgs.append(_raises(r.update, advance=1))
    msgs.append(_raises(r.start, "a"))
    assert all(msgs)
    print("[T71f] %d misuses refused with ProgressError (a ValueError); refused calls leave "
          "the record unchanged" % len(msgs))


# ------------------------------------------------------------------- T71g
def test_t71g_null():
    n = P.null()
    for name in ("start", "update", "finish", "record"):
        assert callable(getattr(n, name)), name
    n.start("anything", total=-5, total_is_bound="x")
    n.start("again")
    n.update()
    n.update(done=1, advance=2, detail=[3])
    n.update(-1)
    n.finish()
    n.finish()
    assert n.record() is None
    print("[T71g] null(): start, update, finish, record accept every call and do nothing")


CHECKS = [("test_t71a_two_stages", test_t71a_two_stages),
          ("test_t71b_callback", test_t71b_callback),
          ("test_t71c_remaining", test_t71c_remaining),
          ("test_t71d_bound", test_t71d_bound),
          ("test_t71e_json", test_t71e_json),
          ("test_t71f_misuse", test_t71f_misuse),
          ("test_t71g_null", test_t71g_null)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    for name, fn in CHECKS:
        if only and name not in only:
            continue
        t1 = time.time()
        try:
            fn()
            rows.append((name, "PASS", "", time.time() - t1))
        except NotImplementedError as exc:
            bad += 1
            rows.append((name, "TODO", str(exc), time.time() - t1))
        except unittest.SkipTest as exc:
            rows.append((name, "SKIP", str(exc), time.time() - t1))
        except AssertionError as exc:
            bad += 1
            rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
        except Exception:
            bad += 1
            rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
