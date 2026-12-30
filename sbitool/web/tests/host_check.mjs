/* host_check.mjs -- drives the shell and a page built from a frame in headless Chrome against the real server over a
 * real project (specs/SPEC.md block 96); the Python suite (sbitool/tests/test_smoke_tool_kithost.py) builds the page,
 * starts the server, holds the detection by files, runs this script and asserts on what it writes.
 *
 * Run: node host_check.mjs CONFIG.json
 *   CONFIG: {base, token, outdir, out, chrome, userDataDir, puppeteerDir, top (a folder for projects), recordings,
 *            sourceOptions, settings, hold (a folder: "inside-<n>" is written by the server when the n-th detection has
 *            started, "go-<n>" by this script to let it end; "fail" by this script: the next detection fails), audit (the render harness's audit.js, or null)}
 *   Needs puppeteer-core (the render harness's node_modules).
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { launch, observations, sleep, tour as T, unexpected } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = observations(), SUBJ = 'batch1/rec_A';
let d = null, page = null, ev, until, shot, text, click, typeIn, row, openPage, ready, quiet;
const states = function () { return d.states(SUBJ); };
const settled = function (want, what) { return d.settled(want, what, SUBJ); };
async function hold(n) { const end = Date.now() + 20000; while (!existsSync(join(cfg.hold, 'inside-' + n))) { if (Date.now() > end) throw new Error('detection ' + n + ' did not start'); await sleep(20); } }
function go(n) { writeFileSync(join(cfg.hold, 'go-' + n), 'go\n'); }

// how a run is shown: the kit's own way, whoever started it (in Settings)
const shown = async function () { await d.toView('settings'); return ev(function () { const q = function (t) { return document.querySelector('[data-tour="' + t + '"]'); }, h = __app.shell.host(), n = q('notice'), S = h.kit.state(), circle = function (e) { return e.querySelector('.kt-bdci'); };
  return { cancel: !!q('cancel-pre') || !!q('cancel-an'), button: document.querySelector('[data-tour="stage-foot-pre"] .kt-bdgo').textContent.trim(), det: circle(document.querySelector('[data-step="det"]')).className, notice: n && n.textContent, problems: h.L.problems(S).map(function (p) { return [p.name, p.line, p.severity]; }),
    other: h.other && { of: h.other.of, elapsed: h.other.run && h.other.run.elapsed }, steps: Array.from(document.querySelectorAll('[data-step]')).map(function (e) { return [e.getAttribute('data-step'), circle(e).className, circle(e).title]; }), status: q('status-run').textContent.trim(), mine: h._mine.size, running: h.data.host.running }; }); };
const line = function () { return until(function (s) { const e = document.querySelector(s); return e && e.textContent.trim(); }, 'the line after Cancel', 8000, T('cancel-line')); };
const gone = function (t, what) { return until(function (s) { return !document.querySelector(s); }, what, 15000, T(t)); };
const own = async function (id) { await d.row(id); return ev(function (i) { const r = document.getElementById('kt-par-' + i), b = document.querySelector('[data-tour="par-default-' + i + '"]'), e = r.querySelector('.kt-bde.hard[role="alert"]'), t = r.querySelector('.kt-bdd'); return { button: !!b, dot: t.className, title: t.title, value: r.querySelector('.kt-bdf').value, err: e && e.textContent.trim() }; }, id); };
const at = function () { return ev(function () { return { hash: location.hash, entries: history.length, view: __app.shell.host() && __app.shell.host().kit.state().phase }; }); };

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
  await until(function (t) { return document.querySelector('.fd-line').textContent === '' && document.querySelector('.fd-none') && document.querySelector('.fd .fd-path').value === t; }, 'the folder', 8000, cfg.top);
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
    await a.call('project', 'add_source', { kind: 'simulations', path: c.bank, label: 'bank_A' });
    for (const k of Object.keys(c.settings)) await a.call('config', 'set_value', { key: k, value: c.settings[k] });
  }, cfg);

  // ---- Processing, before a run
  await openPage('#/processing');
  await ready();
  await settled({ filt: 'not_run', det: 'not_run', hist: 'not_run' }, 'the states');
  S.openedIn = await at();
  S.opened = await ev(function (s) {
    const h = __app.shell.host(), L = h.L;
    return { subjects: L.topbar.subject.options, n_subsets: L.params.filter(function (q) { return q.id === 'n_subsets'; })[0], values: h.values, params: h.initial().params, listed: L.params.filter(function (q) { return q.id === q.key; }).map(function (q) { return q.key; }), errors: h.errors, unlisted: h.unlisted, bar: !!document.querySelector('.top'),
      links: Array.from(document.querySelectorAll('.kt a[href]')).map(function (a) { return a.getAttribute('href'); }), colour: h.recordings.map(function (r) { return r.subject; }) };
  }, SUBJ);
  await shot('opened');

  // ---- a parameter goes to the file; a refused one comes back into its row
  await d.typeRow('detect_threshold', 6);
  await until(function () { return __app.shell.host().stored['processing.extraction.detection.detect_threshold'] === 6; }, 'the threshold stored');
  await d.typeRow('burst_max_begin_isi_s', 0.5);       // above b = 0.3: in the row's range, refused by the server
  await until(function () { const r = document.getElementById('kt-par-burst_max_begin_isi_s'); return !!(r && r.querySelector('.kt-bde.hard[role="alert"]')); }, 'the refusal in its row');
  S.refused = await row('burst_max_begin_isi_s');
  S.stored = await ev(function () { return __app.shell.api.call('config', 'stored', {}); });
  // the user's own values and the way back: a default that does not fit beside another own value is refused
  const A = 'burst_max_begin_isi_s', B = 'burst_max_end_isi_s', held = function (id, want) { return until(function (k, w) { const s = __app.shell.host().stored; return (k in s ? s[k] : null) === w; }, id + ' ' + want, 8000, 'processing.bursts.' + id.slice(6), want); };
  S.own = { before: await own(B) };
  await d.typeRow(B, 0.6); await held(B, 0.6);
  await d.typeRow(A, 0.5); await held(A, 0.5);
  S.own.set = await own(B);
  await click(T('par-default-' + B));
  await until(function (i) { const r = document.getElementById('kt-par-' + i); return !!r.querySelector('.kt-bde.hard[role="alert"]') && r.querySelector('.kt-bdf').value === '0.6'; }, 'the refused reset in its row', 8000, B);
  S.own.refused = await own(B);
  await shot('own');
  await click(T('par-default-' + A)); await held(A, null);
  await click(T('par-default-' + B)); await held(B, null);
  await d.typeRow(B, 0.31); await held(B, 0.31); await d.typeRow(B, 0.3); await held(B, 0.3);      // the user's own, equal to the default
  S.own.equal = await own(B);
  await click(T('par-default-' + B)); await held(B, null);
  await gone('par-default-' + B, 'the reset gone with the own value');
  S.own.after = await own(B);
  await shot('refused');
  await d.typeRow('detect_threshold', 5);
  await until(function () { return __app.shell.host().stored['processing.extraction.detection.detect_threshold'] === 5; }, 'the threshold back');
  // an engine's refusal of the whole: nine subregions of three electrodes on eight
  await d.typeRow('n_subsets', 9);
  await until(function () { const h = __app.shell.host(); return h.stored['processing.extraction.n_subsets'] === 9; }, 'nine subregions stored');

  // ---- Run the first stage: the steps before the detection, then the detection held inside; the page loaded again meanwhile
  await d.press('pre');
  await hold(1);
  await until(function (s) { return !!document.querySelector(s); }, 'Cancel', 8000, T('cancel-pre'));
  await settled({ filt: 'done', ref: 'done' }, 'the first two steps');
  await sleep(500);
  S.running = { steps: await states(), stage: await d.stage('pre'), run: await ev(function (h) { return __app.shell.host()._mine.size; }) };
  await shot('running');
  await page.reload({ waitUntil: 'load' });
  await ready();
  await settled({ filt: 'done', ref: 'done' }, 'the states after the reload');
  S.reloadedIn = await at();                                          // no view in the address, and two steps have a record
  await d.toView('settings');
  await until(function (s) { return !!document.querySelector(s); }, 'the run shown again', 8000, T('cancel-pre'));
  S.reloaded = Object.assign({ states: await states() }, await shown());
  await shot('reloaded');
  go(1);
  await settled({ det: 'done' }, 'the detection found again');
  await quiet();
  await until(function () { const k = __app.shell.host().kit.state(); return !!k.results.det; }, 'the detection\'s result');
  S.found = await states();
  // ---- the engine's own refusal as the kit's Problem
  await until(function () { return __app.shell.host().L.problems(__app.shell.host().kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal');
  S.problem = { list: await ev(function () { return __app.shell.host().L.problems(__app.shell.host().kit.state()); }), runDisabled: await ev(function (s) { return document.querySelector(s).getAttribute('aria-disabled') === 'true'; }, T('stage-foot-pre') + ' .kt-bdgo') };
  await click(T('badge-pre'));
  await until(function (s) { return !!document.querySelector(s); }, 'the problems of the stage', 8000, T('set-pop') + ' .kt-prh');
  S.problem.text = await text(T('set-pop'));
  await shot('problem');
  await click(T('set-pop-close'));
  await d.typeRow('n_subsets', 2);
  await until(function () { const h = __app.shell.host(); return h.stored['processing.extraction.n_subsets'] === 2 && !h.L.problems(h.kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal gone');
  // ---- the rest of the chain
  await d.runStage('pre');
  S.between = { pre: await d.stage('pre'), an: await d.stage('an') };
  await d.runStage('an');
  await settled({ win: 'done', rates: 'done', bursts: 'done', stats: 'done', hist: 'done' }, 'the whole chain');
  await quiet();
  await d.openResults('an');
  // every electrode, filtered: the voltage the raster panel draws is asked for as the page stands
  await ev(function (s) { const k = __app.shell.host().kit; k.setTime(0, 4); k.setView('raster', 'stage', 'filtered'); k.select(k.data.rec[s].ids.map(function (e) { return 'e' + e; }), 'set'); }, SUBJ);
  await sleep(600);
  S.done = await states();
  S.arrays = await ev(function (s) {
    const h = __app.shell.host(), R = h.kit.state().results, hex = function (a) { return Array.from(new Uint8Array(a.buffer, a.byteOffset, a.byteLength)).map(function (b) { return b.toString(16).padStart(2, '0'); }).join(''); };
    return { traces: R.win.traces.map(hex), rate: R.rates.per, bursts: R.bursts.per, edges: Array.from(R.hist.per.rate.edges), waiting: Object.keys(h.records[s]).map(function (k) { return [k, Object.keys(h.records[s][k].waiting)]; }), cached: h.store.cache.bytes };
  }, SUBJ);
  // what depends on the page's state, and another layout's way to a record (96b): asked again for the new span
  await d.live('view', { t1: 4, stage: 'filtered' });
  const seen = function () {
    const D = __app.shell.host().data, v = D.view, q = D.host.live.view, r = D.detRecord, hex = function (a) { return Array.from(new Uint8Array(a.buffer, a.byteOffset, a.byteLength)).map(function (b) { return b.toString(16).padStart(2, '0'); }).join(''); }, all = function (a) { return a.map(hex).join(''); };
    const h = __app.shell.host(), S = h.kit.state(), z = h.sizes.raster, c = new OffscreenCanvas(z.w, z.h).getContext('2d'), R = S.results;
    const hits = h.L.panels.filter(function (p) { return p.id === 'raster'; })[0].draw(c, { x: 0, y: 0, w: z.w, h: z.h }, Object.assign({}, S, { view: S.views.raster }), h.kit.draw());
    return { args: q.args, problem: q.problem, waiting: q.waiting, size: __app.shell.host().sizes.raster || null, min: v && all(v.min), max: v && all(v.max), shape: v && [v.min.length, v.min[0].length], hits: hits.map(function (k) { return k.id; }), activity: D.activity[S.subject], digests: Object.keys(R).reduce(function (o, k) { o[k] = R[k].digest; return o; }, {}), unit: v && v.unit,
      compliance: D.compliance, det: r && { digest: r.digest, samples: r.arrays.samples.length, waiting: Object.keys(r.waiting) } }; };
  S.live = { first: await ev(seen) };
  // everything on the page, for the kit's own checks on it (host_kit_check.mjs)
  S.recorded = await ev(function () {
    const h = __app.shell.host(), S = h.kit.state(), D = h.data, plain = function (v) { return JSON.parse(JSON.stringify(v, function (k, x) { return ArrayBuffer.isView(x) ? Array.from(x) : x; })); };
    return plain({ subject: S.subject, data: { subjects: D.subjects, rec: D.rec, activity: D.activity, metaRows: D.metaRows, view: D.view, compliance: D.compliance }, project: h.project, results: S.results,
      params: h.L.params.map(function (q) { const o = { id: q.id }; ['kind', 'range', 'step', 'stepOnly', 'default', 'unit', 'none_at', 'fixed', 'options'].forEach(function (k) { if (q[k] !== undefined) o[k] = q[k]; }); return o; }) });
  });
  await shot('done');
  for (const p of ['activity', 'summaries']) { await click(T('preset-' + p)); await sleep(500); await shot('done_' + p); }
  await click(T('preset-overview'));
  await sleep(400);

  // ---- a changed parameter makes the record stale; Cancel says what the server says
  await d.typeRow('detect_threshold', 7);
  await settled({ det: 'stale', win: 'stale' }, 'stale after a change');
  await d.press('pre');
  await hold(2);
  await sleep(450);                                                  // a press just after the start does not cancel
  await click(T('cancel-pre'));
  await until(function (s) { return !!document.querySelector(s); }, 'the line after Cancel', 8000, T('cancel-line'));
  S.cancelled = { line: await text(T('cancel-line')), det: (await states()).det };
  await shot('cancelled');
  await d.toView('results');
  await ev(function () { __app.shell.host().kit.setTime(1, 3); });       // Processing runs: refused, the last answer stays
  await until(function () { const q = __app.shell.host().data.host.live.view; return !q.waiting && !!q.problem; }, 'the live data refused', 8000);
  S.live.busy = await ev(seen);
  await d.toView('settings');
  go(2);
  await until(function (s) { return !document.querySelector(s); }, 'the line gone', 15000, T('cancel-line'));
  await settled({ det: 'stale' }, 'the detection as it was');
  S.cancelled.after = await states();
  await d.toView('results');
  await d.live('view', { t0: 1, t1: 3 });
  S.live.after = await ev(seen);
  // the page loaded again during a run, and the run cancelled from there
  await d.press('pre');
  await hold(3);
  await page.reload({ waitUntil: 'load' });
  await ready();
  S.againIn = await at();
  await until(function (s) { return !!document.querySelector(s); }, 'Cancel after the reload', 8000, T('cancel-pre'));
  S.again = await shown();
  await shot('again');
  await click(T('cancel-pre'));
  S.again.line = await line();
  go(3);
  await gone('cancel-line', 'the line gone after the reload');
  await settled({ det: 'stale' }, 'the detection as it was, after the reload');
  S.again.after = await shown();
  // another tab runs the chain: this page sees it, follows it, and has its results
  const second = await d.browser.newPage();
  await second.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/processing', { waitUntil: 'load' });
  await second.waitForSelector(T('phase-settings'), { timeout: 30000 });
  await second.$eval(T('phase-settings'), function (e) { e.click(); });
  const press2 = async function (stage, step) {                          // its button, once its step is seen out of date
    await second.waitForFunction(function (s, x) { const b = document.querySelector(s), h = __app.shell.host(); return h && b && b.getAttribute('aria-disabled') === 'false' && h.state(x, h.subj) && h.state(x, h.subj).state === 'stale'; }, { timeout: 60000 }, T('run-' + stage), step);
    await second.$eval(T('run-' + stage), function (e) { e.click(); });
  };
  const t0 = Date.now();
  await press2('pre', 'det');
  await hold(4);
  await page.bringToFront();
  await until(function (s) { return !!document.querySelector(s); }, 'the other tab\'s run', 8000, T('cancel-pre'));
  S.second = Object.assign({ ms: Date.now() - t0 }, await shown());
  await shot('second_tab');
  go(4);
  await second.bringToFront();
  await press2('an', 'hist');
  await page.bringToFront();
  await settled({ det: 'done', win: 'done', rates: 'done', bursts: 'done', stats: 'done', hist: 'done' }, 'the other tab\'s chain');
  await quiet();
  const both = function () { return ev(async function (s) {              // the digests of the results on the page, and of the records
    const h = __app.shell.host(), R = h.kit.state().results, page = {}, files = {};
    for (const q of h.steps) { page[q.id] = R[q.id] ? R[q.id].digest : null; files[q.id] = (await __app.shell.api.call('processing', 'read', { subject: s, step: q.id })).digest; }
    return { digests: page, records: files };
  }, SUBJ); };
  let got = await both();
  for (const end = Date.now() + 15000; JSON.stringify(got.digests) !== JSON.stringify(got.records) && Date.now() < end; got = await both()) await sleep(200);
  S.second.after = Object.assign(got, await shown());
  await second.close();
  await d.typeRow('detect_threshold', 5);
  await settled({ det: 'stale', win: 'stale' }, 'stale with the first value again');
  // ---- a step that fails stops its stage and is shown on its row; the steps after it never start
  writeFileSync(join(cfg.hold, 'fail'), 'fail\n');
  await d.runStage('pre');
  S.failed = Object.assign({ states: await states(), stage: await d.stage('pre'), an: await d.stage('an') }, await shown());
  await shot('failed_step');
  await d.runStage('pre'); await d.runStage('an');
  await settled({ det: 'done', win: 'done', rates: 'done', bursts: 'done', stats: 'done', hist: 'done' }, 'the chain with the first value');
  await quiet();
  // a page opened when every step is done
  await page.reload({ waitUntil: 'load' });
  await ready();
  await until(function () { return !!__app.shell.host().kit.state().results.hist; }, 'every result after a reload');
  await sleep(300);
  S.loadedIn = await at();
  S.loaded = Object.assign({ states: await states() }, await shown());
  // ---- the address: written in place when the view is switched, followed when it is changed by hand
  S.address = { settings: await at() };
  await ev(function () { window.__same = __app.shell.host(); });
  await d.toView('results'); S.address.results = await at();
  await openPage('#/processing/settings'); await until(function () { return !!document.querySelector('[data-tour="settings-view"]'); }, 'the view of the changed address');
  S.address.byHand = Object.assign({ same: await ev(function () { return window.__same === __app.shell.host(); }) }, await at());
  await openPage('#/'); await until(function (s) { return !!document.querySelector(s); }, 'the front page between', 15000, '.fr');
  await page.goBack(); await ready(); S.address.back = await at();
  await openPage('#/'); await until(function (s) { return !!document.querySelector(s); }, 'the front page between', 15000, '.fr');
  await openPage('#/processing/nothing'); await ready(); S.address.unknown = Object.assign({ line: await text(T('app-line')), errors: await ev(function () { return __app.errors.length; }) }, await at());
  await d.toView('results');
  await until(function () { return !!__app.shell.host().kit.state().results.hist; }, 'every result');
  await ev(function () { __app.shell.host().kit.setTime(1, 3); });
  await sleep(400);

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
    const all = await __app.shell.panels({ layouts: one.contents }), plan = await a.call('export', 'plan', { set: one, panels: all }), sent = {}, put = a.putUpload;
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
  await ev(function () { const h = __app.shell.host(); if (h) h.setParam('n_subsets', 3).catch(function () {}); });      // unless the page has seen it by itself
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

// what this driver provokes, and what the browser therefore writes into the console by itself
const EXPECTED = [
  { status: 400, path: '/api/project/create', why: 'an empty name' }, { status: 400, path: '/api/call/config/set_value', why: 'a value refused in its row' }, { status: 400, path: '/api/call/config/reset', why: 'a default that does not fit' },
  { status: 401, path: '/api/info', why: 'a wrong key' }, { status: 'net::ERR_INTERNET_DISCONNECTED', path: /^\/api\//, why: 'the server away' },
  { status: 404, path: '/web/pages/embeddings.dc.html', why: 'a layout without a page' },
  { status: 409, path: /^\/api\/call\/processing\/(compliance|metadata|problems)$/, why: 'asked while Processing runs or a view is read: asked again by the host' }, { status: 409, path: '/api/jobs', why: 'a view during a run: asked again' }];
// met or not by the moment at which things happen: another project seen by the page itself or by a change of a value
const MAY = [{ status: 409, path: /^\/api\/(call\/|jobs$)/, why: 'another project was opened' }, { status: 404, path: /^\/api\/jobs\/\d+$/, why: 'a view passed over, gone while it is asked about' }];
let code = 0;
try {
  d = await launch(cfg, obs);
  page = d.page; ev = d.ev; until = d.until; shot = d.shot; text = d.text; click = d.click; typeIn = d.typeIn; row = d.row; openPage = d.go; ready = d.ready; quiet = d.quiet;
  await run();
} catch (err) {
  obs.error = String(err && err.stack || err);
  code = 1;
} finally {
  try { obs.appErrors = await ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  if (d) await d.end();
  const q = unexpected(obs.console, EXPECTED), own = unexpected(q.errors, MAY); obs.unexpected = { errors: own.errors, unused: q.unused };
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
