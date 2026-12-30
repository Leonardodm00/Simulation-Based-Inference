"""The Embeddings layout's illustrative data (contract V10.3, V15): a seeded script that makes the arrays the frame's
steps compute from, the projections the frame cannot compute itself (t-SNE), and a REFERENCE of every number at the
default parameters, computed here in Python, independently of the frame's JavaScript, for the node check.

Usage: python3 emb_data.py [out_dir] [--pipeline]   (default out_dir /home/claude/work/frames_d232/emb)
Writes  <out_dir>/data/emb_data.json  the frame's data (the generator inlines it as KIT_DATA)
        <out_dir>/data/emb_ref.json   the reference numbers (read by emb_check.js only)
Neither file is in the repository: re-run this script to regenerate them (seed 20261201; about three minutes).
--pipeline: every quantity that the engine takes from the pipeline is computed a second time by the pipeline's own functions
(hpc/npe_misspec.py, hpc/pipeline/evaluation/, sbitool/embeddings.py) on the same embeddings and compared (relative 1e-9).

What is made (ILLUSTRATIVE: no simulator, no encoder, no recording; the shapes are the project's):
  - an embedding space of dimension d = 32 (the tool's d_z), L2-normalised onto the unit sphere;
  - 800 held-out simulated windows with their 23 parameters in the prior's box (prior units, 0 = lower bound): 400 the
    reference set Z_ref, 400 the null set Z_null (the engine's third set, Z_rank, is empty here);
  - culture_01 (4 subregions x 10 windows of 5.12 s, the open recording) and culture_02 (4 x 6, of which the first subregion is
    discarded and one electrode left out in Processing: 3 x 6 windows are left, of S2, S3 and S4);
  - four examples: well specified, displaced in bulk, outside the support (windows 1 to 8 of culture_01's third subregion),
    collapsed embedding.
Of each recording, under the engine's names (meta.recs): `subregion`, per window the index of its subregion in the recording's
partition BEFORE any removal (from 0; shown as S1, S2, ...); `centres`, the centre electrode of each subregion that is left, in that
order; `dropped`, the centres of those discarded; `excluded`, the electrodes left out.
As the engine does (sbitool/embeddings.py), for EACH recording with the simulations alone, P = [Z_sim; Z_real] - mean:
  - PCA: the four leading right singular vectors of P, each with its largest entry positive;
  - contrast: axis 1 the normalised difference of the means (simulated minus real), axes 2 and 3 the two leading
    directions of P orthogonal to it;
  - t-SNE: sklearn.manifold.TSNE(n_components=3, init "pca", random_state seed) at perplexity 10, 20, 30, 40 and 50;
  - the OTHER recording's windows on those linear axes (overlay).
The witness and the null map have a plane of their own (npe_misspec.witness_heatmaps, witness_null_map): Z_null is split at
random into halves; the plane (PCA or contrast, two axes, signs as the decomposition gives them) is fitted on the second half
and the recording; the field's grid covers the 0.5 % to 99.5 % quantile range of those points plus 6 % on each side.
The reference (defaults: factors 0.25, 0.5, 1, 2, 4 times the median distance among the reference embeddings alone; 400
reference simulations; a null of 400; alpha 0.05; 200 null draws, 8 picks, a 36 x 36 grid; k = 5 neighbours; trustworthiness at
k = 10, perplexity 30) follows npe_misspec.bandwidth_grid, mmd2_multiscale, _pvalue, _one_gate (R = 1 and R = 4),
witness_function, witness_heatmaps (field "lift"), witness_null_map (the recording as one group); ev_rec_metrics.gate_size;
joint_diagnostics.effective_rank; sklearn's trustworthiness. The random draws are those the engine makes with seed 0 at the
defaults, so that --pipeline compares the same numbers.
"""
import json
import os
import sys

import numpy as np
from scipy import stats as sps
from sklearn.manifold import TSNE, trustworthiness

SEED = 20261201
PIPELINE = '--pipeline' in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = ARGS[0] if ARGS else '/home/claude/work/frames_d232/emb'
E, P_THETA, N_SIM = 32, 23, 800
FACTORS = (0.25, 0.5, 1.0, 2.0, 4.0)
ALPHA, B_NULL, N_PICKS, LEVEL = 0.05, 200, 8, 0.95
GROUP_NULL, GROUP_PICKS, SIZE_LEVEL = 500, 20, 0.95     # sbitool/embeddings.py GROUP_NULL_DRAWS, GROUP_CHOICES, SIZE_LEVEL
CLIP, PAD = 0.005, 0.06                                # npe_misspec._view_window
GRID, K_TRUST, K_NN = 36, 10, 5
PERPLEXITIES = (10, 20, 30, 40, 50)
W_BINS, W_SIZE = 256, 0.02
WIN_S = W_BINS * W_SIZE
N_SUB, N_TIMES = 4, (10, 6)  # subregions; windows in time of the two recordings (their names come from the kit's illustrative project)
# what each recording's partition is and what Processing has set aside of it: the centre electrode of each subregion (numbers of a
# 48-column array), the indices of those discarded, the electrodes left out (block V4b)
CENTRES = ((197, 202, 343, 442), (197, 202, 343, 442))
GONE, EXCLUDED = ((), (0,)), ((), (250,))
KEPT = tuple([c for c in range(N_SUB) if c not in g] for g in GONE)
N_WINDOWS = tuple(len(c) * k for c, k in zip(KEPT, N_TIMES))
EXAMPLES = ['well', 'bulk', 'support', 'collapsed']
COMBOS = [[0], [1], [2], [0, 1], [0, 2], [1, 2], [0, 1, 2]]
# the frames' ONE placeholder model (D-241, GD11): the kit's placeholder_model.json, read through kit_build; no table here
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared', 'kit'))
import kit_build  # noqa: E402
MODEL = kit_build.placeholder_model()
# U4: the recordings, their batch and the model file come from the kit's illustrative project
PROJECT = kit_build.illustrative_project()
SUBJECTS = kit_build.subject_options()[:len(N_WINDOWS)]  # the first recordings of the first batch (culture_01, culture_02 in DIV21)
RECS = [(o['id'], 'condition %d' % (i + 1), n) for i, (o, n) in enumerate(zip(SUBJECTS, N_WINDOWS))]
assert len(MODEL['parameters']) == P_THETA


def sqdist(A, B):
    return np.maximum(np.sum(A ** 2, 1)[:, None] + np.sum(B ** 2, 1)[None, :] - 2.0 * A @ B.T, 0.0)


def ksum(A, B, bw):
    d = sqdist(A, B)
    return sum(np.exp(-d / (2.0 * s * s)) for s in bw)


def sign_fix(v):
    return v if v[np.argmax(np.abs(v))] >= 0 else -v


def axes_of(P, n_sim, signed, n_pca, n_con):
    """(mean, {space: axes}): the PCA and the contrast axes of the pooled rows P, the first n_sim simulated."""
    mean = P.mean(0)
    C = P - mean
    fix = sign_fix if signed else (lambda v: v)
    Vt = np.linalg.svd(C, full_matrices=False)[2]
    delta = P[:n_sim].mean(0) - P[n_sim:].mean(0)
    a1 = delta / np.linalg.norm(delta)
    Vt2 = np.linalg.svd(C - np.outer(C @ a1, a1), full_matrices=False)[2]
    return mean, {'pca': np.stack([fix(Vt[i]) for i in range(n_pca)]), 'contrast': np.stack([a1] + [fix(Vt2[i]) for i in range(n_con - 1)])}


def view_window(Y):
    lo, hi = np.quantile(Y, CLIP, axis=0), np.quantile(Y, 1.0 - CLIP, axis=0)
    pad = PAD * (hi - lo)
    return [float(lo[0] - pad[0]), float(hi[0] + pad[0]), float(lo[1] - pad[1]), float(hi[1] + pad[1])]


def grid_points(ext, n):
    XX, YY = np.meshgrid(np.linspace(ext[0], ext[1], n), np.linspace(ext[2], ext[3], n))
    return np.stack([XX.ravel(), YY.ravel()], 1)


def unit(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def size_band(alpha, n_null):
    """gate_size: the per-window share a calibrated gate flags, its central interval over the null's own draw."""
    k = max(int(np.ceil(alpha * (n_null + 1) - 1e-9)) - 1, 0)
    return [float(q) for q in sps.beta.ppf([(1 - SIZE_LEVEL) / 2, (1 + SIZE_LEVEL) / 2], k, n_null + 1 - k)] if k else None


def draws(n_rec, n_sub):
    """The engine's random draws (numpy default_rng(0)): the witness's split of the null set, the null map's draws and picks,
    the group test's. The draws past the defaults' 200 are this script's own."""
    rng = np.random.default_rng(0)
    perm = rng.permutation(N_SIM // 2)
    half = N_SIM // 4
    nd = [int(rng.choice(N_SIM // 2 - half, size=1, replace=False)[0]) for _ in range(B_NULL)]
    picks = [int(rng.integers(0, n_rec)) for _ in range(N_PICKS)]
    more = np.random.default_rng(SEED + 1).integers(0, N_SIM // 2 - half, size=B_NULL).tolist()
    g = np.random.default_rng(0)
    gn = [g.choice(N_SIM // 2, size=n_sub, replace=False).tolist() for _ in range(GROUP_NULL)]
    gp = [[int(g.integers(0, n_rec // n_sub)) for _ in range(n_sub)] for _ in range(GROUP_PICKS)]
    return perm.tolist(), nd + more, picks, gn, gp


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


def against_pipeline(what, z_sim, fit, pool, zr, sub, by, rec, exr):
    """The same numbers from the pipeline's functions, as sbitool/embeddings.py calls them."""
    import tempfile
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5)))
    from sbitool import embeddings as E
    NM = E._pipeline().npe_misspec

    def same(a, b, name):
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        assert a.shape == b.shape and np.max(np.abs(a - b)) <= 1e-9 * max(1.0, float(np.max(np.abs(b)))), (what, name, a.shape, b.shape)
    ax = E.linear_axes(z_sim, zr)
    C = np.concatenate([z_sim, zr]) - ax['mean']
    for k in ('pca', 'contrast'):
        same(by[k]['sim'] + by[k]['real'], C @ ax[k + '_axes'].T, k)
    a, s = E.discrepancy(fit, pool, zr, sub, list(FACTORS), ALPHA)
    same(rec['t'], a['t'], 't'); same(rec['p'], a['p'], 'p'); same(rec['null'], a['t_null'], 'null')
    same([exr['med'], rec['T'], rec['p_one'], rec['p_group'], rec['k_flag'], rec['k_crit'], rec['crit']] + rec['size'],
         [s[k] for k in ('med', 'T', 'p_one', 'p_group', 'k_flag', 'k_crit', 'crit', 'size_lo', 'size_hi')], 'test')
    bw = a['bandwidths']
    with tempfile.TemporaryDirectory() as tmp:
        with np.load(NM.witness_heatmaps(pool, zr, tmp, bandwidths=bw, methods=('pca', 'contrast'), field='lift', grid=GRID, seed=0, n_fit_max=400)['arrays']) as f:
            for k in ('pca', 'contrast'):
                w = rec['witness'][k]
                same(w['g'], f[k + '_field_sum'].ravel(), k + ' field'); same(by['plane'][k]['real'], f[k + '_coords'][-len(zr):], k + ' places')
                same([w['rho'], w['var_frac']] + w['scope'], [float(f[k + '_rho_sum']), float(f[k + '_var_frac'])] + f[k + '_resid_over_sigma'].tolist(), k + ' fidelity')
        for k in ('pca', 'contrast'):
            w = rec['witness'][k]
            res = NM.witness_null_map(pool, zr, tmp, groups=np.zeros(len(zr), dtype=int), method=k, bandwidths=bw, n_null=B_NULL, grid=GRID, level=LEVEL, seed=0, n_fit_max=400)[0]
            same(w['obs'], res.obs, k + ' observed'); same([w['t_neg'], w['t_pos'], w['gv'], w['pt_neg']], [res.t_neg, res.t_pos, res.group_v[0], res.point_t_neg], k + ' null map')
    print('  equal to the pipeline\'s functions: ' + what)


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
    for r, cth in enumerate(centres):
        n = N_SUB * N_TIMES[r]                        # every window of the partition; those of a discarded subregion then go
        left = np.isin(np.repeat(np.arange(N_SUB), N_TIMES[r]), KEPT[r])
        d = np.zeros((n, P_THETA))
        for j in range(1, n):
            d[j] = 0.85 * d[j - 1] + 0.035 * rng.normal(size=P_THETA)
        real_th.append(np.clip(cth + d + 0.02 * rng.normal(size=(n, P_THETA)), 0, 1)[left])
        real_nz.append(rng.normal(size=(n, E))[left])
    perm = rng.permutation(N_SIM)
    fit_idx, pool_idx = np.sort(perm[:N_SIM // 2]), np.sort(perm[N_SIM // 2:])
    DR = [draws(n, len(k)) for (_, _, n), k in zip(RECS, KEPT)]
    SUB = [np.repeat(k, t) for k, t in zip(KEPT, N_TIMES)]
    bulk_shift = 2.2 * U_OFF[0] + 0.9 * A[2]
    sup_lo, sup_hi = 20, 28

    recs = [{'name': nm, 'n': n, 'T': round(t * WIN_S, 4), 'subregion': sub.tolist(), 'centres': [ce[c] for c in k], 'dropped': [ce[c] for c in g], 'excluded': list(x)}
            for (nm, cd, n), t, sub, ce, k, g, x in zip(RECS, N_TIMES, SUB, CENTRES, KEPT, GONE, EXCLUDED)]
    data = {'meta': {'subjects': SUBJECTS, 'E': E, 'n_sim': N_SIM, 'p': P_THETA, 'recs': recs,
                     'W': W_BINS, 'w_size': W_SIZE, 'win_s': WIN_S, 'seed': SEED, 'perplexities': list(PERPLEXITIES)},
            'theta': np.round(theta, 3).tolist(), 'fit_idx': fit_idx.tolist(), 'pool_idx': pool_idx.tolist(),
            'split': DR[0][0], 'null_draws': [q[1] for q in DR], 'picks': [q[2] for q in DR], 'group_null': [q[3] for q in DR], 'group_picks': [q[4] for q in DR],
            'enc': {}, 'ex': {},
            # the loaded model's parameter table (GD11, D-241): the frames' one placeholder model (the kit's
            # placeholder_model.json); in the application it is read from the model file
            'model': {'name': MODEL['name'], 'file': os.path.basename(PROJECT['model']['file']), 'member': 0, 'M': 5, 'placeholder': True,
                      'parameters': MODEL['parameters']}}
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
        exd = {'enc': ek, 'real': [np.round(z, 6).tolist() for z in z_real], 'by': []}
        fit, pool = z_sim[fit_idx], z_sim[pool_idx]
        r_sim, ev_sim = effective_rank(z_sim)
        dss = sqdist(z_sim, z_sim)
        np.fill_diagonal(dss, np.inf)
        med = float(np.median(np.sqrt(sqdist(fit, fit)[np.triu_indices(fit.shape[0], k=1)])))   # the reference embeddings alone
        bw = np.array([med * f for f in FACTORS])
        exr = {'med': med, 'rank_sim': r_sim, 'ev_sim': ev_sim, 'nn_ref': float(np.median(np.sqrt(dss.min(1)))), 'recs': []}
        S = len(bw)
        kaa = ksum(fit, fit, bw).mean()
        t_null = kaa + S - 2.0 * ksum(pool, fit, bw).mean(1)
        split = np.array(DR[0][0])
        w_fit, w_ev = pool[np.sort(split[:N_SIM // 4])], pool[np.sort(split[N_SIM // 4:])]
        for r, (nm, cd, n) in enumerate(RECS):
            zr = z_real[r]
            by, rec = {}, {'space': {}, 'trust': {}, 'witness': {}}
            # the map's spaces: this recording with the simulations
            Pp = np.concatenate([z_sim, zr], 0)
            mean, AX = axes_of(Pp, N_SIM, True, 4, 3)
            C = Pp - mean
            tot = float(np.sum(C ** 2))
            for k in ('pca', 'contrast'):
                Y = C @ AX[k].T
                held = [float(q) for q in np.sum(Y ** 2, 0) / tot]
                by[k] = {'sim': Y[:N_SIM].tolist(), 'real': Y[N_SIM:].tolist(), 'held': held, 'over': ((z_real[1 - r] - mean) @ AX[k].T).tolist()}
                rec['space'][k] = {'held': held}
            for perp in PERPLEXITIES:
                Y = TSNE(n_components=3, perplexity=perp, init='pca', random_state=SEED).fit_transform(C)
                by['tsne%d' % perp] = {'sim': Y[:N_SIM].tolist(), 'real': Y[N_SIM:].tolist(), 'held': None}
                if perp == 30:
                    rec['trust'] = {''.join(map(str, c)): float(trustworthiness(C, Y[:, c], n_neighbors=K_TRUST)) for c in COMBOS}
            # the test, both forms
            t = kaa + S - 2.0 * ksum(zr, fit, bw).mean(1)
            p = (np.sum(t_null[None, :] >= t[:, None], 1) + 1.0) / (t_null.size + 1.0)
            flag = p < ALPHA
            sub, kept = SUB[r], KEPT[r]

            def mmd_group(rows):
                return kaa + ksum(rows, rows, bw).mean() - 2.0 * ksum(rows, fit, bw).mean()
            g_null = np.array([mmd_group(pool[q]) for q in DR[r][3]])
            g_mmd = np.array([mmd_group(zr[[np.flatnonzero(sub == c)[q[i]] for i, c in enumerate(kept)]]) for q in DR[r][4]])
            g_p = np.array([(1.0 + np.sum(g_null >= v)) / (1.0 + g_null.size) for v in g_mmd])
            rr, ev_r = effective_rank(zr)
            d2 = sqdist(zr, z_sim)
            nn = [[[int(i), float(np.sqrt(d2[j, i]))] for i in np.argsort(d2[j], kind='stable')[:K_NN]] for j in range(n)]
            rec.update({'t': t.tolist(), 'p': p.tolist(), 'flag': flag.tolist(), 'T': float(np.median(t)), 'p_one': float(np.median(p)), 'p_group': float(np.median(g_p)),
                        'k_flag': int(flag.sum()), 'k_crit': int(sps.binom.ppf(1 - ALPHA, n, ALPHA)), 'size': size_band(ALPHA, t_null.size), 'null': t_null.tolist(),
                        'crit': float(np.quantile(t_null, 1 - ALPHA)), 'rank_real': rr, 'ev_real': ev_r, 'nn': nn})
            # the witness and the null map, on their own plane
            Pw = np.concatenate([w_ev, zr], 0)
            m2, AX2 = axes_of(Pw, w_ev.shape[0], False, 2, 2)
            by['plane'] = {}
            for k in ('pca', 'contrast'):
                B = AX2[k]
                Yw = (Pw - m2) @ B.T
                ext = view_window(Yw)
                var = float(np.sum(Yw ** 2) / np.sum((Pw - m2) ** 2))
                by['plane'][k] = {'mean': m2.tolist(), 'basis': B.tolist(), 'real': Yw[w_ev.shape[0]:].tolist(), 'ext': ext, 'var_frac': var}
                Ql = unit(m2 + grid_points(ext, GRID) @ B)
                mu_fit_Q = ksum(Ql, w_fit, bw).mean(1)
                g = mu_fit_Q - ksum(Ql, zr, bw).mean(1)
                Lw = m2 + Yw @ B
                resid = np.linalg.norm(Pw - Lw, axis=1)
                Lw = unit(Lw)
                g_pts = ksum(Pw, w_fit, bw).mean(1) - ksum(Pw, zr, bw).mean(1)
                g_lift = ksum(Lw, w_fit, bw).mean(1) - ksum(Lw, zr, bw).mean(1)
                rho = float(np.corrcoef(g_lift, g_pts)[0, 1])
                scope = (np.median(resid) / bw).tolist()
                n_pool = pool[split[N_SIM // 4:]]
                Mneg, Mpos, ptn = [], [], []
                for b in DR[r][1][:B_NULL]:
                    zb = n_pool[b][None, :]
                    gb = mu_fit_Q - ksum(Ql, zb, bw)[:, 0]
                    Mneg.append(float(np.max(-gb))); Mpos.append(float(np.max(gb)))
                    ptn.append(float(S - ksum(zb, w_fit, bw).mean()))
                obs = np.median(np.stack([mu_fit_Q - ksum(Ql, zr[[j]], bw)[:, 0] for j in DR[r][2]]), 0)
                gv = float(np.mean([ksum(zr[[j]], w_fit, bw).mean() - S for j in DR[r][2]]))
                t_neg, t_pos = float(np.quantile(Mneg, LEVEL)), float(np.quantile(Mpos, LEVEL))
                pt_neg = float(np.quantile(ptn, LEVEL))
                rec['witness'][k] = {'ext': ext, 'var_frac': var, 'g': g.tolist(), 'rho': rho, 'scope': scope, 'faithful': bool(rho >= 0.9 and min(scope) <= 1.0),
                                     'obs': obs.tolist(), 'rel': np.where(obs < 0, obs / t_neg, obs / t_pos).tolist(),
                                     't_neg': t_neg, 't_pos': t_pos, 'gv': gv, 'pt_neg': pt_neg, 'flag': bool(gv < -pt_neg),
                                     'n_neg': int(np.sum(obs < -t_neg)), 'n_pos': int(np.sum(obs > t_pos))}
            exd['by'].append(by)
            exr['recs'].append(rec)
            if PIPELINE:
                against_pipeline('%s %s' % (ex, nm), z_sim, fit, pool, zr, sub, by, rec, exr)
        data['ex'][ex] = exd
        ref['ex'][ex] = exr
        for (nm, cd, n), w in zip(RECS, exr['recs']):
            print('%-9s %s held pca %s | trust %s | r_eff %.2f | p_one %.3f p_group %.3f flags %d of %d | rho %.2f/%.2f | null map neg %d/%d pos %d/%d' % (
                ex, nm, [round(h, 2) for h in w['space']['pca']['held']], {k: round(v, 2) for k, v in w['trust'].items() if len(k) != 1}, r_sim, w['p_one'], w['p_group'], w['k_flag'], n,
                w['witness']['pca']['rho'], w['witness']['contrast']['rho'], w['witness']['pca']['n_neg'], w['witness']['contrast']['n_neg'], w['witness']['pca']['n_pos'], w['witness']['contrast']['n_pos']))
    os.makedirs(OUT + '/data', exist_ok=True)
    json.dump(r5(data), open(OUT + '/data/emb_data.json', 'w'), separators=(',', ':'))
    json.dump(r5(ref), open(OUT + '/data/emb_ref.json', 'w'), separators=(',', ':'))
    for f in ('emb_data.json', 'emb_ref.json'):
        print('written', OUT + '/data/' + f, os.path.getsize(OUT + '/data/' + f), 'bytes')


if __name__ == '__main__':
    main()
