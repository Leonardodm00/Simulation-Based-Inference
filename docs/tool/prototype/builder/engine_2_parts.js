// ===== engine, part 2: illustrative data and the makers of every element =====
var GAPB = 0.46, GAPS = 1.35, CS = 3.2;
function grid2(C) { var cols = Math.ceil(Math.sqrt(C)), rows = Math.ceil(C / cols); return [rows, cols]; }
function dims(C, L, cap) {
  var g = grid2(C), rows = g[0], cols = g[1];
  if (cap && rows > cap) { rows = cap; cols = Math.min(cap, Math.ceil(C / cap)); }
  return { L: L, rows: rows, cols: cols, sx: L * TSTEP, sy: rows * CELL, sz: cols * CELL };
}
// the pooled population rate of a window: a baseline, four network bursts and noise (illustrative, like the logo)
function trace(n) {
  var r = mulberry(7), out = [], B = [[0.17, 0.02, 1.0], [0.40, 0.03, 0.85], [0.63, 0.022, 0.95], [0.86, 0.026, 0.8]];
  for (var i = 0; i < n; i++) {
    var x = i / n, v = 0.1 + 0.06 * r();
    for (var k = 0; k < B.length; k++) v += B[k][2] * Math.exp(-0.5 * Math.pow((x - B[k][0]) / B[k][1], 2));
    out.push(v);
  }
  return out;
}
// The flow's particles, illustrative: noise u ~ N(0, I) reshaped in K autoregressive steps (dimension 1 moves at the
// even transforms, dimension 2 at the odd ones: the order alternates) into a curved distribution, then mapped to the
// box by the logistic function.  Only two of the D parameters are drawn.
var NP = 420, BASE = (function () {
  var r = mulberry(11), u = [];
  for (var i = 0; i < NP; i++) u.push([gauss(r), gauss(r), gauss(r)]);
  return u;
})();
function target(u) { return [0.8 * u[0] + 0.25, 0.5 * u[1] + 0.42 * (u[0] * u[0] - 1) - 0.15]; }
function stageXY(k, K, u) {        // k = 0 noise, 1..K after transform k, K + 1 in the box
  var f = target(u), k1 = Math.floor(k / 2), k2 = Math.ceil(k / 2), n1 = Math.floor(K / 2), n2 = Math.ceil(K / 2);
  var p1 = k >= K ? 1 : ease(k1 / Math.max(1, n1)), p2 = k >= K ? 1 : ease(k2 / Math.max(1, n2));
  var y = [u[0] + (f[0] - u[0]) * p1, u[1] + (f[1] - u[1]) * p2];
  if (k > K) y = [1 / (1 + Math.exp(-1.6 * y[0])), 1 / (1 + Math.exp(-1.6 * y[1]))];
  return y;
}
function post3(u, shift) {         // a point of the 3-D posterior in [0,1]^3 (illustrative)
  var f = target(u), s = shift || [0, 0, 0];
  var y3 = 0.55 * u[2] + 0.45 * f[0];
  return [1 / (1 + Math.exp(-1.6 * (f[0] + s[0]))), 1 / (1 + Math.exp(-1.6 * (f[1] + s[1]))),
          1 / (1 + Math.exp(-1.6 * (y3 + s[2])))];
}
// a monotonic rational-quadratic spline on [-B, B] with K bins (Durkan et al. 2019, eq. 4), identity outside
function rqs(K, seed) {
  var r = mulberry(seed), B = 5, w = [], h = [], sw = 0, sh = 0, i;
  for (i = 0; i < K; i++) { w.push(0.35 + r()); h.push(0.35 + r()); sw += w[i]; sh += h[i]; }
  var xs = [-B], ys = [-B], d = [1];
  for (i = 0; i < K; i++) { xs.push(xs[i] + 2 * B * w[i] / sw); ys.push(ys[i] + 2 * B * h[i] / sh); }
  for (i = 1; i < K; i++) d.push(0.25 + 1.8 * r());
  d.push(1);
  function f(x) {
    if (x <= -B || x >= B) return x;
    var k = 0; while (k < K - 1 && x > xs[k + 1]) k++;
    var dx = xs[k + 1] - xs[k], dy = ys[k + 1] - ys[k], s = dy / dx, xi = (x - xs[k]) / dx, q = xi * (1 - xi);
    return ys[k] + dy * (s * xi * xi + d[k] * q) / (s + (d[k + 1] + d[k] - 2 * s) * q);
  }
  return { f: f, xs: xs, ys: ys, B: B };
}

// ---------- the layout: where every element goes, from the architecture ----------
function plan(A) {
  var P = { bricks: [], blocks: [], stages: [], slices: [] }, x = 0;
  P.win = { x0: 0, x1: A.W * BAR };
  x = P.win.x1 + 2.6;
  var d = dims(A.stem.cout, A.stem.Lout);
  P.stem = { key: 'stem', path: 'stem', zone: 'enc', C: A.stem.cout, L: A.stem.Lout, d: d, x: x + d.sx / 2, seed: 1 };
  P.bricks.push(P.stem);
  x += d.sx + GAPS;
  A.stages.forEach(function (st, s) {
    var x0 = x;
    st.blocks.forEach(function (bk, b) {
      var dd = dims(bk.cout, bk.Lout);
      var br = { key: 'b' + bk.gi, path: 'block:' + bk.gi, zone: 'enc', stage: s, C: bk.cout, L: bk.Lout, d: dd,
                 x: x + dd.sx / 2, gi: bk.gi, blk: bk, seed: 2 + bk.gi };
      P.bricks.push(br); P.blocks.push(br);
      x += dd.sx + (b < st.blocks.length - 1 ? GAPB : 0);
    });
    P.stages.push({ s: s, x0: x0, x1: x, st: st, top: YC + dims(st.width, 1).sy / 2 });
    x += GAPS;
  });
  P.encEnd = x - GAPS;
  // head: pooled slices (one group per stage read), LayerNorm rings, the concatenation, the linear map, the embedding
  x = P.encEnd + 1.7;
  var groups = A.head.fus ? A.stages.map(function (st, s) { return { s: s, C: st.width }; })
                          : [{ s: A.stages.length - 1, C: A.sw[A.sw.length - 1] }];
  var tz = 0; groups.forEach(function (g) { g.d = dims(g.C, 1); tz += g.d.sz; });
  tz += 0.55 * (groups.length - 1);
  var zc = -tz / 2;
  groups.forEach(function (g) {
    g.z = zc + g.d.sz / 2; zc += g.d.sz + 0.55;
    A.head.ops.forEach(function (op, oi) {
      P.slices.push({ key: 'h' + g.s + op, path: 'head', zone: 'head', C: g.C, L: 1, d: g.d, x: x + oi * 0.44,
                      z: g.z, s: g.s, op: op, seed: 80 + g.s * 3 + oi });
    });
  });
  P.groups = groups;
  P.poolX = x; x += (A.head.nops - 1) * 0.44 + 0.9;
  P.lnX = A.head.fus ? x : null; if (A.head.fus) x += 0.9;
  var dc = dims(A.head.hin, 1, 40);
  P.cat = { key: 'cat', path: 'head', zone: 'head', C: A.head.hin, L: 1, d: dc, x: x + dc.sx / 2, seed: 120,
            capped: dc.rows * dc.cols < A.head.hin };
  x += dc.sx + 2.2;
  var de = { L: 1, rows: A.head.E, cols: 1, sx: TSTEP, sy: A.head.E * CELL, sz: CELL };
  P.emb = { key: 'emb', path: 'emb', zone: 'head', C: A.head.E, L: 1, d: de, x: x + de.sx / 2, seed: 140 };
  P.bricks.push(P.cat); P.bricks.push(P.emb);
  P.slices.forEach(function (s) { P.bricks.push(s); });
  P.headX0 = P.encEnd + 1.2; P.headX1 = x + de.sx;
  x += de.sx + 2.0;
  P.sph = { x: x + 1.35, R: 1.35 };
  x = P.sph.x + P.sph.R + 2.3;
  P.base = { x: x }; P.tr = [];
  for (var k = 1; k <= A.flow.K; k++) P.tr.push({ k: k, x: x + k * FGAP });
  P.box = { x: x + (A.flow.K + 1) * FGAP };
  P.cube = { x: P.box.x + 1.6 + CS / 2 + 0.6 };
  P.flowX0 = P.base.x - FS / 2; P.flowX1 = P.box.x + 0.2;
  P.end = P.cube.x + CS / 2;
  return P;
}

// ---------- makers ----------
function makeTensor(it) {
  var g = new T.Group(), mat = tensorMaterial(it.seed || 0);
  var mesh = new T.Mesh(GEO.box, mat);
  mesh.scale.set(it.d.sx, it.d.sy, it.d.sz); mesh.castShadow = true;
  mesh.userData.path = it.path; mesh.userData.pick = true; mesh.userData.key = it.key;
  g.add(mesh);
  var e = new T.LineSegments(GEO.edges, lineMat(pal.dark ? hdr(col(pal.accent), 0.6) : col(pal.muted),
                                                pal.dark ? 0.5 : 0.45));
  e.scale.copy(mesh.scale); g.add(e);
  mat.uniforms.uDims.value.set(it.d.L, it.d.rows, it.d.cols);
  g.userData.mesh = mesh; g.userData.edges = e; g.userData.mat = mat;
  return g;
}
function makeWindow(A, P) {
  var g = new T.Group(), tr = trace(A.W), mx = Math.max.apply(null, tr);
  var mat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.55, metalness: 0, transparent: true });
  var bars = new T.InstancedMesh(GEO.box, mat, A.W), m4 = new T.Matrix4(), q = new T.Quaternion(), c = new T.Color();
  var lo = pal.dark ? mixc(pal.ground, pal.accent, 0.35) : mixc(pal.line, pal.accent, 0.3);
  var hi = pal.dark ? col(pal.accent) : col(pal.accent);
  for (var i = 0; i < A.W; i++) {
    var h = 0.08 + 2.5 * tr[i] / mx;
    m4.compose(new T.Vector3((i + 0.5) * BAR, YC - 1.25 + h / 2, 0), q, new T.Vector3(BAR * 0.64, h, 0.55));
    bars.setMatrixAt(i, m4); c.copy(lo).lerp(hi, tr[i] / mx); bars.setColorAt(i, c);
  }
  bars.castShadow = true; bars.frustumCulled = false; g.add(bars);
  var plate = new T.Mesh(GEO.box, new T.MeshStandardMaterial({ color: col(pal.surface), roughness: 0.85, transparent: true }));
  plate.scale.set(P.win.x1 + 0.4, 0.06, 1.0); plate.position.set(P.win.x1 / 2, YC - 1.29, 0); plate.receiveShadow = true;
  g.add(plate);
  var pb = pickBox(P.win.x1 + 0.4, 3.4, 1.3, 'win'); pb.position.set(P.win.x1 / 2, YC + 0.1, 0); g.add(pb);
  g.userData.bars = bars; g.userData.tr = tr; g.userData.mx = mx; g.userData.lo = lo; g.userData.hi = hi;
  return g;
}
function makeArc(x0, x1, top, proj) {
  var g = new T.Group(), h = top + 0.32 + 0.1 * Math.min(4, x1 - x0);
  var cu = new T.CubicBezierCurve3(new T.Vector3(x0, YC, 0), new T.Vector3(x0, h + 0.25, 0),
                                   new T.Vector3(x1, h + 0.25, 0), new T.Vector3(x1, YC, 0));
  var c = pal.dark ? hdr(col(pal.accent), proj ? 1.5 : 1.15) : col(proj ? pal.ink : pal.muted);
  g.add(new T.Mesh(new T.TubeGeometry(cu, 30, proj ? 0.03 : 0.017, 6, false), basic(c, pal.dark ? 0.85 : 0.7)));
  if (proj) {
    var pb = new T.Mesh(GEO.box, basic(pal.dark ? hdr(col(pal.flag), 1.7) : col(pal.flag), 1));
    pb.scale.setScalar(0.14); pb.position.copy(cu.getPoint(0.5)); g.add(pb);
  }
  var bead = new T.Mesh(GEO.sph, basic(pal.dark ? hdr(col(pal.accent), 2.6) : col(pal.flag), 1));
  bead.scale.setScalar(0.07); bead.visible = false; g.add(bead);
  g.userData.curve = cu; g.userData.bead = bead;
  return g;
}
function makeTrunk(x0, x1) {
  var g = new T.Group();
  var ln = new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(x0, YC, 0), new T.Vector3(x1, YC, 0)]),
                      lineMat(pal.dark ? col(pal.muted) : col(pal.muted), 0.5));
  g.add(ln); return g;
}
function makeBeam(p0, p1, color, op, radius) {     // a curved tube between two points, rising between them
  var g = new T.Group(), mid = p0.clone().add(p1).multiplyScalar(0.5);
  mid.y += 0.9 + 0.12 * p0.distanceTo(p1);
  var cu = new T.QuadraticBezierCurve3(p0, mid, p1);
  g.add(new T.Mesh(new T.TubeGeometry(cu, 40, radius || 0.014, 5, false), basic(color, op)));
  var bead = new T.Mesh(GEO.sph, basic(pal.dark ? hdr(col(pal.accent), 2.6) : col(pal.flag), 1));
  bead.scale.setScalar(0.06); bead.visible = false; g.add(bead);
  g.userData.curve = cu; g.userData.bead = bead;
  return g;
}
function makeRing(radius, color, op) {
  var m = new T.Mesh(new T.TorusGeometry(radius, 0.022, 8, 48), basic(color, op));
  m.rotation.y = Math.PI / 2; return m;
}
function makeFan(P, A) {           // the linear layer: lines from the concatenation to the embedding
  var g = new T.Group(), pts = [], r = mulberry(5), a = P.cat, b = P.emb, n = 46;
  for (var i = 0; i < n; i++) {
    var y0 = YC + (r() - 0.5) * a.d.sy, z0 = (r() - 0.5) * a.d.sz;
    var y1 = YC + (Math.floor(r() * A.head.E) + 0.5 - A.head.E / 2) * CELL;
    pts.push(a.x + a.d.sx / 2, y0, z0, b.x - b.d.sx / 2, y1, 0);
  }
  var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
  g.add(new T.LineSegments(geo, lineMat(pal.dark ? col(pal.accent) : col(pal.muted), pal.dark ? 0.22 : 0.28)));
  return g;
}
function makeSphere(P) {
  var g = new T.Group(), R = P.sph.R;
  var shell = new T.Mesh(GEO.sph, new T.MeshStandardMaterial({ color: col(pal.surface), roughness: 0.12, metalness: 0.05,
    transparent: true, opacity: pal.dark ? 0.12 : 0.4, depthWrite: false }));
  shell.material.userData.noDepth = true; shell.scale.setScalar(R); g.add(shell);
  var pts = [], m, i;
  for (m = 0; m < 12; m++) {
    var ph = m / 12 * Math.PI * 2;
    for (i = 0; i < 40; i++) {
      var a0 = i / 40 * Math.PI, a1 = (i + 1) / 40 * Math.PI;
      pts.push(R * Math.sin(a0) * Math.cos(ph), R * Math.cos(a0), R * Math.sin(a0) * Math.sin(ph),
               R * Math.sin(a1) * Math.cos(ph), R * Math.cos(a1), R * Math.sin(a1) * Math.sin(ph));
    }
  }
  for (var p = 1; p < 8; p++) {
    var th = p / 8 * Math.PI, rr = R * Math.sin(th), y = R * Math.cos(th);
    for (i = 0; i < 56; i++) {
      var b0 = i / 56 * 2 * Math.PI, b1 = (i + 1) / 56 * 2 * Math.PI;
      pts.push(rr * Math.cos(b0), y, rr * Math.sin(b0), rr * Math.cos(b1), y, rr * Math.sin(b1));
    }
  }
  var lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(pts, 3));
  g.add(new T.LineSegments(lg, lineMat(col(pal.muted), pal.dark ? 0.26 : 0.32)));
  var dir = new T.Vector3(-0.45, 0.62, 0.64).normalize();
  var dot = new T.Mesh(GEO.sph, basic(pal.dark ? hdr(col(pal.accent), 2.4) : col(pal.flag), 1));
  dot.scale.setScalar(0.09); dot.position.copy(dir).multiplyScalar(R); g.add(dot);
  var rad = new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(), dir.clone().multiplyScalar(R)]),
                       lineMat(pal.dark ? hdr(col(pal.accent), 1.4) : col(pal.accent), 0.9));
  g.add(rad);
  var ring = makeRing(0.2, pal.dark ? hdr(col(pal.accent), 2) : col(pal.flag), 0);
  ring.position.copy(dot.position); ring.lookAt(dir.clone().multiplyScalar(3)); g.add(ring);
  var pb = pickBox(2 * R, 2 * R, 2 * R, 'emb'); g.add(pb);
  g.userData.dot = dot; g.userData.rad = rad; g.userData.ring = ring; g.userData.dir = dir; g.userData.R = R;
  return g;
}
function roundedSquare(s, r, n) {
  var pts = [], h = s / 2 - r, corners = [[h, h, 0], [-h, h, 0.5], [-h, -h, 1], [h, -h, 1.5]];
  corners.forEach(function (c) {
    for (var i = 0; i <= n; i++) { var a = (c[2] + i / n * 0.5) * Math.PI;
      pts.push(new T.Vector3(0, c[1] + r * Math.sin(a), c[0] + r * Math.cos(a))); }
  });
  return pts;
}
function cloudPoints(xy, scale, colorFn, size, op) {
  var pos = [], cols = [], c = new T.Color();
  xy.forEach(function (p, i) { pos.push(0, p[1] * scale, p[0] * scale); colorFn(i, c); cols.push(c.r, c.g, c.b); });
  var geo = new T.BufferGeometry();
  geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new T.Float32BufferAttribute(cols, 3));
  return new T.Points(geo, pointsMat(size || 0.08, 0xffffff, op == null ? 0.95 : op));
}
function pointColor() {
  var a = pal.dark ? hdr(col(pal.accent), 1.15) : col(pal.accent), b = pal.dark ? col(pal.ink) : col(pal.ink);
  return function (i, c) { c.copy(a).lerp(b, 0.25 * ((i * 0.61803) % 1)); };
}
function makeFrame(kind, k, K) {      // kind: 'base' | 'tr' | 'box'
  var g = new T.Group(), s = FS;
  var oc = pal.dark ? hdr(col(pal.accent), kind === 'tr' ? 0.9 : 0.7) : col(kind === 'tr' ? pal.ink : pal.muted);
  var ol = new T.LineLoop(new T.BufferGeometry().setFromPoints(roundedSquare(s, 0.3, 6)), lineMat(oc, 0.85));
  g.add(ol);
  var pane = new T.Mesh(GEO.plane, basic(col(pal.surface), pal.dark ? 0.16 : 0.5, { side: T.DoubleSide, depthWrite: false }));
  pane.material.userData.noDepth = true; pane.rotation.y = Math.PI / 2; pane.scale.set(s - 0.04, s - 0.04, 1);
  g.add(pane);
  var st = kind === 'base' ? 0 : (kind === 'box' ? K + 1 : k);
  var xy = BASE.map(function (u) { return stageXY(st, K, u); });
  var scale = kind === 'box' ? 0 : s / 2 / 3.3, pts;
  if (kind === 'box') {
    var b = s * 0.78;
    pts = cloudPoints(xy.map(function (p) { return [p[0] - 0.5, p[1] - 0.5]; }), b, pointColor(), 0.07);
    var sq = new T.LineLoop(new T.BufferGeometry().setFromPoints([new T.Vector3(0, -b / 2, -b / 2),
      new T.Vector3(0, b / 2, -b / 2), new T.Vector3(0, b / 2, b / 2), new T.Vector3(0, -b / 2, b / 2)]),
      lineMat(pal.dark ? col(pal.muted) : col(pal.muted), 0.6));
    g.add(sq);
  } else pts = cloudPoints(xy, scale, pointColor(), 0.07);
  g.add(pts);
  var pb = pickBox(0.35, s, s, kind === 'tr' ? 'tr:' + k : kind); g.add(pb);
  g.userData.points = pts; g.userData.xy = xy; g.userData.scale = scale;
  return g;
}
function condLayout(k, A) {         // the conditioner's nodes and connections (used by makeCond and by the range's flow)
  var D = Math.min(A.flow.D, 6), nl = Math.min(A.flow.hlEff, 6), nh = Math.max(4, Math.min(9, Math.round(A.flow.hf / 28)));
  var order = []; for (var q = 0; q < D; q++) order.push(q);          // at most 6 parameters drawn
  if (k % 2 === 0) order.reverse();
  var degIn = []; order.forEach(function (p, pos) { degIn[p] = pos + 1; });
  var nctx = Math.min(A.flow.E, 5), cols = [], z0 = -1.25, z1 = 1.25, ncol = nl + 2, y0 = YC + FS / 2 + 0.55, y1 = y0 + 1.6;
  function colZ(i) { return z0 + (z1 - z0) * i / (ncol - 1); }
  var inp = []; for (var p = 0; p < D; p++) inp.push({ deg: degIn[p], ctx: false });
  for (var c = 0; c < nctx; c++) inp.push({ deg: 0, ctx: true });
  cols.push(inp);
  for (var l = 0; l < nl; l++) { var hcol = []; for (var h = 0; h < nh; h++) hcol.push({ deg: (h + l) % D }); cols.push(hcol); }
  var outc = []; for (p = 0; p < D; p++) outc.push({ deg: degIn[p], out: true }); cols.push(outc);
  var nodePos = cols.map(function (cl, ci) {
    return cl.map(function (nd, ni) { return new T.Vector3(0, y0 + (y1 - y0) * (cl.length === 1 ? 0.5 : ni / (cl.length - 1)), colZ(ci)); });
  });
  var seg = [], segOn = [];
  for (ci = 0; ci < cols.length - 1; ci++) {
    for (var a = 0; a < cols[ci].length; a++) for (var b = 0; b < cols[ci + 1].length; b++) {
      var na = cols[ci][a], nb = cols[ci + 1][b], ok;
      if (nb.out) ok = nb.deg > na.deg; else ok = na.ctx || nb.deg >= na.deg;
      if (ok) { var pa = nodePos[ci][a], pb = nodePos[ci + 1][b]; seg.push(pa.x, pa.y, pa.z, pb.x, pb.y, pb.z); }
    }
  }
  var ci;
  return { D: D, cols: cols, nodePos: nodePos, seg: seg, y0: y0, y1: y1, z0: z0, z1: z1 };
}
function makeCond(k, A) {            // the conditioner: a masked MLP, drawn in the frame's plane.  Degrees as in MADE
  // (Germain et al. 2015): parameter p has the degree of its place in this transform's order; a hidden unit of degree
  // h hears inputs of degree <= h and the context (the embedding) always; the output of parameter p hears hidden units
  // of degree < its own.  Degree-0 units hear the context alone, so the first parameter's spline depends on z only.
  var g = new T.Group(), C = condLayout(k, A), D = C.D, cols = C.cols, nodePos = C.nodePos, seg = C.seg, y0 = C.y0, y1 = C.y1, z0 = C.z0, z1 = C.z1;
  var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(seg, 3));
  var lines = new T.LineSegments(geo, lineMat(pal.dark ? col(pal.accent) : col(pal.muted), pal.dark ? 0.3 : 0.35));
  g.add(lines);
  var nodes = 0; cols.forEach(function (cl) { nodes += cl.length; });
  var inst = new T.InstancedMesh(GEO.sph, basic(0xffffff, 1), nodes), m4 = new T.Matrix4(), cc = new T.Color(), ii = 0;
  cols.forEach(function (cl, cix) {
    cl.forEach(function (nd, ni) {
      m4.makeScale(0.055, 0.055, 0.055); m4.setPosition(nodePos[cix][ni]); inst.setMatrixAt(ii, m4);
      if (nd.ctx) cc.copy(pal.dark ? hdr(col(pal.flag), 1.3) : col(pal.flag));
      else if (nd.out || cix === 0) cc.copy(pal.dark ? hdr(col(pal.accent), 1.5) : col(pal.accent));
      else cc.copy(col(pal.muted));
      inst.setColorAt(ii, cc); ii++;
    });
  });
  inst.frustumCulled = false; g.add(inst);
  var pb = pickBox(0.3, y1 - y0 + 0.3, z1 - z0 + 0.3, 'tr:' + k); pb.position.set(0, (y0 + y1) / 2, 0); g.add(pb);
  g.userData.ctxPos = nodePos[0].slice(D).map(function (v) { return v.clone(); });
  g.userData.lines = lines; g.userData.inst = inst;
  return g;
}
function splinePts(k, bins) {        // the spline's curve (used by makeSpline and by the range's flow)
  var sp = rqs(bins, 100 + k), s = 1.5, yb = YC - FS / 2 - 0.4 - s, zc = 0, pts = [];
  for (var i = 0; i <= 120; i++) { var x = -sp.B * 1.15 + i / 120 * 2.3 * sp.B, y = sp.f(x);
    pts.push(new T.Vector3(0, yb + (y / sp.B / 1.15 + 1) / 2 * s, zc + (x / sp.B / 1.15) * s / 2)); }
  return { sp: sp, s: s, yb: yb, zc: zc, pts: pts };
}
function makeSpline(k, bins) {       // the transform's spline, drawn below its frame
  var g = new T.Group(), L = splinePts(k, bins), sp = L.sp, s = L.s, yb = L.yb, zc = L.zc, pts = L.pts, i;
  g.add(new T.Line(new T.BufferGeometry().setFromPoints(pts), lineMat(pal.dark ? hdr(col(pal.accent), 1.3) : col(pal.accent), 1)));
  var ax = new T.LineSegments(new T.BufferGeometry().setFromPoints([new T.Vector3(0, yb, -s / 2), new T.Vector3(0, yb, s / 2),
    new T.Vector3(0, yb, -s / 2), new T.Vector3(0, yb + s, -s / 2)]), lineMat(col(pal.muted), 0.5));
  g.add(ax);
  var kn = new T.InstancedMesh(GEO.sph, basic(pal.dark ? col(pal.ink) : col(pal.ink), 1), bins + 1), m4 = new T.Matrix4();
  for (i = 0; i <= bins; i++) { m4.makeScale(0.035, 0.035, 0.035);
    m4.setPosition(0, yb + (sp.ys[i] / sp.B / 1.15 + 1) / 2 * s, zc + (sp.xs[i] / sp.B / 1.15) * s / 2); kn.setMatrixAt(i, m4); }
  g.add(kn);
  return g;
}
function makeCube(A) {
  var g = new T.Group(), S = CS, r = mulberry(21);
  var e = new T.LineSegments(GEO.edges, lineMat(pal.dark ? hdr(col(pal.accent), 0.9) : col(pal.ink), 0.8));
  e.scale.setScalar(S); g.add(e);
  [[0, 0, -S / 2, 0, 0], [0, -S / 2, 0, -Math.PI / 2, 0], [-S / 2, 0, 0, 0, Math.PI / 2]].forEach(function (w) {
    var m = new T.Mesh(GEO.plane, basic(col(pal.surface), pal.dark ? 0.1 : 0.55, { side: T.DoubleSide, depthWrite: false }));
    m.material.userData.noDepth = true; m.scale.set(S, S, 1); m.position.set(w[0], w[1], w[2]);
    m.rotation.set(w[3], w[4], 0); g.add(m);
  });
  var M = A.M, per = Math.max(60, Math.round(900 / M)), pos = [], cols = [], sh = [], shc = [], c = new T.Color();
  var tints = []; for (var m = 0; m < M; m++) tints.push(pal.dark ? hdr(col(pal.accent), 1.25).lerp(col(pal.ink), 0.45 * m / Math.max(1, M - 1))
                                                                  : col(pal.accent).lerp(col(pal.flag), 0.5 * m / Math.max(1, M - 1)));
  var all = [];
  for (m = 0; m < M; m++) {
    var s3 = [0.18 * gauss(r), 0.18 * gauss(r), 0.18 * gauss(r)];
    for (var i = 0; i < per; i++) {
      var u = BASE[(m * per + i) % NP], j = [u[0] + 0.15 * gauss(r), u[1] + 0.15 * gauss(r), u[2] + 0.15 * gauss(r)];
      var p = post3(j, s3); all.push(p);
      pos.push((p[0] - 0.5) * S, (p[1] - 0.5) * S, (p[2] - 0.5) * S); c.copy(tints[m]); cols.push(c.r, c.g, c.b);
      sh.push((p[0] - 0.5) * S, (p[1] - 0.5) * S, -S / 2 + 0.01, -S / 2 + 0.01, (p[1] - 0.5) * S, (p[2] - 0.5) * S,
              (p[0] - 0.5) * S, -S / 2 + 0.01, (p[2] - 0.5) * S);
      for (var q = 0; q < 3; q++) shc.push(c.r * 0.6, c.g * 0.6, c.b * 0.6);
    }
  }
  var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new T.Float32BufferAttribute(cols, 3));
  var cloud = new T.Points(geo, pointsMat(0.075, 0xffffff, 0.95)); g.add(cloud);
  var g2 = new T.BufferGeometry(); g2.setAttribute('position', new T.Float32BufferAttribute(sh, 3));
  g2.setAttribute('color', new T.Float32BufferAttribute(shc, 3));
  g.add(new T.Points(g2, pointsMat(0.05, 0xffffff, pal.dark ? 0.35 : 0.4)));
  // marginals of theta1 (above the top back edge) and theta2 (beside the right back edge)
  [0, 1].forEach(function (ax) {
    var nb = 40, hist = new Array(nb).fill(0);
    all.forEach(function (p) { hist[Math.min(nb - 1, Math.floor(p[ax] * nb))] += 1; });
    var sm = hist.map(function (v, i) { var a = 0, w = 0; for (var d = -2; d <= 2; d++) { var k2 = i + d;
      if (k2 >= 0 && k2 < nb) { var ww = Math.exp(-d * d / 2); a += ww * hist[k2]; w += ww; } } return a / w; });
    var mx = Math.max.apply(null, sm), pts = [];
    sm.forEach(function (v, i) { var t = (i + 0.5) / nb, hgt = 0.75 * v / mx;
      pts.push(ax === 0 ? new T.Vector3((t - 0.5) * S, S / 2 + 0.12 + hgt, -S / 2) : new T.Vector3(S / 2 + 0.12 + hgt, (t - 0.5) * S, -S / 2)); });
    g.add(new T.Line(new T.BufferGeometry().setFromPoints(pts), lineMat(pal.dark ? hdr(col(pal.accent), 1.3) : col(pal.accent), 0.95)));
  });
  var pb = pickBox(S, S, S, 'post'); g.add(pb);
  g.userData.cloud = cloud; g.userData.all = all;
  return g;
}
function makeGhost(P, m, M) {        // another member of the ensemble: the same architecture, other seeds
  var g = new T.Group(), op = 0.05 + 0.16 * (1 - m / M), c = pal.dark ? col(pal.accent) : col(pal.muted);
  P.bricks.forEach(function (b) {
    if (b.zone === 'head' && b.key !== 'emb') return;
    var e = new T.LineSegments(GEO.edges, lineMat(c, op * 1.6)); e.scale.set(b.d.sx, b.d.sy, b.d.sz);
    e.position.set(b.x, YC, b.z || 0); g.add(e);
  });
  P.tr.concat([P.base, P.box]).forEach(function (f) {
    var ol = new T.LineLoop(new T.BufferGeometry().setFromPoints(roundedSquare(FS, 0.3, 4)), lineMat(c, op * 1.4));
    ol.position.set(f.x, YC, 0); g.add(ol);
  });
  var ring = new T.Mesh(new T.TorusGeometry(P.sph.R, 0.012, 6, 48), basic(c, op * 1.4));
  ring.position.set(P.sph.x, YC, 0); g.add(ring);
  return g;
}
function makeRange(Pr, label2, colr) {   // the outline of one end of the search's range
  var g = new T.Group();
  Pr.bricks.forEach(function (b) {
    if (b.zone !== 'enc') return;
    var e = new T.LineSegments(GEO.edges, lineMat(colr, 0.55)); e.scale.set(b.d.sx, b.d.sy, b.d.sz);
    e.position.set(b.x, YC, 0); g.add(e);
  });
  return g;
}
function makeRangeFlow(Pr, A, colr) {   // the flow of one end of the search's range, as an outline: the frames of the
  // noise, of each transform and of the box (the model view's rounded squares), each transform's conditioner (its MLP's
  // connections, which follow the hidden layers and features) and its spline (which follows the bins); lines only
  var g = new T.Group(), xs = [Pr.base.x].concat(Pr.tr.map(function (f) { return f.x; })).concat([Pr.box.x]);
  xs.forEach(function (x) {
    var ol = new T.LineLoop(new T.BufferGeometry().setFromPoints(roundedSquare(FS, 0.3, 6)), lineMat(colr, 0.55));
    ol.position.set(x, YC, 0); g.add(ol); });
  Pr.tr.forEach(function (f) {
    var C = condLayout(f.k, A), geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(C.seg, 3));
    var ln = new T.LineSegments(geo, lineMat(colr, 0.3)); ln.position.set(f.x, 0, 0); g.add(ln);
    var sl = new T.Line(new T.BufferGeometry().setFromPoints(splinePts(f.k, A.flow.bins).pts), lineMat(colr, 0.55)); sl.position.set(f.x, 0, 0); g.add(sl);
  });
  return g;
}
function makeTriplet(P) {            // the encoder's loss on the sphere: anchor, positive, negative
  var g = new T.Group(), R = P.sph.R + 0.01;
  var a = new T.Vector3(-0.45, 0.62, 0.64).normalize(), pv = new T.Vector3(-0.2, 0.78, 0.6).normalize(),
      nv = new T.Vector3(0.75, -0.1, 0.65).normalize();
  [[a, pal.accent, 'anchor'], [pv, pal.accent, 'positive'], [nv, pal.flag, 'negative']].forEach(function (q, i) {
    var d = new T.Mesh(GEO.sph, basic(pal.dark ? hdr(col(q[1]), 2.2) : col(q[1]), 1));
    d.scale.setScalar(i === 0 ? 0.1 : 0.085); d.position.copy(q[0]).multiplyScalar(R); g.add(d);
  });
  function geo(u, v) {
    var pts = [], ang = u.angleTo(v);
    for (var i = 0; i <= 40; i++) { var t = i / 40;
      var w = u.clone().multiplyScalar(Math.sin((1 - t) * ang)).add(v.clone().multiplyScalar(Math.sin(t * ang))).divideScalar(Math.sin(ang));
      pts.push(w.multiplyScalar(R + 0.02)); }
    return new T.BufferGeometry().setFromPoints(pts);
  }
  g.add(new T.Line(geo(a, pv), lineMat(pal.dark ? hdr(col(pal.accent), 1.5) : col(pal.accent), 1)));
  g.add(new T.Line(geo(a, nv), lineMat(pal.dark ? hdr(col(pal.flag), 1.5) : col(pal.flag), 1)));
  return g;
}
function makeNpeMark(P) {            // -log q(theta | x) at a simulated theta: a cross-hair in the posterior cube
  var g = new T.Group(), S = CS, p = [0.58, 0.52, 0.55], c = pal.dark ? hdr(col(pal.flag), 1.8) : col(pal.flag);
  var x = (p[0] - 0.5) * S, y = (p[1] - 0.5) * S, z = (p[2] - 0.5) * S, h = 0.42;
  var seg = [x - h, y, z, x + h, y, z, x, y - h, z, x, y + h, z, x, y, z - h, x, y, z + h];
  var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(seg, 3));
  g.add(new T.LineSegments(geo, lineMat(c, 1)));
  var d = new T.Mesh(GEO.sph, basic(c, 1)); d.scale.setScalar(0.08); d.position.set(x, y, z); g.add(d);
  var beam = new T.Mesh(new T.CylinderGeometry(0.02, 0.02, S * 0.9, 8), basic(c, 0.45));
  beam.position.set(x, y + S * 0.45 + 0.05, z); g.add(beam);
  return g;
}
function makeRepMark(P) {            // the replicate term: two posteriors from replicate windows, pulled together
  var g = new T.Group(), S = CS, r = mulberry(31), cols = [pal.accent, pal.flag];
  [[-0.1, 0.06], [0.12, -0.05]].forEach(function (sh, ri) {
    var pos = [], cl = [], c = pal.dark ? hdr(col(cols[ri]), 1.3) : col(cols[ri]);
    for (var i = 0; i < 160; i++) { var u = BASE[(i * 3 + ri * 57) % NP], p = post3([u[0] * 0.5, u[1] * 0.5, u[2] * 0.5], [sh[0] * 4, sh[1] * 4, 0]);
      pos.push((p[0] - 0.5) * S, (p[1] - 0.5) * S, (p[2] - 0.5) * S + 0.02 * gauss(r)); cl.push(c.r, c.g, c.b); }
    var geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
    geo.setAttribute('color', new T.Float32BufferAttribute(cl, 3));
    g.add(new T.Points(geo, pointsMat(0.085, 0xffffff, 1)));
  });
  return g;
}
