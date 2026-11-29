"""Check of the burst statistic's definition (D-217) before any implementation.

Two independent statements of the MaxInterval detector are compared on random
and planted spike trains:

  ref_port      a line-by-line port of `mi.find.bursts` of the R package sjemea
                (R/maxinterval.R, GPL, S. Eglen; the function that the code of
                Cotterill et al. 2016, J Neurophysiol 116:306, calls), three
                phases: detection, merging, quality control;
  by_definition the definition as written in the decision log: the train is
                cut at every inter-spike interval > b; inside each piece the
                burst starts at the first spike whose next interval is < a and
                runs to the piece's last spike; then merging and the two
                quality rules.

It also checks two statements made with the definition:
  (S1) with g <= b the merging phase never merges anything;
  (S2) the statistics on a planted train equal the planted values.

Run:  python3 docs/tool/checks/burst_definition_check.py
Needs numpy only. Pure ASCII.
"""
import sys

import numpy as np

DEFAULTS = dict(a=0.17, b=0.3, g=0.2, dmin=0.01, m=3)   # Cotterill 2016, Table 1


def ref_port(spikes, a, b, g, dmin, m):
    """Port of sjemea::mi.find.bursts. Returns (bursts, n_merged): bursts is a
    list of (beg, end), 0-based inclusive spike indices."""
    n_sp = len(spikes)
    bursts = []                      # rows [beg, end, ibi], 1-based as in R
    last_end = float("nan")
    in_burst = False
    beg = None
    n = 2
    while n <= n_sp:
        next_isi = spikes[n - 1] - spikes[n - 2]
        if in_burst:
            if next_isi > b:
                end = n - 1
                in_burst = False
                ibi = spikes[beg - 1] - last_end
                last_end = spikes[end - 1]
                bursts.append([beg, end, ibi])
        else:
            if next_isi < a:
                beg = n - 1
                in_burst = True
        n += 1
    if in_burst:
        end = n_sp
        ibi = spikes[beg - 1] - last_end
        bursts.append([beg, end, ibi])
    if not bursts:
        return [], 0
    # phase 2: merge backwards the bursts whose IBI < g
    merge = [k for k, row in enumerate(bursts) if row[2] < g]   # NaN < g is False
    for k in reversed(merge):
        bursts[k - 1][1] = bursts[k][1]
    bursts = [row for k, row in enumerate(bursts) if k not in set(merge)]
    # phase 3: reject short bursts
    out = []
    for beg, end, _ in bursts:
        length = end - beg + 1
        durn = spikes[end - 1] - spikes[beg - 1]
        if durn < dmin or length < m:
            continue
        out.append((beg - 1, end - 1))
    return out, len(merge)


def by_definition(spikes, a, b, g, dmin, m):
    """The definition of the log, written from the pieces between long ISIs."""
    s = np.asarray(spikes, dtype=float)
    n = s.size
    if n < 2:
        return []
    d = np.diff(s)                                   # d[i] = s[i+1] - s[i]
    cuts = np.flatnonzero(d > b)                     # piece boundaries
    first = np.concatenate(([0], cuts + 1))          # first spike of each piece
    last = np.concatenate((cuts, [n - 1]))           # last spike of each piece
    p1 = []
    for u, v in zip(first, last):
        if v == u:
            continue
        starts = np.flatnonzero(d[u:v] < a)
        if starts.size:
            p1.append([u + int(starts[0]), int(v)])
    # merging: gap between first spike of a burst and last spike of the previous
    merged = []
    for p, q in p1:
        if merged and (s[p] - s[p1_prev_q]) < g:
            merged[-1][1] = q
        else:
            merged.append([p, q])
        p1_prev_q = q
    return [(p, q) for p, q in merged
            if (q - p + 1) >= m and (s[q] - s[p]) >= dmin]


def statistics(spikes, bursts, t0, t1):
    n = len(spikes)
    k = len(bursts)
    in_burst = sum(q - p + 1 for p, q in bursts)
    rate_per_min = k / ((t1 - t0) / 60.0)
    frac = (in_burst / n) if n > 0 else float("nan")
    return k, rate_per_min, frac


def random_train(rng, kind):
    if kind == "poisson":
        rate = rng.uniform(0.2, 20.0)
        return np.cumsum(rng.exponential(1.0 / rate, size=rng.integers(0, 400)))
    if kind == "gamma":
        shape = rng.uniform(0.3, 3.0)
        scale = rng.uniform(0.01, 1.0)
        return np.cumsum(rng.gamma(shape, scale, size=rng.integers(0, 400)))
    if kind == "bursty":
        t, out = 0.0, []
        for _ in range(rng.integers(1, 40)):
            t += rng.exponential(rng.uniform(0.2, 5.0))
            for _ in range(rng.integers(1, 12)):
                t += rng.exponential(rng.uniform(0.002, 0.25))
                out.append(t)
        return np.array(out)
    if kind == "grid":                 # intervals exactly on the thresholds
        vals = np.array([0.0, 0.005, 0.01, 0.17, 0.2, 0.3, 0.31, 0.5, 1.0])
        return np.cumsum(rng.choice(vals, size=rng.integers(0, 60)))
    raise ValueError(kind)


def main():
    rng = np.random.default_rng(20261129)
    results = []

    # (1) the two statements agree, defaults and random parameters
    n_cmp, n_bad = 0, 0
    merged_when_g_le_b, merged_when_g_gt_b, n_g_le_b, n_g_gt_b = 0, 0, 0, 0
    for trial in range(6000):
        kind = ("poisson", "gamma", "bursty", "grid")[trial % 4]
        s = random_train(rng, kind)
        if trial % 3 == 0:
            par = dict(DEFAULTS)
        else:
            a = rng.choice([0.05, 0.1, 0.17, 0.2, 0.3])
            b = a + rng.choice([0.0, 0.05, 0.13, 0.3])
            par = dict(a=float(a), b=float(b),
                       g=float(rng.choice([0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0])),
                       dmin=float(rng.choice([0.0, 0.01, 0.05, 0.2])),
                       m=int(rng.choice([2, 3, 4, 6])))
        ref, n_merge = ref_port(list(s), **par)
        mine = by_definition(s, **par)
        n_cmp += 1
        n_bad += int(ref != mine)
        if par["g"] <= par["b"]:
            n_g_le_b += 1
            merged_when_g_le_b += n_merge
        else:
            n_g_gt_b += 1
            merged_when_g_gt_b += n_merge
    results.append(("definition == reference port on %d trains" % n_cmp, n_bad == 0,
                    "%d disagreements" % n_bad))
    results.append(("(S1) g <= b: no merge in %d trains" % n_g_le_b,
                    merged_when_g_le_b == 0, "%d merges" % merged_when_g_le_b))
    results.append(("(S1, control) g > b: merges do happen in %d trains" % n_g_gt_b,
                    merged_when_g_gt_b > 0, "%d merges" % merged_when_g_gt_b))

    # (2) planted train: isolated spikes every 1 s for 120 s, and 12 bursts of
    #     5 spikes at 20 ms, one every 10 s starting at 0.5 s.
    #     Expected: K = 12; rate = 12 / 2 min = 6 per min; 60 of 180 spikes.
    back = np.arange(0.0, 120.0, 1.0)                          # 120 spikes
    burst = np.concatenate([0.5 + 10.0 * k + 0.02 * np.arange(5) for k in range(12)])
    s = np.sort(np.concatenate([back, burst]))
    b_ref, _ = ref_port(list(s), **DEFAULTS)
    k, rate, frac = statistics(s, by_definition(s, **DEFAULTS), 0.0, 120.0)
    ok = (k == 12 and abs(rate - 6.0) < 1e-12 and abs(frac - 60.0 / 180.0) < 1e-12
          and b_ref == by_definition(s, **DEFAULTS))
    results.append(("(S2) planted train: K, rate, fraction", ok,
                    "K=%d rate=%.6f/min fraction=%.6f" % (k, rate, frac)))

    # (3) edge cases: empty, one spike, two spikes, all-equal times
    edge_ok = True
    for s in (np.array([]), np.array([1.0]), np.array([1.0, 1.05]),
              np.array([2.0, 2.0, 2.0]), np.array([0.0, 0.05, 0.1])):
        r, _ = ref_port(list(s), **DEFAULTS)
        edge_ok &= (r == by_definition(s, **DEFAULTS))
    three_equal = by_definition(np.array([2.0, 2.0, 2.0]), **DEFAULTS)
    three_fast = by_definition(np.array([0.0, 0.05, 0.1]), **DEFAULTS)
    results.append(("edge cases agree; 3 equal times rejected (duration 0 < 0.01 s); "
                    "3 spikes over 0.1 s kept", edge_ok and three_equal == []
                    and three_fast == [(0, 2)], "%r %r" % (three_equal, three_fast)))

    width = max(len(r[0]) for r in results)
    for name, ok, detail in results:
        print("%-4s %-*s  %s" % ("PASS" if ok else "FAIL", width, name, detail))
    n_fail = sum(1 for r in results if not r[1])
    print("%d passed, %d failed" % (len(results) - n_fail, n_fail))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
