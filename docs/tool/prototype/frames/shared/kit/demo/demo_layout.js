// The kit demo's layout (README.md, "A worked example"): four panels on seeded illustrative data (demo_data.py), two
// run steps, a flag, a problem, the time navigator and the n-dimensional view. Everything here is CONTENT: what each
// panel draws, its information, its parameters, its steps, the model's names. The shell is the kit's.
function kitLayout(kit) {
  var D = kit.data, Dr = kit.draw();
  // ---------------------------------------------------------------- computations (run by the steps, never by a drawing)
  // two subjects (added 2026-12-02 (2)): culture_02 is the demo's second recording, 40 s long (the first 40 s of the same planted train)
  function TT(subj) { return subj === 'culture_02' ? 40 : D.T; }
  function actOf(subj) { return D.act.slice(0, Math.round(TT(subj) / D.dt)); }
  function intervals(subj) { var e = D.events.filter(function (t) { return t < TT(subj); }), out = []; for (var i = 1; i < e.length; i++) out.push(1000 * (e[i] - e[i - 1])); return out; }
  function histogram(v, bins) { var lo = 0, hi = 400, ed = [], c = []; for (var i = 0; i <= bins; i++) ed.push(lo + (hi - lo) * i / bins); for (i = 0; i < bins; i++) c.push(0);
    v.forEach(function (x) { var k = Math.floor((x - lo) / (hi - lo) * bins); if (k >= 0 && k < bins) c[k]++; }); return { edges: ed, counts: c, n: v.length, over: v.filter(function (x) { return x >= hi; }).length }; }
  // the standard normal quantile (Acklam's rational approximation, relative error below 1.2e-9)
  function probit(p) { var a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239], b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
      c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783], e = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416], q, r;
    if (p < 0.02425) { q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((e[0] * q + e[1]) * q + e[2]) * q + e[3]) * q + 1); }
    if (p > 1 - 0.02425) return -probit(1 - p); q = p - 0.5; r = q * q; return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
  function rateCurve(sm, level, subj) { var act = actOf(subj), dt = D.dt, n = act.length, xs = [], ys = [], lo = [], hi = [], z = probit((1 + level) / 2), half = Math.ceil(3 * sm / dt);
    for (var i = 0; i < n; i++) { var s = 0, w = 0; for (var k = -half; k <= half; k++) { var j = i + k; if (j < 0 || j >= n) continue; var g = Math.exp(-0.5 * Math.pow(k * dt / sm, 2)); s += g * act[j]; w += g; }
      var cnt = s / w, r = cnt / dt, neff = w * w / (function () { var q = 0; for (var k2 = -half; k2 <= half; k2++) { var j2 = i + k2; if (j2 >= 0 && j2 < n) q += Math.exp(-Math.pow(k2 * dt / sm, 2)); } return q; })();
      var se = Math.sqrt(Math.max(cnt, 0.5) / neff) / dt; xs.push((i + 0.5) * dt); ys.push(r); lo.push(Math.max(0, r - z * se)); hi.push(r + z * se); }
    return { xs: xs, ys: ys, lo: lo, hi: hi, level: level }; }
  function corr(Dw) { var n = Dw.length, p = Dw[0].length, mu = [], sd = [], i, j, k, m = [];
    for (j = 0; j < p; j++) { var s = 0; for (i = 0; i < n; i++) s += Dw[i][j]; mu.push(s / n); }
    for (j = 0; j < p; j++) { var q = 0; for (i = 0; i < n; i++) q += Math.pow(Dw[i][j] - mu[j], 2); sd.push(Math.sqrt(q / (n - 1))); }
    for (j = 0; j < p; j++) { m.push([]); for (k = 0; k < p; k++) { var c = 0; for (i = 0; i < n; i++) c += (Dw[i][j] - mu[j]) * (Dw[i][k] - mu[k]); m[j].push(c / (n - 1) / (sd[j] * sd[k])); } } return m; }
  var GROUPS = ['subregion 1', 'subregion 2', 'subregion 3'];
  // added 2026-12-02 (2): a small probe, 8 x 8 electrodes; subregions by quadrant (column 1 in none); statuses planted
  var EL = []; (function () { var exc = [10, 27], low = [5, 40, 47, 58]; for (var r = 0; r < 8; r++) for (var c = 0; c < 8; c++) { var n = r * 8 + c + 1;
    EL.push({ id: 'e' + n, n: n, r: r, c: c, reg: c === 0 ? 0 : 1 + 3 * Math.min(2, Math.floor(r / 3)) + (c <= 3 ? 0 : c <= 5 ? 1 : 2),   /* (2026-12-12) nine subregions, so the probe shows all nine */ st0: exc.indexOf(n) >= 0 ? 'excluded' : low.indexOf(n) >= 0 ? 'below' : 'analysed' }); } })();
  function stOf(S, e) { return (S.params.excluded || []).indexOf(e.id) >= 0 ? 'excluded' : e.st0; }
  function nSel(S) { return EL.filter(function (e) { return S.sel[e.id]; }).length; }
  var LAY = {
    id: 'kitdemo', name: 'Kit demo', section: 'demo', configPath: 'project/sbitool.json',
    // U4 / U6: the recordings come from the kit's illustrative project (gen_demo.py passes them); the model's name is the kit's
    topbar: { subject: { name: 'Recording', default: D.subjects[0].id, options: D.subjects }, items: [] },
    // GD11 / D-241: the frames' ONE placeholder model (kit/placeholder_model.json, its first six), passed in the data by gen_demo.py
    model: D.model,
    params: [
      { id: 'bins', explain: { plain: 'The number of bins the intervals are counted in.', formal: 'n_{bins} equal bins between the smallest and the largest interval.' }, name: 'Bins', unit: '', kind: 'int', range: [5, 120], default: 30, step: 1, options: [{ v: 15, label: '15' }, { v: 30, label: '30' }, { v: 60, label: '60' }], key: 'demo.intervals.bins' },
      { id: 'factors', explain: { plain: 'The bandwidths of the kernel, as multiples of the median interval.', formal: 'h_{k} = f_{k} \u00b7 median(\u0394t).' }, name: 'Kernel bandwidths', unit: '\u00d7 median', kind: 'float', list: true, range: [0.05, 20], default: [0.5, 1, 2], options: [{ v: [0.5, 1, 2], label: '0.5 to 2' }, { v: [0.25, 0.5, 1, 2, 4], label: '0.25 to 4' }, { v: [1], label: '1' }], key: 'demo.kernel.factors' },
      { id: 'smooth', explain: { plain: 'How wide the window that smooths the event rate is.', formal: 'A Gaussian kernel of standard deviation \u03c3 = the width, in seconds.' }, name: 'Smoothing width', unit: 's', kind: 'float', range: [0.1, 10], default: 1.0, step: 0.1, key: 'demo.rate.smoothing_s' },
      { id: 'level', explain: { plain: 'How much of the band\u2019s probability the shaded band holds.', formal: 'The band is r(t) \u00b1 z_{(1+\u03b1)/2} \u00b7 s(t), with \u03b1 the level.' }, name: 'Band level', unit: '', kind: 'float', range: [0.5, 0.999], step: 0.001, display: { factor: 100, unit: '%' }, default: 0.95, options: [{ v: 0.9, label: '90 %' }, { v: 0.95, label: '95 %' }, { v: 0.99, label: '99 %' }], key: 'demo.rate.band_level' },
      { id: 'excluded', explain: { plain: 'Electrodes left out of every computation by hand.', formal: 'The set E_{out}; every sum runs over the electrodes not in it.' }, name: 'Excluded by hand', unit: '', kind: 'ids', noun: 'electrodes', noun1: 'electrode', default: [], key: 'demo.probe.excluded' },
      { id: 'burst_min_spikes', name: 'Fewest spikes in a burst', unit: 'spikes', kind: 'int', range: [2, 20], default: 5, options: [{ v: 3, label: '3' }, { v: 5, label: '5' }, { v: 10, label: '10' }], key: 'demo.bursts.min_spikes' },
      { id: 'n_pred', explain: { plain: 'How many parameter draws from the posterior are simulated for the check.', formal: 'N draws \u03b8_{i} ~ p(\u03b8 | x_{o}), each simulated once.' }, name: 'Posterior draws simulated', unit: '', kind: 'int', range: [10, 1000], default: 100, options: [{ v: 50, label: '50' }, { v: 100, label: '100' }, { v: 200, label: '200' }], key: 'demo.predictive.n_draws' },
      { id: 'method', explain: { plain: 'How events are detected (fixed in this configuration).', formal: 'The detector\u2019s mode; one value is accepted here.' }, name: 'Detection method', unit: '', kind: 'choice', options: [{ v: 'by_channel', label: 'By channel' }], default: 'by_channel', fixed: 'The only method the pipeline\u2019s schema accepts', key: 'demo.detection.method' },
      { id: 'standardise', explain: { plain: 'Whether every feature is scaled to unit variance before the embedding.', formal: 'z_{j} = (x_{j} \u2212 \u03bc_{j}) / \u03c3_{j}.' }, name: 'Standardise the features', unit: '', kind: 'bool', default: true, key: 'demo.embedding.standardise' }],
    steps: [
      { id: 'summaries', name: 'Summaries', group: 'prep', needs: [], params: ['bins', 'smooth', 'level', 'factors', 'burst_min_spikes', 'method'], short: 'Summaries', route: 'both', ms: 1600,
        compute: function (P, data, res, ex, subj) { return { hist: histogram(intervals(subj), P.bins), rate: rateCurve(P.smooth, P.level, subj), corr: corr(D.draws) }; } },
      { id: 'embedding', name: 'Embedding', short: 'Embedding', group: 'an', needs: ['summaries'], params: ['standardise', 'factors'], route: 'both', ms: 1800,
        compute: function (P) { return D.pca[P.standardise ? 'std' : 'centred']; } },
      { id: 'predictive', name: 'Predictive check', short: 'Predictive check', group: 'an', needs: ['embedding'], params: ['n_pred'], route: 'hpc', needsWhat: 'the simulator', ms: 1200,
        compute: function (P) { return { n: P.n_pred }; } }],
    stepGroups: [{ id: 'prep', name: 'Preprocessing', links: [] }, { id: 'an', name: 'Analysis', links: [{ label: 'Network diagnostics', href: 'Diagnostics.dc.html' }] }],
    // step 2c: the probe picker is the kit's (kit_probe.js): the tool on Event rate, the popovers "picker" and "regions"
    probe: { electrodes: function () { return { rows: 8, cols: 8, list: EL.map(function (e) { return { id: e.n, row: e.r, col: e.c }; }) }; },
      regions: function () { return [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (k) { return { name: 'S' + k, members: EL.filter(function (e) { return e.reg === k; }).map(function (e) { return e.n; }) }; }); },
      status: function (S) { var o = {}; EL.forEach(function (e) { o[e.n] = stOf(S, e); }); return o; },
      kinds: { analysed: { name: 'analysed', color: 'ok' }, excluded: { name: 'excluded by hand', color: 'flag', dim: true }, below: { name: 'below the rate threshold', color: 'muted' } },
      actions: [{ id: 'exclude', label: 'Exclude the selected', title: 'Exclude the selected electrodes by hand', dis: function (S) { return !nSel(S); }, do: function (k) { var S = k.state(), cur = (S.params.excluded || []).slice(); EL.forEach(function (e) { if (S.sel[e.id] && cur.indexOf(e.id) < 0) cur.push(e.id); }); k.setParam('excluded', cur); } }],
      panels: ['rate'] },
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side2-two', slots: { s1: 'hist', s2: 'corr', s3: 'cloud', s4: 'rate' } },
      { id: 'space', title: 'The space', arrangement: 'side-two', slots: { s1: 'corr', s2: 'cloud', s3: 'rate' }, dims: { cloud: 3 } },
      { id: 'single', title: 'One picture', min: 1, arrangement: 'one', slots: { s1: 'cloud' } },
      { id: 'bursts', title: 'Bursts', min: 1, arrangement: 'side-two', slots: { s1: 'burstpanel', s2: 'sublines', s3: 'rate' } },
      { id: 'nine', title: 'Nine subregions', min: 1, arrangement: 'side-two', slots: { s1: 'probe', s2: 'sublines', s3: 'rate' } },
      { id: 'tools', title: 'Probe and rows', arrangement: 'side2-two', slots: { s1: 'probe', s2: 'stack', s3: 'cloud', s4: 'rate' } }],
    example: null,
    time: { T: function (S) { return TT(S.subject); }, unit: 's', speeds: [0.25, 0.5, 1, 2, 4, 'fit'], speed: 'fit', def: function (S) { return [0, TT(S.subject)]; }, minLen: 0.005, play: true,
      activity: function (S) { return actOf(S.subject); },
      kinds: { window: { color: function (C) { return C.accent2; } }, burst: { color: function (C) { return C.accent3; } } },
      marks: function (S) { var T = TT(S.subject); return D.windows.filter(function (w) { return w[1] <= T; }).map(function (w, i) { return { id: 'w' + (i + 1), t0: w[0], t1: w[1], kind: 'window', name: 'window ' + (i + 1) }; })
        .concat(D.bursts.filter(function (b) { return b[1] <= T; }).map(function (b, i) { return { id: 'b' + (i + 1), t0: b[0], t1: b[1], kind: 'burst', name: 'burst ' + (i + 1) }; })); } },
    problems: function (S) { var out = [], P = S.params;
      if (P.smooth < 0.5) out.push({ id: 'smooth-narrow', severity: 'refuse', name: 'Smoothing too narrow', line: 'narrower than two bins of the rate', cause: 'smooth',
        what: 'The smoothing width is ' + P.smooth.toFixed(1) + ' s; the rate is counted in bins of ' + D.dt + ' s, and the estimator needs at least two bins under the kernel.',
        why: 'The step refuses it: the band would rest on a single bin.', fixes: [{ label: 'Set it to 0.5 s', patch: { smooth: 0.5 } }, { label: 'Or choose any width of 0.5 s or more in the parameters.', text: true }] });
      if (P.bins > 80) out.push({ id: 'bins-many', severity: 'advice', name: 'Many bins', line: 'fewer than ' + Math.round(D.events.length / P.bins) + ' intervals per bin', cause: 'bins',
        what: 'With ' + P.bins + ' bins the ' + (D.events.length - 1) + ' intervals give about ' + Math.round((D.events.length - 1) / P.bins) + ' per bin.', why: 'Advice: the histogram becomes noisy; the run accepts it.', fixes: [{ label: 'Use 30 bins', patch: { bins: 30 } }] });
      return out; },
    panels: [
      { id: 'hist', title: 'Intervals between events', tools: [{ id: 'reg', icon: 'regions', label: 'Regions', opens: 'regions' }], legend: function (S) { return [{ name: 'intervals per bin', color: S.C.accent, form: 'band' }, { name: 'target T = p_{eff}', color: S.C.ink, form: 'line' }, { name: 'k^{*} = 4', color: S.C.accent2, form: 'dot' }]; }, shape: 'free', step: 'summaries', params: ['bins'],
        more: [{ id: 'curve', name: 'Density curve', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true },
          { id: 'which', name: 'Intervals', options: [{ v: 'events', label: 'Between events' }, { v: 'bursts', label: 'Between bursts', dis: function () { return true; }, title: 'Needs a burst detection step, which this layout does not have' }], default: 'events' }],
        draw: function (ctx, r, S, Dd) { var H = S.results.summaries.hist, curve = null;
          if (S.view.curve) { var all = intervals().filter(function (x) { return x < 400; }), k = Dd.kde(all, 0, 400, 120), bw = 400 / H.counts.length; curve = { x: k.x, y: k.y.map(function (v) { return v * all.length * bw; }) }; }
          return Dd.hist(ctx, r, S, { counts: H.counts, edges: H.edges, color: S.C.accent, x: { name: 'interval', unit: 'ms' }, curve: curve }); },
        info: { result: function (S) { var H = S.results.summaries.hist, m = 0, k = 0; H.counts.forEach(function (c, i) { if (c > m) { m = c; k = i; } });
            return 'The most frequent intervals lie between ' + H.edges[k].toFixed(0) + ' and ' + H.edges[k + 1].toFixed(0) + ' ms (' + m + ' of ' + H.n + '); ' + H.over + ' intervals are longer than 400 ms and lie beyond the axis.'; },
          what: { plain: 'How long the recording waits between one event and the next, counted in bins.', formal: 'For event times t_{1} < ... < t_{n}, the intervals d_{i} = t_{i+1} - t_{i}; the histogram counts the d_{i} in B equal bins over [0, 400] ms.' },
          read: ['A peak at short intervals with a long tail is the mark of bursts; a single broad hump of regular firing.', 'Too few bins hide the peak; too many make the counts noisy (the advice in Problems).', 'It cannot tell where in the recording the intervals come from: the rate panel does.'],
          estimator: 'counts per bin; the curve is a Gaussian kernel density (Scott\u2019s bandwidth) scaled to the counts', code: 'demo_layout.js histogram()', keys: 'summaries.hist.edges, counts, n',
          sources: [{ tag: 'own', text: 'The demo\u2019s own illustration of a histogram with a binning parameter.' }] } },
      { id: 'rate', title: 'Event rate', shape: 'wide', feeds: ['summaries'], params: ['smooth', 'level', 'excluded'],
        count: function (S) { var n = nSel(S); return n ? n + ' electrodes' : null; },
        legend: function (S) { return S.results.summaries ? [{ name: 'rate', color: S.C.accent, form: 'line' }, { name: (100 * S.results.summaries.rate.level).toFixed(0) + ' % band', color: S.C.accent, form: 'band' }] : [{ name: 'rate per bin of ' + D.dt + ' s', color: S.C.accent, form: 'line' }]; },
        draw: function (ctx, r, S, Dd) { var R = S.results.summaries ? S.results.summaries.rate : (function () { var a = actOf(S.subject); return { xs: a.map(function (c, i) { return (i + 0.5) * D.dt; }), ys: a.map(function (c) { return c / D.dt; }), lo: a.map(function (c) { return c / D.dt; }), hi: a.map(function (c) { return c / D.dt; }) }; })(), T = S.time, i0 = 0, i1 = R.xs.length; while (i0 < R.xs.length - 2 && R.xs[i0 + 1] < T.a) i0++; while (i1 > i0 + 2 && R.xs[i1 - 2] > T.b) i1--;
          var sl = function (a) { return a.slice(i0, i1); };
          return Dd.curveBand(ctx, r, S, { xs: sl(R.xs), ys: sl(R.ys), lo: sl(R.lo), hi: sl(R.hi), color: S.C.accent, x: { name: 'time', unit: 's' }, y: { name: 'rate', unit: 'events/s', lo: 0 } }); },
        info: { result: function (S) { var R = S.results.summaries.rate, m = 0, t = 0; R.ys.forEach(function (v, i) { if (v > m) { m = v; t = R.xs[i]; } }); return 'The rate peaks at ' + m.toFixed(1) + ' events/s near ' + t.toFixed(1) + ' s, smoothed over ' + S.ran.summaries.params.smooth.toFixed(1) + ' s.'; },
          what: { plain: 'How many events per second the recording holds, smoothed in time, with a band for the counting noise.', formal: 'r(t) = sum_{k} K_{h}(t - t_{k}) / dt over the binned counts, K_{h} a Gaussian of width h; the band is r(t) +- z_{alpha} sqrt(c / n_{eff}) / dt.' },
          read: ['Bursts are the stretches where the curve rises well above its band elsewhere.', 'A wide band means few events under the kernel: widen the smoothing.', 'The band is for the counting noise only, not for differences between recordings.'],
          sources: [{ tag: 'own', text: 'The demo\u2019s own illustration of a curve with its band.' }] } },
      { id: 'cloud', title: 'Windows in the summary space', tools: [{ id: 'reg', icon: 'regions', label: 'Regions', opens: 'regions' }], shape: 'free', step: 'embedding', params: ['standardise'], dim: 2, nav: 'full', selects: true,
        count: function (S) { var n = Object.keys(S.sel).filter(function (k) { return k[0] !== 'e'; }).length; return n ? n + ' selected' : null; },
        more: [{ id: 'sim', name: 'Simulated density', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true },
          { id: 'field', name: 'Field', options: [{ v: 'none', label: 'None' }, { v: 'diff', label: 'Simulated minus real' }], default: 'none' },
          { id: 'path', name: 'Path in time', options: [{ v: true, label: 'Shown' }, { v: false, label: 'Hidden' }], default: true }],
        legend: function (S) { var c = S.C.cat(3), L = GROUPS.map(function (g, i) { return { name: g, color: c[i] }; }); if (S.view.sim) L.push({ name: 'simulated', color: S.C.role.simulations, form: 'band' }); if (S.view.path) L.push({ name: 'path, by time', color: S.C.seq(0.8), form: 'line' }); return L; },
        view: function (S) { var E = S.results.embedding, c = S.C.cat(3), wins = D.windows;
          return { key: 'cloud:' + (S.ran.embedding.params.standardise ? 's' : 'c'), comps: ['PC1', 'PC2', 'PC3'], held: E.held,
            pts: E.scores.map(function (q, i) { var m = D.meta[i]; return { c: q, g: m.g, id: 'w' + (m.w + 1), name: 'window ' + (m.w + 1) + ', ' + GROUPS[m.g], t0: wins[m.w][0], t1: wins[m.w][1] }; }),
            groups: GROUPS.map(function (g, i) { return { name: g, color: c[i] }; }),
            density: S.view.sim ? { c: E.sim, name: 'simulated' } : null,
            field: S.view.field === 'diff' ? { comps: [0, 1], x0: E.field.x0, x1: E.field.x1, y0: E.field.y0, y1: E.field.y1, nx: E.field.nx, ny: E.field.ny, v: E.field.v, ramp: 'div', lo: -1, hi: 1, center: 0, name: 'simulated minus real', unit: '', label: 'simulated \u2212 real, relative', contours: [-0.5, 0.5] } : null,
            paths: S.view.path ? [{ c: E.path, t: E.path_t, name: 'path', color: 'time', reveal: 'dim' }] : [], tail: 12 }; },
        info: { result: function (S) { var E = S.results.embedding; return 'The first three components hold ' + (100 * (E.held[0] + E.held[1] + E.held[2])).toFixed(0) + ' % of the variance (' + E.held.map(function (h) { return (100 * h).toFixed(0) + ' %'; }).join(', ') + ').'; },
          what: { plain: 'Each window of each subregion is one point: six summaries of it, reduced to three directions that keep most of their spread. The path follows the windows\u2019 mean through time.', formal: 'X the n x 6 matrix of the features, centred (and standardised); X = U S V^{T}; the scores (U S)_{ik}, k = 1, 2, 3, are the coordinates; the share of variance of component k is lambda_{k} / sum lambda.' },
          read: ['Windows close together have similar summaries; the bursts\u2019 windows separate along the first component.', 'Where the simulated density does not cover the points, the simulator does not produce such windows.', 'Distances along a component that holds little variance mean little.'],
          estimator: 'singular value decomposition (numpy) of the centred features', code: 'demo_data.py pca()', keys: 'embedding.scores, held, sim, path',
          sources: [{ tag: 'abstract', text: 'Cunningham JP, Yu BM. Dimensionality reduction for large-scale neural recordings. Nat Neurosci 2014;17:1500-1509.', doi: '10.1038/nn.3776' }, { tag: 'own', text: 'The demo\u2019s planted features and their simulated cloud.' }] } },
      { id: 'corr', title: 'Parameter correlations', tools: [{ id: 'reg', icon: 'regions', label: 'Regions', opens: 'regions' }], shape: 'free', step: 'summaries',
        status: function (S) { var m = S.results.summaries.corr, best = null; for (var i = 0; i < m.length; i++) for (var j = i + 1; j < m.length; j++) if (!best || Math.abs(m[i][j]) > Math.abs(best.r)) best = { i: i, j: j, r: m[i][j] };
          return Math.abs(best.r) > 0.8 ? { kind: 'flag', reason: 'Flagged: ' + S.pname(best.i) + ' and ' + S.pname(best.j) + ' are strongly correlated (r = ' + best.r.toFixed(2) + '): the data constrain a combination of the two rather than each.' } : { kind: 'ok', reason: 'No pair beyond |r| = 0.8.' }; },
        draw: function (ctx, r, S, Dd) { var m = S.results.summaries.corr, nm = m.map(function (x, i) { return S.pname(i); });
          return Dd.matrix(ctx, r, S, { m: m, rows: nm, cols: nm, ramp: 'div', lo: -1, hi: 1, name: 'correlation r', unit: '' }); },
        info: { result: function (S) { var m = S.results.summaries.corr, n = 0; for (var i = 0; i < m.length; i++) for (var j = i + 1; j < m.length; j++) if (Math.abs(m[i][j]) >= 0.5) n++; return n + ' of ' + (m.length * (m.length - 1) / 2) + ' pairs have |r| of 0.5 or more.'; },
          what: { plain: 'How strongly each pair of the model\u2019s parameters moves together across the posterior\u2019s draws.', formal: 'r_{jk} = cov(theta_{j}, theta_{k}) / (sd_{j} sd_{k}) over the draws; blue negative, brown positive, the neutral midpoint at 0.' },
          read: ['A strong correlation means the data fix a combination of two parameters, not each alone.', 'Weak correlations do not mean independence beyond the linear.'],
          sources: [{ tag: 'kb', text: 'Gon\u00e7alves PJ, Lueckmann J-M, Deistler M, et al. Training deep neural density estimators to identify mechanistic models of neural dynamics. eLife 2020;9:e56261.', doi: '10.7554/eLife.56261' }] } },
      { id: 'probe', title: 'Probe', shape: 'square', selects: true,
        count: function (S) { var n = nSel(S); return n ? n + ' selected' : null; },
        legend: function (S) { return kit.probe().legend(S); }, draw: function (ctx, r, S) { return kit.probe().draw(ctx, r, S); },
        info: { what: { plain: 'The electrodes of the probe, coloured by subregion; the outline is the electrode\u2019s status. Click to select, Shift to add, Alt to remove, Shift+drag a rectangle.' },
          read: ['Selected electrodes carry the thick ring; hovering a subregion in Regions lights its electrodes.'], sources: [{ tag: 'own', text: 'The demo\u2019s planted probe.' }] } },
      { id: 'burstpanel', title: 'Bursts on the activity', shape: 'wide', min: 1,   /* (D-277) bursts as bands and as points on a line in the accent and in the time colour */
        legend: function (S) { return [{ name: 'activity', color: S.C.accent, form: 'line' }, { name: 'trajectory, by time', color: S.C.seq(1), form: 'line' }, { name: 'bursts', color: S.C.role.bursts, form: 'band' }, { name: 'burst peaks', color: S.C.role.bursts, form: 'dot' }]; },
        draw: function (ctx, r, S, Dd) { var T = 30, n = Math.round(T / D.dt), p = Dd.plot(r, { top: 18, bottom: 34, left: 50, right: 12 }), a = D.act.slice(0, n).map(function (v) { return v / D.dt; }), mx = Math.max(4, Math.max.apply(null, a));
          var A = Dd.axes(ctx, p, { x: { lo: 0, hi: T, name: 'time', unit: 's' }, y: { lo: 0, hi: mx * 1.9, name: 'rate', unit: 'events/s', ticks: [0, Math.round(mx), Math.round(mx * 1.9)] } }, S), X = function (t) { return p.x + t / T * p.w; };
          D.bursts.filter(function (b) { return b[0] < T; }).forEach(function (b) { ctx.save(); ctx.globalAlpha = 0.35; ctx.fillStyle = S.C.role.bursts; ctx.fillRect(X(b[0]), p.y, Math.max(2, X(Math.min(T, b[1])) - X(b[0])), p.h); ctx.restore(); });
          ctx.strokeStyle = S.C.accent; ctx.lineWidth = 1.5; ctx.beginPath(); a.forEach(function (v, i) { var x = X((i + 0.5) * D.dt), y = A.sy(v); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke();
          ctx.lineWidth = 2; for (var i = 1; i < n; i++) { ctx.strokeStyle = S.C.seq(0.3 + 0.7 * i / n); ctx.beginPath(); ctx.moveTo(X((i - 0.5) * D.dt), A.sy(a[i - 1] * 0.6 + mx * 0.9)); ctx.lineTo(X((i + 0.5) * D.dt), A.sy(a[i] * 0.6 + mx * 0.9)); ctx.stroke(); }
          D.bursts.filter(function (b) { return b[0] < T; }).forEach(function (b) { var i = Math.min(n - 1, Math.round((b[0] + b[1]) / 2 / D.dt)), x = X((i + 0.5) * D.dt); [A.sy(a[i]), A.sy(a[i] * 0.6 + mx * 0.9)].forEach(function (y) { ctx.fillStyle = S.C.role.bursts; ctx.beginPath(); ctx.arc(x, y, 4, 0, 6.2832); ctx.fill(); }); });
          return []; } },
      { id: 'sublines', title: 'Subregion rates', shape: 'wide', min: 1,   /* (D-274) nine thin lines in the nine subregion colours */
        legend: function (S) { var L = []; for (var k = 1; k <= 9; k++) L.push({ name: 'S' + k, color: S.C.subregion(k), form: 'line', id: 'r' + k }); return L; },
        draw: function (ctx, r, S, Dd) { var n = Math.round(20 / D.dt), p = Dd.plot(r, { top: 18, bottom: 34, left: 50, right: 12 }), mx = 0, R = [];
          for (var k = 0; k < 9; k++) { var row = []; for (var i = 0; i < n; i++) { var s = 0, m = 0; for (var j = -2; j <= 2; j++) { var q = i + j + 3 * k; if (q >= 0 && q < D.act.length) { s += D.act[q]; m++; } } row.push(s / Math.max(1, m) / D.dt * (0.7 + 0.06 * k)); } R.push(row); mx = Math.max(mx, Math.max.apply(null, row)); }
          var A = Dd.axes(ctx, p, { x: { lo: 0, hi: 20, name: 'time', unit: 's' }, y: { lo: 0, hi: mx, name: 'rate', unit: 'events/s', ticks: [0, Math.round(mx / 2), Math.round(mx)] } }, S);
          R.forEach(function (row, k) { ctx.strokeStyle = S.C.subregion(k + 1); ctx.lineWidth = 1.5; ctx.beginPath(); row.forEach(function (v, i) { var x = p.x + (i + 0.5) / n * p.w, y = A.sy(v); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke(); });
          return []; } },
      { id: 'stack', title: 'Windows, one row each', shape: 'free',
        contentHeight: function (S) { return D.windows.filter(function (w) { return w[1] <= TT(S.subject); }).length * 74 + 44; },
        draw: function (ctx, r, S, Dd) { var hits = [], WS = D.windows.filter(function (w) { return w[1] <= TT(S.subject); }), n = WS.length, per = 5 / D.dt;
          WS.forEach(function (w, i) { var a = Math.round(w[0] / D.dt), seg = D.act.slice(a, a + per).map(function (c) { return c / D.dt; }), mx = Math.max(4, Math.max.apply(null, seg)), last = i === n - 1;
            var row = { x: r.x, y: r.y + 6 + i * 74, w: r.w, h: last ? 74 + 36 : 74 }, p = Dd.plot(row, { top: 20, bottom: last ? 36 : 14, left: 50, right: 12 });
            var A = Dd.axes(ctx, p, { x: last ? { lo: 0, hi: 5, name: 'time in the window', unit: 's' } : null, y: { lo: 0, hi: mx, name: 'window ' + (i + 1) + ', rate', unit: 'events/s', ticks: [0, Math.round(mx / 2), Math.round(mx)] } }, S);
            ctx.strokeStyle = S.C.accent; ctx.lineWidth = 1.4; ctx.beginPath(); seg.forEach(function (v, k) { var x = p.x + (k + 0.5) / per * p.w, y = A.sy(v); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke();
            hits.push({ x0: r.x, x1: r.x + r.w, y0: row.y, y1: row.y + 74, id: 'w' + (i + 1), text: 'window ' + (i + 1) + ': peak ' + Math.max.apply(null, seg).toFixed(0) + ' events/s' }); });
          return hits; },
        info: { what: { plain: 'One row per window: its event rate in bins of ' + D.dt + ' s. The panel scrolls inside itself.' }, read: ['Rows with tall peaks are the bursts\u2019 windows.'], sources: [{ tag: 'own', text: 'The demo\u2019s planted recording.' }] } }],
    railPages: [{ kind: 'data', rows: function () { return [{ head: true, k: 'The recording' }, { k: 'file', v: 'culture_01' }, { k: 'duration', v: D.T + ' s' }, { k: 'events', v: D.events.length }, { head: true, k: 'The windows' }, { k: 'length', v: '5 s' }, { k: 'count', v: D.windows.length }]; } }],
    cards: [{ id: 'map', title: 'Map', explain: { plain: 'What the map of windows shows: the simulated density, and which intervals.', formal: 'The density is a kernel estimate over the simulated windows\u2019 scores.' }, rows: function () { return [{ more: 'cloud.sim' }, { more: 'hist.which' }]; } }],
    tourDo: { runLocal: function (k, c) { c._runGo(); } }, tourOk: { ran: function (S) { return 'summaries' in S.results; } }
  };
  // (2026-12-13, risk test A) with data.asyncDemo, the steps "Summaries" and "Embedding" run through a FAKE asynchronous host:
  // each waits asyncDemo.ms[step] in ten ticks reporting progress, honours cancel, and fails when asyncDemo.fail names it
  if (D.asyncDemo) { var AD = D.asyncDemo;
    LAY.steps.forEach(function (st) { if (!AD.ms[st.id]) return; var compute = st.compute;
      st.run = function (ctx) { return new Promise(function (resolve, reject) { var k = 0, n = 10, timer = null, stop = false;
        ctx.onCancel(function () { stop = true; if (timer) clearTimeout(timer); });
        (function next() { if (stop) return; if (k === n) { if (AD.fail === st.id) reject({ name: 'The engine refused', line: 'the fake host was told to fail ' + st.id, what: 'A refusal from the host, as block 71 would send it.' }); else resolve(compute(ctx.params, D, ctx.results, ctx.example, ctx.subject)); return; }
          ctx.progress(k / n, 'tick ' + k); k++; timer = setTimeout(next, AD.ms[st.id] / n); })(); }); }; }); }
  return LAY;
}
