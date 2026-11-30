#!/usr/bin/env python3
"""Smoke test of block 61: the window length and the smoothing checked against
the bank (specs/SPEC.md block 61, "Test oracles", checks T61*).

The comparisons are checked on stub sidecars (dicts laid out as
hpc/joint/stage1/latent_bank.build_sidecar writes them, the record under the
sidecar's provenance.extraction); the manifest's record on an export made by
block 41's fixture (test_smoke_tool_bundle's _ctx: rec_fixture's
recorded-kind project, sampled and evaluated into a folder of its own). The
numbers compared are the sidecar's own values or values that differ from them
by a factor far outside the tolerance (rel_tol 1e-12): no check here rests on
a tolerance being tight or loose. A check that cannot run here raises
unittest.SkipTest("<reason>"), so the summary shows why.

Checks
    test_t61a_window        W equal passes; differing is refused naming both values; a sidecar
                            without W is refused
    test_t61b_smoothing     gaussian_window_s equal, differing (refused), absent (accepted,
                            "not recorded by the bank")
    test_t61c_rates         the rate thresholds under rate_rule "applied" (equal / refused) and
                            under "recorded, not applied" (never refused, the outcome says so)
    test_t61d_block41       block 41's refusals and their wording for w_size_s and
                            electrodes_per_subset are kept
    test_t61e_schema        a manifest with and without extraction_vs_bank validates; an unknown
                            or missing name, an unknown outcome, a non-object are refused
    test_t61f_export        the manifest of the fixture's export holds extraction_vs_bank with the
                            outcomes expected and validates; without --extraction it has none; a
                            bank recording another smoothing refuses the export, writing nothing

Run
    OMP_NUM_THREADS=2 SBIX_CLONE=<Sbi-extractor checkout> \\
        python3 sbitool/tests/test_smoke_tool_bankcheck.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. REC_FIXTURE=<dir> reuses a fixture tree built before
        (hpc/pipeline/tests/rec_fixture.py).

Pure ASCII, LF only.
"""

import copy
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

from sbitool import export as X  # noqa: E402
from sbitool import schema as S  # noqa: E402

W_SIZE = 0.02          # [s] the stub bank's bin width
W_BANK = 50            # [samples] the stub bank's W
EQ, NREC, NAPP = S.VS_BANK_EQUAL, S.VS_BANK_NOT_RECORDED, S.VS_BANK_NOT_APPLIED


def _ext(**over):
    """A valid extraction (schema.validate_extraction) agreeing with the stub bank."""
    e = {"electrodes_per_subset": 9, "n_subsets": 9, "mfr_threshold_hz": 0.1,
         "w_size_s": W_SIZE, "gaussian_window_s": 2.0 * W_SIZE, "grid_width": 64,
         "index_base": 0, "pitch_um": 60.0, "fs_raw_hz": 10000.0,
         "detection": dict(S.DETECTION_DEFAULT)}
    e.update(over)
    assert S.validate_extraction(e) == [], S.validate_extraction(e)
    return e


def _side(record=None, n_e=None):
    """A stub sidecar: the contract's w_size and W, latent_spec (with n_e when
    given), and provenance.extraction = record when given."""
    s = {"w_size": W_SIZE, "W": W_BANK, "latent_spec": {"kind": "campaign"}, "provenance": {}}
    if n_e is not None:
        s["latent_spec"]["n_e"] = n_e
    if record is not None:
        s["provenance"]["extraction"] = record
    return s


def _refused(fn, *says):
    """fn() raises ExportRefused whose message holds every string of `says`;
    returns the message."""
    try:
        fn()
    except X.ExportRefused as exc:
        msg = str(exc)
        for s in says:
            assert s in msg, (s, msg)
        return msg
    raise AssertionError("taken, but should be refused naming %s" % (says,))


def _outcomes(**over):
    """The outcomes of an extraction compared with a bank that records nothing."""
    o = {"w_size_s": EQ, "W": EQ, "electrodes_per_subset": NREC, "gaussian_window_s": NREC,
         "mfr_threshold_hz": NREC, "mfr_max_hz": NREC}
    o.update(over)
    return o


# ------------------------------------------------------------------ checks

def test_t61a_window():
    """W equal passes; differing is refused naming both values (specs/SPEC.md block 61)."""
    side = _side()
    X._w_vs_bank(W_BANK, side)
    got = X._extraction_vs_bank(_ext(), side, "x.json", W=W_BANK)
    assert got == _outcomes(), got
    assert tuple(got) == S.EXTRACTION_VS_BANK_NAMES, tuple(got)
    for other in (W_BANK + 1, W_BANK - 1, 2 * W_BANK):
        _refused(lambda: X._w_vs_bank(other, side), "W = %r" % other, "W is %r" % W_BANK)
        _refused(lambda: X._extraction_vs_bank(_ext(), side, "x.json", W=other),
                 "W = %r" % other, "W is %r" % W_BANK)
    # integers, exact: a float W in the sidecar is not the members' integer
    _refused(lambda: X._w_vs_bank(W_BANK, dict(side, W=float(W_BANK))), "W is %r" % float(W_BANK))
    _refused(lambda: X._w_vs_bank(W_BANK, {"w_size": W_SIZE}), "no W")
    print("[T61a] W %d equal: %s; W %d, %d, %d refused" % (W_BANK, got["W"], W_BANK + 1,
                                                           W_BANK - 1, 2 * W_BANK), flush=True)


def test_t61b_smoothing():
    """the smoothing equal, differing (refused), absent (accepted, "not recorded by the
    bank") (specs/SPEC.md block 61)."""
    g = 2.0 * W_SIZE
    side = _side({"gaussian_window_s": g})
    assert X._extraction_vs_bank(_ext(), side, "x.json", W=W_BANK) == \
        _outcomes(gaussian_window_s=EQ)
    # within the tolerance (rel 1e-14 < 1e-12): equal
    assert X._extraction_vs_bank(_ext(gaussian_window_s=g * (1.0 + 1e-14)), side,
                                 "x.json")["gaussian_window_s"] == EQ
    for other in (g * (1.0 + 1e-9), 3.0 * W_SIZE, 30.0 * W_SIZE):
        _refused(lambda: X._extraction_vs_bank(_ext(gaussian_window_s=other), side, "x.json"),
                 "gaussian_window_s is %r" % other, "provenance.extraction.gaussian_window_s",
                 "is %r" % g)
    # absent: no provenance, a provenance without extraction, an extraction without the key
    for s in (dict((k, v) for k, v in _side().items() if k != "provenance"), _side(),
              _side({"rate_rule": "applied"})):
        got = X._extraction_vs_bank(_ext(gaussian_window_s=30.0 * W_SIZE), s, "x.json")
        assert got["gaussian_window_s"] == NREC, (s, got)
    print("[T61b] smoothing %r: equal; 3 other values refused; absent: %r" % (g, NREC),
          flush=True)


def test_t61c_rates():
    """the rate thresholds under "applied" (equal / refused) and under "recorded, not
    applied" (never refused, outcome says so) (specs/SPEC.md block 61)."""
    rec = {"gaussian_window_s": 2.0 * W_SIZE, "mfr_threshold_hz": 0.1, "mfr_max_hz": 20.0,
           "rate_rule": "applied"}
    side = _side(rec)
    got = X._extraction_vs_bank(_ext(mfr_max_hz=20.0), side, "x.json", W=W_BANK)
    assert got == _outcomes(gaussian_window_s=EQ, mfr_threshold_hz=EQ, mfr_max_hz=EQ), got
    _refused(lambda: X._extraction_vs_bank(_ext(mfr_threshold_hz=0.5, mfr_max_hz=20.0), side,
                                           "x.json"),
             "mfr_threshold_hz is 0.5", "provenance.extraction.mfr_threshold_hz is 0.1")
    _refused(lambda: X._extraction_vs_bank(_ext(mfr_max_hz=30.0), side, "x.json"),
             "mfr_max_hz is 30.0", "provenance.extraction.mfr_max_hz is 20.0")
    # the extraction without an upper end against a bank cut with one: refused (block 63:
    # absent and null both mean no upper end)
    _refused(lambda: X._extraction_vs_bank(_ext(), side, "x.json"),
             "mfr_max_hz is None", "provenance.extraction.mfr_max_hz is 20.0")
    _refused(lambda: X._extraction_vs_bank(_ext(mfr_max_hz=None), side, "x.json"),
             "mfr_max_hz is None")
    # a real bank cut without an upper end: equal to an extraction without one, absent or null
    side_none = _side(dict(rec, mfr_max_hz=None))
    for e in (_ext(), _ext(mfr_max_hz=None)):
        assert X._extraction_vs_bank(e, side_none, "x.json")["mfr_max_hz"] == EQ
    _refused(lambda: X._extraction_vs_bank(_ext(mfr_max_hz=20.0), side_none, "x.json"),
             "mfr_max_hz is 20.0", "provenance.extraction.mfr_max_hz is None")
    # "applied" with only the lower threshold recorded: the upper one is not recorded
    side_lo = _side(dict((k, v) for k, v in rec.items() if k != "mfr_max_hz"))
    got = X._extraction_vs_bank(_ext(mfr_max_hz=99.0), side_lo, "x.json")
    assert (got["mfr_threshold_hz"], got["mfr_max_hz"]) == (EQ, NREC), got
    # a simulated bank: recorded, not applied -- never refused, whatever the values
    sim = _side(dict(rec, rate_rule="recorded, not applied"))
    for e in (_ext(), _ext(mfr_threshold_hz=0.5, mfr_max_hz=30.0), _ext(mfr_max_hz=None)):
        got = X._extraction_vs_bank(e, sim, "x.json", W=W_BANK)
        assert got == _outcomes(gaussian_window_s=EQ, mfr_threshold_hz=NAPP,
                                mfr_max_hz=NAPP), got
    # thresholds held without a rate_rule, or with another one: which rule held is unknown, refused
    for r in ({k: v for k, v in rec.items() if k != "rate_rule"}, dict(rec, rate_rule="Applied")):
        _refused(lambda: X._extraction_vs_bank(_ext(mfr_max_hz=20.0), _side(r), "x.json"),
                 "provenance.extraction.rate_rule is")
    # the smoothing is still compared on a simulated bank
    _refused(lambda: X._extraction_vs_bank(_ext(gaussian_window_s=3.0 * W_SIZE), sim, "x.json"),
             "gaussian_window_s is")
    print("[T61c] applied: equal / 4 refusals; recorded, not applied: %r" % NAPP, flush=True)


def test_t61d_block41():
    """block 41's refusals and their wording for w_size_s and electrodes_per_subset are
    kept (specs/SPEC.md blocks 41 and 61)."""
    side = _side(n_e=9)
    assert X._extraction_vs_bank(_ext(), side, "x.json")["electrodes_per_subset"] == EQ
    for key, skey, val, bank in (("electrodes_per_subset", "latent_spec.n_e", 4, 9),
                                 ("w_size_s", "w_size", 2.0 * W_SIZE, W_SIZE)):
        _refused(lambda: X._extraction_vs_bank(_ext(**{key: val}), side, "x.json"),
                 "--extraction x.json does not match the simulated bank: ",
                 "%s is %r but the simulated bank's sidecar %s is %r (the value the "
                 "networks were trained on)" % (key, val, skey, bank))
    _refused(lambda: X._extraction_vs_bank(_ext(), {"latent_spec": {"n_e": 9}}, "x.json"),
             "the simulated bank's sidecar has no w_size to compare w_size_s with")
    # every difference is named in one refusal
    msg = _refused(lambda: X._extraction_vs_bank(
        _ext(w_size_s=2.0 * W_SIZE, gaussian_window_s=3.0 * W_SIZE),
        _side({"gaussian_window_s": 2.0 * W_SIZE}), "x.json"), "w_size_s is", "gaussian_window_s is")
    assert msg.count(";") >= 1, msg
    print("[T61d] the wording of block 41 kept", flush=True)


def test_t61e_schema():
    """a manifest without the key validates; a key with an unknown name or outcome is
    refused (specs/SPEC.md block 61)."""
    from sbitool.tests import test_smoke_tool_schema as TS
    m = TS._valid_manifest()
    assert "extraction_vs_bank" not in m["provenance"]
    assert S.validate_manifest(m) == [], S.validate_manifest(m)
    for outcome in S.EXTRACTION_VS_BANK_OUTCOMES:
        mm = copy.deepcopy(m)
        mm["provenance"]["extraction_vs_bank"] = dict((k, outcome)
                                                      for k in S.EXTRACTION_VS_BANK_NAMES)
        assert S.validate_manifest(mm) == [], S.validate_manifest(mm)
    good = _outcomes()
    faults = [("an unknown name", dict(good, w_size=EQ), "unknown key provenance.extraction_vs_bank.w_size"),
              ("a missing name", dict((k, v) for k, v in good.items() if k != "mfr_max_hz"),
               "missing key provenance.extraction_vs_bank.mfr_max_hz"),
              ("an unknown outcome", dict(good, W="close"),
               "provenance.extraction_vs_bank.W must be one of"),
              ("an outcome not a string", dict(good, W=True),
               "provenance.extraction_vs_bank.W must be one of"),
              ("an outcome of another case", dict(good, W="Equal"),
               "provenance.extraction_vs_bank.W must be one of"),
              ("not an object", [EQ] * 6, "provenance.extraction_vs_bank must be an object"),
              ("null", None, "provenance.extraction_vs_bank must be an object")]
    for what, val, says in faults:
        mm = copy.deepcopy(m)
        mm["provenance"]["extraction_vs_bank"] = val
        probs = S.validate_manifest(mm)
        assert any(says in p for p in probs), (what, probs)
        assert all("extraction_vs_bank" in p for p in probs), (what, probs)
    # another unknown provenance key is still refused
    mm = copy.deepcopy(m)
    mm["provenance"]["extraction_vs_banks"] = good
    assert any("unknown key provenance.extraction_vs_banks" in p
               for p in S.validate_manifest(mm)), S.validate_manifest(mm)
    print("[T61e] %d faults refused; absent and the 3 outcomes valid" % len(faults), flush=True)


def test_t61f_export():
    """the manifest of the fixture's export holds extraction_vs_bank with the outcomes
    expected and still validates (specs/SPEC.md block 61)."""
    try:
        from sbitool.tests import test_smoke_tool_bundle as TB
    except ImportError as exc:
        raise unittest.SkipTest("block 41's export fixture cannot be imported: %s" % exc)
    from sbitool import bundle
    _CLEANUP.append(TB._cleanup)
    c = TB._ctx()
    name = TB.ENSEMBLES[0]
    P = X._pipeline()
    index, _ = P.ev_rec_data.sim_index(c["view"])
    side = index.sidecar
    w_size = float(side["w_size"])
    has_ne = isinstance(side.get("latent_spec"), dict) and "n_e" in side["latent_spec"]
    record = (side.get("provenance") or {}).get("extraction") \
        if isinstance(side.get("provenance"), dict) else None
    ext = _ext(w_size_s=w_size, gaussian_window_s=2.0 * w_size)
    if has_ne:
        ext["electrodes_per_subset"] = int(side["latent_spec"]["n_e"])
    expected = _outcomes(electrodes_per_subset=EQ if has_ne else NREC)
    if isinstance(record, dict):
        raise unittest.SkipTest("the fixture's bank records its extraction (%s): the outcomes "
                                "expected here are those of a bank that does not" % record)
    work = TB._tmpdir("bankcheck")
    ext_path = os.path.join(work, "extraction.json")
    with open(ext_path, "w") as fh:
        json.dump(ext, fh)
    out = os.path.join(work, "ext.sbibundle")
    code, text = TB._main(X.main, TB._export_argv(name, out, extraction=ext_path))
    assert code == 0 and "BUNDLE EXPORT OK: " in text, text[-2000:]
    man = bundle.read(out).manifest
    assert man["provenance"]["extraction_vs_bank"] == expected, \
        (man["provenance"]["extraction_vs_bank"], expected)
    assert S.validate_manifest(man) == [], S.validate_manifest(man)
    assert man["W"] == int(side["W"]), (man["W"], side["W"])
    # without --extraction: no extraction, no key (the fixture's bundles)
    plain = bundle.read(c["bundles"][name][0]).manifest
    assert plain["extraction"] is None and "extraction_vs_bank" not in plain["provenance"], \
        plain["provenance"]
    assert S.validate_manifest(plain) == [], S.validate_manifest(plain)
    # a bank whose provenance records another smoothing (applied rates): refused, nothing
    # written; one recording the same smoothing and rates "recorded, not applied": taken
    orig = P.ev_rec_data.sim_index

    def with_record(rec):
        def sim_index(view):
            idx, paths = orig(view)
            s = copy.deepcopy(idx.sidecar)
            s.setdefault("provenance", {})["extraction"] = rec
            idx.sidecar = s
            return idx, paths
        return sim_index

    refused_out = os.path.join(work, "refused.sbibundle")
    before = sorted(os.listdir(work))
    P.ev_rec_data.sim_index = with_record({"gaussian_window_s": 3.0 * w_size,
                                           "mfr_threshold_hz": 0.1, "mfr_max_hz": None,
                                           "rate_rule": "applied"})
    try:
        code, text = TB._main(X.main, TB._export_argv(name, refused_out, extraction=ext_path))
    finally:
        P.ev_rec_data.sim_index = orig
    assert code == X.EXIT_REFUSE and "REFUSE: " in text, text[-2000:]
    assert "gaussian_window_s is %r" % (2.0 * w_size) in text, text[-2000:]
    assert sorted(os.listdir(work)) == before, sorted(os.listdir(work))
    sim_out = os.path.join(work, "sim.sbibundle")
    P.ev_rec_data.sim_index = with_record({"gaussian_window_s": 2.0 * w_size,
                                           "mfr_threshold_hz": 7.0, "mfr_max_hz": 70.0,
                                           "rate_rule": "recorded, not applied"})
    try:
        code, text = TB._main(X.main, TB._export_argv(name, sim_out, extraction=ext_path))
    finally:
        P.ev_rec_data.sim_index = orig
    assert code == 0 and "BUNDLE EXPORT OK: " in text, text[-2000:]
    got = bundle.read(sim_out).manifest["provenance"]["extraction_vs_bank"]
    assert got == dict(expected, gaussian_window_s=EQ, mfr_threshold_hz=NAPP,
                       mfr_max_hz=NAPP), got
    print("[T61f] fixture export: %s; refused on another smoothing; simulated record: %s"
          % (json.dumps(expected), json.dumps(got)), flush=True)


CHECKS = [("test_t61a_window", test_t61a_window),
          ("test_t61b_smoothing", test_t61b_smoothing),
          ("test_t61c_rates", test_t61c_rates),
          ("test_t61d_block41", test_t61d_block41),
          ("test_t61e_schema", test_t61e_schema),
          ("test_t61f_export", test_t61f_export)]
_CLEANUP = []


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    try:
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
    finally:
        for fn in _CLEANUP[:1]:
            fn()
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
