/* workbench_check.mjs -- drives the preprocessing workbench page (specs/SPEC.md blocks 52 and 53, "Test"; block 53)
 * in headless Chrome against block 50's REAL server on a REAL workbench engine, and writes what it observed to a
 * JSON file; the Python suite (sbitool/tests/test_smoke_tool_page_workbench.py) starts the server, runs one PHASE
 * of this script at a time, calls the same engine directly while the server is idle, and asserts.
 *
 * Run: node workbench_check.mjs CONFIG.json
 *   CONFIG: {phase, base, token, outdir, out, chrome, userDataDir, puppeteerDir (or null), sizes, sidecar, ...}
 *   With puppeteerDir: puppeteer-core from that node_modules folder (the render harness's); without it: Chrome
 *   started with --remote-debugging-port and driven over the DevTools protocol through node's own WebSocket (the
 *   two drivers of block 51's browser_check.mjs, with a viewport size and a script run before the page's).
 * Phases: "rest" (the presets at the three sizes: every canvas drawn, the text audit; the layers; the palettes; the
 * numbers of the map, the box plots and the windows), "work" (the settings, the live preview, a refusal, the
 * exclusion, the span, the view switch, the map's statistic, the comparison, the arrangement, "Computing" over the
 * last drawing, Apply, the configuration block, the compliance in its three states), "trains" (a spike-train
 * recording). Every step's observation is a plain JSON value.
 * The text audit (G8; the render harness's rule, restated here because its runtime is the harness's stand-in, not
 * this application's): every visible text node's client rectangles, clipped by every ancestor that clips; two of different elements that intersect by
 * more than 1 px in both directions are an overlap, unless an opaque element of one of them (a popover, a menu, a
 * sheet) lies above the other; an element that clips (overflow hidden or clip, not a scroller) and cuts its text
 * (scrollWidth > clientWidth + 1, or scrollHeight > clientHeight + 1) without text-overflow: ellipsis is a clip.
 * Words drawn on canvases are logged through a wrapper of fillText (the box measureText gives under the current
 * transform), per canvas: two that overlap by more than 1 px in both directions, or one outside the canvas, are
 * findings too.
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { phase: cfg.phase, driver: null, console: [], requests: [], responses: [], failed: [], steps: {}, shots: [] };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

// ------------------------------------------------------------------ run before the page's own scripts: the canvas words
const PRELUDE = '(' + function () {
  const P = CanvasRenderingContext2D.prototype, orig = P.fillText, clr = P.clearRect;
  window.__words = new Map();
  P.fillText = function (s, x, y, mw) {
    try {
      const c = this.canvas, m = this.measureText(String(s)), t = this.getTransform(), al = this.textAlign, bl = this.textBaseline;
      let x0 = x - (al === 'center' ? m.width / 2 : al === 'right' || al === 'end' ? m.width : 0);
      const asc = m.actualBoundingBoxAscent || 8, des = m.actualBoundingBoxDescent || 2;
      const y0 = y - (bl === 'middle' ? (asc + des) / 2 : bl === 'top' ? 0 : asc);
      const box = { s: String(s), x0: t.a * x0 + t.e, y0: t.d * y0 + t.f, x1: t.a * (x0 + m.width) + t.e, y1: t.d * (y0 + asc + des) + t.f, alpha: this.globalAlpha };
      if (!window.__words.has(c)) window.__words.set(c, []);
      window.__words.get(c).push(box);
    } catch (e) { /* a context without the API */ }
    return orig.apply(this, arguments);
  };
  P.clearRect = function (x, y, w, h) { try { if (x <= 0 && y <= 0 && w * this.getTransform().a >= this.canvas.width && h * this.getTransform().d >= this.canvas.height) window.__words.set(this.canvas, []); } catch (e) { /* */ } return clr.apply(this, arguments); };
} + ')();';

// ------------------------------------------------------------------ the two drivers (block 51's, with a size and the prelude)
async function openPuppeteer() {
  const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
  const puppeteer = req('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  await page.evaluateOnNewDocument(PRELUDE);
  page.on('console', function (m) { const l = m.location() || {}; obs.console.push({ type: m.type(), text: m.text(), url: l.url || '' }); });
  page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e), url: '' }); });
  page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method(), body: r.postData() || null, t: Date.now() }); });
  page.on('response', function (r) { obs.responses.push({ url: r.url(), status: r.status(), method: r.request().method() }); });
  page.on('requestfailed', function (r) { obs.failed.push({ url: r.url(), error: (r.failure() || {}).errorText || '' }); });
  return {
    name: 'puppeteer-core (' + cfg.puppeteerDir + ')',
    goto: function (url) { return page.goto(url, { waitUntil: 'load' }); },
    size: function (w, h) { return page.setViewport({ width: w, height: h, deviceScaleFactor: 1 }); },
    evaluate: function (expr) { return page.evaluate(expr); },
    shot: function (path) { return page.screenshot({ path: path }); },
    close: function () { return browser.close(); }
  };
}

async function openCdp() {
  const proc = spawn(cfg.chrome, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + cfg.userDataDir,
    '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-first-run', '--no-default-browser-check',
    '--font-render-hinting=none', 'about:blank'], { stdio: 'ignore' });
  const portFile = join(cfg.userDataDir, 'DevToolsActivePort');
  const t1 = Date.now() + 20000;
  while (!existsSync(portFile) || readFileSync(portFile, 'utf8').split('\n').length < 2) {
    if (Date.now() > t1) { proc.kill('SIGKILL'); throw new Error('Chrome did not open its DevTools port'); }
    await sleep(50);
  }
  const lines = readFileSync(portFile, 'utf8').split('\n');
  const ws = new WebSocket('ws://127.0.0.1:' + lines[0].trim() + lines[1].trim());
  await new Promise(function (res, rej) { ws.onopen = res; ws.onerror = rej; });
  let id = 0, session = null;
  const waiting = new Map(), handlers = {};
  ws.onmessage = function (m) {
    const msg = JSON.parse(m.data);
    if (msg.id && waiting.has(msg.id)) { const w = waiting.get(msg.id); waiting.delete(msg.id); if (msg.error) w.rej(new Error(msg.error.message)); else w.res(msg.result); }
    else if (msg.method) (handlers[msg.method] || []).forEach(function (f) { f(msg.params); });
  };
  const send = function (method, params, top) {
    const m = { id: ++id, method: method, params: params || {} };
    if (session && !top) m.sessionId = session;
    ws.send(JSON.stringify(m));
    return new Promise(function (res, rej) { waiting.set(m.id, { res: res, rej: rej }); });
  };
  const on = function (ev, f) { (handlers[ev] = handlers[ev] || []).push(f); };
  const t = await send('Target.createTarget', { url: 'about:blank' }, true);
  session = (await send('Target.attachToTarget', { targetId: t.targetId, flatten: true }, true)).sessionId;
  const methods = {};
  on('Runtime.consoleAPICalled', function (p) { obs.console.push({ type: p.type, text: (p.args || []).map(function (a) { return a.value !== undefined ? String(a.value) : a.description || ''; }).join(' '), url: '' }); });
  on('Runtime.exceptionThrown', function (p) { obs.console.push({ type: 'pageerror', text: (p.exceptionDetails.exception || {}).description || p.exceptionDetails.text, url: '' }); });
  on('Log.entryAdded', function (p) { obs.console.push({ type: p.entry.level, text: p.entry.text, url: p.entry.url || '', source: p.entry.source }); });
  on('Network.requestWillBeSent', function (p) { methods[p.requestId] = p.request.method; obs.requests.push({ url: p.request.url, method: p.request.method, body: p.request.postData || null, t: Date.now() }); });
  on('Network.responseReceived', function (p) { obs.responses.push({ url: p.response.url, status: p.response.status, method: methods[p.requestId] || '' }); });
  on('Network.loadingFailed', function (p) { obs.failed.push({ url: p.requestId, error: p.errorText }); });
  for (const d of ['Page', 'Runtime', 'Network', 'Log']) await send(d + '.enable');
  await send('Page.addScriptToEvaluateOnNewDocument', { source: PRELUDE });
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const loaded = function () { return new Promise(function (res) { const f = function () { handlers['Page.loadEventFired'] = (handlers['Page.loadEventFired'] || []).filter(function (g) { return g !== f; }); res(); }; on('Page.loadEventFired', f); }); };
  return {
    name: 'Chrome DevTools protocol (node WebSocket)',
    goto: async function (url) { const l = loaded(); await send('Page.navigate', { url: url }); await l; },
    size: function (w, h) { return send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false }); },
    evaluate: async function (expr) {
      const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error('evaluate: ' + ((r.exceptionDetails.exception || {}).description || r.exceptionDetails.text));
      return r.result.value;
    },
    shot: async function (path) { const r = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(path, Buffer.from(r.data, 'base64')); },
    close: async function () {
      try { await Promise.race([send('Browser.close', {}, true), sleep(3000)]); } catch (e) { /* closing */ }
      try { ws.close(); } catch (e) { /* closed */ }
      const t2 = Date.now() + 5000;
      while (proc.exitCode === null && proc.signalCode === null && Date.now() < t2) await sleep(50);
      if (proc.exitCode === null && proc.signalCode === null) proc.kill('SIGKILL');
    }
  };
}

// ------------------------------------------------------------------ in the page
// idle: no request of the data layer in flight, no job followed, no panel computing, the page drawn
const IDLE = "(function(){var a=window.__app||{},s=a.shell||{},w=a.workbench;if(!w||!s.data)return false;" +
  "if(s.data.pending()>0||s.api.running()>0)return false;if(document.querySelector('[data-state=computing]'))return false;" +
  "if(document.querySelector('[data-tour=page-line]'))return false;return !!document.querySelector('[data-page=workbench]');})()";
const AUDIT = '(' + function () {
  const out = { overlaps: [], clips: [], canvas: [], blank: [], canvases: 0, texts: 0 };
  const vis = function (el) { const st = getComputedStyle(el); return st.visibility !== 'hidden' && st.display !== 'none' && +st.opacity > 0; };
  const boxes = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement; if (!el || !vis(el) || el.closest('canvas,svg,script,style,noscript')) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    Array.from(r.getClientRects()).forEach(function (q) {
      // the text box clipped by every ancestor that clips (overflow other than visible), as the harness's audit does
      let x0 = q.left, y0 = q.top, x1 = q.right, y1 = q.bottom, a = el;
      while (a && a !== document.body) { const st = getComputedStyle(a); if (st.overflowX !== 'visible' || st.overflowY !== 'visible') { const b = a.getBoundingClientRect(); x0 = Math.max(x0, b.left); y0 = Math.max(y0, b.top); x1 = Math.min(x1, b.right); y1 = Math.min(y1, b.bottom); } a = a.parentElement; }
      if (x1 - x0 > 0.5 && y1 - y0 > 0.5) boxes.push({ el: el, t: n.nodeValue.trim().slice(0, 40), x0: x0, y0: y0, x1: x1, y1: y1 }); });
  }
  out.texts = boxes.length;
  const cover = function (el) { let e = el; while (e && e !== document.body) { const st = getComputedStyle(e); if ((st.position === 'absolute' || st.position === 'fixed') && +st.zIndex > 0) return e; e = e.parentElement; } return null; };
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j]; if (a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el)) continue;
    const ox = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0), oy = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0);
    if (ox > 1 && oy > 1) { const ca = cover(a.el), cb = cover(b.el); if (ca !== cb) continue; out.overlaps.push([a.t, b.t]); }
  }
  document.querySelectorAll('[data-page=workbench] *').forEach(function (el) {
    if (!vis(el) || !el.textContent.trim() || el.closest('svg')) return; const st = getComputedStyle(el);
    if (!/(hidden|clip)/.test(st.overflowX + st.overflowY)) return;
    if (el.scrollWidth > el.clientWidth + 1 && st.textOverflow !== 'ellipsis' && st.overflowX !== 'auto' && st.overflowX !== 'scroll') {
      const r = el.getBoundingClientRect(); if (r.width > 0) out.clips.push({ tag: el.tagName, cls: el.className && el.className.baseVal === undefined ? el.className : '', t: el.textContent.trim().slice(0, 40), sw: el.scrollWidth, cw: el.clientWidth }); }
  });
  document.querySelectorAll('[data-page=workbench] canvas[data-cv]').forEach(function (c) {
    const r = c.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return; out.canvases++;
    const ctx = c.getContext('2d'), d = ctx.getImageData(0, 0, c.width, c.height).data; let same = true;
    for (let k = 4; k < d.length; k += 4 * 7) if (d[k] !== d[0] || d[k + 1] !== d[1] || d[k + 2] !== d[2]) { same = false; break; }
    if (same) out.blank.push(c.getAttribute('data-cv'));
    const W = (window.__words.get(c) || []).filter(function (q) { return q.alpha > 0.05; }), sx = c.width / Math.max(1, r.width);
    W.forEach(function (q, i) {
      if (q.x0 < -1 || q.y0 < -1 || q.x1 > c.width / sx * sx + 1 || q.y1 > c.height + 1) out.canvas.push({ cv: c.getAttribute('data-cv'), kind: 'outside', s: q.s });
      for (let k = i + 1; k < W.length; k++) { const p = W[k]; if (p.s === q.s && Math.abs(p.x0 - q.x0) < 0.5 && Math.abs(p.y0 - q.y0) < 0.5) continue;
        const ox = Math.min(q.x1, p.x1) - Math.max(q.x0, p.x0), oy = Math.min(q.y1, p.y1) - Math.max(q.y0, p.y0);
        if (ox > 1 && oy > 1 && !(q.s === 'Computing' || p.s === 'Computing')) out.canvas.push({ cv: c.getAttribute('data-cv'), kind: 'overlap', a: q.s, b: p.s }); }
    });
  });
  return out;
} + ')()';
const Q = function (sel) { return JSON.stringify(sel); };
async function click(D, sel) { const ok = await D.evaluate('(function(){var e=document.querySelector(' + Q(sel) + ');if(!e)return false;e.click();return true;})()'); if (!ok) throw new Error('no element ' + sel); }
async function setInput(D, sel, v) { const ok = await D.evaluate('(function(){var e=document.querySelector(' + Q(sel) + ');if(!e)return false;e.value=' + Q(String(v)) + ';e.dispatchEvent(new Event("input",{bubbles:true}));return true;})()'); if (!ok) throw new Error('no input ' + sel); }
async function key(D, sel, k) { await D.evaluate('(function(){var e=document.querySelector(' + Q(sel) + ');e.dispatchEvent(new KeyboardEvent("keydown",{key:' + Q(k) + ',bubbles:true}));})()'); }
async function idle(D, ms) {
  const t1 = Date.now() + (ms || 90000); let n = 0;
  while (Date.now() < t1) { if (await D.evaluate(IDLE)) { if (++n >= 3) return true; } else n = 0; await sleep(250); }
  return false;
}
const WB = 'JSON.parse(JSON.stringify(window.__app.workbench))';
const text = function (sel) { return '(function(){var e=document.querySelector(' + Q(sel) + ');return e?e.textContent.trim():null;})()'; };
const has = function (sel) { return '!!document.querySelector(' + Q(sel) + ')'; };
const panelsNow = '(function(){return Array.from(document.querySelectorAll("[data-panel]")).filter(function(e){return e.tagName==="SECTION";}).map(function(e){var r=e.getBoundingClientRect();return {id:e.getAttribute("data-panel"),state:e.getAttribute("data-state"),x:r.left,y:r.top,w:r.width,h:r.height,line:(e.querySelector("[data-line]")||{}).textContent||null};});})()';
const nReq = function () { return obs.requests.length; };
const apiSince = function (k) { return obs.requests.slice(k).filter(function (q) { return q.url.indexOf('/api/call/') >= 0 || q.url.endsWith('/api/jobs'); }).map(function (q) { return { path: q.url.slice(cfg.base.length), body: q.body ? JSON.parse(q.body) : null }; }); };
async function shot(D, name) { const p = join(cfg.outdir, cfg.phase + '_' + name + '.png'); await D.shot(p); obs.shots.push(p); return p; }
async function state(D) { return D.evaluate('({wb:' + WB + ',panels:' + panelsNow + ',status:' + text('[data-tour=statusbar]') + '})'); }

// ------------------------------------------------------------------ the phases
async function phaseRest(D) {
  await D.goto(cfg.base + '/?token=' + cfg.token + '#/workbench');
  obs.steps.mounted = await idle(D);
  obs.steps.layer0 = await D.evaluate('document.querySelector("[data-page=workbench]").getAttribute("data-layer")');
  const presets = ['Signal', 'Activity', 'Windows', 'Everything'];
  obs.steps.presets = {};
  for (const sz of cfg.sizes) {
    await D.size(sz[0], sz[1]);
    for (const p of presets) {
      await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=' + p + ']'); await click(D, '[data-tour=sheet-close]');
      const ok = await idle(D); await sleep(300);
      const a = await D.evaluate(AUDIT), st = await state(D);
      obs.steps.presets[sz.join('x') + ':' + p] = { idle: ok, audit: a, panels: st.panels, drawn: st.wb.panels, shot: await shot(D, sz.join('x') + '_' + p) };
    }
  }
  await D.size(1440, 900);
  // the numbers read from the page: the map's values and the box plots' n (Everything), the windows (Windows)
  await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=Everything]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  obs.steps.numbers = { everything: (await state(D)).wb.panels, span: await D.evaluate(text('[data-tour=status-span]')) };
  await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=Windows]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  obs.steps.numbers.windows = (await state(D)).wb.panels;
  await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=Everything]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  // the four layers: what each shows and hides
  obs.steps.layers = {};
  for (const L of ['guided', 'standard', 'expert', 'author']) {
    await click(D, 'button[data-layer=' + L + ']'); await sleep(300);
    const o = {};
    await click(D, '[data-tour=rail-settings]'); await idle(D);
    o.settings = await D.evaluate('Array.from(document.querySelectorAll("[data-set]")).map(function(e){return e.getAttribute("data-set");})');
    o.editable = await D.evaluate('Array.from(document.querySelectorAll("[data-set] input")).filter(function(e){return !e.disabled;}).length');
    o.ro = await D.evaluate(text('[data-tour=settings-ro]'));
    await click(D, '[data-tour=rail-meta]'); await idle(D);
    o.metaLib = await D.evaluate('document.querySelectorAll("[data-tour=page-meta] .wbp-lib").length');
    o.metaRows = await D.evaluate('document.querySelectorAll("[data-tour=page-meta] [data-key]").length');
    await click(D, '[data-tour=rail-state]'); await idle(D);
    o.statePipe = await D.evaluate(has('[data-tour=state-pipeline]'));
    o.stateArgs = await D.evaluate('document.querySelectorAll("[data-tour=state-chain] .wbp-kv").length');
    o.toolRows = await D.evaluate('document.querySelectorAll("[data-tour=state-tool] .wbp-kv").length');
    await click(D, '[data-tour=rail-arrange]'); await sleep(200);
    o.arrJson = await D.evaluate(has('[data-tour=arr-json]'));
    o.mapStats = null;
    await click(D, '[data-tour=sheet-close]');
    if (await D.evaluate(has('[data-more=map]'))) { await click(D, '[data-more=map]'); o.mapStats = await D.evaluate('Array.from(document.querySelectorAll("[data-opt=map_statistic] [data-chip]")).map(function(e){return e.getAttribute("data-chip");})'); await click(D, '[data-more=map]'); }
    o.audit = await D.evaluate(AUDIT);
    obs.steps.layers[L] = o;
  }
  await click(D, 'button[data-layer=guided]');
  // the four palettes
  obs.steps.palettes = {};
  const pals = await D.evaluate('Array.from(document.querySelectorAll("button[data-palette]")).map(function(e){return e.getAttribute("data-palette");})');
  for (const p of pals) {
    await click(D, 'button[data-palette=' + p + ']'); await idle(D); await sleep(300);
    const a = await D.evaluate(AUDIT);
    obs.steps.palettes[p] = { html: await D.evaluate('document.documentElement.className'), blank: a.blank, canvases: a.canvases, shot: await shot(D, 'palette_' + p) };
  }
  // Explanations on: an "i" shows its text (C14)
  await click(D, '[data-tour=explain-switch]'); await click(D, '[data-tour=rail-settings]'); await idle(D);
  await click(D, '[data-set=w_size_s] .wbp-i'); await sleep(200);
  obs.steps.explain = { card: await D.evaluate(text('[data-tour=sheet-foot]')) };
  await click(D, '[data-tour=explain-switch]');
}

async function phaseWork(D) {
  await D.goto(cfg.base + '/?token=' + cfg.token + '#/workbench');
  obs.steps.mounted = await idle(D);
  await click(D, 'button[data-layer=author]');
  await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=Everything]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  // the raw view and the spikes before any preprocessing
  await click(D, '[data-view=raw]'); await idle(D);
  obs.steps.before = await state(D);
  // a band-pass and a reference set in the page: the raw view changes, and after the preview the spikes found
  await click(D, '[data-tour=rail-settings]'); await idle(D);
  let k = nReq();
  await click(D, '[data-chip="bp:on"]'); await idle(D);
  await click(D, '[data-chip="ref:average"]'); await idle(D);
  obs.steps.preproc = { requests: apiSince(k), after: await state(D), chain: await D.evaluate(text('[data-tour=status-steps]')) };
  // a refused band below 100 Hz: the engine's line beside the control, the control back to the value in force
  k = nReq();
  await setInput(D, '[data-set=raw_bandpass_hz] input[data-num=lo]', '50'); await key(D, '[data-set=raw_bandpass_hz] input[data-num=lo]', 'Enter'); await sleep(600); await idle(D);
  obs.steps.refused = { line: await D.evaluate(text('[data-err=raw_bandpass_hz]')), value: await D.evaluate('document.querySelector("[data-set=raw_bandpass_hz] input[data-num=lo]").value'),
    shown: await D.evaluate(text('[data-shown=raw_bandpass_hz]')), requests: apiSince(k) };
  // the regions and W, so that the trace and the windows exist
  await setInput(D, '[data-set=n_subsets] input', '2'); await key(D, '[data-set=n_subsets] input', 'Enter'); await sleep(400); await idle(D);
  await setInput(D, '[data-set=electrodes_per_subset] input', '3'); await key(D, '[data-set=electrodes_per_subset] input', 'Enter'); await sleep(400); await idle(D);
  await setInput(D, '[data-set=window_bins] input', '25'); await key(D, '[data-set=window_bins] input', 'Enter'); await sleep(400); await idle(D);
  // while a detection runs, the panels show "Computing" over their last drawing (V7, T6)
  await click(D, '[data-view=raster]'); await idle(D);
  await D.evaluate('window.__words.forEach(function(v,c){window.__words.set(c,[]);})');
  await setInput(D, '[data-set=detect_threshold] input', '4.5'); await key(D, '[data-set=detect_threshold] input', 'Enter');
  let during = null;
  for (let i = 0; i < 200 && !during; i++) {
    await sleep(50);
    const d = await D.evaluate('(function(){var s=Array.from(document.querySelectorAll("section[data-state=computing]"));if(!s.length)return null;return s.map(function(e){var c=e.querySelector("canvas[data-cv]");var w=c?(window.__words.get(c)||[]).map(function(q){return q.s;}):[];var x=c?c.getContext("2d").getImageData(0,0,c.width,c.height).data:[];var n=0;for(var k=0;k<x.length;k+=4*13)if(x[k]!==x[0]||x[k+1]!==x[1])n++;return {id:e.getAttribute("data-panel"),words:w,varied:n};});})()');
    if (d) { during = d; obs.steps.duringShot = await shot(D, 'computing'); }
  }
  obs.steps.during = during; await idle(D);
  // excluding an electrode by a click on the probe
  k = nReq();
  obs.steps.exclude = { target: cfg.exclude };
  obs.steps.exclude.point = await D.evaluate('(function(){var p=window.__app.workbench.cellXY("probe",' + cfg.exclude + ');if(!p)return null;var c=document.querySelector("canvas[data-cv=probe]");' +
    '["pointerdown","pointerup"].forEach(function(t){c.dispatchEvent(new PointerEvent(t,{clientX:p.x,clientY:p.y,bubbles:true}));});return p;})()');
  await sleep(300); await idle(D);
  Object.assign(obs.steps.exclude, { requests: apiSince(k), after: await state(D) });
  // the span: one slider with two handles (G5)
  k = nReq();
  await setInput(D, 'input[data-span=b]', String(cfg.spanEnd)); await sleep(800); await idle(D);
  obs.steps.span = { requests: apiSince(k), after: await state(D) };
  // Raster | Raw traces
  k = nReq(); await click(D, '[data-view=raw]'); await idle(D);
  obs.steps.viewRaw = { requests: apiSince(k), after: await state(D) };
  k = nReq(); await click(D, '[data-view=raster]'); await idle(D);
  obs.steps.viewRaster = { requests: apiSince(k), after: await state(D) };
  // another statistic for the map
  k = nReq(); await click(D, '[data-more=map]'); await click(D, '[data-chip="stat:n"]'); await click(D, '[data-more=map]'); await idle(D);
  obs.steps.mapStat = { requests: apiSince(k), after: await state(D) };
  // comparing two cultures
  k = nReq(); await click(D, '[data-more=stats]'); await click(D, '[data-chip="cmp:' + cfg.other + '"]'); await click(D, '[data-more=stats]'); await idle(D, 180000);
  obs.steps.compare = { requests: apiSince(k), after: await state(D), caption: await D.evaluate(text('[data-tour=stats-caption]')), shot: await shot(D, 'compare') };
  // the arrangement
  k = nReq(); await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-arr=side-two]'); await idle(D);
  obs.steps.arrange = { requests: apiSince(k), after: await state(D), stored: await D.evaluate('localStorage.getItem("sbitool.bench.arrangement")'), shot: await shot(D, 'arrangement') };
  await click(D, '[data-preset=Everything]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  // "Apply to the whole recording"
  await click(D, '[data-tour=rail-settings]'); await idle(D);
  k = nReq(); await click(D, '[data-tour=apply]'); await sleep(500); await idle(D, 180000);
  obs.steps.apply = { requests: apiSince(k), state: await D.evaluate(text('[data-tour=apply-state]')), after: await state(D) };
  // the configuration block
  obs.steps.config = { text: await D.evaluate(text('[data-tour=config-json]')) };
  await click(D, '[data-tour=config-copy]'); await sleep(200);
  obs.steps.config.copied = await D.evaluate('window.__app.workbench.copied || null');
  // the compliance in its three states
  await click(D, '[data-tour=rail-comply]'); await idle(D);
  const cst = async function () { return { state: await D.evaluate('document.querySelector("[data-cstate]").getAttribute("data-cstate")'), title: await D.evaluate(text('[data-cstate]')),
    rows: await D.evaluate('Array.from(document.querySelectorAll("[data-tour=comply-checks] [data-check]")).map(function(e){return [e.getAttribute("data-check")].concat(Array.from(e.children).map(function(c){return c.textContent.trim();}));})'),
    mark: await D.evaluate(text('[data-tour=status-comply]')), err: await D.evaluate(text('[data-tour=comply-err]')), panel: await D.evaluate(has('section[data-panel=checks]')) }; };
  obs.steps.comply = { none: await cst() };
  await setInput(D, '[data-tour=sidecar-path]', cfg.sidecar); await click(D, '[data-tour=sidecar-read]'); await idle(D);
  obs.steps.comply.known = await cst(); obs.steps.comply.knownShot = await shot(D, 'comply_known');
  await setInput(D, '[data-tour=sidecar-path]', cfg.sidecar + '.missing'); await click(D, '[data-tour=sidecar-read]'); await idle(D);
  obs.steps.comply.bad = await cst();
  await click(D, '[data-tour=workflow]'); await click(D, '[data-wf=prepro]'); await idle(D);
  obs.steps.comply.off = await cst();
  await click(D, '[data-tour=workflow]'); await click(D, '[data-wf=quick]');
  await setInput(D, '[data-tour=sidecar-path]', cfg.sidecar); await click(D, '[data-tour=sidecar-read]'); await idle(D);
  await click(D, '[data-tour=rail-state]'); await idle(D);
  obs.steps.state = { text: await D.evaluate(text('[data-tour=page-state]')), shot: await shot(D, 'state') };
  obs.steps.end = await state(D);
}

async function phaseTrains(D) {
  await D.goto(cfg.base + '/?token=' + cfg.token + '#/workbench');
  obs.steps.mounted = await idle(D);
  await click(D, '[data-tour=rail-arrange]'); await click(D, '[data-preset=Everything]'); await click(D, '[data-tour=sheet-close]'); await idle(D);
  obs.steps.rest = { state: await state(D), audit: await D.evaluate(AUDIT), viewSwitch: await D.evaluate(has('[data-tour=raster-view]')), apply: null };
  await click(D, '[data-tour=rail-meta]'); await idle(D);
  obs.steps.meta = await D.evaluate(text('[data-tour=meta-line]'));
  await click(D, '[data-tour=rail-settings]'); await idle(D);
  obs.steps.rest.apply = await D.evaluate(has('[data-tour=apply]'));
  obs.steps.rest.groups = await D.evaluate('Array.from(document.querySelectorAll("[data-tour^=group-]")).map(function(e){return e.getAttribute("data-tour");})');
  obs.steps.shot = await shot(D, 'trains');
}

(async function () {
  const D = cfg.puppeteerDir ? await openPuppeteer() : await openCdp();
  obs.driver = D.name;
  try {
    if (cfg.phase === 'rest') await phaseRest(D);
    else if (cfg.phase === 'work') await phaseWork(D);
    else if (cfg.phase === 'trains') await phaseTrains(D);
    else throw new Error('unknown phase ' + cfg.phase);
    obs.app = await D.evaluate('({errors: window.__app.errors, warnings: window.__app.warnings, missing: Object.keys(window.__app.missing || {})})');
  } catch (err) {
    obs.error = String(err && err.stack ? err.stack : err);
    try { await shot(D, 'error'); obs.app = await D.evaluate('({errors: window.__app.errors, warnings: window.__app.warnings, missing: Object.keys(window.__app.missing || {})})'); } catch (e) { /* */ }
  } finally {
    await D.close();
    writeFileSync(cfg.out, JSON.stringify(obs));
  }
  process.exit(obs.error ? 1 : 0);
})();
