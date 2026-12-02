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
# the placeholder model (D-241): 23 parameters named in a simulator's style, with a unit and a prior range each.
# A parameter is log-scaled in the inference coordinates when its range is positive and spans a decade or more
# (the pipeline's convention, E1.1); u in [0, 1] maps to lo + u (hi - lo), or to lo (hi / lo)^u on a log axis.
MODEL = [('g_AMPA', 'g_{AMPA}', 'nS', 0.05, 5.0), ('g_NMDA', 'g_{NMDA}', 'nS', 0.01, 2.0), ('g_GABA_A', 'g_{GABA_A}', 'nS', 0.1, 10.0),
         ('tau_AMPA', 'tau_{AMPA}', 'ms', 1.0, 10.0), ('tau_NMDA', 'tau_{NMDA}', 'ms', 50.0, 300.0), ('tau_GABA', 'tau_{GABA}', 'ms', 3.0, 30.0),
         ('C_m', 'C_{m}', 'pF', 100.0, 400.0), ('g_L', 'g_{L}', 'nS', 5.0, 30.0), ('E_L', 'E_{L}', 'mV', -75.0, -55.0),
         ('V_th', 'V_{th}', 'mV', -55.0, -40.0), ('V_reset', 'V_{reset}', 'mV', -75.0, -55.0), ('t_ref', 't_{ref}', 'ms', 1.0, 5.0),
         ('tau_w', 'tau_{w}', 'ms', 50.0, 1000.0), ('a_adapt', 'a_{adapt}', 'nS', 0.1, 10.0), ('b_adapt', 'b_{adapt}', 'pA', 5.0, 200.0),
         ('I_bg', 'I_{bg}', 'pA', 0.0, 300.0), ('sigma_noise', 'sigma_{noise}', 'mV', 0.5, 5.0), ('U_stp', 'U_{stp}', '', 0.05, 0.8),
         ('tau_rec', 'tau_{rec}', 'ms', 100.0, 1500.0), ('tau_fac', 'tau_{fac}', 'ms', 10.0, 1000.0), ('w_ee', 'w_{ee}', 'nS', 0.01, 1.0),
         ('w_ei', 'w_{ei}', 'nS', 0.01, 1.0), ('delay', 'd', 'ms', 0.5, 5.0)]
assert len(MODEL) == 23
PPC_N, PPC_THR, PPC_REF = 100, 0.1, (1, 7)       # simulated windows per check; the burst threshold; the reference window (subregion 2, window 8)
COND_GRID, COND_N = 32, 20


def logscaled(lo, hi):
    return lo > 0 and hi >= 10 * lo


def logpar(u, j):
    """The stiff and sloppy directions' coordinate: ln of the value where the prior's range is positive, else the value
    in units of the prior's width (so that no parameter weighs by its unit alone)."""
    lo, hi = MODEL[j][3], MODEL[j][4]
    return math.log(phys(u, j)) if lo > 0 else phys(u, j) / (hi - lo)


def phys(u, j):
    lo, hi = MODEL[j][3], MODEL[j][4]
    return lo * (hi / lo) ** u if logscaled(lo, hi) else lo + u * (hi - lo)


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
    traces = np.array(traces)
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
            'n_cal': N_CAL, 'betas': BETAS, 'ifr_dt': 0.1, 'ifr': ifr, 'traces': None, 'batch_rows': 256, 'ex': ex, 'defaults': CONFIGS[0],
            'model': [{'id': m[0], 'name': m[0], 'symbol': m[1], 'unit': m[2], 'range': [m[3], m[4]], 'log': logscaled(m[3], m[4])} for m in MODEL],
            'cond': {'grid': COND_GRID, 'n': COND_N}}
    ppc(data, traces)
    data['traces'] = [[r6(round(x, 3)) for x in row] for row in traces]
    return data


# ------------------------------------------------------------------ the posterior predictive check (illustrative simulator)
def simulate(u, drive, rng):
    """One IFR window (W bins of DT, spikes per bin per electrode) of the frame's ILLUSTRATIVE simulator: a floor and
    Gaussian bursts at Poisson times; four parameters drive it (their unit-box values u[drive])."""
    b = 0.008 + 0.02 * u[drive[0]]
    lam = 0.3 + 1.5 * u[drive[1]]
    A = 0.08 + 0.25 * u[drive[2]]
    wd = 0.05 + 0.12 * u[drive[3]]
    t = (np.arange(W) + 0.5) * DT
    x = b + 0.006 * rng.gamma(2.0, size=W)
    nb = rng.poisson(lam * TW)
    for c0 in rng.uniform(0, TW, size=nb):
        x = x + A * rng.uniform(0.7, 1.3) * np.exp(-0.5 * ((t - c0) / wd) ** 2)
    return np.round(x, 3)


def features(x):
    """The summary features of a window (Processing's names): firing rate [Hz], burst rate [bursts per minute],
    variability of the intervals between bursts (CV; None below three bursts), peak [spikes per bin per electrode]."""
    x = np.asarray(x, dtype=float)
    # a burst begins where the trace rises to the threshold after having fallen below half of it (hysteresis)
    armed, ups = True, []
    for i in range(1, x.size):
        if armed and x[i] >= PPC_THR and x[i - 1] < PPC_THR:
            ups.append(i)
            armed = False
        elif not armed and x[i] < 0.5 * PPC_THR:
            armed = True
    up = np.array(ups, dtype=int)
    tb = up * DT
    iv = np.diff(tb)
    cv = float(np.std(iv, ddof=1) / np.mean(iv)) if iv.size >= 2 else None
    return [float(np.mean(x) / DT), float(up.size * 60.0 / TW), cv, float(np.max(x))]


def ppc(data, traces):
    """The predictive check's data for each example at the reference window: PPC_N windows simulated from that
    window's posterior draws (the default seed and draws), PPC_N from the prior, and the recording's own window."""
    c, k = PPC_REF
    w = c * K + k
    cfg = CONFIGS[0]
    rng = np.random.default_rng([SEED, 9])
    prior_u = rng.uniform(size=(PPC_N, P))
    # the simulator is driven by the four parameters the well-specified posterior constrains most at this window
    d0 = draws_of(data['ex']['well'], w, cfg['seed'], cfg['n_post'])
    contr = 1.0 - d0.var(axis=0, ddof=1) * 12.0
    drive = [int(j) for j in np.argsort(-contr)[:4]]
    prior = np.array([simulate(prior_u[i], drive, np.random.default_rng([SEED, 10, i])) for i in range(PPC_N)])
    out = {'w': w, 'c': c, 'k': k, 'drive': drive, 'thr': PPC_THR, 'n': PPC_N, 'prior': (np.round(prior * 1000)).astype(int).tolist()}
    b0 = int(round(k * TW / DT))
    for key in ('well', 'mis'):
        d = draws_of(data['ex'][key], w, cfg['seed'], cfg['n_post'])
        post = np.array([simulate(d[i], drive, np.random.default_rng([SEED, 11, i])) for i in range(PPC_N)])
        med = np.median(d0, axis=0)
        # the well-specified recording at this window: a window of the simulator at the posterior's median, the first
        # sub-seed whose features all lie in the bulk of the posterior predictive (tail probabilities of 0.2 or more)
        for sub in range(200):
            rec = simulate(med, drive, np.random.default_rng([SEED, 12, sub]))
            ok = True
            for n in (50, 100):
                fp = [features(x) for x in np.array(post[:n])]
                fr = features(rec)
                ps = [tail_p([f[i] for f in fp], fr[i]) for i in range(4)]
                ok = ok and all(p is None or p >= 0.2 for p in ps)
            if ok:
                break
        out['rec_sub_' + key] = sub
        if key == 'mis':     # the recording at this window: bursts more frequent and taller than the simulator makes
            u2 = med.copy(); rec = simulate(u2, drive, np.random.default_rng([SEED, 13]))
            t = (np.arange(W) + 0.5) * DT
            for c0 in np.random.default_rng([SEED, 14]).uniform(0, TW, size=7):
                rec = rec + 0.55 * np.exp(-0.5 * ((t - c0) / 0.04) ** 2)
            rec = np.round(rec, 3)
        else:
            traces[c, b0:b0 + W] = rec
        out[key] = {'post': (np.round(post * 1000)).astype(int).tolist(), 'rec': (np.round(rec * 1000)).astype(int).tolist()}
    data['ppc'] = out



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
            Z = np.log(pooled / (1.0 - pooled))                 # the unconstrained coordinates z = logit(u)
            R = np.corrcoef(Z.T)
            LP = np.array([[logpar(u, j) for j, u in enumerate(row)] for row in pooled])
            Cv = np.cov(LP.T, ddof=1)                           # log-parameters where the range is positive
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
            if cfg is CONFIGS[0]:
                out[key]['cond'] = conditional_ref(data, ex, rows, pooled, cfg['seed'])
                out[key]['ppc'] = ppc_ref(data, key)
        ref['configs'].append(out)
    return ref


# ------------------------------------------------------------------ the posterior's own density: a Gaussian mixture in z = logit(u)
def mixture(data, ex, rows):
    """The pooled posterior over the windows `rows` is exactly the mixture, with equal weights, of the Gaussians in z of
    every window w and network m: mean mu_w + ms_w dm_m, covariance L L^T of the window's class."""
    Ls = [np.array(L) for L in ex['L']]
    Sig = [L.dot(L.T) for L in Ls]
    Lam = [np.linalg.inv(S) for S in Sig]
    ld = [float(np.linalg.slogdet(S)[1]) for S in Sig]
    means, cls = [], []
    dm = np.array(ex['dm'])
    for w in rows:
        win = ex['windows'][w]
        for m in range(M):
            means.append(np.array(win['mu']) + win['ms'] * dm[m])
            cls.append(win['L'])
    return {'means': np.array(means), 'cls': np.array(cls), 'Sig': Sig, 'Lam': Lam, 'ld': ld}


def cond_weights(X, zs, a):
    """For the block a of the coordinates: per component the conditional mean and covariance of z_a given z*_{-a},
    and the normalised weights (each proportional to the component's density of z*_{-a})."""
    K_ = X['means'].shape[0]
    mus, covs, lw = [], [], np.empty(K_)
    for k in range(K_):
        c = X['cls'][k]
        Lam, m = X['Lam'][c], X['means'][k]
        dz = zs - m
        v = Lam.dot(dz)
        Laa = Lam[np.ix_(a, a)]
        Ca = np.linalg.inv(Laa)
        mu = m[a] - Ca.dot(v[a] - Laa.dot(dz[a]))
        full = -0.5 * (dz.dot(v) + X['ld'][c] + P * math.log(2 * math.pi))
        e = zs[a] - mu
        part = -0.5 * (e.dot(np.linalg.solve(Ca, e)) + np.linalg.slogdet(Ca)[1] + len(a) * math.log(2 * math.pi))
        lw[k] = full - part
        mus.append(mu)
        covs.append(Ca)
    lw -= lw.max()
    w = np.exp(lw)
    return np.array(mus), np.array(covs), w / w.sum()


def grid_of(pooled, j, G):
    lo, hi = pooled[:, j].min(), pooled[:, j].max()
    pad = 0.05 * (hi - lo if hi > lo else 0.01)
    lo, hi = max(1e-4, lo - pad), min(1 - 1e-4, hi + pad)
    return lo + (hi - lo) * (np.arange(G) + 0.5) / G, lo, hi


def median_draw(pooled):
    Z = np.log(pooled / (1.0 - pooled))
    md, sd = np.median(Z, axis=0), Z.std(axis=0, ddof=1)
    return int(np.argmin((((Z - md) / sd) ** 2).sum(axis=1)))


def cond_draw_indices(seed, n, npool):
    r = mulberry32((seed + 777) & 0xFFFFFFFF)
    return [int(math.floor(r() * npool)) for _ in range(n)]


def conditional_ref(data, ex, rows, pooled, seed):
    X = mixture(data, ex, rows)
    G = COND_GRID
    i0 = median_draw(pooled)
    zs = np.log(pooled[i0] / (1.0 - pooled[i0]))
    one = []
    for j in range(P):
        mus, covs, w = cond_weights(X, zs, [j])
        ug, lo, hi = grid_of(pooled, j, G)
        zg = np.log(ug / (1 - ug))
        f = np.zeros(G)
        for k in range(len(w)):
            s2 = covs[k][0, 0]
            f += w[k] * np.exp(-0.5 * (zg - mus[k][0]) ** 2 / s2) / math.sqrt(2 * math.pi * s2)
        one.append({'lo': float(lo), 'hi': float(hi), 'f': (f / (ug * (1 - ug))).tolist()})
    # the conditional correlation matrix: the average over the conditioning draws of r of each 2-D conditional (in z)
    idx = cond_draw_indices(seed, COND_N, pooled.shape[0])
    Rc = np.zeros((P, P))
    for i in idx:
        z2 = np.log(pooled[i] / (1.0 - pooled[i]))
        for a in range(P):
            for b in range(a + 1, P):
                mus, covs, w = cond_weights(X, z2, [a, b])
                mean = (w[:, None] * mus).sum(0)
                sec = (w[:, None, None] * (covs + mus[:, :, None] * mus[:, None, :])).sum(0) - np.outer(mean, mean)
                Rc[a, b] += sec[0, 1] / math.sqrt(sec[0, 0] * sec[1, 1])
    Rc /= len(idx)
    Rc = Rc + Rc.T + np.eye(P)
    return {'point': i0, 'draws': idx, 'one': one, 'ccorr': Rc.tolist()}


def tail_p(sims, v):
    s = np.array([x for x in sims if x is not None])
    if v is None or s.size == 0:
        return None
    return float(min(1.0, 2.0 * min(1 + np.sum(s <= v), 1 + np.sum(s >= v)) / (1.0 + s.size)))


def ppc_ref(data, key):
    D = data['ppc']
    out = {}
    for n in (50, 100):
        post = np.array(D[key]['post'][:n]) / 1000.0
        prior = np.array(D['prior'][:n]) / 1000.0
        rec = np.array(D[key]['rec']) / 1000.0
        fp = [features(x) for x in post]
        fr = features(rec)
        out[str(n)] = {'band': np.quantile(post, [0.05, 0.5, 0.95], axis=0).tolist(), 'pband': np.quantile(prior, [0.05, 0.5, 0.95], axis=0).tolist(),
                       'rec_f': fr, 'post_f': fp, 'p': [tail_p([f[i] for f in fp], fr[i]) for i in range(4)]}
    return out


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
