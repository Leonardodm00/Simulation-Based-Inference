// node make_regions.js : the nine subregion colours of each palette (D-236, contract V5.1), written to
// region_colors.json beside this script and inlined by gen_proc.py. Per palette: the OKLCH of its three accents
// (accent, accent2, accent3); the nine colours take their mean lightness (held inside the mode's band of the
// dataviz validator: dark 0.48-0.70, light 0.43-0.78) and their mean chroma (at least 0.10, the validator's floor),
// and nine hues 40 degrees apart starting at the first accent's hue; listed in the order j * 4 mod 9 of the hue
// wheel, so that neighbours in the list stand 160 degrees apart. Each colour is brought into sRGB by lowering its
// chroma only. Then every pair is measured (OKLab distance x 100, on the panel's surface) and the smallest
// neighbour and pair distances are recorded. ASCII only.
const fs = require('fs');
const PAL = JSON.parse(fs.readFileSync(__dirname + '/../shared/palettes.json', 'utf8'));
const hex2rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const lin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4), gam = c => c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
function rgb2lab(rgb) { const [r, g, b] = rgb.map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s]; }
function lab2rgb([L, a, b]) { const l = Math.pow(L + 0.3963377774 * a + 0.2158037573 * b, 3), m = Math.pow(L - 0.1055613458 * a - 0.0638541728 * b, 3), s = Math.pow(L - 0.0894841775 * a - 1.2914855480 * b, 3);
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s]; }
const inGamut = rgb => rgb.every(c => c >= -1e-9 && c <= 1 + 1e-9);
const toHex = rgb => '#' + rgb.map(c => Math.round(Math.max(0, Math.min(1, gam(c))) * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
const lch = h => { const [L, a, b] = rgb2lab(hex2rgb(h)); return [L, Math.hypot(a, b), (Math.atan2(b, a) * 180 / Math.PI + 360) % 360]; };
const dE = (x, y) => { const p = rgb2lab(hex2rgb(x)), q = rgb2lab(hex2rgb(y)); return 100 * Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
// colour-vision deficiency at severity 1 (Machado, Oliveira and Fernandes 2009, linear RGB), the matrices the dataviz
// skill's validate_palette.js uses, so that the order chosen here is the one that validator measures
const MACHADO = { protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]] };
const labLin = rgb => { const [r, g, b] = rgb; const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s]; };
const sim = (h, k) => { const c = hex2rgb(h).map(lin); if (!k) return c; const M = MACHADO[k]; return M.map(r => Math.max(0, Math.min(1, r[0] * c[0] + r[1] * c[1] + r[2] * c[2]))); };
const dK = (x, y, k) => { const p = labLin(sim(x, k)), q = labLin(sim(y, k)); return 100 * Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
const worst = (x, y) => Math.min(dK(x, y), dK(x, y, 'protan'), dK(x, y, 'deutan'));
function perms(a) { if (a.length <= 1) return [a]; const o = []; a.forEach((x, i) => perms(a.slice(0, i).concat(a.slice(i + 1))).forEach(p => o.push([x].concat(p)))); return o; }
const out = { _note: 'Nine subregion dot colours per palette (make_regions.js; contract V5.1). colors: the list as drawn, subregion 1 first. minAdjacent: the smallest OKLab distance x 100 between neighbours in the list, normal vision; minAdjacentCvd: the same, the worst of normal, protan, deutan; minPair: over every pair, normal vision.', palettes: {} };
PAL.order.forEach(k => { const p = PAL.palettes[k], dark = /^#0|^#1/.test(p.ground), A = [p.accent, p.accent2, p.accent3].map(lch);
  const band = dark ? [0.48, 0.70] : [0.43, 0.78], L0 = Math.min(band[1] - 0.08, Math.max(band[0] + 0.08, A.reduce((t, q) => t + q[0], 0) / 3)), C0 = Math.max(0.11, A.reduce((t, q) => t + q[1], 0) / 3);
  // nine hues 40 degrees apart from the first accent's, lightness alternating about the accents' mean (+-0.07) so
  // that hues that a colour-vision deficiency confuses still differ in lightness
  // a hue whose gamut at that lightness holds less than the chroma floor (0.10; 0.105 here, for the rounding to hex) is
  // moved to the nearest lightness, inside the band, where it holds it
  const fit = (L, hue) => { let C = Math.min(0.2, C0 + 0.02), rgb; for (;;) { rgb = lab2rgb([L, C * Math.cos(hue), C * Math.sin(hue)]); if (inGamut(rgb) || C <= 0.02) break; C -= 0.002; } return { C: C, rgb: rgb }; };
  const base = []; for (let j = 0; j < 9; j++) { const hue = (A[0][2] + 40 * j) * Math.PI / 180, L1 = L0 + (j % 2 ? 0.07 : -0.07); let F = fit(L1, hue);
    for (let d = 0.01; F.C < 0.105 && d <= 0.2; d += 0.01) { for (const sg of [1, -1]) { const L = L1 + sg * d; if (L < band[0] + 0.01 || L > band[1] - 0.01) continue; const G = fit(L, hue); if (G.C >= 0.105) { F = G; break; } } }
    base.push(toHex(F.rgb)); }
  // the order of the list: the first hue first, the others in the order that makes the worst neighbour pair best
  let best = null; perms([1, 2, 3, 4, 5, 6, 7, 8]).forEach(q => { const o = [0].concat(q); let m = Infinity; for (let i = 0; i < 8 && m > (best ? best.m : -1); i++) m = Math.min(m, worst(base[o[i]], base[o[i + 1]])); if (!best || m > best.m) best = { m: m, o: o }; });
  const cols = best.o.map(i => base[i]);
  let adj = Infinity, adjC = Infinity, all = Infinity; for (let i = 0; i < 9; i++) for (let j = i + 1; j < 9; j++) { const d = dE(cols[i], cols[j]); all = Math.min(all, d); if (j === i + 1) { adj = Math.min(adj, d); adjC = Math.min(adjC, worst(cols[i], cols[j])); } }
  out.palettes[k] = { mode: dark ? 'dark' : 'light', surface: p.surface, colors: cols, L: +L0.toFixed(3), minAdjacent: +adj.toFixed(1), minAdjacentCvd: +adjC.toFixed(1), minPair: +all.toFixed(1), chroma: cols.map(c => +lch(c)[1].toFixed(3)), lightness: cols.map(c => +lch(c)[0].toFixed(3)), hue: cols.map(c => Math.round(lch(c)[2])) }; });
fs.writeFileSync(__dirname + '/region_colors.json', JSON.stringify(out, null, 1) + '\n');
Object.keys(out.palettes).forEach(k => { const q = out.palettes[k]; console.log(k, q.mode, q.colors.join(','), 'min adjacent', q.minAdjacent, 'min adjacent (normal, protan, deutan)', q.minAdjacentCvd, 'min pair', q.minPair, 'chroma min', Math.min(...q.chroma)); });
if (typeof module !== 'undefined') module.exports = out;
