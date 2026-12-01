"""Spec tests for block 71 (sbitool.progress), written from SPEC block 71 and
sec. 2.8 "Progress while something runs" before the module was read. The
rate's oracle is tqdm's own EMA class fed the same updates (the SPEC: "use
the library's class"), with tqdm's condition (fed only when units were added
and time passed).

Run: python3 -m pytest -q tests/spec/test_spec_block71_progress.py
"""

import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from tqdm.std import EMA  # noqa: E402

from sbitool import progress as PG  # noqa: E402

KEYS = ("operation", "stage", "stage_index", "n_stages", "done", "total", "total_is_bound",
        "elapsed_s", "remaining_s", "detail")


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def test_record_keys_and_two_stages():
    assert PG.RECORD_KEYS == KEYS
    clk = Clock()
    calls = []
    r = PG.Reporter("infer", ("windows", "networks"), callback=calls.append,
                    min_interval_s=0.0, clock=clk)
    r.start("windows", total=10)
    rec = r.record()
    assert tuple(rec) == KEYS
    assert rec["stage"] == "windows" and rec["stage_index"] == 1 and rec["n_stages"] == 2
    assert rec["done"] == 0 and rec["total"] == 10 and rec["remaining_s"] is None
    clk.t = 101.0
    r.update(advance=4, detail={"rows_per_s": 4.0})
    clk.t = 103.0
    r.update(done=10)
    assert r.record()["remaining_s"] == 0.0
    r.start("networks", total=None)
    rec = r.record()
    assert rec["stage_index"] == 2 and rec["done"] == 0 and rec["total"] is None
    assert rec["detail"] == {}
    clk.t = 105.0
    r.update(advance=3)
    assert r.record()["remaining_s"] is None          # no total
    r.finish()
    rec = r.record()
    assert rec["elapsed_s"] == 5.0
    clk.t = 200.0
    assert r.record()["elapsed_s"] == 5.0              # frozen at finish
    json.dumps(rec, allow_nan=False)
    assert all(tuple(c) == KEYS for c in calls)


def test_remaining_equals_tqdm_ema():
    clk = Clock()
    r = PG.Reporter("op", ("s",), clock=clk)
    r.start("s", total=100)
    dn_ema, dt_ema = EMA(0.3), EMA(0.3)
    steps = [(0.5, 1), (1.0, 3), (0.2, 2), (2.0, 7), (0.7, 1), (0.0, 4), (1.3, 0), (0.9, 5)]
    done, t_ref, n_ref = 0, clk.t, 0
    for dt, dn in steps:
        clk.t += dt
        done += dn
        r.update(done=done)
        ddn, ddt = done - n_ref, clk.t - t_ref
        if ddn > 0 and ddt > 0:            # tqdm: `if self.smoothing and dt and dn`
            dn_ema(ddn)
            dt_ema(ddt)
            n_ref, t_ref = done, clk.t
        rem = r.record()["remaining_s"]
        if done < PG.MIN_UNITS or not dt_ema():
            assert rem is None
        else:
            exp = (100 - done) / (dn_ema() / dt_ema())
            assert rem == pytest.approx(exp, rel=1e-12, abs=0)


def test_bound_total():
    clk = Clock()
    r = PG.Reporter("train", ("epochs",), clock=clk)
    r.start("epochs", total=50, total_is_bound=True)
    clk.t += 1
    r.update(done=10)
    assert r.record()["total_is_bound"] is True
    r.finish()                                          # ends below the bound
    rec = r.record()
    assert rec["done"] == 10 and rec["remaining_s"] == 0.0


def test_callback_rate_limited():
    clk = Clock()
    calls = []
    r = PG.Reporter("op", ("a",), callback=calls.append, min_interval_s=1.0, clock=clk)
    r.start("a", total=1000)
    assert len(calls) == 1
    for i in range(10):
        clk.t += 0.25
        r.update(advance=1)
    # updates at +0.25 ... +2.5: calls at +1.0 and +2.0 only
    assert len(calls) == 3
    r.finish()
    assert len(calls) == 4 and calls[-1]["done"] == 1000

    def boom(_rec):
        raise RuntimeError("callback")
    r2 = PG.Reporter("op", ("a",), callback=boom, clock=clk)
    with pytest.raises(RuntimeError):
        r2.start("a")


@pytest.mark.parametrize("misuse", [
    lambda r: r.update(advance=1),                          # before start
    lambda r: r.start("b"),                                 # out of order
    lambda r: r.start("zzz"),                               # unknown
    lambda r: (r.start("a", total=5), r.update()),          # neither
    lambda r: (r.start("a", total=5), r.update(done=1, advance=1)),   # both
    lambda r: (r.start("a", total=5), r.update(done=3), r.update(done=2)),   # decreases
    lambda r: (r.start("a", total=5), r.update(done=6)),    # passes the total
    lambda r: (r.start("a", total=-1)),
    lambda r: (r.start("a"), r.update(advance=1, detail={"x": float("nan")})),
])
def test_misuse(misuse):
    r = PG.Reporter("op", ("a", "b"), clock=Clock())
    with pytest.raises(PG.ProgressError):
        misuse(r)


def test_null_accepts_everything():
    n = PG.null()
    n.start("anything", total=3)
    n.update(done=99, advance=4, detail=object())
    n.finish()
