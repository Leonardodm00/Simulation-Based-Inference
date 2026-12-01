/* analysis_check.mjs -- drives the data-analysis page (specs/SPEC.md blocks 52 and 74) in headless Chrome against
 * block 50's REAL server on a REAL Workbench, and writes what it observed to a JSON file; the Python suite
 * (sbitool/tests/test_smoke_tool_page_analysis.py) builds the folder and the server, runs this script and asserts,
 * comparing the numbers read from the page with the engine's own answers.
 *
 * Run: node analysis_check.mjs CONFIG.json
 *   CONFIG: {base, token, outdir, out, chrome, userDataDir, puppeteerDir, hold, release, scenario: "raw" | "trains",
 *            sizes: ["1440x900", ...], other: the second raw recording's name}
 *   puppeteer-core from puppeteerDir (the render harness's node_modules); the suite SKIPs without it.
 *
 * The audit (the render harness's rule G8, its equivalent here, run in the page): every visible DOM text box
 * (the client rects of its text nodes, clipped by every ancestor that clips) against every other of another
 * element, neither inside the other, an overlap of more than 1 px both ways counted unless the topmost element
 * at the overlap's centre belongs to neither (an opaque popover or sheet hides it); an element that clips its
 * text without an ellipsis; and the words drawn on each canvas (fillText, logged by a hook installed before the
 * page loads, the log reset when the whole canvas is cleared): two words of one canvas overlapping by more than
 * 1 px both ways, or a word past the canvas's edge.
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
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

// the audit, in the page; returns {texts, overlaps, clipped, canvasOverlaps, canvasOut, canvases}
const AUDIT = function () {
  const vis = function (el) { for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false; } return true; };
  const clipRect = function (el, r) { let a = { l: r.left, t: r.top, r: r.right, b: r.bottom };
    for (let e = el; e && e.nodeType === 1 && e !== document.body; e = e.parentElement) { const s = getComputedStyle(e);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') { const q = e.getBoundingClientRect(); a = { l: Math.max(a.l, q.left), t: Math.max(a.t, q.top), r: Math.min(a.r, q.right), b: Math.min(a.b, q.bottom) }; } }
    a.l = Math.max(a.l, 0); a.t = Math.max(a.t, 0); a.r = Math.min(a.r, innerWidth); a.b = Math.min(a.b, innerHeight); return a; };
  const root = document.querySelector('[data-page="analysis"]') ? document.body : document.body, texts = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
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
    if (!own(top, A.el) || !own(top, B.el)) { if (!own(top, A.el) && !own(top, B.el)) continue; if (!(own(top, A.el) && own(top, B.el))) continue; }
    overlaps.push([A.s, B.s, Math.round(w), Math.round(h)]);
  }
  const clipped = [];
  document.querySelectorAll('body *').forEach(function (e) { if (!vis(e) || e.closest('svg')) return; const s = getComputedStyle(e);
    if (!(s.overflowX === 'hidden' || s.overflowX === 'clip')) return; if (s.textOverflow === 'ellipsis') return;
    const hasText = Array.from(e.childNodes).some(function (c) { return c.nodeType === 3 && c.nodeValue.trim(); }); if (!hasText) return;
    if (e.scrollWidth > e.clientWidth + 1) clipped.push([e.className || e.tagName, (e.textContent || '').trim().slice(0, 60), e.scrollWidth, e.clientWidth]); });
  const canvasOverlaps = [], canvasOut = [], canvases = [];
  document.querySelectorAll('canvas').forEach(function (c) { if (!vis(c)) return; const r = c.getBoundingClientRect(); if (r.width < 2 || r.height < 2) return;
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
    const size = async function (sz) { const p = sz.split('x').map(Number); await page.setViewport({ width: p[0], height: p[1], deviceScaleFactor: 1 }); await sleep(150); };
    // idle: the data layer has nothing in flight, no panel waits, nothing is being detected (V7's mark gone)
    const idle = async function (ms) { const t1 = Date.now() + (ms || 60000); let ok = 0;
      while (Date.now() < t1) { const q = await ev("(function(){var A=window.__app||{},S=A.shell,P=A.analysis;if(!S||!P||!S.data)return false;" +
          "if(S.data.pending()>0)return false;var w=Object.keys(P.panels).some(function(k){return P.panels[k].waiting});if(w)return false;" +
          "return !!document.querySelector('[data-tour=status]')})()");
        ok = q ? ok + 1 : 0; if (ok >= 4) return true; await sleep(150); }
      return false; };
    const click = async function (sel, i) { const r = await ev('(function(){var L=document.querySelectorAll(' + JSON.stringify(sel) + ');var e=L[' + (i || 0) + '];if(!e)return false;e.click();return true})()');
      if (!r) throw new Error('nothing to click: ' + sel); await sleep(60); };
    const clickText = async function (scope, text) { const r = await ev('(function(){var L=Array.from(document.querySelectorAll(' + JSON.stringify(scope + ' button') + ')).filter(function(b){return b.textContent.trim()===' + JSON.stringify(text) + '});if(!L.length)return false;L[0].click();return true})()');
      if (!r) throw new Error('no button "' + text + '" in ' + scope); await sleep(60); };
    const text = function (sel) { return ev('(function(){var e=document.querySelector(' + JSON.stringify(sel) + ');return e?e.textContent.trim():null})()'); };
    const texts = function (sel) { return ev('Array.from(document.querySelectorAll(' + JSON.stringify(sel) + ')).map(function(e){return e.textContent.trim()})'); };
    const exists = function (sel) { return ev('!!document.querySelector(' + JSON.stringify(sel) + ')'); };
    const diag = function () { return ev('JSON.parse(JSON.stringify({panels: window.__app.analysis.panels, n: window.__app.analysis.calls.length}))'); };
    const callsSince = function (n) { return ev('window.__app.analysis.calls.slice(' + n + ')'); };
    const ncalls = function () { return ev('window.__app.analysis.calls.length'); };
    const shot = async function (name) { const p = join(cfg.outdir, name + '.png'); await page.screenshot({ path: p }); obs.shots.push(p); return p; };
    const audit = async function (name) { const a = await ev('(' + AUDIT.toString() + ')()'); a.name = name; obs.audits.push(a); return a; };
    const layer = async function (L) { await click('button[data-layer="' + L + '"]'); await idle(); };
    const preset = async function (m) { await clickText('[data-tour=analyses]', m); await idle(); };

    await size(cfg.sizes[0]);
    await page.goto(cfg.base + '/?token=' + encodeURIComponent(cfg.token) + '#/analysis', { waitUntil: 'load' });
    await ev("localStorage.clear()");
    await page.goto(cfg.base + '/#/analysis', { waitUntil: 'load' });
    await idle();
    obs.steps.load = { href: await ev('location.href'), rec: await text('[data-tour=status-rec]'), brand: await text('.brand') };

    if (cfg.scenario === 'trains') {
      obs.steps.trains = { viewChips: await texts('[data-tour=raster-view] button'), detect: await exists('[data-tour^=detect-]'), panels: (await diag()).panels };
      await click('[data-tour=rail-meta]'); await idle(); obs.steps.trains.meta = await text('[data-tour=page-meta]');
      await click('[data-tour=sheet-close]');
      for (const sz of cfg.sizes) { await size(sz); await idle(); await shot('trains_' + sz); const a = await audit('trains_' + sz); obs.steps['trainsAudit_' + sz] = a; }
      obs.steps.calls = await callsSince(0);
      return;
    }

    // ---------------------------------------------------------------- 1. not detected: the one action, then a detection (held)
    obs.steps.undetected = { covers: await ev("Array.from(document.querySelectorAll('[data-tour^=detect-]')).map(function(e){return e.getAttribute('data-tour')})"),
      status: await texts('[data-tour=status-state] button'), panels: (await diag()).panels };
    await shot('01_undetected');
    writeFileSync(cfg.hold, 'hold');
    const n0 = await ncalls();
    await click('[data-tour^=detect-] button.act');
    await sleep(1500);
    obs.steps.detecting = { panels: (await diag()).panels, statusJob: await text('[data-tour=status-job]'), shellWait: await text('.status .wait') };
    await shot('02_detecting');
    writeFileSync(cfg.release, 'go');
    await idle(120000);
    obs.steps.detected = { calls: await callsSince(n0), status: await texts('[data-tour=status-state] button'), covers: await exists('[data-tour^=detect-]'), panels: (await diag()).panels,
      legend: await texts('[data-tour=map-legend] .lg span'), mapLo: await text('[data-tour=map-lo]'), mapHi: await text('[data-tour=map-hi]'), removed: await text('[data-tour=map-removed]') };
    await shot('03_culture');

    // ---------------------------------------------------------------- 2. a detection held by another caller: the panels keep their drawing, dimmed, under "Computing"
    const jobId = await ev("fetch('/api/jobs',{method:'POST',headers:{'Content-Type':'application/json','X-Sbitool-Token':sessionStorage.getItem('sbitool.token')},body:JSON.stringify({engine:'workbench',method:'detect',args:{name:" + JSON.stringify(cfg.other) + "}})}).then(function(r){return r.json()}).then(function(j){return j.job})");
    await sleep(500);
    // a new span: the panels' keys change while the engine is busy
    await click('[data-tour=rail-settings]'); await sleep(200);
    for (let i = 0; i < 10; i++) { await ev("(function(){var h=document.querySelector('[data-tour=span-end]');h.focus();h.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft',bubbles:true}));})()"); await sleep(80); }
    await sleep(1500);
    obs.steps.held = { job: jobId, panels: (await diag()).panels, statusJob: await text('[data-tour=status-job]'), span: await text('[data-tour=status-span]') };
    await shot('04_held');
    writeFileSync(cfg.release2, 'go');
    await idle(120000);
    obs.steps.span = { span: await text('[data-tour=status-span]'), t1: await text('[data-tour=span-t1]'), calls: await callsSince(n0) };
    await click('[data-tour=sheet-close]'); await idle();

    // ---------------------------------------------------------------- 3. the map's statistic; the raster's raw traces; comparing two cultures
    let n1 = await ncalls();
    await click('[data-tour=more-map]'); await sleep(150);
    obs.steps.mapStatGuided = await texts('[data-tour=map-stat] button');
    await clickText('[data-tour=map-stat]', 'Burst rate [bursts/min]'); await click('[data-tour=more-map]'); await idle();
    obs.steps.mapStat = { calls: await callsSince(n1), name: await text('[data-tour=map-scale] span'), lo: await text('[data-tour=map-lo]'), hi: await text('[data-tour=map-hi]') };
    n1 = await ncalls();
    await clickText('[data-tour=raster-view]', 'Raw traces'); await idle(120000);
    obs.steps.raw = { calls: await callsSince(n1), panel: (await diag()).panels.raster };
    await shot('05_raw');
    await clickText('[data-tour=raster-view]', 'Raster'); await idle();
    n1 = await ncalls();
    await click('[data-tour=more-stats]'); await sleep(150);
    await clickText('[data-tour=cmp]', cfg.other); await click('[data-tour=more-stats]'); await idle(120000);
    obs.steps.compare = { calls: await callsSince(n1), spans: await text('[data-tour=cmp-spans]'), panel: (await diag()).panels.stats };
    await shot('06_compare');

    // ---------------------------------------------------------------- 4. the arrangement: another one, then my own (probe, map, ISI, summary, raster, spike train)
    n1 = await ncalls();
    await click('[data-tour=rail-arrange]'); await sleep(150);
    await click('[data-tour=thumbs] button[data-arr="top4-strip"]'); await idle();
    const own = [['s1', 'Probe'], ['s2', 'Map'], ['s3', 'ISI distribution'], ['s4', 'Summary'], ['s5', 'Raster'], ['s6', 'Spike train']];
    for (const q of own) { await click('[data-tour=mini] button[data-slot="' + q[0] + '"]'); await sleep(80);
      const ok = await ev("(function(){var L=Array.from(document.querySelectorAll('[data-tour=panel-list] button'));var b=L.filter(function(x){return x.firstChild&&x.firstChild.textContent.trim()===" + JSON.stringify(q[1]) + "})[0];if(!b)return false;b.click();return true})()");
      if (!ok) throw new Error('no panel ' + q[1] + ' in the list'); await sleep(120); }
    await click('[data-tour=sheet-close]'); await idle(120000);
    await click('[data-tour=more-train]'); await sleep(150); const trainStats = await text('[data-tour=train-stats]'); await click('[data-tour=more-train]');
    obs.steps.arranged = { calls: await callsSince(n1), shown: await ev("Array.from(document.querySelectorAll('section.pnl')).map(function(s){return s.getAttribute('data-tour')})"),
      panels: (await diag()).panels, trainStats: trainStats, sum: await texts('[data-tour=sum-row]'), sumScope: await text('[data-tour=summary-scope]') };
    await shot('07_own');

    // ---------------------------------------------------------------- 5. exclude an electrode (picked on the probe), then include it again
    n1 = await ncalls();
    await ev("(function(){var c=document.querySelector('canvas[data-cv=probe]'),r=c.getBoundingClientRect(),H=window.__app.analysis.probeCells;var q=H[0];" +
      "var o={bubbles:true,clientX:r.left+q.x+q.cs/2,clientY:r.top+q.y+q.cs/2,pointerId:1};c.dispatchEvent(new PointerEvent('pointerdown',o));c.dispatchEvent(new PointerEvent('pointerup',o));})()");
    await sleep(200);
    obs.steps.picked = await ev("window.__app.analysis.sel");
    obs.steps.pickDebug = await ev("JSON.stringify({cells: (window.__app.analysis.probeCells || []).slice(0, 2), shown: Array.from(document.querySelectorAll('section.pnl')).map(function(s){return s.getAttribute('data-tour')}), cv: !!document.querySelector('canvas[data-cv=probe]'), more: window.__app.shell.page().instance.state.more, hover: window.__app.shell.page().instance.state.hover})");
    await click('[data-tour=more-probe]'); await sleep(150);
    await click('[data-tour=exclude]'); await idle(120000);
    obs.steps.excluded = { calls: await callsSince(n1), legend: await texts('[data-tour=probe-legend] .lg span'), status: await texts('[data-tour=status-state] button') };
    await shot('08_excluded');
    await click('[data-tour=include-all]'); await idle(120000);
    await click('[data-tour=more-probe]');
    obs.steps.included = { legend: await texts('[data-tour=probe-legend] .lg span') };

    // ---------------------------------------------------------------- 6. a refused setting: the engine's line beside the control, the control restored
    n1 = await ncalls();
    await click('[data-tour=rail-params]'); await sleep(150);
    await layer('standard');
    await ev("(function(){var e=document.querySelector('input[data-ctl=\"bursts.min_spikes\"]');e.focus();e.value='1';e.dispatchEvent(new Event('input',{bubbles:true}));e.blur();})()");
    await idle();
    obs.steps.refused = { calls: await callsSince(n1), err: await text('[data-tour=set-err]'), value: await ev("document.querySelector('input[data-ctl=\"bursts.min_spikes\"]').value") };
    await shot('09_refused');
    await click('[data-tour=sheet-close]'); await idle();

    // ---------------------------------------------------------------- 7. the layers: what each shows
    const layers = {};
    for (const L of ['guided', 'standard', 'expert', 'author']) {
      await layer(L); await preset('Culture');
      await click('[data-tour=more-map]'); await sleep(150);
      const mapChips = await texts('[data-tour=map-stat] button'), smooth = await exists('[data-tour=pop-map] [aria-label=Smoothing]');
      await click('[data-tour=more-map]');
      await click('[data-tour=more-raster]'); await sleep(150);
      const lib = await texts('[data-tour=pop-raster] .lib');
      await click('[data-tour=more-raster]');
      await click('[data-tour=rail-arrange]'); await sleep(150); const json = await exists('[data-tour=arrange-json]'); await click('[data-tour=sheet-close]');
      layers[L] = { mapChips: mapChips, smooth: smooth, lib: lib, json: json };
    }
    obs.steps.layers = layers;
    await layer('guided');

    // ---------------------------------------------------------------- 8. every preset at every size: drawn, audited; the palettes
    obs.steps.sizes = {};
    for (const sz of cfg.sizes) { await size(sz);
      for (const m of ['Culture', 'Spikes', 'Bursts']) { await preset(m); await sleep(300); await idle();
        const a = await audit(m + '_' + sz), name = 'p_' + m + '_' + sz; await shot(name);
        obs.steps.sizes[m + '_' + sz] = { panels: (await diag()).panels, shown: await ev("Array.from(document.querySelectorAll('section.pnl')).map(function(s){return s.getAttribute('data-tour')})"),
          well: await text('[data-tour=well-count]'), bursts: await text('[data-tour=bursts-count]'), audit: { overlaps: a.overlaps, clipped: a.clipped, canvasOverlaps: a.canvasOverlaps, canvasOut: a.canvasOut, canvases: a.canvases } }; }
      // the pages of the rail and a panel's options, audited too
      for (const p of ['meta', 'state', 'settings', 'params', 'arrange']) { await click('[data-tour=rail-' + p + ']'); await idle(); const a = await audit('page_' + p + '_' + sz);
        obs.steps.sizes['page_' + p + '_' + sz] = { audit: { overlaps: a.overlaps, clipped: a.clipped, canvasOverlaps: a.canvasOverlaps, canvasOut: a.canvasOut } }; if (sz === cfg.sizes[0]) await shot('page_' + p); }
      await click('[data-tour=sheet-close]'); await idle();
    }
    await size(cfg.sizes[0]); await preset('Culture');
    obs.steps.palettes = {};
    for (const pal of ['rose', 'olive', 'forest', 'teal']) { await click('button[data-palette="' + pal + '"]'); await sleep(300); await idle();
      const a = await audit('pal_' + pal); await shot('pal_' + pal);
      obs.steps.palettes[pal] = { html: await ev('document.documentElement.className'), canvases: a.canvases }; }
    obs.steps.final = { app: await ev('JSON.parse(JSON.stringify({errors: window.__app.errors, warnings: window.__app.warnings, missing: Object.keys(window.__app.missing)}))'),
      calls: await callsSince(0) };
  } finally {
    await browser.close();
  }
}

main().then(function () { writeFileSync(cfg.out, JSON.stringify(obs)); },
  function (err) { obs.error = String(err && err.stack || err); writeFileSync(cfg.out, JSON.stringify(obs)); process.exitCode = 1; });
