/* data.test.mjs -- unit checks of data.js with fake fetches (specs/SPEC.md block 51, test part 1): the
 * states, one request per key, previous() by family, invalidate (also in flight), the busy retry after the
 * job, errors, pending(), the waiting mark's drawing calls.
 * Run: node sbitool/web/tests/data.test.mjs   (prints PASS / FAIL lines; exit 1 on a failure)
 * Pure ASCII, LF only. */

import { DataLayer, family, waiting, spinnerPoints, WORD } from '../data.js';

const results = [];
async function check(name, fn) {
  try { const detail = await fn(); results.push(['PASS', name, detail || '']); }
  catch (err) { results.push(['FAIL', name, err && err.stack ? err.stack.split('\n').slice(0, 4).join(' | ') : String(err)]); }
}
function eq(a, b, what) { const A = JSON.stringify(a), B = JSON.stringify(b); if (A !== B) throw new Error((what || 'value') + ': expected ' + B + ', got ' + A); }
function ok(c, what) { if (!c) throw new Error(what); }
const tick = function () { return new Promise(function (r) { setTimeout(r, 0); }); };

/** A fetch whose promise the test settles: f.resolve(v), f.reject(e); f.calls counts the calls. */
function deferredFetch() {
  const f = function () { f.calls++; return new Promise(function (res, rej) { f.resolve = res; f.reject = rej; }); };
  f.calls = 0;
  return f;
}

await check('states and one request per key', async function () {
  const changes = [], pend = [];
  const d = new DataLayer(function (k) { changes.push(k); }, { onPending: function (n) { pend.push(n); } });
  const f = deferredFetch();
  eq(d.get('stats?t0=0', f), { state: 'computing', value: undefined, error: null }, 'first get');
  eq(d.get('stats?t0=0', f).state, 'computing', 'second get');
  const g = deferredFetch();
  d.get('stats?t0=0', g);
  eq([f.calls, g.calls], [1, 0], 'one request for the key');
  eq(d.pending(), 1, 'pending');
  f.resolve({ n: 3 }); await tick();
  eq(d.get('stats?t0=0', f), { state: 'ready', value: { n: 3 }, error: null }, 'ready');
  eq(changes, ['stats?t0=0'], 'onChange once');
  eq(pend, [1, 0], 'pending counts');
  return 'computing -> ready; 1 request for 3 gets; onChange once; pending 1 -> 0';
});

await check('previous by family, invalidate', async function () {
  const d = new DataLayer(function () {});
  const a = deferredFetch(), b = deferredFetch(), c = deferredFetch();
  eq(family('map?stat=rate&t=1'), 'map', 'family'); eq(family('probe'), 'probe', 'family without ?');
  eq(d.previous('map?x=1'), undefined, 'no previous yet');
  d.get('map?x=1', a); a.resolve('A'); await tick();
  d.get('map?x=2', b);
  eq(d.get('map?x=2', b).state, 'computing', 'new key of the family computes');
  eq(d.previous('map?x=2'), 'A', 'previous = the last ready value of the family');
  eq(d.previous('probe'), undefined, 'another family');
  b.resolve('B'); await tick();
  eq(d.previous('map?x=1'), 'B', 'the last ready one');
  eq(d.invalidate('map?x=1'), 1, 'one key invalidated');
  eq(d.get('map?x=1', c).state, 'computing', 'computing again');
  eq(c.calls, 1, 'fetched again');
  eq(d.previous('map?x=1'), 'B', 'previous kept through an invalidation');
  c.resolve('C'); await tick();
  eq(d.get('map?x=1', c).value, 'C', 'new value');
  eq(d.invalidate('map'), 2, 'prefix invalidates both');
  return 'family = up to "?"; previous kept while waiting and through invalidate';
});

await check('invalidate while in flight: never two requests', async function () {
  const changes = [];
  const d = new DataLayer(function (k) { changes.push(k); });
  const f = deferredFetch(), g = deferredFetch();
  d.get('k', f);
  d.invalidate('k');
  eq(d.get('k', g).state, 'computing', 'still computing');
  eq([f.calls, g.calls], [1, 0], 'no second request while the first is in flight');
  f.resolve('old'); await tick();
  eq(changes, ['k'], 'told');
  eq(d.previous('k'), undefined, 'the stale answer is dropped');
  eq(d.get('k', g).state, 'computing', 'the next get fetches again');
  eq(g.calls, 1, 'one new request');
  g.resolve('new'); await tick();
  eq(d.get('k', g).value, 'new', 'the new value');
  return 'stale answer dropped; one new request after it';
});

await check('busy is retried when the job ends; errors', async function () {
  const waited = [];
  let release;
  const d = new DataLayer(function () {}, { waitForJob: function (id) { waited.push(id); return new Promise(function (r) { release = r; }); } });
  let n = 0;
  const f = function () { n++; return n === 1 ? Promise.reject({ status: 409, error: 'busy', busy: true, job: '7' }) : Promise.resolve('ok'); };
  d.get('c', f); await tick();
  eq([n, waited], [1, ['7']], 'refused busy, waiting on job 7');
  eq(d.get('c', f).state, 'computing', 'computing while the job runs');
  eq(d.pending(), 1, 'still pending');
  release('done'); await tick(); await tick();
  eq([n, d.get('c', f).state, d.get('c', f).value], [2, 'ready', 'ok'], 'retried once, ready');
  const e = new DataLayer(function () {});
  e.get('x', function () { return Promise.reject({ status: 400, error: 'the span is empty', busy: false, job: null }); });
  e.get('y', function () { throw new Error('thrown'); });
  await tick();
  eq(e.get('x').state + '|' + e.get('x').error, 'error|the span is empty', 'a refusal is an error state');
  eq(e.get('y').error, 'thrown', 'a thrown error too');
  eq(e.pending(), 0, 'nothing pending');
  return 'busy -> waitForJob(7) -> retried -> ready; refusals and throws -> error';
});

await check('the waiting mark draws the dimmed cover, the spiral and one word', async function () {
  const calls = [];
  const ctx = new Proxy({}, { get: function (t, k) { if (k in t) return t[k]; return function () { calls.push([k].concat(Array.from(arguments))); }; },
    set: function (t, k, v) { t[k] = v; calls.push(['=' + String(k), v]); return true; } });
  waiting(ctx, 200, 100, { surface: '#121212', accent: '#E9BCB9', ink: '#F4ECEC' }, 1.5, false);
  const texts = calls.filter(function (c) { return c[0] === 'fillText'; });
  eq(texts.length, 1, 'one text'); eq(texts[0][1], WORD, 'the word'); eq(WORD, 'Computing', 'V7');
  const rect = calls.filter(function (c) { return c[0] === 'fillRect'; })[0];
  eq(rect.slice(1), [0, 0, 200, 100], 'the cover over the whole canvas');
  eq(calls.filter(function (c) { return c[0] === 'arc'; }).length, 28, '28 points');
  const still = spinnerPoints(10, 5, true), still0 = spinnerPoints(10, 0, true);
  eq(still, still0, 'calm: the same at every time');
  return 'cover 0,0,200,100; 28 points; one fillText "Computing"; calm = still';
});

let bad = 0;
results.forEach(function (r) { if (r[0] !== 'PASS') bad++; console.log(r[0] + ' data/' + r[1] + (r[2] ? ': ' + r[2] : '')); });
process.exit(bad ? 1 : 0);
