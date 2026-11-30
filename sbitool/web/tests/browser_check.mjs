/* browser_check.mjs -- drives the shell in headless Chrome against block 50's server (specs/SPEC.md block 51,
 * test part 2) and writes what it observed to a JSON file; the Python suite (sbitool/tests/
 * test_smoke_tool_web.py) starts the server with fake engines, runs this script and asserts.
 *
 * Run: node browser_check.mjs CONFIG.json
 *   CONFIG: {base, token, outdir, release, out, chrome, userDataDir, puppeteerDir (or null)}
 *   With puppeteerDir: puppeteer-core from that node_modules folder (the render harness's); without it:
 *   Chrome started with --remote-debugging-port and driven through the DevTools protocol over node's own
 *   WebSocket. Both use the same steps (evaluate, element.click(), screenshots, reload).
 *
 * Steps: open /?token=...#/session; the token leaves the address bar; the three routes; a call's arrays;
 * a refusal; a test page (in the pages' format) whose job shows "Computing" and then its result, and whose
 * call made during the job is refused busy and retried after it; the four palettes, one screenshot each;
 * a layer, the motion; reload: the choices kept, the token from sessionStorage.
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { join } from 'node:path';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { driver: null, console: [], requests: [], responses: [], failed: [], steps: [], shots: [] };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

// ------------------------------------------------------------------ the two drivers
async function openPuppeteer() {
  const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
  const puppeteer = req('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--font-render-hinting=none', '--no-first-run'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  page.on('console', function (m) { const l = m.location() || {}; obs.console.push({ type: m.type(), text: m.text(), url: l.url || '' }); });
  page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e), url: '' }); });
  page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method(), headers: r.headers() }); });
  page.on('response', function (r) { obs.responses.push({ url: r.url(), status: r.status(), method: r.request().method() }); });
  page.on('requestfailed', function (r) { obs.failed.push({ url: r.url(), error: (r.failure() || {}).errorText || '' }); });
  return {
    name: 'puppeteer-core (' + cfg.puppeteerDir + ')',
    goto: function (url) { return page.goto(url, { waitUntil: 'load' }); },
    reload: function () { return page.reload({ waitUntil: 'load' }); },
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
  let id = 0;
  const waiting = new Map(), handlers = {};
  ws.onmessage = function (m) {
    const msg = JSON.parse(m.data);
    if (msg.id && waiting.has(msg.id)) {
      const w = waiting.get(msg.id); waiting.delete(msg.id);
      if (msg.error) w.rej(new Error(msg.error.message)); else w.res(msg.result);
    } else if (msg.method) (handlers[msg.method] || []).forEach(function (f) { f(msg.params); });
  };
  let session = null;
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
  on('Runtime.consoleAPICalled', function (p) {
    obs.console.push({ type: p.type, text: (p.args || []).map(function (a) { return a.value !== undefined ? String(a.value) : a.description || ''; }).join(' '), url: '' });
  });
  on('Runtime.exceptionThrown', function (p) { obs.console.push({ type: 'pageerror', text: (p.exceptionDetails.exception || {}).description || p.exceptionDetails.text, url: '' }); });
  on('Log.entryAdded', function (p) { obs.console.push({ type: p.entry.level, text: p.entry.text, url: p.entry.url || '', source: p.entry.source }); });
  on('Network.requestWillBeSent', function (p) {
    methods[p.requestId] = p.request.method;
    const h = {};
    Object.keys(p.request.headers || {}).forEach(function (k) { h[k.toLowerCase()] = p.request.headers[k]; });
    obs.requests.push({ url: p.request.url, method: p.request.method, headers: h });
  });
  on('Network.responseReceived', function (p) { obs.responses.push({ url: p.response.url, status: p.response.status, method: methods[p.requestId] || '' }); });
  on('Network.loadingFailed', function (p) { obs.failed.push({ url: p.requestId, error: p.errorText }); });
  for (const d of ['Page', 'Runtime', 'Network', 'Log']) await send(d + '.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  const loaded = function () { return new Promise(function (res) { const f = function () { handlers['Page.loadEventFired'] = (handlers['Page.loadEventFired'] || []).filter(function (g) { return g !== f; }); res(); }; on('Page.loadEventFired', f); }); };
  return {
    name: 'Chrome DevTools protocol (node WebSocket)',
    goto: async function (url) { const l = loaded(); await send('Page.navigate', { url: url }); await l; },
    reload: async function () { const l = loaded(); await send('Page.reload', {}); await l; },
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

// ------------------------------------------------------------------ the test page (the pages' format)
const TEST_PAGE = '<x-dc><helmet><style>.tp{padding:16px 20px;display:flex;flex-direction:column;gap:8px}.tp canvas{width:320px;height:140px;border:1px solid var(--line);border-radius:4px;background:var(--surface)}.tp .mono{color:var(--ink)}</style></helmet>' +
  '<div class="tp" data-test="page"><canvas width="320" height="140" ref="{{ setCv }}"></canvas>' +
  '<p class="mono" data-test="job">{{ jobText }}</p><p class="mono" data-test="call">{{ callText }}</p><p class="mono" data-test="progress">{{ progText }}</p>' +
  '<button type="button" class="btn" data-test="ask" onClick="{{ ask }}">Ask during the job</button></div></x-dc>\n' +
  "<script type=\"text/x-dc\" data-dc-script data-props='{}'>\n" +
  'class Component extends DCLogic {\n' +
  '  constructor(p) { super(p); var self = this; this.state = { ask: false, prog: 0, stage: "" };\n' +
  '    this.setCv = function (el) { self.cv = el; self.draw(); };\n' +
  '    this.ask = function () { self.setState({ ask: true }); }; }\n' +
  '  componentDidUpdate() { this.draw(); }\n' +
  '  draw() { var cv = this.cv, c = this.props.colors; if (!cv || !c) return; var ctx = cv.getContext("2d"); ctx.fillStyle = c.surface; ctx.fillRect(0, 0, 320, 140);\n' +
  '    ctx.fillStyle = c.accent; for (var i = 0; i < 32; i++) ctx.fillRect(10 + i * 9.5, 120 - 90 * Math.abs(Math.sin(i / 4)), 6, 90 * Math.abs(Math.sin(i / 4)));\n' +
  '    if (this.jobState === "computing") this.props.marks.waiting(ctx, 320, 140, c, 0.8, true); }\n' +
  '  renderVals() { var self = this, d = this.props.data, api = this.props.api;\n' +
  '    var j = d.get("test-job?release", function () { return api.job("session", "windows", { release: RELEASE }, function (r) { self.setState({ prog: self.state.prog + 1, stage: r.stage }); }); });\n' +
  '    this.jobState = j.state;\n' +
  '    var c = this.state.ask ? d.get("test-call?stats", function () { return api.call("session", "statistics", {}); }) : null;\n' +
  '    return { setCv: this.setCv, ask: this.ask,\n' +
  '      jobText: j.state === "ready" ? "job " + j.value.n + " " + j.value.trace.length : j.state === "computing" ? this.props.marks.word : "error " + j.error,\n' +
  '      callText: !c ? "no call" : c.state === "ready" ? "stats " + c.value.n : c.state === "computing" ? this.props.marks.word : "error " + c.error,\n' +
  '      progText: "progress " + this.state.prog + " " + this.state.stage }; }\n' +
  '}\n</script>\n';

// ------------------------------------------------------------------ the steps
async function run(B) {
  const ev = function (expr) { return B.evaluate(expr); };
  const until = async function (expr, what, ms) {
    const t1 = Date.now() + (ms || 15000);
    for (;;) {
      let v = null;
      try { v = await ev(expr); } catch (e) { v = null; }
      if (v) return v;
      if (Date.now() > t1) throw new Error('timed out waiting for ' + what);
      await sleep(40);
    }
  };
  const step = function (name, value) { obs.steps.push(name); obs[name] = value; };
  const shot = async function (name) { const p = join(cfg.outdir, name + '.png'); await B.shot(p); obs.shots.push(p); };
  const READY = '!!(window.__app && __app.shell && __app.shell.ready && (__app.shell.page() || document.querySelector("[data-tour=closed]")))';

  await B.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/session');
  await until(READY, 'the shell');
  step('load', await ev('({href: location.href, stored: sessionStorage.getItem("sbitool.token"), html: document.documentElement.className, brand: document.querySelector(".brand").textContent})'));

  const routes = {};
  for (const r of ['workbench', 'analysis', 'session']) {
    await ev('location.hash = "#/' + r + '"; true');
    await until('document.querySelector(".shell").getAttribute("data-route") === "' + r + '" && !!(document.querySelector(\'[data-page="' + r + '"]\') || document.querySelector("[data-tour=closed]"))', 'route ' + r);
    routes[r] = await ev('({brand: document.querySelector(".brand").textContent, closed: document.querySelector("[data-tour=closed]") ? document.querySelector("[data-tour=closed]").textContent : null, page: document.querySelector("[data-page]") ? document.querySelector("[data-page]").getAttribute("data-page") : null, link: document.querySelector("[data-tour=link]") ? document.querySelector("[data-tour=link]").textContent : null})');
  }
  step('routes', routes);

  const HEX = 'function (a) { return Array.from(new Uint8Array(a.buffer, a.byteOffset, a.byteLength)).map(function (b) { return b.toString(16).padStart(2, "0"); }).join(""); }';
  step('call', await ev('(async function () { var hex = ' + HEX + '; var v = await __app.shell.api.call("session", "describe", {});' +
    ' var a = function (x) { return {cls: x.constructor.name, shape: x.shape, hex: hex(x)}; };' +
    ' return {name: v.name, big: a(v.big), ints: a(v.ints), mask: a(v.mask), small: v.small, keys: Object.keys(v.rates)}; })()'));
  step('refusal', await ev('__app.shell.api.call("session", "spikes", {t0: 2, t1: 1}).then(function () { return null; }, function (e) { return e; })'));

  // the job, the waiting mark, the busy call retried after it
  const page = TEST_PAGE.replace('RELEASE', JSON.stringify(cfg.release));
  await ev('!!__app.shell.show(' + JSON.stringify(page) + ')');
  await until('document.querySelector("[data-test=job]") && document.querySelector("[data-test=job]").textContent === "Computing"', 'the job computing');
  await until('!!document.querySelector("[data-tour=waiting]")', 'the waiting mark');
  await until('document.querySelector("[data-test=progress]").textContent.indexOf("progress 0") < 0', 'a progress record');
  const waitingText = await ev('document.querySelector("[data-tour=waiting]").textContent');
  await ev('document.querySelector("[data-test=ask]").click(); true');
  const t1 = Date.now() + 15000;
  while (!obs.responses.some(function (r) { return r.url.indexOf('/api/call/session/statistics') >= 0 && r.status === 409; })) {
    if (Date.now() > t1) throw new Error('no busy refusal seen');
    await sleep(40);
  }
  await sleep(150);
  const during = await ev('({job: document.querySelector("[data-test=job]").textContent, call: document.querySelector("[data-test=call]").textContent, mark: !!document.querySelector("[data-tour=waiting]")})');
  await shot('computing');
  writeFileSync(cfg.release, 'go\n');
  await until('document.querySelector("[data-test=job]").textContent.indexOf("job ") === 0', 'the job result', 20000);
  await until('document.querySelector("[data-test=call]").textContent.indexOf("stats ") === 0', 'the call retried', 20000);
  await until('!document.querySelector("[data-tour=waiting]")', 'the waiting mark gone', 10000);
  const after = await ev('(function () { var hex = ' + HEX + '; var j = __app.shell.data.get("test-job?release"); return {job: document.querySelector("[data-test=job]").textContent, call: document.querySelector("[data-test=call]").textContent, progress: document.querySelector("[data-test=progress]").textContent, trace: {cls: j.value.trace.constructor.name, shape: j.value.trace.shape, hex: hex(j.value.trace)}, requests: __app.shell.data.requests}; })()');
  step('job', { waitingText: waitingText, during: during, after: after,
    statistics: obs.responses.filter(function (r) { return r.url.indexOf('/api/call/session/statistics') >= 0; }).map(function (r) { return r.status; }) });

  // back to the placeholder: the palettes, the layer, the motion
  await ev('location.hash = "#/analysis"; true');
  await until('document.querySelector(".shell").getAttribute("data-route") === "analysis"', 'analysis');
  await ev('location.hash = "#/session"; true');
  await until('!!document.querySelector(\'[data-page="session"]\')', 'the session placeholder');
  await ev('document.fonts.ready.then(function () { return true; })');
  const order = await ev('Array.from(document.querySelectorAll("[data-palette]")).map(function (b) { return b.getAttribute("data-palette"); })');
  const pals = {};
  for (const p of order) {
    await ev('document.querySelector(\'[data-palette="' + p + '"]\').click(); true');
    await until('document.documentElement.classList.contains("pal-' + p + '") && document.querySelector(\'[data-palette="' + p + '"]\').getAttribute("aria-pressed") === "true"', 'palette ' + p);
    await sleep(120);
    pals[p] = await ev('({ground: getComputedStyle(document.documentElement).getPropertyValue("--ground").trim(), bg: getComputedStyle(document.querySelector(".shell")).backgroundColor, stored: localStorage.getItem("sbitool.palette")})');
    await shot('palette_' + p);
  }
  step('palettes', { order: order, values: pals });
  await ev('document.querySelector(\'[data-layer="expert"]\').click(); true');
  await until('document.querySelector(\'[data-layer="expert"]\').getAttribute("aria-pressed") === "true" && document.querySelector(\'[data-page="session"]\').getAttribute("data-layer") === "expert"', 'the expert layer');
  await ev('document.querySelector("[data-tour=pause]").click(); true');
  await until('document.querySelector("[data-tour=pause]").textContent === "Resume motion"', 'the motion paused');
  await ev('document.querySelector("[data-tour=explain-switch]").click(); true');
  await until('document.querySelector("[data-tour=explain-switch]").getAttribute("aria-checked") === "true"', 'explanations on');
  step('chosen', await ev('({layer: localStorage.getItem("sbitool.layer"), palette: localStorage.getItem("sbitool.palette"), motion: localStorage.getItem("sbitool.motion")})'));
  step('fonts', await ev('Promise.all([document.fonts.load("13px Lato"), document.fonts.load("700 13px Lato"), document.fonts.load("12px \\"JetBrains Mono\\""), document.fonts.load("13px Lora")]).then(function (r) { return r.map(function (x) { return x.length; }); })'));

  await B.reload();
  await until(READY, 'the shell after the reload');
  await until('!!document.querySelector(\'[data-page="session"]\')', 'the placeholder after the reload');
  step('reload', await ev('({href: location.href, html: document.documentElement.className, layer: document.querySelector(\'[data-page="session"]\').getAttribute("data-layer"), pressedLayer: document.querySelector(\'.tab[aria-pressed="true"]\').getAttribute("data-layer"), pressedPalette: document.querySelector(\'.sw[aria-pressed="true"]\').getAttribute("data-palette"), pause: document.querySelector("[data-tour=pause]").textContent, explain: document.querySelector("[data-tour=explain-switch]").getAttribute("aria-checked"), engines: __app.shell.page().instance.props.info.engines})'));
  await shot('reloaded');
  step('app', await ev('({errors: __app.errors.slice(), warnings: __app.warnings.slice(), missing: Object.keys(__app.missing), mounted: __app.mounted, renders: __app.renders})'));
}

(async function () {
  let B = null, code = 0;
  try {
    B = cfg.puppeteerDir ? await openPuppeteer() : await openCdp();
    obs.driver = B.name;
    await run(B);
  } catch (err) {
    obs.error = String(err && err.stack || err);
    code = 1;
  } finally {
    if (B) { try { await B.close(); } catch (e) { obs.closeError = String(e); } }
    writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
  }
  process.exit(code);
})();
