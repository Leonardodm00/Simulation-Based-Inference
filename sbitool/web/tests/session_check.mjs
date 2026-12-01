/* session_check.mjs -- drives the session's page (specs/SPEC.md block 54) in headless Chrome against block 50's REAL
 * server on a REAL Session, and writes what it observed to a JSON file; the Python suite
 * (sbitool/tests/test_smoke_tool_page_session.py) builds the bundle, the recording and the server, runs this script
 * and asserts, comparing what the page shows with the engine's own answers.
 *
 * Run: node session_check.mjs CONFIG.json
 *   CONFIG: {base, token, outdir, out, chrome, userDataDir, puppeteerDir, scenario: "page" | "gallery", sizes,
 *            hold, release, release2, exclude (an electrode id), keysLeft (shift steps of the span's end)}
 *   puppeteer-core from puppeteerDir (the render harness's node_modules); the suite SKIPs without it.
 *
 * The audit is analysis_check.mjs's (the render harness's rule G8, its equivalent here), copied: every visible DOM
 * text box against every other of another element, an element that clips its text without an ellipsis, and the
 * words drawn on each canvas (fillText, logged by a hook installed before the page loads): two words of one canvas
 * overlapping, or a word past the canvas's edge; and each canvas's ink (a blank canvas has none).
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { driver: null, console: [], requests: [], failed: [], shots: [], steps: {}, audits: [] };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

const HOOK = function () {
  const P = CanvasRenderingContext2D.prototype, fill = P.fillText, clr = P.clearRect;
  window.__words = new WeakMap();
  P.fillText = function (s, x, y) {
    const c = this.canvas, L = window.__words.get(c) || [];
    const m = this.measureText(String(s)), t = this.getTransform(), dpr = t.a || 1;
    const al = this.textAlign, w = m.width, asc = m.actualBoundingBoxAscent || 6, desc = m.actualBoundingBoxDescent || 2;
    let x0 = x; if (al === 'center') x0 = x - w / 2; else if (al === 'right' || al === 'end') x0 = x - w;
    L.push({ s: String(s), x0: (t.e + x0 * dpr) / dpr, x1: (t.e + (x0 + w) * dpr) / dpr, y0: (t.f + (y - asc) * t.d) / dpr, y1: (t.f + (y + desc) * t.d) / dpr });
    window.__words.set(c, L); return fill.apply(this, arguments);
  };
  P.clearRect = function (x, y, w, h) {
    const c = this.canvas, t = this.getTransform(), sx = t.a || 1;
    if (x <= 0 && y <= 0 && (x + w) * sx >= c.width - 1 && (y + h) * (t.d || 1) >= c.height - 1) window.__words.set(c, []);
    return clr.apply(this, arguments);
  };
};

const AUDIT = function () {
  const vis = function (el) { for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false; } return true; };
  const clipRect = function (el, r) { let a = { l: r.left, t: r.top, r: r.right, b: r.bottom };
    for (let e = el; e && e.nodeType === 1 && e !== document.body; e = e.parentElement) { const s = getComputedStyle(e);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') { const q = e.getBoundingClientRect(); a = { l: Math.max(a.l, q.left), t: Math.max(a.t, q.top), r: Math.min(a.r, q.right), b: Math.min(a.b, q.bottom) }; } }
    a.l = Math.max(a.l, 0); a.t = Math.max(a.t, 0); a.r = Math.min(a.r, innerWidth); a.b = Math.min(a.b, innerHeight); return a; };
  const texts = [], tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    if (!n.nodeValue.trim()) continue; const el = n.parentElement; if (!el || !vis(el) || el.closest('script,style,noscript')) continue;
    const rg = document.createRange(); rg.selectNodeContents(n);
    Array.from(rg.getClientRects()).forEach(function (r) { const c = clipRect(el, r); if (c.r - c.l > 0.5 && c.b - c.t > 0.5) texts.push({ el: el, s: n.nodeValue.trim().slice(0, 60), r: c }); });
  }
  const own = function (top, el) { return top && (top === el || el.contains(top) || top.contains(el)); };
  const overlaps = [];
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const A = texts[i], B = texts[j]; if (A.el === B.el || A.el.contains(B.el) || B.el.contains(A.el)) continue;
    const w = Math.min(A.r.r, B.r.r) - Math.max(A.r.l, B.r.l), h = Math.min(A.r.b, B.r.b) - Math.max(A.r.t, B.r.t);
    if (w <= 1 || h <= 1) continue;
    const top = document.elementFromPoint((Math.max(A.r.l, B.r.l) + Math.min(A.r.r, B.r.r)) / 2, (Math.max(A.r.t, B.r.t) + Math.min(A.r.b, B.r.b)) / 2);
    if (!(own(top, A.el) && own(top, B.el))) continue;
    overlaps.push([A.s, B.s, Math.round(w), Math.round(h)]);
  }
  const clipped = [];
  document.querySelectorAll('body *').forEach(function (e) { if (!vis(e) || e.closest('svg')) return; const s = getComputedStyle(e);
    if (!(s.overflowX === 'hidden' || s.overflowX === 'clip')) return; if (s.textOverflow === 'ellipsis') return;
    const hasText = Array.from(e.childNodes).some(function (c) { return c.nodeType === 3 && c.nodeValue.trim(); }); if (!hasText) return;
    if (e.scrollWidth > e.clientWidth + 1) clipped.push([e.className || e.tagName, (e.textContent || '').trim().slice(0, 60), e.scrollWidth, e.clientWidth]); });
  const canvasOverlaps = [], canvasOut = [], canvases = [];
  document.querySelectorAll('canvas').forEach(function (c) { if (!vis(c)) return; const r = c.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return;
    if (r.bottom < 0 || r.top > innerHeight) return;
    const L = (window.__words && window.__words.get(c)) || [], cw = c.width / (window.devicePixelRatio || 1), ch = c.height / (window.devicePixelRatio || 1);
    const seen = {}, W = L.filter(function (q) { const k = q.s + '|' + Math.round(q.x0) + '|' + Math.round(q.y0); if (seen[k]) return false; seen[k] = 1; return true; });
    for (let i = 0; i < W.length; i++) { const a = W[i]; if (a.x0 < -1 || a.x1 > cw + 1 || a.y0 < -1 || a.y1 > ch + 1) canvasOut.push([c.getAttribute('data-cv'), a.s, Math.round(a.x0), Math.round(a.x1), Math.round(a.y0), Math.round(a.y1), cw, ch]);
      for (let j = i + 1; j < W.length; j++) { const b = W[j], w = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0), h = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0);
        if (w > 1 && h > 1) canvasOverlaps.push([c.getAttribute('data-cv'), a.s, b.s, Math.round(w), Math.round(h)]); } }
    let drawn = 0; try { const x = c.getContext('2d'), d = x.getImageData(0, 0, c.width, c.height).data, c0 = [d[0], d[1], d[2], d[3]];
      for (let k = 0; k < d.length; k += 16) if (d[k] !== c0[0] || d[k + 1] !== c0[1] || d[k + 2] !== c0[2] || d[k + 3] !== c0[3]) drawn++; } catch (e) { drawn = -1; }
    canvases.push({ cv: c.getAttribute('data-cv'), w: Math.round(r.width), h: Math.round(r.height), drawn: drawn, words: W.length }); });
  return { texts: texts.length, overlaps: overlaps, clipped: clipped, canvasOverlaps: canvasOverlaps, canvasOut: canvasOut, canvases: canvases };
};

// the markers of sec. 2.8's items, by the step they are on (the suite asserts which layer shows which)
const MARKERS = ['sec-recording', 'probe', 'raster', 'single', 'sec-regions', 'regions-table', 'extraction', 'sec-model', 'model-kv', 'model-calib', 'model-card',
  'model-file', 'model-software', 'model-training', 'model-search', 'model-author', 'author-commands', 'card-body', 'author-command', 'sec-inference', 'span-slider', 'run-draws',
  'run-seed-f', 'run-batch-f', 'run-btn', 'example-window', 'sec-posterior', 'result', 'result-gate', 'post-coordinate', 'see-windows', 'sec-windows', 'win-device', 'win-view',
  'win-posterior', 'wpost-gate', 'pairs', 'by-network', 'win-list', 'sec-summary', 'sum-data', 'sum-posterior', 'command', 'command-line'];

async function main() {
  const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
  const puppeteer = req('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run'] });
  obs.driver = 'puppeteer-core (' + cfg.puppeteerDir + ')';
  try {
    const page = await browser.newPage();
    await page.evaluateOnNewDocument(HOOK);
    page.on('console', function (m) { const l = m.location() || {}; obs.console.push({ type: m.type(), text: m.text(), url: l.url || '' }); });
    page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e), url: '' }); });
    page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method() }); });
    page.on('requestfailed', function (r) { obs.failed.push({ url: r.url(), error: (r.failure() || {}).errorText || '' }); });
    const ev = function (expr) { return page.evaluate(expr); };
    const size = async function (sz) { const p = sz.split('x').map(Number); await page.setViewport({ width: p[0], height: p[1], deviceScaleFactor: 1 }); await sleep(200); };
    const shot = async function (name) { const p = join(cfg.outdir, name + '.png'); await page.screenshot({ path: p }); obs.shots.push(p); return p; };
    const audit = async function (name) { const a = await ev('(' + AUDIT.toString() + ')()'); a.name = name; obs.audits.push(a); return a; };

    if (cfg.scenario === 'gallery') {
      for (const pal of ['forest', 'teal', 'rose', 'olive']) {
        await page.setViewport({ width: 1440, height: 1400, deviceScaleFactor: 1 });
        await page.goto(cfg.base + '/web/tests/draw_gallery.html?session=1&palette=' + pal, { waitUntil: 'load' });
        const t1 = Date.now() + 30000; while (Date.now() < t1 && !(await ev('!!(window.__gallery && window.__gallery.done)'))) await sleep(100);
        obs.steps['gallery_' + pal] = await ev('JSON.parse(JSON.stringify(window.__gallery))');
        await shot('gallery_' + pal);
      }
      return;
    }

    const idle = async function (ms) { const t1 = Date.now() + (ms || 60000); let ok = 0;
      while (Date.now() < t1) { const q = await ev("(function(){var A=window.__app||{},S=A.shell,P=A.session;if(!S||!P||!S.data)return false;" +
          "if(P.busy())return false;var w=Object.keys(P.panels).some(function(k){return P.panels[k].waiting});return !w})()");
        ok = q ? ok + 1 : 0; if (ok >= 4) return true; await sleep(150); }
      return false; };
    const click = async function (sel) { const r = await ev('(function(){var e=document.querySelector(' + JSON.stringify(sel) + ');if(!e)return false;e.click();return true})()');
      if (!r) throw new Error('nothing to click: ' + sel); await sleep(80); };
    const text = function (sel) { return ev('(function(){var e=document.querySelector(' + JSON.stringify(sel) + ');return e?e.textContent.trim():null})()'); };
    const texts = function (sel) { return ev('Array.from(document.querySelectorAll(' + JSON.stringify(sel) + ')).map(function(e){return e.textContent.trim()})'); };
    const exists = function (sel) { return ev('!!document.querySelector(' + JSON.stringify(sel) + ')'); };
    const diag = function (k) { return ev('JSON.parse(JSON.stringify(window.__app.session.' + k + ' === undefined ? null : window.__app.session.' + k + '))'); };
    const ncalls = function () { return ev('window.__app.session.calls.length'); };
    const callsSince = function (n) { return ev('JSON.parse(JSON.stringify(window.__app.session.calls.slice(' + n + ')))'); };
    const layer = async function (L) { await click('button[data-layer="' + L + '"]'); await sleep(150); };
    const step = async function (s) { await click('[data-step="' + s + '"]'); await sleep(150); await idle(); };
    const stepsShown = function () { return ev('Array.from(document.querySelectorAll("[data-step]")).map(function(b){return b.getAttribute("data-step")})'); };
    const marks = function () { return ev('(' + JSON.stringify(MARKERS) + ').filter(function(m){return !!document.querySelector("[data-tour=\\""+m+"\\"]")})'); };
    const scrollTo = function (y) { return ev('(function(){var s=document.querySelector("[data-tour=scroll]");if(s)s.scrollTop=' + y + ';return true})()'); };
    const waitFor = async function (expr, ms) { const t1 = Date.now() + (ms || 30000); while (Date.now() < t1) { if (await ev(expr)) return true; await sleep(100); } return false; };

    await size(cfg.sizes[0]);
    await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/session', { waitUntil: 'load' });
    await ev('localStorage.clear(); sessionStorage.removeItem("sbitool.session.excluded")');
    await page.goto(cfg.base + '/#/session', { waitUntil: 'load' });
    await waitFor('!!(window.__app && window.__app.session)', 30000);
    await idle();
    obs.steps.load = { href: await ev('location.href'), brand: await text('.brand'), rec: await text('[data-tour=rec-name]'), steps: await stepsShown(), legend: [await text('[data-tour=legend-lo]'), await text('[data-tour=legend-hi]')] };

    // the windows of the span, at the inference step (a job)
    await step('inference');
    obs.steps.windows = { count: await text('[data-tour=win-count]'), diag: await diag('windows'), span: await text('[data-tour=span-text]'), calls: await callsSince(0) };

    // an inference held by the server's wrapper: its progress at each layer, then the result
    let n0 = await ncalls();
    writeFileSync(cfg.hold, 'hold');
    await click('[data-tour=run-btn]');
    await waitFor('!!document.querySelector("[data-tour=prog-time]") && document.querySelector("[data-tour=prog-time]").textContent !== "starting"', 30000);
    const prog = {};
    for (const L of ['guided', 'standard', 'expert']) { await layer(L); await sleep(300);
      prog[L] = { sentence: await text('[data-tour=prog-sentence]'), time: await text('[data-tour=prog-time]'), stages: await texts('[data-tour=prog-stages] span'), counts: await text('[data-tour=prog-counts]'),
        detail: await exists('[data-tour=prog-detail]'), mini: await text('[data-tour=run-summary]'), busy: await text('[data-tour=status-busy]') }; }
    await shot('running_expert'); await layer('guided');
    prog.postNone = (await step('posterior'), await text('[data-tour=post-none]'));
    await step('inference');
    writeFileSync(cfg.release, 'go');
    await waitFor('!window.__app.session.busy() && !!document.querySelector("[data-tour=progress]") && /Done/.test(document.querySelector("[data-tour=prog-sentence]").textContent)', 60000);
    await idle();
    prog.done = { sentence: await text('[data-tour=prog-sentence]'), time: await text('[data-tour=prog-time]') };
    prog.calls = await callsSince(n0);
    obs.steps.progress = prog;

    // the headline at the guided layer
    await step('posterior');
    obs.steps.headline = { diag: await diag('headline'), medians: await texts('[data-tour=post-median]'), intervals: await texts('[data-tour=post-interval]'), names: await ev('Array.from(document.querySelectorAll("[data-tour=post-row]")).map(function(e){return e.getAttribute("data-param")})'),
      flagN: await text('[data-tour=flag-n]'), flagOf: await text('[data-tour=flag-of]'), share: await text('[data-tour=flag-share]'), panels: await diag('panels') };
    await shot('posterior_guided');

    // what each layer shows, step by step
    const layers = {};
    for (const L of ['guided', 'standard', 'expert', 'author']) { await layer(L); layers[L] = { steps: await stepsShown(), marks: {} };
      for (const s of layers[L].steps) { await step(s); await sleep(200); await idle(); layers[L].marks[s] = await marks(); } }
    obs.steps.layers = layers;

    // the windows at the standard layer: the list and the first window's posterior
    await layer('standard'); await step('windows'); await idle();
    obs.steps.winlist = { rows: await ev('Array.from(document.querySelectorAll("[data-tour=windows-table] tbody tr")).map(function(tr){return Array.from(tr.children).map(function(td){return td.textContent.trim()})})'),
      diag: await diag('winList'), wpost: await diag('wpost'), wmed: await ev('Array.from(document.querySelectorAll("[data-tour=wpost-row] .ssp-mono")).map(function(e){return e.textContent.trim()})'), gate: await text('[data-tour=wpost-gate]') };
    await click('[data-tour=win-next]'); await idle();
    obs.steps.winlist.row1 = { wpost: await diag('wpost'), title: await text('[data-tour=win-title]') };
    await layer('expert'); await idle();
    obs.steps.winlist.members = await ev('Array.from(document.querySelectorAll("[data-tour=members-table] tbody tr")).map(function(tr){return Array.from(tr.children).map(function(td){return td.textContent.trim()})})');
    await step('summary'); await idle(); obs.steps.command = { line: await text('[data-tour=command-line]'), notExp: await texts('[data-tour=not-expressed] .ssp-line') };
    await layer('author'); await step('model'); await idle(); obs.steps.author = { cmds: await text('[data-tour=author-commands]'), cmd: await text('[data-tour=author-command]'), body: await text('[data-tour=card-body]') };

    // a second inference held while the posterior is shown: its panels wait, dimmed, under "Computing"
    await layer('guided'); await step('inference');
    writeFileSync(cfg.hold, 'hold');
    n0 = await ncalls();
    await click('[data-tour=run-btn]'); await sleep(300); await step('posterior').catch(function () {});
    await waitFor('!!(window.__app.session.panels.post0 && window.__app.session.panels.post0.waiting)', 20000);
    await sleep(400);
    obs.steps.waiting = { panels: await diag('panels'), busy: await text('[data-tour=status-busy]'), shell: await text('[data-tour=waiting]'), mini: await text('[data-tour=run-summary]') };
    await shot('waiting_posterior');
    writeFileSync(cfg.release2, 'go');
    await waitFor('!window.__app.session.busy()', 60000); await idle();
    obs.steps.waiting.after = { panels: await diag('panels'), headline: await diag('headline') };

    // three sizes, every step, at the guided and the author layers; the four palettes
    for (const sz of cfg.sizes) { await size(sz);
      for (const L of ['guided', 'author']) { await layer(L);
        for (const s of await stepsShown()) { await step(s); await sleep(150); await idle();
          let y = 0, k = 0; const H = await ev('(function(){var s=document.querySelector("[data-tour=scroll]");return s?s.scrollHeight-s.clientHeight:0})()');
          while (true) { await scrollTo(y); await sleep(120); const nm = L + '_' + s + '_' + sz + (k ? '_' + k : ''); await audit(nm); if (k === 0) await shot(nm); if (y >= H || k >= 6) break; y = Math.min(H, y + 600); k++; }
          await scrollTo(0); } } }
    await size(cfg.sizes[0]); await layer('guided');
    for (const pal of ['forest', 'teal', 'olive', 'rose']) { await click('button[data-palette="' + pal + '"]'); await sleep(300);
      for (const s of ['recording', 'posterior']) { await step(s); await idle(); const nm = 'palette_' + pal + '_' + s; await audit(nm); await shot(nm); } }

    // the span: the end handle moved by the keyboard, then a span without a whole window: the engine's refusal
    await step('inference');
    n0 = await ncalls();
    await ev('document.querySelector("[data-tour=span-end]").focus()');
    await page.keyboard.down('Shift'); for (let i = 0; i < 3; i++) { await page.keyboard.press('ArrowLeft'); await sleep(40); } await page.keyboard.up('Shift');
    await sleep(300); await idle();
    obs.steps.span = { t1: await text('[data-tour=span-t1]'), count: await text('[data-tour=win-count]'), calls: await callsSince(n0), diag: await diag('windows') };
    await page.keyboard.down('Shift'); for (let i = 0; i < cfg.keysLeft; i++) { await page.keyboard.press('ArrowLeft'); await sleep(30); } await page.keyboard.up('Shift');
    await sleep(300); await idle();
    n0 = await ncalls();
    obs.steps.refusal = { t1: await text('[data-tour=span-t1]'), count: await text('[data-tour=win-count]') };
    await click('[data-tour=run-btn]');
    await waitFor('!!document.querySelector("[data-tour=run-error]")', 30000); await idle();
    obs.steps.refusal.line = await text('[data-tour=run-error]'); obs.steps.refusal.calls = await callsSince(n0);
    await shot('refusal');

    // excluding an electrode: set_excluded, the subregions asked again, the result dropped
    await step('regions');
    const pt = await ev('window.__app.session.cellXY("regions", ' + cfg.exclude + ')');
    if (!pt) throw new Error('no cell of electrode ' + cfg.exclude);
    await page.mouse.click(pt.x, pt.y); await sleep(150);
    obs.steps.exclude = { sel: await text('[data-tour=excluded-line]') };
    n0 = await ncalls();
    await click('[data-tour=exclude]'); await sleep(300); await idle();
    obs.steps.exclude.calls = await callsSince(n0);
    obs.steps.exclude.line = await text('[data-tour=excluded-line]');
    obs.steps.exclude.rows = await ev('Array.from(document.querySelectorAll("[data-tour=regions-table] tbody tr")).map(function(tr){return Array.from(tr.children).map(function(td){return td.textContent.trim()})})');
    await shot('excluded');
    await step('posterior'); obs.steps.exclude.post = await text('[data-tour=post-none]');
    obs.steps.calls = await callsSince(0);
    obs.steps.missing = await ev('JSON.parse(JSON.stringify(window.__app.missing || {}))');
    obs.steps.errors = await ev('JSON.parse(JSON.stringify(window.__app.errors || []))');
  } finally {
    await browser.close();
    writeFileSync(cfg.out, JSON.stringify(obs));
  }
}
main().catch(function (e) { obs.error = String(e && e.stack ? e.stack : e); writeFileSync(cfg.out, JSON.stringify(obs)); process.exitCode = 1; });
