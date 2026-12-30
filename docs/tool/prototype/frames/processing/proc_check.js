// node proc_check.js [frame] : the Processing layout checked by the kit's own check (shared/kit/kit_check.js: GD1 to
// GD11, V1, V5.4, V8.1 on this frame), then its own numbers: the cores against their references (the earlier frames'
// cases, kept), what the panels show against the cores on the frame's own state (V2, V5, V8, V12), and that the drawings
// read their values only (C1, C2: with nothing to read they say so; with this frame's values they draw this frame).
'use strict';
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/proc/Processing.dc.html';
const F = K.load(FRAME);
const need = F.need, QUICK = !!process.env.QUICK, NZ = {};
if (!QUICK) K.all(F);
const BENCH = '/home/claude/work/proto/bench/';   // the workbench's references (bench_ref.py): read only
const REF = JSON.parse(fs.readFileSync(BENCH + 'bench_ref.json', 'utf8'));
const DATA = JSON.parse(fs.readFileSync(require('path').dirname(FRAME) + '/data/proc_data.json', 'utf8'));
// ---------------------------------------------------------------- (1) the cores are the earlier frames', unchanged
const prepSrc = fs.readFileSync(__dirname + '/../prep/prep_core.js', 'utf8'), body = s => s.split('function prepCore() {')[1].split('if (typeof module')[0].replace(/No "\{\{" and no closing/, '').replace(/No double opening brace and no closing/, '');
need(F.code.indexOf('function prepCore()') >= 0 && body(F.code.slice(F.code.indexOf('function prepCore()'))).indexOf(body(prepSrc).slice(400, 6000)) >= 0, 'prep_core.js inlined unchanged (but its comment\'s two braces)');
need(F.code.indexOf(fs.readFileSync(__dirname + '/proc_core.js', 'utf8').split('function procCore(P) {')[1].slice(0, 3000)) >= 0, 'proc_core.js inlined unchanged');
{ const BC = fs.readFileSync(__dirname + '/../bench/bench_core.js', 'utf8'), PC = fs.readFileSync(__dirname + '/proc_core.js', 'utf8');
  // every function of the workbench's core is in this core character for character, except blockPlan (which also returns
  // the stages) and the factory's name; the additions are envelope and rawEnvelope
  const fnsOf = src => { const out = {}, re = /\n  function (\w+)\(/g; let m; const idx = []; while ((m = re.exec(src)) !== null) idx.push([m[1], m.index]); idx.forEach((q, i) => { out[q[0]] = src.slice(q[1], i + 1 < idx.length ? idx[i + 1][1] : src.indexOf('\n  return {', q[1])); }); return out; };
  const fb = fnsOf(BC), fp = fnsOf(PC), diff = Object.keys(fb).filter(f => fb[f] !== fp[f]), added = Object.keys(fp).filter(f => !(f in fb));
  need(diff.join() === 'blockPlan' && added.join() === 'envelope,rawEnvelope' && Object.keys(fb).length > 40, 'V2.7: the core is the workbench\'s: only blockPlan differs (' + diff.join() + '); added: ' + added.join());
  const P = require(__dirname + '/../prep/prep_core.js')(), PB = require(__dirname + '/../bench/bench_core.js')(P), PR = require(__dirname + '/proc_core.js')(P), D0 = P.DEFAULTS, FS = D0.fs_raw_hz;
  const cfgOf = o => Object.assign({}, D0, o || {}, { detection: Object.assign({}, D0.detection, (o || {}).detection || {}) }), recOf = (bank, k) => { const r = P.folder(bank)[k]; return P.recording(FS, D0.grid_width, D0.index_base, r.T, r.seed); };
  // the workbench's detection cases (bench_dump.js DC, copied) run through THIS core's blockPlan: the peaks equal the
  // references' (SpikeInterface's detect_peaks, bench_ref.py), every dot's voltage equals SciPy's; the stages equal the
  // workbench's own processing (processSpan: SciPy's sosfiltfilt and NumPy's reference, as checked by bench_ref.py)
  const DC = [{ tag: 'raw as given (the code today)', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: null, ref: 'none', det: {} }, { tag: 'band-pass 300-3000 Hz', bank: 'illustrative', rk: 0, t0: 4.0, len: 3.0, bp: [300, 3000], ref: 'none', det: {} },
    { tag: 'band-pass and median reference', bank: 'illustrative', rk: 2, t0: 0.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} }, { tag: 'average reference, threshold 4', bank: 'illustrative', rk: 3, t0: 10.0, len: 2.5, bp: null, ref: 'average', det: { detect_threshold: 4 } },
    { tag: 'band-pass 300-5000 Hz, sweep 0.5 ms', bank: 'illustrative', rk: 1, t0: 5.0, len: 2.0, bp: [300, 5000], ref: 'none', det: { exclude_sweep_ms: 0.5 } }, { tag: 'threshold 8, at the recording end', bank: 'illustrative', rk: 5, t0: 25.0, len: 2.0, bp: null, ref: 'none', det: { detect_threshold: 8 } },
    { tag: 'synthetic recording, band-pass', bank: 'synth', rk: 1, t0: 100.0, len: 2.0, bp: [300, 3000], ref: 'median', det: {} }, { tag: 'a long raw span: 30 s, band-pass', bank: 'synth', rk: 0, t0: 40.0, len: 30.0, bp: [300, 3000], ref: 'none', det: {} },
    { tag: 'a probe row processed together, median, 10 s', bank: 'illustrative', rk: 0, t0: 5.0, len: 10.0, bp: [300, 3000], ref: 'median', det: {}, row: true }];
  DC.forEach((c2, i) => { const r = REF.detect[i]; need(r && r.tag === c2.tag, 'the case ' + c2.tag + ' is the reference\'s');
    const rec = recOf(c2.bank, c2.rk), cfg = cfgOf({ detection: c2.det }), part = PR.partitionWith(rec, P.rates(rec), cfg, null), mem = c2.row ? PR.blockOf(rec, part.subs[0].members[0], 'median') : part.subs[0].members.slice(0, 5);
    const a = Math.floor(c2.t0 * FS), b = Math.min(rec.n_samples, a + Math.round(c2.len * FS)), pl = PR.blockPlan(rec, mem, a, b, cfg.detection, c2.bp, c2.ref, null); pl.steps.forEach(f => f()); const res = pl.finish();
    need(JSON.stringify(res.trains) === JSON.stringify(r.peaks), 'V2.7 ' + c2.tag + ': this core\'s peaks equal SpikeInterface\'s');
    const pv = res.peakV.flat(), rv = r.peak_values.flat(), mx = Math.max(1, ...rv.map(Math.abs)); need(pv.length === rv.length && pv.every((x, j) => Math.abs(x - rv[j]) <= 1e-10 * mx), 'V2.7 ' + c2.tag + ': every dot\'s voltage equals SciPy\'s');
    const pb = PB.blockPlan(rec, mem, a, b, cfg.detection, c2.bp, c2.ref, null); pb.steps.forEach(f => f()); const rb = pb.finish();
    need(JSON.stringify(rb.trains) === JSON.stringify(res.trains) && rb.noise.every((x, j) => x === res.noise[j]) && rb.proc.v.every((v, j) => v.every((x, t) => x === res.proc.v[j][t])), 'V2.7 ' + c2.tag + ': equal to the workbench\'s blockPlan exactly');
    const s = P.sweepSamples(cfg.detection.exclude_sweep_ms, FS), a0 = Math.max(0, a - s), b0 = Math.min(rec.n_samples, b + s), flt = PB.processSpan(rec, mem, a0, b0, c2.bp, 'none');
    need(res.stages.raw.every((v, j) => { const x = PB.voltageSpan(rec, mem[j], a0, b0); return v.length === x.length && v.every((q, t) => q === x[t]); }), 'V2.4 ' + c2.tag + ': the raw stage is voltageSpan');
    need(c2.bp ? res.stages.filtered.every((v, j) => v.every((q, t) => q === flt.v[j][t])) : res.stages.filtered === null, 'V2.4 ' + c2.tag + ': the filtered stage is processSpan without a reference');
    need(c2.ref !== 'none' ? res.stages.referenced === res.proc.v : res.stages.referenced === null, 'V2.4 ' + c2.tag + ': the referenced stage is the detection\'s voltage'); });
  // the references themselves, as the workbench's check asserts them (bench_check.js section 10, the parts that need no case file)
  REF.filters.forEach((r, i) => need(r.rel <= 1e-10 && r.b_rel <= 1e-12 && r.a_rel <= 1e-12, 'band-pass ' + i + ' vs scipy.signal'));
  REF.detect.forEach(r => need(r.proc_rel <= 1e-10 && r.mad_rel <= 1e-12, r.tag + ': processing vs scipy and numpy, chunk MAD'));
  REF.stats.forEach(r => need(r.worst_rel <= 1e-12 && r.burst_mismatch === 0, r.tag + ': statistics equal Session.statistics; bursts equal burst_definition_check.py'));
  need(REF.maps.length >= 60 && REF.maps.every(m => m.interp_rel <= 1e-9) && REF.fills.length === 35 && REF.fills.every(f => f.fill_rel <= 1e-9 && f.color_rel <= 1e-9 && f.alpha_rel <= 1e-9), 'the maps against SciPy and NumPy');
  need(REF.kdes.length > 100 && REF.kdes.every(q => q.ok && q.hist_ok !== false) && REF.boxes.length > 30 && REF.boxes.every(b => b.ok) && REF.quant.every(q => q.rel <= 1e-12), 'the whole well\'s histogram and density, the box plots, the quartiles against NumPy, SciPy, matplotlib');
}
// ---------------------------------------------------------------- (2) the frame's own path
const P0 = require(__dirname + '/../prep/prep_core.js')(), B0 = require(__dirname + '/proc_core.js')(P0);
const recOf = def => P0.recording(DATA.fs, DATA.grid_width, DATA.index_base, def.T, def.seed);
const c = F.mk({}); F.render(c, 'rest');
need(Object.keys(c._results()).length === 0, 'V2.2: nothing computed before Run');
// the raster panel draws the raw traces at rest (feeds, not step): its drawing has its axes
const ax0 = c._axRec && c._axRec.raster; need(ax0 && ax0.axes.length && ax0.axes[0].y.name === 'electrode' && ax0.axes[0].x.name === 'time', 'V2.1: the traces are drawn at rest, with time and electrode axes');
c._runGo(); c._flush(); const R1 = F.render(c, 'ran'), res = c._results();
need(['filt', 'ref', 'det', 'win', 'rates', 'bursts', 'stats', 'hist'].every(s => s in res), 'V8.2: the eight steps ran');
need(JSON.stringify(c._L().topbar.subject.options) === JSON.stringify(DATA.recordings.map(r => ({ id: r.id, name: r.id, batch: 'DIV21' }))) || c._L().topbar.subject.options.every(o => o.batch), 'U4: the recordings and their batch from the illustrative project');
const def0 = DATA.recordings[0], rec0 = recOf(def0), P = c._params();
const part = B0.partitionWith(rec0, P0.rates(rec0), { n_subsets: 9, electrodes_per_subset: 9, mfr_threshold_hz: 0.1 }, null, []);
need(res.win.subs.length === part.subs.length && res.win.subs.every((s, j) => JSON.stringify(s.members) === JSON.stringify(part.subs[j].members)), 'V12: the subregions are the extractor\'s partition (' + res.win.subs.length + ')');
const cfg = { w_size_s: 0.02, gaussian_window_s: 0.04 }, K0 = P0.nBins(rec0.T_rec, 0.02);
need(res.win.traces.every((x, j) => { const y = P0.pooled(rec0, part.subs[j], cfg).x; return x.length === y.length && x.every((v, k) => v === y[k]); }), 'V12: the smoothed traces are prep_core pooled() exactly');
need(JSON.stringify(res.win.starts) === JSON.stringify(P0.windowsOf(K0, 256)) && res.win.K === K0, 'V12: the windows are windows_of(K, W): ' + res.win.starts.length);
// the detection of a block over the whole recording equals detectSpan with get_noise_levels' chunks
const L0 = c._L(), e0 = res.win.subs[0].members[0], blkRow = rec0.ids.filter(q => rec0.coords[q][0] === rec0.coords[e0][0]), det = { method: 'by_channel', peak_sign: 'neg', detect_threshold: 5, exclude_sweep_ms: 1 };
if (!QUICK) { const nz = B0.noiseLevels(rec0, blkRow, [300, 3000], 'median'), ds = B0.detectSpan(rec0, blkRow, 0, rec0.n_samples, det, [300, 3000], 'median', nz);
  F.render(c); const st = c._S('raster');
  // the layout's chain for e0, read through the panel's hover text count and through its hits
  const hits = c._hits.raster || []; need(hits.length > 0, 'V2.5: the raster has one hover row per electrode shown');
  const S = c._S('raster'), info = c._infoParts('raster')[0]; need(info.head === 'This result' && /spikes detected/.test(info.paras.map(q => q.t || q.text || '').join(' ') + JSON.stringify(info)), 'GD3: the raster\'s result counts the detected spikes');
  const n0 = ds.trains[blkRow.indexOf(e0)].length; need(n0 > 0, 'V2.2: the detection finds spikes on electrode ' + e0 + ' (' + n0 + ')');
  const tip = hits.find(h => h.id === 'e' + e0); const a = S.time.a, b = S.time.b, inW = ds.trains[blkRow.indexOf(e0)].filter(s => s / rec0.fs >= a && s / rec0.fs < b).length;
  need(tip && tip.text.indexOf(inW + ' spikes in the window') > 0, 'V2.2: the spikes drawn on electrode ' + e0 + ' are detectSpan\'s over the whole recording (' + inW + ' in the window): ' + (tip && tip.text)); }
// statistics: the box plots and the histograms against statsOf on the analysed electrodes
const bp = { a: 0.17, b: 0.3, g: 0.2, dmin: 0.01, m: 3 }, ok = rec0.ids.filter(e => res.win.status[e] === 'ok');
const rates = ok.map(e => B0.statsOf(rec0.spikes[e], rec0.fs, 0, rec0.T_rec, bp).rate), bx = B0.boxStats(rates);
need(JSON.stringify(res.stats.per.rate.box) === JSON.stringify(bx), 'A7: the firing rate\'s box plot is boxStats over the analysed electrodes');
const H = B0.histogram(rates); need(JSON.stringify(res.hist.per.rate.counts) === JSON.stringify(H.counts), 'A4: the whole well\'s histogram is numpy\'s Sturges histogram');
need(Object.keys(res.bursts.per).every(e => JSON.stringify(res.bursts.per[e]) === JSON.stringify((s => s.bursts.map(q => [s.times[q[0]], s.times[q[1]]]))(B0.statsOf(rec0.spikes[e], rec0.fs, 0, rec0.T_rec, bp)))), 'shared/bursts.md: the bursts of every electrode');
// GD9 / V12.1: colour-only electrodes: the outline colour by status, the region dots at four fifths
const LS = fs.readFileSync(__dirname + '/proc_layout.js', 'utf8');
const KP = fs.readFileSync(__dirname + '/../shared/kit/kit_probe.js', 'utf8');
need(/cs \* 0\.168/.test(KP) && !/setLineDash/.test(LS) && /probe: \{ electrodes:/.test(LS) && !/function drawProbe/.test(LS), 'V12.1 / GD9 / D-244: the probe is the kit\'s component (region dots at 0.8 of 0.21 cs); no dash pattern in the layout');
// V8.2 / GD6: the steps' groups and the link, the route's job
need(L0.steps.map(s => s.group).join() === 'pre,pre,pre,pre,an,an,an,an' && !L0.topbar.links && L0.stepGroups.every(g => !g.links) && ['Diagnostics', 'Posteriors', 'Embeddings'].every(f => F.code.indexOf(f + '.dc.html') >= 0), 'V12.2 / U6: the steps in two groups; the other layouts reached through the kit\'s Layouts menu, no link of the layout\'s own');
need(L0.steps.map(s => s.name).join('|') === 'Filtering|Referencing|Detection|Subregions and windows|Map|Bursts|Statistics|Histograms', 'V8.2: the checklist in the chain\'s order');
const job = L0.job(['filt', 'det'], c._S()); need(/submits nothing/.test(job.text) && /sbi_export/.test(job.text) && /pipeline\.py submit/.test(job.text), 'V8.2: the job reuses the front page\'s cluster fields and says the frame submits nothing');
// GD7: the keys: every one in the processing section
need(L0.params.every(q => /^processing\./.test(q.key)), 'GD7: every key in the processing section');
// problems: the partition refusal and its fix
const c2 = F.mk({}); F.render(c2); c2._setParam('n_subsets', 16); const pr = c2._problems().find(q => q.name === 'The subregions cannot be formed');
need(pr && pr.severity === 'refuse' && pr.fixes[0].patch && pr.fixes[0].patch.n_subsets < 16, 'GD5: too many subregions are refused, with a fix');
// the regions list after a run (the kit's check skips it at rest, where it has no rows): rows, hover, click, Shift
{ const c3 = F.mk({}); F.render(c3); c3._runGo(); c3._flush(); F.render(c3);
  const tv = c3.renderVals().panels.find(p => p.id === 'probe').tools.find(t => t.tour === 'tool-probe-regions'); tv.toggle(); const R3 = F.render(c3, 'regions after the run');
  const lp = R3.v.lpops.find(x => x.tour === 'lpop-regions'), B = lp.blocks.find(b => b.kind === 'list'), W = c3._results().win;
  need(B.rows.length === W.subs.length && B.rows.length === 9, 'V5.2: the regions list has one row per subregion after the run: ' + B.rows.length);
  B.rows[2].enter(); need(c3._st().hov === 'r3', 'V5.2: hovering a row calls the kit\'s hover with the subregion'); c3._drawAll(); B.rows[2].leave(); need(!c3._st().hov, 'V5.2: leaving clears it');
  c3.kitSelect([], 'set'); B.rows[0].click({}); const s1 = Object.keys(c3._S().sel).sort(), m1 = W.subs[0].members.map(e => 'e' + e).sort(); need(JSON.stringify(s1) === JSON.stringify(m1), 'V5.2: a click selects the subregion\'s electrodes');
  B.rows[1].click({ shiftKey: true }); need(Object.keys(c3._S().sel).length === W.subs[0].members.length + W.subs[1].members.length, 'V5.2: Shift adds the next subregion');
  B.rows[1].click({ altKey: true }); need(Object.keys(c3._S().sel).length === W.subs[0].members.length, 'V5.2: Alt removes it');
  need(lp.blocks.some(b => b.kind === 'text' && / in no subregion$/.test(b.text)), 'V5.2: the count of electrodes in no subregion'); }
// X6 on this layout: the statistics scroll inside their panel where they are taller than it (Author: seven blocks, the
// Activity preset at 1100 x 760)
{ const F2 = K.load(FRAME, { width: 1100, height: 760 }), c4 = F2.mk({ layer: 'author' }); c4.setState({ layer: 'author' }); F2.render(c4); c4._applyPreset('activity'); F2.render(c4); c4._runGo(); c4._flush(); F2.render(c4);
  const m = c4._scrollMax('stats'); need(m > 0, 'X6: the statistics are taller than their panel here (' + m + ' px more)');
  c4._scrollBy('stats', 1e9); F2.render(c4); need(c4._tall.stats.off === m && c4._hits.stats.length > 0 && c4._hits.stats.every(h => h.y1 >= 0 && h.y0 <= c4._size('stats').h), 'X6: scrolled to the end, the hits are the visible blocks\' (' + c4._hits.stats.map(h => h.id.split(':')[1]).filter((v, i, a) => a.indexOf(v) === i).join() + ')'); }
// ---------------------------------------------------------------- (3) the drawings and the data they read are apart (README.md,
// "The data a drawing reads"): the application's page is this frame without what stands between the marked lines
// (sbitool/web/pages/src/build_pages.py strip). The same cut is made here, without prep_core.js's function too: (a) nothing
// that generates a recording is left in the layout; (b) without data every panel holds its reason and no number, whatever
// is missing; (c) given this frame's own values, the cut layout makes the same canvas calls: the values are all it reads
{ const CUT = /^[ \t]*\/\/ @illustrative\b.*?^[ \t]*\/\/ @end\b[^\n]*\n/gms, os = require('os'), dir = fs.mkdtempSync(os.tmpdir() + '/proc_check_'), cutF = dir + '/Cut.dc.html';
  const LSc = LS.replace(CUT, ''), one = (t, a, b) => { need(t.split(a).length === 2, 'the cut: "' + a.slice(0, 30) + '" once'); return t.replace(a, () => b); };
  const gone = ['recDef', 'curDef', 'recOf', 'mfrOf', 'activitySim', 'statsAll', 'rawEnv', 'envOf', 'blockOf', 'chain', 'chainOf', 'trainsSim', 'columnsSim', 'complianceSim', 'partitionOf', 'statusOf', 'compWin', 'boxRows', 'otherStatus', 'histOf', 'cfgOf', 'detNow', 'detOf', 'problemsSim', 'jobSim'];
  need(LS.match(CUT).length === 8 && !/@illustrative|\/\/ @end|\bPc\b|\bSIM\b|\bBK\b|D\.(recordings|meta|bank|fs|grid_width|pitch_um)\b|voltageSpan\(|(?<!\bC)\.recording\(/.test(LSc) && gone.every(f => !new RegExp('\\b' + f + '\\(').test(LSc)), 'C2: no generator and no call to one is left in the cut layout: ' + gone.filter(f => new RegExp('\\b' + f + '\\(').test(LSc)));
  const kd = /^var KIT_DATA = .*$/m.exec(F.html)[0], subj = c._L().topbar.subject.options;
  fs.writeFileSync(cutF, one(one(F.html.replace(CUT, ''), kd, 'var KIT_DATA = ' + JSON.stringify({ subjects: subj }) + ';'), 'function prepCore()', 'function prepCoreGone()'));
  const FC = K.load(cutF); fs.rmSync(dir, { recursive: true });
  // a canvas that keeps every call and every property set
  const canvas = () => { const ops = [], o = { kitAxes: [] }; return { ops, ctx: new Proxy(o, { get: (t, k) => k === 'measureText' ? s => ({ width: 6 * String(s).length }) : k in t ? t[k] : (...a) => { ops.push([k].concat(a)); }, set: (t, k, v) => { t[k] = v; if (k !== 'kitAxes') ops.push(['=', k, v]); return true; } }) }; };
  const SIZE = { w: 620, h: 340 }, paint = (cc, p) => { const S = cc._S(p.id), k = canvas(), hits = p.draw(k.ctx, { x: 0, y: 0, w: SIZE.w, h: p.contentHeight ? p.contentHeight(S, 600) : SIZE.h }, S, cc._lib().D);
    return { ops: k.ops, axes: k.ctx.kitAxes, hits, legend: p.legend ? p.legend(S) : null, count: p.count ? p.count(S) : null, status: p.status ? p.status(S) : null, lacks: p.pending(S), info: JSON.parse(JSON.stringify(cc._infoParts(p.id)).replace(/; in this frame its ports: [^"]*/g, '')), dis: (p.more || []).map(m => m.options.map(o => !!(o.dis && o.dis(S)))) }; };
  // (b)
  const subjId = subj[0].id, frec = c._S().data.rec[subjId], full = c._results(), part = (o, ks) => { const q = Object.assign({}, o); ks.forEach(k => { delete q[k]; }); return q; };
  const steps = o => Object.assign({ filt: full.filt, ref: full.ref, det: full.det, win: full.win, rates: full.rates, bursts: full.bursts, stats: full.stats, hist: full.hist }, o);
  const empty = {}; Object.keys(full).forEach(k => { empty[k] = {}; });
  const all = ['probe', 'raster', 'trace', 'map', 'stats', 'well', 'checks'];
  // [what is missing, kit.data, the results, the panels it empties, true: their steps' results are there, so "This result" speaks of them]
  const GAPS = [['no data at all', {}, {}, all], ['every step an empty value', {}, empty, all], ['the results without the recording', {}, full, ['probe', 'raster', 'map', 'checks'], true],
    ['no places', { rec: part(frec, ['place']) }, full, ['probe', 'map', 'checks'], true], ['no places before Detection', { rec: part(frec, ['place']) }, {}, ['probe']], ['no voltage', { rec: frec }, {}, ['raster', 'trace', 'map', 'stats', 'well', 'checks']], ['no voltage, refused', { rec: frec, waits: { view: { waiting: false, problem: { line: 'the file is gone' } } } }, {}, ['raster']], ['the voltage of another recording', { rec: frec, view: { subject: 'another', stage: 'raw', t0: 0, t1: 1, n_px: 10, electrodes: [1], min: [[1]], max: [[2]], unit: 'uV' } }, {}, ['raster']],
    ['a voltage without a sample', { rec: frec, blank: true }, {}, ['raster']], ['Detection without its spikes', { rec: frec }, steps({ det: part(full.det, ['trains']) }), ['raster']], ['spike trains without spikes', { rec: Object.assign({}, frec, { kind: 'spikes' }) }, {}, ['raster']],
    ['no traces', { rec: frec }, steps({ win: part(full.win, ['traces']) }), ['trace']], ['no statuses', { rec: frec }, steps({ win: part(full.win, ['status']) }), ['trace', 'map']], ['no rates', { rec: frec }, steps({ rates: {} }), ['map']],
    ['no value of the statistic', { rec: frec }, steps({ rates: { per: {} }, hist: { rule: 'sturges', per: { rate: { n: 0 } } }, stats: { per: ['n', 'rate', 'cv', 'meanIsi', 'burstRate', 'burstFrac', 'burstCount'].reduce((o, k) => { o[k] = { n: 0, pts: [], box: null }; return o; }, {}) } }), ['map', 'well', 'stats']],
    ['no simulated data', { rec: frec, compliance: { state: 'none' } }, full, ['checks']]];
  let nEmpty = 0; GAPS.forEach(([name, d, results, pids, own]) => ['guided', 'author'].forEach(layer => { const cc = FC.mk({ layer }), D = cc._S().data; ['rec', 'activity', 'view', 'compliance', 'metaRows', 'host'].forEach(k => { delete D[k]; }); if (d.waits) D.host = { live: d.waits };
    if (d.rec) { D.rec = {}; D.rec[subjId] = d.rec; } if (d.view) D.view = d.view; if (d.compliance) D.compliance = d.compliance;
    if (d.blank) Object.defineProperty(D, 'view', { configurable: true, get() { const S = cc._S('raster'), u = new Float64Array(552).fill(NaN); return { subject: subjId, stage: 'raw', t0: S.time.a, t1: S.time.b, n_px: 552, electrodes: frec.ids.slice(0, 9), min: Array(9).fill(u), max: Array(9).fill(u), unit: 'uV' }; } });
    cc.setState({ results: { [subjId]: results }, ranWith: {} }); cc._resLatest = null; cc._ranLatest = null; FC.render(cc, 'cut: ' + name);
    pids.forEach(id => { const g = paint(cc, cc._P(id)), q = cc._pend(id), before = id !== 'probe' && id !== 'raster' && id !== 'checks' && !(cc._P(id).step in results); nEmpty++;
      need((before ? q && q.go && /^Not computed yet: run Preprocessing/.test(q.reason) : q && q.reason.length > 10 && !/\d/.test(q.reason) && q.wait === (id === 'raster' && !d.waits && !d.blank && /voltage/.test(name))) && !g.ops.filter(o => ['save', 'restore', '='].indexOf(o[0]) < 0).length && !g.axes.length && (!g.hits || !g.hits.length) && (own || !g.info.some(q => q.head === 'This result' && /\d/.test(JSON.stringify(q.paras)))), 'C2, K-b: ' + name + ' (' + layer + '): ' + id + ' says why it is empty and draws nothing: ' + JSON.stringify(q) + ' ' + g.ops.length + ' calls');
      if (q && q.none) need(cc._status(id).kind === 'notrun' || cc._status(id).kind === 'stale', 'K-b: ' + name + ': ' + id + ' is not green: ' + cc._status(id).kind); });
    need(!(cc._cbErr || []).length, 'C2: ' + name + ' (' + layer + '): no callback error ' + JSON.stringify((cc._cbErr || []).slice(0, 2))); }));
  console.log('C2: ' + nEmpty + ' panels drawn without what they need');
  // (c)
  if (!QUICK) { const A2 = a => ({ state: 'known', ok: true, label: DATA.bank.label, problems: [], rows: [['w_size_s', 0.02, 0.02], ['W', 256, 256], ['electrodes_per_subset', 9, 9], ['gaussian_window_s', 0.04], ['mfr_threshold_hz', 0.1], ['mfr_max_hz', null]].map(q => ({ name: q[0], mine: q[1], bank: q.length > 2 ? q[2] : null, outcome: q.length > 2 ? 'equal' : 'not recorded by the bank' })) }); let nSame = 0; const VIEWS = [{}, { raster: { stage: 'filtered', windows: 'shown' }, map: { stat: 'cv' }, well: { stat: 'burstRate' } }, { raster: { stage: 'referenced' }, map: { mode: 'interp', stat: 'burstCount' }, stats: { dots: 'beyond', compare: 'other' } }, { raster: { as: 'map' } }, { raster: { view: 'raster' } }];
    [[subjId, false], [subjId, true], [subj[1].id, false], [subj[1].id, true]].forEach(([sid, ran]) => { const a = F.mk({ layer: 'author' }); a.setState({ subj: sid }); F.render(a); if (ran) { a._runGo(); a._flush(); }
      const b = FC.mk({ layer: 'author' }), D = b._S().data, A = a._S().data; ['view', 'compliance'].forEach(k => { delete D[k]; }); D.rec = A.rec; D.activity = A.activity; D.metaRows = A.metaRows;
      b.setState({ subj: sid, results: { [sid]: a._results() }, ranWith: { [sid]: a._ranWith() } }); b._resLatest = null; b._ranLatest = null;
      D.compliance = A2(a); 
      VIEWS.forEach((vw, i) => { [a, b].forEach(q => q.setState({ more: vw }));
        // the voltage the cut layout asks for, from the frame's generator: the columns of the 2 ms envelope, in the window, the stage and the electrodes the cut layout publishes
        const S = a._S('raster'), def = DATA.recordings.find(r => r.id === sid); if (def.kind === 'raw') { const q = D.request.view(b._S(), SIZE); need(JSON.stringify(q) === JSON.stringify(A.request.view(a._S(), SIZE)), 'the request is the frame\'s'); if (q) D.view = viewOf(q, ran); }
        a._L().panels.forEach(p => { if (p.step && !(p.step in a._results())) return; const x = JSON.stringify(paint(a, a._P(p.id))), y = JSON.stringify(paint(b, b._P(p.id))); let k = 0; while (k < x.length && x[k] === y[k]) k++; nSame++;
          need(x === y, 'C1: ' + sid + (ran ? ' ran' : ' at rest') + ', view ' + i + ': ' + p.id + ' drawn from its values alone is the frame\'s: ' + x.slice(Math.max(0, k - 40), k + 60) + ' / ' + y.slice(Math.max(0, k - 40), k + 60)); });
        const T1 = a._L().time, T2 = b._L().time; need(JSON.stringify([T1.activity(a._S()), T1.marks(a._S()), a._time()]) === JSON.stringify([T2.activity(b._S()), T2.marks(b._S()), b._time()]), 'C1: ' + sid + ': the navigator'); });
      need(JSON.stringify(a._L().railPages.map(p => p.rows(a._S()))) === JSON.stringify(b._L().railPages.map(p => p.rows(b._S()))), 'C1: ' + sid + ': the Metadata and State pages'); need(!(b._cbErr || []).length, 'C1: no callback error ' + (b._cbErr || [])[0]); });
    console.log('C1: ' + nSame + ' drawings of the cut layout compared with the frame\'s, canvas call for canvas call'); }
  // the answer to a request, computed here with the cores (the stages over the whole recording)
  function viewOf(q, ran) { const BK = 20, rec = rec0, ids = q.electrodes, stage = q.stage, t0 = q.t0, t1 = q.t1, cols = q.n_px, whole = ran && stage === 'referenced';
    const o = Object.assign({}, q, { min: [], max: [], unit: 'uV', noise: whole ? {} : null, thr: whole ? {} : null });
    ids.forEach(e => { const G = rec.ids.filter(q => rec.coords[q][0] === rec.coords[e][0]), key = G[0]; let x;
      if (stage === 'raw') x = B0.voltageSpan(rec, e, 0, rec.n_samples); else { const pr = B0.processSpan(rec, stage === 'referenced' ? G : [e], 0, rec.n_samples, [300, 3000], stage === 'referenced' ? 'median' : 'none').v; x = pr[stage === 'referenced' ? G.indexOf(e) : 0]; }
      const env = B0.envelope(x, 0, 0, x.length, BK), mn = [], mx = [];
      for (let q = 0; q < cols; q++) { const ja = Math.floor((t0 + q / cols * (t1 - t0)) * rec.fs / BK), jb = Math.max(ja + 1, Math.ceil((t0 + (q + 1) / cols * (t1 - t0)) * rec.fs / BK)); mn.push(Math.min(...env.min.slice(ja, jb))); mx.push(Math.max(...env.max.slice(ja, jb))); }
      o.min.push(mn); o.max.push(mx);
      if (whole) { NZ[key] = NZ[key] || B0.noiseLevels(rec, G, [300, 3000], 'median'); o.noise[e] = NZ[key][G.indexOf(e)]; o.thr[e] = -5 * o.noise[e]; } });
    return o; } }
// ---------------------------------------------------------------- (4) the frame follows its engine (commit B, block 98)
{ // the interpolated picture: the layout's own function equals proc_core mapFields (checked against SciPy and NumPy above) bit
  // for bit on square probes, with removed electrodes, smoothed and not; a rectangle is what a square cut out of it would be
  const mapImage = new Function(LS.slice(LS.indexOf('  function mapImage('), LS.indexOf('  function mapVals(')) + '\nreturn mapImage;')(), eq = (a, b) => a.length === b.length && a.every((r, i) => r.length === b[i].length && r.every((v, j) => v === b[i][j]));
  let u = 7, n = 0; const rnd = () => (u = u * 16807 % 2147483647) / 2147483647;
  [2, 5, 12].forEach(P => [0, 0.2, 0.6].forEach(hole => [0, 2.5, 8, 16].forEach(sg => { const G = Array.from({ length: P }, () => Array.from({ length: P }, () => rnd() < hole ? NaN : 10 * rnd())); if (G.flat().every(isNaN)) return; const a = mapImage(G, 8, sg), b = B0.mapFields(G, P, 8, sg); n++; need(eq(a.color, b.color) && eq(a.alpha, b.alpha), 'mapImage equals mapFields: ' + P + ', holes ' + hole + ', sigma ' + sg); })));
  const flat = mapImage([[1, 2, 3, 4], [1, 2, 3, 4]], 8, 0), one = mapImage([[1, 3]], 8, 0); need(flat.color.length === 9 && flat.color[0].length === 25 && flat.color.every(r => r.every((v, j) => Math.abs(v - 1 - j / 8) < 1e-12)) && one.color.length === 1 && one.color[0][4] === 2 && mapImage([[NaN]], 8, 0) === null, 'mapImage on a probe that is not square');
  console.log('mapImage: ' + n + ' fields equal mapFields bit for bit');
  // Detection's own spikes: Filtering alone run again leaves them, and Detection stale; no threshold line then
  const q = F.mk({ layer: 'expert' }); F.render(q); q._runGo(); q._flush(); const R0 = q._results(), t0 = R0.det.trains, S1 = () => q._S('raster'); q.kitSetView('raster', 'stage', 'referenced');
  const legend = () => q._L().panels.find(p => p.id === 'raster').legend(S1()).map(g => g.name); need(legend().indexOf('detection threshold') >= 0, 'the threshold line at the last stage, with Detection current');
  q._setParam('raw_bandpass_hz', '300-5000'); need(legend().indexOf('detection threshold') < 0, 'none once a value under Detection changed'); q.setState({ runSel: { filt: true, ref: false, det: false, win: false, rates: false, bursts: false, stats: false, hist: false } }); q._runGo(); q._flush();
  need(q._results().filt !== R0.filt && q._results().filt.band[1] === 5000 && q._results().det === R0.det && q._stale('det') && q._L().panels.find(p => p.id === 'raster').draw(F.canvas(620, 340).getContext('2d'), { x: 0, y: 0, w: 620, h: 340 }, S1(), q._lib().D).every(h => { const e = +h.id.slice(1), k = t0[e].filter(s => s / rec0.fs >= S1().time.a && s / rec0.fs < S1().time.b).length; return h.text.indexOf(k + ' spikes in the window') > 0; }), 'the spikes shown stay Detection\'s own');
  // before Detection the first nine electrodes, after it (with no subregion) the nine most active
  const z = F.mk({}); F.render(z); const ids9 = () => z._S().data.request.view(z._S(), { w: 400 }).electrodes; need(JSON.stringify(ids9()) === JSON.stringify(rec0.ids.slice(0, 9)), 'P98-3: the first nine before Detection'); z.setState({ runSel: { filt: true, ref: true, det: true, win: false, rates: false, bursts: false, stats: false, hist: false } }); z._runGo(); z._flush();
  const m0 = P0.rates(rec0); need(JSON.stringify(ids9()) === JSON.stringify(rec0.ids.slice().sort((a, b) => m0[b] - m0[a] || a - b).slice(0, 9).sort((a, b) => a - b)), 'the nine most active after it');
  // the problems: the engine's names and lines, every fix takes its problem away
  const PB = [[{ detect_exclude_sweep_ms: 0.05 }, 'The dead time is under one sample', '0.05 ms at 10110.1 Hz, where one sample is 0.0989111 ms', 'refuse', { detect_exclude_sweep_ms: 0.1 }], [{ n_subsets: 16 }, 'The subregions cannot be formed', null, 'refuse', null], [{ window_bins: 1024, w_size_s: 0.05 }, 'No window fits the recording', 'W = 1024 bins, the recording has 600', 'refuse', { window_bins: 592 }],
    [{ burst_max_begin_isi_s: 0.5 }, 'Burst thresholds out of order', 'a > b', 'refuse', { burst_max_begin_isi_s: 0.3 }], [{ w_size_s: 0.01, window_bins: 128, electrodes_per_subset: 4 }, 'The windows differ from the simulated data', 'compared with ' + DATA.bank.label, 'advice', { w_size_s: 0.02, window_bins: 256, electrodes_per_subset: 9 }]];
  PB.forEach(([set, name, line, sev, patch]) => { const x = F.mk({}); F.render(x); Object.keys(set).forEach(k => x._setParam(k, set[k])); const p = x._problems().find(y => y.name === name); need(p && p.severity === sev && (line === null || p.line === line) && p.why && (patch === null || JSON.stringify(p.fixes[0].patch) === JSON.stringify(patch)), 'problem ' + name + ': ' + JSON.stringify(p)); if (p) { Object.keys(p.fixes[0].patch).forEach(k => x._setParam(k, p.fixes[0].patch[k])); need(!x._problems().some(y => y.name === name), 'its fix takes it away: ' + name); } });
  // the compliance: the sentences of export.py compare_with_bank (printed by it for these values)
  const y = F.mk({ layer: 'expert' }); F.render(y); ['w_size_s', 'window_bins', 'electrodes_per_subset'].forEach((k, i) => y._setParam(k, [0.01, 128, 4][i])); const pw = y._problems().find(p => p.name === 'The windows differ from the simulated data').what;
  need(pw === "w_size_s is 0.01 but the simulated bank's sidecar w_size is 0.02 (the value the networks were trained on); electrodes_per_subset is 4 but the simulated bank's sidecar latent_spec.n_e is 9 (the value the networks were trained on); the members' networks have W = 128 samples but the simulated bank's sidecar W is 256 (the window the networks were trained on).", 'the compliance in the engine\'s words: ' + pw);
  need(y._L().panels.find(p => p.id === 'checks').draw(F.canvas(300, 300).getContext('2d'), { x: 0, y: 0, w: 300, h: 300 }, y._S('checks'), y._lib().D).map(h => h.id).join() === 'c:w_size_s,c:W,c:electrodes_per_subset,c:gaussian_window_s,c:mfr_threshold_hz,c:mfr_max_hz', 'its rows are the names of schema.EXTRACTION_VS_BANK_NAMES'); }
// sources ASCII, LF
const src = ['proc_layout.js', 'proc_core.js', 'proc_data.py', 'gen_proc.py', 'proc_check.js', 'processing.tours.json', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
// ---------------------------------------------------------------- (5) the two views (D-327 to D-329, SPEC 106.2)
async function two() { const end = x => { x._flush(); return x; }, X = F.mk({ phase: null, layer: 'guided' }); let R = F.render(X, 'pilot: opened'); const LY = X._L(), P0s = () => X._params();
  need(X._phase() === 'settings' && LY.views.stages.map(g => g.id + ':' + g.steps.join()).join('|') === 'pre:filt,ref,det,win|an:rates,bursts,stats,hist', '106.2: Guided opens in Settings, on two stages');
  const ck = LY.presets.find(p => p.id === 'check'); need(ck.title === 'Preprocessing check' && Object.values(ck.slots).join() === 'probe,raster,trace' && LY.views.stages[0].check === 'check' && LY.views.stages[1].check === 'activity', '106.2: the presets the stages lead to');
  const fill = () => { const p = X._P('probe'), k = []; const ctx = new Proxy({ kitAxes: [] }, { get: (t, q) => q === 'measureText' ? s => ({ width: 6 * String(s).length }) : q in t ? t[q] : () => {}, set: (t, q, v) => { t[q] = v; return true; } }); const h = p.draw(ctx, { x: 0, y: 0, w: 420, h: 400 }, X._S('probe'), X._lib().D); return { h, axes: ctx.kitAxes }; }; X.kitSetPhase('results'); need(!fill().axes.length, '106.2: no rate on the probe before Detection'); X.kitSetPhase('settings');
  end((X._runStage('pre'), X)); need(!('rates' in X._results()) && 'win' in X._results(), '106.2: the preprocessing runs without the analysis'); X.renderVals().setStages[0].open(); R = F.render(X, 'pilot: checked'); need(X._curPreset() === 'check' && R.v.barText === 'Check the electrodes and the subregions.', '106.2: the guide line: ' + R.v.barText);
  const m = P0.rates(rec0), f = fill(); need(f.axes.length === 1 && f.axes[0].y.name === 'firing rate' && f.axes[0].y.unit === 'Hz' && f.h.length === rec0.ids.length && f.h.every(h => h.text.indexOf(' \u00b7 ' + X._lib().D.fmtx.num(m[+h.id.slice(1)], 2) + ' Hz') > 0), '106.2: every electrode carries its mean firing rate over the recording');
  // a line answers with its subregion, and selects its electrodes
  const W0 = X._results().win, tr = X._P('trace'), hits = X._hits.trace; let bad = 0; hits.forEach(h => { const t = parseFloat(h.text), j = +h.id.slice(1) - 1, k = Math.floor(t / W0.dt), v = parseFloat(h.text.split(', ')[1]); if (!(j >= 0 && j < 9) || Math.min(...[k - 1, k, k + 1].filter(i => i >= 0 && i < W0.K).map(i => Math.abs(W0.traces[j][i] - v))) > 6e-4) bad++; }); need(hits.length > 500 && !bad, '106.2: the smoothed traces answer line by line (' + hits.length + ' places, ' + bad + ' wrong)');
  tr.click('r3', X._kitApi(), {}); need(Object.keys(X._S().sel).sort().join() === W0.subs[2].members.map(e => 'e' + e).sort().join() && tr.count(X._S('trace')) === 'S3 selected', '106.2: a click on a line selects the electrodes of its subregion');
  const acts = id => F.render(X, 'pilot: ' + id).v.panels.find(p => p.id === id).acts, press = (id, t) => acts(id).find(a => a.tour === 'tool-' + id + '-' + t).run();
  need(acts('probe').map(a => a.label).join('|') === 'Exclude the selected|Clear the exclusions' && acts('trace').map(a => a.label + (a.proposed ? ' (proposed)' : '')).join('|') === 'Exclude the selected subregion|Exclude it and form no other (proposed)', '106.2: the tools, in words');
  // the engine's own list, and what it does with it
  press('trace', 'exclude-region'); need(P0s().excluded_electrodes.join() === W0.subs[2].members.slice().sort((a, b) => a - b).join(), '106.2: its electrodes join processing.excluded_electrodes'); R = F.render(X, 'pilot: excluded'); need(X._results().win === W0 && X._stale('win') && !X._stale('det'), '106.2: nothing is computed again by itself; Subregions and windows is out of date, Detection is not');
  need(R.v.barText === '1 setting changed' && (X.renderVals().barInfo({ currentTarget: null }), X.renderVals().barList.map(q => q.t).join('|').indexOf('Electrodes excluded by hand: 9 added here|The next run forms 9 subregions from the electrodes that are left: another takes its place.') === 0), '107: the bar counts it, its list names it and says what the next run does: ' + X.renderVals().barList.map(q => q.t).join(' | '));
  X.kitSetPhase('settings'); need(X.renderVals().setStages[0].list.filter(q => q.on === 'true').map(q => q.tour).join() === 'step-win', '106.2: only what is out of date is ticked'); end((X._runStage('pre'), X)); const W1 = X._results().win, key = s => s.members.join(), others = W0.subs.filter((s, j) => j !== 2).map(key);
  need(W1.subs.length === 9 && others.every(k => W1.subs.some(s => key(s) === k)) && W0.subs[2].members.every(e => W1.status[e] === 'hand' && !W1.subs.some(s => s.members.indexOf(e) >= 0)), '106.2: the other eight subregions stay and another is formed; an excluded electrode is in none');
  X._setParam('n_subsets', 8); end((X._runStage('pre'), X)); need(X._results().win.subs.map(key).join('|') === others.join('|'), '106.2: with one subregion fewer, exactly the other eight');
  // nothing is invented
  need(!LY.params.some(q => /excluded_subregions/.test(q.key)) && X._configText().indexOf('excluded_subregions') < 0 && LY.steps.every(s => !(s.params || []).some(p => !X._par(p))), '106.2: the proposed key is no parameter and is not written'); { const d = LY.panels.find(p => p.id === 'trace').tools.find(t => t.proposed); need(/processing\.excluded_subregions/.test(d.title) && !d.do && !d.sets, '106.2: the proposal names its key and does nothing'); }
  X.kitSetPhase('results'); press('probe', 'unexclude'); need(!P0s().excluded_electrodes.length, '106.2: "Clear the exclusions"'); need(!(X._cbErr || []).length, '106.2: no callback error ' + (X._cbErr || [])[0]);
  // the kit's own: the two views, the host's seam, what the pages need, the page's faults
  const n0 = F.n, nv = await K.views(F); await K.host(F); K.pageNeeds(F); await K.pageFaults(F); console.log('views ' + nv + ', host, pageNeeds and pageFaults ' + (F.n - n0 - nv) + ' checks'); }
two().then(() => process.exit(K.report(F)), e => { console.log('FAIL ' + (e && e.stack || e)); process.exit(1); });
