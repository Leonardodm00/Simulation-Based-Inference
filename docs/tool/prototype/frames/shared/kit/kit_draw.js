// The kit's drawing helpers (contract GD0, GD2, GD9, V8.1): one look for every layout. Canvas 2-D only; colour only
// (no marker shapes, no dash patterns for series). Every helper draws into a rectangle in CSS pixels (the kit has set
// the device-pixel transform), records each axis it draws in ctx.kitAxes (the kit's check asserts V8.1 on them:
// a line, at least three tick labels, a quantity and its unit) and returns hit regions [{x0, y0, x1, y1, text, id}]
// for the kit's hover and focus text.
// S is the state the kit passes to a panel's draw: S.C the colours (ink, muted, line, hair, surface, accent, ...),
// S.C.cat(n) the categorical set for n things, S.C.seq(t) and S.C.div(t) the ramps (t in 0..1), S.font the family.
// Usage: var D = kitDraw(); D.hist(ctx, rect, S, {...}).
function kitDraw() {
  var D = {};
  function num(v) { return typeof v === 'number' && isFinite(v); }
  D.font = function (S, px, bold) { return (bold ? 'bold ' : '') + (px || 11) + 'px ' + (S.font || 'Lato') + ', sans-serif'; };
  D.mono = function (px) { return (px || 10.5) + 'px "JetBrains Mono", ui-monospace, monospace'; };
  // nice ticks: at least three inside [lo, hi]
  D.ticks = function (lo, hi, want) {
    if (!(hi > lo)) { hi = lo + 1; }
    var n = want || 5, span = hi - lo, step = Math.pow(10, Math.floor(Math.log10(span / n))), f = span / n / step;
    step *= f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10;
    var out = [], a = Math.ceil(lo / step - 1e-9) * step;
    for (var v = a; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
    if (out.length < 3) { step /= 2; out = []; a = Math.ceil(lo / step - 1e-9) * step; for (v = a; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v); }
    if (out.length < 3) out = [lo, (lo + hi) / 2, hi];
    return out;
  };
  // a tick's label: as many decimals as the tick step needs (0.25 -> 2, 0.5 -> 1, 5 -> 0), the same for every tick of
  // an axis; scientific form when the step is below 0.001 or the values reach 1e6
  D.decimals = function (step) { step = Math.abs(step); if (!(step > 0) || !isFinite(step)) return 0;
    for (var d = 0; d <= 6; d++) { var x = step * Math.pow(10, d); if (Math.abs(x - Math.round(x)) < 1e-6 * Math.max(1, x)) return d; } return 6; };
  D.fmt = function (v, ticks) {
    var st = ticks && ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 0, mx = ticks && ticks.length ? Math.max.apply(null, ticks.map(Math.abs)) : Math.abs(v);
    if (st > 0 && (st < 1e-3 || mx >= 1e6)) { var e = Math.floor(Math.log10(Math.max(mx, st))), dm = Math.min(4, D.decimals(st / Math.pow(10, e))); return v === 0 ? '0' : v.toExponential(dm).replace('e+', 'e').replace(/-/g, '\u2212'); }
    var s = v.toFixed(st > 0 ? D.decimals(st) : (Math.abs(v) >= 100 || v === Math.round(v) ? 0 : 2)); if (/^-0(\.0*)?$/.test(s)) s = s.slice(1); return s.replace(/^-/, '\u2212');
  };
  // the ONE formatter of the frames (D-246 U7), exported to layouts as kit.fmt
  D.fmtx = {
    minus: function (s) { return String(s).replace(/(^|[\s(\[])-(?=\d)/g, '$1\u2212'); },
    num: function (v, dec) { if (!isFinite(v)) return String(v); var s = Number(v).toFixed(dec === undefined ? D.decimals(Math.abs(v)) : dec); if (/^-0(\.0*)?$/.test(s)) s = s.slice(1); return s.replace(/^-/, '\u2212'); },
    unit: function (u) { return String(u || '').replace(/(^|[^A-Za-z])u(?=[sVAm]\b|Hz\b)/g, '$1\u00b5').replace(/\bmicro/g, '\u00b5'); },
    span: function (a, b, unit) { return D.fmtx.num(a, 2) + ' \u2013 ' + D.fmtx.num(b, 2) + (unit ? ' ' + D.fmtx.unit(unit) : ''); },
    range: function (a, b, unit, dec) { return D.fmtx.num(a, dec) + ' \u2013 ' + D.fmtx.num(b, dec) + (unit ? ' ' + D.fmtx.unit(unit) : ''); },
    pct: function (x, dec) { return D.fmtx.num(100 * x, dec === undefined ? 1 : dec) + ' %'; },
    level: function (x) { return D.fmtx.num(100 * x, D.decimals(100 * x)) + ' %'; },
    alpha: function (x) { return D.fmtx.num(x, Math.max(2, D.decimals(x))); },
    axis: function (q, unit) { q = String(q || ''); if (/^[A-Z][a-z]/.test(q)) q = q.charAt(0).toLowerCase() + q.slice(1); return unit ? q + ', ' + D.fmtx.unit(unit) : q; }
  };
  // text with _{sub} and ^{sup}, drawn on a canvas as the information panels write it (U7); returns its width
  D.rich = function (ctx, t, x, y, align) { var parts = [], re = /([_^])\{([^}]*)\}/g, m, last = 0; t = String(t);
    while ((m = re.exec(t)) !== null) { if (m.index > last) parts.push([t.slice(last, m.index), 0]); parts.push([m[2], m[1] === '_' ? 1 : -1]); last = re.lastIndex; } if (last < t.length) parts.push([t.slice(last), 0]);
    if (parts.length === 1 && !parts[0][1]) { ctx.textAlign = align || 'left'; ctx.fillText(t, x, y); return ctx.measureText(t).width; }
    var f0 = ctx.font, px = parseFloat((/(\d+(\.\d+)?)px/.exec(f0) || [0, 11])[1]), small = f0.replace(/(\d+(\.\d+)?)px/, (px * 0.75).toFixed(1) + 'px'), w = 0;
    parts.forEach(function (p) { ctx.font = p[1] ? small : f0; w += ctx.measureText(p[0]).width; }); var x0 = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x; ctx.textAlign = 'left';
    parts.forEach(function (p) { ctx.font = p[1] ? small : f0; ctx.fillText(p[0], x0, y + (p[1] > 0 ? px * 0.25 : p[1] < 0 ? -px * 0.35 : 0)); x0 += ctx.measureText(p[0]).width; }); ctx.font = f0; return w; };
  D.flagged = function (S) { return S.C.flag; };
  // the plot rectangle inside r for axes with labels
  D.plot = function (r, o) { o = o || {}; return { x: r.x + (o.left || 46), y: r.y + (o.top || 20), w: Math.max(10, r.w - (o.left || 46) - (o.right || 12)), h: Math.max(10, r.h - (o.top || 20) - (o.bottom || 34)) }; };
  // axes: ax = { x: {lo, hi, name, unit, ticks?, log?, fmt?, labels?}, y: {...} }; returns {sx, sy}
  D.axes = function (ctx, p, ax, S) {
    var C = S.C, rec = { x: null, y: null };
    function lab(a) { return D.fmtx.axis(a.name, a.unit); }
    var sx = function (v) { return ax.x.log ? p.x + (Math.log10(v) - Math.log10(ax.x.lo)) / (Math.log10(ax.x.hi) - Math.log10(ax.x.lo)) * p.w : p.x + (v - ax.x.lo) / (ax.x.hi - ax.x.lo) * p.w; };
    var sy = function (v) { return ax.y.log ? p.y + p.h - (Math.log10(v) - Math.log10(ax.y.lo)) / (Math.log10(ax.y.hi) - Math.log10(ax.y.lo)) * p.h : p.y + p.h - (v - ax.y.lo) / (ax.y.hi - ax.y.lo) * p.h; };
    ctx.save(); ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.fillStyle = C.muted; ctx.font = D.mono(10);
    if (ax.x) { var xt = ax.x.labels ? ax.x.labels.map(function (q) { return q.v; }) : (ax.x.ticks || (ax.x.log ? D.logTicks(ax.x.lo, ax.x.hi) : D.ticks(ax.x.lo, ax.x.hi, Math.max(3, Math.min(7, Math.floor(p.w / 70))))));
      ctx.beginPath(); ctx.moveTo(p.x, p.y + p.h + 0.5); ctx.lineTo(p.x + p.w, p.y + p.h + 0.5); ctx.stroke();
      ctx.textAlign = 'center'; ctx.textBaseline = 'top'; var lastR = -1e9, shown = [];
      xt.forEach(function (v, i) { var x = sx(v); if (x < p.x - 0.5 || x > p.x + p.w + 0.5) return; ctx.beginPath(); ctx.moveTo(x, p.y + p.h); ctx.lineTo(x, p.y + p.h + 4); ctx.stroke();
        var s = ax.x.labels ? ax.x.labels[i].t : (ax.x.fmt ? ax.x.fmt(v) : D.fmt(v, xt)), w = ctx.measureText(s).width; if (x - w / 2 < lastR + 4) return; ctx.fillText(s, x, p.y + p.h + 6); lastR = x + w / 2; shown.push(s); });
      ctx.font = D.font(S, 10.5); D.rich(ctx, lab(ax.x), p.x + p.w, p.y + p.h + 19, 'right');
      rec.x = { name: ax.x.name, unit: ax.x.unit || '', ticks: shown, line: true }; ctx.font = D.mono(10); }
    if (ax.y) { var yt = ax.y.ticks || (ax.y.log ? D.logTicks(ax.y.lo, ax.y.hi) : D.ticks(ax.y.lo, ax.y.hi, Math.max(3, Math.min(6, Math.floor(p.h / 34)))));
      ctx.beginPath(); ctx.moveTo(p.x - 0.5, p.y); ctx.lineTo(p.x - 0.5, p.y + p.h); ctx.stroke();
      ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; var lastT = 1e9, shownY = [];
      yt.forEach(function (v) { var y = sy(v); if (y < p.y - 0.5 || y > p.y + p.h + 0.5) return; ctx.beginPath(); ctx.moveTo(p.x - 4, y); ctx.lineTo(p.x, y); ctx.stroke();
        if (y + 6 > lastT) return; var s = ax.y.fmt ? ax.y.fmt(v) : D.fmt(v, yt); ctx.fillText(s, p.x - 6, y); lastT = y - 6; shownY.push(s); });
      ctx.font = D.font(S, 10.5); ctx.textBaseline = 'alphabetic'; D.rich(ctx, lab(ax.y), p.x - 40 < 2 ? 2 : p.x - 40, p.y - 7, 'left');
      rec.y = { name: ax.y.name, unit: ax.y.unit || '', ticks: shownY, line: true }; }
    ctx.restore();
    (ctx.kitAxes = ctx.kitAxes || []).push(rec);
    return { sx: sx, sy: sy };
  };
  D.logTicks = function (lo, hi) { var out = []; for (var e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) { var v = Math.pow(10, e); if (v >= lo * 0.999 && v <= hi * 1.001) out.push(v); }
    if (out.length < 3) { out = []; for (e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) [1, 3].forEach(function (m) { var v = m * Math.pow(10, e); if (v >= lo * 0.999 && v <= hi * 1.001) out.push(v); }); }
    if (out.length < 3) out = [lo, Math.sqrt(lo * hi), hi]; return out; };
  // a histogram: o = { counts, edges, color, x: {name, unit}, y: {name, unit}?, curve?: {x: [], y: []} (on the counts' scale), ref?: {v, name} }
  D.hist = function (ctx, r, S, o) {
    var C = S.C, p = D.plot(r), n = o.counts.length, hmax = Math.max.apply(null, o.counts.concat([1])) * 1.08, hits = [];
    var A = D.axes(ctx, p, { x: { lo: o.edges[0], hi: o.edges[n], name: o.x.name, unit: o.x.unit }, y: { lo: 0, hi: hmax, name: (o.y && o.y.name) || 'count', unit: (o.y && o.y.unit) || '' } }, S);
    ctx.save(); ctx.fillStyle = o.color || C.accent; ctx.globalAlpha = 0.55;
    for (var i = 0; i < n; i++) { var x0 = A.sx(o.edges[i]), x1 = A.sx(o.edges[i + 1]), y = A.sy(o.counts[i]);
      ctx.fillRect(x0 + 0.5, y, Math.max(0.5, x1 - x0 - 1), p.y + p.h - y);
      hits.push({ x0: x0, x1: x1, y0: p.y, y1: p.y + p.h, id: 'bin' + i, text: D.fmt(o.edges[i], [o.edges[0], o.edges[1]]) + ' to ' + D.fmt(o.edges[i + 1], [o.edges[0], o.edges[1]]) + (o.x.unit ? ' ' + o.x.unit : '') + ': ' + o.counts[i] }); }
    ctx.globalAlpha = 1;
    if (o.curve) { ctx.strokeStyle = o.color || C.accent; ctx.lineWidth = 1.6; ctx.beginPath(); o.curve.x.forEach(function (x, k) { var X = A.sx(x), Y = A.sy(o.curve.y[k]); if (k) ctx.lineTo(X, Y); else ctx.moveTo(X, Y); }); ctx.stroke(); }
    if (o.ref && num(o.ref.v)) { var rx = A.sx(o.ref.v); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(rx, p.y); ctx.lineTo(rx, p.y + p.h); ctx.stroke(); }
    ctx.restore(); return hits;
  };
  // a curve with its band: o = { xs: [], ys: [], lo: [], hi: [], color, x: {name, unit}, y: {name, unit, lo?, hi?}, ref?: {y: value} }
  D.curveBand = function (ctx, r, S, o) {
    var C = S.C, p = D.plot(r), X = o.xs, lo = Math.min.apply(null, o.lo), hi = Math.max.apply(null, o.hi), pad = (hi - lo) * 0.06 || 1;
    var A = D.axes(ctx, p, { x: { lo: X[0], hi: X[X.length - 1], name: o.x.name, unit: o.x.unit }, y: { lo: o.y.lo !== undefined ? o.y.lo : lo - pad, hi: o.y.hi !== undefined ? o.y.hi : hi + pad, name: o.y.name, unit: o.y.unit } }, S);
    var col = o.color || C.accent, hits = [];
    ctx.save(); ctx.fillStyle = col; ctx.globalAlpha = 0.18; ctx.beginPath();
    X.forEach(function (x, k) { var px = A.sx(x), py = A.sy(o.hi[k]); if (k) ctx.lineTo(px, py); else ctx.moveTo(px, py); });
    for (var k = X.length - 1; k >= 0; k--) ctx.lineTo(A.sx(X[k]), A.sy(o.lo[k])); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1;
    if (o.ref && num(o.ref.y)) { ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(p.x, A.sy(o.ref.y)); ctx.lineTo(p.x + p.w, A.sy(o.ref.y)); ctx.stroke(); }
    ctx.strokeStyle = col; ctx.lineWidth = 1.7; ctx.beginPath(); X.forEach(function (x, k) { var px = A.sx(x), py = A.sy(o.ys[k]); if (k) ctx.lineTo(px, py); else ctx.moveTo(px, py); }); ctx.stroke();
    ctx.restore();
    var step = Math.max(1, Math.floor(X.length / 60));
    for (k = 0; k < X.length; k += step) { var x0 = A.sx(X[Math.max(0, k - step / 2 | 0)]), x1 = A.sx(X[Math.min(X.length - 1, k + step / 2 | 0)]);
      hits.push({ x0: x0, x1: Math.max(x0 + 2, x1), y0: p.y, y1: p.y + p.h, id: 'x' + k, text: D.fmt(X[k], [0, (X[1] - X[0]) * step]) + ' ' + (o.x.unit || '') + ': ' + D.fmt(o.ys[k], [0, (hi - lo) / 50]) + ' [' + D.fmt(o.lo[k], [0, (hi - lo) / 50]) + ', ' + D.fmt(o.hi[k], [0, (hi - lo) / 50]) + ']' }); }
    return hits;
  };
  // empirical CDFs: o = { series: [{v: [], color, name}], x: axis, ref?: 'uniform' }
  D.ecdf = function (ctx, r, S, o) {
    var C = S.C, p = D.plot(r), all = [].concat.apply([], o.series.map(function (s) { return s.v; })), lo = o.x.lo !== undefined ? o.x.lo : Math.min.apply(null, all), hi = o.x.hi !== undefined ? o.x.hi : Math.max.apply(null, all);
    var A = D.axes(ctx, p, { x: { lo: lo, hi: hi, name: o.x.name, unit: o.x.unit }, y: { lo: 0, hi: 1, name: 'cumulative fraction', unit: '' } }, S), hits = [];
    ctx.save();
    if (o.ref === 'uniform') { ctx.strokeStyle = C.muted; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(A.sx(lo), A.sy(0)); ctx.lineTo(A.sx(hi), A.sy(1)); ctx.stroke(); }
    o.series.forEach(function (s) { var v = s.v.slice().sort(function (a, b) { return a - b; }), n = v.length; ctx.strokeStyle = s.color; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(A.sx(lo), A.sy(0));
      v.forEach(function (x, i) { ctx.lineTo(A.sx(x), A.sy(i / n)); ctx.lineTo(A.sx(x), A.sy((i + 1) / n)); }); ctx.lineTo(A.sx(hi), A.sy(1)); ctx.stroke();
      hits.push({ x0: p.x, x1: p.x + p.w, y0: p.y, y1: p.y + p.h, id: s.name, text: s.name + ', n = ' + n }); });
    ctx.restore(); return hits;
  };
  // a matrix with a ramp and its colour bar: o = { m: [[]], rows: [names], cols: [names], ramp: 'div'|'seq', lo, hi, name, unit }
  D.matrix = function (ctx, r, S, o) {
    var C = S.C, nr = o.m.length, nc = o.m[0].length, barW = 64, side = Math.min((r.w - barW - 76) / nc, (r.h - 30) / nr), cell = Math.max(2, side), hits = [];
    var x0 = r.x + 70, y0 = r.y + 10 + Math.max(0, (r.h - 30 - cell * nr) / 2), gap = cell > 10 ? 1 : 0;
    function col(v) { var t = (v - o.lo) / (o.hi - o.lo); t = Math.max(0, Math.min(1, t)); return o.ramp === 'seq' ? C.seq(t) : C.div(t); }
    ctx.save();
    for (var i = 0; i < nr; i++) for (var j = 0; j < nc; j++) { ctx.fillStyle = col(o.m[i][j]); ctx.fillRect(x0 + j * cell + gap / 2, y0 + i * cell + gap / 2, cell - gap, cell - gap);
      hits.push({ x0: x0 + j * cell, x1: x0 + (j + 1) * cell, y0: y0 + i * cell, y1: y0 + (i + 1) * cell, id: i + ',' + j, text: o.rows[i] + ' / ' + o.cols[j] + ': ' + o.m[i][j].toFixed(2) }); }
    ctx.fillStyle = C.muted; ctx.font = D.font(S, 10); ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    if (cell >= 11) o.rows.forEach(function (nm, k) { ctx.fillText(nm, x0 - 5, y0 + (k + 0.5) * cell); });
    // the colour bar: quantity, unit, ends (P3)
    var bx = x0 + nc * cell + 16, bh = Math.max(40, Math.min(nr * cell, 160)), by = Math.max(r.y + 14, y0 + (nr * cell - bh) / 2), steps = 40;
    for (var s = 0; s < steps; s++) { ctx.fillStyle = col(o.hi - (s + 0.5) / steps * (o.hi - o.lo)); ctx.fillRect(bx, by + s * bh / steps, 10, bh / steps + 0.5); }
    var tk = D.ticks(o.lo, o.hi, 3);  ctx.fillStyle = C.muted; ctx.font = D.mono(10); ctx.textAlign = 'left'; var shown = [];
    var lastY = -1e9; tk.slice().reverse().forEach(function (v) { var y = by + (o.hi - v) / (o.hi - o.lo) * bh; if (y - lastY < 12) return; ctx.fillText(D.fmt(v, tk), bx + 14, y); shown.push(D.fmt(v, tk)); lastY = y; });
    ctx.font = D.font(S, 10.5); ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left'; ctx.fillText(o.unit ? o.name + ', ' + o.unit : o.name, Math.max(r.x + 4, Math.min(bx - 6, r.x + r.w - ctx.measureText(o.name).width - 4)), Math.max(r.y + 11, by - 12));
    ctx.restore();
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: null, y: { name: o.name, unit: o.unit || '', ticks: shown, line: true, colourBar: true } });
    return hits;
  };
  // interval rows: o = { rows: [{name, lo, mid, hi, color?}], x: axis, ref?: {v} }
  D.intervals = function (ctx, r, S, o) {
    var C = S.C, lw = 92, p = { x: r.x + lw, y: r.y + 8, w: Math.max(10, r.w - lw - 14), h: Math.max(10, r.h - 8 - 34) }, n = o.rows.length, hits = [];
    var lo = o.x.lo !== undefined ? o.x.lo : Math.min.apply(null, o.rows.map(function (q) { return q.lo; })), hi = o.x.hi !== undefined ? o.x.hi : Math.max.apply(null, o.rows.map(function (q) { return q.hi; }));
    var A = D.axes(ctx, p, { x: { lo: lo, hi: hi, name: o.x.name, unit: o.x.unit }, y: null }, S), rh = p.h / n;
    ctx.save(); ctx.font = D.font(S, 10.5); ctx.textBaseline = 'middle';
    if (o.ref && num(o.ref.v)) { ctx.strokeStyle = C.line; ctx.beginPath(); ctx.moveTo(A.sx(o.ref.v), p.y); ctx.lineTo(A.sx(o.ref.v), p.y + p.h); ctx.stroke(); }
    o.rows.forEach(function (q, i) { var y = p.y + (i + 0.5) * rh, c = q.color || C.accent;
      ctx.strokeStyle = c; ctx.lineWidth = Math.min(3, Math.max(1.2, rh * 0.25)); ctx.beginPath(); ctx.moveTo(A.sx(q.lo), y); ctx.lineTo(A.sx(q.hi), y); ctx.stroke();
      ctx.fillStyle = c; ctx.beginPath(); ctx.arc(A.sx(q.mid), y, Math.min(4, Math.max(2, rh * 0.3)), 0, 6.2832); ctx.fill();
      if (rh >= 10) { ctx.fillStyle = C.ink; ctx.textAlign = 'right'; ctx.fillText(q.name, p.x - 8, y); }
      hits.push({ x0: r.x, x1: r.x + r.w, y0: y - rh / 2, y1: y + rh / 2, id: q.id || q.name, text: q.name + ': ' + D.fmt(q.mid, [0, (hi - lo) / 50]) + ' [' + D.fmt(q.lo, [0, (hi - lo) / 50]) + ', ' + D.fmt(q.hi, [0, (hi - lo) / 50]) + ']' }); });
    ctx.restore(); (ctx.kitAxes[ctx.kitAxes.length - 1]).rows = n; return hits;
  };
  // small multiples: the cells' rectangles for n drawings in r, at least minW x minH each
  D.multiples = function (r, n, minW, minH) {
    var cols = Math.max(1, Math.min(n, Math.floor(r.w / (minW || 180)))), rows = Math.ceil(n / cols), w = r.w / cols, h = Math.max(minH || 120, r.h / rows), out = [];
    for (var i = 0; i < n; i++) out.push({ x: r.x + (i % cols) * w, y: r.y + Math.floor(i / cols) * h, w: w, h: h });
    return out;
  };
  // a Gaussian kernel density on a grid (Scott's bandwidth unless given)
  D.kde = function (v, lo, hi, n, bw) {
    var m = v.length, mu = v.reduce(function (s, x) { return s + x; }, 0) / m, sd = Math.sqrt(v.reduce(function (s, x) { return s + (x - mu) * (x - mu); }, 0) / Math.max(1, m - 1)) || (hi - lo) / 10;
    var h = bw || 1.06 * sd * Math.pow(m, -0.2), xs = [], ys = [];
    for (var i = 0; i < n; i++) { var x = lo + (hi - lo) * i / (n - 1), s = 0; for (var k = 0; k < m; k++) { var z = (x - v[k]) / h; s += Math.exp(-0.5 * z * z); } xs.push(x); ys.push(s / (m * h * 2.5066283)); }
    return { x: xs, y: ys, bw: h };
  };
  return D;
}
if (typeof module !== 'undefined') module.exports = { kitDraw: kitDraw };
