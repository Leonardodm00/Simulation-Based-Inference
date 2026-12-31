"""The Posteriors layout's ILLUSTRATIVE data (contract V10.3) and its reference numbers.

Usage: python3 post_data.py [out_dir]   (default /home/claude/work/frames_d232/post/data)
Writes:
  post_data.json  the illustrative model the page samples from, for the two examples ("well specified",
                  "misspecified"): per window the centre of its posterior in logit coordinates of the unit box,
                  the two Cholesky factors, the members' offsets, the gate's statistics and its null set, the
                  local-calibration levels, the recording's population-rate profile for the time navigator; the probe, the
                  partition into 5 subregions with the one discarded in Processing and the electrodes excluded there, a
                  subregion to leave out as the example, and the node whose draws do not mix (block V3).
  post_ref.json   the reference numbers, computed here with numpy / scipy from the SAME draws the page makes
                  (the page's generator is replayed below, bit for bit in its integer part): per window and pooled
                  quantiles (numpy.quantile, linear), contraction 1 - var / (1/12) (block 36's window_summary),
                  the members' quantiles, the gate's p-values (R8) and size (R9, R10: scipy.stats.beta.ppf); of the
                  NODE's posterior, by the ENGINE's own functions (sbitool/poststruct.py, sbitool/conditionals.py, which
                  call sbi) on the product's density written here: the best vector, the structure of its draws, the
                  conditionals (at a draw on the draws' range, at the best vector on the candidates' range), the conditional
                  correlations. The recording also with the example's subregion left out.
Everything is seeded (SEED below); nothing is read but this file, the kit's model and sbitool. It needs torch and sbi and
does not depend on the number of threads. Pure ASCII, LF only.

What the data stand for (the engine's shapes, sbitool/session.py and sbitool/infer.py): p = 23 parameters in block
35's unit box (the bundle declares no names, units or bounds that this script could read: see the README), an
ensemble of M = 5 networks, n = 44 windows fed (4 subregions x 11 windows of W = 256 bins of 0.01 s in a 30-s recording; the
partition has a 5th subregion, discarded in Processing: 55 windows in the span before it is removed),
n_post draws per window, member k drawing n_post / M of them from seed + k; as in the engine a window's draws depend on its ROW
among the windows fed (specs/SPEC.md, block E2 as built, ruling 2). The gate: N_rank = 200 rank rows,
N_null = 199 null rows, alpha 0.05, the size band at level 0.95. The posterior of a NODE is the product over its windows of
their posteriors (D-305); the frame takes each window's as one Gaussian IN u, the coordinate the product is made in: the
window's Gaussian in z = logit(u), carried to u at its centre. (A product of n densities in z holds one Jacobian too few
per window, so the product of the windows' Gaussians in z is not a Gaussian in either coordinate.)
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
N_REGIONS, PROBE = C + 1, 8                         # the partition's subregions (the last one is discarded in Processing); the probe's side
K = int(round(T_REC / DT)) // W                     # whole windows per subregion (sbitool/windows.py: floor(K / W))
N = C * K
N_RANK, N_NULL, ALPHA, LEVEL = 200, 199, 0.05, 0.95
N_CAL = 200                                         # held-out simulations; LOCAL_K of them near a window, LOCAL_NULL null curves
LOCAL_K, LOCAL_NULL = 50, 200
GROUPS = [3, 2, 2, 3, 2, 1, 2, 3, 2, 1, 2]          # parameters that compensate one another (rotations within a group)
assert sum(GROUPS) == P
LEFT_OUT, SLOW = 2, 3                               # the example: subregion 3 left out of the posterior; the node of subregion 4 does not mix
CONFIGS = [{'seed': 4242, 'n_post': 100, 'span': [0.0, 30.0], 'left_out': []}, {'seed': 7, 'n_post': 50, 'span': [5.12, 20.48], 'left_out': []},
           {'seed': 4242, 'n_post': 100, 'span': [0.0, 30.0], 'left_out': [LEFT_OUT]}]
# the placeholder model (D-241): the frames' ONE model, read from the kit (placeholder_model.json via
# kit_build.placeholder_model); its own 'log' flag says whether a prior is log-uniform (u in [0, 1] maps to
# lo + u (hi - lo), or to lo (hi / lo)^u on a log axis). No names table of this layout's own.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared', 'kit'))
import kit_build  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..'))      # sbitool, for the reference numbers
_PM = kit_build.placeholder_model(23)
MODEL = [(q['id'], q['symbol'], q['unit'], float(q['range'][0]), float(q['range'][1]), bool(q.get('log', False))) for q in _PM['parameters']]
assert len(MODEL) == 23
PPC_N, PPC_THR, PPC_REF = 100, 0.1, (1, 7)       # simulated windows per check; the burst threshold; the reference window (subregion 2, window 8)
# the node's sample and conditionals (the configuration's defaults); the correlations are averaged over the first CONDITIONS
# conditioning draws only (the engine's default is 500: too slow for a page)
NODE = {'chains': 10, 'keep': 400, 'candidates': 20, 'grids': [50, 200], 'draw': 123, 'subset': [0, 5, 11, 22]}
CONDITIONS = 4
NODES = [0, 1, SLOW]                                 # several nodes (block V3d): the regions chosen, the last one with draws that do not mix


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


def draws_of(ex, w, seed, n_post, row=None):
    """(n_post, P) draws of window w in the unit box; rows member-major (member k's n_post / M draws, k = 0..M-1);
    row: the window's place among the windows fed, which chooses its stream (w itself when all are fed)."""
    win = ex['windows'][w]
    L = np.array(ex['L'][win['L']])
    mu = np.array(win['mu'])
    dm = np.array(ex['dm'])
    per = n_post // M
    rows = []
    for m in range(M):
        r = mulberry32(stream_seed(seed, m, w if row is None else row))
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
                out.append({'c': c, 'k': k, 't0': r6(k * TW), 'mu': [r6(x) for x in m], 'L': 1 if isbad else 2 if c == 0 else 0, 'ms': 3.0 if isbad else 1.0})
        return out

    def lower(A):
        return [[r6(A[i, j]) if j <= i else 0.0 for j in range(P)] for i in range(P)]
    # subregion 1 has a covariance of its own (the same spreads, other rotations within the groups), so that the nodes' matrices differ
    Q1 = block_rotation(np.random.default_rng([SEED, 22]))
    Ls = [lower(L), lower(L_over), lower(np.linalg.cholesky(Q1.dot(np.diag(s ** 2)).dot(Q1.T)))]
    ex = {}
    for key, mis in (('well', False), ('mis', True)):
        ex[key] = {'windows': windows(mis), 'L': Ls, 'dm': [[r6(x) for x in row] for row in dm],
                   'gate_c': [int(x) for x in (c_mis if mis else c_well)],
                   'cal': [r6(round(x, 4)) for x in (cal_mis if mis else cal_well)]}
    data = {'_note': 'illustrative data of the Posteriors layout, written by post_data.py (seed %d); not a model\'s output' % SEED,
            'seed': SEED, 'p': P, 'M': M, 'C': C, 'K': K, 'n': N, 'W': W, 'dt': DT, 'T_rec': T_REC, 'tw': TW,
            'gate': {'alpha': ALPHA, 'n_rank': N_RANK, 'n_null': N_NULL, 'level': LEVEL, 'null_c': [int(x) for x in c_null], 'well_sub': well_sub},
            'ifr_dt': 0.1, 'ifr': ifr, 'traces': None, 'batch_rows': 256, 'ex': ex, 'defaults': CONFIGS[0],
            'model': [{'id': q['id'], 'name': q['name'], 'symbol': q['symbol'], 'unit': q['unit'], 'range': [float(q['range'][0]), float(q['range'][1])], 'log': bool(q.get('log', False))} for q in _PM['parameters']],
            'model_name': _PM['name'],
            'conditions': CONDITIONS, 'local': local_grid()}
    for key in ('well', 'mis'):
        ex[key]['local'] = local_curves(ex[key], data['local'], bad if key == 'mis' else [])
    ppc(data, traces)
    data['traces'] = [[r6(round(x, 3)) for x in row] for row in traces] + [discarded_trace()]
    data.update(probe())
    data['slow'] = {'index': SLOW, 'chain': NODE['chains'] - 1, 'tau': SLOW_TAU}
    for key in ('well', 'mis'):
        data['slow'][key] = slow_node(data, ex[key])
    return data


# ------------------------------------------------------------------ the probe and the partition (illustrative; block V3)
def probe():
    """The electrodes (8 x 8, numbered as a patch of a 48-column array), those excluded in Processing, and the partition with
    them left out: each subregion the free electrode nearest to a drawn point and its 8 nearest free ones. In the forms of the
    record `windows`: index, center, members. `discarded` as Processing lists it, `left_out` the example: centre electrodes."""
    rng = np.random.default_rng([SEED, 20])
    place = {(3 + i) * 48 + 4 + j: (i, j) for i in range(PROBE) for j in range(PROBE)}
    ids = sorted(place)
    excluded = sorted(int(e) for e in rng.choice(ids, size=3, replace=False))
    free, regions = [e for e in ids if e not in excluded], []

    def near(p):
        return sorted(free, key=lambda e: ((place[e][0] - p[0]) ** 2 + (place[e][1] - p[1]) ** 2, e))
    for index, p in enumerate([(1, 1), (1, 6), (4, 3), (6, 6), (6, 0)]):
        q = near(np.array(p) + rng.uniform(-0.4, 0.4, size=2))[0]
        mem = near(place[q])[:9]
        free = [e for e in free if e not in mem]
        regions.append({'index': index, 'center': int(q), 'members': sorted(int(e) for e in mem)})
    assert len(regions) == N_REGIONS
    return {'probe': {'rows': PROBE, 'cols': PROBE, 'list': [{'id': e, 'row': place[e][0], 'col': place[e][1]} for e in ids]},
            'regions': regions, 'excluded': excluded, 'discarded': [regions[-1]['center']], 'left_out': [regions[LEFT_OUT]['center']]}


def discarded_trace():
    """The IFR of the subregion discarded in Processing, by make_traces' recipe with a generator of its own: a high floor and bursts that
    are not the other subregions', which is why it was discarded."""
    rng, nb = np.random.default_rng([SEED, 21]), int(round(T_REC / DT))
    t = (np.arange(nb) + 0.5) * DT
    v = 0.03 + 0.02 * rng.gamma(2.0, size=nb)
    for c0, wd in zip(rng.uniform(0.5, T_REC - 0.5, size=5), rng.uniform(0.05, 0.1, size=5)):
        v += 0.12 * np.exp(-0.5 * ((t - c0) / wd) ** 2)
    return [r6(round(x, 3)) for x in v]


SLOW_TAU, SLOW_FAR = 130.0, 5.0


def slow_node(data, ex):
    """The node whose draws do not mix (the region of index SLOW, at the default settings): its last chain started far away, SLOW_FAR
    standard deviations along the direction of largest variance, and still approaches the others over its kept draws, with the time constant
    SLOW_TAU. {shift (P) in u, reasons, rhat_max, ess_min, rhat (P), ess (P)}: what the engine's own diagnostic (poststruct.mixing) says of these draws."""
    from sbitool import poststruct as PS
    flag = pvals(np.array(ex['gate_c']), np.array(data['gate']['null_c'])) < ALPHA
    den = Density(ex, [w for w in range(SLOW * K, (SLOW + 1) * K) if not flag[w]])
    prec, mean = den.gaussian()
    lam, V = np.linalg.eigh(np.linalg.inv(prec))
    shift = [r6(x) for x in SLOW_FAR * math.sqrt(lam[-1]) * V[:, -1]]
    U = slowed(node_draws(prec, mean, NODE['chains'] * NODE['keep'], CONFIGS[0]['seed']), NODE['keep'], NODE['chains'] - 1, shift)
    m = PS.mixing(U.reshape(NODE['chains'], NODE['keep'], P), den.log_joint(U).reshape(NODE['chains'], NODE['keep']), names=[q[0] for q in MODEL])
    assert not m['mixed']
    return {'shift': shift, 'reasons': m['reasons'], 'rhat_max': r6(m['rhat_max']), 'ess_min': r6(m['ess_min']), 'rhat': [r6(x) for x in m['rhat']], 'ess': [r6(x) for x in m['ess']]}


def slowed(U, keep, chain, shift):
    """The draws with chain `chain` displaced by shift exp(-t / SLOW_TAU), t its kept iteration, held inside the box."""
    U = U.copy()
    for t in range(keep):
        U[chain * keep + t] = np.clip(U[chain * keep + t] + np.array(shift) * math.exp(-t / SLOW_TAU), 0.001, 0.999)
    return U


# ------------------------------------------------------------------ the local calibration (illustrative)
def local_grid():
    """The levels alpha (11, the ends left out) and the band: where a calibrated window's 11 shares lie together with
    probability LEVEL at least (Bonferroni over the levels: Binomial(k, alpha) / k)."""
    grid = np.linspace(0.0, 1.0, 13)[1:-1]
    tail = (1.0 - LEVEL) / 2.0 / grid.size
    return {'grid': [r6(v) for v in grid], 'lo': [r6(v) for v in stats.binom.ppf(tail, LOCAL_K, grid) / LOCAL_K],
            'hi': [r6(v) for v in stats.binom.ppf(1.0 - tail, LOCAL_K, grid) / LOCAL_K], 'k': LOCAL_K, 'N': N_CAL, 'level': LEVEL}


def local_curves(ex, L, bad):
    """Per window: the share of its LOCAL_K held-out simulations whose level lies below alpha, at the 11 levels, and the
    p-value of its largest distance to the diagonal against LOCAL_NULL uniform sets. A misspecified window takes the
    simulations of the misspecified example (`cal`), every other window uniform levels."""
    grid, null_rng = np.array(L['grid']), np.random.default_rng([SEED, 6])
    null = np.array([np.max(np.abs(np.mean(null_rng.uniform(size=LOCAL_K)[:, None] < grid, axis=0) - grid)) for _ in range(LOCAL_NULL)])
    pick = np.random.default_rng([SEED, 7])
    curves, p, inside = [], [], []
    good = np.random.default_rng([SEED, 4]).uniform(size=N_CAL)
    for w in range(N):
        cal = np.array(ex['cal']) if w in bad else good
        c = np.mean(cal[pick.permutation(N_CAL)[:LOCAL_K]][:, None] < grid, axis=0)
        curves.append([r6(v) for v in c])
        p.append(r6((1 + int(np.sum(null >= np.max(np.abs(c - grid)) - 1e-12))) / (1.0 + LOCAL_NULL)))
        inside.append(bool(np.all((c >= np.array(L['lo']) - 1e-9) & (c <= np.array(L['hi']) + 1e-9))))
    return {'curves': curves, 'p': p, 'inside': inside}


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
def in_span(data, span, left_out=()):
    return [w for w in range(data['n']) if data['ex']['well']['windows'][w]['c'] not in left_out and data['ex']['well']['windows'][w]['t0'] >= span[0] - 1e-9 and data['ex']['well']['windows'][w]['t0'] + data['tw'] <= span[1] + 1e-9]


def reference(data):
    ref = {'configs': []}
    g = data['gate']
    kg = max(int(math.ceil(g['alpha'] * (g['n_null'] + 1) - 1e-9)) - 1, 0)
    a = (1.0 - g['level']) / 2.0
    lo, hi = stats.beta.ppf([a, 1.0 - a], kg, g['n_null'] + 1 - kg)
    ref['size'] = {'k_gate': kg, 'size_mean': kg / float(g['n_null'] + 1), 'size_lo': float(lo), 'size_hi': float(hi)}
    for key in ('well', 'mis'):
        ex = data['ex'][key]
        p = pvals(np.array(ex['gate_c']), np.array(g['null_c']))
        ref['gate_' + key] = {'p': p.tolist(), 'flag': (p < g['alpha']).tolist(), 'T': [c / float(M * N_RANK) for c in ex['gate_c']]}
    for cfg in CONFIGS:
        rows = in_span(data, cfg['span'], cfg['left_out'])
        out = {'cfg': cfg, 'rows': rows}
        for key in ('well', 'mis'):
            ex = data['ex'][key]
            D = [draws_of(ex, w, cfg['seed'], cfg['n_post'], i) for i, w in enumerate(rows)]
            per = cfg['n_post'] // M
            pooled = np.concatenate(D)
            q = np.quantile(pooled, [0.05, 0.5, 0.95], axis=0)
            var = pooled.var(axis=0, ddof=1)
            contr = 1.0 - var / (1.0 / 12.0)
            order = sorted(range(P), key=lambda j: (-contr[j], j))
            wq = np.array([np.quantile(d, [0.05, 0.5, 0.95], axis=0) for d in D])
            wc = np.array([1.0 - d.var(axis=0, ddof=1) / (1.0 / 12.0) for d in D])
            memq = []
            for m in range(M):
                dmem = np.concatenate([d[m * per:(m + 1) * per] for d in D])
                memq.append(np.quantile(dmem, [0.05, 0.5, 0.95], axis=0).tolist())
            out[key] = {'q05': q[0].tolist(), 'q50': q[1].tolist(), 'q95': q[2].tolist(), 'mean': pooled.mean(axis=0).tolist(),
                        'sd': np.sqrt(var).tolist(), 'contraction': contr.tolist(), 'order': order, 'wq05': wq[:, 0, :].tolist(), 'wq50': wq[:, 1, :].tolist(),
                        'wq95': wq[:, 2, :].tolist(), 'wcontr': wc.tolist(), 'mem': memq, 'n_draws': int(pooled.shape[0]), 'first': pooled[0].tolist()}
            if cfg is CONFIGS[0]:
                flag = pvals(np.array(ex['gate_c']), np.array(g['null_c'])) < g['alpha']
                out[key]['node'] = node_ref(data, ex, [w for w in rows if not flag[w]], {w: D[i] for i, w in enumerate(rows)}, cfg['seed'])
                out[key]['nodes'] = nodes_ref(data, ex, key, rows, flag, {w: D[i] for i, w in enumerate(rows)}, cfg['seed'])
                out[key]['ppc'] = ppc_ref(data, key)
        ref['configs'].append(out)
    return ref


# ------------------------------------------------------------------ the node's posterior: the product over its windows, by the engine
class Density(object):
    """The log of the product over the windows of their posteriors, each ONE Gaussian in u: mean 1 / (1 + exp(-z)) at the
    centre z (the mean of the networks' centres), covariance the window's in z times the slopes m (1 - m). In the form
    sbi and sbitool.conditionals ask for (log_prob of a tensor in u); -infinity outside the box."""

    def __init__(self, ex, rows):
        from scipy.stats import multivariate_normal
        dm, Ls = np.array(ex['dm']).mean(axis=0), [np.array(L) for L in ex['L']]
        self.parts = []
        for w in rows:
            win = ex['windows'][w]
            m = 1.0 / (1.0 + np.exp(-(np.array(win['mu']) + win['ms'] * dm)))
            s = (m * (1.0 - m))[:, None] * Ls[win['L']]
            self.parts.append(multivariate_normal(m, s.dot(s.T), allow_singular=False))

    def gaussian(self):
        """The product as one Gaussian (cut to the box): its precision and its mean."""
        prec = sum(np.linalg.inv(q.cov) for q in self.parts)
        return prec, np.linalg.solve(prec, sum(np.linalg.solve(q.cov, q.mean) for q in self.parts))

    def log_joint(self, U):
        U = np.atleast_2d(np.asarray(U, dtype=float))
        out = np.full(U.shape[0], -np.inf)
        ok = np.all((U > 0) & (U < 1), axis=1)
        out[ok] = sum(np.atleast_1d(q.logpdf(U[ok])) for q in self.parts)
        return out

    def log_prob(self, theta):
        import torch
        return torch.from_numpy(self.log_joint(torch.atleast_2d(torch.as_tensor(theta)).numpy()))


def cond_draw_indices(seed, n, S):
    """The page's conditioning draws: the first n of a partial shuffle of 0..S-1 (each draw once)."""
    r, o = mulberry32((seed + 777) & 0xFFFFFFFF), list(range(S))
    for k in range(min(n, S)):
        j = k + int(math.floor(r() * (S - k)))
        o[k], o[j] = o[j], o[k]
    return o[:n]


def node_draws(prec, mean, S, seed):
    """The page's draws of the product (post_core.js nodeDraws): the Gaussian's, those outside the box left out."""
    r, L, out = mulberry32(stream_seed(seed, 97, 0)), np.linalg.cholesky(prec), []
    while len(out) < S:
        x = mean + np.linalg.solve(L.T, np.array(normals(r, P)))
        if np.all((x > 0) & (x < 1)):
            out.append(x)
    return np.array(out)


def node_ref(data, ex, rows, draws, seed):
    """The numbers of the node's steps at the default settings, by the engine's functions on this script's density."""
    from sbitool import conditionals as CO, poststruct as PS
    den = Density(ex, rows)
    lq = np.stack([q.logpdf(draws[w]) for q, w in zip(den.parts, rows)])
    top = np.argsort(-lq, axis=1, kind='stable')[:, :NODE['candidates']]
    cand = np.concatenate([draws[w][t] for w, t in zip(rows, top)])
    J = den.log_joint(cand)
    best = cand[int(np.argmax(J))]
    prec, mean = den.gaussian()
    U = node_draws(prec, mean, NODE['chains'] * NODE['keep'], seed)
    q, R_, st = PS.quantiles(U), PS.correlation(U)['r'], PS.stiff_sloppy(U, [(m[3], m[4]) for m in MODEL])
    lim, idx = PS.limits(U), cond_draw_indices(seed, CONDITIONS, U.shape[0])
    pairs = [(0, 1), (1, 10), (21, 22)]
    iu = list(zip(*np.triu_indices(P, 1)))
    ph = PS.pair_hists(U, lim)
    out = {'rows': rows, 'best': best.tolist(), 'J_best': float(J.max()), 'J_draws': float(den.log_joint(U).max()), 'first': U[0].tolist(), 'last': U[-1].tolist(),
           'structure': dict({k: v.tolist() for k, v in q.items()}, r=R_.tolist(), lam=st['lambda'].tolist(), V=st['V'].tolist(), prior_var=st['prior_var'].tolist(), lim=lim.tolist(),
                             order=PS.order_contraction(q['contraction']).tolist(), aoe=PS.order_angular(R_).tolist(), density=PS.marginals(U, 25)['density'].tolist(),
                             pairs=[[a, b, ph[iu.index((a, b))].tolist()] for a, b in pairs])}
    # the conditionals: at the best vector the grid spans the candidates, at a draw the node's draws (block E3)
    def dist(u, L, G, subset=None):
        d = CO.distributions(den, u, G, subset=subset, lo=L[:, 0], hi=L[:, 1])
        every = np.concatenate([d['narrow_one'], d['narrow_two']])
        bad = every[~CO.resolved(every)]
        over = any(CO.grid_exceeds(v, G) for v in bad)
        need = [g for g in (CO.grid_needed(v, G) for v in bad) if g is not None]
        o = {'limits': L.tolist(), 'one': d['one'].tolist(), 'narrow_one': d['narrow_one'].tolist(), 'narrow_two': d['narrow_two'].tolist(), 'grid_needed': max(need) if need and not over else None, 'grid_exceeds': over}
        if subset is None:
            o['pairs'] = [[a, b, d['two'][iu.index((a, b))].tolist()] for a, b in pairs]
        return o
    first = cond_draw_indices(seed, 1, U.shape[0])[0]
    out['cond'] = dict(dist(U[first], lim, NODE['grids'][0]), draw=first)
    out['cond_best'] = dist(best, PS.limits(cand), NODE['grids'][0])
    out['cond_draw'] = dict(dist(U[NODE['draw']], lim, NODE['grids'][1], NODE['subset']), draw=NODE['draw'], subset=NODE['subset'])
    c = CO.correlations_at(den, U[idx], NODE['grids'][0], lo=lim[:, 0], hi=lim[:, 1])
    a = CO.average(c['r'], c['narrow'], float(U.shape[0]))
    out['ccorr'] = {'draws': idx, 'R': [[None if math.isnan(v) else v for v in row] for row in a['R'].tolist()], 'unresolved_share': a['unresolved_share']}
    return out


def nodes_ref(data, ex, key, rows, flag, draws, seed):
    """Several nodes (D-350): what each region of NODES gives by the engine's functions, and the average over them by numpy: the mean, the
    least, the greatest and the sample standard deviation of the K members' arrays, element by element. The pairs are binned anew over the
    nodes' ranges together; the conditionals as said there."""
    from sbitool import conditionals as CO, poststruct as PS
    S_ALL, iu = NODE['chains'] * NODE['keep'], list(zip(*np.triu_indices(P, 1)))
    M_ = []
    for c in NODES:
        mine = [w for w in rows if c * K <= w < (c + 1) * K and not flag[w]]
        den = Density(ex, mine)
        prec, mean = den.gaussian()
        U = node_draws(prec, mean, S_ALL, seed)
        if c == SLOW:
            U = slowed(U, NODE['keep'], NODE['chains'] - 1, data['slow'][key]['shift'])
        mix = np.concatenate([draws[w] for w in mine])
        q, mq = PS.quantiles(U), np.quantile(mix, [0.05, 0.5, 0.95], axis=0)
        M_.append({'den': den, 'U': U, 'lim': PS.limits(U), 'q': q, 'hist': PS.marginals(U, 25)['density'], 'r': PS.correlation(U)['r'], 'mix': PS.marginals(mix, 25)['density'], 'mq': mq})
    lim = np.stack([np.min([m['lim'][:, 0] for m in M_], axis=0), np.max([m['lim'][:, 1] for m in M_], axis=0)], axis=1)

    def avg(arrays):
        a = np.stack([np.asarray(v, dtype=float) for v in arrays])
        with np.errstate(invalid='ignore'):
            o = {'mean': a.mean(axis=0), 'lo': a.min(axis=0), 'hi': a.max(axis=0), 'sd': a.std(axis=0, ddof=1)}
        return {k: [[None if math.isnan(x) else x for x in row] for row in v.tolist()] if v.ndim == 2 else v.tolist() for k, v in o.items()}
    first = cond_draw_indices(seed, 1, S_ALL)[0]
    pairs = [(0, 1), (1, 10), (21, 22)]
    dens = [PS.pair_hists(m['U'], lim) / float(S_ALL) for m in M_]
    out = {'nodes': NODES, 'lim': lim.tolist(), 'hist': avg([m['hist'] for m in M_]), 'mix': avg([m['mix'] for m in M_]), 'r': avg([m['r'] for m in M_]),
           'S': {k: avg([m['q'][k] for m in M_]) for k in ('q05', 'q50', 'q95', 'sd', 'contraction')},
           'pairs': [[a, b, (np.mean([d[iu.index((a, b))] for d in dens], axis=0) / ((lim[a, 1] - lim[a, 0]) / 20 * (lim[b, 1] - lim[b, 0]) / 20)).tolist()] for a, b in pairs],
           'pooled_r': PS.correlation(np.concatenate([m['U'] for m in M_]))['r'].tolist()}
    C_ = []
    for m in M_:
        c = CO.correlations_at(m['den'], m['U'][cond_draw_indices(seed, CONDITIONS, S_ALL)], NODE['grids'][0], lo=m['lim'][:, 0], hi=m['lim'][:, 1])
        C_.append(CO.average(c['r'], c['narrow'], float(S_ALL))['R'])
    out['ccorr'] = dict(avg(C_), lacks=np.isnan(np.stack(C_)).sum(axis=0).tolist())
    # the conditionals (specs/SPEC.md, D-350, point 5 (iii), (iv)): one parameter on the union of the nodes' grids, each curve by numpy.interp, zero
    # outside its own; two on G points per axis over their ranges together, bilinear (numpy.interp along each axis), scaled: sum times cell = 1
    G, sub = NODE['grids'][0], NODE['subset']
    d = [CO.distributions(m['den'], m['U'][first], G, subset=sub, lo=m['lim'][:, 0], hi=m['lim'][:, 1]) for m in M_]
    one, two, at = [], [], list(zip(*np.triu_indices(len(sub), 1)))
    for k in range(len(sub)):
        gs = [q['grid'][k] for q in d]
        end = np.array([[np.nextafter(g[0], -np.inf), np.nextafter(g[-1], np.inf)] for g in gs]).ravel()      # where a node's density is 0 already
        x = np.unique(np.concatenate(gs + [end[(end > min(g[0] for g in gs)) & (end < max(g[-1] for g in gs))]]))
        one.append(dict({n: v[0] for n, v in avg([[np.interp(x, q['grid'][k], q['one'][k].astype(float), left=0.0, right=0.0)] for q in d]).items()}, x=x.tolist()))
    for n, (i, j) in enumerate(at):
        ga, gb = [np.linspace(min(q['grid'][k][0] for q in d), max(q['grid'][k][-1] for q in d), G) for k in (i, j)]
        T = []
        for q in d:
            t = np.array([np.interp(gb, q['grid'][j], row, left=0.0, right=0.0) for row in q['two'][n].astype(float)])
            t = np.array([np.interp(ga, q['grid'][i], col, left=0.0, right=0.0) for col in t.T]).T
            T.append(t / (t.sum() * (ga[1] - ga[0]) * (gb[1] - gb[0])))
        two.append([sub[i], sub[j], np.mean(T, axis=0).tolist()])
    out['cond'] = {'draw': first, 'subset': sub, 'one': one, 'two': two}
    return out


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
