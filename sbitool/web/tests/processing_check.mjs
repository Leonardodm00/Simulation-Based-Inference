/* processing_check.mjs -- the Processing page in headless Chrome over the real server and a real project (specs/SPEC.md
 * block 98, T98g). Started by test_smoke_tool_page_processing.py, which made the project (nothing run in it) and asserts on
 * what this driver saw. Run: node processing_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, trains, free, tours: [[id, [targets]]], audit}
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
import { launch, observations, sleep, tour as T } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), SUBJ = cfg.subject, obs = observations();
const ALL = ['filt', 'ref', 'det', 'win', 'rates', 'bursts', 'stats', 'hist'], every = function (state) { const o = {}; ALL.forEach(function (s) { o[s] = state; }); return o; };
let d = null;

// in the page: the values behind the panels; the voltage the raster was drawn from; what a panel's icon says
const look = function () {
  const R = __app.shell.host().kit.state().results, rate = {}; Object.keys(R.rates.per).forEach(function (e) { rate[e] = R.rates.per[e].rate; });
  return { rate: rate, traces0: Array.from(R.win.traces[0]), edges: Array.from(R.hist.per.rate.edges), bursts: R.bursts.total, digests: Object.keys(R).sort().map(function (k) { return R[k].digest; }), info: null };
};
const volt = function () { const v = __app.shell.host().data.view; return v && { stage: v.stage, t0: v.t0, t1: v.t1, n_px: v.n_px, electrodes: v.electrodes, min0: Array.from(v.min[0]), thr: v.thr }; };
const icon = function (p) { const e = document.querySelector('[data-tour="status-' + p + '"]'); return e ? e.getAttribute('aria-label') || e.title : null; };
const waits = function () { const h = __app.shell.host(), S = h.kit.state(), p = h.L.panels.filter(function (q) { return q.id === 'raster'; })[0], q = p.pending(Object.assign({}, S, { view: S.views.raster })); return q && (q.wait || null); };

async function run() {
  const S = obs.steps, { page, ev, until, shot, text, click, typeIn, go, ready, settled, quiet, live } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  const drawn = async function (args) { await live('view', args); await until(function () { const h = __app.shell.host(); return !h.data.host.live.view.waiting; }, 'the voltage at rest'); await sleep(200); };
  const choose = async function (u) { await ev(function (v) { const s = document.querySelector('[data-tour="subject"] select, select[data-tour="subject"]') || document.querySelector('.kt select'); s.value = v; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); }, u);
    await until(function (v) { const h = __app.shell.host(); return h.kit.state().subject === v && h.data.rec[v] && h.state('filt', v); }, 'the recording ' + u, 20000, u); await sleep(400); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/processing', { waitUntil: 'load' });
  // ---- before a run: the voltage of the first electrodes
  await ready(); await ev(function (u) { __app.shell.host().kit.patch({ subj: u }); }, SUBJ); await drawn({ stage: 'raw' });
  S.bare = { errors: await ev(function () { return __app.shell.host().errors; }), view: await ev(volt), probe: await ev(function () { return Array.from(document.querySelectorAll('canvas')).map(function (q) { return q.getAttribute('aria-label') || ''; }).join('\n'); }) }; await shot('bare');
  // ---- Run: the eight steps
  await click(T('run-go')); await settled(every('done'), 'the run', SUBJ); await quiet(); await has(ALL); await sleep(400);
  S.states = await d.states(SUBJ); S.ran = await ev(look); await drawn({}); await shot('ran');
  await click(T('info-probe')); await sleep(200); S.ran.info = await text(T('info-result')); await page.keyboard.press('Escape');
  await page.reload({ waitUntil: 'load' }); await ready(); await has(ALL); await until(function () { return !!__app.shell.host().kit.state().results.win.traces; }, 'the traces'); S.reloaded = await ev(look);
  // ---- the last stage, then another window: the last picture stays until the new one is there
  await ev(function () { __app.shell.host().kit.setView('raster', 'stage', 'referenced'); }); await drawn({ stage: 'referenced' }); await shot('referenced');
  S.moved = { before: await ev(volt) };
  await ev(function () { __app.shell.host().kit.setTime(1, 2); }); await sleep(120);
  S.moved.during = await ev(function (w) { const v = __app.shell.host().data.view; return { wait: eval('(' + w + ')()'), drawn: v && [v.t0, v.t1], busy: /Computing/.test(document.body.textContent) }; }, waits.toString()); await shot('moving');
  await drawn({ t0: 1, t1: 2 }); S.moved.after = await ev(volt); await shot('moved');
  // ---- one parameter makes stale what rests on it, and nothing else; the threshold line goes with Detection
  await click(T('params-raster')); await typeIn('#kt-par-detect_threshold .kt-num', 7); await settled({ filt: 'done', ref: 'done', det: 'stale', win: 'stale', hist: 'stale' }, 'Detection stale', SUBJ);
  S.stale = await d.states(SUBJ); await until(function () { const v = __app.shell.host().data.view; return !v.thr; }, 'no threshold'); await drawn({}); S.staleThr = (await ev(volt)).thr; await shot('stale');
  await typeIn('#kt-par-detect_threshold .kt-num', 5); await settled(every('done'), 'as it was', SUBJ); await click(T('pop-close'));
  await ev(function () { __app.shell.host().kit.setParam('hist_bins', 'sqrt'); }); await settled({ hist: 'stale', stats: 'done' }, 'the histograms stale', SUBJ); S.bin = await d.states(SUBJ);
  await ev(function () { __app.shell.host().kit.setParam('hist_bins', 'sturges'); }); await settled(every('done'), 'as it was', SUBJ);
  // ---- a refusal and its fix
  await click(T('params-probe')); await typeIn('#kt-par-n_subsets .kt-num', 9); await until(function () { return __app.shell.host().stored['processing.extraction.n_subsets'] === 9; }, 'nine stored'); await click(T('pop-close')); await click(T('run-open')); await until(function (s) { const e = document.querySelector(s); return e && /cannot be formed/.test(e.textContent); }, 'the problem', 15000, T('problems'));
  await d.openProblems();
  S.fixed = { text: await text(T('problems')), disabled: await ev(function (s) { return document.querySelector(s).disabled; }, T('run-go')) }; await shot('problem');
  await ev(function () { const b = Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === 'Use 2 subregions'; })[0]; b.click(); });
  await until(function () { return __app.shell.host().stored['processing.extraction.n_subsets'] === 2; }, 'the fix stored'); await settled(every('done'), 'the fix taken', SUBJ);
  S.fixed.stored = await ev(function () { return __app.shell.host().stored['processing.extraction.n_subsets']; }); S.fixed.left = await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).filter(function (q) { return q.severity === 'refuse'; }).length; }); await click(T('run-close'));
  // ---- the comparison with the project's bank; the interpolated map, smoothed
  await click(T('settings-open')); await click(T('settings-layer-expert')); await page.keyboard.press('Escape'); await click(T('preset-probemap')); await sleep(600);
  await ev(function () { const k = __app.shell.host().kit; k.setView('map', 'mode', 'interp'); k.setView('map', 'smooth', 60); }); await sleep(400);
  S.bank = { status: null, rows: await ev(function () { return __app.shell.host().data.compliance.rows.map(function (r) { return [r.name, r.outcome]; }); }) }; await click(T('status-checks')); await sleep(200); S.bank.status = await ev(function () { return document.body.textContent; }).then(function (t) { const i = t.indexOf('The windows are cut as'); return i < 0 ? '' : t.slice(i, i + 90); }); await page.keyboard.press('Escape'); await shot('bank');
  await ev(function () { const k = __app.shell.host().kit; k.setView('map', 'mode', 'cells'); k.setView('map', 'smooth', 0); }); await click(T('preset-overview')); await sleep(300);
  // ---- the tours: what each step points at is there
  S.tours = [];
  for (const [id, targets] of cfg.tours) {
    const seen = []; await click(T('rail-tours')); await click(T('tour-start-' + id)); await sleep(500);
    for (let i = 0; i < targets.length; i++) { seen.push(await ev(function (t) { const e = document.querySelector('[data-tour="' + t + '"]'), r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; }, targets[i])); if (i < targets.length - 1) await click(T('tour-next')); await sleep(400); }
    S.tours.push([id, seen]); if (await ev(function (s) { return !!document.querySelector(s); }, T('tour-end'))) await click(T('tour-end')); await page.keyboard.press('Escape'); await page.keyboard.press('Escape'); await sleep(200);
  }
  await ev(function () { const e = document.querySelector('[data-tour="route-local"]'); if (e) e.click(); });
  // ---- spike trains as given
  await choose(cfg.trains); await click(T('run-go')); await settled(every('done'), 'the trains\' run', cfg.trains); await quiet(); await has(ALL); await sleep(500);
  S.trains = await ev(function (u) { const h = __app.shell.host(), S1 = h.kit.state(); return { kind: h.data.rec[u].kind, view: h.data.view, raster: S1.results.win.subs[0].members.length }; }, cfg.trains); S.trains.states = await d.states(cfg.trains); await shot('trains');
  // ---- positions that are no lattice: the engine's refusal
  const quiet0 = obs.console.length; await choose(cfg.free); await until(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal');
  S.free = { disabled: await ev(function (s) { return document.querySelector(s).disabled; }, T('run-go')), lines: await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).map(function (q) { return q.line; }); }), raster: await ev(icon, 'raster') }; await shot('no_grid'); await quiet();
  await choose(SUBJ); S.free.console = [quiet0, obs.console.length]; await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'the front page', 15000);
  // ---- pictures of an export, from the records and the voltage read for them
  S.picture = await ev(async function (u) {
    const all = await __app.shell.panels({ subject: u }), a = __app.shell.api, sent = {}, api = Object.assign({}, a, { newUpload: async function () { return 'none'; }, putUpload: async function (id, name, blob, from) { const m = await createImageBitmap(blob), c = new OffscreenCanvas(m.width, m.height), x = c.getContext('2d'); x.drawImage(m, 0, 0);
      const q = x.getImageData(0, 0, m.width, m.height).data, n = new Map(); for (let i = 0; i < q.length; i += 4) { const k = q[i] << 16 | q[i + 1] << 8 | q[i + 2]; n.set(k, (n.get(k) || 0) + 1); } sent[name] = { w: m.width, h: m.height, colours: n.size, ink: q.length / 4 - Math.max.apply(null, Array.from(n.values())), drawn: from }; } });
    const r = await __app.shell.figures({ api: api, plan: { figures: ['raster', 'map', 'stats'].map(function (p) { return { name: p, layout: 'processing', subject: u, panel: p, digests: {} }; }) } });
    return { panels: all.processing, sent: sent, missing: r.missing };
  }, SUBJ);
  // ---- the looks
  S.looks = [];
  for (const pal of ['forest', 'teal', 'rose', 'olive']) {
    await ev(function (p) { return __app.shell.api.call('project', 'set_settings', { changes: { palette: p, layer: 'standard' } }); }, pal);
    await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000);
    await go('#/processing'); await ready(); await has(ALL); await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) for (const preset of ['overview', 'activity', 'summaries', 'probemap']) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 }); await click(T('preset-' + preset)); await sleep(400); await until(function () { return !__app.shell.host().data.host.live.view.waiting; }, 'the voltage at rest', 20000); await sleep(400);
      const name = 'look_' + pal + '_' + size[0] + '_' + preset; await shot(name); let found = null;
      if (cfg.audit) { await page.evaluate(readFileSync(cfg.audit, 'utf8')); found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); }
      S.looks.push({ name: name, findings: found });
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }
  // ---- the drawing time on synthetic values of real size: 1000 electrodes, 300 s (this page is left at once)
  S.times = await ev(async function (u) {
    const h = __app.shell.host(), E = 1000, K = 15000, L = 300, D = h.data, P0 = h.kit.state(), out = {}, R0 = P0.results, fs = 20000;
    let seed = 1; const rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }, ids = Array.from({ length: E }, function (x, i) { return i; }), of = function (f) { const o = {}; ids.forEach(function (e) { o[e] = f(e); }); return o; };
    const trains = of(function () { return Float64Array.from({ length: 1500 }, function () { return Math.floor(rnd() * L * fs); }).sort(); }), rate = of(function () { return 1 + 9 * rnd(); }), status = of(function (e) { return e % 7 ? 'ok' : 'below'; });
    D.rec[u] = { T: L, fs: fs, ids: ids, kind: 'raw', place: of(function (e) { return [Math.floor(e / 40), e % 40]; }), pitch_um: 60, rate: rate, trains: null };
    const W = { rec: u, digest: 'a', status: status, subs: Array.from({ length: 9 }, function (x, j) { return { center: j * 20 + 1, members: ids.slice(j * 20 + 1, j * 20 + 7), mean_mfr: 5 }; }), none: 900, K: K, dt: 0.02, W: 256, starts: Array.from({ length: 58 }, function (x, j) { return j * 256; }), traces: Array.from({ length: 9 }, function () { return Float32Array.from({ length: K }, rnd); }), err: null };
    const ok = ids.filter(function (e) { return status[e] === 'ok'; }), box = { n: ok.length, q1: 3, med: 5, q3: 7, whislo: 1, whishi: 10, min: 1, max: 10, n_fliers: 0 }, stat = {}, hist = {};
    Object.keys(R0.stats.per).forEach(function (k) { stat[k] = { n: ok.length, pts: ok.map(function (e) { return { e: e, v: rate[e] }; }), box: box }; hist[k] = { n: ok.length, w: 0.9, med: 5, counts: Array(11).fill(80), edges: Array.from({ length: 12 }, function (x, i) { return i; }), kde: null }; });
    const R = {}; R[u] = Object.assign({}, R0, { det: Object.assign({}, R0.det, { trains: trains, ids: ids, digest: 'b' }), win: W, rates: { rec: u, digest: 'c', per: of(function (e) { return { n: 1500, rate: rate[e], cv: 1, meanIsi: 0.2 }; }) }, bursts: { rec: u, digest: 'd', per: of(function () { return Array.from({ length: 40 }, function (x, i) { return [7 * i, 7 * i + 0.4]; }); }), stats: of(function () { return { burstRate: 8, burstFrac: 0.5, burstCount: 40 }; }), total: 40000 }, stats: { rec: u, digest: 'e', per: stat, other: null, otherName: null }, hist: { rec: u, digest: 'f', rule: 'sturges', per: hist } });
    const ran = {}; ran[u] = P0.ran; const time = {}; time[u] = [0, L]; h.kit.patch({ results: R, ran: ran, time: time }); h.kit.select(ids.map(function (e) { return 'e' + e; }), 'set');
    const rest = function () { return new Promise(function (ok1) { setTimeout(ok1, 300); }); }, value = function (p, o) { return h.kit.state().views[p][o]; }; await rest();
    const n = 832, v = function () { return ids.map(function () { return Float32Array.from({ length: n }, function () { return 100 * rnd() - 50; }); }); };
    const mine = D.view = { subject: u, stage: 'raw', t0: 0, t1: L, n_px: n, electrodes: ids, min: v(), max: v(), unit: 'uV', noise: null, thr: null };
    const pictures = [], first = {}, colours = {}, time1 = function (name, p) { const ms = []; let q = null; for (let i = 0; i < 4; i++) { const a = performance.now(), cv = h.kit.figure(p, { w: 900, h: 520, scale: 1 }); q = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; ms.push(performance.now() - a); }
      const bg = q[0] << 16 | q[1] << 8 | q[2]; let ink = 0; for (let i = 0; i < q.length; i += 4) if ((q[i] << 16 | q[i + 1] << 8 | q[i + 2]) !== bg) ink++; first[name] = ms[0]; colours[name] = ink; out[name] = ms.slice(1).sort(function (a, b) { return a - b; })[1]; };
    ['probe', 'trace', 'map', 'stats', 'well'].forEach(function (p) { time1(p, p); }); time1('voltage of all as a map', 'raster'); h.kit.setView('raster', 'view', 'raster'); await rest(); const v1 = value('raster', 'view'), chosen = Object.keys(h.kit.state().sel || {}).length, known = D.rec[u].ids.length, place = D.rec[u].place, subs = W.subs; D.view = mine; D.rec[u].place = null; W.subs = []; /* a figure has no selection: every electrode is drawn when there is no grid */ pictures.push(h.kit.figure('raster', { w: 900, h: 520, scale: 1 }).toDataURL()); time1('raster of all, 1.5 million spikes', 'raster'); D.rec[u].place = place; W.subs = subs;
    h.kit.setView('map', 'mode', 'interp'); await rest(); h.kit.setView('map', 'smooth', 60); const a0 = performance.now(); await rest(); const v2 = [value('map', 'mode'), value('map', 'smooth')], a = performance.now(); h.kit.figure('map', { w: 900, h: 520, scale: 1 }); out['map interpolated, figure after the page drew it'] = performance.now() - a; out['map interpolated, on the page with a rest of 300 ms'] = a - a0; time1('map interpolated, again', 'map');
    pictures.push(h.kit.figure('map', { w: 900, h: 520, scale: 1 }).toDataURL()); return { pictures: pictures, first: first, ink: colours, ms: out, spikes: 1500 * E, K: K, E: E, applied: [v1].concat(v2), chosen: chosen, known: known, drawn: h.kit.state().results.det.ids.length };
  }, SUBJ);
}

let code = 0;
try { d = await launch(cfg, obs); await run(); } catch (err) { obs.error = String(err && err.stack || err); code = 1; if (d) { try { await d.shot('failed'); } catch (e) { /* the page is gone */ } } }
finally {
  try { obs.appErrors = await d.ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  if (d) await d.end();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
