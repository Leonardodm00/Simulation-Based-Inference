/* posteriors_check.mjs -- the Posteriors page in headless Chrome over the real server and a real project (specs/SPEC.md block
 * 101, T101g). Started by test_smoke_tool_page_posteriors.py, which made the project and asserts on what this driver saw.
 * Run: node posteriors_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, well, audit, expected}
 *   expected   the refusals that this driver provokes, as page_drive.mjs `unexpected` takes them, path a pattern as text
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
import { launch, observations, sleep, tour as T, unexpected } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), SUBJ = cfg.subject, obs = observations();
const REC = ['windows', 'draws', 'gate', 'summaries', 'local'], NODE = ['node', 'sample', 'structure', 'cond', 'ccorr'];
const all = function (steps, state) { return steps.reduce(function (o, s) { o[s] = state; return o; }, {}); };
let d = null;

// in the page: the numbers it holds, and the node's card
const look = function () {
  const h = __app.shell.host(), S = h.kit.state(), R = S.results, list = function (a) { return a ? Array.from(a) : null; }, card = h.L.cards[0].rows(S), row = function (n) { return card.filter(function (q) { return q.name === n; })[0]; };
  return { subject: S.subject, choice: h.data.host.choice, refused: h.data.host.refused, digests: Object.keys(R).reduce(function (o, k) { o[k] = R[k].digest; return o; }, {}), params: S.params, T: S.time.T, marks: h.L.time.marks(S).length, note: h.L.stepGroups[1].note(), used: row('Its windows').text, level: row('Level').value, nodes: row('Node').options.length,
    x0: R.windows ? list(R.windows.x[0]) : null, gate: R.gate ? R.gate.win.map(function (q) { return [q.w, q.T, q.p, q.flag]; }) : null, median: R.structure ? list(R.structure.S.q50) : null, r01: R.structure ? R.structure.r[0][1] : null, h01: R.structure ? R.structure.h2(1, 0).map(list) : null, best: R.node ? list(R.node.bestU) : null, two: R.cond ? list(R.cond.two(0, 1)[3]) : null, point: R.cond ? [R.cond.point, R.cond.draw] : null, rc: R.ccorr ? R.ccorr.R[0][1] : null,
    problems: h.L.problems(S).map(function (q) { return [q.severity, q.name, q.line]; }), localWhy: h.data.localWhy };
};

async function run() {
  const S = obs.steps, { page, ev, until, shot, text, click, typeIn, go, ready, settled, quiet } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  const status = async function (p) { await click(T('status-' + p)); await sleep(200); const t = await ev(function () { const e = document.querySelector('.kt-pop'); return e ? e.textContent : null; }); await page.keyboard.press('Escape'); return t; };
  const info = async function (p) { await click(T('info-' + p)); await sleep(200); const t = await text(T('info-result')); await page.keyboard.press('Escape'); return t; };
  const pick = async function (row, label) { await click(T('pick-card-node-' + row)); await sleep(150); await ev(function (a) { const e = Array.from(document.querySelectorAll('[id^="pick-card-node-' + a[0] + '-"].kt-po')).filter(function (q) { return q.textContent.trim() === a[1]; })[0]; if (!e) throw new Error('no option ' + a[1]); e.click(); }, [row, label]); };
  const chosen = function (spec) { return until(function (s) { const h = __app.shell.host(); return h.data.host.choice === s && !h._turning; }, 'the node ' + spec, 15000, spec); };
  const patch = function (o) { return ev(async function (q) { const k = __app.shell.host().kit; Object.keys(q).forEach(function (n) { k.setParam(n, q[n]); }); }, o); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/posteriors', { waitUntil: 'load' });
  await ready();
  await ev(function () { return __app.shell.api.call('project', 'set_settings', { changes: { layer: 'expert' } }); }); await page.reload({ waitUntil: 'load' }); await ready(); await sleep(500);
  // ---- nothing has run: the node waits for the recording's own draws, and says so
  S.bare = await ev(look); S.bare.errors = await ev(function () { return __app.shell.host().errors; }); S.bare.runOff = await ev(function (s) { const b = document.querySelector(s); return b.disabled || b.getAttribute('aria-disabled') === 'true'; }, T('run-go')); S.bare.ppc = await ev(function () { const h = __app.shell.host(); return h.L.steps.filter(function (s) { return s.id === 'ppc'; })[0].unavailable; }); await shot('bare');
  // ---- the recording's windows and draws, run by another page of the tool; this page takes them in
  await ev(async function (u) { const a = __app.shell.api; for (const s of ['windows', 'draws']) { const j = await a.follow(await a.start('posteriors', 'run', { subject: u, step: s })); if (j.state !== 'done') throw new Error(s + ': ' + JSON.stringify(j.error)); } }, SUBJ);
  await page.reload({ waitUntil: 'load' }); await ready(); await has(['windows', 'draws']); await sleep(300);
  // ---- Run: everything that is left, the recording's and the node's
  await click(T('run-go')); await settled(all(['windows', 'draws', 'gate', 'summaries', 'node', 'sample', 'structure', 'cond', 'ccorr'], 'done'), 'the run of the recording and its well', SUBJ); await quiet(); await has(REC.concat(NODE).filter(function (s) { return s !== 'local' || cfg.local; })); await sleep(300);
  S.ran = await ev(look); S.ran.marginals = await info('marginals'); S.ran.says = await status('marginals'); await shot('ran');
  await click(T('preset-structure')); await sleep(400); S.pairs = await info('pairs'); await shot('structure');
  await click(T('preset-conditional')); await sleep(400); S.cond = await info('cond'); S.ccorr = await info('ccorr'); await shot('conditional');
  await click(T('preset-ensemble')); await sleep(400); S.local = await info('local'); await shot('ensemble');
  await click(T('preset-predictive')); await sleep(300); S.ppc = await status('ppc'); await shot('predictive'); await click(T('preset-verdict')); await sleep(300);
  // ---- the time of a step, asked for: a line, no record
  await click(T('run-open')); await sleep(200);
  for (const s of ['ccorr', 'cond']) { await click(T('step-act-' + s + '-estimate')); await until(function (q) { const a = __app.shell.host().data.host.actions['cost_' + q]; return !a.running && (a.value || a.problem); }, 'the estimate of ' + s, 60000, s); await sleep(200); }
  S.cost = { line: await text(T('step-line-cond')), value: await ev(function () { return __app.shell.host().data.host.actions.cost_cond; }), done: await text(T('step-line-ccorr')), other: await text(T('step-line-node')), digests: (await ev(look)).digests }; await ev(function (s) { document.querySelector(s).scrollIntoView({ block: 'center' }); }, T('step-line-ccorr')); await shot('estimate'); await page.keyboard.press('Escape');
  // ---- another node: the level Region, by hand; its steps have not run, the recording's stay
  await pick('level', 'Region'); await chosen('node:region:' + SUBJ + ':0'); await sleep(300); S.region = await ev(look); S.region.states = await d.states(SUBJ); await shot('region');
  await pick('which', 'S2'); await chosen('node:region:' + SUBJ + ':1'); await sleep(200); await click(T('run-go')); await settled(all(NODE, 'done'), 'the run of the region', SUBJ); await quiet(); await has(NODE); S.regionRan = await ev(look); S.regionRan.marginals = await info('marginals'); await shot('region_ran');
  // ---- the selected window as the node, by its button only
  await ev(function () { __app.shell.host().kit.select(['w0-1'], 'set'); }); await sleep(300); S.selected = (await ev(look)).choice; await click(T('cardbtn-node-window')); await chosen('node:window:' + SUBJ + ':0:1'); await sleep(200); S.window = await ev(look);
  // ---- back to the well: done without a run
  await pick('level', 'Well'); await chosen(cfg.well); await has(NODE); S.back = await ev(look); S.back.states = await d.states(SUBJ);
  // ---- a reload keeps the results; one that changes the node's draws makes what rests on them stale
  await page.reload({ waitUntil: 'load' }); await ready(); await has(REC.slice(0, 4).concat(NODE)); S.reloaded = await ev(look);
  await patch({ cond_point: 'draw', cond_draw: 3 }); await settled({ cond: 'stale', sample: 'done', ccorr: 'done', structure: 'done' }, 'only the conditionals stale', SUBJ); await click(T('run-go')); await until(function () { const R = __app.shell.host().kit.state().results; return R.cond && R.cond.draw === 3; }, 'the conditionals at a draw', 60000); await quiet(); S.draw = await ev(look);
  // ---- a run cancelled in the middle: the parts that are done are kept and said
  await patch({ cond_n: 40 }); await settled({ ccorr: 'stale' }, 'more conditioning draws', SUBJ); await click(T('run-go')); await until(function () { const r = __app.shell.host().kit.state(); return !!document.querySelector('[data-tour="run-cancel"]'); }, 'the run', 20000); await sleep(1200); await click(T('run-cancel')); await quiet();
  await until(function () { const p = __app.shell.host().data.parts_ccorr; return !!p && p.n === 40; }, 'the parts', 20000); await click(T('run-open')); await sleep(200); S.parts = { parts: await ev(function () { return __app.shell.host().data.parts_ccorr; }), line: await text(T('step-line-ccorr')) }; await shot('parts'); await page.keyboard.press('Escape');
  // ---- the navigator's range as the span, by the button of its card
  await ev(function () { const h = __app.shell.host(), t = h.kit.state().results.windows.tw; h.kit.setTime(0, t); }); await sleep(300); await click(T('cardbtn-span-nav')); await settled({ windows: 'stale', draws: 'stale' }, 'the span changed', SUBJ); S.span = (await ev(look)).params; await shot('span');
  // ---- pictures exported, from the records
  S.picture = await ev(async function (u) {
    const all = await __app.shell.panels({ subject: u.rec }), a = __app.shell.api, sent = {}, api = Object.assign({}, a, { newUpload: async function () { return 'none'; }, putUpload: async function (id, name, blob, drawn) { const m = await createImageBitmap(blob); sent[name] = { w: m.width, h: m.height, bytes: blob.size, drawn: drawn }; } });
    const r = await __app.shell.figures({ api: api, plan: { figures: [['misspec', u.rec], ['windows', u.rec], ['pairs', u.node], ['cond', u.node]].map(function (p) { return { name: p[0], layout: 'posteriors', subject: p[1], panel: p[0], digests: {} }; }) } });
    return { panels: all.posteriors, sent: sent, missing: r.missing };
  }, { subject: SUBJ, rec: SUBJ, node: cfg.id });
  // ---- the looks
  S.looks = [];
  for (const pal of ['forest', 'teal', 'rose', 'olive']) {
    await ev(function (p) { return __app.shell.api.call('project', 'set_settings', { changes: { palette: p } }); }, pal);
    await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000);
    await go('#/posteriors'); await ready(); await has(['windows', 'structure', 'cond']); await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) for (const preset of ['verdict', 'structure', 'conditional', 'ensemble']) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 }); await click(T('preset-' + preset)); await sleep(500);
      const name = 'look_' + pal + '_' + size[0] + '_' + preset; await shot(name); let found = null;
      if (cfg.audit) { await page.evaluate(readFileSync(cfg.audit, 'utf8')); found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); }
      S.looks.push({ name: name, findings: found });
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }
  // ---- the drawing time on synthetic values of real size: the model's parameters, all shown, 9 subregions x 60 windows, 8 networks, a grid of 200 (this page is left at once)
  S.times = await ev(function (u) {
    const h = __app.shell.host(), G = 200, C = 9, Kw = 60, n = C * Kw, P0 = h.kit.state(), p = P0.model.parameters.length, M = 8, out = {}; let seed = 1; const rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const vec = function (m, f) { return Float64Array.from({ length: m }, f || rnd); }, up = function (m) { return Array.from({ length: m }, function (x, i) { return i; }); }, tw = 5, spec = h.data.host.choice;
    const q3 = function () { const a = vec(p, function () { return 0.1 + 0.2 * rnd(); }); return { q05: a, q50: a.map(function (v) { return v + 0.2; }), q95: a.map(function (v) { return v + 0.4; }) }; }, gauss = function (m, c, s) { return vec(m, function (x, i) { return Math.exp(-0.5 * Math.pow((i / (m - 1) - c) / s, 2)); }); }, hist = function () { return up(p).map(function () { return Array.from(gauss(60, 0.5, 0.15)); }); };
    const win = up(n).map(function (i) { const c = Math.floor(i / Kw), k = i % Kw; return { w: c + '-' + k, c: c, k: k, t0: k * tw }; }), grid = vec(G, function (x, i) { return i / (G - 1); }), one = gauss(G, 0.5, 0.15), two = up(G).map(function (i) { return gauss(G, 0.5, 0.15).map(function (v) { return v * one[i]; }); }), h2 = up(20).map(function (i) { return Array.from(gauss(20, 0.5, 0.2)).map(function (v) { return Math.round(100 * v * Math.exp(-0.5 * Math.pow((i / 19 - 0.5) / 0.2, 2))); }); });
    const r = up(p).map(function (i) { return vec(p, function (x, j) { return i === j ? 1 : 1.6 * rnd() - 0.8; }); }), sy = up(p).map(function (i) { return vec(p, function (x, j) { return r[Math.min(i, j)][Math.max(i, j)]; }); });
    const R = {}, W = {}; R[u] = { windows: { digest: 'w', span: [0, Kw * tw], clipped: false, win: win, x: win.map(function () { return vec(256); }), dt: tw / 256, tw: tw, T: Kw * tw, nSub: C, trace: [], activity: Array.from(vec(600)) }, draws: { digest: 'd', nPost: 200, n: n, win: win, order: up(p) },
      gate: { digest: 'g', win: win.map(function (q) { return Object.assign({}, q, { T: rnd(), p: rnd(), flag: false }); }), nullT: Array.from(vec(1000)), tCrit: 0.95, size: { lo: 0.03, hi: 0.07 }, nFlag: 0, n: n, share: 0, verdict: 'below', alpha: 0.05, level: 0.95 },
      summaries: { digest: 's', bins: 60, hist: hist(), S: q3(), perWin: win.map(function (q) { return Object.assign(q3(), { w: q.w }); }), members: up(M).map(q3), spread: Array.from(vec(p)) },
      local: { digest: 'l', w: win.map(function (q) { return q.w; }), grid: up(11).map(function (i) { return (i + 1) / 12; }), lo: up(11).map(function (i) { return i / 13; }), hi: up(11).map(function (i) { return (i + 2) / 13; }), curves: win.map(function () { return vec(11); }), p: Array.from(vec(n)), inside: win.map(function () { return true; }), k: 50, N: 2000, level: 0.95 },
      node: { digest: 'n', spec: spec, nUsed: n, nWindows: n, nFlagged: 0, bestU: Array.from(vec(p)) }, sample: { digest: 'a', spec: spec, S: 4000, mixed: true, reasons: [], rhatMax: 1, essMin: 900 },
      structure: { digest: 't', spec: spec, nDraws: 4000, S: Object.assign(q3(), { sd: Array.from(vec(p)), contraction: Array.from(vec(p)) }), hist: hist(), mix: Object.assign(q3(), { hist: hist() }), lim: up(p).map(function () { return [0.1, 0.9]; }), h2: function () { return h2; }, r: sy, order: up(p), aoe: up(p), lam: up(p).map(function (i) { return Math.pow(10, -4 + 0.15 * i); }), vec: function () { return vec(p); }, priorVar: Array.from(vec(p)), mixed: true, reasons: [] },
      cond: { digest: 'c', spec: spec, point: 'best', draw: null, u: Array.from(vec(p)), G: G, grid: function () { return grid; }, one: function () { return one; }, two: function () { return two; }, bad: function () { return false; }, nBad: 0, nPairs: p * (p - 1) / 2, gridNeeded: null, mixed: null, reasons: [] }, ccorr: { digest: 'r', spec: spec, R: sy, N: 500, unresolved: 0, mixed: true, reasons: [] } };
    W[u] = P0.ran; h.kit.patch({ results: R, ran: W }); ['pairs', 'cond'].forEach(function (q) { h.kit.setView(q, 'pick', 'all'); });
    ['misspec', 'marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy', 'windows', 'window1', 'members', 'local'].forEach(function (q) { const ms = []; for (let i = 0; i < 4; i++) { const a = performance.now(), cv = h.kit.figure(q, { w: 900, h: 520, scale: 1 }); cv.getContext('2d').getImageData(0, 0, 1, 1); ms.push(performance.now() - a); } out[q] = [ms[0], ms.slice(1).sort(function (a, b) { return a - b; })[1]]; });
    return { ms: out, p: p, windows: n, grid: G };
  }, SUBJ);
}

let code = 0;
try { d = await launch(cfg, obs); await run(); } catch (err) { obs.error = String(err && err.stack || err); code = 1; if (d) { try { await d.shot('failed'); } catch (e) { /* the page is gone */ } } }
finally {
  try { obs.appErrors = await d.ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  obs.unexpected = unexpected(obs.console, cfg.expected.map(function (e) { return Object.assign({}, e, { path: new RegExp(e.path) }); }));
  if (d) await d.end();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
