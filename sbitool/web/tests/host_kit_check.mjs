/* host_kit_check.mjs -- the kit's own checks `host` (H1 to H13), `pageNeeds` (K-a to K-h) and `views` (the two views, the
 * board; block G0, point 8) on a page as build_pages.py
 * built it, with what the real server put on it (specs/SPEC.md block 96d, item 6).
 *
 * Run: node host_kit_check.mjs PAGE.html RECORDED.json KIT_CHECK.js
 *   RECORDED  {data, project, params, results, subject}: taken from the page by host_check.mjs after a whole run
 *
 * Those checks open the page many times, each time with a host of their own that has the members under test and nothing else,
 * and once with none. A built page cannot stand without its four doors (KIT_HOST.data, .project, .colors, .layout) and has no
 * step it can compute: the doors are given the recorded values here, a step's compute its recorded result, and every other
 * word of KIT_HOST is left to the check. The last line: ALL PASS n of n checks, or n of m checks failed.
 *
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [, , pagePath, recordedPath, kitCheck] = process.argv;
const K = createRequire(import.meta.url)(kitCheck), R = JSON.parse(readFileSync(recordedPath, 'utf8'));
const DOORS = [['var KIT_DATA = KIT_HOST.data;', 'var KIT_DATA = RECORDED.data();'], ['var KIT_PROJECT = KIT_HOST.project;', 'var KIT_PROJECT = RECORDED.project;'],
  ['KIT_HOST.colors(KIT_COLORS);', ''], ['return KIT_HOST.layout(kitLayout0(kit), kit);', 'return RECORDED.layout(kitLayout0(kit));']];

globalThis.RECORDED = {
  data: function () { return JSON.parse(JSON.stringify(R.data)); }, project: R.project,
  layout: function (L) {                      // what the host does to a layout: the server's rows, and the steps' results
    L.params.forEach(function (q) { const r = R.params.filter(function (x) { return x.id === q.id; })[0]; if (r) Object.assign(q, r); });
    L.steps.forEach(function (s) { s.compute = function () { return JSON.parse(JSON.stringify(R.results[s.id])); }; });
    L.problems = function () { return []; };
    return L;
  }
};

let html = readFileSync(pagePath, 'utf8');
DOORS.forEach(function (d) { if (html.split(d[0]).length !== 2) throw new Error('the page has not one "' + d[0] + '"'); html = html.replace(d[0], function () { return d[1]; }); });
const dir = mkdtempSync(join(tmpdir(), 'sbitool_kitcheck_')), path = join(dir, 'page.html');
writeFileSync(path, html);
const F = K.load(path);
rmSync(dir, { recursive: true });
await K.host(F);
const nHost = F.n;
K.pageNeeds(F);
const nNeeds = F.n - nHost, nViews = await K.views(F);
console.log('host ' + nHost + ', pageNeeds ' + nNeeds + ', views ' + nViews);
process.exit(K.report(F));
