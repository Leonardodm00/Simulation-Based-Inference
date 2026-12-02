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


def compute(S, ex, Ls):
    """The pipeline estimators' primary outputs for one held-out set, one example and Ls draws per network: what the
    layout's run steps read (diag_layout.js turns them into curves, bands, counts and readings with the parameters)."""
    mu, sdm = members_of(S, ex)                                    # (N, M, P)
    yd = mu[:, :, None, :] + sdm[:, :, None, :] * S['z'][:, :, :Ls, :]   # (N, M, Ls, P) draws in y
    th = special.ndtr(yd)
    Sd = M * Ls
    ens_th, ens_y = th.reshape(N, Sd, P), yd.reshape(N, Sd, P)
    ts, ys = S['theta_star'], S['ystar']

    def lq_member(j, yv):
        a, b = (mu[:, j][:, None, :], sdm[:, j][:, None, :]) if yv.ndim == 3 else (mu[:, j], sdm[:, j])
        return member_logpdf_y(yv, a, b) - log_phi(yv)

    def lq_ens(yv):
        comps = np.stack([member_logpdf_y(yv, *((mu[:, j][:, None, :], sdm[:, j][:, None, :]) if yv.ndim == 3 else (mu[:, j], sdm[:, j]))) for j in range(M)], 0)
        return special.logsumexp(comps, axis=0) - np.log(M) - log_phi(yv)
    lt_ens, ls_ens = lq_ens(ys), lq_ens(ens_y)
    out = {'S': Sd, 'Lm': Ls}
    # expected coverage: npe_local.hpd_values (= 1 - rank / draws of npe_diagnostics.expected_coverage); stored as counts
    hpd = NL.hpd_values(lt_ens, ls_ens)
    ec = ND.expected_coverage(lt_ens, ls_ens)
    assert np.allclose(hpd, 1.0 - ec.ranks / Sd)
    out['hpd'] = np.round(hpd * Sd).astype(int).tolist()
    out['hpd_mem'] = [np.round(NL.hpd_values(lq_member(j, ys), lq_member(j, yd[:, j])) * Ls).astype(int).tolist() for j in range(M)]
    # SBC ranks: npe_diagnostics.simulation_based_calibration
    out['ranks'] = np.array([r.ranks for r in ND.simulation_based_calibration(ts, ens_th)]).tolist()
    # TARP: npe_diagnostics.tarp with the random reference points given; f as counts of draws
    tp = ND.tarp(ts, ens_th, reference_points=S['refs'])
    f = np.mean(np.linalg.norm(ens_th - S['refs'][:, None, :], axis=2) < np.linalg.norm(ts - S['refs'], axis=1)[:, None], axis=1)
    assert np.allclose(np.sort(f), tp.ecdf_x)
    out['tarp'] = np.round(f * Sd).astype(int).tolist()
    # recovery: median and 10th / 90th percentiles (numpy linear); drawn for the first replicate of each truth, the
    # summaries over all N
    q = np.quantile(ens_th, [0.1, 0.5, 0.9], axis=1)
    inside = np.mean((ts >= q[0]) & (ts <= q[2]), axis=0)
    err = q[1] - ts
    first = np.arange(0, N, R)
    out['rec'] = {'q10': nested(q[0][first].T, 4), 'q50': nested(q[1][first].T, 4), 'q90': nested(q[2][first].T, 4),
                  'inside': nested(inside), 'bias': nested(err.mean(axis=0) / np.sqrt(1.0 / 12.0)), 'rmse': nested(np.sqrt((err ** 2).mean(axis=0)) / np.sqrt(1.0 / 12.0))}
    # contraction: npe_diagnostics.posterior_contraction, and its spread over the observations
    ct = ND.posterior_contraction(ts, ens_th)
    per = 1.0 - ens_th.var(axis=1) / ts.var(axis=0)
    out['con'] = {'c': nested(ct.contraction), 'p10': nested(np.quantile(per, 0.1, axis=0)), 'p90': nested(np.quantile(per, 0.9, axis=0))}
    # information spectrum: npe_diagnostics.information_spectrum
    out['eig'] = nested(ND.information_spectrum(ts, ens_th).eigenvalues)
    # replicates: replicate_statistic without the finite-draw correction (the step applies it, a parameter), p_eff
    Sig0 = np.eye(P) / 12.0
    T, pe = [], []
    for t in range(NT):
        ma, Ca, Sa = RS.posterior_moments(ens_th[R * t])
        mb, Cb, _ = RS.posterior_moments(ens_th[R * t + 1])
        T.append(RS.replicate_statistic(ma, mb, Ca, Cb))
        pe.append(RS.p_eff_from_trace(Sig0, 0.5 * (Ca + Cb)))
    out['rep'] = {'T': nested(T), 'peff': nested(pe)}
    raw = {'mu': b64f64(mu), 'sd': b64f64(sdm)}
    lp = {'members': nested([lq_member(j, ys) for j in range(M)], 6), 'ens': nested(lt_ens, 6)}
    return out, raw, lp


def curves_of(lp_members, ex, noise):
    """Training and validation curves (illustrative shapes, run records): the validation minimum is each network's
    held-out NLL; early stopping with the patience."""
    curves = []
    for j in range(M):
        nll = -float(np.mean(lp_members[j]))
        e = np.arange(1, EPOCHS + 1)
        n1, n2 = noise[j]
        start = nll + 60.0
        decay = np.exp(-(e - 1) / (6.0 + j))
        if ex == 'overconfident':
            train = nll - 6.0 + (start - nll + 6.0) * decay - 0.12 * e + 0.25 * n1
            val = nll + (start - nll) * decay + 0.035 * np.maximum(0, e - 14) ** 2 + 0.3 * n2
        elif ex == 'biased':
            train = nll - 2.5 + (start - nll + 2.5) * decay + 0.25 * n1
            val = nll + (start - nll) * decay + 0.3 * n2
        else:
            train = nll - 0.8 + (start - nll + 0.8) * decay + 0.25 * n1
            val = nll + (start - nll) * decay + 0.3 * n2
        best, stop = 0, EPOCHS
        for i in range(1, EPOCHS):
            if val[i] < val[best]:
                best = i
            if i - best >= PATIENCE:
                stop = i + 1
                break
        curves.append({'train': nested(train[:stop], 8), 'val': nested(val[:stop], 8), 'best': best + 1, 'stop': stop})
    return curves


def encoder_of(S):
    """The encoder's numbers for one held-out set: covariance spectrum, effective rank (joint_diagnostics), the first
    three principal components (sign: the largest coordinate positive), the classes, k-means and its scores, and the
    local check's neighbours (the three most central observations of the classes, their 100 nearest in z)."""
    Z = S['zemb']
    zc = Z - Z.mean(0)
    ev, V = np.linalg.eigh(np.cov(zc, rowvar=False))
    o = np.argsort(ev)[::-1]
    ev, V = np.clip(ev[o], 0, None), V[:, o]
    for i in range(3):
        if V[np.argmax(np.abs(V[:, i])), i] < 0:
            V[:, i] = -V[:, i]
    from sklearn.cluster import KMeans
    km = KMeans(n_clusters=3, n_init=10, random_state=0).fit(Z)
    cs = JD.cluster_scores(Z, S['cls'], seed=0)
    picks, nn = [], []
    for cl in range(3):
        idx = np.where(S['cls'] == cl)[0]
        cen = Z[idx].mean(axis=0)
        o2 = int(idx[np.argmin(np.linalg.norm(Z[idx] - cen, axis=1))])
        picks.append(o2)
        nn.append(np.argsort(np.linalg.norm(Z - Z[o2], axis=1), kind='stable')[:100].tolist())
    return {'ev': nested(ev / ev.sum()), 'reff': r5(JD.effective_rank(Z)), 'scores': nested(zc @ V[:, :3], 5), 'held': nested(ev[:3] / ev.sum()),
            'cls': S['cls'].tolist(), 'km': km.labels_.tolist(), 'ari': r5(cs['ari']), 'sil': r5(cs['silhouette']), 'picks': picks, 'nn': nn}


# GD11 / D-241: the loaded model's own table of parameters (names, symbols, units, prior ranges). PLACEHOLDERS in the style
# a simulator (brian) names its parameters: the real table is in the simulator's registry, not in this repository. The
# frame reads them from the model object only. The illustrative posterior lives in the unit box; a value u is shown as
# lo + u (hi - lo).
_PN = [('g_AMPA', 'g_{AMPA}', 'nS', 0.1, 2.0), ('g_NMDA', 'g_{NMDA}', 'nS', 0.05, 1.0), ('g_GABA', 'g_{GABA}', 'nS', 0.1, 3.0), ('tau_AMPA', 'tau_{AMPA}', 'ms', 1.0, 5.0),
       ('tau_NMDA', 'tau_{NMDA}', 'ms', 50.0, 150.0), ('tau_GABA', 'tau_{GABA}', 'ms', 3.0, 15.0), ('tau_m', 'tau_{m}', 'ms', 5.0, 40.0), ('V_th', 'V_{th}', 'mV', -60.0, -40.0),
       ('V_reset', 'V_{reset}', 'mV', -75.0, -55.0), ('E_L', 'E_{L}', 'mV', -80.0, -60.0), ('t_ref', 't_{ref}', 'ms', 1.0, 5.0), ('I_ext', 'I_{ext}', 'pA', 0.0, 200.0),
       ('sigma_noise', 'sigma_{noise}', 'mV', 0.5, 5.0), ('rate_bg', 'nu_{bg}', 'Hz', 0.5, 10.0), ('w_ee', 'w_{ee}', 'nS', 0.0, 1.5), ('w_ei', 'w_{ei}', 'nS', 0.0, 1.5),
       ('w_ie', 'w_{ie}', 'nS', 0.0, 3.0), ('p_conn', 'p_{conn}', '', 0.02, 0.3), ('U_stp', 'U_{stp}', '', 0.05, 0.6), ('tau_rec', 'tau_{rec}', 'ms', 100.0, 1000.0),
       ('tau_fac', 'tau_{fac}', 'ms', 10.0, 500.0), ('g_AHP', 'g_{AHP}', 'nS', 0.0, 1.0), ('tau_AHP', 'tau_{AHP}', 'ms', 50.0, 500.0)]
MODEL = {'name': 'cortical_9el_v2', 'placeholder': True, 'parameters': [{'id': a, 'name': a, 'symbol': b, 'unit': u, 'range': [lo, hi]} for a, b, u, lo, hi in _PN]}
assert len(MODEL['parameters']) == P
# D-239: the model's card and file, the front page's old Model window's example values (viewer/gen3.py at 76e8c0d);
# "Infers" names this model's table
_NAMES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared', 'names.json')))
CARD = {'fields': 13, 'todo': ['Parameters held fixed', 'References', 'Limitations'],
        'rows': [['Title', 'Cortical culture, 9-electrode subregions'], ['Scientific question', 'Which synaptic parameters explain the bursting of mature cortical cultures?'],
                 ['Infers', '%d parameters (the model file\'s table)' % P], ['Trained on', 'simulated spiking networks, 5 neural networks, arm ' + _NAMES['arms']['A2']],
                 ['Reads', '4 regions of 9 electrodes, 10-ms bins, windows of 2.56 s'], ['Authors, licence', 'to fill \u00b7 CC BY 4.0']],
        'file': 'cortical_9el_v2', 'sha': '9f2c41d0\u2026c8d9e0f', 'check': 'passed', 'software': 'torch 2.10 \u00b7 sbi 0.27', 'cfg': 'projects/cortical/cortical.json',
        'ensemble': _NAMES['arms']['A2'] + ' \u00b7 5 networks', 'gate': [0.27, 0.35, 0.22, 0.41, 0.30],
        'checks': ['Every digest holds; the manifest agrees with its contents.', 'Bin width and electrodes per region match the training data.', 'Verified against the evaluation: 512 windows, identical.']}
DRAWS = (10, 20)                                              # draws per network offered (50 or 100 per observation)


def main():
    os.makedirs(OUT, exist_ok=True)
    data = {'P': P, 'E': E, 'M': M, 'N': N, 'NT': NT, 'R': R, 'examples': list(EXAMPLES), 'splits': [s for s, _ in SPLITS], 'draws': [M * d for d in DRAWS],
            'k0': K0, 'f_over': F_OVER, 's_k': nested(S_K), 'bias': {str(k + 1): v for k, v in BIAS.items()}, 'lct_grid': nested(LCT_GRID),
            'epochs': EPOCHS, 'patience': PATIENCE, 'cases': {}, 'lp': {}, 'enc': {}, 'truth': {}, 'curves': {}}
    raw = {'P': P, 'E': E, 'M': M, 'L': L, 'N': N, 'NT': NT, 'R': R, 'lct_grid': LCT_GRID.tolist(), 'draws': list(DRAWS), 's_k': S_K.tolist(), 'k0': K0, 'splits': {}}
    for sname, seed in SPLITS:
        S = make_split(seed)
        rs = {'theta_star': b64f64(S['theta_star']), 'ystar': b64f64(S['ystar']), 'z': b64f32(S['z']), 'refs': b64f64(S['refs']),
              'zemb': b64f64(S['zemb']), 'cls': S['cls'].tolist(), 'examples': {}}
        data['enc'][sname] = encoder_of(S)
        rs['km'] = data['enc'][sname]['km']
        data['truth'][sname] = nested(S['theta_star'].T, 4)
        for ei, ex in enumerate(EXAMPLES):
            for Ls in DRAWS:
                out, r, lp = compute(S, ex, Ls)
                data['cases']['%s/%s/%d' % (sname, ex, M * Ls)] = out
                rs['examples'][ex] = r
            data['lp'][sname + '/' + ex] = lp
            if sname == 'test':
                data['curves'][ex] = curves_of(lp['members'], ex, S['curve_noise'][ei])
            print('%-12s %-14s done' % (sname, ex), flush=True)
        raw['splits'][sname] = rs
        if sname == 'test':
            trng = np.random.default_rng(seed + 99)
            nll0 = -float(np.mean([np.mean(v) for v in data['lp']['test/calibrated']['members']]))
            i = np.arange(N_TRIALS)
            obj = nll0 + 25.0 * np.exp(-i / 25.0) * trng.random(N_TRIALS) + 6.0 * trng.random(N_TRIALS)
            data['trials'] = {'obj': nested(obj), 'refit': int(np.argmin(np.round(obj, 3))) + 1}
    data['model'] = MODEL
    data['card'] = CARD
    raw['curves'] = data['curves']
    raw['trials'] = data['trials']
    for name, obj in (('diag_data.json', data), ('diag_raw.json', raw)):
        with open(os.path.join(OUT, name), 'w') as fh:
            json.dump(obj, fh, separators=(',', ':'))
        print('written', os.path.join(OUT, name), os.path.getsize(os.path.join(OUT, name)), 'bytes')


if __name__ == '__main__':
    main()
