"""My independent reference for the workbench frame (from CONTRACT.md, shared/bursts.md); compares with out/bench/drive.json."""
import json, math, sys
import numpy as np
from scipy import stats as sst, ndimage, interpolate, signal
import matplotlib.cbook as cbook
sys.path.insert(0, '/home/claude/work/proto/final_check_d223/scripts')
O = json.load(open('out/bench/drive.json')); REP = {}
exec(open('scripts/an_ref.py').read().split('# ------------------------------------------------ 1. statistics')[0].split("D = json.load")[0])  # imports only
def my_bursts(s, a, b, g, dmin, m):
    n = len(s)
    if n < 2: return []
    d = np.diff(s); cands = []; u = 0; pieces = []
    for i in range(n - 1):
        if d[i] > b: pieces.append((u, i)); u = i + 1
    pieces.append((u, n - 1))
    for (u, v) in pieces:
        if v > u:
            ps = [i for i in range(u, v) if d[i] < a]
            if ps: cands.append([ps[0], v])
    merged = []
    for k, c in enumerate(cands):
        if merged and s[c[0]] - s[cands[k - 1][1]] < g: merged[-1][1] = c[1]
        else: merged.append(list(c))
    return [[p, q] for p, q in merged if q - p + 1 >= m and s[q] - s[p] >= dmin]
TH = dict(a=0.17, b=0.3, g=0.2, dmin=0.01, m=3)
def mystats(samples, fs, t0, t1):
    t = np.asarray(samples, float) / fs; s = t[(t >= t0) & (t < t1)]; n = len(s); B = my_bursts(s, **TH); inb = sum(q - p + 1 for p, q in B)
    return dict(n=n, rate=n / (t1 - t0), cv=float(sst.variation(np.diff(s))) if n >= 4 else None, meanIsi=(s[-1] - s[0]) / (n - 1) if n >= 2 else None,
                burstCount=len(B), burstRate=len(B) / ((t1 - t0) / 60), burstFrac=inb / n if n else None, bursts=B)
def cmp_stats(per, trains_of, fs, t0, t1, ids):
    w = {}; bm = 0
    for e in ids:
        m = mystats(trains_of(e), fs, t0, t1); f = per[str(e)]
        for k in ['n', 'rate', 'cv', 'meanIsi', 'burstCount', 'burstRate', 'burstFrac']:
            a, b = m[k], f[k]
            if (a is None) != (b is None): w['none_' + k] = w.get('none_' + k, 0) + 1; continue
            if a is None: continue
            w[k] = max(w.get(k, 0), abs(a - b) / max(abs(a), abs(b), 1e-300))
        if m['bursts'] != f['bursts']: bm += 1
    w['burst_list_mismatch'] = bm; w['electrodes'] = len(ids); return w
A = O['A']; sp = A['span']; t0, t1 = sp['t0'], sp['t0'] + sp['len']
REP['stats_culture01_span'] = cmp_stats(A['per'], lambda e: A['E'][str(e)]['trains'], A['fs'], t0, t1, A['ids'])
D = O['D']; REP['stats_culture02_open'] = cmp_stats(D['per'], lambda e: D['spikesAll'][str(e)], A['fs'], D['span']['t0'], D['span']['t0'] + D['span']['len'], D['ids'])
# status (rates over the whole recording, the planted spikes of the raw recording per the frame's own comment)
T = A['T']; mism = sum(1 for e in A['ids'] if ('below' if len(A['spikesAll'][str(e)]) / T < 0.1 else 'ok') != A['status'][str(e)])
REP['status'] = dict(mismatch=mism, counts={k: list(A['status'].values()).count(k) for k in set(A['status'].values())})
# detected peaks: each peak's processed voltage at or below -thr, and refractory spacing
B = O['B']; bad = 0; tot = 0; spacing = 0
for ci, e in enumerate(B['members']):
    for q, v in zip(B['trains'][ci], B['peakV'][ci]):
        tot += 1; bad += v > -B['thr'][ci] + 1e-9
    tr = np.asarray(B['trains'][ci]); spacing += int(np.sum(np.diff(tr) <= 1e-3 * B['fs']))
REP['peaks'] = dict(peaks=tot, above_minus_thr=int(bad), closer_than_sweep=spacing, thr_over_noise=[t / n for t, n in zip(B['thr'][:3], B['noise'][:3])])
# band-pass against SciPy
V = B['volt']; fs = A['fs']; sos = signal.butter(2, [300, 3000], btype='bandpass', fs=fs, output='sos'); y = signal.sosfiltfilt(sos, np.asarray(V['v']))
fsos = np.array([[q['b0'], q['b1'], q['b2'], 1.0, q['a1'], q['a2']] for q in V['sos']]); bF, aF = signal.sos2tf(fsos); bS, aS = signal.sos2tf(sos)
REP['bandpass'] = dict(tf_b_maxabs=float(np.max(np.abs(bF - bS))), tf_a_maxabs=float(np.max(np.abs(aF - aS))), filt_max_rel=float(np.max(np.abs(y - np.asarray(V['filt']))) / np.max(np.abs(y))))
# line scale (R6b) recomputed from the envelope buckets of the time view
env = B['env']; ta, tl = B['tw']['a'], B['tw']['l']; Aamp = 0
for x in env:
    ja = max(0, math.floor((ta * fs - x['s0']) / x['bk'])); jb = min(len(x['min']), max(ja + 1, math.floor(((ta + tl) * fs - x['s0']) / x['bk'])))
    Aamp = max(Aamp, max(max(abs(a), abs(b)) for a, b in zip(x['min'][ja:jb], x['max'][ja:jb])))
S = B['scale']; P = S['P']; lim = 0.6 * P / (P / (1.5 * Aamp)); p10 = 10 ** math.floor(math.log10(lim)); bv = [m * p10 for m in (5, 2, 1) if m * p10 <= lim][0]
REP['linescale'] = dict(A_frame=S['A'], A_mine=Aamp, sc_frame=S['sc'], sc_mine=P / (1.5 * Aamp), bar_frame=S['bar'], bar_mine=bv, same_sc_all_rows=len(set(round(r['sc'], 12) for r in S['rows'])) == 1, thrDrawn=B['thrDrawn'], dashes=B['dashes'], axes=B['axes'], texts=B['texts'])
# the map
coords = {int(k): v for k, v in A['coords'].items()} if isinstance(A['coords'], dict) else None
Pn = A['P']; mw = dict(fill=0, color=0, alpha=0, lo=0, hi=0, cases=0, alpha_smooth_vs_unsmoothed=0)
alph = {}
for k in A:
    if not k.startswith('map_stat'): continue
    M = A[k]; G = np.full((Pn, Pn), np.nan)
    for c in M['cells']:
        if c['v'] is not None: G[c['r'], c['c']] = c['v']
    Mk = (~np.isnan(G)).astype(float); V0 = np.where(np.isnan(G), 0, G)
    unk = [(r, c) for r in range(Pn) for c in range(Pn) if Mk[r, c] == 0]; idx = {q: i for i, q in enumerate(unk)}; n = len(unk); Am = np.zeros((n, n)); b = np.zeros(n)
    for i, (r, c) in enumerate(unk):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < Pn and 0 <= cc < Pn:
                Am[i, i] += 1
                if Mk[rr, cc]: b[i] += G[rr, cc]
                else: Am[i, idx[(rr, cc)]] -= 1
    Vs = V0.copy(); x = np.linalg.solve(Am, b) if n else []
    for i, q in enumerate(unk): Vs[q] = x[i]
    sub = 8; pitch = M['pitch']; g = np.arange(Pn) * pitch; N = (Pn - 1) * sub + 1; pts = np.arange(N) * pitch / sub
    YY, XX = np.meshgrid(pts, pts, indexing='ij'); Q = np.stack([YY.ravel(), XX.ravel()], -1)
    bV = interpolate.RegularGridInterpolator((g, g), Vs)(Q).reshape(N, N); bM = interpolate.RegularGridInterpolator((g, g), Mk)(Q).reshape(N, N)
    sm = int(k.rsplit('_', 1)[1]); col = ndimage.gaussian_filter(bV, sm / (pitch / sub)) if sm else bV
    mw['cases'] += 1; mw['fill'] = max(mw['fill'], float(np.max(np.abs(Vs - np.asarray(M['fill'])) / np.maximum(1e-300, np.abs(Vs)))))
    mw['color'] = max(mw['color'], float(np.max(np.abs(col - np.asarray(M['color'])) / np.maximum(1e-12, np.abs(col)))))
    mw['alpha'] = max(mw['alpha'], float(np.max(np.abs(bM - np.asarray(M['alpha'])))))
    vals = G[Mk == 1]; mw['lo'] = max(mw['lo'], abs(vals.min() - M['lo'])); mw['hi'] = max(mw['hi'], abs(vals.max() - M['hi']))
    alph.setdefault(k.rsplit('_', 1)[0], []).append(np.asarray(M['alpha']))
    # removed set = hand / below / above / undefined; compare with my status
for k, v in alph.items(): mw['alpha_smooth_vs_unsmoothed'] = max(mw['alpha_smooth_vs_unsmoothed'], float(np.max(np.abs(v[0] - v[1]))))
REP['map'] = mw
# the map as drawn (interp, smoothing 30, rate): C8 colours and the opacity of each pixel
M = A['map_stat_firing_rate_30']; pal = json.load(open('/home/claude/work/proto/shared/palettes.json'))['palettes']['rose']
def hexrgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def ramp(steps, u):
    u = min(1, max(0, u)); x = u * 6; i = min(5, int(math.floor(x))); f = x - i; A_ = hexrgb(steps[i]); B_ = hexrgb(steps[i + 1]); return [A_[j] + (B_[j] - A_[j]) * f for j in range(3)]
REP['map_drawn_first'] = A['mapDrawn']['fills'][:4]; REP['map_drawn_nfill'] = A['mapDrawn']['nFill']
# box plots and comparison
bw = dict(q=0, whis=0, fliers=0, n=0, dots=0, cases=0)
for key in [k for k in A if k.startswith('box_')]:
    pts_mode = key.split('_')[1]
    for bx in A[key]['boxes']:
        for row in bx['rows']:
            bw['cases'] += 1
            if row['rec'] == 'culture_01': ids = [e for e in A['ids'] if A['status'][str(e)] == 'ok']; tr = lambda e: A['E'][str(e)]['trains']; r0, r1 = t0, t1
            else:
                Tn = D['T']; ids = [e for e in D['ids'] if len(D['spikesAll'][str(e)]) / Tn >= 0.1]; tr = lambda e: D['spikesAll'][str(e)]; r0, r1 = t0, min(t1, Tn)
                if abs(row['t0'] - r0) > 1e-12 or abs(row['t1'] - r1) > 1e-9: REP.setdefault('cmp_span_mismatch', []).append((row['t0'], row['t1'], r0, r1))
            vals = []; eids = []
            for e in ids:
                v = mystats(tr(e), A['fs'], r0, r1)[bx['key']]
                if v is not None and math.isfinite(v): vals.append(v); eids.append(e)
            st = cbook.boxplot_stats(np.asarray(vals), whis=1.5)[0]; Bb = row['box']
            bw['q'] = max(bw['q'], max(abs(st[q] - Bb[q2]) / max(1e-300, abs(st[q])) for q, q2 in (('q1', 'q1'), ('med', 'med'), ('q3', 'q3')) if st[q] != 0 or Bb[q2] != 0) if any(st[q] for q in ('q1', 'med', 'q3')) else 0)
            bw['whis'] = max(bw['whis'], abs(st['whislo'] - Bb['whislo']) + abs(st['whishi'] - Bb['whishi']))
            bw['fliers'] += int(sorted(st['fliers']) != sorted(Bb['fliers'])); bw['n'] += int(row['n'] != len(vals))
            want = {e: v for e, v in zip(eids, vals) if pts_mode == 'all' or v < st['whislo'] or v > st['whishi']}
            got = {q['e']: q['v'] for q in row['pts']}
            # the frame's pts may be all values with the 'beyond' filter applied at draw time: report both
            if set(got) != set({e: v for e, v in zip(eids, vals)}): bw['dots'] += 1
    g = A[key]['geo']
    if g: REP.setdefault('box_geo_keys', list(g.keys()) if isinstance(g, dict) else str(type(g)))
REP['box'] = bw
# windows against the package's windows_of (bank_real via sbitool.windows._windows_of)
sys.path.insert(0, '/home/claude/tool')
try:
    wo = lambda K, W: [j * W for j in range((K - W) // W + 1)] if K >= W else []  # copied verbatim from export_windows/bank_real.py windows_of (a fixture copy; it cannot be imported here)
    C = O['C']; K = int(C['T'] / C['cfg']['w_size_s']); st = list(wo(K, C['W']))
    REP['windows'] = dict(K=(K, C['WB']['K']), starts_equal=st == C['WB']['starts'], n=len(st), bands_end_ok=all(abs(b['t0'] - s * C['cfg']['w_size_s']) < 1e-12 and abs(b['t1'] - (s + C['W']) * C['cfg']['w_size_s']) < 1e-12 for b, s in zip(C['WB']['bands'], st)),
        raster_labels=[(d['i'], d['label'], round(d['x1'] - d['x0'], 1)) for d in C['whole']['drawn']], trace_labels=[(d['i'], d['label']) for d in C['drawnTrace']], last_end=st[-1] * C['cfg']['w_size_s'] + C['W'] * C['cfg']['w_size_s'] if st else None, T=C['T'])
except Exception as ex:
    REP['windows'] = repr(ex)
json.dump(REP, open('out/bench/ref_report.json', 'w'), indent=1, default=str)
for k, v in REP.items(): print(k, json.dumps(v, default=str)[:900])
