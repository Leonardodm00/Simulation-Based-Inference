"""Spec tests for block 58 (sbitool.cache, sbitool.recordings.listing),
written from SPEC block 58 before the modules were read. Oracles: hashlib on
the canonical JSON written here; os.stat; numpy.

Run: python3 -m pytest -q tests/spec/test_spec_block58_cache.py
"""

import hashlib
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import cache as CA  # noqa: E402
from sbitool.recordings import listing as LI  # noqa: E402


def _canon_key(kind, params):
    text = json.dumps({"kind": kind, "params": params}, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_key_canonical():
    p1 = {"b": [1, 2.5, None], "a": {"y": True, "x": "s"}}
    p2 = {"a": {"x": "s", "y": True}, "b": [1, 2.5, None]}
    assert CA.key("spikes", p1) == CA.key("spikes", p2) == _canon_key("spikes", p1)
    assert CA.key("spikes", {"v": 1}) != CA.key("spikes", {"v": 1.0})
    assert CA.key("spikes", {}) != CA.key("traces", {})
    for bad in ({"v": float("nan")}, {"v": (1, 2)}, {"v": np.float64(1.0)}, {1: 2}, {"v": object()}):
        with pytest.raises(CA.CacheError):
            CA.key("spikes", bad)
    for kind in ("", "Spikes", "a-b", 3):
        with pytest.raises(CA.CacheError):
            CA.key(kind, {})


def test_save_load_roundtrip_and_misses(tmp_path):
    src = tmp_path / "rec.bin"
    src.write_bytes(b"x" * 100)
    c = CA.Cache(str(tmp_path / "store"))
    arrays = {"a": np.arange(10, dtype=np.int64), "b": np.linspace(0, 1, 7, dtype=np.float32),
              "c": np.array([True, False])}
    path = c.save("traces", {"w": 0.02}, str(src), arrays, meta={"note": "x"})
    assert os.path.basename(path) == "traces-%s.npz" % CA.key("traces", {"w": 0.02})[:16]
    man = json.load(open(path[:-4] + ".json"))
    assert set(man) == {"kind", "params", "key", "source", "sbitool_version", "created_utc", "meta"}
    st = os.stat(str(src))
    assert man["source"]["size_bytes"] == st.st_size and man["source"]["mtime_ns"] == st.st_mtime_ns
    got = c.load("traces", {"w": 0.02}, str(src))
    for k, v in arrays.items():
        assert got[k].dtype == v.dtype
        np.testing.assert_array_equal(got[k], v)
    # misses: a parameter, a kind, the version, the source's size and mtime
    assert c.load("traces", {"w": 0.03}, str(src)) is None
    assert c.load("windows", {"w": 0.02}, str(src)) is None
    import sbitool
    old = sbitool.__version__
    try:
        sbitool.__version__ = old + ".x"
        assert c.load("traces", {"w": 0.02}, str(src)) is None
    finally:
        sbitool.__version__ = old
    os.utime(str(src), ns=(st.st_atime_ns, st.st_mtime_ns + 1))
    assert c.load("traces", {"w": 0.02}, str(src)) is None
    os.utime(str(src), ns=(st.st_atime_ns, st.st_mtime_ns))
    assert c.load("traces", {"w": 0.02}, str(src)) is not None
    src.write_bytes(b"x" * 101)
    os.utime(str(src), ns=(st.st_atime_ns, st.st_mtime_ns))
    assert c.load("traces", {"w": 0.02}, str(src)) is None


def test_damaged_and_refusals(tmp_path):
    src = tmp_path / "rec.bin"
    src.write_bytes(b"abc")
    c = CA.Cache(str(tmp_path / "s"))
    p = c.save("spikes", {"k": 1}, str(src), {"x": np.arange(1000)})
    with open(p, "r+b") as f:                 # a truncated npz
        f.truncate(50)
    assert c.load("spikes", {"k": 1}, str(src)) is None
    p = c.save("spikes", {"k": 2}, str(src), {"x": np.arange(5)})
    with open(p[:-4] + ".json", "w") as f:    # a manifest that is not JSON
        f.write("{")
    assert c.load("spikes", {"k": 2}, str(src)) is None
    p = c.save("spikes", {"k": 3}, str(src), {"x": np.arange(5)})
    os.remove(p[:-4] + ".json")               # no manifest, no read
    assert c.load("spikes", {"k": 3}, str(src)) is None
    with pytest.raises(CA.CacheError):
        c.save("spikes", {"k": 4}, str(src), {"x": np.array([object()], dtype=object)})
    with pytest.raises(CA.CacheError):
        c.save("spikes", {"k": (1,)}, str(src), {"x": np.arange(3)})
    for name in ("file", "allow_pickle"):
        with pytest.raises(CA.CacheError):
            c.save("spikes", {"k": 5}, str(src), {name: np.arange(3)})
    big = np.lib.stride_tricks.as_strided(np.zeros(1, dtype=np.uint8), shape=(2 ** 30 + 1,),
                                          strides=(0,))
    with pytest.raises(CA.CacheError):
        c.save("spikes", {"k": 6}, str(src), {"x": big})


def test_clear_and_entries(tmp_path):
    src = tmp_path / "r"
    src.write_bytes(b"1")
    c = CA.Cache(str(tmp_path / "s"))
    c.save("spikes", {"a": 1}, str(src), {"x": np.arange(2)})
    c.save("spikes", {"a": 2}, str(src), {"x": np.arange(2)})
    c.save("traces", {"a": 1}, str(src), {"x": np.arange(2)})
    ents = c.entries()
    assert len(ents) == 3 and all(e["valid"] for e in ents)
    assert c.clear("traces") == 1
    assert c.clear() == 2
    assert c.entries() == []
    assert CA.default_root("/x/y", "well1") == os.path.join("/x/y", "sbitool_cache", "well1")


def test_folder_source_stat(tmp_path):
    d = tmp_path / "rec.folder"
    (d / "sub").mkdir(parents=True)
    (d / "a.mat").write_bytes(b"12345")
    (d / "sub" / "b.mat").write_bytes(b"123")
    size, mtime = LI._stat_source(str(d))
    assert size == 8
    assert mtime == max(os.stat(str(d / "a.mat")).st_mtime_ns, os.stat(str(d / "sub" / "b.mat")).st_mtime_ns)


def test_listing_spikeinterface_pattern(tmp_path):
    for n in ("b.nwb", "a.nwb", "c.txt"):
        (tmp_path / n).write_bytes(b"x")
    ents = LI.list_recordings(str(tmp_path), "spikeinterface", pattern="*.nwb", reader="nwb")
    assert [e["name"] for e in ents] == ["a", "b"]
    assert all(os.path.isabs(e["path"]) and e["options"] == {"reader": "nwb"} for e in ents)
    with pytest.raises(LI.ListingError):
        LI.list_recordings(str(tmp_path), "spikeinterface", reader="nwb")     # no pattern
    with pytest.raises(LI.ListingError):
        LI.list_recordings(str(tmp_path), "spikeinterface", pattern="*.nwb")  # no reader
    with pytest.raises(LI.ListingError):
        LI.list_recordings(str(tmp_path / "nope"), "spikeinterface", pattern="*", reader="x")
    with pytest.raises(LI.ListingError):
        LI.list_recordings(str(tmp_path), "nope")
    (tmp_path / "a.mda").write_bytes(b"x")
    with pytest.raises(LI.ListingError):                                       # two "a"
        LI.list_recordings(str(tmp_path), "spikeinterface", pattern="a.*", reader="x")


def test_listing_skips_the_store_folder(tmp_path):
    """The store's default root is <recordings folder>/sbitool_cache: with a
    glob that matches folders (a SpikeInterface recording may be a folder),
    the store's own folder must not be listed as a recording."""
    (tmp_path / "rec1").mkdir()
    (tmp_path / "rec1" / "traces.raw").write_bytes(b"x")
    src = str(tmp_path / "rec1")
    CA.Cache(CA.default_root(str(tmp_path), "rec1")).save("spikes", {"a": 1}, src,
                                                          {"x": np.arange(2)})
    names = [e["name"] for e in LI.list_recordings(str(tmp_path), "spikeinterface", pattern="*",
                                                   reader="binary_folder")]
    assert names == ["rec1"], names
