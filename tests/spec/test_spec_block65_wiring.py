"""Spec tests for block 65 (the bundle's preprocessing reaches the reader),
written from its SPEC entry. Oracle: si.read with the bundle's detection and
preprocessing on the same file (block 59's adapter called directly).

Run: SBIX_CLONE=<sbix> python3 -m pytest -q tests/spec/test_spec_block65_wiring.py
"""

import copy
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _tool_util as U  # noqa: E402
import test_spec_block59_60_signal as S59  # noqa: E402

DET = S59.DET
STEPS = [S59.BP, {"name": "common_reference", "params": {"operator": "average", "by": "probe_row"}}]


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    rec, _x, planted, _sd = S59._make(11, n_ch=8, secs=3.0, drift=True, peaks_per_ch=12)
    d = str(tmp_path_factory.mktemp("w65") / "rawrec")
    rec.save(folder=d, n_jobs=1, progress_bar=False)
    return d, planted


def _manifest(pre):
    ext = U.extraction(electrodes_per_subset=4, n_subsets=1, mfr_threshold_hz=0.0,
                       w_size_s=0.01, gaussian_window_s=0.02, grid_width=4, index_base=0,
                       pitch_um=100.0, fs_raw_hz=S59.FS, detection=dict(DET))
    if pre is not None:
        ext["preprocessing"] = copy.deepcopy(pre)
    return U.manifest_for(ext, W=50)


def test_from_file_applies_the_bundles_steps(raw):
    from sbitool import windows as WIN
    from sbitool.recordings import si
    path, planted = raw
    with_steps = WIN.from_file(_manifest(STEPS), path, "spikeinterface", {"reader": "binaryfolder"})
    ref = si.read(path, reader="binaryfolder", detection=dict(DET), preprocessing=STEPS)
    assert with_steps["preprocessing_applied"] == STEPS
    assert with_steps["meta"]["preprocessing_applied"] == STEPS
    for e in ref.spikes:
        np.testing.assert_array_equal(with_steps["recording"].spikes[e], ref.spikes[e])
    without = WIN.from_file(_manifest(None), path, "spikeinterface", {"reader": "binaryfolder"})
    ref0 = si.read(path, reader="binaryfolder", detection=dict(DET))
    assert without["preprocessing_applied"] is None
    for e in ref0.spikes:
        np.testing.assert_array_equal(without["recording"].spikes[e], ref0.spikes[e])
    found = sum(int(np.any(np.abs(with_steps["recording"].spikes[c] - p) <= 2))
                for c in planted for p in planted[c])
    assert found == sum(len(v) for v in planted.values())
    with pytest.raises(WIN.WindowsError):
        WIN.from_file(_manifest(STEPS), path, "spikeinterface",
                      {"reader": "binaryfolder", "preprocessing": []})


def test_commands_refuse_the_users_option(raw, tmp_path):
    path, _ = raw
    b = U.mini_bundle(str(tmp_path / "m.sbibundle"), _manifest(STEPS)["extraction"], W=50)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in (["windows", "--out", str(tmp_path / "w.npz")], ["infer", "--out", str(tmp_path / "o")]):
        r = subprocess.run([sys.executable, "-m", "sbitool"] + cmd[:1] +
                           ["--bundle", b, "--recording", path, "--adapter", "spikeinterface",
                            "--option", "reader=binaryfolder", "--option", "preprocessing=[]"] + cmd[1:],
                           cwd=U.REPO, env=env, capture_output=True, text=True, timeout=300)
        assert r.returncode == 2, (cmd[0], r.returncode, r.stdout[-400:], r.stderr[-400:])
