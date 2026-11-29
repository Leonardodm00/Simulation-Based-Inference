# The burst statistics (defined 2026-11-29) -- the statement the frames implement

For an electrode e and a span [t0, t1) of the recording, 0 <= t0 < t1 <= T_rec [s], let s_1 <= ... <= s_n be the
spike times of e in [t0, t1), n = n_e(t0, t1), and d_i = s_{i+1} - s_i, i = 1, ..., n - 1, the inter-spike
intervals [s]. Five thresholds, the same for every electrode:

| id | symbol | meaning | default | constraint |
|---|---|---|---|---|
| `burst_max_begin_isi_s` | a | the largest interval that can start a burst | 0.17 s | 0 < a <= b |
| `burst_max_end_isi_s` | b | the largest interval allowed inside a burst | 0.3 s | b >= a |
| `burst_min_ibi_s` | g | the smallest gap between two bursts | 0.2 s | g >= 0 |
| `burst_min_duration_s` | D_min | the smallest duration of a burst | 0.01 s | D_min >= 0 |
| `burst_min_spikes` | m | the smallest number of spikes in a burst | 3 | integer m >= 2 |

- Phase 1, detection. Cut the train at every i with d_i > b: pieces [u, v] of consecutive spikes with
  d_j <= b for u <= j < v. In a piece with v > u, p = min{ i in {u, ..., v - 1} : d_i < a }; if p exists the
  piece carries one candidate burst, the spikes p, ..., v; otherwise none.
- Phase 2, merging. For consecutive candidates (p_{k-1}, q_{k-1}) and (p_k, q_k), the gap is
  G_k = s_{p_k} - s_{q_{k-1}}; candidate k is merged into its predecessor iff G_k < g; chains merge into one.
- Phase 3, quality. A burst (p, q) is kept iff q - p + 1 >= m and s_q - s_p >= D_min.
- The bursts kept: (p_k, q_k), k = 1, ..., K_e(t0, t1).

Per electrode e and span [t0, t1), for fixed (a, b, g, D_min, m):
- burst count K_e(t0, t1) [a count] (id `stat_burst_count`);
- burst rate K_e(t0, t1) / ((t1 - t0) / 60) [bursts per minute] (id `stat_burst`; the user's "MBR");
- share of spikes in bursts (sum over k of (q_k - p_k + 1)) / n_e(t0, t1), in [0, 1], undefined only for
  n_e(t0, t1) = 0 (id `stat_burst_spike_fraction`).
No burst found (always so for n_e(t0, t1) < m) is a count and a rate of 0, not an undefined value.

Facts to state where relevant: the comparisons are strict (< a starts, > b ends, < g merges, < m or < D_min
rejects); with g <= b phase 2 never merges (two candidates are always separated by an interval above b), so it
is inactive at the defaults; only spikes inside the span are used, so a burst crossing t0 or t1 is seen by its
part inside; the thresholds are absolute times, so a train whose intervals stay below a (regular firing above
1 / a = 5.9 Hz at the default) is one long burst. The statistics describe a recording for inspection; they
enter neither the extraction, nor the windows, nor the training.

Sources (for the texts; a frame shows no citation key, only plain words): the MaxInterval method and its five
values, as used and recommended in Cotterill et al. 2016, J Neurophysiol 116:306-321 (read in full); the three
numbers as the R package meaRtools reports them per electrode (Gelfman et al. 2018, PLoS Comput Biol
14:e1006506, read in full); the reference function `mi.find.bursts` of the R package sjemea (read). Defined;
not yet in the package (`sbitool`'s `Session.statistics` returns n, rate_hz, isi_cv).

Reference to check a frame's detector against: `/home/claude/tool/docs/tool/checks/burst_definition_check.py`
(`by_definition(spikes, a, b, g, dmin, m)` and `ref_port(...)`, both returning 0-based inclusive (first, last)
spike indices).
