// diag_draw.js: the drawings of the Network diagnostics layout (Canvas 2-D), one function per picture, each in the standard
// form of its diagnostic. A function draws into a W x H box (CSS px; the caller scales for the device) and returns a
// record of what it drew: its axes (direction, tick labels, quantity with unit) for the check (V8.1, P3), and the
// numbers it placed. Colours come in C (the palette's tokens); nothing is computed here beyond placing the numbers the
// data script computed (diag_data.py). Pure ASCII; inlined by gen_diag.py at /*DIAG_DRAW*/.
function diagDraw() {
  var FS = 10.5, VIS = null;          // VIS: the vertical range of the canvas inside its scrolled view; words outside it are not drawn
  function setVisible(y0, y1) { VIS = y0 == null ? null : [y0, y1]; }
  function font(C, px, bold) { return (bold ? '700 ' : '400 ') + (px || FS) + 'px ' + C.sans; }
  function nice(lo, hi, n) {               // round tick values covering [lo, hi], about n of them
    var span = hi - lo; if (!(span > 0)) span = Math.abs(hi) || 1;
    var raw = span / Math.max(1, n), p = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), f = raw / p;
    var st = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p, out = [];
    for (var v = Math.ceil(lo / st - 1e-9) * st; v <= hi + st * 1e-9; v += st) out.push(Math.abs(v) < st * 1e-9 ? 0 : v);
    return out;
  }
  function niceCover(lo, hi, n) {         // round ticks whose first is at most lo and whose last is at least hi
    var t = nice(lo, hi, n), st = t.length > 1 ? t[1] - t[0] : 1; if (t[0] > lo + 1e-12) t.unshift(t[0] - st); if (t[t.length - 1] < hi - 1e-12) t.push(t[t.length - 1] + st); return t; }
  function fmt(v, st) { var d = 0; while (d < 4 && Math.abs(st * Math.pow(10, d) - Math.round(st * Math.pow(10, d))) > 1e-7) d++; return v.toFixed(d).replace(/^-0(\.0+)?$/, '0'); }
  function txt(ctx, C, s, x, y, al, base, col, px, bold) {
    if (VIS) { var hh = (px || FS) + 2, top = base === 'top' ? y : base === 'middle' ? y - hh / 2 : y - hh * 0.8; if (top < VIS[0] || top + hh > VIS[1]) return; }
    ctx.font = font(C, px, bold); ctx.fillStyle = col || C.muted; ctx.textAlign = al || 'left'; ctx.textBaseline = base || 'alphabetic'; ctx.fillText(s, x, y); }
  function line(ctx, pts, col, lw, dash, alpha) { if (pts.length < 2) return; ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = lw || 1; ctx.setLineDash(dash || []); ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); ctx.restore(); }
  function poly(ctx, pts, col, alpha) { ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = alpha; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.closePath(); ctx.fill(); ctx.restore(); }
  function dot(ctx, x, y, r, col, alpha, shape) { ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = alpha == null ? 1 : alpha; ctx.beginPath();
    if (shape === 1) ctx.rect(x - r * 0.9, y - r * 0.9, r * 1.8, r * 1.8);
    else if (shape === 2) { ctx.moveTo(x, y - r * 1.15); ctx.lineTo(x + r * 1.1, y + r * 0.8); ctx.lineTo(x - r * 1.1, y + r * 0.8); ctx.closePath(); }
    else if (shape === 3) { ctx.moveTo(x, y - r * 1.25); ctx.lineTo(x + r * 1.1, y); ctx.lineTo(x, y + r * 1.25); ctx.lineTo(x - r * 1.1, y); ctx.closePath(); }
    else ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fill(); ctx.restore(); }
  // a plot area with its two axes: o = {x0, x1, y0, y1, xt, yt, xs, ys (tick steps), xlab, ylab, ycat (labels instead of numbers)}
  function frame(ctx, C, b, o, rec) {
    var X = function (v) { return b.x + (v - o.x0) / (o.x1 - o.x0) * b.w; }, Y = function (v) { return b.y + b.h - (v - o.y0) / (o.y1 - o.y0) * b.h; };
    ctx.save(); ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(b.x + 0.5, b.y); ctx.lineTo(b.x + 0.5, b.y + b.h + 0.5); ctx.lineTo(b.x + b.w, b.y + b.h + 0.5); ctx.stroke();
    var xl = [], yl = [];
    var xs0 = (o.xt || []).map(function (v, i) { return o.xcat ? o.xcat[i] : fmt(v, o.xs); }), nx = xs0.length, wmax = Math.max.apply(null, xs0.map(function (s) { return s.length * 6 + 6; }).concat([0]));
    var pitch = nx > 1 ? Math.abs(X(o.xt[1]) - X(o.xt[0])) : 1e9, ev = 1; while (nx > 2 && pitch * ev < wmax && ev < nx) ev++;   // labels never touch
    (o.xt || []).forEach(function (v, i) { var x = Math.round(X(v)) + 0.5; ctx.beginPath(); ctx.moveTo(x, b.y + b.h); ctx.lineTo(x, b.y + b.h + 4); ctx.stroke();
      var s = xs0[i]; if (ev > 1 && i % ev !== 0 && i !== nx - 1) return; if (ev > 1 && i !== nx - 1 && (nx - 1 - i) * pitch < wmax) return;
      if (s !== '') { xl.push(s); txt(ctx, C, s, x, b.y + b.h + 6, 'center', 'top', C.muted, o.xpx); } });
    var ny = (o.yt || []).length, every = 1; while (ny > 3 && every < ny && b.h / (ny - 1) * every < 13) every++;   // labels at least 13 px apart
    (o.yt || []).forEach(function (v, i) { var y = Math.round(Y(v)) + 0.5; ctx.beginPath(); ctx.moveTo(b.x - 4, y); ctx.lineTo(b.x, y); ctx.stroke();
      if (i % every !== 0 && i !== ny - 1) return; if (i !== ny - 1 && i + every > ny - 1 && (ny - 1 - i) * b.h / (ny - 1) < 13) return;
      var s = o.ycat ? o.ycat[i] : fmt(v, o.ys); yl.push(s); txt(ctx, C, s, b.x - 6, y, 'right', 'middle'); });
    ctx.restore();
    if (o.ylab) txt(ctx, C, o.ylab, b.x - (o.ylabIn || 0), b.y - 8, 'left', 'alphabetic', C.ink);
    if (o.xlab) txt(ctx, C, o.xlab, b.x + b.w, b.y + b.h + 30, 'right', 'alphabetic', C.ink);
    rec.axes.push({ dir: 'x', ticks: xl, label: o.xlab || '' }, { dir: 'y', ticks: yl, label: o.ylab || '' });
    return { X: X, Y: Y };
  }
  function clipBox(ctx, b) { ctx.save(); ctx.beginPath(); ctx.rect(b.x, b.y - 1, b.w + 1, b.h + 2); ctx.clip(); }
  var MARGIN = { l: 40, r: 10, t: 20, b: 36 };
  function box(W, H, square) {
    var w = W - MARGIN.l - MARGIN.r, h = H - MARGIN.t - MARGIN.b;
    if (square) { var s = Math.max(40, Math.min(w, h)); return { x: MARGIN.l + Math.floor((w - s) / 2), y: MARGIN.t + Math.floor((h - s) / 2), w: s, h: s }; }
    return { x: MARGIN.l, y: MARGIN.t, w: Math.max(40, w), h: Math.max(30, h) };
  }
  var T01 = [0, 0.25, 0.5, 0.75, 1];
  // coverage-type curve (expected coverage, TARP): level against the empirical fraction, the diagonal and its band
  function curve(ctx, W, H, D, C, o) {
    var rec = { kind: 'curve', axes: [], series: [] }, b = box(W, H, true);
    var F = frame(ctx, C, b, { x0: 0, x1: 1, y0: 0, y1: 1, xt: T01, yt: T01, xs: 0.25, ys: 0.25, xlab: D.xlab, ylab: D.ylab }, rec);
    clipBox(ctx, b);
    if (o.band) { var e = D.eps; poly(ctx, [[F.X(0), F.Y(e)], [F.X(1 - e), F.Y(1)], [F.X(1), F.Y(1)], [F.X(1), F.Y(1 - e)], [F.X(e), F.Y(0)], [F.X(0), F.Y(0)]], C.muted, 0.13); rec.band = e; }
    line(ctx, [[F.X(0), F.Y(0)], [F.X(1), F.Y(1)]], C.muted, 1, [4, 3]);
    (D.series || []).forEach(function (s) { line(ctx, D.grid.map(function (g, i) { return [F.X(g), F.Y(s.y[i])]; }), s.col, s.lw || 1, s.dash, s.alpha); rec.series.push({ name: s.name, n: s.y.length }); });
    ctx.restore();
    return rec;
  }
  // SBC: the rank histogram of one parameter with the uniform band (binomial quantiles) and its mean
  function rankHist(ctx, W, H, D, C, o, b0) {
    var rec = { kind: 'rankhist', axes: [], bars: [] }, b = b0 || box(W, H, false), B = D.counts.length;
    var ymax = Math.max(D.hi * 1.15, Math.max.apply(null, D.counts) * 1.08), yt = nice(0, ymax, 3), ys = yt.length > 1 ? yt[1] - yt[0] : 1;
    var F = frame(ctx, C, b, { x0: 0, x1: D.M + 1, y0: 0, y1: ymax, xt: [0, (D.M + 1) / 2, D.M + 1], xcat: ['0', String(Math.round(D.M / 2)), String(D.M)], yt: yt, ys: ys, xlab: D.xlab, ylab: 'count' }, rec);
    if (o.band) { ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.14; ctx.fillRect(b.x + 1, F.Y(D.hi), b.w - 1, F.Y(D.lo) - F.Y(D.hi)); ctx.restore(); rec.band = [D.lo, D.hi]; }
    var bw = b.w / B;
    D.counts.forEach(function (c, i) { var out = c < D.lo || c > D.hi; ctx.save(); ctx.fillStyle = out ? C.flag : C.accent; ctx.globalAlpha = 0.8;
      ctx.fillRect(b.x + i * bw + bw * 0.12, F.Y(c), bw * 0.76, F.Y(0) - F.Y(c)); ctx.restore(); rec.bars.push(c); });
    line(ctx, [[b.x, F.Y(D.mean)], [b.x + b.w, F.Y(D.mean)]], C.muted, 1, [3, 3]);
    return rec;
  }
  // SBC: the ECDF of the rank fractions minus the uniform, with the simultaneous band +-eps
  function ecdfDiff(ctx, W, H, D, C, o, b0) {
    var rec = { kind: 'ecdf', axes: [] }, b = b0 || box(W, H, false), lim = D.lim;
    var yt = [-D.tick, 0, D.tick];
    var F = frame(ctx, C, b, { x0: 0, x1: 1, y0: -lim, y1: lim, xt: [0, 0.5, 1], xs: 0.5, yt: yt, ys: D.tick, xlab: D.xlab, ylab: D.ylab }, rec);
    clipBox(ctx, b);
    if (o.band) { ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.14; ctx.fillRect(b.x + 1, F.Y(D.eps), b.w, F.Y(-D.eps) - F.Y(D.eps)); ctx.restore(); rec.band = D.eps; }
    line(ctx, [[b.x, F.Y(0)], [b.x + b.w, F.Y(0)]], C.muted, 1, [3, 3]);
    line(ctx, D.steps.map(function (p) { return [F.X(p[0]), F.Y(p[1])]; }), D.out ? C.flag : C.accent, D.out ? 1.8 : 1.4);
    ctx.restore(); rec.max = D.maxAbs; return rec;
  }
  // the small multiples of every parameter: one mini plot each, a shared y scale, the axis once per row and column
  function multiples(ctx, W, H, D, C, o) {
    var rec = { kind: 'multiples', axes: [], cells: [] }, n = D.cells.length, L = 46, Bm = 26, T = 6;
    var rowsMax = Math.max(1, Math.floor((H - T - Bm) / 50)), cols = Math.max(Math.ceil(n / rowsMax), Math.min(12, Math.floor((W - L - 8) / 76))), rows = Math.ceil(n / cols);
    var cw = (W - L - 8) / cols, ch = (H - T - Bm) / rows, hits = [];
    D.cells.forEach(function (c, i) {
      var r = Math.floor(i / cols), k = i % cols, bx = { x: L + k * cw + 6, y: T + r * ch + 16, w: cw - 12, h: Math.max(14, ch - 24) };
      var sel = c.sel, col = c.out ? C.flag : C.ink;
      txt(ctx, C, c.label + (c.out ? ' *' : ''), bx.x, bx.y - 4, 'left', 'alphabetic', col, 10, c.out || sel);
      if (sel) { ctx.save(); ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.strokeRect(bx.x - 4.5, bx.y - 15.5, bx.w + 9, bx.h + 19); ctx.restore(); }
      ctx.save(); ctx.strokeStyle = C.hair2; ctx.lineWidth = 1; ctx.strokeRect(bx.x + 0.5, bx.y + 0.5, bx.w, bx.h); ctx.restore();
      if (D.mode === 'hist') {
        var Bn = c.counts.length, mx = D.ymax, bw = bx.w / Bn, Yh = function (v) { return bx.y + bx.h - v / mx * bx.h; };
        ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.14; ctx.fillRect(bx.x + 1, Yh(D.hi), bx.w - 1, Yh(D.lo) - Yh(D.hi)); ctx.restore();
        c.counts.forEach(function (v, j) { ctx.save(); ctx.fillStyle = c.out ? C.flag : C.accent; ctx.globalAlpha = 0.75; ctx.fillRect(bx.x + j * bw + bw * 0.12, Yh(Math.min(v, mx)), bw * 0.76, Yh(0) - Yh(Math.min(v, mx))); ctx.restore(); });
        if (k === 0) [0, D.mean, D.ymaxTick].forEach(function (v) { txt(ctx, C, String(Math.round(v)), L - 6 + 0, Yh(v), 'right', 'middle', C.muted, 9.5); });
      } else {
        var lim = D.lim, Ye = function (v) { return bx.y + bx.h / 2 - v / lim * bx.h / 2; }, Xe = function (u) { return bx.x + u * bx.w; };
        ctx.save(); ctx.fillStyle = C.muted; ctx.globalAlpha = 0.14; ctx.fillRect(bx.x + 1, Ye(D.eps), bx.w - 1, Ye(-D.eps) - Ye(D.eps)); ctx.restore();
        line(ctx, [[bx.x, Ye(0)], [bx.x + bx.w, Ye(0)]], C.muted, 1, [2, 2]);
        ctx.save(); ctx.beginPath(); ctx.rect(bx.x, bx.y, bx.w, bx.h); ctx.clip();
        line(ctx, c.steps.map(function (p) { return [Xe(p[0]), Ye(p[1])]; }), c.out ? C.flag : C.accent, c.out ? 1.6 : 1.2); ctx.restore();
        if (k === 0) [-D.tick, 0, D.tick].forEach(function (v) { txt(ctx, C, fmt(v, D.tick), L - 6, Ye(v), 'right', 'middle', C.muted, 9.5); });
      }
      if (r === rows - 1 || i + cols >= n) { txt(ctx, C, '0', bx.x, bx.y + bx.h + 3, 'left', 'top', C.muted, 9.5); txt(ctx, C, '1', bx.x + bx.w, bx.y + bx.h + 3, 'right', 'top', C.muted, 9.5); }
      hits.push({ x: bx.x - 4, y: bx.y - 16, w: bx.w + 8, h: bx.h + 20, k: c.k }); rec.cells.push({ k: c.k, out: !!c.out });
    });
    rec.axes.push({ dir: 'y', ticks: D.mode === 'hist' ? ['0', String(Math.round(D.mean)), String(Math.round(D.ymaxTick))] : [fmt(-D.tick, D.tick), '0', fmt(D.tick, D.tick)], label: D.ylab },
      { dir: 'x', ticks: ['0', '1'], label: D.xlab });
    txt(ctx, C, D.xlab, W - 8, H - 4, 'right', 'alphabetic', C.ink);
    rec.hits = hits; rec.cols = cols; return rec;
  }
  // parameter recovery: the posterior median against the true value, with the interval, on the 1:1 line
  function recovery(ctx, W, H, D, C, o) {
    var rec = { kind: 'recovery', axes: [], n: D.t.length }, b = box(W, H, true);
    var F = frame(ctx, C, b, { x0: 0, x1: 1, y0: 0, y1: 1, xt: T01, yt: T01, xs: 0.25, ys: 0.25, xlab: D.xlab, ylab: D.ylab }, rec);
    clipBox(ctx, b);
    line(ctx, [[F.X(0), F.Y(0)], [F.X(1), F.Y(1)]], C.muted, 1, [4, 3]);
    if (o.intervals) D.t.forEach(function (t, i) { line(ctx, [[F.X(t), F.Y(D.lo[i])], [F.X(t), F.Y(D.hi[i])]], C.muted, 1, null, 0.28); });
    D.t.forEach(function (t, i) { dot(ctx, F.X(t), F.Y(D.med[i]), 1.8, C.accent, 0.8); });
    ctx.restore(); return rec;
  }
  // contraction per parameter: a dot (the mean contraction) and a line (10th to 90th percentile over the observations)
  function contraction(ctx, W, H, D, C, o) {
    var rec = { kind: 'contraction', axes: [], order: D.order.slice() }, b = box(W, H, false), n = D.order.length;
    var y0 = Math.min(0, Math.floor(Math.min.apply(null, D.p10) * 4) / 4), yt = nice(y0, 1, 4);
    var F = frame(ctx, C, b, { x0: 0, x1: n, y0: y0, y1: 1, xt: D.order.map(function (k, i) { return i + 0.5; }), xcat: D.order.map(function (k, i) { return n > 16 && b.w / n < 15 && i % 2 ? '' : String(k + 1); }),
      yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: 'contraction', xpx: 9.5 }, rec);
    line(ctx, [[b.x, F.Y(D.thr)], [b.x + b.w, F.Y(D.thr)]], C.muted, 1, [3, 3]);
    D.order.forEach(function (k, i) { var x = F.X(i + 0.5), low = D.c[k] < D.thr;
      line(ctx, [[x, F.Y(Math.max(y0, D.p10[k]))], [x, F.Y(Math.min(1, D.p90[k]))]], C.muted, 1.2, null, 0.6);
      dot(ctx, x, F.Y(D.c[k]), 3, low ? C.muted : C.accent, 1, low ? 1 : 0); });
    return rec;
  }
  // local P-P plots at chosen observations: the local coverage against the level, with the band of k neighbours
  function local(ctx, W, H, D, C, o) {
    var rec = { kind: 'local', axes: [], obs: [] }, n = D.obs.length, gap = 16, cw = (W - 8) / n;
    D.obs.forEach(function (ob, j) {
      var s = Math.max(40, Math.min(cw - 50, H - 62)), b = { x: 4 + j * cw + 38 + Math.max(0, (cw - 50 - s) / 2), y: 32, w: s, h: s };
      txt(ctx, C, ob.title, b.x, 14, 'left', 'alphabetic', ob.inside ? C.ink : C.flag, 10.5, true);
      var F = frame(ctx, C, b, { x0: 0, x1: 1, y0: 0, y1: 1, xt: [0, 0.5, 1], yt: [0, 0.5, 1], xs: 0.5, ys: 0.5, xlab: j === n - 1 ? D.xlab : '', ylab: '' }, rec);
      if (o.band) poly(ctx, D.grid.map(function (g, i) { return [F.X(g), F.Y(D.hi[i])]; }).concat(D.grid.slice().reverse().map(function (g, i) { var q = D.grid.length - 1 - i; return [F.X(g), F.Y(D.lo[q])]; })), C.muted, 0.14);
      line(ctx, [[F.X(0), F.Y(0)], [F.X(1), F.Y(1)]], C.muted, 1, [4, 3]);
      line(ctx, D.grid.map(function (g, i) { return [F.X(g), F.Y(ob.rhat[i])]; }), ob.inside ? C.accent : C.flag, 1.4);
      D.grid.forEach(function (g, i) { dot(ctx, F.X(g), F.Y(ob.rhat[i]), 2.2, ob.inside ? C.accent : C.flag, 1); });
      rec.obs.push({ inside: ob.inside });
    });
    rec.axes[1].label = D.ylab; txt(ctx, C, D.ylab, 4, H - 4, 'left', 'alphabetic', C.ink);
    return rec;
  }
  // held-out log-probability per network: each observation a dot in its row, the mean a bar with its value
  function strips(ctx, W, H, D, C, o) {
    var rec = { kind: 'strips', axes: [], rows: [] }, b = box(W, H, false); b.x = 66; b.w = W - 66 - 54;
    var lo = D.lo, hi = D.hi, xt = nice(lo, hi, 4), n = D.rows.length;
    var F = frame(ctx, C, b, { x0: lo, x1: hi, y0: 0, y1: n, xt: xt, xs: xt[1] - xt[0], yt: D.rows.map(function (r, i) { return n - i - 0.5; }), ycat: D.rows.map(function (r) { return r.label; }), xlab: D.xlab, ylab: D.ylab, ylabIn: 60 }, rec);
    D.rows.forEach(function (r, i) { var yc = F.Y(n - i - 0.5), hh = Math.min(14, b.h / n * 0.32);
      if (o.dots) r.v.forEach(function (v, j) { var jit = (((j * 2654435761) >>> 0) % 1000) / 1000 - 0.5; if (v >= lo && v <= hi) dot(ctx, F.X(v), yc + jit * 2 * hh, 1.2, C.muted, 0.45); });
      line(ctx, [[F.X(r.mean), yc - hh - 3], [F.X(r.mean), yc + hh + 3]], r.ens ? C.accent : C.ink, 2.2);
      txt(ctx, C, r.meanLabel, b.x + b.w + 6, yc, 'left', 'middle', C.ink, 10); rec.rows.push(r.mean); });
    return rec;
  }
  // training and validation curves per network, with the epoch the validation loss was lowest
  function curves(ctx, W, H, D, C, o) {
    var rec = { kind: 'curves', axes: [] }, b = box(W, H, false), yt = niceCover(D.lo, D.hi, 4);
    var F = frame(ctx, C, b, { x0: 1, x1: D.epochs, y0: yt[0], y1: yt[yt.length - 1], xt: nice(1, D.epochs, 4).filter(function (v) { return v >= 1; }), xs: 10, yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: D.ylab }, rec);
    clipBox(ctx, b);
    D.members.forEach(function (m) {
      if (o.train) line(ctx, m.train.map(function (v, i) { return [F.X(i + 1), F.Y(v)]; }), C.muted, 1, [3, 3], 0.8);
      line(ctx, m.val.map(function (v, i) { return [F.X(i + 1), F.Y(v)]; }), m.col, 1.3, m.dash);
      dot(ctx, F.X(m.best), F.Y(m.val[m.best - 1]), 3, m.col, 1, 3);
    });
    ctx.restore(); return rec;
  }
  // the search's trials: the objective of each trial against its index, the refitted trial a diamond
  function trials(ctx, W, H, D, C, o) {
    var rec = { kind: 'trials', axes: [] }, b = box(W, H, false), yt = niceCover(D.lo, D.hi, 4), n = D.obj.length;
    var F = frame(ctx, C, b, { x0: 0.5, x1: n + 0.5, y0: yt[0], y1: yt[yt.length - 1], xt: [1].concat(nice(0, n, 4).filter(function (v) { return v >= 10; })), xs: 10, yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: D.ylab }, rec);
    D.obj.forEach(function (v, i) { if (i + 1 !== D.refit) dot(ctx, F.X(i + 1), F.Y(v), 2.2, C.ink, 0.55); });
    dot(ctx, F.X(D.refit), F.Y(D.obj[D.refit - 1]), 4.2, C.accent, 1, 3);
    rec.refit = D.refit; return rec;
  }
  // the embedding's spectrum: the share of variance of each principal direction, its cumulative sum, the effective rank
  function spectrum(ctx, W, H, D, C, o) {
    var rec = { kind: 'spectrum', axes: [] }, b = box(W, H, false), n = D.ev.length;
    var F = frame(ctx, C, b, { x0: 0.5, x1: n + 0.5, y0: 0, y1: 1, xt: [1].concat(nice(0, n, 4).filter(function (v) { return v >= 5; })), xs: 5, yt: T01, ys: 0.25, xlab: D.xlab, ylab: D.ylab }, rec);
    if (o.cumulative) { var cum = 0; line(ctx, D.ev.map(function (v, i) { cum += v; return [F.X(i + 1), F.Y(cum)]; }), C.muted, 1.2); }
    D.ev.forEach(function (v, i) { line(ctx, [[F.X(i + 1), F.Y(0)], [F.X(i + 1), F.Y(v)]], C.accent, 1.6); dot(ctx, F.X(i + 1), F.Y(v), 2, C.accent, 1); });
    var xr = F.X(D.reff); line(ctx, [[xr, b.y], [xr, b.y + b.h]], C.ink, 1, [2, 3]);
    var right = xr > b.x + b.w * 0.6; txt(ctx, C, D.reffLabel, right ? xr - 4 : xr + 4, b.y + b.h * 0.5, right ? 'right' : 'left', 'middle', C.ink, 10);
    return rec;
  }
  // the embedding of the held-out simulations in its principal plane, coloured by class (hue and shape) or by a parameter
  function embedding(ctx, W, H, D, C, o) {
    var rec = { kind: 'embedding', axes: [], n: D.pts.length }, b = box(W, H, true);
    var xt = nice(D.xlo, D.xhi, 3), yt = nice(D.ylo, D.yhi, 3);
    var F = frame(ctx, C, b, { x0: D.xlo, x1: D.xhi, y0: D.ylo, y1: D.yhi, xt: xt, xs: xt[1] - xt[0], yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: D.ylab }, rec);
    clipBox(ctx, b);
    D.pts.forEach(function (p) { dot(ctx, F.X(p[0]), F.Y(p[1]), 2.4, p[2], 0.85, p[3]); });
    ctx.restore(); return rec;
  }
  // the information spectrum: the generalised eigenvalues, sorted, against the threshold
  function eigen(ctx, W, H, D, C, o) {
    var rec = { kind: 'eigen', axes: [] }, b = box(W, H, false), n = D.eig.length, top = Math.max(1, Math.ceil(Math.max.apply(null, D.eig) * 4) / 4), yt = nice(0, top, 4);
    while (yt[yt.length - 1] < top - 1e-9) yt.push(yt[yt.length - 1] + (yt[1] - yt[0]));
    var F = frame(ctx, C, b, { x0: 0.5, x1: n + 0.5, y0: 0, y1: yt[yt.length - 1], xt: [1].concat(nice(0, n, 4).filter(function (v) { return v >= 5; })), xs: 5, yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: D.ylab }, rec);
    if (o.threshold) line(ctx, [[b.x, F.Y(D.thr)], [b.x + b.w, F.Y(D.thr)]], C.muted, 1, [3, 3]);
    D.eig.forEach(function (v, i) { var lo = v <= D.thr; line(ctx, [[F.X(i + 1), F.Y(0)], [F.X(i + 1), F.Y(v)]], lo ? C.muted : C.accent, 1.4); dot(ctx, F.X(i + 1), F.Y(v), 2.2, lo ? C.muted : C.accent, 1, lo ? 1 : 0); });
    return rec;
  }
  // replicate consistency: the histogram of log10(T / p_eff) over the pairs, the target at 0 and the median
  function ratioHist(ctx, W, H, D, C, o) {
    var rec = { kind: 'ratiohist', axes: [], counts: D.counts.slice() }, b = box(W, H, false), mx = Math.max.apply(null, D.counts), yt = nice(0, mx * 1.1, 3);
    var F = frame(ctx, C, b, { x0: D.lo, x1: D.hi, y0: 0, y1: yt[yt.length - 1], xt: nice(D.lo, D.hi, 4), xs: 0.5, yt: yt, ys: yt[1] - yt[0], xlab: D.xlab, ylab: 'pairs' }, rec);
    var bw = (D.hi - D.lo) / D.counts.length;
    D.counts.forEach(function (c, i) { ctx.save(); ctx.fillStyle = C.accent; ctx.globalAlpha = 0.75; ctx.fillRect(F.X(D.lo + i * bw) + 1, F.Y(c), F.X(D.lo + (i + 1) * bw) - F.X(D.lo + i * bw) - 2, F.Y(0) - F.Y(c)); ctx.restore(); });
    line(ctx, [[F.X(0), b.y], [F.X(0), b.y + b.h]], C.ink, 1, [4, 3]);
    if (o.median) { line(ctx, [[F.X(D.median), b.y], [F.X(D.median), b.y + b.h]], D.ok ? C.accent : C.flag, 2); txt(ctx, C, D.medianLabel, b.x + b.w, b.y + 4, 'right', 'top', C.ink, 10); }
    return rec;
  }
  return { curve: curve, rankHist: rankHist, ecdfDiff: ecdfDiff, multiples: multiples, recovery: recovery, contraction: contraction, local: local,
           strips: strips, curves: curves, setVisible: setVisible, trials: trials, spectrum: spectrum, embedding: embedding, eigen: eigen, ratioHist: ratioHist, nice: nice, fmt: fmt, MARGIN: MARGIN };
}
if (typeof module !== 'undefined') module.exports = { diagDraw: diagDraw };
