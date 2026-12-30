/* diagnostics_kit_check.mjs -- the kit's own checks of the seam (`host`), of what pages need (`pageNeeds`), of a step that a card
 * fills (`stepCard`) and of the two views (`views`) on the Network diagnostics page as build_pages.py built it, with the values
 * that its adapter made of a real server's records (specs/SPEC.md, wave G, blocks G3 to G5, 'For every page' (3)).
 *
 * The other pages use host_kit_check.mjs. This page needs two things that it does not have:
 *   - no run fills the first step: the card's action does, through kit.data.host.start (kit_host.js). A stand-in of that member,
 *     one for each page that a check opens, gives the recorded held-out set after twelve ticks, as the frame's own action does;
 *   - the values hold matrices, flat arrays with their `shape`, which JSON alone would drop.
 *
 * Run: node diagnostics_kit_check.mjs PAGE.html RECORDED.json KIT_CHECK.js
 *   RECORDED  {data, project, params, results}, written by diagnostics_adapt.test.mjs; a matrix as {shape, v}
 * The last line: ALL PASS n of n checks, or n of m checks failed.
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [, , pagePath, recordedPath, kitCheck] = process.argv, TICKS = 12, TICK_MS = 5;
const K = createRequire(import.meta.url)(kitCheck), text = readFileSync(recordedPath, 'utf8');
const missing = { NaN: NaN, Infinity: Infinity, '-Infinity': -Infinity };
/** A fresh copy of what was recorded, its matrices as the page has them. */
function fresh(part) {
  return (function back(v) {
    if (typeof v === 'string' && v in missing) return missing[v];
    if (Array.isArray(v)) return v.map(back);
    if (v === null || typeof v !== 'object') return v;
    if (Array.isArray(v.shape) && Array.isArray(v.v)) { const m = Float64Array.from(v.v, back); m.shape = v.shape; return m; }
    const o = {}; Object.keys(v).forEach(function (k) { o[k] = back(v[k]); }); return o;
  })(JSON.parse(text)[part]);
}

globalThis.RECORDED = {
  data: function () { return fresh('data'); }, project: fresh('project'),
  layout: function (make, kit) {
    const acts = { load: {}, compute: {} }, H = { kept: {}, actions: acts, running: null, live: {}, keep: function (k, v) { H.kept[k] = v; kit.patch({}); } };
    H.start = function (id) {
      let n = 0, timer = 0; const a = acts[id]; a.running = true;
      const show = function () { kit.patch({ running: { step: 'heldout', subject: '_', frac: n / TICKS, note: 'reading', elapsed: 0, cancel: function () { clearTimeout(timer); a.running = false; kit.patch({ jobEnded: true }); } } }); };
      const tick = function () { if (++n < TICKS) { show(); timer = setTimeout(tick, TICK_MS); return; } a.running = false; kit.patch({ results: { _: { heldout: fresh('results').heldout } }, ran: { _: { heldout: { params: {}, route: 'local', when: Date.now() } } } }); };
      show(); timer = setTimeout(tick, TICK_MS);
    };
    kit.data = Object.assign({}, kit.data, { host: H });
    const L = make(kit), rows = fresh('params');
    L.params.forEach(function (q) { const r = rows.filter(function (x) { return x.id === q.id; })[0]; if (!r) throw new Error('no row of the server for ' + q.id); Object.assign(q, r); });
    L.steps.slice(1).forEach(function (s) { s.compute = function () { return fresh('results')[s.id]; }; });
    L.problems = function () { return []; };
    return L;
  }
};

const DOORS = [['var KIT_DATA = KIT_HOST.data;', 'var KIT_DATA = RECORDED.data();'], ['var KIT_PROJECT = KIT_HOST.project;', 'var KIT_PROJECT = RECORDED.project;'],
  ['KIT_HOST.colors(KIT_COLORS);', ''], ['return KIT_HOST.layout(kitLayout0(kit), kit);', 'return RECORDED.layout(kitLayout0, kit);']];
let html = readFileSync(pagePath, 'utf8');
DOORS.forEach(function (d) { if (html.split(d[0]).length !== 2) throw new Error('the page has not one "' + d[0] + '"'); html = html.replace(d[0], function () { return d[1]; }); });
const dir = mkdtempSync(join(tmpdir(), 'sbitool_kitcheck_')), path = join(dir, 'page.html');
writeFileSync(path, html);
const F = K.load(path);
rmSync(dir, { recursive: true });
const said = [];
for (const suite of ['host', 'pageNeeds', 'stepCard', 'views']) { const n = F.n || 0; await K[suite](F); said.push(suite + ' ' + (F.n - n)); }
console.log(said.join(', '));
process.exit(K.report(F));
