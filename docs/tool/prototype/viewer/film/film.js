// film.js -- the front page's opening as frames: the page's sequence clock is pinned at each instant (30 per second)
// and the page is screenshotted (JPEG).  Uses the render harness's page loader (render.js's openPage, read as source).
//   node film.js <frame.dc.html> <palette> <outdir> [--only t1,t2,...] [--size 1920x1080] [--tail 1.5]
'use strict';
const fs = require('fs'), path = require('path'), Module = require('module');
const R = '/home/claude/work/proto/render', rq = Module.createRequire(R + '/render.js');
const src = fs.readFileSync(R + '/render.js', 'utf8').replace(/^#!.*\n/, '').replace(/main\(\)\.catch\([^\n]*\);?\s*$/, '');
const H = new Function('require', '__dirname', 'module', src + '\n;return { openPage, waitIdle };')(rq, R, {});
const puppeteer = rq('puppeteer-core');
const [frame, pal, out] = process.argv.slice(2), arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const only = arg('--only', null), size = arg('--size', '1920x1080'), tail = +arg('--tail', '1.5'), FPS = 30;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none', '--disable-dev-shm-usage'] });
  const log = { fontsMissing: new Set(), notFound: new Set(), blocked: new Set(), console: [], errors: [], templateParseNoise: 0 };
  const page = await H.openPage(browser, path.resolve(frame), { props: { layer: 'guided', palette: pal } }, size, log);
  await H.waitIdle(page, 20000);
  const info = await page.evaluate(() => { const c = document.querySelector('.viewer').__cmp; c._pinOpening(0); return { done: c._tDone, page: c._tPage }; });
  // the plan is made at mount: its end fixes the film's length (the page standing, then tail s at rest)
  await new Promise((r) => setTimeout(r, 300));
  const t2 = await page.evaluate(() => { const c = document.querySelector('.viewer').__cmp; return { done: c._tDone, page: c._tPage, end: document.getElementById('page-bg').__waves.plan().end }; });
  const total = t2.done + tail, times = only ? only.split(',').map(Number) : Array.from({ length: Math.round(total * FPS) + 1 }, (_, k) => k / FPS);
  const t0 = Date.now();
  for (let k = 0; k < times.length; k++) {
    const t = times[k];
    // the page's own CSS animations and transitions run on the film's clock too: each is paused and set to the film time
    // elapsed since it was first seen (otherwise they would run on the wall clock, several times slower than the film's)
    await page.evaluate((tt) => new Promise((res) => { const c = document.querySelector('.viewer').__cmp; c._pinOpening(tt);
      const sync = () => { const M = window.__filmAnims || (window.__filmAnims = new Map()); document.getAnimations().forEach((a) => { if (!M.has(a)) M.set(a, tt); a.pause();
        const d = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().endTime : Infinity; a.currentTime = Math.min(isFinite(d) ? d : 1e9, Math.max(0, (tt - M.get(a)) * 1000)); }); };
      requestAnimationFrame(() => { sync(); requestAnimationFrame(() => { sync(); setTimeout(res, 0); }); }); }), t);
    await page.screenshot({ path: path.join(out, (only ? 't' + t.toFixed(2) : String(k).padStart(5, '0')) + '.jpg'), type: 'jpeg', quality: 92 });
  }
  console.log(JSON.stringify({ palette: pal, frames: times.length, tPage: t2.page, tDone: t2.done, planEnd: t2.end, seconds: (Date.now() - t0) / 1000, errors: log.errors, console: log.console.slice(0, 5) }));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(3); });
