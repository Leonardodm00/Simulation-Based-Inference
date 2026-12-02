"""The kit demo's data (seeded, illustrative; not in the repository): python3 demo_data.py [out_dir]
writes <out_dir>/demo_data.json (default /home/claude/work/frames_d232/kit/data). What it holds:
  T, dt, events: a 60-s train of events (an inhomogeneous Poisson process with three bursts of activity);
  act: the event count per 0.25-s bin (the navigator's activity);
  windows: twelve 5-s windows; bursts: the three high-rate intervals;
  feats: six summary features per window and per subregion (12 x 3 = 36 points), with their PCA (scores, explained
    variance) computed here with numpy (centred, and standardised: both forms kept, the step's parameter picks one);
  sim: 1500 "simulated" points from a broader Gaussian in the same feature space, projected on the same axes;
  path: the windows' mean point along time (a smoothed trajectory through the components' space, 120 steps);
  field: a signed difference between the simulated and the real densities on a grid over the first two components;
  draws: 2000 draws of the placeholder model's six parameters (a correlated Gaussian in the unit box) for the
    correlation matrix.
ASCII only."""
import json
import os
import sys

import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/kit/data'
rng = np.random.default_rng(20261202)
T, dt = 60.0, 0.25
bursts = [(11.0, 14.5), (29.0, 31.0), (46.5, 51.0)]
grid = np.arange(0, T, 0.001)
rate = 6.0 + 2.0 * np.sin(2 * np.pi * grid / 37.0)
for a, b in bursts:
    rate[(grid >= a) & (grid < b)] += 28.0
ev = grid[rng.random(grid.size) < rate * 0.001]
act = np.histogram(ev, bins=np.arange(0, T + dt / 2, dt))[0]
windows = [(5.0 * i, 5.0 * (i + 1)) for i in range(12)]
# six features per window and subregion: rate, burst share, interval CV, ... with a planted structure
feats, meta = [], []
for w, (a, b) in enumerate(windows):
    inb = sum(max(0.0, min(b, y) - max(a, x)) for x, y in bursts) / 5.0
    for g in range(3):
        n = np.sum((ev >= a) & (ev < b))
        base = np.array([n / 5.0, inb, 1.0 + 0.8 * inb, 0.3 * g, np.sin(w / 2.0), 0.5 * g * inb])
        feats.append(base + rng.normal(0, [0.8, 0.05, 0.08, 0.15, 0.2, 0.08]))
        meta.append({'w': w, 'g': g})
X = np.array(feats)


def pca(X, standardise):
    mu, sd = X.mean(0), X.std(0, ddof=1)
    Z = (X - mu) / (sd if standardise else 1.0)
    U, S, Vt = np.linalg.svd(Z, full_matrices=False)
    lam = S ** 2 / (len(X) - 1)
    return {'mu': mu.tolist(), 'sd': sd.tolist(), 'V': Vt[:3].tolist(), 'scores': (U[:, :3] * S[:3]).tolist(), 'held': (lam[:3] / lam.sum()).tolist()}, mu, sd, Vt


out = {'T': T, 'dt': dt, 'events': np.round(ev, 4).tolist(), 'act': act.tolist(), 'windows': windows, 'bursts': bursts, 'meta': meta,
       'feat_names': ['rate', 'burst share', 'interval CV', 'offset', 'phase', 'coupling'], 'pca': {}}
for std in (False, True):
    P, mu, sd, Vt = pca(X, std)
    S0 = X.std(0, ddof=1)
    sim = mu + rng.normal(0, 1, (1500, 6)) * (S0 * 1.35)
    simZ = ((sim - mu) / (sd if std else 1.0)) @ Vt[:3].T
    # the path: the subregions' mean per window, interpolated along time (cubic Hermite by numpy's interp per axis)
    sc = np.array(P['scores'])
    mean = np.array([sc[[i for i, m in enumerate(meta) if m['w'] == w]].mean(0) for w in range(12)])
    tc = np.array([(a + b) / 2 for a, b in windows])
    tt = np.linspace(tc[0], tc[-1], 120)
    path = np.stack([np.interp(tt, tc, mean[:, k]) for k in range(3)], 1)
    # the field: simulated minus real density over the first two components (Gaussian kernels), normalised to [-1, 1]
    nx = ny = 48
    lo, hi = np.minimum(sc[:, :2].min(0), simZ[:, :2].min(0)), np.maximum(sc[:, :2].max(0), simZ[:, :2].max(0))
    gx, gy = np.linspace(lo[0], hi[0], nx), np.linspace(lo[1], hi[1], ny)
    GX, GY = np.meshgrid(gx, gy)
    def kde(pts, h):
        d = ((GX[..., None] - pts[:, 0]) ** 2 + (GY[..., None] - pts[:, 1]) ** 2) / (2 * h * h)
        k = np.exp(-d).sum(-1)
        return k / k.sum()
    h = 0.35 * float(np.mean(hi - lo)) / 4
    F = kde(simZ[:, :2], h) - kde(sc[:, :2], h)
    F = F / np.abs(F).max()
    P.update({'sim': np.round(simZ, 4).tolist(), 'path': np.round(path, 4).tolist(), 'path_t': np.round(tt, 3).tolist(),
              'field': {'x0': float(lo[0]), 'x1': float(hi[0]), 'y0': float(lo[1]), 'y1': float(hi[1]), 'nx': nx, 'ny': ny, 'v': np.round(F.ravel(), 4).tolist()}})
    out['pca']['std' if std else 'centred'] = P
# draws of the placeholder model's six parameters (unit box), one strongly correlated pair (the flag)
Cv = np.eye(6)
for (i, j, r) in [(0, 1, 0.86), (2, 3, -0.45), (4, 5, 0.3), (0, 4, 0.2)]:
    Cv[i, j] = Cv[j, i] = r
Lc = np.linalg.cholesky(Cv)
D = 0.5 + 0.13 * (rng.normal(0, 1, (2000, 6)) @ Lc.T)
out['draws'] = np.round(np.clip(D, 0, 1), 4).tolist()
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'demo_data.json'), 'w'), separators=(',', ':'))
print('written', os.path.join(OUT, 'demo_data.json'), len(ev), 'events')
