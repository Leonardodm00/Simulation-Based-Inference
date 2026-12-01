// The Posteriors layout's drawings (Posteriors.dc.html): one Canvas 2-D drawing per panel, each the standard form of its
// diagnostic (contract V10.4): axes with ticks and the quantity with its unit, the reference (the null distribution and
// its critical value, the prior's density and range, the diagonal with its binomial band, the prior's variance), every
// colour scale with its bar. No "{{" and no closing script tag (inlined by gen_post.py).
// draw(ctx, id, w, h, dpr, d, C) paints panel `id` at w x h CSS pixels and returns { hits: [...], axes: [...] }: the
// regions a pointer can point at, and one record per axis drawn ({ axis, name, unit, ticks }), which the check asserts
// (contract V8.1). C: the palette's tokens and the fonts.
function postDraw() {
  var SHAPES = ['circle', 'square', 'triangle', 'diamond', 'tri-down'];
  function font(C, px, mono) { return px + 'px ' + (mono ? '"JetBrains Mono", ui-monospace, monospace' : C.sans); }
  function text(ctx, s, x, y, o) { o = o || {}; ctx.font = o.font; ctx.fillStyle = o.col; ctx.textAlign = o.align || 'left'; ctx.textBaseline = o.base || 'alphabetic'; ctx.globalAlpha = o.alpha === undefined ? 1 : o.alpha; ctx.fillText(s, x, y); ctx.globalAlpha = 1; }
  function tw(ctx, s, f) { ctx.font = f; return ctx.measureText(s).width; }
  function line(ctx, x0, y0, x1, y1, col, lw, dash) { ctx.beginPath(); ctx.setLineDash(dash || []); ctx.strokeStyle = col; ctx.lineWidth = lw || 1; ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.setLineDash([]); }
  function hex(c) { var m = /^#?([0-9a-f]{6})$/i.exec(c || ''); if (!m) return [128, 128, 128]; var n = parseInt(m[1], 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function ramp(stops, t) { t = Math.max(0, Math.min(1, t)); var x = t * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(x)), f = x - i, a = hex(stops[i]), b = hex(stops[i + 1]);
    return 'rgb(' + Math.round(a[0] + f * (b[0] - a[0])) + ',' + Math.round(a[1] + f * (b[1] - a[1])) + ',' + Math.round(a[2] + f * (b[2] - a[2])) + ')'; }
  function nice(lo, hi, n) { var span = hi - lo, step = Math.pow(10, Math.floor(Math.log(span / n) / Math.LN10)), err = n / span * step;
    if (err <= 0.15) step *= 10; else if (err <= 0.35) step *= 5; else if (err <= 0.75) step *= 2; var out = [], v = Math.ceil(lo / step - 1e-9) * step;
    for (; v <= hi + 1e-9 * step; v += step) out.push(Math.abs(v) < 1e-12 * step ? 0 : v); return out; }
  function fmt(v, step) { var dg = 0; while (dg < 4 && Math.abs(step * Math.pow(10, dg) - Math.round(step * Math.pow(10, dg))) > 1e-6) dg++; return v.toFixed(dg); }
  // x axis: the line, the ticks, their labels; the unit stands after the last tick (contract T4)
  function axisX(ctx, R, x0, x1, y, lo, hi, ticks, unit, name, C, ax) { var f = font(C, 10.5, true), step = ticks.length > 1 ? ticks[1] - ticks[0] : 1;
    line(ctx, x0, y + 0.5, x1, y + 0.5, C.line, 1);
    ticks.forEach(function (v, i) { var x = x0 + (v - lo) / (hi - lo) * (x1 - x0); line(ctx, x + 0.5, y, x + 0.5, y + 4, C.muted, 1);
      var s = fmt(v, step) + (i === ticks.length - 1 && unit ? ' ' + unit : ''), wd = tw(ctx, s, f), al = 'center', xx = x;
      if (i === ticks.length - 1 && x + wd / 2 > R) { al = 'right'; xx = R; } if (i === 0 && x - wd / 2 < 0) { al = 'left'; xx = Math.max(0, x - 2); }
      text(ctx, s, xx, y + 15, { font: f, col: C.muted, align: al }); });
    if (name) text(ctx, name, (x0 + x1) / 2, y + 28, { font: font(C, 11), col: C.muted, align: 'center' });
    ax.push({ axis: 'x', name: name || '', unit: unit || '', ticks: ticks.length }); }
  // y axis: the line, ticks and labels on its left; its name horizontal at the top of the axis (contract T9)
  function axisY(ctx, x, y0, y1, lo, hi, ticks, name, C, ax, opts) { opts = opts || {}; var f = font(C, 10.5, true), step = ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 1;
    line(ctx, x - 0.5, y0, x - 0.5, y1, C.line, 1);
    ticks.forEach(function (v) { var y = opts.log ? y1 - (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo)) * (y1 - y0) : y1 - (v - lo) / (hi - lo) * (y1 - y0);
      line(ctx, x - 4, y + 0.5, x, y + 0.5, C.muted, 1); text(ctx, opts.label ? opts.label(v) : fmt(v, step), x - 6, y + 3.5, { font: f, col: C.muted, align: 'right' }); });
    if (name) text(ctx, name, opts.nameX === undefined ? x - 6 : opts.nameX, y0 - (opts.nameDy || 7), { font: font(C, 11), col: C.muted, align: opts.nameAlign || 'left' });
    ax.push({ axis: 'y', name: name || '', unit: opts.unit || '', ticks: ticks.length }); }
  function marker(ctx, shape, x, y, r, fill, stroke, lw) { ctx.beginPath();
    if (shape === 'square') ctx.rect(x - r * 0.85, y - r * 0.85, r * 1.7, r * 1.7);
    else if (shape === 'triangle') { ctx.moveTo(x, y - r * 1.05); ctx.lineTo(x + r, y + r * 0.8); ctx.lineTo(x - r, y + r * 0.8); ctx.closePath(); }
    else if (shape === 'tri-down') { ctx.moveTo(x, y + r * 1.05); ctx.lineTo(x + r, y - r * 0.8); ctx.lineTo(x - r, y - r * 0.8); ctx.closePath(); }
    else if (shape === 'diamond') { ctx.moveTo(x, y - r * 1.2); ctx.lineTo(x + r, y); ctx.lineTo(x, y + r * 1.2); ctx.lineTo(x - r, y); ctx.closePath(); }
    else ctx.arc(x, y, r, 0, 2 * Math.PI);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 1.2; ctx.stroke(); } }
  // a list taller than its place: a thin bar shows where the view is, a fade at the lower edge that there is more
  function scrollMark(ctx, x, top, avail, need, sc, C) { if (need <= avail + 0.5) return; var bh = avail * avail / need, by = top + sc / need * avail;
    ctx.fillStyle = C.hair2; ctx.fillRect(x - 2, top, 2, avail); ctx.fillStyle = C.muted; ctx.fillRect(x - 2, by, 2, bh);
    if (sc < need - avail - 0.5 && ctx.createLinearGradient) { var g = ctx.createLinearGradient(0, top + avail - 12, 0, top + avail); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, C.surface); ctx.fillStyle = g; ctx.fillRect(0, top + avail - 12, x - 4, 12); } }
  function cross(ctx, x, y, r, col) { line(ctx, x - r, y - r, x + r, y + r, col, 1.5); line(ctx, x - r, y + r, x + r, y - r, col, 1.5); }
  // ------------------------------------------------------------------ the misspecification check
  // the null distribution of the gate's statistic T (its N_null simulated rows) as a histogram, the critical value
  // beyond which p < alpha, the recording's windows as marks under the axis (flagged: a cross in the flag colour);
  // under it the share of windows flagged against the size band of a calibrated gate
  function misspec(ctx, w, h, d, C, hits, ax) {
    var L = 46, R = w - 14, top = 26, shareH = 78, x1h = R, bins = 20, cnt = new Array(bins).fill(0), i;
    d.nullT.forEach(function (t) { cnt[Math.min(bins - 1, Math.floor(t * bins))]++; });
    var cmax = Math.max.apply(null, cnt), yt = nice(0, cmax, 3), ymax = yt[yt.length - 1] < cmax ? cmax : yt[yt.length - 1];
    var hb = Math.max(60, h - shareH - top - 58), y0 = top, y1 = top + hb, X = function (t) { return L + t * (x1h - L); };
    for (i = 0; i < bins; i++) { var hh = cnt[i] / ymax * hb; if (hh <= 0) continue; ctx.fillStyle = C.muted; ctx.globalAlpha = 0.45; ctx.fillRect(X(i / bins) + 0.5, y1 - hh, (x1h - L) / bins - 1, hh); ctx.globalAlpha = 1; }
    axisY(ctx, L, y0, y1, 0, ymax, yt, 'simulated windows per bin (the null, n = ' + d.nullT.length + ')', C, ax, { nameX: 4, unit: 'count' });
    // the critical value: the least T on the statistic's grid with p < alpha
    var xc = X(d.tCrit); line(ctx, xc + 0.5, y0, xc + 0.5, y1, C.ink, 1, [4, 3]);
    var lab = 'p < ' + d.alpha + ' beyond', lw = tw(ctx, lab, font(C, 10.5));
    text(ctx, lab, xc - 4 - lw < L + 4 ? xc + 4 : xc - 4, y0 + 10, { font: font(C, 10.5), col: C.ink, align: xc - 4 - lw < L + 4 ? 'left' : 'right' });
    // the recording's windows: a tick each under the plot; flagged ones a cross, in the flag colour
    var yr = y1 + 9; d.win.forEach(function (q) { var x = X(q.T); if (q.flag) cross(ctx, x, yr, 3.5, C.flag); else line(ctx, x + 0.5, yr - 4, x + 0.5, yr + 4, C.ink, 1.2);
      hits.push({ x0: x - 4, y0: yr - 5, x1: x + 4, y1: yr + 5, text: 'window ' + (q.k + 1) + ' of subregion ' + (q.c + 1) + ': T ' + q.T.toFixed(3) + ', p ' + q.p.toFixed(3) + (q.flag ? ', flagged' : '') }); });
    axisX(ctx, w, L, x1h, yr + 8, 0, 1, [0, 0.25, 0.5, 0.75, 1], '', 'gate statistic T', C, ax);
    // the share flagged
    var ys = h - 22, sx0 = L, sx1 = R, smax = Math.max(20, Math.ceil((Math.max(d.share, d.size_hi) * 100 + 5) / 10) * 10), SX = function (v) { return sx0 + v * 100 / smax * (sx1 - sx0); };
    text(ctx, (w > 380 ? 'share of windows flagged; shaded: a calibrated gate (' : 'flagged share; shaded: calibrated (') + Math.round(d.level * 100) + ' %)', sx0, ys - 52, { font: font(C, 10.5), col: C.muted });
    ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.3; ctx.fillRect(SX(d.size_lo), ys - 16, SX(d.size_hi) - SX(d.size_lo), 12); ctx.globalAlpha = 1;
    line(ctx, SX(d.size_mean) + 0.5, ys - 16, SX(d.size_mean) + 0.5, ys - 4, C.accent2, 1);
    line(ctx, SX(d.share) + 0.5, ys - 30, SX(d.share) + 0.5, ys - 4, d.flagged ? C.flag : C.ink, 1); marker(ctx, 'diamond', SX(d.share), ys - 10, 4.5, d.flagged ? C.flag : C.ink, null);
    var sl = d.nFlag + ' of ' + d.n + ' (' + (100 * d.share).toFixed(1) + ' %)', slw = tw(ctx, sl, font(C, 10.5)), sxx = Math.max(sx0, Math.min(R - slw, SX(d.share) - slw / 2));
    text(ctx, sl, sxx, ys - 34, { font: font(C, 10.5), col: d.flagged ? C.flag : C.ink });
    var st = nice(0, smax, 4); axisX(ctx, w, sx0, sx1, ys, 0, smax, st, '%', '', C, ax); ax[ax.length - 1].name = 'share of windows flagged';
    return { tCrit: d.tCrit };
  }
  // ------------------------------------------------------------------ the 1-D marginals: overview of all and the focus
  function marginals(ctx, w, h, d, C, hits, ax) {
    var split = w >= 560, ow = split ? Math.round(w * 0.55) : w, top = 18, bottom = 34, rows = d.rows, n = rows.length;
    // rows of at least 13 px; when they do not fit, the list scrolls inside the drawing (the wheel), the axis stays
    var avail = h - top - bottom, rh = Math.max(13, Math.min(22, avail / n)), need = n * rh, sc = Math.max(0, Math.min(need - avail, d.scroll || 0)), labW = 40, numW = 46, x0 = labW, x1 = ow - numW - 8, X = function (v) { return x0 + v * (x1 - x0); };
    text(ctx, 'over the prior\u2019s range', x0, top - 6, { font: font(C, 10.5), col: C.muted });
    text(ctx, 'contraction', ow - 6, top - 6, { font: font(C, 10.5), col: C.muted, align: 'right' });
    rows.forEach(function (r, i) { var y = top + i * rh - sc, mid = y + rh / 2; if (y < top - 0.5 || y + rh > top + avail + 0.5) return;
      if (r.focus) { ctx.fillStyle = C.sel; ctx.fillRect(0, y, ow, rh); }
      text(ctx, r.name, 4, mid + 3.5, { font: font(C, 10.5, true), col: C.ink });
      var hm = Math.max.apply(null, r.hist) || 1, bw = (x1 - x0) / r.hist.length; ctx.fillStyle = C.accent; ctx.globalAlpha = 0.35;
      r.hist.forEach(function (c, k) { var hh = c / hm * (rh - 4); if (hh > 0) ctx.fillRect(x0 + k * bw, y + rh - 2 - hh, bw, hh); }); ctx.globalAlpha = 1;
      line(ctx, X(r.q05), y + rh - 2.5, X(r.q95), y + rh - 2.5, C.ink, 1.6); line(ctx, X(r.q50) + 0.5, y + 2, X(r.q50) + 0.5, y + rh - 1, C.ink, 1.4);
      line(ctx, x0, y + rh - 0.5, x1, y + rh - 0.5, C.hair, 1);
      text(ctx, r.contr.toFixed(2), ow - 6, mid + 3.5, { font: font(C, 10.5, true), col: C.ink, align: 'right' });
      hits.push({ x0: 0, y0: y, x1: ow, y1: y + rh, j: r.j, text: r.name + ': median ' + r.q50.toFixed(3) + ', 90 % interval ' + r.q05.toFixed(3) + ' to ' + r.q95.toFixed(3) + ', contraction ' + r.contr.toFixed(2) }); });
    axisX(ctx, ow, x0, x1, top + Math.min(need, avail) + 2, 0, 1, [0, 0.5, 1], '', 'unit box', C, ax);
    scrollMark(ctx, ow - 2, top, avail, need, sc, C);
    if (!split) return { scroll: { need: need, avail: avail, rh: rh } };
    // the focus: the chosen parameter's histogram (density), the prior's density, the median and the 90 % interval
    var f = d.focus, fx0 = ow + 50, fx1 = w - 12, fy0 = 34, fy1 = h - 44, FX = function (v) { return fx0 + v * (fx1 - fx0); };
    var dm = Math.max(1.2, Math.max.apply(null, f.hist)), yt = nice(0, dm, 4), ymax = Math.max(dm, yt[yt.length - 1]), FY = function (v) { return fy1 - v / ymax * (fy1 - fy0); };
    text(ctx, f.name, fx0, 14, { font: font(C, 12), col: C.ink }); var fl = f.nDraws + ' draws \u00b7 shaded: 90 % interval \u00b7 line: median'; if (tw(ctx, fl, font(C, 10.5)) > fx1 - fx0 - 40) fl = f.nDraws + ' draws'; text(ctx, fl, fx1, 14, { font: font(C, 10.5), col: C.muted, align: 'right' });
    ctx.fillStyle = C.accent; ctx.globalAlpha = 0.16; ctx.fillRect(FX(f.q05), fy0, FX(f.q95) - FX(f.q05), fy1 - fy0); ctx.globalAlpha = 1;
    var bw2 = (fx1 - fx0) / f.hist.length; ctx.fillStyle = C.accent; ctx.globalAlpha = 0.75;
    f.hist.forEach(function (v, k) { var y = FY(v); if (v > 0) ctx.fillRect(FX(k / f.hist.length) + 0.5, y, bw2 - 1, fy1 - y); }); ctx.globalAlpha = 1;
    line(ctx, fx0, FY(1) + 0.5, fx1, FY(1) + 0.5, C.ink, 1, [5, 4]); text(ctx, 'prior', fx1, FY(1) - 4, { font: font(C, 10.5), col: C.ink, align: 'right' });
    line(ctx, FX(f.q50) + 0.5, fy0, FX(f.q50) + 0.5, fy1, C.ink, 1.5);
    axisY(ctx, fx0, fy0, fy1, 0, ymax, yt, 'density', C, ax, { unit: '1 / unit', nameX: fx0 - 44 });
    axisX(ctx, w, fx0, fx1, fy1, 0, 1, [0, 0.25, 0.5, 0.75, 1], '', f.name + ' (unit box)', C, ax);
    return { scroll: { need: need, avail: avail, rh: rh } };
  }
  // ------------------------------------------------------------------ 2-D marginals: the corner of the chosen parameters
  function pairs(ctx, w, h, d, C, hits, ax) {
    var k = d.params.length, L = 44, T = 10, B = 42, cell = Math.max(30, Math.floor(Math.min((w - L - 70) / k, (h - T - B) / k))), gap = 4, i, j;
    var x = function (c) { return L + c * cell; }, y = function (r) { return T + r * cell; }, hmax = d.h2max || 1;
    for (i = 0; i < k; i++) for (j = 0; j <= i; j++) { var cx = x(j), cy = y(i), s = cell - gap;
      ctx.strokeStyle = C.hair2; ctx.lineWidth = 1; ctx.strokeRect(cx + 0.5, cy + 0.5, s, s);
      if (i === j) { var hs = d.h1[i], hm = Math.max.apply(null, hs) || 1, bw = s / hs.length; ctx.fillStyle = C.accent; ctx.globalAlpha = 0.6;
        hs.forEach(function (c, q) { var hh = c / hm * (s - 6); if (hh > 0) ctx.fillRect(cx + q * bw, cy + s - hh, bw, hh); }); ctx.globalAlpha = 1; }
      else { var H = d.h2[i + ',' + j], nb = H.length, cw = s / nb;
        for (var a = 0; a < nb; a++) for (var b = 0; b < nb; b++) { var v = H[a][b]; if (!v) continue; ctx.fillStyle = ramp(C.seq, 0.15 + 0.85 * v / hmax); ctx.fillRect(cx + a * cw, cy + s - (b + 1) * cw, Math.ceil(cw), Math.ceil(cw)); }
        hits.push({ x0: cx, y0: cy, x1: cx + s, y1: cy + s, text: d.names[j] + ' (across) and ' + d.names[i] + ' (up): r = ' + d.r[i][j].toFixed(2) }); } }
    var rf = font(C, Math.max(8.5, Math.min(11, (cell - gap - 6) / 3.4)), true);
    for (i = 0; i < k; i++) for (j = i + 1; j < k; j++) { var rr = d.r[i][j], rs = (rr < 0 ? '\u2212' : '') + Math.abs(rr).toFixed(2); if (tw(ctx, rs, rf) > cell - gap - 2) continue; text(ctx, rs, x(j) + (cell - gap) / 2, y(i) + (cell - gap) / 2 + 4, { font: rf, col: Math.abs(rr) >= 0.5 ? C.ink : C.muted, align: 'center' }); }
    for (i = 0; i < k; i++) { text(ctx, d.names[i], L - 6, y(i) + (cell - gap) / 2 + 4, { font: font(C, 10.5, true), col: C.ink, align: 'right' });
      var rg = d.lim[i][0].toFixed(2) + '\u2013' + d.lim[i][1].toFixed(2), bxL = x(i), bxR = x(i) + cell - gap, yb = T + k * cell + 10;
      text(ctx, d.names[i], (bxL + bxR) / 2, yb, { font: font(C, 10.5, true), col: C.ink, align: 'center' });
      if (tw(ctx, rg, font(C, 9.5, true)) <= cell - 2) text(ctx, rg, (bxL + bxR) / 2, yb + 12, { font: font(C, 9.5, true), col: C.muted, align: 'center' }); }
    text(ctx, (w > 420 ? 'above: Pearson\u2019s r \u00b7 each axis: the draws\u2019 range (unit box) \u00b7 n = ' : 'above: r \u00b7 axes: the draws\u2019 range \u00b7 n = ') + d.n, L, T + k * cell + 36, { font: font(C, 10.5), col: C.muted });
    ax.push({ axis: 'x', name: 'parameters (unit box, the draws\u2019 range)', unit: 'unit box', ticks: 2 }); ax.push({ axis: 'y', name: 'parameters (unit box, the draws\u2019 range)', unit: 'unit box', ticks: 0 });
    // the colour bar: draws per cell
    var bx = L + k * cell + 14, by = T + 14, bh = Math.min(120, k * cell - 40), bwid = 10; if (bx + 50 < w) { for (i = 0; i < bh; i++) { ctx.fillStyle = ramp(C.seq, 0.15 + 0.85 * (1 - i / bh)); ctx.fillRect(bx, by + i, bwid, 1.2); }
      text(ctx, String(hmax), bx + bwid + 4, by + 8, { font: font(C, 10.5, true), col: C.muted }); text(ctx, '1', bx + bwid + 4, by + bh, { font: font(C, 10.5, true), col: C.muted });
      text(ctx, 'draws per cell', bx, by - 5, { font: font(C, 10.5), col: C.muted }); }
    return {};
  }
  // ------------------------------------------------------------------ the correlation matrix (diverging ramp, neutral at 0)
  function corr(ctx, w, h, d, C, hits, ax) {
    var n = d.order.length, L = 34, T = 26, cell = Math.max(8, Math.floor(Math.min((w - L - 12) / n, (h - T - 46) / n))), gap = cell >= 12 ? 1.5 : 1, i, j;
    for (i = 0; i < n; i++) { var a = d.order[i];
      text(ctx, d.names[a], L - 4, T + i * cell + cell / 2 + 3.5, { font: font(C, Math.min(10.5, cell - 1), true), col: C.ink, align: 'right' });
      ctx.save(); ctx.translate(L + i * cell + cell / 2 + 3, T - 4); ctx.rotate(-Math.PI / 2); text(ctx, d.names[a], 0, 0, { font: font(C, Math.min(10.5, cell - 1), true), col: C.ink }); ctx.restore();
      for (j = 0; j < n; j++) { var b = d.order[j], r = d.r[a][b], cx = L + j * cell, cy = T + i * cell;
        if (a === b) { ctx.strokeStyle = C.hair2; ctx.lineWidth = 1; ctx.strokeRect(cx + gap / 2 + 0.5, cy + gap / 2 + 0.5, cell - gap - 1, cell - gap - 1); continue; }
        ctx.fillStyle = ramp(C.div, (r + 1) / 2); ctx.fillRect(cx + gap / 2, cy + gap / 2, cell - gap, cell - gap);
        hits.push({ x0: cx, y0: cy, x1: cx + cell, y1: cy + cell, text: d.names[a] + ' and ' + d.names[b] + ': r = ' + r.toFixed(2) }); } }
    var by = T + n * cell + 10, bx0 = L, bx1 = Math.min(L + n * cell, L + 260); for (i = 0; i < bx1 - bx0; i++) { ctx.fillStyle = ramp(C.div, i / (bx1 - bx0)); ctx.fillRect(bx0 + i, by, 1.2, 8); }
    axisX(ctx, w, bx0, bx1, by + 8, -1, 1, [-1, -0.5, 0, 0.5, 1], '', '', C, ax); ax[ax.length - 1].name = 'correlation (Pearson\u2019s r)';
    if (bx1 + 8 + tw(ctx, 'Pearson\u2019s r', font(C, 11)) < w - 2) text(ctx, 'Pearson\u2019s r', bx1 + 8, by + 8, { font: font(C, 11), col: C.muted });
    ax.push({ axis: 'y', name: 'parameter', unit: '', ticks: n });
    return {};
  }
  // ------------------------------------------------------------------ the stiff and sloppy directions
  function sloppy(ctx, w, h, d, C, hits, ax) {
    var lw = Math.max(170, Math.round(w * 0.3)), L = 54, y0 = 30, y1 = h - 34, lo = 1e-5, hi = 1, Y = function (v) { return y1 - (Math.log(Math.max(lo, v)) - Math.log(lo)) / (Math.log(hi) - Math.log(lo)) * (y1 - y0); };
    axisY(ctx, L, y0, y1, lo, hi, [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1], 'variance along it', C, ax, { log: true, label: function (v) { return '1e' + Math.round(Math.log(v) / Math.LN10); }, nameX: 4, unit: 'unit box squared' });
    var xa = L + 10, xb = lw - 40; d.vals.forEach(function (v, k) { var y = Y(v), on = k === d.stiffK || k === d.sloppyK; line(ctx, xa, y + 0.5, xb, y + 0.5, on ? C.accent : C.ink, on ? 2 : 1);
      hits.push({ x0: xa, y0: y - 3, x1: xb, y1: y + 3, text: 'direction v' + (k + 1) + ': variance ' + v.toExponential(2) }); });
    var yk = function (k) { return Y(d.vals[k]); };
    var labs = [[yk(d.stiffK), 'v' + (d.stiffK + 1), C.accent], [yk(d.sloppyK), 'v' + (d.sloppyK + 1), C.accent], [Y(1 / 12), 'prior', C.muted]].sort(function (p, q) { return p[0] - q[0]; });
    for (var li = 1; li < labs.length; li++) if (labs[li][0] - labs[li - 1][0] < 12) labs[li][0] = labs[li - 1][0] + 12;
    line(ctx, xa, Y(1 / 12) + 0.5, xb, Y(1 / 12) + 0.5, C.muted, 1, [4, 3]);
    labs.forEach(function (q) { text(ctx, q[1], xb + 4, q[0] + 3.5, { font: font(C, 10.5, q[1] !== 'prior'), col: q[2] }); });
    ax.push({ axis: 'x', name: 'directions (stiff at the bottom, sloppy at the top)', unit: '', ticks: 0 });
    text(ctx, 'stiff \u2193  sloppy \u2191', xa, h - 14, { font: font(C, 10.5), col: C.muted });
    // the two eigenvectors as signed bars over the parameters
    var bx0 = lw + 46, bx1 = w - 8, n = d.names.length, gh = (h - 20) / 2;
    [[d.stiffK, 'stiffest direction v' + (d.stiffK + 1)], [d.sloppyK, 'sloppiest direction v' + (d.sloppyK + 1)]].forEach(function (q, g) {
      var v = d.vecs[q[0]], gy0 = 10 + g * gh + 18, gy1 = 10 + (g + 1) * gh - 22, zy = (gy0 + gy1) / 2, sc = (gy1 - gy0) / 2, cw = (bx1 - bx0) / n;
      text(ctx, q[1] + ': variance ' + d.vals[q[0]].toExponential(1), bx0, gy0 - 8, { font: font(C, 11), col: C.ink });
      line(ctx, bx0, zy + 0.5, bx1, zy + 0.5, C.line, 1);
      v.forEach(function (c, j) { var bxx = bx0 + j * cw + 1.5, hh = c * sc; ctx.fillStyle = Math.abs(c) >= 0.3 ? C.accent : C.muted; ctx.globalAlpha = Math.abs(c) >= 0.3 ? 0.9 : 0.55;
        ctx.fillRect(bxx, hh >= 0 ? zy - hh : zy, Math.max(1, cw - 3), Math.abs(hh)); ctx.globalAlpha = 1;
        var every = Math.max(1, Math.ceil((tw(ctx, '\u03b823', font(C, 10, true)) + 4) / cw)); if (j % every === 0) text(ctx, d.names[j], bxx + (cw - 3) / 2, gy1 + 13, { font: font(C, 10, true), col: C.muted, align: 'center' });
        hits.push({ x0: bxx, y0: gy0, x1: bxx + cw, y1: gy1, text: q[1] + ': ' + d.names[j] + ' ' + (c < 0 ? '\u2212' : '+') + Math.abs(c).toFixed(2) }); });
      axisY(ctx, bx0 - 2, gy0, gy1, -1, 1, [-1, 0, 1], '', C, ax); ax[ax.length - 1].name = 'component'; });
    return {};
  }
  // ------------------------------------------------------------------ the windows along the recording
  function windows(ctx, w, h, d, C, hits, ax) {
    var L = 46, pw = 74, R = w - pw - 10, y0 = 34, y1 = h - 26, ta = d.view[0], tb = d.view[1], X = function (t) { return L + (t - ta) / (tb - ta) * (R - L); }, Y = function (v) { return y1 - v * (y1 - y0); };
    ctx.save(); ctx.beginPath(); ctx.rect(L, 0, R - L, h); ctx.clip();
    d.bands.forEach(function (b) { var xa = X(b.t0), xb = X(b.t0 + d.tw); if (xb < L || xa > R) return; ctx.fillStyle = C.accent2; ctx.globalAlpha = b.i % 2 ? 0.07 : 0.14; ctx.fillRect(xa, y0, xb - xa, y1 - y0); ctx.globalAlpha = 1;
      if (b.flag) line(ctx, xa, y0 + 0.5, xb, y0 + 0.5, C.flag, 2); var bc = (xa + xb) / 2; if (xb - xa >= 22 && bc > L + 6 && bc < R - 6) text(ctx, String(b.i + 1), (xa + xb) / 2, y0 - 6, { font: font(C, 10.5, true), col: C.muted, align: 'center' }); });
    d.pts.forEach(function (q) { var x = X(q.t0 + d.tw * (0.2 + 0.2 * q.c)), col = q.flag ? C.flag : d.cols[q.c]; if (q.w === d.selW) { ctx.strokeStyle = C.ink; ctx.lineWidth = 1; ctx.strokeRect(x - 6, Y(q.q95) - 4, 12, Y(q.q05) - Y(q.q95) + 8); }
      line(ctx, x + 0.5, Y(q.q05), x + 0.5, Y(q.q95), col, 1.6); marker(ctx, SHAPES[q.c], x + 0.5, Y(q.q50), 3.4, q.flag ? null : col, q.flag ? col : null, 1.5);
      if (q.flag) cross(ctx, x + 0.5, Y(q.q95) - 7, 3, C.flag);
      hits.push({ w: q.w, x0: x - 5, y0: Y(q.q95) - 10, x1: x + 5, y1: Y(q.q05) + 4, text: 'window ' + (q.k + 1) + ' of subregion ' + (q.c + 1) + ' (' + q.t0.toFixed(2) + ' s): median ' + q.q50.toFixed(3) + ', 90 % ' + q.q05.toFixed(3) + ' to ' + q.q95.toFixed(3) + (q.flag ? '; flagged by the gate' : '') + '; click for this window' }); });
    ctx.restore();
    axisY(ctx, L, y0, y1, 0, 1, [0, 0.5, 1], d.name + ' (unit box)', C, ax, { nameX: 4, nameDy: 22 }); ax[ax.length - 1].unit = 'unit box';
    axisX(ctx, R, L, R, y1, ta, tb, nice(ta, tb, Math.max(3, Math.floor((R - L) / 90))), 's', '', C, ax); ax[ax.length - 1].name = 'time';
    // the pooled posterior beside: its histogram on the same vertical axis, the median and the 90 % interval
    var px0 = R + 14, px1 = w - 8, hm = Math.max.apply(null, d.pooledHist) || 1, bh = (y1 - y0) / d.pooledHist.length;
    text(ctx, 'pooled', (px0 + px1) / 2, y0 - 6, { font: font(C, 10.5), col: C.muted, align: 'center' });
    ctx.fillStyle = C.accent; ctx.globalAlpha = 0.45; d.pooledHist.forEach(function (c, k) { var ww = c / hm * (px1 - px0 - 10); if (ww > 0) ctx.fillRect(px0, y1 - (k + 1) * bh, ww, bh - 0.5); }); ctx.globalAlpha = 1;
    line(ctx, px1 - 3, Y(d.pooled.q05), px1 - 3, Y(d.pooled.q95), C.ink, 2); line(ctx, px0, Y(d.pooled.q50) + 0.5, px1, Y(d.pooled.q50) + 0.5, C.ink, 1.4);
    line(ctx, px0 - 6.5, y0, px0 - 6.5, y1, C.line, 1);
    return {};
  }
  // ------------------------------------------------------------------ the ensemble's members side by side (a forest plot)
  function members(ctx, w, h, d, C, hits, ax) {
    var top = 16, bottom = 34, n = d.rows.length, avail = h - top - bottom, rh = Math.max(26, avail / n), need = n * rh, sc = Math.max(0, Math.min(need - avail, d.scroll || 0)), L = 42, R = w - 60, X = function (v) { return L + v * (R - L); }, M = d.M;
    text(ctx, 'spread', w - 6, top - 4, { font: font(C, 10.5), col: C.muted, align: 'right' });
    d.rows.forEach(function (r, i) { var y = top + i * rh - sc, sub = (rh - 4) / (M + 1); if (y < top - 0.5 || y + rh > top + avail + 0.5) return;
      text(ctx, r.name, 4, y + rh / 2 + 3.5, { font: font(C, 10.5, true), col: C.ink });
      line(ctx, X(r.pooled.q05), y + rh - 2.5, X(r.pooled.q95), y + rh - 2.5, C.ink, 2.2);
      r.mem.forEach(function (m, k) { var yy = y + 2 + sub * (k + 0.5); line(ctx, X(m.q05), yy + 0.5, X(m.q95), yy + 0.5, d.cols[k], 1.2); marker(ctx, SHAPES[k], X(m.q50), yy + 0.5, Math.max(2, Math.min(3.2, sub * 0.75)), d.cols[k], null); });
      text(ctx, r.spread.toFixed(2), w - 6, y + rh / 2 + 3.5, { font: font(C, 10.5, true), col: r.spread >= d.spreadHi ? C.flag : C.ink, align: 'right' });
      line(ctx, L, y + rh - 0.5, R, y + rh - 0.5, C.hair, 1);
      hits.push({ x0: 0, y0: y, x1: w, y1: y + rh, text: r.name + ': members\u2019 medians ' + r.mem.map(function (m) { return m.q50.toFixed(2); }).join(', ') + '; spread ' + r.spread.toFixed(2) + ' of the ensemble\u2019s 90 % width' }); });
    axisX(ctx, R, L, R, top + Math.min(need, avail) + 2, 0, 1, [0, 0.5, 1], '', 'unit box; thick line: the ensemble pooled', C, ax); ax.push({ axis: 'y', name: 'parameter', unit: '', ticks: n });
    scrollMark(ctx, w - 2, top, avail, need, sc, C);
    return { scroll: { need: need, avail: avail, rh: rh } };
  }
  // ------------------------------------------------------------------ local calibration: the P-P plot with its binomial band
  function local(ctx, w, h, d, C, hits, ax) {
    var side = Math.min(w - 70, h - 64), L = Math.max(52, (w - side) / 2), T = 24, X = function (v) { return L + v * side; }, Y = function (v) { return T + side - v * side; }, i;
    ctx.beginPath(); d.betas.forEach(function (b, k) { var x = X(b), y = Y(d.hi[k]); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
    for (i = d.betas.length - 1; i >= 0; i--) ctx.lineTo(X(d.betas[i]), Y(d.lo[i])); ctx.closePath(); ctx.fillStyle = C.accent2; ctx.globalAlpha = 0.25; ctx.fill(); ctx.globalAlpha = 1;
    line(ctx, X(0), Y(0), X(1), Y(1), C.muted, 1, [4, 3]);
    ctx.beginPath(); d.betas.forEach(function (b, k) { var x = X(b), y = Y(d.cov[k]); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.6; ctx.stroke();
    d.betas.forEach(function (b, k) { var out = d.cov[k] < d.lo[k] - 1e-12 || d.cov[k] > d.hi[k] + 1e-12; marker(ctx, 'circle', X(b), Y(d.cov[k]), 2.6, out ? C.flag : C.ink, null);
      hits.push({ x0: X(b) - 4, y0: Y(d.cov[k]) - 4, x1: X(b) + 4, y1: Y(d.cov[k]) + 4, text: 'level ' + b.toFixed(2) + ': coverage ' + d.cov[k].toFixed(3) + ' (band ' + d.lo[k].toFixed(3) + ' to ' + d.hi[k].toFixed(3) + ')' }); });
    axisY(ctx, L, T, T + side, 0, 1, [0, 0.25, 0.5, 0.75, 1], 'coverage at this recording', C, ax, { nameX: L - 44 });
    axisX(ctx, w, L, L + side, T + side, 0, 1, [0, 0.25, 0.5, 0.75, 1], '', 'credibility level', C, ax);
    return {};
  }
  // ------------------------------------------------------------------ the compact time navigator (contract V5.4, V5.5)
  // the whole recording's time axis with a light profile of the activity, the windows' marks (and the flagged ones),
  // the selection window that IS the range shown above it
  function nav(ctx, w, h, d, C, hits, ax) {
    var L = 4, R = w - 4, y0 = 3, y1 = h - 14, X = function (t) { return L + t / d.T * (R - L); }, vm = Math.max.apply(null, d.profile) || 1, i;
    d.windows.forEach(function (b) { ctx.fillStyle = b.flag ? C.flag : C.accent2; ctx.globalAlpha = b.flag ? 0.3 : (b.i % 2 ? 0.08 : 0.16); ctx.fillRect(X(b.t0), y0, X(b.t0 + d.tw) - X(b.t0), y1 - y0); ctx.globalAlpha = 1; });
    ctx.beginPath(); for (i = 0; i < d.profile.length; i++) { var x = X((i + 0.5) * d.pdt), y = y1 - d.profile[i] / vm * (y1 - y0 - 2); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
    ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.globalAlpha = 0.8; ctx.stroke(); ctx.globalAlpha = 1;
    var xa = X(d.sel[0]), xb = X(d.sel[1]);
    ctx.fillStyle = C.ground; ctx.globalAlpha = 0.55; ctx.fillRect(L, y0, xa - L, y1 - y0); ctx.fillRect(xb, y0, R - xb, y1 - y0); ctx.globalAlpha = 1;
    ctx.strokeStyle = C.accent; ctx.lineWidth = d.focus ? 2 : 1.5; ctx.strokeRect(xa + 0.75, y0 + 0.75, Math.max(2, xb - xa - 1.5), y1 - y0 - 1.5);
    line(ctx, xa + 0.75, y0 + 4, xa + 0.75, y1 - 4, C.accent, 3); line(ctx, xb - 0.75, y0 + 4, xb - 0.75, y1 - 4, C.accent, 3);
    var tk = nice(0, d.T, Math.max(3, Math.floor((R - L) / 70))), f = font(C, 10, true);
    tk.forEach(function (t, k) { var x = X(t), s = Math.round(t) + (k === tk.length - 1 ? ' s' : ''), wd = tw(ctx, s, f); text(ctx, s, k === tk.length - 1 ? Math.min(x, R - wd / 2) : Math.max(x, wd / 2 + 1), h - 3, { font: f, col: C.muted, align: 'center' }); });
    ax.push({ axis: 'x', name: 'time', unit: 's', ticks: tk.length });
    return { L: L, R: R };
  }
  // ------------------------------------------------------------------ one window: its trace (what the networks see) and its marginals
  function wtrace(ctx, w, h, d, C, hits, ax) {
    var L = 44, R = w - 10, y0 = 18, y1 = h - 30, n = d.x.length, vm = Math.max.apply(null, d.x), yt = nice(0, vm, 3), ymax = Math.max(vm, yt[yt.length - 1]);
    var X = function (i) { return L + i / (n - 1) * (R - L); }, Y = function (v) { return y1 - v / ymax * (y1 - y0); };
    ctx.beginPath(); for (var i = 0; i < n; i++) { if (i) ctx.lineTo(X(i), Y(d.x[i])); else ctx.moveTo(X(i), Y(d.x[i])); } ctx.strokeStyle = d.flag ? C.flag : C.accent; ctx.lineWidth = 1.3; ctx.stroke();
    axisY(ctx, L, y0, y1, 0, ymax, yt, 'spikes per bin per electrode', C, ax, { nameX: 4 });
    axisX(ctx, w, L, R, y1, d.t0, d.t0 + d.tw, nice(d.t0, d.t0 + d.tw, 3), 's', '', C, ax); ax[ax.length - 1].name = 'time';
    return {}; }
  function wmarg(ctx, w, h, d, C, hits, ax) {
    var top = 4, n = d.rows.length, rh = Math.max(9, (h - top - 26) / n), L = 36, R = w - 8, X = function (v) { return L + v * (R - L); };
    d.rows.forEach(function (r, i) { var y = top + i * rh + rh / 2; text(ctx, r.name, 2, y + 3.5, { font: font(C, Math.min(10.5, rh), true), col: C.ink });
      line(ctx, X(r.q05), y + 0.5, X(r.q95), y + 0.5, C.ink, 1.4); marker(ctx, 'circle', X(r.q50), y + 0.5, 2.2, C.accent, null);
      hits.push({ x0: 0, y0: y - rh / 2, x1: w, y1: y + rh / 2, text: r.name + ': median ' + r.q50.toFixed(3) + ', 90 % ' + r.q05.toFixed(3) + ' to ' + r.q95.toFixed(3) }); });
    axisX(ctx, w, L, R, top + n * rh + 2, 0, 1, [0, 0.5, 1], '', '', C, ax); ax[ax.length - 1].name = 'unit box';
    return {}; }
  var FN = { wtrace: wtrace, wmarg: wmarg, misspec: misspec, marginals: marginals, pairs: pairs, corr: corr, sloppy: sloppy, windows: windows, members: members, local: local, nav: nav };
  function draw(ctx, id, w, h, dpr, d, C) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h); var hits = [], axes = [], fn = FN[id], extra = {};
    if (fn && d) extra = fn(ctx, w, h, d, C, hits, axes) || {};
    return { hits: hits, axes: axes, extra: extra }; }
  return { draw: draw, SHAPES: SHAPES, ramp: ramp, nice: nice };
}
if (typeof module !== 'undefined') module.exports = { postDraw: postDraw };
