/* records.js -- a record's arrays in the page (specs/SPEC.md 96.5; the server's three forms: 93.6).
 *
 * typed(value)            an array of a decoded record (api.call has turned the base64 form into a typed array) as a
 *                         typed array with .shape, in C order: a typed array as it is; the inline form (nested lists,
 *                         at most 64 elements) as a Float64Array, null -> NaN (the server writes null for every value
 *                         that is not finite), true -> 1; null for a reference
 * isRef(value)            whether it is a reference, {"__array_ref__": true, name, dtype, shape, bytes, digest}
 * rows(a)                 the rows of a 2-d array, as views (no copy); cols(a) its columns, copied; list(a) a plain array
 * ArrayCache(api, limit)  get({layout, subject, step}, ref) -> a promise of the array, asked for once and kept by
 *                         (layout, subject, step, name, the record's digest); at most `limit` bytes, the least recently
 *                         used out first
 * readRecord({api, cache, engine, layout, subject, step, names})
 *                         the record with `arrays` = {name: typed array}: all that came with it, and those of `names`
 *                         that it names by reference; `waiting`: the references not asked for. null without a record.
 *                         names: null (none), a list, or 'all'. "The result changed" (409): the record is read again,
 *                         once.
 *
 * Pure ASCII, LF only.
 */

import { decodeBytes } from '../api.js';

export { decodeBytes };
export const CACHE_MAX_BYTES = 256 * 1024 * 1024;
export const CHANGED = 'The result changed';
/** Arrays no panel draws and that are never asked for: the held-out draws (96 MB in SPEC 93.6's example). */
export const NEVER = { 'diagnostics:heldout': ['draws'] };

export function isRef(v) { return v !== null && typeof v === 'object' && v.__array_ref__ === true; }

export function typed(v) {
  if (isRef(v)) return null;
  if (ArrayBuffer.isView(v)) return v;
  const shape = [];
  for (let a = v; Array.isArray(a); a = a[0]) shape.push(a.length);
  const out = Float64Array.from([v].flat(Infinity), function (x) { return x === null ? NaN : Number(x); });
  out.shape = shape;
  return out;
}

export function rows(a) {
  const n = a.shape[0], m = a.shape[1], out = [];
  for (let i = 0; i < n; i++) { const r = a.subarray(i * m, (i + 1) * m); r.shape = [m]; out.push(r); }
  return out;
}
export function cols(a) {
  const n = a.shape[0], m = a.shape[1], out = [];
  for (let j = 0; j < m; j++) { const c = new a.constructor(n); for (let i = 0; i < n; i++) c[i] = a[i * m + j]; c.shape = [n]; out.push(c); }
  return out;
}
export function list(a) { return Array.prototype.slice.call(a); }

export class ArrayCache {
  constructor(api, limit) {
    this._api = api; this._limit = limit === undefined ? CACHE_MAX_BYTES : limit;
    this._kept = new Map();       // key -> {array, bytes}, the least recently used first
    this._asked = new Map();      // key -> the promise on its way
    this.bytes = 0;
  }
  get(of, ref) {
    const self = this, key = JSON.stringify([of.layout, of.subject, of.step, ref.name, ref.digest]), k = this._kept.get(key);
    if (k) { this._kept.delete(key); this._kept.set(key, k); return Promise.resolve(k.array); }
    if (this._asked.has(key)) return this._asked.get(key);
    const p = this._api.array(ref, of).then(function (a) { self._asked.delete(key); self._keep(key, a); return a; },
      function (err) { self._asked.delete(key); throw err; });
    this._asked.set(key, p);
    return p;
  }
  _keep(key, a) {
    if (a.byteLength > this._limit) return;
    this._kept.set(key, { array: a, bytes: a.byteLength });
    this.bytes += a.byteLength;
    for (const old of this._kept.keys()) {
      if (this.bytes <= this._limit) break;
      this.bytes -= this._kept.get(old).bytes;
      this._kept.delete(old);
    }
  }
}

export async function readRecord(o) {
  const never = NEVER[o.layout + ':' + o.step] || [];
  for (let again = false; ; again = true) {
    const rec = await o.api.call(o.engine, 'read', { subject: o.subject, step: o.step });
    if (rec === null) return null;
    const got = rec.arrays || {}, arrays = {}, waiting = {}, asked = [];
    Object.keys(got).forEach(function (n) {
      if (!isRef(got[n])) { arrays[n] = typed(got[n]); return; }
      if (never.indexOf(n) < 0 && (o.names === 'all' || (o.names || []).indexOf(n) >= 0)) asked.push(n); else waiting[n] = got[n];
    });
    try {
      const of = { layout: o.layout, subject: o.subject, step: o.step };
      const found = await Promise.all(asked.map(function (n) { return o.cache.get(of, got[n]); }));
      asked.forEach(function (n, i) { arrays[n] = found[i]; });
    } catch (err) {
      if (!again && err && err.problem && err.problem.name === CHANGED) continue;
      throw err;
    }
    return Object.assign({}, rec, { arrays: arrays, waiting: waiting });
  }
}
