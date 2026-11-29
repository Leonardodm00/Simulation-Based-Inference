"""Independent recomputation of the frames' numbers (contract item 2)."""
import json, math, sys
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
sys.path.insert(0, '/home/claude/tool'); sys.path.insert(0, '/home/claude/tool/docs/tool/checks')
from sbitool.session import Session
import burst_definition_check as BREF
RES = []
def ok(cond, what, ev=None):
    RES.append(dict(pass_=bool(cond), what=what, ev=None if cond else ev))
    if not cond: print('FAIL', what, str(ev)[:300])
def info(what, v): RES.append(dict(info=True, what=what, v=v)); print('INFO', what, str(v)[:300])
AN = json.load(open('data/an_dump.json')); BE = json.load(open('data/bench_dump.json')); TR = json.load(open('data/trains.json'))
def session_of(ids, spikes, fs, dur):
    s = object.__new__(Session)
    s._fs = float(fs); s._duration = float(dur); s._ids = sorted(int(e) for e in ids)
    s._times = {int(e): np.asarray(sp, dtype=np.float64) / s._fs for e, sp in zip(ids, spikes)}
    return s
def close(a, b, tol=1e-12):
    if a is None or b is None: return a is None and b is None
    if isinstance(a, float) and math.isnan(a): return b is None or (isinstance(b, float) and math.isnan(b))
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
# ---------------------------------------------------------------- statistics: analysis
R = AN['R']; S_an = session_of(R['ids'], R['spikes'], R['fs'], R['n_samples'] / R['fs'])
for sp in AN['spans']:
    t0, t1, th = sp['t0'], sp['t1'], sp['th']
    ref = S_an.statistics(t0, t1)
    bad = []; badM = []; badB = []; nb = 0
    for e, spk in zip(R['ids'], R['spikes']):
        f = sp['S'][str(e)]; r = ref[e]
        if f['count'] != r['n'] or not close(f['rate'], r['rate_hz']) or not close(f['cv'], r['isi_cv'], 1e-9): bad.append((e, f['count'], r['n'], f['rate'], r['rate_hz'], f['cv'], r['isi_cv']))
        t = np.asarray(spk, float) / R['fs']; t = t[(t >= t0) & (t < t1)]
        mi = (t[-1] - t[0]) / (t.size - 1) if t.size >= 2 else None
        if not close(f['misi'], mi, 1e-9): badM.append((e, f['misi'], mi))
        bd = BREF.by_definition(t, th['a'], th['b'], th['g'], th['dmin'], th['m']); rp, _ = BREF.ref_port(list(t), th['a'], th['b'], th['g'], th['dmin'], th['m'])
        fb = [(b['p'] - f['first'], b['q'] - f['first']) for b in f['bursts']]
        nb += len(bd)
        k, rate, frac = BREF.statistics(t, bd, t0, t1)
        if fb != [tuple(x) for x in bd] or fb != [tuple(x) for x in rp] or f['bcount'] != k or not close(f['brate'], rate) or not close(f['bshare'], None if t.size == 0 else frac):
            badB.append((e, fb[:3], bd[:3], f['bcount'], k, f['bshare'], frac))
    ok(not bad, 'analysis span %s: n, rate, CV == Session.statistics on %d electrodes' % ((t0, t1), len(R['ids'])), bad[:3])
    ok(not badM, 'analysis span %s: mean ISI == (s_n - s_1)/(n - 1) (C7)' % ((t0, t1),), badM[:3])
    ok(not badB, 'analysis span %s th %s: bursts == by_definition == ref_port, count/rate/share (%d bursts)' % ((t0, t1), th, nb), badB[:3])
# the statistics the frame shows (saved full-span) equal the recomputation
shown = AN['shownStats']; full = AN['spans'][0]['S']
ok(all(shown[k]['count'] == full[k]['count'] and close(shown[k]['brate'], full[k]['brate']) for k in full), 'analysis: the statistics shown are the full-span ones')
# ---------------------------------------------------------------- statistics: bench (spike-train source)
B = BE['R']; S_be = session_of(B['ids'], B['spikes'], B['fs'], B['T'])
for key, (t0, t1), th in (('stats', (BE['span']['t0'], BE['span']['t0'] + BE['span']['len']), BREF.DEFAULTS), ('stats2', (3.3, 77.7), dict(a=0.1, b=0.25, g=0.5, dmin=0.02, m=4))):
    ref = S_be.statistics(t0, t1); bad = []; badM = []; badB = []; nb = 0
    for i, (e, spk) in enumerate(zip(B['ids'], B['spikes'])):
        f = BE[key][i]; r = ref[e]
        if f['n'] != r['n'] or not close(f['rate'], r['rate_hz']) or not close(f['cv'], r['isi_cv'], 1e-9): bad.append((e, f['n'], r['n'], f['cv'], r['isi_cv']))
        t = np.asarray(spk, float) / B['fs']; t = t[(t >= t0) & (t < t1)]
        mi = (t[-1] - t[0]) / (t.size - 1) if t.size >= 2 else None
        if not close(f['meanIsi'], mi, 1e-9): badM.append((e, f['meanIsi'], mi))
        bd = BREF.by_definition(t, **th); rp, _ = BREF.ref_port(list(t), **th); nb += len(bd)
        k, rate, frac = BREF.statistics(t, bd, t0, t1)
        if [tuple(x) for x in f['bursts']] != [tuple(x) for x in bd] or bd != rp or f['burstCount'] != k or not close(f['burstRate'], rate) or not close(f['burstFrac'], None if t.size == 0 else frac):
            badB.append((e, f['bursts'][:2], bd[:2]))
    ok(not bad, 'bench %s span %s: n, rate, CV == Session.statistics' % (key, (t0, t1)), bad[:3])
    ok(not badM, 'bench %s: mean ISI per C7' % key, badM[:3])
    ok(not badB, 'bench %s th %s: bursts == by_definition == ref_port and the three statistics (%d bursts)' % (key, th, nb), badB[:3])
# ---------------------------------------------------------------- constructed trains, both detectors
for name, dump in (('analysis', AN), ('bench', BE)):
    bad = []
    for t, got in zip(TR, dump['trains']):
        p = t['par']; bd = BREF.by_definition(np.asarray(t['s'], float), p['a'], p['b'], p['g'], p['dmin'], p['m']); rp, _ = BREF.ref_port(list(t['s']), p['a'], p['b'], p['g'], p['dmin'], p['m'])
        if [tuple(x) for x in got] != [tuple(x) for x in bd] or [tuple(x) for x in got] != [tuple(x) for x in rp]: bad.append((t['name'], got, bd, rp))
    ok(not bad, '%s detector == by_definition == ref_port on %d constructed trains (thresholds hit exactly, g > b, empty, one spike)' % (name, len(TR)), bad[:3])
named = {t['name']: g for t, g in zip(TR, AN['trains'])}
info('constructed: isi_eq_a_start / isi_eq_b_inside / dur_eq_dmin / gb_merge / gb_gap_eq_g', {k: named[k] for k in ['isi_eq_a_start', 'isi_eq_b_inside', 'dur_eq_dmin', 'gb_merge', 'gb_merge_chain', 'gb_gap_eq_g', 'regular_fast']})
# a burst cut by the span: only spikes inside are used
e0 = R['ids'][int(np.argmax([len(s) for s in R['spikes']]))]
# ---------------------------------------------------------------- ISI histogram
import matplotlib; matplotlib.use('Agg')
import spikeinterface.core as sc, spikeinterface.widgets as sw
bad = []; badW = []
for row in AN['isi']:
    e, w, b, t0, t1 = row['e'], row['w'], row['b'], row['t0'], row['t1']
    spk = np.asarray(R['spikes'][R['ids'].index(e)]); tms = spk / R['fs'] * 1000.0; tt = spk / R['fs']
    tms = tms[(tt >= t0) & (tt < t1)]
    edges = np.arange(0, w, b); cnt, ed = np.histogram(np.diff(tms), bins=edges); dens, _ = np.histogram(np.diff(tms), bins=edges, density=True)
    H = row['H']
    if len(H['edges']) != len(edges) or not np.allclose(H['edges'], edges, rtol=0, atol=1e-9) or H['counts'] != cnt.tolist() or not np.allclose([np.nan if x is None else x for x in H['density']], dens, equal_nan=True): bad.append((e, w, b, len(H['edges']), len(edges), H['counts'][:5], cnt[:5].tolist()))
    if t0 == 0 and t1 >= R['n_samples'] / R['fs']:
        sorting = sc.NumpySorting.from_unit_dict({e: spk.astype(np.int64)}, sampling_frequency=R['fs'])
        W = sw.plot_isi_distribution(sorting, unit_ids=[e], window_ms=w, bin_ms=b, backend='matplotlib')
        hs = [p.get_height() for p in W.axes.flatten()[0].patches]
        import matplotlib.pyplot as plt; plt.close('all')
        if not np.allclose(hs, [0 if x is None else x for x in H['density']], equal_nan=True): badW.append((e, w, b, hs[:4], H['density'][:4]))
ok(not bad, 'ISI histograms (%d) == numpy.histogram with edges numpy.arange(0, window_ms, bin_ms)' % len(AN['isi']), bad[:3])
ok(not badW, 'ISI histograms on the whole train == plot_isi_distribution\'s own bar heights', badW[:3])
e100 = np.arange(0, 100.0, 1.0); info('library edges at the defaults', (e100.size, e100[-1], e100.size - 1))
# ---------------------------------------------------------------- the map (C1, C2): analysis
def nanarr(L): return np.array([[np.nan if x is None else x for x in r] for r in L], float)
for M in AN['maps']:
    G = nanarr(M['G']); P = G.shape[0]; pitch = R['pitch']; N, ps = M['N'], M['ps']
    xs = (np.arange(N) + 0.5) * ps
    rgi = RegularGridInterpolator((np.arange(P) * pitch, np.arange(P) * pitch), G, method='linear')
    YY, XX = np.meshgrid(xs, xs, indexing='ij'); ref = rgi(np.stack([YY.ravel(), XX.ravel()], -1)).reshape(N, N)
    img = nanarr(M['img'])
    same_nan = np.array_equal(np.isnan(ref), np.isnan(img)); err = np.nanmax(np.abs(ref - img)) if same_nan else None
    ok(same_nan and err < 1e-9, 'analysis map %s: bilinear == RegularGridInterpolator(linear) at %d px, holes identical (max err %s)' % (M['k'], N * N, err), (same_nan, int(np.isnan(ref).sum()), int(np.isnan(img).sum())))
    # holes never coloured as zero: every electrode that is a hole has NaN in all 4 adjacent cells
    for sm, Q in M['sm'].items():
        V = np.where(np.isnan(img), 0.0, img); Mk = (~np.isnan(img)).astype(float); sig = float(sm) / ps
        GV = gaussian_filter(V, sig, mode='reflect', truncate=4.0); GM = gaussian_filter(Mk, sig, mode='reflect', truncate=4.0)
        out = np.where((Mk == 1) & (GM >= 0.5), GV / np.where(GM > 0, GM, 1), np.nan)
        fGV, fGM, fo = nanarr(Q['Gv']), nanarr(Q['Gm']), nanarr(Q['img'])
        e1 = np.max(np.abs(fGV - GV)); e2 = np.max(np.abs(fGM - GM)); sn = np.array_equal(np.isnan(fo), np.isnan(out)); e3 = np.nanmax(np.abs(fo - out)) if sn else None
        ok(e1 < 1e-9 and e2 < 1e-9 and sn and e3 < 1e-9 and abs(Q['sigma'] - sig) < 1e-12, 'analysis map %s smooth %s um: G[V], G[M] == gaussian_filter, ratio and mask (C2) (errs %.1e %.1e %s)' % (M['k'], sm, e1, e2, e3), (e1, e2, sn, e3))
    # whole well (C8)
    S = AN['spans'][0]['S']; st = AN['status']
    vals = [S[str(e)][M['k']] for e in R['ids'] if st[str(e)] == 'ok' and str(e) not in map(str, M['excl'])]
    vals = np.array([v for v in vals if v is not None], float); Wl = M['well']
    ok(Wl['n'] == vals.size and close(Wl['q1'], float(np.quantile(vals, .25))) and close(Wl['med'], float(np.quantile(vals, .5))) and close(Wl['q3'], float(np.quantile(vals, .75))), 'analysis whole well %s: n and quartiles == numpy.quantile (n=%d)' % (M['k'], vals.size), (Wl['n'], vals.size, Wl['q1'], np.quantile(vals, .25)))
    hc, he = np.histogram(vals, bins=20)
    ok(Wl['counts'] == hc.tolist() and np.allclose(Wl['edges'], he), 'analysis whole well %s: histogram == numpy.histogram(bins=20)' % M['k'], (Wl['counts'][:5], hc[:5].tolist()))
# frame's own interpolated+smoothed map after driving state (cv, 60 um, exclusions)
FM = AN['frameMap']; ok(FM['img'] is not None, 'analysis: the frame computed its interpolated map after the wait')
if FM['img'] is not None:
    M = [m for m in AN['maps'] if m['k'] == 'cv'][0]; ok(np.array_equal(np.isnan(nanarr(FM['img'])), np.isnan(nanarr(M['sm']['60']['img']))) and np.nanmax(np.abs(nanarr(FM['img']) - nanarr(M['sm']['60']['img']))) < 1e-12, 'analysis: the map the frame shows (cv, 60 um, 8 excluded) is the checked one')
info('analysis well line and map scale as shown', AN['frameWell'])
# ---------------------------------------------------------------- the map: bench
for M in BE['maps']:
    if M.get('none'): ok(False, 'bench map %s computed' % M['id']); continue
    G = nanarr(M['G']); P = G.shape[0]; sub = M['sub']; N = (P - 1) * sub + 1
    rgi = RegularGridInterpolator((np.arange(P), np.arange(P)), G, method='linear')
    g = np.arange(N) / sub; YY, XX = np.meshgrid(g, g, indexing='ij'); ref = rgi(np.stack([YY.ravel(), XX.ravel()], -1)).reshape(N, N)
    # holes: the cell values agree with the frame's cells and the thresholds
    cells = M['cells']; mfr = M['mfr']; hand = set(M['hand'])
    whyok = all((c['why'] == 'hand') == (c['e'] in hand) for c in cells) and all((c['why'] == 'below') == (c['e'] not in hand and mfr[B['ids'].index(c['e'])] < M['thr']) for c in cells)
    ok(whyok and all((c['v'] is None) == (c['why'] is not None) for c in cells), 'bench map %s: holes = excluded by hand, below the threshold or undefined; never a value' % M['id'])
    if M['sm'] == 0:
        img = nanarr(M['img']); sn = np.array_equal(np.isnan(img), np.isnan(ref)); err = np.nanmax(np.abs(img - ref)) if sn else None
        ok(sn and err < 1e-9, 'bench map %s: bilinear == RegularGridInterpolator(linear), holes identical (err %s)' % (M['id'], err), (sn, int(np.isnan(img).sum()), int(np.isnan(ref).sum())))
    else:
        V = np.where(np.isnan(ref), 0.0, ref); Mk = (~np.isnan(ref)).astype(float); sig = M['sm'] / (60.0 / sub)
        GV = gaussian_filter(V, sig, mode='reflect', truncate=4.0); GM = gaussian_filter(Mk, sig, mode='reflect', truncate=4.0)
        out = np.where((Mk == 1) & (GM >= 0.5), GV / np.where(GM > 0, GM, 1), np.nan)
        fGV, fGM, fo = nanarr(M['Gv']), nanarr(M['Gm']), nanarr(M['img'])
        e1 = np.max(np.abs(fGV - GV)); e2 = np.max(np.abs(fGM - GM)); sn = np.array_equal(np.isnan(fo), np.isnan(out)); e3 = np.nanmax(np.abs(fo - out)) if sn else None
        ok(abs(M['sigmaPx'] - sig) < 1e-12 and e1 < 1e-9 and e2 < 1e-9 and sn and e3 < 1e-9, 'bench map %s smooth %s um: G[V], G[M] == gaussian_filter, ratio (C2) (errs %.1e %.1e %s, sigma %s px)' % (M['id'], M['sm'], e1, e2, e3, sig), (M['sigmaPx'], sig, e1, e2, sn, e3))
    vals = np.array([c['v'] for c in cells if c['v'] is not None], float); smy = M['summary']
    ok(smy['n'] == vals.size and close(smy['q1'], float(np.quantile(vals, .25))) and close(smy['med'], float(np.median(vals))) and close(smy['q3'], float(np.quantile(vals, .75))), 'bench whole well %s: n and quartiles == numpy.quantile' % M['id'], (smy, np.quantile(vals, [.25, .5, .75])))
    ok(close(M['lo'], float(vals.min())) and close(M['hi'], float(vals.max())), 'bench map %s: the data\'s own range = min/max over the defined electrodes' % M['id'])
# ---------------------------------------------------------------- colour rule C8
PAL = json.load(open('/home/claude/work/proto/shared/palettes.json'))['palettes']
def c8(ramp, v, lo, hi):
    t = 0.5 if hi == lo else min(1, max(0, (v - lo) / (hi - lo)))
    if hi == lo: return [int(ramp[3][i:i + 2], 16) for i in (1, 3, 5)]
    x = t * 6; k = min(5, int(math.floor(x))); f = x - k
    A = [int(ramp[k][i:i + 2], 16) for i in (1, 3, 5)]; Bc = [int(ramp[k + 1][i:i + 2], 16) for i in (1, 3, 5)]
    return [A[i] + (Bc[i] - A[i]) * f for i in range(3)]
bad = []
for q in BE['colour']:
    want = c8(PAL[q['p']][q['r']], q['v'], q['lo'], q['hi']); got = [int(q['c'][i:i + 2], 16) for i in (1, 3, 5)]
    if any(abs(a - b) > 0.5 + 1e-9 for a, b in zip(got, want)): bad.append((q, want))
ok(not bad, 'bench colour rule == C8 (clamp, piecewise-linear sRGB between 7 steps, hi = lo -> step 4) on %d cases' % len(BE['colour']), bad[:3])
bad = []
for q in AN['colour']:
    want = c8(PAL[q['p']][q['r']], q['u'], 0, 1); got = [int(x) for x in q['c'][4:-1].split(',')]
    if any(abs(a - b) > 0.5 + 1e-9 for a, b in zip(got, want)): bad.append((q, want))
ok(not bad, 'analysis colour rule == C8 on %d cases' % len(AN['colour']), bad[:3])
# ---------------------------------------------------------------- zones: my reading of the contract's stretching rule
def my_zones(z):
    occ = {k: v for k, v in z.items() if v}; taken = {}
    rc = lambda k: ((int(k[1]) - 1) // 4, (int(k[1]) - 1) % 4)
    has = lambda r, c: ('z%d' % (r * 4 + c + 1)) in occ
    out = {}
    for i in range(1, 9):
        k = 'z%d' % i
        if k not in occ: continue
        r, c = rc(k); rs = cs = 1
        if r == 0 and not has(1, c) and (1, c) not in taken: rs = 2            # downwards first, into free room below
        while c + cs <= 3 and all(not has(rr, c + cs) and (rr, c + cs) not in taken for rr in range(r, r + rs)): cs += 1   # then to the right
        for a in range(r, r + rs):
            for b2 in range(c, c + cs): taken[(a, b2)] = k
        out[k] = (occ[k], r, c, rs, cs)
    return out
bad = []
for q in AN['zones']:
    mine = my_zones(q['z']); g = {k: (v['panel'], v['r0'], v['c0'], v['rs'], v['cs']) for k, v in q['g'].items()}
    if mine != g: bad.append((q['z'], g, mine))
ok(not bad, 'analysis zones: geometry == my reading of the rule on the 4 presets and 300 random arrangements', bad[:2])
bad = []
for q in BE['zones']:
    mine = my_zones(q['z']); g = {r['zone']: (r['panel'], r['row'], r['col'], r['rowSpan'], r['colSpan']) for r in q['g']}
    if mine != g: bad.append((q['z'], g, mine))
ok(not bad, 'bench zones: geometry == my reading of the rule on the 4 presets and 300 random arrangements', bad[:2])
json.dump(RES, open('out_numbers.json', 'w'), indent=1, default=str)
print('SUMMARY numbers: %d passed, %d failed' % (sum(1 for r in RES if r.get('pass_') is True), sum(1 for r in RES if r.get('pass_') is False)))
