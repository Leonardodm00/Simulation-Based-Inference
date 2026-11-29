// The preprocessing frame's drawing: Canvas 2-D, eight stage cards on a plane, a camera that moves between the
// overview and one stage, a micro-animation per stage and a "run through" sequence. Everything drawn comes from
// the data the component passes (prepCore().run on the settings); the signal itself is illustrative.
// host: { canvas, palette, reduced, onStage(i|null), onPlay(bool), raf, caf, noLoop }.
// No "{{" and no closing script tag may appear in this file.
function prepDraw(host) {
  var cv = host.canvas, ctx = cv.getContext('2d');
  var raf = host.raf || (typeof requestAnimationFrame !== 'undefined' ? requestAnimationFrame.bind(window) : null);
  var caf = host.caf || (typeof cancelAnimationFrame !== 'undefined' ? cancelAnimationFrame.bind(window) : null);
  var COLS = {
    forest: { ground: '#F5EFEA', surface: '#FBF8F5', line: '#DCCFC5', ink: '#0F4454', muted: '#47656E', accent: '#0F4454', flag: '#A6461C', dark: false },
    teal: { ground: '#F5EFEA', surface: '#FBF8F5', line: '#DCCFC5', ink: '#3F3838', muted: '#5F5A57', accent: '#1A6B67', flag: '#AE3F2C', dark: false },
    rose: { ground: '#000000', surface: '#121212', line: '#2C2C2C', ink: '#F4ECEC', muted: '#BBAAC0', accent: '#E9BCB9', flag: '#ED9E59', dark: true },
    olive: { ground: '#000000', surface: '#121212', line: '#2C2C2C', ink: '#ECE9E2', muted: '#BDB7AB', accent: '#8A9A5B', flag: '#E27D60', dark: true } };
  var P = COLS[host.palette] || COLS.rose;
  var TITLES = ['Raw voltage', 'Detected spikes', 'Electrodes kept', 'Regions', 'Binning', 'Smoothing', 'Pooled trace', 'The window'];
  var CW = 1000, CH = 600, GX = 150, GY = 160;
  function cardXY(i) { return [(i % 4) * (CW + GX), Math.floor(i / 4) * (CH + GY)]; }
  var WORLD = { x: -60, y: -60, w: 4 * CW + 3 * GX + 120, h: 2 * CH + GY + 120 };
  var S = { w: 1440, h: 900, ins: [0, 0, 0, 0], D: null, stage: null, t: 0, cam: null, target: null, play: null,
    visible: true, frame: null, last: 0, disposed: false, sub: 0 };
  function fit(box) {
    var L = S.ins[0], R = S.ins[1], T = S.ins[2], B = S.ins[3], aw = Math.max(80, S.w - L - R), ah = Math.max(80, S.h - T - B);
    var sc = Math.min(aw / box.w, ah / box.h);
    return { s: sc, x: box.x + box.w / 2, y: box.y + box.h / 2, ox: L + aw / 2, oy: T + ah / 2 };
  }
  function boxOf(i) { if (i === null || i === undefined) return WORLD; var p = cardXY(i); return { x: p[0] - 30, y: p[1] - 30, w: CW + 60, h: CH + 60 }; }
  function retarget(jump) { S.target = fit(boxOf(S.stage)); if (jump || !S.cam || host.reduced) S.cam = Object.assign({}, S.target); }
  function regionColor(k, n) { var h = (k * 360 / Math.max(n, 1) + 18) % 360; return 'hsl(' + h.toFixed(0) + ',' + (P.dark ? '62%,66%' : '55%,38%') + ')'; }
  function alpha(col, a) { ctx.globalAlpha = a; return col; }

  // --------------------------------------------------------------- text and frames
  function text(s, x, y, size, col, weight, align, mono) {
    ctx.fillStyle = col; ctx.textAlign = align || 'left'; ctx.textBaseline = 'alphabetic';
    ctx.font = (weight || 400) + ' ' + size + 'px ' + (mono ? "'JetBrains Mono',monospace" : 'Inter,system-ui,sans-serif');
    ctx.fillText(s, x, y);
  }
  function rrect(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath(); }
  function polyline(xs, ys, col, lw) { ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.beginPath();
    for (var i = 0; i < xs.length; i++) { if (i) ctx.lineTo(xs[i], ys[i]); else ctx.moveTo(xs[i], ys[i]); } ctx.stroke(); }
  // min/max envelope of an array over npx columns: a long trace costs npx segments, whatever its length
  function envelope(a, i0, i1, npx) {
    var n = Math.max(1, i1 - i0), cols = Math.min(npx, n), lo = [], hi = [];
    for (var c = 0; c < cols; c++) { var s = i0 + Math.floor(c * n / cols), e = Math.max(s + 1, i0 + Math.floor((c + 1) * n / cols)), mn = Infinity, mx = -Infinity;
      for (var k = s; k < e && k < i1; k++) { var v = a[k]; if (v < mn) mn = v; if (v > mx) mx = v; } lo.push(mn); hi.push(mx); }
    return { lo: lo, hi: hi, cols: cols };
  }
  function drawEnv(a, i0, i1, x, y, w, h, vmax, col, lw, upTo) {
    var E = envelope(a, i0, i1, Math.max(20, Math.round(w / 2))), xs = [], ys = [], cut = upTo === undefined ? 1 : upTo;
    for (var c = 0; c < E.cols; c++) { if (c / E.cols > cut) break; var px = x + (c + 0.5) * w / E.cols;
      xs.push(px, px); ys.push(y + h - Math.min(1, E.lo[c] / vmax) * h, y + h - Math.min(1, E.hi[c] / vmax) * h); }
    polyline(xs, ys, col, lw);
  }
  function caption(x, y, s) { text(s, x, y, 15, P.muted, 400); }
  function illus(x, y) { text('illustrative signal', x, y, 13, P.muted, 500, 'right'); }
  function refusedBox(x, y, w, h, msg) {
    ctx.strokeStyle = P.flag; ctx.lineWidth = 2; ctx.setLineDash([8, 6]); rrect(x, y, w, h, 14); ctx.stroke(); ctx.setLineDash([]);
    text('Refused by the code', x + w / 2, y + h / 2 - 12, 24, P.flag, 600, 'center');
    wrap(msg, x + w / 2, y + h / 2 + 22, w - 80, 15, P.flag, 'center');
  }
  function wrap(s, x, y, maxw, size, col, align) {
    ctx.font = '400 ' + size + 'px Inter,system-ui,sans-serif'; var words = String(s).split(' '), line = '', yy = y;
    for (var i = 0; i < words.length; i++) { var test = line ? line + ' ' + words[i] : words[i];
      if (ctx.measureText(test).width > maxw && line) { text(line, x, yy, size, col, 400, align); line = words[i]; yy += size * 1.4; } else line = test; }
    if (line) text(line, x, yy, size, col, 400, align);
  }

  // --------------------------------------------------------------- the stages
  function phase(i, period) { return host.reduced || S.paused ? 0.999 : ((S.t / period) % 1); }
  function live(i) { return S.stage === i || (S.play && S.play.i === i); }
  function st0(D, x, y, w, h, i) {           // raw voltage, the threshold lines
    var V = D.volt, n = V.chans.length, rowH = (h - 70) / Math.max(n, 1), ph = live(i) ? phase(i, 4) : 1;
    V.chans.forEach(function (ch, ci) {
      var y0 = y + 30 + ci * rowH, mid = y0 + rowH / 2, sc = rowH / 2 / Math.max(160, ch.thr * 1.3), xs = [], ys = [], step = Math.max(1, Math.floor(ch.v.length / (w * 1.2)));
      for (var k = 0; k < ch.v.length; k += step) { var mn = Infinity, kk = k; for (var q = k; q < Math.min(k + step, ch.v.length); q++) if (ch.v[q] < mn) { mn = ch.v[q]; kk = q; }
        if (kk / ch.v.length > ph) break; xs.push(x + kk / ch.v.length * w); ys.push(mid - mn * sc); }
      polyline(xs, ys, P.ink, 1.1);
      ctx.strokeStyle = P.flag; ctx.lineWidth = 1.5; ctx.setLineDash([7, 5]); ctx.beginPath();
      ctx.moveTo(x, mid + ch.thr * sc); ctx.lineTo(x + w, mid + ch.thr * sc); ctx.stroke(); ctx.setLineDash([]);
      text('electrode ' + ch.id, x, y0 + 14, 13, P.muted, 500, 'left', true);
      text('−' + D.cfg.detection.detect_threshold + ' σ = −' + ch.thr.toFixed(1) + ' µV', x + w, mid + ch.thr * sc - 6, 13, P.flag, 500, 'right', true);
    });
    if (ph < 1) { ctx.fillStyle = alpha(P.accent, 0.18); ctx.fillRect(x + ph * w - 2, y + 24, 4, h - 64); ctx.globalAlpha = 1; }
    caption(x, y + h - 14, (D.rec.fs / 1000).toFixed(2) + ' kHz, ' + (V.L / D.rec.fs * 1000).toFixed(0) + ' ms around a burst; noise σ: the MAD estimate');
  }
  function st1(D, x, y, w, h, i) {           // detected peaks, the exclusion sweep
    var V = D.volt, n = V.chans.length, rowH = (h - 70) / Math.max(n, 1), all = [];
    V.chans.forEach(function (ch, ci) { ch.peaks.forEach(function (p) { all.push([ci, p]); }); });
    var ph = live(i) ? phase(i, 6) : 0, cur = all.length ? all[Math.floor(ph * all.length) % all.length] : null;
    V.chans.forEach(function (ch, ci) {
      var y0 = y + 30 + ci * rowH, mid = y0 + rowH / 2, sc = rowH / 2 / Math.max(160, ch.thr * 1.3), L = ch.v.length;
      var xs = [], ys = [], step = Math.max(1, Math.floor(L / (w * 1.2)));
      for (var k = 0; k < L; k += step) { var mn = Infinity; for (var q = k; q < Math.min(k + step, L); q++) if (ch.v[q] < mn) mn = ch.v[q]; xs.push(x + k / L * w); ys.push(mid - mn * sc); }
      ctx.globalAlpha = 0.45; polyline(xs, ys, P.ink, 1); ctx.globalAlpha = 1;
      ctx.strokeStyle = P.flag; ctx.lineWidth = 1; ctx.setLineDash([5, 5]); ctx.beginPath(); ctx.moveTo(x, mid + ch.thr * sc); ctx.lineTo(x + w, mid + ch.thr * sc); ctx.stroke(); ctx.setLineDash([]);
      ch.truth.forEach(function (tq) { var hit = ch.peaks.some(function (p) { return Math.abs(p - tq.i) <= Math.max(2, ch.sweep); });
        if (!hit) { ctx.strokeStyle = P.muted; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.arc(x + tq.i / L * w, y0 + 12, 5, 0, 6.283); ctx.stroke(); } });
      ch.peaks.forEach(function (p) { var px = x + p / L * w; ctx.fillStyle = P.accent; ctx.beginPath(); ctx.moveTo(px, y0 + 18); ctx.lineTo(px - 6, y0 + 6); ctx.lineTo(px + 6, y0 + 6); ctx.fill(); });
      if (cur && cur[0] === ci) { var cx = x + cur[1] / L * w, sw = Math.max(1, ch.sweep / L * w);
        ctx.fillStyle = alpha(P.accent, 0.22); ctx.fillRect(cx - sw, y0 + 20, 2 * sw, rowH - 24); ctx.globalAlpha = 1; }
      text(ch.peaks.length + ' detected', x + w, y0 + 14, 13, P.accent, 600, 'right', true);
    });
    caption(x, y + h - 14, 'filled: detected; ring: a planted spike not detected; band: the sweep of ' + (V.chans[0] ? V.chans[0].sweep : 0) + ' samples on each side');
  }
  function gridGeom(D, x, y, w, h) { var Pn = D.rec.P, cell = Math.min((w - 260) / Pn, (h - 60) / Pn); return { Pn: Pn, cell: cell, gx: x + 10, gy: y + 30 }; }
  function st2(D, x, y, w, h, i) {           // electrodes kept or dropped by the rate threshold
    var G = gridGeom(D, x, y, w, h), kept = {}, theta = D.cfg.mfr_threshold_hz, ph = live(i) ? phase(i, 5) : 1, maxr = 0;
    D.part.valid.forEach(function (e) { kept[e] = true; }); D.rec.ids.forEach(function (e) { maxr = Math.max(maxr, D.mfr[e]); });
    var ranked = D.rec.ids.slice().sort(function (a, b) { return D.mfr[b] - D.mfr[a] || a - b; }), rank = {};
    ranked.forEach(function (e, k) { rank[e] = k / ranked.length; });
    D.rec.ids.forEach(function (e) { var rc = D.rec.coords[e], cx = G.gx + (rc[1] + 0.5) * G.cell, cy = G.gy + (rc[0] + 0.5) * G.cell;
      var rad = G.cell * (0.16 + 0.3 * Math.sqrt(D.mfr[e] / Math.max(maxr, 1e-9))), on = rank[e] <= ph;
      if (kept[e]) { ctx.fillStyle = alpha(P.accent, on ? 1 : 0.25); ctx.beginPath(); ctx.arc(cx, cy, rad, 0, 6.283); ctx.fill(); ctx.globalAlpha = 1; }
      else { ctx.strokeStyle = P.muted; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.arc(cx, cy, Math.max(3, rad), 0, 6.283); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(cx - 4, cy - 4); ctx.lineTo(cx + 4, cy + 4); ctx.stroke(); } });
    var lx = G.gx + G.Pn * G.cell + 30;
    text(D.part.valid.length + ' kept', lx, y + 70, 30, P.accent, 600);
    text(D.part.discarded.length + ' dropped', lx, y + 110, 22, P.muted, 500);
    text('MFR ≥ ' + theta + ' Hz', lx, y + 150, 17, P.ink, 500, 'left', true);
    // the rate histogram with the threshold line
    var hx = lx, hy = y + 190, hw = w - (lx - x) - 10, hh = 150, nb = 24, hist = new Array(nb).fill(0), lmax = Math.log10(Math.max(maxr, 0.02) * 1.05), lmin = -2;
    D.rec.ids.forEach(function (e) { var v = Math.log10(Math.max(D.mfr[e], 0.0101)); var b = Math.min(nb - 1, Math.max(0, Math.floor((v - lmin) / (lmax - lmin) * nb))); hist[b]++; });
    var hm = Math.max.apply(null, hist.concat([1]));
    hist.forEach(function (c, b) { var bx = hx + b * hw / nb, v0 = lmin + (b + 0.5) * (lmax - lmin) / nb;
      ctx.fillStyle = Math.pow(10, v0) >= theta ? P.accent : P.muted; ctx.fillRect(bx + 1, hy + hh - c / hm * hh, hw / nb - 2, c / hm * hh); });
    var tx = theta > 0 ? hx + (Math.log10(theta) - lmin) / (lmax - lmin) * hw : hx;
    ctx.strokeStyle = P.flag; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(tx, hy - 6); ctx.lineTo(tx, hy + hh + 4); ctx.stroke();
    text('rate per electrode, log scale (0.01 to ' + Math.pow(10, lmax).toFixed(1) + ' Hz)', hx, hy + hh + 24, 13, P.muted);
    caption(x, y + h - 14, 'the drawn patch: ' + G.Pn + ' × ' + G.Pn + ' electrodes of a grid ' + D.cfg.grid_width + ' wide; size: the electrode’s mean firing rate');
    illus(x + w, y + h - 14);
  }
  function st3(D, x, y, w, h, i) {           // the partition, grown in the extractor's order
    var G = gridGeom(D, x, y, w, h), subs = D.part.partial, ph = live(i) ? phase(i, 6) : 1, nShow = Math.ceil(ph * (subs.length + 1)), owner = {};
    subs.forEach(function (s, k) { if (k < nShow) s.members.forEach(function (m) { owner[m] = k; }); });
    D.rec.ids.forEach(function (e) { var rc = D.rec.coords[e], cx = G.gx + (rc[1] + 0.5) * G.cell, cy = G.gy + (rc[0] + 0.5) * G.cell;
      if (owner[e] !== undefined) { ctx.fillStyle = regionColor(owner[e], subs.length); ctx.beginPath(); ctx.arc(cx, cy, G.cell * 0.32, 0, 6.283); ctx.fill(); }
      else { ctx.strokeStyle = P.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(cx, cy, G.cell * 0.18, 0, 6.283); ctx.stroke(); } });
    subs.forEach(function (s, k) { if (k >= nShow) return; var rc = D.rec.coords[s.center], cx = G.gx + (rc[1] + 0.5) * G.cell, cy = G.gy + (rc[0] + 0.5) * G.cell;
      ctx.strokeStyle = regionColor(k, subs.length); ctx.lineWidth = 1.2; s.members.forEach(function (m) { var r2 = D.rec.coords[m];
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(G.gx + (r2[1] + 0.5) * G.cell, G.gy + (r2[0] + 0.5) * G.cell); ctx.stroke(); });
      ctx.strokeStyle = P.ink; ctx.lineWidth = k === D.sel ? 3 : 1.5; ctx.beginPath(); ctx.arc(cx, cy, G.cell * 0.42, 0, 6.283); ctx.stroke();
      text(String(k + 1), cx, cy + 5, 13, P.ink, 700, 'center'); });
    var lx = G.gx + G.Pn * G.cell + 30;
    if (D.part.err) { refusedBox(lx, y + 40, x + w - lx, 260, D.part.err); }
    else { text(D.part.subs.length + ' regions', lx, y + 70, 30, P.accent, 600); text('of ' + D.cfg.electrodes_per_subset + ' electrodes each', lx, y + 104, 18, P.ink, 500);
      text('ring: centre; number: channel order', lx, y + 134, 14, P.muted); text('bold ring: the region drawn next', lx, y + 156, 14, P.muted); }
    caption(x, y + h - 14, 'pitch ' + D.cfg.pitch_um + ' µm; index = ' + D.cfg.index_base + ' + row × ' + D.cfg.grid_width + ' + col');
    illus(x + w, y + h - 14);
  }
  function span(D) { var b = D.rec.bursts[0], dt = D.cfg.w_size_s, k0 = Math.max(0, Math.floor((b - 0.4) / dt)), k1 = Math.min(D.K, k0 + Math.max(8, Math.ceil(1.6 / dt)));
    return [k0, Math.max(k0 + 1, k1)]; }
  function st4(D, x, y, w, h, i) {           // spike trains of the region's electrodes, bins, counts
    if (!D.trace) { refusedBox(x + 40, y + 60, w - 80, h - 140, D.part.err || 'no region'); return; }
    var sub = D.part.subs[D.sel], dt = D.cfg.w_size_s, sp = span(D), k0 = sp[0], k1 = sp[1], nb = k1 - k0, t0 = k0 * dt, t1 = k1 * dt;
    var rows = sub.members.length, rh = Math.min(22, (h * 0.45) / rows), ph = live(i) ? phase(i, 4) : 1, X = function (t) { return x + (t - t0) / (t1 - t0) * w; };
    sub.members.forEach(function (e, r) { var yy = y + 30 + r * rh; ctx.strokeStyle = regionColor(D.sel, D.part.subs.length); ctx.lineWidth = 1.4;
      D.rec.spikes[e].forEach(function (s) { var t = s / D.rec.fs; if (t < t0 || t >= t1) return; ctx.beginPath(); ctx.moveTo(X(t), yy + 2); ctx.lineTo(X(t), yy + rh - 2); ctx.stroke(); }); });
    var by = y + 40 + rows * rh, bh = h - (by - y) - 60, cmax = 1;
    for (var k = k0; k < k1; k++) cmax = Math.max(cmax, D.trace.C[k]);
    if (w / nb >= 3) { ctx.strokeStyle = alpha(P.line, 1); ctx.lineWidth = 1; for (var k2 = k0; k2 <= k1; k2++) { ctx.beginPath(); ctx.moveTo(X(k2 * dt), y + 26); ctx.lineTo(X(k2 * dt), by + bh); ctx.stroke(); } }
    ctx.fillStyle = P.accent;
    for (var k3 = k0; k3 < k1; k3++) { var f = (k3 - k0 + 1) / nb; if (f > ph) break; var bw = Math.max(1, w / nb - (w / nb > 4 ? 1.5 : 0)), hh = D.trace.C[k3] / cmax * bh;
      ctx.fillRect(X(k3 * dt), by + bh - hh, bw, hh); }
    text('max ' + cmax + ' spikes in one bin', x + w, by - 4, 13, P.muted, 500, 'right', true);
    caption(x, y + h - 14, nb + ' bins of ' + (dt * 1000).toFixed(dt < 0.01 ? 1 : 0) + ' ms from ' + t0.toFixed(2) + ' s; counts C[k] of region ' + (D.sel + 1) + ' (' + rows + ' electrodes)');
    illus(x + w, y + h - 14);
  }
  function st5(D, x, y, w, h, i) {           // the Gaussian kernel sliding over the bins
    if (!D.trace) { refusedBox(x + 40, y + 60, w - 80, h - 140, D.part.err || 'no region'); return; }
    var sp = span(D), k0 = sp[0], k1 = sp[1], nb = k1 - k0, cmax = 1, ph = live(i) ? phase(i, 5) : 1, by = y + 40, bh = h - 130;
    for (var k = k0; k < k1; k++) cmax = Math.max(cmax, D.trace.C[k]);
    var X = function (kk) { return x + (kk - k0) / nb * w; };
    ctx.fillStyle = alpha(P.muted, 0.35); for (var k2 = k0; k2 < k1; k2++) { var hh = D.trace.C[k2] / cmax * bh; ctx.fillRect(X(k2), by + bh - hh, Math.max(1, w / nb - 1), hh); } ctx.globalAlpha = 1;
    var kc = k0 + ph * nb, xs = [], ys = [];
    for (var k3 = k0; k3 < k1 && k3 <= kc; k3++) { xs.push(X(k3 + 0.5)); ys.push(by + bh - D.trace.R[k3] / cmax * bh); }
    polyline(xs, ys, P.accent, 2.4);
    var sb = D.sigmaBins, r = D.radius, gx = [], gy = [];
    for (var m = -r; m <= r; m++) { gx.push(X(kc + m + 0.5)); gy.push(by + bh - Math.min(1, Math.exp(-0.5 * m * m / (sb * sb))) * bh * 0.55); }
    if (r === 0) { gx = [X(kc + 0.5), X(kc + 0.5)]; gy = [by + bh, by + bh * 0.45]; }
    ctx.globalAlpha = 0.9; polyline(gx, gy, P.flag, 2); ctx.globalAlpha = 1;
    text('kernel: σ = ' + sb.toFixed(2) + ' bins, radius ' + r + ' bins (' + (2 * r + 1) + ' weights)', x, y + 22, 15, P.flag, 500, 'left', true);
    caption(x, y + h - 14, 'grey: counts C[k]; line: the smoothed R̃[k] (clipped at 0); scale: spikes per bin, max ' + cmax);
    illus(x + w, y + h - 14);
  }
  function st6(D, x, y, w, h, i) {           // the pooled trace over the whole recording
    if (!D.trace) { refusedBox(x + 40, y + 60, w - 80, h - 140, D.part.err || 'no region'); return; }
    var xv = D.trace.x, vmax = 1e-9; for (var k = 0; k < xv.length; k++) vmax = Math.max(vmax, xv[k]);
    var ph = live(i) ? phase(i, 4) : 1, by = y + 40, bh = h - 130;
    drawEnv(xv, 0, xv.length, x, by, w, bh, vmax * 1.05, P.accent, 1.6, ph);
    ctx.strokeStyle = P.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, by + bh); ctx.lineTo(x + w, by + bh); ctx.stroke();
    text(vmax.toFixed(3), x - 6, by + 10, 13, P.muted, 500, 'right', true); text('0', x - 6, by + bh, 13, P.muted, 500, 'right', true);
    text('x_S[k], spikes per bin per electrode', x, y + 22, 15, P.ink, 500);
    text('0 s', x, by + bh + 22, 13, P.muted, 500, 'left', true); text(D.rec.T_rec.toFixed(1) + ' s (K = ' + D.K + ' bins)', x + w, by + bh + 22, 13, P.muted, 500, 'right', true);
    caption(x, y + h - 14, 'region ' + (D.sel + 1) + ': R̃[k] / ' + D.part.subs[D.sel].members.length + '; one such trace per region');
    illus(x + w, y + h - 14);
  }
  function st7(D, x, y, w, h, i) {           // windows back to back, one lifted into the tensor
    if (!D.trace) { refusedBox(x + 40, y + 60, w - 80, h - 140, D.part.err || 'no region'); return; }
    var xv = D.trace.x, K = D.K, W = D.W, st = D.starts, vmax = 1e-9; for (var k = 0; k < xv.length; k++) vmax = Math.max(vmax, xv[k]);
    var by = y + 40, bh = 170, ph = live(i) ? phase(i, Math.max(3, st.length * 0.8)) : 0;
    st.forEach(function (s, j) { ctx.fillStyle = alpha(j % 2 ? P.muted : P.accent, 0.13); ctx.fillRect(x + s / K * w, by, W / K * w, bh); ctx.globalAlpha = 1; });
    if (st.length) { var used = st[st.length - 1] + W; ctx.fillStyle = alpha(P.flag, 0.1); ctx.fillRect(x + used / K * w, by, (K - used) / K * w, bh); ctx.globalAlpha = 1; }
    drawEnv(xv, 0, K, x, by, w, bh, vmax * 1.05, P.ink, 1.2);
    if (!st.length) { refusedBox(x + 40, by + bh + 30, w - 80, h - bh - 130, 'no window: K = ' + K + ' bins is shorter than W = ' + W + ' bins'); return; }
    var j = Math.floor(ph * st.length) % st.length, s0 = st[j], tx = x + 80, ty = by + bh + 70, tw = w - 160, th = 150;
    ctx.strokeStyle = P.accent; ctx.lineWidth = 2; rrect(x + s0 / K * w, by, W / K * w, bh, 4); ctx.stroke();
    ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.moveTo(x + s0 / K * w, by + bh); ctx.lineTo(tx, ty); ctx.moveTo(x + (s0 + W) / K * w, by + bh); ctx.lineTo(tx + tw, ty); ctx.stroke(); ctx.globalAlpha = 1;
    for (var d = 3; d >= 1; d--) { ctx.fillStyle = P.surface; ctx.strokeStyle = alpha(P.line, 1); rrect(tx + d * 10, ty - d * 10, tw, th, 10); ctx.fill(); ctx.stroke(); }
    ctx.fillStyle = P.surface; ctx.strokeStyle = P.accent; rrect(tx, ty, tw, th, 10); ctx.fill(); ctx.stroke();
    drawEnv(xv, s0, s0 + W, tx + 12, ty + 14, tw - 24, th - 40, vmax * 1.05, P.accent, 1.8);
    text('window ' + j + ' of region ' + (D.sel + 1) + ': (1, ' + W + ') float32, t_start = ' + (s0 / D.fsIfr).toFixed(2) + ' s', tx + 12, ty + th - 10, 14, P.ink, 500, 'left', true);
    caption(x, y + h - 14, st.length + ' windows per region × ' + D.part.subs.length + ' regions = ' + D.nWin + '; tinted end: bins after the last whole window, not used');
  }
  var STAGES = [st0, st1, st2, st3, st4, st5, st6, st7];

  function drawCard(i) {
    var p = cardXY(i), x = p[0], y = p[1], on = S.stage === i || (S.play && S.play.i === i);
    ctx.fillStyle = P.surface; ctx.strokeStyle = on ? P.accent : P.line; ctx.lineWidth = on ? 3 : 1.5; rrect(x, y, CW, CH, 22); ctx.fill(); ctx.stroke();
    text((i + 1) + '', x + 34, y + 52, 30, P.accent, 700); text(TITLES[i], x + 70, y + 50, 28, P.ink, 600);
    ctx.save(); ctx.beginPath(); ctx.rect(x + 10, y + 70, CW - 20, CH - 80); ctx.clip();
    try { STAGES[i](S.D, x + 50, y + 80, CW - 100, CH - 100, i); } finally { ctx.restore(); ctx.globalAlpha = 1; ctx.setLineDash([]); }
    if (i < 7) { var q = cardXY(i + 1); ctx.strokeStyle = P.muted; ctx.lineWidth = 3;
      if (i === 3) { ctx.beginPath(); ctx.moveTo(x + CW / 2, y + CH + 8); ctx.lineTo(x + CW / 2, y + CH + GY / 2); ctx.lineTo(q[0] + CW / 2, q[1] - GY / 2); ctx.lineTo(q[0] + CW / 2, q[1] - 10); ctx.stroke(); }
      else { ctx.beginPath(); ctx.moveTo(x + CW + 12, y + CH / 2); ctx.lineTo(q[0] - 14, q[1] + CH / 2); ctx.stroke();
        ctx.fillStyle = P.muted; ctx.beginPath(); ctx.moveTo(q[0] - 10, q[1] + CH / 2); ctx.lineTo(q[0] - 26, q[1] + CH / 2 - 9); ctx.lineTo(q[0] - 26, q[1] + CH / 2 + 9); ctx.fill(); } }
  }
  function render() {
    if (!S.cam) retarget(true);
    var dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, c = S.cam;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = P.ground; ctx.fillRect(0, 0, S.w, S.h);
    if (!S.D) return;
    ctx.setTransform(dpr * c.s, 0, 0, dpr * c.s, dpr * (c.ox - c.x * c.s), dpr * (c.oy - c.y * c.s));
    for (var i = 0; i < 8; i++) drawCard(i);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }
  function step(dt) {
    if (S.paused) { if (S.target) S.cam = Object.assign({}, S.target); render(); return; }
    S.t += dt;
    if (S.play) { S.play.left -= dt; if (S.play.left <= 0) { S.play.i++; if (S.play.i > 7) { api.stop(); setStage(null, true); } else { S.play.left = 2.6; setStage(S.play.i, true); } } }
    if (S.cam && S.target) { var a = host.reduced ? 1 : 1 - Math.exp(-dt * 5);
      ['s', 'x', 'y', 'ox', 'oy'].forEach(function (k) { S.cam[k] += (S.target[k] - S.cam[k]) * a; }); }
    render();
  }
  function loop(ts) { S.frame = null; if (S.disposed || !S.visible) return; var dt = S.last ? Math.min(0.1, (ts - S.last) / 1000) : 0.016; S.last = ts; step(dt); schedule(); }
  function schedule() { if (host.noLoop || S.frame || S.disposed || !S.visible || S.paused || !raf) return; S.frame = raf(loop); }
  function unschedule() { if (S.frame && caf) caf(S.frame); S.frame = null; S.last = 0; }
  function setStage(i, fromPlay) { S.stage = i; retarget(!!S.paused); if (S.paused) render(); if (host.onStage) host.onStage(i, !!fromPlay); }
  function toWorld(px, py) { var c = S.cam || fit(WORLD); return [(px - c.ox) / c.s + c.x, (py - c.oy) / c.s + c.y]; }
  function hit(px, py) { var w = toWorld(px, py); for (var i = 0; i < 8; i++) { var p = cardXY(i); if (w[0] >= p[0] && w[0] <= p[0] + CW && w[1] >= p[1] && w[1] <= p[1] + CH) return i; } return null; }
  function onClick(ev) { var r = cv.getBoundingClientRect(), i = hit(ev.clientX - r.left, ev.clientY - r.top); if (S.play) api.stop();
    setStage(i === S.stage ? (i === null ? null : i) : i, false); }
  function onKey(ev) { if (ev.key === 'ArrowRight') setStage(S.stage === null ? 0 : Math.min(7, S.stage + 1)); else if (ev.key === 'ArrowLeft') setStage(S.stage === null ? 0 : Math.max(0, S.stage - 1)); else if (ev.key === 'Escape') setStage(null); }
  cv.addEventListener('click', onClick); cv.addEventListener('keydown', onKey);
  var api = {
    setData: function (D) { S.D = D; render(); },
    paused: function () { return !!S.paused; },
    focus: function (i) { if (S.play) api.stop(); setStage(i, false); },
    setPalette: function (p) { P = COLS[p] || COLS.rose; render(); },
    resize: function (w, h) { S.w = w; S.h = h; var dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); retarget(true); render(); },
    setInsets: function (l, r, t, b) { S.ins = [l, r, t, b]; retarget(true); render(); },
    // Pause motion: nothing moves (no clock, no run-through, the camera jumps); the loop is not scheduled at all and
    // the drawing is redrawn only when its data or its stage change.
    setPaused: function (v) { S.paused = !!v; if (S.paused) { api.stop(); unschedule(); retarget(true); render(); } else schedule(); },
    play: function () { if (S.paused) return; S.play = { i: 0, left: 2.6 }; setStage(0, true); if (host.onPlay) host.onPlay(true); schedule(); },
    stop: function () { if (!S.play) return; S.play = null; if (host.onPlay) host.onPlay(false); },
    setVisible: function (v) { S.visible = !!v; if (S.visible) schedule(); else unschedule(); },
    dispose: function () { S.disposed = true; unschedule(); cv.removeEventListener('click', onClick); cv.removeEventListener('keydown', onKey); },
    running: function () { return !!S.frame; },
    hit: hit, _t: { tick: step, S: S, render: render }
  };
  schedule();
  return api;
}
if (typeof module !== 'undefined') module.exports = prepDraw;
