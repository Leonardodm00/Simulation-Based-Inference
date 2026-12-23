/* diagnostics_check.mjs -- the Network diagnostics page in headless Chrome on the real server (specs/SPEC.md block 100, T100g);
 * the Python suite (sbitool/tests/test_smoke_tool_page_diagnostics.py) starts the server, holds the first two loads by
 * files, runs this script and asserts on what it writes.
 *
 * Run: node diagnostics_check.mjs CONFIG.json
 *   CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, samples (the evaluation's folder), hold (a folder:
 *           "inside-<n>" is written when the n-th load has started, "go-<n>" lets it go on), second (a project's folder, or
 *           null), audit (the render harness's audit.js, or null)}
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { launch, observations, sleep, tour as T } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), obs = observations(), S = obs.steps;
let d = null;
const CHECKS = ['coverage', 'sbc', 'tarp', 'recovery', 'contraction', 'local', 'logprob', 'spectrum', 'embedding', 'info'];
const all = function (ids, v) { const o = {}; ids.forEach(function (k) { o[k] = v; }); return o; };
async function inside(n) { const end = Date.now() + 30000; while (!existsSync(join(cfg.hold, 'inside-' + n))) { if (Date.now() > end) throw new Error('load ' + n + ' did not start'); await sleep(20); } }
const go = function (n) { writeFileSync(join(cfg.hold, 'go-' + n), 'go\n'); };
const arrived = function (ids) { return d.until(function (k) { const R = __app.shell.host().kit.state().results; return k.every(function (s) { return R[s]; }); }, 'the results of ' + ids, 60000, ids); };
// what the page shows of itself
const now = function () { return d.ev(function () {
  const q = function (t) { return document.querySelector('[data-tour="' + t + '"]'); }, h = __app.shell.host(), K = h.kit.state(), txt = function (e) { return e && e.textContent.replace(/\s+/g, ' ').trim(); };
  return { run: q('run-go').disabled, cancel: !!q('run-cancel'), card: txt(q('card-heldout')), load: q('cardbtn-heldout-load').disabled, stepper: Array.from(document.querySelectorAll('[data-tour^="stp-"]')).map(function (e) { return [e.getAttribute('data-tour').slice(4), e.className, e.getAttribute('aria-label')]; }),
    status: txt(q('status-run')), problems: h.L.problems(K).map(function (p) { return [p.name, p.severity, p.line]; }), pictures: Array.from(document.querySelectorAll('.kt canvas[aria-label]')).map(function (c) { return c.getAttribute('aria-label'); }), errors: h.errors, results: Object.keys(K.results) }; }); };
const statuses = function (ids) { return d.ev(function (k) { return k.map(function (p) { const e = document.querySelector('[data-tour="status-' + p + '"]'); return [p, e && (e.getAttribute('aria-label') || e.title)]; }); }, ids); };
const preset = async function (id) { await d.click(T('preset-' + id)); await sleep(400); };
async function load() {
  await d.click(T('cardbtn-heldout-load'));
  await d.until(function () { return !!document.querySelector('.fd .fd-path'); }, 'the folder dialog');
  await d.typeIn('.fd .fd-path', cfg.samples);
  await d.until(function (p) { return document.querySelector('.fd .fd-path').value === p && !document.querySelector('[data-fd="choose"]').disabled; }, 'the folder', 8000, cfg.samples);
  await d.click('[data-fd="choose"]');
}

async function first() {
  await d.page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/diagnostics', { waitUntil: 'load' });
  await d.ready();
  await d.settled({ heldout: 'not_run', coverage: 'not_run' }, 'the states');
  await sleep(300);
  S.empty = await now(); await d.shot('empty');
  await d.click(T('run-open')); await sleep(300); S.emptyPanel = await d.text(T('step-heldout')); await d.shot('empty_panel'); await d.click(T('run-close'));
  // the action on a step that no run can start: shown as its run, cancelled, then done
  await load(); await inside(1);
  await d.until(function (s) { return !!document.querySelector(s); }, 'Cancel', 8000, T('run-cancel')); await sleep(300);
  S.filling = await now(); await d.shot('filling');
  await d.click(T('run-open')); await sleep(300); S.fillingPanel = await d.text(T('step-heldout')); await d.shot('filling_panel'); await d.click(T('run-close'));
  await d.click(T('run-cancel')); await sleep(300); S.cancelling = await now(); go(1);
  await d.settled({ heldout: 'not_run' }, 'the load cancelled'); await d.quiet();
  S.cancelled = await now();
  await load(); await inside(2);
  await d.page.reload({ waitUntil: 'load' }); await d.ready();                       // the load goes on; the new page takes it up
  await d.until(function (s) { return !!document.querySelector(s); }, 'the load shown again', 8000, T('run-cancel'));
  S.reloaded = await now(); await d.click(T('run-open')); await sleep(300); S.reloadedPanel = await d.text(T('step-heldout')); await d.shot('reloaded_panel'); await d.click(T('run-close')); go(2);
  await d.settled({ heldout: 'done' }, 'the held-out set'); await arrived(['heldout']); await d.quiet();
  S.filled = await now(); await d.shot('filled');
  // every step
  await d.click(T('run-go')); await d.settled(all(CHECKS, 'done'), 'every check'); await arrived(CHECKS); await d.quiet(); await sleep(400);
  S.ran = await now(); await d.shot('ran');
  S.flags = await statuses(['coverage', 'sbcgrid']);
  await d.click(T('status-coverage')); await sleep(200); S.why = await d.text('.kt-pop'); await d.page.keyboard.press('Escape');
  await d.ev(function () { __app.shell.host().kit.patch({ layer: 'author' }); }); await sleep(300);
  for (const p of ['calibration', 'networks', 'encoder-all']) { await preset(p); await arrived(CHECKS); await d.shot('preset_' + p); S['preset_' + p] = (await now()).pictures; if (p === 'calibration') S.flags = S.flags.concat(await statuses(['tarp'])); }
  await d.ev(function () { __app.shell.host().kit.setView('embedding', 'by', 'param'); }); await sleep(400); await d.shot('by_param');
  S.values = await d.ev(function () { const R = __app.shell.host().kit.state().results, l = function (a) { return Array.from(a); };
    return { ens: R.coverage.ens, counts: R.sbc.per.map(function (q) { return q.counts; }), ecp: R.tarp.random.ecp, q50: l(R.recovery.q50 || []), logq: R.logprob.ens, share: R.spectrum.ev, scores: R.embedding.scores, theta: l(R.heldout.theta || []), p: R.local.obs.map(function (o) { return o.p; }), eig: R.info.eig }; });
  await d.click(T('rail-model')); await sleep(300); S.model = await d.text(T('page-model')); await d.shot('model'); await d.click(T('sheet-close'));
  await preset('overview'); await d.page.reload({ waitUntil: 'load' }); await d.ready(); await d.settled(all(CHECKS, 'done'), 'after a reload'); await arrived(CHECKS);
  S.again = await now();
  // one parameter: only its step is stale
  await d.ev(function () { return __app.shell.host().kit.setParam('sbc_bins', 16); });
  await d.settled({ sbc: 'stale', coverage: 'done', local: 'done', heldout: 'done' }, 'SBC alone stale'); S.stale = await d.states();
  // the split the evaluation cannot serve
  await d.ev(function () { return __app.shell.host().kit.setParam('split', 'calibration'); });
  await d.until(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (p) { return p.severity === 'refuse'; }); }, 'the refusal'); await sleep(300);
  S.split = await now(); await d.click(T('run-open')); await d.until(function (s) { return !!document.querySelector(s); }, 'the problems', 8000, T('problems')); S.splitText = await d.text(T('problems')); await d.shot('split');
  await d.ev(function () { return __app.shell.host().kit.setParam('split', 'test'); });
  await d.until(function () { const h = __app.shell.host(); return !h.L.problems(h.kit.state()).some(function (p) { return p.severity === 'refuse'; }); }, 'the refusal gone');
  await d.click(T('run-close'));
  await d.click(T('run-go')); await d.settled({ sbc: 'done' }, 'SBC again'); await d.quiet(); S.bins = await d.ev(function () { return __app.shell.host().kit.state().results.sbc.B; });
  // pictures off the page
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
  // palettes and sizes
  S.looks = [];
  for (const [pal, sizes] of [['forest', [[1440, 900]]], ['teal', [[1440, 900]]], ['olive', [[1440, 900]]], ['rose', [[1440, 900], [1100, 760], [1750, 1245]]]]) {
    await d.ev(function (p) { __app.shell.host().kit.patch({ pal: p }); }, pal);
    for (const z of sizes) {
      await d.page.setViewport({ width: z[0], height: z[1], deviceScaleFactor: 1 }); await sleep(600); await d.shot('look_' + pal + '_' + z[0]);
      let found = null;
      if (cfg.audit) { await d.ev(readFileSync(cfg.audit, 'utf8')); found = await d.ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text }; }); }); }
      S.looks.push({ name: pal + '_' + z[0], findings: found });
    }
  }
  await d.page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  // the drawing time of the heaviest panels on made-up values of real size: 2000 networks, 23 parameters, 20000 windows, 5 networks
  S.times = await d.ev(function () {
    const h = __app.shell.host(), K = h.kit, R = K.state().results, N = 2000, n = 20000, M = 5, p = K.data.model.parameters.length, u = function (k) { return Array.from({ length: k }, Math.random); }, m = function (r, c) { const a = Float64Array.from(u(r * c)); a.shape = [r, c]; return a; };
    K.patch({ results: { _: { recovery: Object.assign({}, R.recovery, { q10: m(N, p), q50: m(N, p), q90: m(N, p), theta: m(N, p) }), logprob: Object.assign({}, R.logprob, { ens: u(n), members: Array.from({ length: M }, function () { return u(n); }) }),
      embedding: Object.assign({}, R.embedding, { scores: Array.from({ length: N }, function () { return u(3); }), cls: Array.from({ length: N }, function (x, i) { return i % R.embedding.classes.length; }) }) } } });
    const out = { networks: N, windows: n, parameters: p }; ['recovery', 'logprob', 'embedding', 'sbcgrid'].forEach(function (q) { const t = []; for (let i = 0; i < 7; i++) { const t0 = performance.now(); const c = K.figure(q, { w: 640, h: 420, scale: 1 }); c.getContext('2d').getImageData(0, 0, 1, 1); t.push(performance.now() - t0); } out[q] = t.sort(function (x, y) { return x - y; })[3]; });
    return out; });
}

// a real bundle: the held-out set sampled here from a bank, what the engine refuses, one fix
async function second() {
  await d.go('#/'); await d.until(function (s) { return !!document.querySelector(s); }, 'the front page', 8000, '.fr');
  await d.ev(async function (f) { await __app.shell.api.openProject(f); }, cfg.second);
  await d.page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/diagnostics', { waitUntil: 'load' }); await d.page.reload({ waitUntil: 'load' });
  await d.ready(); await d.settled({ heldout: 'not_run' }, 'the second project');
  S.bank = await now();
  await d.click(T('cardbtn-heldout-compute')); await d.settled({ heldout: 'done' }, 'the set computed'); await arrived(['heldout']); await d.quiet();
  await d.until(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (p) { return p.name === 'Draws per observation'; }); }, 'the refusal of the draws'); await sleep(300);
  S.computed = await now(); await d.click(T('run-open')); await sleep(300); await d.shot('second_refused');
  S.fix = await d.ev(function () { const h = __app.shell.host(), q = h.L.problems(h.kit.state()).filter(function (p) { return p.name === 'Draws per observation'; })[0]; h.kit.setParam('draws', q.fixes[0].patch.draws); return q.fixes; });
  await d.until(function () { const h = __app.shell.host(); return !h.L.problems(h.kit.state()).some(function (p) { return p.severity === 'refuse'; }); }, 'the refusal gone');
  await d.click(T('run-close')); await d.click(T('run-go'));
  await d.settled(all(CHECKS.filter(function (s) { return s !== 'info'; }).concat('replicate'), 'done'), 'the checks of the bank'); await d.quiet(); await sleep(400);
  S.small = await now(); await d.shot('second_ran');
  await d.click(T('run-open')); await sleep(300); S.smallInfo = await d.text(T('step-info')); await d.shot('second_panel');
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
