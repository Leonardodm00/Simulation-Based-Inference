"""The Embeddings layout's illustrative data (contract V10.3, V15): a seeded script that makes the arrays the frame's
steps compute from, the projections the frame cannot compute itself (t-SNE), and a REFERENCE of every number at the
default parameters, computed here in Python, independently of the frame's JavaScript, for the node check.

Usage: python3 emb_data.py [out_dir]   (default /home/claude/work/frames_d232/emb)
Writes  <out_dir>/data/emb_data.json  the frame's data (the generator inlines it as KIT_DATA)
        <out_dir>/data/emb_ref.json   the reference numbers (read by emb_check.js only)
Neither file is in the repository: re-run this script to regenerate them (seed 20261201; about three minutes).

What is made (ILLUSTRATIVE: no simulator, no encoder, no recording; the shapes are the project's):
  - an embedding space of dimension E = 32 (the tool's d_z), L2-normalised onto the unit sphere;
  - 800 held-out simulated windows with their 23 parameters in the prior's box (prior units, 0 = lower bound);
  - culture_01 (40 windows of 5.12 s, the open recording) and culture_02 (24 windows);
  - four examples: well specified, displaced in bulk, outside the support, collapsed embedding.
Projections of the pooled cloud P (every simulation and every real window), all with three components or more:
  - PCA: npe_misspec._project_2d "pca" extended to four components (SVD of the centred P);
  - contrast: axis 1 the normalised difference of the means (simulated minus real), axes 2 and 3 the two leading
    directions of P orthogonal to it (npe_misspec._project_2d "contrast", extended to a third axis);
  - t-SNE: sklearn.manifold.TSNE(n_components=3, init "pca", random_state seed) at perplexity 10, 30 and 50.
The reference (defaults: factors 0.25, 0.5, 1, 2, 4; 400 reference simulations; a null of 400; alpha 0.05; 200 null
draws, 8 picks, a 36 x 36 grid; k = 5 neighbours; trustworthiness at k = 10, perplexity 30) follows the pipeline:
npe_misspec.bandwidth_grid, mmd2_multiscale, _pvalue, _one_gate (R = 1), witness_function / witness_maps (field
"lift"), witness_null_map (the open recording the one group); gate_data.effective_rank; sklearn trustworthiness.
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
GRID, K_TRUST, K_NN = 36, 10, 5
PERPLEXITIES = (10, 30, 50)
W_BINS, W_SIZE = 256, 0.02
WIN_S = W_BINS * W_SIZE
RECS = [('culture_01', 'condition 1', 40), ('culture_02', 'condition 2', 24)]
EXAMPLES = ['well', 'bulk', 'support', 'collapsed']
COMBOS = [[0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]]
PLACEHOLDER = [('g_AMPA', 'g_{AMPA}', 'nS', [0.1, 2.0]), ('g_NMDA', 'g_{NMDA}', 'nS', [0.05, 1.0]), ('g_GABA_A', 'g_{GABA_A}', 'nS', [0.2, 4.0]),
               ('g_GABA_B', 'g_{GABA_B}', 'nS', [0.01, 0.5]), ('tau_AMPA', 'tau_{AMPA}', 'ms', [1.0, 5.0]), ('tau_NMDA', 'tau_{NMDA}', 'ms', [40.0, 150.0]),
               ('tau_GABA', 'tau_{GABA}', 'ms', [3.0, 15.0]), ('tau_m_e', 'tau_{m,e}', 'ms', [10.0, 40.0]), ('tau_m_i', 'tau_{m,i}', 'ms', [5.0, 20.0]),
               ('V_th', 'V_{th}', 'mV', [-58.0, -45.0]), ('V_reset', 'V_{reset}', 'mV', [-75.0, -55.0]), ('t_ref', 't_{ref}', 'ms', [1.0, 5.0]),
               ('E_L', 'E_{L}', 'mV', [-75.0, -60.0]), ('w_ee', 'w_{ee}', 'nS', [0.0, 1.5]), ('w_ei', 'w_{ei}', 'nS', [0.0, 2.0]),
               ('w_ie', 'w_{ie}', 'nS', [0.0, 3.0]), ('w_ii', 'w_{ii}', 'nS', [0.0, 3.0]), ('p_conn', 'p_{conn}', '', [0.02, 0.3]),
               ('d0_conn', 'd_{0}', 'um', [50.0, 500.0]), ('beta_conn', 'beta', '', [0.5, 3.0]), ('tau_adapt', 'tau_{w}', 'ms', [50.0, 1000.0]),
               ('b_adapt', 'b', 'pA', [0.0, 100.0]), ('I_bg', 'I_{bg}', 'pA', [0.0, 200.0])]


def sqdist(A, B):
    return np.maximum(np.sum(A ** 2, 1)[:, None] + np.sum(B ** 2, 1)[None, :] - 2.0 * A @ B.T, 0.0)


def ksum(A, B, bw):
    d = sqdist(A, B)
    return sum(np.exp(-d / (2.0 * s * s)) for s in bw)


def sign_fix(v):
    return v if v[np.argmax(np.abs(v))] >= 0 else -v


def spaces(P, n_sim):
    mean = P.mean(0)
    C = P - mean
    _, sv, Vt = np.linalg.svd(C, full_matrices=False)
    tot = float(np.sum(sv ** 2))
    Bp = np.stack([sign_fix(Vt[i]) for i in range(4)])
    delta = P[:n_sim].mean(0) - P[n_sim:].mean(0)
    a1 = delta / np.linalg.norm(delta)
    Cp = C - np.outer(C @ a1, a1)
    _, _, Vt2 = np.linalg.svd(Cp, full_matrices=False)
    Bc = np.stack([a1, sign_fix(Vt2[0]), sign_fix(Vt2[1])])
    out = {'mean': mean, 'tot': tot}
    for k, B in (('pca', Bp), ('contrast', Bc)):
        Y = C @ B.T
        out[k] = {'B': B, 'Y': Y, 'held': [float(np.sum(Y[:, i] ** 2) / tot) for i in range(B.shape[0])]}
    return out


def extent2(Y):
    lo, hi = Y[:, :2].min(0), Y[:, :2].max(0)
    pad = 0.06 * (hi - lo)
    return [float(lo[0] - pad[0]), float(hi[0] + pad[0]), float(lo[1] - pad[1]), float(hi[1] + pad[1])]


def grid_centres(ext, n):
    xs = ext[0] + (np.arange(n) + 0.5) * (ext[1] - ext[0]) / n
    ys = ext[2] + (np.arange(n) + 0.5) * (ext[3] - ext[2]) / n
    XX, YY = np.meshgrid(xs, ys)
    return np.stack([XX.ravel(), YY.ravel()], 1)


def effective_rank(z):
    x = z - z.mean(0)
    cov = x.T @ x / max(1, x.shape[0] - 1)
    ev = np.clip(np.linalg.eigvalsh(cov)[::-1], 0, None)
    s = ev.sum()
    return float(s * s / np.sum(ev * ev)), (ev / s).tolist()


def r5(x):
    if isinstance(x, dict):
        return {k: r5(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r5(v) for v in x]
    if isinstance(x, (float, np.floating)):
        x = float(x)
        return None if not np.isfinite(x) else (0.0 if x == 0 else float('%.6g' % x))
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def main():
    rng = np.random.default_rng(SEED)
    Q, _ = np.linalg.qr(rng.normal(size=(E, E)))
    A = Q[:, :8].T
    U_OFF = Q[:, 8:12].T
    c0 = 2.2 * Q[:, 12]
    scales = np.array([1.0, 0.8, 0.6, 0.45, 0.35, 0.25, 0.18, 0.12])

    def feats(th):
        f = np.stack([(th[:, 0] + th[:, 1]) - 1.0, 4 * th[:, 2] * th[:, 3] - 1.0, 2 * np.sin(np.pi * th[:, 4]) - 1.27,
                      2 * th[:, 5] - 1.0, 8 * (th[:, 6] - .5) * (th[:, 7] - .5), 3 * th[:, 8] ** 2 - 1.0,
                      2 * th[:, 9] - 1.0, 2 * th[:, 10] * th[:, 11] - .5], 1)
        return f / np.array([0.41, 0.53, 0.43, 0.58, 0.67, 0.89, 0.58, 0.44])

    def enc(th, noise, collapsed=False, shift=None):
        f = feats(th)
        zr = c0 + np.outer(f[:, 0], A[0]) + 0.012 * noise[:, :E] if collapsed else c0 + (f * scales) @ A + 0.05 * noise[:, :E]
        if shift is not None:
            zr = zr + shift
        return zr / np.linalg.norm(zr, axis=1, keepdims=True)

    theta = rng.uniform(size=(N_SIM, P_THETA))
    nz_sim = rng.normal(size=(N_SIM, E))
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
    null_draws = [rng.integers(0, pool_idx.size, size=400).tolist() for _ in RECS]
    picks = [rng.integers(0, n, size=N_PICKS).tolist() for (_, _, n) in RECS]
    bulk_shift = 2.2 * U_OFF[0] + 0.9 * A[2]
    sup_lo, sup_hi = 20, 28

    data = {'meta': {'E': E, 'n_sim': N_SIM, 'p': P_THETA, 'recs': [{'name': nm, 'n': n, 'T': round(n * WIN_S, 4)} for (nm, cd, n) in RECS],
                     'W': W_BINS, 'w_size': W_SIZE, 'win_s': WIN_S, 'seed': SEED, 'perplexities': list(PERPLEXITIES)},
            'theta': np.round(theta, 3).tolist(), 'fit_idx': fit_idx.tolist(), 'pool_idx': pool_idx.tolist(),
            'null_draws': null_draws, 'picks': picks, 'enc': {}, 'ex': {},
            # the loaded model's parameter table (GD11, D-241): PLACEHOLDER names in a simulator's style, a unit and a
            # prior range each; in the application these are read from the model file
            'model': {'name': 'cortical_9el_v2', 'file': 'cortical_9el_v2.sbibundle', 'member': 0, 'M': 5, 'placeholder': True,
                      'parameters': [{'id': n, 'name': n, 'symbol': sym, 'unit': u, 'range': rg} for (n, sym, u, rg) in PLACEHOLDER]}}
    ref = {'defaults': {'factors': list(FACTORS), 'n_ref': 400, 'n_null': 400, 'alpha': ALPHA, 'B': B_NULL, 'picks': N_PICKS,
                        'level': LEVEL, 'grid': GRID, 'k_nn': K_NN, 'k_trust': K_TRUST, 'perplexity': 30}, 'ex': {}}
    for ex in EXAMPLES:
        col = ex == 'collapsed'
        ek = 'collapsed' if col else 'main'
        z_sim = enc(theta, nz_sim, collapsed=col)
        if ek not in data['enc']:
            data['enc'][ek] = np.round(z_sim, 6).tolist()
        z_real = []
        for r, ((nm, cd, n), th, nzr) in enumerate(zip(RECS, real_th, real_nz)):
            sh = None
            if ex == 'bulk':
                sh = np.tile(bulk_shift, (n, 1))
            if ex == 'collapsed':
                sh = np.tile(0.6 * A[2] @ np.outer(A[0], A[0]), (n, 1))
            if ex == 'support' and r == 0:
                ramp = np.array([0.0] * sup_lo + [0.6, 0.95, 1.1, 1.15, 1.15, 1.1, 0.95, 0.6] + [0.0] * (n - sup_hi))
                sh = np.outer(ramp, 1.9 * A[1] + 1.7 * U_OFF[1])
            z_real.append(enc(th, nzr, collapsed=col, shift=sh))
        ZR = np.concatenate(z_real, 0)
        Pp = np.concatenate([z_sim, ZR], 0)
        SP = spaces(Pp, N_SIM)
        exd = {'enc': ek, 'real': [np.round(z, 6).tolist() for z in z_real], 'space': {}}
        for k in ('pca', 'contrast'):
            exd['space'][k] = {'sim': SP[k]['Y'][:N_SIM].tolist(), 'real': SP[k]['Y'][N_SIM:].tolist(), 'held': SP[k]['held'],
                               'mean': SP['mean'].tolist(), 'basis': SP[k]['B'][:2].tolist()}
        exr = {'space': {}, 'trust': {}, 'recs': []}
        for perp in PERPLEXITIES:
            Y = TSNE(n_components=3, perplexity=perp, init='pca', random_state=SEED).fit_transform(Pp)
            exd['space']['tsne%d' % perp] = {'sim': Y[:N_SIM].tolist(), 'real': Y[N_SIM:].tolist(), 'held': None}
            if perp == 30:
                exr['trust'] = {''.join(map(str, c)): float(trustworthiness(Pp, Y[:, c], n_neighbors=K_TRUST)) for c in COMBOS}
        for k in ('pca', 'contrast'):
            exr['space'][k] = {'held': SP[k]['held'], 'ext': extent2(SP[k]['Y'])}
        # bandwidths, the test, rank, neighbours, the witness and the null map (defaults)
        Pm = np.concatenate([z_sim, ZR], 0)
        iu = np.triu_indices(Pm.shape[0], k=1)
        med = float(np.median(np.sqrt(sqdist(Pm, Pm)[iu])))
        bw = np.array([med * f for f in FACTORS])
        exr['med'] = med
        r_sim, ev_sim = effective_rank(z_sim)
        exr['rank_sim'], exr['ev_sim'] = r_sim, ev_sim
        dss = sqdist(z_sim, z_sim)
        np.fill_diagonal(dss, np.inf)
        exr['nn_ref'] = float(np.median(np.sqrt(dss.min(1))))
        fit, pool = z_sim[fit_idx], z_sim[pool_idx]
        S = len(bw)
        kaa = ksum(fit, fit, bw).mean()
        t_null = kaa + S - 2.0 * ksum(pool, fit, bw).mean(1)
        for r, (nm, cd, n) in enumerate(RECS):
            zr = z_real[r]
            t = kaa + S - 2.0 * ksum(zr, fit, bw).mean(1)
            p = (np.sum(t_null[None, :] >= t[:, None], 1) + 1.0) / (t_null.size + 1.0)
            flag = p < ALPHA
            rr, ev_r = effective_rank(zr)
            d2 = sqdist(zr, z_sim)
            nn = [[[int(i), float(np.sqrt(d2[j, i]))] for i in np.argsort(d2[j], kind='stable')[:K_NN]] for j in range(n)]
            rec = {'t': t.tolist(), 'p': p.tolist(), 'flag': flag.tolist(), 'T': float(np.median(t)), 'p_group': float(np.median(p)),
                   'k_flag': int(flag.sum()), 'k_crit': int(sps.binom.ppf(1 - ALPHA, n, ALPHA)), 'null': t_null.tolist(),
                   'crit': float(np.quantile(t_null, 1 - ALPHA)), 'rank_real': rr, 'ev_real': ev_r, 'nn': nn, 'witness': {}}
            for k in ('pca', 'contrast'):
                B = SP[k]['B'][:2]
                ext = extent2(SP[k]['Y'])
                G = grid_centres(ext, GRID)
                Ql = SP['mean'] + G @ B
                Ql = Ql / np.linalg.norm(Ql, axis=1, keepdims=True)
                mu_fit_Q = ksum(Ql, fit, bw).mean(1)
                g = mu_fit_Q - ksum(Ql, zr, bw).mean(1)
                Pw = np.concatenate([pool, zr], 0)
                Yw = (Pw - SP['mean']) @ B.T
                Lw = SP['mean'] + Yw @ B
                resid = np.linalg.norm(Pw - Lw, axis=1)
                Lw = Lw / np.linalg.norm(Lw, axis=1, keepdims=True)
                g_pts = ksum(Pw, fit, bw).mean(1) - ksum(Pw, zr, bw).mean(1)
                g_lift = ksum(Lw, fit, bw).mean(1) - ksum(Lw, zr, bw).mean(1)
                rho = float(np.corrcoef(g_lift, g_pts)[0, 1])
                scope = (np.median(resid) / bw).tolist()
                s_sum = np.zeros(G.shape[0]); s_sq = np.zeros(G.shape[0]); Mneg = []; Mpos = []; ptn = []
                for b in null_draws[r][:B_NULL]:
                    zb = pool[b][None, :]
                    gb = mu_fit_Q - ksum(Ql, zb, bw)[:, 0]
                    s_sum += gb; s_sq += gb * gb
                    Mneg.append(float(np.max(-gb))); Mpos.append(float(np.max(gb)))
                    ptn.append(float(S - ksum(zb, fit, bw).mean()))
                obs = np.median(np.stack([mu_fit_Q - ksum(Ql, zr[[j]], bw)[:, 0] for j in picks[r]]), 0)
                gv = float(np.mean([ksum(zr[[j]], fit, bw).mean() - S for j in picks[r]]))
                null_mean = s_sum / B_NULL
                null_sd = np.sqrt(np.maximum(s_sq / B_NULL - null_mean ** 2, 0.0))
                floor = max(float(np.quantile(null_sd, SD_FLOOR_Q)), 1e-12)
                t_neg, t_pos = float(np.quantile(Mneg, LEVEL)), float(np.quantile(Mpos, LEVEL))
                pt_neg = float(np.quantile(ptn, LEVEL))
                rel = np.where(obs < 0, obs / t_neg, obs / t_pos)
                rec['witness'][k] = {'g': g.tolist(), 'rho': rho, 'scope': scope, 'faithful': bool(rho >= 0.9 and min(scope) <= 1.0),
                                     'obs': obs.tolist(), 'rel': rel.tolist(), 'Z': ((obs - null_mean) / np.maximum(null_sd, floor)).tolist(),
                                     't_neg': t_neg, 't_pos': t_pos, 'gv': gv, 'pt_neg': pt_neg, 'flag': bool(gv < -pt_neg),
                                     'n_neg': int(np.sum(obs < -t_neg)), 'n_pos': int(np.sum(obs > t_pos))}
            exr['recs'].append(rec)
        data['ex'][ex] = exd
        ref['ex'][ex] = exr
        w = exr['recs'][0]
        print('%-9s held pca %s | trust %s | r_eff %.2f | c01 p %.3f flags %d/%d | rho %.2f/%.2f | null map neg %d/%d' % (
            ex, [round(h, 2) for h in exr['space']['pca']['held']], {k: round(v, 3) for k, v in exr['trust'].items()}, r_sim,
            w['p_group'], w['k_flag'], w['k_crit'], w['witness']['pca']['rho'], w['witness']['contrast']['rho'],
            w['witness']['pca']['n_neg'], w['witness']['contrast']['n_neg']))
    os.makedirs(OUT + '/data', exist_ok=True)
    json.dump(r5(data), open(OUT + '/data/emb_data.json', 'w'), separators=(',', ':'))
    json.dump(r5(ref), open(OUT + '/data/emb_ref.json', 'w'), separators=(',', ':'))
    for f in ('emb_data.json', 'emb_ref.json'):
        print('written', OUT + '/data/' + f, os.path.getsize(OUT + '/data/' + f), 'bytes')


if __name__ == '__main__':
    main()
