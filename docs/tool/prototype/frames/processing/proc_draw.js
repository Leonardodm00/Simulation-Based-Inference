// The Processing layout's drawing: a copy of frames/bench/bench_draw.js with the overlays of D-232 (V2.2: the spikes
// as a layer that can be switched off, the bursts as shaded intervals on their electrode's row, the windows as before),
// the traces of any stage of the chain, the traces as a map above 64 electrodes in the panel too (R6), and the
// subregions on the probe as coloured dots (D-236 V5.1), and the time navigator of the expanded view (V5.4).
// The workbench's drawing: pure Canvas 2-D functions, one per view, on a shared time axis [t0, t0 + len) seconds.
// Flat and quiet (the viewer's minimal look): hairlines in the palette's line colour, marks in its accent; a map's
// colour is its statistic's ramp (benchCore rampColor, contract C8), never a rainbow; text never takes a ramp colour. Every
// view draws what the frame computed; nothing here computes a value of the chain. No "{{" and no closing script tag.
function procDraw() {
  var SANS = 'Lato, system-ui, sans-serif', MONO = "'JetBrains Mono', ui-monospace, monospace";
  function clear(ctx, w, h, C) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, w, h); }
  function frame(ctx, w, h, dpr, C) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = C.surface; ctx.fillRect(0, 0, w, h); }
  var PAD = { l: 64, r: 12, t: 8, b: 8 };
  function xOf(t, t0, len, w) { return PAD.l + (t - t0) / len * (w - PAD.l - PAD.r); }
  function grid(ctx, w, h, t0, len, C, labels) {
    var step = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60].filter(function (s) { return len / s <= 8; })[0] || 60;
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
    for (var t = Math.ceil(t0 / step) * step; t <= t0 + len + 1e-9; t += step) { var x = Math.round(xOf(t, t0, len, w)) + 0.5;
      var yb = h - (labels ? 16 : PAD.b); ctx.beginPath(); ctx.moveTo(x, yb - 4); ctx.lineTo(x, yb); ctx.stroke();   // T9: a tick at the axis, no grid line
      if (labels) { var last = t + step > t0 + len + 1e-9, lb = String(Math.round(t * 100) / 100) + (last ? ' s' : ''), tw = ctx.measureText(lb).width; ctx.fillText(lb, Math.max(tw / 2 + 1, Math.min(w - tw / 2 - 1, x)), h - 2); } }
  }
  // P3 (D-223): an axis's quantity and unit, once, at its end; the drawing lists its axes in d.axes for the check
  function axisY(ctx, txt, h, top, bottom, C, d) { ctx.save(); ctx.fillStyle = C.muted; var room = bottom - top - 4, fs = 10, L = [txt];
    ctx.font = fs + 'px ' + SANS; if (ctx.measureText(txt).width > room) { var w = txt.split(' '), best = null; for (var k = 1; k < w.length; k++) { var a = w.slice(0, k).join(' '), b = w.slice(k).join(' '), m = Math.max(ctx.measureText(a).width, ctx.measureText(b).width); if (!best || m < best.m) best = { m: m, L: [a, b] }; } if (best) L = best.L;
      while (fs > 8 && Math.max.apply(null, L.map(function (q) { return ctx.measureText(q).width; })) > room) { fs -= 0.5; ctx.font = fs + 'px ' + SANS; } }
    ctx.translate(L.length > 1 ? 6 : 9, (top + bottom) / 2); ctx.rotate(-Math.PI / 2); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; L.forEach(function (q, i) { ctx.fillText(q, 0, i * (fs + 1)); });
    ctx.restore(); if (d) (d.axes = d.axes || []).push({ axis: 'y', label: txt }); }
  // D-238 V8.1: at least three tick labels on a value axis from 0 to mx: the largest step of 1, 2 or 5 times a power of
  // ten that still gives 0, s, 2s (or more) inside [0, mx]; the labels are bare numbers (the quantity and unit are named
  // once, on the axis)
  function ticks3(mx) { var best = null; for (var e = -4; e <= 7; e++) [1, 2, 5].forEach(function (m) { var st = m * Math.pow(10, e); if (Math.floor(mx / st + 1e-9) >= 2 && (!best || st > best)) best = st; });
    var out = []; if (!best) return [0, mx / 2, mx]; for (var t = 0; t <= mx + 1e-9 * Math.max(1, mx); t += best) out.push(Number(t.toPrecision(6))); return out; }
  function num(v) { var a = Math.abs(v); return String(a >= 100 || a === 0 ? Math.round(v * 10) / 10 : Number(v.toPrecision(3))); }
  // a left value axis: its line, a tick and a label at each tick value, the quantity rotated at the far left; recorded in
  // d.axes with its tick labels for the check
  function valueAxisY(ctx, L, top, base, mx, name, C, d, h) { var T = ticks3(mx), Y = function (v) { return base - v / mx * (base - top); };
    ctx.save(); ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L + 0.5, top); ctx.lineTo(L + 0.5, base); ctx.stroke();
    ctx.fillStyle = C.muted; ctx.font = '10px ' + MONO; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    T.forEach(function (v) { var y = Math.round(Y(v)) + 0.5; ctx.beginPath(); ctx.moveTo(L - 3, y); ctx.lineTo(L + 0.5, y); ctx.stroke(); ctx.fillText(num(v), L - 5, Math.max(top + 4, Math.min(base - 1, y))); });
    ctx.restore(); axisY(ctx, name, h, top, base, C, null); (d.axes = d.axes || []).push({ axis: 'y', label: name, ticks: T.map(num) }); return T; }
  // V4 (D-223): the windows as shades over the plot's full height, --accent2 at two alternating low opacities, the
  // number i + 1 at the top edge inside the band when it is at least 22 px wide; the time after the last whole
  // window is not shaded
  function winShades(ctx, w, h, d, C, numbers, top, bottom) { if (!d.win) return; var out = []; d.winDrawn = out;
    d.win.bands.forEach(function (b) { var x0 = Math.max(PAD.l, xOf(b.t0, d.t0, d.len, w)), x1 = Math.min(w - PAD.r, xOf(b.t1, d.t0, d.len, w)); if (x1 <= x0) return;
      ctx.fillStyle = C.accent2 || C.accent; ctx.globalAlpha = b.i % 2 ? 0.11 : 0.22; ctx.fillRect(x0, top, x1 - x0, bottom - top); ctx.globalAlpha = 1;
      var lab = numbers && x1 - x0 >= 22 ? String(b.i + 1) : ''; if (lab) { ctx.fillStyle = C.muted; ctx.font = '10px ' + MONO; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(lab, x0 + 3, top + 1); }
      out.push({ i: b.i, x0: x0, x1: x1, t0: b.t0, t1: b.t1, label: lab }); }); }
  // a centred label kept inside the canvas
  function ctTxt(ctx, t, x, y, w) { var tw = ctx.measureText(t).width; ctx.fillText(t, Math.max(tw / 2 + 1, Math.min(w - tw / 2 - 1, x)), y); }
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
  // R6b (round 4): ONE voltage scale for every row, as SpikeInterface's traces view in line mode (vspacing =
  // max_channel_amp * 1.5): A = the largest |voltage| over the rows shown, in the drawn envelope's buckets of the
  // window; a row's pitch P stands for 1.5 A, so v is drawn v P / (1.5 A) px from its baseline.
  function envAbsMax(env, fs, ta, tl) { var ja = Math.max(0, Math.floor((ta * fs - env.s0) / env.bk)), jb = Math.min(env.min.length, Math.max(ja + 1, Math.floor(((ta + tl) * fs - env.s0) / env.bk))), A = 0;
    for (var j = ja; j < jb; j++) { var a = Math.max(Math.abs(env.min[j]), Math.abs(env.max[j])); if (a > A) A = a; } return A; }
  // the scale bar: the largest 1, 2 or 5 times a power of ten whose length is at most 0.6 P, with its label
  function barValue(sc, P) { var lim = 0.6 * P / sc, best = null; for (var k = -3; k <= 6; k++) [1, 2, 5].forEach(function (m) { var v = m * Math.pow(10, k); if (v <= lim * (1 + 1e-12) && (best === null || v > best)) best = v; }); return best; }
  // D-232: the bar's label under the plot (in the time axis's strip, left of its first tick), never beside a row's label
  function scaleBar(ctx, x, yb, sc, P, C) { var V = barValue(sc, P); if (!V) return null; var L = V * sc, lab = (V >= 1 ? String(Math.round(V)) : String(Number(V.toPrecision(3)))) + ' µV';
    ctx.strokeStyle = C.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x + 0.5, yb); ctx.lineTo(x + 0.5, yb - L); ctx.stroke();
    ctx.fillStyle = C.muted; ctx.font = '10px ' + MONO; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(lab, x - 2, yb + 3); return { V: V, len: L, label: lab }; }
  // D-232 V2.2: a burst [t_start, t_end] of an electrode as a shaded interval on that electrode's row, in --accent3 (the
  // palette's secondary hue that is not the windows' --accent2) at a low opacity, under the row's marks so that it never
  // hides one; over a map row (R6) an overline instead (round 6, S3). Returns the bands drawn (for the check).
  function burstBands(ctx, w, d, ivs, y0, rowH, row, out, over) { if (!ivs || !ivs.length) return;
    ivs.forEach(function (b) { var x0 = Math.max(PAD.l, xOf(b[0], d.t0, d.len, w)), x1 = Math.min(w - PAD.r, xOf(b[1], d.t0, d.len, w)); if (x1 < x0 || b[1] < d.t0 || b[0] >= d.t0 + d.len) return;
      var wd = Math.max(1.5, x1 - x0);
      if (over) { ctx.save(); ctx.globalAlpha = 0.7; ctx.strokeStyle = d.C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0, Math.round(y0 - rowH / 2) + 0.5); ctx.lineTo(x0 + wd, Math.round(y0 - rowH / 2) + 0.5); ctx.stroke(); ctx.restore(); }
      else { ctx.save(); ctx.globalAlpha = 0.3; ctx.fillStyle = d.C.accent3 || d.C.accent; ctx.fillRect(x0, y0 - rowH * 0.45, wd, rowH * 0.9); ctx.restore(); }
      if (out) out.push({ row: row, t0: b[0], t1: b[1], x0: x0, x1: x0 + wd, over: !!over }); }); }
  // the raw voltage of up to three electrodes on the shared window: the trace, the threshold line -thr, the spikes as dots
  function raw(ctx, w, h, d, C) {
    var TOP = 16, BOT = 18 + (d.mode === 'map' ? 14 : 0), n = d.shown.length, rowH = (h - TOP - BOT) / Math.max(1, n), X = function (t) { return xOf(t, d.t0, d.len, w); };
    d.C = C; d.bandList = []; d.axes = [{ axis: 'x', label: 's' }]; winShades(ctx, w, h, d, C, true, TOP - 2, h - BOT);
    if (d.mode === 'map') { rawMap(ctx, w, h, d, C, TOP, BOT, rowH); return; }
    grid(ctx, w, h, d.t0, d.len, C, true); d.dotList = [];
    ctx.fillStyle = C.muted; ctx.font = '10px ' + SANS; ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.fillText('electrode', PAD.l - 8, 1); d.axes.push({ axis: 'y', label: 'electrode' });
    var A = 0; d.shown.forEach(function (ci) { A = Math.max(A, envAbsMax(d.env[ci], d.fs, d.t0, d.len)); }); if (!(A > 0)) A = 1;
    var SC = rowH / (1.5 * A); d.top = TOP; d.scale = { A: A, P: rowH, sc: SC, rows: [] };
    d.shown.forEach(function (ci, r) {
      var y0 = TOP + r * rowH + rowH / 2, amp = A, sc = SC; d.scale.rows.push({ ci: ci, sc: sc, own: envAbsMax(d.env[ci], d.fs, d.t0, d.len), y0: y0 });
      if (r % Math.max(1, Math.ceil(12 / Math.max(rowH, 0.01))) === 0) label(ctx, String(d.members[ci]), y0, C);   // T9: the id alone; the axis is named "electrode"
      if (d.bursts) burstBands(ctx, w, d, d.bursts[ci], y0, rowH, ci, d.bandList, false);
      trace(ctx, d.env[ci], d.fs, d.t0, d.len, PAD.l, w - PAD.r, y0, sc, amp, C);
      if (d.showThr !== false && d.thr) { ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); var yt = Math.round(y0 + d.thr[ci] * sc) + 0.5;   // V2: "Show threshold"
        ctx.moveTo(PAD.l, yt); ctx.lineTo(w - PAD.r, yt); ctx.stroke(); ctx.setLineDash([]); d.thrDrawn = (d.thrDrawn || 0) + 1; }
      if (d.peaks) dots(ctx, d.peaks[ci], d.peakV[ci], d.fs, d.t0, d.len, X, y0, sc, amp, C, d.dotList, ci);   // D-232 V2.2: the spikes only once detected, and while their layer is on
    });
    if (n) d.scale.bar = scaleBar(ctx, 6, h - BOT, SC, rowH, C);
  }
  // R6 in the panel (D-232: the panel shows the selection, up to every electrode): more than 64 rows are a map, each pixel
  // column of a row coloured by its mid-range (R6a) by C8 on the diverging ramp between -c and +c; no dots; the bursts
  // as overlines (S3); the scale under the map.
  function rawMap(ctx, w, h, d, C, TOP, BOT, rowH) {
    var cols = Math.max(1, Math.floor(w - PAD.r - PAD.l)); d.mapRows = [];
    ctx.fillStyle = C.muted; ctx.font = '10px ' + SANS; ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.fillText('electrode', PAD.l - 8, 1); d.axes.push({ axis: 'y', label: 'electrode' });
    grid(ctx, w, h - 14, d.t0, d.len, C, true);
    var step = Math.max(1, Math.ceil(12 / Math.max(rowH, 0.01)));
    d.shown.forEach(function (ci, r) { var y = TOP + r * rowH, y0 = y + rowH / 2; if (r % step === 0) label(ctx, String(d.members[ci]), y0, C);
      var u = d.mid(d.env[ci], d.fs, d.t0, d.len, cols), prev = null, x0 = 0, cl = [];
      for (var c = 0; c <= cols; c++) { var col = c < cols && !isNaN(u[c]) ? d.rc(d.div, u[c], -d.c, d.c) : null; if (c < cols) cl.push(col);
        if (col !== prev || c === cols) { if (prev) { ctx.fillStyle = prev; ctx.fillRect(PAD.l + x0, y + (rowH > 3 ? 0.5 : 0), c - x0, Math.max(0.6, rowH - (rowH > 3 ? 1 : 0))); } prev = col; x0 = c; } }
      d.mapRows.push({ e: d.members[ci], u: u, col: cl });
      if (d.bursts) burstBands(ctx, w, d, d.bursts[ci], y0, rowH, ci, d.bandList, true); });
    // the scale (R6): the ramp between -c and +c uV, its caption saying what a cell is (R6a)
    var sy = h - 12, sx = PAD.l, sw = Math.min(140, w - PAD.l - PAD.r - 200); ctx.font = '10px ' + MONO; ctx.fillStyle = C.muted; ctx.textBaseline = 'middle'; ctx.textAlign = 'right';
    var lo = '\u2212' + d.c3 + ' \u00b5V', hi = '+' + d.c3 + ' \u00b5V'; ctx.fillText(lo, sx + ctx.measureText(lo).width, sy); var rx = sx + ctx.measureText(lo).width + 6;
    for (var k = 0; k < 7; k++) { ctx.fillStyle = d.div[k]; ctx.fillRect(rx + k * sw / 7, sy - 4, sw / 7 + 0.5, 8); }
    ctx.fillStyle = C.muted; ctx.textAlign = 'left'; ctx.fillText(hi, rx + sw + 6, sy); ctx.font = '10px ' + SANS; ctx.fillText(d.mapCaption, rx + sw + 12 + ctx.measureText(hi).width, sy);
    d.mapScale = { lo: lo, hi: hi, caption: d.mapCaption };
  }
  // the spike raster of the region's electrodes in the span: V3 (D-223) a spike is a dot, the analysis frame's rule
  // (an_draw.js: a square of side clamp(0.42 row height, 0.8, 2) px, centred on the row), never a bar
  function raster(ctx, w, h, d, C) {
    var TOP = 16, BOT = 18, n = d.members.length, rowH = (h - TOP - BOT) / Math.max(1, n), r = Math.max(0.8, Math.min(2, rowH * 0.42));
    d.axes = [{ axis: 'x', label: 's' }, { axis: 'y', label: 'electrode' }]; winShades(ctx, w, h, d, C, true, TOP - 2, h - BOT);
    grid(ctx, w, h, d.t0, d.len, C, true);
    ctx.fillStyle = C.muted; ctx.font = '10px ' + SANS; ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.fillText('electrode', PAD.l - 8, 1);
    d.dotSide = r; d.nDots = 0; var step = Math.max(1, Math.ceil(12 / Math.max(rowH, 0.01)));
    d.C = C; d.bandList = [];
    d.members.forEach(function (e, k) { var y = TOP + k * rowH + rowH / 2;
      if (k % step === 0) label(ctx, String(e), y, C);
      if (d.bursts) burstBands(ctx, w, d, d.bursts[k], y, rowH, k, d.bandList, false);
      if (d.hideSpikes) return;
      ctx.fillStyle = C.ink; d.trains[k].forEach(function (q) { var t = q / d.fs; if (t < d.t0 || t >= d.t0 + d.len) return; var x = xOf(t, d.t0, d.len, w); ctx.fillRect(x - r / 2, y - r / 2, r, r); d.nDots++; }); });
  }
  // bars of the counts per bin, or a line once the bins are thinner than a pixel
  function bars(ctx, w, h, d, C, vals, line, labels) {
    var mx = 0; for (var k = 0; k < vals.length; k++) if (vals[k] > mx) mx = vals[k]; if (mx <= 0) mx = 1;
    var base = h - (labels ? 18 : PAD.b), top = PAD.t + 4 + (d.yName ? 12 : 0), sc = (base - top) / mx; d.top = top;
    winShades(ctx, w, h, d, C, false, top, base);   // V4: the same bands on the trace, without numbers
    grid(ctx, w, h, d.t0, d.len, C, labels); d.axes = [{ axis: 'x', label: 's' }];
    if (d.yName) { ctx.fillStyle = C.muted; ctx.font = '10px ' + SANS; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText(d.yName, 4, 2); d.axes.push({ axis: 'y', label: d.yName }); }   // T9: horizontal, at the top of the axis
    label(ctx, String(Math.round(mx * 1000) / 1000), top, C); label(ctx, String(Math.round(mx * 500) / 1000), (top + base) / 2, C); label(ctx, '0', base, C);   // V8.1: three tick labels
    if (d.yName) d.axes[d.axes.length - 1].ticks = ['0', String(Math.round(mx * 500) / 1000), String(Math.round(mx * 1000) / 1000)];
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
  function counts(ctx, w, h, d, C) { d.yName = 'spikes per bin'; bars(ctx, w, h, d, C, d.C, false, true); }
  // the smoothed trace with the windows' boundaries j W bins
  function ifr(ctx, w, h, d, C) {
    d.yName = 'spikes per bin per electrode'; bars(ctx, w, h, d, C, d.x, true, true);
    ctx.strokeStyle = C.flag; ctx.lineWidth = 1.5; ctx.fillStyle = C.flag; ctx.font = '11px ' + SANS; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    d.bounds.forEach(function (b) { if (b.t < d.t0 || b.t > d.t0 + d.len) return;   // D-236: a boundary outside the time shown is not drawn (the navigator can narrow it)
      var x = Math.round(xOf(b.t, d.t0, d.len, w)) + 0.5; ctx.beginPath(); ctx.moveTo(x, d.top); ctx.lineTo(x, h - 18); ctx.stroke();
      var tw = ctx.measureText(b.label).width; ctx.fillText(b.label, x + 4 + tw > w - 2 ? x - 4 - tw : x + 4, d.top); });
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
    for (var t = Math.ceil(d.ta / step) * step; t <= d.ta + d.tl + 1e-9; t += step) { var gx = Math.round(X(t)) + 0.5; ctx.beginPath(); ctx.moveTo(gx, h - 18); ctx.lineTo(gx, h - 14); ctx.stroke(); ctTxt(ctx, (Math.round(t * 1000) / 1000) + (t + step > d.ta + d.tl + 1e-9 ? ' s' : ''), gx, h - 1, w); }
    d.axes = [{ axis: 'x', label: 's' }, { axis: 'y', label: 'electrode' }];
    var A = 0; if (d.kind === 'raw') d.rows.forEach(function (row, k) { var y = (d.first + k) * d.rowH - d.top; if (y + d.rowH < 0 || y > h - 14 || row.pending || !row.env) return; A = Math.max(A, envAbsMax(row.env, d.fs, d.ta, d.tl)); });
    if (!(A > 0)) A = 1; var SC = d.rowH / (1.5 * A); d.scale = d.kind === 'raw' && d.mode !== 'map' ? { A: A, P: d.rowH, sc: SC, rows: [] } : null; d.mapRows = [];
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, w, h - 15); ctx.clip();   // the rows stop above the time axis
    d.rows.forEach(function (row, k) {
      var y = (d.first + k) * d.rowH - d.top, y0 = y + d.rowH / 2; if (y + d.rowH < 0 || y > h - 14) return; drawn++;
      if (d.hover === row.e) { ctx.fillStyle = C.line; ctx.fillRect(0, y, w, d.rowH); }
      ctx.fillStyle = C.muted; ctx.font = '11px ' + MONO; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; if (y0 < h - 22) ctx.fillText(row.label, PL - 8, y0);
      ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(PL, Math.round(y + d.rowH) + 0.5); ctx.lineTo(w - PAD.r, Math.round(y + d.rowH) + 0.5); ctx.stroke();
      if (row.pending) { ctx.fillStyle = C.muted; ctx.textAlign = 'left'; ctx.fillText('computing', PL + 6, y0); return; }
      if (d.kind === 'raw' && d.mode === 'map') {   // R6, R6a: a map row, the colour of each pixel column its mid-range by C8 on the diverging ramp
        var cols = Math.max(1, Math.floor(w - PAD.r - PL)), u = d.mid(row.env, d.fs, d.ta, d.tl, cols), cl = [], prev = null, x0 = 0;
        for (var c = 0; c <= cols; c++) { var col = c < cols && !isNaN(u[c]) ? d.rc(d.div, u[c], -d.c, d.c) : null; if (c < cols) cl.push(col);
          if (col !== prev || c === cols) { if (prev) { ctx.fillStyle = prev; ctx.fillRect(PL + x0, y + 1, c - x0, d.rowH - 2); } prev = col; x0 = c; } }
        d.mapRows.push({ e: row.e, u: u, col: cl });
      } else if (d.kind === 'raw') {
        var amp = A, sc = SC; d.scale.rows.push({ e: row.e, sc: sc, own: envAbsMax(row.env, d.fs, d.ta, d.tl) });
        trace(ctx, row.env, d.fs, d.ta, d.tl, PL, w - PAD.r, y0, sc, amp, C);
        if (row.thr !== null && row.thr !== undefined) { var yt = Math.round(y0 + row.thr * sc) + 0.5; ctx.strokeStyle = C.flag; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(PL, yt); ctx.lineTo(w - PAD.r, yt); ctx.stroke(); ctx.setLineDash([]); }
        dots(ctx, row.trains, row.peakV, d.fs, d.ta, d.tl, X, y0, sc, amp, C, d.dotList, row.e);
      } else { ctx.strokeStyle = C.accent; ctx.beginPath(); row.trains.forEach(function (q) { var tq = q / d.fs; if (tq < d.ta || tq >= d.ta + d.tl) return; var x = Math.round(X(tq)) + 0.5; ctx.moveTo(x, y + 2); ctx.lineTo(x, y + d.rowH - 2); }); ctx.stroke(); }
    });
    ctx.restore();
    ctx.fillStyle = C.muted; ctx.font = '10px ' + SANS; ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillText('electrode', 4, 2);   // P3
    if (d.scale && drawn) { d.scale.bar = scaleBar(ctx, 6, h - 16, SC, d.rowH, C); }
    d.drawn = drawn; return drawn;
  }
  // The probe: the drawn patch of the grid at its pitch, used only to choose electrodes. Marks as in the data
  // inspector's, as the probe window's: each electrode's status outline (G9), the chosen ones' ring, its subregion's dot (V5.1),
  // the keyboard's focus a ring.
  function probe(ctx, w, h, d, C) {
    var g = d.geo; ctx.font = '10px ' + MONO; d.marks = [];
    d.cells.forEach(function (q) { var x = g.x0 + q.c * g.cs, y = g.y0 + q.r * g.cs;
      outline(ctx, x, y, g.cs, q.status || (q.hand ? 'hand' : q.below ? 'below' : q.above ? 'above' : 'ok'), C); if (q.chosen) selRing(ctx, x, y, g.cs, C);
      regMark(ctx, q, x, y, g.cs, d, C);
      if (q.focus) { ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.strokeRect(x + 3.5, y + 3.5, g.cs - 7, g.cs - 7); } });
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
    for (var t = Math.ceil(d.ta / step) * step; t <= d.ta + d.tl + 1e-9; t += step) { var gx = Math.round(X(t)) + 0.5; ctx.beginPath(); ctx.moveTo(gx, top); ctx.lineTo(gx, base); ctx.stroke(); ctTxt(ctx, (Math.round(t * 1000) / 1000) + ' s', gx, h - 2, w); }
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
  function mapGeo(w, h, P) { var cs = Math.max(4, Math.floor(Math.min((w - 4) / P, (h - 4) / P))); return { P: P, cs: cs, x0: Math.floor((w - cs * P) / 2), y0: Math.floor((h - cs * P) / 2) }; }
  function probeGeo(w, h, P) { return mapGeo(w, h, P); }
  var RAMP = function (C, fam) { return C[fam] || C.seq1; };
  // G9: an electrode's OUTLINE says its status, in colour and in style: analysed --ok solid; excluded by hand --flag
  // solid with a diagonal stroke through the cell; below the rate threshold --muted dashed; above the upper one
  // --accent3 dotted. The selected electrodes carry a second, thicker ring in --ink.
  function outline(ctx, x, y, cs, status, C) {
    var col = { ok: C.ok, hand: C.flag, below: C.muted, above: C.accent3 }[status] || C.line, dash = { below: [3, 2], above: [1, 2] }[status] || [];
    ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = 1.2; ctx.setLineDash(dash); ctx.strokeRect(x + 1.5, y + 1.5, cs - 3, cs - 3);
    if (status === 'hand') { ctx.setLineDash([]); ctx.beginPath(); ctx.moveTo(x + 2, y + cs - 2); ctx.lineTo(x + cs - 2, y + 2); ctx.stroke(); }
    ctx.restore(); }
  function selRing(ctx, x, y, cs, C) { ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5; ctx.strokeRect(x - 0.5, y - 0.5, cs + 1, cs + 1); ctx.restore(); }
  // The map: per electrode, an analysed electrode's cell takes its value's colour and a removed one is empty; or
  // interpolated, the colour field (bilinear V*, smoothed or not) drawn with the opacity field (bilinear M) over the
  // ground. Every electrode keeps its status outline.
  function map(ctx, w, h, d, C) {
    var M = d.M, g = mapGeo(w, h, M.P), ramp = RAMP(C, M.stat.fam), col = function (v) { return d.rc(ramp, v, M.lo, M.hi); };
    d.geo = g; d.drawnCells = 0; d.drawnPx = 0; ctx.fillStyle = C.ground; ctx.fillRect(g.x0, g.y0, g.cs * M.P, g.cs * M.P);
    if (d.mode === 'interp' && d.img) { var I = d.img.color, A = d.img.alpha, N = I.length, px = g.cs * (M.P - 1) / (N - 1), ox = g.x0 + g.cs / 2, oy = g.y0 + g.cs / 2;
      for (var i = 0; i < N; i++) for (var j = 0; j < N; j++) { var a = A[i][j]; if (!(a > 0)) continue; ctx.globalAlpha = Math.min(1, a); ctx.fillStyle = col(I[i][j]); ctx.fillRect(ox + (j - 0.5) * px, oy + (i - 0.5) * px, px + 0.6, px + 0.6); d.drawnPx++; }
      ctx.globalAlpha = 1; }
    M.cells.forEach(function (q) { var x = g.x0 + q.c * g.cs, y = g.y0 + q.r * g.cs;
      if (d.mode !== 'interp' && q.v !== null) { ctx.fillStyle = col(q.v); ctx.fillRect(x + 2, y + 2, g.cs - 4, g.cs - 4); d.drawnCells++; }
      outline(ctx, x, y, g.cs, q.status, C); });
    if (d.hover) { var hq = M.cells.filter(function (q) { return q.e === d.hover.e; })[0]; if (hq) selRing(ctx, g.x0 + hq.c * g.cs, g.y0 + hq.r * g.cs, g.cs, C); }
  }
  // The whole well: the histogram of the statistic over the electrodes counted (numpy's Sturges bins); with
  // smoothing, the kernel density at the histogram's scale (f(x) n w) over lighter bars.
  function well(ctx, w, h, d, C) {
    var Hh = d.hist, L = 50, Rr = w - 16, base = h - 30, top = 22; ctx.font = '11px ' + MONO; d.axes = [];
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L, base + 0.5); ctx.lineTo(Rr, base + 0.5); ctx.stroke();
    ctx.fillStyle = C.muted; ctx.textBaseline = 'top'; ctx.textAlign = 'left'; ctx.fillText(d.lab.n, L, 4);
    if (!Hh) return; var mx = Math.max.apply(null, Hh.counts); if (d.kde) mx = Math.max(mx, Math.max.apply(null, d.kde.f) * d.kde.scale); if (mx <= 0) mx = 1;
    // V8.1 (D-238): the y axis, the count of electrodes per bin (the density, when smoothed, at the same scale: f(x) n w),
    // with at least three tick labels; the x axis, the statistic in its unit, with three ticks (its two ends and the middle)
    valueAxisY(ctx, L, top, base, mx, 'electrodes per bin', C, d, h);
    var X = function (x) { return L + (x - Hh.lo) / (Hh.hi - Hh.lo) * (Rr - L); }, Y = function (c) { return base - c / mx * (base - top); };
    ctx.font = '11px ' + MONO; ctx.fillStyle = C.muted; ctx.strokeStyle = C.line; ctx.textBaseline = 'bottom';
    [[Hh.lo, d.lab.lo, 'left'], [(Hh.lo + Hh.hi) / 2, d.lab.mid, 'center'], [Hh.hi, d.lab.hi, 'right']].forEach(function (q) { var x = Math.round(X(q[0])) + 0.5; ctx.beginPath(); ctx.moveTo(x, base); ctx.lineTo(x, base + 4); ctx.stroke(); ctx.textAlign = q[2]; ctx.fillText(q[1], x, h - 13); });
    ctx.font = '10px ' + SANS; ctx.textAlign = 'center'; ctx.fillText(d.lab.q, (L + Rr) / 2, h - 1);
    d.axes.push({ axis: 'x', label: d.lab.q, ticks: [d.lab.lo, d.lab.mid, d.lab.hi] });
    ctx.fillStyle = C.accent; ctx.globalAlpha = d.kde ? 0.3 : 0.75;
    Hh.counts.forEach(function (c, k) { if (!c) return; var x0 = X(Hh.edges[k]), x1 = X(Hh.edges[k + 1]); ctx.fillRect(x0 + 1, Y(c), Math.max(1, x1 - x0 - 2), base - Y(c)); }); ctx.globalAlpha = 1;
    if (d.kde) { ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.beginPath(); d.kde.t.forEach(function (t, k) { var y = Y(d.kde.f[k] * d.kde.scale); if (k) ctx.lineTo(X(t), y); else ctx.moveTo(X(t), y); }); ctx.stroke(); }
    var sm = d.M.summary; if (sm.n) { ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; [sm.q1, sm.med, sm.q3].forEach(function (v, k) { var x = Math.round(X(v)) + 0.5; ctx.beginPath(); ctx.moveTo(x, base - (k === 1 ? 8 : 4)); ctx.lineTo(x, base); ctx.stroke(); }); }
  }
  // The box plots: one row per statistic, each with its own scale (its two ends written in its unit), the box from
  // Q1 to Q3, the median, the whiskers, the values beyond as points.
  // R3 (round 3): each statistic's name, with its unit, stands whole on its own line(s) above its plot; the plot's two
  // ends written left and right of it. Rows share the height; a row is never shorter than its name and its plot need.
  function wrapAll(ctx, t, wmax) { var w = String(t).split(' '), out = [], a = ''; w.forEach(function (x) { var b = a ? a + ' ' + x : x; if (!a || ctx.measureText(b).width <= wmax) a = b; else { out.push(a); a = x; } }); if (a) out.push(a); return out; }
  // A statistic's block: its name with its unit on its own line(s) (R3), the ends of its ONE axis written beside the
  // name (or on a line of their own when they do not fit), then one row per recording compared (V6d), each P px tall
  // (22, less down to 13 when the panel is short).
  function statsGeo(w, h, n, lines, k, endsLine) { var LH = 13, y0 = 4, Ls = lines || [], kk = k || 1, E = endsLine || [], text = 0, i;
    for (i = 0; i < n; i++) text += (Ls[i] || 1) * LH + (E[i] ? 12 : 0) + 6;
    var P = Math.max(22, Math.min(30, (h - 8 - text) / Math.max(1, n * kk))), ys = [], hs = [], y = y0, extra;   // S1: a box lane (12 px at least) and a dot strip
    var need = []; for (i = 0; i < n; i++) need.push((Ls[i] || 1) * LH + (E[i] ? 12 : 0) + 6 + kk * P);
    extra = Math.max(0, (h - 8 - need.reduce(function (t, x) { return t + x; }, 0)) / Math.max(1, n));
    for (i = 0; i < n; i++) { ys.push(y); hs.push(need[i] + extra); y += need[i] + extra; }
    return { y0: y0, ys: ys, hs: hs, n: n, LH: LH, P: P, k: kk, E: E, rh: hs[0] || 35, RX: w - 8 }; }
  // V6a: an electrode's offset across its row, a fixed function of its id that carries no meaning: the fractional part
  // of e times the golden ratio, mapped to -0.35 .. +0.35 of the row's band
  function jitter(e) { var f = (e * 0.6180339887498949) % 1; return (f - 0.5) * 0.7; }
  function stats(ctx, w, h, d, C) {
    var nb = d.boxes.length, k = Math.max(1, d.boxes[0] ? d.boxes[0].rows.length : 1);
    ctx.font = '11px ' + SANS; var names = d.boxes.map(function (b) { return b.name + (b.unit ? ' [' + b.unit + ']' : ''); });
    // the two ends of a statistic's axis, beside its name's last line, as bare numbers (the unit is in the name), else not written
    // (they are in the hover)
    ctx.font = '11px ' + SANS; var lines = names.map(function (t) { return wrapAll(ctx, t, w - 12); });
    // T3: the axis's two ends are never dropped: beside the name's last line when they fit, else on a line of their own
    // V8.1 (D-238): each statistic's value axis is a line under its rows with three tick labels (its two ends and the
    // middle, bare numbers: the quantity and its unit are the block's name above), 12 px reserved for it
    var bare = function (t) { return String(t).split(/[ \u00a0]/)[0]; }, endsOwn = d.boxes.map(function (b) { return b.lo !== ''; }), ends = d.boxes.map(function (b) { return b.lo === '' ? '' : bare(b.lo) + ' – ' + bare(b.hi); });
    // the full drawing may be taller than the canvas (its scroller): laid out at its full height, drawn at the offset
    // d.stTop, a line drawn only when it lies whole inside the canvas
    d.ends = ends; d.endsOwn = endsOwn;
    var g0 = statsGeo(w, h, nb, lines.map(function (L) { return L.length; }), k, endsOwn), full = g0.ys.length ? g0.ys[g0.n - 1] + g0.hs[g0.n - 1] + 4 : h, off = Math.max(0, Math.min(d.stTop || 0, full - h));
    var g = full > h + 0.5 ? statsGeo(w, full, nb, lines.map(function (L) { return L.length; }), k, endsOwn) : g0; d.geo = g; g.off = off; d.axes = []; d.off = off; d.full = Math.max(full, h);
    var inV = function (yy, hh) { return yy - off - hh / 2 >= 0 && yy - off + hh / 2 <= h; };
    ctx.save(); ctx.translate(0, -off);
    ctx.font = '10px ' + MONO; var nW = ctx.measureText('n 9999').width + 6;
    ctx.font = '10.5px ' + SANS; var Lw = d.compare ? Math.max.apply(null, d.boxes[0].rows.map(function (r) { return ctx.measureText(r.label).width; })) + 10 : 0;
    d.drawn = [];
    d.boxes.forEach(function (b, i) { var y = g.ys[i], L = lines[i], x0 = 6 + Lw, x1 = w - 8 - nW;
      ctx.font = '11px ' + SANS; ctx.textBaseline = 'middle'; ctx.fillStyle = C.ink; ctx.textAlign = 'left'; L.forEach(function (t, q) { if (inV(y + 9 + q * g.LH, 12)) ctx.fillText(t, 6, y + 9 + q * g.LH); });
      d.axes.push({ axis: 'x', label: names[i] });
      if (i) { ctx.strokeStyle = C.hair || C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(4, Math.round(y) + 0.5); ctx.lineTo(w - 4, Math.round(y) + 0.5); ctx.stroke(); }
      var yr = y + L.length * g.LH + 4;
      var narrow = false; if (b.vlo !== null) { var hi0 = b.vhi === b.vlo ? b.vlo + 1 : b.vhi, xa = function (v) { return x0 + (v - b.vlo) / (hi0 - b.vlo) * (x1 - x0); }, ya = yr + g.k * g.P + 1, tk = [[b.vlo, bare(b.lo), 'left'], [(b.vlo + hi0) / 2, bare(b.mid), 'center'], [hi0, bare(b.vhi === b.vlo ? '' : b.hi), 'right']];
        if (inV(ya + 6, 12)) { ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x0, Math.round(ya) + 0.5); ctx.lineTo(x1, Math.round(ya) + 0.5); ctx.stroke(); ctx.font = '10px ' + MONO; ctx.fillStyle = C.muted; ctx.textBaseline = 'top';
          // the middle label only where it clears the two ends by 8 px (a narrow panel keeps its tick mark and the ends)
          var wl = ctx.measureText(tk[0][1]).width, wm = ctx.measureText(tk[1][1]).width, wr = ctx.measureText(tk[2][1]).width, xm = xa(tk[1][0]);
          narrow = xm - wm / 2 < x0 + wl + 8 || xm + wm / 2 > x1 - wr - 8;
          tk.forEach(function (q, j) { var xx = Math.round(xa(q[0])) + 0.5; ctx.beginPath(); ctx.moveTo(xx, ya); ctx.lineTo(xx, ya + 3); ctx.stroke(); if (j === 1 && narrow) return; ctx.textAlign = q[2]; ctx.fillText(q[1], xx, ya + 2); }); }
        d.axes[d.axes.length - 1].ticks = tk.filter(function (q, j) { return !(j === 1 && narrow); }).map(function (q) { return q[1]; }).filter(function (t) { return t !== ''; }); d.axes[d.axes.length - 1].narrow = narrow; }
      var lo = b.vlo, hi = b.vhi; if (lo === null) { ctx.fillStyle = C.muted; ctx.textAlign = 'left'; if (inV(yr + g.P / 2, 12)) ctx.fillText('—', x0, yr + g.P / 2); return; } if (hi === lo) hi = lo + 1;
      var X = function (v) { return x0 + (v - lo) / (hi - lo) * (x1 - x0); };
      // S1 (round 6): each recording's row in two lanes: the box above (its whiskers and median), the dots in a strip
      // below it, never one over the other; a dot's offset (jitter, a fixed function of its id) stays inside the strip
      b.rows.forEach(function (r, q) { var top = yr + q * g.P, laneB = Math.max(12, Math.round(g.P * 0.55)), strip = g.P - laneB, ym = top + laneB / 2, bh = Math.min(10, laneB - 2), sc = top + laneB + strip / 2, band = strip - 2 * 1.2 - 1;
        var vis = inV(ym, 12); if (d.compare && vis) { ctx.font = '10.5px ' + SANS; ctx.fillStyle = C.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(r.label, 6, ym); }
        ctx.font = '10px ' + MONO; ctx.fillStyle = C.muted; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; if (vis) ctx.fillText('n ' + r.n, w - 8, ym);
        var rec = { stat: i, row: q, label: r.label, n: r.n, y: ym, dots: [] };
        if (!r.box) { d.drawn.push(rec); return; }
        var B = r.box; ctx.fillStyle = C.muted; ctx.globalAlpha = 0.5;   // V6a, S1: every electrode a dot, radius 1.2, in the strip under the box
        r.pts.forEach(function (p) { if (d.points === 'beyond' && p.v >= B.whislo && p.v <= B.whishi) return; var x = X(p.v), yy = sc + jitter(p.e) / 0.7 * band; ctx.beginPath(); ctx.arc(x, yy, 1.2, 0, 6.283185307); ctx.fill(); rec.dots.push({ e: p.e, v: p.v, x: x, y: yy, r: 1.2 }); });
        rec.boxTop = ym - bh / 2; rec.boxBot = ym + bh / 2; rec.stripTop = top + laneB; rec.stripBot = top + g.P;
        ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(B.whislo), ym); ctx.lineTo(X(B.q1), ym); ctx.moveTo(X(B.q3), ym); ctx.lineTo(X(B.whishi), ym);
        ctx.moveTo(X(B.whislo), ym - bh / 3); ctx.lineTo(X(B.whislo), ym + bh / 3); ctx.moveTo(X(B.whishi), ym - bh / 3); ctx.lineTo(X(B.whishi), ym + bh / 3); ctx.stroke();
        ctx.strokeRect(Math.round(X(B.q1)) + 0.5, Math.round(ym - bh / 2) + 0.5, Math.max(1, Math.round(X(B.q3) - X(B.q1))), Math.round(bh));
        ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(X(B.med), ym - bh / 2); ctx.lineTo(X(B.med), ym + bh / 2); ctx.stroke();
        rec.x0 = x0; rec.x1 = x1; rec.X = { lo: lo, hi: hi }; d.drawn.push(rec); }); });
    if (d.hover && d.boxes[d.hover.i]) { ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.strokeRect(2.5, Math.round(g.ys[d.hover.i]) + 0.5, w - 5, Math.round(g.hs[d.hover.i]) - 1); }
    ctx.restore();
    // T3: a 12 px fade at the lower edge while more rows lie below (the caption stays at the panel's foot)
    d.more = d.full > h + 0.5 && off < d.full - h - 0.5; if (d.more) { var gr = ctx.createLinearGradient ? ctx.createLinearGradient(0, h - 12, 0, h) : null; if (gr) { gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, C.surface); ctx.fillStyle = gr; } else ctx.fillStyle = C.surface; ctx.fillRect(0, h - 12, w, 12); }
  }
  // a name on two lines: as many words as fit on the first, the rest (cut with an ellipsis) on the second
  function wrap2(ctx, t, wmax) { var w = String(t).split(' '), a = w[0], i = 1; while (i < w.length && ctx.measureText(a + ' ' + w[i]).width <= wmax) { a += ' ' + w[i]; i++; } return [fit(ctx, a, wmax), w.slice(i).join(' ')]; }
  function fit(ctx, t, wmax) { if (ctx.measureText(t).width <= wmax) return t; while (t.length > 1 && ctx.measureText(t + '…').width > wmax) t = t.slice(0, -1); return t + '…'; }
  // D-236 V5.1: an electrode's subregion is a small filled dot in the subregion's colour (d.regCols[j], the frame's one
  // table, region_colors.json); an electrode in no subregion keeps the plain neutral dot. No shapes. The marks drawn
  // are kept in d.marks for the check.
  // While a row of the regions panel is hovered or focused (d.hiReg), that subregion's dots are ringed in ink and every
  // other dot is dimmed, so that the list and the drawing read together.
  function regMark(ctx, q, x, y, cs, d, C) { var j = q.reg === undefined || q.reg === null ? -1 : q.reg, col = j < 0 ? C.muted : d.regCols[j % d.regCols.length], r = j < 0 ? Math.max(1.1, cs * 0.08) : Math.max(2, cs * 0.21);
    var hi = d.hiReg !== null && d.hiReg !== undefined, on = hi && j === d.hiReg;
    ctx.save(); ctx.globalAlpha = hi && !on ? 0.28 : 1; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, r, 0, 6.283185307); ctx.fill();
    if (on) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(x + cs / 2, y + cs / 2, r + 2.2, 0, 6.283185307); ctx.stroke(); }
    ctx.restore(); (d.marks = d.marks || []).push({ e: q.e, reg: j, kind: 'dot', r: r, col: col, dim: hi && !on, ring: on }); }
  // The probe panel: every electrode's status outline (G9), the selected ones' ring, its subregion's mark (V2.6); while
  // a rectangle is dragged, its outline.
  function pprobe(ctx, w, h, d, C) { var g = probeGeo(w, h, d.P); d.geo = g; d.marks = [];
    d.cells.forEach(function (q) { var x = g.x0 + q.c * g.cs, y = g.y0 + q.r * g.cs; outline(ctx, x, y, g.cs, q.status, C); if (q.chosen) selRing(ctx, x, y, g.cs, C);
      regMark(ctx, q, x, y, g.cs, d, C);
      if (q.focus) { ctx.strokeStyle = C.accent; ctx.lineWidth = 2; ctx.strokeRect(x + 3.5, y + 3.5, g.cs - 7, g.cs - 7); } });
    if (d.drag) { var a = d.drag; ctx.strokeStyle = C.accent; ctx.setLineDash([3, 2]); ctx.lineWidth = 1.5;
      ctx.strokeRect(g.x0 + Math.min(a.c0, a.c1) * g.cs + 0.5, g.y0 + Math.min(a.r0, a.r1) * g.cs + 0.5, (Math.abs(a.c1 - a.c0) + 1) * g.cs - 1, (Math.abs(a.r1 - a.r0) + 1) * g.cs - 1); ctx.setLineDash([]); } }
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
    ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = C.muted; var lastEnd = -1e9;
    d.starts.forEach(function (s0, j) { var lb = (X(s0 + d.W) - X(s0) > 70 ? 'window ' : '') + (j + 1), tw = ctx.measureText(lb).width, x = X(s0) + 4;   // a label only where it fits
      if (x > lastEnd + 4 && x + tw <= Math.min(Rr, X(s0 + d.W)) - 2) { ctx.fillText(lb, x, top + 2); lastEnd = x + tw; } });
  }
  // D-236 V5.4: the time navigator's strip. The whole recording [0, T] across the width; the activity profile (the
  // frame's per-second overview) as a soft filled curve, quiet outside the preview span and in ink inside it; the
  // extraction's windows as faint bands along the top (--accent2, alternating) and the bursts, once detected, as short
  // marks along the bottom (--accent3); time ticks with the unit after the last; the pointer's time on hover. The
  // selection window itself is DOM (focusable, with its handles), laid over this strip.
  // Fritsch-Carlson monotone slopes for the points (x_k, y_k): secant slopes; a slope is 0 where the secants change sign
  // or one is 0; otherwise their harmonic-type mean, limited so that the cubic does not overshoot (alpha^2 + beta^2 <= 9)
  function monoSlopes(x, y) { var n = x.length, dl = [], m = []; for (var k = 0; k < n - 1; k++) dl.push((y[k + 1] - y[k]) / Math.max(1e-9, x[k + 1] - x[k]));
    for (k = 0; k < n; k++) m.push(k === 0 ? (dl[0] || 0) : k === n - 1 ? dl[n - 2] : (dl[k - 1] * dl[k] <= 0 ? 0 : (dl[k - 1] + dl[k]) / 2));
    for (k = 0; k < n - 1; k++) { if (dl[k] === 0) { m[k] = 0; m[k + 1] = 0; continue; } var al = m[k] / dl[k], be = m[k + 1] / dl[k], t2 = al * al + be * be; if (t2 > 9) { var tt = 3 / Math.sqrt(t2); m[k] = tt * al * dl[k]; m[k + 1] = tt * be * dl[k]; } }
    return m; }
  function tnav(ctx, w, h, d, C) {
    var top = 3, base = h - 17, X = function (t) { return t / d.T * w; }, a = X(d.span[0]), b = X(d.span[1]); d.axes = [{ axis: 'x', label: 's' }];
    ctx.fillStyle = C.ground; ctx.globalAlpha = 0.55; ctx.fillRect(0, top, a, base - top); ctx.fillRect(b, top, w - b, base - top); ctx.globalAlpha = 1;   // outside the span: the ground, dimmed
    (d.wins || []).forEach(function (q, i) { var x0 = X(q[0]), x1 = X(q[1]); ctx.fillStyle = C.accent2 || C.accent; ctx.globalAlpha = i % 2 ? 0.28 : 0.5; ctx.fillRect(x0, top, Math.max(1, x1 - x0 - 1), 3); }); ctx.globalAlpha = 1;
    d.drawnWins = (d.wins || []).length;
    // the gate of D-236: the same per-second points, joined by a MONOTONE cubic (Fritsch and Carlson 1980): between two
    // points the curve stays between their values, so it never overshoots, and never goes below zero; a filled area,
    // a hairline top edge, the part under the selection window in the ink colour
    if (d.ov && d.ov.length) { var n = d.ov.length, mx = 0; d.ov.forEach(function (v) { if (v > mx) mx = v; }); if (mx <= 0) mx = 1; var Y = function (v) { return base - 2 - v / mx * (base - top - 10); };
      var px = [], py = []; for (var k = 0; k < n; k++) { px.push(X(Math.min(d.T, k + 0.5))); py.push(Y(Math.max(0, d.ov[k]))); }
      var m = monoSlopes(px, py);
      var curve = function () { for (var k = 0; k < n - 1; k++) { var hh = px[k + 1] - px[k]; ctx.bezierCurveTo(px[k] + hh / 3, py[k] + m[k] * hh / 3, px[k + 1] - hh / 3, py[k + 1] - m[k + 1] * hh / 3, px[k + 1], py[k + 1]); } };
      var area = function () { ctx.beginPath(); ctx.moveTo(0, base); ctx.lineTo(0, py[0]); ctx.lineTo(px[0], py[0]); curve(); ctx.lineTo(w, py[n - 1]); ctx.lineTo(w, base); ctx.closePath(); };
      ctx.save(); area(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.16; ctx.fill(); ctx.restore();
      var sa = X(d.sel[0]), sb = X(d.sel[1]); ctx.save(); ctx.beginPath(); ctx.rect(sa, 0, Math.max(1, sb - sa), h); ctx.clip(); area(); ctx.fillStyle = C.ink; ctx.globalAlpha = 0.3; ctx.fill(); ctx.restore();
      ctx.save(); ctx.strokeStyle = C.muted; ctx.globalAlpha = 0.55; ctx.lineWidth = 0.8; ctx.beginPath(); ctx.moveTo(0, py[0]); ctx.lineTo(px[0], py[0]); curve(); ctx.lineTo(w, py[n - 1]); ctx.stroke(); ctx.restore(); d.profile = n; d.slopes = m; d.py = py; }
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, base + 0.5); ctx.lineTo(w, base + 0.5); ctx.stroke();
    ctx.strokeStyle = C.hair2 || C.line; ctx.beginPath(); ctx.moveTo(Math.round(a) + 0.5, top); ctx.lineTo(Math.round(a) + 0.5, base); ctx.moveTo(Math.round(b) - 0.5, top); ctx.lineTo(Math.round(b) - 0.5, base); ctx.stroke();
    d.drawnBursts = 0; ctx.fillStyle = C.accent3 || C.accent; (d.bursts || []).forEach(function (q) { var x0 = X(q[0]), x1 = X(q[1]); ctx.globalAlpha = 0.85; ctx.fillRect(x0, base - 5, Math.max(1.5, x1 - x0), 4); d.drawnBursts++; }); ctx.globalAlpha = 1;
    var step = [0.5, 1, 2, 5, 10, 20, 30, 60, 120, 300].filter(function (q) { return d.T / q <= Math.max(4, Math.floor(w / 70)); })[0] || 600;
    ctx.fillStyle = C.muted; ctx.font = '10px ' + MONO; ctx.textBaseline = 'top';
    for (var t = 0; t <= d.T + 1e-9; t += step) { var x = Math.round(X(t)) + 0.5; ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(x, base); ctx.lineTo(x, base + 3); ctx.stroke();
      var last = t + step > d.T + 1e-9, lb = String(Math.round(t * 100) / 100) + (last ? ' s' : ''), tw = ctx.measureText(lb).width; ctx.textAlign = 'left'; ctx.fillText(lb, Math.max(1, Math.min(w - tw - 1, x - tw / 2)), base + 4); }
    if (d.hover !== null && d.hover !== undefined && !d.drag) { var xh = Math.round(X(d.hover)) + 0.5; ctx.strokeStyle = C.ink; ctx.globalAlpha = 0.55; ctx.setLineDash([2, 2]); ctx.beginPath(); ctx.moveTo(xh, top); ctx.lineTo(xh, base); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1;
      d.hoverX = xh; }
  }
  var VIEWS = { tnav: tnav, raw: raw, raster: raster, counts: counts, ifr: ifr, overview: overview, stack: stack, probe: probe, big: big, map: map, well: well, pprobe: pprobe, windows: windows, stats: stats };
  function draw(ctx, view, w, h, dpr, d, C, wait, spin) {
    if (C.sans) SANS = C.sans;
    clear(ctx, w * dpr, h * dpr, C);
    if (view === 'spin') { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); if (wait) spin(ctx, w / 2, h / 2, Math.min(w, h) / 2 - 1, wait.t, C.accent, wait.calm); return; }
    frame(ctx, w, h, dpr, C);
    if (d) VIEWS[d.as || view](ctx, w, h, d, C);
    // nothing to draw: the panel's own line (HTML) says why (D-232: before a step is run); the canvas stays blank
    if (wait) waiting(ctx, w, h, C, wait.t, wait.calm, spin);
  }
  return { monoSlopes: monoSlopes, draw: draw, envAbsMax: envAbsMax, barValue: barValue, xOf: xOf, PAD: PAD, PL: 92, BL: 64, mapGeo: mapGeo, probeGeo: probeGeo, statsGeo: statsGeo, jitter: jitter };
}
if (typeof module !== 'undefined') module.exports = procDraw;
