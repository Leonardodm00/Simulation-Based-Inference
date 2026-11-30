/* draw_gallery.mjs -- opens draw_gallery.html in headless Chrome once per palette (specs/SPEC.md block 72, test
 * oracle 2), writes what it observed to a JSON file, and saves one screenshot per palette. The Python suite
 * (sbitool/tests/test_smoke_tool_draw.py) serves the page and the fixture, runs this script and asserts.
 *
 * Run: node draw_gallery.mjs CONFIG.json
 *   CONFIG: {base, palettes [names], outdir, out, chrome, userDataDir, puppeteerDir (or null)}
 *   The two drivers of block 51's browser_check.mjs, written again here (that file runs at import and cannot be
 *   imported): puppeteer-core from puppeteerDir (the render harness's), else Chrome over the DevTools protocol
 *   through node's own WebSocket.
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { driver: null, console: [], requests: [], failed: [], pages: {}, shots: [] };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const W = 1440, H = 1560;

async function openPuppeteer() {
  const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
  const puppeteer = req('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run'] });
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  page.on('console', function (m) { obs.console.push({ type: m.type(), text: m.text() }); });
  page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e) }); });
  page.on('request', function (r) { obs.requests.push(r.url()); });
  page.on('requestfailed', function (r) { obs.failed.push({ url: r.url(), error: (r.failure() || {}).errorText || '' }); });
  return {
    name: 'puppeteer-core (' + cfg.puppeteerDir + ')',
    goto: function (url) { return page.goto(url, { waitUntil: 'load' }); },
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
    const m = { id: ++id, method: method, params: params || {} }; if (session && !top) m.sessionId = session;
    ws.send(JSON.stringify(m)); return new Promise(function (res, rej) { waiting.set(m.id, { res: res, rej: rej }); });
  };
  const on = function (ev, f) { (handlers[ev] = handlers[ev] || []).push(f); };
  const t = await send('Target.createTarget', { url: 'about:blank' }, true);
  session = (await send('Target.attachToTarget', { targetId: t.targetId, flatten: true }, true)).sessionId;
  on('Runtime.consoleAPICalled', function (p) { obs.console.push({ type: p.type, text: (p.args || []).map(function (a) { return a.value !== undefined ? String(a.value) : a.description || ''; }).join(' ') }); });
  on('Runtime.exceptionThrown', function (p) { obs.console.push({ type: 'pageerror', text: (p.exceptionDetails.exception || {}).description || p.exceptionDetails.text }); });
  on('Log.entryAdded', function (p) { obs.console.push({ type: p.entry.level, text: p.entry.text }); });
  on('Network.requestWillBeSent', function (p) { obs.requests.push(p.request.url); });
  on('Network.loadingFailed', function (p) { obs.failed.push({ url: p.requestId, error: p.errorText }); });
  for (const d of ['Page', 'Runtime', 'Network', 'Log']) await send(d + '.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  const loaded = function () { return new Promise(function (res) { const f = function () { handlers['Page.loadEventFired'] = handlers['Page.loadEventFired'].filter(function (g) { return g !== f; }); res(); }; on('Page.loadEventFired', f); }); };
  return {
    name: 'Chrome DevTools protocol (node WebSocket)',
    goto: async function (url) { const l = loaded(); await send('Page.navigate', { url: url }); await l; },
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

let B = null;
try {
  B = cfg.puppeteerDir ? await openPuppeteer() : await openCdp();
  obs.driver = B.name;
  for (const p of cfg.palettes) {
    await B.goto(cfg.base + '/web/tests/draw_gallery.html?palette=' + p + '&fixture=/fixture.json');
    const t1 = Date.now() + 30000; let g = null;
    while (Date.now() < t1) { g = await B.evaluate('window.__gallery && window.__gallery.done ? window.__gallery : null'); if (g) break; await sleep(100); }
    obs.pages[p] = g || { done: false, errors: ['the gallery did not finish'] };
    await sleep(150);
    const path = join(cfg.outdir, 'gallery_' + p + '.png'); await B.shot(path); obs.shots.push(path);
  }
} catch (e) {
  obs.error = String(e && e.stack ? e.stack : e);
} finally {
  if (B) await B.close();
  writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
}
process.exit(obs.error ? 1 : 0);
