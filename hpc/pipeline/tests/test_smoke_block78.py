#!/usr/bin/env python3
"""Smoke test of block 78 (specs/SPEC.md): `bank.profile_extra`, keys of the
extractor's bank profile the pipeline does not own, merged into the profile
stages/bank.py writes.

    python3 hpc/pipeline/tests/test_smoke_block78.py

Needs the extractor checkout the stand-in of block 2 needs (tests/standin.py).
Pure ASCII, LF only; stdlib only; Python 3.6 syntax.
"""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config as C                              # noqa: E402
import test_smoke_block2 as B2                  # noqa: E402  (its Standin fixture)

EXTRA = {"pooling": "normalised", "contract_scope": "active",
         "declared_boxes": {"p15": [0.3, 2.0]}, "campaign_batches": {"camp_a": 1, "camp_b": 2}}


def _profile(s, extra, present=True):
    """The stand-in's configuration with bank.profile_extra = extra (or the key
    absent), written to a copy; (cfg, the profile stages/bank.py writes)."""
    import stages.bank as B
    with open(s.path) as fh:
        data = json.load(fh)
    if present:
        data["bank"]["profile_extra"] = extra
    path = os.path.join(os.path.dirname(s.path), "cfg_block78.json")
    with open(path, "w") as fh:
        json.dump(data, fh)
    cfg = C.load_config(path)
    stage = B.BankPlanStage()
    stage.write_profile(cfg)
    with open(stage._profile_path(cfg)) as fh:
        return cfg, json.load(fh)


def test_t78a_merged():
    """The extra keys reach the profile with their values; every key the
    pipeline writes itself is as without the extra."""
    s = B2.Standin()
    _cfg0, base = _profile(s, None, present=False)
    _cfg1, got = _profile(s, EXTRA)
    for k, v in EXTRA.items():
        assert got[k] == v, (k, got.get(k))
    own = dict((k, v) for k, v in got.items() if k not in EXTRA and not k.startswith("_"))
    ref = dict((k, v) for k, v in base.items() if not k.startswith("_"))
    assert own == ref, sorted(k for k in set(own) | set(ref) if own.get(k) != ref.get(k))


def test_t78b_absent_is_before():
    """Without the key, and with null, the profile has no extra key and
    config.bank_profile_extra is {}."""
    s = B2.Standin()
    cfg0, base = _profile(s, None, present=False)
    cfg1, null = _profile(s, None)
    assert C.bank_profile_extra(cfg0) == {} and C.bank_profile_extra(cfg1) == {}
    strip = lambda d: dict((k, v) for k, v in d.items() if not k.startswith("_"))
    assert strip(base) == strip(null)
    assert not any(k in base for k in EXTRA)


def test_t78c_refusals():
    """A key the pipeline writes itself is refused at the profile; an empty
    object, a list and a string are ConfigErrors; an unknown key beside it is
    still unknown."""
    s = B2.Standin()
    for clash in ("on_axis", "bank_root", "n_e"):
        try:
            _profile(s, {clash: 1})
        except RuntimeError as e:
            assert "profile_extra" in str(e) and clash in str(e), str(e)
        else:
            raise AssertionError("not refused: %s" % clash)
    for bad in ({}, [1], "pooling"):
        try:
            _profile(s, bad)
        except C.ConfigError as e:
            assert "bank.profile_extra" in str(e), str(e)
        else:
            raise AssertionError("not refused: %r" % (bad,))
    with open(s.path) as fh:
        data = json.load(fh)
    data["bank"]["profile_extra"] = dict(EXTRA)
    data["bank"]["stranger"] = 1
    path = os.path.join(os.path.dirname(s.path), "cfg_block78_bad.json")
    with open(path, "w") as fh:
        json.dump(data, fh)
    try:
        C.load_config(path)
    except C.ConfigError as e:
        assert "bank.stranger" in str(e) and "profile_extra" not in str(e), str(e)
    else:
        raise AssertionError("an unknown key was accepted")


def test_t78d_extractor_reads_it():
    """The extractor's bank_plan_config loads the written profile and sees the
    pooling (and, with Block 16, the declared boxes); SKIP when the checkout
    predates the key."""
    s = B2.Standin()
    cfg, _got = _profile(s, {"pooling": "normalised"})
    import stages.bank as B
    sys.path.insert(0, os.path.join(s.sbix, "export_windows"))
    import bank_plan_config as BPC
    if not hasattr(BPC, "POOLINGS"):
        import unittest
        raise unittest.SkipTest("the extractor checkout predates Block 13 (no pooling key)")
    c = BPC.load_profile(B.BankPlanStage()._profile_path(cfg), repo_root=s.sbix)
    assert c.pooling == "normalised", c.pooling


def test_t78e_plan_extra_guard():
    """[amendment 1] A bank built after the plan must use the plan's
    profile_extra: recorded when the plan is written, compared before the
    simulated and the real bank; a plan with no record counts as {}."""
    import stages.bank as B
    from stages import artefact_of
    s = B2.Standin()
    cfg_n, _ = _profile(s, {"pooling": "normalised"})
    plan = artefact_of("bank_plan", cfg_n)[1]
    os.makedirs(os.path.dirname(plan), exist_ok=True)
    if not os.path.isfile(plan):
        with open(plan, "w") as fh:
            fh.write("{}")
    stage = B.RealBankStage()
    rec = stage._extra_record_path(cfg_n)
    if os.path.isfile(rec):
        os.remove(rec)
    # no record beside the plan = made with {}: an extra now is a change
    try:
        stage.check_plan_extra(cfg_n)
    except RuntimeError as e:
        assert "pooling" in str(e) and "--retry bank_plan" in str(e), str(e)
    else:
        raise AssertionError("a pooling set after the plan was accepted")
    B.BankPlanStage().record_plan_extra(cfg_n)          # the plan written with it
    stage.check_plan_extra(cfg_n)                       # same extra: accepted
    B.SimBankStage().check_plan_extra(cfg_n)
    cfg_0, _ = _profile(s, None, present=False)         # the key removed afterwards
    try:
        B.SimBankStage().check_plan_extra(cfg_0)
    except RuntimeError as e:
        assert "pooling" in str(e), str(e)
    else:
        raise AssertionError("a pooling removed after the plan was accepted")
    os.remove(rec)
    stage.check_plan_extra(cfg_0)                       # no record, no extra: as before


def main():
    import unittest
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    n_pass = n_fail = n_skip = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS   %s" % name)
            n_pass += 1
        except unittest.SkipTest as e:
            print("SKIP   %s  %s" % (name, e))
            n_skip += 1
        except Exception:
            print("FAIL   %s" % name)
            traceback.print_exc()
            n_fail += 1
    print("\n-- %d pass, %d fail, %d skip" % (n_pass, n_fail, n_skip))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
