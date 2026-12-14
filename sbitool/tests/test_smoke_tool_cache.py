#!/usr/bin/env python3
"""Smoke test of block 58: folders of recordings, and saved results
(specs/SPEC.md block 58, "Test oracles", checks T58*).

A check that cannot run here raises unittest.SkipTest("<reason>"), so the
summary shows why.

Checks
    test_t58a_roundtrip      save then load: arrays equal bit for bit, dtypes kept;
                             the files and the manifest's fields
    test_t58b_misses         a changed parameter, kind, version (patched), source size
                             or mtime is a miss; a truncated npz and a manifest that is
                             not JSON are a miss; no manifest, no read
    test_t58c_refusals       an object array, a non-serialisable parameter (and NaN, a
                             tuple, a numpy scalar), a bad kind, an array above
                             MAX_ARRAY_BYTES (patched) are refused
    test_t58d_key            key: equal for dicts with keys in another order; differs
                             between the parameters 1 and 1.0; the canonical JSON's sha256
    test_t58e_entries_clear  entries with "valid"; clear by kind and all, the counts
    test_t58f_list_ptrain    the listing on a temporary ptrain folder equals what
                             recordings.read opens, entry by entry; sizes and mtimes;
                             the cache's source stat equals the listing's; a folder
                             whose name holds a dot keeps it, as recordings.read names it
    test_t58g_list_si        the spikeinterface adapter with a pattern (files listed,
                             options kept; a sorting saved by the library opens)
    test_t58h_list_refusals  duplicate names (two files of one stem); missing folder;
                             unknown adapter; missing pattern; missing reader; dotted
                             folders keep their whole base names
    test_t58i_store_not_listed  the store's folder (cache.STORE_DIR) beside two
                             recordings is not listed: a glob *, and ptrain (block 75)
    test_t82h_project_root   block 82: default_root with a project gives
                             <project>/processed/<label>/<name>, a save / load
                             round-trips there; without a project the old path;
                             canonical_json is key's canonical form

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor \
        python3 sbitool/tests/test_smoke_tool_cache.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO.

Pure ASCII, LF only.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

SEED = 20261130  # every random number of this file derives from it
_TMP = []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)


import numpy as np


def _need_extractor():
    from sbitool import _sources
    for var in _sources.EXTRACTOR_ENV:
        v = os.environ.get(var)
        if v and os.path.isdir(v):
            return
    raise unittest.SkipTest("the Sbi-extractor's checkout is not named: set SBIX_DIR (or "
                            "SBIX_CLONE in the tests)")


def _need_si():
    try:
        import spikeinterface  # noqa: F401
    except ImportError as exc:
        raise unittest.SkipTest("spikeinterface not installed (%s)" % exc)


def _refused(exc_type, fn, *words):
    try:
        fn()
    except exc_type as exc:
        msg = str(exc)
        for w in words:
            assert w in msg, "the refusal does not name %r: %s" % (w, msg)
        return msg
    raise AssertionError("not refused (expected %s naming %s)" % (exc_type.__name__, words))


def _source_file(tag, nbytes=100):
    d = _tmpdir(tag)
    p = os.path.join(d, "rec.bin")
    with open(p, "wb") as f:
        f.write(b"\x01" * nbytes)
    return d, p


def _arrays(rng):
    # several dtypes and shapes, including 0-d, empty and non-contiguous origins
    return {"spikes": np.sort(rng.integers(0, 10 ** 9, size=37)).astype(np.int64),
            "rates": rng.standard_normal((4, 5)),                       # float64
            "f32": rng.standard_normal(7).astype(np.float32),
            "mask": rng.random(9) > 0.5,
            "u8": rng.integers(0, 256, size=(2, 3, 2)).astype(np.uint8),
            "empty": np.zeros((0, 2), dtype=np.int64),
            "scalar": np.array(np.pi),
            "strings": np.array(["a", "bc"]),
            "special": np.array([np.nan, np.inf, -0.0, 5e-324])}


def _bitwise_equal(a, b):
    return (a.dtype == b.dtype and a.shape == b.shape
            and np.ascontiguousarray(a).tobytes() == np.ascontiguousarray(b).tobytes())


PARAMS = {"detect_threshold": 5.0, "exclude_sweep_ms": 0.1, "peak_sign": "neg",
          "channels": [1, 2, 3], "nested": {"b": None, "a": True}}


def test_t58a_roundtrip():
    from sbitool import cache
    rng = np.random.default_rng(SEED)
    d, src = _source_file("t58a")
    root = cache.default_root(d, "rec")
    assert root == os.path.join(d, "sbitool_cache", "rec"), root
    c = cache.Cache(root)
    assert not os.path.exists(root), "the root is created before the first save"
    assert c.load("spikes", PARAMS, src) is None, "an empty store is not a miss"
    arrs = _arrays(rng)
    p = c.save("spikes", PARAMS, src, arrs, meta={"note": "t58a"})
    k = cache.key("spikes", PARAMS)
    assert p == os.path.join(root, "spikes-%s.npz" % k[:16]), p
    assert os.path.isfile(p) and os.path.isfile(p[:-4] + ".json")
    assert sorted(os.listdir(root)) == sorted(["spikes-%s.npz" % k[:16],
                                               "spikes-%s.json" % k[:16]]), os.listdir(root)
    got = c.load("spikes", PARAMS, src)
    assert got is not None, "save then load is a miss"
    assert sorted(got) == sorted(arrs), (sorted(got), sorted(arrs))
    for n in arrs:
        assert _bitwise_equal(arrs[n], got[n]), "%s: %r (%s) != %r (%s)" % (
            n, arrs[n], arrs[n].dtype, got[n], got[n].dtype)
    with open(p[:-4] + ".json") as f:
        man = json.load(f)
    import sbitool
    st = os.stat(src)
    assert set(man) == {"kind", "params", "key", "source", "sbitool_version", "created_utc",
                        "meta"}, sorted(man)
    assert man["kind"] == "spikes" and man["params"] == PARAMS and man["key"] == k
    assert man["source"] == {"path": os.path.abspath(src), "size_bytes": st.st_size,
                             "mtime_ns": st.st_mtime_ns}, man["source"]
    assert man["sbitool_version"] == sbitool.__version__
    assert man["meta"] == {"note": "t58a"}
    # an npz written without pickles: numpy.load(allow_pickle=False) reads every member
    with np.load(p, allow_pickle=False) as z:
        assert sorted(z.files) == sorted(arrs)
    # a second save of the same key overwrites, still loads
    arrs2 = {"x": np.arange(3, dtype=np.int16)}
    c.save("spikes", PARAMS, src, arrs2)
    got2 = c.load("spikes", PARAMS, src)
    assert sorted(got2) == ["x"] and _bitwise_equal(got2["x"], arrs2["x"]), got2
    # no temporary file left behind
    assert len(os.listdir(root)) == 2, os.listdir(root)
    # a folder source: stat over its files
    fold = os.path.join(d, "folderrec")
    os.makedirs(os.path.join(fold, "sub"))
    for i, rel in enumerate(["a.dat", os.path.join("sub", "b.dat")]):
        with open(os.path.join(fold, rel), "wb") as f:
            f.write(b"x" * (10 + i))
    c.save("windows", {"w": 1}, fold, {"y": np.ones(2)})
    assert c.load("windows", {"w": 1}, fold) is not None, "a folder source is a miss"
    with open(c.save("windows", {"w": 1}, fold, {"y": np.ones(2)})[:-4] + ".json") as f:
        s = json.load(f)["source"]
    assert s["size_bytes"] == 21, s


def test_t58b_misses():
    from sbitool import cache
    import sbitool
    rng = np.random.default_rng(SEED + 1)
    d, src = _source_file("t58b")
    c = cache.Cache(os.path.join(d, "store"))
    arrs = _arrays(rng)
    p = c.save("statistics", PARAMS, src, arrs)
    assert c.load("statistics", PARAMS, src) is not None, "the baseline is a miss"
    # a changed parameter (one value, one added key) and a changed kind
    q = dict(PARAMS, detect_threshold=5.5)
    assert c.load("statistics", q, src) is None, "a changed parameter is a hit"
    assert c.load("statistics", dict(PARAMS, extra=0), src) is None, "an added key is a hit"
    assert c.load("traces", PARAMS, src) is None, "a changed kind is a hit"
    # a changed version (patched)
    old = sbitool.__version__
    try:
        sbitool.__version__ = old + ".dev1"
        assert c.load("statistics", PARAMS, src) is None, "a changed version is a hit"
    finally:
        sbitool.__version__ = old
    assert c.load("statistics", PARAMS, src) is not None, "the version restored is a miss"
    # a changed mtime (same size) and a changed size (mtime restored)
    st = os.stat(src)
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns + 1))
    assert c.load("statistics", PARAMS, src) is None, "a changed mtime (+1 ns) is a hit"
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert c.load("statistics", PARAMS, src) is not None, "the mtime restored is a miss"
    with open(src, "ab") as f:
        f.write(b"\x00")
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert os.stat(src).st_mtime_ns == st.st_mtime_ns
    assert c.load("statistics", PARAMS, src) is None, "a changed size is a hit"
    with open(src, "r+b") as f:
        f.truncate(st.st_size)
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert c.load("statistics", PARAMS, src) is not None, "the size restored is a miss"
    # a source that is gone: a miss, not an error
    assert c.load("statistics", PARAMS, os.path.join(d, "absent.bin")) is None
    # a truncated npz is a miss
    with open(p, "rb") as f:
        blob = f.read()
    with open(p, "wb") as f:
        f.write(blob[:len(blob) // 2])
    assert c.load("statistics", PARAMS, src) is None, "a truncated npz is a hit"
    with open(p, "wb") as f:
        f.write(blob)
    assert c.load("statistics", PARAMS, src) is not None, "the npz restored is a miss"
    # a manifest that is not JSON is a miss; so is one that is JSON but not an object
    man = p[:-4] + ".json"
    with open(man, "rb") as f:
        mtext = f.read()
    for bad in (mtext[:len(mtext) // 2], b"[1, 2]", b"\xff\xfe"):
        with open(man, "wb") as f:
            f.write(bad)
        assert c.load("statistics", PARAMS, src) is None, "a damaged manifest %r is a hit" % bad
    with open(man, "wb") as f:
        f.write(mtext)
    assert c.load("statistics", PARAMS, src) is not None, "the manifest restored is a miss"
    # a manifest with another full key (a 16-hex prefix shared) is a miss
    m = json.loads(mtext.decode("ascii"))
    m["key"] = m["key"][:16] + "0" * 48
    with open(man, "w") as f:
        json.dump(m, f)
    assert c.load("statistics", PARAMS, src) is None, "a different full key is a hit"
    # no manifest, no read: the npz alone is never read
    os.remove(man)
    assert os.path.isfile(p)
    assert c.load("statistics", PARAMS, src) is None, "an npz without manifest is read"


def test_t58c_refusals():
    from sbitool import cache
    d, src = _source_file("t58c")
    c = cache.Cache(os.path.join(d, "store"))
    ok = {"a": np.zeros(3)}
    _refused(cache.CacheError, lambda: c.save("spikes", {}, src, {"o": np.array([1, "a"],
                                                                                 dtype=object)}),
             "object")
    _refused(cache.CacheError, lambda: c.save(
        "spikes", {}, src, {"s": np.zeros(2, dtype=[("x", "f8"), ("y", "O")])}), "object")
    assert not os.path.exists(os.path.join(d, "store")), "a refused save wrote something"
    for bad in ({"f": object()}, {"s": {1, 2}}, {"t": (1, 2)}, {"n": float("nan")},
                {"i": float("inf")}, {"np": np.float64(1.0)}, {"np": np.int64(1)},
                {1: "int key"}, {"arr": np.zeros(2)}):
        _refused(cache.CacheError, lambda: cache.key("spikes", bad))
        _refused(cache.CacheError, lambda: c.save("spikes", bad, src, ok))
        _refused(cache.CacheError, lambda: c.load("spikes", bad, src))
    for bad_kind in ("", "Spikes", "spi-kes", "a b", None, 3, "spikes/x"):
        _refused(cache.CacheError, lambda: cache.key(bad_kind, {}), "kind")
    _refused(cache.CacheError, lambda: c.clear("Bad-Kind"), "kind")
    _refused(cache.CacheError, lambda: c.save("spikes", {}, src, {"x": [1, 2]}), "ndarray")
    _refused(cache.CacheError, lambda: c.save("spikes", {}, src, {}))
    _refused(cache.CacheError, lambda: c.save("spikes", {}, src, {"file": np.zeros(1)}), "file")
    _refused(cache.CacheError, lambda: c.save("spikes", {}, src, ok, meta={"x": object()}))
    _refused(cache.CacheError, lambda: c.save("spikes", {}, os.path.join(d, "nope"), ok),
             "source")
    # the size limit (patched down: a real 1 GiB array is not allocated here)
    old = cache.MAX_ARRAY_BYTES
    try:
        cache.MAX_ARRAY_BYTES = 80
        c.save("spikes", {}, src, {"x": np.zeros(10)})             # 80 bytes: at the limit
        _refused(cache.CacheError, lambda: c.save("spikes", {}, src, {"x": np.zeros(11)}),
                 "MAX_ARRAY_BYTES")
    finally:
        cache.MAX_ARRAY_BYTES = old
    assert old == 2 ** 30


def test_t58d_key():
    from sbitool import cache
    a = {"b": 2, "a": {"y": [1, 2], "x": None}}
    b = {"a": {"x": None, "y": [1, 2]}, "b": 2}
    assert list(a) != list(b)
    assert cache.key("windows", a) == cache.key("windows", b), "key depends on key order"
    k1, k10 = cache.key("windows", {"w": 1}), cache.key("windows", {"w": 1.0})
    assert k1 != k10, "the parameters 1 and 1.0 give one key"
    assert cache.key("windows", {"w": True}) != k1, "True and 1 give one key"
    assert cache.key("traces", a) != cache.key("windows", a), "the kind is not in the key"
    # the canonical JSON, recomputed here from the definition
    text = '{"kind":"windows","params":{"a":{"x":null,"y":[1,2]},"b":2}}'
    assert cache.key("windows", a) == hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert len(k1) == 64 and all(ch in "0123456789abcdef" for ch in k1)
    assert "1.0" in (cache.key.__doc__ or ""), "the docstring does not state 1 vs 1.0"
    # a non-ASCII string is accepted (ensure_ascii escapes it deterministically)
    mu = "\u00b5V"
    text = '{"kind":"windows","params":{"s":"\\u00b5V"}}'
    assert cache.key("windows", {"s": mu}) == hashlib.sha256(text.encode("ascii")).hexdigest()


def test_t58e_entries_clear():
    from sbitool import cache
    d, src = _source_file("t58e")
    c = cache.Cache(os.path.join(d, "store"))
    assert c.entries() == [] and c.clear() == 0, "an absent root"
    paths = {}
    for kind, prm in (("spikes", {"t": 1}), ("spikes", {"t": 2}), ("statistics", {"t": 1}),
                      ("traces", {"t": 1})):
        paths[(kind, prm["t"])] = c.save(kind, prm, src, {"x": np.arange(4)})
    os.remove(paths[("traces", 1)])                          # a manifest without its npz
    with open(os.path.join(c.root, "notes.json"), "w") as f:   # not a result's name
        f.write("{}")
    es = c.entries()
    assert len(es) == 4, es
    by = {(e["kind"], e["params"]["t"]): e for e in es}
    assert by[("traces", 1)]["valid"] is False
    assert all(by[k]["valid"] is True for k in by if k != ("traces", 1)), es
    for e in es:
        assert e["key"] == cache.key(e["kind"], e["params"]), e
    assert c.load("traces", {"t": 1}, src) is None, "an invalid entry loads"
    assert c.clear("statistics") == 1
    assert c.load("statistics", {"t": 1}, src) is None
    assert c.load("spikes", {"t": 1}, src) is not None, "clear(kind) removed another kind"
    assert c.clear("windows") == 0
    assert c.clear() == 3, "clear() counts spikes x2 and the manifest-only traces"
    assert c.entries() == [] and sorted(os.listdir(c.root)) == ["notes.json"], os.listdir(c.root)


# the ptrain fixture (as block 43's suite writes it): 2 x 2 grid, index_base 1
GW, BASE, FS, NSAMP = 2, 1, 10000.0, 2000


def _write_raster(folder, trains, n=NSAMP, varname="ptrain"):
    import scipy.io as sio
    os.makedirs(folder, exist_ok=True)
    for e, t in trains.items():
        r = np.zeros((n, 1), dtype=np.uint8)
        r[t, 0] = 1
        sio.savemat(os.path.join(folder, "ptrain_%d.mat" % e), {varname: r}, format="5",
                    do_compression=True)


def test_t58f_list_ptrain():
    _need_extractor()
    from sbitool import cache, recordings
    from sbitool.recordings import listing
    rng = np.random.default_rng(SEED + 5)
    top = _tmpdir("t58f")
    trains = {}
    for name in ("well_B2", "well_A1", "well_C3"):
        tr = {e: np.sort(rng.choice(NSAMP, size=int(rng.integers(1, 9)),
                                    replace=False)).astype(np.int64)
              for e in range(BASE, BASE + GW * GW)}
        trains[name] = tr
        _write_raster(os.path.join(top, name), tr)
    # a README in one recording: not a ptrain file, but a file of the folder
    with open(os.path.join(top, "well_A1", "README.txt"), "w") as f:
        f.write("notes\n")
    # not recordings: a folder without ptrain files, a folder of other names, a loose file
    os.makedirs(os.path.join(top, "empty"))
    os.makedirs(os.path.join(top, "other"))
    with open(os.path.join(top, "other", "data_1.mat"), "wb") as f:
        f.write(b"x")
    with open(os.path.join(top, "ptrain_9.mat"), "wb") as f:
        f.write(b"x")
    opts = {"fs_raw_hz": FS, "grid_width": GW, "index_base": BASE}
    es = listing.list_recordings(top, "ptrain", **opts)
    assert [e["name"] for e in es] == ["well_A1", "well_B2", "well_C3"], es
    for e in es:
        assert set(e) == {"name", "path", "adapter", "size_bytes", "mtime_ns", "options"}, e
        assert e["path"] == os.path.join(os.path.abspath(top), e["name"]) and e["adapter"] == "ptrain"
        assert e["options"] == opts and e["options"] is not opts
        rec = recordings.read(e["path"], e["adapter"], **e["options"])
        assert rec.name == e["name"], (rec.name, e["name"])
        tr = trains[e["name"]]
        assert sorted(rec.spikes) == sorted(tr), (sorted(rec.spikes), sorted(tr))
        for k in tr:
            assert np.array_equal(rec.spikes[k], tr[k]), (e["name"], k)
        files = [os.path.join(e["path"], f) for f in os.listdir(e["path"])]
        assert e["size_bytes"] == sum(os.stat(f).st_size for f in files), e
        assert e["mtime_ns"] == max(os.stat(f).st_mtime_ns for f in files), e
        # the cache identifies the recording exactly as the listing does
        c = cache.Cache(cache.default_root(top, e["name"]))
        c.save("spikes", {"ok": 1}, e["path"], {"x": np.arange(2)})
        with open(c.save("spikes", {"ok": 1}, e["path"], {"x": np.arange(2)})[:-4] + ".json") as f:
            s = json.load(f)["source"]
        assert (s["size_bytes"], s["mtime_ns"]) == (e["size_bytes"], e["mtime_ns"]), (s, e)
    # a ptrain folder whose name holds a dot: listed under the name recordings.read gives
    dotted = _tmpdir("t58f_dot")
    _write_raster(os.path.join(dotted, "well.A1.v2"), trains["well_A1"])
    es_d = listing.list_recordings(dotted, "ptrain", **opts)
    rec_d = recordings.read(es_d[0]["path"], "ptrain", **es_d[0]["options"])
    assert [e["name"] for e in es_d] == ["well.A1.v2"] == [rec_d.name], (es_d, rec_d.name)
    # the cache's own folder inside the recordings' folder is not listed
    assert [e["name"] for e in listing.list_recordings(top, "ptrain", **opts)] == \
        ["well_A1", "well_B2", "well_C3"]
    # every sub-folder the listing leaves out is one recordings.read refuses
    for sub in ("empty", "other"):
        try:
            recordings.read(os.path.join(top, sub), "ptrain", **opts)
        except recordings.RecordingError:
            pass
        else:
            raise AssertionError("%s is readable but not listed" % sub)
    # another name pattern: the extractor's rule, with its capture group
    alt = _tmpdir("t58f_alt")
    import scipy.io as sio
    os.makedirs(os.path.join(alt, "rec1"))
    for e_ in range(BASE, BASE + GW * GW):
        r = np.zeros((NSAMP, 1), dtype=np.uint8)
        r[e_, 0] = 1
        sio.savemat(os.path.join(alt, "rec1", "well_A1_%d.mat" % e_), {"ptrain": r}, format="5")
    assert listing.list_recordings(alt, "ptrain", **opts) == [], "the default pattern lists it"
    pat = r"^well_A1_(\d+)\.mat$"
    es = listing.list_recordings(alt, "ptrain", ptrain_name_pattern=pat, **opts)
    assert [e["name"] for e in es] == ["rec1"], es
    rec = recordings.read(es[0]["path"], "ptrain", **es[0]["options"])
    assert sorted(rec.spikes) == list(range(BASE, BASE + GW * GW))
    _refused(listing.ListingError,
             lambda: listing.list_recordings(alt, "ptrain", ptrain_name_pattern=r"^x\.mat$"),
             "pattern")


def test_t58g_list_si():
    from sbitool.recordings import listing
    top = _tmpdir("t58g")
    for n, size in (("b_rec.npz", 30), ("a_rec.npz", 20), ("c_rec.nwb", 5), ("notes.txt", 1)):
        with open(os.path.join(top, n), "wb") as f:
            f.write(b"z" * size)
    es = listing.list_recordings(top, "spikeinterface", "*.npz", reader="read_npz_sorting",
                                 n_samples=1000)
    assert [e["name"] for e in es] == ["a_rec", "b_rec"], es
    for e in es:
        st = os.stat(e["path"])
        assert (e["size_bytes"], e["mtime_ns"]) == (st.st_size, st.st_mtime_ns), e
        assert e["adapter"] == "spikeinterface"
        assert e["options"] == {"reader": "read_npz_sorting", "n_samples": 1000}, e
    assert [e["name"] for e in listing.list_recordings(top, "spikeinterface", "*.nwb",
                                                       reader="read_nwb")] == ["c_rec"]
    assert listing.list_recordings(top, "spikeinterface", "*.h5", reader="read_x") == []
    # a sorting saved by the library opens from its entry
    _need_si()
    import spikeinterface.core as sc
    from sbitool import recordings
    lib = _tmpdir("t58g_lib")
    trains = {1: np.array([10, 200, 900]), 2: np.array([5, 6, 700])}
    sorting = sc.NumpySorting.from_unit_dict([trains], sampling_frequency=FS)
    sc.NpzSortingExtractor.write_sorting(sorting, os.path.join(lib, "well_X.npz"))
    es = listing.list_recordings(lib, "spikeinterface", "*.npz", reader="npz", n_samples=1000)
    assert [e["name"] for e in es] == ["well_X"], es
    rec = recordings.read(es[0]["path"], es[0]["adapter"], **es[0]["options"])
    assert sorted(rec.spikes) == [1, 2], rec.spikes
    for u in trains:
        assert np.array_equal(rec.spikes[u], trains[u]), (u, rec.spikes[u])


def test_t58h_list_refusals():
    from sbitool.recordings import listing
    assert issubclass(listing.ListingError, ValueError)
    top = _tmpdir("t58h")
    for n in ("rec.npz", "rec.nwb"):
        with open(os.path.join(top, n), "wb") as f:
            f.write(b"x")
    _refused(listing.ListingError,
             lambda: listing.list_recordings(top, "spikeinterface", "rec.*", reader="r"),
             "rec")
    _refused(listing.ListingError,
             lambda: listing.list_recordings(os.path.join(top, "absent"), "spikeinterface",
                                             "*.npz", reader="r"), "absent")
    _refused(listing.ListingError, lambda: listing.list_recordings(top, "neo"), "neo")
    _refused(listing.ListingError,
             lambda: listing.list_recordings(top, "spikeinterface", reader="r"), "pattern")
    _refused(listing.ListingError,
             lambda: listing.list_recordings(top, "spikeinterface", "*.npz"), "reader")
    _refused(listing.ListingError, lambda: listing.list_recordings(top, "ptrain", "*.mat"),
             "pattern")
    # duplicate names: two files of one stem matched by one glob
    dup = _tmpdir("t58h_dup")
    for n in ("a.npz", "a.other"):
        with open(os.path.join(dup, n), "wb") as f:
            f.write(b"x")
    _refused(listing.ListingError,
             lambda: listing.list_recordings(dup, "spikeinterface", "a.*", reader="npz"), "'a'")
    # folders holding a dot are named by their whole base name: no clash
    _need_extractor()
    for sub in ("well.1", "well.2"):
        _write_raster(os.path.join(top, sub), {1: np.array([3])})
    es = listing.list_recordings(top, "ptrain", fs_raw_hz=FS, grid_width=GW, index_base=BASE)
    assert [e["name"] for e in es] == ["well.1", "well.2"], es


def test_t58i_store_not_listed():
    """Block 75, F2: the store's folder (cache.STORE_DIR, where default_root
    puts a recording's results) is never listed, for both adapters."""
    from sbitool import cache
    from sbitool.recordings import listing
    assert cache.STORE_DIR == "sbitool_cache"
    top = _tmpdir("t58i")
    assert cache.default_root(top, "rec_a") == os.path.join(top, cache.STORE_DIR, "rec_a")
    # two recordings: a folder (as SpikeInterface saves one) and a file
    os.makedirs(os.path.join(top, "rec_a"))
    with open(os.path.join(top, "rec_a", "traces.raw"), "wb") as f:
        f.write(b"x" * 8)
    with open(os.path.join(top, "rec_b.npz"), "wb") as f:
        f.write(b"z" * 4)
    # the store beside them, with one saved result
    src = os.path.join(top, "rec_a")
    cache.Cache(cache.default_root(top, "rec_a")).save("spikes", {"a": 1}, src,
                                                       {"x": np.arange(2)})
    assert os.path.isdir(os.path.join(top, cache.STORE_DIR))
    es = listing.list_recordings(top, "spikeinterface", "*", reader="binary_folder")
    assert [e["name"] for e in es] == ["rec_a", "rec_b"], es
    # the pattern naming the store itself lists nothing
    assert listing.list_recordings(top, "spikeinterface", "sbitool_*", reader="r") == []
    # ptrain: a store holding a name the default pattern matches is still not listed
    _need_extractor()
    pt = _tmpdir("t58i_pt")
    for name in ("well_1", "well_2"):
        _write_raster(os.path.join(pt, name), {BASE: np.array([3])})
    store = os.path.join(pt, cache.STORE_DIR)
    os.makedirs(store)
    with open(os.path.join(store, "ptrain_%d.mat" % BASE), "wb") as f:
        f.write(b"x")
    es = listing.list_recordings(pt, "ptrain", fs_raw_hz=FS, grid_width=GW, index_base=BASE)
    assert [e["name"] for e in es] == ["well_1", "well_2"], es
    print("[T58i] a folder recording, a file recording and the store beside them: the glob * "
          "lists %s; ptrain with a ptrain-named file in the store lists %s"
          % (["rec_a", "rec_b"], [e["name"] for e in es]))


class _PathForProject:
    """Duck-typed stand-in of block 80's Project: only path_for(folder, *parts,
    parents=False) as block 80's SPEC entry states it."""

    def __init__(self, folder):
        self.folder = folder

    def path_for(self, folder, *parts, parents=False):
        for p in parts:
            assert p and p not in (".", "..") and "/" not in p, p
        out = os.path.join(self.folder, folder, *parts)
        if parents:
            os.makedirs(os.path.dirname(out), exist_ok=True)
        return out


def test_t82h_project_root():
    """Block 82's amendment: default_root with a project gives
    <project>/processed/<label>/<name> (a save / load round-trips there);
    without a project the old path, unchanged; canonical_json is key's form."""
    from sbitool import cache
    d, src = _source_file("t82h")
    prj = _PathForProject(os.path.join(d, "prj"))
    root = cache.default_root(d, "rec", project=prj, label="batch1")
    assert root == os.path.join(d, "prj", "processed", "batch1", "rec"), root
    c = cache.Cache(root)
    arrs = {"x": np.arange(5, dtype=np.int32)}
    c.save("spikes", {"t": 1}, src, arrs)
    got = c.load("spikes", {"t": 1}, src)
    assert got is not None and _bitwise_equal(got["x"], arrs["x"]), got
    assert not os.path.exists(os.path.join(d, cache.STORE_DIR)), "wrote beside the recordings"
    assert cache.default_root(d, "rec") == os.path.join(d, "sbitool_cache", "rec")
    assert cache.default_root(d, "rec", None, None) == os.path.join(d, "sbitool_cache", "rec")
    _refused(cache.CacheError, lambda: cache.default_root(d, "rec", project=prj), "label")
    _refused(cache.CacheError, lambda: cache.default_root(d, "rec", label="batch1"), "project")
    text = cache.canonical_json({"b": 1, "a": [1.0, None]}, "x")
    assert text == '{"a":[1.0,null],"b":1}', text
    assert cache.key("k", {"w": 1}) == hashlib.sha256(
        cache.canonical_json({"kind": "k", "params": {"w": 1}}, "p").encode()).hexdigest()
    _refused(cache.CacheError, lambda: cache.canonical_json({"n": float("nan")}, "where"),
             "where")


CHECKS = [("test_t58a_roundtrip", test_t58a_roundtrip),
          ("test_t58b_misses", test_t58b_misses),
          ("test_t58c_refusals", test_t58c_refusals),
          ("test_t58d_key", test_t58d_key),
          ("test_t58e_entries_clear", test_t58e_entries_clear),
          ("test_t58f_list_ptrain", test_t58f_list_ptrain),
          ("test_t58g_list_si", test_t58g_list_si),
          ("test_t58h_list_refusals", test_t58h_list_refusals),
          ("test_t58i_store_not_listed", test_t58i_store_not_listed),
          ("test_t82h_project_root", test_t82h_project_root)]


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
        _cleanup()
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
