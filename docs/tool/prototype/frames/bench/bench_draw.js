// The workbench's drawing: pure Canvas 2-D functions, one per view, on a shared time axis [t0, t0 + len) seconds.
// Flat and quiet (the viewer's minimal look): hairlines in the palette's line colour, marks in its accent. Every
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
  function raw(ctx, w, h, d, C) {
    var n = d.shown.length, rowH = (h - PAD.t - PAD.b) / Math.max(1, n);
    grid(ctx, w, h, d.t0, d.len, C, false);
    d.shown.forEach(function (ci, r) {
      var mn = d.env[ci].min, mx = d.env[ci].max, y0 = PAD.t + r * rowH + rowH / 2, amp = Math.max(4 * d.thr[ci], 60), sc = (rowH / 2 - 2) / amp;
      label(ctx, 'e ' + d.members[ci], y0, C);
      ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.8; ctx.lineWidth = 1; ctx.beginPath();
      var cols = Math.max(1, Math.floor(w - PAD.l - PAD.r)), per = mn.length / cols;
      for (var c = 0; c < cols; c++) { var a = Math.floor(c * per), b = Math.max(a + 1, Math.floor((c + 1) * per)), lo = Infinity, hi = -Infinity;
        for (var k = a; k < b && k < mn.length; k++) { if (mn[k] < lo) lo = mn[k]; if (mx[k] > hi) hi = mx[k]; }
        if (lo === Infinity) continue; var x = PAD.l + c + 0.5;
        ctx.moveTo(x, y0 - Math.max(-amp, Math.min(amp, hi)) * sc); ctx.lineTo(x, y0 - Math.max(-amp, Math.min(amp, lo)) * sc + 0.5); }
      ctx.stroke(); ctx.globalAlpha = 1;
      ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); var yt = Math.round(y0 + d.thr[ci] * sc) + 0.5;
      ctx.moveTo(PAD.l, yt); ctx.lineTo(w - PAD.r, yt); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = C.accent; d.peaks[ci].forEach(function (s) { var t = s / d.fs; if (t < d.t0 || t >= d.t0 + d.len) return;
        ctx.beginPath(); ctx.arc(xOf(t, d.t0, d.len, w), yt + 5, 2.4, 0, 6.283185307); ctx.fill(); });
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
  var VIEWS = { raw: raw, raster: raster, counts: counts, ifr: ifr, overview: overview };
  function draw(ctx, view, w, h, dpr, d, C, wait, spin) {
    clear(ctx, w * dpr, h * dpr, C); frame(ctx, w, h, dpr, C);
    if (d) VIEWS[view](ctx, w, h, d, C);
    else { ctx.fillStyle = C.muted; ctx.font = '12px ' + SANS; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(wait ? '' : 'nothing to draw', w / 2, h / 2); }
    if (wait) waiting(ctx, w, h, C, wait.t, wait.calm, spin);
  }
  return { draw: draw, xOf: xOf, PAD: PAD };
}
if (typeof module !== 'undefined') module.exports = benchDraw;
