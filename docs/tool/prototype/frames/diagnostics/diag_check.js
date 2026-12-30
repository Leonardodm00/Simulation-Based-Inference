// node diag_check.js [frame] [raw] : the Network diagnostics layout on the kit (contract V15, GD0-GD11).
// (K) the kit's own assertions on this frame (kit_check.js all(F): shell, settings menu, heads, information, parameters,
//     staleness, status icons, spiral, checklist, problems, configuration, names, splitters, colour only, dimensions,
//     axes); then the layout's own:
// (D) every primary number the frame embeds (HPD levels, ranks, TARP fractions, quantiles, contraction, the information
//     spectrum, the replicate statistic, log q, the encoder's spectrum, components, k-means, ARI, silhouette and the
//     local check's neighbours), recomputed independently here from the raw illustrative data (diag_raw.json), for
//     the three examples and both numbers of draws; one row per simulated network, as sbitool/diagnostics.py;
// (S) what the run's steps compute from them with the parameters (curves, bands, counts, the local estimate, the
//     corrected T), recomputed here and compared with the frame's results;
// (E) the failures' standard signatures, numerically; (L) the layout's own rules (no verdict sentence on a panel,
//     every key under "diagnostics", the model page, names from the model, ASCII);
// (C) the drawings apart from the illustrative data: with the marked blocks cut as the application's build cuts them, the
//     layout has no computation and no example; given the frame's values it draws, says and lists exactly what the frame
//     does; without a value every panel is empty with its reason; each value taken away in turn: no throw, no number made up;
// (V) the two views (SPEC, wave V, block V2): the three stages, the step a card fills, the locks by need, the phase at opening,
//     the tours walked; with the kit's own checks of them (stepCard on the layout as it is; views, host, pageNeeds, pageFaults).
// Usage: node --max-old-space-size=2500 diag_check.js [frame] [raw]
const fs = require('fs');
const K = require(__dirname + '/../shared/kit/kit_check.js');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/diag/Diagnostics.dc.html';
const RAWF = process.argv[3] || '/home/claude/work/frames_d232/diag/diag_raw.json';
const F = K.load(FRAME);
// the held-out set is there when the page has opened (diag_layout.js, L.opened: in a browser a microtask puts it in)
const mk0 = F.mk;
// the kit's own suites see the layout as it is: they fill its first step, which no run can start, by its card's first button
K.all(F);
const mkFilled = F.mk = function (props) { const c = mk0(props); c._L().opened(); return c; };
const need = F.need;
let SEC = ''; const sec = s => { SEC = s; };
function f64(b) { const B = Buffer.from(b, 'base64'); return new Float64Array(B.buffer, B.byteOffset, B.length / 8); }
function f32(b) { const B = Buffer.from(b, 'base64'); return new Float32Array(B.buffer.slice(B.byteOffset, B.byteOffset + B.length)); }
// the standard normal CDF: erf by its series below 3, erfc by its continued fraction above (double precision)
function erfcCF(x) { let f = x, C = x, Dd = 0, tiny = 1e-300; for (let k = 1; k < 300; k++) { const a = k / 2; Dd = x + a * Dd; Dd = Dd === 0 ? tiny : Dd; C = x + a / C; C = C === 0 ? tiny : C; Dd = 1 / Dd; const del = C * Dd; f *= del; if (Math.abs(del - 1) < 1e-16) break; } return Math.exp(-x * x) / Math.sqrt(Math.PI) / f; }
function erfSeries(x) { let s = x, t = x, k = 0; while (Math.abs(t) > 1e-17 * Math.abs(s) && k < 200) { k++; t *= -x * x / k; s += t / (2 * k + 1); } return 2 / Math.sqrt(Math.PI) * s; }
function Phi(y) { const x = y / Math.SQRT2; if (Math.abs(x) < 3) return 0.5 * (1 + erfSeries(x)); return x > 0 ? 1 - 0.5 * erfcCF(x) : 0.5 * erfcCF(-x); }
function close(a, b, rel, abs) { return Math.abs(a - b) <= (abs == null ? 1e-9 : abs) + (rel == null ? 2e-4 : rel) * Math.abs(b); }
function arrClose(A, B, tag, rel, abs) { let bad = 0, worst = ''; A.forEach((a, i) => { if (!close(a, B[i], rel, abs)) { bad++; if (!worst) worst = i + ': ' + a + ' vs ' + B[i]; } }); need(A.length === B.length && bad === 0, tag + ' (' + A.length + ' values; ' + bad + ' differ; ' + worst + ')'); }
function quant(sorted, q) { const pos = q * (sorted.length - 1), lo = Math.floor(pos), hi = Math.ceil(pos); return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo); }
function binomPpf(q, nn, p) { let cdf = 0, lp = nn * Math.log(1 - p); for (let k = 0; k <= nn; k++) { if (k > 0) lp += Math.log((nn - k + 1) / k) + Math.log(p / (1 - p)); cdf += Math.exp(lp); if (cdf >= q - 1e-12) return k; } return nn; }
function jacobi(A0, d) { const A = A0.map(r => r.slice()), V = A.map((r, i) => r.map((x, j) => i === j ? 1 : 0));
  for (let sweep = 0; sweep < 100; sweep++) { let off = 0; for (let i = 0; i < d; i++) for (let j = i + 1; j < d; j++) off += A[i][j] * A[i][j]; if (off < 1e-30) break;
    for (let p = 0; p < d; p++) for (let q = p + 1; q < d; q++) { if (Math.abs(A[p][q]) < 1e-300) continue;
      const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), cs = 1 / Math.sqrt(t * t + 1), sn = t * cs;
      for (let k = 0; k < d; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = cs * akp - sn * akq; A[k][q] = sn * akp + cs * akq; }
      for (let k = 0; k < d; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = cs * apk - sn * aqk; A[q][k] = sn * apk + cs * aqk; }
      for (let k = 0; k < d; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = cs * vkp - sn * vkq; V[k][q] = sn * vkp + cs * vkq; } } }
  return { w: A.map((r, i) => r[i]), V: V }; }
function cov(X, ddof) { const nr = X.length, d = X[0].length, m = new Array(d).fill(0); X.forEach(r => r.forEach((v, j) => { m[j] += v / nr; }));
  const C = []; for (let i = 0; i < d; i++) { C.push(new Array(d).fill(0)); } X.forEach(r => { for (let i = 0; i < d; i++) { const a = r[i] - m[i]; for (let j = i; j < d; j++) C[i][j] += a * (r[j] - m[j]); } });
  for (let i = 0; i < d; i++) for (let j = i; j < d; j++) { C[i][j] /= (nr - ddof); C[j][i] = C[i][j]; } return { C: C, m: m }; }
function chol(A, d) { const L = A.map(r => new Array(d).fill(0)); for (let i = 0; i < d; i++) for (let j = 0; j <= i; j++) { let s = A[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k]; L[i][j] = i === j ? Math.sqrt(s) : s / L[j][j]; } return L; }
function cholSolve(L, b, d) { const y = new Array(d); for (let i = 0; i < d; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; } const x = new Array(d); for (let i = d - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < d; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; } return x; }
const RAW = JSON.parse(fs.readFileSync(RAWF, 'utf8'));
const c0 = F.mk({}); F.render(c0); const KD = (function () { let d = null; try { d = c0._S('coverage').data; } catch (e) { d = null; } return d; })();
need(!!KD && !!KD.cases, 'the frame\'s data are reachable');
const P = RAW.P, M = RAW.M, N = RAW.N, NT = RAW.NT, E = RAW.E, LOG2PI = Math.log(2 * Math.PI), EXS = ['calibrated', 'overconfident', 'biased'], SPLITS = ['test'];
const CAL = []; for (let i = 0; i < N; i += RAW.R) CAL.push(i); const NC = CAL.length;      // the calibration rows: the first of each network
const GRID = []; for (let i = 0; i <= 50; i++) GRID.push(i / 50);
const ecdfOn = v => { const s = v.slice().sort((a, b) => a - b); let j = 0; return GRID.map(g => { while (j < s.length && s[j] <= g + 1e-12) j++; return j / s.length; }); };
const dkw = (n, l) => Math.sqrt(Math.log(2 / (1 - l)) / (2 * n));
const REF = {};
// ================================================================ (D) primary numbers from the raw data
sec('D');
SPLITS.forEach(sp => { const R = RAW.splits[sp], ts = f64(R.theta_star), ys = f64(R.ystar), Z = f32(R.z), refs = f64(R.refs), ze = f64(R.zemb);
  const T = (i, p) => ts[i * P + p], Y = (i, p) => ys[i * P + p];
  const zemb = []; for (const i of CAL) zemb.push(Array.from(ze.subarray(i * E, (i + 1) * E)));
  // the encoder
  const enc = KD.enc[sp], CZ = cov(zemb, 1), J = jacobi(CZ.C, E), ordr = J.w.map((w, i) => [w, i]).sort((a, b) => b[0] - a[0]), ev = ordr.map(x => Math.max(0, x[0])), tot = ev.reduce((a, b) => a + b, 0);
  arrClose(enc.ev, ev.map(v => v / tot), sp + ' explained variance', 2e-4, 1e-7); need(close(enc.reff, tot * tot / ev.reduce((a, b) => a + b * b, 0)), sp + ' effective rank');
  const axes = [0, 1, 2].map(a => { const vc = J.V.map(r => r[ordr[a][1]]); let im = 0; vc.forEach((v, i) => { if (Math.abs(v) > Math.abs(vc[im])) im = i; }); return vc[im] < 0 ? vc.map(v => -v) : vc; });
  arrClose([].concat(...enc.scores), [].concat(...zemb.map(zz => axes.map(ax => zz.reduce((a, v, k) => a + (v - CZ.m[k]) * ax[k], 0)))), sp + ' three principal components', 3e-4, 1e-5);
  arrClose(enc.held, ev.slice(0, 3).map(v => v / tot), sp + ' variance held by the three components', 2e-4, 1e-7);
  const cls = CAL.map(i => R.cls[i]), km = enc.km; need(JSON.stringify(cls) === JSON.stringify(enc.cls) && JSON.stringify(km) === JSON.stringify(R.km), sp + ' classes and k-means labels as stored');
  const cent = [0, 1, 2].map(c => { const ii = km.map((l, i) => l === c ? i : -1).filter(i => i >= 0), m0 = new Array(E).fill(0); ii.forEach(i => zemb[i].forEach((v, k) => { m0[k] += v / ii.length; })); return m0; });
  need(km.every((l, i) => { const d = cent.map(cc => cc.reduce((a, v, k) => a + (v - zemb[i][k]) ** 2, 0)); return d[l] <= Math.min(...d) + 1e-12; }), sp + ' the k-means labels are a fixed point of Lloyd\'s step');
  const ari = (a, b) => { const tab = {}, ra = {}, rb = {}, c2 = x => x * (x - 1) / 2; a.forEach((x, i) => { const k = x + ',' + b[i]; tab[k] = (tab[k] || 0) + 1; ra[x] = (ra[x] || 0) + 1; rb[b[i]] = (rb[b[i]] || 0) + 1; });
    const sij = Object.values(tab).reduce((s, v) => s + c2(v), 0), sa = Object.values(ra).reduce((s, v) => s + c2(v), 0), sb = Object.values(rb).reduce((s, v) => s + c2(v), 0), ex = sa * sb / c2(a.length); return (sij - ex) / (0.5 * (sa + sb) - ex); };
  need(close(enc.ari, ari(cls, km)), sp + ' ARI');
  const nz = zemb.map(zz => { const nn = Math.hypot(...zz); return zz.map(v => v / nn); }); let sil = 0;
  for (let i = 0; i < NC; i++) { const sums = [0, 0, 0], cnts = [0, 0, 0]; for (let k = 0; k < NC; k++) { if (k === i) continue; const d = 1 - nz[i].reduce((a, v, q) => a + v * nz[k][q], 0); sums[cls[k]] += d; cnts[cls[k]]++; }
    const a = sums[cls[i]] / cnts[cls[i]], b = Math.min(...[0, 1, 2].filter(c => c !== cls[i]).map(c => sums[c] / cnts[c])); sil += (b - a) / Math.max(a, b) / NC; }
  need(close(enc.sil, sil), sp + ' silhouette (cosine)');
  const picks = [0, 1, 2].map(cl => { const ii = cls.map((c, i) => c === cl ? i : -1).filter(i => i >= 0), cen = new Array(E).fill(0); ii.forEach(i => zemb[i].forEach((v, k) => { cen[k] += v / ii.length; }));
    let best = -1, bd = Infinity; ii.forEach(i => { const d = Math.hypot(...zemb[i].map((v, k) => v - cen[k])); if (d < bd) { bd = d; best = i; } }); return best; });
  need(JSON.stringify(picks) === JSON.stringify(enc.picks), sp + ' the local check\'s three observations');
  picks.forEach((o, j) => need(JSON.stringify(zemb.map((zz, i) => [Math.hypot(...zz.map((v, k) => v - zemb[o][k])), i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 100).map(x => x[1])) === JSON.stringify(enc.nn[j]), sp + ' the 100 nearest of observation ' + (o + 1)));
  arrClose([].concat(...KD.truth[sp]), [].concat(...[...Array(P).keys()].map(p => CAL.map(i => T(i, p)))), sp + ' the true values', 0, 6e-5);
  EXS.forEach(ex => { const X = R.examples[ex], mu = f64(X.mu), sd = f64(X.sd), idx = (i, j, p) => (i * M + j) * P + p;
    const lmem = (i, j, yv) => { let s = 0; for (let p = 0; p < P; p++) { const s0 = sd[idx(i, j, p)], u = (yv(p) - mu[idx(i, j, p)]) / s0; s += -0.5 * u * u - Math.log(s0) - 0.5 * LOG2PI; } return s; };
    const lphi = yv => { let s = 0; for (let p = 0; p < P; p++) s += -0.5 * yv(p) * yv(p) - 0.5 * LOG2PI; return s; };
    const lens = (i, yv) => { const c = []; for (let j = 0; j < M; j++) c.push(lmem(i, j, yv)); const mx = Math.max(...c); return mx + Math.log(c.reduce((a, v) => a + Math.exp(v - mx), 0)) - Math.log(M) - lphi(yv); };
    const L = KD.lp[sp + '/' + ex], yt = i => p => Y(i, p);
    for (let j = 0; j < M; j++) arrClose(L.members[j], [...Array(N).keys()].map(i => lmem(i, j, yt(i)) - lphi(yt(i))), sp + '/' + ex + ' log q, network ' + (j + 1), 2e-6, 1e-4);
    arrClose(L.ens, [...Array(N).keys()].map(i => lens(i, yt(i))), sp + '/' + ex + ' log q, ensemble', 2e-6, 1e-4);
    RAW.draws.forEach(Ls => { const S = M * Ls, tag = sp + '/' + ex + '/' + S, cs = KD.cases[tag], out = {};
      const yd = new Float64Array(N * S * P), th = new Float64Array(N * S * P);
      for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) for (let l = 0; l < Ls; l++) for (let p = 0; p < P; p++) { const o = (i * S + j * Ls + l) * P + p, zz = Z[(((i * M + j) * RAW.L) + l) * P + p]; yd[o] = mu[idx(i, j, p)] + sd[idx(i, j, p)] * zz; th[o] = Phi(yd[o]); }
      const yv = (i, s) => p => yd[(i * S + s) * P + p];
      const hpd = [], hpdM = [...Array(M)].map(() => []);
      for (const i of CAL) { const lt = lens(i, yt(i)); let ge = 0; for (let s = 0; s < S; s++) if (lens(i, yv(i, s)) >= lt) ge++; hpd.push(ge);
        for (let j = 0; j < M; j++) { const ltj = lmem(i, j, yt(i)) - lphi(yt(i)); let g2 = 0; for (let l = 0; l < Ls; l++) { const q = yv(i, j * Ls + l); if (lmem(i, j, q) - lphi(q) >= ltj) g2++; } hpdM[j].push(g2); } }
      need(JSON.stringify(hpd) === JSON.stringify(cs.hpd) && JSON.stringify(hpdM) === JSON.stringify(cs.hpd_mem), tag + ' HPD levels of the ensemble and of each network, exactly');
      const ranks = [...Array(P).keys()].map(p => CAL.map(i => { let c = 0; for (let s = 0; s < S; s++) if (th[(i * S + s) * P + p] < T(i, p)) c++; return c; }));
      need(JSON.stringify(ranks) === JSON.stringify(cs.ranks), tag + ' SBC ranks, exactly');
      const fT = CAL.map(i => { let dt = 0; for (let p = 0; p < P; p++) dt += (T(i, p) - refs[i * P + p]) ** 2; dt = Math.sqrt(dt); let c = 0; for (let s = 0; s < S; s++) { let d = 0; for (let p = 0; p < P; p++) d += (th[(i * S + s) * P + p] - refs[i * P + p]) ** 2; if (Math.sqrt(d) < dt) c++; } return c; });
      need(JSON.stringify(fT) === JSON.stringify(cs.tarp), tag + ' TARP fractions, exactly');
      const q = [0.1, 0.5, 0.9].map(() => [...Array(P)].map(() => [])), inside = [], bias = [];
      for (let p = 0; p < P; p++) { let ins = 0, e = 0; for (const i of CAL) { const v = []; for (let s = 0; s < S; s++) v.push(th[(i * S + s) * P + p]); v.sort((a, b) => a - b);
          const a1 = quant(v, 0.1), a5 = quant(v, 0.5), a9 = quant(v, 0.9); q[0][p].push(a1); q[1][p].push(a5); q[2][p].push(a9); if (T(i, p) >= a1 && T(i, p) <= a9) ins++; e += a5 - T(i, p); }
        inside.push(ins / NC); bias.push(e / NC / Math.sqrt(1 / 12)); }
      ['q10', 'q50', 'q90'].forEach((k, j) => arrClose([].concat(...cs.rec[k]), [].concat(...q[j]), tag + ' recovery ' + k, 3e-4, 1e-4));
      arrClose(cs.rec.inside, inside, tag + ' recovery: truths inside'); arrClose(cs.rec.bias, bias, tag + ' recovery: mean offset', 2e-4, 1e-6);
      const con = [], per = []; for (let p = 0; p < P; p++) { let m0 = 0; for (const i of CAL) m0 += T(i, p) / NC; let pv = 0; for (const i of CAL) pv += (T(i, p) - m0) ** 2 / NC;
        let post = 0; const pp = []; for (const i of CAL) { let mm = 0; for (let s = 0; s < S; s++) mm += th[(i * S + s) * P + p] / S; let vv = 0; for (let s = 0; s < S; s++) vv += (th[(i * S + s) * P + p] - mm) ** 2 / S; post += vv / NC; pp.push(1 - vv / pv); }
        con.push(1 - post / pv); per.push(pp.sort((a, b) => a - b)); }
      arrClose(cs.con.c, con, tag + ' contraction'); arrClose(cs.con.p10, per.map(v => quant(v, 0.1)), tag + ' contraction p10'); arrClose(cs.con.p90, per.map(v => quant(v, 0.9)), tag + ' contraction p90');
      const muP = CAL.map(i => { const r = new Array(P).fill(0); for (let s = 0; s < S; s++) for (let p = 0; p < P; p++) r[p] += th[(i * S + s) * P + p] / S; return r; });
      const tsR = CAL.map(i => [...Array(P).keys()].map(p => T(i, p))), Ce = cov(muP, 1).C, Cp = cov(tsR, 1).C, JP = jacobi(Cp, P), Wih = [];
      for (let i = 0; i < P; i++) { Wih.push([]); for (let j = 0; j < P; j++) { let s = 0; for (let k = 0; k < P; k++) s += JP.V[i][k] * Math.pow(Math.max(JP.w[k], 1e-300), -0.5) * JP.V[j][k]; Wih[i].push(s); } }
      const mul = (A, B) => A.map(r => B[0].map((x, j) => r.reduce((a, v, k) => a + v * B[k][j], 0))), Mx = mul(mul(Wih, Ce), Wih);
      arrClose(cs.eig, jacobi(Mx.map((r, i) => r.map((v, j) => 0.5 * (v + Mx[j][i]))), P).w.map(v => Math.max(0, v)).sort((a, b) => b - a), tag + ' information spectrum', 3e-4, 1e-7);
      const Tr = [], Pe = []; for (let t = 0; t < NT; t++) { const mm = [], CC = []; [RAW.R * t, RAW.R * t + 1].forEach(i => { const X2 = []; for (let s = 0; s < S; s++) X2.push([...Array(P).keys()].map(p => th[(i * S + s) * P + p])); const cc = cov(X2, 1); mm.push(cc.m); CC.push(cc.C); });
        const Cb = CC[0].map((r, i) => r.map((v, j) => 0.5 * (v + CC[1][i][j]))), dl = mm[0].map((v, i) => v - mm[1][i]), zz = cholSolve(chol(Cb.map(r => r.map(v => 2 * v)), P), dl, P);
        Tr.push(dl.reduce((a, v, i) => a + v * zz[i], 0)); Pe.push(P - 12 * Cb.reduce((a, r, i) => a + r[i], 0)); }
      arrClose(cs.rep.T, Tr, tag + ' replicate T (uncorrected)', 3e-4, 1e-6); arrClose(cs.rep.peff, Pe, tag + ' p_eff', 2e-4, 1e-6);
      out.hpd = hpd.map(g => g / S); out.ranks = ranks; out.S = S; out.f = fT.map(g => g / S); out.inside = inside; out.bias = bias; out.con = con; out.T = Tr; out.peff = Pe; out.nn = enc.nn; out.lp = L;
      REF[tag] = out; }); }); });
// ================================================================ (S) the steps' results with the parameters
sec('S');
function runWith(props, params) { const c = F.mk(props || {}); F.render(c); if (params) Object.keys(params).forEach(k => c._setParam(k, params[k])); c._runGo(); c._flush(); F.render(c); return c; }
const SETTINGS = [[{}, { split: 'test', draws: 100 }], [{}, { split: 'test', draws: 50, cov_level: 0.99, sbc_bins: 20, sbc_level: 0.95, lct_k: 30, lct_level: 0.9, rep_correct: false, con_thr: 0.2, info_thr: 0.1, var_frac: 0.8, tarp_level: 0.975 }]];
const SIG = {};
EXS.forEach(ex => SETTINGS.forEach(([pr, pa]) => { const c = runWith({ example: ex }, pa), Rs = c._results(), Pm = c._params(), tag = Pm.split + '/' + ex + '/' + Pm.draws, ref = REF[tag], N = NC;
  need(c._ex() === ex && Object.keys(Rs).length === 12, tag + ': every step ran');
  const cov = ecdfOn(ref.hpd); need(Rs.coverage.ens.every((v, i) => Math.abs(v - cov[i]) < 1e-12) && close(Rs.coverage.eps, dkw(N, Pm.cov_level)), tag + ': coverage curve and band at ' + Pm.cov_level);
  need(close(Rs.coverage.dev, Math.max(...cov.map((v, i) => Math.abs(v - GRID[i])))), tag + ': coverage largest gap');
  const B = Pm.sbc_bins, S = ref.S; ref.ranks.forEach((r, k) => { const u = r.map(x => (x + 0.5) / (S + 1)).sort((a, b) => a - b); let Dm = 0; u.forEach((x, i) => { Dm = Math.max(Dm, (i + 1) / N - x, x - i / N); });
    const h = new Array(B).fill(0); r.forEach(x => h[Math.floor(x * B / (S + 1))]++);
    need(close(Rs.sbc.per[k].D, Dm, 1e-12) && JSON.stringify(Rs.sbc.per[k].counts) === JSON.stringify(h), tag + ': SBC gap and histogram of ' + (k + 1)); });
  const pb = new Array(B).fill(0); for (let q = 0; q <= S; q++) pb[Math.floor(q * B / (S + 1))] += 1 / (S + 1);      // the probability of each bin under uniform ranks
  const sl = Pm.sbc_level; need(Rs.sbc.lo.length === B && Rs.sbc.hi.length === B && Rs.sbc.binProb.every((v, i) => close(v, pb[i], 1e-12)) && Rs.sbc.lo.every((v, i) => v === binomPpf((1 - sl) / 2, N, pb[i])) && Rs.sbc.hi.every((v, i) => v === binomPpf(1 - (1 - sl) / 2, N, pb[i])) && close(Rs.sbc.eps, dkw(N, sl)) && close(Rs.sbc.epsFam, Math.sqrt(Math.log(2 * P / (1 - Pm.sbc_family)) / (2 * N))), tag + ': SBC bands');
  const tp = ecdfOn(ref.f); need(Rs.tarp.random.ecp.every((v, i) => Math.abs(v - tp[i]) < 1e-12) && close(Rs.tarp.eps, dkw(N, Pm.tarp_level)), tag + ': TARP curve and band at ' + Pm.tarp_level);
  need(Rs.contraction.n === ref.con.filter(v => v >= Pm.con_thr - 1e-9).length, tag + ': informed parameters at ' + Pm.con_thr);
  const k = Pm.lct_k, qq = (1 - Pm.lct_level) / 2 / RAW.lct_grid.length; Rs.local.obs.forEach((o, j) => need(o.rhat.every((v, i) => Math.abs(v - ref.nn[j].slice(0, k).filter(n => ref.hpd[n] < RAW.lct_grid[i]).length / k) < 1e-12), tag + ': local estimate at observation ' + (o.obs + 1) + ' with k = ' + k));
  need(Rs.local.lo.every((v, i) => v === binomPpf(qq, k, RAW.lct_grid[i]) / k), tag + ': local band');
  need(Rs.local.obs.every(o => o.p > 0 && o.p <= 1 && Math.abs(o.p * 201 - Math.round(o.p * 201)) < 1e-9), tag + ': the null test\'s p-values, multiples of 1/201 (' + Rs.local.obs.map(o => o.p.toFixed(3)) + ')');
  need(JSON.stringify([].slice.call(Rs.heldout.theta)) === JSON.stringify([].concat(...CAL.map((i, k) => KD.truth.test.map(row => row[k])))) && Rs.heldout.N === NC && Rs.heldout.n === RAW.N && Rs.heldout.pairs === NT, tag + ': the held-out set: N networks, every row, the pairs, the true values');
  const Tc = ref.T.map(t => Pm.rep_correct ? t - P / S : t); need(Rs.replicate.T.every((t, i) => close(t, Tc[i], 3e-4, 1e-6)), tag + ': replicate T ' + (Pm.rep_correct ? 'with' : 'without') + ' the correction');
  const lr = Tc.map((t, i) => Math.log(Math.max(t, 1e-12) / ref.peff[i]) / Math.LN10).sort((a, b) => a - b); need(close(Rs.replicate.median, 0.5 * (lr[NT / 2 - 1] + lr[NT / 2]), 3e-4, 1e-4), tag + ': median log10(T / p_eff)');
  need(Rs.info.n === KD.cases[tag].eig.filter(v => v > Pm.info_thr).length, tag + ': informed directions at ' + Pm.info_thr);
  { let cum = 0, n = 0; const ev = KD.enc[Pm.split].ev; for (let i = 0; i < ev.length; i++) { cum += ev[i]; if (cum >= Pm.var_frac - 1e-12) { n = i + 1; break; } } need(Rs.spectrum.n === n, tag + ': directions to reach ' + Pm.var_frac + ' of the variance (' + n + ')'); }
  if (pa.split === 'test' && pa.draws === 100) SIG[ex] = { c: c, R: Rs, ref: ref }; }));
// ================================================================ (E) the failures' signatures (test split, 100 draws, default levels)
sec('E');
{ const C = SIG.calibrated, O = SIG.overconfident, B = SIG.biased;
  const st = (c, id) => c._status(id).kind;
  need(['coverage', 'sbcgrid', 'tarp', 'local', 'replicate', 'curves', 'spectrum'].every(id => st(C.c, id) === 'ok'), 'well calibrated: every check in order (' + ['coverage', 'sbcgrid', 'tarp', 'local', 'replicate', 'curves'].map(id => id + ' ' + st(C.c, id)) + ')');
  need(O.R.coverage.signed < 0 && O.R.coverage.dev > O.R.coverage.eps && st(O.c, 'coverage') === 'flag', 'overconfident: coverage below the diagonal, flagged');
  need(O.R.sbc.per.filter(q => q.shape === 'too narrow' && q.out).length >= 18, 'overconfident: S-shaped ECDFs, U-shaped ranks: ' + O.R.sbc.per.filter(q => q.shape === 'too narrow' && q.out).length + ' of 23');
  need(O.R.sbc.per.filter(q => { const h = q.counts; return h[0] + h[h.length - 1] > 2 * (h.slice(1, -1).reduce((a, v) => a + v, 0) / (h.length - 2)); }).length >= 18, 'overconfident: U-shaped rank histograms (both ends above twice an inner bin)');
  need(st(O.c, 'tarp') === 'flag' && st(O.c, 'replicate') === 'flag' && st(O.c, 'curves') === 'flag' && st(O.c, 'local') === 'flag' && O.R.local.obs.every(o => o.p < 0.05), 'overconfident: TARP, replicates, curves and the local check flagged, every local test below 0.05 (' + O.R.local.obs.map(o => o.p.toFixed(3) + (o.inside ? ' inside' : ' outside')) + ')');
  need(B.R.coverage.signed < 0 && st(B.c, 'coverage') === 'flag', 'biased: coverage below the diagonal');
  const BI = Object.keys(KD.bias).map(k => [+k - 1, KD.bias[k]]);
  BI.forEach(([k, s]) => need((s > 0 ? B.R.sbc.per[k].sim.mf < 0.4 : B.R.sbc.per[k].sim.mf > 0.6) && B.R.sbc.per[k].out && Math.sign(B.R.recovery.bias[k]) === Math.sign(s), 'biased ' + KD.model.parameters[k].name + ': skewed ranks (' + B.R.sbc.per[k].shape + '), recovery offset ' + B.R.recovery.bias[k].toFixed(2)));
  need([...Array(P).keys()].filter(k => !BI.some(x => x[0] === k)).every(k => B.R.sbc.per[k].sim.mf > 0.4 && B.R.sbc.per[k].sim.mf < 0.6), 'biased: the other parameters\' ranks centred');
  need(C.R.recovery.inside.every(v => Math.abs(v - 0.8) <= 0.1) && O.R.recovery.inside.every(v => v < 0.8), 'recovery: 80 % intervals hold about 80 % when calibrated, fewer when overconfident');
  need(B.c._L().popovers[0].blocks[1].rows(B.c._S('sbc')).length === P, 'the list of parameters in focus');
  B.c.kitSelect(['par:2'], 'set'); need(B.c._status('recovery').kind === 'flag' && /biased high/.test(B.c._infoParts('sbc')[0].paras.map(p => p.t || p.text || '').join(' ') + JSON.stringify(B.c._infoParts('sbc')[0])), 'biased: selecting g_GABA in the overview flags its recovery and names the shape'); }
// ================================================================ (L) the layout's own rules
sec('L');
{ const c = runWith({ layer: 'author' }), L = c._L(), v = c.renderVals();
  need(L.params.every(q => /^diagnostics\./.test(q.key)), 'GD7: every key under "diagnostics"');
  need(L.panels.map(p => p.id).join() === 'coverage,sbcgrid,sbc,tarp,recovery,contraction,logprob,local,curves,trials,spectrum,embedding,info,replicate', 'the NPE panels, then the encoder\'s');
  need(L.presets[0].id === 'overview' && L.presets.every(p => Object.keys(p.slots).length <= 6), 'presets: Overview first');
  need(c._pname(0) === KD.model.parameters[0].name && L.model === KD.model, 'GD11: names read from the model object in the data');
  { const PM = JSON.parse(fs.readFileSync(__dirname + '/../shared/kit/placeholder_model.json', 'utf8'));
    const OLD = [['g_AMPA', 'g_{AMPA}', 'nS', 0.1, 2.0], ['g_NMDA', 'g_{NMDA}', 'nS', 0.05, 1.0], ['g_GABA', 'g_{GABA}', 'nS', 0.1, 3.0], ['tau_AMPA', 'tau_{AMPA}', 'ms', 1.0, 5.0],
      ['tau_NMDA', 'tau_{NMDA}', 'ms', 50.0, 150.0], ['tau_GABA', 'tau_{GABA}', 'ms', 3.0, 15.0], ['tau_m', 'tau_{m}', 'ms', 5.0, 40.0], ['V_th', 'V_{th}', 'mV', -60.0, -40.0],
      ['V_reset', 'V_{reset}', 'mV', -75.0, -55.0], ['E_L', 'E_{L}', 'mV', -80.0, -60.0], ['t_ref', 't_{ref}', 'ms', 1.0, 5.0], ['I_ext', 'I_{ext}', 'pA', 0.0, 200.0],
      ['sigma_noise', 'sigma_{noise}', 'mV', 0.5, 5.0], ['rate_bg', 'nu_{bg}', 'Hz', 0.5, 10.0], ['w_ee', 'w_{ee}', 'nS', 0.0, 1.5], ['w_ei', 'w_{ei}', 'nS', 0.0, 1.5],
      ['w_ie', 'w_{ie}', 'nS', 0.0, 3.0], ['p_conn', 'p_{conn}', '', 0.02, 0.3], ['U_stp', 'U_{stp}', '', 0.05, 0.6], ['tau_rec', 'tau_{rec}', 'ms', 100.0, 1000.0],
      ['tau_fac', 'tau_{fac}', 'ms', 10.0, 500.0], ['g_AHP', 'g_{AHP}', 'nS', 0.0, 1.0], ['tau_AHP', 'tau_{AHP}', 'ms', 50.0, 500.0]];
    const MP = KD.model.parameters, same = (a, q) => q.id === a[0] && q.name === a[0] && q.symbol === a[1] && q.unit === a[2] && q.range[0] === a[3] && q.range[1] === a[4];
    need(MP.length === OLD.length && OLD.every((a, i) => same(a, MP[i])), 'U4 / D-241: the model is the kit\'s placeholder model and its names, symbols, units and ranges are this layout\'s former table, unchanged');
    need(JSON.stringify(PM.parameters.map(q => [q.id, q.name, q.symbol, q.unit, q.range])) === JSON.stringify(MP.map(q => [q.id, q.name, q.symbol, q.unit, q.range])) && KD.model.name === PM.name && KD.model.placeholder === true, 'U4: the data carry exactly shared/kit/placeholder_model.json');
    need(!/_PN\b|'g_AMPA'/.test(fs.readFileSync(__dirname + '/diag_data.py', 'utf8')), 'U4: no names table in the layout\'s data script'); }
  need(L.steps.map(s => s.group).join() === 'data,npe,npe,npe,npe,npe,npe,npe,encoder,encoder,encoder,encoder' && L.stepGroups.map(g => g.name).join() === 'Data,NPE,Encoder', 'the step groups Data, NPE and Encoder');
  need(L.steps.map(s => s.name).join() === 'Held-out simulations,Expected coverage,SBC,TARP coverage,Parameter recovery,Contraction per parameter,Local calibration,Held-out log-probability,Effective rank,Embedding of held-out simulations,Information spectrum,Replicate consistency', 'GD6: the run\'s checklist');
  // U1: a short name for every step, a noun phrase of at most about 18 characters, no two alike
  need(L.steps.every(s => s.short && s.short.length <= 18 && !/^(the|a|an) /i.test(s.short)) && new Set(L.steps.map(s => s.short)).size === L.steps.length, 'U1: every step has a short name (' + L.steps.map(s => s.short).join(', ') + ')');
  // U7: a panel and the step that fills it share the name (the two SBC panels carry the step's name first); no article
  L.panels.filter(p => p.step).forEach(p => { const st = L.steps.filter(s => s.id === p.step)[0]; need(p.title === st.name || p.title.indexOf(st.name + ', ') === 0, 'U7: panel ' + p.id + ' and its step share the name (' + p.title + ' / ' + st.name + ')'); });
  need(L.panels.concat(L.steps).every(p => !/^(the|a|an) /i.test(p.title || p.name)), 'U7: no step or panel name starts with an article');
  // U7: option labels in sentence case; levels as percentages
  const labels = [].concat(...L.params.filter(q => q.options).map(q => q.options.map(o => o.label)), L.example.options.map(o => o.label), ...L.panels.map(p => [].concat(...(p.more || []).map(m => m.options.map(o => o.label)))));
  need(labels.every(t => !/^[a-z]/.test(t)), 'U7: option labels in sentence case (' + labels.filter(t => /^[a-z]/.test(t)).join(', ') + ')');
  need(L.params.filter(q => /level|var_frac/.test(q.id)).every(q => q.range[1] < 1 && q.display && q.display.factor === 100 && q.display.unit === '%' && q.options.every(o => o.v < 1 && / %$/.test(o.label))), 'levels: a fraction in the file, shown as a percentage (display)');
  { const cl = runWith({}), row = cl._parRows(['cov_level'])[0], cfg = cl._config().filter(r => r.id === 'cov_level')[0];
    need(cfg.text === '0.95' && /95/.test(row.valText) && /%/.test(row.valText) && !/0\.95/.test(row.valText), 'levels: 0.95 in the configuration, "' + row.valText + '" on screen'); }
  // U8: every numeric parameter int or float, with its range and its suggested options; no numeric choice
  need(L.params.every(q => q.kind !== 'choice' || q.options.every(o => typeof o.v !== 'number')), 'U8: no numeric parameter declared as a choice');
  need(L.params.filter(q => q.kind === 'int' || q.kind === 'float').every(q => q.range && (q.options || []).length >= 2 && q.options.every(o => o.v >= q.range[0] && o.v <= q.range[1])), 'U8: every numeric parameter has a range and its suggested options inside it');
  // U7: no ASCII subscript or power on an axis, in a legend or in a status line (they are plain text there)
  { const cr = runWith({ layer: 'author' }), txt = [], axs = []; cr._L().panels.forEach(p => { try { (p.legend ? p.legend(cr._S(p.id)) : []).forEach(g => txt.push(g.name)); } catch (e) { } try { txt.push(cr._status(p.id).reason || ''); } catch (e) { } });
    cr._L().panels.filter(p => p.draw && (!p.step || p.step in cr._results())).forEach(p => { const cv = F.canvas(640, 360), ctx = cv.getContext(); p.draw(ctx, { x: 0, y: 0, w: 640, h: 360 }, cr._S(p.id), cr._lib().D); ctx.kitAxes.forEach(ax => { if (ax.x) axs.push(ax.x.name + ', ' + ax.x.unit); if (ax.y) axs.push(ax.y.name + ', ' + ax.y.unit); }); });
    need(txt.length > 20 && axs.length > 20, 'U7: the axis titles and legends read (' + txt.length + ')');
    // the model's own names (placeholders, D-241) and the pipeline's function names are identifiers, not notation
    // ASCII notation (p_eff, log10, theta) and Unicode look-alikes (subscript digits) are refused everywhere; the kit's
    // markup _{} ^{} is allowed on axis titles (the kit renders it there) and refused in legends and status lines (plain text)
    const ASCII = /\b[a-zA-Z]_[a-z]{1,4}\b|log10|theta|lambda|[\u2080-\u209c\u00b9\u00b2\u00b3\u2070-\u207f]/, MARK = /_\{|\^\{/, strip = t => KD.model.parameters.reduce((u, q) => u.split(q.name).join('NAME'), String(t));
    need(axs.every(t => !ASCII.test(strip(t))) && axs.some(t => MARK.test(t)), 'U7: axis titles with the kit\'s markup for subscripts, no ASCII or look-alike (' + axs.filter(t => ASCII.test(strip(t))).slice(0, 3).join(' | ') + ')');
    need(txt.every(t => !ASCII.test(strip(t))), 'U7: legends and status lines without ASCII notation or look-alikes (' + txt.filter(t => ASCII.test(strip(t))).slice(0, 3).join(' | ') + ')');
    need(txt.some(t => /p_\{eff\}/.test(t)), 'U7: a legend carries the kit\'s markup (p_{eff})'); }
  // U13: every parameter explains itself, plain and formal
  need(L.params.every(q => q.explain && typeof q.explain.plain === 'string' && q.explain.plain.length > 40 && [].concat(q.explain.formal || []).length >= 1), 'U13: every parameter has explain {plain, formal}');
  need(!/data\['card'\]|CARD = /.test(fs.readFileSync(__dirname + '/diag_data.py', 'utf8')) && L.railPages[0].rows(c._S()).some(r => r.k === 'sha256' && r.v === JSON.parse(fs.readFileSync(__dirname + '/../shared/kit/illustrative_project.json', 'utf8')).model.card.sha256), 'U4: the Model page reads the card from kit.project.model.card');
  // U5, U6, U12, U4: the rail page by its kind, no top-bar item or link of the layout's own, the focus icon, the card from the project
  need(L.railPages.length === 1 && L.railPages[0].kind === 'model' && !L.railPages[0].icon && !L.railPages[0].title, 'U5: the Model page named by its kind');
  need(!(L.topbar.items || []).length && !L.topbar.links, 'U6: no top-bar item or link of the layout\'s own');
  need(L.panels.every(p => (p.tools || []).every(t => t.icon === 'focus')) && L.panels.some(p => (p.tools || []).length), 'U12: "Parameter in focus" takes the icon focus');
  { const mr = L.railPages[0].rows(c._S()), proj = JSON.parse(fs.readFileSync(__dirname + '/../shared/kit/illustrative_project.json', 'utf8'));
    need(mr.some(r => r.k === 'File' && r.v === proj.model.file) && mr.some(r => r.k === 'Name' && r.v === proj.model.name) && mr.some(r => r.k === 'Name' && r.v === proj.project.name), 'U4: the Model page\'s model file and project from the illustrative project'); }
  // the level convention: ONE switch, and every level converted through it
  { const src = fs.readFileSync(__dirname + '/diag_layout.js', 'utf8'); need((src.match(/var LEVEL_PCT = /g) || []).length === 1 && !/P\.(cov_level|sbc_level|sbc_family|tarp_level|lct_level|var_frac) \/ 100/.test(src), 'levels: one switch (LEVEL_PCT), every use through frac()'); }
  need(!/log10\(|p_eff'|r_eff '|'log q\(theta/.test(fs.readFileSync(__dirname + '/diag_layout.js', 'utf8')), 'U7: no ASCII subscript in an axis title or a label drawn by the layout');
  // D-243.4: literature with its DOI where it has one; a panel whose sources are not literature has no Sources part
  { const lit = [].concat(...L.panels.map(p => (p.info.sources || []).filter(q => /^(kb|full|abstract|preprint)$/.test(q.tag))));
    need(lit.filter(q => /Deistler|Schmitt|Modr/.test(q.text)).every(q => /^10\./.test(q.doi || '')), 'D-243.4: the DOI of every literature reference that has one here');
    const ip = c._infoParts('curves'); need(!ip.some(p => p.head === 'Sources'), 'D-243.4: "Training and validation" (pipeline documents only) shows no Sources part');
    const ic = c._infoParts('coverage').filter(p => p.head === 'Sources')[0]; need(ic && ic.srcs.length === 2 && ic.srcs[0].href === 'https://doi.org/10.48550/arXiv.2508.12939', 'D-243.4: the coverage panel lists its two references, the guide\'s DOI as a link'); }
  // U9: a curve outside its band is drawn in the flag colour (the item itself), no glyph
  { const legend = L.panels.filter(p => p.id === 'sbcgrid')[0].legend(c._S('sbcgrid')); need(legend.some(g => g.name === 'outside the band' && g.color === c._S('sbcgrid').C.flag && g.form === 'line'), 'U9: the flagged curve is the curve in the flag colour'); }
  // U13: the first preset is "Overview"
  need(L.presets[0].title === 'Overview', 'U13: the first preset is Overview');
  // the tours: every action and predicate they name exists in the layout
  { const T = JSON.parse(fs.readFileSync(__dirname + '/diagnostics.tours.json', 'utf8')), st = [].concat(...T.tours.map(t => t.steps));
    need(st.every(x => (!x.expect || typeof L.tourOk[x.expect] === 'function') && (!x.action || typeof L.tourDo[x.action] === 'function')), 'tours: every expect and action exists (' + st.filter(x => (x.expect && typeof L.tourOk[x.expect] !== 'function') || (x.action && typeof L.tourDo[x.action] !== 'function')).map(x => x.expect || x.action).join(', ') + ')');
    const cr = runWith({}); need(L.tourOk.ranNpe(cr._S()) === true && L.tourOk.ranEnc(cr._S()) === true, 'tours: "ran" holds after a run'); cr.setState({ ex: 'overconfident' }); F.render(cr); need(L.tourOk.ranNpe(cr._S()) === false && L.tourOk.over(cr._S()) === true, 'tours: after a change of example "ran" waits for a new run'); }
  // the embedding is a step's panel again (no logged copy before the run); before the run it is not drawn, in every dimension
  { const ce = F.mk({ layer: 'expert' }); F.render(ce); ce._applyPreset('encoder'); F.render(ce); need(L.panels.filter(p => p.id === 'embedding')[0].step === 'embedding' && !L.panels.filter(p => p.id === 'embedding')[0].feeds && ce._status('embedding').kind === 'notrun', 'the embedding waits for its step (status ' + ce._status('embedding').kind + ')'); }
  need(!/not verified/.test(JSON.stringify(c._infoParts('tarp')) + c._status('tarp').reason) && c._L().panels.filter(p => p.id === 'tarp')[0].info.code === 'hpc/npe_diagnostics.py tarp', 'TARP: the function that computes it is named, no doubt about its record left');
  need(/necessary condition only/.test(JSON.stringify(c._infoParts('coverage'))), 'the caution "necessary condition only" in the coverage panel\'s information');
  const mp = F.mk({ layer: 'author' }); mp.setState({ page: 'model' }); const R = F.render(mp, 'model page'); need(R.rendered.has('page-model'), 'the Model page');
  const rows = L.railPages[0].rows(mp._S()); need(rows.some(r => r.v === 'TODO') && L.railPages[0].rows(c._S()).some(r => r.k === 'Network 5' && /^mean held-out log q/.test(r.v)) && !rows.some(r => /gate/.test(r.v)) && rows.some(r => /Verified against the evaluation/.test(r.v)) && rows.some(r => r.k === 'Fields filled' && /^10 of 13/.test(r.v)), 'D-239: the card (10 of 13, TODO shown), the networks, the checks');
  const gp = F.mk({ layer: 'standard' }); need(!L.railPages[0].rows(gp._S()).some(r => /^Network/.test(r.k)), 'the table by network from Expert');
  need(/model file/.test(c._status('curves').avail) && /model file/.test(c._status('trials').avail), 'the training curves and the search are read from the model file');
  const src = ['diag_layout.js', 'diag_data.py', 'gen_diag.py', 'diag_check.js', 'make_tours.py', 'diagnostics.tours.json', 'diagnostics.md', 'README.md'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
  need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
  need(fs.statSync(FRAME).size < 3.2e6, 'the built file under 3.2 MB (' + (fs.statSync(FRAME).size / 1e6).toFixed(2) + ' MB)'); }
// ================================================================ (B) what makes the layout follow the engine (block 100, commit B)
sec('B');
{ const text = c => JSON.stringify(c._L().panels.map(p => [p.info.what, p.info.read, p.info.estimator, p.info.keys, p.info.code, c._infoParts(p.id), c._status(p.id)])) + JSON.stringify(c._L().params.map(q => q.explain));
  const c = runWith({ layer: 'author' }), L = c._L(), all = text(c);
  ['two replicates each', 'first of its two', '1/B', '\u2264 \u03b1', '<= alpha', 'patience', 'against its order', 'very last ones', 'lowest held-out loss,', 'null test is not run', 'run records'].forEach(w => need(all.indexOf(w) < 0, 'the text no longer says "' + w + '"'));
  ['1[h_{n} < \u03b1]', '1[h_{n} < alpha]', 'Bin(N, p_{b})', 'does not say in which order', 'every held-out window whose parameters lie inside'].forEach(w => need(all.indexOf(w) >= 0, 'the text says "' + w + '"'));
  need((all.match(/own mark/g) || []).length >= 4, 'the page\'s own marks are called its own');
  // the first step: never chosen by Run, done when it is filled; the eleven wait for it
  const e = mk0({ layer: 'standard' }); let R = F.render(e, 'no held-out set'); const why = L.steps[0].unavailable();
  need(e._runList().length === 0 && e._stepperSteps().every(s => s.state === 'blocked' && s.off) && e._stepperSteps().length === 12 && L.steps.slice(1).every(s => s.needs[0] === 'heldout'), 'without a held-out set nothing can run, and every step says why');
  need(e._status('coverage').kind === 'needs' && e._status('coverage').reason.indexOf(why) > 0, 'a panel waits for it: ' + e._status('coverage').reason);
  const card = q => q._L().cards[0].rows(Object.assign({}, q._S(), { phase: 'settings' })); need(card(e).filter(q => q.buttons).map(q => q.buttons[0].label + (q.buttons[0].dis ? ' off' : '')).join() === 'Load the evaluation,Compute from simulations' && card(e)[0].text === 'nothing yet', 'the card: two buttons, nothing yet');
  // an action under way on the step no run can start: the stepper shows it, Run is off, Cancel is there; then its record frees the others
  let stopped = 0; e.kitPatch({ running: { step: 'heldout', subject: '_', frac: 0.5, note: 'sampling the model', elapsed: 3, cancel: () => { stopped++; } } }); R = F.render(e, 'the action runs');
  const s = e._stepperSteps(), v = e.renderVals(); need(s.length === 1 && s[0].id === 'heldout' && s[0].state === 'running' && !s[0].off && v.cancelOn && v.runDis !== false, 'the action shows as the running step, with Cancel (' + JSON.stringify(s.map(q => [q.id, q.state])) + ')');
  need(e._status('coverage').kind === 'needs', 'a panel still says what it waits for while the action runs');
  v.runCancel(); need(stopped === 1 && !e._running(), 'Cancel calls the action\'s cancel');
  e._L().opened(); F.render(e, 'filled'); need(e._done('heldout') && e._runList().length === 11 && e._runList().indexOf('heldout') < 0 && card(e)[1].text === '400, two windows each', 'filled: done, never in Run\'s list, the eleven are free');
  e._runGo(); e._flush(); need(Object.keys(e._results()).length === 12 && e._stepperVals().stMiniText === '12 of 12', 'all run'); e._L().opened(); need(e._runList().length === 11, 'a new held-out set makes every check stale');
  // one window of each network: the replicate check cannot run, and says so
  const o = runWith({ layer: 'author' }), H1 = Object.assign({}, o._results().heldout, { pairs: 0, refused: { replicate: { name: 'No replicate pairs', line: 'one row per simulated network', what: 'w' }, info: { name: 'Too few held-out networks', line: '8 simulated networks for 23 parameters', what: 'w' } } }); o.kitPatch({ results: { _: { heldout: H1, replicate: null } }, ran: { _: { heldout: { params: {} } } } }); need(o._runList().length === 9 && o._runList().indexOf('replicate') < 0 && o._runList().indexOf('info') < 0 && o._status('replicate').kind === 'needs' && /No replicate pairs: one row per simulated network\. w/.test(o._status('replicate').reason), 'what the held-out set can never serve is left out, with the engine\'s reason (' + o._runList() + ')');
  o._runGo(); o._flush(); need('embedding' in o._results() && !('replicate' in o._results()) && o._runList().length === 0, 'the run goes on without them');
  // TARP names no direction (D-323): the gap, its level, and the paper's two patterns
  ['overconfident', 'biased'].forEach(ex => { const q = runWith({ example: ex, layer: 'author' }), T = q._results().tarp, gap = T.random.ecp.map((v, i) => Math.abs(v - GRID[i])), at = GRID[gap.findIndex(v => v > Math.max(...gap) - 1e-9)], I = q._infoParts('tarp').map(p => p.paras.map(x => x.segs.map(s => s.t).join('')).join(' ')), r = I[0]; need(!T.random.inside && Math.abs(Math.max(...gap) - T.random.dev) < 1e-12 && r.indexOf(T.random.dev.toFixed(2)) > 0 && r.indexOf('at credibility level ' + at.toFixed(2)) > 0 && !/narrow|broad|shift/.test(r + q._status('tarp').reason), 'TARP, ' + ex + ': the gap and its level, no direction (' + r + ')'); need(/narrow compared with their distance to the reference points: above the diagonal at low credibility levels and below it at high ones means too narrow/.test(I[2]) && /section 4\.1 and Figure 2/.test(I[2]) && /With many parameters and wider posteriors the crossing moves toward level 0: too-narrow posteriors then give a curve almost wholly below the diagonal, too-broad ones almost wholly above/.test(I[2]) && /A one-sided curve therefore does not name the failure by itself/.test(I[2]), 'TARP: the paper\'s patterns with their condition, the many-parameters case, a one-sided curve names no failure (D-326)'); });
  // the split the engine refuses
  const q = runWith({}); q._setParam('split', 'calibration'); const pr = q._problems().filter(x => x.severity === 'refuse'); need(pr.length === 1 && pr[0].cause === 'split' && JSON.stringify(pr[0].fixes[0].patch) === '{"split":"test"}' && q.renderVals().runDis !== false, 'the calibration split is refused with its reason and its fix');
  // the fixes on the engine's own problems
  const P = c._L().problems(c._S(), [{ id: 'A wide neighbourhood:diagnostics.local.n_neighbors', values: { k: 50, N: 97, share: 4 } }, { id: 'Draws per observation:diagnostics.draws.per_observation', values: { draws: 100, M: 5, n_post: 87 } }, { id: 'No held-out arrays:', name: 'x' }]);
  need(P.length === 2 && P[0].fixes[0].patch.lct_k === 24 && P[1].fixes[0].patch.draws === 85, 'the fixes from the numbers the engine\'s lines name'); }
// ================================================================ (C) the drawings apart from the illustrative data
sec('C');
{ const CUT = /^[ \t]*\/\/ @illustrative\b[\s\S]*?^[ \t]*\/\/ @end\b[^\n]*\n/gm, src = fs.readFileSync(__dirname + '/diag_layout.js', 'utf8'), left = src.replace(CUT, '');
  const code = F.code.replace(CUT, '').replace(/^var KIT_DATA = .*;$/m, 'var KIT_DATA = PAGE_DATA;'), DCL = Object.getPrototypeOf(F.Component), own = F.Component;
  need(src.match(CUT).length === 4 && !/@illustrative|\/\/ @end/.test(left) && src.match(CUT).every(q => F.code.indexOf(q) > 0), 'C2: the marked blocks, whole, and the frame built with them');
  const words = left.replace(/^\s*\/\/.*$/gm, '').match(/\bmedian\(|\.compute\b|\bcompute\s*[:=]|\b(dkw|binomPpf|ecdfOn|maxDev|meanDev|caseOf|sbcOf|shapeOf|SIM|byExample|D\.(cases|enc|lp|curves|trials|truth|k0|N|P|M|E|R|epochs|patience|bias|model))\b/g) || [];
  need(words.length === 0, 'C2: no generator and no name of the frame\'s data outside the marked blocks (' + words.join(', ') + ')');
  function page(data, props) { F.Component = new Function('DCLogic', 'PAGE_DATA', code + '\nreturn Component;')(DCL, data); try { return mk0(props); } finally { F.Component = own; } }
  // everything a panel shows: the canvas calls, the hit regions, the view's points, the legend, the status, the information
  function shown(c, pid) { const p = c._P(pid), S = c._S(pid), log = [], t = { kitAxes: [] }, err = (c._cbErr || []).length;
    if (c._none(pid)) { const st0 = c._status(pid), o0 = { log: [], hits: null, spec: null, legend: c._legendOf(pid), status: [st0.kind, st0.reason], info: c._infoParts(pid), err: (c._cbErr || []).slice(err), axes: 0 }; o0.text = JSON.stringify([0, 0, [], o0.status, o0.info]); return o0; }
    const ctx = new Proxy(t, { get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return s => ({ width: 6 * String(s).length }); return function () { log.push([k].concat([].slice.call(arguments))); }; }, set(o, k, v) { o[k] = v; log.push([k, v]); return true; } });
    const hits = p.draw ? c._cb(p.draw, [ctx, { x: 0, y: 0, w: 640, h: 360 }, S, c._lib().D], [], pid + '.draw') : null, st = c._status(pid), spec = p.view ? c._viewSpec(pid) : null;
    const out = { log: log, hits: hits, spec: spec && { comps: spec.comps, held: spec.held, pts: spec.pts, groups: spec.groups }, legend: c._legendOf(pid), status: [st.kind, st.reason], info: c._infoParts(pid) };
    out.err = (c._cbErr || []).slice(err); out.text = JSON.stringify([log.filter(q => q[0] === 'fillText').map(q => q[1]), hits || 0, out.legend.map(q => q.name), out.status, out.info]); out.axes = t.kitAxes.length; return out; }
  const pageData = ex => ({ model: KD.model, embeddingDim: KD.embeddingDim, simulations: KD.simulations, training: KD.training.byExample[ex], search: KD.search, card: KD.card });
  function give(c, R, W) { const w = {}; Object.keys(R).forEach(k => { w[k] = Object.assign({}, W[k], { ex: null }); }); c.setState({ results: { _: R }, ranWith: { _: w } }); c._resLatest = null; c._ranLatest = null; return c; }
  const clean = v => { const o = Object.assign({}, v); delete o.sim; return o; };
  EXS.forEach(ex => ['standard', 'author'].forEach(layer => { const a = F.mk({ example: ex, layer: layer }); F.render(a); a._runGo(); a._flush(); a.kitSelect(['par:2'], 'set');
    const R = {}; Object.keys(a._results()).forEach(k => { R[k] = clean(a._results()[k]); });
    const b = page(pageData(ex), { layer: layer }); give(b, R, a._ranWith()); b.kitSelect(['par:2'], 'set');
    need(b._L().steps.every(s => !s.compute) && !b._L().example && !b._L().tourDo.exOver, 'C2: the cut layout has no computation, no example');
    ['class', 'param'].forEach(by => { [a, b].forEach(c => c.setState({ more: { embedding: { by: by } } }));
      a._L().panels.forEach(p => { const x = shown(a, p.id), y = shown(b, p.id), k = ['log', 'hits', 'spec', 'legend', 'status', 'info'].filter(q => JSON.stringify(x[q]) !== JSON.stringify(y[q])); need(!k.length && !x.err.length && !y.err.length && (x.log.length > 20 || (x.spec && x.spec.pts.length === NC)), 'C1: ' + p.id + ', ' + ex + ', ' + layer + ', by ' + by + ': the same picture and words from the values alone (' + k.concat(x.err, y.err).join('; ') + ')'); }); });
    need(JSON.stringify(a._L().railPages[0].rows(a._S())) === JSON.stringify(b._L().railPages[0].rows(b._S())) && JSON.stringify(a._L().cards[0].rows(a._S())) === JSON.stringify(b._L().cards[0].rows(b._S())) && JSON.stringify(a._L().popovers[0].blocks[1].rows(a._S())) === JSON.stringify(b._L().popovers[0].blocks[1].rows(b._S())), 'C1: the Model page and the list of parameters from the values alone, ' + ex + ', ' + layer); }));
  // nothing given: no held-out set; then a run that returned no value (the kit stores `true`)
  const EMPTY = /Nothing to draw: missing or not defined: |This model file does not hold /;
  [{}, { model: KD.model }].forEach(data => [false, true].forEach(ran => { const c = page(data, { layer: 'author' }); F.render(c, 'no data'); if (ran) c.kitPatch({ results: { _: Object.fromEntries(c._L().steps.map(s => [s.id, true])) }, ran: { _: Object.fromEntries(c._L().steps.map(s => [s.id, { params: {} }])) } }); F.render(c, 'no data, results without a value');
    c._L().panels.forEach(p => { const s = shown(c, p.id), out = F.canvas(640, 360), cx = out.getContext(), told = []; cx.fillText = q => told.push(q); c._paint(cx, p.id, { w: 640, h: 360 }, c._S(p.id));
      need(!s.err.length && !s.legend.length && !s.spec && (ran || !p.step ? s.status[0] === 'notrun' && EMPTY.test(s.status[1]) : s.status[0] === 'needs') && told.join(' ') === s.status[1] && !cx.kitAxes.length, 'C2: ' + p.id + (ran ? ' with a result without a value' : ' before anything') + ': empty, the reason in the picture and in the status (' + s.status.join(': ') + ' | ' + told.join(' ') + ' ' + s.err + ')'); });
    need(!(c._cbErr || []).length && c._L().railPages[0].rows(c._S()).length === 1 && c._problems().length === 0, 'C2: no data: nothing throws, the Model page says that no description is loaded (' + (c._cbErr || []).join('; ') + ')'); }));
  // each value taken away in turn (null, and NaN in place of every number of a list): the panel is as it was, or it says so
  ['calibrated', 'overconfident', 'biased'].forEach(ex => { const a = F.mk({ layer: 'author', example: ex }); F.render(a); a._runGo(); a._flush(); const R0 = {}; Object.keys(a._results()).forEach(k => { R0[k] = clean(a._results()[k]); });
    const nan = v => typeof v === 'number' ? NaN : v && v.shape ? Object.assign(new Float64Array(v.length).fill(NaN), { shape: v.shape }) : Array.isArray(v) ? v.map(nan) : v && typeof v === 'object' ? Object.keys(v).reduce((o, k) => { o[k] = nan(v[k]); return o; }, {}) : v;
    const at = (o, path, fn) => { const c = Object.assign({}, o); if (path.length === 1) c[path[0]] = fn(o[path[0]]); else c[path[0]] = at(o[path[0]], path.slice(1), fn); return c; };
    let n = 0; const base = {}; const mkB = R => { const b = page(pageData(ex), { layer: 'author' }); give(b, R, a._ranWith()); b.setState({ more: { embedding: { by: 'param' } } }); return b; }, b0 = mkB(R0); b0._L().panels.forEach(p => { base[p.id] = shown(b0, p.id).text; });
    Object.keys(R0).forEach(id => { const paths = []; Object.keys(R0[id]).forEach(k => { paths.push([k]); const v = R0[id][k]; if (v && typeof v === 'object' && !Array.isArray(v) && !v.shape) Object.keys(v).forEach(q => paths.push([k, q])); });
      if (id === 'sbc') Object.keys(R0.sbc.per[KD.k0]).forEach(q => paths.push(['per', q]));
      paths.forEach(path => [() => null, nan].forEach((fn, j) => { const R = Object.assign({}, R0); R[id] = path[0] === 'per' && path[1] ? Object.assign({}, R0.sbc, { per: R0.sbc.per.map((q, k) => k === KD.k0 ? at(q, [path[1]], fn) : q) }) : at(R0[id], path, fn); const b = mkB(R);
        b._L().panels.filter(p => p.step).forEach(p => { n++; const s = shown(b, p.id), same = s.text === base[p.id], said = EMPTY.test(s.status[1]) || /not defined/.test(s.text), bad = /\b(null|undefined|NaN|Infinity)\b/.test(s.text.replace(/null replicates/g, ''));
          need(!s.err.length && (same || said || path[0] === 'from') && (same || !bad), 'C2: ' + p.id + ' with ' + id + '.' + path.join('.') + (j ? ' NaN' : ' null') + ': as it was, or it says what is missing (' + (s.err[0] || '') + (bad ? ' a bare null or NaN in a text' : '') + ')'); }); })); });
    need(n > 2000, '(C) values taken away, panels looked at, ' + ex + ': ' + n); }); }
// ================================================================ (V) the two views (SPEC, wave V, block V2)
sec('V');
const D7 = /\b[Ss]tale\b|\bHPC\b|\bRun card\b|\bRun panel\b/;
{ const said = ['diag_layout.js', 'diagnostics.tours.json', 'diagnostics.md', 'make_tours.py'].map(f => [f, fs.readFileSync(__dirname + '/' + f, 'utf8').split('\n').filter(l => D7.test(l))]).filter(q => q[1].length); need(!said.length, 'D7: no old word: ' + JSON.stringify(said).slice(0, 300)); }
{ const texts = [], L = F.mk({})._L(); (function walk(v) { if (typeof v === 'string') texts.push(v); else if (v && typeof v === 'object') Object.keys(v).forEach(k => walk(v[k])); })([L.panels.map(p => [p.info.what, p.info.read]), L.params.map(q => q.explain), JSON.parse(fs.readFileSync(__dirname + '/diagnostics.tours.json', 'utf8')).tours]);
  const named = texts.filter(t => /\b(red|black|white|gr[ea]y|blue|orange|green|pink|violet|purple)\b/i.test(t)); need(texts.length > 60 && !named.length, 'V2: no text names a colour: the palettes differ: ' + named.map(t => t.slice(0, 80))); }
async function two() { const pause = ms => new Promise(z => setTimeout(z, ms)), end = async c => { for (let k = 0; k < 400 && c._running(); k++) { c._flush(); await pause(10); } };
  F.mk = mk0; const X = F.mk({ phase: null, layer: 'guided' }); let R = F.render(X, 'V2: opened'); const LY = X._L(), V = LY.views.stages, G = () => X.renderVals().setStages, dim = i => / dim/.test(G()[i].laneCls), main = () => [].concat(...G().map(g => / main/.test(g.mainCls) ? [g.mainTour] : [])).join();
  need(V.map(g => [g.id, g.name, g.steps.join(), g.check, g.next].join(':')).join('|') === 'data:Held-out set:heldout::npe|npe:NPE:coverage,sbc,tarp,recovery,contraction,local,logprob:calibration:enc|enc:Encoder:spectrum,embedding,info,replicate:encoder:', 'V2: the three stages, their steps, the presets they lead to');
  V.slice(1).forEach(g => { const pr = LY.presets.find(p => p.id === g.check); need(pr && !pr.min && Object.values(pr.slots).every(id => !LY.panels.find(p => p.id === id).min), 'V2: the preset ' + g.check + ' and its panels are there in every layer'); need(Object.values(pr.slots).every(id => g.steps.indexOf(LY.panels.find(p => p.id === id).step) >= 0), 'V2: ' + g.check + ' shows results of ' + g.id + ' only'); need(!g.guide || g.guide.split(/\s+/).length <= 10, 'V2: the guide of ' + g.id + ' is ten words at most'); });
  need(LY.params.map(q => q.id + '=' + q.key.replace('diagnostics.', '') + '=' + q.default).join('|') === 'split=heldout.set=test|draws=draws.per_observation=100|cov_level=coverage.band_level=0.95|sbc_bins=sbc.bins=10|sbc_level=sbc.band_level=0.99|sbc_family=sbc.family_level=0.95|tarp_level=tarp.band_level=0.95|con_thr=contraction.threshold=0.05|lct_k=local.n_neighbors=50|lct_level=local.band_level=0.95|var_frac=embedding.variance_fraction=0.9|info_thr=information.threshold=0.05|rep_correct=replicate.correct_mc=true', 'V2: the thirteen parameters, their keys and defaults as they were');
  need(new Set(LY.steps.map(s => s.icon)).size === 12 && LY.steps.every(s => /^M[\d.]/.test(s.icon || '') && /^[^.]+\.$/.test(s.about || '')), 'V2: every step has an icon of its own and one sentence');
  need(LY.params.every(q => q.short && q.short.length <= 18) && new Set(LY.params.map(q => q.short)).size === 13, 'V2: every parameter has a short name of its own');
  { const own = X._rowsOf().own, P0 = X._params(); LY.steps.slice(1).forEach(s => { const b0 = s.brief(P0); need([].concat(...b0.map(b => b.ids)).sort().join() === own[s.id].filter(q => ['split', 'sbc_family'].indexOf(q) < 0).sort().join() && b0.every(b => b.t.split(' ').length <= 3), 'V2: the line of ' + s.id + ' has each setting of its row (the split and the family level count as "+1" when they are changed: the lane is narrow): ' + b0.map(b => b.t)); b0.forEach((b, i) => b.ids.forEach(id => { const q = X._par(id), v = q.kind === 'bool' ? !P0[id] : q.options.find(o => o.v !== P0[id]).v; need(s.brief(Object.assign({}, P0, { [id]: v }))[i].t !== b.t, 'V2: the line of ' + s.id + ' follows ' + id); })); }); }
  { const tools = [].concat(...LY.panels.map(p => p.tools || []), ...LY.popovers.map(p => [].concat(...p.blocks.filter(b => b.kind === 'actions').map(b => b.buttons)))); need(tools.length > 0 && tools.every(t => !('sets' in t)), 'V2: nothing is discarded on a picture here: no tool sets a parameter'); }
  { const long = [], c = mkFilled({ layer: 'author' }); c._runGo(); c._flush(); LY.panels.forEach(p => c._legendOf(p.id).forEach(q => { if (q.name.split(' ').length > 6 && !/^class /.test(q.name)) long.push(q.name); })); need(!long.length, 'V2: a legend names, it does not explain: ' + long.join(' | ')); }
  // the opening: nothing computed, Settings; the one main button is the card's first; both other stages wait
  need(X._phase() === 'settings' && R.rendered.has('settings-view') && !Object.keys(X._results()).length, 'V2: with nothing computed it opens in Settings'); need(mkFilled({ phase: null })._phase() === 'results', 'V2: and with a held-out set there, in Results');
  need(LY.steps[0].card === 'heldout' && G()[0].mainName === 'Load the evaluation' && main() === 'act-data' && dim(1) && dim(2) && [1, 2].every(i => /^Waits for .Held-out simulations.: Load the evaluation, or compute it/.test(G()[i].state)), 'V2: the first stage\'s button loads the evaluation; the NPE and the encoder both wait for the held-out set: ' + G().map(g => g.state).join(' | '));
  // filled by its button, which takes time: the step computes, its button is Cancel; Cancel keeps nothing
  G()[0].steps[0].toggle(); G()[0].main(); R = F.render(X, 'V2: filling'); { const g = G()[0]; need(X._stepState('heldout').k === 'running' && g.mainName === 'Cancel' && g.mainDis === 'false' && g.sayOn && g.say === 'reading the arrays' && main() === '' && dim(1) && dim(2) && X._L().steps[0].unavailable() === 'It is being filled now.' && [].concat(...g.steps[0].card.map(y => y.btns)).every(b => b.dis), 'V2: while it is filled: computing, Cancel, what it does, the card\'s buttons off (' + [g.mainName, g.say, g.state] + ')'); }
  await pause(450); G()[0].main(); await pause(30); F.render(X, 'V2: cancelled'); need(!X._running() && !X._has('heldout') && main() === 'act-data', 'V2: Cancel leaves it empty, and its button is back');
  G()[0].main(); for (let k = 0; k < 300 && !X._has('heldout'); k++) await pause(20); R = F.render(X, 'V2: filled');
  need(X._phase() === 'settings' && X._done('heldout') && !dim(1) && !dim(2) && G()[1].mainTour === 'run-npe' && G()[2].mainTour === 'run-enc' && G()[1].mainDis === 'false' && G()[2].mainDis === 'false', 'V2: filled: the NPE and the encoder can both run'); need(LY.steps[0].brief().map(b => b.t).join() === 'evaluation,400 networks' && [].concat(...G()[0].steps[0].card.map(y => y.btns)).map(b => b.label + b.dis).join() === 'Load the evaluationfalse,Compute from simulationsfalse', 'V2: the step says what it holds; both ways stay open in it');
  need(!('check' in V[0]) && !('guide' in V[0]) && main() === 'run-npe' && G()[0].mainName === 'Done' && G()[0].mainDis === 'true', 'V2: the held-out set has no picture of its own: its button says Done, and the NPE\'s run is the next thing to do: ' + [G()[0].mainName, main()]);
  need(/^\d\d:\d\d$/.test(X.renderVals().withStages.concat([{}])[0].time), 'V2: "Computed with" has the time of the held-out set');
  // the encoder without the NPE (a lock opens by what a stage needs)
  G()[2].main(); await end(X); need(V[2].steps.every(s => X._done(s)) && V[1].steps.every(s => !X._has(s)) && G()[2].mainName === 'Open the results' && !dim(1), 'V2: the encoder\'s checks run without the NPE\'s'); G()[2].open(); F.render(X, 'V2: the encoder'); need(X._curPreset() === 'encoder' && ['spectrum', 'embedding'].every(id => X._status(id).kind === 'ok'), 'V2: the encoder\'s results, in Guided'); X.kitSetPhase('settings');
  G()[1].main(); await end(X); need(V[1].steps.every(s => X._done(s)), 'V2: the NPE\'s seven steps'); need(main() === 'open-results-npe', 'V2: computed after the encoder, whose results were looked at: the NPE\'s results are the next thing to do: ' + main()); G()[1].open(); F.render(X, 'V2: the NPE'); need(X._curPreset() === 'calibration' && ['coverage', 'tarp', 'sbcgrid', 'sbc'].every(id => X._status(id).kind === 'ok'), 'V2: the four panels of the calibration, in Guided');
  // a setting of one stage leaves the other; computed from simulations, everything after it is out of date
  X.kitSetPhase('settings'); X._setParam('var_frac', 0.8); need(X._stale('spectrum') && !X._stale('embedding') && V[1].steps.every(s => !X._stale(s)), 'V2: the encoder\'s setting leaves the NPE done'); X._setParam('var_frac', 0.9); X._setParam('draws', 50); need(X._stale('coverage') && X._stale('info') && !X._stale('spectrum') && !X._stale('heldout'), 'V2: the draws concern both, as the chain says'); X._setParam('draws', 100);
  { const c = [].concat(...G()[0].steps[0].card.map(y => y.btns)).find(b => /^Compute/.test(b.label)), bank = KD.simulations[0].v; c.run(); F.render(X, 'V2: filled again'); need(G()[0].mainName === 'Cancel' && G()[0].say === 'sampling the model' && X._has('heldout'), 'V2: computing it from simulations, the earlier set stands until it ends'); for (let k = 0; k < 300 && X._running(); k++) await pause(20); F.render(X, 'V2: from simulations'); need(LY.steps[0].brief()[0].t === bank && X._done('heldout') && LY.steps.slice(1).every(s => X._stale(s.id)) && main() === 'run-npe' && G()[1].mainName === 'Run again', 'V2: from simulations: the step names them and every check is out of date'); }
  // the names over the small plots never run into the next one, in a narrow panel too
  { const c = mkFilled({}); c._runGo(); c._flush(); [300, 390, 640].forEach(w => { const T = [], ctx = new Proxy({ kitAxes: [] }, { get: (o, k) => k in o ? o[k] : k === 'measureText' ? t => ({ width: 6 * String(t).length }) : k === 'fillText' ? (t, x, y) => T.push([t, x, y]) : () => {}, set: (o, k, v) => { o[k] = v; return true; } }); c._P('sbcgrid').draw(ctx, { x: 0, y: 0, w: w, h: 220 }, c._S('sbcgrid'), c._lib().D);
      const cell = T.filter(t => c._L().model.parameters.some(q => t[0] === q.name || (/\u2026$/.test(t[0]) && q.name.indexOf(t[0].slice(0, -1)) === 0))); need(cell.length === P && cell.every((t, i) => !cell[i + 1] || cell[i + 1][2] !== t[2] || t[1] + 6 * t[0].length < cell[i + 1][1]), 'V2: the parameters\' names stay in their cells at ' + w + ' px (' + cell.length + ')'); }); }
  // the card in Results follows what filled the step: the bank and the windows only where they were used, as they were then
  { const said = c => { c.kitSetPhase('results'); const out = F.render(c, 'V2: the card in Results').v.lcards.find(x => x.tour === 'card-heldout').rows.map(r => r.name + (r.text ? '=' + r.text : '') + r.btns.map(b => b.label)).join('|'); c.kitSetPhase('settings'); return out; }, all = c => c._L().cards[0].rows(c._S()).map(r => r.name || r.buttons[0].id).join(), five = 'Networks=400, two windows each|Draws=100 per window|Ensemble=5 networks|Held out=', go = '|Change in Settings', bank = KD.simulations[0].v;
    const n = F.mk({ phase: null }), l = mkFilled({ phase: 'settings' }); need(said(n) === 'From=nothing yet' + go, 'V2: nothing filled: Results offer nothing: ' + said(n)); n.kitSetPhase('settings'); need(all(n) === 'From,load,Simulations,Windows per network,compute', 'V2: and Settings all the choices: ' + all(n));
    need(said(l) === 'From=evaluation|' + five + 'test split' + go, 'V2: loaded: no bank and no windows in Results: ' + said(l)); need(all(l) === 'From,Networks,Draws,Ensemble,Held out,load,Simulations,Windows per network,compute', 'V2: loaded: Settings keep both ways: ' + all(l));
    need(said(X) === 'From=simulations|' + five + 'not proved|Simulations=' + bank + '|Windows per network=2' + go, 'V2: computed: the bank and the windows it was computed with: ' + said(X)); const pick = r => X._L().cards[0].rows(X._S()).find(q => q.id === r), other = KD.simulations.find(b => b.v !== bank); pick('rows').set(1); if (other) pick('bank').set(other.v); need(pick('rows').value === 1 && said(X).indexOf('Simulations=' + bank + '|Windows per network=2') > 0, 'V2: a choice made since does not change what Results say: ' + said(X)); pick('rows').set(2); pick('bank').set(bank); }
  need(!/phase|views/.test(X._configText()), 'V2: the view is not in the configuration'); need(!(X._cbErr || []).length, 'V2: no callback error ' + (X._cbErr || [])[0]);
  // the tours: each walked from a new page, in both views: the target is there, the expectation waits for its action
  { const T = JSON.parse(fs.readFileSync(__dirname + '/diagnostics.tours.json', 'utf8')); let n = 0;
    for (const t of T.tours) { const c = F.mk({ phase: null, layer: 'standard' }); F.render(c); const Lay = c._L(); for (const [i, s] of t.steps.entries()) { n++; const at = 'tours: ' + t.id + ' step ' + (i + 1) + ' '; need(s.open && s.open.phase, at + 'says its view'); c._tourOpen(s.open); need(F.render(c, at).rendered.has(s.target), at + 'target rendered: ' + s.target); if (!s.expect) continue; need(!Lay.tourOk[s.expect](c._S()), at + 'waits: ' + s.expect); Lay.tourDo[s.action](c._kitApi(), c); for (let k = 0; k < 300 && !Lay.tourOk[s.expect](c._S()); k++) { if (c._running() && !c._running().adopted) c._flush(); await pause(10); } await end(c); need(Lay.tourOk[s.expect](c._S()), at + 'holds after its action'); } }
    const md = fs.readFileSync(__dirname + '/diagnostics.md', 'utf8').split('\n').filter(l => /^\d+\. \*\*/.test(l)).length; need(md === n, 'tours: the written page has the tours\' ' + n + ' steps');
    ['diagnostics.tours.json', 'diagnostics.md'].forEach(f => need(fs.readFileSync(__dirname + '/../tours/' + f, 'utf8') === fs.readFileSync(__dirname + '/' + f, 'utf8'), 'tours: the copy in frames/tours is this layout\'s: ' + f));
    const st = [].concat(...T.tours.map(t => t.steps)), L0 = F.mk({})._L(); need(Object.keys(L0.tourDo).every(d => st.some(s => s.action === d)) && Object.keys(L0.tourOk).every(d => st.some(s => s.expect === d)), 'tours: no action or expectation that no step uses'); }
  // the kit's own: on the layout as it is
  const n1 = await K.stepCard(F); const n2 = await K.views(F), n0 = F.n; await K.host(F); K.pageNeeds(F); await K.pageFaults(F); console.log('stepCard ' + n1 + ', views ' + n2 + ', host, pageNeeds and pageFaults ' + (F.n - n0) + ' checks'); }
two().then(() => process.exit(K.report(F)), e => { console.log('FAIL ' + (e && e.stack || e)); process.exit(1); });
