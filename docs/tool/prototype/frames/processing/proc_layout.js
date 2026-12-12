// The Processing layout on the kit (contract V12 with GD0 to GD11, D-240, D-241; V2, V5, V8 where GD does not change
// them). Everything here is CONTENT: what each panel draws, its information, its parameters, the run's steps and
// their computations, the recordings. The shell, the heads, the popovers' frames, the Run card and panel, the
// navigator, the colours and the Configuration page are the kit's (shared/kit/README.md).
// The computations are the earlier frames' ports, unchanged: prep_core.js (the recording's generator, the detection,
// the partition, the pooled trace) and proc_core.js (the band-pass, the reference, the noise levels, the statistics,
// the bursts, the box plots, the histograms, the map's interpolation), inlined before this file by gen_proc.py.
// ASCII only; no double opening brace and no closing script tag in this file.
function kitLayout(kit) {
  var D = kit.data, Pc = prepCore(), B = procCore(Pc), Dr = kit.draw();
  // ---------------------------------------------------------------- caches (deterministic values only: a value is a
  // function of its key, never of the view, so a cache never changes a result)
  var MEMO = D.__memo; if (!MEMO) { MEMO = {}; try { Object.defineProperty(D, '__memo', { value: MEMO, enumerable: false }); } catch (e) { D.__memo = MEMO; } }
  function memo(key, f) { if (!(key in MEMO)) MEMO[key] = f(); return MEMO[key]; }
  var ALL_STATS = [
    { id: 'n', name: 'Spike count', unit: 'spikes', min: 0, dig: 0 },
    { id: 'rate', name: 'Firing rate', unit: 'Hz', min: 0, dig: 2 },
    { id: 'cv', name: 'Interval CV', unit: '', min: 1, dig: 2 },
    { id: 'meanIsi', name: 'Mean interval', unit: 's', min: 1, dig: 3 },
    { id: 'burstRate', name: 'Burst rate', unit: 'bursts per minute', min: 1, burst: true, dig: 2 },
    { id: 'burstFrac', name: 'Spikes in bursts', unit: 'fraction', min: 2, burst: true, dig: 2 },
    { id: 'burstCount', name: 'Burst count', unit: 'bursts', min: 2, burst: true, dig: 0 }];
  var STATUS = { ok: 'analysed', hand: 'excluded by hand', below: 'below the rate threshold', above: 'above the upper threshold' };
  var MU = '\u00b5';
  function O(list) { return list.map(function (v) { return { v: v, label: String(v) }; }); }   // a numeric parameter's suggested values (chips beside the typed field)
  // ---------------------------------------------------------------- the recording (the kit's subject, V12 with need 4)
  function recDef(S) { var id = S && S.subject; return D.recordings.filter(function (r) { return r.id === id; })[0] || D.recordings[0]; }
  function curDef(subj) { if (subj) return recDef({ subject: subj }); var S = null; try { S = kit.state(); } catch (e) {} return recDef(S); }
  function recOf(def) { return memo('rec:' + def.seed + ':' + def.T, function () { return Pc.recording(D.fs, D.grid_width, D.index_base, def.T, def.seed); }); }
  function mfrOf(def) { return memo('mfr:' + def.seed, function () { return Pc.rates(recOf(def)); }); }
  function isRaw(def) { return def.kind === 'raw'; }
  function eid(e) { return 'e' + e; }
  function idOf(s) { return +String(s).slice(1); }
  // the navigator's activity: every electrode's spikes per 0.25 s over the whole recording (the recording's own trains)
  function activity(def) { return memo('act:' + def.seed, function () { var rec = recOf(def), dt = 0.25, K = Math.ceil(def.T / dt), a = []; for (var k = 0; k < K; k++) a.push(0);
    rec.ids.forEach(function (e) { rec.spikes[e].forEach(function (s) { var k = Math.floor(s / rec.fs / dt); if (k >= 0 && k < K) a[k]++; }); }); return a; }); }
  function band(v) { return v && v !== 'off' ? String(v).split('-').map(Number) : null; }
  function cfgOf(P) { return { electrodes_per_subset: P.electrodes_per_subset, n_subsets: P.n_subsets, mfr_threshold_hz: P.mfr_threshold_hz, w_size_s: P.w_size_s,
    gaussian_window_s: P.gaussian_window_s, grid_width: D.grid_width, index_base: D.index_base, pitch_um: D.pitch_um, fs_raw_hz: D.fs,
    detection: { method: P.detect_method, peak_sign: P.detect_peak_sign, detect_threshold: P.detect_threshold, exclude_sweep_ms: P.detect_exclude_sweep_ms } }; }
  function burstPar(P) { return { a: P.burst_max_begin_isi_s, b: P.burst_max_end_isi_s, g: P.burst_min_ibi_s, dmin: P.burst_min_duration_s, m: P.burst_min_spikes }; }
  function handOf(P, def) { var ids = recOf(def).ids; return (P.excluded_electrodes || []).filter(function (e) { return ids.indexOf(e) >= 0; }).slice().sort(function (a, b) { return a - b; }); }
  // the partition (sbitool/windows.py subregions on the extractor's partition_subregions), on the whole recording's
  // rates of the recording's own trains (the rates a detection over the whole recording gives, standing in for it)
  function partitionOf(P, def) { var cfg = cfgOf(P), mx = P.mfr_max_hz > 0 ? P.mfr_max_hz : null, h = handOf(P, def);
    return memo('part:' + JSON.stringify([def.seed, cfg.n_subsets, cfg.electrodes_per_subset, cfg.mfr_threshold_hz, mx, h]), function () { return B.partitionWith(recOf(def), mfrOf(def), cfg, mx, h); }); }
  function statusOf(P, def) { var mfr = mfrOf(def), mx = P.mfr_max_hz > 0 ? P.mfr_max_hz : null, H = {}, out = {};
    handOf(P, def).forEach(function (e) { H[e] = true; });
    recOf(def).ids.forEach(function (e) { out[e] = H[e] ? 'hand' : mfr[e] < P.mfr_threshold_hz ? 'below' : (mx !== null && mfr[e] > mx) ? 'above' : 'ok'; }); return out; }
  // ---------------------------------------------------------------- the chain on one block of electrodes (V2.4, V8.2)
  // The electrodes processed together: one probe row when a reference is applied (proc_core blockOf), else one
  // electrode. For the block, over the WHOLE recording: the stages (raw, band-passed, referenced) as 2-sample min / max
  // envelopes, and, once the detection ran, its peaks (prep_core detect = SpikeInterface by_channel, with the noise
  // levels of proc_core noiseLevels = get_noise_levels' 20 chunks of 0.5 s, method "mad"). A block is evaluated when it
  // is first needed and kept: its value is fixed by the run's parameters, so the result is the same as a detection
  // over every electrode at Run, without holding the page for the electrodes nobody looks at.
  var BK = 20;   // samples per envelope bucket (about 2 ms at 10.1 kHz)
  function envOf(x) { var nb = Math.ceil(x.length / BK), mn = new Float32Array(nb), mx = new Float32Array(nb);
    for (var j = 0; j < nb; j++) { var lo = Infinity, hi = -Infinity; for (var t = j * BK; t < Math.min(x.length, (j + 1) * BK); t++) { var q = x[t]; if (q < lo) lo = q; if (q > hi) hi = q; } mn[j] = lo; mx[j] = hi; }
    return { min: mn, max: mx, s0: 0, bk: BK }; }
  function blockOf(def, e, ref) { var rec = recOf(def); if (ref !== 'median' && ref !== 'average') return [e]; var r = rec.coords[e][0]; return rec.ids.filter(function (q) { return rec.coords[q][0] === r; }); }
  // ch: { bp, ref, det } as the steps ran (null where a step has not run)
  function chain(def, e, ch) { var rec = recOf(def), bp = ch.bp, ref = ch.ref || 'none', G = blockOf(def, e, ref), key = 'blk:' + JSON.stringify([def.seed, G[0], G.length, bp, ref, ch.det]);
    var blk = memo(key, function () { var n = rec.n_samples, raw = G.map(function (q) { return B.voltageSpan(rec, q, 0, n); });
      var sos = bp ? B.butterBandSOS(B.ORDER, bp[0], bp[1], rec.fs) : null, f = sos ? raw.map(function (v) { return B.sosfiltfilt(sos, v); }) : null, r = (ref === 'median' || ref === 'average') ? B.reference(f || raw, ref) : null, fin = r || f || raw, out = {};
      var noise = ch.det ? B.noiseLevels(rec, G, bp, ref) : null;
      G.forEach(function (q, c) { var o = { raw: envOf(raw[c]), filtered: f ? envOf(f[c]) : null, referenced: r ? envOf(r[c]) : null };
        if (ch.det) { var d = Pc.detect(fin[c], ch.det, rec.fs, noise[c]); o.peaks = d.peaks; o.noise = noise[c]; o.thr = d.thr; }
        out[q] = o; }); return out; });
    return blk[e]; }
  function rawEnv(def, e) { return memo('raw:' + def.seed + ':' + e, function () { var rec = recOf(def); return envOf(B.voltageSpan(rec, e, 0, rec.n_samples)); }); }
  // what the steps ran with, read from the kit's record of the run (S.ran), never from the current parameters
  function chainOf(S) { var R = S.results || {}, W = S.ran || {}, ch = { bp: null, ref: null, det: null };
    if (R.filt) ch.bp = R.filt.band;
    if (R.ref) ch.ref = R.ref.ref;
    if (R.det && W.det && !R.det.given) { var q = W.det.params; ch.det = { method: q.detect_method, peak_sign: q.detect_peak_sign, detect_threshold: q.detect_threshold, exclude_sweep_ms: q.detect_exclude_sweep_ms }; }
    return ch; }
  // ---------------------------------------------------------------- the statistics (proc_core statsOf: sbitool Session.statistics
  // and shared/bursts.md) of every electrode of a recording over the whole recording, for a set of burst thresholds
  function statsAll(def, bp) { return memo('st:' + def.seed + ':' + JSON.stringify(bp), function () { var rec = recOf(def), out = {};
    rec.ids.forEach(function (e) { var s = B.statsOf(rec.spikes[e], rec.fs, 0, rec.T_rec, bp); out[e] = { n: s.n, rate: s.rate, cv: s.cv, meanIsi: s.meanIsi, burstRate: s.burstRate, burstFrac: s.burstFrac, burstCount: s.burstCount,
      bursts: s.bursts.map(function (c) { return [s.times[c[0]], s.times[c[1]]]; }) }; }); return out; }); }
  function analysed(st) { return Object.keys(st).map(Number).filter(function (e) { return st[e] === 'ok'; }); }
  function statsShown(S) { return ALL_STATS.filter(function (q) { return S.layer >= q.min; }); }
  // ---------------------------------------------------------------- the electrodes a trace or raster panel shows
  // The kit's selection (one for the page, V2.5): its electrodes; with none selected, the first subregion once the
  // subregions exist, else the nine most active electrodes.
  function shown(S) { var def = recDef(S), rec = recOf(def), sel = Object.keys(S.sel || {}).filter(function (k) { return /^e\d+$/.test(k); }).map(idOf).filter(function (e) { return rec.ids.indexOf(e) >= 0; });
    if (sel.length) return sel.sort(function (a, b) { return a - b; });
    var W = S.results && S.results.win; if (W && W.subs.length) return W.subs[0].members.slice().sort(function (a, b) { return a - b; });
    var m = mfrOf(def); return rec.ids.slice().sort(function (a, b) { return m[b] - m[a] || a - b; }).slice(0, 9).sort(function (a, b) { return a - b; }); }
  function regionOf(S) { var W = S.results && S.results.win, out = {}; if (!W) return out; W.subs.forEach(function (s, j) { s.members.forEach(function (e) { out[e] = j; }); }); return out; }
  function regColors(S, n) { var out = []; for (var k = 1; k <= Math.max(9, n || 9); k++) out.push(S.C.subregion(k)); return out; }   // U10: the kit's role colours, subregion k the k-th of the nine
  function hovReg(S) { var h = S.hov; return typeof h === 'string' && /^r\d+$/.test(h) ? +h.slice(1) - 1 : null; }
  var FX = kit.fmt;   // U7: every displayed number through the kit's one formatter
  function fmt(v, dig) { if (v === null || v === undefined || !isFinite(v)) return '\u2014'; return dig === 0 ? FX.num(Math.round(v), 0) : FX.num(v, Math.abs(v) >= 100 ? 1 : dig); }
  function lc(t) { return /^[A-Z][a-z]/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t; }   // U7: axis titles in lowercase ("interval CV" keeps its capitals)
  function withUnit(st) { return st.unit ? st.name + ' [' + st.unit + ']' : st.name; }

  // ---------------------------------------------------------------- drawings (colour only, GD9; every axis by kit_draw)
  // The probe (the probe panel, the picker's canvas): every electrode a cell; ONE solid outline of one width whose
  // colour is its status (analysed --ok, excluded by hand --flag, below the rate threshold --muted, above the upper one
  // --accent3; before the subregions are run, --line); the selected ones with the thicker ink ring; an electrode of
  // subregion j a filled dot in the j-th colour of the kit's set (V5.1, at four fifths of its earlier diameter, V12.1),
  // one in no subregion the plain neutral dot. While a subregion is hovered (its row in the regions list, or its line
  // in the smoothed trace's legend), its dots are ringed in ink and the others dimmed.
  function probeGeo(r, Pn) { var cs = Math.max(4, Math.floor(Math.min((r.w - 8) / Pn, (r.h - 8) / Pn))); return { cs: cs, x0: r.x + Math.floor((r.w - cs * Pn) / 2), y0: r.y + Math.floor((r.h - cs * Pn) / 2) }; }
  // the raster / traces panel: the selection's rows over the navigator's window; overlays as layers (V2.2)
  function trBar(ctx, x, y, w, S, c, Dd) {   // the map's colour bar (a ramp from -c to +c uV): three tick labels, the quantity and unit
    var C = S.C, n = 40, tk = [-c, 0, c]; for (var i = 0; i < n; i++) { ctx.fillStyle = C.div((i + 0.5) / n); ctx.fillRect(x + i * w / n, y, w / n + 0.5, 7); }
    ctx.fillStyle = C.muted; ctx.font = Dd.mono(10); ctx.textBaseline = 'top'; ctx.textAlign = 'left'; ctx.fillText(FX.num(-c, 0), x, y + 9); ctx.textAlign = 'center'; ctx.fillText('0', x + w / 2, y + 9); ctx.textAlign = 'right'; ctx.fillText(FX.num(c, 0), x + w, y + 9);
    ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.font = Dd.font(S, 10.5); ctx.fillText('voltage, ' + MU + 'V', x - 6, y - 2);
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: null, y: { name: 'voltage', unit: MU + 'V', ticks: tk.map(function (v) { return FX.num(v, 0); }), line: true, colourBar: true } }); }
  function drawTraces(ctx, r, S, Dd) {
    var def = recDef(S), rec = recOf(def), ids = shown(S), n = ids.length, C = S.C, a = S.time.a, b = S.time.b, ch = chainOf(S), R = S.results || {}, hits = [];
    var view = !isRaw(def) ? 'raster' : S.view.view || 'traces', stage = S.view.stage || 'raw', mode = view === 'raster' ? 'raster' : (S.view.as === 'map' || (S.view.as !== 'lines' && n > 64)) ? 'map' : 'lines';
    if (stage === 'filtered' && !ch.bp) stage = 'raw'; if (stage === 'referenced' && !(ch.ref === 'median' || ch.ref === 'average')) stage = ch.bp ? 'filtered' : 'raw';
    var p = Dd.plot(r, { left: 56, top: mode === 'map' ? 30 : 18, bottom: 34, right: 12 }), rowH = p.h / Math.max(1, n), step = Math.max(1, Math.ceil(13 / Math.max(rowH, 0.01))), tk = [];
    for (var i = 0; i < n; i += step) tk.push(n - i - 0.5);
    tk.reverse();   // ascending: the kit's axis labels the ticks from the bottom up
    Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: Math.max(1, n), ticks: tk, fmt: function (v) { var k = Math.round(n - v - 0.5); return k >= 0 && k < n ? String(ids[k]) : ''; }, name: 'electrode', unit: '' } }, S);
    var X = function (t) { return p.x + (t - a) / (b - a) * p.w; }, reg = regionOf(S);
    ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip();
    // the extraction's windows (D-223 V4): shades over the plot's height, --accent2 at two alternating opacities
    if (R.win && S.view.windows !== 'hidden') R.win.starts.forEach(function (s0, j) { var t0 = s0 * R.win.dt, t1 = (s0 + R.win.W) * R.win.dt; if (t1 < a || t0 > b) return;
      ctx.fillStyle = C.role.window; ctx.globalAlpha = j % 2 ? 0.07 : 0.14; ctx.fillRect(X(t0), p.y, X(t1) - X(t0), p.h); ctx.globalAlpha = 1; });
    var showBursts = R.bursts && S.view.bursts !== 'hidden', showSpikes = S.view.spikes !== 'hidden';
    if (mode === 'raster') {
      var rr = Math.max(0.8, Math.min(2, rowH * 0.42));
      ids.forEach(function (e, k) { var y0 = p.y + (k + 0.5) * rowH;
        if (showBursts) (R.bursts.per[e] || []).forEach(function (q) { if (q[1] < a || q[0] > b) return; ctx.fillStyle = C.role.bursts; ctx.globalAlpha = 0.4; ctx.fillRect(X(q[0]), y0 - rowH * 0.45, Math.max(1.5, X(q[1]) - X(q[0])), rowH * 0.9); ctx.globalAlpha = 1; });
        var tr = isRaw(def) ? (ch.det ? chain(def, e, ch).peaks : null) : rec.spikes[e];
        if (tr && (showSpikes || !isRaw(def))) { ctx.fillStyle = C.ink; tr.forEach(function (s) { var t = s / rec.fs; if (t < a || t >= b) return; ctx.fillRect(X(t) - rr / 2, y0 - rr / 2, rr, rr); }); }
        hits.push({ x0: r.x, x1: r.x + r.w, y0: y0 - rowH / 2, y1: y0 + rowH / 2, id: eid(e), text: 'electrode ' + e + (e in reg ? ' \u00b7 S' + (reg[e] + 1) : '') }); });
    } else {
      var env = {}, A = 0, j0 = Math.max(0, Math.floor(a * rec.fs / BK)), j1 = Math.ceil(b * rec.fs / BK);
      ids.forEach(function (e) { var q = stage === 'raw' && !ch.det ? rawEnv(def, e) : (ch.bp || ch.ref || ch.det ? chain(def, e, ch)[stage] : rawEnv(def, e)); env[e] = q;
        if (mode === 'lines') for (var j = j0; j < Math.min(q.min.length, j1); j++) { var m = Math.max(Math.abs(q.min[j]), Math.abs(q.max[j])); if (m > A) A = m; } });
      if (!(A > 0)) A = 1;
      var sc = rowH / (1.5 * A), cols = Math.max(1, Math.floor(p.w)), mids = [], cMap = 0;
      if (mode === 'map') { ids.forEach(function (e) { var q = env[e], u = new Float64Array(cols); for (var c = 0; c < cols; c++) { var ja = Math.floor((a + c / cols * (b - a)) * rec.fs / BK), jb = Math.max(ja + 1, Math.floor((a + (c + 1) / cols * (b - a)) * rec.fs / BK)), lo = Infinity, hi = -Infinity;
          for (var j = Math.max(0, ja); j < Math.min(q.min.length, jb); j++) { if (q.min[j] < lo) lo = q.min[j]; if (q.max[j] > hi) hi = q.max[j]; } u[c] = lo === Infinity ? NaN : (lo + hi) / 2; } mids.push(u); });
        var all = []; mids.forEach(function (u) { for (var c = 0; c < u.length; c += 4) if (!isNaN(u[c])) all.push(Math.abs(u[c])); }); all.sort(function (x, y) { return x - y; });
        var q99 = all.length ? all[Math.floor(0.99 * (all.length - 1))] : 10, pw = Math.pow(10, Math.floor(Math.log10(Math.max(q99, 1)))); cMap = Math.max(1, Math.ceil(q99 / pw) * pw); }
      ids.forEach(function (e, k) { var y0 = p.y + (k + 0.5) * rowH, q = env[e];
        if (showBursts) (R.bursts.per[e] || []).forEach(function (iv) { if (iv[1] < a || iv[0] > b) return;
          if (mode === 'map') { ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.7; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(iv[0]), Math.round(y0 - rowH / 2) + 0.5); ctx.lineTo(X(iv[0]) + Math.max(1.5, X(iv[1]) - X(iv[0])), Math.round(y0 - rowH / 2) + 0.5); ctx.stroke(); ctx.globalAlpha = 1; }
          else { ctx.fillStyle = C.role.bursts; ctx.globalAlpha = 0.4; ctx.fillRect(X(iv[0]), y0 - rowH * 0.45, Math.max(1.5, X(iv[1]) - X(iv[0])), rowH * 0.9); ctx.globalAlpha = 1; } });
        if (mode === 'map') { var u = mids[k], prev = null, x0 = 0; for (var c = 0; c <= cols; c++) { var col = c < cols && !isNaN(u[c]) ? C.div(Math.max(0, Math.min(1, 0.5 + u[c] / (2 * cMap)))) : null;
            if (col !== prev || c === cols) { if (prev) { ctx.fillStyle = prev; ctx.fillRect(p.x + x0, y0 - rowH / 2 + (rowH > 3 ? 0.5 : 0), c - x0, Math.max(0.6, rowH - (rowH > 3 ? 1 : 0))); } prev = col; x0 = c; } } }
        else { ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.8; ctx.lineWidth = 1; ctx.beginPath();
          for (var c2 = 0; c2 < cols; c2++) { var ja = Math.floor((a + c2 / cols * (b - a)) * rec.fs / BK), jb = Math.max(ja + 1, Math.floor((a + (c2 + 1) / cols * (b - a)) * rec.fs / BK)), lo = Infinity, hi = -Infinity;
            for (var j = Math.max(0, ja); j < Math.min(q.min.length, jb); j++) { if (q.min[j] < lo) lo = q.min[j]; if (q.max[j] > hi) hi = q.max[j]; }
            if (lo === Infinity) continue; var xx = p.x + c2 + 0.5; ctx.moveTo(xx, y0 - Math.max(-A, Math.min(A, hi)) * sc); ctx.lineTo(xx, y0 - Math.max(-A, Math.min(A, lo)) * sc + 0.5); }
          ctx.stroke(); ctx.globalAlpha = 1;
          if (ch.det) { var cb = chain(def, e, ch), fin = (ch.ref === 'median' || ch.ref === 'average') ? 'referenced' : ch.bp ? 'filtered' : 'raw';
            if (S.view.thr !== 'hidden' && stage === fin) { ctx.strokeStyle = C.flag; ctx.globalAlpha = 0.55; ctx.lineWidth = 1; ctx.beginPath(); var yt = Math.round(y0 + cb.thr * sc) + 0.5; ctx.moveTo(p.x, yt); ctx.lineTo(p.x + p.w, yt); ctx.stroke(); ctx.globalAlpha = 1; }
            if (showSpikes) { var seen = {}; ctx.fillStyle = C.accent; ctx.strokeStyle = C.surface; ctx.lineWidth = 1.2;
              cb.peaks.forEach(function (s) { var t = s / rec.fs; if (t < a || t >= b) return; var x = X(t), kx = Math.floor(x); if (seen[kx]) return; seen[kx] = 1; var jj = Math.floor(s / BK), v = q.min[jj];
                ctx.beginPath(); ctx.arc(x, y0 - Math.max(-A, Math.min(A, v)) * sc, 2.6, 0, 6.283185307); ctx.fill(); ctx.stroke(); }); } } }
        hits.push({ x0: r.x, x1: r.x + r.w, y0: y0 - rowH / 2, y1: y0 + rowH / 2, id: eid(e), text: 'electrode ' + e + (e in reg ? ' \u00b7 S' + (reg[e] + 1) : '') + (ch.det ? ' \u00b7 ' + chain(def, e, ch).peaks.filter(function (s) { return s / rec.fs >= a && s / rec.fs < b; }).length + ' spikes in the window' : '') }); });
      ctx.restore(); ctx.save();
      if (mode === 'map') trBar(ctx, r.x + r.w - 132, r.y + 6, 120, S, cMap, Dd);
      else if (n) { var lim = 0.6 * rowH / sc, V = null; for (var kk = -3; kk <= 6; kk++) [1, 2, 5].forEach(function (m) { var v = m * Math.pow(10, kk); if (v <= lim * (1 + 1e-12) && (V === null || v > V)) V = v; });
        if (V) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(r.x + 6.5, p.y + p.h); ctx.lineTo(r.x + 6.5, p.y + p.h - V * sc); ctx.stroke();
          ctx.fillStyle = C.muted; ctx.font = Dd.mono(10); ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(FX.num(V, V >= 1 ? 0 : 2) + ' ' + FX.unit('uV'), r.x + 2, p.y + p.h + 22); } }
    }
    if ((S.playing || S.scrubbed) && S.play !== null && S.play >= a && S.play <= b) { ctx.save(); ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.7; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(Math.round(X(S.play)) + 0.5, p.y); ctx.lineTo(Math.round(X(S.play)) + 0.5, p.y + p.h); ctx.stroke(); ctx.restore(); }   // the playback time
    ctx.restore(); return hits; }
  // the smoothed trace (the extraction's pooled trace per subregion, the windows' shades)
  function drawSmooth(ctx, r, S, Dd) {
    var W = S.results.win, C = S.C, a = S.time.a, b = S.time.b, dt = W.dt, n = W.subs.length, cols = regColors(S, n), hr = hovReg(S), mx = 0, hits = [];
    var k0 = Math.max(0, Math.floor(a / dt)), k1 = Math.min(W.K, Math.ceil(b / dt));
    W.traces.forEach(function (x) { for (var k = k0; k < k1; k++) if (x[k] > mx) mx = x[k]; }); if (!(mx > 0)) mx = 1;
    var p = Dd.plot(r, { left: 50, top: 20, bottom: 34, right: 12 }), A = Dd.axes(ctx, p, { x: { lo: a, hi: b, name: 'time', unit: 's' }, y: { lo: 0, hi: mx * 1.08, name: 'spikes per bin per electrode', unit: '' } }, S);
    ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip();
    if (S.view.windows !== 'hidden') W.starts.forEach(function (s0, j) { var t0 = s0 * dt, t1 = (s0 + W.W) * dt; if (t1 < a || t0 > b) return; ctx.fillStyle = C.role.window; ctx.globalAlpha = j % 2 ? 0.07 : 0.14; ctx.fillRect(A.sx(t0), p.y, A.sx(t1) - A.sx(t0), p.h); ctx.globalAlpha = 1; });
    var order = W.traces.map(function (x, j) { return j; }); if (hr !== null) order = order.filter(function (j) { return j !== hr; }).concat(hr < n ? [hr] : []);
    order.forEach(function (j) { var x = W.traces[j]; ctx.strokeStyle = cols[j % cols.length]; ctx.globalAlpha = hr === null ? 0.85 : j === hr ? 1 : 0.25; ctx.lineWidth = j === hr ? 2.2 : 1.3; ctx.beginPath();
      var stepK = Math.max(1, Math.floor((k1 - k0) / (p.w * 1.5))); for (var k = k0; k < k1; k += stepK) { var X = A.sx((k + 0.5) * dt), Y = A.sy(x[k]); if (k > k0) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); } ctx.stroke(); });
    if ((S.playing || S.scrubbed) && S.play !== null && S.play >= a && S.play <= b) { ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.7; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(Math.round(A.sx(S.play)) + 0.5, p.y); ctx.lineTo(Math.round(A.sx(S.play)) + 0.5, p.y + p.h); ctx.stroke(); ctx.globalAlpha = 1; }
    ctx.restore();
    var sl = Math.max(4, Math.floor(p.w / 80)); for (var px = 0; px < p.w; px += sl) { var t = a + (px + sl / 2) / p.w * (b - a), k = Math.min(W.K - 1, Math.max(0, Math.floor(t / dt))), best = 0;
      W.traces.forEach(function (x, j) { if (x[k] > W.traces[best][k]) best = j; });
      hits.push({ x0: p.x + px, x1: p.x + px + sl, y0: p.y, y1: p.y + p.h, id: 'k' + k, text: FX.num(t, 2) + ' s \u00b7 highest: S' + (best + 1) + ', ' + FX.num(W.traces[best][k], 3) + ' spikes per bin per electrode' }); }
    return hits; }
  // the map (A1): per electrode, an analysed electrode's cell in its value's colour on the sequential ramp, a removed
  // one empty; or interpolated (the bilinear field of proc_core mapFields, smoothed or not); every cell keeps its status
  // outline; the colour bar with its quantity, unit and three ticks
  function mapVals(S) { var W = S.results.win, st = ALL_STATS.filter(function (q) { return q.id === (S.view.stat || 'rate'); })[0] || ALL_STATS[1], src = st.burst ? S.results.bursts && S.results.bursts.stats : S.results.rates.per;
    if (!src) { st = ALL_STATS[1]; src = S.results.rates.per; }
    var out = { st: st, v: {}, lo: Infinity, hi: -Infinity }; Object.keys(W.status).forEach(function (e) { var v = W.status[e] === 'ok' && src[e] ? src[e][st.id] : null; if (v === null || v === undefined || !isFinite(v)) { out.v[e] = null; return; } out.v[e] = v; if (v < out.lo) out.lo = v; if (v > out.hi) out.hi = v; });
    if (out.lo === Infinity) { out.lo = 0; out.hi = 1; } if (out.hi === out.lo) out.hi = out.lo + 1; return out; }
  function drawMap(ctx, r, S, Dd) {
    var def = recDef(S), rec = recOf(def), W = S.results.win, C = S.C, M = mapVals(S), barW = 70, g = probeGeo({ x: r.x, y: r.y, w: r.w - barW, h: r.h }, rec.P), cs = g.cs, hits = [];
    var col = function (v) { return C.seq(Math.max(0, Math.min(1, (v - M.lo) / (M.hi - M.lo)))); };
    ctx.fillStyle = C.ground; ctx.fillRect(g.x0, g.y0, cs * rec.P, cs * rec.P);
    if (S.view.mode === 'interp') { var G = []; for (var i = 0; i < rec.P; i++) { var row = []; for (var c = 0; c < rec.P; c++) row.push(NaN); G.push(row); }
      rec.ids.forEach(function (e) { var q = rec.coords[e]; G[q[0]][q[1]] = M.v[e] === null ? NaN : M.v[e]; });
      var sw = +(S.view.smooth || 0), sub = 8, F = memo('img:' + JSON.stringify([def.seed, M.st.id, G, sw]), function () { return B.mapFields(G, rec.P, sub, sw > 0 ? sw / (D.pitch_um / sub) : 0); });
      if (F) { var I = F.color, Aa = F.alpha, N = I.length, px = cs * (rec.P - 1) / (N - 1), ox = g.x0 + cs / 2, oy = g.y0 + cs / 2;
        for (var a1 = 0; a1 < N; a1++) for (var b1 = 0; b1 < N; b1++) { var al = Aa[a1][b1]; if (!(al > 0)) continue; ctx.globalAlpha = Math.min(1, al); ctx.fillStyle = col(I[a1][b1]); ctx.fillRect(ox + (b1 - 0.5) * px, oy + (a1 - 0.5) * px, px + 0.6, px + 0.6); }
        ctx.globalAlpha = 1; } }
    rec.ids.forEach(function (e) { var q = rec.coords[e], x = g.x0 + q[1] * cs, y = g.y0 + q[0] * cs, st = W.status[e], v = M.v[e];
      if (S.view.mode !== 'interp' && v !== null) { ctx.fillStyle = col(v); ctx.fillRect(x + 2, y + 2, cs - 4, cs - 4); }
      ctx.save(); ctx.strokeStyle = { ok: C.ok, hand: C.flag, below: C.muted, above: C.accent3 }[st]; ctx.lineWidth = 1.2; ctx.strokeRect(x + 1.5, y + 1.5, cs - 3, cs - 3); ctx.restore();
      if (S.sel[eid(e)]) { ctx.save(); ctx.strokeStyle = C.role.selection; ctx.lineWidth = 2.5; ctx.strokeRect(x - 0.5, y - 0.5, cs + 1, cs + 1); ctx.restore(); }
      hits.push({ x0: x, y0: y, x1: x + cs, y1: y + cs, id: eid(e), text: 'electrode ' + e + ' \u00b7 ' + (v === null ? (st === 'ok' ? 'undefined here' : STATUS[st]) : fmt(v, M.st.dig) + (M.st.unit ? ' ' + M.st.unit : '')) }); });
    // the colour bar
    var bx = g.x0 + cs * rec.P + 14, bh = Math.max(40, Math.min(cs * rec.P - 24, 180)), by = g.y0 + 18, n = 40, tk = Dr.ticks(M.lo, M.hi, 3), shownT = [];
    for (var s = 0; s < n; s++) { ctx.fillStyle = col(M.hi - (s + 0.5) / n * (M.hi - M.lo)); ctx.fillRect(bx, by + s * bh / n, 10, bh / n + 0.5); }
    ctx.fillStyle = C.muted; ctx.font = Dd.mono(10); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; var lastY = -1e9;
    tk.slice().reverse().forEach(function (v) { var y = by + (M.hi - v) / (M.hi - M.lo) * bh; if (y < by - 1 || y > by + bh + 1 || y - lastY < 12) return; ctx.fillText(Dr.fmt(v, tk), bx + 14, y); shownT.push(Dr.fmt(v, tk)); lastY = y; });
    if (shownT.length < 3) { shownT = []; [M.hi, (M.lo + M.hi) / 2, M.lo].forEach(function (v, i) { var y = by + i * bh / 2; ctx.fillText(fmt(v, M.st.dig), bx + 14, y); shownT.push(fmt(v, M.st.dig)); }); }
    ctx.font = Dd.font(S, 10.5); ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left'; var nm = M.st.unit ? lc(M.st.name) + ', ' + M.st.unit : lc(M.st.name), lab = nm; while (lab.length > 4 && ctx.measureText(lab).width > r.x + r.w - bx + 4) lab = lab.slice(0, -2);
    ctx.fillText(lab === nm ? nm : lab + '\u2026', Math.min(bx - 2, r.x + r.w - ctx.measureText(lab).width - 4), by - 6);
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: null, y: { name: lc(M.st.name), unit: M.st.unit, ticks: shownT, line: true, colourBar: true } });
    return hits; }
  // the box plots (A7, S1, V8.1): one block per statistic, its own value axis with three tick labels or more, one row
  // per recording compared; each row's box (quartiles), whiskers (1.5 IQR), median (accent) and its electrodes as faint
  // dots in a strip under the box
  var BOXROW = 26, BOXPAD = 42;
  function statsHeight(S) { var R = S.results.stats, rows = S.view.compare === 'other' && R.other ? 2 : 1; return statsShown(S).length * (rows * BOXROW + BOXPAD) + 6; }
  function drawStats(ctx, r, S, Dd) {
    var R = S.results.stats, C = S.C, cmp = S.view.compare === 'other' && R.other, list = statsShown(S), hits = [], y = r.y + 4, lw = cmp ? 82 : 14;
    list.forEach(function (st) { var rows = [R.per[st.id]].concat(cmp ? [R.other[st.id]] : []), nr = rows.length, h = nr * BOXROW, lo = Infinity, hi = -Infinity;
      rows.forEach(function (q) { if (q.box) { lo = Math.min(lo, q.box.min); hi = Math.max(hi, q.box.max); } }); if (lo === Infinity) { lo = 0; hi = 1; } if (hi === lo) { hi = lo + 1; }
      var pad = (hi - lo) * 0.04, p = { x: r.x + lw, y: y + 6, w: Math.max(20, r.w - lw - 40), h: h }, A = Dd.axes(ctx, p, { x: { lo: lo - pad, hi: hi + pad, name: lc(st.name), unit: st.unit }, y: null }, S);
      rows.forEach(function (q, k) { var top = p.y + k * BOXROW, ym = top + 8, bh = 9, strip = top + 17;
        if (cmp) { ctx.fillStyle = C.ink; ctx.font = Dd.font(S, 10.5); ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(q.label, p.x - 8, ym); }
        ctx.fillStyle = C.muted; ctx.font = Dd.mono(10); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText('n ' + q.n, p.x + p.w + 6, ym);
        if (!q.box) return; var Bx = q.box;
        ctx.fillStyle = C.muted; ctx.globalAlpha = 0.5; q.pts.forEach(function (pt) { if (S.view.dots === 'beyond' && pt.v >= Bx.whislo && pt.v <= Bx.whishi) return; var j = ((pt.e * 0.6180339887498949) % 1 - 0.5) * 0.7; ctx.beginPath(); ctx.arc(A.sx(pt.v), strip + j * 7, 1.2, 0, 6.283185307); ctx.fill(); }); ctx.globalAlpha = 1;
        var rc = cmp ? C.recording(q.label) : C.role.chosen; ctx.strokeStyle = rc; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(Bx.whislo), ym); ctx.lineTo(A.sx(Bx.q1), ym); ctx.moveTo(A.sx(Bx.q3), ym); ctx.lineTo(A.sx(Bx.whishi), ym);
        ctx.moveTo(A.sx(Bx.whislo), ym - 3); ctx.lineTo(A.sx(Bx.whislo), ym + 3); ctx.moveTo(A.sx(Bx.whishi), ym - 3); ctx.lineTo(A.sx(Bx.whishi), ym + 3); ctx.stroke();
        ctx.strokeRect(Math.round(A.sx(Bx.q1)) + 0.5, Math.round(ym - bh / 2) + 0.5, Math.max(1, Math.round(A.sx(Bx.q3) - A.sx(Bx.q1))), bh);
        ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(A.sx(Bx.med), ym - bh / 2); ctx.lineTo(A.sx(Bx.med), ym + bh / 2); ctx.stroke();
        hits.push({ x0: p.x, x1: p.x + p.w, y0: top, y1: top + BOXROW, id: 's:' + st.id + ':' + k, text: st.name + (cmp ? ' \u00b7 ' + q.label : '') + ': median ' + fmt(Bx.med, st.dig) + ', quartiles ' + fmt(Bx.q1, st.dig) + ' to ' + fmt(Bx.q3, st.dig) + ', whiskers ' + fmt(Bx.whislo, st.dig) + ' to ' + fmt(Bx.whishi, st.dig) + (st.unit ? ' ' + st.unit : '') + ', n ' + Bx.n }); });
      y += h + BOXPAD; });
    return hits; }
  // the whole well (A4): the histogram of the map's statistic over the analysed electrodes, its density at the
  // histogram's scale when smoothed, the median as the reference line
  function drawWell(ctx, r, S, Dd) { var H = S.results.hist, st = ALL_STATS.filter(function (q) { return q.id === (S.view.stat || 'rate'); })[0] || ALL_STATS[1], h = H.per[st.id] || H.per.rate;
    if (!h || !h.counts) { (ctx.kitAxes = ctx.kitAxes || []); return []; }
    return Dd.hist(ctx, r, S, { counts: h.counts, edges: h.edges, color: S.C.accent, x: { name: lc(st.name), unit: st.unit }, y: { name: 'electrodes per bin', unit: '' }, curve: h.kde, ref: { v: h.med } }); }
  // the compliance (C6): the configuration's values against the simulated bank's sidecar
  function complianceOf(P) { return B.compliance(cfgOf(P), P.window_bins, D.bank.sidecar, '<the configuration>'); }
  function drawChecks(ctx, r, S, Dd) { var CP = complianceOf(S.params), C = S.C, rows = CP.codeRows.concat(CP.propRows), y = r.y + 12, hits = [];
    var NM = { w_size_s: ['Bin width', 's', 3], electrodes_per_subset: ['Electrodes per subregion', '', 0], window_bins: ['Window length', 'bins', 0], window_s: ['Window length', 's', 2] };
    rows.forEach(function (q) { var nm = NM[q.key] || [q.key, '', 2], ok = q.ok, u = nm[1] ? ' ' + nm[1] : '';
      ctx.fillStyle = ok === null ? C.muted : ok ? C.ok : Dd.flagged(S); ctx.beginPath(); ctx.arc(r.x + 10, y + 6, 3.5, 0, 6.283185307); ctx.fill();
      ctx.fillStyle = C.ink; ctx.font = Dd.font(S, 11); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(nm[0], r.x + 22, y + 6);
      ctx.fillStyle = C.muted; ctx.font = Dd.mono(10); ctx.fillText(fmt(q.mine, nm[2]) + u + '  \u00b7  bank ' + (q.bank === null ? '\u2014' : fmt(q.bank, nm[2]) + u), r.x + 22, y + 21);
      hits.push({ x0: r.x, x1: r.x + r.w, y0: y - 4, y1: y + 30, id: 'c:' + q.key, text: nm[0] + ': ' + fmt(q.mine, nm[2]) + u + ' here, ' + (q.bank === null ? 'not recorded by the bank' : fmt(q.bank, nm[2]) + u + ' in the bank') + (ok === null ? '' : ok ? ' (as the bank)' : ' (differs)') }); y += 38; });
    return hits; }

  // ---------------------------------------------------------------- the steps' computations (run only at Run or Load results)
  function compWin(P, subj) { var def = curDef(subj), rec = recOf(def), part = partitionOf(P, def), cfg = cfgOf(P), K = Pc.nBins(rec.T_rec, P.w_size_s), starts = Pc.windowsOf(K, P.window_bins);
    var subs = part.subs.map(function (s) { return { center: s.center, members: s.members.slice(), mean_mfr: s.mean_mfr }; });
    return { rec: def.id, status: statusOf(P, def), subs: subs, err: part.err, none: rec.ids.filter(function (e) { return !subs.some(function (s) { return s.members.indexOf(e) >= 0; }); }).length,
      K: K, dt: P.w_size_s, W: P.window_bins, starts: starts, traces: subs.map(function (s) { return Array.prototype.slice.call(Pc.pooled(rec, s, cfg).x); }) }; }
  function boxRows(def, status, bp) { var st = statsAll(def, bp), ok = analysed(status), out = {};
    ALL_STATS.forEach(function (q) { var pts = ok.map(function (e) { return { e: e, v: st[e][q.id] }; }).filter(function (x) { return x.v !== null && x.v !== undefined && isFinite(x.v); });
      out[q.id] = { label: def.id, n: pts.length, pts: pts, box: B.boxStats(pts.map(function (x) { return x.v; })) }; }); return out; }
  function otherStatus(def, P) { var mfr = mfrOf(def), mx = P.mfr_max_hz > 0 ? P.mfr_max_hz : null, out = {}; recOf(def).ids.forEach(function (e) { out[e] = mfr[e] < P.mfr_threshold_hz ? 'below' : (mx !== null && mfr[e] > mx) ? 'above' : 'ok'; }); return out; }
  function histOf(v, rule) { var n = v.length; if (!n) return null; if (rule === 'sturges') return B.histogram(v);
    var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v); if (lo === hi) return B.histogram(v); var s = v.slice().sort(function (a, b) { return a - b; }), nb;
    if (rule === 'sqrt') nb = Math.ceil(Math.sqrt(n)); else { var iqr = B.quantile(s, 0.75) - B.quantile(s, 0.25), wd = 2 * iqr * Math.pow(n, -1 / 3); nb = wd > 0 ? Math.ceil((hi - lo) / wd) : 1; }
    nb = Math.max(1, Math.min(200, nb)); var w = (hi - lo) / nb, ed = [], c = []; for (var i = 0; i <= nb; i++) ed.push(lo + i * w); ed[nb] = hi; for (i = 0; i < nb; i++) c.push(0);
    v.forEach(function (x) { var k = Math.min(nb - 1, Math.max(0, Math.floor((x - lo) / w))); c[k]++; }); return { lo: lo, hi: hi, nb: nb, w: w, edges: ed, counts: c }; }
  var RULES = [{ v: 'sturges', label: 'Sturges' }, { v: 'sqrt', label: 'Square root' }, { v: 'fd', label: 'Freedman\u2013Diaconis' }];
  var STEP_OF = { filt: 'pre', ref: 'pre', det: 'pre', win: 'pre', rates: 'an', bursts: 'an', stats: 'an', hist: 'an' };
  var ICON = { regions: 'M6.5 6.5m-3.6 0a3.6 3.6 0 1 0 7.2 0a3.6 3.6 0 1 0 -7.2 0 M11.5 6.5m-3.6 0a3.6 3.6 0 1 0 7.2 0a3.6 3.6 0 1 0 -7.2 0 M9 11m-3.6 0a3.6 3.6 0 1 0 7.2 0a3.6 3.6 0 1 0 -7.2 0',
    probe: 'M3 3h10v10H3z M6.3 3v10 M9.7 3v10 M3 6.3h10 M3 9.7h10' };
  // ---------------------------------------------------------------- the panels' information (GD3): what a picture
  // means, now the only place the user reads it. Sources: the frames' texts (texts/explain.json, their sources in
  // texts/SOURCES.md), shared/bursts.md, the code named; "own" where the text is this frame's reasoning.
  var SRC = {
    detect: { tag: 'docs', text: 'texts/SOURCES.md, detect_threshold and detect_exclude_sweep_ms: SpikeInterface 0.106.0 by_channel.py and recording_tools.py get_noise_levels (MAD over 20 chunks of 0.5 s), as sbitool/recordings/si.py from_recording calls them; sbitool/schema.py DETECTION_DEFAULT.' },
    prep: { tag: 'docs', text: 'texts/SOURCES.md, raw_bandpass_hz and raw_reference: sbitool/schema.py PREPROCESSING_PARAMS (bandpass_filter, common_reference; SPEC block 59); SpikeInterface 0.106.0 preprocessing/filter.py and common_reference.py.' },
    part: { tag: 'docs', text: 'texts/SOURCES.md, n_subsets, electrodes_per_subset, mfr_threshold_hz, mfr_max_hz, excluded_electrodes: Sbi-extractor channel_subset_extraction.py partition_subregions, mean_firing_rates; sbitool/windows.py subregions; sbitool/schema.py EXTRACTION_KEYS.' },
    ifr: { tag: 'docs', text: 'texts/SOURCES.md, w_size_s, gaussian_window_s, window_bins: hpc/dsn/generate_burst_data.py compute_ifr_trace; scipy gaussian_filter1d; Sbi-extractor subregion_ifr and export_windows/bank_real.py windows_of.' },
    stats: { tag: 'docs', text: 'texts/SOURCES.md, stat_*: sbitool/session.py statistics (count, rate, interval CV for four spikes or more); the mean interval and the burst statistics as defined in shared/bursts.md.' },
    bursts: { tag: 'docs', text: 'shared/bursts.md: the MaxInterval detector (phases 1 to 3), its five thresholds and their defaults, the burst count, rate and share of spikes.' },
    box: { tag: 'docs', text: 'texts/SOURCES.md, stats_boxplot: numpy.quantile (linear rule), matplotlib boxplot_stats (whiskers at 1.5 IQR).' },
    well: { tag: 'docs', text: 'texts/SOURCES.md, stat_well_summary and well_smooth: numpy.histogram_bin_edges (Sturges), scipy.stats.gaussian_kde (bw_method = c n^(-1/5)).' },
    map: { tag: 'docs', text: 'texts/SOURCES.md, map_statistic, map_mode, map_smooth_um: the map\u2019s cells and its interpolated form (bilinear, the removed electrodes filled by their neighbours\u2019 mean, faded by the mask).' },
    comply: { tag: 'docs', text: 'texts/SOURCES.md, compliance_status: sbitool/export.py _EXTRACTION_VS_SIDECAR (bin width; electrodes per subregion where the bank records it); the window length is read from the bank by the training.' },
    cot: { tag: 'kb', text: 'Cotterill E, Charlesworth P, Thomas CW, Paulsen O, Eglen SJ (2016). A comparison of computational methods for detecting bursts in neuronal spike trains and their application to human stem cell-derived neuronal networks. J Neurophysiol 116:306-321 (the MaxInterval method and its five values; read in full, shared/bursts.md).', doi: '10.1152/jn.00093.2016' },
    gel: { tag: 'kb', text: 'Gelfman S, Wang Q, Lu YF, et al. (2018). meaRtools: an R package for the analysis of neuronal networks recorded on microelectrode arrays. PLoS Comput Biol 14:e1006506 (the burst statistics per electrode; read in full, shared/bursts.md).', doi: '10.1371/journal.pcbi.1006506' },
    own: function (t) { return { tag: 'own', text: t }; } };
  var INFO = {
    probe: { result: function (S) { var W = S.results.win, c = { ok: 0, hand: 0, below: 0, above: 0 }; Object.keys(W.status).forEach(function (e) { c[W.status[e]]++; });
        return c.ok + ' electrodes are analysed, ' + c.below + ' lie below the rate threshold' + (c.above ? ', ' + c.above + ' above the upper one' : '') + (c.hand ? ', ' + c.hand + ' are excluded by hand' : '') + '; ' + W.subs.length + ' subregions of ' + (W.subs[0] ? W.subs[0].members.length : 0) + ' electrodes, ' + W.none + ' electrodes in none.'; },
      what: { plain: 'The probe as it lies under the culture: one cell per electrode, in its place on the grid. The cell\u2019s outline says whether the electrode is used (analysed) or left out, and why; a coloured dot says which subregion it belongs to. Click electrodes, or drag a rectangle with Shift, to choose the ones the raster and the traces show.',
        formal: 'Electrode e at (row r_{e}, column c_{e}); its rate MFR_{e} = N_{e} / T_{rec}; it is analysed iff it is not excluded by hand and theta_{MFR} <= MFR_{e} (<= the upper threshold when one is set); the subregions S_{1}, ..., S_{C} are the extractor\u2019s greedy partition of the analysed electrodes, each of n_{e} electrodes grown around a centre of high rate.' },
      read: ['A good probe for the model: the subregions fall where the culture is active and none is forced into a quiet corner.', 'Many electrodes below the threshold in one area: that part of the culture is silent or detached; lowering the threshold brings them back but adds noise.', 'If the subregions cannot be formed, the run refuses (Problems in the Run card): too few active electrodes for C x n_{e}.', 'The probe does not show the activity itself: the map does.'],
      sources: [SRC.part, SRC.own('The reading of quiet areas and of where subregions fall: this frame\u2019s reasoning.')],
      estimator: 'the partition: greedy by rate, nearest neighbours by squared grid distance, ties by index', code: 'prep_core.js partition (Sbi-extractor partition_subregions); proc_core.js partitionWith', keys: 'win.status, win.subs, win.none' },
    raster: { result: function (S) { var def = recDef(S), ids = shown(S), ch = chainOf(S), rec = recOf(def), a = S.time.a, b = S.time.b, n = 0;
        if (isRaw(def) && ch.det) ids.forEach(function (e) { n += chain(def, e, ch).peaks.filter(function (s) { return s / rec.fs >= a && s / rec.fs < b; }).length; });
        else if (!isRaw(def)) ids.forEach(function (e) { n += rec.spikes[e].filter(function (s) { return s / rec.fs >= a && s / rec.fs < b; }).length; });
        return (isRaw(def) ? (ch.det ? n + ' spikes detected' : 'No detection run yet') : n + ' spikes') + ' on the ' + ids.length + ' electrodes shown in ' + FX.span(a, b, 's') + (ch.det ? ', at ' + FX.num(S.ran.det.params.detect_threshold, 1) + ' times each electrode\u2019s noise level.' : '.'); },
      what: { plain: 'The recording itself, for the electrodes chosen: either the voltage of each electrode over time (traces) or one mark per spike (raster). Once the steps are run their results lie on the same picture as layers: the detected spikes as dots on the traces, the bursts as shaded stretches of a row, the extraction\u2019s windows as bands. The traces can be shown at each stage of the preprocessing: raw, filtered, referenced.',
        formal: 'v_{e}(s), s = 0, ..., n - 1 at f_{s} = 10110.09 Hz; filtered: a Butterworth band-pass of order 2 applied forward and backward; referenced: v_{e} - median_{c in row} v_{c} (or the mean); a spike at sample s when v_{e}(s) < -kappa sigma_{e} and s is the deepest within the dead time, sigma_{e} the mean over 20 chunks of MAD / 0.6745 (SpikeInterface by_channel).' },
      read: ['Good detection: dots sit at the tips of the downward deflections, few on the noise between them.', 'Dots along the noise: the threshold is too low; large deflections without dots: too high, or the dead time merges close spikes.', 'A deflection on every electrode of a row at the same moment is common noise: the reference removes it.', 'More than 64 electrodes are drawn as a map: each column of a row is the mid-range of its voltage, so single spikes do not show; choose fewer electrodes to see them.', 'The picture covers only the time in the navigator; the counts of the whole recording are in the statistics.'],
      sources: [SRC.detect, SRC.prep, SRC.bursts, SRC.cot, SRC.own('The reading of misplaced dots and of common noise: this frame\u2019s reasoning.')],
      estimator: 'per electrode block (a probe row when referenced), over the whole recording: the stages, the noise levels and the peaks', code: 'proc_core.js voltageSpan, butterBandSOS, sosfiltfilt, reference, noiseLevels; prep_core.js detect', keys: 'det.thr, det.sweep; the peaks of each block' },
    trace: { result: function (S) { var W = S.results.win, best = 0, bi = 0; W.traces.forEach(function (x, j) { var m = 0; x.forEach(function (v) { m += v; }); m /= Math.max(1, x.length); if (m > best) { best = m; bi = j; } });
        return W.subs.length + ' smoothed traces of ' + W.K + ' bins of ' + FX.num(W.dt * 1000, 0) + ' ms; ' + W.starts.length + ' windows of ' + W.W + ' bins each; subregion ' + (bi + 1) + ' is the most active (' + FX.num(best, 3) + ' spikes per bin per electrode on average).'; },
      what: { plain: 'For each subregion (S1 to S9 in the legend, in the colours of the probe\u2019s dots), how many spikes its electrodes fire per time bin, smoothed: the trace the model reads. It is cut into windows of W bins from the start; each window is one input to the model.',
        formal: 'C_{S}[k] = number of spikes of the electrodes of S in [k Delta t, (k + 1) Delta t), k = 0, ..., K - 1, K = floor(T / Delta t); x_{S} = max(0, G_{sigma} * C_{S}) / n_{e}, G_{sigma} a Gaussian of sigma = sigma_{sm} / Delta t bins (truncated at 4 sigma, reflected ends); windows x^{(j)} = x_{S}[j W : (j + 1) W].' },
      read: ['Bursts of the culture are the peaks shared by several subregions at the same time.', 'A flat trace: the subregion is quiet; its windows carry little for the model.', 'Smoothing much wider than a burst flattens the peaks; much narrower leaves the counting noise.', 'The leftover after the last whole window is not used.'],
      sources: [SRC.ifr, SRC.own('The reading of shared peaks and of the smoothing width: this frame\u2019s reasoning.')],
      estimator: 'numpy.histogram counts, scipy gaussian_filter1d (truncate 4, reflect), clipped at 0, divided by n_{e}, float32', code: 'prep_core.js counts, kernel, smooth, pooled, windowsOf', keys: 'win.traces, win.starts, win.K, win.W, win.dt' },
    map: { result: function (S) { var M = mapVals(S), v = Object.keys(M.v).map(function (e) { return M.v[e]; }).filter(function (x) { return x !== null; }), sm = B.summary(v);
        return M.st.name + ' over ' + v.length + ' analysed electrodes: median ' + fmt(sm.med, M.st.dig) + ', from ' + fmt(sm.min, M.st.dig) + ' to ' + fmt(sm.max, M.st.dig) + (M.st.unit ? ' ' + M.st.unit : '') + ' over the whole recording.'; },
      what: { plain: 'A statistic of each electrode drawn on the probe, its value as a colour: where on the culture the activity is high or low. Electrodes left out stay empty; they are never drawn as zero. The map can also be drawn as a continuous picture between the electrodes.',
        formal: 'v_{e} for each analysed electrode e (rate r_{e} = n_{e} / T_{rec}, count, interval CV = sd(tau) / mean(tau), mean interval, burst statistics of shared/bursts.md); the colour of v_{e} on the sequential ramp between the smallest and the largest v over the analysed electrodes.' },
      read: ['A good culture shows activity spread over many electrodes; a few hot spots with the rest quiet can still be modelled but gives fewer subregions.', 'An interpolated map suggests values between electrodes that were never measured: read the cells for numbers.', 'The colour scale is the analysed electrodes\u2019 own range: compare two maps by their bars, not by their colours.'],
      sources: [SRC.stats, SRC.map, SRC.gel, SRC.own('The reading of hot spots and of the interpolated picture: this frame\u2019s reasoning.')],
      estimator: 'per electrode, over [0, T_{rec}): sbitool Session.statistics and the definitions of shared/bursts.md', code: 'proc_core.js statsOf, mapFields', keys: 'rates.per, bursts.stats' },
    stats: { result: function (S) { var R = S.results.stats, q = R.per.rate, bx = q.box; return bx ? 'Firing rate over ' + bx.n + ' electrodes: median ' + FX.num(bx.med, 2) + ' Hz, middle half ' + FX.range(bx.q1, bx.q3, 'Hz', 2) + '; ' + bx.fliers.length + ' electrodes beyond the whiskers.' : 'No electrode is analysed.'; },
      what: { plain: 'One small box plot per statistic, over the analysed electrodes: the box holds the middle half of the values, the line in it is the median, the whiskers reach the furthest values that are not far out, and every electrode is a faint dot under the box. Each statistic has its own scale and unit; the other recording can be set beside this one.',
        formal: 'Over the electrodes E_{v} on which statistic v is defined: Q_{1}, Q_{0.5}, Q_{3} by numpy.quantile (linear), IQR = Q_{3} - Q_{1}; the whiskers at the most extreme values within [Q_{1} - 1.5 IQR, Q_{3} + 1.5 IQR]; n = |E_{v}| beside each box.' },
      read: ['Compare the boxes, not single dots: a shifted median between recordings is a difference of the culture; a wider box is more variety between electrodes.', 'The counts n can differ between statistics: the interval CV needs four spikes, the mean interval two.', 'A box squeezed at zero (burst statistics) means most electrodes have no burst at these thresholds.', 'Box plots hide two peaks: the whole well\u2019s histogram shows them.'],
      sources: [SRC.box, SRC.stats, SRC.bursts, SRC.cot, SRC.gel, SRC.own('The comparisons between boxes and the note on hidden peaks: this frame\u2019s reasoning.')],
      estimator: 'matplotlib boxplot_stats (whis 1.5) over numpy.quantile (linear)', code: 'proc_core.js boxStats, statsOf', keys: 'stats.per, stats.other' },
    well: { result: function (S) { var H = S.results.hist, st = ALL_STATS.filter(function (q) { return q.id === (S.view.stat || 'rate'); })[0] || ALL_STATS[1], h = H.per[st.id];
        return h && h.n ? st.name + ': ' + h.n + ' electrodes in ' + h.counts.length + ' bins of ' + fmt(h.w, st.dig + 1) + (st.unit ? ' ' + st.unit : '') + ' (' + RULES.filter(function (q) { return q.v === H.rule; })[0].label + '); median ' + fmt(h.med, st.dig) + '.' : st.name + ' is defined on no analysed electrode.'; },
      what: { plain: 'How a statistic is spread over the electrodes of the whole well: how many electrodes fall in each range of values, with the median marked; optionally a smooth curve of the same distribution.',
        formal: 'The counts of {v_{e} : e in E_{v}} in equal bins over [min, max] (Sturges: ceil(log2 n) + 1 bins; square root: ceil(sqrt n); Freedman-Diaconis: width 2 IQR n^{-1/3}); the density f(x) = (1 / (n h)) sum phi((x - v_{e}) / h), h = c n^{-1/5} sd(v), drawn as f(x) n w on the counts\u2019 scale.' },
      read: ['One peak: the electrodes behave alike; two peaks: two kinds of activity on the culture (for instance bursting and tonic electrodes).', 'With few electrodes the shape depends on the binning: compare the rules before reading a second peak.', 'The density curve smooths with its own width: c = 0.5 follows the bars closely, c = 1 shows the broad shape.'],
      sources: [SRC.well, SRC.own('The reading of one or two peaks and of the binning\u2019s effect: this frame\u2019s reasoning.')],
      estimator: 'numpy.histogram_bin_edges (rule), scipy.stats.gaussian_kde with bw_method = c n^(-1/5)', code: 'proc_core.js histogram, kde; proc_layout.js histOf', keys: 'hist.per[statistic].counts, edges, kde, med' },
    checks: { result: function (S) { var CP = complianceOf(S.params); return CP.ok ? 'The bin width and the window length are the simulated bank\u2019s (' + D.bank.label + ').' : 'Differs from the simulated bank: ' + CP.codeBad.concat(CP.propRows.filter(function (r) { return r.ok === false; }).map(function (r) { return r.key; })).join('; ') + '.'; },
      what: { plain: 'Whether this recording\u2019s windows are cut as the simulated windows the model learnt from were: the same bin width, the same number of electrodes per subregion, the same window length. A mismatch makes the model read windows of another kind.',
        formal: 'Delta t (w_size_s) = the bank\u2019s w_size within a relative tolerance of 10^{-12}; n_{e} = the bank\u2019s latent_spec.n_e where recorded; W = the bank\u2019s W and W Delta t = T_{win}; the smoothing width is recorded by no bank and is not compared.' },
      read: ['All dots in the ok colour: the windows are comparable with the simulations.', 'A bin width that differs is refused by the export; a window length that differs is advice here, and the training reads the bank\u2019s W anyway.', 'Compliance says nothing about whether the recording resembles the simulations; that is the posterior\u2019s misspecification check.'],
      sources: [SRC.comply, SRC.own('The last line, on what compliance does not test: this frame\u2019s reasoning.')], code: 'proc_core.js compliance, extractionVsBank' } };
  // ---------------------------------------------------------------- the parameters' and the card's explanations (U13,
  // shown with Explanations on): plain for a newcomer, formal from Standard. Sources: texts/explain.json (its sources in
  // texts/SOURCES.md: SpikeInterface 0.106 by_channel.py and get_noise_levels, scipy, the Sbi-extractor, sbitool/schema.py,
  // shared/bursts.md after Cotterill et al. 2016, doi:10.1152/jn.00093.2016) for all but hist_bins and the card Layers
  // (this frame's own wording); see README.md.
  var EXPLAIN = {
    raw_bandpass_hz: { plain: 'Keeps only the frequency band where spikes live (300 to 3000 Hz, or to 5000 Hz) before the detection, so that slow drifts and fast noise do not cross the threshold. Off: the detection reads the voltage as recorded.',
      formal: 'v^{f}_{e} = filtfilt(b, a, v_{e}): a Butterworth band-pass of order N = 2 with corners f_{lo} and f_{hi} [Hz], applied forward then backward (zero phase, magnitude |H(f)|^{2}); v_{e} the voltage of electrode e.' },
    raw_reference: { plain: 'Subtracts, at every moment, the signal shared by the electrodes of a probe row (their median or their mean), to remove noise that all of them pick up. None: no subtraction.',
      formal: 'Median: v\'_{e}(s) = v_{e}(s) - median_{c in R(e)} v_{c}(s); average: v\'_{e}(s) = v_{e}(s) - (1 / |R(e)|) sum_{c in R(e)} v_{c}(s); R(e) the electrodes of the probe row of e, s the sample.' },
    detect_threshold: { plain: 'How deep a downward peak must be, in multiples of the electrode\u2019s noise level, to count as a spike. A higher threshold finds fewer, clearer spikes; a lower one also catches noise.',
      formal: 'A sample s counts when v_{e}(s) < -kappa sigma_{e}; kappa this threshold; sigma_{e} = the mean over 20 random chunks of 0.5 s of median_{s}|v_{e}(s) - median(v_{e})| / 0.6745 (the MAD scaled to a standard deviation).' },
    detect_exclude_sweep_ms: { plain: 'The dead time around a peak: a peak counts only if it is the deepest point within this time before and after it, so that one spike is not counted twice.',
      formal: 'A peak at s must be the lowest value of its channel within +-n_{delta} samples, n_{delta} = int(delta f_{s} / 1000), delta this time [ms], f_{s} the sampling rate [Hz]; n_{delta} = 0 detects nothing.' },
    detect_method: { plain: 'How spikes are found: electrode by electrode, each on its own, as downward peaks below its threshold. It is the only method the code accepts.',
      formal: 'Per electrode e and sample s: a spike when v_{e}(s) < -kappa sigma_{e} and v_{e}(s) is the lowest value within +-n_{delta} samples (SpikeInterface by_channel); kappa the threshold, sigma_{e} the noise level, n_{delta} the dead time in samples.' },
    detect_peak_sign: { plain: 'Spikes are looked for as downward deflections of the voltage; only this sign is accepted.',
      formal: 'Only negative peaks: v_{e}(s) < -kappa sigma_{e}, v_{e}(s) a local minimum within +-n_{delta} samples.' },
    mfr_threshold_hz: { plain: 'The lowest average firing rate an electrode must have to be used. Quieter electrodes join no subregion.',
      formal: 'MFR_{e} = N_{e} / T_{rec}, N_{e} the spikes of electrode e, T_{rec} the recording\u2019s length [s]; e is valid iff MFR_{e} >= theta_{MFR}, theta_{MFR} this threshold [Hz].' },
    mfr_max_hz: { plain: 'The highest average firing rate an electrode may have to be used; faster electrodes are left out like the quiet ones. 0: no upper limit.',
      formal: 'Valid electrodes V = {e not in X : theta_{MFR} <= MFR_{e} <= theta_{max}}, theta_{max} this threshold [Hz] (none when 0), X the electrodes excluded by hand, MFR_{e} = N_{e} / T_{rec}.' },
    n_subsets: { plain: 'How many separate subregions of the probe are formed; each gives one trace, cut into windows for the model. Too many for the active electrodes and the run refuses.',
      formal: 'Greedy partition: the valid electrodes ranked by (MFR descending, index ascending); each not yet assigned electrode becomes a centre until C disjoint subregions of n_{e} electrodes exist, C this number; refused when fewer than C can be formed.' },
    electrodes_per_subset: { plain: 'How many neighbouring electrodes are pooled into one subregion. More electrodes give a smoother, more robust trace but fewer subregions fit.',
      formal: 'S = {e_{0}} union N_{m}(e_{0}), m = n_{e} - 1, e_{0} the centre, N_{m} its m nearest unassigned valid electrodes on the (row, column) grid (ties by lower index); n_{e} this number.' },
    excluded_electrodes: { plain: 'Electrodes you leave out by hand, for example noisy ones; each is treated like an electrode below the rate threshold and joins no subregion.',
      formal: 'With X this set, the valid electrodes are V = {e not in X : MFR_{e} >= theta_{MFR}}; the subregions are the extractor\u2019s partition of V.' },
    w_size_s: { plain: 'The width of the time bins in which the spikes are counted to make each trace: the time resolution of the windows the model reads.',
      formal: 'K = int(T_{rec} / Delta t) bins; C_{S}[k] = sum_{e in S} |{j : t_{e,j} in [k Delta t, (k + 1) Delta t)}|, Delta t this width [s], t_{e,j} the spike times of electrode e.' },
    gaussian_window_s: { plain: 'How much each subregion\u2019s trace is smoothed in time after the spikes are counted. Wider smoothing removes counting noise but blurs fast events.',
      formal: 'x_{S} = max(0, G_{sigma} * C_{S}) / n_{e}: a Gaussian of standard deviation sigma = sigma_{sm} / Delta t bins (truncated at 4 sigma, ends reflected), sigma_{sm} this width [s], Delta t the bin width.' },
    window_bins: { plain: 'How many bins one window holds: the stretch of activity the model reads at once. Each trace is cut into back-to-back windows of this length; the leftover at the end is not used.',
      formal: 'x^{(j)} = x_{S}[j W : (j + 1) W], j = 0, ..., floor(K / W) - 1, W this length [bins], K the trace\u2019s bins; window j starts at t_{j} = j W Delta t.' },
    burst_max_begin_isi_s: { plain: 'The longest gap between two spikes that can start a burst: a burst begins where two successive spikes are closer than this.',
      formal: 'd_{i} = s_{i+1} - s_{i} the intervals [s] of an electrode\u2019s spike times s_{1} <= ... <= s_{n}; in each piece of the train cut at d_{i} > b, a candidate starts at p = min{i : d_{i} < a}, a this value (MaxInterval).' },
    burst_max_end_isi_s: { plain: 'The longest gap allowed inside a burst: a longer gap ends it.',
      formal: 'The train s_{1} <= ... <= s_{n} is cut at every i with d_{i} = s_{i+1} - s_{i} > b, b this value [s]; a candidate burst runs to the last spike of its piece (MaxInterval).' },
    burst_min_ibi_s: { plain: 'Two bursts closer together than this are joined into one.',
      formal: 'For consecutive candidates, G = (first spike time of the later one) - (last spike time of the earlier one) [s]; the later candidate merges into the earlier iff G < g, g this value.' },
    burst_min_duration_s: { plain: 'A burst shorter than this, from its first spike to its last, is not counted.',
      formal: 'A burst (p, q) is kept iff q - p + 1 >= m and s_{q} - s_{p} >= D_{min}, D_{min} this value [s], m the fewest spikes.' },
    burst_min_spikes: { plain: 'A burst with fewer spikes than this is not counted; an electrode with fewer spikes has no burst.',
      formal: 'A burst (p, q) is kept iff q - p + 1 >= m, m this number, and s_{q} - s_{p} >= D_{min}.' },
    hist_bins: { plain: 'How the range of a statistic is cut into the histogram\u2019s bars: Sturges suits few electrodes, the square root more, Freedman\u2013Diaconis adapts to the spread. The shape of a small sample depends on it.',
      formal: 'n values over [min, max] in B equal bins: Sturges B = ceil(log_{2} n) + 1; square root B = ceil(n^{1/2}); Freedman\u2013Diaconis width w = 2 IQR n^{-1/3}, B = ceil((max - min) / w).' },
    well_smooth: { plain: 'Draws a smooth curve over the histogram: the same distribution without the steps of the bars. A larger factor gives a smoother curve; 0 draws none.',
      formal: 'f(x) = (1 / (n h)) sum_{i=1}^{n} phi((x - x_{i}) / h), phi the standard normal density, h = c n^{-1/5} sd(x), c this factor; drawn as f(x) n w on the counts\u2019 scale, w the bin width.' } };
  var LAYOUT = {
    id: 'processing', name: 'Processing', section: 'processing', configPath: 'project/sbitool.json',
    topbar: { subject: { name: 'Recording', options: D.subjects, default: D.subjects[0].id },
      items: [] },
    // GD11 / D-241: Processing reads no model parameter; the layout passes the loaded model's table, here empty
    model: { name: '', placeholder: false, parameters: [] },
    params: [
      { id: 'raw_bandpass_hz', name: 'Band-pass filter', unit: '', kind: 'choice', options: [{ v: 'off', label: 'Off' }, { v: '300-3000', label: '300\u20133000 Hz' }, { v: '300-5000', label: '300\u20135000 Hz' }], default: '300-3000', key: 'processing.extraction.preprocessing.bandpass_filter' },
      { id: 'raw_reference', name: 'Re-referencing', unit: '', kind: 'choice', options: [{ v: 'none', label: 'None' }, { v: 'median', label: 'Median' }, { v: 'average', label: 'Average' }], default: 'median', key: 'processing.extraction.preprocessing.common_reference.operator' },
      { id: 'detect_threshold', name: 'Detection threshold', unit: '\u00d7 noise', kind: 'float', range: [2, 15], step: 0.5, options: O([4, 5, 6, 8]), default: 5.0, key: 'processing.extraction.detection.detect_threshold' },
      { id: 'detect_exclude_sweep_ms', name: 'Dead time after a peak', unit: 'ms', kind: 'float', range: [0.05, 3], step: 0.05, options: O([0.5, 1, 2]), default: 1.0, key: 'processing.extraction.detection.exclude_sweep_ms' },
      { id: 'detect_method', name: 'Detection method', unit: '', kind: 'choice', options: [{ v: 'by_channel', label: 'By channel' }], fixed: 'the only method the code accepts (sbitool/schema.py)', default: 'by_channel', key: 'processing.extraction.detection.method' },
      { id: 'detect_peak_sign', name: 'Peak sign', unit: '', kind: 'choice', options: [{ v: 'neg', label: 'Negative' }], fixed: 'the only sign the code accepts (sbitool/schema.py)', default: 'neg', key: 'processing.extraction.detection.peak_sign' },
      { id: 'mfr_threshold_hz', name: 'Rate threshold', unit: 'Hz', kind: 'float', range: [0, 2], step: 0.01, options: O([0.05, 0.1, 0.2, 0.5]), default: 0.1, key: 'processing.extraction.mfr_threshold_hz' },
      { id: 'mfr_max_hz', name: 'Upper rate threshold (0: none)', unit: 'Hz', kind: 'float', range: [0, 20], step: 0.5, options: O([0, 5, 10, 20]), default: 0, key: 'processing.extraction.mfr_max_hz' },
      { id: 'n_subsets', name: 'Subregions', unit: '', kind: 'int', range: [1, 16], step: 1, options: O([4, 6, 9, 12]), default: 9, key: 'processing.extraction.n_subsets' },
      { id: 'electrodes_per_subset', name: 'Electrodes per subregion', unit: '', kind: 'int', range: [1, 16], step: 1, options: O([4, 9, 16]), default: 9, key: 'processing.extraction.electrodes_per_subset' },
      { id: 'excluded_electrodes', name: 'Electrodes excluded by hand', unit: '', kind: 'ids', noun: 'electrodes', noun1: 'electrode', default: [], key: 'processing.excluded_electrodes' },
      { id: 'w_size_s', name: 'Bin width', unit: 's', kind: 'float', range: [0.001, 0.1], step: 0.001, options: O([0.01, 0.02, 0.05]), default: 0.02, key: 'processing.extraction.w_size_s' },
      { id: 'gaussian_window_s', name: 'Smoothing width', unit: 's', kind: 'float', range: [0.001, 0.2], step: 0.001, options: O([0.02, 0.04, 0.08]), default: 0.04, key: 'processing.extraction.gaussian_window_s' },
      { id: 'window_bins', name: 'Window length W', unit: 'bins', kind: 'int', range: [16, 1024], step: 16, stepOnly: true, options: O([128, 256, 512]), default: 256, key: 'processing.windows.window_bins' },
      { id: 'burst_max_begin_isi_s', name: 'Interval that starts a burst (a)', unit: 's', kind: 'float', range: [0.01, 1], step: 0.01, options: O([0.1, 0.17, 0.25]), default: 0.17, key: 'processing.bursts.max_begin_isi_s' },
      { id: 'burst_max_end_isi_s', name: 'Largest interval in a burst (b)', unit: 's', kind: 'float', range: [0.01, 1], step: 0.01, options: O([0.2, 0.3, 0.5]), default: 0.3, key: 'processing.bursts.max_end_isi_s' },
      { id: 'burst_min_ibi_s', name: 'Smallest gap between bursts (g)', unit: 's', kind: 'float', range: [0, 1], step: 0.01, options: O([0.1, 0.2, 0.5]), default: 0.2, key: 'processing.bursts.min_ibi_s' },
      { id: 'burst_min_duration_s', name: 'Shortest burst (D_min)', unit: 's', kind: 'float', range: [0, 0.5], step: 0.01, options: O([0, 0.01, 0.05]), default: 0.01, key: 'processing.bursts.min_duration_s' },
      { id: 'burst_min_spikes', name: 'Fewest spikes in a burst (m)', unit: '', kind: 'int', range: [2, 10], step: 1, options: O([3, 5]), default: 3, key: 'processing.bursts.min_spikes' },
      { id: 'hist_bins', name: 'Binning rule', unit: '', kind: 'choice', options: RULES, default: 'sturges', key: 'processing.histograms.bins' },
      { id: 'well_smooth', name: 'Density curve, bandwidth factor c (0: none)', unit: '', kind: 'float', range: [0, 2], step: 0.05, options: O([0, 0.5, 1]), default: 0, key: 'processing.histograms.kde_factor' }],
    stepGroups: [{ id: 'pre', name: 'Preprocessing' }, { id: 'an', name: 'Analysis' }],
    steps: [
      { id: 'filt', name: 'Filtering', short: 'Filtering', group: 'pre', needs: [], params: ['raw_bandpass_hz'], route: 'both', ms: 900,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj); return { rec: def.id, band: isRaw(def) ? band(P.raw_bandpass_hz) : null, given: !isRaw(def) }; } },
      { id: 'ref', name: 'Referencing', short: 'Referencing', group: 'pre', needs: ['filt'], params: ['raw_reference'], route: 'both', ms: 900,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj); return { rec: def.id, ref: isRaw(def) ? P.raw_reference : null, given: !isRaw(def) }; } },
      { id: 'det', name: 'Detection', short: 'Detection', group: 'pre', needs: ['ref'], params: ['detect_method', 'detect_peak_sign', 'detect_threshold', 'detect_exclude_sweep_ms'], route: 'both', ms: 1600,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj); return { rec: def.id, given: !isRaw(def), thr: P.detect_threshold, sweep: P.detect_exclude_sweep_ms, sweepSamples: Pc.sweepSamples(P.detect_exclude_sweep_ms, D.fs) }; } },
      { id: 'win', name: 'Subregions and windows', short: 'Subregions', group: 'pre', needs: ['det'], params: ['mfr_threshold_hz', 'mfr_max_hz', 'excluded_electrodes', 'n_subsets', 'electrodes_per_subset', 'w_size_s', 'gaussian_window_s', 'window_bins'], route: 'both', ms: 1200,
        compute: function (P, data, res, ex, subj) { return compWin(P, subj); } },
      { id: 'rates', name: 'Map', short: 'Map', group: 'an', needs: ['win'], params: [], route: 'both', ms: 900,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj), st = statsAll(def, B.BURST_DEFAULT || { a: 0.17, b: 0.3, g: 0.2, dmin: 0.01, m: 3 }), per = {};
          Object.keys(st).forEach(function (e) { per[e] = { n: st[e].n, rate: st[e].rate, cv: st[e].cv, meanIsi: st[e].meanIsi }; }); return { rec: def.id, per: per }; } },
      { id: 'bursts', name: 'Bursts', short: 'Bursts', group: 'an', needs: ['win'], params: ['burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes'], route: 'both', ms: 1100,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj), st = statsAll(def, burstPar(P)), per = {}, stats = {}, nb = 0;
          Object.keys(st).forEach(function (e) { per[e] = st[e].bursts; nb += st[e].bursts.length; stats[e] = { burstRate: st[e].burstRate, burstFrac: st[e].burstFrac, burstCount: st[e].burstCount }; }); return { rec: def.id, per: per, stats: stats, total: nb }; } },
      { id: 'stats', name: 'Statistics', short: 'Statistics', group: 'an', needs: ['win'], params: ['burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes'], route: 'both', ms: 1100,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj), bp = burstPar(P), other = D.recordings.filter(function (r) { return r.id !== def.id; })[0];
          return { rec: def.id, per: boxRows(def, res.win.status, bp), other: other ? boxRows(other, otherStatus(other, P), bp) : null, otherName: other ? other.id : null }; } },
      { id: 'hist', name: 'Histograms', short: 'Histograms', group: 'an', needs: ['win'], params: ['hist_bins', 'well_smooth', 'burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes'], route: 'both', ms: 1000,
        compute: function (P, data, res, ex, subj) { var def = curDef(subj), st = statsAll(def, burstPar(P)), ok = analysed(res.win.status), per = {};
          ALL_STATS.forEach(function (q) { var v = ok.map(function (e) { return st[e][q.id]; }).filter(function (x) { return x !== null && x !== undefined && isFinite(x); }), H = histOf(v, P.hist_bins);
            if (!H) { per[q.id] = { n: 0 }; return; } var c = P.well_smooth, kde = null;
            if (c) { var ts = []; for (var i = 0; i <= 120; i++) ts.push(H.lo + (H.hi - H.lo) * i / 120); var k = B.kde(v, c, ts); if (k) kde = { x: ts, y: k.f.map(function (f) { return f * v.length * H.w; }), h: k.h }; }
            per[q.id] = { counts: H.counts, edges: H.edges, n: v.length, w: H.w, kde: kde, med: B.summary(v).med }; }); return { rec: def.id, per: per, rule: P.hist_bins }; } }],
    presets: [
      { id: 'overview', title: 'Overview', arrangement: 'side-two', slots: { s1: 'probe', s2: 'raster', s3: 'trace' } },
      { id: 'activity', title: 'Activity', arrangement: 'side2-strip', slots: { s1: 'map', s2: 'stats', s3: 'raster', s4: 'trace' } },
      { id: 'summaries', title: 'Summaries', arrangement: 'side3-strip', slots: { s1: 'map', s2: 'well', s3: 'stats', s4: 'raster', s5: 'trace' } },
      { id: 'probemap', title: 'Probe and map', min: 1, arrangement: 'top3-main', slots: { s1: 'probe', s2: 'map', s3: 'checks', s4: 'raster' } }],
    time: { T: function (S0) { return recDef(S0).T; }, unit: 's', speeds: [0.25, 0.5, 1, 2, 4], speed: 1, def: function (S0) { var T = recDef(S0).T; return [Math.min(10, T - 10), Math.min(20, T)]; }, minLen: 0.005, play: true,
      activity: function (S) { return activity(recDef(S)); },
      kinds: { window: { color: function (C) { return C.role.window; } }, burst: { color: function (C) { return C.role.bursts; } } },
      marks: function (S) { var R = S.results || {}, out = [];
        if (R.win) R.win.starts.forEach(function (s0, j) { out.push({ id: 'w' + (j + 1), t0: s0 * R.win.dt, t1: (s0 + R.win.W) * R.win.dt, kind: 'window', name: 'window ' + (j + 1) }); });
        if (R.bursts) shown(S).forEach(function (e) { (R.bursts.per[e] || []).forEach(function (q, k) { out.push({ id: 'b' + e + '_' + (k + 1), t0: q[0], t1: q[1], kind: 'burst', name: 'burst ' + (k + 1) + ' of electrode ' + e }); }); });
        return out; } },
    problems: function (S) { var P = S.params, def = recDef(S), rec = recOf(def), out = [], part = partitionOf(P, def), K = Pc.nBins(rec.T_rec, P.w_size_s);
      if (part.err) { var made = part.partial.length; out.push({ id: 'partition', severity: 'refuse', name: 'The subregions cannot be formed', line: made + ' of ' + P.n_subsets + ' subregions of ' + P.electrodes_per_subset + ' electrodes',
        cause: 'n_subsets', what: 'The partition (the extractor\u2019s partition_subregions) refuses: ' + part.err + '.', why: 'Every subregion needs its electrodes above the rate threshold and not excluded; the run would stop at this step.',
        fixes: (made >= 1 ? [{ label: 'Use ' + made + ' subregion' + (made > 1 ? 's' : ''), patch: { n_subsets: made } }] : []).concat([{ label: 'Or lower the rate threshold, or the electrodes per subregion, in the parameters.', text: true }]) }); }
      if (P.window_bins > K) { var w16 = Math.max(16, Math.floor(K / 16) * 16); out.push({ id: 'no-window', severity: 'refuse', name: 'No window fits the recording', line: 'W = ' + P.window_bins + ' bins, the recording has ' + K,
        cause: 'window_bins', what: 'At a bin width of ' + FX.num(P.w_size_s, 3) + ' s the recording of ' + FX.num(rec.T_rec, 1) + ' s has K = ' + K + ' bins; a window of W = ' + P.window_bins + ' bins does not fit once.', why: 'The extraction (bank_real.py windows_of) would cut no window.',
        fixes: [{ label: 'Set W to ' + w16 + ' bins', patch: { window_bins: w16 } }] }); }
      if (P.burst_max_begin_isi_s > P.burst_max_end_isi_s) out.push({ id: 'burst-ab', severity: 'refuse', name: 'Burst thresholds out of order', line: 'a > b', cause: 'burst_max_begin_isi_s',
        what: 'The interval that starts a burst (a = ' + P.burst_max_begin_isi_s + ' s) is longer than the largest interval allowed in one (b = ' + P.burst_max_end_isi_s + ' s).', why: 'The definition (shared/bursts.md) requires 0 < a <= b.',
        fixes: [{ label: 'Set a to ' + P.burst_max_end_isi_s + ' s', patch: { burst_max_begin_isi_s: P.burst_max_end_isi_s } }] });
      if (isRaw(def)) Pc.warnings(cfgOf(P)).forEach(function (w) { out.push({ id: 'sweep-zero', severity: 'advice', name: 'The dead time is under one sample', line: 'no spike would be detected', cause: 'detect_exclude_sweep_ms', what: w.text,
        why: 'Advice: the code\u2019s validation accepts the value; the detection would return nothing.', fixes: [{ label: 'Set it to ' + w.min + ' ms', patch: { detect_exclude_sweep_ms: w.min } }] }); });
      var CP = complianceOf(P); if (!CP.ok) out.push({ id: 'bank', severity: 'advice', name: 'The windows differ from the simulated data', line: 'compared with ' + D.bank.label, cause: CP.codeOk ? 'window_bins' : 'w_size_s',
        what: CP.codeBad.concat(CP.propRows.filter(function (r) { return r.ok === false; }).map(function (r) { return r.key + ' is ' + r.mine + ', the bank\u2019s ' + r.bankKey + ' is ' + r.bank; })).join('; ') + '.',
        why: 'Advice: windows cut differently from the ones the networks were trained on are refused by the export and misread by the model.', fixes: [{ label: 'Use the bank\u2019s bin width and W', patch: { w_size_s: D.bank.sidecar.w_size, window_bins: D.bank.sidecar.W } }] });
      return out; },
    job: function (stepIds, S) { var def = recDef(S);
      var names = stepIds.map(function (id) { return { filt: 'filtering', ref: 'referencing', det: 'detection', win: 'subregions_windows', rates: 'firing_rates', bursts: 'bursts', stats: 'statistics', hist: 'histograms' }[id]; });
      return { file: 'project/sbitool.json (its "processing" section) and jobs/processing_' + def.id + '.pbs', text: ['#!/bin/bash',
        '# The job the frame would write. The frame submits nothing: copy it, submit it on the cluster, then "Load results".',
        '# Proposed: no stage of hpc/pipeline runs the processing steps yet (the nearest is real_extraction).',
        '#PBS -N processing_' + def.id, '#PBS -q cpu                     # the front page\u2019s queue', '#PBS -l select=1:ncpus=8:mem=16gb   # sim.ncpus; driver.mem',
        '#PBS -l walltime=24:00:00       # driver.walltime', 'cd "$PBS_O_WORKDIR"', 'conda activate sbi_export        # envs.extract',
        'python3 hpc/pipeline/pipeline.py submit --config project/sbitool.json \\', '    --processing-recording /home/you/recordings/cortex_div21/' + def.id + ' \\',
        '    --processing-steps ' + names.join(',') + ' \\', '    --processing-results /home/you/projects/cortical/processing/' + def.id, '# span: the whole recording, 0 to ' + def.T + ' s'].join('\n') }; },
    panels: [
      { id: 'probe', title: 'Probe', shape: 'square', selects: true, params: ['mfr_threshold_hz', 'mfr_max_hz', 'n_subsets', 'electrodes_per_subset', 'excluded_electrodes'], feeds: ['win'],
        tools: [{ id: 'regions', icon: 'regions', label: 'Regions', opens: 'regions' }],
        legend: function (S) { return kit.probe().legend(S); },
        draw: function (ctx, r, S) { return kit.probe().draw(ctx, r, S); }, info: INFO.probe },
      // feeds: not filt and ref -- the kit counts this panel's parameters as its fed steps' (staleness); the detection needs both anyway
      { id: 'raster', title: 'Raster and traces', shape: 'wide', nav: 'full', feeds: ['det', 'win', 'bursts'], params: ['raw_bandpass_hz', 'raw_reference', 'detect_threshold', 'detect_exclude_sweep_ms', 'detect_method', 'detect_peak_sign'],
        count: function (S) { return shown(S).length + ' of ' + recOf(recDef(S)).ids.length; },
        more: [
          { id: 'view', name: 'Drawn as', options: [{ v: 'traces', label: 'Traces', dis: function (S) { return !isRaw(recDef(S)); }, title: 'Spike trains have no voltage to draw' }, { v: 'raster', label: 'Raster' }], default: 'traces' },
          { id: 'stage', name: 'Traces\u2019 stage', options: [{ v: 'raw', label: 'Raw' }, { v: 'filtered', label: 'Filtered', dis: function (S) { return !chainOf(S).bp; }, title: 'Run the filtering (with a band) first' },
            { v: 'referenced', label: 'Referenced', dis: function (S) { var r = chainOf(S).ref; return !(r === 'median' || r === 'average'); }, title: 'Run the referencing (median or average) first' }], default: 'raw' },
          { id: 'as', name: 'Traces drawn as', options: [{ v: 'auto', label: 'Auto' }, { v: 'lines', label: 'Lines, up to 64' }, { v: 'map', label: 'Map' }], default: 'auto' },
          { id: 'spikes', name: 'Spikes', options: [{ v: 'shown', label: 'Shown' }, { v: 'hidden', label: 'Hidden' }], default: 'shown' },
          { id: 'thr', name: 'Threshold line', min: 1, options: [{ v: 'shown', label: 'Shown' }, { v: 'hidden', label: 'Hidden' }], default: 'shown' },
          { id: 'bursts', name: 'Bursts', options: [{ v: 'shown', label: 'Shown' }, { v: 'hidden', label: 'Hidden' }], default: 'shown' },
          { id: 'windows', name: 'Windows', options: [{ v: 'shown', label: 'Shown' }, { v: 'hidden', label: 'Hidden' }], default: 'hidden' }],
        legend: function (S) { var R = S.results || {}, L = [], def = recDef(S);
          if ((R.det || !isRaw(def)) && S.view.spikes !== 'hidden') L.push({ name: isRaw(def) ? 'detected spikes' : 'spikes as given', color: isRaw(def) && (S.view.view || 'traces') === 'traces' ? S.C.accent : S.C.ink, form: 'dot' });
          var chL = chainOf(S), finL = (chL.ref === 'median' || chL.ref === 'average') ? 'referenced' : chL.bp ? 'filtered' : 'raw';
          if (R.det && isRaw(def) && S.view.thr !== 'hidden' && (S.view.view || 'traces') === 'traces' && (S.view.stage || 'raw') === finL) L.push({ name: 'detection threshold', color: S.C.flag, form: 'line' });
          if (R.bursts && S.view.bursts !== 'hidden') L.push({ name: 'bursts', color: S.C.role.bursts, form: 'band' });
          if (R.win && S.view.windows === 'shown') L.push({ name: 'windows', color: S.C.role.window, form: 'band' }); return L; },
        draw: function (ctx, r, S, Dd) { return drawTraces(ctx, r, S, Dd); }, info: INFO.raster },
      { id: 'trace', title: 'Subregions and windows', shape: 'wide', step: 'win', params: ['w_size_s', 'gaussian_window_s', 'window_bins'],
        more: [{ id: 'windows', name: 'Windows', options: [{ v: 'shown', label: 'Shown' }, { v: 'hidden', label: 'Hidden' }], default: 'shown' }],
        legend: function (S) { var W = S.results.win, c = regColors(S, W.subs.length), L = W.subs.map(function (s, j) { return { name: 'S' + (j + 1), color: c[j % c.length], form: 'line', id: 'r' + (j + 1) }; });
          if (S.view.windows !== 'hidden') L.push({ name: 'windows', color: S.C.role.window, form: 'band' }); return L; },
        status: function (S) { var W = S.results && S.results.win; return W && W.err ? { kind: 'flag', reason: 'Flagged: the subregions were refused (' + W.err + ').' } : null; },
        draw: function (ctx, r, S, Dd) { return drawSmooth(ctx, r, S, Dd); }, info: INFO.trace },
      { id: 'map', title: 'Map', shape: 'square', step: 'rates', params: [],
        more: [{ id: 'stat', name: 'Statistic', options: ALL_STATS.map(function (q) { return { v: q.id, label: q.name, dis: q.burst ? function (S) { return !(S.results || {}).bursts; } : null, title: q.burst ? 'Run the bursts first' : '' }; }), default: 'rate' },
          { id: 'mode', name: 'Drawn as', options: [{ v: 'cells', label: 'Cells' }, { v: 'interp', label: 'Interpolated' }], default: 'cells' },
          { id: 'smooth', name: 'Smoothing', min: 1, options: [{ v: 0, label: 'None' }, { v: 60, label: '60 ' + MU + 'm', dis: function (S) { return ((S.views || {}).map || {}).mode !== 'interp'; }, title: 'Only for the interpolated map' }, { v: 120, label: '120 ' + MU + 'm', dis: function (S) { return ((S.views || {}).map || {}).mode !== 'interp'; }, title: 'Only for the interpolated map' }], default: 0 }],
        legend: function (S) { var W = S.results.win, c = { ok: 0, hand: 0, below: 0, above: 0 }; Object.keys(W.status).forEach(function (e) { c[W.status[e]]++; });
          return [['ok', S.C.ok], ['hand', S.C.flag], ['below', S.C.muted], ['above', S.C.accent3]].filter(function (q) { return c[q[0]] || q[0] === 'ok'; }).map(function (q) { return { name: c[q[0]] + ' ' + STATUS[q[0]], color: q[1], form: 'line' }; }); },
        selects: true, click: function (id, k) { if (id && /^e\d+$/.test(id)) k.select([id], 'toggle'); },
        draw: function (ctx, r, S, Dd) { return drawMap(ctx, r, S, Dd); }, info: INFO.map },
      { id: 'stats', title: 'Statistics', shape: 'free', step: 'stats', params: ['burst_max_begin_isi_s', 'burst_max_end_isi_s', 'burst_min_ibi_s', 'burst_min_duration_s', 'burst_min_spikes'],
        contentHeight: function (S) { return statsHeight(S); },
        more: [{ id: 'dots', name: 'Dots', options: [{ v: 'all', label: 'Every electrode' }, { v: 'beyond', label: 'Beyond the whiskers' }], default: 'all' },
          { id: 'compare', name: 'Compare', options: [{ v: 'none', label: 'This recording' }, { v: 'other', label: 'With the other recording' }], default: 'none' }],
        draw: function (ctx, r, S, Dd) { return drawStats(ctx, r, S, Dd); }, info: INFO.stats },
      { id: 'well', title: 'Histograms', shape: 'free', step: 'hist', params: ['hist_bins', 'well_smooth'],
        more: [{ id: 'stat', name: 'Statistic', options: ALL_STATS.map(function (q) { return { v: q.id, label: q.name }; }), default: 'rate' }],
        legend: function (S) { var L = [{ name: 'electrodes per bin', color: S.C.accent, form: 'band' }]; if (S.results.hist.per.rate && S.results.hist.per.rate.kde) L.push({ name: 'density at the histogram\u2019s scale', color: S.C.accent, form: 'line' }); L.push({ name: 'median', color: S.C.ink, form: 'line' }); return L; },
        draw: function (ctx, r, S, Dd) { return drawWell(ctx, r, S, Dd); }, info: INFO.well },
      { id: 'checks', title: 'Compliance', shape: 'free', min: 1, params: ['w_size_s', 'window_bins'],
        status: function (S) { var CP = complianceOf(S.params); return CP.ok ? { kind: 'ok', reason: 'The windows are cut as the simulated data were (' + D.bank.label + ').' } : { kind: 'flag', reason: 'Flagged: ' + CP.codeBad.concat(CP.propRows.filter(function (r) { return r.ok === false; }).map(function (r) { return r.key + ' differs from the bank\u2019s ' + r.bankKey; })).join('; ') + '.' }; },
        draw: function (ctx, r, S, Dd) { return drawChecks(ctx, r, S, Dd); }, info: INFO.checks }],
    // the probe picker: the kit's component (kit_probe.js, taken from this layout's picker): the picker and regions
    // popovers, the tool "Choose electrodes" on the raster panel with both as its companions when expanded
    probe: { electrodes: function (S) { var rec = recOf(recDef(S)); return { rows: rec.P, cols: rec.P, list: rec.ids.map(function (e) { return { id: e, row: rec.coords[e][0], col: rec.coords[e][1] }; }) }; },
      regions: function (S) { var W = S.results && S.results.win; return W ? W.subs.map(function (sb) { return { members: sb.members }; }) : []; },
      status: function (S) { var W = S.results && S.results.win; return W ? W.status : {}; },
      kinds: { ok: { name: STATUS.ok, color: 'ok' }, hand: { name: STATUS.hand, color: 'flag' }, below: { name: STATUS.below, color: 'muted' }, above: { name: STATUS.above, color: 'accent3' } },
      actions: [
        { id: 'exclude', label: 'Exclude the selected', title: 'Adds the selected electrodes to the electrodes excluded by hand (a parameter of the subregions)', dis: function (S) { return !kit.probe().selIds(S).length; },
          do: function (k) { var S = k.state(), h = (S.params.excluded_electrodes || []).slice(); kit.probe().selIds(S).map(idOf).forEach(function (e) { if (h.indexOf(e) < 0) h.push(e); }); k.setParam('excluded_electrodes', h.sort(function (a, b) { return a - b; })); } },
        { id: 'unexclude', label: 'Clear the exclusions', title: 'Clears the electrodes excluded by hand', dis: function (S) { return !(S.params.excluded_electrodes || []).length; }, do: function (k) { k.setParam('excluded_electrodes', []); } }],
      count: function (S) { return kit.probe().selIds(S).length + ' of ' + recOf(recDef(S)).ids.length + ' electrodes'; },
      panels: ['raster'] },
    cards: [{ id: 'layers', title: 'Layers', explain: { plain: 'What the raster and trace panel draws on its pictures: the stage of the traces, and which of the run\u2019s results lie on them as layers (spikes, bursts, windows), with the statistic the map shows. View choices only: nothing here changes a computation.', formal: 'Stage in {raw, filtered, referenced} (the steps that ran); layers: detected spike times t_{e,j}, burst intervals [s_{p}, s_{q}], windows [j W Delta t, (j + 1) W Delta t); the map\u2019s statistic v_{e} per electrode.' }, rows: function () { return [{ more: 'raster.stage' }, { more: 'raster.spikes' }, { more: 'raster.bursts' }, { more: 'raster.windows' }, { more: 'map.stat' }]; } }],
    railPages: [
      { kind: 'metadata', rows: function (S) { return D.meta[recDef(S).id] || []; } },
      { kind: 'state', rows: function (S) { var R = S.results || {}, W = S.ran || {}, def = recDef(S), out = [{ head: true, k: def.id }];
        [['filt', 'Filtering'], ['ref', 'Referencing'], ['det', 'Detection'], ['win', 'Subregions and windows'], ['rates', 'Map'], ['bursts', 'Bursts'], ['stats', 'Statistics'], ['hist', 'Histograms']].forEach(function (q) {
          out.push({ k: q[1], v: R[q[0]] ? (W[q[0]] && W[q[0]].route === 'hpc' ? 'loaded from the cluster' : 'computed here') : 'not run' }); }); return out; } }],
    tourDo: { runLocal: function (k, c) { c._runGo(); }, pickOverview: function (k, c) { c._applyPreset && c._applyPreset('overview'); } },
    tourOk: { ran: function (S) { return 'win' in (S.results || {}); }, detected: function (S) { return 'det' in (S.results || {}); } }
  };
  LAYOUT.params.forEach(function (q) { if (EXPLAIN[q.id]) q.explain = EXPLAIN[q.id]; });
  return LAYOUT;
}
