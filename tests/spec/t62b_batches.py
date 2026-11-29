#!/usr/bin/env python3
"""Independent tests of SPEC block 62b (ThreeStreamBatcher's metric classes).

Reference for "unchanged draw for draw": joint_batches.py at a231a68,
extracted to BASE_ROOT (git archive a231a68).
Run:  PYTHONDONTWRITEBYTECODE=1 python3 tests/spec/t62b_batches.py [BASE_ROOT]
"""
import importlib.util
import os
import sys

import numpy as np
import torch

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE_ROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/base62"
sys.dont_write_bytecode = True


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


HEAD = load(os.path.join(REPO, "hpc", "joint", "stage2", "joint_batches.py"), "jb_head")
BASE = load(os.path.join(BASE_ROOT, "hpc", "joint", "stage2", "joint_batches.py"), "jb_base")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print("%s  %s  %s" % ("PASS" if ok else "FAIL", name, detail))


def make(mod, cls, b_met, seed, surrogate=None, as_met=False):
    n = len(cls)
    sim_theta = torch.zeros(50, 3)
    sim_x = torch.zeros(50, 4)
    real_x = torch.arange(n * 4, dtype=torch.float32).reshape(n, 4)
    real_cls = torch.as_tensor(np.asarray(cls), dtype=torch.long)
    spec = mod.BatchSpec(b_sim=8, b_met=b_met, b_rep=0)
    if as_met:
        return mod.ThreeStreamBatcher(sim_theta, sim_x, spec=spec, seed=seed,
                                      met_x=real_x, met_cls=real_cls)
    return mod.ThreeStreamBatcher(sim_theta, sim_x, real_x=real_x, real_cls=real_cls,
                                  surrogate=surrogate, spec=spec, seed=seed)


def main():
    rng = np.random.default_rng(7)
    # labels {-1,0,1,2}, B_met = 30
    cls = np.concatenate([np.full(40, -1), np.full(25, 0), np.full(33, 1), np.full(17, 2)])
    rng.shuffle(cls)
    unl = set(np.flatnonzero(cls < 0).tolist())
    for as_met in (False, True):
        b = make(HEAD, cls, 30, 3, as_met=as_met)
        keys_ok = set(b.class_index) == {0, 1, 2}
        comp_ok, unl_ok = True, True
        for _ in range(200):
            x, c, idx = b.met_batch()
            idx = idx.numpy()
            counts = {k: int((c.numpy() == k).sum()) for k in (-1, 0, 1, 2)}
            comp_ok = comp_ok and counts == {-1: 0, 0: 10, 1: 10, 2: 10} and len(idx) == 30
            unl_ok = unl_ok and not (set(idx.tolist()) & unl)
            comp_ok = comp_ok and np.array_equal(c.numpy(), cls[idx])
        src = "met_x/met_cls source" if as_met else "real source"
        record("62b {-1,0,1,2}, B_met 30 (%s): class_index keys {0,1,2}" % src, keys_ok,
               str(sorted(b.class_index)))
        record("62b {-1,0,1,2} (%s): 10 rows per class, 30 per batch, 200 batches" % src, comp_ok)
        record("62b {-1,0,1,2} (%s): no unlabelled row in 200 batches" % src, unl_ok)
    # the base behaviour for contrast (what changed): floor(30/4) = 7 per class, -1 included
    bb = make(BASE, cls, 30, 3)
    x, c, idx = bb.met_batch()
    print("INFO  a231a68 on {-1,0,1,2}: keys %s, batch size %d, unlabelled rows %d"
          % (sorted(bb.class_index), len(idx), int((c.numpy() < 0).sum())))
    # other label sets: B_met not divisible, more negative labels, C > B_met
    for labels, bm in (((-2, -1, 0, 1), 7), ((-1, 0), 5), ((-1, 0, 1, 2, 3, 4), 3)):
        cl = np.repeat(np.asarray(labels), 9)
        b = make(HEAD, cl, bm, 0)
        C = sum(1 for l in labels if l >= 0)
        per = max(1, bm // C)
        x, c, idx = b.met_batch()
        cc = c.numpy()
        ok = (cc >= 0).all() and all(int((cc == k).sum()) == per for k in labels if k >= 0) \
            and len(idx) == per * C
        record("62b labels %s B_met %d: n_c = max(1, floor(B/C)) = %d from each of C=%d" %
               (labels, bm, per, C), ok)
    # labels {0,1,2} only: identical to a231a68, seeds 0..4, 50 batches each
    cls2 = np.concatenate([np.full(21, 0), np.full(30, 1), np.full(12, 2)])
    rng.shuffle(cls2)
    sur = np.zeros(len(cls2), dtype=bool)
    sur[rng.choice(len(cls2), 9, replace=False)] = True
    same = True
    for surrogate in (None, sur):
        for seed in range(5):
            h = make(HEAD, cls2, 30, seed, surrogate=surrogate)
            o = make(BASE, cls2, 30, seed, surrogate=surrogate)
            same = same and sorted(h.class_index) == sorted(o.class_index) and all(
                np.array_equal(h.class_index[k], o.class_index[k]) for k in h.class_index)
            for _ in range(50):
                same = same and torch.equal(h.met_batch()[2], o.met_batch()[2])
                hs, os_ = h.sim_batch(), o.sim_batch()
                same = same and all(torch.equal(a, b) for a, b in zip(hs, os_)
                                    if isinstance(a, torch.Tensor))
    record("62b labels {0,1,2}: met (and sim) batches identical to a231a68, seeds 0..4 x 50, "
           "with and without surrogates", same)
    # surrogates still excluded
    cls3 = np.concatenate([np.full(20, -1), np.full(20, 0), np.full(20, 1)])
    sur3 = np.zeros(60, dtype=bool)
    sur3[20:30] = True
    sur3[45:50] = True
    b = make(HEAD, cls3, 20, 1, surrogate=sur3)
    bad = set(np.flatnonzero(sur3 | (cls3 < 0)).tolist())
    ok = True
    for _ in range(200):
        ok = ok and not (set(b.met_batch()[2].numpy().tolist()) & bad)
    record("62b surrogate rows still excluded (with unlabelled rows present)", ok)
    # all-unlabelled source
    b = make(HEAD, np.full(30, -1), 30, 0)
    record("62b all-unlabelled source: met_batch() is None", b.met_batch() is None)
    nfail = sum(1 for _, ok, _ in RESULTS if not ok)
    print("SUMMARY t62b: %d checks, %d failed" % (len(RESULTS), nfail))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
