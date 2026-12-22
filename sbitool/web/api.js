/* api.js -- the client of the server (specs/SPEC.md blocks 50, 51, 93 and 96).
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
 * Over a project (block 93):
 * project(), openProject(path), createProject(args), closeProject()
 *                               /api/project*: {epoch, project}; the epoch is kept and sent with every later
 *                               request (X-Sbitool-Project), so that this page never writes into a project
 *                               that another tab opened
 * start(engine, method, args)   POST /api/jobs -> the job's id
 * follow(id, onUpdate, {first, stopped})
 *                               polls the job until it has ended and gives it whole ({state, result (decoded),
 *                               problem, ...}); while the server does not answer it asks again every RETRY_MS;
 *                               null when the server no longer knows the job or stopped() is true
 * cancel(id)                    DELETE /api/jobs/<id> -> its answer
 * jobs()                        GET /api/jobs -> the list
 * array(ref, {layout, subject, step})
 *                               GET /api/array of a record's array sent by reference -> a typed array
 * folders(path, files)          GET /api/folders
 * newUpload(), putUpload(id, name, bytes, drawnFrom)
 *                               an export's figures
 * problemOf(err)                a refusal in the kit's form {name, line, what}, with its key and its values
 * onServer(fn)                  fn(what): 'down' and 'up' (the server answers or not), 'key' (401),
 *                               'project' (another project was opened); told once at each change
 *
 * A refusal rejects with {status, error, busy, job}: status is the HTTP status of the refusal (0 when the
 * server cannot be reached; null when the refusal is not an HTTP one: a failed or cancelled job, an array
 * that cannot be decoded); busy is true for the server's 409 "busy", job the job it names. Where the server
 * sent them (block 93), also problem ({severity, name, line, what, key} or null) and problems.
 *
 * Pure ASCII, LF only.
 */

export const POLL_MS = 400;
export const RETRY_MS = 2000;             // between two tries while the server does not answer
export const TOKEN_HEADER = 'X-Sbitool-Token';
export const PROJECT_HEADER = 'X-Sbitool-Project';
export const DRAWN_HEADER = 'X-Sbitool-Drawn-From';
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

/** The typed array of `dtype` (one of the four wire dtypes) and `shape` held by the little-endian C-order
 *  bytes of `buffer` (an ArrayBuffer, used in place where it can be): see decode. */
export function decodeBytes(dtype, shape, buffer) {
  if (!Object.prototype.hasOwnProperty.call(ITEM, dtype)) throw refusal(null, 'an encoded array of dtype ' + dtype + ' cannot be decoded');
  if (!Array.isArray(shape) || !shape.every(function (s) { return Number.isInteger(s) && s >= 0; })) throw refusal(null, 'an encoded array has a malformed shape');
  const n = shape.reduce(function (a, b) { return a * b; }, 1), raw = new Uint8Array(buffer);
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

function decodeArray(d) {
  if (typeof d.b64 !== 'string') throw refusal(null, 'an encoded array has no b64 string');
  return decodeBytes(d.dtype, d.shape, bytesOf(d.b64).buffer);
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
let _epoch = null, _server = 'up';
const _watchers = [];

/** fn(what) at each change of what the server is to this page (see the header); returns its removal. */
export function onServer(fn) {
  _watchers.push(fn);
  return function () { const i = _watchers.indexOf(fn); if (i >= 0) _watchers.splice(i, 1); };
}
/** 'up', 'down', 'key' or 'project': the last told. */
export function serverState() { return _server; }
function server(what) {
  if (what === _server) return;
  _server = what;
  _watchers.slice().forEach(function (fn) { try { fn(what); } catch (e) { /* a listener's error is its own */ } });
}

async function send(method, path, body, headers, anyProject) {
  const t = token();
  if (t) headers[TOKEN_HEADER] = t;
  if (_epoch !== null && !anyProject) headers[PROJECT_HEADER] = String(_epoch);
  let r;
  try {
    r = await fetch(path, { method: method, headers: headers, body: body, cache: 'no-store' });
  } catch (err) {
    if (_server === 'up') server('down');
    throw refusal(0, 'the server cannot be reached: ' + (err && err.message ? err.message : String(err)));
  }
  if (r.status === 401) server('key');
  else if (_server === 'down') server('up');
  return r;
}

async function request(method, path, body, anyProject) {
  const r = await send(method, path, body === undefined ? undefined : JSON.stringify(body), body === undefined ? {} : { 'Content-Type': 'application/json' }, anyProject);
  let data = null;
  try { data = await r.json(); } catch (err) { data = null; }
  if (r.status === 409 && data && data.error === 'another project') server('project');
  return { status: r.status, data: data };
}

function refused(res) {
  const d = res.data || {}, e = refusal(res.status, typeof d.error === 'string' ? d.error : 'HTTP ' + res.status, d.job);
  return withProblems(e, d);
}
function withProblems(e, d) {               // the old engines' bodies (block 50) have neither
  if (d.problem !== undefined) e.problem = d.problem;
  if (d.problems !== undefined) e.problems = d.problems;
  return e;
}
/** The refusal `err` as {name, line, what, key?}, the form in which the kit shows it. */
export function problemOf(err) {
  if (err && err.problem) {
    const p = { name: err.problem.name, line: err.problem.line, what: err.problem.what, key: err.problem.key };
    if (err.problem.values) p.values = err.problem.values;      // the numbers its line names (problems.problem)
    return p;
  }
  if (err && err.status === 0) return { name: 'The server does not answer', line: 'sbitool view may have been stopped', what: err.error };
  if (err && typeof err.error === 'string') return { name: 'The request', line: err.error, what: err.error };
  if (err && err.line) return { name: err.name || 'The step failed', line: err.line, what: err.what || err.line, key: err.key };
  const m = err && err.message ? err.message : String(err);
  return { name: 'The page', line: m, what: 'This is an error of the page, not a refusal: ' + m };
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
      if (j.state === 'failed') throw withProblems(refusal(null, j.error, id), j);
      if (j.state === 'cancelled') throw withProblems(refusal(null, 'cancelled', id), j);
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

// ------------------------------------------------------------------ over a project (block 93)
async function ok(method, path, body, status) {
  const res = await request(method, path, body);
  if (res.status !== (status || 200)) throw refused(res);
  return res.data;
}
function query(o) {
  return Object.keys(o).filter(function (k) { return o[k] !== undefined && o[k] !== null; })
    .map(function (k) { return k + '=' + encodeURIComponent(o[k]); }).join('&');
}
async function shown(method, path, body) {
  // sent without the epoch: this is where the page learns which project is open now
  const res = await request(method, path, body, true);
  if (res.status !== 200) throw refused(res);
  _epoch = res.data.epoch;
  server('up');
  return res.data;
}

/** GET /api/project: {epoch, project (project.describe without listing) or null}; the epoch is sent from now on. */
export function project() { return shown('GET', '/api/project'); }
export function openProject(path) { return shown('POST', '/api/project/open', { path: path }); }
/** args: {parent, name, from_file?}. */
export function createProject(args) { return shown('POST', '/api/project/create', args); }
export function closeProject() { return shown('POST', '/api/project/close', {}); }

/** Starts a job; its id. */
export async function start(engine, method, args) {
  return (await ok('POST', '/api/jobs', { engine: engine, method: method, args: args || {} }, 202)).job;
}

/** Follows job `id` to its end (see the header). opts.first: the first wait [ms], doubled up to POLL_MS. */
export async function follow(id, onUpdate, opts) {
  const o = opts || {};
  let wait = o.first || POLL_MS;
  activity(+1);
  try {
    for (;;) {
      if (o.stopped && o.stopped()) return null;
      let r = null;
      try { r = await request('GET', '/api/jobs/' + encodeURIComponent(id)); }
      catch (err) { if (err.status !== 0) throw err; }
      if (r && r.status === 404) return null;
      if (r && r.status !== 200) throw refused(r);
      if (r) {
        const j = r.data, ended = j.state !== 'queued' && j.state !== 'running';
        if (ended) { if (j.state === 'done') j.result = decode(j.result); return j; }
        if (onUpdate) { try { onUpdate(j); } catch (e) { /* the page's callback */ } }
      }
      await sleep(r ? wait : RETRY_MS);
      wait = Math.min(POLL_MS, 2 * wait);
    }
  } finally {
    activity(-1);
  }
}

/** Asks job `id` to stop: {job, state, cancelling, line} (block 93.8). */
export function cancel(id) {
  return request('DELETE', '/api/jobs/' + encodeURIComponent(id)).then(function (r) {
    if (r.status !== 200 && r.status !== 202) throw refused(r);
    return r.data;
  });
}

export function jobs() { return ok('GET', '/api/jobs').then(function (d) { return d.jobs; }); }

/** The array a record names by reference ({name, dtype, shape, digest}). */
export async function array(ref, of) {
  const r = await send('GET', '/api/array?' + query({ layout: of.layout, subject: of.subject, step: of.step, name: ref.name, digest: ref.digest }), undefined, {});
  if (r.status !== 200) {
    let d = null;
    try { d = await r.json(); } catch (err) { d = null; }
    if (r.status === 409 && d && d.error === 'another project') server('project');
    throw refused({ status: r.status, data: d });
  }
  return decodeBytes(ref.dtype, ref.shape, await r.arrayBuffer());
}

/** A folder's sub-folders (path null: the user's home), with `files` 'model' or 'project' those files' names. */
export function folders(path, files) { const q = query({ path: path, files: files }); return ok('GET', '/api/folders' + (q ? '?' + q : '')); }

export function newUpload() { return ok('POST', '/api/uploads', {}).then(function (d) { return d.upload; }); }
/** Sends one figure (a Blob or bytes of a PNG); drawnFrom: {"<layout>:<step>": the record's digest}. */
export async function putUpload(id, name, bytes, drawnFrom) {
  const headers = { 'Content-Type': 'image/png' };
  if (drawnFrom) headers[DRAWN_HEADER] = JSON.stringify(drawnFrom);
  const r = await send('PUT', '/api/uploads/' + encodeURIComponent(id) + '?' + query({ name: name }), bytes, headers);
  let d = null;
  try { d = await r.json(); } catch (err) { d = null; }
  if (r.status !== 200) throw refused({ status: r.status, data: d });
  return d;
}
