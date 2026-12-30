/* page_drive.mjs -- what a driver of the application's pages needs of headless Chrome (specs/SPEC.md block 96b, E-e): used by
 * host_check.mjs and by the page blocks' own drivers (98 to 102).
 *
 *   const obs = observations(), d = await launch(cfg, obs); try { ... } finally { await d.end(); }
 *
 * observations()        {console, requests, failed, shots, steps}: what a driver writes for its Python suite to assert on
 * launch(cfg, obs)      Chrome with one page of 1440 x 900, listened to; no request leaves this machine
 *   cfg                 {chrome, userDataDir, puppeteerDir, outdir}
 * the driver d
 *   page                puppeteer's page
 *   ev(f, ...args)      f in the page
 *   until(f, what, ms, ...args)
 *                       what f gives once it is true, asked every POLL_MS; after ms (15 s) a picture "timeout" and an error
 *   shot(name)          outdir/name.png of the page as it stands
 *   text(sel)           the trimmed text of the first element, or null
 *   click(sel)          a click on it once it is visible
 *   typeIn(sel, v)      v typed over what an input holds, then Enter
 *   go(hash)            the address after the # changed
 *   ready()             the page of a layout stands (its host is there)
 *   states(subject)     {step: 'done', 'stale', 'not_run' or null} as the host tells the page
 *   settled(want, what, subject)
 *                       the steps of `want` are in those states (up to 90 s: a process's first detection compiles)
 *   quiet()             no run of the page is on its way (in either view)
 *   live(id, args)      the live data `id` of the page's adapter is there for arguments that hold what `args` names
 *   row(id)             a parameter's row: {value, err, focus}, or null. In a layout with two views the step that holds the
 *                       parameter is opened first, in Settings (a row that stands open is only read)
 *   typeRow(id, v)      v typed into that row's field, then Enter
 * for a layout with two views (specs/SPEC.md block G0; the board of the kit's README (17) to (27))
 *   view()              'settings' or 'results', the view on the page
 *   toView(v)           the switch pressed, unless it is there; the view and the address have followed
 *   openStep(id)        Settings, that step open in its lane
 *   stage(id)           {state: its node's words ("Not run", "Out of date: ..."), locked, main: the label of its filled
 *                       button, the page's next thing to do; of the first one when none is filled; null without one}, read in Settings
 *   press(id)           the stage's button pressed, whatever it does
 *   runStage(id)        the stage's button pressed, which must be a run ("Run ...", "Run again"), and every step of it settled:
 *                       done, failed or left out, nothing of it running. -> {step: 'done', 'stale' or 'not_run'}
 *   openResults(stage)  "Open the results" of that stage pressed; Results stands
 *   end()               Chrome closed
 * unexpected(list, expected)
 *                       the errors of a console (obs.console, or a part of it) that `expected` does not name. Chrome writes one
 *                       itself for every answer from 400 on and every request that fails, whatever the page makes of it: a
 *                       driver names those it provokes, each {status: 409 or 'net::ERR_...', path, why}, path the address
 *                       without host and query, or a RegExp. Errors and exceptions of the page's own are never expected.
 *                       -> {errors, unused: the entries of `expected` that nothing met}
 * tour(t)               the selector of data-tour="t"
 *
 * Pure ASCII, LF only. */

import { createRequire } from 'node:module';
import { join } from 'node:path';

export const POLL_MS = 40, WAIT_MS = 15000, VISIBLE_MS = 8000, RUN_MS = 90000;
export const VIEWPORT = { width: 1440, height: 900, deviceScaleFactor: 1 };
const FLAGS = ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--disable-sync',
  '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'];   // nothing leaves this machine

export const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
export const tour = function (t) { return '[data-tour="' + t + '"]'; };
export function observations() { return { console: [], requests: [], failed: [], shots: [], steps: {} }; }

export function unexpected(list, expected) {
  const met = new Set(), errors = list.filter(function (m) {
    if (m.type !== 'error' && m.type !== 'pageerror') return false;
    const s = /^Failed to load resource: .*?(?:status of (\d+)|(net::\w+))/.exec(m.text), path = m.url.replace(/^https?:\/\/[^/]+/, '').replace(/[?#].*$/, '');
    if (m.type === 'pageerror' || !s) return true;
    const hit = expected.filter(function (e) { return String(e.status) === (s[1] || s[2]) && (e.path instanceof RegExp ? e.path.test(path) : e.path === path); });
    hit.forEach(function (e) { met.add(e); });
    return !hit.length;
  });
  return { errors: errors, unused: expected.filter(function (e) { return !met.has(e); }).map(function (e) { return e.status + ' ' + e.path; }) };
}

export async function launch(cfg, obs) {
  const puppeteer = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'))('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir, args: FLAGS });
  const page = (await browser.pages())[0] || await browser.newPage();
  await page.setViewport(VIEWPORT);
  page.on('console', function (m) { obs.console.push({ type: m.type(), text: m.text(), url: (m.location() || {}).url || '' }); });
  page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e && e.stack || e), url: '' }); });
  page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method(), epoch: r.headers()['x-sbitool-project'] || null }); });

  const d = { browser: browser, page: page };
  d.ev = function (f, ...a) { return page.evaluate(f, ...a); };
  d.shot = async function (name) { const p = join(cfg.outdir, name + '.png'); await page.screenshot({ path: p }); obs.shots.push(p); return p; };
  d.until = async function (f, what, ms, ...a) {
    const end = Date.now() + (ms || WAIT_MS);
    for (;;) {
      let v = null;
      try { v = await d.ev(f, ...a); } catch (e) { v = null; }        // the page is being loaded
      if (v) return v;
      if (Date.now() > end) { await d.shot('timeout'); throw new Error('timed out waiting for ' + what); }
      await sleep(POLL_MS);
    }
  };
  d.text = function (sel) { return d.ev(function (s) { const e = document.querySelector(s); return e ? e.textContent.trim() : null; }, sel); };
  // the kit keeps a Problem's details closed until its row is pressed, and one row open at a time (kit bd7ee79, README
  // (15) 1). A test that reads a Problem's explanation or takes one of its fixes opens the row first: `match` (a text of
  // the row's heading) opens that row and leaves it open; without it each row is opened in turn. Returns the list's text
  // after each opening, joined by a line break.
  // In a layout with two views the list stands in the popover of a stage's badge ("badge-<stage>"), which the caller opens.
  d.openProblems = async function (match) {
    const BOX = '[data-tour="problems"],[data-tour="set-pop"]', ROWS = '[data-tour="problems"] .kt-prh,[data-tour="set-pop"] .kt-prh', n = await d.ev(function (s) { return document.querySelectorAll(s).length; }, ROWS), out = [];
    for (let i = 0; i < n; i++) {
      const did = await d.ev(function (s, i, m) { const b = document.querySelectorAll(s)[i]; if (!b || (m && b.textContent.indexOf(m) < 0)) return false; if (b.getAttribute('aria-expanded') !== 'true') b.click(); return true; }, ROWS, i, match || '');
      if (!did) continue;
      await sleep(200); out.push(await d.text(BOX));
    }
    return out.join('\n');
  };
  d.click = async function (sel) { await page.waitForSelector(sel, { visible: true, timeout: VISIBLE_MS }); await page.$eval(sel, function (e) { e.click(); }); };
  d.typeIn = async function (sel, v) {
    await page.waitForSelector(sel, { visible: true, timeout: VISIBLE_MS });
    await page.$eval(sel, function (e) { e.focus(); e.select(); });
    await page.keyboard.type(String(v)); await page.keyboard.press('Enter');
  };
  d.go = function (hash) { return d.ev(function (h) { location.hash = h; }, hash); };
  d.ready = function () { return d.until(function () { return !!(window.__app && __app.shell && __app.shell.ready && __app.shell.host() && document.querySelector('.kt')); }, 'the page', 30000); };
  d.states = function (subject) { return d.ev(function (s) { const h = __app.shell.host(), o = {}; h.steps.forEach(function (q) { const a = h.state(q.id, s); o[q.id] = a && a.state; }); return o; }, subject); };
  d.settled = function (want, what, subject) {
    return d.until(function (s, w) { const h = __app.shell.host(); return !!h && Object.keys(w).every(function (k) { const a = h.state(k, s); return a && a.state === w[k]; }); }, what, RUN_MS, subject, want);
  };
  // the kit's Cancel, on the Run card of one view or on a stage's button of the other, and the host's own runs, which Results shows without a button
  const CANCEL = '[data-tour="run-cancel"],[data-tour^="cancel-"]:not([data-tour="cancel-line"])';
  d.quiet = function () { return d.until(function (sel) { const h = __app.shell.host(); return !document.querySelector(sel) && !!h && !Object.keys(h.runs).length; }, 'the page at rest', 20000, CANCEL); };
  d.live = function (id, args) {
    return d.until(function (i, w) { const q = __app.shell.host().data.host.live[i]; return !q.waiting && q.args && Object.keys(w || {}).every(function (k) { return JSON.stringify(q.args[k]) === JSON.stringify(w[k]); }); }, 'the live data "' + id + '"', RUN_MS, id, args);
  };
  // in a layout with two views: the step whose settings hold the parameter's row, opened
  const rowOpen = async function (id) {
    if (await d.view() === null) return;
    await d.toView('settings');
    const step = await d.ev(function (i) { const r = document.getElementById('kt-par-' + i), t = r && r.closest('[data-step]'); return t ? t.getAttribute('data-step') : null; }, id);
    if (step !== null) await d.openStep(step);
  };
  d.row = async function (id) {
    await rowOpen(id);
    return d.ev(function (i) { const r = document.getElementById('kt-par-' + i), e = r && r.querySelector('.kt-perr, .kt-bde.hard[role="alert"]'), n = r && r.querySelector('.kt-num, .kt-bdf'); return r ? { value: n ? n.value : null, err: e ? e.textContent.trim() : null, focus: r.contains(document.activeElement) } : null; }, id);
  };
  d.typeRow = async function (id, v) { await rowOpen(id); await d.typeIn('#kt-par-' + id + ' .kt-num, #kt-par-' + id + ' .kt-bdf', v); };
  // ---- two views
  d.view = function () { return d.ev(function () { const b = document.querySelector('[data-tour="view-switch"] [aria-checked="true"]'); return b ? b.id.replace('phase-', '') : null; }); };
  d.toView = async function (v) {
    if (await d.view() !== v) await d.click(tour('phase-' + v));
    await d.until(function (w) { return !!document.querySelector('[data-tour="phase-' + w + '"][aria-checked="true"]') && !!document.querySelector('[data-tour="settings-view"]') === (w === 'settings'); }, 'the view ' + v, WAIT_MS, v);
    await d.until(function (w) { const m = /^#\/[a-z]+\/(settings|results)$/.exec(location.hash); return !m || m[1] === w; }, 'the address of ' + v, WAIT_MS, v);
  };
  d.openStep = async function (id) {
    await d.toView('settings');
    const open = function (s) { const e = document.querySelector('[data-step="' + s + '"]'); return !!e && e.classList.contains('open'); };
    if (!await d.ev(open, id)) await d.click(tour('row-' + id));
    await d.until(open, 'the step ' + id + ' open', WAIT_MS, id); await sleep(300);      // it slides open in 220 ms
  };
  d.stage = async function (id) {
    await d.toView('settings');
    return d.ev(function (g) {
      const h = document.querySelector('[data-tour="stage-head-' + g + '"]'), F = '[data-tour="stage-foot-' + g + '"] .kt-bdgo', f = document.querySelector(F + '.main') || document.querySelector(F), k = h && h.querySelector('.kt-bdlk');
      return h ? { state: h.querySelector('.kt-bdnd').getAttribute('aria-label').replace(/^Stage \d+: /, ''), locked: !!k && !k.classList.contains('free'), main: f ? f.textContent.trim() : null } : null;
    }, id);
  };
  d.press = async function (id) { await d.toView('settings'); await d.click(tour('stage-foot-' + id) + ' .kt-bdgo'); };
  d.runStage = async function (id) {
    const q = await d.stage(id);
    if (!await d.ev(function (g) { return !!document.querySelector('[data-tour="run-' + g + '"]'); }, id)) throw new Error('the button of ' + id + ' does not run it: ' + JSON.stringify(q));
    await d.press(id); await sleep(60);                             // the button says Cancel by now
    return d.until(function (g) {
      const h = __app.shell.host(), foot = document.querySelector('[data-tour="stage-foot-' + g + '"] .kt-bdgo'), out = {}; if (!h || !foot || /^(Cancel|Computing)$/.test(foot.textContent.trim())) return null;
      const s = h.L.views.stages.filter(function (x) { return x.id === g; })[0].steps; s.forEach(function (x) { out[x] = (h.state(x) || { state: null }).state; });
      return s.every(function (x) { return out[x] !== null && !h.runs[h._key() + ' ' + x]; }) ? out : null;
    }, 'the stage ' + id + ' settled', RUN_MS, id);
  };
  d.openResults = async function (id) { await d.toView('settings'); await d.click(tour('open-results-' + id)); await d.toView('results'); };
  d.end = async function () { try { await browser.close(); } catch (e) { obs.closeError = String(e); } };
  return d;
}
