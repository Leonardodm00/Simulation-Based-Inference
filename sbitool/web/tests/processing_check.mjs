/* processing_check.mjs -- the Processing page in headless Chrome over the real server and a real project (specs/SPEC.md
 * block 98, T98g; block G0: Settings and Results). Started by test_smoke_tool_page_processing.py, which made the project (nothing run in it) and asserts on
 * what this driver saw. Run: node processing_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, other (a second raw recording), trains, free,
 *         tours: [[id, [targets]]], audit, cluster (a folder: "job" is written here with the folder of a job, "job-done" by the
 *         suite when it has run every task of it)}
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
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
  const toSettings = function () { return d.toView('settings'); }, toResults = function () { return d.toView('results'); }, OWN = 'processing.excluded_electrodes_by_recording', DROPPED = 'processing.excluded_subregions_by_recording';
  const main = function () { return ev(function () { return Array.from(document.querySelectorAll('.kt-bdgo.main')).map(function (b) { return b.getAttribute('data-tour'); }); }); };        // the page's one filled button
  const at = function () { return ev(function () { return { hash: location.hash, view: __app.shell.host().kit.state().phase }; }); };
  const held = function (key, want) { return until(function (k, w) { const h = __app.shell.host(), v = k in h.stored ? h.stored[k] : null; return JSON.stringify(v) === JSON.stringify(w) && !h._queue.size && !h._sending; }, key + ' ' + JSON.stringify(want), 15000, key, want); };
  const file = function () { return ev(function () { return __app.shell.api.call('config', 'stored', {}); }); };
  const bar = function () { return ev(function () { const q = document.querySelector('[data-tour="refused-bar"], [data-tour="changed-bar"], [data-tour="guide-line"]'); return q ? { tour: q.getAttribute('data-tour'), text: q.querySelector('.kt-rbt').textContent, buttons: Array.from(q.querySelectorAll('.kt-btn')).map(function (b) { return b.textContent.trim(); }) } : null; }); };
  const withs = function () { return ev(function () { return Array.from(document.querySelectorAll('[data-tour^="change-settings-"]')).map(function (b) { return b.getAttribute('aria-label'); }); }); };
  const window_ = function () { return ev(function () { const W = __app.shell.host().kit.state().results.win; return { status: W.status, subs: W.subs.map(function (q) { return [q.center, q.members]; }), digest: W.digest }; }); };
  const pick = function (ids) { return ev(function (e) { __app.shell.host().kit.select(e.map(function (x) { return 'e' + x; }), 'set'); }, ids); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/processing', { waitUntil: 'load' });
  // ---- a new project opens in Settings: two stages, the second waits
  await ready(); await choose(SUBJ);
  S.opened = Object.assign({ pre: await d.stage('pre'), an: await d.stage('an'), errors: await ev(function () { return __app.shell.host().errors; }) }, await at()); await sleep(900); await shot('settings_new');
  // ---- before a run, Results: the voltage of the first electrodes
  await toResults(); await drawn({ stage: 'raw' });
  S.bare = { at: await at(), view: await ev(volt), probe: await ev(function () { return Array.from(document.querySelectorAll('canvas')).map(function (q) { return q.getAttribute('aria-label') || ''; }).join('\n'); }) }; await shot('bare');
  // ---- a setting changed, and put back
  await d.typeRow('detect_threshold', 6); await held('processing.extraction.detection.detect_threshold', 6); S.set = { row: await d.row('detect_threshold'), file: await file() };
  await click(T('par-default-detect_threshold')); await held('processing.extraction.detection.detect_threshold', null);
  // ---- Run preprocessing, then its results
  S.pre = { ran: await d.runStage('pre') }; Object.assign(S.pre, { pre: await d.stage('pre'), an: await d.stage('an') }); await sleep(600); await shot('settings_pre');
  await d.openResults('pre'); await has(['win']); await drawn({}); await sleep(300);
  S.check = Object.assign({ bar: await bar(), withs: await withs(), panels: await ev(function () { return __app.shell.host().store.view.processing; }) }, await at(), { first: await window_() }); await shot('check');
  // ---- looked at: the next stage is the thing to do, also after a reload and after the front page (the kit's item 32)
  await toSettings(); S.seen = { before: await main() }; await page.reload({ waitUntil: 'load' }); await ready(); await toSettings(); S.seen.reloaded = await main(); await toResults(); await has(['win']); S.seen.withs = await withs();
  await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'the front page', 15000); await go('#/processing/settings'); await ready(); S.seen.back = await main(); await d.openResults('pre'); await has(['win']);
  // ---- an electrode, then a subregion left out on the pictures (one subregion of three, so that enough electrodes are left)
  await d.typeRow('n_subsets', 1); await held('processing.extraction.n_subsets', 1); await d.runStage('pre'); await toResults(); await until(function () { return __app.shell.host().kit.state().results.win.subs.length === 1; }, 'one subregion');
  const one = (await window_()).subs[0][1]; S.out = { one: one };
  await pick([one[0]]); await click(T('tool-probe-exclude')); await held(OWN, [one[0]]); await settled({ det: 'done', win: 'stale' }, 'out of date by the exclusion', SUBJ);
  S.out.electrode = { bar: await bar(), file: (await file())[OWN] }; await click(T('bar-info')); await sleep(200); S.out.electrode.list = await text(T('bar-list')); await shot('excluded'); await click(T('bar-list-close'));
  await click(T('bar-change')); await d.toView('settings'); S.out.electrode.stage = await d.stage('pre'); await d.runStage('pre'); await toResults(); await until(function (e) { return __app.shell.host().kit.state().results.win.status[e] === 'hand'; }, 'the electrode left out', 15000, one[0]);
  S.out.after = { bar: await bar(), win: await window_() }; await sleep(300); await shot('excluded_run');
  const next = S.out.after.win.subs[0][1]; await pick(next); await click(T('tool-trace-exclude-region')); const all = [one[0]].concat(next).sort(function (a, b) { return a - b; }); await held(OWN, all); await settled({ win: 'stale' }, 'out of date by the subregion', SUBJ);
  S.out.region = { all: all, bar: await bar(), file: (await file())[OWN] }; await d.runStage('pre'); await toResults(); await until(function (n) { return Object.keys(__app.shell.host().kit.state().results.win.status).filter(function (e) { return __app.shell.host().kit.state().results.win.status[e] === 'hand'; }).length === n; }, 'the subregion left out', 15000, all.length); S.out.region.win = await window_();
  // ---- the other recording has its own list
  await choose(cfg.other); S.out.other = { list: (await d.row('excluded_here')) && await ev(function () { return __app.shell.host().kit.state().params.excluded_here; }), stage: await d.stage('pre') };
  await ev(function () { __app.shell.host().kit.setParam('excluded_here', [7]); }); await held(OWN, [7]); S.out.other.file = (await file())[OWN];
  await choose(SUBJ); S.out.back = { list: await ev(function () { return __app.shell.host().kit.state().params.excluded_here; }), states: await d.states(SUBJ) };
  // ---- as it was: the list emptied where it is written, two subregions
  await d.row('excluded_here'); await click(T('par-default-excluded_here')); await held(OWN, null); S.out.cleared = (await file())[OWN];
  await d.typeRow('n_subsets', 2); await held('processing.extraction.n_subsets', 2); await d.runStage('pre');
  // ---- a subregion discarded: no window of it, the others as they were; taken back
  const lines = function () { return ev(function () { const h = __app.shell.host(), S1 = h.kit.state(), p = h.L.panels.filter(function (q) { return q.id === 'trace'; })[0]; return { legend: p.legend(Object.assign({}, S1, { view: S1.views.trace || {} })).filter(function (g) { return g.form === 'line'; }).map(function (g) { return [g.name, g.color]; }), n: S1.results.win.traces.length, dropped: S1.results.win.dropped, second: Array.from(S1.results.win.traces[S1.results.win.traces.length - 1]) }; }); };
  const formed = async function (n) { await until(function (k) { const W = __app.shell.host().kit.state().results.win; return !!W && W.subs.length === k && !!W.traces; }, n + ' subregions on the page', 20000, n); await sleep(300); return Object.assign(await window_(), await lines()); };
  await toResults(); S.drop = { first: await formed(2) }; const gone = S.drop.first.subs[0];
  await pick(gone[1]); await click(T('tool-trace-drop-region')); await held(DROPPED, [gone[0]]); await settled({ det: 'done', win: 'stale' }, 'out of date by the discard', SUBJ);
  S.drop.bar = await bar(); S.drop.file = (await file())[DROPPED]; await click(T('bar-change')); await toSettings(); S.drop.stage = await d.stage('pre'); await d.runStage('pre'); await toResults(); S.drop.after = await formed(1); S.drop.record = await ev(async function (u) { const r = await __app.shell.api.call('processing', 'read', { subject: u, step: 'win' }); return r.summary; }, SUBJ); await shot('discarded');
  await pick(gone[1]); await click(T('tool-trace-take-back')); await held(DROPPED, null); await settled({ win: 'stale' }, 'out of date by the taking back', SUBJ); S.drop.barBack = await bar(); await d.runStage('pre'); await toResults(); S.drop.back = await formed(2);
  // ---- a tool's write that the server refuses: said in Results, the last value back
  writeFileSync(join(cfg.cluster, 'refuse'), 'refuse\n'); await pick([one[0]]); await click(T('tool-probe-exclude')); await until(function (s) { return !!document.querySelector(s); }, 'the refusal in Results', 15000, T('refused-bar'));
  S.refused = { bar: await bar(), list: await ev(function () { return __app.shell.host().kit.state().params.excluded_here; }), file: (await file())[OWN], states: await d.states(SUBJ) }; await shot('refused'); await click(T('bar-close')); await sleep(200); S.refused.after = await bar(); await pick([]);
  // ---- Run analysis; the eight steps
  await d.runStage('an'); await d.openResults('an'); await quiet(); await has(ALL); await sleep(400);
  S.states = await d.states(SUBJ); S.analysis = Object.assign({ withs: await withs() }, await at()); await click(T('preset-overview')); await sleep(300); S.ran = await ev(look); await drawn({}); await shot('ran');
  await click(T('info-probe')); await sleep(200); S.ran.info = await text(T('info-result')); await page.keyboard.press('Escape');
  await page.reload({ waitUntil: 'load' }); await ready(); await has(ALL); await until(function () { return !!__app.shell.host().kit.state().results.win.traces; }, 'the traces'); S.reloaded = await ev(look); S.reloadedAt = Object.assign({ withs: await withs() }, await at()); await shot('reloaded');
  // ---- the last stage, then another window: the last picture stays until the new one is there
  await ev(function () { __app.shell.host().kit.setView('raster', 'stage', 'referenced'); }); await drawn({ stage: 'referenced' }); await shot('referenced');
  S.moved = { before: await ev(volt) };
  await ev(function () { __app.shell.host().kit.setTime(1, 2); }); await sleep(120);
  S.moved.during = await ev(function (w) { const v = __app.shell.host().data.view; return { wait: eval('(' + w + ')()'), drawn: v && [v.t0, v.t1], busy: /Computing/.test(document.body.textContent) }; }, waits.toString()); await shot('moving');
  await drawn({ t0: 1, t1: 2 }); S.moved.after = await ev(volt); await shot('moved');
  // ---- one parameter makes stale what rests on it, and nothing else; the threshold line goes with Detection
  await d.typeRow('detect_threshold', 7); await settled({ filt: 'done', ref: 'done', det: 'stale', win: 'stale', hist: 'stale' }, 'Detection stale', SUBJ);
  S.stale = await d.states(SUBJ); await toResults(); S.staleBar = await bar(); await until(function () { const v = __app.shell.host().data.view; return !v.thr; }, 'no threshold'); await drawn({}); S.staleThr = (await ev(volt)).thr; await shot('stale');
  await click(T('bar-back')); await settled(every('done'), 'as it was', SUBJ); S.putBack = { bar: await bar(), value: await ev(function () { return __app.shell.host().kit.state().params.detect_threshold; }) }; await toSettings();
  await ev(function () { __app.shell.host().kit.setParam('hist_bins', 'sqrt'); }); await settled({ hist: 'stale', stats: 'done' }, 'the histograms stale', SUBJ); S.bin = await d.states(SUBJ);
  await ev(function () { __app.shell.host().kit.setParam('hist_bins', 'sturges'); }); await settled(every('done'), 'as it was', SUBJ);
  // ---- a refusal and its fix
  await d.typeRow('n_subsets', 9); await held('processing.extraction.n_subsets', 9); await click(T('badge-pre')); await until(function (s) { const e = document.querySelector(s); return e && /cannot be formed/.test(e.textContent); }, 'the problem', 15000, T('set-pop'));
  await d.openProblems();
  S.fixed = { text: await text(T('set-pop')), disabled: await ev(function (s) { return document.querySelector(s).getAttribute('aria-disabled') === 'true'; }, T('stage-foot-pre') + ' .kt-bdgo') }; await shot('problem');
  await ev(function () { const b = Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === 'Use 2 subregions'; })[0]; b.click(); });
  await until(function () { return __app.shell.host().stored['processing.extraction.n_subsets'] === 2; }, 'the fix stored'); await settled(every('done'), 'the fix taken', SUBJ);
  S.fixed.stored = await ev(function () { return __app.shell.host().stored['processing.extraction.n_subsets']; }); S.fixed.left = await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).filter(function (q) { return q.severity === 'refuse'; }).length; }); await ev(function (s) { const b = document.querySelector(s); if (b) b.click(); }, T('set-pop-close')); await toResults();
  // ---- the comparison with the project's bank; the interpolated map, smoothed
  await click(T('settings-open')); await click(T('settings-layer-expert')); await page.keyboard.press('Escape'); await click(T('preset-probemap')); await sleep(600);
  await ev(function () { const k = __app.shell.host().kit; k.setView('map', 'mode', 'interp'); k.setView('map', 'smooth', 60); }); await sleep(400);
  S.bank = { status: null, rows: await ev(function () { return __app.shell.host().data.compliance.rows.map(function (r) { return [r.name, r.outcome]; }); }) }; await click(T('status-checks')); await sleep(200); S.bank.status = await ev(function () { return document.body.textContent; }).then(function (t) { const i = t.indexOf('The windows are cut as'); return i < 0 ? '' : t.slice(i, i + 90); }); await page.keyboard.press('Escape'); await shot('bank');
  await ev(function () { const k = __app.shell.host().kit; k.setView('map', 'mode', 'cells'); k.setView('map', 'smooth', 0); }); await click(T('preset-overview')); await sleep(300);
  // ---- the tours: what each step points at is there
  // no tour changes the project: its settings, its route, its look are the same after all of them, and after one that is left early
  const project = function () { return ev(async function () { const a = __app.shell.api, p = (await a.project()).project; await __app.shell.host().store.saving; return JSON.stringify([await a.call('config', 'stored', {}), p.route, p.settings]); }); };
  S.tours = []; S.kept = { before: await project() };
  for (const [id, targets] of cfg.tours) {
    const seen = []; await click(T('rail-tours')); await click(T('tour-start-' + id)); await sleep(500);
    for (let i = 0; i < targets.length; i++) { seen.push(await ev(function (t) { const e = document.querySelector('[data-tour="' + t + '"]'), r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; }, targets[i])); if (i < targets.length - 1) { if (await ev(function (s) { return !!document.querySelector(s); }, T('tour-do'))) await click(T('tour-do')); await click(T('tour-next')); } await sleep(400); }      // what a step does for the user is done
    S.tours.push([id, seen]); if (await ev(function (s) { return !!document.querySelector(s); }, T('tour-end'))) await click(T('tour-end')); await page.keyboard.press('Escape'); await page.keyboard.press('Escape'); await sleep(200);
  }
  await sleep(500); S.kept.after = await project();
  await click(T('rail-tours')); await click(T('tour-start-exclude')); await sleep(300); for (let i = 0; i < 2; i++) { if (await ev(function (s) { return !!document.querySelector(s); }, T('tour-do'))) await click(T('tour-do')); await click(T('tour-next')); await sleep(300); }
  S.kept.step = await ev(function () { const c = document.querySelector('[data-tour="coach"]'); return { text: c.textContent, does: !!document.querySelector('[data-tour="tour-do"]'), tool: !!document.querySelector('[data-tour="tool-trace-drop-region"]') }; }); await shot('tour_discard'); await click(T('tour-end')); await sleep(500); S.kept.early = await project();
  await pick([]); await toSettings();
  // ---- the cluster: the job of one stage written, run apart (by the suite), its results loaded
  await choose(cfg.other); await d.runStage('pre'); await click(T('route-hpc')); S.cluster = { before: await d.stage('an') };
  await d.press('an'); await until(function (s) { const e = document.querySelector(s); return e && e.textContent.length > 40; }, 'the job\'s text', 20000, T('job-text')); S.cluster.text = await text(T('job-text')); S.cluster.folder = await text(T('job-folder')); await shot('job'); await click(T('set-pop-close'));
  S.cluster.written = Object.assign(await d.stage('an'), { filled: await main(), first: await text(T('stage-foot-an') + ' .kt-bdgo') }); writeFileSync(join(cfg.cluster, 'job'), S.cluster.folder);
  for (const end = Date.now() + 120000; !existsSync(join(cfg.cluster, 'job-done'));) { if (Date.now() > end) throw new Error('the job was not run'); await sleep(100); }
  await click(T('load-an')); await until(function () { const e = document.querySelector('.fd .fd-path'); return e && e.value; }, 'the folder dialog'); S.cluster.offered = await ev(function () { return document.querySelector('.fd .fd-path').value; });
  await until(function () { return !document.querySelector('[data-fd="choose"]').disabled; }, 'the folder to load'); await click('[data-fd="choose"]'); await settled(every('done'), 'the job\'s results', cfg.other); await until(function () { const f = document.querySelector('[data-tour="stage-foot-an"] .kt-bdgo'); return f && f.textContent.trim() === 'Open the results'; }, 'the stage computed');
  S.cluster.loaded = await d.stage('an'); await d.openResults('an'); await has(ALL); S.cluster.withs = await withs(); S.cluster.routes = await ev(function () { const r = __app.shell.host().kit.state().ran, o = {}; Object.keys(r).forEach(function (k) { o[k] = [r[k].route, r[k].at]; }); return o; }); await shot('cluster');
  await toSettings(); await click(T('route-local'));
  // ---- spike trains as given
  await choose(cfg.trains); await d.runStage('pre'); await d.runStage('an'); await quiet(); await toResults(); await has(ALL); await sleep(500);
  S.trains = await ev(function (u) { const h = __app.shell.host(), S1 = h.kit.state(); return { kind: h.data.rec[u].kind, view: h.data.view, raster: S1.results.win.subs[0].members.length }; }, cfg.trains); S.trains.states = await d.states(cfg.trains); await shot('trains');
  // ---- positions that are no lattice: the engine's refusal
  const quiet0 = obs.console.length; await choose(cfg.free); await until(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).some(function (q) { return q.severity === 'refuse'; }); }, 'the refusal');
  await toSettings(); S.free = { disabled: await ev(function (s) { return document.querySelector(s).getAttribute('aria-disabled') === 'true'; }, T('stage-foot-pre') + ' .kt-bdgo'), lines: await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).map(function (q) { return q.line; }); }), raster: null }; await shot('no_grid'); await toResults(); S.free.raster = await ev(icon, 'raster'); await quiet();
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
      if (preset !== 'probemap') continue;                             // and Settings at this size, a step open
      await d.openStep('win'); await sleep(900); await shot('look_' + pal + '_' + size[0] + '_settings'); found = null;
      if (cfg.audit) found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); });
      S.looks.push({ name: 'look_' + pal + '_' + size[0] + '_settings', findings: found }); await toResults();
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
