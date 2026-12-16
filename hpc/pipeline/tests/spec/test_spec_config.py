"""Spec tests of the checks configuration (pc_common.load), specs/
POSTERIOR_CHECKS.md sec. 3. Integration tester, 2026-12-14.
Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q tests/spec/test_spec_config.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_common as PC  # noqa: E402


def _refused(mod):
    d = tempfile.mkdtemp(prefix="spec_pc_cfg_")
    p = SW.make_checks(d)
    c = json.load(open(p))
    mod(c)
    open(p, "w").write(json.dumps(c))      # json writes NaN / Infinity, Python's json reads them
    try:
        PC.load(p)
    except Exception:
        return True
    return False


def test_ess_min_nan_refused():
    # "below it a node is unreliable": a NaN threshold makes every `ess >= ess_min`
    # False, so every node silently unreliable; the >= 1 check must not let NaN through
    assert _refused(lambda c: c.__setitem__("ess_min", float("nan")))


def test_unknown_keys_and_bad_values_refused():
    assert _refused(lambda c: c.__setitem__("foo", 1))
    assert _refused(lambda c: c["cross"].__setitem__("foo", 1))
    assert _refused(lambda c: c["marginals"].__setitem__("quantiles", [float("nan")]))
    assert _refused(lambda c: c.__setitem__("eval_sim_npz", None))   # exclude_flagged true
