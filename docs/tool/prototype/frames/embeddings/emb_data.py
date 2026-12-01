"""The Embeddings layout's illustrative data (contract V10.3): a seeded script that makes the arrays and computes
every number the frame draws, with the estimators the literature note (docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md,
section 3) and the project's pipeline name.

Usage: python3 emb_data.py [out_dir]   (default /home/claude/work/frames_d232/emb)
Writes  <out_dir>/emb_data.json  the numbers the frame inlines (gen_emb.py reads it)
        <out_dir>/emb_raw.json   the raw arrays, the splits and the random draws, for the node check (emb_check.js),
                                 which recomputes every number from them on its own
Neither file is in the repository: re-run this script to regenerate them (seed 20261201).

What is made (ILLUSTRATIVE: no simulator, no encoder, no recording; the shapes are the project's):
  - an embedding space of dimension E = 32 (the tool's d_z), L2-normalised onto the unit sphere as the encoder's
    last step does (the "z" space of hpc/npe_misspec.py);
  - 800 held-out simulated windows with their 23 parameters in the prior's box (shown in prior units, 0 = lower
    bound, 1 = upper bound: the parameters' names and units are the model file's, which these data do not have);
  - two recordings of real windows (W = 256 bins of 0.02 s, so 5.12 s a window): culture_01, 40 windows, and
    culture_02, 24 windows;
  - four examples: "well" (the windows inside the simulated cloud), "bulk" (every real window displaced: Mode 1 of
    docs/witness_interpretation.md sec. 3.5), "support" (a stretch of culture_01's windows outside the simulated
    support, the rest inside: Mode 2), "collapsed" (an encoder whose embedding has effective rank near 1).
Every estimator below is the pipeline's, cited by file and function of the SBI repository (hpc/...):
  - PCA and contrast planes, var_frac: npe_misspec._project_2d ("pca", "contrast"; SVD of the pooled cloud P);
  - t-SNE: sklearn.manifold.TSNE(perplexity 30, init "pca", random_state seed), as _project_2d; its fidelity:
    sklearn.manifold.trustworthiness at k = 10 neighbours;
  - kernel bandwidths: npe_misspec.bandwidth_grid (median pooled distance x 0.25, 0.5, 1, 2, 4);
  - the discrepancy: the biased squared MMD with the summed Gaussian kernel, npe_misspec.mmd2_multiscale; one window
    against the reference (fit) set, the null of single simulated windows from the disjoint pool, p = (#{null >= t}
    + 1) / (B + 1) (npe_misspec._pvalue); the recording's statistic and p-value are the medians over its windows
    (npe_misspec._one_gate: "median p over window choices", R = 1 recording);
  - the witness on a linear plane: npe_misspec.witness_function / witness_maps, field "lift" (the lifted grid
    re-normalised onto the sphere), g = mu_fit - mu_real summed over the bandwidths; slice fidelity rho and the
    off-plane residual in units of each bandwidth (docs/witness_interpretation.md eqs. 5, 6);
  - the null-referenced map: npe_misspec.witness_null_map with the open recording as the one group (B = 200 null
    draws from the pool, 8 window picks, sd floor at the 5 % quantile, family-wise 95 % thresholds t_neg, t_pos from
    the max statistic; the point-level verdict);
  - effective rank: gate_data.effective_rank (participation ratio of the covariance's eigenvalues);
  - nearest neighbours: Euclidean distance in the full embedding (the reasoning of the note; nothing in the code).
"""
import json
import os
import sys

import numpy as np
from scipy import stats as sps
from sklearn.manifold import TSNE, trustworthiness

SEED = 20261201
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/emb'
E, P_THETA, N_SIM = 32, 23, 800
FACTORS = (0.25, 0.5, 1.0, 2.0, 4.0)
ALPHA, B_NULL, N_PICKS, LEVEL, SD_FLOOR_Q = 0.05, 200, 8, 0.95, 0.05
GRID, DENS_GRID, K_TRUST, PERPLEXITY, K_NN = 36, 48, 10, 30.0, 5
W_BINS, W_SIZE = 256, 0.02
WIN_S = W_BINS * W_SIZE
RECS = [('culture_01', 'condition 1', 40), ('culture_02', 'condition 2', 24)]
EXAMPLES = ['well', 'bulk', 'support', 'collapsed']


def sqdist(A, B):
    return np.maximum(np.sum(A ** 2, 1)[:, None] + np.sum(B ** 2, 1)[None, :] - 2.0 * A @ B.T, 0.0)


def bandwidth_grid(A, B):
    """npe_misspec.bandwidth_grid: the median pooled pairwise distance times the factors (n < 1000: no subsample)."""
    Pp = np.concatenate([A, B], 0)
    iu = np.triu_indices(Pp.shape[0], k=1)
    med = float(np.median(np.sqrt(sqdist(Pp, Pp)[iu])))
    return med, np.array([med * f for f in FACTORS])


def ksum(A, B, bw):
    """The summed Gaussian kernel k_Sigma(a, b) = sum_s exp(-|a - b|^2 / (2 sigma_s^2)), as a matrix."""
    d = sqdist(A, B)
    return sum(np.exp(-d / (2.0 * s * s)) for s in bw)


def sign_fix(v):
    """A basis vector's sign: its component of largest magnitude positive (SVD leaves the sign free)."""
    return v if v[np.argmax(np.abs(v))] >= 0 else -v


def planes(P, n_sim):
    """npe_misspec._project_2d: "pca" and "contrast" on the pooled cloud P (simulated rows first)."""
    mean = P.mean(0)
    C = P - mean
    _, sv, Vt = np.linalg.svd(C, full_matrices=False)
    tot = float(np.sum(sv ** 2))
    Bp = np.stack([sign_fix(Vt[0]), sign_fix(Vt[1])])
    delta = P[:n_sim].mean(0) - P[n_sim:].mean(0)
    a1 = delta / np.linalg.norm(delta)
    Cp = C - np.outer(C @ a1, a1)
    _, _, Vt2 = np.linalg.svd(Cp, full_matrices=False)
    Bc = np.stack([a1, sign_fix(Vt2[0])])
    out = {}
    for k, B in (('pca', Bp), ('contrast', Bc)):
        Y = C @ B.T
        out[k] = {'B': B, 'Y': Y, 'var_frac': float(np.sum(Y ** 2) / tot)}
    out['mean'] = mean
    out['pcs'] = np.stack([sign_fix(Vt[i]) for i in range(4)])
    out['pc_frac'] = (sv[:4] ** 2 / tot).tolist()
    return out


def kde_grid(Y, ext, n):
    """Gaussian KDE of the simulated points on the plane (scipy.stats.gaussian_kde, Scott's factor n^(-1/6) for d = 2),
    at the centres of an n x n grid over ext = [x0, x1, y0, y1]; rows from y0 (bottom) up."""
    k = sps.gaussian_kde(Y.T)
    xs = ext[0] + (np.arange(n) + 0.5) * (ext[1] - ext[0]) / n
    ys = ext[2] + (np.arange(n) + 0.5) * (ext[3] - ext[2]) / n
    XX, YY = np.meshgrid(xs, ys)
    return k(np.vstack([XX.ravel(), YY.ravel()]))


def extent(Y):
    lo, hi = Y.min(0), Y.max(0)
    pad = 0.06 * (hi - lo)
    return [float(lo[0] - pad[0]), float(hi[0] + pad[0]), float(lo[1] - pad[1]), float(hi[1] + pad[1])]


def grid_centres(ext, n):
    xs = ext[0] + (np.arange(n) + 0.5) * (ext[1] - ext[0]) / n
    ys = ext[2] + (np.arange(n) + 0.5) * (ext[3] - ext[2]) / n
    XX, YY = np.meshgrid(xs, ys)
    return np.stack([XX.ravel(), YY.ravel()], 1)


def effective_rank(z):
    """gate_data.effective_rank: (sum ev)^2 / sum ev^2 on the covariance's eigenvalues; and the explained-variance ratios."""
    x = z - z.mean(0)
    cov = x.T @ x / max(1, x.shape[0] - 1)
    ev = np.clip(np.linalg.eigvalsh(cov)[::-1], 0, None)
    s = ev.sum()
    return float(s * s / np.sum(ev * ev)), (ev / s).tolist()


def r4(x):
    """Four significant digits (the frame's numbers; the check compares with a tolerance that allows for it)."""
    if isinstance(x, (list, tuple, np.ndarray)):
        return [r4(v) for v in x]
    x = float(x)
    return 0.0 if x == 0 or not np.isfinite(x) else float('%.4g' % x)


def main():
    rng = np.random.default_rng(SEED)
    # ---- the encoder's stand-in: 8 smooth features of theta on orthonormal directions, an offset, noise, the sphere
    Q, _ = np.linalg.qr(rng.normal(size=(E, E)))
    A = Q[:, :8].T                      # the directions the simulator's features use
    U_OFF = Q[:, 8:12].T                # directions no simulation uses (for the misspecified examples)
    c0 = 2.2 * Q[:, 12]                 # the offset: the cloud is a cap of the sphere
    scales = np.array([1.0, 0.8, 0.6, 0.45, 0.35, 0.25, 0.18, 0.12])

    def feats(th):
        f = np.stack([(th[:, 0] + th[:, 1]) - 1.0, 4 * th[:, 2] * th[:, 3] - 1.0, 2 * np.sin(np.pi * th[:, 4]) - 1.27,
                      2 * th[:, 5] - 1.0, 8 * (th[:, 6] - .5) * (th[:, 7] - .5), 3 * th[:, 8] ** 2 - 1.0,
                      2 * th[:, 9] - 1.0, 2 * th[:, 10] * th[:, 11] - .5], 1)
        return f / np.array([0.41, 0.53, 0.43, 0.58, 0.67, 0.89, 0.58, 0.44])

    def enc(th, noise, collapsed=False, shift=None):
        f = feats(th)
        if collapsed:
            zr = c0 + np.outer(f[:, 0], A[0]) + 0.012 * noise[:, :E]
        else:
            zr = c0 + (f * scales) @ A + 0.05 * noise[:, :E]
        if shift is not None:
            zr = zr + shift
        return zr / np.linalg.norm(zr, axis=1, keepdims=True)

    theta = rng.uniform(size=(N_SIM, P_THETA))
    nz_sim = rng.normal(size=(N_SIM, E))
    # the real windows: a culture's parameters, slowly drifting over the recording (AR(1) per parameter)
    real_th, real_nz = [], []
    centres = [np.clip(rng.beta(4, 4, P_THETA), 0.05, 0.95), np.clip(rng.beta(4, 4, P_THETA), 0.05, 0.95)]
    for (name, cond, n), cth in zip(RECS, centres):
        d = np.zeros((n, P_THETA))
        for j in range(1, n):
            d[j] = 0.85 * d[j - 1] + 0.035 * rng.normal(size=P_THETA)
        real_th.append(np.clip(cth + d + 0.02 * rng.normal(size=(n, P_THETA)), 0, 1))
        real_nz.append(rng.normal(size=(n, E)))
    perm = rng.permutation(N_SIM)
    fit_idx, pool_idx = np.sort(perm[:N_SIM // 2]), np.sort(perm[N_SIM // 2:])
    null_draws = [rng.integers(0, pool_idx.size, size=B_NULL).tolist() for _ in RECS]   # one pool point a draw (R = 1)
    picks = [rng.integers(0, n, size=N_PICKS).tolist() for (_, _, n) in RECS]
    bulk_shift = 2.2 * U_OFF[0] + 0.9 * A[2]
    sup_lo, sup_hi = 20, 28            # culture_01's windows 21..28 (1-based) leave the support

    data = {'meta': {'E': E, 'n_sim': N_SIM, 'n_fit': int(fit_idx.size), 'n_pool': int(pool_idx.size), 'p': P_THETA,
                     'recs': [{'name': nm, 'cond': cd, 'n': n, 'T': round(n * WIN_S, 4)} for (nm, cd, n) in RECS],
                     'W': W_BINS, 'w_size': W_SIZE, 'win_s': WIN_S, 'alpha': ALPHA, 'factors': list(FACTORS), 'B': B_NULL,
                     'picks': N_PICKS, 'level': LEVEL, 'k_trust': K_TRUST, 'perplexity': PERPLEXITY, 'k_nn': K_NN,
                     'grid': GRID, 'dens_grid': DENS_GRID, 'seed': SEED},
            'theta': np.round(theta, 3).tolist(), 'ex': {}}
    raw = {'seed': SEED, 'fit_idx': fit_idx.tolist(), 'pool_idx': pool_idx.tolist(), 'null_draws': null_draws, 'picks': picks,
           'theta': theta.tolist(), 'ex': {}}
    for ex in EXAMPLES:
        col = ex == 'collapsed'
        z_sim = enc(theta, nz_sim, collapsed=col)
        z_real = []
        for r, ((nm, cd, n), th, nzr) in enumerate(zip(RECS, real_th, real_nz)):
            sh = None
            if ex == 'bulk':
                sh = np.tile(bulk_shift, (n, 1))
            if ex == 'collapsed':               # the bulk-displaced windows, seen by an encoder that keeps one direction only
                sh = np.tile(0.6 * A[2] @ np.outer(A[0], A[0]), (n, 1))
            if ex == 'support' and r == 0:
                sh = np.zeros((n, E))
                ramp = np.array([0.0] * sup_lo + [0.6, 0.95, 1.1, 1.15, 1.15, 1.1, 0.95, 0.6] + [0.0] * (n - sup_hi))
                sh += np.outer(ramp, 1.9 * A[1] + 1.7 * U_OFF[1])
            z_real.append(enc(th, nzr, collapsed=col, shift=sh))
        ZR = np.concatenate(z_real, 0)
        Pp = np.concatenate([z_sim, ZR], 0)
        PL = planes(Pp, N_SIM)
        med, bw = bandwidth_grid(z_sim, ZR)
        tsne = TSNE(n_components=2, perplexity=PERPLEXITY, init='pca', random_state=SEED).fit_transform(Pp)
        trust = float(trustworthiness(Pp, tsne, n_neighbors=K_TRUST))
        exd = {'med': med, 'bw': bw.tolist(), 'planes': {}, 'recs': []}
        for k in ('pca', 'contrast', 'tsne'):
            Y = PL[k]['Y'] if k != 'tsne' else tsne
            ext = extent(Y)
            dens = kde_grid(Y[:N_SIM], ext, DENS_GRID)
            exd['planes'][k] = {'ext': ext, 'var_frac': PL[k]['var_frac'] if k != 'tsne' else None,
                                'trust': trust if k == 'tsne' else None, 'dens': dens.tolist(), 'real': Y[N_SIM:].tolist(),
                                'sim': Y[:N_SIM].tolist()}
        C = Pp - PL['mean']
        exd['pcs'] = {'frac': PL['pc_frac'], 'sim': (C[:N_SIM] @ PL['pcs'].T).tolist(), 'real': (C[N_SIM:] @ PL['pcs'].T).tolist()}
        dss = sqdist(z_sim, z_sim)
        np.fill_diagonal(dss, np.inf)
        exd['nn_ref'] = float(np.median(np.sqrt(dss.min(1))))       # the simulations' median distance to their nearest simulation
        r_sim, ev_sim = effective_rank(z_sim)
        exd['rank_sim'] = r_sim
        exd['ev_sim'] = ev_sim
        fit, pool = z_sim[fit_idx], z_sim[pool_idx]
        S = len(bw)
        kaa = ksum(fit, fit, bw).mean()
        t_null = kaa + S - 2.0 * ksum(pool, fit, bw).mean(1)              # mmd2_multiscale({pool_b}, fit)
        off = 0
        for r, (nm, cd, n) in enumerate(RECS):
            zr = z_real[r]
            t = kaa + S - 2.0 * ksum(zr, fit, bw).mean(1)                 # mmd2_multiscale({z_j}, fit)
            p = (np.sum(t_null[None, :] >= t[:, None], 1) + 1.0) / (t_null.size + 1.0)
            flag = p < ALPHA
            k_crit = int(sps.binom.ppf(1 - ALPHA, n, ALPHA))
            rr, ev_r = effective_rank(zr)
            nn = []
            d2 = sqdist(zr, z_sim)
            for j in range(n):
                o = np.argsort(d2[j], kind='stable')[:K_NN]
                nn.append([[int(i), float(np.sqrt(d2[j, i]))] for i in o])
            rec = {'t': t.tolist(), 'p': p.tolist(), 'flag': flag.tolist(), 'T': float(np.median(t)), 'p_group': float(np.median(p)),
                   'k_flag': int(flag.sum()), 'k_crit': k_crit, 'null': t_null.tolist(), 'crit': float(np.quantile(t_null, 1 - ALPHA)),
                   'rank_real': rr, 'ev_real': ev_r, 'nn': nn, 'witness': {}}
            for k in ('pca', 'contrast'):
                B = PL[k]['B']
                ext = exd['planes'][k]['ext']
                G = grid_centres(ext, GRID)
                Ql = PL["mean"] + G @ B
                Ql = Ql / np.linalg.norm(Ql, axis=1, keepdims=True)
                mu_fit_Q = ksum(Ql, fit, bw).mean(1)
                g = mu_fit_Q - ksum(Ql, zr, bw).mean(1)
                # slice fidelity over the pooled plotted rows of this recording: the pool (evaluated simulated rows) and its windows
                Pw = np.concatenate([pool, zr], 0)
                Yw = (Pw - PL['mean']) @ B.T
                Lw = PL["mean"] + Yw @ B
                resid = np.linalg.norm(Pw - Lw, axis=1)
                Lw = Lw / np.linalg.norm(Lw, axis=1, keepdims=True)
                g_pts = ksum(Pw, fit, bw).mean(1) - ksum(Pw, zr, bw).mean(1)
                g_lift = ksum(Lw, fit, bw).mean(1) - ksum(Lw, zr, bw).mean(1)
                rho = float(np.corrcoef(g_lift, g_pts)[0, 1])
                scope = (np.median(resid) / bw).tolist()
                faithful = bool(rho >= 0.9 and min(scope) <= 1.0)
                # the null-referenced map (witness_null_map, the open recording the one group)
                s_sum = np.zeros(G.shape[0]); s_sq = np.zeros(G.shape[0]); Mneg = []; Mpos = []; ptn = []
                for b in null_draws[r]:
                    zb = pool[b][None, :]
                    gb = mu_fit_Q - ksum(Ql, zb, bw)[:, 0]
                    s_sum += gb; s_sq += gb * gb
                    Mneg.append(float(np.max(-gb))); Mpos.append(float(np.max(gb)))
                    ptn.append(float(S - ksum(zb, fit, bw).mean()))      # max(-gp) with gp = mu_fit(arm) - mu_arm(arm)
                null_mean = s_sum / B_NULL
                null_sd = np.sqrt(np.maximum(s_sq / B_NULL - null_mean ** 2, 0.0))
                obs = np.median(np.stack([mu_fit_Q - ksum(Ql, zr[[j]], bw)[:, 0] for j in picks[r]]), 0)
                gv = float(np.mean([ksum(zr[[j]], fit, bw).mean() - S for j in picks[r]]))
                floor = max(float(np.quantile(null_sd, SD_FLOOR_Q)), 1e-12)
                mask = null_sd < floor
                Z = (obs - null_mean) / np.maximum(null_sd, floor)
                t_neg, t_pos = float(np.quantile(Mneg, LEVEL)), float(np.quantile(Mpos, LEVEL))
                pt_neg = float(np.quantile(ptn, LEVEL))
                rec['witness'][k] = {'g': g.tolist(), 'rho': rho, 'scope': scope, 'faithful': faithful, 'obs': obs.tolist(),
                                     'Z': np.where(mask, np.nan, Z).tolist(), 't_neg': t_neg, 't_pos': t_pos, 'gv': gv,
                                     'pt_neg': pt_neg, 'flag': bool(gv < -pt_neg),
                                     'n_neg': int(np.sum(obs < -t_neg)), 'n_pos': int(np.sum(obs > t_pos))}
            exd['recs'].append(rec)
            off += n
        data['ex'][ex] = exd
        raw['ex'][ex] = {'z_sim': z_sim.tolist(), 'z_real': [z.tolist() for z in z_real], 'tsne': tsne.tolist()}
        w = exd['recs'][0]
        print('%-9s med %.3f | var pca %.2f contrast %.2f trust %.3f | r_eff sim %.2f real %.2f | c01 T %.4g p %.3f flags %d/%d '
              '(crit %d) | c02 p %.3f flags %d | rho pca %.2f con %.2f | null-map pca neg %d pos %d flag %s'
              % (ex, med, exd['planes']['pca']['var_frac'], exd['planes']['contrast']['var_frac'], trust, r_sim, w['rank_real'],
                 w['T'], w['p_group'], w['k_flag'], 40, w['k_crit'], exd['recs'][1]['p_group'], exd['recs'][1]['k_flag'],
                 w['witness']['pca']['rho'], w['witness']['contrast']['rho'], w['witness']['pca']['n_neg'],
                 w['witness']['pca']['n_pos'], w['witness']['pca']['flag']))
    os.makedirs(OUT, exist_ok=True)

    def compact(o):
        if isinstance(o, dict):
            return {k: compact(v) for k, v in o.items()}
        if isinstance(o, list):
            return [compact(v) for v in o]
        if isinstance(o, float):
            return None if not np.isfinite(o) else r4(o)
        return o
    with open(OUT + '/emb_data.json', 'w') as f:
        json.dump(compact(data), f, separators=(',', ':'))
    with open(OUT + '/emb_raw.json', 'w') as f:
        json.dump(raw, f, separators=(',', ':'))
    print('written', OUT + '/emb_data.json', os.path.getsize(OUT + '/emb_data.json'), 'bytes;', OUT + '/emb_raw.json',
          os.path.getsize(OUT + '/emb_raw.json'), 'bytes')


if __name__ == '__main__':
    main()
