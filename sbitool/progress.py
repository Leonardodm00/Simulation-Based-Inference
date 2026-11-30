"""Block 71: the progress record (specs/SPEC.md block 71; sec. 2.8,
"Progress while something runs", D-192).

One record for every operation that does not return at once, built here so
that the engines (blocks 49 and 68) report alike and the server (block 50)
serves what they report. The record's keys are RECORD_KEYS:

    operation     str, the operation's name
    stage         str, the current stage (None before the first start)
    stage_index   int, the current stage's position, counted from 1
                  (0 before the first start)
    n_stages      int, the number of stages
    done, total   units of the current stage (windows, rows, epochs, ...);
                  total None when unknown
    total_is_bound  True when total is only an upper bound (the epochs of a
                  training that may stop early)
    elapsed_s     seconds since the first start (frozen at finish)
    remaining_s   seconds left in the CURRENT stage, or None (see record())
    detail        dict of the operation's live numbers, per stage

The rate behind remaining_s is tqdm's smoothed rate: two tqdm.std.EMA
objects (smoothing 0.3, tqdm's default) fed with the units done and the
seconds passed between updates, and the rate read as tqdm's format_dict
reads it, ema_dn() / ema_dt(). No formula of ours.

Pure ASCII, LF only.
"""

import copy
import json
import math
import numbers
import time

from tqdm.std import EMA

RECORD_KEYS = ("operation", "stage", "stage_index", "n_stages", "done", "total",
               "total_is_bound", "elapsed_s", "remaining_s", "detail")
MIN_UNITS = 2

# tqdm.std.tqdm's default smoothing (its argument `smoothing=0.3`); SPEC block 71.
_SMOOTHING = 0.3


class ProgressError(ValueError):
    """A misuse of a Reporter."""


def _is_int(x):
    return isinstance(x, numbers.Integral) and not isinstance(x, bool)


class Reporter:
    """One operation's progress, as the record of sec. 2.8 (block 71).

    Reporter(operation, stages, callback=None, min_interval_s=0.2,
             clock=time.monotonic)

    operation       str, the operation's name.
    stages          the ordered names of the operation's stages (at least one).
    callback        None (nothing is called; the record is still kept) or a
                    callable given a copy of the record: at every start and
                    finish, and at an update only when at least
                    min_interval_s seconds passed since its last call. An
                    exception raised by the callback is not swallowed.
    min_interval_s  float >= 0, seconds.
    clock           a callable returning seconds (monotonic); injected by tests.

    Use: start(stages[0]), update(...) as units are done, start(stages[1]),
    ..., finish() in the last stage. Every misuse raises ProgressError.
    """

    def __init__(self, operation, stages, callback=None, min_interval_s=0.2,
                 clock=time.monotonic):
        if not isinstance(operation, str) or not operation:
            raise ProgressError("operation must be a non-empty str, got %r" % (operation,))
        if isinstance(stages, str):
            raise ProgressError("stages must be a sequence of names, not one str")
        try:
            stages = tuple(stages)
        except TypeError:
            raise ProgressError("stages must be a sequence of names, got %r" % (stages,))
        if not stages:
            raise ProgressError("stages must name at least one stage")
        for s in stages:
            if not isinstance(s, str) or not s:
                raise ProgressError("every stage must be a non-empty str, got %r" % (s,))
        if callback is not None and not callable(callback):
            raise ProgressError("callback must be None or callable")
        if (isinstance(min_interval_s, bool) or not isinstance(min_interval_s, numbers.Real)
                or not math.isfinite(min_interval_s) or min_interval_s < 0):
            raise ProgressError("min_interval_s must be a finite number >= 0, got %r"
                                % (min_interval_s,))
        if not callable(clock):
            raise ProgressError("clock must be callable")
        self._operation = operation
        self._stages = stages
        self._callback = callback
        self._min_interval_s = float(min_interval_s)
        self._clock = clock
        self._i = -1            # index of the current stage; -1 before the first start
        self._t0 = None         # time of the first start
        self._t_end = None      # time of finish
        self._finished = False
        self._last_call_t = None
        self._new_stage(None, False)

    # ------------------------------------------------------------ internals
    def _new_stage(self, total, bound):
        self._done = 0
        self._total = total
        self._bound = bool(bound)
        self._detail = {}
        self._ema_dn = EMA(_SMOOTHING)
        self._ema_dt = EMA(_SMOOTHING)
        self._ref_done = 0      # units and time at the last point the EMAs were fed
        self._ref_t = None

    def _rate(self):
        # tqdm.std.tqdm.format_dict: 'rate': ema_dn() / ema_dt() if ema_dt() else None
        dt = self._ema_dt()
        return self._ema_dn() / dt if dt else None

    def _remaining(self):
        if self._i < 0 or self._total is None:
            return None
        if self._finished or self._done >= self._total:
            return 0.0
        if self._done < MIN_UNITS:
            return None
        rate = self._rate()
        if rate is None or rate <= 0:
            return None
        return float((self._total - self._done) / rate)

    def _record(self, now):
        elapsed = 0.0 if self._t0 is None else float(now - self._t0)
        return {
            "operation": self._operation,
            "stage": self._stages[self._i] if self._i >= 0 else None,
            "stage_index": self._i + 1,
            "n_stages": len(self._stages),
            "done": int(self._done),
            "total": None if self._total is None else int(self._total),
            "total_is_bound": self._bound,
            "elapsed_s": elapsed,
            "remaining_s": self._remaining(),
            "detail": copy.deepcopy(self._detail),
        }

    def _emit(self, now):
        self._last_call_t = now
        if self._callback is not None:
            self._callback(self._record(now))

    # --------------------------------------------------------------- public
    def start(self, stage, total=None, total_is_bound=False):
        """Enter `stage`: the first of `stages` if none was entered yet, else
        the next one. done = 0, the stage's detail empty, its rate estimate
        new. total None (unknown) or an integer >= 0; total_is_bound True
        when total is only an upper bound."""
        if self._finished:
            raise ProgressError("start(%r) after finish()" % (stage,))
        if stage not in self._stages:
            raise ProgressError("unknown stage %r; stages are %r" % (stage, self._stages))
        nxt = self._i + 1
        if nxt >= len(self._stages) or self._stages[nxt] != stage:
            expected = self._stages[nxt] if nxt < len(self._stages) else None
            raise ProgressError("stage %r out of order: the next stage is %r"
                                % (stage, expected))
        if total is not None and (not _is_int(total) or total < 0):
            raise ProgressError("total must be None or an integer >= 0, got %r" % (total,))
        if not isinstance(total_is_bound, bool):
            raise ProgressError("total_is_bound must be a bool, got %r" % (total_is_bound,))
        if total_is_bound and total is None:
            raise ProgressError("total_is_bound needs a total")
        now = self._clock()
        if self._t0 is None:
            self._t0 = now
        self._i = nxt
        self._new_stage(None if total is None else int(total), total_is_bound)
        self._ref_t = now
        self._emit(now)

    def update(self, done=None, advance=None, detail=None):
        """Set done, or add advance to it (exactly one of the two); merge the
        dict detail into the stage's detail. done never decreases and never
        exceeds a total that is not a bound. The rate's EMAs are fed with the
        units and the seconds since the last point they were fed, when both
        are positive (tqdm's condition `if self.smoothing and dt and dn`)."""
        if self._i < 0:
            raise ProgressError("update() before start()")
        if self._finished:
            raise ProgressError("update() after finish()")
        if (done is None) == (advance is None):
            raise ProgressError("give exactly one of done and advance")
        if done is not None:
            if not _is_int(done):
                raise ProgressError("done must be an integer, got %r" % (done,))
            new = int(done)
        else:
            if not _is_int(advance):
                raise ProgressError("advance must be an integer, got %r" % (advance,))
            new = self._done + int(advance)
        if new < self._done:
            raise ProgressError("done would decrease from %d to %d" % (self._done, new))
        if self._total is not None and not self._bound and new > self._total:
            raise ProgressError("done %d would pass the total %d" % (new, self._total))
        merged = self._detail
        if detail is not None:
            if not isinstance(detail, dict):
                raise ProgressError("detail must be a dict, got %r" % (type(detail).__name__,))
            merged = dict(self._detail)
            merged.update(copy.deepcopy(detail))
            try:
                json.dumps(merged, allow_nan=False)
            except (TypeError, ValueError) as exc:
                raise ProgressError("detail is not JSON-serialisable: %s" % exc)
        now = self._clock()
        self._done = new
        self._detail = merged
        dn = new - self._ref_done
        dt = now - self._ref_t
        if dn > 0 and dt > 0:
            self._ema_dn(dn)
            self._ema_dt(dt)
            self._ref_done = new
            self._ref_t = now
        if now - self._last_call_t >= self._min_interval_s:
            self._emit(now)

    def finish(self):
        """End the last stage: done = total when the total is known and not a
        bound (a bound total may end below it). elapsed_s stops here."""
        if self._i < 0:
            raise ProgressError("finish() before start()")
        if self._finished:
            raise ProgressError("finish() called twice")
        if self._i != len(self._stages) - 1:
            raise ProgressError("finish() in stage %r, not the last stage %r"
                                % (self._stages[self._i], self._stages[-1]))
        now = self._clock()
        if self._total is not None and not self._bound:
            self._done = self._total
        self._finished = True
        self._t_end = now
        self._emit(now)

    def record(self):
        """The record, a new dict with exactly RECORD_KEYS (JSON-serialisable).

        remaining_s is the CURRENT stage's remaining time, not the
        operation's: later stages are not estimated. It is
        (total - done) / rate, the rate being tqdm's smoothed rate; None when
        total is None, when fewer than MIN_UNITS units of the stage are done,
        or when no time has passed between updates; 0.0 when the stage is
        complete (done reaches total, or finish() was called). An upper
        bound when total_is_bound."""
        now = self._t_end if self._finished else self._clock()
        return self._record(now)


class _Null:
    """A Reporter's methods, doing nothing (a call made without progress)."""

    def start(self, *args, **kwargs):
        return None

    def update(self, *args, **kwargs):
        return None

    def finish(self, *args, **kwargs):
        return None

    def record(self, *args, **kwargs):
        return None


def null():
    """An object with a Reporter's methods that does nothing."""
    return _Null()
