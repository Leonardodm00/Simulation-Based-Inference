/* adapt.js -- the adapter of the Neuronal dynamics page (specs/SPEC.md block 99): the server's records in the forms the
 * layout reads (the head of docs/tool/prototype/frames/dynamics/dyn_layout.js). Its own form: web/host/kit_host.js.
 *
 * What the page shows of a recording before its own steps comes from Processing's records `det` and `win`, the duration
 * before Detection from `processing.metadata`, the activity profile and the state of those records from `dynamics.overview`.
 * Nothing is computed here: values are taken as they are, put by electrode, by row or by column. What a record does not
 * hold stays away, and the layout's panels say so. rates `x` is never asked for: nothing draws it.
 *
 * Pure ASCII, LF only. */
var kitAdapt = (function () {
  var OK = 0;                                                         // panels.STATUSES: "ok", analysed in Processing
  var PROCESSING = { det: 'Detection', win: 'Subregions and windows' };
  var kept = { digest: null, trains: null };                          // the spike times are made once for each Detection
  function plain(a) { return Array.prototype.slice.call(a); }
  function given(v) { return v === undefined ? null : v; }
  function rows(a) { var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function cols(a) { var n = a.shape[0], m = a.shape[1], out = []; for (var j = 0; j < m; j++) { var c = new Float64Array(n); for (var i = 0; i < n; i++) c[i] = a[i * m + j]; out.push(c); } return out; }
  function by(ids, f) { var out = {}; ids.forEach(function (e, k) { out[e] = f(k); }); return out; }
  // {e: its spike times [s]} = sample index / raw rate, the samples stored electrode after electrode
  function trains(det, ids) {
    if (kept.digest === det.digest) return kept.trains;
    var a = det.arrays, fs = det.summary.fs_hz, at = 0;
    kept = { digest: det.digest, trains: by(ids, function (k) { var t = new Float64Array(a.counts[k]); for (var i = 0; i < t.length; i++) t[i] = a.samples[at + i] / fs; at += t.length; return t; }) };
    return kept.trains;
  }
  // the places as [row, column] inside the smallest rectangle of the grid that holds the recording's electrodes; null without a grid
  function places(grid, ids) {
    if (!grid || !ids.length) return { place: null, rows: null, cols: null, pitch_um: null };
    var c = ids.map(function (e) { return grid.cell[e]; }), r0 = Infinity, c0 = Infinity, r1 = 0, c1 = 0;
    c.forEach(function (q) { r0 = Math.min(r0, q[0]); r1 = Math.max(r1, q[0]); c0 = Math.min(c0, q[1]); c1 = Math.max(c1, q[1]); });
    return { place: by(ids, function (k) { return [c[k][0] - r0, c[k][1] - c0]; }), rows: r1 - r0 + 1, cols: c1 - c0 + 1, pitch_um: grid.pitch_um };
  }
  function recording(name, meta, over, det, win) {
    var out = { name: name, T: det ? det.summary.T_rec_s : meta && meta.recording ? given(meta.recording.duration_s) : null };
    if (det && det.arrays.electrodes && det.arrays.counts && det.arrays.samples) {
      out.ids = plain(det.arrays.electrodes); out.trains = trains(det, out.ids);
      Object.assign(out, places(det.summary.grid, out.ids));
    }
    if (win) {
      var a = win.arrays, s = win.summary, x = s.extraction || {}, E = plain(a.electrodes);
      out.active = {}; E.forEach(function (e, k) { if (a.status[k] === OK) out.active[e] = true; });
      out.mfr = by(E, function (k) { return a.rate_hz[k]; });
      out.mfr_threshold_hz = given(x.mfr_threshold_hz); out.mfr_max_hz = given(x.mfr_max_hz); out.excluded = given((s.counts || {}).hand);
      out.windows = rows(a.window_bands).map(plain); out.W = given(s.W); out.w_size_s = given(s.dt_s);
      out.subregions = rows(a.sub_members).map(function (m) { return { members: plain(m) }; });
    }
    if (over) {
      out.activity = over.activity; out.activity_dt = over.activity_dt; out.stale = {};
      Object.keys(over.processing).forEach(function (k) { var q = over.processing[k]; if (q.state !== 'done') out.stale[PROCESSING[k]] = q.reasons; });
    }
    return out;
  }
  function rates(record, a) { var s = record.summary;
    return { t: a.t, pop: a.pop, ids: a.electrodes && plain(a.electrodes), dropped: s.n_dropped, K: s.K, E: s.E, dt: s.dt, t0: s.t0, t1: s.t1,
      bursts: a.network_bursts && rows(a.network_bursts).map(plain), need: s.burst_need, nActive: s.n_active, minFraction: s.min_fraction, digest: record.digest }; }
  // the times of the bursts are the rates' record's: the means belong to them only when the PCA was made of those rates
  function pca(record, a, R) { var s = record.summary, from = record.needs['dynamics:rates'], B = R && R.digest === from ? R.bursts : null, cent = null;
    if (B && a.burst_mean && a.burst_n) { cent = []; var M = rows(a.burst_mean); B.forEach(function (q, i) { if (a.burst_n[i] > 0) cent.push({ id: 'b' + (i + 1), name: 'burst ' + (i + 1), t0: q[0], t1: q[1], c: plain(M[i]), n: a.burst_n[i] }); }); }
    return { Y: a.scores && rows(a.scores), nk: s.n, held: a.held && plain(a.held), lam: a.lambda, F: a.cum, kstar: s.k_star, tot: s.total, q: s.q, V: a.loadings && cols(a.loadings), cent: cent,
      inBurst: s.inside, outBurst: s.outside, nIn: s.n_inside, E: s.E, digest: record.digest, from: from }; }
  return {
    engine: 'dynamics', layout: 'dynamics',
    subject: function (c) { return { subject: c.subj, node: null }; },
    extra: [['processing', 'metadata', function (c) { return { subject: c.subject }; }], ['dynamics', 'overview', function (c) { return { subject: c.subject }; }],
      { record: ['processing', 'det'], arrays: ['electrodes', 'counts', 'samples'] },
      { record: ['processing', 'win'], arrays: ['electrodes', 'status', 'rate_hz', 'sub_members', 'window_bands'] }],
    data: function (project, extra, c) {
      var had = c.data.rec || {}, rec = {}, name = c.recordings.filter(function (r) { return r.subject === c.subj; })[0];
      Object.keys(had).forEach(function (k) { rec[k] = had[k]; });
      rec[c.subj] = recording(name ? name.name : c.subj, extra[0], extra[1], extra[2], extra[3]);
      return { rec: rec, order: c.recordings.map(function (r) { return r.subject; }), subject_options: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }) };
    },
    arrays: { rates: ['t', 'pop', 'electrodes', 'network_bursts'], pca: ['scores', 'loadings', 'lambda', 'cum', 'held', 'burst_mean', 'burst_n'] },
    result: function (step, record, arrays, results) { return step === 'rates' ? rates(record, arrays) : pca(record, arrays, results.rates); }
  };
})();
