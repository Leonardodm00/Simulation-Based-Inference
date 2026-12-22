/* kit_host.js -- the host that joins a page built from a frame to the server (specs/SPEC.md 96.3 and 96.4; the kit's
 * side is README (13) of docs/tool/prototype/frames/shared/kit, H1 to H9; the server's is SPEC 93.4 to 93.9).
 *
 * createKitHost({api, layout, adapt, store, names, pick, notice}) -> a promise of the host, the page's KIT_HOST
 *   api      api.js (the tests: a stand-in)
 *   layout   the layout's id ("processing")
 *   adapt    the page's kitAdapt (pages/src/<layout>/adapt.js), whose form is:
 *              engine, layout            the engine's and the layout's names
 *              subject({subj, step, project}) -> {subject, node}
 *                                        what the engine is asked for about the page's subject `subj` (step: null when
 *                                        no step is meant); subject null for a layout of the model
 *              extra: [[engine, method, args or args({subj, subject, node, project})]]
 *                                        what `data` needs besides the project; null in its place when it is refused
 *              data(project, extra, {subj, recordings, model, data}) -> KIT_DATA, laid over `data`, the object the page
 *                                        has ({} at first): asked again for another recording, and after a run where
 *                                        something of `extra` was refused during it. A layout reads kit.data.<x> where it
 *                                        draws: what it took out of it once stays the old one
 *              arrays: {step: [names] or (visible panels) -> [names]}
 *                                        the arrays asked for when the server sends them by reference; the small ones
 *                                        come with the record whatever is written here
 *              result(step, record, arrays, results, {subj, data, project}) -> what the frame's compute returns
 *   store    kept between the pages of one tab (newStore()): the recording, the time windows, the view of each layout, the
 *            arrays, the last job written, the settings on their way to the server
 *   names    {layout id: its name}; pick(options) -> a folder or null (folders.js); notice(text or null)
 *
 * createStillHost({..., subject, steps, digests}) -> a host without runs, for a picture off the page (96.6)
 *
 * What the host holds to
 *   - `state` answers from memory. A step's answer is null from the start of its run until the files were asked again.
 *   - A parameter is changed in the file first, then the states are asked again. One request at a time; the last value of a
 *     key wins, sent SEND_AFTER_MS after the last change.
 *   - The data object is one for the page's life: the host fills it in place (another recording, a finished run).
 *   - A step's parameters are sent as the file holds them where the page still shows the file's value: a span's end that
 *     was left alone goes as null, not as the duration it is shown as.
 *   - The kit cannot adopt a run found under way (another page's, or this page's before a reload): it is followed here,
 *     Run is refused with a Problem that names it, and its result is read when it ends.
 *
 * Pure ASCII, LF only.
 */

import { ArrayCache, readRecord } from './records.js';

export const SEND_AFTER_MS = 250;
export const PREPARE_FIRST_MS = 40;     // the first look at the hashing job: it is over at once when memoised
export const RUNNING = 'A run is in progress';
/** What an open end is bounded by, by the row's context (toolconfig.CONTEXTS). */
export const OPEN_END = { T_rec: 'up to the recording\u2019s end', draws: 'up to the number of draws' };
export const KNOWN_AFTER = { T_rec: ' (known after Detection)', draws: ' (known once the draws are made)' };
export const NO_ROW = 'Shown as the configuration file holds it: no layout has a control for it yet';

const SETTING = { layer: 'layer', explain: 'explanations', motion: 'motion', pal: 'palette' };
const NOBODY = '_';                     // the kit's subject of a layout without a chooser

export function newStore(api) {
  return { subj: null, time: {}, view: {}, cache: new ArrayCache(api), lastJob: null, saving: Promise.resolve() };
}

/** A progress record (block 71) as the kit takes it: the position in the run, below 1, and the note. */
export function progressOf(p) {
  if (!p) return { frac: 0, note: '' };
  const n = p.n_stages || 1, s = p.stage_index || 0, known = p.total > 0;
  const frac = known ? (s - 1 + p.done / p.total) / n : Math.max(0, s - 1) / n;
  let note = p.stage || '';
  if (note && known) note += ': ' + p.done + ' of ' + p.total;
  if (note && p.remaining_s !== null && p.remaining_s !== undefined) note += ', about ' + Math.ceil(p.remaining_s) + ' s left in this stage';
  return { frac: Math.min(0.999, Math.max(0, frac)), note: note };
}

/** The engine's problem {severity, name, line, what, key} as the kit's; ids: {configuration key: the row's id}. */
export function kitProblem(p, ids) {
  const q = { id: p.name + ':' + (p.key || ''), severity: p.severity === 'refuse' ? 'refuse' : 'advice', name: p.name, line: p.line, what: p.what, why: '', fixes: [] };
  if (p.key && ids[p.key]) q.cause = ids[p.key];
  return q;
}

/** The k-th recording has the k-th identity colour of every palette, repeating after the last. */
export function recordingColours(K, subjects) {
  Object.keys(K.palettes).forEach(function (name) {
    const roles = K.palettes[name].roles, six = Object.keys(roles.recording).sort().map(function (k) { return roles.recording[k]; }), out = {};
    subjects.forEach(function (s, k) { out[s] = six[k % six.length]; });
    roles.recording = out;
  });
}

/** The open project in the form of the frames' illustrative_project.json (kit.project). model: diagnostics.model or null. */
export function kitProject(project, recordings, model) {
  const at = project.folder.lastIndexOf('/'), mp = project.model.path;
  const card = { title: '', rows: [], fields: 0, todo: [], file: '', sha256: '', check: '', software: '', configuration: project.folder + '/config/sbitool.json', arm: '', networks: [], checks: [], described: model };
  if (model) Object.assign(card, { file: model.bundle.name, sha256: model.bundle.sha256, check: model.check.length ? model.check[0] : 'passed', checks: model.check });
  return {
    project: { name: project.name, parent: project.folder.slice(0, at) || '/' }, recent: [],
    batches: project.sources.recordings.map(function (s) {
      const own = recordings.filter(function (r) { return r.label === s.label; });
      return { label: s.label, path: s.path, format: s.adapter, n_recordings: own.length, recordings: own.map(function (r) { return { id: r.subject, file: r.name, kind: r.adapter }; }) };
    }),
    more_batches: [], banks: project.sources.simulations.map(function (s) { return { label: s.label, path: s.path }; }),
    model: { name: mp ? mp.slice(mp.lastIndexOf('/') + 1).replace(/\.sbibundle$/, '') : '', file: mp || '', card: card },
    export_set: '', filesystem: {}, candidate_sources: []
  };
}

/** The panels on the page, from what the kit tells of its view (README (13), the key `view`) and the layout's presets. */
export function visiblePanels(L, view, layer) {
  const v = view || {}, li = ['guided', 'standard', 'expert', 'author'].indexOf(layer);
  let slots = v.arr ? v.slots : null;
  if (!slots) { const p = L.presets.filter(function (q) { return (q.min || 0) <= Math.max(0, li); })[0]; slots = p ? p.slots : {}; }
  return Object.keys(slots || {}).map(function (k) { return slots[k]; });
}

function same(a, b) { return a === b || JSON.stringify(a) === JSON.stringify(b); }
function sameSet(a, b) { return Array.isArray(a) && Array.isArray(b) ? same(a.slice().sort(), b.slice().sort()) : same(a, b); }
function reducedMotion() { return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches; }

class Host {
  constructor(o) {
    this.api = o.api; this.layoutId = o.layout; this.adapt = o.adapt; this.store = o.store; this.names = o.names || {};
    this._pick = o.pick || function () { return Promise.resolve(null); };
    this._notice = o.notice || function () {};
    this.still = !!o.still;
    this.errors = [];
    this.gone = false;            // the page was left
    this.data = {}; this.project = null; this.cancelLine = '';
    this.L = null; this.kit = null;
    this.values = {}; this.stored = {}; this.rows = []; this.free = {}; this.ids = {}; this.keys = {};
    this.states = {};             // {kit subject: {step: {state, reasons} or null}}
    this.found = {};              // {kit subject: [the engine's problems]}
    this.results = {}; this.records = {}; this.advice = [];
    this.runs = {};               // {kit subject + step: the token of its latest run}; a run keeps its subject when the page shows another
    this.other = null;            // {job, title}: a run this page did not start
    this._queue = new Map(); this._timer = 0; this._sending = null; this._refused = [];
    this._asked = {}; this._opened = 0; this._mine = new Set();
    this._off = this.still ? null : this.api.onServer((what) => { if (what === 'up' && this.L) this._refresh().catch(function () {}); this._draw(); });
    // the kit calls these without their object
    ['initial', 'setParam', 'reset', 'state', 'openEnd', 'writeJob', 'loadResults', 'changed', 'colors', 'layout'].forEach((m) => { this[m] = this[m].bind(this); });
    if (this.still) ['setParam', 'reset', 'writeJob', 'loadResults', 'changed'].forEach((m) => { this[m] = undefined; });
  }

  _error(what) { this.errors.push(what); console.error('[sbitool] ' + this.layoutId + ': ' + what); }
  _draw() { if (this.kit && !this.gone) this.kit.patch({}); }
  _patch(o) { if (this.kit && !this.gone) this.kit.patch(o); }

  // ---------------------------------------------------------------- opening
  async open(subj) {
    const api = this.api;
    await this.store.saving;                    // what the last page changed is in the project's files first
    const p = await api.project();
    if (!p.project) throw { name: 'No project', line: 'no project is open', what: 'Create a project or open one first.' };
    this.described = p.project;
    this.settings = p.project.settings; this.route = p.project.route;
    const got = await Promise.all([api.call('project', 'recordings', {}), api.call(this.adapt.engine, 'steps', {}),
      p.project.model.found ? api.call('diagnostics', 'model', {}).catch(function () { return null; }) : null]);
    this.recordings = got[0]; this.steps = got[1]; this.model = got[2];
    this.project = kitProject(p.project, this.recordings, this.model);
    const subjects = this.recordings.map(function (r) { return r.subject; });
    if (!this.steps.some(function (s) { return s.subject === 'recording'; })) subj = null;      // a layout of the model: no chooser
    else if (subj === undefined) subj = subjects.indexOf(this.store.subj) >= 0 ? this.store.subj : subjects[0];
    if (subj === undefined) throw { name: 'No recording', line: 'this project lists no recording', what: 'Add a source of recordings on the front page.' };
    this.subj = subj;
    if (this.still) { await this._readConfig(); await this._readData(); return; }
    await this._openSubject();
  }

  // what a subject needs before the page can say anything of it
  async _openSubject() {
    await this._readConfig();
    await this._prepare();
    await Promise.all([this._refresh(), this._readData(), this._watch()]);
  }

  _ask(step, subj) { return this.adapt.subject({ subj: subj === undefined ? this.subj : subj, step: step || null, project: this.described }); }
  _subjects(subj) {                              // the engine's subjects of the page's subject: [{subject, steps}]
    const out = [];
    this.steps.forEach((s) => {
      const a = this._ask(s.id, subj), had = out.filter(function (q) { return q.subject === a.subject; })[0];
      if (had) had.steps.push(s.id); else out.push({ subject: a.subject, steps: [s.id] });
    });
    return out;
  }

  // The first hash of a recording may take minutes: a job, not a request (93.4, `prepare`). A recording that cannot be
  // read is said by the states.
  async _prepare() {
    try {
      const id = await this.api.start('project', 'prepare', { subject: this.subj });
      await this.api.follow(id, null, { first: PREPARE_FIRST_MS, stopped: () => this.gone });
    } catch (err) { if (!err.problem) throw err; }
  }

  async _readConfig() {
    const section = this._section(), a = this._ask(null), of = { section: section, subject: a.subject, node: a.node || null };
    const got = await Promise.all([this.api.call('config', 'params', of), this.api.call('config', 'values', of),
      this.api.call('config', 'stored', {}), this.api.call('config', 'params', { section: section })]);
    this.rows = got[0]; this.values = got[1]; this.stored = got[2];
    this.free = {};                              // the rows without the recording: their default is the file's own form
    got[3].forEach((r) => { this.free[r.key] = r; });
    this.ids = {}; this.keys = {}; this.row = {};
    this.rows.forEach((r) => { this.ids[r.key] = r.id; this.keys[r.id] = r.key; this.row[r.key] = r; });
    if (this.L) this._applyRows(this.L);
  }
  _section() { return this.adapt.section || (this.layoutId === 'posteriors' ? 'inference' : this.layoutId); }

  async _readData() {
    const a = this._ask(null), ctx = { subj: this.subj, subject: a.subject, node: a.node || null, project: this.described };
    let short = false;
    const extra = await Promise.all((this.adapt.extra || []).map((e) => this.api.call(e[0], e[1], typeof e[2] === 'function' ? e[2](ctx) : e[2] || {})
      .catch((err) => { if (err.busy) short = true; else if (!err.problem) throw err; return null; })));
    this._dataShort = short;                     // refused while a run is active: asked again when it has ended
    Object.assign(this.data, this.adapt.data(this.described, extra, { subj: this.subj, recordings: this.recordings, model: this.model, data: this.data }));
  }

  // ---------------------------------------------------------------- H1
  initial() {
    const o = { params: this._shownAll(), layer: this.settings.layer, explain: this.settings.explanations, pal: this.settings.palette };
    if (this.subj !== null) o.subj = this.subj;
    if (this.settings.motion === false || !reducedMotion()) o.motion = this.settings.motion;     // else the browser's wish, which the kit asks itself
    if (this.still) { o.results = this._bySubject(this.results[this._key()] || {}); o.ran = this._bySubject(this._ranAll()); return o; }
    o.route = this.route; o.time = Object.assign({}, this.store.time);
    if (this.store.view[this.layoutId]) o.view = this.store.view[this.layoutId];
    return o;
  }
  _key(subj) { const s = subj === undefined ? this.subj : subj; return s === null ? NOBODY : s; }
  _bySubject(v, subj) { const o = {}; o[this._key(subj)] = v; return o; }

  // ---------------------------------------------------------------- the parameters
  // the kit's value of the file's value v: null is the row's none_at, else its default (the data's end, when known)
  _shown(key, v) {
    if (v !== null) return v;
    const r = this.row[key];
    return r.none_at !== null && r.none_at !== undefined ? r.none_at : r.default;
  }
  _shownAll() { const o = {}; this.rows.forEach((r) => { o[r.id] = this._shown(r.key, this.values[r.key]); }); return o; }
  _held(key) { return key in this.stored ? this.stored[key] : this.free[key].default; }
  /** {key: value} of the whole section for a run: the file's own value where the page still shows it. */
  _params(kitParams) {
    const out = {};
    this.rows.forEach((r) => {
      const v = kitParams[r.id], kept = v === undefined || sameSet(v, this._shown(r.key, this.values[r.key]));
      out[r.key] = kept ? this._held(r.key) : v;
    });
    return out;
  }
  _kitParams(params) { const o = {}; Object.keys(params).forEach((k) => { if (this.ids[k]) o[this.ids[k]] = this._shown(k, params[k]); }); return o; }

  setParam(id, v) {
    return new Promise((ok, no) => {
      const key = this.keys[id];
      if (!key) { no({ name: 'Configuration', line: id + ' is not a key of the configuration', id: id }); return; }
      this._put(key, { kind: 'set', v: v, ok: ok, no: no });
    });
  }
  async reset(ids) {
    // A default may be refused beside another stored value that is to be reset too (the bursts' two intervals): what is
    // refused is tried again as long as another key went through.
    let left = ids.filter((id) => this.keys[id]), why = null;
    for (;;) {
      const refused = [];
      for (const id of left) {
        try { await new Promise((ok, no) => { this._put(this.keys[id], { kind: 'reset', ok: ok, no: no }); this._flush(); }); }
        catch (err) { if (err.superseded) continue; refused.push(id); why = err; }
      }
      if (!refused.length) return;
      if (refused.length === left.length) {
        setTimeout(() => this._patch({ params: this._shownAll() }), 0);      // the kit puts every row back: those that were reset, not
        throw why;
      }
      left = refused;
    }
  }
  _put(key, item) {
    const old = this._queue.get(key);
    // refused, not accepted: the kit takes the last ACCEPTED value as the one to go back to, and this one never was
    if (old) { this._queue.delete(key); old.no({ superseded: true, line: '' }); }
    this._queue.set(key, item);
    clearTimeout(this._timer);
    this._timer = setTimeout(() => this._flush(), SEND_AFTER_MS);
  }
  /** Sends what waits, now; a promise of the refusals met on the way. */
  _flush() {
    clearTimeout(this._timer);
    if (!this._sending) { this._refused = []; this._sending = this._drain().then(() => {
      const met = this._refused;
      this._sending = null;
      return this._queue.size ? this._flush().then(function (more) { return met.concat(more); }) : met;      // put in while the last answer was told
    }); }
    return this._sending;
  }
  async _drain() {
    let any = false;
    while (this._queue.size) {
      const key = this._queue.keys().next().value, it = this._queue.get(key), a = this._ask(null);
      this._queue.delete(key);
      const args = { key: key, subject: a.subject, node: a.node || null };
      if (it.kind === 'set') args.value = it.v;
      try {
        const before = this._shownAll(), now = await this.api.call('config', it.kind === 'set' ? 'set_value' : 'reset', args);
        any = true;
        this.values = now;
        if (it.kind === 'reset') delete this.stored[key];
        else this.stored[key] = this.row[key].none_at !== null && it.v === this.row[key].none_at ? null : it.v;
        const also = this._shownAll(), moved = {};
        Object.keys(also).forEach((id) => { if (id !== this.ids[key] && !same(also[id], before[id])) moved[id] = also[id]; });
        if (Object.keys(moved).length) this._patch({ params: moved });
        it.ok();
      } catch (err) {
        const p = Object.assign({}, this.api.problemOf(err), { id: this.ids[key] });
        this._refused.push(p);
        it.no(p);
      }
    }
    if (any && !this.gone) this._refresh().catch(function () { /* told by _refresh, or by the server's state */ });
  }

  openEnd(row) {
    const c = this.row[row.key] && this.row[row.key].context;
    if (!OPEN_END[c]) return '';
    const known = this.rows.some(function (r) { return r.context === c && r.range && r.range[1] !== null; });
    return OPEN_END[c] + (known ? '' : KNOWN_AFTER[c]);
  }

  // ---------------------------------------------------------------- the layout
  layout(L, kit) {
    this.L = L; this.kit = kit;
    const mine = L.steps.map(function (s) { return s.id; }), theirs = this.steps.map(function (s) { return s.id; });
    mine.filter(function (s) { return theirs.indexOf(s) < 0; }).forEach((s) => this._error('the engine has no step "' + s + '"'));
    theirs.filter(function (s) { return mine.indexOf(s) < 0; }).forEach((s) => this._error('the layout has no step "' + s + '"'));
    this._applyRows(L);
    L.steps.forEach((s) => { delete s.compute; s.run = (ctx) => this._run(s.id, ctx); });
    const own = L.problems;
    L.problems = (S) => this._problems(own, S);
    delete L.job;                                // the job's text is the server's, written at Run
    if (!this.still) Promise.resolve().then(() => this._loadAll());
    return L;
  }
  // The frame gives the names, the labels and the explanations; the server the kind, the range, the step, the default,
  // the options' values, the scale, the unit. A key of one side only is an error, never silent.
  _applyRows(L) {
    const had = {};
    L.params.forEach((q) => {
      had[q.key] = true;
      const r = this.row[q.key];
      if (!r) { if (!q.fixed) { this._error('the configuration has no key "' + q.key + '"'); q.fixed = 'The configuration has no such key'; } return; }
      if (q.id !== r.id) this._error('the key "' + q.key + '" is "' + q.id + '" in the layout and "' + r.id + '" in the configuration');
      this._applyRow(q, r);
    });
    this.rows.forEach((r) => {
      if (had[r.key]) return;
      if (r.id !== r.key) { this._error('the layout has no parameter "' + r.id + '" (' + r.key + ')'); }
      const q = { id: r.id, name: r.key, key: r.key };
      this._applyRow(q, r);
      q.fixed = r.fixed || NO_ROW;               // listed on the Configuration page by its key, read only
      L.params.push(q);
    });
  }
  _applyRow(q, r) {
    const labels = q.options || [];
    if (r.options) {
      const mine = labels.map(function (o) { return o.v; }), theirs = r.options.map(function (o) { return o.v; });
      if (labels.length && !sameSet(mine, theirs)) this._error('the options of "' + q.key + '" differ: ' + mine + ' in the layout, ' + theirs + ' in the configuration');
      q.options = r.options.map(function (o) { return labels.filter(function (l) { return l.v === o.v; })[0] || { v: o.v, label: String(o.v) }; });
    } else delete q.options;
    ['kind', 'range', 'step', 'stepOnly', 'default', 'unit'].forEach(function (k) { q[k] = r[k]; });
    ['display', 'fixed', 'none_at'].forEach(function (k) { if (r[k] !== null && r[k] !== undefined) q[k] = r[k]; else delete q[k]; });
  }

  // ---------------------------------------------------------------- states and problems
  // H3: from memory
  state(step, subject) { const s = this.states[this._key(subject)]; return s ? s[step] || null : null; }

  /** Asks the files again: the states of every step that is not running, and the problems. */
  async _refresh(subj) {
    const key = this._key(subj), mine = this._asked[key] = (this._asked[key] || 0) + 1, now = {}, found = [];
    let short = false;
    await Promise.all(this._subjects(subj).map(async (g) => {
      const got = await Promise.all([
        this.api.call(this.adapt.engine, 'states', { subject: g.subject }).catch((err) => { if (err.status === 0 || !err.problem) throw err; found.push(Object.assign({ severity: 'refuse' }, err.problem)); return {}; }),
        this.api.call(this.adapt.engine, 'problems', { subject: g.subject }).catch((err) => { if (!err.busy) throw err; short = true; return []; })]);
      g.steps.forEach(function (s) { now[s] = got[0][s] || null; });
      got[1].forEach(function (p) { found.push(p); });
    })).catch((err) => { if (mine === this._asked[key] && err.status !== 0) this._notice(this.api.problemOf(err).line); throw err; });
    if (this.gone || mine !== this._asked[key]) return;  // a later question is on its way
    const was = this.states[key] || {};
    this.steps.forEach((s) => { if (this.runs[key + ' ' + s.id]) now[s.id] = s.id in was ? was[s.id] : null; });
    this.states[key] = now;
    if (!short) this.found[key] = found;                 // Processing's are refused while it runs: the last ones stand
    this._draw();
  }

  _problems(own, S) {
    const out = [], seen = {}, key = this._key();
    if (this.still) return out;
    if (this.other) out.push({ id: 'run', severity: 'refuse', name: RUNNING, line: this.other.title, what: 'Wait until it ends, or cancel it where it was started.', why: '', fixes: [] });
    if (this.api.serverState() === 'down') out.push(kitProblem(Object.assign({ severity: 'refuse' }, this.api.problemOf({ status: 0, error: 'The page asks again every two seconds.' })), {}));
    (this.found[key] || []).concat(this.advice).forEach((p) => { const q = kitProblem(p, this.rowIds()); if (!seen[q.id]) { seen[q.id] = q; out.push(q); } });
    if (own) {                                           // the layout's own may add ways to fix, never a problem
      let mine = [];
      try { mine = own(S) || []; } catch (err) { if (!this._ownFailed) { this._ownFailed = true; this._error('its own problems: ' + (err && err.message)); } }
      mine.forEach(function (q) { if (seen[q.id]) { seen[q.id].fixes = q.fixes || []; seen[q.id].why = q.why || ''; } });
    }
    return out;
  }
  rowIds() { const o = {}; if (this.L) this.L.params.forEach((q) => { o[q.key] = q.id; }); return o; }

  // ---------------------------------------------------------------- results
  _names(step) {
    const a = (this.adapt.arrays || {})[step];
    if (this.still) return 'all';
    return typeof a === 'function' ? a(visiblePanels(this.L, this.store.view[this.layoutId], this.settings.layer)) : a || null;
  }
  /** Reads one step's record; its value in the page's form, kept with the record. null without a record. */
  async _load(step, subj) {
    const key = this._key(subj), a = this._ask(step, subj);
    const rec = await readRecord({ api: this.api, cache: this.store.cache, engine: this.adapt.engine, layout: this.layoutId, subject: a.subject, step: step, names: this._names(step) });
    if (rec === null) return null;
    const R = this.results[key] = this.results[key] || {}, W = this.records[key] = this.records[key] || {};
    const value = this.adapt.result(step, rec, rec.arrays, R, { subj: subj === undefined ? this.subj : subj, data: this.data, project: this.described });
    R[step] = value; W[step] = { digest: rec.digest, params: rec.params, route: rec.route, waiting: rec.waiting };
    return value;
  }
  _ran(step, subj) { const w = this.records[this._key(subj)][step]; return { params: this._kitParams(w.params), route: w.route }; }
  _ranAll() { const o = {}; Object.keys(this.records[this._key()] || {}).forEach((s) => { o[s] = this._ran(s); }); return o; }
  _put1(step, value, subj) {
    const r = {}, w = {};
    r[step] = value;
    if (value !== null) w[step] = this._ran(step, subj);
    this._patch({ results: this._bySubject(r, subj), ran: this._bySubject(w, subj) });
  }
  /** Puts every saved result into the page, in the steps' order: a later one may need an earlier one's. */
  async _loadAll(only, of) {
    const subj = of === undefined ? this.subj : of, st = this.states[this._key(subj)] || {};
    for (const s of this.steps) {
      if (this.gone || (of === undefined && subj !== this.subj)) return;
      if (!st[s.id] || st[s.id].state === 'not_run' || (only && only.indexOf(s.id) < 0)) continue;
      try { const v = await this._load(s.id, subj); if (v !== null) this._put1(s.id, v, subj); }
      catch (err) { const f = {}; f[s.id] = this.api.problemOf(err); this._patch({ fail: f }); }
    }
  }
  /** After a change of the panels on the page: the arrays that a panel now needs and that were not asked for. */
  _more() {
    const W = this.records[this._key()] || {};
    const need = Object.keys(W).filter((s) => (this._names(s) || []).some(function (n) { return n in W[s].waiting; }));
    if (!need.length) return;
    need.forEach((s) => this._put1(s, null));            // "Computing" until they are here
    this._loadAll(need);
  }

  // ---------------------------------------------------------------- a run
  _title(about, engine, method, steps) {
    const layout = about.layout || engine, known = (steps || this.steps).filter(function (s) { return s.id === about.step; })[0];
    return (this.names[layout] || layout) + ', ' + (known ? known.name : about.step || method);
  }
  async _run(step, ctx) {
    const subj = ctx.subject, key = this._key(subj), mark = key + ' ' + step, me = this.runs[mark] = {}, api = this.api;
    let id = null, asked = false;
    const stop = () => {
      if (id === null) return;
      api.cancel(id).then((a) => { if (this.runs[mark] === me) { this.cancelLine = a.line || ''; this._draw(); } },
        (err) => { this.cancelLine = api.problemOf(err).line; this._draw(); });
    };
    ctx.onCancel(function () { asked = true; stop(); });
    const free = () => { if (this.runs[mark] === me) delete this.runs[mark]; };
    (this.states[key] = this.states[key] || {})[step] = null;
    let j;
    try {
      const refused = await this._flush();
      if (refused.length) throw refused[0];              // the run would start with a value the file did not take
      if (asked) { free(); await this._refresh(subj); return null; }
      id = await api.start(this.adapt.engine, 'run', { subject: this._ask(step, subj).subject, step: step, params: this._params(ctx.params) });
      this._mine.add(id);
      if (asked) stop();
      j = await api.follow(id, function (q) {
        const p = progressOf(q.progress);
        ctx.progress(p.frac, q.state === 'queued' ? 'It starts when the run before it has ended' : p.note);
      }, { stopped: () => this.gone });
    } catch (err) {
      free();
      if (err.busy) this._watch().catch(function () {});
      await this._refresh(subj).catch(function () {});
      throw err.name && err.line ? err : api.problemOf(err);
    }
    if (this.gone) return null;
    free();
    if (asked) {                                         // the kit has let the step go: the files say what came of it
      this.cancelLine = '';
      await this._ended(subj);
      if (j && j.state === 'done') await this._loadAll([step], subj);
      this._patch({ jobEnded: true });
      return null;
    }
    if (j && j.state === 'done') {
      const value = await this._load(step, subj);
      await this._ended(subj).catch(function () { /* the server went away: the kit's own rule holds until it is back */ });
      if (value === null) throw { name: 'The result changed', line: this._title({ layout: this.layoutId, step: step }), what: 'Its record was replaced or removed after the run.' };
      return value;
    }
    await this._ended(subj);
    throw j ? api.problemOf(j) : { name: 'The run was lost', line: 'the server no longer knows this run', what: 'sbitool view was started again meanwhile; nothing of this step is recorded.' };
  }
  // after a run: what depends on the records (a span's end, the page's data where it was refused during the run)
  async _ended(subj) {
    if (this.rows.some(function (r) { return r.context; })) await this._readConfig();
    if (this._dataShort) await this._readData();
    await this._refresh(subj);
  }

  // A run this page did not start: named, followed to its end, its result read.
  async _watch() {
    if (this.other) return;
    const active = (await this.api.jobs()).filter((j) => { return j.lane === 'run' && !this._mine.has(j.job) && (j.state === 'queued' || j.state === 'running'); })[0];
    if (!active) return;
    const about = active.about || {};
    let steps = this.steps;
    if (about.step && about.layout !== this.layoutId) steps = await this.api.call(about.layout, 'steps', {}).catch(function () { return []; });
    const title = this._title(about, active.engine, active.method, steps);
    this.other = { job: active.job, title: title };
    this._notice(RUNNING + ': ' + title);
    this._draw();
    this.api.follow(active.job, (j) => { const p = progressOf(j.progress); if (this.other) this._notice(RUNNING + ': ' + title + (p.note ? ' \u00b7 ' + p.note : '')); }, { stopped: () => this.gone })
      .catch(function () {}).then(async () => {
        if (this.gone) return;
        this.other = null;
        this._notice(null);
        await this._ended();
        if (this.L) await this._loadAll();
      }).catch((err) => this._error('after another run: ' + this.api.problemOf(err).line));
  }

  // ---------------------------------------------------------------- the cluster (H5)
  async writeJob(steps) {
    const refused = await this._flush();
    if (refused.length) throw refused[0];
    const subjects = steps.map((s) => this._ask(s).subject).filter(function (s, i, all) { return s !== null && all.indexOf(s) === i; });
    let r;
    try { r = await this.api.call('jobs', 'write', { layout: this.layoutId, subjects: subjects.length ? subjects : null, steps: steps, params: this._params(this.kit.state().params) }); }
    catch (err) { throw this.api.problemOf(err); }
    this.store.lastJob = r.folder;
    this.advice = r.problems;
    return { text: r.text, folder: r.folder, id: r.folder.slice(r.folder.lastIndexOf('/') + 1) };
  }
  async loadResults(steps) {
    const api = this.api, folder = await this._pick({ api: api, title: 'Load results', button: 'Load', start: this.store.lastJob || this.described.folder });
    if (folder === null) return null;
    let j;
    try {
      const job = ((await api.folders(folder, 'project')).files || []).indexOf('plan.json') >= 0;
      const how = job ? ['jobs', 'load', { folder: folder }] : this.layoutId === 'diagnostics' && steps.indexOf('heldout') >= 0
        ? ['diagnostics', 'load_evaluation', { path: folder }] : ['results', 'load_folder', { path: folder }];
      j = await api.follow(await api.start(how[0], how[1], how[2]), null, { stopped: () => this.gone });
    } catch (err) { throw api.problemOf(err); }
    if (!j) throw { name: 'Load results', line: 'the server no longer knows this load', what: 'Load the folder again.' };
    if (j.state !== 'done') throw api.problemOf(j);
    await this._ended();
    await this._loadAll();
    const kept = j.result.kept || [], refused = j.result.refused || [];
    const line = (kept.length ? 'Kept, not replaced: ' + kept.join(', ') + '. ' : '') + (refused.length ? 'Not loaded: ' + refused.map(function (q) { return q.line; }).join('; ') + '.' : '');
    return { line: line.trim() };
  }

  // ---------------------------------------------------------------- H7
  changed(key, value) {
    if (key === 'view') { this.store.view[this.layoutId] = value; this._more(); return; }
    if (key === 'time') { Object.assign(this.store.time, value); return; }
    if (key === 'subj') { this.store.subj = value; this._change(value); return; }
    const call = key === 'route' ? ['set_route', { route: value }] : ['set_settings', { changes: {} }];
    if (key !== 'route') { call[1].changes[SETTING[key]] = value; this.settings = Object.assign({}, this.settings, call[1].changes); }
    if (key === 'layer') this._more();
    this.store.saving = this.store.saving.then(() => this.api.call('project', call[0], call[1])).catch((err) => { this._notice('Not saved with the project: ' + this.api.problemOf(err).line); });
    if (this.onSetting) this.onSetting(key, value);
  }
  async _change(subj) {
    const mine = ++this._opened;
    this.subj = subj;
    try {
      await this._openSubject();
      if (this.gone || mine !== this._opened) return;
      this._patch({ params: this._shownAll() });
      await this._loadAll();
    } catch (err) { this._notice(this.api.problemOf(err).line); }
  }

  colors(K) { recordingColours(K, this.recordings.map(function (r) { return r.subject; })); }

  /** The page is left: what waits is sent, the polls stop. A run goes on. */
  dispose() {
    if (this._queue.size) { const sent = this._flush(); this.store.saving = this.store.saving.then(function () { return sent; }).then(function () {}); }
    this.gone = true;
    if (this._off) this._off();
    this._notice(null);
  }
}

export async function createKitHost(o) {
  const h = new Host(o);
  try { await h.open(); } catch (err) { h.dispose(); throw err; }
  return h;
}

/** For a picture: the page's subject `subject`, the records of `steps` with all their arrays. digests: {step: the digest
 *  the picture is wanted from}; another one now: "The result changed". `drawnFrom`: what was read. */
export async function createStillHost(o) {
  const h = new Host(Object.assign({}, o, { still: true })), st = {};
  await h.open(o.subject === null ? undefined : o.subject);
  for (const s of h.steps) {
    if ((o.steps || []).indexOf(s.id) < 0) continue;
    const v = await h._load(s.id), want = (o.digests || {})[s.id];
    if (want && (v === null || h.records[h._key()][s.id].digest !== want)) throw { name: 'The result changed', line: h._title({ layout: h.layoutId, step: s.id }), what: 'It was computed again after the list was made: look at the list again.' };
    if (v !== null) st[s.id] = { state: 'done', reasons: [] };
  }
  h.states[h._key()] = st;
  h.drawnFrom = {};
  Object.keys(h.records[h._key()] || {}).forEach(function (s) { h.drawnFrom[h.layoutId + ':' + s] = h.records[h._key()][s].digest; });
  return h;
}
