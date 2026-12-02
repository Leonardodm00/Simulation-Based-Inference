"""The Neuronal dynamics frame's data and its reference numbers (contract V13). Not in the repository: its outputs.
Usage: node dyn_dump.js; python3 dyn_data.py [data_dir]   (default /home/claude/work/frames_d232/dyn/data)

Input: dyn_raw_<name>.json (dyn_dump.js): the two planted recordings the Processing layout lists, culture_01 and
culture_03 (their spike trains from ../prep/prep_core.js with Processing's seeds, their nine subregions, their windows,
the bursts of each electrode by Processing's MaxInterval detector). No new recording is made: nothing here draws a
random number.

Writes:
  dyn_data.json -- what the frame carries (KIT_DATA: {recs: {name: ...}, order, model}), per recording: the trains of every electrode [s], the probe's coordinates,
    the electrodes' mean firing rates and the active ones (MFR >= mfr_threshold_hz, Processing's partition rule), the
    subregions, the windows, the recording's bursts (below), the navigator's activity profile, the placeholder model.
  dyn_ref.json -- the reference of the two run steps for several configurations, computed here with numpy / scipy:
    rates:  over the span [t0, min(span_end, T)), for the chosen electrodes E (the parameter's list, or every active electrode when it is empty; those with a
            nonzero variance over the span), bins of width dt over the
            span [t0, t0 + K dt), K = floor(L / dt); counts c_e[k] by numpy.histogram; the smoothed firing rate
            x_e(t_k) = gaussian_filter1d(c_e, sigma / dt, mode='reflect', truncate=4.0)[k] / dt  [Hz]
            (scipy.ndimage.gaussian_filter1d: the same smoothing Processing ports for its smoothed trace,
            prep_core.js smooth()); t_k = t0 + (k + 1/2) dt.
    pca:    X the T x E matrix x_e(t_k), centred per column (and divided by its standard deviation, ddof 1, when
            standardised); X = U S V^T by numpy.linalg.svd (full_matrices=False); scores y_k(t) = (U S)_{tk};
            eigenvalues lambda_k = S_kk^2 / (T - 1); the cumulative fraction of variance F_k = sum_{j<=k} lambda_j /
            sum_j lambda_j; k* = min{k : F_k >= f}. Sign convention: each component's loading of largest absolute
            value is positive (V and the scores flipped together).
The bursts of the recording (the navigator's marks, the path's highlighted stretches): Processing detects bursts per
electrode (MaxInterval, shared/bursts.md). A population burst is taken here as an interval in which at least
BURST_SHARE of the active electrodes are inside one of their own bursts at once (on a 1-ms grid); this rule is the
frame's own (own reasoning), stated in its information panel. ASCII only."""
import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

DATA = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/dyn/data'
BURST_SHARE = 0.05
ACT_DT = 0.1
RECS = ['culture_01', 'culture_03']
ref = {'cases': []}
recs = {}
# the placeholder model (GD11, D-241): data of the loaded model, never a constant of the layout; the same six
# placeholder identifiers as the kit's demo, in a simulator's style
MODEL = {'name': 'model_placeholder', 'placeholder': True, 'parameters': [
    {'id': 'g_AMPA', 'name': 'g_AMPA', 'symbol': 'g_{AMPA}', 'unit': 'nS', 'range': [0.1, 2.0]},
    {'id': 'g_NMDA', 'name': 'g_NMDA', 'symbol': 'g_{NMDA}', 'unit': 'nS', 'range': [0.05, 1.0]},
    {'id': 'tau_m', 'name': 'tau_m', 'symbol': 'tau_{m}', 'unit': 'ms', 'range': [5, 40]},
    {'id': 'V_th', 'name': 'V_th', 'symbol': 'V_{th}', 'unit': 'mV', 'range': [-60, -40]},
    {'id': 'w_ee', 'name': 'w_ee', 'symbol': 'w_{ee}', 'unit': 'nS', 'range': [0.0, 1.5]},
    {'id': 'p_conn', 'name': 'p_conn', 'symbol': 'p_{conn}', 'unit': '', 'range': [0.02, 0.3]}]}


for NAME in RECS:
    R = json.load(open(os.path.join(DATA, 'dyn_raw_%s.json' % NAME)))
    T = float(R['T'])
    mfr = np.array(R['mfr'])
    active = mfr >= R['mfr_threshold_hz']
    n_act = int(active.sum())

    # ---------------------------------------------------------------- the recording's bursts (population)
    need = int(math.ceil(BURST_SHARE * n_act))
    grid = np.arange(0.0, T, 0.001)
    inb = np.zeros(grid.size, dtype=int)
    for i in np.where(active)[0]:
        for a, b in R['bursts_per_electrode'][i]:
            inb[(grid >= a) & (grid <= b)] += 1
    on = np.concatenate([[0], (inb >= need).astype(int), [0]])
    ed = np.diff(on)
    bursts = [[round(float(grid[a]), 3), round(float(grid[b - 1]), 3)] for a, b in zip(np.where(ed == 1)[0], np.where(ed == -1)[0])]

    # ---------------------------------------------------------------- the navigator's activity: spikes of the active electrodes per 0.1 s
    nb = int(math.floor(T / ACT_DT))
    act = np.zeros(nb, dtype=int)
    for i in np.where(active)[0]:
        act += np.histogram(R['trains'][i], bins=np.arange(nb + 1) * ACT_DT)[0]

    data = {'recording': R['recording'], 'seed': R['seed'], 'T': T, 'fs': R['fs'], 'ids': R['ids'], 'coords': R['coords'],
            'mfr': [round(float(v), 5) for v in mfr], 'active': [bool(v) for v in active], 'mfr_threshold_hz': R['mfr_threshold_hz'],
            'pitch_um': R['pitch_um'], 'patch': R['patch'], 'grid_width': R['grid_width'], 'trains': R['trains'],
            'subregions': R['subregions'], 'windows': R['windows'], 'W': R['W'], 'w_size_s': R['w_size_s'],
            'burst_par': R['burst_par'], 'burst_share': BURST_SHARE, 'burst_need': need, 'bursts': bursts,
            'act': act.tolist(), 'act_dt': ACT_DT}


    recs[NAME] = data
    # ---------------------------------------------------------------- the reference of the two steps
    def chosen(lst):
        """The positions in R['ids'] of a list of electrode indices (the parameter dynamics.electrodes), in the probe's order."""
        if not lst:
            return [i for i in range(len(R['ids'])) if active[i]]
        want = set(lst)
        return [i for i, e in enumerate(R['ids']) if e in want]


    ACTIVE = [e for i, e in enumerate(R['ids']) if active[i]]


    def sub(k):
        return list(R['subregions'][k - 1]['members'])


    def rates(cfg):
        dt, sig, t0 = cfg['bin_s'], cfg['smooth_s'], cfg['span_start']
        L = min(cfg['span_end'], T) - t0          # the span ends at span_end or at the recording's end
        K = int(math.floor(L / dt + 1e-9))
        edges = t0 + np.arange(K + 1) * dt
        idx = chosen(cfg['electrodes'])
        C = np.array([np.histogram(R['trains'][i], bins=edges)[0] for i in idx], dtype=float).T   # K x E
        X = gaussian_filter1d(C, sig / dt, axis=0, mode='reflect', truncate=4.0) / dt
        keep = [j for j in range(X.shape[1]) if X[:, j].std() > 0]
        return {'t': (t0 + (np.arange(K) + 0.5) * dt), 'X': X[:, keep], 'ids': [R['ids'][idx[j]] for j in keep], 'dropped': len(idx) - len(keep)}


    def pca(Rr, cfg):
        X = Rr['X']
        Z = X - X.mean(0)
        if cfg['standardise']:
            Z = Z / X.std(0, ddof=1)
        U, S, Vt = np.linalg.svd(Z, full_matrices=False)
        V = Vt.T
        for k in range(V.shape[1]):
            j = int(np.argmax(np.abs(V[:, k])))
            if V[j, k] < 0:
                V[:, k] *= -1
                U[:, k] *= -1
        lam = S ** 2 / (X.shape[0] - 1)
        F = np.cumsum(lam) / lam.sum()
        kstar = int(np.searchsorted(F, cfg['frac'] - 1e-12) + 1)
        nk = cfg['n_keep']
        return {'lam': lam, 'F': F, 'kstar': kstar, 'V': V[:, :10], 'Y': (U[:, :nk] * S[:nk])}


    DEF = {'bin_s': 0.02, 'smooth_s': 0.1, 'span_start': 0.0, 'span_end': 300.0, 'electrodes': [], 'standardise': False, 'n_keep': 3, 'frac': 0.8}
    MIXED = sorted(sub(2)[:5] + sub(7)[:4] + [e for e in ACTIVE if e not in sum([s['members'] for s in R['subregions']], [])][:3])
    CASES = [dict(DEF)] if NAME != 'culture_01' else [dict(DEF),
             dict(DEF, standardise=True, electrodes=sub(1), span_start=5.0, span_end=20.0, smooth_s=0.04, n_keep=5, frac=0.5),
             dict(DEF, bin_s=0.05, smooth_s=0.2, electrodes=sub(3), span_start=10.0, span_end=25.0, frac=0.9),
             dict(DEF, standardise=True, n_keep=4, frac=0.6, electrodes=ACTIVE),
             dict(DEF, electrodes=MIXED, n_keep=4, smooth_s=0.06)]
    for cfg in CASES:
        Rr = rates(cfg)
        P = pca(Rr, cfg)
        ref['cases'].append({'rec': NAME, 'cfg': cfg, 'T': int(Rr['X'].shape[0]), 'E': int(Rr['X'].shape[1]), 'ids': Rr['ids'], 'dropped': Rr['dropped'],
                             't_first': float(Rr['t'][0]), 't_last': float(Rr['t'][-1]),
                             'X_sum': float(Rr['X'].sum()), 'X_rows': Rr['X'][[0, Rr['X'].shape[0] // 2, -1]].tolist(),
                             'pop_mean': float(Rr['X'].mean()),
                             'lam': P['lam'][:20].tolist(), 'lam_sum': float(P['lam'].sum()), 'F': P['F'][:20].tolist(), 'kstar': P['kstar'],
                             'V': P['V'][:, :min(10, P['V'].shape[1])].T.tolist(), 'Y_rows': P['Y'][[0, P['Y'].shape[0] // 3, -1]].tolist(),
                             'Y_absmax': np.abs(P['Y']).max(0).tolist()})
data = {'recs': recs, 'order': RECS, 'model': MODEL}
os.makedirs(DATA, exist_ok=True)
json.dump(data, open(os.path.join(DATA, 'dyn_data.json'), 'w'), separators=(',', ':'))
json.dump(ref, open(os.path.join(DATA, 'dyn_ref.json'), 'w'), separators=(',', ':'))
for c in ref['cases']:
    print(' case', c['rec'], len(c['cfg']['electrodes']) or 'all active', 'electrodes', 'T', c['T'], 'E', c['E'], 'F1..3', [round(v, 4) for v in c['F'][:3]], 'k*', c['kstar'])
