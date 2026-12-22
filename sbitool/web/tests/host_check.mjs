/* host_check.mjs -- drives the shell and a page built from a frame in headless Chrome against the real server over a
 * real project (specs/SPEC.md block 96); the Python suite (sbitool/tests/test_smoke_tool_kithost.py) builds the page,
 * starts the server, holds the detection by files, runs this script and asserts on what it writes.
 *
 * Run: node host_check.mjs CONFIG.json
 *   CONFIG: {base, token, outdir, out, chrome, userDataDir, puppeteerDir, top (a folder for projects), recordings,
 *            sourceOptions, settings, hold (a folder: "inside-<n>" is written by the server when the n-th detection has
 *            started, "go-<n>" by this script to let it end), audit (the render harness's audit.js, or null)}
 *   Needs puppeteer-core (the render harness's node_modules).
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { console: [], requests: [], failed: [], shots: [], steps: {} };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
const puppeteer = req('puppeteer-core');
const SUBJ = 'batch1/rec_A';

const T = function (t) { return '[data-tour="' + t + '"]'; };
let page = null;
const ev = function (f, ...a) { return page.evaluate(f, ...a); };
async function until(f, what, ms, ...a) {
  const end = Date.now() + (ms || 15000);
  for (;;) {
    let v = null;
    try { v = await ev(f, ...a); } catch (e) { v = null; }
    if (v) return v;
    if (Date.now() > end) { await shot('timeout'); throw new Error('timed out waiting for ' + what); }
    await sleep(40);
  }
}
async function shot(name) { const p = join(cfg.outdir, name + '.png'); await page.screenshot({ path: p }); obs.shots.push(p); return p; }
const text = function (sel) { return ev(function (s) { const e = document.querySelector(s); return e ? e.textContent.trim() : null; }, sel); };
const click = async function (sel) { await page.waitForSelector(sel, { visible: true, timeout: 8000 }); await page.$eval(sel, function (e) { e.click(); }); };
const states = function () { return ev(function (s) { const h = __app.shell.host(); const o = {}; h.steps.forEach(function (q) { const a = h.state(q.id, s); o[q.id] = a && a.state; }); return o; }, SUBJ); };
const settled = function (want, what) { return until(function (s, w) { const h = __app.shell.host(); return !!h && Object.keys(w).every(function (k) { const a = h.state(k, s); return a && a.state === w[k]; }); }, what, 90000, SUBJ, want); };   // the first detection of a process compiles SpikeInterface's code
const quiet = function () { return until(function (sel) { return !document.querySelector(sel); }, 'the page at rest', 20000, T('run-cancel')); };
async function hold(n) { const end = Date.now() + 20000; while (!existsSync(join(cfg.hold, 'inside-' + n))) { if (Date.now() > end) throw new Error('detection ' + n + ' did not start'); await sleep(20); } }
function go(n) { writeFileSync(join(cfg.hold, 'go-' + n), 'go\n'); }
async function typeIn(sel, v) {
  await page.waitForSelector(sel, { visible: true, timeout: 8000 });
  await page.$eval(sel, function (e) { e.focus(); e.select(); });
  await page.keyboard.type(String(v)); await page.keyboard.press('Enter');
}
const row = function (id) { return ev(function (i) { const r = document.getElementById('kt-par-' + i), e = r && r.querySelector('.kt-perr'), n = r && r.querySelector('.kt-num'); return r ? { value: n ? n.value : null, err: e ? e.textContent.trim() : null, focus: r.contains(document.activeElement) } : null; }, id); };
const openPage = function (hash) { return ev(function (h) { location.hash = h; }, hash); };
const ready = function () { return until(function () { return !!(window.__app && __app.shell && __app.shell.ready && __app.shell.host() && document.querySelector('.kt')); }, 'the page', 30000); };

async function run() {
  const S = obs.steps;
  // ---- no project: the front page; a layout's address leads there
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/processing', { waitUntil: 'load' });
  await until(function (s) { return !!document.querySelector(s); }, 'the front page', 15000, '.fr');
  S.front = { hash: await ev(function () { return location.hash; }), at: await text('.fr-at'), links: await ev(function () { return document.querySelectorAll('.fr-list a').length; }) };
  await click(T('fr-new'));
  await typeIn('.fr-form [aria-label="Name"]', '');                  // an empty name is refused
  await until(function () { return !!document.querySelector('.fr-problem').textContent; }, 'the refusal');
  S.front.refused = await text('.fr-problem');
  await click(T('fr-browse'));
  await until(function () { return !!document.querySelector('.fd-item, .fd-none'); }, 'the folder dialog');
  await typeIn('.fd .fd-path', cfg.top);
  await until(function (t) { return document.querySelector('.fd-line').textContent === '' && document.querySelectorAll('.fd-item').length > 0 && document.querySelector('.fd .fd-path').value === t; }, 'the folder', 8000, cfg.top);
  await shot('folders');
  await click('[data-fd="choose"]');
  await until(function (t) { return document.querySelector('.fr-form [aria-label="In the folder"]').value === t; }, 'the chosen folder', 8000, cfg.top);
  await typeIn('.fr-form [aria-label="Name"]', 'prj');
  await until(function () { return document.querySelectorAll('.fr-list a').length > 0; }, 'the project open');
  S.created = { title: await text('.fr h1'), at: await text('.fr-at'), links: await ev(function () { return Array.from(document.querySelectorAll('.fr-list a')).map(function (a) { return a.getAttribute('href'); }); }) };
  await shot('front');
  // ---- a layout without recordings, a layout not built yet
  await openPage('#/processing');
  await until(function (s) { return !!document.querySelector(s); }, 'the line', 15000, T('app-line'));
  S.noRecording = await text(T('app-line') + ' p');
  await openPage('#/embeddings');
  await until(function (s) { const e = document.querySelector(s); return e && /later block/.test(e.textContent); }, 'the line of a page not built', 15000, T('app-line'));
  S.later = await text(T('app-line') + ' p');
  // ---- the project's source and three values, as the front page will set them (block 103)
  await ev(async function (c) {
    const a = __app.shell.api;
    await a.call('project', 'add_source', { kind: 'recordings', path: c.recordings, label: 'batch1', adapter: 'spikeinterface', pattern: 'rec_[AB]', options: c.sourceOptions });
    for (const k of Object.keys(c.settings)) await a.call('config', 'set_value', { key: k, value: c.settings[k] });
  }, cfg);

  // ---- Processing, before a run
  await openPage('#/processing');
  await ready();
  await settled({ filt: 'not_run', det: 'not_run', hist: 'not_run' }, 'the states');
  S.opened = await ev(function (s) {
    const h = __app.shell.host(), L = h.L;
    return { subjects: L.topbar.subject.options, n_subsets: L.params.filter(function (q) { return q.id === 'n_subsets'; })[0], values: h.values, params: h.initial().params, listed: L.params.filter(function (q) { return q.id === q.key; }).map(function (q) { return q.key; }), errors: h.errors, bar: !!document.querySelector('.top'),
      links: Array.from(document.querySelectorAll('.kt a[href]')).map(function (a) { return a.getAttribute('href'); }), colour: h.recordings.map(function (r) { return r.subject; }) };
  }, SUBJ);
  await shot('opened');

  // ---- a parameter goes to the file; a refused one comes back into its row
  await click(T('run-open'));
  await typeIn('#kt-par-detect_threshold .kt-num', 6);
  await until(function () { return __app.shell.host().stored['processing.extraction.detection.detect_threshold'] === 6; }, 'the threshold stored');
  await typeIn('#kt-par-burst_max_begin_isi_s .kt-num', 0.5);       // above b = 0.3: in the row's range, refused by the server
  await until(function () { const r = document.getElementById('kt-par-burst_max_begin_isi_s'); return !!(r && r.querySelector('.kt-perr')); }, 'the refusal in its row');
  S.refused = await row('burst_max_begin_isi_s');
  S.stored = await ev(function () { return __app.shell.api.call('config', 'stored', {}); });
  await shot('refused');
  await typeIn('#kt-par-detect_threshold .kt-num', 5);
  await until(function () { return __app.shell.host().stored['processing.extraction.detection.detect_threshold'] === 5; }, 'the threshold back');
  // an engine's refusal of the whole: nine subregions of three electrodes on eight
  await typeIn('#kt-par-n_subsets .kt-num', 9);
  await until(function () { const h = __app.shell.host(); return h.stored['processing.extraction.n_subsets'] === 9; }, 'nine subregions stored');
  await click(T('run-close'));

  // ---- Run: the steps before the detection, then the detection held inside; the page loaded again meanwhile
  await click(T('run-go'));
  await hold(1);
  await until(function (s) { return !!document.querySelector(s); }, 'Cancel', 8000, T('run-cancel'));
  await settled({ filt: 'done', ref: 'done' }, 'the first two steps');
  await sleep(500);
  S.running = { steps: await states(), stepper: await text(T('run-stepper')), run: await ev(function (h) { return __app.shell.host()._mine.size; }) };
  await shot('running');
  await page.reload({ waitUntil: 'load' });
  await ready();
  await settled({ filt: 'done', ref: 'done' }, 'the states after the reload');
  await until(function (s) { return !!document.querySelector(s); }, 'the notice', 8000, T('notice'));
  S.reloaded = { states: await states(), notice: await text(T('notice')), runDisabled: await ev(function (s) { return document.querySelector(s).disabled; }, T('run-go')), problems: await ev(function () { return __app.shell.host().L.problems(__app.shell.host().kit.state()).map(function (q) { return [q.name, q.line, q.severity]; }); }) };
  await shot('reloaded');
  go(1);
  await settled({ det: 'done' }, 'the detection found again');
  await until(function (s) { return !document.querySelector(s); }, 'the notice gone', 8000, T('notice'));
  await until(function () { const k = __app.shell.host().kit.state(); return !!k.results.det; }, 'the detection\'s result');
  S.found = await states();
  // ---- the engine's own refusal as the kit's Problem
  await until(function () { return __app.shell.host().L.problems(__app.shell.host().kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal');
  S.problem = { list: await ev(function () { return __app.shell.host().L.problems(__app.shell.host().kit.state()); }), runDisabled: await ev(function (s) { return document.querySelector(s).disabled; }, T('run-go')) };
  await click(T('run-open'));
  await until(function (s) { return !!document.querySelector(s); }, 'the problems in the Run panel', 8000, T('problems'));
  S.problem.text = await text(T('problems'));
  await shot('problem');
  await typeIn('#kt-par-n_subsets .kt-num', 2);
  await until(function () { const h = __app.shell.host(); return h.stored['processing.extraction.n_subsets'] === 2 && !h.L.problems(h.kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal gone');
  await click(T('run-close'));
  // ---- the rest of the chain
  await click(T('run-go'));
  await settled({ win: 'done', rates: 'done', bursts: 'done', stats: 'done', hist: 'done' }, 'the whole chain');
  await quiet();
  await ev(function () { __app.shell.host().kit.setTime(0, 4); });
  await sleep(600);
  S.done = await states();
  S.arrays = await ev(function (s) {
    const h = __app.shell.host(), R = h.kit.state().results, hex = function (a) { return Array.from(new Uint8Array(a.buffer, a.byteOffset, a.byteLength)).map(function (b) { return b.toString(16).padStart(2, '0'); }).join(''); };
    return { traces: R.win.traces.map(hex), rate: R.rates.per, bursts: R.bursts.per, edges: Array.from(R.hist.per.rate.edges), waiting: Object.keys(h.records[s]).map(function (k) { return [k, Object.keys(h.records[s][k].waiting)]; }), cached: h.store.cache.bytes };
  }, SUBJ);
  await shot('done');
  for (const p of ['activity', 'summaries']) { await click(T('preset-' + p)); await sleep(500); await shot('done_' + p); }
  await click(T('preset-overview'));
  await sleep(400);

  // ---- a changed parameter makes the record stale; Cancel says what the server says
  await click(T('params-raster'));                                   // the Run panel lists the chosen steps' only
  await typeIn('#kt-par-detect_threshold .kt-num', 7);
  await settled({ det: 'stale', win: 'stale' }, 'stale after a change');
  await click(T('pop-close'));
  await click(T('run-go'));
  await hold(2);
  await click(T('run-cancel'));
  await until(function (s) { return !!document.querySelector(s); }, 'the line after Cancel', 8000, T('cancel-line'));
  S.cancelled = { line: await text(T('cancel-line')), det: (await states()).det };
  await shot('cancelled');
  go(2);
  await until(function (s) { return !document.querySelector(s); }, 'the line gone', 15000, T('cancel-line'));
  await settled({ det: 'stale' }, 'the detection as it was');
  S.cancelled.after = await states();
  await click(T('params-raster'));
  await typeIn('#kt-par-detect_threshold .kt-num', 5);
  await settled({ det: 'done', win: 'done', hist: 'done' }, 'done again with the old value');
  await click(T('pop-close'));

  // ---- a setting, the time and the view are kept
  await click(T('settings-open'));
  await sleep(200);
  await ev(function () { __app.shell.host().changed('explain', true); });
  await ev(function () { return __app.shell.host().store.saving; });
  await page.keyboard.press('Escape');
  await click(T('preset-activity'));
  await sleep(500);
  await openPage('#/');
  await until(function (s) { return !!document.querySelector(s) && !document.querySelector('.kt'); }, 'the front page again', 15000, '.fr');
  await openPage('#/processing');
  await ready();
  await until(function () { return !!__app.shell.host().kit.state().results.hist; }, 'the saved results');
  S.kept = await ev(function () { const h = __app.shell.host(); return { settings: h.settings, view: h.store.view.processing.preset, time: h.store.time, states: h.kit.state().time }; });
  await sleep(400);
  await shot('kept');

  // ---- the pictures of an export
  S.export = await ev(async function () {
    const a = __app.shell.api, one = { name: 's', batches: ['batch1'], contents: ['processing'], formats: { figures: 'png', tables: 'csv', arrays: 'npz' }, with_config: true, with_project_file: false, destination: null };
    await a.call('export', 'save_sets', { sets: [one] });
    const all = await __app.shell.panels({}), plan = await a.call('export', 'plan', { set: one, panels: all }), sent = {}, put = a.putUpload;
    const told = [];
    const api = Object.assign({}, a, { putUpload: async function (id, name, blob, drawn) {
      const b = new Uint8Array(await blob.arrayBuffer()), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b))).map(function (x) { return x.toString(16).padStart(2, '0'); }).join('');
      const m = await createImageBitmap(blob), c = new OffscreenCanvas(m.width, m.height), x = c.getContext('2d'); x.drawImage(m, 0, 0);
      const d = x.getImageData(0, 0, m.width, m.height).data, colours = new Set(); let clear = 0; for (let i = 0; i < d.length; i += 4) { colours.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]); if (d[i + 3] !== 255) clear++; }
      sent[name] = { sha: h, w: m.width, h: m.height, colours: colours.size, clear: clear, drawn: drawn };
      return put(id, name, blob, drawn);
    } });
    const r = await __app.shell.figures({ api: api, plan: plan, onProgress: function (p) { told.push(p.done); } });
    const j = await a.follow(await a.start('export', 'write', { set: one, upload: r.upload, panels: all, plan_digest: plan.digest }));
    return { panels: all, figures: plan.figures.map(function (f) { return f.name; }), problems: plan.problems, r: r, told: told, sent: sent, state: j.state, error: j.error || null, files: j.result };
  });
  // the exported picture and the page's canvas: the same drawing, at the page's size and scale
  S.sameDrawing = await ev(async function () {
    const h = __app.shell.host(), cv = document.querySelector('[data-tour="cv-map"], [data-tour="canvas-map"]') || Array.from(document.querySelectorAll('canvas')).filter(function (c) { return /map/.test(c.getAttribute('data-tour') || c.id || ''); })[0];
    if (!cv) return { none: Array.from(document.querySelectorAll('canvas')).map(function (c) { return c.getAttribute('data-tour') || c.id; }) };
    const k = cv.width / cv.clientWidth, w = cv.clientWidth, h1 = cv.clientHeight, first = h.kit.figure('map', { w: w, h: h1 + 400, scale: k });
    const f = h.kit.figure('map', { w: w, h: 2 * h1 + 400 - first.kitPicture.h, scale: k }), P = f.kitPicture;      // the picture as high as the page's canvas
    const bits = function (src) { const c = document.createElement('canvas'); c.width = cv.width; c.height = cv.height; const x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = getComputedStyle(document.querySelector('.kt')).getPropertyValue('--surface').trim(); x.fillRect(0, 0, c.width, c.height); x.drawImage(src, 0, 0); return x.getImageData(0, 0, c.width, c.height).data; };
    const a = bits(cv), b = bits(f); let differ = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) differ++;
    return { page: [w, h1], picture: P, bytes: a.length, differ: differ, legend: f.kitLegend.map(function (q) { return q.name; }) };
  });

  // ---- palettes and sizes, with the harness's audit
  S.looks = [];
  for (const pal of ['forest', 'teal', 'rose', 'olive']) {
    await ev(function (p) { return __app.shell.api.call('project', 'set_settings', { changes: { palette: p } }); }, pal);
    await openPage('#/'); await until(function (s) { return !!document.querySelector(s); }, 'front', 8000, '.fr');
    await openPage('#/processing'); await ready();
    await until(function () { return !!__app.shell.host().kit.state().results.hist; }, 'the results in ' + pal);
    await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 });
      await sleep(600);
      const name = 'look_' + pal + '_' + size[0];
      await shot(name);
      let found = null;
      if (cfg.audit) {
        await page.evaluate(readFileSync(cfg.audit, 'utf8'));
        found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text }; }); });
      }
      S.looks.push({ name: name, html: await ev(function () { return document.documentElement.className; }), findings: found });
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }

  // ---- the server goes away and comes back
  await page.setOfflineMode(true);
  await until(function () { __app.shell.api.info().catch(function () {}); const e = document.querySelector('[data-tour="notice"]'); return e && /does not answer/.test(e.textContent); }, 'the notice of a server away', 10000);
  S.offline = { notice: await text(T('notice')), runDisabled: null, drawn: await ev(function () { return !!document.querySelector('.kt'); }), problems: await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).map(function (q) { return q.name; }); }) };
  obs.offlineFrom = obs.console.length;
  await page.setOfflineMode(false);
  await until(function () { return !document.querySelector('[data-tour="notice"]'); }, 'the server back', 12000);
  // ---- another tab opens another project
  const tab = await page.browser().newPage();
  await tab.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token), { waitUntil: 'load' });
  await tab.waitForSelector('.fr', { timeout: 15000 });
  await tab.evaluate(async function (top) { await __app.shell.api.createProject({ parent: top, name: 'second' }); }, cfg.top);
  await tab.close();
  await ev(function () { __app.shell.host().setParam('n_subsets', 3).catch(function () {}); });
  await until(function (s) { return !!document.querySelector(s); }, 'the other project said', 8000, T('app-act'));
  S.other = { line: await text(T('app-line') + ' p'), act: await text(T('app-act')) };
  await shot('other');
  await click(T('app-act'));
  await until(function () { const e = document.querySelector('[data-tour="app-line"]'); return e && /lists no recording/.test(e.textContent); }, 'the other project on the same address');
  await click(T('app-act'));
  await until(function () { const h = document.querySelector('.fr h1'); return h && h.textContent === 'second'; }, 'the other project\'s front page');
  S.other.recent = await ev(function () { return Array.from(document.querySelectorAll('[data-tour="fr-recent-open"]')).map(function (b) { return b.firstChild.textContent; }); });
  await shot('second');
  // ---- an address without a valid key
  await ev(function () { sessionStorage.setItem('sbitool.token', 'x'); });
  await page.goto(cfg.base + '/#/', { waitUntil: 'load' });
  await page.reload({ waitUntil: 'load' });
  await until(function () { const e = document.querySelector('.closed, [data-tour="app-line"]'); return e && /key/.test(e.textContent); }, 'the line of a wrong key');
  S.key = await ev(function () { return document.querySelector('.closed, [data-tour="app-line"]').textContent; });
}

let browser = null, code = 0;
try {
  browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--disable-sync',
      '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'] });   // nothing leaves this machine
  page = (await browser.pages())[0] || await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  page.on('console', function (m) { obs.console.push({ type: m.type(), text: m.text(), url: (m.location() || {}).url || '' }); });
  page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e && e.stack || e), url: '' }); });
  page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method(), epoch: r.headers()['x-sbitool-project'] || null }); });
  await run();
} catch (err) {
  obs.error = String(err && err.stack || err);
  code = 1;
} finally {
  try { obs.appErrors = await ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  if (browser) { try { await browser.close(); } catch (e) { obs.closeError = String(e); } }
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
