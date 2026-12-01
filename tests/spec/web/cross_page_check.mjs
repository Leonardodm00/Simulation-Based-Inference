/* cross_page_check.mjs -- tester d226b, 2026-12-01. Blocks 52/53 boundary through block 51's shared data
 * layer: the analysis page is shown, the engine's settings are changed while the workbench route is shown (by
 * the same set_settings call the workbench page's Settings sends), then the analysis route is shown again.
 * Observed: the map's "removed" text and the calls the analysis page makes after its second mount.
 * Run: node cross_page_check.mjs CONFIG.json  (CONFIG: base, token, chrome, puppeteerDir, userDataDir, out, changes)
 * Pure ASCII, LF only. */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const obs = { console: [], requests: [], steps: {} };
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
async function main() {
  const req = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'));
  const puppeteer = req('puppeteer-core');
  const browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-first-run'] });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
    page.on('console', function (m) { obs.console.push({ type: m.type(), text: m.text() }); });
    page.on('pageerror', function (e) { obs.console.push({ type: 'pageerror', text: String(e) }); });
    page.on('request', function (r) { obs.requests.push({ url: r.url(), method: r.method(), body: r.postData() || null }); });
    const ev = function (e) { return page.evaluate(e); };
    const idleA = async function () { let ok = 0; const t1 = Date.now() + 60000;
      while (Date.now() < t1) { const q = await ev("(function(){var A=window.__app||{},S=A.shell,P=A.analysis;if(!S||!P||!S.data)return false;if(S.data.pending()>0)return false;" +
        "if(Object.keys(P.panels).some(function(k){return P.panels[k].waiting}))return false;return !!document.querySelector('[data-tour=status]')})()");
        ok = q ? ok + 1 : 0; if (ok >= 4) return true; await sleep(150); } return false; };
    const removed = function () { return ev("(function(){var e=document.querySelector('[data-tour=map-removed]');return e?e.textContent.trim():null})()"); };
    await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/analysis', { waitUntil: 'load' });
    await ev('localStorage.clear()');
    await page.goto(cfg.base + '/#/analysis', { waitUntil: 'load' });
    obs.steps.idle1 = await idleA();
    obs.steps.first = { removed: await removed(), calls: await ev('window.__app.analysis.calls.map(function(c){return c.method})') };
    await ev("location.hash = '#/workbench'"); await sleep(4000);
    obs.steps.wbShown = await ev("!!document.querySelector('[data-page]') || document.body.textContent.length");
    obs.steps.set = await ev("fetch('/api/call/workbench/set_settings',{method:'POST',headers:{'Content-Type':'application/json','X-Sbitool-Token':sessionStorage.getItem('sbitool.token')},body:JSON.stringify({changes:" + JSON.stringify(cfg.changes) + "})}).then(function(r){return r.json()})");
    obs.steps.engineStatus = await ev("fetch('/api/call/workbench/status',{method:'POST',headers:{'Content-Type':'application/json','X-Sbitool-Token':sessionStorage.getItem('sbitool.token')},body:'{}'}).then(function(r){return r.json()})");
    await sleep(1500);
    const nReq = obs.requests.length;
    await ev("location.hash = '#/analysis'");
    await sleep(1000);
    obs.steps.idle2 = await idleA();
    await sleep(1500);
    obs.steps.second = { removed: await removed(), calls: await ev('window.__app.analysis.calls.map(function(c){return c.method})') };
    obs.steps.requestsAfterReturn = obs.requests.slice(nReq).map(function (r) { return r.url.replace(cfg.base, ''); });
    await page.screenshot({ path: cfg.shot });
  } finally { await browser.close(); }
}
main().then(function () { writeFileSync(cfg.out, JSON.stringify(obs)); },
  function (err) { obs.error = String(err && err.stack || err); writeFileSync(cfg.out, JSON.stringify(obs)); process.exitCode = 1; });
