// The waiting mark (D-207): the logo's points circling on a spiral.  Pure drawing on a Canvas 2-D context; a frame
// inlines this at /*LOGO_SPINNER*/ and calls it from its own animation loop while something is computing.
// logoSpinner(ctx, cx, cy, R, t, color, calm): t in seconds; calm = true (prefers-reduced-motion) draws it still.
function logoSpinnerPoints(R, t, calm) {
  var N = 28, out = [], turn = calm ? 0 : t * 1.6;
  for (var i = 0; i < N; i++) {
    var u = i / (N - 1), ang = turn + u * Math.PI * 3.2, breathe = calm ? 1 : 0.92 + 0.08 * Math.sin(t * 2.2 + u * 6.283);
    var r = R * (0.18 + 0.82 * u) * breathe;
    out.push({ x: r * Math.cos(ang), y: r * Math.sin(ang), s: 1.1 + 2.1 * u, a: 0.25 + 0.75 * u });
  }
  return out;
}
function logoSpinner(ctx, cx, cy, R, t, color, calm) {
  var P = logoSpinnerPoints(R, t, calm);
  ctx.save(); ctx.fillStyle = color;
  for (var i = 0; i < P.length; i++) { ctx.globalAlpha = P[i].a; ctx.beginPath(); ctx.arc(cx + P[i].x, cy + P[i].y, P[i].s, 0, 6.283185307); ctx.fill(); }
  ctx.restore();
}
if (typeof module !== 'undefined') module.exports = { logoSpinner: logoSpinner, logoSpinnerPoints: logoSpinnerPoints };
