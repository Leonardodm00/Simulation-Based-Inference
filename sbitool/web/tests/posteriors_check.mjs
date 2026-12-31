/* posteriors_check.mjs -- the Posteriors page in headless Chrome over the real server and a real project (specs/SPEC.md block
 * 101, T101g; block G4: Settings and Results). Started by test_smoke_tool_page_posteriors.py, which made the project and asserts on what this driver saw.
 * Run: node posteriors_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, other, well, tours: [[id, [targets]]], audit, expected,
 *         set: a project of three subregions with its windows, draws and check done (block G4c): `several` below in place of the rest}
 *   expected   the refusals that this driver provokes, as page_drive.mjs `unexpected` takes them, path a pattern as text
 *
 * Pure ASCII, LF only. */

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { launch, observations, sleep, tour as T, unexpected } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), SUBJ = cfg.subject, obs = observations();
const REC = ['windows', 'gate', 'draws', 'summaries', 'local'], NODE = ['node', 'sample', 'structure', 'cond', 'ccorr'];
const all = function (steps, state) { return steps.reduce(function (o, s) { o[s] = state; return o; }, {}); };
let d = null;

// in the page: the numbers it holds, and the node's card
const look = function () {
  const h = __app.shell.host(), S = h.kit.state(), R = S.results, list = function (a) { return a ? Array.from(a) : null; }, card = h.L.cards[0].rows(S), row = function (n) { return card.filter(function (q) { return q.name === n; })[0]; };
  return { subject: S.subject, choice: h.data.host.choice, refused: h.data.host.refused, digests: Object.keys(R).reduce(function (o, k) { o[k] = R[k].digest; return o; }, {}), params: S.params, T: S.time.T, marks: h.L.time.marks(S).length, note: h.L.stepGroups[2].note(), used: row('Windows').text, level: row('Level').value, nodes: row('Nodes').options.length, ticked: row('Nodes').value,
    x0: R.windows ? list(R.windows.x[0]) : null, gate: R.gate ? R.gate.win.map(function (q) { return [q.w, q.T, q.p, q.flag]; }) : null, median: R.structure ? list(R.structure.S.q50) : null, r01: R.structure ? R.structure.r[0][1] : null, h01: R.structure ? R.structure.h2(1, 0).map(list) : null, best: R.node ? list(R.node.bestU) : null, two: R.cond ? list(R.cond.two(0, 1)[3]) : null, point: R.cond ? [R.cond.point, R.cond.draw] : null, usable: [R.cond ? R.cond.usable : null, R.ccorr ? R.ccorr.usable : null], regions: R.windows ? R.windows.subregions.map(function (q) { return [q.index, q.center, q.state, q.n]; }) : null, fed: R.windows ? [R.windows.win.length, R.windows.nSpan] : null, probe: h.data.probe, rc: R.ccorr ? R.ccorr.R[0][1] : null,
    problems: h.L.problems(S).map(function (q) { return [q.severity, q.name, q.line]; }), localWhy: h.data.localWhy };
};

async function run() {
  const S = obs.steps, { page, ev, until, shot, text, click, go, ready, settled, quiet } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  const status = async function (p) { await click(T('status-' + p)); await sleep(200); const t = await ev(function () { const e = document.querySelector('.kt-pop'); return e ? e.textContent : null; }); await page.keyboard.press('Escape'); return t; };
  const info = async function (p) { await click(T('info-' + p)); await sleep(200); const t = await text(T('info-result')); await page.keyboard.press('Escape'); return t; };
  // the level is picked, the nodes are ticked, inside the step in Settings
  const pick = async function (row, label) { await d.openStep('node'); await click(T('pick-card-node-' + row)); await sleep(150); await ev(function (a) { const e = Array.from(document.querySelectorAll('[id^="pick-card-node-' + a[0] + '-"].kt-po')).filter(function (q) { return q.textContent.trim() === a[1]; })[0]; if (!e) throw new Error('no option ' + a[1]); e.click(); }, [row, label]); };
  const tick = async function (i) { await d.openStep('node'); await click(T('many-card-node-nodes-' + i)); };
  const chosen = function (spec) { return until(function (s) { const h = __app.shell.host(); return JSON.stringify(h.data.host.choice) === JSON.stringify(s) && !h._turning; }, 'the node ' + spec, 15000, spec); };
  const patch = async function (o) { await d.toView('settings'); await ev(async function (q) { const k = __app.shell.host().kit; Object.keys(q).forEach(function (n) { k.setParam(n, q[n]); }); }, o); };
  const at = function () { return ev(function () { return { hash: location.hash, view: __app.shell.host().kit.state().phase }; }); };
  const file = function () { return ev(function () { return __app.shell.api.call('config', 'stored', {}); }); };
  const held = function (key, want) { return until(function (k, w) { const h = __app.shell.host(), v = k in h.stored ? h.stored[k] : null; return JSON.stringify(v) === JSON.stringify(w) && !h._queue.size && !h._sending; }, key + ' ' + JSON.stringify(want), 15000, key, want); };
  const bar = function () { return ev(function () { const q = document.querySelector('[data-tour="changed-bar"], [data-tour="guide-line"]'); return q ? { tour: q.getAttribute('data-tour'), text: q.querySelector('.kt-rbt').textContent, buttons: Array.from(q.querySelectorAll('.kt-btn')).map(function (b) { return b.textContent.trim(); }) } : null; }); };
  const withs = function () { return ev(function () { return Array.from(document.querySelectorAll('[data-tour^="change-settings-"]')).map(function (b) { return b.getAttribute('aria-label'); }); }); };
  const legend = function (p) { return ev(function (q) { const e = document.querySelector('[data-tour="legend-' + q + '"]'); return e ? e.textContent : null; }, p); };
  const stages = async function () { const o = {}; for (const g of ['win', 'eval', 'node', 'ppc']) o[g] = await d.stage(g); return o; };
  const off = function (g) { return ev(function (s) { return document.querySelector(s).getAttribute('aria-disabled') === 'true'; }, T('stage-foot-' + g) + ' .kt-bdgo'); };
  const members = function (j) { return ev(function (i) { const h = __app.shell.host(); h.kit.select(h.kit.state().results.windows.subregions[i].members.map(function (e) { return 'e' + e; }), 'set'); }, j); };
  const choose = async function (u) { await ev(function (v) { const s = document.querySelector('[data-tour="subject"] select, select[data-tour="subject"]') || document.querySelector('.kt select'); s.value = v; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); }, u);
    await until(function (v) { const h = __app.shell.host(); return h.kit.state().subject === v && !h._turning && h.state('windows', v); }, 'the recording ' + u, 20000, u); await sleep(400); };
  const mains = async function () { await d.toView('settings'); await sleep(300); const m = await ev(function () { return Array.from(document.querySelectorAll('.kt-bdgo.main')).map(function (b) { return [b.closest('[data-tour^="stage-foot-"]').getAttribute('data-tour').replace('stage-foot-', ''), b.textContent.trim()]; }); }); await d.toView('results'); return m; };
  const LEFT = 'inference.left_out_subregions_by_recording', BINS = 'inference.summaries.bins';
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/posteriors', { waitUntil: 'load' });
  await ready();
  await ev(function () { return __app.shell.api.call('project', 'set_settings', { changes: { layer: 'expert' } }); }); await page.reload({ waitUntil: 'load' }); await ready(); await sleep(500);
  // ---- a new project opens in Settings: the later stages wait; the predictive check says that it is not there, on both routes
  S.bare = Object.assign(await ev(look), { at: await at(), stages: await stages(), errors: await ev(function () { return __app.shell.host().errors; }) }); await shot('settings_new');
  await click(T('i-step-ppc')); await sleep(200); S.bare.ppc = { info: await text(T('set-pop')), off: [await off('ppc')] }; await click(T('set-pop-close')); await click(T('route-hpc')); await sleep(300); S.bare.ppc.off.push(await off('ppc')); S.bare.ppc.hpc = await d.stage('ppc'); await shot('settings_hpc'); await click(T('route-local')); await sleep(200);
  // ---- a setting changed in its row, and put back
  await d.typeRow('bins', 12); await held(BINS, 12); S.set = { row: await d.row('bins'), file: (await file())[BINS] }; await d.typeRow('bins', cfg.bins); await held(BINS, cfg.bins);
  // ---- Form the windows, then look at the regions
  S.win = { ran: await d.runStage('win'), stages: await stages() }; await d.openResults('win'); await has(['windows']); await sleep(400);
  S.win.at = await at(); S.win.bar = await bar(); S.win.look = await ev(look); S.win.subs = await info('subs'); S.win.strip = await info('strip'); S.win.legend = await legend('subs'); S.win.withs = await withs(); await shot('regions');
  // ---- a subregion left out on the picture: out of date at once; run again; put back
  await members(1); await sleep(200); await click(T('tool-subs-leave-out')); await until(function (k) { const h = __app.shell.host(); return !!h.stored[k] && h.stored[k].length === 1 && !h._queue.size && !h._sending; }, 'the list in the file', 15000, LEFT); await settled({ windows: 'stale' }, 'the windows out of date', SUBJ);
  S.out = { bar: await bar(), file: (await file())[LEFT] }; await shot('left_out'); await click(T('bar-change')); await d.toView('settings'); S.out.stage = await d.stage('win'); S.out.again = await d.runStage('win'); await d.toView('results'); await until(function () { const w = __app.shell.host().kit.state().results.windows; return !!w && w.subregions[1].state === 'left_out'; }, 'the subregion left out'); await sleep(300); S.out.look = await ev(look); S.out.subs = await info('subs'); S.out.strip = await info('strip'); await shot('left_out_run');
  await choose(cfg.other); S.out.other = await ev(function () { return __app.shell.host().kit.state().params.left_out_here; }); await choose(SUBJ); S.out.mine = await ev(function () { return __app.shell.host().kit.state().params.left_out_here; });
  await d.toView('results'); await click(T('preset-regions')); await has(['windows']); await members(1); await sleep(200); await click(T('tool-strip-put-back')); await until(function (k) { const h = __app.shell.host(); return !(h.stored[k] || []).length && !h._queue.size && !h._sending; }, 'the list empty', 15000, LEFT); await settled({ windows: 'stale' }, 'out of date again', SUBJ); S.out.cleared = (await file())[LEFT] || {}; await d.runStage('win');
  // ---- Run evaluation, then its results
  S.eval = { ran: await d.runStage('eval'), stages: await stages() }; await d.openResults('eval'); await has(REC); await sleep(400); S.eval.at = await at(); S.eval.local = await info('local'); S.eval.misspec = await info('misspec'); await shot('evaluation');
  // ---- a reload with two stages looked at and the third not run: neither is offered again
  S.half = { before: await mains() }; await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'the front page', 8000); await go('#/posteriors'); await ready(); await has(REC); S.half.back = await mains(); await page.reload({ waitUntil: 'load' }); await ready(); await has(REC); S.half.after = await mains(); S.half.withs = await withs(); S.half.at = await at();
  // ---- Run node, then its structure
  S.node = { ran: await d.runStage('node') }; await quiet(); S.node.stages = await stages(); await shot('settings_done'); await d.openResults('node'); await has(REC.concat(NODE)); await sleep(400); S.pairs = await info('pairs'); await shot('structure');
  await click(T('preset-verdict')); await sleep(400); S.ran = await ev(look); S.ran.marginals = await info('marginals'); S.ran.says = await status('marginals'); S.ran.withs = await withs(); await shot('ran');
  await click(T('preset-conditional')); await sleep(400); S.cond = await info('cond'); S.ccorr = await info('ccorr'); S.marks = [await legend('cond'), await legend('ccorr')]; await shot('conditional');
  await click(T('preset-ensemble')); await sleep(400); await shot('ensemble');
  await click(T('preset-predictive')); await sleep(300); S.ppc = await status('ppc'); await shot('predictive'); await click(T('preset-verdict')); await sleep(300);
  // ---- a reload keeps the view and the results
  S.looked = await mains(); S.before = await at(); await page.reload({ waitUntil: 'load' }); await ready(); await has(REC.concat(NODE)); S.reloaded = Object.assign(await ev(look), { at: await at(), withs: await withs(), main: await mains() });
  // ---- the time of a step, asked for in the stage's list of steps: a line, no record
  await d.toView('settings'); await click(T('stage-steps-node')); await sleep(200);
  for (const s of ['ccorr', 'cond']) { await click(T('step-act-' + s + '-estimate')); await until(function (q) { const a = __app.shell.host().data.host.actions['cost_' + q]; return !a.running && (a.value || a.problem); }, 'the estimate of ' + s, 60000, s); await sleep(200); }
  S.cost = { line: await text(T('step-line-cond')), value: await ev(function () { return __app.shell.host().data.host.actions.cost_cond; }), done: await text(T('step-line-ccorr')), other: await text(T('step-line-node')), digests: (await ev(look)).digests }; await shot('estimate'); await click(T('set-pop-close'));
  // ---- another node: the level Region, by hand; its steps have not run, the recording's stay
  await pick('level', 'Region'); await chosen('node:region:' + SUBJ + ':0'); await sleep(300); S.region = await ev(look); S.region.states = await d.states(SUBJ); await shot('region');
  await tick(1); await chosen(['node:region:' + SUBJ + ':0', 'node:region:' + SUBJ + ':1']); await tick(0); await chosen('node:region:' + SUBJ + ':1'); await sleep(200); S.regionRan = { ran: await d.runStage('node') }; await quiet(); await has(NODE); await d.toView('results'); await sleep(300); Object.assign(S.regionRan, await ev(look)); S.regionRan.marginals = await info('marginals'); S.regionRan.card = await text(T('card-node')); await shot('region_ran');
  // ---- the selected window as the node, by its button only, in the step
  await ev(function () { __app.shell.host().kit.select(['w0-1'], 'set'); }); await sleep(300); S.selected = (await ev(look)).choice; await d.openStep('node'); await click(T('cardbtn-node-window')); await chosen('node:window:' + SUBJ + ':0:1'); await sleep(200); S.window = await ev(look);
  // ---- back to the well: done without a run
  await pick('level', 'Well'); await chosen(cfg.well); await has(NODE); S.back = await ev(look); S.back.states = await d.states(SUBJ);
  // ---- the conditionals at a draw of a node whose draws do not mix: they run, and the engine's mark is on both pictures
  await patch({ cond_point: 'draw', cond_draw: 3 }); await settled({ cond: 'stale', sample: 'done', ccorr: 'done', structure: 'done' }, 'only the conditionals stale', SUBJ); S.draw = { ran: await d.runStage('node') }; await until(function () { const R = __app.shell.host().kit.state().results; return R.cond && R.cond.draw === 3; }, 'the conditionals at a draw', 60000); await quiet(); Object.assign(S.draw, await ev(look));
  await click(T('badge-node')); await sleep(200); S.draw.advice = await d.openProblems('may not be typical'); await click(T('set-pop-close'));
  await d.toView('results'); await click(T('preset-conditional')); await sleep(400); S.draw.marks = [await legend('cond'), await legend('ccorr')]; S.draw.infos = [await info('cond'), await info('ccorr')]; S.draw.says = [await status('cond'), await status('ccorr')]; await shot('draw');
  // ---- a run cancelled in the middle: the parts that are done are kept and said
  await patch({ cond_n: 40 }); await settled({ ccorr: 'stale' }, 'more conditioning draws', SUBJ); await d.press('node'); await until(function () { return !!document.querySelector('[data-tour="cancel-node"]'); }, 'the run', 20000); await sleep(1200); await click(T('cancel-node')); await quiet();
  await until(function () { const p = __app.shell.host().data.parts_ccorr; return !!p && p.n === 40; }, 'the parts', 20000); await click(T('stage-steps-node')); await sleep(200); S.parts = { parts: await ev(function () { return __app.shell.host().data.parts_ccorr; }), line: await text(T('step-line-ccorr')) }; await shot('parts'); await click(T('set-pop-close'));
  // ---- the tours: what each step points at is there
  S.tours = [];
  for (const [id, targets] of cfg.tours) {
    const seen = []; await click(T('rail-tours')); await click(T('tour-start-' + id)); await sleep(500);
    for (let i = 0; i < targets.length; i++) { seen.push(await ev(function (t) { const e = document.querySelector('[data-tour="' + t + '"]'), q = e && e.getBoundingClientRect(); return !!q && q.width > 0 && q.height > 0; }, targets[i])); if (i < targets.length - 1) { if (!await ev(function (s) { return !!document.querySelector(s); }, T('tour-next'))) { await click(T('tour-do')); await until(function (s) { return !!document.querySelector(s); }, 'the tour ' + id + ' to go on from ' + targets[i], 90000, T('tour-next')); } await click(T('tour-next')); } await sleep(500); }
    S.tours.push([id, seen]); if (await ev(function (s) { return !!document.querySelector(s); }, T('tour-end'))) await click(T('tour-end')); await page.keyboard.press('Escape'); await page.keyboard.press('Escape'); await sleep(200);
  }
  await quiet(); await ev(function () { __app.shell.host().kit.select([], 'set'); }); await d.toView('settings'); await click(T('route-local'));
  // ---- the time shown as the span, by the tool under the windows fed
  await d.toView('results'); await click(T('preset-regions')); await ev(function () { const h = __app.shell.host(), t = h.kit.state().results.windows.tw; h.kit.setTime(0, t + 0.01); }); await sleep(300); await click(T('tool-strip-span')); await settled({ windows: 'stale', draws: 'stale' }, 'the span changed', SUBJ); S.span = (await ev(look)).params; await shot('span');
  S.later = await ev(function () { const h = __app.shell.host(), t = h.kit.state().results.windows.tw, a = Math.round(100 * (t + 0.1)) / 100, b = Math.round(100 * (2 * t + 0.2)) / 100; h.kit.setTime(a, b); return { asked: [a, b] }; }); await sleep(300); await click(T('tool-strip-span')); await until(function (b) { const h = __app.shell.host(); return h.stored['inference.span.end_s'] === b && !h._queue.size && !h._sending; }, 'the later span', 15000, S.later.asked[1]); await sleep(300);
  S.later.params = (await ev(look)).params; S.later.notice = await text(T('refused-bar')); await shot('later'); if (S.later.notice) { await click(T('bar-close')); await sleep(200); S.later.closed = await text(T('refused-bar')) === null; }
  await ev(function () { const h = __app.shell.host(), t = h.kit.state().results.windows.tw; h.kit.setTime(0, t + 0.01); }); await sleep(300); if (!await ev(function (s) { const e = document.querySelector(s); return e.disabled || e.getAttribute('aria-disabled') === 'true'; }, T('tool-strip-span'))) await click(T('tool-strip-span')); await until(function (b) { const h = __app.shell.host(); return h.stored['inference.span.end_s'] === b && !h._queue.size && !h._sending; }, 'the span as before', 15000, S.span.span_b);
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
    await go('#/posteriors'); await ready(); await has(['windows', 'structure', 'cond']); await d.toView('results'); await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) for (const preset of ['verdict', 'regions', 'evaluation', 'structure', 'conditional', 'ensemble']) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 }); await click(T('preset-' + preset)); await sleep(500);
      const name = 'look_' + pal + '_' + size[0] + '_' + preset; await shot(name); let found = null;
      if (cfg.audit) { await page.evaluate(readFileSync(cfg.audit, 'utf8')); found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); }
      S.looks.push({ name: name, findings: found });
      if (preset !== 'ensemble') continue;                             // and Settings at this size, the node's step open
      await d.openStep('node'); await sleep(900); await shot('look_' + pal + '_' + size[0] + '_settings'); found = null;
      if (cfg.audit) found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); });
      S.looks.push({ name: 'look_' + pal + '_' + size[0] + '_settings', findings: found }); await d.toView('results');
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
    const R = {}, W = {}; R[u] = { windows: { digest: 'w', span: [0, Kw * tw], clipped: false, win: win, x: win.map(function () { return vec(256); }), dt: tw / 256, tw: tw, T: Kw * tw, nSub: C, trace: up(C).map(function () { return vec(Kw * 256); }), activity: Array.from(vec(600)), nSpan: n, excluded: [], subregions: up(C).map(function (c) { return { index: c, center: 7 * c, members: up(7).map(function (e) { return 7 * c + e; }), state: 'fed', n: Kw }; }) }, draws: { digest: 'd', nPost: 200, n: n, win: win, order: up(p) },
      gate: { digest: 'g', win: win.map(function (q) { return Object.assign({}, q, { T: rnd(), p: rnd(), flag: false }); }), nullT: Array.from(vec(1000)), tCrit: 0.95, size: { lo: 0.03, hi: 0.07 }, nFlag: 0, n: n, share: 0, verdict: 'below', alpha: 0.05, level: 0.95 },
      summaries: { digest: 's', bins: 60, hist: hist(), S: q3(), perWin: win.map(function (q) { return Object.assign(q3(), { w: q.w }); }), members: up(M).map(q3), spread: Array.from(vec(p)) },
      local: { digest: 'l', w: win.map(function (q) { return q.w; }), grid: up(11).map(function (i) { return (i + 1) / 12; }), lo: up(11).map(function (i) { return i / 13; }), hi: up(11).map(function (i) { return (i + 2) / 13; }), curves: win.map(function () { return vec(11); }), p: Array.from(vec(n)), inside: win.map(function () { return true; }), k: 50, N: 2000, level: 0.95 },
      node: { digest: 'n', spec: spec, nUsed: n, nWindows: n, nFlagged: 0, bestU: Array.from(vec(p)) }, sample: { digest: 'a', spec: spec, S: 4000, mixed: true, reasons: [], rhatMax: 1, essMin: 900 },
      structure: { digest: 't', spec: spec, nDraws: 4000, S: Object.assign(q3(), { sd: Array.from(vec(p)), contraction: Array.from(vec(p)) }), hist: hist(), mix: Object.assign(q3(), { hist: hist() }), lim: up(p).map(function () { return [0.1, 0.9]; }), h2: function () { return h2; }, r: sy, order: up(p), aoe: up(p), lam: up(p).map(function (i) { return Math.pow(10, -4 + 0.15 * i); }), vec: function () { return vec(p); }, priorVar: Array.from(vec(p)), mixed: true, reasons: [] },
      cond: { digest: 'c', spec: spec, point: 'best', draw: null, u: Array.from(vec(p)), G: G, grid: function () { return grid; }, one: function () { return one; }, two: function () { return two; }, bad: function () { return false; }, nBad: 0, nPairs: p * (p - 1) / 2, gridNeeded: null, exceeds: false, usable: null, mixed: null, reasons: [] }, ccorr: { digest: 'r', spec: spec, R: sy, N: 500, unresolved: 0, usable: true, mixed: true, reasons: [] } };
    h.data.probe = { rows: 32, cols: 32, list: up(1024).map(function (e) { return { id: e, row: Math.floor(e / 32), col: e % 32 }; }) };
    W[u] = P0.ran; h.kit.patch({ results: R, ran: W }); ['pairs', 'cond'].forEach(function (q) { h.kit.setView(q, 'pick', 'all'); });
    ['subs', 'strip', 'misspec', 'marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy', 'windows', 'window1', 'members', 'local'].forEach(function (q) { const ms = []; for (let i = 0; i < 4; i++) { const a = performance.now(), cv = h.kit.figure(q, { w: 900, h: 520, scale: 1 }); cv.getContext('2d').getImageData(0, 0, 1, 1); ms.push(performance.now() - a); } out[q] = [ms[0], ms.slice(1).sort(function (a, b) { return a - b; })[1]]; });
    return { ms: out, p: p, windows: n, grid: G };
  }, SUBJ);
}

// several nodes of a level (block G4c): three regions ticked, run, averaged, shown one by one; one of them out of date; a reload
async function several() {
  const S = obs.steps, { page, ev, until, shot, text, click, ready, quiet } = d, R3 = [0, 1, 2].map(function (j) { return 'node:region:' + SUBJ + ':' + j; });
  const api = function (e, m, a) { return ev(function (q) { return __app.shell.api.call(q[0], q[1], q[2]); }, [e, m, a]); };
  const chosen = function (v) { return until(function (s) { const h = __app.shell.host(); return JSON.stringify(h.data.host.choice) === JSON.stringify(s) && !h._turning; }, 'the nodes ' + v, 15000, v); };
  const drawn = async function () { await until(function () { const c = __app.shell.page().instance; return ['marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy'].every(function (p) { const q = c._pend(p); return !q || !q.wait; }); }, 'what is read for the pictures', 20000); await sleep(400); };
  const looks = function () { return ev(function () { const h = __app.shell.host(), c = __app.shell.page().instance, X = h.kit.state(), G = X.results.structure, o = { choice: h.data.host.choice, view: X.views.marginals.show, state: h.state('structure'), refused: G && G.refused, average: G && G.average ? { hist: G.average.hist.map(function (q) { return Array.from(q); }), nodes: G.average.nodes, unmixed: G.average.unmixed } : null, shown: c._ranWith().structure ? c._ranWith().structure.shown : null, stale: c._stale('structure') };
    ['marginals', 'corr', 'cond', 'ccorr', 'sloppy', 'pairs'].forEach(function (p) { const q = c._P(p); o[p] = { count: q.count ? q.count(c._S(p)) : null, none: (c._none(p) || {}).reason || null, legend: c._none(p) ? [] : c._legendOf(p).map(function (g) { return g.name; }) }; }); return o; }); };
  const audit = async function () { if (!cfg.audit) return null; await page.evaluate(readFileSync(cfg.audit, 'utf8')); return ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); };
  // the stage's run, with every word it says of its progress
  const run = async function (heard) { const said = []; let began = false; await d.press('node'); const start = Date.now(), end = start + 90000; for (;;) { const q = await ev(function () { const e = document.querySelector('[data-tour="run-note"]'), h = __app.shell.host(); return [e ? e.textContent.trim() : null, Object.keys(h.runs).length > 0 || !!__app.shell.page().instance._running()]; }); if (q[0] && said.indexOf(q[0]) < 0) said.push(q[0]); if (heard && said.length === 1) writeFileSync(heard, ''); began = began || q[1]; if (!q[1] && (began || Date.now() > start + 5000)) break; if (Date.now() > end) throw new Error('the run of the set did not end: ' + said.join(' | ')); await sleep(15); } await quiet(); return said; };
  S.looks = []; const look1 = async function (name) { await shot(name); S.looks.push({ name: name, findings: await audit() }); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/posteriors/settings', { waitUntil: 'load' }); await ready(); await ev(function () { return __app.shell.api.call('project', 'set_settings', { changes: { layer: 'expert' } }); }); await page.reload({ waitUntil: 'load' }); await ready(); await sleep(500);
  // ---- the level Region, all of its nodes; none; all again
  await d.openStep('node'); await click(T('pick-card-node-level')); await sleep(150); await ev(function () { Array.from(document.querySelectorAll('[id^="pick-card-node-level-"].kt-po')).filter(function (q) { return q.textContent.trim() === 'Region'; })[0].click(); }); await chosen(R3[0]);
  await d.openStep('node'); await click(T('many-card-node-nodes-none')); await chosen([]); await sleep(400); S.none = { stage: await d.stage('node'), off: await ev(function (s) { return document.querySelector(s).getAttribute('aria-disabled') === 'true'; }, T('stage-foot-node') + ' .kt-bdgo'), win: await d.stage('win'), problems: await ev(function () { const h = __app.shell.host(); return h.L.problems(h.kit.state()).filter(function (q) { return q.severity === 'refuse'; }).map(function (q) { return [q.name, q.step]; }); }) }; await look1('set_none');
  await click(T('many-card-node-nodes-all')); await chosen(R3); await sleep(300); await look1('set_chosen');
  // ---- the run; the average; one node; the settings of the view of each node's curve
  S.said = await run(); await d.openResults('node'); await drawn(); S.average = await looks(); await look1('set_structure'); await click(T('preset-verdict')); await drawn(); await look1('set_overview'); await click(T('preset-conditional')); await drawn(); await look1('set_conditional'); S.card = await text(T('card-node'));
  await ev(function (q) { __app.shell.host().kit.setView('marginals', 'show', q); }, R3[1]); await drawn(); S.one = await looks(); await click(T('preset-verdict')); await drawn(); await look1('set_one');
  await ev(function () { const k = __app.shell.host().kit; k.setView('marginals', 'show', 'average'); k.setView('marginals', 'each', 'on'); }); await sleep(200); await until(function () { const m = __app.shell.host().kit.state().results.structure.members; return m.every(function (q) { return !!q.value; }); }, 'each node\u2019s curve', 20000); await sleep(300); await look1('set_each');
  // ---- a reload: the set, the average, what the results were made with
  await page.reload({ waitUntil: 'load' }); await ready(); await until(function () { const R = __app.shell.host().kit.state().results; return ['node', 'sample', 'structure', 'cond', 'ccorr'].every(function (s) { return !!R[s]; }); }, 'the results of the set', 30000); await drawn(); S.reloaded = await looks(); S.reloaded.states = await d.states(SUBJ);
  // ---- one of the three put out of date by the suite: no average; the stage again; the average is back
  writeFileSync(cfg.set + '/member', ''); for (const end = Date.now() + 30000; !existsSync(cfg.set + '/member-done');) { if (Date.now() > end) throw new Error('no member was changed'); await sleep(50); }
  await page.reload({ waitUntil: 'load' }); await ready(); await until(function () { const h = __app.shell.host(), a = h.state('structure'); return a && a.state === 'stale' && !!h.kit.state().results.structure; }, 'one node out of date', 20000); await d.toView('results'); await sleep(500); S.member = await looks(); await look1('set_member'); S.member.stage = await d.stage('node');
  S.again = await run(cfg.set + '/heard'); await d.toView('results'); await drawn(); S.mended = await looks();
}

let code = 0;
try { d = await launch(cfg, obs); await (cfg.set ? several() : run()); } catch (err) { obs.error = String(err && err.stack || err); code = 1; if (d) { try { await d.shot('failed'); } catch (e) { /* the page is gone */ } } }
finally {
  try { obs.appErrors = await d.ev(function () { return __app.errors.slice(); }); } catch (e) { obs.appErrors = null; }
  obs.unexpected = unexpected(obs.console, cfg.expected.map(function (e) { return Object.assign({}, e, { path: new RegExp(e.path) }); }));
  if (d) await d.end();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(code);
