// node proc_check.js [frame] : the Processing layout checked by the kit's own check (shared/kit/kit_check.js: GD1 to
// GD11, V1, V5.4, V8.1 on this frame), then its own numbers: the cores against their references (the earlier frames'
// cases, kept), and what the panels show against the cores on the frame's own state (V2, V5, V8, V12).
'use strict';
const K = require(__dirname + '/../shared/kit/kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/proc/Processing.dc.html';
const F = K.load(FRAME);
const need = F.need, QUICK = !!process.env.QUICK;
if (!QUICK) K.all(F);
const BENCH = '/home/claude/work/proto/bench/';   // the workbench's references (bench_ref.py): read only
const REF = JSON.parse(fs.readFileSync(BENCH + 'bench_ref.json', 'utf8'));
const DATA = JSON.parse(fs.readFileSync('/home/claude/work/frames_d232/proc/data/proc_data.json', 'utf8'));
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
need(L0.steps.map(s => s.group).join() === 'pre,pre,pre,pre,an,an,an,an' && !L0.topbar.links && L0.stepGroups.every(g => !g.links) && F.code.indexOf('Dynamics.dc.html') >= 0, 'V12.2 / U6: the steps in two groups; Neuronal dynamics reached through the kit\'s Layouts menu, no link of the layout\'s own');
need(L0.steps.map(s => s.name).join('|') === 'Filtering|Referencing|Detection|Subregions and windows|Map|Bursts|Statistics|Histograms', 'V8.2: the checklist in the chain\'s order');
const job = L0.job(['filt', 'det'], c._S()); need(/submits nothing/.test(job.text) && /sbi_export/.test(job.text) && /pipeline\.py submit/.test(job.text), 'V8.2: the job reuses the front page\'s cluster fields and says the frame submits nothing');
// GD7: the keys: every one in the processing section
need(L0.params.every(q => /^processing\./.test(q.key)), 'GD7: every key in the processing section');
// problems: the partition refusal and its fix
const c2 = F.mk({}); F.render(c2); c2._setParam('n_subsets', 16); const pr = c2._problems().find(q => q.id === 'partition');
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
// sources ASCII, LF
const src = ['proc_layout.js', 'proc_core.js', 'proc_data.py', 'gen_proc.py', 'proc_check.js', 'processing.tours.json', 'render/make_scenarios.py'].map(f => fs.readFileSync(__dirname + '/' + f, 'utf8')).join('');
need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
process.exit(K.report(F));
