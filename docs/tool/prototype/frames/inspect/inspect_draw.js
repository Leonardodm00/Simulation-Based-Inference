// The data inspector's drawings on Canvas 2-D (Inspect.dc.html): the probe, the traces and spike trains, the rates'
// histogram, the waiting mark. Pure functions of (ctx, w, h, model); the component decides what to draw and when.
// No "{{" and no closing script tag (inlined). logoSpinner comes from shared/logo_spinner.js, passed in.
function inspectDraw(logoSpinner) {
  function hex(c) { c = c.replace('#', ''); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; }
  function mix(a, b, u) { var A = hex(a), B = hex(b); u = Math.max(0, Math.min(1, u));
    return 'rgb(' + Math.round(A[0] + (B[0] - A[0]) * u) + ',' + Math.round(A[1] + (B[1] - A[1]) * u) + ',' + Math.round(A[2] + (B[2] - A[2]) * u) + ')'; }
  // the colour scale: from the palette's line colour (low) to its accent (high), through their middle
  function colour(pal, u) { return mix(pal.low, pal.accent, u); }
  function clear(ctx, w, h, pal) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, w, h); ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); }
  function text(ctx, s, x, y, col, size, align) { ctx.fillStyle = col; ctx.font = (size || 12) + 'px Inter, system-ui, sans-serif'; ctx.textAlign = align || 'left'; ctx.textBaseline = 'middle'; ctx.fillText(s, x, y); }
  function waiting(ctx, w, h, pal, W) {
    // the waiting mark (shared/logo_spinner.js) with what is computed and the progress; calm when paused or reduced
    ctx.save(); ctx.globalAlpha = 0.86; ctx.fillStyle = pal.surface; ctx.fillRect(0, 0, w, h); ctx.restore();
    var R = Math.min(34, Math.max(16, Math.min(w, h) / 7));
    logoSpinner(ctx, w / 2, h / 2 - 18, R, W.t, pal.accent, W.calm);
    text(ctx, W.label, w / 2, h / 2 + R, pal.ink, 13, 'center');
    if (W.progress) text(ctx, W.progress, w / 2, h / 2 + R + 18, pal.muted, 12, 'center');
    text(ctx, W.note, w / 2, h / 2 + R + 36, pal.muted, 11, 'center');
  }
  // ------------------------------------------------------------------ the probe
  // M: { L (core layout), ids, coords, val {e: number|null}, lo, hi, below, above, hand, sel, focus (sets / ids),
  //      rect [x0, y0, x1, y1] | null, pitchLabel, wait | null }
  function probe(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal);
    var L = M.L, r = L.cell * 0.36;
    M.ids.forEach(function (e) {
      var rc = M.coords[e], cx = L.x0 + (rc[1] + 0.5) * L.cell, cy = L.y0 + (rc[0] + 0.5) * L.cell, x = M.val[e];
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, 6.283185307);
      if (x === null || x === undefined) { ctx.strokeStyle = pal.muted; ctx.lineWidth = 1; ctx.stroke(); }       // no value: an empty ring
      else { ctx.fillStyle = colour(pal, M.hi > M.lo ? (x - M.lo) / (M.hi - M.lo) : 0.5); ctx.fill(); }
      if (M.below[e]) { ctx.save(); ctx.setLineDash([2, 2]); ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(cx, cy, r + 2.5, 0, 6.283185307); ctx.stroke(); ctx.restore(); }   // below: dashed ring
      if (M.above[e]) { ctx.strokeStyle = pal.flag; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(cx, cy - r - 3); ctx.lineTo(cx + r + 2, cy + r + 1); ctx.lineTo(cx - r - 2, cy + r + 1); ctx.closePath(); ctx.stroke(); }  // above: triangle
      if (M.hand[e]) { ctx.strokeStyle = pal.flag; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(cx - r, cy - r); ctx.lineTo(cx + r, cy + r); ctx.moveTo(cx + r, cy - r); ctx.lineTo(cx - r, cy + r); ctx.stroke(); }  // by hand: a cross
      if (M.sel[e]) { ctx.strokeStyle = pal.ink; ctx.lineWidth = 2; ctx.strokeRect(cx - L.cell / 2 + 1, cy - L.cell / 2 + 1, L.cell - 2, L.cell - 2); }          // selected: a square
      if (M.focus === e) { ctx.save(); ctx.setLineDash([1, 2]); ctx.strokeStyle = pal.accent; ctx.lineWidth = 2; ctx.strokeRect(cx - L.cell / 2 - 1, cy - L.cell / 2 - 1, L.cell + 2, L.cell + 2); ctx.restore(); }
    });
    if (M.rect) { ctx.save(); ctx.setLineDash([4, 3]); ctx.strokeStyle = pal.accent; ctx.lineWidth = 1; ctx.strokeRect(M.rect[0], M.rect[1], M.rect[2] - M.rect[0], M.rect[3] - M.rect[1]); ctx.restore(); }
    // the pitch: a bar of one pitch under the grid
    var yb = L.y0 + L.P * L.cell + 12; ctx.strokeStyle = pal.muted; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(L.x0, yb); ctx.lineTo(L.x0 + L.cell, yb); ctx.stroke();
    text(ctx, M.pitchLabel, L.x0 + L.cell + 6, yb, pal.muted, 11, 'left');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
  }
  // ------------------------------------------------------------------ the traces and spike trains
  // M: { rows: [{e, env: {mins, maxs} | null, t: [spike times in view]}], v0, v1, showTrace, showSpikes, note, wait }
  function traces(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal);
    var left = 58, right = 12, top = 8, bottom = 24, n = M.rows.length, rh = n ? (h - top - bottom) / n : 0, span = M.v1 - M.v0;
    var X = function (t) { return left + (t - M.v0) / span * (w - left - right); };
    M.rows.forEach(function (row, i) {
      var y0 = top + i * rh, ym = y0 + rh / 2;
      if (i % 2) { ctx.fillStyle = pal.band; ctx.fillRect(left, y0, w - left - right, rh); }
      text(ctx, String(row.e), left - 8, ym, pal.muted, 11, 'right');
      if (M.showTrace && row.env) {          // min / max per column, each row scaled to its own range
        var a = row.env.mins, b = row.env.maxs, lo = Infinity, hi = -Infinity, k;
        for (k = 0; k < a.length; k++) { if (a[k] < lo) lo = a[k]; if (b[k] > hi) hi = b[k]; }
        var sc = hi > lo ? (rh * 0.84) / (hi - lo) : 1, mid = (hi + lo) / 2, cols = a.length, dx = (w - left - right) / cols;
        ctx.strokeStyle = pal.ink; ctx.lineWidth = 1; ctx.beginPath();
        for (k = 0; k < cols; k++) { var x = left + (k + 0.5) * dx; ctx.moveTo(x, ym - (b[k] - mid) * sc); ctx.lineTo(x, ym - (a[k] - mid) * sc + 0.5); }
        ctx.stroke();
      }
      if (M.showSpikes) { ctx.strokeStyle = pal.accent; ctx.lineWidth = 1.4; ctx.beginPath();
        var hgt = M.showTrace && row.env ? rh * 0.18 : rh * 0.36, yy = M.showTrace && row.env ? y0 + rh * 0.08 : ym - hgt / 2;
        row.t.forEach(function (t) { var x = X(t); ctx.moveTo(x, yy); ctx.lineTo(x, yy + hgt); }); ctx.stroke(); }
    });
    // the time axis
    var yA = h - bottom + 6; ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(left, yA); ctx.lineTo(w - right, yA); ctx.stroke();
    var step = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50].find(function (s) { return span / s <= 8; }) || 100;
    for (var t = Math.ceil(M.v0 / step - 1e-9) * step; t <= M.v1 + 1e-9; t += step) { var xt = X(t);
      ctx.beginPath(); ctx.moveTo(xt, yA); ctx.lineTo(xt, yA + 4); ctx.stroke(); text(ctx, (step < 0.1 ? t.toFixed(2) : step < 1 ? t.toFixed(1) : t.toFixed(0)), xt, yA + 11, pal.muted, 10, 'center'); }
    text(ctx, 's', w - right, yA - 8, pal.muted, 10, 'right');
    if (!n && M.note) text(ctx, M.note, w / 2, h / 2, pal.muted, 13, 'center');
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
  }
  // ------------------------------------------------------------------ the histogram of the rates
  // M: { mfr: [numbers], theta, max (null: off), bins, xmax, unitLabel, wait }
  function hist(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal);
    var left = 8, right = 8, top = 6, bottom = 18, B = M.bins, xm = M.xmax, cnt = [], i;
    for (i = 0; i < B; i++) cnt.push(0);
    M.mfr.forEach(function (x) { var k = Math.min(B - 1, Math.max(0, Math.floor(x / xm * B))); cnt[k]++; });
    var cm = Math.max.apply(null, cnt.concat([1])), bw = (w - left - right) / B, X = function (x) { return left + Math.min(1, x / xm) * (w - left - right); };
    for (i = 0; i < B; i++) { var bh = cnt[i] / cm * (h - top - bottom); ctx.fillStyle = pal.low; ctx.fillRect(left + i * bw + 0.5, h - bottom - bh, bw - 1, bh); }
    ctx.strokeStyle = pal.line; ctx.beginPath(); ctx.moveTo(left, h - bottom); ctx.lineTo(w - right, h - bottom); ctx.stroke();
    text(ctx, '0', left, h - bottom + 9, pal.muted, 10, 'left'); text(ctx, xm.toFixed(1) + ' ' + M.unitLabel, w - right, h - bottom + 9, pal.muted, 10, 'right');
    ctx.strokeStyle = pal.ink; ctx.lineWidth = 1.5; ctx.setLineDash([]); ctx.beginPath(); ctx.moveTo(X(M.theta), top); ctx.lineTo(X(M.theta), h - bottom); ctx.stroke();
    if (M.max !== null && M.max !== undefined) { ctx.save(); ctx.setLineDash([4, 3]); ctx.strokeStyle = pal.flag; ctx.beginPath(); ctx.moveTo(X(M.max), top); ctx.lineTo(X(M.max), h - bottom); ctx.stroke(); ctx.restore(); }
    if (M.wait) waiting(ctx, w, h, pal, M.wait);
  }
  return { probe: probe, traces: traces, hist: hist, colour: colour, mix: mix };
}
if (typeof module !== 'undefined') module.exports = inspectDraw;
