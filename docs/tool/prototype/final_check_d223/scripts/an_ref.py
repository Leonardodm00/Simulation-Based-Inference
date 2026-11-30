"""My independent reference for the analysis frame (written from CONTRACT.md and shared/bursts.md).
Compares with out/an/drive.json (what the built frame computes and draws)."""
import json, sys, base64, math
import numpy as np
from scipy import stats as sst, ndimage, interpolate, linalg
import matplotlib.cbook as cbook

D = json.load(open('out/an/data.json')); O = json.load(open('out/an/drive.json'))
REP = {}
def rel(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.shape != b.shape: return float('inf')
    m = np.isfinite(a) | np.isfinite(b)
    if not m.any(): return 0.0
    return float(np.max(np.abs(a[m] - b[m]) / np.maximum(1e-300, np.maximum(np.abs(a[m]), np.abs(b[m])))) if (np.abs(a[m]-b[m])>0).any() else 0.0)
def absd(a, b): a = np.asarray(a, float); b = np.asarray(b, float); return float(np.max(np.abs(a - b))) if a.size else 0.0
def note(k, v): REP.setdefault(k, []).append(v)

# ------------------------------------------------ bursts, written from shared/bursts.md (MaxInterval)
def my_bursts(s, a, b, g, dmin, m):
    n = len(s)
    if n < 2: return []
    d = np.diff(s); cands = []; u = 0
    pieces = []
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
    return [(p, q) for p, q in merged if q - p + 1 >= m and s[q] - s[p] >= dmin]
sys.path.insert(0, '/home/claude/tool/docs/tool/checks')
try:
    import burst_definition_check as BDC
except Exception as ex:
    BDC = None; note('bdc_import', repr(ex))

recs = {r['recording']['name']: r for r in D['recordings']}
def times_of(R): return {e: np.asarray(sp, float) / R['fs'] for e, sp in zip(R['ids'], R['spikes'])}
def mystats(t, t0, t1, th):
    s = t[(t >= t0) & (t < t1)]; n = len(s)
    B = my_bursts(s, th['a'], th['b'], th['g'], th['dmin'], th['m'])
    inb = sum(q - p + 1 for p, q in B)
    return dict(count=n, rate=n / (t1 - t0), cv=float(sst.variation(np.diff(s))) if n >= 4 else None,
                misi=(s[-1] - s[0]) / (n - 1) if n >= 2 else None, bcount=len(B), brate=len(B) / ((t1 - t0) / 60),
                bshare=inb / n if n else None, b=[list(x) for x in B], s=s)
# ------------------------------------------------ 1. statistics
worst = {}; nb_mismatch = 0; ncases = 0; nburst_total = 0; bdc_mismatch = 0; merges = 0
for name, so in O['stats'].items():
    R = recs[name]['recording']; T = R['n_samples'] / R['fs']; tm = times_of(R)
    worst['T_' + name] = abs(T - so['T'])
    mfr = {e: len(tm[e]) / T for e in R['ids']}
    worst['MFR'] = max(worst.get('MFR', 0), rel([mfr[e] for e in R['ids']], [so['MFR'][str(e)] for e in R['ids']]))
    for case in so['cases']:
        t0, t1 = case['span']; th = case['th']
        for e in R['ids']:
            ncases += 1; f = case['S'][str(e)]; m = mystats(tm[e], t0, t1, th)
            for k in ['count', 'rate', 'cv', 'misi', 'bcount', 'brate', 'bshare']:
                a, b = m[k], f[k]
                if (a is None) != (b is None): note('stat_none_mismatch', (name, e, k, a, b)); continue
                if a is None: continue
                worst[k] = max(worst.get(k, 0), abs(a - b) / max(abs(a), abs(b), 1e-300))
            off = int(np.sum(tm[e] < t0)); mb = [[p + off, q + off] for p, q in m['b']]
            if mb != f['b']: nb_mismatch += 1; note('burst_mismatch', (name, e, case['span'], th, m['b'][:3], f['b'][:3]))
            nburst_total += len(m['b'])
            if BDC is not None:
                ref = [list(x) for x in BDC.by_definition(m['s'], th['a'], th['b'], th['g'], th['dmin'], th['m'])]
                if ref != m['b']: bdc_mismatch += 1
                if th['g'] > th['b']:
                    nomerge = my_bursts(m['s'], th['a'], th['b'], 0, th['dmin'], th['m'])
                    if nomerge != m['b']: merges += 1
REP['stats'] = dict(electrode_cases=ncases, bursts_total=nburst_total, burst_list_mismatch=nb_mismatch, mine_vs_tool_by_definition_mismatch=bdc_mismatch, cases_where_merging_changes_result=merges, worst_rel=worst)
# status
for s in O['status']:
    R = recs[s['rec']]['recording']; T = R['n_samples'] / R['fs']; tm = times_of(R)
    mine = {str(e): ('hand' if e in s['excl'] else 'below' if len(tm[e]) / T < 0.1 else 'ok') for e in R['ids']}
    bad = [e for e in mine if mine[e] != s['st'][e]]
    note('status', dict(rec=s['rec'], theta=s['theta'], maxhz=s['maxhz'], mismatch=len(bad), counts={k: list(mine.values()).count(k) for k in ['ok', 'hand', 'below']}))

# ------------------------------------------------ 2. the map
R = recs['culture_01']['recording']; P = R['P']; pitch = R['pitch_um']; coords = {e: c for e, c in zip(R['ids'], R['coords'])}
mapw = dict(fill=0, col=0, op=0, lo=0, hi=0, cases=0, op_smooth_vs_unsmoothed=0, nfill_outside_range=0)
def harmonic(V, M):
    unk = [(r, c) for r in range(P) for c in range(P) if M[r, c] == 0]
    if not (M == 1).any(): return None
    idx = {q: i for i, q in enumerate(unk)}; n = len(unk); A = np.zeros((n, n)); b = np.zeros(n); Vs = V.copy()
    for i, (r, c) in enumerate(unk):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < P and 0 <= cc < P:
                A[i, i] += 1
                if M[rr, cc] == 1: b[i] += V[rr, cc]
                else: A[i, idx[(rr, cc)]] -= 1
    if n: x = np.linalg.solve(A, b); [Vs.__setitem__(q, x[i]) for i, q in enumerate(unk)]
    return Vs
opfields = {}
for mc in O['maps']:
    V = np.zeros((P, P)); M = np.zeros((P, P))
    for e, v in mc['vals'].items():
        if v is not None and math.isfinite(v): r, c = coords[int(e)]; V[r, c] = v; M[r, c] = 1
    Vs = harmonic(V, M)
    if Vs is None: note('map_none', (mc['pat'], mc['stat'], mc['F'] is None)); continue
    F = mc['F']; mapw['cases'] += 1
    N = (P - 1) * 8; ps = pitch / 8; g = np.arange(P) * pitch; pts = (np.arange(N) + 0.5) * ps
    YY, XX = np.meshgrid(pts, pts, indexing='ij'); Q = np.stack([YY.ravel(), XX.ravel()], -1)
    bV = interpolate.RegularGridInterpolator((g, g), Vs, method='linear')(Q).reshape(N, N)
    bM = interpolate.RegularGridInterpolator((g, g), M, method='linear')(Q).reshape(N, N)
    col = ndimage.gaussian_filter(bV, mc['sm'] / ps) if mc['sm'] > 0 else bV
    mapw['fill'] = max(mapw['fill'], rel(Vs, F['Vs'])); mapw['col'] = max(mapw['col'], rel(col, F['col'])); mapw['op'] = max(mapw['op'], absd(bM, F['op']))
    lo = V[M == 1].min(); hi = V[M == 1].max()
    mapw['lo'] = max(mapw['lo'], abs(lo - F['lo'])); mapw['hi'] = max(mapw['hi'], abs(hi - F['hi']))
    if ((Vs < lo - 1e-9) | (Vs > hi + 1e-9)).any(): mapw['nfill_outside_range'] += 1
    key = (mc['pat'], mc['stat']); opfields.setdefault(key, {})[mc['sm']] = np.asarray(F['op'])
    if mc['pat'] in ('single', 'block', 'row') and mc['stat'] == 'rate':
        # opacity 0 at a removed electrode's centre? (pixel centres are offset by half a pixel: report the smallest opacity at the 4 pixels around it)
        pass
for k, v in opfields.items():
    if 0 in v and 30 in v: mapw['op_smooth_vs_unsmoothed'] = max(mapw['op_smooth_vs_unsmoothed'], float(np.max(np.abs(v[0] - v[30]))))
REP['map'] = mapw
# colour rule C8 as drawn
def hexrgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def ramp(steps, u):
    u = min(1, max(0, u)); x = u * 6; i = min(5, int(math.floor(x))); f = x - i; A = hexrgb(steps[i]); B = hexrgb(steps[i + 1])
    return [A[j] + (B[j] - A[j]) * f for j in range(3)]
def parse_rgb(s):
    if s.startswith('rgb('): return [float(x) for x in s[4:-1].split(',')]
    return hexrgb(s)
for key, dm in O['drawn'].items():
    if not key.startswith('map_'): continue
    steps = dm['pal']; lo = dm['range']['lo']; hi = dm['range']['hi']; mode = key.split('_')[1]; sm = int(key.split('_')[2])
    # recompute the field for the block pattern on rate, whole span, default thresholds
    tm = times_of(R); T = R['n_samples'] / R['fs']; st = dm['statusOf']
    V = np.zeros((P, P)); M = np.zeros((P, P)); vals = {}
    for e in R['ids']:
        if st[str(e)] == 'ok': r, c = coords[e]; V[r, c] = len(tm[e]) / T; M[r, c] = 1; vals[e] = V[r, c]
    mylo, myhi = V[M == 1].min(), V[M == 1].max()
    fills = dm['fills']; maxdc = 0; maxda = 0; npix = 0
    if mode == 'interp':
        Vs = harmonic(V, M); N = (P - 1) * 8; ps = pitch / 8; g = np.arange(P) * pitch; pts = (np.arange(N) + 0.5) * ps
        YY, XX = np.meshgrid(pts, pts, indexing='ij'); Q = np.stack([YY.ravel(), XX.ravel()], -1)
        bV = interpolate.RegularGridInterpolator((g, g), Vs)(Q).reshape(N, N); bM = interpolate.RegularGridInterpolator((g, g), M)(Q).reshape(N, N)
        col = ndimage.gaussian_filter(bV, sm / ps) if sm else bV
        # the drawn pixels: fills after the ground rect, in order iy, ix with alpha > 0
        px = [f for f in fills if f[5] != 1 or True][2:]   # skip clear + ground
        exp = [(iy, ix) for iy in range(N) for ix in range(N) if bM[iy, ix] > 0]
        npix = len(exp); drawn = [f for f in fills[2:2 + npix]]
        for (iy, ix), f in zip(exp, drawn):
            c = ramp(steps, (col[iy, ix] - mylo) / (myhi - mylo)); d = parse_rgb(f[4])
            maxdc = max(maxdc, max(abs(round(c[j]) - d[j]) for j in range(3))); maxda = max(maxda, abs(f[5] - bM[iy, ix]))
        note('map_drawn', dict(case=key, pixels_expected=npix, pixels_drawn_hits=dm['hits']['pixels'], max_rgb_diff=maxdc, max_alpha_diff=maxda, lo=(lo, float(mylo)), hi=(hi, float(myhi))))
    else:
        cells = [f for f in fills[1:] if f[5] == 1 and abs(f[2] - f[3]) < 1e-9 and f[2] > 2]
        nexp = int((M == 1).sum()); cols_ok = 0
        for e, v in vals.items():
            c = [round(x) for x in ramp(steps, (v - mylo) / (myhi - mylo))]
            if any(parse_rgb(f[4]) == c for f in cells): cols_ok += 1
        note('map_drawn', dict(case=key, cells_expected=nexp, cells_drawn=dm['hits']['pixels'], colours_found=cols_ok, lo=(lo, float(mylo)), hi=(hi, float(myhi))))

# ------------------------------------------------ 3. whole well + KDE
ww = dict(hist=0, edges=0, q=0, kde=0, h=0, n_cases=0, n_mismatch=0)
for w in O['well']:
    v = np.array([x for x in w['vals'] if x is not None and math.isfinite(x)]); W = w['W']; ww['n_cases'] += 1
    if W['n'] != len(v): ww['n_mismatch'] += 1
    cnt, ed = np.histogram(v, bins=w['bins'])
    ww['hist'] = max(ww['hist'], absd(cnt, W['counts'])); ww['edges'] = max(ww['edges'], rel(ed, W['edges']))
    q = np.quantile(v, [0.25, 0.5, 0.75]); ww['q'] = max(ww['q'], rel(q, [W['q1'], W['med'], W['q3']]))
    if w['K'] is not None:
        kd = sst.gaussian_kde(v, bw_method=w['c'] * len(v) ** (-1 / 5)); xs = np.asarray(w['K']['xs'])
        y = kd(xs) * len(v) * (ed[-1] - ed[0]) / w['bins']
        ww['kde'] = max(ww['kde'], rel(y, w['K']['y'])); ww['h'] = max(ww['h'], abs(math.sqrt(kd.covariance[0, 0]) - w['K']['h']) / w['K']['h'])
        if len(xs) and (abs(xs[0] - ed[0]) > 1e-12 or abs(xs[-1] - ed[-1]) > 1e-9): note('kde_xs_range', (w['stat'], xs[0], xs[-1], ed[0], ed[-1]))
    elif len(np.unique(v)) >= 2: note('kde_missing', (w['stat'], w['c']))
REP['well'] = ww
# ------------------------------------------------ 4. box plots and comparison
bw = dict(q=0, whis=0, fliers=0, n=0, dots=0, cases=0, lane_overlap=0)
KEYS = {'count': 'count', 'rate': 'rate', 'cv': 'cv', 'misi': 'misi', 'brate': 'brate', 'bcount': 'bcount', 'bshare': 'bshare'}
for b in O['box']:
    t0, t1 = b['span']; spans = dict((n, s) for n, s in b['spans'])
    for it in b['items']:
        for row in it['rows']:
            Rr = recs[row['name']]['recording']; T = Rr['n_samples'] / Rr['fs']; tm = times_of(Rr)
            # S4: the open span clipped to the recording's length
            sp_exp = [t0, min(t1, T)] if T > t0 else None
            sp = spans.get(row['name'])
            if sp is None or sp_exp is None or abs(sp[0] - sp_exp[0]) > 1e-12 or abs(sp[1] - sp_exp[1]) > 1e-9: note('cmp_span', (row['name'], sp, sp_exp, b['span']))
            excl = []
            an = [e for e in Rr['ids'] if len(tm[e]) / T >= 0.1]
            vals = []; ids = []
            for e in an:
                m = mystats(tm[e], sp_exp[0], sp_exp[1], {'a': 0.17, 'b': 0.3, 'g': 0.2, 'dmin': 0.01, 'm': 3})[KEYS[it['key']]]
                if m is not None and math.isfinite(m): vals.append(m); ids.append(e)
            vals = np.array(vals); B = row['B']; bw['cases'] += 1
            if B is None: note('box_none', (row['name'], it['key'])); continue
            ms = cbook.boxplot_stats(vals, whis=1.5)[0]
            bw['q'] = max(bw['q'], rel([ms['q1'], ms['med'], ms['q3']], [B['q1'], B['med'], B['q3']]))
            bw['whis'] = max(bw['whis'], rel([ms['whislo'], ms['whishi']], [B['whislo'], B['whishi']]))
            bw['fliers'] = max(bw['fliers'], 0 if sorted(ms['fliers']) == sorted(B['fliers']) else 1)
            if B['n'] != len(vals): bw['n'] = max(bw['n'], abs(B['n'] - len(vals)))
            exp_pts = {e: v for e, v in zip(ids, vals) if b['pts'] == 'all' or v < ms['whislo'] or v > ms['whishi']}
            got = {q['e']: q['v'] for q in row['pts']}
            if set(exp_pts) != set(got) or any(abs(exp_pts[e] - got[e]) > 1e-9 * max(1, abs(got[e])) for e in got): bw['dots'] += 1
    for bx in b['hits']['boxes']:
        for r in bx['rows']:
            if r['dotTop'] is not None and not (r['dotTop'] >= r['boxBot'] or r['dotBot'] <= r['boxTop']) and r['dots']: bw['lane_overlap'] += 1
    note('box_texts', (b['cmp'], b['pts'], b['span'], [t for t in b['texts']][:40], b['hits']['ns'][:16]))
REP['box'] = bw
# ------------------------------------------------ 5. ISI
iw = dict(counts=0, density=0, n=0, cases=0)
tm = times_of(R)
for c in O['isi']:
    e = c['e']; s = np.asarray(R['spikes'][R['ids'].index(e)], float); t = s / R['fs']; sel = s[(t >= c['sp'][0]) & (t < c['sp'][1])]
    isi = np.diff(sel / R['fs'] * 1000.0); bins = np.arange(0, c['W'], c['B'])
    cnt, _ = np.histogram(isi, bins=bins); den, _ = np.histogram(isi, bins=bins, density=True) if cnt.sum() else (None, None)
    iw['cases'] += 1; iw['counts'] = max(iw['counts'], absd(cnt, c['H']['counts']))
    if den is not None: iw['density'] = max(iw['density'], rel(den, c['H']['density']))
    if cnt.sum() != c['H']['n']: iw['n'] += 1
    if not np.allclose(bins, c['H']['edges'], rtol=1e-12, atol=1e-12): note('isi_edges', (c['W'], c['B'], len(bins), len(c['H']['edges'])))
REP['isi'] = iw
note('isi_drawn3', O['drawn']['isi3']['texts']); note('isi_drawn1', O['drawn']['isi1']['texts'])
# ------------------------------------------------ 6. raw traces: cells, columns, clim, line scale
env = recs['culture_01']['env']; C = env['cols']; n = R['n_samples']; ne = len(R['ids'])
q = np.frombuffer(base64.b64decode(env['b64']), dtype='<i2').reshape(ne, C, 2).astype(float) * np.asarray(env['scale'])[:, None, None]
Wn = env['win']; wq = np.frombuffer(base64.b64decode(Wn['b64']), dtype='<i2').reshape(ne, Wn['L']).astype(float) * np.asarray(Wn['scale'])[:, None]
bnd = [int(math.floor(j * n / C)) for j in range(C + 1)]
rw = dict(cells=0, cols=0, cases=0, inside_flags=[])
for c in O['raw']:
    ci = R['ids'].index(c['e']); v0, v1, nc = c['v0'], c['v1'], c['nc']; fs = R['fs']
    inside = v0 * fs >= Wn['k0'] - 0.5 and v1 * fs <= Wn['k0'] + Wn['L'] + 0.5
    cells = []; cols = []
    for j in range(nc):
        sa = math.floor((v0 + (v1 - v0) * j / nc) * fs); sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / nc) * fs))
        sa = max(0, min(n - 1, sa)); sb = max(sa + 1, min(n, sb))
        ks = [k for k in range(C) if bnd[k] < sb and bnd[k + 1] > sa]
        mn = min(q[ci, k, 0] for k in ks); mx = max(q[ci, k, 1] for k in ks)
        if inside:
            kk = int(round((v0 + (v1 - v0) * (j + 0.5) / nc) * fs)); kk = max(Wn['k0'], min(Wn['k0'] + Wn['L'] - 1, kk)); cells.append(wq[ci, kk - Wn['k0']])
        else: cells.append((mn + mx) / 2)
        if Wn and sa >= Wn['k0'] and sb <= Wn['k0'] + Wn['L']: seg = wq[ci, sa - Wn['k0']:sb - Wn['k0']]; cols.append([seg.min(), seg.max()])
        else: cols.append([mn, mx])
    rw['cases'] += 1; rw['cells'] = max(rw['cells'], absd(cells, c['cells'])); rw['cols'] = max(rw['cols'], absd(cols, c['cols'])); rw['inside_flags'].append((round(v0, 4), round(v1, 4), inside, c['inside']))
thr = D['detection']['detect_threshold']; noise = np.asarray(env['noise'])
rw['thr_embedded'] = env['thr']; rw['clim_all'] = (O['clim']['all'], float(thr * noise.mean())); rw['clim_some'] = (O['clim']['some'], float(thr * np.mean([noise[R['ids'].index(e)] for e in O['clim']['ids_some']])))
rw['rawMode'] = O['rawMode']
REP['raw'] = rw
for k in ['raster_line', 'raster_line_b', 'raster_map', 'raster_map_b']:
    d = O['drawn'][k]; H = d['hits']; info = dict(units=len(d['units']), mode=d['rv'], stripes=H['stripes'], overlines=H.get('overlines'), dots=H['dots'], axes=H['axes'], mapC=H.get('mapC'))
    if H.get('lineScale'):
        LS = H['lineScale']; rows = LS['rows']
        # A recomputed from the columns drawn (the same rule) for the shown units
        v0, v1 = d['win']; ncol = None
        info['A'] = LS['A']; info['ppu'] = LS['ppu']; info['P'] = LS['P']; info['bar'] = LS['bar']; info['label'] = LS['label']; info['barLen'] = LS['barLen']
        lim = 0.6 * LS['P'] / LS['ppu']; p10 = 10 ** math.floor(math.log10(lim)); bv = [m * p10 for m in (5, 2, 1) if m * p10 <= lim][0]
        info['bar_expected'] = bv; info['ppu_expected'] = LS['P'] / (1.5 * LS['A'])
        # same px per uV on every row
        ratios = [(r['yLo'] - r['yHi']) / (r['hi'] - r['lo']) for r in rows.values() if r['hi'] > r['lo']]
        info['px_per_uV_rows_min_max'] = (min(ratios), max(ratios)); info['row_amp_range_uV'] = (min(r['hi'] - r['lo'] for r in rows.values()), max(r['hi'] - r['lo'] for r in rows.values()))
    if H.get('mapColours'):
        # the map's colours of the first and last rows against C8 on the div ramp between -c and +c
        e0 = list(H['mapColours'].keys())[0]; ci = R['ids'].index(int(e0)); v0, v1 = d['win']; nc = len(H['mapColours'][e0]); fs = R['fs']; c_ = H['mapC']
        pal = json.load(open('/home/claude/work/proto/shared/palettes.json'))['palettes']['rose']['div']
        md = 0
        for j in range(nc):
            sa = math.floor((v0 + (v1 - v0) * j / nc) * fs); sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / nc) * fs)); sa = max(0, min(n - 1, sa)); sb = max(sa + 1, min(n, sb))
            ks = [k for k in range(C) if bnd[k] < sb and bnd[k + 1] > sa]; u = (min(q[ci, k, 0] for k in ks) + max(q[ci, k, 1] for k in ks)) / 2
            cc = [round(x) for x in ramp(pal, (u + c_) / (2 * c_))]; md = max(md, max(abs(a - b) for a, b in zip(cc, parse_rgb(H['mapColours'][e0][j]))))
        info['map_colour_maxdiff'] = md; info['mapC_expected'] = float(thr * np.mean([noise[R['ids'].index(e)] for e in d['units']]))
    info['texts'] = [t for t in d['texts'] if not t.replace('.', '').isdigit()][:12]
    note('raster_drawn', (k, info))
# ------------------------------------------------ 7. pooled trace
for p in O['pooled']:
    T = R['n_samples'] / R['fs']; K = int(T / 0.02); edges = np.arange(K + 1) * 0.02; Cc = np.zeros(K)
    for e in p['members']: Cc += np.histogram(tm[e], bins=edges)[0]
    x = (np.clip(ndimage.gaussian_filter1d(Cc, 0.04 / 0.02), 0, None).astype(np.float32) / np.float32(len(p['members']))).astype(np.float32)
    REP['pooled'] = dict(K=(K, len(p['x'])), max_abs=absd(x, p['x']), max=float(x.max()))
json.dump(REP, open('out/an/ref_report.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
for k in REP: print(k, json.dumps(REP[k], default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))[:1500])
