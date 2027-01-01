#!/usr/bin/env node
/* render.js -- mount a .dc.html frame in headless Chrome with the stand-in runtime (support.js), run a scenario,
 * write screenshots, audits and a report. Run it under the machine's lock:  flock /tmp/heavy.lock node render.js ...
 * See README.md for the scenario format and examples.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-core');

const HERE = __dirname;
const FRAME_DIRS = [process.env.SBITOOL_FRAME_DIR || '/home/claude/work/viewer_mock/project'];
const HOST = 'http://dc.local/';
// uploaded assets of the canvas that have a local copy (the contract's Three.js bundle)
const BLOBS = { '17c0a0dc284869b7baed0a48de8ee9ee': process.env.THREE_BUNDLE || '/home/claude/work/builder/bundle/three-bundle.js' };
const FONT_WEIGHTS_SERVED = {}; // filled per request, for the report

// ------------------------------------------------------------------ command line
function usage(msg) {
  if (msg) console.error('render.js: ' + msg);
  console.error(`usage:
  node render.js <scenario.json> [--frame f] [--size s] [--out d]   run a scenario file (the three override it)
  node render.js <frame> [options]                     build a scenario from options
options:
  --size 1440x900[,1280x800,...]   viewport(s); each size runs the whole scenario   (default 1440x900)
  --scale 1|2|1,2                  device scale factor(s) of the screenshots          (default 1)
  --props '{"layer":"expert"}'     props over the frame's defaults
  --step 'click tour:rail-arrange' a step (repeatable, run in order): click <target> | key <Key> |
                                   set <target>=<value> | wait <ms|idle> | props <json>
  --shot                           screenshot after every step (and at rest)
  --audit                          audit after every step (and at rest)
  --texts                          dump the DOM texts after every step
  --out <dir>                      output directory (default out/<frame>/<timestamp>)
  --reduced-motion                 emulate prefers-reduced-motion: reduce
targets: tour:<data-tour> | css:<selector> | name:<accessible name> | text:<visible text>  (append #<n> for the n-th match)`);
  process.exit(2);
}
function parseArgs(argv) {
  if (!argv.length || argv[0] === '-h' || argv[0] === '--help') usage();
  if (/\.json$/.test(argv[0]) && fs.existsSync(argv[0])) {
    const sc = JSON.parse(fs.readFileSync(argv[0], 'utf8'));
    const o = argv.indexOf('--out'); if (o >= 0) sc.out = argv[o + 1];
    const fr = argv.indexOf('--frame'); if (fr >= 0) sc.frame = argv[fr + 1];
    const sz = argv.indexOf('--size'); if (sz >= 0) sc.sizes = argv[sz + 1].split(',');
    return sc;
  }
  const sc = { frame: argv[0], sizes: ['1440x900'], scales: [1], props: {}, steps: [], out: null };
  const every = {};
  for (let i = 1; i < argv.length; i++) {
    const a = argv[i], v = () => { if (i + 1 >= argv.length) usage(a + ' needs a value'); return argv[++i]; };
    if (a === '--size') sc.sizes = v().split(',');
    else if (a === '--scale') sc.scales = v().split(',').map(Number);
    else if (a === '--props') sc.props = JSON.parse(v());
    else if (a === '--step') sc.steps.push(stepFromText(v()));
    else if (a === '--shot') every.screenshot = true;
    else if (a === '--audit') every.audit = true;
    else if (a === '--texts') every.texts = true;
    else if (a === '--out') sc.out = v();
    else if (a === '--reduced-motion') sc.reducedMotion = true;
    else usage('unknown option ' + a);
  }
  sc.steps.unshift({ name: 'rest', wait: 'idle' });
  sc.steps.forEach(s => Object.assign(s, every));
  return sc;
}
function stepFromText(t) {
  const m = /^(\w+)\s*(.*)$/.exec(t.trim()); if (!m) usage('bad step ' + t);
  const [, verb, rest] = m;
  if (verb === 'click') return { click: rest };
  if (verb === 'key') return { key: rest };
  if (verb === 'wait') return { wait: rest === 'idle' ? 'idle' : +rest };
  if (verb === 'props') return { props: JSON.parse(rest) };
  if (verb === 'set') { const k = rest.lastIndexOf('='); return { set: { target: rest.slice(0, k), value: rest.slice(k + 1) } }; }
  usage('unknown step verb ' + verb);
}
function findFrame(f) {
  if (fs.existsSync(f)) return path.resolve(f);
  const names = [f, f + '.dc.html'];
  for (const d of FRAME_DIRS) for (const n of names) if (fs.existsSync(path.join(d, n))) return path.join(d, n);
  throw new Error('frame not found: ' + f);
}

// ------------------------------------------------------------------ fonts: the Google Fonts stylesheet, answered from @fontsource
function fontCss(url) {
  const u = new URL(url), out = [], missing = [];
  for (const fam of u.searchParams.getAll('family')) {
    const [name, spec] = fam.split(':');
    let weights = ['400'];
    if (spec && /wght@/.test(spec)) weights = spec.split('@')[1].split(';').map(w => w.split(',').pop());
    const pkg = name.toLowerCase().replace(/\+| /g, '-');
    const dir = path.join(HERE, 'node_modules', '@fontsource', pkg);
    for (const w of weights) {
      const f = path.join(dir, w + '.css');
      if (!fs.existsSync(f)) { missing.push(name.replace(/\+/g, ' ') + ' ' + w); continue; }
      out.push(fs.readFileSync(f, 'utf8').replace(/url\(\.\/files\//g, 'url(' + HOST + '__fonts/' + pkg + '/files/'));
      FONT_WEIGHTS_SERVED[name.replace(/\+/g, ' ') + ' ' + w] = true;
    }
  }
  return { css: out.join('\n'), missing };
}

// ------------------------------------------------------------------ the page
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.jpg': 'image/jpeg' };
async function openPage(browser, frameFile, sc, size, log) {
  const page = await browser.newPage();
  const [w, h] = size.split('x').map(Number);
  await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  if (sc.reducedMotion) await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await page.evaluateOnNewDocument(p => { window.__DC_PROPS__ = p; }, sc.props || {});
  await page.setRequestInterception(true);
  const dir = path.dirname(frameFile);
  page.on('request', req => {
    const url = req.url();
    try {
      if (url.startsWith('data:') || url.startsWith('blob:')) return req.continue();
      if (url.startsWith('https://fonts.googleapis.com/css')) {
        const r = fontCss(url); r.missing.forEach(m => log.fontsMissing.add(m));
        return req.respond({ status: 200, contentType: 'text/css', body: r.css });
      }
      if (url.startsWith(HOST)) {
        const p = decodeURIComponent(new URL(url).pathname).replace(/^\/+/, '');
        let file = null;
        if (p === 'support.js') file = path.join(HERE, 'support.js');
        else if (p.startsWith('__fonts/')) file = path.join(HERE, 'node_modules', '@fontsource', p.slice(8));
        else if (p.startsWith('_blob/') && BLOBS[p.slice(6)] && fs.existsSync(BLOBS[p.slice(6)])) file = BLOBS[p.slice(6)];
        else file = path.join(dir, p);
        if (!path.resolve(file).startsWith(path.resolve(dir)) && !file.startsWith(HERE) && !Object.values(BLOBS).includes(file)) file = null;
        if (file && fs.existsSync(file) && fs.statSync(file).isFile()) {
          return req.respond({ status: 200, contentType: MIME[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) });
        }
        if (/favicon\.ico$/.test(url)) return req.respond({ status: 204, body: '' });
        log.notFound.add(url); return req.respond({ status: 404, body: 'not found' });
      }
      log.blocked.add(url); return req.abort('blockedbyclient');
    } catch (e) { log.errors.push('request handler: ' + e); return req.abort(); }
  });
  page.on('console', m => {
    if (m.type() !== 'error' && m.type() !== 'warning') return;
    // the browser's own parse of <x-dc> (discarded by support.js) complains about holes in SVG attributes: not the frame's fault
    if (/\{\{/.test(m.text())) { log.templateParseNoise++; return; }
    log.console.push(m.type() + ': ' + m.text().slice(0, 400));
  });
  page.on('pageerror', e => log.errors.push('pageerror: ' + String(e.message || e).slice(0, 400)));
  const url = HOST + encodeURIComponent(path.basename(frameFile));
  await page.goto(url, { waitUntil: 'load', timeout: 60000 });
  await page.addScriptTag({ content: fs.readFileSync(path.join(HERE, 'audit.js'), 'utf8') });
  return page;
}
async function waitIdle(page, maxMs) {
  const t0 = Date.now(); let st = null;
  while (Date.now() - t0 < (maxMs || 20000)) {
    st = await page.evaluate(() => window.__dc ? Object.assign(window.__dc.idle(), { fontsDone: document.fonts.status === 'loaded' }) : null);
    if (st && (st.errors && !st.mounted)) break;
    if (st && st.mounted && st.fontsDone && st.pendingTimeouts === 0 && st.msSinceRender >= 300) { await page.evaluate(() => document.fonts.ready); return Object.assign(st, { idle: true, waitedMs: Date.now() - t0 }); }
    await new Promise(r => setTimeout(r, 100));
  }
  return Object.assign(st || {}, { idle: false, waitedMs: Date.now() - t0 });
}

// ------------------------------------------------------------------ targets and actions
function parseTarget(t) {
  if (t && typeof t === 'object') return t;
  let s = String(t), index = 0; const m = /#(\d+)$/.exec(s); if (m && !/^css:/.test(s)) { index = +m[1]; s = s.slice(0, m.index); }
  const k = s.indexOf(':'), kind = k > 0 ? s.slice(0, k) : 'css', val = k > 0 ? s.slice(k + 1) : s;
  const o = { index }; o[kind] = val; return o;
}
async function resolve(page, target) {
  const t = parseTarget(target);
  const handle = await page.evaluateHandle(t => {
    const root = document.querySelector('x-dc-root') || document.body;
    const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility === 'visible'; };
    // reachable: what a pointer at its centre would hit is the element itself, inside it, or around it
    const reach = el => { if (!vis(el)) return false; const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return true; const h = document.elementFromPoint(x, y); return !!h && (h === el || el.contains(h) || h.contains(el)); };
    const order = L0 => L0.filter(reach).concat(L0.filter(el => !reach(el) && vis(el)), L0.filter(el => !vis(el)));
    const norm = s => String(s || '').replace(/\s+/g, ' ').trim();
    let L = [];
    if (t.css) L = Array.from(root.querySelectorAll(t.css));
    else if (t.tour) L = Array.from(root.querySelectorAll('[data-tour="' + t.tour + '"]'));
    else if (t.name || t.text) {
      const want = norm(t.name || t.text), all = Array.from(root.querySelectorAll('*'));
      const name = el => norm(el.getAttribute('aria-label') || el.getAttribute('title') || el.textContent);
      const ctl = el => el.matches('button,a,input,select,textarea,[role=button],[role=switch],[role=tab]') || (window.__dc && window.__dc.hasHandler(el));
      const exact = all.filter(el => (t.name ? name(el) : norm(el.textContent)) === want);
      L = exact.filter(ctl).concat(exact.filter(el => !ctl(el)));
      if (!L.length) { const part = all.filter(el => (t.name ? name(el) : norm(el.textContent)).includes(want)); L = part.filter(ctl).concat(part.filter(el => !ctl(el))); L.sort((a, b) => (a.textContent || '').length - (b.textContent || '').length); }
      L = order(L);
    }
    const el = L[t.index || 0] || null;
    if (!el) return null;
    // a data-tour target is often a wrapper: click the first control inside it that has a handler
    if (t.tour && !(window.__dc && window.__dc.hasHandler(el, 'click')) && !el.matches('button,a,input,select,textarea')) {
      const inner = Array.from(el.querySelectorAll('*')).find(x => window.__dc && window.__dc.hasHandler(x, 'click')) || el.querySelector('button,a,input'); if (inner) return inner;
    }
    return el;
  }, t);
  const el = handle.asElement(); if (!el) throw new Error('target not found: ' + JSON.stringify(target));
  return el;
}
async function describe(page, el) {
  return page.evaluate(e => ({ tag: e.tagName.toLowerCase(), tour: e.getAttribute('data-tour'), label: e.getAttribute('aria-label'), text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60) }), el);
}
async function act(page, step, rec) {
  if (step.click) {
    const el = await resolve(page, step.click);
    rec.target = await describe(page, el);
    await el.evaluate(e => e.scrollIntoView({ block: 'nearest', inline: 'nearest' }));
    const pt = await el.evaluate(e => { const r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, h = document.elementFromPoint(x, y); return { x, y, ok: !!h && (h === e || e.contains(h) || h.contains(e)), hit: h ? h.tagName.toLowerCase() + (h.className && typeof h.className === 'string' ? '.' + h.className.split(' ')[0] : '') : null }; });
    if (pt.ok) await page.mouse.click(pt.x, pt.y);
    else { rec.warning = 'the target is covered at its centre by ' + pt.hit + '; clicked it with element.click() instead'; await el.evaluate(e => e.click()); }
  }
  if (step.key) await page.keyboard.press(step.key);
  if (step.set) {
    const el = await resolve(page, step.set.target);
    rec.target = await describe(page, el);
    await el.evaluate((e, v) => {
      e.focus();
      const proto = e.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : e.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
      if (e.type === 'checkbox' || e.type === 'radio') { if (String(e.checked) !== String(v)) e.click(); return; }
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(e, String(v));
      e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true }));
    }, step.set.value);
  }
  if (step.props) await page.evaluate(p => window.__dc.setProps(p), step.props);
  if (step.eval) rec.eval = await page.evaluate(step.eval);
  if (typeof step.wait === 'number') await new Promise(r => setTimeout(r, step.wait));
  rec.idle = await waitIdle(page, step.waitMax || 20000);
}

// ------------------------------------------------------------------ main
function summarise(a) {
  const lines = [];
  lines.push('  audit: ' + (a.findings.length ? 'high ' + a.bySeverity.high + ', medium ' + a.bySeverity.medium + ', low ' + a.bySeverity.low + ' -- ' : '') + (Object.keys(a.counts).length ? Object.entries(a.counts).map(([k, v]) => k + ' ' + v).join(', ') : 'no findings') +
    '  (text boxes ' + a.textBoxes + ', controls ' + a.controls + ', canvases ' + a.canvases.length + '; suppressed ' + JSON.stringify(a.suppressed) + ')');
  a.findings.slice(0, 8).forEach(f => lines.push('    [' + f.severity + '] ' + f.kind + ': ' + oneLine(f)));
  if (a.findings.length > 8) lines.push('    ... ' + (a.findings.length - 8) + ' more in the JSON');
  return lines.join('\n');
}
function oneLine(f) {
  const q = x => x ? '"' + (x.text || x.label || '').slice(0, 40) + '" (' + x.path.split(' > ').slice(-2).join(' > ') + ' @' + (x.rect ? x.rect.x + ',' + x.rect.y + ' ' + x.rect.w + 'x' + x.rect.h : '') + ')' : '';
  if (f.kind === 'clipped') return q(f.a) + ' hides ' + f.nLost + ' text box(es) by ' + f.beyond.x + '/' + f.beyond.y + ' px: ' + f.lost.slice(0, 3).map(s => '"' + s + '"').join(', ');
  if (f.kind === 'blank_canvas') return q(f.a) + ' ' + f.note;
  if (f.kind === 'page_overflow_x') return f.a.text + '; sticking out: ' + f.culprits.map(q).join(', ');
  return q(f.a) + ' x ' + q(f.b) + (f.overlap ? ' overlap ' + f.overlap.w + 'x' + f.overlap.h : '') + (f.beyond != null ? ' beyond ' + f.beyond + ' px' : '');
}
async function main() {
  const sc = parseArgs(process.argv.slice(2));
  const frameFile = findFrame(sc.frame);
  const fname = path.basename(frameFile).replace(/\.dc\.html$/, '');
  const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const outDir = path.resolve(sc.out || path.join(HERE, 'out', fname, stamp));
  fs.mkdirSync(outDir, { recursive: true });
  const sizes = sc.sizes || (sc.viewport ? [sc.viewport.width + 'x' + sc.viewport.height] : ['1440x900']);
  const scales = sc.scales || (sc.viewport && sc.viewport.scale ? [].concat(sc.viewport.scale) : [1]);
  const browser = await puppeteer.launch({ executablePath: process.env.SBITOOL_CHROME || '/usr/bin/google-chrome', headless: true, protocolTimeout: 25000,
    // render_exact.js: ONE raster thread, so that two renders of the same file are the same pixels (the plain renderer's
    // noise is Chrome's raster threads: SPEC 'Block 99, commit A' and 'The kit commit ef074ea'). Cost: a run's first
    // screenshot sometimes times out; repeat that run. Scenarios with a playing or running clock need the clock fixed.
    args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none', '--disable-dev-shm-usage', '--num-raster-threads=1',
      '--disable-partial-raster', '--disable-gpu-rasterization', '--disable-threaded-animation', '--disable-checker-imaging',
      '--disable-image-animation-resync', '--run-all-compositor-stages-before-draw', '--disable-new-content-rendering-timeout'] });
  const report = { frame: frameFile, props: sc.props || {}, runs: [] };
  let bad = false;
  try {
    for (const size of sizes) {
      const log = { templateParseNoise: 0, blocked: new Set(), notFound: new Set(), fontsMissing: new Set(), console: [], errors: [] };
      const page = await openPage(browser, frameFile, sc, size, log);
      const run = { size, steps: [] }; report.runs.push(run);
      console.log(fname + ' @ ' + size);
      const steps = sc.steps && sc.steps.length ? sc.steps : [{ name: 'rest', wait: 'idle', screenshot: true, audit: true }];
      for (let i = 0; i < steps.length; i++) {
        const st = steps[i], name = (st.name || (i === 0 ? 'rest' : 'step' + i)).replace(/[^\w.-]+/g, '_');
        const rec = { i, name, action: Object.fromEntries(Object.entries(st).filter(([k]) => ['click', 'key', 'set', 'wait', 'props', 'eval'].includes(k))) };
        const base = path.join(outDir, size + '_' + String(i).padStart(2, '0') + '_' + name);
        try { await act(page, st, rec); } catch (e) { rec.error = String(e.message || e); bad = true; }
        const shots = st.screenshot === true ? scales : st.screenshot ? [].concat(st.screenshot.scale || scales) : [];
        for (const s of shots) {
          if (s !== 1) { await page.setViewport({ width: +size.split('x')[0], height: +size.split('x')[1], deviceScaleFactor: s }); await waitIdle(page, 5000); }
          const f = base + (s === 1 ? '' : '@' + s + 'x') + '.png';
          await page.screenshot({ path: f, fullPage: !!st.fullPage });
          (rec.screenshots = rec.screenshots || []).push(f);
          if (s !== 1) { await page.setViewport({ width: +size.split('x')[0], height: +size.split('x')[1], deviceScaleFactor: 1 }); await waitIdle(page, 5000); }
        }
        if (st.texts) { rec.texts = await page.evaluate(() => window.__dcTexts()); fs.writeFileSync(base + '_texts.json', JSON.stringify(rec.texts, null, 1)); rec.textsFile = base + '_texts.json'; delete rec.texts; }
        if (st.check) {
          rec.check = [];
          for (const [want, list] of Object.entries(st.check)) for (const t of [].concat(list)) {
            let found = false; try { await resolve(page, t); found = true; } catch (e) { found = false; }
            const ok = want === 'exists' ? found : !found; if (!ok) bad = true; rec.check.push({ [want]: t, ok });
          }
        }
        if (st.audit) {
          const a = await page.evaluate(o => window.__dcAudit(o), st.auditOptions || {});
          fs.writeFileSync(base + '_audit.json', JSON.stringify(a, null, 1));
          rec.audit = { file: base + '_audit.json', counts: a.counts, suppressed: a.suppressed };
          rec.auditSummary = summarise(a);
        }
        rec.dc = await page.evaluate(() => window.__dc ? { mounted: window.__dc.mounted, renders: window.__dc.renders, errors: window.__dc.errors.slice(), missingHoles: Object.keys(window.__dc.missing).slice(0, 30), warnings: Array.from(new Set(window.__dc.warnings)).slice(0, 10) } : { mounted: false, errors: ['support.js did not load'] });
        if (!rec.dc.mounted || rec.dc.errors.length) bad = true;
        run.steps.push(rec);
        console.log(' ' + String(i).padStart(2) + ' ' + name + (rec.target ? ' -> ' + (rec.target.tour || rec.target.label || rec.target.text || rec.target.tag) : '') +
          (rec.error ? '  ERROR ' + rec.error : '') + (rec.warning ? '  WARNING ' + rec.warning : '') + (rec.idle && !rec.idle.idle ? '  (not idle after ' + rec.idle.waitedMs + ' ms: ' + JSON.stringify(rec.idle) + ')' : '') +
          (rec.dc.errors.length ? '  RUNTIME ERRORS: ' + rec.dc.errors.join(' || ').slice(0, 600) : '') + (rec.check ? '  checks: ' + rec.check.map(c => (c.ok ? 'ok ' : 'FAIL ') + JSON.stringify(c)).join(', ') : '') +
          (rec.screenshots ? '\n    ' + rec.screenshots.map(f => path.relative(process.cwd(), f)).join('  ') : ''));
        if (rec.auditSummary) console.log(rec.auditSummary);
      }
      run.blocked = Array.from(log.blocked); run.notFound = Array.from(log.notFound); run.fontsMissing = Array.from(log.fontsMissing);
      run.console = log.console; run.templateParseNoise = log.templateParseNoise; run.pageErrors = log.errors; run.fontsServed = Object.keys(FONT_WEIGHTS_SERVED);
      run.fontsLoaded = await page.evaluate(() => Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '') + ' ' + f.weight).filter((v, i, a) => a.indexOf(v) === i));
      console.log('  network: blocked ' + run.blocked.length + (run.blocked.length ? ' [' + run.blocked.slice(0, 5).join(', ') + ']' : '') + ', 404 ' + run.notFound.length + (run.notFound.length ? ' [' + run.notFound.slice(0, 5).join(', ') + ']' : '') +
        '; fonts loaded: ' + run.fontsLoaded.join(', ') + (run.fontsMissing.length ? '; fonts NOT available offline: ' + run.fontsMissing.join(', ') : ''));
      if (run.pageErrors.length || run.console.length) console.log('  console/page errors: ' + run.pageErrors.concat(run.console).slice(0, 6).join(' || ').slice(0, 1200));
      await page.close();
    }
  } finally { await browser.close(); }
  fs.writeFileSync(path.join(outDir, 'report.json'), JSON.stringify(report, null, 1));
  console.log('report: ' + path.join(outDir, 'report.json'));
  process.exit(bad ? 1 : 0);
}
main().catch(e => { console.error(e); process.exit(3); });
