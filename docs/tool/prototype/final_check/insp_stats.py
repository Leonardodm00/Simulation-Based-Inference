import json, sys, numpy as np
sys.path.insert(0, '/home/claude/tool')
from sbitool.session import Session
D = json.load(open('insp_stats.json'))
bad = 0; n = 0
for case in D:
    S = object.__new__(Session)
    S._times = {int(k): np.asarray(v, dtype=float) for k, v in case['times'].items()}
    S._ids = sorted(S._times); S._duration = case['T']
    try:
        ref = S.statistics(*case['span'])
    except Exception as e:
        print('Session.statistics failed:', repr(e)[:200]); break
    for e, r in ref.items():
        f = case['stats'][str(e)]; n += 1
        ok = f['count'] == r['n'] and abs(f['rate'] - r['rate_hz']) < 1e-9 * max(1, r['rate_hz']) and \
             ((f['cv'] is None and r['isi_cv'] is None) or (f['cv'] is not None and r['isi_cv'] is not None and abs(f['cv'] - r['isi_cv']) < 1e-9))
        if not ok:
            bad += 1
            if bad < 5: print('mismatch', case['rec'], case['span'], e, f, r)
print('electrode-span cases', n, 'mismatches', bad)
