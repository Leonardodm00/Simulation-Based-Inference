/* embeddings_check.mjs -- the Embeddings page in headless Chrome over the real server and a real project (specs/SPEC.md block
 * 102, T102g; block G5: Settings and Results). Started by test_smoke_tool_page_embeddings.py, which made the project and asserts on what this driver saw.
 * Run: node embeddings_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, other, audit,
 *         tours: [[id, [targets]]], cluster (a folder: "job" is written here with the folder of a job, "job-done" by the suite when it has run it)}
 *
 * Pure ASCII, LF only. */

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, observations, sleep, tour as T } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), SUBJ = cfg.subject, obs = observations(), STEPS = ['load', 'test', 'witness', 'nullmap', 'nbrs'];
let d = null;

// in the page: the numbers it holds, and what its panels say
const look = function () {
  const h = __app.shell.host(), S = h.kit.state(), R = S.results, list = function (a) { return a ? Array.from(a) : null; }, D = h.data;
  return { subject: S.subject, digests: Object.keys(R).reduce(function (o, k) { o[k] = R[k].digest; return o; }, {}), params: S.params,
    load: R.load ? { pca0: list(R.load.spaces.pca.real[0]), tsne: R.load.spaces.tsne.sim.length, held: R.load.spaces.pca.held, rank: R.load.rankSim, T: R.load.T } : null, test: R.test ? { t: R.test.t, pOne: R.test.pOneGroup, pSub: R.test.pSubregionGroups, k: R.test.kFlag } : null, verdict: D.verdict,
    witness: R.witness ? { v: list(R.witness.sp.pca.v), rho: R.witness.sp.pca.rho } : null, nullmap: R.nullmap ? { rel: list(R.nullmap.sp.pca.rel), nNeg: R.nullmap.sp.pca.nNeg } : null, nbrs: R.nbrs ? { nn: R.nbrs.nn[0], ref: R.nbrs.ref } : null,
    theta: D.theta ? D.theta[0].map(list) : null, other: D.other ? { id: D.other.id, pca0: list(D.other.pca[0]), n: D.other.pca.length } : null, marks: h.L.time.marks(S).length, T: S.time.T };
};
const says = function (p) { const e = document.querySelector('[data-tour="status-' + p + '"]'); return e ? e.getAttribute('aria-label') || e.title : null; };

async function run() {
  const S = obs.steps, { page, ev, until, shot, text, click, go, ready, settled, quiet } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  const status = async function (p) { await click(T('status-' + p)); await sleep(200); const t = await ev(function () { const e = document.querySelector('.kt-pop'); return e ? e.textContent : document.body.textContent.slice(0, 200); }); await page.keyboard.press('Escape'); return t; };
  const info = async function (p) { await click(T('info-' + p)); await sleep(200); const t = await text(T('info-result')); await page.keyboard.press('Escape'); return t; };
  const more = function (p, o, v) { return ev(function (a) { __app.shell.host().kit.setView(a[0], a[1], a[2]); }, [p, o, v]); };
  const at = function () { return ev(function () { return { hash: location.hash, view: __app.shell.host().kit.state().phase }; }); }, toResults = function () { return d.toView('results'); };
  const held = function (key, want) { return until(function (k, w) { const h = __app.shell.host(), v = k in h.stored ? h.stored[k] : null; return JSON.stringify(v) === JSON.stringify(w) && !h._queue.size && !h._sending; }, key + ' ' + JSON.stringify(want), 15000, key, want); };
  const file = function () { return ev(function () { return __app.shell.api.call('config', 'stored', {}); }); };
  const bar = function () { return ev(function () { const q = document.querySelector('[data-tour="changed-bar"], [data-tour="guide-line"]'); return q ? { tour: q.getAttribute('data-tour'), text: q.querySelector('.kt-rbt').textContent, buttons: Array.from(q.querySelectorAll('.kt-btn')).map(function (b) { return b.textContent.trim(); }) } : null; }); };
  const withs = function () { return ev(function () { return Array.from(document.querySelectorAll('[data-tour^="change-settings-"]')).map(function (b) { return b.getAttribute('aria-label'); }); }); };
  const filled = function () { return ev(function () { return Array.from(document.querySelectorAll('.kt-bdgo.main')).map(function (b) { return [b.closest('[data-tour^="stage-foot-"]').getAttribute('data-tour').slice(11), b.textContent.trim()]; }); }); };
  const aside = function () { return ev(function () { const h = __app.shell.host(), s = h.kit.state(), p = h.L.panels.filter(function (q) { return q.id === 'path'; })[0], v = p.view(Object.assign({}, s, { view: { space: 'pca', sub: 'all' } })), e = document.querySelector('[data-tour="card-mapview"]') || Array.from(document.querySelectorAll('.kt-crow')).filter(function (q) { return /^Windows/.test(q.textContent.trim()); })[0];
    return { card: e ? e.textContent.trim() : null, paths: v.paths.map(function (q) { return [q.name, q.color]; }), colours: [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (k) { return s.C.subregion(k); }), dropped: s.results.load.dropped, centres: s.results.load.centres }; }); };
  const placed = function () { return ev(function () { return __app.shell.host().L.panels.map(function (p) { return p.id; }).filter(function (p) { const e = document.querySelector('[data-tour="panel-' + p + '"]'), r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; }); }); };
  const choose = async function (u) { await ev(function (v) { const s = document.querySelector('[data-tour="subject"] select, select[data-tour="subject"]') || document.querySelector('.kt select'); s.value = v; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); }, u);
    await until(function (v) { const h = __app.shell.host(); return h.kit.state().subject === v && h.state('load', v); }, 'the recording ' + u, 20000, u); await sleep(400); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/embeddings', { waitUntil: 'load' });
  await ready();
  await ev(function () { return __app.shell.api.call('project', 'set_settings', { changes: { layer: 'expert' } }); }); await page.reload({ waitUntil: 'load' }); await ready(); await sleep(300);
  // ---- a new project opens in Settings: two stages, the second waits
  S.opened = Object.assign({ load: await d.stage('load'), cmp: await d.stage('cmp'), errors: await ev(function () { return __app.shell.host().errors; }) }, await at()); await sleep(900); await shot('settings_new');
  // ---- Results before a run
  await toResults(); await sleep(300);
  S.bare = { at: await at(), look: await ev(look), map: await ev(says, 'map'), pending: await ev(function () { const h = __app.shell.host(), s = h.kit.state(); return h.L.panels.filter(function (p) { return !p.step; }).map(function (p) { const w = p.pending(Object.assign({}, s, { view: s.views[p.id] || {} })); return [p.id, w && w.none]; }); }) };
  await shot('bare');
  // ---- a setting changed, and put back; an advice of the engine, its fix taken
  await d.typeRow('k_nn', 3); await held('embeddings.neighbours.k', 3); S.set = { row: await d.row('k_nn'), file: await file() }; await shot('settings_step');
  await click(T('par-default-k_nn')); await held('embeddings.neighbours.k', null);
  await d.typeRow('B', 50); await held('embeddings.witness.n_null_draws', 50); await click(T('badge-cmp')); await until(function (q) { const e = document.querySelector(q); return e && /Few draws for the threshold/.test(e.textContent); }, 'the advice', 15000, T('set-pop')); await d.openProblems('Few draws for the threshold');
  S.advice = { text: await text(T('set-pop')), main: (await ev(function (q) { return document.querySelector(q).getAttribute('aria-disabled'); }, T('stage-foot-load') + ' .kt-bdgo')) }; await shot('advice');
  await ev(function () { Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === 'Use 400 draws'; })[0].click(); }); await held('embeddings.witness.n_null_draws', 400);
  await ev(function (q) { const b = document.querySelector(q); if (b) b.click(); }, T('set-pop-close')); await d.typeRow('B', 100); await held('embeddings.witness.n_null_draws', 100);
  // ---- Run projections, then its results: the space
  S.first = { ran: await d.runStage('load') }; Object.assign(S.first, { load: await d.stage('load'), cmp: await d.stage('cmp') }); await sleep(600); await shot('settings_load');
  await d.openResults('load'); await has(['load']); await sleep(500); S.first.results = Object.assign({ bar: await bar(), panels: await placed(), withs: await withs() }, await at()); await shot('space_first');
  // ---- looked at, then the page opened again: the filled button is the next stage's, not "Open the results" once more (kit item 32), with the
  // result read from its record. After a reload of the tab the mark is gone, for the host keeps `view` in the tab's memory: what the page shows then is told, not asserted
  await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000); await go('#/embeddings/results'); await ready(); await has(['load']); await d.toView('settings'); await sleep(500); S.first.looked = await filled(); S.first.lookedState = await d.stage('load'); await shot('settings_looked');
  await page.reload({ waitUntil: 'load' }); await ready(); await d.toView('settings'); await until(function () { const h = __app.shell.host(); return !!h.kit.state().results.load; }, 'the result', 15000); await sleep(500); S.first.reloaded = await filled();
  // ---- Run comparison, then its results: the witness and the null map
  await d.toView('settings'); S.second = { ran: await d.runStage('cmp') }; Object.assign(S.second, { load: await d.stage('load'), cmp: await d.stage('cmp') });
  await d.openResults('cmp'); await quiet(); await has(STEPS); await sleep(500); S.second.results = Object.assign({ bar: await bar(), panels: await placed(), withs: await withs() }, await at()); await shot('witness_first');
  await click(T('preset-overview')); await d.live('verdict', { subject: SUBJ }); await sleep(400);
  S.ran = await ev(look); S.ran.says = await status('test'); S.ran.info = await info('test'); S.ran.map = await status('map'); await shot('ran');
  // ---- the panels one by one
  await click(T('preset-neighbours')); await d.live('theta', { subject: SUBJ }); await sleep(400); S.nbrs = await ev(look); S.nbrs.info = await info('nbrs'); await shot('neighbours');
  await click(T('preset-space')); await sleep(500); await shot('space'); S.rank = await info('rank');
  await click(T('preset-witness')); await sleep(500); S.witness = { says: await status('witness'), null: await status('nullmap'), dims: await ev(function () { return ['witness', 'nullmap'].map(function (p) { return document.querySelectorAll('[data-tour^="dim-' + p + '-"]').length; }); }) }; await shot('witness');
  // ---- a wheel over the witness leaves the map's camera
  await click(T('preset-map-test')); await sleep(300); await ev(function () { const c = __app.shell.host().kit; c.patch({ view: { arr: 'two-columns', slots: { s1: 'witness', s2: 'map' } } }); }); await sleep(500);
  const bits = function (p) { return ev(function (q) { const cv = document.querySelector('[data-tour="cv-' + q + '"]') || document.querySelector('[data-tour="panel-' + q + '"] canvas'); return cv.toDataURL(); }, p); };
  const m0 = await bits('map'), w0 = await bits('witness'), box = await ev(function () { const cv = document.querySelector('[data-tour="cv-witness"]') || document.querySelector('[data-tour="panel-witness"] canvas'), r = cv.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await page.mouse.move(box[0], box[1]); await page.mouse.wheel({ deltaY: -400 }); await sleep(600); await page.mouse.move(5, 5); await sleep(300); S.wheel = { witness: await bits('witness') !== w0, map: await bits('map') === m0 }; await shot('wheel');
  // ---- another recording: refused before its step has run, then on the axes of this one, not on t-SNE
  await click(T('preset-overview')); await sleep(300); await click(T('more-map')); await click(T('pick-more-map-other')); await sleep(200); await shot('other_list');
  S.list = await ev(function () { return Array.from(document.querySelectorAll('[id^="pick-more-map-other-"].kt-po')).map(function (e) { return e.textContent.trim(); }); });
  await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
  await more('map', 'other', cfg.other); await until(function () { return !!__app.shell.host().data.host.live.other.problem; }, 'the refusal of the overlay', 10000); await sleep(200); S.refused = await status('map');
  await ev(async function (u) { const a = __app.shell.api; for (const s of ['load', 'test']) { const j = await a.follow(await a.start('embeddings', 'run', { subject: u, step: s })); if (j.state !== 'done') throw new Error(s + ': ' + JSON.stringify(j.error)); } }, cfg.other);
  await more('map', 'other', ''); await sleep(500); await more('map', 'other', cfg.other); await d.live('other', { other: cfg.other }); await d.live('otherVerdict', { subject: cfg.other }); await sleep(400);
  S.other = await ev(look); S.other.info = await info('test'); await shot('other'); await more('map', 'space', 'tsne'); await sleep(300); S.other.tsne = await status('map'); await more('map', 'space', 'pca'); await more('map', 'other', '');
  // ---- the path of the second subregion, then all
  const lines = function () { return ev(function () { const h = __app.shell.host(), s = h.kit.state(), p = h.L.panels.filter(function (q) { return q.id === 'path'; })[0], v = p.view(Object.assign({}, s, { view: s.views.path || { space: 'pca', sub: 0 } })); return v.paths.map(function (q) { return [q.name, q.c.length]; }); }); };
  S.path = [await lines()]; await more('path', 'sub', 1); await sleep(300); S.path.push(await lines()); await shot('path_s2'); await more('path', 'sub', 'all'); await sleep(300); S.path.push(await lines()); await shot('path_all');
  // ---- a window chosen on the page is the same on every panel; a reload keeps the results
  await ev(function () { __app.shell.host().kit.select(['w1_5'], 'set'); }); await sleep(300); await shot('selected');
  await page.reload({ waitUntil: 'load' }); await ready(); await has(STEPS); await d.live('verdict', { subject: SUBJ }); S.reloaded = await ev(look); S.reloadedAt = Object.assign({ withs: await withs() }, await at());
  // ---- one parameter changed: the steps that rest on it are stale, the others are not
  await d.typeRow('alpha', 0.1); await settled({ load: 'done', test: 'stale', witness: 'done', nullmap: 'done', nbrs: 'done' }, 'only the test stale', SUBJ); S.staleStage = await d.stage('cmp');
  await d.typeRow('alpha', 0.5); await until(function () { const r = document.getElementById('kt-par-alpha'); return !!r.querySelector('.kt-perr, .kt-bde.hard[role="alert"]'); }, 'the level refused in its row'); S.refusedRow = [await d.row('alpha')]; await shot('refused_row');
  await d.typeRow('n_ref', 60); await settled({ load: 'done', test: 'stale', witness: 'stale', nullmap: 'stale', nbrs: 'done' }, 'the reference: three stale', SUBJ); S.refusedRow.push(await d.row('alpha')); await toResults(); await sleep(300); S.staleBar = await bar(); await shot('stale');
  S.rerun = await d.runStage('cmp'); S.refusedRow.push(await d.row('alpha')); await toResults(); await click(T('preset-overview')); await quiet(); await until(function (was) { const R = __app.shell.host().kit.state().results; return R.test && R.nullmap && R.test.digest !== was; }, 'the new test', 20000, S.ran.digests.test); await until(function () { const h = __app.shell.host(), v = h.data.verdict; return v && v.alpha === 0.1; }, 'its verdict', 10000); S.again = await ev(look); S.again.info = await info('test'); S.again.bar = await bar();
  // ---- the other recording: two of its steps ran above; its own states, the rest of its comparison run, its own results; and back
  await choose(cfg.other); S.second_rec = { before: await d.states(cfg.other), stage: await d.stage('cmp') }; S.second_rec.ran = await d.runStage('cmp'); await toResults(); await has(STEPS); await quiet(); await click(T('preset-overview')); await d.live('verdict', { subject: cfg.other }); await sleep(400); S.second_rec.look = await ev(look); await shot('other_recording');
  await choose(SUBJ); await has(STEPS); await d.live('verdict', { subject: SUBJ }); S.second_rec.back = (await ev(look)).digests;
  // ---- the tours: what each step points at is there
  S.tours = [];
  for (const [id, targets] of cfg.tours) {
    const seen = []; await click(T('rail-tours')); await click(T('tour-start-' + id)); await sleep(500);
    for (let i = 0; i < targets.length; i++) { seen.push(await ev(function (t) { const e = document.querySelector('[data-tour="' + t + '"]'), r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; }, targets[i])); if (i < targets.length - 1) { if (!await ev(function (q) { return !!document.querySelector(q); }, T('tour-next'))) await click(T('tour-do')); await click(T('tour-next')); } await sleep(400); }
    S.tours.push([id, seen]); if (await ev(function (q) { return !!document.querySelector(q); }, T('tour-end'))) await click(T('tour-end')); await page.keyboard.press('Escape'); await page.keyboard.press('Escape'); await sleep(200);
  }
  // ---- the cluster: the comparison's job written, run apart (by the suite), its results loaded
  await d.typeRow('n_ref', 70); await settled({ load: 'done', test: 'stale', witness: 'stale' }, 'out of date again', SUBJ); await click(T('route-hpc')); S.cluster = { before: await d.stage('cmp') };
  S.refusedRow.push(await d.row('alpha')); await click(T('stage-steps-cmp')); await sleep(500); await shot('steps_to_run'); await page.keyboard.press('Escape');
  await d.press('cmp'); await until(function (q) { const e = document.querySelector(q); return e && e.textContent.length > 40; }, 'the job\'s text', 20000, T('job-text')); S.cluster.folder = await text(T('job-folder')); await sleep(500); await shot('job'); await click(T('set-pop-close'));
  S.cluster.written = await filled(); S.refusedRow.push(await d.row('alpha')); writeFileSync(join(cfg.cluster, 'job'), S.cluster.folder);
  for (const end = Date.now() + 120000; !existsSync(join(cfg.cluster, 'job-done'));) { if (Date.now() > end) throw new Error('the job was not run'); await sleep(100); }
  await click(T('load-cmp')); await until(function () { const e = document.querySelector('.fd .fd-path'); return e && e.value; }, 'the folder dialog'); await until(function () { return !document.querySelector('[data-fd="choose"]').disabled; }, 'the folder to load'); await click('[data-fd="choose"]');
  await settled({ load: 'done', test: 'done', witness: 'done', nullmap: 'done', nbrs: 'done' }, 'the job\'s results', SUBJ); await until(function () { const f = document.querySelector('[data-tour="stage-foot-cmp"] .kt-bdgo'); return f && f.textContent.trim() === 'Open the results'; }, 'the stage computed'); S.cluster.loaded = await d.stage('cmp');
  await d.openResults('cmp'); await has(STEPS); S.cluster.withs = await withs(); S.cluster.routes = await ev(function () { const r = __app.shell.host().kit.state().ran, o = {}; Object.keys(r).forEach(function (k) { o[k] = r[k].route; }); return o; }); await shot('cluster'); await d.toView('settings'); await click(T('route-local')); await toResults();
  // ---- three pictures exported, from the records
  S.picture = await ev(async function (u) {
    const all = await __app.shell.panels({ subject: u }), a = __app.shell.api, sent = {}, api = Object.assign({}, a, { newUpload: async function () { return 'none'; }, putUpload: async function (id, name, blob, drawn) { const m = await createImageBitmap(blob); sent[name] = { w: m.width, h: m.height, bytes: blob.size, drawn: drawn }; } });
    const r = await __app.shell.figures({ api: api, plan: { figures: ['test', 'map', 'nullmap'].map(function (p) { return { name: p, layout: 'embeddings', subject: u, panel: p, digests: {} }; }) } });
    return { panels: all.embeddings, sent: sent, missing: r.missing };
  }, SUBJ);
  // ---- the looks
  S.looks = [];
  for (const pal of ['forest', 'teal', 'rose', 'olive']) {
    await ev(function (p) { return __app.shell.api.call('project', 'set_settings', { changes: { palette: p } }); }, pal);
    await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000);
    await go('#/embeddings'); await ready(); await has(STEPS); await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) for (const preset of ['overview', 'space', 'neighbours', 'witness']) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 }); await click(T('preset-' + preset)); await sleep(700);
      const name = 'look_' + pal + '_' + size[0] + '_' + preset; await shot(name); let found = null;
      if (cfg.audit) { await page.evaluate(readFileSync(cfg.audit, 'utf8')); found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); }
      S.looks.push({ name: name, findings: found });
      if (preset !== 'witness') continue;                              // and Settings at this size, a step open
      await d.openStep('test'); await sleep(900); const set = 'look_' + pal + '_' + size[0] + '_settings'; await shot(set); found = null;
      if (cfg.audit) found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); });
      S.looks.push({ name: set, findings: found }); await toResults();
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }
  // ---- the second subregion of the other recording set aside, as Processing writes it: the others keep their names and colours, and the page says so
  await click(T('settings-open')); await click(T('settings-layer-standard')); await page.keyboard.press('Escape'); await toResults(); await choose(cfg.other); await has(STEPS); await click(T('preset-overview')); await sleep(400); S.aside = { before: await aside() };
  await ev(function (u, e) { return __app.shell.api.call('config', 'set_value', { key: 'processing.excluded_subregions_by_recording', value: [e], subject: u }); }, cfg.other, cfg.centre);
  await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000); await go('#/embeddings'); await ready(); await until(function (u) { const h = __app.shell.host(); return h.kit.state().subject === u && !!h.state('load', u); }, 'the other recording', 15000, cfg.other); S.aside.states = await d.states(cfg.other);
  await d.runStage('load'); await d.runStage('cmp'); await toResults(); await click(T('preset-overview')); await has(STEPS); await quiet(); await until(function () { return __app.shell.host().kit.state().results.load.dropped.length === 1; }, 'the result without it'); await more('path', 'sub', 'all'); await sleep(600); S.aside.after = await aside(); S.aside.info = await info('map'); await shot('aside'); await choose(SUBJ);
  // ---- the drawing time on synthetic values of real size: 2000 simulations, 9 subregions x 40 windows, 64 x 64 cells (this page is left at once)
  S.times = await ev(function (u) {
    const h = __app.shell.host(), N = 2000, G = 9, Kw = 40, n = G * Kw, P0 = h.kit.state(), out = {}; let seed = 1; const rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647 - 0.5; };
    const rows = function (m, q) { return Array.from({ length: m }, function () { return Float64Array.from({ length: q }, rnd); }); }, win = Array.from({ length: n }, function (x, j) { const k = j % Kw; return { w: j, c: Math.floor(j / Kw), k: k, t0: 5 * k, t1: 5 * k + 5 }; }), held = [0.4, 0.2, 0.1, 0.05];
    const load = { digest: 's', win: win, T: 200, n: n, d: 32, nSim: N, spaces: { pca: { sim: rows(N, 4), real: rows(n, 4), held: held }, contrast: { sim: rows(N, 3), real: rows(n, 3), held: held.slice(1) }, tsne: { sim: rows(N, 3), real: rows(n, 3), held: null } }, trust: {}, rankSim: 4, rankReal: 3, evSim: Array(32).fill(1 / 32), evReal: Array(32).fill(1 / 32) };
    const t = win.map(rnd), test = { digest: 't', t: t, p: t.map(function () { return 0.5; }), flag: t.map(function (v) { return v > 0.45; }), nullT: Array.from({ length: 400 }, rnd), T: 0, crit: 0.4, kFlag: 18, size: [0.03, 0.07], alpha: 0.05, nSub: G, pOneGroup: 0.5, pSubregionGroups: 0.1, discrepant: false };
    const f = function (k) { const o = { x0: -0.5, x1: 0.5, y0: -0.5, y1: 0.5, n: 64, rho: 0.95, scope: [2, 1, 0.5], faithful: true, real: rows(n, 2), varFrac: 0.6, tNeg: 1, tPos: 1, nNeg: 1, nPos: 2 }; o[k] = Float64Array.from({ length: 4096 }, rnd); return o; };
    const R = {}; R[u] = { load: load, test: test, witness: { digest: 'w', sp: { pca: f('v'), contrast: f('v') } }, nullmap: { digest: 'n', from: 'w', sp: { pca: f('rel'), contrast: f('rel') } }, nbrs: { digest: 'b', ref: 0.1, theta: null, nn: win.map(function () { return [1, 2, 3, 4, 5].map(function (i) { return [i, 0.1 * i]; }); }) } };
    const W = {}; W[u] = P0.ran; h.kit.patch({ results: R, ran: W }); h.kit.setView('path', 'sub', 'all');
    ['map', 'test', 'rank', 'path', 'nbrs', 'witness', 'nullmap'].forEach(function (p) { const ms = []; for (let i = 0; i < 4; i++) { const a = performance.now(), cv = h.kit.figure(p, { w: 900, h: 520, scale: 1 }); cv.getContext('2d').getImageData(0, 0, 1, 1); ms.push(performance.now() - a); } out[p] = [ms[0], ms.slice(1).sort(function (a, b) { return a - b; })[1]]; });
    return { ms: out, sims: N, windows: n };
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
