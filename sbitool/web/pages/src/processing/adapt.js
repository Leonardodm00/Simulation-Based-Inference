// The Processing page's adapter (specs/SPEC.md block 98; the form: the head of web/host/kit_host.js): the engine's records
// and answers in the values that the layout reads (docs/tool/prototype/frames/processing/README.md, "The data a drawing
// reads"). Every number is the record's own; NaN, "not defined for this electrode", becomes null.
//   kit.data.rec[recording]   before Detection the metadata's T, fs and channels (their numbers are the engine's electrode
//                             ids: recordings/si.py _as_int); from Detection's record its own, with the places and MFR_e =
//                             N_e / T_rec [Hz]
//   kit.data.activity         the spikes of all electrodes in bins of 0.25 s; null before Detection
//   view, compliance          live: the voltage that the layout asks for (kit.data.request.view), the comparison with the bank
//   excluded_electrodes       the list of THIS recording (block E1; host/kit_host.js, perRecording): the frame's tools and its row write it.
//                             The project's one list, processing.excluded_electrodes, is united with it by the engine; it is read on
//                             the Configuration page. The subregions to discard, processing.excluded_subregions_by_recording, have no
//                             parameter in the frame: `win` gives what the record says of them (dropped, dropAbsent: centres)
// Pure ASCII, LF only.
var kitAdapt = (function () {
  var X = 'processing.extraction.', BIN_S = 0.25, STATUS = ['ok', 'hand', 'below', 'above'];          // panels.STATUSES
  var STATS = [['n', 'n'], ['rate_hz', 'rate'], ['isi_cv', 'cv'], ['mean_isi_s', 'meanIsi'], ['burst_rate_per_min', 'burstRate'], ['burst_spike_fraction', 'burstFrac'], ['burst_count', 'burstCount']];      // [processing.STATS, the layout's id]
  var UNDER_VIEW = [X + 'preprocessing.bandpass_filter', X + 'preprocessing.bandpass_filter.filter_order', X + 'preprocessing.common_reference.operator', X + 'preprocessing.common_reference.by', X + 'detection.detect_threshold', X + 'detection.exclude_sweep_ms'];
  var OWN = 'Electrodes you leave out by hand, for example noisy ones; each is treated like an electrode below the rate threshold and joins no subregion. They are chosen on the probe, in Results; the list is this recording\u2019s own, and no other recording changes with it.';
  function num(v) { return v === v && v !== undefined ? v : null; }
  function list(a) { return a ? Array.from(a) : null; }
  function rows(a) {                                 // the rows of a matrix, views of it; the inline form (lists, null for NaN) copied
    if (!ArrayBuffer.isView(a)) return a.map(function (r) { return Float64Array.from(r, function (v) { return v === null ? NaN : v; }); });
    var out = [], m = a.shape[1]; for (var i = 0; i < a.shape[0]; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function perElectrode(ids, f) { var out = {}; ids.forEach(function (e, k) { out[e] = f(k); }); return out; }
  function trains(a) { if (!a.samples) return null; var i = 0; return perElectrode(list(a.electrodes), function (k) { i += a.counts[k]; return a.samples.subarray(i - a.counts[k], i); }); }
  // what Detection's record tells of the recording
  function detected(D, subj, s, a) { var ids = list(a.electrodes), g = s.grid, tr = trains(a), act = null;
    if (a.samples) { act = new Array(Math.ceil(s.T_rec_s / BIN_S)).fill(0); a.samples.forEach(function (q) { act[Math.min(act.length - 1, Math.floor(q / s.fs_hz / BIN_S))]++; }); }
    D.rec[subj] = { T: s.T_rec_s, fs: s.fs_hz, ids: ids, kind: s.kind, place: g ? g.cell : null, pitch_um: g ? g.pitch_um : null, rate: perElectrode(ids, function (k) { return a.counts[k] / s.T_rec_s; }), trains: s.given ? tr : null };
    D.activity[subj] = act; return tr; }
  // the same before Detection, from the file's own metadata
  function opened(m) { var q = m.recording, si = m.spikeinterface, c = si ? m.channels.ids : null;
    var ids = Array.isArray(c) && c.every(function (v) { return Number.isInteger(v) || /^[0-9]+$/.test(v); }) ? c.map(Number).sort(function (x, y) { return x - y; }) : null;
    return { T: q.duration_s, fs: si ? q.sampling_frequency_hz : q.fs_raw_hz, ids: ids, kind: si ? 'raw' : 'spikes', place: null, pitch_um: null, rate: null, trains: null }; }
  // every item the recording object holds, a head per group, named by the call that reads it where SpikeInterface has one
  function metaRows(m) { var out = [], calls = m.calls || {};
    function put(key, name, v) {
      if (v !== null && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length) { Object.keys(v).forEach(function (k) { put(key + '.' + k, name ? name + '.' + k : k, v[k]); }); return; }
      out.push({ k: calls[key] || name || key, v: v === null ? 'None' : typeof v === 'object' ? JSON.stringify(v) : String(v) }); }
    ['recording', 'channels', 'annotations', 'probe', 'source', 'provenance'].forEach(function (g) { if (m[g] === undefined || m[g] === null) return; out.push({ head: true, k: g.charAt(0).toUpperCase() + g.slice(1) });
      if (Array.isArray(m[g])) m[g].forEach(function (p, i) { put(g + '.' + i, m[g].length > 1 ? String(i) : '', p); }); else put(g, '', m[g]); }); return out; }
  var FORM = {
    filt: function (s) { return { band: s.band, order: s.filter_order, given: s.given }; },
    ref: function (s) { return { operator: s.operator, by: s.by, given: s.given }; },
    det: function (s, a, p, c) { return { given: s.given, fs: s.fs_hz, T: s.T_rec_s, ids: list(a.electrodes), trains: detected(c.data, c.subj, s, a), counts: list(a.counts), thr: p[X + 'detection.detect_threshold'], sweep: p[X + 'detection.exclude_sweep_ms'], sweepSamples: s.sweep_samples, grid: s.grid }; },
    win: function (s, a) { var ids = list(a.electrodes), rate = perElectrode(ids, function (k) { return a.rate_hz[k]; });
      return { status: perElectrode(ids, function (k) { return STATUS[a.status[k]]; }), subs: a.sub_members ? rows(a.sub_members).map(function (r, j) { var m = list(r); return { center: a.sub_center[j], members: m, mean_mfr: m.reduce(function (t, e) { return t + rate[e]; }, 0) / m.length }; }) : null,
        dropped: s.dropped || [], dropAbsent: s.drop_absent || [], none: s.n_none, K: s.K, dt: s.dt_s, W: s.W, starts: list(a.window_start), traces: a.traces ? rows(a.traces) : null, err: null }; },
    rates: function (s, a) { return { per: a.n && a.rate_hz && a.isi_cv && a.mean_isi_s ? perElectrode(list(a.electrodes), function (k) { return { n: num(a.n[k]), rate: num(a.rate_hz[k]), cv: num(a.isi_cv[k]), meanIsi: num(a.mean_isi_s[k]) }; }) : null }; },
    bursts: function (s, a) { var ids = list(a.electrodes), i = 0;
      return { per: a.burst_times ? perElectrode(ids, function (k) { var out = []; for (var end = i + a.burst_counts[k]; i < end; i++) out.push([a.burst_times[2 * i], a.burst_times[2 * i + 1]]); return out; }) : null, total: s.total,
        stats: a.burst_rate_per_min && a.burst_spike_fraction ? perElectrode(ids, function (k) { return { burstRate: num(a.burst_rate_per_min[k]), burstFrac: num(a.burst_spike_fraction[k]), burstCount: a.burst_counts[k] }; }) : null }; },
    stats: function (s, a) { var ids = list(a.ok_electrodes), per = a.values ? {} : null;
      if (per) STATS.forEach(function (q, j) { var pts = []; ids.forEach(function (e, k) { var v = a.values[j * ids.length + k]; if (v === v) pts.push({ e: e, v: v }); }); per[q[1]] = { n: pts.length, pts: pts, box: s.box[q[0]] }; });
      return { per: per, other: null, otherName: null }; },
    hist: function (s, a) { var per = {}; STATS.forEach(function (q) { var p = s.per[q[0]], c = a['counts_' + q[0]], e = a['edges_' + q[0]], x = a['kde_x_' + q[0]], y = a['kde_y_' + q[0]];
        per[q[1]] = !p || p.n === 0 ? { n: 0 } : { n: p.n, w: p.w, med: p.med, counts: c && e ? list(c) : null, edges: list(e), kde: x && y ? { x: list(x), y: list(y), h: p.kde_h } : null }; });
      return { rule: s.rule, per: per }; } };
  return { engine: 'processing', layout: 'processing',
    subject: function (c) { return { subject: c.subj, node: null }; },
    perRecording: { excluded_electrodes: { key: 'processing.excluded_electrodes_by_recording', plain: OWN } },
    extra: [['processing', 'metadata', function (c) { return { subject: c.subject }; }]],
    data: function (project, extra, c) { var D = c.data, m = extra[0];
      ['rec', 'activity', 'metaRows'].forEach(function (k) { if (!D[k]) D[k] = {}; });
      if (m) { if (!D.rec[c.subj]) D.rec[c.subj] = opened(m); D.metaRows[c.subj] = metaRows(m); }
      return { subjects: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }) }; },
    live: {
      view: { engine: 'processing', method: 'view', job: true, panels: ['raster'],
        args: function (c) { var q = c.S && c.data.request ? c.data.request.view(c.S, c.size('raster')) : null; return q && Object.assign({}, q, { subject: c.subject }); },
        on: function (c) { return [UNDER_VIEW.map(function (k) { return c.values[k]; }), c.digests.det || null]; },
        form: function (v, q) { return { subject: q.subject, stage: q.stage, t0: q.t0, t1: q.t1, n_px: q.n_px, electrodes: list(v.electrodes), min: rows(v.min), max: rows(v.max), unit: v.unit, noise: v.noise_level, thr: v.threshold }; } },
      compliance: { engine: 'processing', method: 'compliance', args: function (c) { return { subject: c.subject }; }, on: function (c) { return [c.values, c.digests]; },
        form: function (v) { return Object.assign({}, v, { label: v.source }); } } },
    arrays: { filt: [], ref: [], det: ['electrodes', 'counts', 'samples'], win: function (panels) { return ['electrodes', 'status', 'rate_hz', 'sub_center', 'sub_members', 'window_start'].concat(panels.indexOf('trace') >= 0 ? ['traces'] : []); },
      rates: ['electrodes', 'n', 'rate_hz', 'isi_cv', 'mean_isi_s'], bursts: ['electrodes', 'burst_counts', 'burst_times', 'burst_rate_per_min', 'burst_spike_fraction'], stats: ['ok_electrodes', 'values'],
      hist: [].concat.apply([], STATS.map(function (q) { return ['counts_', 'edges_', 'kde_x_', 'kde_y_'].map(function (k) { return k + q[0]; }); })) },
    result: function (step, record, arrays, results, c) { return Object.assign(FORM[step](record.summary, arrays, record.params, c), { rec: record.summary.rec, digest: record.digest }); } };
})();
