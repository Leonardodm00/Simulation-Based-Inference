/* dynamics_check.mjs -- the Neuronal dynamics page in headless Chrome over the real server and a real project (specs/SPEC.md
 * block 99, T99g). Started by test_smoke_tool_page_dynamics.py, which made the project (spike trains, Processing not run) and
 * asserts on what this driver saw. Run: node dynamics_check.mjs CONFIG.json
 * CONFIG {base, token, outdir, out, chrome, userDataDir, puppeteerDir, subject, other, processing: [steps], audit}
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
import { launch, observations, sleep, tour as T } from './page_drive.mjs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), SUBJ = cfg.subject, obs = observations();
let d = null;

// in the page: what a panel holds on the screen
const look = function () {
  const h = __app.shell.host(), S = h.kit.state(), R = S.results, D = h.data.rec[S.subject] || {}, list = function (a) { return a ? Array.from(a) : null; };
  return { subject: S.subject, params: S.params, T: D.T, ids: D.ids || null, active: D.active ? Object.keys(D.active).map(Number) : null, marks: h.L.time.marks(S).map(function (m) { return [m.kind, m.t0, m.t1]; }),
    rates: R.rates ? { pop: list(R.rates.pop), t: list(R.rates.t), bursts: R.rates.bursts, E: R.rates.E, ids: R.rates.ids, digest: R.rates.digest } : null,
    pca: R.pca ? { Y0: list(R.pca.Y[0]), lam: list(R.pca.lam), V0: list(R.pca.V[0]), kstar: R.pca.kstar, nk: R.pca.nk, digest: R.pca.digest, cent: R.pca.cent.length } : null };
};
const icon = function (p) {                                            // the status mark's name, and the reason an empty picture holds
  const h = __app.shell.host(), S = h.kit.state(), q = h.L.panels.filter(function (x) { return x.id === p; })[0], e = document.querySelector('[data-tour="status-' + p + '"]'), w = q.pending(Object.assign({ axes: [0, 1, 2] }, S, { view: S.views[p] || {} }));
  return [e ? e.getAttribute('aria-label') || e.title : null, w && w.none];
};

async function run() {
  const S = obs.steps, { page, ev, until, shot, text, click, typeIn, go, ready, settled, quiet } = d;
  const has = function (what) { return until(function (s) { const R = __app.shell.host().kit.state().results; return s.every(function (q) { return !!R[q]; }); }, 'the results on the page', 30000, what); };
  await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/dynamics', { waitUntil: 'load' });
  // ---- Processing has not run: every panel says so, with the way there
  await ready();
  S.bare = { look: await ev(look), errors: await ev(function () { return __app.shell.host().errors; }), names: {} };
  for (const p of ['decay', 'loadings', 'path', 'comps']) S.bare.names[p] = await ev(icon, p);
  await click(T('status-path')); await sleep(200); S.bare.link = await ev(function (s) { const a = document.querySelector(s); return a && [a.textContent.trim(), a.getAttribute('href')]; }, T('status-link')); await shot('bare'); await page.keyboard.press('Escape');
  await click(T('preset-playback')); await sleep(300); S.bare.names.activity = await ev(icon, 'activity'); S.bare.names.play = await ev(icon, 'play'); await shot('bare_playback'); await click(T('preset-overview'));
  // Run is disabled, and says why
  S.bare.run = await ev(function (s) { const b = document.querySelector(s), h = __app.shell.host(); return { disabled: b.disabled, title: b.title, problems: h.L.problems(h.kit.state()).map(function (q) { return [q.severity, q.name, q.line]; }) }; }, T('run-go'));
  await click(T('run-open')); await sleep(200); await d.openProblems(); S.bare.told = await text(T('problems')); await shot('bare_run'); await click(T('run-close'));
  // ---- Processing, by its engine; the page is opened again (P99-2)
  await ev(async function (c) { const a = __app.shell.api; for (const s of c.processing) for (const u of [c.subject, c.other]) { const j = await a.follow(await a.start('processing', 'run', { subject: u, step: s })); if (j.state !== 'done') throw new Error(s + ': ' + JSON.stringify(j.error)); } }, cfg);
  await page.reload({ waitUntil: 'load' }); await ready(); await settled({ rates: 'not_run', pca: 'not_run' }, 'the states', SUBJ);
  S.ready = await ev(look); await click(T('preset-playback')); await sleep(400); await shot('raster_before'); await click(T('preset-overview')); await sleep(200);
  // ---- Run
  await click(T('run-go')); await settled({ rates: 'done', pca: 'done' }, 'the run', SUBJ); await quiet(); await has(['rates', 'pca']); await sleep(400);
  S.ran = await ev(look); S.ran.stats = {}; for (const p of ['decay', 'loadings', 'path', 'comps']) S.ran.stats[p] = await ev(icon, p); await shot('ran');
  await click(T('info-path')); await sleep(200); S.ran.info = await text(T('info-result')); await page.keyboard.press('Escape');
  // ---- five electrodes with the picker, "Use for the computation", run
  await click(T('tool-path-pick')); await sleep(200);
  await ev(function (E) { __app.shell.host().kit.select(E.map(function (e) { return 'e' + e; }), 'set'); }, cfg.five); await sleep(200); await shot('picker');
  await ev(function () { const b = Array.from(document.querySelectorAll('button')).filter(function (q) { return q.textContent.trim() === 'Use for the computation'; })[0]; if (b.disabled) throw new Error('disabled'); b.click(); });
  await settled({ rates: 'stale', pca: 'stale' }, 'both stale', SUBJ); await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
  await click(T('run-go')); await settled({ rates: 'done', pca: 'done' }, 'the second run', SUBJ); await quiet(); await until(function (n) { const R = __app.shell.host().kit.state().results; return R.rates.E === n && R.pca && R.pca.from === R.rates.digest; }, 'the five', 20000, cfg.five.length); await sleep(300);
  S.five = await ev(look); await shot('five');
  // ---- a reload keeps it; one parameter of the PCA leaves the rates done; the share makes both stale
  await page.reload({ waitUntil: 'load' }); await ready(); await has(['rates', 'pca']); S.reloaded = await ev(look);
  await click(T('params-decay')); await typeIn('#kt-par-frac .kt-num', 60); await settled({ rates: 'done', pca: 'stale' }, 'only the PCA stale', SUBJ); await typeIn('#kt-par-frac .kt-num', 80); await settled({ rates: 'done', pca: 'done' }, 'as it was', SUBJ); await page.keyboard.press('Escape');
  await click(T('params-path')); await sleep(200); await shot('share'); S.share = await ev(function () { const r = document.getElementById('kt-par-burst_min_fraction'); return r.textContent; });
  await typeIn('#kt-par-burst_min_fraction .kt-num', 90); await until(function (s) { const r = document.getElementById('kt-par-burst_min_fraction'); return !!r.querySelector('.kt-perr'); }, 'the share refused in its row'); S.shareErr = (await d.row('burst_min_fraction')).err;
  await typeIn('#kt-par-burst_min_fraction .kt-num', 40); await settled({ rates: 'stale', pca: 'stale' }, 'the share: both stale', SUBJ); await typeIn('#kt-par-burst_min_fraction .kt-num', 5); await settled({ rates: 'done', pca: 'done' }, 'the share back', SUBJ); await page.keyboard.press('Escape');
  // ---- a PCA that the engine refuses at the run: two electrodes, one of them silent over the span
  const five = await ev(look), put = async function (o) { await ev(function (q) { const k = __app.shell.host().kit; Object.keys(q).forEach(function (i) { k.setParam(i, q[i]); }); }, o); await ev(function () { return __app.shell.host()._flush(); }); };
  await put({ electrodes: cfg.silent, span_to_end: false, span_end: 9, n_keep: 1 }); await settled({ rates: 'stale', pca: 'stale' }, 'stale for the two', SUBJ);
  await click(T('run-go')); await until(function (s) { const e = document.querySelector(s); return e && /kt-st-failed/.test(e.innerHTML + e.className); }, 'the PCA failed', 30000, T('run-stepper')); await quiet(); await sleep(400);
  S.refused = { step: await ev(function (s) { const e = document.querySelector(s); return [e.className, e.outerHTML]; }, T('stp-pca')), count: await ev(function (s) { const e = document.querySelector(s); return e && e.textContent.trim(); }, T('status-run')), states: await d.states(SUBJ), panels: {} };
  for (const p of ['decay', 'loadings', 'path', 'comps']) S.refused.panels[p] = await ev(icon, p);
  await click(T('status-decay')); await sleep(200); S.refused.told = await text(T('status-pop')) || await ev(function () { return document.querySelector('.kt-pop').textContent; }); await shot('refused'); await page.keyboard.press('Escape'); await click(T('run-open')); await sleep(200); await shot('refused_run'); await click(T('run-close'));
  await put({ electrodes: cfg.five, span_to_end: true, n_keep: 3 }); await until(function () { const a = __app.shell.host().state('rates', __app.shell.host().subj); return a && a.state === 'stale'; }, 'stale for the five'); await click(T('run-go')); await settled({ rates: 'done', pca: 'done' }, 'the five again', SUBJ); await quiet();
  await until(function (n) { const R = __app.shell.host().kit.state().results; return R.rates.E === n && R.pca && R.pca.from === R.rates.digest; }, 'the five on the page', 20000, cfg.five.length); S.again = [five.pca.Y0, (await ev(look)).pca.Y0];
  // ---- playback moves the marker; a wheel over Trajectories leaves Playback's camera
  await click(T('settings-open')); await sleep(100); await page.keyboard.press('Escape');
  await click(T('settings-open')); await click(T('settings-layer-standard')); await page.keyboard.press('Escape'); await click(T('preset-playall')); await sleep(500);
  const bits = function (p) { return ev(function (q) { const cv = document.querySelector('[data-tour="cv-' + q + '"]') || document.querySelector('[data-tour="panel-' + q + '"] canvas'); return cv.toDataURL().length + ':' + cv.toDataURL().slice(-4000); }, p); };
  const play0 = await bits('play'), path0 = await bits('path'); const box = await ev(function () { const cv = document.querySelector('[data-tour="cv-path"]') || document.querySelector('[data-tour="panel-path"] canvas'), r = cv.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await page.mouse.move(box[0], box[1]); await page.mouse.wheel({ deltaY: -400 }); await sleep(500); S.wheel = { path: await bits('path') !== path0, play: await bits('play') === play0 }; await shot('wheel');
  await click(T('timenav-play')); const seen = new Set(); for (let i = 0; i < 6; i++) { await sleep(150); seen.add(await ev(function () { return __app.shell.host().kit.state().play; })); } S.playing = Array.from(seen); await click(T('timenav-play')); await shot('played');
  // ---- the other recording, and back
  const choose = async function (u) {
    await ev(function (v) { const s = document.querySelector('.kt select'); s.value = v; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); }, u);
    await until(function (v) { const h = __app.shell.host(), S1 = h.kit.state(); return S1.subject === v && h.data.rec[v] && h.data.rec[v].ids; }, 'the recording ' + u, 15000, u); await sleep(400);
  };
  await choose(cfg.other); S.other = await ev(look); await shot('other');
  await choose(SUBJ); await has(['rates', 'pca']); S.back = await ev(look);
  await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'the front page', 15000);
  // ---- one picture exported, from the records
  S.picture = await ev(async function (u) {
    const all = await __app.shell.panels({ subject: u }), a = __app.shell.api, sent = {}, api = Object.assign({}, a, { newUpload: async function () { return 'none'; }, putUpload: async function (id, name, blob, drawn) { const m = await createImageBitmap(blob); sent[name] = { w: m.width, h: m.height, bytes: blob.size, drawn: drawn }; } });
    const r = await __app.shell.figures({ api: api, plan: { figures: ['path', 'activity', 'loadings'].map(function (p) { return { name: p, layout: 'dynamics', subject: u, panel: p, digests: {} }; }) } });
    return { panels: all.dynamics, sent: sent, missing: r.missing };
  }, SUBJ);
  // ---- the looks
  S.looks = [];
  for (const pal of ['forest', 'teal', 'rose', 'olive']) {
    await ev(function (p) { return __app.shell.api.call('project', 'set_settings', { changes: { palette: p, layer: 'guided' } }); }, pal);
    await go('#/'); await until(function () { return !!document.querySelector('.fr'); }, 'front', 8000);
    await go('#/dynamics'); await ready(); await has(['rates', 'pca']); await sleep(500);
    for (const size of pal === 'rose' ? [[1440, 900], [1100, 760], [1750, 1245]] : [[1440, 900]]) for (const preset of ['overview', 'playback']) {
      await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: 1 }); await click(T('preset-' + preset)); await sleep(600);
      const name = 'look_' + pal + '_' + size[0] + '_' + preset; await shot(name); let found = null;
      if (cfg.audit) { await page.evaluate(readFileSync(cfg.audit, 'utf8')); found = await ev(async function () { const a = await window.__dcAudit({}); return (a.findings || a).map(function (q) { return { kind: q.kind, severity: q.severity, a: q.a && q.a.path, text: q.a && q.a.text, b: q.b && q.b.text }; }); }); }
      S.looks.push({ name: name, findings: found });
    }
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  }
  // ---- the drawing time on synthetic values of real size: 1000 electrodes, 15000 bins, 300 s (this page is left at once)
  S.times = await ev(function (u) {
    const h = __app.shell.host(), E = 1000, K = 15000, T = 300, D = h.data.rec[u], had = Object.assign({}, D), P0 = h.kit.state(), out = {};
    let seed = 1; const rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    D.ids = Array.from({ length: E }, function (x, i) { return i; }); D.T = T; D.trains = {}; D.active = {}; D.mfr = {}; D.place = {}; D.rows = 25; D.cols = 40; let n = 0;
    D.ids.forEach(function (e) { const t = Float64Array.from({ length: 1500 }, function () { return rnd() * T; }).sort(); D.trains[e] = t; n += t.length; D.active[e] = true; D.mfr[e] = 5; D.place[e] = [Math.floor(e / 40), e % 40]; });
    const t = Float64Array.from({ length: K }, function (x, k) { return (k + 0.5) * 0.02; }), Y = Array.from(t, function (s) { return Float64Array.of(100 * Math.sin(s) + rnd(), 50 * Math.cos(1.3 * s) + rnd(), 20 * Math.sin(0.7 * s) + rnd()); }), bursts = Array.from({ length: 60 }, function (x, i) { return [5 * i + 1, 5 * i + 1.6]; });
    const rates = { t: t, pop: Float64Array.from(t, function (s) { return 5 + Math.sin(s); }), ids: D.ids, dropped: 0, K: K, E: E, dt: 0.02, t0: 0, t1: T, bursts: bursts, need: 50, nActive: E, minFraction: 0.05, digest: 'synthetic' };
    const lam = Float64Array.from({ length: E }, function (x, i) { return 1000 / (i + 1); }), tot = lam.reduce(function (a, b) { return a + b; }, 0); let acc = 0; const Fr = lam.map(function (v) { acc += v; return acc / tot; });
    const pca = { Y: Y, nk: 3, held: [0.4, 0.2, 0.1], lam: lam, F: Fr, kstar: 100, tot: tot, q: E, V: Array.from({ length: 10 }, function () { return Float64Array.from({ length: E }, function () { return rnd() - 0.5; }); }), cent: bursts.map(function (q, i) { return { id: 'b' + (i + 1), name: 'burst ' + (i + 1), t0: q[0], t1: q[1], c: [1, 1, 1], n: 30 }; }), inBurst: 1, outBurst: 0, nIn: 1800, E: E, digest: 'synthetic2', from: 'synthetic' };
    const R = {}; R[u] = { rates: rates, pca: pca }; const W = {}; W[u] = P0.ran; h.kit.patch({ results: R, ran: W });
    const time = {}; time[u] = [0, T]; h.kit.patch({ time: time });
    ['path', 'play', 'activity', 'decay', 'loadings', 'comps'].forEach(function (p) { const ms = []; for (let i = 0; i < 4; i++) { const a = performance.now(), cv = h.kit.figure(p, { w: 900, h: 520, scale: 1 }); cv.getContext('2d').getImageData(0, 0, 1, 1); ms.push(performance.now() - a); } out[p] = [ms[0], ms.slice(1).sort(function (a, b) { return a - b; })[1]]; });
    return { ms: out, spikes: n, K: K, E: E };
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
