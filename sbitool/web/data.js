/* data.js -- the pages' data layer and the waiting mark (specs/SPEC.md block 51; D-223 V7, T6).
 *
 * const data = new DataLayer(onChange, {waitForJob, onPending});
 * data.get(key, fetch)    -> {state: "ready" | "computing" | "error", value, error} at once; when `key` is
 *                            new, starts fetch() (a function returning a promise); when that settles,
 *                            onChange(key) is called (the page re-renders and calls get again).
 * data.previous(key)      -> the last ready value of the key's family (undefined if none), so that a panel
 *                            keeps its drawing, dimmed, while it waits. A key's FAMILY is the key up to its
 *                            first "?" (the whole key when it has none): "stats?t0=0&t1=30" and
 *                            "stats?t0=5&t1=30" are one family.
 * data.invalidate(prefix) -> forgets every key starting with `prefix` (the next get fetches again); a key
 *                            whose request is in flight is marked stale: its answer is dropped when it
 *                            comes, and the next get after that fetches again. Returns the number of keys.
 * data.pending()          -> the number of requests in flight.
 * Never two requests for one key. A fetch refused as busy (a rejection with busy: true, as api.js gives)
 * is retried when the job it names ends (options.waitForJob(id), a promise); the key stays "computing".
 * An error stays until the key is invalidated.
 *
 * waiting(ctx, w, h, colors, t, calm): the waiting mark over a panel's canvas: the previous drawing dimmed,
 * the logo's spiral and the single word "Computing" (V7). spinner(ctx, cx, cy, R, t, color, calm): the
 * spiral alone (docs/tool/prototype/frames/shared/logo_spinner.js).
 *
 * Pure ASCII, LF only.
 */

export const WORD = 'Computing';

/** The family of a key: the key up to its first "?". */
export function family(key) {
  const i = key.indexOf('?');
  return i < 0 ? key : key.slice(0, i);
}

export class DataLayer {
  constructor(onChange, options) {
    const o = options || {};
    this._onChange = typeof onChange === 'function' ? onChange : function () {};
    this._waitForJob = o.waitForJob || null;
    this._onPending = o.onPending || null;
    this._entries = new Map();    // key -> {state, value, error, fetch, inflight, stale}
    this._last = new Map();       // family -> last ready value
    this._pending = 0;
    this.requests = 0;            // fetches started (for the checks)
  }

  get(key, fetch) {
    if (typeof key !== 'string') throw new TypeError('a data key is a string');
    let e = this._entries.get(key);
    if (!e) {
      if (typeof fetch !== 'function') throw new TypeError('data.get(' + key + '): fetch must be a function');
      e = { state: 'computing', value: undefined, error: null, fetch: fetch, inflight: false, stale: false };
      this._entries.set(key, e);
      this._start(key, e);
    } else if (typeof fetch === 'function') e.fetch = fetch;
    return { state: e.state, value: e.value, error: e.error };
  }

  previous(key) {
    const f = family(key);
    return this._last.has(f) ? this._last.get(f) : undefined;
  }

  invalidate(prefix) {
    let n = 0;
    const self = this;
    Array.from(this._entries.keys()).forEach(function (k) {
      if (k.indexOf(prefix) !== 0) return;
      const e = self._entries.get(k);
      if (e.inflight) e.stale = true; else self._entries.delete(k);
      n++;
    });
    return n;
  }

  pending() { return this._pending; }

  _count(d) {
    this._pending += d;
    if (this._onPending) { try { this._onPending(this._pending); } catch (err) { /* the shell's own */ } }
  }

  _start(key, e) {
    const self = this;
    e.inflight = true;
    this._count(+1);
    const finish = function (state, value, error) {
      e.inflight = false;
      self._count(-1);
      if (e.stale) {
        if (self._entries.get(key) === e) self._entries.delete(key);
      } else {
        e.state = state; e.value = value; e.error = error;
        if (state === 'ready') self._last.set(family(key), value);
      }
      try { self._onChange(key); } catch (err) { /* the page's re-render reports its own errors */ }
    };
    const attempt = function () {
      let p;
      self.requests++;
      try { p = Promise.resolve(e.fetch()); } catch (err) { p = Promise.reject(err); }
      p.then(function (v) { finish('ready', v, null); }, function (err) {
        if (err && err.busy && self._waitForJob && !e.stale) {
          Promise.resolve(self._waitForJob(err.job)).then(attempt, function (err2) { finish('error', undefined, message(err2)); });
          return;
        }
        finish('error', undefined, message(err));
      });
    };
    attempt();
  }
}

function message(err) {
  if (err == null) return 'unknown error';
  if (typeof err === 'string') return err;
  if (typeof err.error === 'string') return err.error;
  if (err.message) return err.message;
  return String(err);
}

// ------------------------------------------------------------------ the waiting mark (D-207, V7)
/** The logo's points on the spiral (logo_spinner.js, unchanged). */
export function spinnerPoints(R, t, calm) {
  const N = 28, out = [], turn = calm ? 0 : t * 1.6;
  for (let i = 0; i < N; i++) {
    const u = i / (N - 1), ang = turn + u * Math.PI * 3.2, breathe = calm ? 1 : 0.92 + 0.08 * Math.sin(t * 2.2 + u * 6.283);
    const r = R * (0.18 + 0.82 * u) * breathe;
    out.push({ x: r * Math.cos(ang), y: r * Math.sin(ang), s: 1.1 + 2.1 * u, a: 0.25 + 0.75 * u });
  }
  return out;
}

/** The spiral, centred at (cx, cy) with radius R; t in seconds; calm (paused or reduced motion): still. */
export function spinner(ctx, cx, cy, R, t, color, calm) {
  const P = spinnerPoints(R, t, calm);
  ctx.save();
  ctx.fillStyle = color;
  for (let i = 0; i < P.length; i++) {
    ctx.globalAlpha = P[i].a;
    ctx.beginPath();
    ctx.arc(cx + P[i].x, cy + P[i].y, P[i].s, 0, 6.283185307);
    ctx.fill();
  }
  ctx.restore();
}

/** The waiting mark over a panel's canvas of CSS size w x h, drawn over what is there: the previous
 *  drawing dimmed (T6), the spiral, the word "Computing". colors: a palette of shared/palettes.json. */
export function waiting(ctx, w, h, colors, t, calm) {
  ctx.save();
  ctx.globalAlpha = 0.62;
  ctx.fillStyle = colors.surface;
  ctx.fillRect(0, 0, w, h);
  ctx.restore();
  const R = Math.min(26, Math.max(12, Math.min(w, h) / 8));
  spinner(ctx, w / 2, h / 2 - 12, R, t, colors.accent, calm);
  ctx.save();
  ctx.fillStyle = colors.ink;
  ctx.font = '12px Lato, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(WORD, w / 2, h / 2 + R + 2);
  ctx.restore();
}
