"""The random chunks SpikeInterface's get_noise_levels reads for each illustrative raw recording of the data inspector.

spikeinterface 0.106 core/time_series_tools.py get_random_sample_slices (method "full_random", 20 chunks,
chunk_duration "500ms" -> chunk_size = int(0.5 * fs), core/job_tools.py chunk_duration_to_chunk_size):
rng = numpy.random.default_rng(seed); starts = rng.integers(low=0, high=n_samples - chunk_size, size=20,
endpoint=True), sorted. sbitool/recordings/si.py passes seed NOISE_SEED = 0. numpy's generator is not ported to the
page: this table is baked into it (gen_inspect.py) and read by inspect_dump.js. Writes si_slices.json.
The recordings' seeds and lengths are prep_core.js folder('illustrative') (SEED + 1000 k; 30, 36, 24, 42, 30, 27 s);
n_samples = Math.round(T * fs), checked against the page by inspect_check.js.
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FS = 10110.09                     # prep_core DEFAULTS.fs_raw_hz (the extractor's DEFAULT_FS_RAW)
SEED0, LENGTHS = 20261129, [30, 36, 24, 42, 30, 27]
NOISE_SEED = 0                    # sbitool/recordings/si.py NOISE_SEED


def table():
    out = {}
    for k, T in enumerate(LENGTHS):
        n = int(math.floor(T * FS + 0.5))          # JavaScript Math.round for a positive number
        L = int(0.5 * FS)
        rng = np.random.default_rng(NOISE_SEED)
        st = np.sort(rng.integers(low=0, high=n - L, size=20, endpoint=True))
        out[str(SEED0 + 1000 * k)] = {"n_samples": n, "L": L, "starts": [int(s) for s in st]}
    return out


if __name__ == "__main__":
    t = table()
    with open(os.path.join(HERE, "si_slices.json"), "w") as fh:
        json.dump(t, fh)
    print("si_slices.json:", len(t), "recordings, chunk size", next(iter(t.values()))["L"])
