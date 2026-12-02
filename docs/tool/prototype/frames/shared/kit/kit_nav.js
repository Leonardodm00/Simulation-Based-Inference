// The kit's time navigator (contract V5.4; GD0): a strip with the WHOLE recording's time axis, a light summary of the
// activity along it, faint marks of the windows and bursts in their own hues, and on it the selection window that IS
// the range shown. The kit owns its gestures (kit_core.js: drag the window, drag an edge, draw a new one on the empty
// strip, wheel zoom about the pointer, double-click to fit the whole span, a two-thumb keyboard range) and its two
// forms: 'full' (play / pause, the typed ends) and 'compact' (the strip alone). This file is the drawing and the
// geometry; pure functions.
// o = { T, win: [a, b], act: [values over [0, T]] | null, marks: [{id, t0, t1, kind, name}], kinds: {kind: colour},
//       sel: {id: true}, hov: id, play: t | null }
function kitNav(D) {
  var N = {};
  N.geom = function (size) { var x0 = 4, x1 = size.w - 4; return { x0: x0, x1: x1, top: 2, h: size.h - 14, base: size.h - 12 }; };
  N.t2x = function (g, T, t) { return g.x0 + (g.x1 - g.x0) * t / T; };
  N.x2t = function (g, T, x) { return Math.max(0, Math.min(T, (x - g.x0) / (g.x1 - g.x0) * T)); };
  N.draw = function (ctx, size, o, S) {
    var C = S.C, g = N.geom(size), T = o.T, X = function (t) { return N.t2x(g, T, t); }, out = { marks: [] };
    ctx.save();
    // the activity: a filled profile, normalised to its maximum
    if (o.act && o.act.length) { var mx = Math.max.apply(null, o.act) || 1, n = o.act.length; ctx.fillStyle = C.muted; ctx.globalAlpha = 0.28; ctx.beginPath(); ctx.moveTo(g.x0, g.base);
      for (var i = 0; i < n; i++) ctx.lineTo(X((i + 0.5) / n * T), g.base - (g.h - 4) * o.act[i] / mx); ctx.lineTo(g.x1, g.base); ctx.closePath(); ctx.fill(); ctx.globalAlpha = 1; }
    // the marks: windows across the strip, alternating faint; other kinds in the lower third
    var wi = 0;
    (o.marks || []).forEach(function (m) { var x0 = X(m.t0), x1 = Math.max(x0 + 1.5, X(m.t1)), sel = o.sel && o.sel[m.id], hov = o.hov === m.id, col = (o.kinds && o.kinds[m.kind]) || C.accent2;
      var full = m.kind === 'window', y0 = full ? g.top : g.base - g.h * 0.36, y1 = g.base;
      ctx.fillStyle = col; ctx.globalAlpha = sel || hov ? 0.55 : full ? (wi++ % 2 ? 0.10 : 0.18) : 0.42; ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
      if (sel || hov) { ctx.globalAlpha = 1; ctx.strokeStyle = C.ink; ctx.lineWidth = 1.2; ctx.strokeRect(x0 + 0.5, y0 + 0.5, x1 - x0 - 1, y1 - y0 - 1); }
      out.marks.push({ id: m.id, x0: x0, x1: x1, y0: y0, y1: y1, name: m.name }); });
    ctx.globalAlpha = 1;
    // outside the window: dimmed; the window: its border and its two handles
    var a = X(o.win[0]), b = X(o.win[1]);
    ctx.fillStyle = C.surface; ctx.globalAlpha = 0.55; ctx.fillRect(g.x0, g.top, a - g.x0, g.base - g.top); ctx.fillRect(b, g.top, g.x1 - b, g.base - g.top); ctx.globalAlpha = 1;
    ctx.strokeStyle = C.accent; ctx.lineWidth = 1.5; ctx.strokeRect(a + 0.75, g.top + 0.75, Math.max(1, b - a - 1.5), g.base - g.top - 1.5);
    ctx.fillStyle = C.accent; [a, b].forEach(function (x) { ctx.fillRect(x - 1.5, g.top + (g.base - g.top) * 0.25, 3, (g.base - g.top) * 0.5); });
    if (typeof o.play === 'number') { var px = X(o.play); ctx.strokeStyle = C.ink; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(px, g.top); ctx.lineTo(px, g.base); ctx.stroke(); }
    // the time axis: ticks and their values under the strip, the unit at the right end
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(g.x0, g.base + 0.5); ctx.lineTo(g.x1, g.base + 0.5); ctx.stroke();
    var tk = D.ticks(0, T, Math.max(3, Math.min(8, Math.floor((g.x1 - g.x0) / 80)))), shown = [], last = -1e9; ctx.font = D.mono(9.5); ctx.fillStyle = C.muted; ctx.textBaseline = 'top'; ctx.textAlign = 'center';
    var unitW = ctx.measureText('time, ' + (o.unit || 's')).width + 10;
    tk.forEach(function (t) { var x = X(t), s = D.fmt(t, tk), w = ctx.measureText(s).width; if (x - w / 2 < last + 6 || x + w / 2 > g.x1 - unitW || x - w / 2 < 0) return; ctx.fillText(s, x, g.base + 2); last = x + w / 2; shown.push(s); });
    ctx.textAlign = 'right'; ctx.font = D.font(S, 9.5); ctx.fillText('time, ' + (o.unit || 's'), g.x1, g.base + 2);
    ctx.restore();
    (ctx.kitAxes = ctx.kitAxes || []).push({ x: { name: 'time', unit: o.unit || 's', ticks: shown, line: true, nav: true }, y: null });
    out.g = g; out.a = a; out.b = b; return out;
  };
  // what lies under x: 'a' or 'b' (an edge), 'win' (inside), a mark, or 'empty'
  N.hit = function (out, x, y) { if (Math.abs(x - out.a) <= 5) return { k: 'a' }; if (Math.abs(x - out.b) <= 5) return { k: 'b' };
    for (var i = out.marks.length - 1; i >= 0; i--) { var m = out.marks[i]; if (x >= m.x0 && x <= m.x1 && y >= m.y0 && y <= m.y1 && (m.y0 > out.g.top + 1 || !(x > out.a && x < out.b))) return { k: 'mark', id: m.id, name: m.name }; }
    if (x > out.a && x < out.b) return { k: 'win' };
    for (i = out.marks.length - 1; i >= 0; i--) { m = out.marks[i]; if (x >= m.x0 && x <= m.x1 && y >= m.y0 && y <= m.y1) return { k: 'mark', id: m.id, name: m.name }; }
    return { k: 'empty' }; };
  return N;
}
if (typeof module !== 'undefined') module.exports = { kitNav: kitNav };
