"""The Posteriors layout's ILLUSTRATIVE data (contract V10.3) and its reference numbers.

Usage: python3 post_data.py [out_dir]   (default /home/claude/work/frames_d232/post/data)
Writes:
  post_data.json  the illustrative model the page samples from, for the two examples ("well specified",
                  "misspecified"): per window the centre of its posterior in logit coordinates of the unit box,
                  the two Cholesky factors, the members' offsets, the gate's statistics and its null set, the
                  local-calibration levels, the recording's population-rate profile for the time navigator.
  post_ref.json   the reference numbers, computed here with numpy / scipy from the SAME draws the page makes
                  (the page's generator is replayed below, bit for bit in its integer part): per window and pooled
                  quantiles (numpy.quantile, linear), contraction 1 - var / (1/12) (block 36's window_summary),
                  the correlation matrix (numpy.corrcoef), the covariance's eigen-decomposition (numpy.linalg.eigh),
                  the angular order of the eigenvectors, the members' quantiles, the gate's p-values (R8) and size
                  (R9, R10: scipy.stats.beta.ppf), the coverage curve with its binomial band (scipy.stats.binom.ppf),
                  the histograms (numpy.histogram, numpy.histogram2d).
Everything is seeded (SEED below); nothing is read but this file. Pure ASCII, LF only.

What the data stand for (the engine's shapes, sbitool/session.py and sbitool/infer.py): p = 23 parameters in block
35's unit box (the bundle declares no names, units or bounds that this script could read: see the README), an
ensemble of M = 5 networks, n = 44 windows (4 subregions x 11 windows of W = 256 bins of 0.01 s in a 30-s recording),
n_post draws per window, member k drawing n_post / M of them from seed + k. The gate: N_rank = 200 rank rows,
N_null = 199 null rows, alpha 0.05, the size band at level 0.95.
"""
import json
import math
import os
import sys

import numpy as np
from scipy import stats

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post/data'
SEED = 20261201
P, M, C, W, DT, T_REC = 23, 5, 4, 256, 0.01, 30.0
TW = W * DT
K = int(round(T_REC / DT)) // W                     # whole windows per subregion (sbitool/windows.py: floor(K / W))
N = C * K
N_RANK, N_NULL, ALPHA, LEVEL = 200, 199, 0.05, 0.95
N_CAL = 200
GROUPS = [3, 2, 2, 3, 2, 1, 2, 3, 2, 1, 2]          # parameters that compensate one another (rotations within a group)
assert sum(GROUPS) == P
CONFIGS = [{'seed': 4242, 'n_post': 100, 'span': [0.0, 30.0]}, {'seed': 7, 'n_post': 50, 'span': [5.12, 20.48]}]
BETAS = [round(0.05 * i, 2) for i in range(21)]


def r6(x):
    return float(round(float(x), 6))


# ------------------------------------------------------------------ the page's generator, replayed
def mulberry32(a):
    """The page's uniform generator (post_core.js rng): mulberry32 on a 32-bit state."""
    st = [a & 0xFFFFFFFF]

    def imul(x, y):
        return (x * y) & 0xFFFFFFFF

    def nxt():
        st[0] = (st[0] + 0x6D2B79F5) & 0xFFFFFFFF
        a0 = st[0]
        t = imul(a0 ^ (a0 >> 15), 1 | a0)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0
    return nxt


def stream_seed(seed, m, w):
    return ((seed + m) * 2654435761 + (w + 1) * 40503) & 0xFFFFFFFF


def normals(r, k):
    out = []
    while len(out) < k:
        u1 = 1.0 - r()
        u2 = r()
        rad = math.sqrt(-2.0 * math.log(u1))
        out.append(rad * math.cos(2.0 * math.pi * u2))
        out.append(rad * math.sin(2.0 * math.pi * u2))
    return out[:k]


def draws_of(ex, w, seed, n_post):
    """(n_post, P) draws of window w in the unit box; rows member-major (member k's n_post / M draws, k = 0..M-1)."""
    win = ex['windows'][w]
    L = np.array(ex['L'][win['L']])
    mu = np.array(win['mu'])
    dm = np.array(ex['dm'])
    per = n_post // M
    rows = []
    for m in range(M):
        r = mulberry32(stream_seed(seed, m, w))
        base = mu + win['ms'] * dm[m]
        for _ in range(per):
            e = np.array(normals(r, P))
            z = base + L.dot(e)
            rows.append(1.0 / (1.0 + np.exp(-z)))
    return np.array(rows)


# ------------------------------------------------------------------ the illustrative model
def block_rotation(rng):
    Q = np.zeros((P, P))
    i = 0
    for g in GROUPS:
        A = rng.normal(size=(g, g))
        q, rr = np.linalg.qr(A)
        q = q * np.sign(np.diag(rr))
        Q[i:i + g, i:i + g] = q
        i += g
    return Q


def make_model(rng):
    Q = block_rotation(rng)
    s = np.exp(np.linspace(np.log(0.07), np.log(1.8), P))
    rng.shuffle(s)
    S = Q.dot(np.diag(s ** 2)).dot(Q.T)
    L = np.linalg.cholesky(S)
    mu = rng.uniform(-1.1, 1.1, size=P) * (s < 1.0)
    return Q, s, L, mu


def null_counts(rng, n):
    g = rng.normal(size=(n, 1))
    e = rng.normal(size=(n, M))
    u = stats.norm.cdf(0.8 * g + 0.6 * e)
    return np.minimum(np.floor(u * (N_RANK + 1)), N_RANK).astype(int).sum(axis=1)


def pvals(c_win, c_null):
    srt = np.sort(c_null)
    return (1.0 + (srt.size - np.searchsorted(srt, c_win, side='left'))) / (1.0 + srt.size)


def build():
    rng = np.random.default_rng(SEED)
    Q, s, L, mu = make_model(rng)
    sub_off = [0.2 * L.dot(rng.normal(size=P)) for _ in range(C)]
    win_off = [0.3 * L.dot(rng.normal(size=P)) for _ in range(N)]
    dm = np.array([0.12 * L.dot(rng.normal(size=P)) for _ in range(M)])
    c_null = null_counts(rng, N_NULL)
    # the well-specified recording's windows follow the null law; a sub-seed is taken so that a few are flagged
    # by chance (between 1 and 3 of 44), as a calibrated gate does
    for sub in range(1000):
        r2 = np.random.default_rng([SEED, 1, sub])
        c_well = null_counts(r2, N)
        nf = int((pvals(c_well, c_null) < ALPHA).sum())
        if 1 <= nf <= 3:
            break
    well_sub = sub
    # the misspecified recording: 12 windows (windows 7-10 of subregions 2-4) the simulator cannot produce
    bad = [c * K + k for c in (1, 2, 3) for k in (6, 7, 8, 9)]
    r3 = np.random.default_rng([SEED, 2])
    c_mis = c_well.copy()
    c_mis[bad] = r3.integers(985, 1001, size=len(bad))
    shift = np.zeros(P)
    stiff = np.argsort(s)[:6]
    shift_dir = Q[:, stiff].dot(r3.choice([-1.0, 1.0], size=6))
    shift = 1.6 * shift_dir / np.max(np.abs(shift_dir))
    L_over = 0.55 * L
    traces, ifr = make_traces(np.random.default_rng([SEED, 3]))
    cal_well = np.random.default_rng([SEED, 4]).uniform(size=N_CAL)
    cal_mis = np.random.default_rng([SEED, 5]).beta(2.4, 1.0, size=N_CAL)

    def windows(mis):
        out = []
        for c in range(C):
            for k in range(K):
                w = c * K + k
                m = mu + sub_off[c] + win_off[w]
                isbad = mis and w in bad
                if isbad:
                    m = m + shift
                out.append({'c': c, 'k': k, 't0': r6(k * TW), 'mu': [r6(x) for x in m], 'L': 1 if isbad else 0, 'ms': 3.0 if isbad else 1.0})
        return out

    def lower(A):
        return [[r6(A[i, j]) if j <= i else 0.0 for j in range(P)] for i in range(P)]
    Ls = [lower(L), lower(L_over)]
    ex = {}
    for key, mis in (('well', False), ('mis', True)):
        ex[key] = {'windows': windows(mis), 'L': Ls, 'dm': [[r6(x) for x in row] for row in dm],
                   'gate_c': [int(x) for x in (c_mis if mis else c_well)],
                   'cal': [r6(round(x, 4)) for x in (cal_mis if mis else cal_well)]}
    data = {'_note': 'illustrative data of the Posteriors layout, written by post_data.py (seed %d); not a model\'s output' % SEED,
            'seed': SEED, 'p': P, 'M': M, 'C': C, 'K': K, 'n': N, 'W': W, 'dt': DT, 'T_rec': T_REC, 'tw': TW,
            'names': ['\u03b8' + str(j + 1) for j in range(P)],
            'gate': {'alpha': ALPHA, 'n_rank': N_RANK, 'n_null': N_NULL, 'level': LEVEL, 'null_c': [int(x) for x in c_null], 'well_sub': well_sub},
            'n_cal': N_CAL, 'betas': BETAS, 'ifr_dt': 0.1, 'ifr': ifr, 'traces': traces, 'batch_rows': 256, 'ex': ex, 'defaults': CONFIGS[0]}
    return data


def make_traces(rng):
    """The recording's IFR per subregion (illustrative), in bins of DT, in spikes per bin per electrode: a floor of
    sparse firing and network bursts that every subregion shares with its own amplitude; and the population profile the
    time navigator draws, their mean in bins of 0.1 s."""
    nb = int(round(T_REC / DT))
    t = (np.arange(nb) + 0.5) * DT
    centres = rng.uniform(0.5, T_REC - 0.5, size=14)
    widths = rng.uniform(0.08, 0.2, size=14)
    tr = []
    for c in range(C):
        v = 0.01 + 0.006 * rng.gamma(2.0, size=nb)
        for c0, wd in zip(centres, widths):
            v += rng.uniform(0.12, 0.35) * np.exp(-0.5 * ((t - c0) / wd) ** 2)
        tr.append(np.round(v, 3))
    tr = np.array(tr)
    prof = tr.mean(axis=0).reshape(-1, 10).mean(axis=1)
    return [[r6(x) for x in row] for row in tr], [r6(round(x, 4)) for x in prof]


# ------------------------------------------------------------------ the reference numbers
def in_span(data, span):
    return [w for w in range(data['n']) if data['ex']['well']['windows'][w]['t0'] >= span[0] - 1e-9 and data['ex']['well']['windows'][w]['t0'] + data['tw'] <= span[1] + 1e-9]


def aoe(R):
    """Angular order of the eigenvectors (Friendly 2002): the angle of each variable in the plane of the correlation
    matrix's two leading eigenvectors, the circle cut at its widest gap."""
    w, V = np.linalg.eigh(R)
    V = signfix(V)                       # the page fixes each eigenvector's sign (largest component positive)
    e1, e2 = V[:, -1], V[:, -2]
    ang = np.arctan2(e2, e1)
    o = list(np.argsort(ang, kind='stable'))
    a = ang[o]
    gaps = np.append(np.diff(a), a[0] + 2 * np.pi - a[-1])
    cut = int(np.argmax(gaps))
    return [int(x) for x in o[cut + 1:] + o[:cut + 1]]


def signfix(V):
    V = V.copy()
    for k in range(V.shape[1]):
        j = int(np.argmax(np.abs(V[:, k])))
        if V[j, k] < 0:
            V[:, k] = -V[:, k]
    return V


def reference(data):
    ref = {'configs': []}
    g = data['gate']
    kg = max(int(math.ceil(g['alpha'] * (g['n_null'] + 1) - 1e-9)) - 1, 0)
    a = (1.0 - g['level']) / 2.0
    lo, hi = stats.beta.ppf([a, 1.0 - a], kg, g['n_null'] + 1 - kg)
    ref['size'] = {'k_gate': kg, 'size_mean': kg / float(g['n_null'] + 1), 'size_lo': float(lo), 'size_hi': float(hi)}
    ref['band'] = {'lo': [float(stats.binom.ppf(0.025, data['n_cal'], b)) / data['n_cal'] for b in data['betas']],
                   'hi': [float(stats.binom.ppf(0.975, data['n_cal'], b)) / data['n_cal'] for b in data['betas']]}
    for key in ('well', 'mis'):
        ex = data['ex'][key]
        p = pvals(np.array(ex['gate_c']), np.array(g['null_c']))
        cal = np.array(ex['cal'])
        ref['gate_' + key] = {'p': p.tolist(), 'flag': (p < g['alpha']).tolist(), 'T': [c / float(M * N_RANK) for c in ex['gate_c']]}
        ref['cov_' + key] = [float(np.mean(cal <= b)) for b in data['betas']]
    for cfg in CONFIGS:
        rows = in_span(data, cfg['span'])
        out = {'cfg': cfg, 'rows': rows}
        for key in ('well', 'mis'):
            ex = data['ex'][key]
            D = [draws_of(ex, w, cfg['seed'], cfg['n_post']) for w in rows]
            per = cfg['n_post'] // M
            pooled = np.concatenate(D)
            q = np.quantile(pooled, [0.05, 0.5, 0.95], axis=0)
            var = pooled.var(axis=0, ddof=1)
            contr = 1.0 - var / (1.0 / 12.0)
            order = sorted(range(P), key=lambda j: (-contr[j], j))
            R = np.corrcoef(pooled.T)
            Cv = np.cov(pooled.T, ddof=1)
            ev, V = np.linalg.eigh(Cv)
            V = signfix(V)
            wq = np.array([np.quantile(d, [0.05, 0.5, 0.95], axis=0) for d in D])
            wc = np.array([1.0 - d.var(axis=0, ddof=1) / (1.0 / 12.0) for d in D])
            memq = []
            for m in range(M):
                dmem = np.concatenate([d[m * per:(m + 1) * per] for d in D])
                memq.append(np.quantile(dmem, [0.05, 0.5, 0.95], axis=0).tolist())
            j0 = order[0]
            h, _ = np.histogram(pooled[:, j0], bins=25, range=(0.0, 1.0), density=True)
            h2, _, _ = np.histogram2d(pooled[:, order[0]], pooled[:, order[1]], bins=20, range=[[0, 1], [0, 1]])
            out[key] = {'q05': q[0].tolist(), 'q50': q[1].tolist(), 'q95': q[2].tolist(), 'mean': pooled.mean(axis=0).tolist(),
                        'sd': np.sqrt(var).tolist(), 'contraction': contr.tolist(), 'order': order, 'corr': R.tolist(),
                        'eig': ev.tolist(), 'vec': V.tolist(), 'aoe': aoe(R), 'wq05': wq[:, 0, :].tolist(), 'wq50': wq[:, 1, :].tolist(),
                        'wq95': wq[:, 2, :].tolist(), 'wcontr': wc.tolist(), 'mem': memq, 'hist_j': j0, 'hist': h.tolist(),
                        'h2_ij': [order[0], order[1]], 'h2': h2.tolist(), 'n_draws': int(pooled.shape[0]),
                        'first': pooled[0].tolist()}
        ref['configs'].append(out)
    return ref


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    data = build()
    with open(os.path.join(OUT, 'post_data.json'), 'w') as fh:
        json.dump(data, fh, separators=(',', ':'), ensure_ascii=True)
    data = json.load(open(os.path.join(OUT, 'post_data.json')))      # the reference reads what the page reads
    ref = reference(data)
    with open(os.path.join(OUT, 'post_ref.json'), 'w') as fh:
        json.dump(ref, fh, separators=(',', ':'))
    rw = ref['gate_well']['flag']
    rm = ref['gate_mis']['flag']
    print('post_data: %d windows, flagged well %d, misspecified %d; size band %.4f-%.4f; written to %s'
          % (data['n'], sum(rw), sum(rm), ref['size']['size_lo'], ref['size']['size_hi'], OUT))
