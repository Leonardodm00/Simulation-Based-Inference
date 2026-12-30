/* diagnostics_check.mjs -- the Network diagnostics page in headless Chrome on the real server (specs/SPEC.md block 100, T100g;
 * block G3: Settings and Results). The Python suite (sbitool/tests/test_smoke_tool_page_diagnostics.py) starts the server, holds
 * the first two loads by files, runs this script and asserts on what it writes.
 *
 * Run: node diagnostics_check.mjs CONFIG.json
 *   CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, samples (the evaluation's folder), hold (a folder:
 *           "inside-<n>" is written when the n-th load has started, "go-<n>" lets it go on), second (a project's folder, or
 *           null), tours: [[id, [targets]]], audit (the render harness's audit.js, or null), cluster (a folder: "job" is written here
 *           with the folder of a job, "job-done" by the suite when it has run every task of it)}
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { launch, observations, sleep, tour as T } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), obs = observations(), S = obs.steps;
let d = null;
const NPE = ['coverage', 'sbc', 'tarp', 'recovery', 'contraction', 'local', 'logprob'], ENC = ['spectrum', 'embedding', 'info'], CHECKS = NPE.concat(ENC), BINS = 'diagnostics.sbc.bins';      // the replicate check needs two windows per network
const all = function (ids, v) { const o = {}; ids.forEach(function (k) { o[k] = v; }); return o; };
async function inside(n) { const end = Date.now() + 30000; while (!existsSync(join(cfg.hold, 'inside-' + n))) { if (Date.now() > end) throw new Error('load ' + n + ' did not start'); await sleep(20); } }
const go = function (n) { writeFileSync(join(cfg.hold, 'go-' + n), 'go\n'); };
const arrived = function (ids) { return d.until(function (k) { const R = __app.shell.host().kit.state().results; return k.every(function (s) { return R[s]; }); }, 'the results of ' + ids, 60000, ids); };
const held = function (key, want) { return d.until(function (k, w) { const h = __app.shell.host(), v = k in h.stored ? h.stored[k] : null; return JSON.stringify(v) === JSON.stringify(w) && !h._queue.size && !h._sending; }, key + ' ' + JSON.stringify(want), 15000, key, want); };
const file = function () { return d.ev(function () { return __app.shell.api.call('config', 'stored', {}); }); };
const refusal = function (there) { return d.until(function (w) { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (p) { return p.severity === 'refuse'; }) === w; }, 'a refusal: ' + there, 15000, there); };
// what the page shows of itself, in the view it is in
const now = function () { return d.ev(function () {
  const h = __app.shell.host(), K = h.kit.state(), txt = function (e) { return e ? e.textContent.replace(/\s+/g, ' ').trim() : null; }, q = function (s) { return document.querySelector(s); }, qa = function (s) { return Array.from(document.querySelectorAll(s)); };
  return { hash: location.hash, view: K.phase, errors: h.errors, results: Object.keys(K.results), problems: h.L.problems(K).map(function (p) { return [p.name, p.severity, p.line]; }), pictures: qa('.kt canvas[aria-label]').map(function (c) { return c.getAttribute('aria-label'); }),
    main: qa('[data-tour="settings-view"] .kt-bdgo.main').map(txt), card: txt(q('[data-tour="card-heldout"]')), cardButtons: qa('[data-tour="card-heldout"] button').map(txt), withs: qa('[data-tour^="change-settings-"]').map(function (b) { return b.getAttribute('aria-label'); }),
    times: qa('[data-tour^="with-stage-"]').map(function (e) { const m = /(\d\d:\d\d)$/.exec(txt(e)); return m ? m[1] : null; }),
    preset: h.store.view.diagnostics && h.store.view.diagnostics.preset, bar: (function (b) { return b && { tour: b.getAttribute('data-tour'), text: txt(b.querySelector('.kt-rbt')), buttons: Array.from(b.querySelectorAll('.kt-btn')).map(txt) }; })(q('[data-tour="changed-bar"], [data-tour="guide-line"]')) }; }); };
// the board: every stage, and the step that holds the card
const board = async function () { await d.toView('settings'); const o = await now(); o.stages = { data: await d.stage('data'), npe: await d.stage('npe'), enc: await d.stage('enc') };
  o.circles = await d.ev(function () { const c = {}; document.querySelectorAll('[data-step]').forEach(function (e) { c[e.getAttribute('data-step')] = [e.querySelector('.kt-bdci').className.replace('kt-bdci ', ''), document.querySelector('[data-tour="row-' + e.getAttribute('data-step') + '"]').getAttribute('aria-label')]; }); return c; }); return o; };
// the step that the card fills, open: its rows and its buttons
const holder = async function () { await d.openStep('heldout'); return d.ev(function () { const e = document.querySelector('[data-step="heldout"]'); return { text: e.textContent.replace(/\s+/g, ' ').trim(), buttons: Array.from(e.querySelectorAll('[data-tour^="cardbtn-"]')).map(function (b) { return [b.getAttribute('data-tour'), b.disabled]; }) }; }); };
// {step: [where it ran, when it ended in ms]} as the host gives it to the page
const ranOf = function () { return d.ev(function () { const r = __app.shell.host().kit.state().ran, o = {}; Object.keys(r).forEach(function (k) { o[k] = [r[k].route, r[k].at]; }); return o; }); };
const statuses = function (ids) { return d.ev(function (k) { return k.map(function (p) { const e = document.querySelector('[data-tour="status-' + p + '"]'); return [p, e && (e.getAttribute('aria-label') || e.title)]; }); }, ids); };
const preset = async function (id) { await d.toView('results'); await d.click(T('preset-' + id)); await sleep(400); };
const audit = async function (name) { let found = null; await d.shot(name);
  if (cfg.audit) { await d.ev(readFileSync(cfg.audit, 'utf8')); found = await d.ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text }; }); }); }
  S.looks.push({ name: name, findings: found }); };
async function choose() {
  await d.until(function () { return !!document.querySelector('.fd .fd-path'); }, 'the folder dialog');
  await d.typeIn('.fd .fd-path', cfg.samples);
  await d.until(function (p) { return document.querySelector('.fd .fd-path').value === p && !document.querySelector('[data-fd="choose"]').disabled; }, 'the folder', 8000, cfg.samples);
  await d.click('[data-fd="choose"]');
}
const values = function () { return d.ev(function () { const R = __app.shell.host().kit.state().results, l = function (a) { return Array.from(a || []); };
  return { ens: R.coverage.ens, counts: R.sbc.per.map(function (q) { return q.counts; }), ecp: R.tarp.random.ecp, q50: l(R.recovery.q50), logq: R.logprob.ens, share: R.spectrum.ev, scores: R.embedding.scores, theta: l(R.heldout.theta), p: R.local.obs.map(function (o) { return o.p; }), eig: R.info.eig, contraction: R.contraction.c }; }); };

async function first() {
  await d.page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/diagnostics', { waitUntil: 'load' });
  // ---- a new project opens in Settings: the first stage's button loads the evaluation, the two others wait
  await d.ready(); await d.settled({ heldout: 'not_run', coverage: 'not_run' }, 'the states'); await sleep(900);
  S.empty = await board(); await d.shot('settings_new'); S.emptyStep = await holder(); await d.shot('settings_new_open');
  await d.toView('results'); await sleep(300); S.emptyResults = await now(); await d.shot('results_new');
  // ---- the stage's button: the folder dialog, the load shown as the step's run; Cancel; again, the page loaded anew meanwhile
  await d.press('data'); await choose(); await inside(1);
  await d.until(function (s) { return !!document.querySelector(s); }, 'Cancel', 8000, T('cancel-data')); await sleep(500);
  S.filling = await board(); S.fillingStep = await holder(); await d.shot('filling');
  await d.press('data'); await sleep(300); S.cancelling = await now(); go(1);
  await d.settled({ heldout: 'not_run' }, 'the load cancelled'); await d.quiet(); S.cancelled = await board();
  await d.press('data'); await choose(); await inside(2);
  await d.page.reload({ waitUntil: 'load' }); await d.ready();
  await d.until(function (s) { return !!document.querySelector(s); }, 'the load shown again', 8000, T('cancel-data')); await sleep(300);
  S.reloadedFilling = await board(); S.reloadedStep = await holder(); await d.shot('filling_reloaded'); go(2);
  await d.settled({ heldout: 'done' }, 'the held-out set'); await arrived(['heldout']); await d.quiet(); await sleep(500);
  S.filled = await board(); S.filledStep = await holder(); await d.shot('settings_filled');
  // ---- a setting changed, and put back
  await d.typeRow('sbc_bins', 12); await held(BINS, 12); S.set = { row: await d.row('sbc_bins'), file: (await file())[BINS] }; await d.shot('settings_sbc');
  await d.click(T('par-default-sbc_bins')); await held(BINS, null); S.set.after = (await file())[BINS] || null;
  // ---- Run NPE, its results; Run encoder, its results
  S.ranNpe = await d.runStage('npe'); await d.quiet(); await sleep(400); S.npe = await board(); await d.shot('settings_npe');
  await d.openResults('npe'); await arrived(NPE); await sleep(400); S.npeResults = await now(); S.flags = await statuses(['coverage', 'tarp', 'sbcgrid']); await d.shot('results_npe');
  await d.click(T('status-coverage')); await sleep(200); S.why = await d.text('.kt-pop'); await d.page.keyboard.press('Escape');
  await d.click(T('info-coverage')); await sleep(200); S.info = await d.text(T('info-result')); await d.page.keyboard.press('Escape');
  // ---- results looked at stay looked at: back from the front page (the tab's store), and after a reload; the times are the records'
  S.looked = { before: (await board()).main }; await d.toView('results'); S.looked.timesBefore = (await now()).times;
  await d.go('#/'); await d.until(function (s) { return !!document.querySelector(s); }, 'the front page', 8000, '.fr'); await d.go('#/diagnostics/settings'); await d.ready(); await arrived(NPE); await sleep(400); S.looked.back = (await board()).main;
  await d.page.reload({ waitUntil: 'load' }); await d.ready(); await d.settled(all(NPE, 'done'), 'after a reload'); await arrived(NPE); await sleep(400); S.looked.reloaded = (await board()).main;
  await d.toView('results'); await sleep(200); S.looked.times = (await now()).times; S.looked.ran = await ranOf();
  S.ranEnc = await d.runStage('enc'); await d.quiet(); await sleep(400); S.enc = await board(); await d.shot('settings_enc');
  await d.openResults('enc'); await arrived(CHECKS); await sleep(400); S.encResults = await now(); await d.shot('results_enc');
  // ---- every preset, in the layer that has them all
  await d.ev(function () { __app.shell.host().kit.patch({ layer: 'author' }); }); await sleep(300); S.presets = {};
  for (const p of await d.ev(function () { return __app.shell.host().L.presets.map(function (q) { return q.id; }); })) { await preset(p); await arrived(CHECKS); await d.until(function () { const h = __app.shell.host(), v = h.store.view.diagnostics.slots, R = h.kit.state().results; return Object.keys(v).every(function (k) { return v[k] !== 'recovery' || R.recovery.q50; }); }, 'the arrays'); await sleep(300); await d.shot('preset_' + p); const q = await now(); S.presets[p] = { pictures: q.pictures, preset: q.preset }; }
  await preset('encoder'); await d.ev(function () { __app.shell.host().kit.setView('embedding', 'by', 'param'); }); await d.until(function () { return !!__app.shell.host().kit.state().results.heldout.theta; }, 'the true parameters'); await sleep(400); await d.shot('by_param');
  // a parameter chosen in the overview: the recovery follows
  await preset('overview'); await d.until(function () { return !!__app.shell.host().kit.state().results.recovery.q50; }, 'the medians'); const told = async function () { await d.click(T('info-recovery')); await sleep(200); const t = await d.text(T('info-result')); await d.page.keyboard.press('Escape'); return t; };
  S.unfocused = await told(); await d.ev(function () { __app.shell.host().kit.select(['par:2'], 'set'); }); await sleep(300); S.focus = await told(); await d.shot('focus'); await d.ev(function () { __app.shell.host().kit.select([], 'set'); });
  await preset('encoder'); await d.until(function () { return !!__app.shell.host().kit.state().results.heldout.theta; }, 'the true parameters'); S.values = await values();
  await d.click(T('rail-model')); await sleep(300); S.model = await d.text(T('page-model')); await d.shot('model'); await d.click(T('sheet-close'));
  // ---- a reload: the same view, the results, what they were computed with
  await preset('overview'); S.before = await now(); await d.page.reload({ waitUntil: 'load' }); await d.ready(); await d.settled(all(CHECKS, 'done'), 'after a reload'); await arrived(CHECKS); await sleep(600);
  S.again = await now(); S.ran = await ranOf(); await d.shot('reloaded'); S.againStages = (await board()).stages;
  // ---- one parameter: only its step is out of date; Results say so; put back; changed again and run
  await d.typeRow('sbc_bins', 16); await held(BINS, 16); await d.settled({ sbc: 'stale', coverage: 'done', local: 'done', heldout: 'done' }, 'SBC alone out of date'); S.stale = await d.states(); S.staleBoard = await board();
  await d.toView('results'); await sleep(300); S.staleBar = (await now()).bar; await d.shot('results_stale'); await d.click(T('bar-back')); await held(BINS, 10); await d.settled({ sbc: 'done' }, 'as it was'); await sleep(200); S.putBack = (await now()).bar;
  await d.typeRow('sbc_bins', 16); await held(BINS, 16); await d.settled({ sbc: 'stale' }, 'out of date'); await d.runStage('npe'); await d.quiet(); S.bins = await d.ev(function () { return __app.shell.host().kit.state().results.sbc.B; });
  // ---- the split that the evaluation cannot serve: the refusal, its fix
  await d.row('split'); await d.click(T('opt-split-1')); await held('diagnostics.heldout.set', 'calibration'); await refusal(true); await sleep(300);
  S.split = await board(); const problems = async function (route) { await d.click(T('route-' + route)); await sleep(200); await d.click(T('badge-npe')); await d.until(function (s) { return !!document.querySelector(s); }, 'the problems', 8000, T('set-pop')); const t = await d.openProblems('Held-out set'); await d.shot('problem_' + route); return t; };
  S.splitCluster = await problems('hpc'); await d.click(T('set-pop-close')); S.splitText = await problems('local');
  await d.ev(function () { Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === 'Use the test split'; })[0].click(); }); await refusal(false); await d.settled(all(CHECKS, 'done'), 'the fix taken'); S.splitFixed = (await file())['diagnostics.heldout.set'];
  await d.ev(function (s) { const b = document.querySelector(s); if (b) b.click(); }, T('set-pop-close'));
  // ---- the tour: what each step points at is there, in the view and the preset the step opens
  S.tours = [];
  for (const [id, targets] of cfg.tours) {
    const seen = []; await d.click(T('rail-tours')); await d.click(T('tour-start-' + id)); await sleep(600);
    for (let i = 0; i < targets.length; i++) { await sleep(400); seen.push(await d.ev(function (t) { const e = document.querySelector('[data-tour="' + t + '"]'), r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; }, targets[i])); if (i === 4) await d.shot('tour'); if (i < targets.length - 1) await d.click(T('tour-next')); }
    S.tours.push([id, seen]); if (await d.ev(function (s) { return !!document.querySelector(s); }, T('tour-end'))) await d.click(T('tour-end')); await d.page.keyboard.press('Escape'); await sleep(200);
  }
  // ---- pictures off the page
  S.export = await d.ev(async function () {
    try {
    const a = __app.shell.api, one = { name: 's', batches: [], contents: ['diagnostics'], formats: { figures: 'png', tables: 'csv', arrays: 'npz' }, with_config: true, with_project_file: false, destination: null };
    await a.call('export', 'save_sets', { sets: [one] });
    const panels = await __app.shell.panels({}), plan = await a.call('export', 'plan', { set: one, panels: panels }), sent = {}, put = a.putUpload;
    const api = Object.assign({}, a, { putUpload: async function (id, name, blob, drawn) { const m = await createImageBitmap(blob), c = new OffscreenCanvas(m.width, m.height), x = c.getContext('2d'); x.drawImage(m, 0, 0); const p = x.getImageData(0, 0, m.width, m.height).data, colours = new Set(); for (let i = 0; i < p.length; i += 4) colours.add(p[i] << 16 | p[i + 1] << 8 | p[i + 2]); sent[name] = { w: m.width, h: m.height, colours: colours.size, drawn: drawn }; return put(id, name, blob, drawn); } });
    const r = await __app.shell.figures({ api: api, plan: plan }), j = await a.follow(await a.start('export', 'write', { set: one, upload: r.upload, panels: panels, plan_digest: plan.digest }));
    return { panels: panels.diagnostics, figures: plan.figures.map(function (f) { return f.name; }), missing: r.missing, sent: sent, state: j.state, error: j.error || null };
    } catch (q) { throw q instanceof Error ? q : new Error('the export: ' + JSON.stringify(q)); }   // a refusal is a plain object
  });
  // ---- palettes and sizes, in both views
  S.looks = []; await d.ev(function () { __app.shell.host().kit.patch({ layer: 'author' }); }); await sleep(300);      // the reload took the project's own layer
  for (const [pal, sizes] of [['forest', [[1440, 900]]], ['teal', [[1440, 900]]], ['olive', [[1440, 900]]], ['rose', [[1440, 900], [1100, 760], [1750, 1245]]]]) {
    await d.ev(function (p) { __app.shell.host().kit.patch({ pal: p }); }, pal);
    for (const z of sizes) {
      await d.page.setViewport({ width: z[0], height: z[1], deviceScaleFactor: 1 });
      for (const p of ['calibration', 'encoder-all']) { await preset(p); await sleep(300); await audit('look_' + pal + '_' + z[0] + '_' + p); }
      for (const s of ['heldout', 'sbc']) { await d.openStep(s); await sleep(700); await audit('look_' + pal + '_' + z[0] + '_settings_' + s); }
    }
  }
  await d.page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 }); await d.toView('results');
  // the drawing time of the heaviest panels on made-up values of real size: 2000 networks, 23 parameters, 20000 windows, 5 networks
  S.times = await d.ev(function () {
    const h = __app.shell.host(), K = h.kit, R = K.state().results, N = 2000, n = 20000, M = 5, p = K.data.model.parameters.length, u = function (k) { return Array.from({ length: k }, Math.random); }, m = function (r, c) { const a = Float64Array.from(u(r * c)); a.shape = [r, c]; return a; };
    K.patch({ results: { _: { recovery: Object.assign({}, R.recovery, { q10: m(N, p), q50: m(N, p), q90: m(N, p), theta: m(N, p) }), logprob: Object.assign({}, R.logprob, { ens: u(n), members: Array.from({ length: M }, function () { return u(n); }) }),
      embedding: Object.assign({}, R.embedding, { scores: Array.from({ length: N }, function () { return u(3); }), cls: Array.from({ length: N }, function (x, i) { return i % R.embedding.classes.length; }) }) } } });
    const out = { networks: N, windows: n, parameters: p }; ['recovery', 'logprob', 'embedding', 'sbcgrid'].forEach(function (q) { const t = []; for (let i = 0; i < 7; i++) { const t0 = performance.now(); const c = K.figure(q, { w: 640, h: 420, scale: 1 }); c.getContext('2d').getImageData(0, 0, 1, 1); t.push(performance.now() - t0); } out[q] = t.sort(function (x, y) { return x - y; })[3]; });
    return out; });
}

// a real bundle: the held-out set sampled here from a bank, what the engine refuses, one fix; the encoder's stage as a job
async function second() {
  await d.go('#/'); await d.until(function (s) { return !!document.querySelector(s); }, 'the front page', 8000, '.fr');
  await d.ev(async function (f) { await __app.shell.api.openProject(f); }, cfg.second);
  await d.page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/diagnostics', { waitUntil: 'load' }); await d.page.reload({ waitUntil: 'load' });
  await d.ready(); await d.settled({ heldout: 'not_run' }, 'the second project'); await sleep(500);
  S.bank = await board(); S.bankStep = await holder(); await d.shot('second_bank');
  await d.click(T('cardbtn-heldout-compute')); await d.settled({ heldout: 'done' }, 'the set computed'); await arrived(['heldout']); await d.quiet();
  await d.until(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (p) { return p.name === 'Draws per observation'; }); }, 'the refusal of the draws'); await sleep(300);
  S.computed = await board(); await d.shot('second_refused'); await d.toView('results'); await sleep(300); S.computedCard = (await now()).card; await d.toView('settings');
  await d.click(T('badge-npe')); await d.until(function (s) { return !!document.querySelector(s); }, 'the problems', 8000, T('set-pop')); S.drawsText = await d.openProblems('Draws per observation');
  S.fix = await d.ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).filter(function (p) { return p.name === 'Draws per observation'; })[0].fixes; });
  await d.ev(function (t) { Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === t; })[0].click(); }, S.fix[0].label); await refusal(false);
  await d.ev(function (s) { const b = document.querySelector(s); if (b) b.click(); }, T('set-pop-close'));
  S.smallNpe = await d.runStage('npe'); await d.quiet();
  // the encoder's stage on the cluster: written, run apart by the suite, its results loaded
  const left = ENC.filter(function (s) { return s !== 'info'; }).concat('replicate'); S.cluster = {};
  await d.click(T('route-hpc')); await sleep(200); S.cluster.before = await d.stage('enc'); await d.press('enc');
  await d.until(function (s) { const e = document.querySelector(s); return e && e.textContent.length > 40; }, 'the job\'s text', 20000, T('job-text')); S.cluster.folder = await d.text(T('job-folder')); await d.shot('job'); await d.click(T('set-pop-close'));
  writeFileSync(join(cfg.cluster, 'job'), S.cluster.folder);
  for (const end = Date.now() + 240000; !existsSync(join(cfg.cluster, 'job-done'));) { if (Date.now() > end) throw new Error('the job was not run'); await sleep(100); }
  await d.click(T('load-enc')); await d.until(function () { const e = document.querySelector('.fd .fd-path'); return e && e.value; }, 'the folder dialog'); await d.until(function () { return !document.querySelector('[data-fd="choose"]').disabled; }, 'the folder to load'); await d.click('[data-fd="choose"]');
  await d.settled(all(left, 'done'), 'the job\'s results'); await arrived(left); await sleep(500); S.cluster.loaded = await d.stage('enc');
  await d.click(T('route-local')); await sleep(200); S.small = await board(); await d.shot('second_ran');
  await d.ev(function () { __app.shell.host().kit.patch({ layer: 'author' }); }); await d.openResults('enc'); await preset('encoder-all'); S.smallResults = await now(); await d.shot('second_results');
}

let code = 0;
try { d = await launch(cfg, obs); await first(); if (cfg.second) await second(); }
catch (err) { obs.error = String(err && err.stack || err); code = 1; }
finally {
  try { obs.appErrors = await d.ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  if (d) await d.end();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
