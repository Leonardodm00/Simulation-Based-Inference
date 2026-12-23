// The kit's n-dimensional view (contract GD10): points and paths in a reduced space shown in 1, 2 or 3 dimensions on a
// 2-D canvas (no WebGL). One component for every layout: PCA, the contrast plane, t-SNE, the dynamics' space, and the
// fields drawn over them (the witness, the null-referenced map, a density).
//   1D: the distribution along the chosen axis: the points as a strip, each group as its density, the simulated
//       density and the field's profile (the field averaged over the other shown axis); zoom and pan along it.
//   2D: the plane; wheel zoom about the pointer, drag to pan, Shift+drag a rectangle to select.
//   3D: an orthographic projection of the cube of the three shown axes (each scaled to [-1, 1]); drag to orbit,
//       Alt+drag (or the middle button) to pan, wheel zoom, Shift+drag a rectangle to select; depth shown by size and
//       fade; the field and the simulated density lie on the FLOOR, the plane of the first two shown axes, under the
//       points (the kit's choice between "the plane" and "slices": the plane).
// Selection, highlighting and the link with the time navigator work in every dimension: points carry ids and,
// optionally, a time interval [t0, t1]; spec.sel and spec.hov are the kit's selection and hovered id; spec.win the
// navigator's range (points outside it fade); spec.play the playback time (the path's moving marker).
// Usage: var V = kitView(kitDraw()); var out = V.draw(ctx, {w, h}, spec, cam, S); out.proj (projected points),
// V.nearest(out.proj, x, y), V.inRect(out.proj, rect), V.drag(cam, mode, dx, dy), V.wheel(cam, x, y, dy, size).
// spec = { comps: ['PC1', ...], held: [0.41, ...] | null, pts: [{c: [..], g, id, name, t0?, t1?}], groups: [{name, color}],
//   density?: {c: [[..], ...], name}, field?: {comps: [i, j], x0, x1, y0, y1, nx, ny, v: [row-major ny x nx], name, unit, ramp: 'seq'|'div', lo, hi, sim},   (a field that is not 'div' is a density of simulations: drawn with C.sim, the ramp of role.simulations; sim: false for another sequential quantity)
//   paths?: [{c: [[..]], t: [..], name, color: 'time' | '#hex'}], play?: t, tail?: seconds, win?: [a, b], sel: {id: true}, hov: id, key: string }
function kitView(D) {
  var V = {}, cache = {};
  // the reveal mode: the user's choice (spec.revealMode), else the path's own ('trail' or 'hide' -> trail; 'shadow', 'dim', true -> shadow)
  V.revealMode = function (pa, spec) { var m = spec.revealMode || pa.reveal; return m === 'trail' || m === 'hide' ? 'trail' : 'shadow'; };
  V.defCam = function (dim, ax) { return { dim: dim, ax: (ax || [0, 1, 2]).slice(), z: 1, px: 0, py: 0, yaw: 0.62, pitch: 0.42 }; };
  V.isDefault = function (cam) { return Math.abs(cam.z - 1) < 1e-6 && !cam.px && !cam.py && Math.abs(cam.yaw - 0.62) < 1e-6 && Math.abs(cam.pitch - 0.42) < 1e-6; };
  V.axisName = function (spec, i) { var h = spec.held && spec.held[i]; return (spec.comps[i] || ('component ' + (i + 1))) + (typeof h === 'number' ? ' \u00b7 ' + (100 * h).toFixed(1) + ' %' : ''); };
  // the range of each component over the points and the paths (the simulated density may reach past it: it is clipped)
  function ranges(spec) {
    var k = ek(spec) + ':r'; if (cache[k]) return cache[k];
    var n = spec.comps.length, lo = [], hi = [], i, j;
    for (i = 0; i < n; i++) { lo.push(Infinity); hi.push(-Infinity); }
    function take(c) { for (var q = 0; q < n; q++) { if (c[q] < lo[q]) lo[q] = c[q]; if (c[q] > hi[q]) hi[q] = c[q]; } }
    spec.pts.forEach(function (p) { take(p.c); });
    (spec.paths || []).forEach(function (pa) { pa.c.forEach(take); });
    // added 2026-12-02 (3): a field's extent, and the simulated density's 1st to 99th percentiles, are on screen at rest
    var F = spec.field; if (F && F.comps) { [[F.comps[0], F.x0, F.x1], [F.comps[1], F.y0, F.y1]].forEach(function (q) { if (q[0] < n) { lo[q[0]] = Math.min(lo[q[0]], q[1], q[2]); hi[q[0]] = Math.max(hi[q[0]], q[1], q[2]); } }); }
    if (spec.density && spec.density.c.length > 20) for (i = 0; i < n; i++) { var col = spec.density.c.map(function (c) { return c[i]; }).sort(function (a, b) { return a - b; }), L = col.length;
      lo[i] = Math.min(lo[i], col[Math.floor(0.01 * L)]); hi[i] = Math.max(hi[i], col[Math.ceil(0.99 * L) - 1]); }
    var m = [], s = [];
    for (i = 0; i < n; i++) { if (!(hi[i] > lo[i])) { lo[i] = -1; hi[i] = 1; } m.push((lo[i] + hi[i]) / 2); s.push((hi[i] - lo[i]) / 2 * 1.06); }
    return (cache[k] = { m: m, s: s });
  }
  V.ranges = ranges;
  // the cache's key: the layout's key and what is drawn (a field, a density), so that switching them never reads a stale cache
  function ek(spec) { if (spec._ek) return spec._ek; var F = spec.field; return (spec._ek = spec.key + '|' + (F ? [F.comps, F.x0, F.x1, F.y0, F.y1, F.nx, F.ny, F.v.length, F.name, F.lo, F.hi].join(',') : '') + '|' + (spec.density ? spec.density.c.length : 0)); }
  V.key = ek;
  // contours (added 2026-12-02 (3)): marching squares on the field's grid at the given levels (in the field's units);
  // P(ua, ub) puts a point of the normalised square on the screen; one weight, ink, no dash
  function contours(ctx, fg, N, F, P, C) { if (!F.contours || !F.contours.length) return 0; var nlev = 0;
    ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.1; ctx.globalAlpha = 0.85; ctx.beginPath();
    F.contours.forEach(function (lev) { var t = (lev - F.lo) / (F.hi - F.lo); nlev++;
      for (var iy = 0; iy < N - 1; iy++) for (var ix = 0; ix < N - 1; ix++) { var a = fg[iy * N + ix], b = fg[iy * N + ix + 1], c = fg[(iy + 1) * N + ix + 1], d = fg[(iy + 1) * N + ix];
        if (a === null || b === null || c === null || d === null) continue;
        var pts = [], E = [[a, b, 0, 0, 1, 0], [b, c, 1, 0, 1, 1], [c, d, 1, 1, 0, 1], [d, a, 0, 1, 0, 0]];
        E.forEach(function (e) { if ((e[0] - t) * (e[1] - t) < 0) { var f = (t - e[0]) / (e[1] - e[0]); pts.push([ix + e[2] + f * (e[4] - e[2]), iy + e[3] + f * (e[5] - e[3])]); } });
        for (var k = 0; k + 1 < pts.length; k += 2) { var p0 = P(-1 + 2 * (pts[k][0] + 0.5) / N, -1 + 2 * (pts[k][1] + 0.5) / N), p1 = P(-1 + 2 * (pts[k + 1][0] + 0.5) / N, -1 + 2 * (pts[k + 1][1] + 0.5) / N); ctx.moveTo(p0.x, p0.y); ctx.lineTo(p1.x, p1.y); } } });
    ctx.stroke(); ctx.restore(); return nlev; }
  function nrm(R, c, i) { return (c[i] - R.m[i]) / R.s[i]; }
  // a blurred 2-D histogram of the simulated density over the normalised square of axes a, b (N x N, max 1)
  function heat(spec, R, a, b, N) {
    var k = ek(spec) + ':h' + a + ',' + b + ',' + N; if (cache[k]) return cache[k];
    var g = new Float64Array(N * N), d = spec.density.c;
    for (var q = 0; q < d.length; q++) { var x = Math.floor((nrm(R, d[q], a) + 1) / 2 * N), y = Math.floor((nrm(R, d[q], b) + 1) / 2 * N); if (x >= 0 && x < N && y >= 0 && y < N) g[y * N + x] += 1; }
    g = blur2(g, N, N, 2.6);
    var mx = 0; for (q = 0; q < g.length; q++) if (g[q] > mx) mx = g[q]; if (mx > 0) for (q = 0; q < g.length; q++) g[q] /= mx;
    return (cache[k] = g);
  }
  function blur1(v, sig) { var r = Math.ceil(3 * sig), w = [], s = 0, i, j; for (i = -r; i <= r; i++) { w.push(Math.exp(-0.5 * i * i / (sig * sig))); s += w[w.length - 1]; }
    var out = new Float64Array(v.length); for (i = 0; i < v.length; i++) { var t = 0; for (j = -r; j <= r; j++) { var q = i + j; if (q >= 0 && q < v.length) t += v[q] * w[j + r]; } out[i] = t / s; } return out; }
  function blur2(g, nx, ny, sig) { var out = new Float64Array(g.length), row, x, y;
    for (y = 0; y < ny; y++) { row = blur1(Array.prototype.slice.call(g, y * nx, (y + 1) * nx), sig); for (x = 0; x < nx; x++) out[y * nx + x] = row[x]; }
    for (x = 0; x < nx; x++) { var col = []; for (y = 0; y < ny; y++) col.push(out[y * nx + x]); col = blur1(col, sig); for (y = 0; y < ny; y++) out[y * nx + x] = col[y]; }
    return out; }
  // a 1-D density along axis a over the normalised [-1, 1] (N bins, max 1)
  function dens1(vals, N) { var h = new Float64Array(N); vals.forEach(function (u) { var i = Math.floor((u + 1) / 2 * N); if (i >= 0 && i < N) h[i] += 1; }); h = blur1(h, N / 40);
    var mx = 0; for (var i = 0; i < N; i++) if (h[i] > mx) mx = h[i]; if (mx > 0) for (i = 0; i < N; i++) h[i] /= mx; return h; }
  // an image of N x M cells coloured by fn(t), t in 0..1 (null: transparent); null when no off-screen canvas exists
  function image(g, nx, ny, fn, alpha) {
    if (typeof document === 'undefined' || !document.createElement) return null;
    var cv = document.createElement('canvas'); if (!cv || !cv.getContext) return null; cv.width = nx; cv.height = ny;
    var c = cv.getContext('2d'); if (!c || !c.createImageData) return null; var im = c.createImageData(nx, ny);
    for (var i = 0; i < nx * ny; i++) { var t = g[i]; if (t === null || !(t >= 0)) continue; var rgb = hex(fn(Math.min(1, t))); im.data[4 * i] = rgb[0]; im.data[4 * i + 1] = rgb[1]; im.data[4 * i + 2] = rgb[2]; im.data[4 * i + 3] = Math.round(255 * (typeof alpha === 'function' ? alpha(t) : alpha)); }
    c.putImageData(im, 0, 0); return cv;
  }
  function hex(h) { if (h[0] !== '#') { var m = /(\d+)\D+(\d+)\D+(\d+)/.exec(h); return m ? [+m[1], +m[2], +m[3]] : [128, 128, 128]; } return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
  // the field as a grid over the normalised square of the shown axes a, b (transposed when shown the other way)
  function fieldGrid(spec, R, a, b, N) {
    var F = spec.field; if (!F) return null; var sw = F.comps[0] === b && F.comps[1] === a; if (!sw && !(F.comps[0] === a && F.comps[1] === b)) return null;
    var k = ek(spec) + ':f' + a + ',' + b + ',' + N; if (cache[k]) return cache[k];
    var g = new Array(N * N);
    for (var iy = 0; iy < N; iy++) for (var ix = 0; ix < N; ix++) {
      var ua = -1 + 2 * (ix + 0.5) / N, ub = -1 + 2 * (iy + 0.5) / N, va = R.m[a] + ua * R.s[a], vb = R.m[b] + ub * R.s[b];
      var fx = sw ? vb : va, fy = sw ? va : vb, gx = (fx - F.x0) / (F.x1 - F.x0) * F.nx - 0.5, gy = (fy - F.y0) / (F.y1 - F.y0) * F.ny - 0.5;
      if (gx < -0.5 || gy < -0.5 || gx > F.nx - 0.5 || gy > F.ny - 0.5) { g[iy * N + ix] = null; continue; }
      var x0 = Math.max(0, Math.min(F.nx - 1, Math.floor(gx))), y0 = Math.max(0, Math.min(F.ny - 1, Math.floor(gy))), x1 = Math.min(F.nx - 1, x0 + 1), y1 = Math.min(F.ny - 1, y0 + 1), tx = Math.max(0, Math.min(1, gx - x0)), ty = Math.max(0, Math.min(1, gy - y0));
      var v = (1 - ty) * ((1 - tx) * F.v[y0 * F.nx + x0] + tx * F.v[y0 * F.nx + x1]) + ty * ((1 - tx) * F.v[y1 * F.nx + x0] + tx * F.v[y1 * F.nx + x1]);
      g[iy * N + ix] = (v - F.lo) / (F.hi - F.lo); }
    return (cache[k] = g);
  }
  V.clear = function () { cache = {}; };
  // ---------------------------------------------------------------- drawing
  V.draw = function (ctx, size, spec, cam, S) {
    var C = S.C, R = ranges(spec), ax = cam.ax, out = { proj: [], hits: [], dim: cam.dim }; spec._segs = 0;
    if (cam.dim === 1) draw1(ctx, size, spec, cam, S, R, out);
    else if (cam.dim === 2) draw2(ctx, size, spec, cam, S, R, out);
    else draw3(ctx, size, spec, cam, S, R, out);
    out.pathSegs = spec._segs; return out;
  };
  function ptStyle(spec, p, C) {
    var inWin = !spec.win || p.t0 === undefined || (p.t1 >= spec.win[0] && p.t0 <= spec.win[1]);
    var sel = spec.sel && spec.sel[p.id], hov = spec.hov !== undefined && spec.hov === p.id;
    return { col: (spec.groups[p.g] || {}).color || C.accent, a: inWin ? 0.9 : 0.18, sel: sel, hov: hov };
  }
  function ring(ctx, x, y, r, C) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x, y, r + 2.2, 0, 6.2832); ctx.stroke(); }
  // a path coloured by time (the sequential ramp) or by its colour, drawn up to the playback time with a fading tail
  function path(ctx, pa, P, spec, C) {
    var n = pa.c.length, t = spec.play, tail = spec.tail, tmin = pa.t[0], tmax = pa.t[n - 1], i, hasT = typeof t === 'number';
    ctx.lineWidth = pa.width || 1.6; ctx.lineCap = 'round';
    // D-244: while playing or once the playback time was moved, a path with `reveal` is drawn in the mode the user chose
    // ('shadow': the whole window's path quiet, the recent `tail` strong, the marker; 'trail': the marker and a trail that
    // fades out, nothing else); at rest the whole path as before. The axes' range is always the whole path's.
    var mode = pa.reveal && hasT && spec.revealing ? V.revealMode(pa, spec) : null, drawn = 0;
    for (i = 1; i < n; i++) { var tt = pa.t[i], a = 0.38, inTail = hasT && tail && tt <= t && tt >= t - tail;
      if (mode === 'trail') { if (!inTail) continue; a = 0.1 + 0.9 * (1 - (t - tt) / tail); }
      else if (mode === 'shadow' && tt > t) a = 0.22;
      else if (inTail) a = 0.45 + 0.55 * (1 - (t - tt) / tail);
      if (spec.win && (tt < spec.win[0] || pa.t[i - 1] > spec.win[1])) a *= 0.35;
      ctx.globalAlpha = a; ctx.strokeStyle = pa.color === 'time' ? C.seq(0.3 + 0.7 * (tt - tmin) / Math.max(1e-9, tmax - tmin)) : pa.color;
      var p0 = P(pa.c[i - 1]), p1 = P(pa.c[i]); ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(p1.x, p1.y); ctx.stroke(); drawn++; }
    spec._segs = (spec._segs || 0) + (pa.reveal ? drawn : 0);
    ctx.globalAlpha = 1;
    if (hasT && pa.marker !== false && t >= tmin && t <= tmax) { var k = 0; while (k < n - 2 && pa.t[k + 1] < t) k++; var f = (t - pa.t[k]) / Math.max(1e-9, pa.t[k + 1] - pa.t[k]);
      var c = pa.c[k].map(function (v, q) { return v + f * (pa.c[k + 1][q] - v); }), m = P(c);
      ctx.fillStyle = C.surface; ctx.beginPath(); ctx.arc(m.x, m.y, 6, 0, 6.2832); ctx.fill(); ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(m.x, m.y, 4, 0, 6.2832); ctx.fill();
      return { x: m.x, y: m.y, t: t }; }
    return null;
  }
  function draw2(ctx, size, spec, cam, S, R, out) {
    var C = S.C, a = cam.ax[0], b = cam.ax[1], p = D.plot({ x: 0, y: 0, w: size.w, h: size.h }, { left: 50, bottom: 36, top: 20, right: 14 });
    var hx = p.w / 2 * 0.94 * cam.z, hy = p.h / 2 * 0.94 * cam.z, cx = p.x + p.w / 2 + cam.px, cy = p.y + p.h / 2 + cam.py;
    var SX = function (u) { return cx + u * hx; }, SY = function (u) { return cy - u * hy; };
    var lo0 = R.m[a] + (p.x - cx) / hx * R.s[a], hi0 = R.m[a] + (p.x + p.w - cx) / hx * R.s[a], lo1 = R.m[b] + (cy - p.y - p.h) / hy * R.s[b], hi1 = R.m[b] + (cy - p.y) / hy * R.s[b];
    ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip();
    // layers under the points: the field, then the simulated density
    var N = 72, fg = fieldGrid(spec, R, a, b, N);
    if (fg) { var F = spec.field, im = image(fg, N, N, F.ramp === 'div' ? C.div : F.sim === false ? C.seq : C.sim, 0.78); if (im) { ctx.save(); ctx.imageSmoothingEnabled = true; ctx.setTransform(S.dpr * 2 * hx / N, 0, 0, -S.dpr * 2 * hy / N, S.dpr * SX(-1), S.dpr * SY(-1)); ctx.drawImage(im, 0, 0); ctx.restore(); } out.field = true; }
    var contourLater = fg ? function () { out.contours = contours(ctx, fg, N, spec.field, function (ua, ub) { return { x: SX(ua), y: SY(ub) }; }, C); } : null;
    if (spec.density) { var hg = heat(spec, R, a, b, 64), im2 = image(hg, 64, 64, C.sim, function (t) { return t < 0.02 ? 0 : 0.15 + 0.5 * t; }); if (im2) { ctx.save(); ctx.setTransform(S.dpr * 2 * hx / 64, 0, 0, -S.dpr * 2 * hy / 64, S.dpr * SX(-1), S.dpr * SY(-1)); ctx.drawImage(im2, 0, 0); ctx.restore(); } out.density = true; }
    if (contourLater) contourLater();
    var P = function (c) { return { x: SX(nrm(R, c, a)), y: SY(nrm(R, c, b)) }; };
    (spec.paths || []).forEach(function (pa) { var m = path(ctx, pa, P, spec, C); if (m) out.marker = m; });
    var front = [];
    spec.pts.forEach(function (q) { var st = ptStyle(spec, q, C), xy = P(q.c), r = st.hov ? 4.6 : 3.4;
      out.proj.push({ id: q.id, x: xy.x, y: xy.y, r: r, d: 0, name: q.name });
      if (st.sel || st.hov) { front.push([q, st, xy, r]); return; }
      ctx.globalAlpha = st.a; ctx.fillStyle = st.col; ctx.beginPath(); ctx.arc(xy.x, xy.y, r, 0, 6.2832); ctx.fill(); });
    front.forEach(function (f) { ctx.globalAlpha = 1; ctx.fillStyle = f[1].col; ctx.beginPath(); ctx.arc(f[2].x, f[2].y, f[3], 0, 6.2832); ctx.fill(); ring(ctx, f[2].x, f[2].y, f[3], C); });
    ctx.restore(); ctx.globalAlpha = 1;
    D.axes(ctx, p, { x: { lo: lo0, hi: hi0, name: V.axisName(spec, a), unit: '' }, y: { lo: lo1, hi: hi1, name: V.axisName(spec, b), unit: '' } }, S);
    out.plot = p;
  }
  function draw1(ctx, size, spec, cam, S, R, out) {
    var C = S.C, a = cam.ax[0], p = D.plot({ x: 0, y: 0, w: size.w, h: size.h }, { left: 50, bottom: 36, top: 20, right: 14 });
    var hx = p.w / 2 * 0.94 * cam.z, cx = p.x + p.w / 2 + cam.px, SX = function (u) { return cx + u * hx; };
    var lo0 = R.m[a] + (p.x - cx) / hx * R.s[a], hi0 = R.m[a] + (p.x + p.w - cx) / hx * R.s[a];
    var strip = Math.max(18, Math.min(60, p.h * 0.28)), dTop = p.y, dH = p.h - strip - 6, base = p.y + dH, N = 160, k;
    function U(i) { return -1 + 2 * (i + 0.5) / N; }
    ctx.save(); ctx.beginPath(); ctx.rect(p.x, p.y, p.w, p.h); ctx.clip();
    function curve(h, col, fill, alpha) { ctx.beginPath(); for (k = 0; k < N; k++) { var x = SX(U(k)), y = base - h[k] * dH * 0.92; if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
      if (fill) { ctx.lineTo(SX(U(N - 1)), base); ctx.lineTo(SX(U(0)), base); ctx.closePath(); ctx.globalAlpha = alpha; ctx.fillStyle = col; ctx.fill(); } else { ctx.globalAlpha = alpha; ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.stroke(); } }
    // the field's profile along the axis: the field averaged over the other shown axis
    if (spec.field && spec.field.comps.indexOf(a) >= 0) { var o2 = spec.field.comps[0] === a ? spec.field.comps[1] : spec.field.comps[0], fg = fieldGrid(spec, R, a, o2, N);
      if (fg) { var prof = []; for (k = 0; k < N; k++) { var s = 0, c = 0; for (var j = 0; j < N; j++) { var v = fg[j * N + k]; if (v !== null) { s += v; c++; } } prof.push(c ? s / c : null); }   // null: beyond the field's ends, no colour (15)
        ctx.globalAlpha = 0.85; for (k = 0; k < N; k++) { if (prof[k] === null) continue; ctx.fillStyle = (spec.field.ramp === 'div' ? C.div : spec.field.sim === false ? C.seq : C.sim)(Math.max(0, Math.min(1, prof[k]))); ctx.fillRect(SX(U(k)) - hx / N, base + 1, 2 * hx / N + 0.6, 4); } out.field = true; } }
    if (spec.density) { var dv = []; for (k = 0; k < spec.density.c.length; k++) dv.push(nrm(R, spec.density.c[k], a)); curve(cache[ek(spec) + ':d1' + a] || (cache[ek(spec) + ':d1' + a] = dens1(dv, N)), C.muted, true, 0.16); out.density = true; }
    spec.groups.forEach(function (g, gi) { var v = spec.pts.filter(function (q) { return q.g === gi; }).map(function (q) { return nrm(R, q.c, a); }); if (v.length < 2) return;
      var key = ek(spec) + ':g' + gi + ',' + a; curve(cache[key] || (cache[key] = dens1(v, N)), g.color, false, 0.95); });
    ctx.globalAlpha = 1; ctx.strokeStyle = C.hair2; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(p.x, base + 0.5); ctx.lineTo(p.x + p.w, base + 0.5); ctx.stroke();
    var front = [];
    spec.pts.forEach(function (q) { var st = ptStyle(spec, q, C), h = hash(q.id), x = SX(nrm(R, q.c, a)), y = base + 8 + h * (strip - 12), r = st.hov ? 4.2 : 3;
      out.proj.push({ id: q.id, x: x, y: y, r: r, d: 0, name: q.name });
      if (st.sel || st.hov) { front.push([st, x, y, r]); return; } ctx.globalAlpha = st.a; ctx.fillStyle = st.col; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill(); });
    front.forEach(function (f) { ctx.globalAlpha = 1; ctx.fillStyle = f[0].col; ctx.beginPath(); ctx.arc(f[1], f[2], f[3], 0, 6.2832); ctx.fill(); ring(ctx, f[1], f[2], f[3], C); });
    // the path's moving marker on the axis
    (spec.paths || []).forEach(function (pa) { if (typeof spec.play !== 'number' || pa.marker === false) return; var n = pa.c.length, k2 = 0; while (k2 < n - 2 && pa.t[k2 + 1] < spec.play) k2++;
      var f = Math.max(0, Math.min(1, (spec.play - pa.t[k2]) / Math.max(1e-9, pa.t[k2 + 1] - pa.t[k2]))), u = nrm(R, pa.c[k2], a) + f * (nrm(R, pa.c[k2 + 1], a) - nrm(R, pa.c[k2], a)), x = SX(u);
      ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(x, p.y); ctx.lineTo(x, base); ctx.stroke(); out.marker = { x: x, y: base, t: spec.play }; });
    ctx.restore(); ctx.globalAlpha = 1;
    D.axes(ctx, { x: p.x, y: p.y, w: p.w, h: dH }, { x: null, y: { lo: 0, hi: 1, name: 'density, relative to its peak', unit: '', ticks: [0, 0.5, 1] } }, S);
    D.axes(ctx, { x: p.x, y: p.y, w: p.w, h: p.h }, { x: { lo: lo0, hi: hi0, name: V.axisName(spec, a), unit: '' }, y: null }, S);
    out.plot = p;
  }
  function hash(id) { var s = String(id), h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return ((h >>> 0) % 1000) / 1000; }
  // 3D: world (X, Y, Z) = (axis 1, axis 3 up, axis 2); yaw about the vertical, pitch about the screen's horizontal
  // the cube's scale: it fits the canvas at every yaw (|x| <= sqrt 2; |y| <= cos(pitch) + sqrt 2 |sin(pitch)|), so turning
  // the view never changes its size
  V.scale3 = function (cam, size) { var cp = Math.abs(Math.cos(cam.pitch)), sp = Math.abs(Math.sin(cam.pitch));
    return Math.max(10, Math.min((size.w / 2 - 34) / 1.4142, (size.h / 2 - 18) / (cp + 1.4142 * sp))) * cam.z; };
  V.project = function (cam, size) {
    var cy0 = Math.cos(cam.yaw), sy0 = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), Sc = V.scale3(cam, size), cx = size.w / 2 + cam.px, cy = size.h / 2 + cam.py + 4;
    return function (u0, u1, u2) { var X = u0, Y = u2, Z = u1, x1 = X * cy0 + Z * sy0, z1 = -X * sy0 + Z * cy0, y2 = Y * cp - z1 * sp, z2 = Y * sp + z1 * cp; return { x: cx + Sc * x1, y: cy - Sc * y2, d: z2 }; };
  };
  function draw3(ctx, size, spec, cam, S, R, out) {
    var C = S.C, a = cam.ax[0], b = cam.ax[1], c = cam.ax[2], Pr = V.project(cam, size), N = 64;
    var cy0 = Math.cos(cam.yaw), sy0 = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), Sc = V.scale3(cam, size), cx = size.w / 2 + cam.px, cyy = size.h / 2 + cam.py + 4;
    // the floor (u2 = -1) is an affine image of the (u0, u1) square: one drawImage
    function floorImage(im, n) { var k = 2 / n, A = Sc * cy0 * k, B = -Sc * sp * sy0 * k, Cc = Sc * sy0 * k, Dd = Sc * sp * cy0 * k;
      var o = Pr(-1, -1, -1); ctx.save(); ctx.setTransform(S.dpr * A, S.dpr * B, S.dpr * Cc, S.dpr * Dd, S.dpr * o.x, S.dpr * o.y); ctx.drawImage(im, 0, 0); ctx.restore(); }
    // the floor's outline and the three axes from the corner (-1, -1, -1)
    var f = [Pr(-1, -1, -1), Pr(1, -1, -1), Pr(1, 1, -1), Pr(-1, 1, -1)];
    ctx.save(); ctx.strokeStyle = C.hair2; ctx.lineWidth = 1; ctx.beginPath(); f.forEach(function (q, i) { if (i) ctx.lineTo(q.x, q.y); else ctx.moveTo(q.x, q.y); }); ctx.closePath(); ctx.stroke(); ctx.restore();
    var fg = fieldGrid(spec, R, a, b, N);
    if (fg) { var im = image(fg, N, N, spec.field.ramp === 'div' ? C.div : spec.field.sim === false ? C.seq : C.sim, 0.7); if (im) floorImage(im, N); out.field = true; out.contours = contours(ctx, fg, N, spec.field, function (ua, ub) { return Pr(ua, ub, -1); }, C); }
    if (spec.density) { var hg = heat(spec, R, a, b, 64), im2 = image(hg, 64, 64, C.sim, function (t) { return t < 0.02 ? 0 : 0.12 + 0.5 * t; }); if (im2) floorImage(im2, 64); out.density = true; }
    var o = Pr(-1, -1, -1), ends = [Pr(1, -1, -1), Pr(-1, 1, -1), Pr(-1, -1, 1)], names = [V.axisName(spec, a), V.axisName(spec, b), V.axisName(spec, c)];
    ctx.save(); ctx.strokeStyle = C.muted; ctx.lineWidth = 1.2; ctx.font = D.font(S, 10.5); ctx.fillStyle = C.muted; ctx.textBaseline = 'middle';
    var recs = [];
    ends.forEach(function (e, i) { ctx.beginPath(); ctx.moveTo(o.x, o.y); ctx.lineTo(e.x, e.y); ctx.stroke();
      var dx = e.x - o.x, dy = e.y - o.y, L = Math.hypot(dx, dy) || 1, tx = e.x + dx / L * 8, ty = e.y + dy / L * 8, w = ctx.measureText(names[i]).width;
      ctx.textAlign = dx >= 0 ? 'left' : 'right'; var lx = Math.max(dx >= 0 ? 2 : w + 2, Math.min(size.w - (dx >= 0 ? w + 2 : 2), tx)), ly = Math.max(8, Math.min(size.h - 8, ty));
      ctx.fillText(names[i], lx, ly); recs.push({ name: names[i], unit: '', ticks: [], line: true, dim3: true }); });
    ctx.restore();
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: recs[0], y: recs[1], z: recs[2] });
    // points and paths, far first; depth by size and fade
    var items = [];
    spec.pts.forEach(function (q) { var u = Pr(nrm(R, q.c, a), nrm(R, q.c, b), nrm(R, q.c, c)); items.push({ q: q, u: u }); });
    items.sort(function (x, y) { return x.u.d - y.u.d; });
    (spec.paths || []).forEach(function (pa) { var m = path(ctx, pa, function (cc) { return Pr(nrm(R, cc, a), nrm(R, cc, b), nrm(R, cc, c)); }, spec, C); if (m) out.marker = m; });
    var front = [];
    items.forEach(function (it) { var st = ptStyle(spec, it.q, C), t = Math.max(0, Math.min(1, (it.u.d + 1.75) / 3.5)), r = (st.hov ? 1.3 : 1) * (2.2 + 2.4 * t), al = st.a * (0.35 + 0.65 * t);
      out.proj.push({ id: it.q.id, x: it.u.x, y: it.u.y, r: r, d: it.u.d, name: it.q.name });
      if (st.sel || st.hov) { front.push([st, it.u, r]); return; }
      ctx.globalAlpha = al; ctx.fillStyle = st.col; ctx.beginPath(); ctx.arc(it.u.x, it.u.y, r, 0, 6.2832); ctx.fill(); });
    front.forEach(function (fr) { ctx.globalAlpha = 1; ctx.fillStyle = fr[0].col; ctx.beginPath(); ctx.arc(fr[1].x, fr[1].y, fr[2], 0, 6.2832); ctx.fill(); ring(ctx, fr[1].x, fr[1].y, fr[2], C); });
    ctx.globalAlpha = 1; out.plot = { x: 0, y: 0, w: size.w, h: size.h };
  }
  // ---------------------------------------------------------------- interaction
  V.nearest = function (proj, x, y) { var best = null, bd = 1e9; proj.forEach(function (q) { var d = Math.hypot(q.x - x, q.y - y) - q.d * 0.5; if (Math.hypot(q.x - x, q.y - y) <= Math.max(7, q.r + 3) && d < bd) { bd = d; best = q; } }); return best; };
  V.inRect = function (proj, r) { var x0 = Math.min(r.x0, r.x1), x1 = Math.max(r.x0, r.x1), y0 = Math.min(r.y0, r.y1), y1 = Math.max(r.y0, r.y1);
    return proj.filter(function (q) { return q.x >= x0 && q.x <= x1 && q.y >= y0 && q.y <= y1; }).map(function (q) { return q.id; }); };
  // mode: 'pan' or 'orbit'
  V.drag = function (cam, mode, dx, dy) { var c = Object.assign({}, cam);
    if (mode === 'orbit') { c.yaw = cam.yaw + dx * 0.009; c.pitch = Math.max(-1.45, Math.min(1.45, cam.pitch + dy * 0.009)); }
    else { c.px = cam.px + dx; if (cam.dim !== 1) c.py = cam.py + dy; }
    return c; };
  // zoom about the pointer (x, y in the canvas's CSS pixels)
  V.wheel = function (cam, x, y, dy, size) { var c = Object.assign({}, cam), f = Math.exp(-dy * 0.0015), z = Math.max(0.4, Math.min(30, cam.z * f)); f = z / cam.z;
    var ox, oy;
    if (cam.dim === 3) { ox = size.w / 2; oy = size.h / 2 + 4; } else { var p = D.plot({ x: 0, y: 0, w: size.w, h: size.h }, { left: 50, bottom: 36, top: 20, right: 14 }); ox = p.x + p.w / 2; oy = p.y + p.h / 2; }
    c.px = (cam.px + ox - x) * f + x - ox; if (cam.dim !== 1) c.py = (cam.py + oy - y) * f + y - oy; c.z = z; return c; };
  return V;
}
if (typeof module !== 'undefined') module.exports = { kitView: kitView };
