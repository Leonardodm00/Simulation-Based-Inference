# Trains constructed for the burst detectors: intervals exactly on thresholds, g > b, random.
import json, numpy as np
rng = np.random.default_rng(777)
D = dict(a=0.17, b=0.3, g=0.2, dmin=0.01, m=3)
cases = []
def add(name, s, par=D):
    cases.append(dict(name=name, s=[float(x) for x in s], par=par))
# exact thresholds (as cumulative sums of exactly representable? no: chosen floats)
add('isi_eq_a_start', np.cumsum([0, 0.17, 0.1, 0.1]))          # d=0.17 == a does not start
add('isi_eq_b_inside', np.cumsum([0, 0.1, 0.3, 0.1]))          # d=0.3 == b stays inside
add('isi_just_above_b', np.cumsum([0, 0.1, 0.30000001, 0.1, 0.1]))
add('dur_eq_dmin', [1.0, 1.005, 1.01])                          # duration 0.01 == dmin kept? (float)
add('m_eq', [0, 0.05, 0.1])
add('m_below', [0, 0.05])
add('one_spike', [3.0]); add('empty', [])
add('regular_fast', np.arange(0, 5, 0.1))                       # one long burst
# g > b: merging active
P2 = dict(a=0.1, b=0.2, g=0.5, dmin=0.0, m=2)
add('gb_merge', [0, 0.05, 0.1, 0.35, 0.4, 0.45, 1.5, 1.55], P2)
add('gb_merge_chain', [0, 0.05, 0.3, 0.35, 0.6, 0.65, 0.9, 0.95], P2)
add('gb_gap_eq_g', [0, 0.05, 0.55, 0.6], P2)                    # gap exactly g -> no merge
P3 = dict(a=0.2, b=0.2, g=1.0, dmin=0.05, m=3)
for k in range(150):
    kind = k % 3
    if kind == 0: s = np.cumsum(rng.exponential(1 / rng.uniform(0.5, 30), size=rng.integers(0, 300)))
    elif kind == 1: s = np.cumsum(rng.choice([0.0, 0.01, 0.17, 0.2, 0.3, 0.5, 1.0], size=rng.integers(0, 80)))
    else:
        t, out = 0.0, []
        for _ in range(rng.integers(1, 30)):
            t += rng.exponential(rng.uniform(0.2, 3)); 
            for _ in range(rng.integers(1, 10)): t += rng.exponential(rng.uniform(0.003, 0.2)); out.append(t)
        s = np.array(out)
    par = [D, P2, P3, dict(a=0.05, b=0.1, g=0.0, dmin=0.2, m=6)][k % 4]
    add('rand%d' % k, s, par)
json.dump(cases, open('data/trains.json', 'w'))
print(len(cases))
