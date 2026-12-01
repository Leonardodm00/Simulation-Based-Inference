"""Spec tests for block 51 (the front end's codec, api.decode) and block 72
(draw.js, through the package's own browser gallery), written from their
SPEC entries. The codec's oracle is numpy: arrays encoded by block 50's
server.encode are decoded by api.js in node, and the values compared with
the arrays themselves (bit for bit for float32 and float64, exact for the
integers, a refusal beyond 2^53).

Run: python3 -m pytest -q tests/spec/test_spec_block51_72_web.py
"""

import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import server as SV  # noqa: E402

NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_api_decode_against_server_encode(tmp_path):
    rng = np.random.default_rng(1)
    f32 = rng.normal(size=(10, 13)).astype(np.float32)
    f32[0, 0] = np.nan
    f64 = rng.normal(size=200) * 1e300
    i64 = (np.arange(100, dtype=np.int64) - 50) * (2 ** 40)
    big = np.full(100, 2 ** 53 + 2, dtype=np.int64)
    edge = np.full(100, 2 ** 53, dtype=np.int64)
    b = rng.random(100) > 0.5
    arrays = {"f32": f32, "f64": f64, "i64": i64, "big": big, "edge": edge, "bool": b}
    cases = {k: {"enc": SV.encode(a)} for k, a in arrays.items()}
    p = tmp_path / "cases.json"
    p.write_text(json.dumps(cases))
    r = subprocess.run([NODE, os.path.join(ROOT, "tests", "spec", "web", "codec_check.mjs"), str(p),
                        os.path.join(ROOT, "sbitool", "web", "api.js")],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["f32"]["ctor"] == "Float32Array" and out["f32"]["shape"] == [10, 13]
    got = np.array([np.nan if x == "NaN" else x for x in out["f32"]["values"]], dtype=np.float32)
    np.testing.assert_array_equal(got.reshape(10, 13), f32)
    assert out["f64"]["ctor"] == "Float64Array"
    np.testing.assert_array_equal(np.array(out["f64"]["values"]), f64)
    assert out["i64"]["ctor"] == "Float64Array"
    assert [int(x) for x in out["i64"]["values"]] == i64.tolist()
    assert out["big"]["ok"] is False
    assert out["edge"]["ok"] is True and int(out["edge"]["values"][0]) == 2 ** 53
    assert out["bool"]["ctor"] == "Uint8Array"
    assert [bool(x) for x in out["bool"]["values"]] == b.tolist()


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_draw_raster_dots_and_ticks():
    r = subprocess.run([NODE, os.path.join(ROOT, "tests", "spec", "web", "draw_check.mjs"),
                        os.path.join(ROOT, "sbitool", "web", "draw.js"),
                        os.path.join(ROOT, "sbitool", "web", "shared", "palettes.json")],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    # spikes with v0 <= t < v1 = [0.5, 2.0): electrode 0 -> 0.5, 1.0, 1.99; electrode 1 -> 1.5
    assert o["dots"] == 4 and o["n_dot_rects"] == 4
    np.testing.assert_allclose(sorted(o["dot_x"]), sorted(o["expected_x"]), rtol=0, atol=1e-9)
    # the first electrode of the list at the bottom (block 72's settled orientation)
    ys = dict((e, y) for e, y in o["rows"])
    assert ys[0] > ys[1] > ys[2]
    # round steps 1, 2, 5 x 10^k, at most n intervals
    assert o["ticks"][0] == [0, 0.2, 0.4, 0.6, 0.8, 1]
    assert o["ticks"][1] == [0, 2, 4, 6]
    assert o["ticks"][2] == [0.2, 0.4, 0.6, 0.8]
