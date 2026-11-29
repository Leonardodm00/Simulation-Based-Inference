// The workbench's drawing: pure Canvas 2-D functions, one per view, on a shared time axis [t0, t0 + len) seconds.
// Flat and quiet (the viewer's minimal look): hairlines in the palette's line colour, marks in its accent; a map's
// colour is its statistic's ramp (benchCore rampColor, contract C8), never a rainbow; text never takes a ramp colour. Every
// view draws what the frame computed; nothing here computes a value of the chain. No "{{" and no closing script tag.
function benchDraw() {
  var SANS = 'Inter, system-ui, sans-serif', MONO = "'JetBrains Mono', ui-monospace, monospace";
  function clear(ctx, w, h, C) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, w, h); }
  function frame(ctx, w, h, dpr, C) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); }
  var PAD = { l: 64, r: 12, t: 8, b: 8 };
  function xOf(t, t0, len, w) { return PAD.l + (t - t0) / len * (w - PAD.l - PAD.r); }
  function grid(ctx, w, h, t0, len, C, labels) {
    var step = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60].filter(function (s) { return len / s <= 8; })[0] || 60;
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    for (var t = Math.ceil(t0 / step) * step; t <= t0 + len + 1e-9; t += step) { var x = Math.round(xOf(t, t0, len, w)) + 0.5;
      ctx.beginPath(); ctx.moveTo(x, PAD.t); ctx.lineTo(x, h - (labels ? 16 : PAD.b)); ctx.stroke();
      if (labels) ctx.fillText((Math.round(t * 100) / 100) + ' s', x, h - 2); }
  }
  function label(ctx, txt, y, C) { ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(txt, PAD.l - 8, y); }
  // the raw voltage of up to three electrodes: the min / max envelope per bucket, the threshold line -thr, the peaks
  // One raw trace on [ta, ta + tl): per pixel column the min / max of the 1-ms envelope's buckets in it.
  function trace(ctx, env, fs, ta, tl, x0, x1, y0, sc, amp, C) {
    var cols = Math.max(1, Math.floor(x1 - x0)); ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.8; ctx.lineWidth = 1; ctx.beginPath();
    for (var c = 0; c < cols; c++) { var ja = Math.floor(((ta + c / cols * tl) * fs - env.s0) / env.bk), jb = Math.max(ja + 1, Math.floor(((ta + (c + 1) / cols * tl) * fs - env.s0) / env.bk)), lo = Infinity, hi = -Infinity;
      for (var j = Math.max(0, ja); j < Math.min(env.min.length, jb); j++) { if (env.min[j] < lo) lo = env.min[j]; if (env.max[j] > hi) hi = env.max[j]; }
      if (lo === Infinity) continue; var x = x0 + c + 0.5;
      ctx.moveTo(x, y0 - Math.max(-amp, Math.min(amp, hi)) * sc); ctx.lineTo(x, y0 - Math.max(-amp, Math.min(amp, lo)) * sc + 0.5); }
    ctx.stroke(); ctx.globalAlpha = 1;
  }
  // Every detected spike as a dot ON the trace: at its sample's time and the processed voltage at that sample (accent
  // fill, an outline in the surface colour); zoomed out, one dot per pixel column (the deepest of the column).
  function dots(ctx, trains, vals, fs, ta, tl, X, y0, sc, amp, C, out, tag) {
    var col = {}; trains.forEach(function (q, i) { var t = q / fs; if (t < ta || t >= ta + tl) return; var x = X(t), k = Math.floor(x);
      if (!col[k] || vals[i] < col[k].v) col[k] = { x: x, t: t, v: vals[i], s: q }; });
    ctx.fillStyle = C.accent; ctx.strokeStyle = C.surface; ctx.lineWidth = 1.2;
    Object.keys(col).forEach(function (k) { var p = col[k], y = y0 - Math.max(-amp, Math.min(amp, p.v)) * sc; ctx.beginPath(); ctx.arc(p.x, y, 2.8, 0, 6.283185307); ctx.fill(); ctx.stroke();
      if (out) out.push({ x: p.x, y: y, t: p.t, v: p.v, s: p.s, row: tag }); });
  }
  // the raw voltage of up to three electrodes on the shared window: the trace, the threshold line -thr, the spikes as dots
  function raw(ctx, w, h, d, C) {
    var n = d.shown.length, rowH = (h - PAD.t - PAD.b) / Math.max(1, n), X = function (t) { return xOf(t, d.t0, d.len, w); };
    grid(ctx, w, h, d.t0, d.len, C, false); d.dotList = [];
    d.shown.forEach(function (ci, r) {
      var y0 = PAD.t + r * rowH + rowH / 2, amp = Math.max(4 * d.thr[ci], 60), sc = (rowH / 2 - 3) / amp;
      label(ctx, 'e ' + d.members[ci], y0, C);
      trace(ctx, d.env[ci], d.fs, d.t0, d.len, PAD.l, w - PAD.r, y0, sc, amp, C);
      ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); var yt = Math.round(y0 + d.thr[ci] * sc) + 0.5;
      ctx.moveTo(PAD.l, yt); ctx.lineTo(w - PAD.r, yt); ctx.stroke(); ctx.setLineDash([]);
      dots(ctx, d.peaks[ci], d.peakV[ci], d.fs, d.t0, d.len, X, y0, sc, amp, C, d.dotList, ci);
    });
  }
  // the spike raster of the region's electrodes in the span
  function raster(ctx, w, h, d, C) {
    var n = d.members.length, rowH = (h - PAD.t - PAD.b) / Math.max(1, n);
    grid(ctx, w, h, d.t0, d.len, C, false);
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1;
    d.members.forEach(function (e, r) { var y = PAD.t + r * rowH;
      if (n <= 12 || r % 2 === 0) label(ctx, 'e ' + e, y + rowH / 2, C);
      ctx.beginPath(); d.trains[r].forEach(function (s) { var t = s / d.fs; if (t < d.t0 || t >= d.t0 + d.len) return;
        var x = Math.round(xOf(t, d.t0, d.len, w)) + 0.5; ctx.moveTo(x, y + 1); ctx.lineTo(x, y + Math.max(2, rowH - 1)); }); ctx.stroke(); });
  }
  // bars of the counts per bin, or a line once the bins are thinner than a pixel
  function bars(ctx, w, h, d, C, vals, line, labels) {
    var mx = 0; for (var k = 0; k < vals.length; k++) if (vals[k] > mx) mx = vals[k]; if (mx <= 0) mx = 1;
    var base = h - (labels ? 18 : PAD.b), top = PAD.t + 4, sc = (base - top) / mx;
    grid(ctx, w, h, d.t0, d.len, C, labels);
    label(ctx, String(Math.round(mx * 1000) / 1000), top, C); label(ctx, '0', base, C);
    // bin k covers [kt0 + k dt, kt0 + (k + 1) dt) seconds, drawn on the views' common time axis
    var pw = d.dt / d.len * (w - PAD.l - PAD.r), xk = function (k) { return xOf(d.kt0 + k * d.dt, d.t0, d.len, w); };
    ctx.save(); ctx.beginPath(); ctx.rect(PAD.l, 0, w - PAD.l - PAD.r, h); ctx.clip();
    if (!line && pw >= 1.5) { ctx.fillStyle = C.accent; ctx.globalAlpha = 0.85;
      for (k = 0; k < vals.length; k++) if (vals[k] > 0) ctx.fillRect(xk(k), base - vals[k] * sc, Math.max(1, pw - 0.5), vals[k] * sc);
      ctx.globalAlpha = 1; ctx.restore(); return; }
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.4; ctx.beginPath();
    for (k = 0; k < vals.length; k++) { var x = xk(k + 0.5), y = base - vals[k] * sc; if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
    ctx.stroke(); ctx.restore();
  }
  function counts(ctx, w, h, d, C) { bars(ctx, w, h, d, C, d.C, false, false); }
  // the smoothed trace with the windows' boundaries j W bins
  function ifr(ctx, w, h, d, C) {
    bars(ctx, w, h, d, C, d.x, true, true);
    ctx.strokeStyle = C.flag; ctx.lineWidth = 1.5; ctx.fillStyle = C.flag; ctx.font = '11px ' + SANS; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    d.bounds.forEach(function (b) { var x = Math.round(xOf(b.t, d.t0, d.len, w)) + 0.5; ctx.beginPath(); ctx.moveTo(x, PAD.t); ctx.lineTo(x, h - 18); ctx.stroke();
      ctx.fillText(b.label, x + 4, PAD.t); });
  }
  // the overview strip of the whole recording, the preview span shaded
  function overview(ctx, w, h, d, C) {
    var v = d.vals, n = v.length, mx = 0; for (var k = 0; k < n; k++) if (v[k] > mx) mx = v[k]; if (mx <= 0) mx = 1;
    var L = 4, R = w - 4, base = h - 4, sc = (h - 10) / mx, pw = (R - L) / Math.max(1, n);
    ctx.fillStyle = C.muted; ctx.globalAlpha = 0.7; for (k = 0; k < n; k++) ctx.fillRect(L + k * pw, base - v[k] * sc, Math.max(1, pw - 0.3), v[k] * sc); ctx.globalAlpha = 1;
    var a = L + d.t0 / d.T * (R - L), b = L + (d.t0 + d.len) / d.T * (R - L);
    ctx.fillStyle = C.accent; ctx.globalAlpha = 0.22; ctx.fillRect(a, 2, Math.max(2, b - a), h - 4); ctx.globalAlpha = 1;
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.strokeRect(Math.round(a) + 0.5, 2.5, Math.max(2, Math.round(b - a)), h - 5);
  }
  // the waiting mark over a view: the last drawing dimmed, the logo's points circling (shared/logo_spinner.js)
  function waiting(ctx, w, h, C, t, calm, spin) {
    ctx.fillStyle = C.surface; ctx.globalAlpha = 0.62; ctx.fillRect(0, 0, w, h); ctx.globalAlpha = 1;
    spin(ctx, w / 2, h / 2, Math.min(22, h / 2 - 6), t, C.accent, calm);
  }
  // ---------------------------------------------------------------- the expanded views
  // The stack: one row per chosen electrode, time-aligned on [ta, ta + tl); only the rows in view are drawn (at most
  // ceil(h / rowH) + 1 of them); d.rows[i] = { e, label, env?, trains, thr?, pending } for the rows first .. first + k.
  function stack(ctx, w, h, d, C) {
    var drawn = 0, PL = 92; d.dotList = []; var X = function (t) { return PL + (t - d.ta) / d.tl * (w - PL - PAD.r); };
    var step = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60].filter(function (q) { return d.tl / q <= 10; })[0] || 60;
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    for (var t = Math.ceil(d.ta / step) * step; t <= d.ta + d.tl + 1e-9; t += step) { var gx = Math.round(X(t)) + 0.5; ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h - 14); ctx.stroke(); ctx.fillText((Math.round(t * 1000) / 1000) + ' s', gx, h - 1); }
    d.rows.forEach(function (row, k) {
      var y = (d.first + k) * d.rowH - d.top, y0 = y + d.rowH / 2; if (y + d.rowH < 0 || y > h - 14) return; drawn++;
      if (d.hover === row.e) { ctx.fillStyle = C.line; ctx.fillRect(0, y, w, d.rowH); }
      ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(row.label, PL - 8, y0);
      ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(PL, Math.round(y + d.rowH) + 0.5); ctx.lineTo(w - PAD.r, Math.round(y + d.rowH) + 0.5); ctx.stroke();
      if (row.pending) { ctx.fillStyle = C.muted; ctx.textAlign = 'left'; ctx.fillText('computing', PL + 6, y0); return; }
      if (d.kind === 'raw') {
        var amp = Math.max(4 * row.thr, 60), sc = (d.rowH / 2 - 3) / amp;
        trace(ctx, row.env, d.fs, d.ta, d.tl, PL, w - PAD.r, y0, sc, amp, C);
        var yt = Math.round(y0 + row.thr * sc) + 0.5; ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(PL, yt); ctx.lineTo(w - PAD.r, yt); ctx.stroke(); ctx.setLineDash([]);
        dots(ctx, row.trains, row.peakV, d.fs, d.ta, d.tl, X, y0, sc, amp, C, d.dotList, row.e);
      } else { ctx.strokeStyle = C.accent; ctx.beginPath(); row.trains.forEach(function (q) { var tq = q / d.fs; if (tq < d.ta || tq >= d.ta + d.tl) return; var x = Math.round(X(tq)) + 0.5; ctx.moveTo(x, y + 2); ctx.lineTo(x, y + d.rowH - 2); }); ctx.stroke(); }
    });
    d.drawn = drawn; return drawn;
  }
  // The probe: the drawn patch of the grid at its pitch, used only to choose electrodes. Marks as in the data
  // inspector: chosen a filled square, below the lower threshold a dashed ring, above the upper one a triangle,
  // excluded by hand a cross; the region shown a small dot; the keyboard's focus a ring.
  function probe(ctx, w, h, d, C) {
    var g = d.geo; ctx.font = '10px ' + MONO;
    d.cells.forEach(function (q) { var x = g.x0 + q.c * g.cs, y = g.y0 + q.r * g.cs, cx = x + g.cs / 2, cy = y + g.cs / 2, r = g.cs * 0.34;
      ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, g.cs - 1, g.cs - 1);
      if (q.chosen) { ctx.fillStyle = C.accent; ctx.fillRect(cx - r, cy - r, 2 * r, 2 * r); }
      else { ctx.fillStyle = C.muted; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.arc(cx, cy, 1.6, 0, 6.283185307); ctx.fill(); ctx.globalAlpha = 1; }
      if (q.below) { ctx.save(); ctx.setLineDash([2, 2]); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(cx, cy, r + 2, 0, 6.283185307); ctx.stroke(); ctx.restore(); }
      if (q.above) { ctx.strokeStyle = C.flag; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(cx, cy - r - 2); ctx.lineTo(cx + r + 2, cy + r + 1); ctx.lineTo(cx - r - 2, cy + r + 1); ctx.closePath(); ctx.stroke(); }
      if (q.hand) { ctx.strokeStyle = C.flag; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(cx - r, cy - r); ctx.lineTo(cx + r, cy + r); ctx.moveTo(cx + r, cy - r); ctx.lineTo(cx - r, cy + r); ctx.stroke(); }
      if (q.region) { ctx.fillStyle = q.chosen ? C.surface : C.ink; ctx.beginPath(); ctx.arc(cx, cy, 2.2, 0, 6.283185307); ctx.fill(); }
      if (q.focus) { ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.strokeRect(x + 1.5, y + 1.5, g.cs - 3, g.cs - 3); } });
    if (d.drag) { var a = d.drag; ctx.strokeStyle = C.accent; ctx.setLineDash([3, 2]); ctx.lineWidth = 1.5;
      ctx.strokeRect(g.x0 + Math.min(a.c0, a.c1) * g.cs + 0.5, g.y0 + Math.min(a.r0, a.r1) * g.cs + 0.5, (Math.abs(a.c1 - a.c0) + 1) * g.cs - 1, (Math.abs(a.r1 - a.r0) + 1) * g.cs - 1); ctx.setLineDash([]); }
    ctx.fillStyle = C.muted; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText('pitch ' + d.pitch + ' µm', g.x0, g.y0 + d.P * g.cs + 4);
  }
  // The large trace: one line (or bars) per region overlaid, the windows' boundaries; time zoom [ta, ta + tl).
  function big(ctx, w, h, d, C) {
    var L = 64, base = h - 20, top = 10, mx = 0; d.series.forEach(function (S) { for (var k = 0; k < S.v.length; k++) if (S.v[k] > mx) mx = S.v[k]; }); if (mx <= 0) mx = 1;
    var X = function (t) { return L + (t - d.ta) / d.tl * (w - L - PAD.r); }, sc = (base - top) / mx;
    var step = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60].filter(function (q) { return d.tl / q <= 10; })[0] || 60;
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    for (var t = Math.ceil(d.ta / step) * step; t <= d.ta + d.tl + 1e-9; t += step) { var gx = Math.round(X(t)) + 0.5; ctx.beginPath(); ctx.moveTo(gx, top); ctx.lineTo(gx, base); ctx.stroke(); ctx.fillText((Math.round(t * 1000) / 1000) + ' s', gx, h - 2); }
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(String(Math.round(mx * 1000) / 1000), L - 8, top); ctx.fillText('0', L - 8, base);
    ctx.save(); ctx.beginPath(); ctx.rect(L, 0, w - L - PAD.r, h); ctx.clip();
    d.series.forEach(function (S, i) { ctx.strokeStyle = i === 0 ? C.accent : C.ink; ctx.globalAlpha = i === 0 ? 1 : 0.55; ctx.lineWidth = i === 0 ? 1.6 : 1.1; ctx.beginPath();
      var k0 = Math.max(0, Math.floor((d.ta - d.kt0) / d.dt) - 1), k1 = Math.min(S.v.length, Math.ceil((d.ta + d.tl - d.kt0) / d.dt) + 1);
      for (var k = k0; k < k1; k++) { var x = X(d.kt0 + (k + 0.5) * d.dt), y = base - S.v[k] * sc; if (k > k0) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
      ctx.stroke(); ctx.globalAlpha = 1; ctx.fillStyle = i === 0 ? C.accent : C.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(S.label, L + 6, top + 14 * i); });
    ctx.strokeStyle = C.flag; ctx.fillStyle = C.flag; ctx.lineWidth = 1.5; ctx.font = '11px ' + SANS;
    d.bounds.forEach(function (b) { if (b.t < d.ta || b.t > d.ta + d.tl) return; var x = Math.round(X(b.t)) + 0.5; ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, base); ctx.stroke(); ctx.fillText(b.label, x + 4, base - 14); });
    ctx.restore();
  }

  // ---------------------------------------------------------------- the working layout's own panels (D-218)
  // The map's place: a square of P x P cells, centred, above a strip kept for nothing (the scale is HTML).
  function mapGeo(w, h, P) { var cs = Math.max(4, Math.floor(Math.min((w - 16) / P, (h - 12) / P))); return { P: P, cs: cs, x0: Math.floor((w - cs * P) / 2), y0: 6 }; }
  function probeGeo(w, h, P) { var cs = Math.max(4, Math.floor(Math.min((w - 16) / P, (h - 22) / P))); return { P: P, cs: cs, x0: Math.floor((w - cs * P) / 2), y0: 4 }; }
  var RAMP = function (C, fam) { return C[fam] || C.seq1; };
  // A hole's mark (the probe's marks): excluded by hand a cross, below the lower threshold a dashed ring, above the
  // upper one a triangle, the statistic undefined a short dash. Never a fill: a hole is not a value.
  function holeMark(ctx, why, cx, cy, r, C) {
    ctx.lineWidth = 1.2;
    if (why === 'hand') { ctx.strokeStyle = C.flag; ctx.beginPath(); ctx.moveTo(cx - r, cy - r); ctx.lineTo(cx + r, cy + r); ctx.moveTo(cx + r, cy - r); ctx.lineTo(cx - r, cy + r); ctx.stroke(); }
    else if (why === 'below') { ctx.save(); ctx.setLineDash([2, 2]); ctx.strokeStyle = C.muted; ctx.beginPath(); ctx.arc(cx, cy, r, 0, 6.283185307); ctx.stroke(); ctx.restore(); }
    else if (why === 'above') { ctx.strokeStyle = C.flag; ctx.beginPath(); ctx.moveTo(cx, cy - r); ctx.lineTo(cx + r, cy + r * 0.8); ctx.lineTo(cx - r, cy + r * 0.8); ctx.closePath(); ctx.stroke(); }
    else { ctx.strokeStyle = C.muted; ctx.beginPath(); ctx.moveTo(cx - r * 0.6, cy); ctx.lineTo(cx + r * 0.6, cy); ctx.stroke(); }
  }
  function map(ctx, w, h, d, C) {
    var M = d.M, g = mapGeo(w, h, M.P), ramp = RAMP(C, M.stat.fam), col = function (v) { return d.rc(ramp, v, M.lo, M.hi); };
    d.geo = g; d.drawnCells = 0; d.drawnHoles = 0;
    if (d.mode === 'interp' && d.img) { var I = d.img.img, N = I.length, px = g.cs * (M.P - 1) / (N - 1), ox = g.x0 + g.cs / 2, oy = g.y0 + g.cs / 2;
      for (var i = 0; i < N; i++) for (var j = 0; j < N; j++) { var v = I[i][j]; if (v !== v) continue; ctx.fillStyle = col(v); ctx.fillRect(ox + (j - 0.5) * px, oy + (i - 0.5) * px, px + 0.6, px + 0.6); d.drawnCells++; } }
    M.cells.forEach(function (q) { var x = g.x0 + q.c * g.cs, y = g.y0 + q.r * g.cs, cx = x + g.cs / 2, cy = y + g.cs / 2;
      if (q.why) { ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, g.cs - 1, g.cs - 1); holeMark(ctx, q.why, cx, cy, Math.max(2, g.cs * 0.28), C); d.drawnHoles++; return; }
      if (d.mode !== 'interp') { ctx.fillStyle = col(q.v); ctx.fillRect(x + 1, y + 1, g.cs - 2, g.cs - 2); d.drawnCells++; }
      else { ctx.fillStyle = C.ink; ctx.globalAlpha = 0.35; ctx.beginPath(); ctx.arc(cx, cy, 1.2, 0, 6.283185307); ctx.fill(); ctx.globalAlpha = 1; } });
    if (d.hover) { var hq = M.cells.filter(function (q) { return q.e === d.hover.e; })[0]; if (hq) { ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.strokeRect(g.x0 + hq.c * g.cs + 1, g.y0 + hq.r * g.cs + 1, g.cs - 2, g.cs - 2); } }
  }
  // The statistic over the whole well: one dot per electrode counted (seeded jitter), the quartile box and the median.
  function well(ctx, w, h, d, C) {
    var sm = d.M.summary, v = sm.sorted, L = 16, Rr = w - 16, lo = d.M.lo, hi = d.M.hi, X = function (x) { return hi === lo ? (L + Rr) / 2 : L + (Math.min(hi, Math.max(lo, x)) - lo) / (hi - lo) * (Rr - L); };
    var mid = Math.round(h * 0.45), bh = Math.min(28, h * 0.3);
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L, h - 18.5); ctx.lineTo(Rr, h - 18.5); ctx.stroke();
    ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textBaseline = 'bottom'; ctx.textAlign = 'left'; ctx.fillText(d.lab ? d.lab.lo : '', L, h - 2); ctx.textAlign = 'right'; ctx.fillText(d.lab ? d.lab.hi : '', Rr, h - 2);
    ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(d.lab ? d.lab.n : '', L, 4);
    if (!v.length) return;
    ctx.fillStyle = C.ink; ctx.globalAlpha = 0.45;
    v.forEach(function (x, i) { var j = ((i * 2654435761) % 1000) / 1000 - 0.5; ctx.beginPath(); ctx.arc(X(x), mid + j * bh * 1.6, 2, 0, 6.283185307); ctx.fill(); }); ctx.globalAlpha = 1;
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.strokeRect(Math.round(X(sm.q1)) + 0.5, mid - bh / 2, Math.max(1, Math.round(X(sm.q3) - X(sm.q1))), bh);
    ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(Math.round(X(sm.med)) + 0.5, mid - bh / 2 - 4); ctx.lineTo(Math.round(X(sm.med)) + 0.5, mid + bh / 2 + 4); ctx.stroke();
    d.xs = { q1: X(sm.q1), med: X(sm.med), q3: X(sm.q3) };
  }
  function pprobe(ctx, w, h, d, C) { var g = probeGeo(w, h, d.P); probe(ctx, w, h, { geo: g, cells: d.cells, P: d.P, pitch: d.pitch }, C); d.geo = g; }
  // The windows of the region over the whole recording: the trace, each window shaded in turn, the bins left out.
  function windows(ctx, w, h, d, C) {
    var L = 64, Rr = w - PAD.r, base = h - 18, top = 8, K = d.K, X = function (k) { return L + k / Math.max(1, K) * (Rr - L); }, mx = 0, k;
    for (k = 0; k < d.x.length; k++) if (d.x[k] > mx) mx = d.x[k]; if (mx <= 0) mx = 1;
    d.starts.forEach(function (s0, j) { ctx.fillStyle = C.accent; ctx.globalAlpha = j % 2 ? 0.08 : 0.16; ctx.fillRect(X(s0), top, X(s0 + d.W) - X(s0), base - top); }); ctx.globalAlpha = 1;
    ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); var cols = Math.max(1, Math.floor(Rr - L));
    for (var c = 0; c < cols; c++) { var a = Math.floor(c / cols * K), b = Math.max(a + 1, Math.floor((c + 1) / cols * K)), hi = 0; for (k = a; k < Math.min(K, b); k++) if (d.x[k] > hi) hi = d.x[k];
      var y = base - hi / mx * (base - top); if (c) ctx.lineTo(L + c + 0.5, y); else ctx.moveTo(L + 0.5, y); }
    ctx.stroke();
    ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(String(Math.round(mx * 1000) / 1000), L - 8, top); ctx.fillText('0', L - 8, base);
    ctx.textAlign = 'left'; ctx.textBaseline = 'bottom'; ctx.fillText('0 s', L, h - 2); ctx.textAlign = 'right'; ctx.fillText((Math.round(d.T * 10) / 10) + ' s', Rr, h - 2);
    ctx.textAlign = 'left'; ctx.textBaseline = 'top'; d.starts.forEach(function (s0, j) { ctx.fillStyle = C.muted; ctx.fillText('window ' + (j + 1), X(s0) + 4, top + 2); });
  }
  var VIEWS = { raw: raw, raster: raster, counts: counts, ifr: ifr, overview: overview, stack: stack, probe: probe, big: big, map: map, well: well, pprobe: pprobe, windows: windows };
  function draw(ctx, view, w, h, dpr, d, C, wait, spin) {
    clear(ctx, w * dpr, h * dpr, C);
    if (view === 'spin') { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); if (wait) spin(ctx, w / 2, h / 2, Math.min(w, h) / 2 - 1, wait.t, C.accent, wait.calm); return; }
    frame(ctx, w, h, dpr, C);
    if (d) VIEWS[d.as || view](ctx, w, h, d, C);
    else { ctx.fillStyle = C.muted; ctx.font = '12px ' + SANS; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(wait ? '' : 'nothing to draw', w / 2, h / 2); }
    if (wait) waiting(ctx, w, h, C, wait.t, wait.calm, spin);
  }
  return { draw: draw, xOf: xOf, PAD: PAD, PL: 92, BL: 64, mapGeo: mapGeo, probeGeo: probeGeo };
}
if (typeof module !== 'undefined') module.exports = benchDraw;
