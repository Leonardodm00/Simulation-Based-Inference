"""diag_data.py: the ILLUSTRATIVE data of the Network diagnostics layout (Diagnostics.dc.html, contract V10.3), seeded,
and every number the layout draws, computed from them with the estimators the note names
(docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md, section 1) -- where the pipeline has the estimator, by calling the
pipeline's own function (read-only import from the tool's checkout, /home/claude/tool/hpc):
  npe_diagnostics.simulation_based_calibration (ranks), npe_diagnostics.expected_coverage (ranks of log q),
  npe_local.hpd_values, npe_diagnostics.tarp (with the reference points given), npe_diagnostics.posterior_contraction,
  npe_diagnostics.information_spectrum, joint/stage3/joint_diagnostics.effective_rank and cluster_scores,
  joint/replicate_statistic.replicate_statistic and p_eff_from_trace.

Usage: python3 diag_data.py [out_dir]   (default /home/claude/work/frames_d232/diag)
Writes <out>/diag_data.json (what the frame embeds) and <out>/diag_raw.json (the raw illustrative data, from which the
node check recomputes every number independently). Neither file is in the repository.

THE ILLUSTRATIVE MODEL (own construction, not the pipeline's simulator; stated in the frame's README):
  23 parameters in the unit box (the tool's coordinate when a bundle declares no bounds: sbitool/session.py _phys),
  uniform prior. Work in probit coordinates y = Phi^-1(theta), where the uniform prior is N(0, 1). An observation
  of a held-out simulation is x = y* + s_k eps (per parameter k); the exact posterior is then Gaussian in y:
  N(x / (1 + s_k^2), s_k^2 / (1 + s_k^2)), so the CORRECT answer is known and calibration can be shown exactly.
  Each of 200 true parameter vectors is simulated twice (two replicate observations: the replicate check's pairs),
  so a held-out set has N = 400 observations. The ensemble has 5 members; member j's posterior is Gaussian in y with
  mean c + delta_j + b_k sd and sd f sd sqrt(1 - 0.15^2) (sd = the exact posterior's sd, delta_j ~ N(0, 0.15^2 sd^2)),
  20 draws each (100 for the ensemble, an equal-weight mixture):
    well calibrated: f = 1, b = 0 (the mixture's spread equals the exact posterior's);
    overconfident:   f = 0.75 (every member narrower by the factor F_OVER = 0.75);
    biased:          b = +0.9 on parameters 3, 6, 10, 15 and -0.9 on 8, 20 (in posterior sds), f = 1.
  The encoder's embedding of an observation: z = normalise(A W G x + 0.25 eta) in R^32 (unit sphere, as the code's
  h_psi), A fixed random, W = diag(1 / sqrt(1 + s_k^2)); g_k = 3 for the best-informed parameter k0 and 1 otherwise; the classes are the thirds of parameter k0's true value.
  Training curves: illustrative shapes anchored on the computed held-out log-probability of each member.
"""
import base64
import json
import os
import sys

import numpy as np
from scipy import special, stats

sys.dont_write_bytecode = True                  # read-only import: write nothing into the tool's checkout
TOOL_HPC = '/home/claude/tool/hpc'
sys.path.insert(0, TOOL_HPC)
sys.path.insert(0, TOOL_HPC + '/joint')
sys.path.insert(0, TOOL_HPC + '/joint/stage3')
import npe_diagnostics as ND                     # noqa: E402  (hpc/npe_diagnostics.py)
import npe_local as NL                           # noqa: E402  (hpc/npe_local.py)
import joint_diagnostics as JD                   # noqa: E402  (hpc/joint/stage3/joint_diagnostics.py)
import replicate_statistic as RS                 # noqa: E402  (hpc/joint/replicate_statistic.py)

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag'
P, E, M, L, NT, R = 23, 32, 5, 20, 200, 2          # parameters, embedding, members, draws per member, truths, replicates
N = NT * R
EXAMPLES = ('calibrated', 'overconfident', 'biased')
SPLITS = (("test", 20261204), ("calibration", 20261208))     # seeds chosen so that the well-calibrated example passes every band (README)
BIAS = {2: 0.9, 5: 0.9, 9: 0.9, 14: 0.9, 7: -0.9, 19: -0.9}    # 0-based parameter index -> bias in posterior sds
DELTA = 0.15
F_OVER = 0.75                                                 # the overconfident members' width factor
K0 = None                                                     # set below: the class parameter (the best informed)
GRID = np.round(np.linspace(0.0, 1.0, 51), 10)               # credibility levels of the curves
LCT_GRID = np.linspace(0.0, 1.0, 13)[1:-1]                   # npe_local.local_coverage_test's default grid
LCT_K = 50                                                    # its default n_neighbors
EPOCHS, PATIENCE = 40, 10                                     # giulia.json / synth.json best_fit.epochs, patience_epochs
SBC_BINS = (10, 20)
N_TRIALS = 60                                                 # the old Model window's 'Search, 60 trials'
BAND_HIST, BAND_CURVE = 0.99, 0.95


def r5(a):
    """Round for embedding (5 significant digits)."""
    a = np.asarray(a, dtype=np.float64)
    return [float('%.5g' % v) for v in a.ravel()] if a.ndim else float('%.5g' % a)


def nested(a, digits=5):
    a = np.asarray(a, dtype=np.float64)
    f = lambda v: float(('%.' + str(digits) + 'g') % v)
    if a.ndim == 1:
        return [f(v) for v in a]
    return [nested(x, digits) for x in a]


def b64f32(a):
    return base64.b64encode(np.ascontiguousarray(a, dtype='<f4').tobytes()).decode('ascii')


def b64f64(a):
    return base64.b64encode(np.ascontiguousarray(a, dtype='<f8').tobytes()).decode('ascii')


def noise_scales():
    """s_k: observation noise per parameter, log-spaced 0.12 .. 4.5, in a fixed shuffled order (seeded)."""
    s = np.exp(np.linspace(np.log(0.12), np.log(4.5), P))
    return s[np.random.default_rng(7).permutation(P)]


S_K = noise_scales()
K0 = int(np.argmin(S_K))


def member_logpdf_y(y, mu, sd):
    """log N(y; mu, sd^2) summed over the last axis."""
    return np.sum(-0.5 * ((y - mu) / sd) ** 2 - np.log(sd) - 0.5 * np.log(2 * np.pi), axis=-1)


def log_phi(y):
    return np.sum(-0.5 * y ** 2 - 0.5 * np.log(2 * np.pi), axis=-1)


def dkw(n, level):
    """The Dvoretzky-Kiefer-Wolfowitz half-width of a simultaneous band for an ECDF of n values."""
    return float(np.sqrt(np.log(2.0 / (1.0 - level)) / (2.0 * n)))


def make_split(seed):
    rng = np.random.default_rng(seed)
    ystar_t = rng.standard_normal((NT, P))
    ystar = np.repeat(ystar_t, R, axis=0)                          # (N, P): rows 2t and 2t+1 share a truth
    x = ystar + S_K * rng.standard_normal((N, P))
    c = x / (1.0 + S_K ** 2)
    sd = np.sqrt(S_K ** 2 / (1.0 + S_K ** 2)) * np.ones((N, P))
    dnorm = rng.standard_normal((N, M, P))                         # member offsets, scaled per example
    z = rng.standard_normal((N, M, L, P)).astype('<f4').astype(np.float64)   # the draws' normals (stored as float32)
    refs = rng.uniform(0.0, 1.0, (N, P))                           # TARP's reference points (random mode)
    A = rng.standard_normal((E, P)) / np.sqrt(P)
    eta = rng.standard_normal((N, E))
    g = np.ones(P)
    g[K0] = 3.0                                                    # the encoder carries the class parameter most strongly
    zemb = (g * x / np.sqrt(1.0 + S_K ** 2)) @ A.T + 0.25 * eta
    zemb = zemb / np.linalg.norm(zemb, axis=1, keepdims=True)
    theta_star = special.ndtr(ystar)
    cls = np.minimum(2, np.floor(theta_star[:, K0] * 3.0)).astype(int)
    curve_rng = rng.standard_normal((len(EXAMPLES), M, 2, EPOCHS))
    return dict(ystar=ystar, x=x, c=c, sd=sd, dnorm=dnorm, z=z, refs=refs, zemb=zemb, theta_star=theta_star,
                cls=cls, curve_noise=curve_rng)


def members_of(S, ex):
    f = F_OVER if ex == 'overconfident' else 1.0
    b = np.zeros(P)
    if ex == 'biased':
        for k, v in BIAS.items():
            b[k] = v
    mu = S['c'][:, None, :] + DELTA * S['sd'][:, None, :] * S['dnorm'] + b * S['sd'][:, None, :]
    sdm = f * S['sd'][:, None, :] * np.sqrt(1.0 - DELTA ** 2) * np.ones((1, M, 1))
    return mu, sdm


def compute(S, ex, ei):
    mu, sdm = members_of(S, ex)                                    # (N, M, P)
    yd = mu[:, :, None, :] + sdm[:, :, None, :] * S['z']           # (N, M, L, P) draws in y
    th = special.ndtr(yd)                                          # draws in theta
    ens_th = th.reshape(N, M * L, P)
    ens_y = yd.reshape(N, M * L, P)
    ts, ys = S['theta_star'], S['ystar']
    # log densities in theta (y-space Gaussians with the Jacobian 1 / phi(y))
    def lq_member(j, yv):                                           # yv (..., P) for observation axis first
        return member_logpdf_y(yv, mu[:, j][:, None, :] if yv.ndim == 3 else mu[:, j], sdm[:, j][:, None, :] if yv.ndim == 3 else sdm[:, j]) - log_phi(yv)
    def lq_ens(yv):
        comps = np.stack([member_logpdf_y(yv, mu[:, j][:, None, :] if yv.ndim == 3 else mu[:, j],
                                          sdm[:, j][:, None, :] if yv.ndim == 3 else sdm[:, j]) for j in range(M)], 0)
        return special.logsumexp(comps, axis=0) - np.log(M) - log_phi(yv)
    lt_ens, ls_ens = lq_ens(ys), lq_ens(ens_y)                     # (N,), (N, 200)
    out = {}
    # ---- expected coverage (npe_diagnostics.expected_coverage: ranks of log q; npe_local.hpd_values = 1 - r / M)
    ec = ND.expected_coverage(lt_ens, ls_ens)
    hpd = NL.hpd_values(lt_ens, ls_ens)
    assert np.allclose(hpd, 1.0 - ec.ranks / ls_ens.shape[1])
    cov_ens = np.array([np.mean(hpd <= g) for g in GRID])
    cov_mem, hpd_mem = [], []
    for j in range(M):
        lt_j = lq_member(j, ys)
        ls_j = lq_member(j, yd[:, j])
        h = NL.hpd_values(lt_j, ls_j)
        hpd_mem.append(h)
        cov_mem.append([np.mean(h <= g) for g in GRID])
    out['cov'] = {'ens': nested(cov_ens), 'members': nested(cov_mem), 'eps': r5(dkw(N, BAND_CURVE)),
                  'dev': r5(np.max(np.abs(cov_ens - GRID))), 'mean_signed': r5(np.mean(cov_ens - GRID)),
                  'mean_rank_frac': r5(ec.mean_rank_frac)}
    # ---- SBC (npe_diagnostics.simulation_based_calibration: r_k = #{draws < truth}, 0..200)
    sbc = ND.simulation_based_calibration(ts, ens_th)
    ranks = np.array([r.ranks for r in sbc])                       # (P, N)
    Mtot = M * L
    u = (ranks + 0.5) / (Mtot + 1.0)                               # mid-rank fraction (deterministic; the code jitters)
    D = []
    for k in range(P):
        us = np.sort(u[k])
        ecdf_hi = np.arange(1, N + 1) / N
        ecdf_lo = np.arange(0, N) / N
        D.append(max(np.max(ecdf_hi - us), np.max(us - ecdf_lo)))
    hist = {}
    for B in SBC_BINS:
        hb = np.array([np.bincount(np.floor(ranks[k] * B / (Mtot + 1.0)).astype(int), minlength=B) for k in range(P)])
        lo, hi = stats.binom.ppf((1 - BAND_HIST) / 2, N, 1.0 / B), stats.binom.ppf(1 - (1 - BAND_HIST) / 2, N, 1.0 / B)
        hist[str(B)] = {'counts': hb.tolist(), 'lo': int(lo), 'hi': int(hi), 'mean': N / B}
    out['sbc'] = {'ranks': ranks.tolist(), 'M': Mtot, 'D': nested(D), 'eps': r5(dkw(N, BAND_HIST)),
                  'eps_family': r5(float(np.sqrt(np.log(2.0 * P / (1 - BAND_CURVE)) / (2.0 * N)))),
                  'mean_frac': nested(ranks.mean(axis=1) / Mtot), 'centre': nested(np.mean(np.abs(u - 0.5), axis=1)),
                  'hist': hist}
    # ---- TARP (npe_diagnostics.tarp, random reference points given; its ECDF of f on the grid)
    tp = ND.tarp(ts, ens_th, reference_points=S['refs'])
    f = np.mean(np.linalg.norm(ens_th - S['refs'][:, None, :], axis=2) < np.linalg.norm(ts - S['refs'], axis=1)[:, None], axis=1)
    assert np.allclose(np.sort(f), tp.ecdf_x)
    ecp = np.array([np.mean(f <= g) for g in GRID])
    out['tarp'] = {'ecp': nested(ecp), 'dev': r5(np.max(np.abs(ecp - GRID))), 'mean_signed': r5(np.mean(ecp - GRID)),
                   'eps': r5(dkw(N, BAND_CURVE))}
    # ---- recovery: posterior median and the 80 % interval (numpy linear quantiles of the 200 draws)
    q = np.quantile(ens_th, [0.1, 0.5, 0.9], axis=1)               # (3, N, P)
    inside = np.mean((ts >= q[0]) & (ts <= q[2]), axis=0)
    err = q[1] - ts
    psd = np.sqrt(1.0 / 12.0)
    out['rec'] = {'q10': nested(q[0].T, 4), 'q50': nested(q[1].T, 4), 'q90': nested(q[2].T, 4),
                  'inside': nested(inside), 'bias': nested(err.mean(axis=0) / psd), 'rmse': nested(np.sqrt((err ** 2).mean(axis=0)) / psd),
                  'corr': nested([np.corrcoef(q[1][:, k], ts[:, k])[0, 1] for k in range(P)])}
    # ---- contraction (npe_diagnostics.posterior_contraction) and its spread over the observations
    ct = ND.posterior_contraction(ts, ens_th)
    per = 1.0 - ens_th.var(axis=1) / ts.var(axis=0)
    out['con'] = {'c': nested(ct.contraction), 'p10': nested(np.quantile(per, 0.1, axis=0)),
                  'p90': nested(np.quantile(per, 0.9, axis=0)), 'thr': 0.05}
    # ---- local calibration (npe_local.local_coverage_test's k-NN estimate at three chosen observations)
    Z = S['zemb']
    picks = []
    for cl in range(3):
        idx = np.where(S['cls'] == cl)[0]
        cen = Z[idx].mean(axis=0)
        picks.append(int(idx[np.argmin(np.linalg.norm(Z[idx] - cen, axis=1))]))
    loc = []
    for o in picks:
        nn = np.argsort(np.linalg.norm(Z - Z[o], axis=1), kind='stable')[:LCT_K]
        rhat = [float(np.mean(hpd[nn] <= a)) for a in LCT_GRID]
        loc.append({'obs': o, 'rhat': nested(rhat), 'nn': nn.tolist()})
    qq = 0.05 / 2 / len(LCT_GRID)                                  # 95% for all the levels together (Bonferroni over the grid)
    blo = [stats.binom.ppf(qq, LCT_K, a) / LCT_K for a in LCT_GRID]
    bhi = [stats.binom.ppf(1 - qq, LCT_K, a) / LCT_K for a in LCT_GRID]
    out['loc'] = {'grid': nested(LCT_GRID), 'k': LCT_K, 'obs': loc, 'lo': nested(blo), 'hi': nested(bhi)}
    # ---- held-out log-probability per member and of the ensemble: log q(theta* | x) per observation
    lp = [lq_member(j, ys) for j in range(M)]
    out['lp'] = {'members': nested(lp, 5), 'ens': nested(lt_ens, 5),
                 'mean_members': nested([np.mean(v) for v in lp]), 'mean_ens': r5(np.mean(lt_ens))}
    # ---- training and validation curves (illustrative shapes; the validation minimum is the member's held-out NLL)
    curves = []
    for j in range(M):
        nll = -float(np.mean(lp[j]))
        e = np.arange(1, EPOCHS + 1)
        n1, n2 = S['curve_noise'][ei, j]
        start = nll + 60.0
        decay = np.exp(-(e - 1) / (6.0 + j))
        if ex == 'overconfident':          # overfitting: the training loss keeps falling, the validation loss turns up
            train = nll - 6.0 + (start - nll + 6.0) * decay - 0.12 * e + 0.25 * n1
            val = nll + (start - nll) * decay + 0.035 * np.maximum(0, e - 14) ** 2 + 0.3 * n2
        elif ex == 'biased':               # both plateau, the validation above the training
            train = nll - 2.5 + (start - nll + 2.5) * decay + 0.25 * n1
            val = nll + (start - nll) * decay + 0.3 * n2
        else:
            train = nll - 0.8 + (start - nll + 0.8) * decay + 0.25 * n1
            val = nll + (start - nll) * decay + 0.3 * n2
        best, stop = 0, EPOCHS             # early stopping with the patience: stop when no improvement for PATIENCE epochs
        for i in range(1, EPOCHS):
            if val[i] < val[best]:
                best = i
            if i - best >= PATIENCE:
                stop = i + 1
                break
        curves.append({'train': nested(train[:stop], 8), 'val': nested(val[:stop], 8), 'best': best + 1, 'stop': stop})
    out['curves'] = {'members': curves, 'epochs': EPOCHS, 'patience': PATIENCE}
    # ---- encoder: effective rank (participation ratio), the spectrum of explained variance, the plane
    zc = Z - Z.mean(0)
    C = np.cov(zc, rowvar=False)
    ev, V = np.linalg.eigh(C)
    order = np.argsort(ev)[::-1]
    ev, V = np.clip(ev[order], 0, None), V[:, order]
    for i in range(2):                     # sign: the largest-magnitude coordinate of each axis positive
        if V[np.argmax(np.abs(V[:, i])), i] < 0:
            V[:, i] = -V[:, i]
    plane = zc @ V[:, :2]
    reff = JD.effective_rank(Z)
    cs = JD.cluster_scores(Z, S['cls'], seed=0)
    from sklearn.cluster import KMeans
    km = KMeans(n_clusters=3, n_init=10, random_state=0).fit(Z)
    spec = ND.information_spectrum(ts, ens_th)
    out['enc'] = {'ev': nested(ev / ev.sum()), 'reff': r5(reff), 'plane': nested(plane, 5), 'plane_frac': r5(ev[:2].sum() / ev.sum()),
                  'cls': S['cls'].tolist(), 'km': km.labels_.tolist(), 'ari': r5(cs['ari']), 'sil': r5(cs['silhouette']),
                  'n90': int(np.searchsorted(np.cumsum(ev / ev.sum()), 0.9) + 1)}
    out['info'] = {'eig': nested(spec.eigenvalues), 'thr': 0.05, 'n': int(spec.effective_rank)}
    # ---- replicate consistency: T for each pair of replicate observations of one truth, against p_eff
    Sig0 = np.eye(P) / 12.0
    T, pe = [], []
    for t in range(NT):
        a, b = ens_th[2 * t], ens_th[2 * t + 1]
        ma, Ca, Sa = RS.posterior_moments(a)
        mb, Cb, _ = RS.posterior_moments(b)
        T.append(RS.replicate_statistic(ma, mb, Ca, Cb, n_draws=Sa, correct_mc=True))
        pe.append(RS.p_eff_from_trace(Sig0, 0.5 * (Ca + Cb)))
    T, pe = np.array(T), np.array(pe)
    out['rep'] = {'T': nested(T), 'peff': nested(pe), 'log_ratio_median': r5(np.median(np.log(np.maximum(T, 1e-12) / pe)))}
    raw = {'mu': b64f64(mu), 'sd': b64f64(sdm)}
    return out, raw, {'hpd': hpd, 'ens_th': ens_th}


def main():
    os.makedirs(OUT, exist_ok=True)
    data = {'P': P, 'E': E, 'M': M, 'L': L, 'N': N, 'NT': NT, 'grid': nested(GRID), 'examples': list(EXAMPLES),
            'splits': [s for s, _ in SPLITS], 'k0': K0, 'f_over': F_OVER, 's_k': nested(S_K), 'bias': {str(k + 1): v for k, v in BIAS.items()}, 'cases': {}}
    raw = {'P': P, 'E': E, 'M': M, 'L': L, 'N': N, 'NT': NT, 'grid': GRID.tolist(), 'lct_grid': LCT_GRID.tolist(), 'lct_k': LCT_K,
           'epochs': EPOCHS, 'patience': PATIENCE, 'bins': list(SBC_BINS), 'band_hist': BAND_HIST, 'band_curve': BAND_CURVE,
           's_k': S_K.tolist(), 'k0': K0, 'splits': {}}
    for sname, seed in SPLITS:
        S = make_split(seed)
        rs = {'theta_star': b64f64(S['theta_star']), 'ystar': b64f64(S['ystar']), 'z': b64f32(S['z']), 'refs': b64f64(S['refs']),
              'zemb': b64f64(S['zemb']), 'cls': S['cls'].tolist(), 'examples': {}}
        for ei, ex in enumerate(EXAMPLES):
            out, r, _ = compute(S, ex, ei)
            data['cases'][sname + '/' + ex] = out
            r['curves'] = out['curves']
            r['km'] = out['enc']['km']
            rs['examples'][ex] = r
            print('%-12s %-14s coverage dev %.3f (eps %.3f)  SBC outside %2d  TARP dev %.3f  reff %.2f  ARI %.3f  sil %.3f  info n %d  rep %.3f'
                  % (sname, ex, out['cov']['dev'], out['cov']['eps'], sum(d > out['sbc']['eps'] for d in out['sbc']['D']),
                     out['tarp']['dev'], out['enc']['reff'], out['enc']['ari'], out['enc']['sil'], out['info']['n'], out['rep']['log_ratio_median']))
        raw['splits'][sname] = rs
        data.setdefault('truth', {})[sname] = nested(S['theta_star'].T, 4)   # per parameter, the true values (recovery, colouring)
        if sname == 'test':                # the search's trials (illustrative): objective = held-out NLL, the refit trial its minimum
            trng = np.random.default_rng(seed + 99)
            nll0 = -float(np.mean(data['cases']['test/calibrated']['lp']['mean_members']))
            i = np.arange(N_TRIALS)
            obj = nll0 + 25.0 * np.exp(-i / 25.0) * trng.random(N_TRIALS) + 6.0 * trng.random(N_TRIALS)
            data['trials'] = {'obj': nested(obj), 'refit': int(np.argmin(np.round(obj, 3))) + 1}
            raw['trials'] = data['trials']
    with open(os.path.join(OUT, 'diag_data.json'), 'w') as fh:
        json.dump(data, fh, separators=(',', ':'))
    with open(os.path.join(OUT, 'diag_raw.json'), 'w') as fh:
        json.dump(raw, fh, separators=(',', ':'))
    print('written', os.path.join(OUT, 'diag_data.json'), os.path.getsize(os.path.join(OUT, 'diag_data.json')), 'bytes;',
          os.path.join(OUT, 'diag_raw.json'), os.path.getsize(os.path.join(OUT, 'diag_raw.json')), 'bytes')


if __name__ == '__main__':
    main()
