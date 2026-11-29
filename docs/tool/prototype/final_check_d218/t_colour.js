// Which ramp each map uses (by family, C8 + "Colour"), and no text in a ramp colour.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('colour');
const PALJ = require('/home/claude/work/proto/shared/palettes.json');
const FAM = { stat_spike_count: 'seq1', stat_firing_rate: 'seq1', stat_cv_isi: 'seq3', stat_mean_isi: 'seq3', stat_burst: 'seq2', stat_burst_count: 'seq2', stat_burst_spike_fraction: 'seq2' };
const AKEY = { count: 'stat_spike_count', rate: 'stat_firing_rate', cv: 'stat_cv_isi', misi: 'stat_mean_isi', brate: 'stat_burst', bcount: 'stat_burst_count', bshare: 'stat_burst_spike_fraction' };
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
function parse(c) { c = String(c); if (/^#[0-9a-f]{6}$/i.test(c)) return hex(c); const m = /^rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(c); return m ? [+m[1], +m[2], +m[3]] : null; }
function distToRamp(rgb, ramp) { let best = 1e9; const R = ramp.map(hex); for (let k = 0; k < 6; k++) { const A = R[k], B = R[k + 1]; const d = [0, 1, 2].map(i => B[i] - A[i]); const dd = d.reduce((s, x) => s + x * x, 0);
    let t = dd ? [0, 1, 2].reduce((s, i) => s + (rgb[i] - A[i]) * d[i], 0) / dd : 0; t = Math.max(0, Math.min(1, t)); const p = [0, 1, 2].map(i => A[i] + t * d[i]); best = Math.min(best, Math.hypot(...[0, 1, 2].map(i => p[i] - rgb[i]))); } return best; }
function famOf(c, pal) { const rgb = parse(c); if (!rgb) return null; let bf = null, bd = 1e9; for (const r of ['seq1', 'seq2', 'seq3']) { const d = distToRamp(rgb, PALJ.palettes[pal][r]); if (d < bd) { bd = d; bf = r; } } return bd <= 1.0 ? bf : null; }
const rampHex = new Set(); PALJ.order.forEach(p => ['seq1', 'seq2', 'seq3'].forEach(r => PALJ.palettes[p][r].forEach(c => rampHex.add(c.toUpperCase()))));
for (const kind of ['bench', 'analysis']) for (const pal of PALJ.order) {
  const stats = kind === 'bench' ? Object.keys(FAM) : Object.keys(AKEY);
  for (const st of stats) for (const mode of ['cells', 'interp']) {
    const id = kind === 'bench' ? st : AKEY[st];
    const D = drive(kind, { layer: 'author', palette: pal, preset: kind === 'bench' ? 'Activity' : 'Culture', source: kind === 'bench' ? 'trains' : undefined });
    if (kind === 'bench') D.set({ kind: 'trains' }); D.settle();
    H.canvasLog.length = 0; D.set({ mapStat: st, mapMode: mode, mapSmooth: mode === 'interp' ? 30 : 0 }); D.settle();
    // force a redraw
    H.canvasLog.length = 0; if (D.c._drawAll) { D.c._sig = {}; D.c._drawAll(0); } if (D.c._redraw) D.c._redraw();
    const mapEl = kind === 'bench' ? (D.c._cv || {}).map : null;
    const mapLog = H.canvasLog.filter(x => kind === 'bench' ? (mapEl && x.el === mapEl.__id) : (/map/i.test(x.el) && !/mark/.test(x.el)));
    const fams = new Set(mapLog.filter(x => x.rect).map(x => famOf(x.fill, pal)).filter(Boolean));
    const tag = `${kind}/${pal}/${id}/${mode}`;
    T.ok(fams.size === 1 && fams.has(FAM[id]), tag + ': the map is painted with the ' + FAM[id] + ' ramp only', [...fams, mapLog.length]);
    const txt = H.canvasLog.filter(x => x.text !== undefined && x.text.trim());
    const badT = txt.filter(x => famOf(x.fill, pal) || rampHex.has(String(x.fill).toUpperCase()));
    T.ok(badT.length === 0, tag + ': no canvas text in a ramp colour', badT.slice(0, 3));
    // the DOM: scale shows the statistic's ramp; no element's text colour is a ramp colour
    const styled = H.find(D.last.root, n => /seq\d-\d|linear-gradient/.test(n.attrs.style || ''));
    const scaleFams = new Set(); styled.forEach(n => { (String(n.attrs.style).match(/#[0-9A-Fa-f]{6}/g) || []).forEach(c => { const f = famOf(c, pal); if (f) scaleFams.add(f); }); (String(n.attrs.style).match(/--(seq\d)-/g) || []).forEach(m => scaleFams.add(m.slice(2, 6))); });
    const scaleN = H.find(D.last.root, n => /background/.test(n.attrs.style || '') && (String(n.attrs.style).match(/#[0-9A-Fa-f]{6}/g) || []).some(c => famOf(c, pal)));
    scaleN.forEach(n => (String(n.attrs.style).match(/#[0-9A-Fa-f]{6}/g) || []).forEach(c => { const f = famOf(c, pal); if (f) scaleFams.add(f); }));
    T.ok(scaleFams.size === 1 && scaleFams.has(FAM[id]), tag + ': the colour scale shows the same ramp', [...scaleFams]);
    const colT = H.find(D.last.root, n => /(^|;)\s*color:\s*([^;]+)/.test(n.attrs.style || '') && (() => { const c = /(?:^|;)\s*color:\s*([^;]+)/.exec(n.attrs.style)[1].trim(); return /--seq/.test(c) || famOf(c, pal); })());
    T.ok(colT.length === 0, tag + ': no DOM text in a ramp colour', colT.slice(0, 2).map(n => n.attrs.style));
    // scale has unit and two end values
    const scaleTxt = kind === 'bench' ? H.norm(H.vtext(H.find(D.tour('panel-map')[0], n => /scale/.test(n.attrs.class || '') || /scale/.test(n.attrs['data-tour'] || ''))[0] || { children: [] })) : D.text('map-scale');
    T.ok(/\d/.test(scaleTxt) && (scaleTxt.match(/-?\d[\d.,]*/g) || []).length >= 2, tag + ': the scale shows the two end values', scaleTxt);
    if (pal === 'rose' && mode === 'cells') T.info(tag + ' scale text', scaleTxt);
  }
}
T.done();
