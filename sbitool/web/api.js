/* api.js -- the client of block 50's server (specs/SPEC.md blocks 50 and 51).
 *
 * token()                       the access token: read once from ?token= in the address, kept in
 *                               sessionStorage, removed from the address bar (history.replaceState)
 * info()                        GET /api/info
 * call(engine, method, args)    POST /api/call/<engine>/<method> -> a promise of the decoded value
 * job(engine, method, args, onProgress)
 *                               POST /api/jobs, then GET /api/jobs/<id> every POLL_MS until done, failed or
 *                               cancelled; onProgress(record) at each poll that has a progress record
 * waitForJob(id)                resolves when the job is no longer queued or running (or is gone)
 * decode(value)                 every {"__ndarray__": true, ...} object -> a typed array with .shape
 * running()                     the number of jobs this page is following; onActivity(fn) is told when
 *                               it changes
 *
 * A refusal rejects with {status, error, busy, job}: status is the HTTP status of the refusal (0 when the
 * server cannot be reached; null when the refusal is not an HTTP one: a failed or cancelled job, an array
 * that cannot be decoded); busy is true for the server's 409 "busy", job the job it names.
 *
 * Pure ASCII, LF only.
 */

export const POLL_MS = 400;
export const TOKEN_HEADER = 'X-Sbitool-Token';
const STORE_KEY = 'sbitool.token';
const G = typeof window !== 'undefined' ? window : globalThis;

let _token = null;
let _jobs = 0;
const _listeners = [];

function refusal(status, error, job) {
  return { status: status, error: error, busy: status === 409 && error === 'busy', job: job == null ? null : job };
}

/** The access token (see the header); null when there is none. */
export function token() {
  if (_token !== null) return _token;
  let t = null;
  if (typeof location !== 'undefined') {
    const url = new URL(location.href);
    t = url.searchParams.get('token');
    if (t) {
      try { G.sessionStorage.setItem(STORE_KEY, t); } catch (e) { /* storage refused: the token lives in memory */ }
      url.searchParams.delete('token');
      if (G.history && G.history.replaceState) G.history.replaceState(G.history.state, '', url.pathname + url.search + url.hash);
    }
  }
  if (!t) { try { t = G.sessionStorage ? G.sessionStorage.getItem(STORE_KEY) : null; } catch (e) { t = null; } }
  _token = t || null;
  return _token;
}

// ------------------------------------------------------------------ the codec (inverse of server.encode)
const ITEM = { '<f4': 4, '<f8': 8, '<i8': 8, '|u1': 1 };
const LITTLE = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;
const LIMIT = 2n ** 53n;

function bytesOf(b64) {
  const bin = atob(b64), n = bin.length, out = new Uint8Array(n);
  for (let i = 0; i < n; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function decodeArray(d) {
  const dtype = d.dtype, shape = d.shape;
  if (!Object.prototype.hasOwnProperty.call(ITEM, dtype)) throw refusal(null, 'an encoded array of dtype ' + dtype + ' cannot be decoded');
  if (!Array.isArray(shape) || !shape.every(function (s) { return Number.isInteger(s) && s >= 0; })) throw refusal(null, 'an encoded array has a malformed shape');
  if (typeof d.b64 !== 'string') throw refusal(null, 'an encoded array has no b64 string');
  const n = shape.reduce(function (a, b) { return a * b; }, 1);
  const raw = bytesOf(d.b64);
  if (raw.length !== n * ITEM[dtype]) throw refusal(null, 'an encoded array of shape [' + shape + '] needs ' + n * ITEM[dtype] + ' bytes, got ' + raw.length);
  const buf = raw.buffer, view = new DataView(buf);
  let out;
  if (dtype === '|u1') out = raw;
  else if (dtype === '<f4') {
    if (LITTLE) out = new Float32Array(buf);
    else { out = new Float32Array(n); for (let i = 0; i < n; i++) out[i] = view.getFloat32(4 * i, true); }
  } else if (dtype === '<f8') {
    if (LITTLE) out = new Float64Array(buf);
    else { out = new Float64Array(n); for (let i = 0; i < n; i++) out[i] = view.getFloat64(8 * i, true); }
  } else {   // '<i8': the exact integers as float64, refused beyond 2^53 in magnitude
    out = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const v = view.getBigInt64(8 * i, true);
      if (v > LIMIT || v < -LIMIT) throw refusal(null, 'an integer array holds ' + v + ', beyond 2^53: it cannot be held exactly');
      out[i] = Number(v);
    }
  }
  out.shape = shape.slice();
  return out;
}

/** `value` (as the server sends it) with every encoded array turned into a typed array with .shape:
 *  Float32Array for "<f4", Float64Array for "<f8" and for "<i8" (exact integers; refused beyond 2^53),
 *  Uint8Array for "|u1". Throws a refusal on a malformed array. */
export function decode(value) {
  if (Array.isArray(value)) return value.map(decode);
  if (value !== null && typeof value === 'object') {
    if (value.__ndarray__ === true) return decodeArray(value);
    const out = {};
    Object.keys(value).forEach(function (k) { out[k] = decode(value[k]); });
    return out;
  }
  return value;
}

// ------------------------------------------------------------------ requests
async function request(method, path, body) {
  const headers = {};
  const t = token();
  if (t) headers[TOKEN_HEADER] = t;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let r;
  try {
    r = await fetch(path, { method: method, headers: headers, body: body === undefined ? undefined : JSON.stringify(body), cache: 'no-store' });
  } catch (err) {
    throw refusal(0, 'the server cannot be reached: ' + (err && err.message ? err.message : String(err)));
  }
  let data = null;
  try { data = await r.json(); } catch (err) { data = null; }
  return { status: r.status, data: data };
}

function refused(res) {
  const d = res.data || {};
  return refusal(res.status, typeof d.error === 'string' ? d.error : 'HTTP ' + res.status, d.job);
}

/** GET /api/info: {version, engines: {name: bool}, methods, long}. */
export async function info() {
  const res = await request('GET', '/api/info');
  if (res.status !== 200) throw refused(res);
  return res.data;
}

/** A call made at once: a promise of the decoded value, or a rejection {status, error, busy, job}. */
export async function call(engine, method, args) {
  const res = await request('POST', '/api/call/' + encodeURIComponent(engine) + '/' + encodeURIComponent(method), args || {});
  if (res.status !== 200) throw refused(res);
  return decode(res.data.result);
}

function sleep(ms) { return new Promise(function (resolve) { G.setTimeout(resolve, ms); }); }

function activity(delta) {
  _jobs += delta;
  _listeners.slice().forEach(function (fn) { try { fn(_jobs); } catch (e) { /* a listener's error is its own */ } });
}

/** The number of jobs this page is following (started with job()). */
export function running() { return _jobs; }

/** fn(n) is called whenever running() changes; returns a function that removes it. */
export function onActivity(fn) {
  _listeners.push(fn);
  return function () { const i = _listeners.indexOf(fn); if (i >= 0) _listeners.splice(i, 1); };
}

/** A call run as a job (block 50's queue): a promise of the decoded result. onProgress(record) is called
 *  at each poll whose job has a progress record (block 71's record). */
export async function job(engine, method, args, onProgress) {
  const res = await request('POST', '/api/jobs', { engine: engine, method: method, args: args || {} });
  if (res.status !== 202) throw refused(res);
  const id = res.data.job;
  activity(+1);
  try {
    for (;;) {
      const r = await request('GET', '/api/jobs/' + encodeURIComponent(id));
      if (r.status !== 200) throw refused(r);
      const j = r.data;
      if (j.progress != null && onProgress) { try { onProgress(j.progress); } catch (e) { /* the page's callback */ } }
      if (j.state === 'done') return decode(j.result);
      if (j.state === 'failed') throw refusal(null, j.error, id);
      if (j.state === 'cancelled') throw refusal(null, 'cancelled', id);
      await sleep(POLL_MS);
    }
  } finally {
    activity(-1);
  }
}

/** Resolves (with the job's last state, or null when the server no longer knows it) once job `id` is
 *  neither queued nor running; polls every POLL_MS. Without an id, resolves after one POLL_MS. */
export async function waitForJob(id) {
  if (id == null) { await sleep(POLL_MS); return null; }
  for (;;) {
    const r = await request('GET', '/api/jobs/' + encodeURIComponent(id));
    if (r.status === 404) return null;
    if (r.status !== 200) throw refused(r);
    if (r.data.state !== 'queued' && r.data.state !== 'running') return r.data.state;
    await sleep(POLL_MS);
  }
}
