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
  // M: { rows: [{e, env, spk: [{s, t, v}]}], v0, v1, mode: 'both' | 'traces' | 'spikes', raw, note, wait, small, hover }
  //   env: {v0, v1, cols: [{mins, maxs}] | samples: {k0, vals}} -- the voltage read for its own window (it may be an
  //   older window while a newer one is read: it is drawn where its times fall);
  //   spk: the row's detected spikes in the view, with their sample, time and the trace's value at that sample.
  // Returns {dots, groups}: every dot drawn (one per pixel column at most: the extreme of the spikes that fall in it)
  // with its pixel place, so that the frame can name "n spikes" under the pointer and the check can verify them.
  var TL = 58, TR = 12, TT = 8, TB = 24;
  function traces(ctx, w, h, pal, M) {
    clear(ctx, w, h, pal);
    var n = M.rows.length, rh = n ? (h - TT - TB) / n : 0, span = M.v1 - M.v0, pw = w - TL - TR, out = { dots: [], groups: [] };
    var X = function (t) { return TL + (t - M.v0) / span * pw; };
    M.rows.forEach(function (row, i) {
      var y0 = TT + i * rh, ym = y0 + rh / 2, env = row.env, lineOn = M.raw && M.mode !== 'spikes' && !!env, Y = null;
      if (i % 2) { ctx.fillStyle = pal.band; ctx.fillRect(TL, y0, pw, rh); }
      text(ctx, String(row.e), TL - 8, ym, pal.muted, 11, 'right');
      if (lineOn) {                          // the voltage, each row scaled to its own range
        var lo = Infinity, hi = -Infinity, k, vals = env.samples ? env.samples.vals : null;
        if (vals) { for (k = 0; k < vals.length; k++) { if (vals[k] < lo) lo = vals[k]; if (vals[k] > hi) hi = vals[k]; } }
        else for (k = 0; k < env.mins.length; k++) { if (env.mins[k] < lo) lo = env.mins[k]; if (env.maxs[k] > hi) hi = env.maxs[k]; }
        var sc = hi > lo ? (rh * 0.80) / (hi - lo) : 1, mid = (hi + lo) / 2; Y = function (x) { return ym - (x - mid) * sc; };
        ctx.save(); ctx.beginPath(); ctx.rect(TL, y0, pw, rh); ctx.clip(); ctx.strokeStyle = pal.ink; ctx.lineWidth = 1; ctx.beginPath();
        if (vals) { for (k = 0; k < vals.length; k++) { var xs = X((env.samples.k0 + k) / M.fs); if (k) ctx.lineTo(xs, Y(vals[k])); else ctx.moveTo(xs, Y(vals[k])); } }
        else { var cols = env.mins.length, ew = (env.v1 - env.v0) / cols;
          for (k = 0; k < cols; k++) { var xc = X(env.v0 + (k + 0.5) * ew); ctx.moveTo(xc, Y(env.maxs[k])); ctx.lineTo(xc, Y(env.mins[k]) + 0.5); } }
        ctx.stroke(); ctx.restore();
      }
      // the spikes: dots on the trace (raw, "both"), raster ticks (raw, "spikes"), dots on a baseline (spike trains)
      var dotsOn = M.raw ? (M.mode === 'both' && !!Y) : true, ticks = M.raw && (M.mode === 'spikes' || (M.mode === 'both' && !Y));   // no voltage drawn (too long a view, or still read): ticks
      if (ticks) { ctx.strokeStyle = pal.accent; ctx.lineWidth = 1.4; ctx.beginPath();
        row.spk.forEach(function (q) { var x = X(q.t); ctx.moveTo(x, ym - rh * 0.18); ctx.lineTo(x, ym + rh * 0.18); }); ctx.stroke(); }
      if (dotsOn) {
        if (!M.raw) { ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, ym); ctx.lineTo(TL + pw, ym); ctx.stroke(); }
        var byCol = {};                        // one dot per pixel column: the spike of the most extreme value
        row.spk.forEach(function (q) { var x = X(q.t), c = Math.floor(x), g = byCol[c];
          if (!g) byCol[c] = { e: row.e, col: c, n: 1, best: q, members: [q] };
          else { g.n++; g.members.push(q); if (M.raw ? q.v < g.best.v : false) g.best = q; } });
        Object.keys(byCol).map(Number).sort(function (a2, b2) { return a2 - b2; }).forEach(function (c) { var g = byCol[c], q = g.best, x = X(q.t), y = M.raw ? Y(q.v) : ym;
          ctx.beginPath(); ctx.arc(x, y, 3.2, 0, 6.283185307); ctx.fillStyle = pal.accent; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = pal.surface; ctx.stroke();
          var d = { e: row.e, s: q.s, t: q.t, v: q.v, x: x, y: y, n: g.n, row: i }; out.dots.push(d); out.groups.push(d); });
      }
    });
    // the time axis
    var yA = h - TB + 6; ctx.strokeStyle = pal.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(TL, yA); ctx.lineTo(w - TR, yA); ctx.stroke();
    var step = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50].find(function (s2) { return span / s2 <= 8; }) || 100;
    var dig = step < 0.001 ? 4 : step < 0.01 ? 3 : step < 0.1 ? 2 : step < 1 ? 1 : 0;
    for (var t = Math.ceil(M.v0 / step - 1e-9) * step; t <= M.v1 + 1e-9; t += step) { var xt = X(t);
      ctx.beginPath(); ctx.moveTo(xt, yA); ctx.lineTo(xt, yA + 4); ctx.stroke(); text(ctx, t.toFixed(dig), xt, yA + 11, pal.muted, 10, 'center'); }
    text(ctx, 's', w - TR, yA - 8, pal.muted, 10, 'right');
    if (!n && M.note) text(ctx, M.note, w / 2, h / 2, pal.muted, 13, 'center');
    if (M.hover) { var hx = Math.min(w - 70, M.hover.x + 8), hy = Math.max(12, M.hover.y - 14);
      ctx.fillStyle = pal.surface; ctx.fillRect(hx - 4, hy - 9, 8 + 7 * M.hover.text.length, 18); ctx.strokeStyle = pal.line; ctx.strokeRect(hx - 4, hy - 9, 8 + 7 * M.hover.text.length, 18);
      text(ctx, M.hover.text, hx, hy, pal.ink, 11, 'left'); }
    if (M.wait) { if (M.small) { logoSpinner(ctx, w - TR - 16, TT + 16, 11, M.wait.t, pal.accent, M.wait.calm); text(ctx, M.wait.label, w - TR - 32, TT + 16, pal.muted, 11, 'right'); }
      else waiting(ctx, w, h, pal, M.wait); }
    return out;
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
  return { probe: probe, traces: traces, hist: hist, colour: colour, mix: mix, TL: TL, TR: TR, TT: TT, TB: TB };
}
if (typeof module !== 'undefined') module.exports = inspectDraw;
