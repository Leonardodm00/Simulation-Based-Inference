/* embeddings_check.mjs -- the Embeddings page in headless Chrome over the real server and a real project (specs/SPEC.md block
 * 102, T102g). Started by test_smoke_tool_page_embeddings.py, which made the project and asserts on what this driver saw.
 * Run: node embeddings_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, other, audit}
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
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
  const S = obs.steps, { page, ev, until, shot, text, click, typeIn, go, ready, settled, quiet } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  const status = async function (p) { await click(T('status-' + p)); await sleep(200); const t = await ev(function () { const e = document.querySelector('.kt-pop'); return e ? e.textContent : document.body.textContent.slice(0, 200); }); await page.keyboard.press('Escape'); return t; };
  const info = async function (p) { await click(T('info-' + p)); await sleep(200); const t = await text(T('info-result')); await page.keyboard.press('Escape'); return t; };
  const more = function (p, o, v) { return ev(function (a) { __app.shell.host().kit.setView(a[0], a[1], a[2]); }, [p, o, v]); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/embeddings', { waitUntil: 'load' });
  await ready();
  await ev(function () { return __app.shell.api.call('project', 'set_settings', { changes: { layer: 'expert' } }); }); await page.reload({ waitUntil: 'load' }); await ready(); await sleep(300);
  // ---- nothing has run
  S.bare = { look: await ev(look), errors: await ev(function () { return __app.shell.host().errors; }), map: await says_(ev, 'map'), pending: await ev(function () { const h = __app.shell.host(), s = h.kit.state(); return h.L.panels.filter(function (p) { return !p.step; }).map(function (p) { const w = p.pending(Object.assign({}, s, { view: s.views[p.id] || {} })); return [p.id, w && w.none]; }); }) };
  await shot('bare');
  // ---- Run: the five steps
  await click(T('run-go')); await settled({ load: 'done', test: 'done', witness: 'done', nullmap: 'done', nbrs: 'done' }, 'the run', SUBJ); await quiet(); await has(STEPS); await d.live('verdict', { subject: SUBJ }); await sleep(400);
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
  await page.reload({ waitUntil: 'load' }); await ready(); await has(STEPS); await d.live('verdict', { subject: SUBJ }); S.reloaded = await ev(look);
  // ---- one parameter changed: the steps that rest on it are stale, the others are not
  await click(T('params-test')); await typeIn('#kt-par-alpha .kt-num', 0.1); await settled({ load: 'done', test: 'stale', witness: 'done', nullmap: 'done', nbrs: 'done' }, 'only the test stale', SUBJ); await typeIn('#kt-par-alpha .kt-num', 0.5); await until(function () { const r = document.getElementById('kt-par-alpha'); return !!r.querySelector('.kt-perr'); }, 'the level refused in its row'); S.refusedRow = (await d.row('alpha')).err;
  await typeIn('#kt-par-n_ref .kt-num', 60); await settled({ load: 'done', test: 'stale', witness: 'stale', nullmap: 'stale', nbrs: 'done' }, 'the reference: three stale', SUBJ); await page.keyboard.press('Escape'); await shot('stale');
  await click(T('run-go')); await settled({ load: 'done', test: 'done', witness: 'done', nullmap: 'done', nbrs: 'done' }, 'the second run', SUBJ); await quiet(); await until(function (was) { const R = __app.shell.host().kit.state().results; return R.test && R.nullmap && R.test.digest !== was; }, 'the new test', 20000, S.ran.digests.test); await until(function () { const h = __app.shell.host(), v = h.data.verdict; return v && v.alpha === 0.1; }, 'its verdict', 10000); S.again = await ev(look); S.again.info = await info('test');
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
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }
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
async function says_(ev, p) { return ev(says, p); }

let code = 0;
try { d = await launch(cfg, obs); await run(); } catch (err) { obs.error = String(err && err.stack || err); code = 1; if (d) { try { await d.shot('failed'); } catch (e) { /* the page is gone */ } } }
finally {
  try { obs.appErrors = await d.ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  if (d) await d.end();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
