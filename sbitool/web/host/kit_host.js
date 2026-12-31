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
 *              extra: [[engine, method, args or args(c)] or a record {record: [layout, step], arrays, subject(c)}]
 *                                        what `data` needs besides the project; null in its place when it is refused, or
 *                                        when args(c) or subject(c) is null. A record comes as readRecord gives it, its
 *                                        `arrays` (a list of names) from the pages' one cache; subject: else c.subject
 *              data(project, extra, {subj, recordings, model, data}) -> KIT_DATA, laid over `data`, the object the page
 *                                        has ({} at first): asked again for another recording, and after a run where
 *                                        something of `extra` was refused during it. A layout reads kit.data.<x> where it
 *                                        draws: what it took out of it once stays the old one
 *              arrays: {step: [names] or (visible panels) -> [names]}
 *                                        the arrays asked for when the server sends them by reference; the small ones
 *                                        come with the record whatever is written here
 *              result(step, record, arrays, results, {subj, data, project, choice}) -> what the frame's compute returns
 *            and, each optional:
 *              choice: {first: [[engine, method, args or args(c)]], pick(c) -> the choice}
 *                                        a second choice beside the recording (a node), kept per layout and recording.
 *                                        `first` is asked in order before anything else, c = {subj, kept, answers,
 *                                        project, recordings}: kept, what the user chose, or undefined; answers, those so
 *                                        far; args(c) null: not asked, its answer null. The choice goes to `subject` as
 *                                        c.choice (its answers as c.answers); subject() may be null for a step that this
 *                                        page's subject does not have: it is then neither asked for nor read
 *              live: {id: {engine, method, args(c), on(c), job, panels, after, form}, or {record, arrays, subject(c), on(c), ...}}
 *                                        what depends on the page's state: its answer stands in data[id] (data() leaves the
 *                                        name out). Asked again `after` ms (LIVE_AFTER_MS) after the last change of args(c)
 *                                        (null: nothing to ask, data[id] is null) or of on(c), whatever else it depends on;
 *                                        job: true for a method of the lane "show"; panels: asked only while one of them
 *                                        is on the page; form(value, args): what stands in data[id] in place of the answer
 *                                        (not called for null). An answer to an older question is dropped
 *              actions: {id: {engine, method, args(c, given), on(c), step, folder}}
 *                                        a job of the lane "run" that is not a step's run. step: the step whose record it
 *                                        fills, read when it ends; else its answer is `value` below, dropped when on(c),
 *                                        the recording or the choice changes. folder: {title, button}: the folder dialog
 *                                        comes first, given.folder what was chosen
 *              job(c, steps) -> {...}    more arguments of jobs.write (diagnostics: {heldout: ...})
 *              perRecording: {id: key}
 *                                        a parameter of the frame that is kept for each recording: its id, and a
 *                                        configuration key that holds one list per recording (toolconfig: by_recording). The
 *                                        row is that key's, whatever key the frame names; it shows the page's recording's
 *                                        list and writes that list alone. A key that the frame's id belonged to before is listed
 *                                        on the Configuration page as <id>_project
 *              for a step whose subject may be several things at once (a set of nodes: `read` then answers {nodes, average, ...}
 *              and not one record; SPEC block G4c):
 *              choice.keep(v, host) -> what is kept of choose(v); choice.tell(c) -> {field: value}, laid on data.host beside
 *                                        `choice` (c.choice: the choice picked), and given to subject() as c.tells. What is kept outlives a reload of the tab
 *              about(step, rec) -> {digest, params, route, timing} that stand for an answer that is no record; null: it is one
 *              shown(step, rec) -> {<a row of the card that the step shows>: {v}} the result was made with (the kit's README (29))
 *              told(step, rec) -> [a problem of the engine's] that an answer brings with it
 *              state(step, answer) -> the answer of `states` for a step as the kit is to take it
 *              note(progress, plain) -> the words of a run's progress (plain: the host's own), or null
 *              and in result's c: record(subject, step, digest) -> that record as readRecord gives it when the page has it;
 *                                        else null: it is read, and the page drawn again when it is there.
 *                                        call(method, args, digest) -> the same for an answer of the engine's (a part of a large one)
 *            c = {subj, subject, node, choice, answers, model (diagnostics.model, or null without one), project, data, S (kit.state(), or null before the page stands),
 *                 values ({configuration key: value in force}), digests ({step: digest of the record on the page}),
 *                 kept (what the page keeps, below), size(panel) -> {w, h} it was last drawn at or null, params()
 *                 ({key: value} of the section, for a run)}
 *   store    kept between the pages of one tab (newStore(api, the project's folder)): the recording, the time windows, the view of each layout, the
 *            arrays, the last job written, the settings on their way to the server. Of a layout's view, which results
 *            were looked at (the kit's `opened`) also outlives a reload of the tab: sessionStorage, by the project's folder
 *   view     (a member, set before the page is made) 'settings', 'results' or null: the view its address names; null: the
 *            kit's rule. onView(view), set by the page's owner: the user switched it. showView(view): the page turns to it
 *   names    {layout id: its name}; pick(options) -> a folder or null (folders.js); notice(text or null)
 *
 * data.host, for the layout (a frame has none: `kit.data.host` is undefined there)
 *   live     {id: {args (of what stands in data[id], or null), waiting, frac, note, problem ({name, line, what} or null)}}
 *            a refusal while Processing runs keeps data[id], the last answer, beside its `problem`; any other empties it
 *   actions  {id: {running, frac, note, line (after stop), problem, value, args}};  start(id, given), stop(id)
 *   running  {step, action, subject, own} of the run that the host shows on the page: one that this page did not start
 *            (own: false), so also this page's before it was loaded again, or an action of this page that fills a step (own:
 *            true); action: the id of the action, or null for a step's run. null otherwise: a run started with Run is the
 *            kit's to tell. A layout that explains a step by it needs no look at `actions`, which are this page's alone
 *   choice, answers;  choose(v): refused (`refused`, a problem) while a run of this page is on its way
 *   kept     {key: value} kept with the layout between the pages of one tab;  keep(key, v)
 *   None of these functions throws or rejects; what they met is in the fields above, and the page is drawn.
 *
 * A layout's own problems(S, found): found, the engine's, each with `values`, the numbers its line names, where it has any.
 *
 * createStillHost({..., subject, steps, digests, panels}) -> a host without runs, for a picture off the page (96.6);
 *            settle(panel) -> a promise: what is live for that panel is there; bare: true: the layout is wanted, not its
 *            data (its panels' names): nothing of `extra` is asked for, data() gets nulls
 *
 * What the host holds to
 *   - `state` answers from memory. A step's answer is null from the start of its run until the files were asked again.
 *   - A parameter is changed in the file first, then the states are asked again. One request at a time; the last value of a
 *     key wins, sent SEND_AFTER_MS after the last change.
 *   - The data object is one for the page's life: the host fills it in place (another recording, a finished run).
 *   - A step's parameters are sent as the file holds them where the page still shows the file's value: a span's end that
 *     was left alone goes as null, not as the duration it is shown as.
 *   - The server refuses Processing's short questions (problems, metadata, compliance) while a view of it is being read, in
 *     the words of a run. Only a run is told as one; behind a view the question is asked again until it is answered.
 *   - A change belongs to the recording the page showed when it was made: it is sent before another one is read, and a list
 *     kept for each recording is not changed while the page is on its way to another.
 *   - What a result was computed with (`ran`) is its record's: the values, the place, and when it ended (`at`, ms), also for a
 *     step this page ran. A record knows no example, so `ex` is never given.
 *   - Nothing is asked for a picture while the page shows Settings.
 *   - A run that this page did not start (another page's, or this page's before it was loaded again) is looked for when the
 *     page opens and every WATCH_MS while it is looked at. One of a step of this layout is shown by the kit as the page's own,
 *     with its Cancel (H10); any other refuses Run with a Problem that names it. Its results are read when it ends.
 *
 * Pure ASCII, LF only.
 */

import { ArrayCache, readRecord } from './records.js';

export const SEND_AFTER_MS = 250;
export const LIVE_AFTER_MS = 250;        // of rest before a live question is asked
export const BUSY_AGAIN_MS = 500;       // before a question that a job of the lane "show" kept from being answered is asked again
export const LOOK_MS = 50;              // the page's state is compared at most this often
export const PICTURE = { w: 960, h: 600 };      // CSS px of a picture off the page
export const PREPARE_FIRST_MS = 40;     // the first look at the hashing job: it is over at once when memoised
export const WATCH_MS = 2000;           // between two looks for a run that another page started
export const NO_RECORDING = 'No recording';
export const RUNNING = 'A run is in progress';
const TURNING = { name: 'Another recording', line: 'the recording is being opened', what: 'This list is kept for each recording: change it once the page shows the new one\u2019s.' };
const QUEUED = 'It starts when the run before it has ended';
const LOST = { name: 'The run was lost', line: 'the server no longer knows this run', what: 'sbitool view was started again meanwhile; nothing of this step is recorded.' };
/** Where a run is performed, in the Run panel (H11), after "This computer:" and "The cluster:". */
export const ROUTE_LINES = {
  local: 'each step runs in the sbitool program on this computer, so the step under way goes on when this page is closed, and those after it wait for Run.',
  hpc: 'sbitool writes a job folder and never connects to the cluster: you copy the folder there, submit the job, and load its results here.'
};
/** What an open end is bounded by, by the row's context (toolconfig.CONTEXTS). */
export const OPEN_END = { T_rec: 'up to the recording\u2019s end', draws: 'up to the number of draws' };
export const KNOWN_AFTER = { T_rec: ' (known after Detection)', draws: ' (known once the draws are made)' };
export const NO_ROW = 'Shown as the configuration file holds it: no layout has a control for it yet';

const SETTING = { layer: 'layer', explain: 'explanations', motion: 'motion', pal: 'palette' };
const NOBODY = '_';                     // the kit's subject of a layout without a chooser

const SEEN = 'sbitool.opened ';         // + the project's folder: {layout: the kit's `opened`}
const CHOSEN = 'sbitool.choice ';       // + the project's folder: {layout: {kit subject: what is kept of the second choice}}
function readTab(what, folder) { try { return (folder && JSON.parse(sessionStorage.getItem(what + folder))) || {}; } catch (e) { return {}; } }
function writeTab(what, folder, all) { try { if (folder) sessionStorage.setItem(what + folder, JSON.stringify(all)); } catch (e) { /* storage refused */ } }

export function newStore(api, folder) {
  const seen = readTab(SEEN, folder), view = {};
  Object.keys(seen).forEach(function (layout) { view[layout] = { opened: seen[layout] }; });
  return { folder: folder || null, seen: seen, subj: null, time: {}, view: view, choice: readTab(CHOSEN, folder), kept: {}, told: {}, cache: new ArrayCache(api), lastJob: null, saving: Promise.resolve() };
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

/** The engine's problem {severity, name, line, what, key; values and step when it has them} as the kit's; ids: {configuration key: the row's id}. */
export function kitProblem(p, ids) {
  const q = { id: p.name + ':' + (p.key || ''), severity: p.severity === 'refuse' ? 'refuse' : 'advice', name: p.name, line: p.line, what: p.what, why: '', fixes: [] };
  if (p.key && ids[p.key]) q.cause = ids[p.key];
  if (p.values) q.values = p.values;
  if (p.step) q.step = p.step;      // the one step it concerns (SPEC block 107e, item 35): the kit gives it to that step's stage alone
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
/** A record's end [ms], what the kit orders results by; undefined without one. */
function endOf(rec) { const t = Date.parse((rec.timing || {}).finished_utc || ''); return t === t ? t : undefined; }
function reducedMotion() { return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches; }

class Host {
  constructor(o) {
    this.api = o.api; this.layoutId = o.layout; this.adapt = o.adapt; this.store = o.store; this.names = o.names || {};
    this._pick = o.pick || function () { return Promise.resolve(null); };
    this._notice = o.notice || function () {};
    this.still = !!o.still;
    this.errors = []; this.unlisted = [];      // the ids of the configuration's rows that the layout does not declare
    this.bare = !!o.bare;
    this.gone = false;            // the page was left
    this.view = null; this.onView = null;
    this.own = this.adapt.perRecording || {};
    this.lists = new Set(Object.keys(this.own).map((id) => this.own[id]));      // the keys that hold a list per recording
    this.panels = o.panels || null;            // a picture's: those its records are read for
    this.data = {}; this.project = null; this.cancelLine = '';
    this.L = null; this.kit = null;
    this.values = {}; this.stored = {}; this.rows = []; this.free = {}; this.ids = {}; this.keys = {};
    this.states = {};             // {kit subject: {step: {state, reasons} or null}}
    this.found = {};              // {kit subject: [the engine's problems]}
    this.results = {}; this.records = {}; this.advice = [];
    this.parts = new Map();       // the records that an answer names (`_part`), by subject, step and digest
    this.runs = {};               // {kit subject + step: the token of its latest run}; a run keeps its subject when the page shows another
    this.other = null;            // {job, title, of: {step, subj} or null, run}: a run this page did not start
    this._known = null; this._starting = 0; this._watching = 0;
    this.routeLines = ROUTE_LINES;
    this._queue = new Map(); this._timer = 0; this._sending = null; this._refused = [];
    this._asked = {}; this._opened = 0; this._mine = new Set();
    this.choices = {};            // {kit subject: {choice, answers}}
    this.sizes = {};              // {panel: {w, h}} as it was last drawn
    this._live = {}; this._acts = {}; this._look = 0; this._late = {};
    const kept = this.store.kept[this.layoutId] = this.store.kept[this.layoutId] || {};
    this.data.host = { live: {}, actions: {}, running: null, choice: null, answers: [], refused: null, kept: kept };
    Object.keys(this.adapt.live || {}).forEach((id) => { this.data[id] = null; this._live[id] = { want: undefined, token: 0, timer: 0, job: null, busy: false }; this.data.host.live[id] = this._idle(); });
    Object.keys(this.adapt.actions || {}).forEach((id) => { this._acts[id] = { on: undefined, job: null, me: null }; this.data.host.actions[id] = { running: false, frac: 0, note: '', line: '', problem: null, value: null, args: null }; });
    if (!this.still) Object.assign(this.data.host, { choose: this.choose.bind(this), keep: this.keep.bind(this), start: this.start.bind(this), stop: this.stop.bind(this) });
    this._off = this.still ? null : this.api.onServer((what) => { if (what === 'up' && this.L) { this._refresh().catch(function () {}); this._again(function (q) { return q.lost; }); } this._draw(); });
    // the kit calls these without their object
    ['initial', 'setParam', 'reset', 'state', 'openEnd', 'writeJob', 'loadResults', 'changed', 'colors', 'layout'].forEach((m) => { this[m] = this[m].bind(this); });
    if (this.still) ['setParam', 'reset', 'writeJob', 'loadResults', 'changed'].forEach((m) => { this[m] = undefined; });
  }

  _error(what) { this.errors.push(what); console.error('[sbitool] ' + this.layoutId + ': ' + what); }
  _draw() { if (this.kit && !this.gone && !this.still) { this.kit.patch({}); this._soon(); } }
  _patch(o) { if (this.kit && !this.gone && !this.still) { this.kit.patch(o); this._soon(); } }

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
    if (subj === undefined) throw { name: NO_RECORDING, line: 'this project lists no recording', what: 'Add a source of recordings on the front page.' };
    this.subj = subj;
    if (this.still) { await this._readChoice(); await this._readConfig(); await this._readData(); return; }
    await this._openSubject();
    this._keepWatch();
  }

  // what a subject needs before the page can say anything of it
  async _openSubject() {
    await this._readChoice();
    await this._readConfig();
    this._patch({ params: this._shownAll() });   // this recording's own lists, before its file is hashed
    await this._prepare();
    await Promise.all([this._refresh(), this._readData(), this._watch()]);
  }

  // {subject, node} of a step (null: of the page as a whole); null for a step that this subject does not have
  _ask(step, subj) {
    const s = subj === undefined ? this.subj : subj, C = this.choices[this._key(s)] || { choice: null, answers: [] };
    const a = this.adapt.subject({ subj: s, step: step || null, project: this.described, choice: C.choice, answers: C.answers, tells: C.tells || {} });
    return a || (step ? null : { subject: null, node: null });
  }
  _chosen(key) { const C = this.choices[key]; return C ? JSON.stringify(C.choice) : ''; }
  // the second choice, before anything is asked about the subject
  async _readChoice(strict) {
    const Q = this.adapt.choice, subj = this.subj, key = this._key(), of = this.store.choice[this.layoutId] || {};
    if (!Q) return;
    const c = { subj: subj, kept: of[key], answers: [], project: this.described, recordings: this.recordings };
    try {
      for (const e of Q.first || []) {
        const args = typeof e[2] === 'function' ? e[2](c) : e[2] || {};
        c.answers.push(args === null ? null : await this.api.call(e[0], e[1], args));
      }
    } catch (err) {
      if (c.kept === undefined || !err.problem || strict) throw err;
      delete of[key]; writeTab(CHOSEN, this.store.folder, this.store.choice);      // what was chosen on an earlier page is gone: the page opens without it
      return this._readChoice();
    }
    this.choices[key] = { choice: Q.pick(c), answers: c.answers };
    c.choice = this.choices[key].choice;
    const tells = this.choices[key].tells = Q.tell ? Q.tell(c) : {};
    if (this.subj === subj) Object.assign(this.data.host, { choice: c.choice, answers: c.answers }, tells);
  }
  _subjects(subj) {                              // the engine's subjects of the page's subject: [{subject, steps}]
    const out = [];
    this.steps.forEach((s) => {
      const a = this._ask(s.id, subj);
      if (a === null) return;
      const had = out.filter(function (q) { return q.subject === a.subject; })[0];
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
    const section = this._section(), a = this._ask(null), key = this._key(), of = { section: section, subject: a.subject, node: a.node || null };
    const got = await Promise.all([this.api.call('config', 'params', of), this.api.call('config', 'values', of),
      this.api.call('config', 'stored', {}), this.api.call('config', 'params', { section: section })]);
    if (key !== this._key()) return;             // the page went on to another recording meanwhile, which reads its own
    this.rows = got[0].map((r) => this._named(r)); this.values = got[1]; this.stored = got[2];
    // of a list per recording the file holds a mapping; here it is this recording's list, or nothing of the user's own
    this.rows.forEach((r) => {
      const v = this.stored[r.key];
      if (r.kind !== 'ids' || !v || typeof v !== 'object' || Array.isArray(v)) return;
      this.lists.add(r.key);
      if (a.subject in v) this.stored[r.key] = v[a.subject]; else delete this.stored[r.key];
    });
    this.free = {};                              // the rows without the recording: their default is the file's own form
    got[3].forEach((r) => { this.free[r.key] = r; });
    this.ids = {}; this.keys = {}; this.row = {};
    this.rows.forEach((r) => { this.ids[r.key] = r.id; this.keys[r.id] = r.key; this.row[r.key] = r; });
    if (this.L) this._applyRows(this.L);
  }
  /** A row under the frame's id for it (perRecording); the row that had this id gives way. */
  _named(r) {
    const mine = Object.keys(this.own).filter((id) => this.own[id] === r.key)[0];
    return mine !== undefined ? Object.assign({}, r, { id: mine }) : r.id in this.own ? Object.assign({}, r, { id: r.id + '_project' }) : r;
  }
  _section() { return this.adapt.section || (this.layoutId === 'posteriors' ? 'inference' : this.layoutId); }

  async _readData() {
    const ctx = this._context();
    let short = false;
    const extra = await Promise.all((this.adapt.extra || []).map((e) => {
      const args = this._args(Array.isArray(e) ? { args: e[2] } : e, ctx);
      const ask = () => args === null || this.bare ? Promise.resolve(null) : Array.isArray(e) ? this.api.call(e[0], e[1], args) : this._record(e, args);
      return (this.still ? this._patient(ask, function () { return true; }) : ask())
        .catch((err) => { if (err.busy) short = true; else if (!err.problem) throw err; return null; });
    }));
    this._dataShort = short;                     // refused while a run is active: asked again when it has ended
    if (short && !this.still) this._soonAgain('data', () => this._readData());
    Object.assign(this.data, this.adapt.data(this.described, extra, { subj: this.subj, recordings: this.recordings, model: this.model, data: this.data, choice: ctx.choice, answers: ctx.answers }));
  }
  // what a view kept from being answered, asked again; behind a run it is _ended that does
  _soonAgain(what, f) {
    const subj = this.subj;
    if (this._late[what]) return;
    this._late[what] = setTimeout(async () => {
      this._late[what] = 0;
      try { if (!this.gone && this.subj === subj && !await this._isRun()) { await f(); this._draw(); } } catch (err) { /* told by the server's state */ }
    }, BUSY_AGAIN_MS);
  }
  /** What an adapter's functions are given (the header's c). */
  _context() {
    const a = this._ask(null), key = this._key(), C = this.choices[key] || { choice: null, answers: [] }, W = this.records[key] || {}, digests = {};
    Object.keys(W).forEach(function (s) { digests[s] = W[s].digest; });
    let S = null;
    if (this.kit) { try { S = this.kit.state(); } catch (err) { S = null; } }      // the component is still being made
    return { subj: this.subj, subject: a.subject, node: a.node || null, choice: C.choice, answers: C.answers, model: this.model, project: this.described, data: this.data, S: S, values: this.values, digests: digests,
      kept: this.data.host.kept, size: (p) => this.still ? PICTURE : this.sizes[p] || null, params: () => this._params(S ? S.params : {}) };
  }
  /** Whether a run is active: what a "busy" is then about. Else it was a job of the lane "show", over in a moment. */
  async _isRun() { return (await this.api.jobs()).some(function (j) { return j.lane === 'run' && (j.state === 'queued' || j.state === 'running'); }); }
  /** f's answer, asked for again as long as only a job of the lane "show" is in the way and go() holds. */
  async _patient(f, go) {
    for (;;) {
      try { return await f(); } catch (err) { if (!err.busy || !go() || await this._isRun()) throw err; }
      await new Promise(function (r) { setTimeout(r, BUSY_AGAIN_MS); });
      if (!go()) return null;
    }
  }
  // the arguments of a question of the adapter's: null when there is nothing to ask
  _args(e, c) {
    if (e.record) { const s = e.subject ? e.subject(c) : c.subject; return s === null && e.subject ? null : { subject: s }; }
    return typeof e.args === 'function' ? e.args(c) : e.args || {};
  }
  _record(e, args) {
    const layout = e.record[0];
    return readRecord({ api: this.api, cache: this.store.cache, engine: layout, layout: layout, subject: args.subject, step: e.record[1], names: e.arrays || null });
  }

  // ---------------------------------------------------------------- live data
  _idle() { return { args: null, waiting: false, frac: 0, note: '', problem: null }; }
  /** The page's state may have changed: what is live is compared soon. */
  _soon() { if (!this._look && !this.gone && !this.still && this.kit) this._look = setTimeout(() => { this._look = 0; if (!this.gone) this._compare(); }, LOOK_MS); }
  _wanted(id, c) {
    const e = this.adapt.live[id];
    try { const args = this._args(e, c); return args === null ? null : { args: args, key: JSON.stringify([args, e.on ? e.on(c) : null]) }; }
    catch (err) { const q = this._live[id]; if (!q.failed) { q.failed = true; this._error('live "' + id + '": ' + (err && err.message)); } return null; }
  }
  _compare() {
    if (this._turning) return;                   // on the way to another recording or choice, which looks when it is there
    const c = this._context(), on = c.S && c.S.phase === 'settings' ? [] : visiblePanels(this.L, this.store.view[this.layoutId], this.settings.layer);
    if (!c.S) return;
    let drawn = false;
    Object.keys(this._live).forEach((id) => {
      const e = this.adapt.live[id], q = this._live[id];
      if (e.panels && !e.panels.some(function (p) { return on.indexOf(p) >= 0; })) return;      // what is there stays, and is compared when it is back
      const w = this._wanted(id, c), key = w && w.key;
      if (key === q.want) return;
      q.want = key; clearTimeout(q.timer); q.token++; this._letGo(q);
      if (w === null) { this.data[id] = null; this.data.host.live[id] = this._idle(); drawn = true; return; }
      this.data.host.live[id].waiting = true;
      q.timer = setTimeout(() => this._askLive(id, w), e.after === undefined ? LIVE_AFTER_MS : e.after);
    });
    Object.keys(this._acts).forEach((id) => {
      const e = this.adapt.actions[id], q = this._acts[id], now = JSON.stringify(e.on ? e.on(c) : null);
      if (q.on !== undefined && now !== q.on && this.data.host.actions[id].value !== null) { this.data.host.actions[id].value = null; drawn = true; }
      q.on = now;
    });
    if (drawn) this._draw();
  }
  // a job of an outdated question: gone when it still waits; one that runs ends by itself, unheard
  _letGo(q) { if (q.job !== null) { this.api.cancel(q.job).catch(function () {}); q.job = null; } }
  async _askLive(id, w) {
    const e = this.adapt.live[id], q = this._live[id], mine = ++q.token, api = this.api, info = this.data.host.live[id], live = () => !this.gone && q.token === mine;
    Object.assign(info, { waiting: true, frac: 0, note: '' }); q.busy = q.lost = false;
    this._draw();
    let value = null, problem = null, keep = false;
    try {
      if (e.record) value = await this._record(e, w.args);
      else if (!e.job) value = await this._patient(() => api.call(e.engine, e.method, w.args), live);
      else {
        const job = await this._patient(() => api.start(e.engine, e.method, w.args), live);
        if (job === null) return;
        if (!live()) { api.cancel(job).catch(function () {}); return; }
        q.job = job;
        const j = await api.follow(job, (r) => { if (!live()) return; const p = progressOf(r.progress); info.frac = p.frac; info.note = p.note; this._draw(); }, { stopped: () => !live(), first: PREPARE_FIRST_MS });
        if (!live()) return;
        q.job = null;
        if (!j) throw { name: 'The answer was lost', line: 'the server no longer knows this question', what: 'sbitool view was started again meanwhile.' };
        if (j.state !== 'done') throw j;
        value = j.result;
      }
    } catch (err) {
      problem = api.problemOf(err);
      q.busy = !!err.busy; q.lost = err.status === 0; keep = q.busy || q.lost;
      if (!keep && !err.problem && !(err.name && err.line)) this._error('live "' + id + '": ' + problem.line);
    }
    if (!live()) return;
    if (!keep && e.form && value !== null) {
      try { value = e.form(value, w.args); } catch (err) { value = null; problem = api.problemOf(err); this._error('live "' + id + '": its form: ' + problem.line); }
    }
    if (!keep) { this.data[id] = value; info.args = problem ? null : w.args; }
    Object.assign(info, { waiting: false, frac: 0, note: '', problem: problem });
    this._draw();
    if (q.busy && !this.still) this._watch().then(() => { if (live() && !this.other && !this._busyHere()) this._again(function (o) { return o === q; }); })     // that run is over already
      .catch(function () { /* told by the server's state */ });
  }
  /** Asks again what `which(q)` names: refused during a run, or lost with the server. */
  _again(which) { let any = false; Object.keys(this._live).forEach((id) => { const q = this._live[id]; if (which(q)) { q.want = undefined; any = true; } }); if (any) this._soon(); }
  // another recording or choice: nothing of the last one stays
  _forget() {
    this.parts = new Map();
    Object.keys(this._live).forEach((id) => { const q = this._live[id]; clearTimeout(q.timer); q.token++; this._letGo(q); q.want = undefined; this.data[id] = null; this.data.host.live[id] = this._idle(); });
    Object.keys(this._acts).forEach((id) => { const a = this.data.host.actions[id]; if (!a.running) Object.assign(a, { value: null, problem: null, line: '', args: null }); });
  }
  /** Off the page: what is live for `panel` is asked now, and is there when the promise resolves. */
  async settle(panel) {
    const c = this._context();
    await Promise.all(Object.keys(this._live).map(async (id) => {
      const e = this.adapt.live[id], w = e.panels && e.panels.indexOf(panel) < 0 ? null : this._wanted(id, c);
      if (w === null || w.key === this._live[id].want) return;
      this._live[id].want = w.key;
      await this._askLive(id, w);
      const p = this.data.host.live[id].problem;
      if (p) { this._live[id].want = undefined; throw p; }       // never a picture without what it shows
    }));
  }

  // ---------------------------------------------------------------- the page's own: the choice, what is kept, the actions
  keep(key, v) { this.data.host.kept[key] = v; this._draw(); this._soon(); }
  _busyHere() { const f = Object.keys(this.runs)[0]; return f !== undefined || Object.keys(this._acts).some((id) => this.data.host.actions[id].running); }
  choose(v) {
    const H = this.data.host;
    if (this._busyHere()) { H.refused = { name: RUNNING, line: 'the choice can be changed when it has ended', what: 'Its result would otherwise be shown as another one\u2019s. Wait until it ends, or cancel it.' }; this._draw(); return Promise.resolve(); }
    return this._turn(Promise.resolve(this._turning).then(() => this._choose(v)));
  }
  // the page is on its way to another recording or choice: a run that is started meanwhile waits for it, live data too
  _turn(p) {
    const me = this._turning = p.then(() => { if (this._turning === me) { this._turning = null; this._soon(); } });
    return me;
  }
  async _choose(v) {
    const key = this._key(), H = this.data.host, subj = this.subj;
    if (same(v, H.choice)) { H.refused = null; return; }
    const before = this.steps.map((s) => this._ask(s.id)), of = this.store.choice[this.layoutId] = this.store.choice[this.layoutId] || {}, had = of[key];
    H.refused = null;
    of[key] = this.adapt.choice.keep ? this.adapt.choice.keep(v, H) : v;
    this._forget();
    try {
      try { await this._readChoice(true); } catch (err) { if (had === undefined) delete of[key]; else of[key] = had; throw err; }
      writeTab(CHOSEN, this.store.folder, this.store.choice);
      const moved = this.steps.filter((s, i) => !same(before[i], this._ask(s.id))).map(function (s) { return s.id; });
      const none = {}, st = this.states[key] = Object.assign({}, this.states[key]);
      moved.forEach((s) => { none[s] = null; st[s] = null; if (this.results[key]) delete this.results[key][s]; if (this.records[key]) delete this.records[key][s]; });
      this._patch({ results: this._bySubject(none, subj) });
      await this._readConfig();
      await Promise.all([this._refresh(), this._readData()]);
      this._patch({ params: this._shownAll() });
      await this._loadAll(moved);
    } catch (err) { H.refused = this.api.problemOf(err); this._draw(); }
  }

  async start(id, given) {
    const e = (this.adapt.actions || {})[id], a = this.data.host.actions[id], q = this._acts[id], api = this.api, subj = this.subj;
    if (!e) { this._error('no action "' + id + '"'); return; }
    if (a.running) return;
    const me = q.me = {}, choice = this._chosen(this._key()), here = () => !this.gone && q.me === me, on = () => JSON.stringify(e.on ? e.on(this._context()) : null);
    const key = this._key(subj), mark = key + ' ' + e.step;
    const show = (r) => { if (!q.stopped) this._patch({ running: this._toKit(e.step, subj, a.frac, a.note, r.started_utc, () => { this.stop(id); }) }); };
    let was = null;
    Object.assign(a, { running: true, frac: 0, note: '', line: '', problem: null, value: null });
    q.stopped = false;
    this._draw();
    let problem = null, j = null, value = null;
    try {
      const got = Object.assign({}, given);
      if (e.folder) {
        got.folder = await this._pick({ api: api, title: e.folder.title, button: e.folder.button, start: this.described.folder });
        if (got.folder === null) { a.running = false; this._draw(); return; }
      }
      const refused = await this._flush();
      if (refused.length) throw refused[0];
      if (q.stopped) { a.running = false; this._draw(); return; }
      was = on();
      a.args = e.args ? e.args(this._context(), got) : {};
      q.job = await this._begin(e.engine, e.method, a.args);
      if (q.stopped) this.stop(id);
      if (e.step) { this.data.host.running = { step: e.step, action: id, subject: subj, own: true }; this.runs[mark] = me; (this.states[key] = this.states[key] || {})[e.step] = null; show({ progress: null }); }
      j = await api.follow(q.job, (r) => {
        if (!here()) return;
        const p = progressOf(r.progress);
        a.frac = p.frac; a.note = r.state === 'queued' ? QUEUED : p.note;
        if (e.step) show(r);
        this._draw();
      }, { stopped: () => this.gone });
      if (!j) throw LOST;
      if (j.state === 'done') value = j.result; else if (!(q.stopped && j.state === 'cancelled')) throw j;
    } catch (err) {
      if (err && err.busy) this._watch().catch(function () {});
      problem = err && err.name && err.line ? err : api.problemOf(err);
    }
    q.job = null;
    if (this.gone) return;
    const shown = e.step && this.runs[mark] === me;
    if (shown) { this.data.host.running = null; delete this.runs[mark]; this.cancelLine = ''; }
    Object.assign(a, { running: false, frac: 0, note: '', line: '', problem: problem });
    if (!e.step && value !== null && this.subj === subj && this._chosen(this._key()) === choice && on() === was) a.value = value;
    this._draw();
    try {
      if (j) await this._ended(subj);
      if (e.step && j && j.state === 'done') await this._loadAll([e.step], subj);
    } catch (err) { /* the server went away: read again when it is back */ }
    if (shown) this._ends(e.step, q.stopped, problem);
  }
  /** Asks the server to stop an action's job; what it says stands in the action's `line` until the job has ended. */
  stop(id) {
    const q = this._acts[id], a = this.data.host.actions[id];
    if (!a || !a.running) return Promise.resolve();
    q.stopped = true;
    if (q.job === null) return Promise.resolve();
    const say = (line) => { if (!a.running) return; a.line = line; if (this.adapt.actions[id].step) this.cancelLine = line; this._draw(); };
    return this.api.cancel(q.job).then((r) => say(r.line || ''), (err) => say(this.api.problemOf(err).line));
  }

  // ---------------------------------------------------------------- H1
  initial() {
    const o = { params: this._shownAll(), layer: this.settings.layer, explain: this.settings.explanations, pal: this.settings.palette };
    if (this.subj !== null) o.subj = this.subj;
    if (this.settings.motion === false || !reducedMotion()) o.motion = this.settings.motion;     // else the browser's wish, which the kit asks itself
    if (this.still) { o.results = this._bySubject(this.results[this._key()] || {}); o.ran = this._bySubject(this._ranAll()); return o; }
    if (this.view) o.phase = this.view;
    o.route = this.route; o.time = Object.assign({}, this.store.time);
    if (this.store.view[this.layoutId]) o.view = this.store.view[this.layoutId];
    if (this.other && this.other.run) o.running = this.other.run;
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
  /** {key: value} of the whole section for a run: the file's own value where the page still shows it. A list per recording is
   *  always the file's: what was changed is in it by now, and a run pressed on the way to another recording has the last one's. */
  _params(kitParams) {
    const out = {};
    this.rows.forEach((r) => {
      const v = kitParams[r.id], kept = v === undefined || this.lists.has(r.key) || sameSet(v, this._shown(r.key, this.values[r.key]));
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
    if (this._turning && this.lists.has(key)) { item.no(Object.assign({ id: this.ids[key] }, TURNING)); return; }
    item.subj = this.subj;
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
      const key = this._queue.keys().next().value, it = this._queue.get(key), a = this._ask(null, it.subj);
      this._queue.delete(key);
      const args = { key: key, subject: a.subject, node: a.node || null };
      if (it.kind === 'set') args.value = it.v;
      try {
        const before = this._shownAll(), now = await this.api.call('config', it.kind === 'set' ? 'set_value' : 'reset', args);
        any = true;
        if (it.subj !== this.subj) { it.ok(); continue; }      // the page shows another recording by now, and reads the file after this
        this.values = now;
        if (it.kind === 'reset' || (this.lists.has(key) && !it.v.length)) delete this.stored[key];
        else this.stored[key] = this.row[key].none_at !== null && it.v === this.row[key].none_at ? null : it.v;
        const also = this._shownAll(), moved = {};
        Object.keys(also).forEach((id) => { if (id !== this.ids[key] && !same(also[id], before[id])) moved[id] = also[id]; });
        if (Object.keys(moved).length) this._patch({ params: moved });
        it.ok();
        this._draw();                                    // the mark of the user's own value (H12), before the states are known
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
    (L.panels || []).forEach((p) => {              // the size a live question may need is the one the panel is drawn at
      const draw = p.draw, sizes = this.sizes, seen = () => this._soon();
      if (draw) p.draw = function (ctx, box) { const z = sizes[p.id]; if (!z || z.w !== box.w || z.h !== box.h) { sizes[p.id] = { w: box.w, h: box.h }; seen(); } return draw.apply(this, arguments); };
    });
    const own = L.problems;
    L.problems = (S) => this._problems(own, S);
    delete L.job;                                // the job's text is the server's, written at Run
    if (!this.still) Promise.resolve().then(() => this._loadAll());
    return L;
  }
  // The frame gives the names, the labels and the explanations; the server the kind, the range, the step, the default,
  // the options' values, the scale, the unit. A key that only the layout has is an error. One that only the configuration has is
  // a state: no control for it yet (a layout's later version, an open question of its design). It is listed on the Configuration
  // page, read only, with that sentence; `unlisted` holds its row's id, and the console says it once per layout, as information.
  _applyRows(L) {
    const had = {}, before = this.unlisted;
    this.unlisted = [];
    Object.keys(this.own).forEach((id) => {
      const q = L.params.filter(function (p) { return p.id === id; })[0];
      if (!q) { this._error('the layout has no parameter "' + id + '" to keep for each recording'); return; }
      q.key = this.own[id];
    });
    L.params.forEach((q) => {
      had[q.key] = true;
      const r = this.row[q.key];
      if (!r) { if (!q.fixed) { this._error('the configuration has no key "' + q.key + '"'); q.fixed = 'The configuration has no such key'; } return; }
      if (q.id !== r.id) this._error('the key "' + q.key + '" is "' + q.id + '" in the layout and "' + r.id + '" in the configuration');
      this._applyRow(q, r);
    });
    this.rows.forEach((r) => {
      if (had[r.key]) return;
      this.unlisted.push(r.id);
      const q = { id: r.id, name: r.key, key: r.key };
      this._applyRow(q, r);
      q.fixed = r.fixed || NO_ROW;               // listed on the Configuration page by its key, read only
      L.params.push(q);
    });
    if (!this.unlisted.length) this.unlisted = before;       // applied again: they are rows of the page now
    const told = this.store.told;
    if (this.unlisted.length && !this.still && !told[this.layoutId]) { told[this.layoutId] = true; console.info('[sbitool] ' + this.layoutId + ': no control for ' + this.unlisted.join(', ') + ' (read only on the Configuration page)'); }
  }
  _applyRow(q, r) {
    const labels = q.options || [];
    if (r.options) {
      const mine = labels.map(function (o) { return o.v; }), theirs = r.options.map(function (o) { return o.v; });
      if (labels.length && !sameSet(mine, theirs)) this._error('the options of "' + q.key + '" differ: ' + mine + ' in the layout, ' + theirs + ' in the configuration');
      q.options = r.options.map(function (o) { return labels.filter(function (l) { return l.v === o.v; })[0] || { v: o.v, label: String(o.v) }; });
    } else {                                     // the word for "none" is the frame's own (the kit's README (21))
      const none = labels.filter(function (o) { return r.none_at !== null && r.none_at !== undefined && o.v === r.none_at; });
      if (none.length) q.options = none; else delete q.options;
    }
    ['kind', 'range', 'step', 'stepOnly', 'default', 'unit'].forEach(function (k) { q[k] = r[k]; });
    ['display', 'fixed', 'none_at'].forEach(function (k) { if (r[k] !== null && r[k] !== undefined) q[k] = r[k]; else delete q[k]; });
  }

  // ---------------------------------------------------------------- states and problems
  // H3: from memory
  state(step, subject) { this._soon(); const s = this.states[this._key(subject)]; return s ? s[step] || null : null; }

  /** Asks the files again: the states of every step that is not running, and the problems. */
  async _refresh(subj) {
    const key = this._key(subj), mine = this._asked[key] = (this._asked[key] || 0) + 1, now = {}, found = [];
    let short = false;
    await Promise.all(this._subjects(subj).map(async (g) => {
      const got = await Promise.all([
        this.api.call(this.adapt.engine, 'states', { subject: g.subject }).catch((err) => { if (err.status === 0 || !err.problem) throw err; found.push(Object.assign({ severity: 'refuse' }, err.problem)); return {}; }),
        this.api.call(this.adapt.engine, 'problems', { subject: g.subject }).catch((err) => { if (!err.busy) throw err; short = true; return []; })]);
      g.steps.forEach((s) => { const a = got[0][s] || null; now[s] = a && this.adapt.state ? this.adapt.state(s, a) : a; });
      got[1].forEach(function (p) { found.push(p); });
    })).catch((err) => { if (mine === this._asked[key] && err.status !== 0) this._notice(this.api.problemOf(err).line); throw err; });
    if (this.gone || mine !== this._asked[key]) return;  // a later question is on its way
    const was = this.states[key] || {};
    this.steps.forEach((s) => { if (this.runs[key + ' ' + s.id]) now[s.id] = s.id in was ? was[s.id] : null; });
    this.states[key] = now;
    if (!short) this.found[key] = found;                 // Processing's are refused while it runs: the last ones stand
    else this._soonAgain('problems', () => this._refresh(subj));
    this._draw();
  }

  _problems(own, S) {
    const out = [], seen = {}, key = this._key();
    if (this.still) return out;
    if (this.other && !this.other.of) out.push({ id: 'run', severity: 'refuse', name: RUNNING, line: this.other.title, what: 'Wait until it ends, or cancel it where it was started.', why: '', fixes: [] });
    if (this.api.serverState() === 'down') out.push(kitProblem(Object.assign({ severity: 'refuse' }, this.api.problemOf({ status: 0, error: 'The page asks again every two seconds.' })), {}));
    (this.found[key] || []).concat(this._told(key), this.advice).forEach((p) => { const q = kitProblem(p, this.rowIds()); if (!seen[q.id]) { seen[q.id] = q; out.push(q); } });
    if (own) {                                           // the layout's own may add ways to fix, never a problem
      let mine = [];
      try { mine = own(S, out.slice()) || []; } catch (err) { if (!this._ownFailed) { this._ownFailed = true; this._error('its own problems: ' + (err && err.message)); } }
      mine.forEach(function (q) { if (seen[q.id]) { seen[q.id].fixes = q.fixes || []; seen[q.id].why = q.why || ''; } });
    }
    return out;
  }
  // what the results on the page say of themselves (an average that holds some of its pairs only)
  _told(key) { const W = this.records[key] || {}; return this.steps.reduce(function (a, s) { return a.concat((W[s.id] && W[s.id].told) || []); }, []); }
  rowIds() { const o = {}; if (this.L) this.L.params.forEach((q) => { o[q.key] = q.id; }); return o; }

  // ---------------------------------------------------------------- results
  _names(step) {
    const a = (this.adapt.arrays || {})[step];
    return typeof a === 'function' ? a(this.still ? this.panels || [] : visiblePanels(this.L, this.store.view[this.layoutId], this.settings.layer)) : a || null;
  }
  /** Reads one step's record; its value in the page's form, kept with the record. null without a record. */
  async _load(step, subj) {
    const key = this._key(subj), a = this._ask(step, subj), chosen = this._chosen(key);
    if (a === null) return null;
    const rec = await readRecord({ api: this.api, cache: this.store.cache, engine: this.adapt.engine, layout: this.layoutId, subject: a.subject, step: step, names: this._names(step) });
    if (rec === null || chosen !== this._chosen(key)) return null;      // no record, or another choice meanwhile
    const R = this.results[key] = this.results[key] || {}, W = this.records[key] = this.records[key] || {};
    const value = this.adapt.result(step, rec, rec.arrays, R, { subj: subj === undefined ? this.subj : subj, data: this.data, project: this.described, choice: this.choices[key] ? this.choices[key].choice : null,
      
      record: (subject, s, digest) => this._part([key, subject, s, digest], () => readRecord({ api: this.api, cache: this.store.cache, engine: this.adapt.engine, layout: this.layoutId, subject: subject, step: s, names: this._names(s) })),
      call: (method, args, digest) => this._part([key, method, args, digest], () => this.api.call(this.adapt.engine, method, args)) });
    const A = (this.adapt.about && this.adapt.about(step, rec)) || rec;
    R[step] = value; W[step] = { digest: A.digest, params: A.params, route: A.route, at: endOf(A), waiting: rec.waiting };
    if (this.adapt.shown) W[step].shown = this.adapt.shown(step, rec);
    if (this.adapt.told) W[step].told = this.adapt.told(step, rec);
    return value;
  }
  /** What an answer names and does not hold (a record, or another answer of the engine's): there, or null while it is read. Asked
   *  once: `of` names it, the digest of what it belongs to in it. One that is refused is told, and stays null. */
  _part(of, ask) {
    const id = JSON.stringify(of), had = this.parts.get(id);
    if (had !== undefined) return had;
    const parts = this.parts, there = () => !this.gone && this.parts === parts;
    parts.set(id, null);
    ask().then((v) => { if (there()) { parts.set(id, v); this._draw(); } }, (err) => { if (there()) this._notice(this.api.problemOf(err).line); });
    return null;
  }
  _ran(step, subj) {
    const w = this.records[this._key(subj)][step], out = { params: this._kitParams(w.params), route: w.route };
    if (w.at !== undefined) out.at = w.at;
    if (w.shown) out.shown = w.shown;
    return out;
  }
  _ranAll() { const o = {}; Object.keys(this.records[this._key()] || {}).forEach((s) => { o[s] = this._ran(s); }); return o; }
  _put1(step, value, subj) {
    const r = {}, w = {};
    r[step] = value;
    if (value !== null) w[step] = this._ran(step, subj);
    this._patch({ results: this._bySubject(r, subj), ran: this._bySubject(w, subj) });
  }
  /** Puts every saved result into the page, in the steps' order: a later one may need an earlier one's. */
  async _loadAll(only, of) {
    const subj = of === undefined ? this.subj : of, st = this.states[this._key(subj)] || {}, chosen = this._chosen(this._key(subj));
    for (const s of this.steps) {
      if (this.gone || chosen !== this._chosen(this._key(subj)) || (of === undefined && subj !== this.subj)) return;
      if (!st[s.id] || st[s.id].state === 'not_run' || (only && only.indexOf(s.id) < 0)) continue;
      try { const v = await this._load(s.id, subj); if (v !== null) this._put1(s.id, v, subj); }
      catch (err) { const f = {}; f[s.id] = this.api.problemOf(err); this._patch({ fail: f }); }
    }
    this._soon();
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
  _noteOf(progress, plain) { return (progress && this.adapt.note && this.adapt.note(progress, plain)) || plain; }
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
      if (this._turning) await this._turning;
      const refused = await this._flush();
      if (refused.length) throw refused[0];              // the run would start with a value the file did not take
      if (asked) { free(); await this._refresh(subj); return null; }
      id = await this._begin(this.adapt.engine, 'run', { subject: this._ask(step, subj).subject, step: step, params: this._params(ctx.params) });
      if (asked) stop();
      j = await api.follow(id, (q) => {
        const p = progressOf(q.progress);
        ctx.progress(p.frac, q.state === 'queued' ? QUEUED : this._noteOf(q.progress, p.note));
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
      if ((j && j.state === 'done') || this.adapt.state) await this._loadAll([step], subj);      // a set keeps what was finished before
      this._patch({ jobEnded: true });
      return null;
    }
    if (j && j.state === 'done') {
      const value = await this._load(step, subj);
      await this._ended(subj).catch(function () { /* the server went away: the kit's own rule holds until it is back */ });
      if (value === null) throw { name: 'The result changed', line: this._title({ layout: this.layoutId, step: step }), what: 'Its record was replaced or removed after the run.' };
      setTimeout(() => { if (this.records[key] && this.records[key][step]) this._patch({ ran: this._bySubject({ [step]: this._ran(step, subj) }, subj) }); }, 0);      // after the kit has put the result in: its record's own words
      return value;
    }
    await this._ended(subj);
    if (this.adapt.state) await this._loadAll([step], subj);
    throw j ? api.problemOf(j) : LOST;
  }
  // after a run: what depends on the records (a span's end, the page's data where it was refused during the run)
  async _ended(subj) {
    // a record can make a row's context known (a recording's duration: the default of a span's end): the kit is given the
    // values as they now read, or it keeps the old one and calls the new result out of date at once (block G4's finding)
    if (this.rows.some(function (r) { return r.context; })) { await this._readConfig(); this._patch({ params: this._shownAll() }); }
    if (this._dataShort) await this._readData();
    this._again(function (q) { return q.busy; });
    await this._refresh(subj);
  }

  // ---------------------------------------------------------------- a run this page did not start (H10)
  // Another page's, or this page's before it was loaded again. A run of a step of this layout is given to the kit, which
  // shows it as one of the page's own; any other (another layout's, a load, an export, a node this page does not show)
  // refuses Run with a Problem that names it.
  /** {step, subj, action} of the page for a job, or null when it is none of its steps. */
  _stepOf(job) {
    const about = job.about || {}, acts = this.adapt.actions || {};
    const act = Object.keys(acts).filter(function (k) { return acts[k].step && acts[k].engine === job.engine && acts[k].method === job.method; })[0];
    const step = act ? acts[act].step : about.layout === this.layoutId && job.method === 'run' ? about.step : null;
    if (!step || !this.steps.some(function (s) { return s.id === step; })) return null;
    const found = function (subj) { return { step: step, subj: subj, action: act || null }; };
    const subject = about.subject === undefined ? null : about.subject, all = [this.subj].concat(this.recordings.map(function (r) { return r.subject; }));
    for (const subj of this.subj === null ? [null] : all) {
      if (subj !== this.subj && this.adapt.choice && !this.choices[this._key(subj)]) continue;      // what it chose is not known here
      const a = this._ask(step, subj);
      if (a && a.subject === subject) return found(subj);
    }
    return null;
  }
  /** What the kit is told of a run (README (13), H10). */
  _toKit(step, subj, frac, note, since, cancel) {
    const t = since ? (Date.now() - Date.parse(since)) / 1000 : 0;
    return { step: step, subject: this._key(subj), frac: frac, note: note, elapsed: t > 0 ? t : 0, cancel: cancel };
  }
  // the kit asked for its Cancel: the server's line stands until the job has ended
  _stopOther(o) {
    o.stopped = true;
    this.api.cancel(o.job).then((a) => { if (this.other === o) { this.cancelLine = a.line || ''; this._draw(); } }, (err) => { if (this.other === o) { this.cancelLine = this.api.problemOf(err).line; this._draw(); } });
  }
  async _watch() {
    if (this.other || this._starting) return;
    const jobs = (await this.api.jobs()).filter((j) => { return j.lane === 'run' && !this._mine.has(j.job); });
    if (this.other || this._starting || this.gone) return;
    const active = jobs.filter(function (j) { return j.state === 'queued' || j.state === 'running'; })[0], known = this._known, ids = new Set(jobs.map(function (j) { return j.job; }));
    // one that began and ended between two looks: its results are read as if it had been followed
    const missed = known !== null && jobs.some(function (j) { return !known.has(j.job); });
    if (known === null || !active) this._known = ids;      // beside a run to follow, what was missed is read after it
    if (active) this._follow(active, await this._nameOf(active));
    else if (missed) { await this._ended(); if (this.L) await this._loadAll(); }
  }
  async _nameOf(job) {
    const about = job.about || {};
    let steps = this.steps;
    if (about.step && about.layout !== this.layoutId) steps = await this.api.call(about.layout, 'steps', {}).catch(function () { return []; });
    return this._title(about, job.engine, job.method, steps);
  }
  _follow(job, title) {
    if (this.other || this.gone) return;
    const of = this._stepOf(job), o = this.other = { job: job.job, title: title, of: of, run: null, stopped: false }, mark = of && this._key(of.subj) + ' ' + of.step;
    const tell = (j) => {
      const p = progressOf(j.progress);
      if (!of) { this._notice(RUNNING + ': ' + title + (p.note ? ' \u00b7 ' + p.note : '')); return; }
      o.run = this._toKit(of.step, of.subj, p.frac, j.state === 'queued' ? QUEUED : this._noteOf(j.progress, p.note), j.started_utc, () => this._stopOther(o));
      if (!o.stopped) this._patch({ running: o.run });
    };
    if (of) { const key = this._key(of.subj); this.data.host.running = { step: of.step, action: of.action, subject: of.subj, own: false }; this.runs[mark] = o; (this.states[key] = this.states[key] || {})[of.step] = null; }
    tell(job);
    this._draw();
    this.api.follow(job.job, tell, { stopped: () => this.gone }).then((j) => this._over(o, mark, j), (err) => this._over(o, mark, null, err))
      .catch((err) => { if (err.status !== 0) this._error('after another run: ' + this.api.problemOf(err).line); });
  }
  async _over(o, mark, j, err) {
    if (this.gone) return;
    this.other = null;
    this._known.add(o.job);
    if (o.of) this.data.host.running = null;
    if (this.runs[mark] === o) delete this.runs[mark];
    if (!o.of) { this._notice(null); await this._ended(); if (this.L) await this._loadAll(); this._watch().catch(function () {}); return; }
    this.cancelLine = '';
    await this._ended(o.of.subj).catch(function () { /* the server went away: what the kit was told below holds */ });
    if (j && j.state === 'done') await this._loadAll([o.of.step], o.of.subj);
    this._ends(o.of.step, o.stopped, j && (j.state === 'done' || j.state === 'cancelled') ? null : j ? this.api.problemOf(j) : err ? this.api.problemOf(err) : LOST);
    this._watch().catch(function () { /* told by the server's state */ });      // the next step of that page's run
  }
  // the kit's word that a run it was given has ended, after its result was put in
  _ends(step, stopped, problem) {
    const f = {};
    if (stopped) { this._patch({ jobEnded: true }); if (!problem) return; }
    if (problem) { f[step] = problem; this._patch({ fail: f }); } else this._patch({ running: null });
  }
  // every WATCH_MS while the page is looked at: has another page started a run?
  _keepWatch() {
    const look = () => {
      clearTimeout(this._watching);
      if (this.gone) return;
      const hidden = typeof document !== 'undefined' && document.hidden;
      (hidden || !this.L ? Promise.resolve() : this._watch().catch(function () { /* told by the server's state */ })).then(() => { if (!this.gone) { clearTimeout(this._watching); this._watching = setTimeout(look, WATCH_MS); } });
    };
    this._watching = setTimeout(look, WATCH_MS);
    if (typeof document !== 'undefined' && document.addEventListener) { this._seen = function () { if (!document.hidden) look(); }; document.addEventListener('visibilitychange', this._seen); }
  }
  /** Starts a job of the lane "run": this page's own, never taken for another's. */
  async _begin(engine, method, args) {
    this._starting++;
    try { const id = await this.api.start(engine, method, args); this._mine.add(id); return id; } finally { this._starting--; }
  }

  // ---------------------------------------------------------------- the cluster (H5)
  async writeJob(steps) {
    const refused = await this._flush();
    if (refused.length) throw refused[0];
    const more = this.adapt.job ? this.adapt.job(this._context(), steps) || {} : {};
    const subjects = steps.map((s) => (this._ask(s) || { subject: null }).subject).filter(function (s, i, all) { return s !== null && all.indexOf(s) === i; });
    let r;
    try { r = await this.api.call('jobs', 'write', Object.assign({ layout: this.layoutId, subjects: subjects.length ? subjects : null, steps: steps, params: this._params(this.kit.state().params) }, more)); }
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
      j = await api.follow(await this._begin(how[0], how[1], how[2]), null, { stopped: () => this.gone });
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
    if (key === 'view') {
      this.store.view[this.layoutId] = value; this._more(); this._soon();
      if (value.opened) { this.store.seen[this.layoutId] = value.opened; writeTab(SEEN, this.store.folder, this.store.seen); }
      if (value.phase && value.phase !== this.view) { this.view = value.phase; if (this.onView && !this.gone) this.onView(value.phase); }
      return;
    }
    if (key === 'time') { Object.assign(this.store.time, value); this._soon(); return; }
    if (key === 'subj') { this.store.subj = value; this._change(value); return; }
    const call = key === 'route' ? ['set_route', { route: value }] : ['set_settings', { changes: {} }];
    if (key !== 'route') { call[1].changes[SETTING[key]] = value; this.settings = Object.assign({}, this.settings, call[1].changes); }
    if (key === 'layer') this._more();
    this.store.saving = this.store.saving.then(() => this.api.call('project', call[0], call[1])).catch((err) => { this._notice('Not saved with the project: ' + this.api.problemOf(err).line); });
    if (this.onSetting) this.onSetting(key, value);
  }
  /** The page turns to a view that its address now names. */
  showView(view) {
    const S = this.kit && !this.gone ? this.kit.state() : null;
    this.view = view;
    if (S && S.phase && S.phase !== view) this._patch({ phase: view });
  }
  _change(subj) { return this._turn(this._other(subj)); }
  async _other(subj) {
    const mine = ++this._opened;
    this.subj = subj;
    this._forget();
    this.data.host.refused = null;
    try {
      await this._flush();                       // what was changed for the last one is in the file, under its name
      if (this.gone || mine !== this._opened) return;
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
    clearTimeout(this._look); clearTimeout(this._watching);
    if (this._seen) document.removeEventListener('visibilitychange', this._seen);
    Object.keys(this._late).forEach((k) => { clearTimeout(this._late[k]); });
    Object.keys(this._live).forEach((id) => { clearTimeout(this._live[id].timer); this._letGo(this._live[id]); });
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
 *  the picture is wanted from}; another one now: "The result changed". panels: those it is made for (the arrays read are
 *  the ones the adapter names for them). `drawnFrom`: what was read; `lacking`: the steps of `steps` that the
 *  subject has and that have no record. */
export async function createStillHost(o) {
  const h = new Host(Object.assign({}, o, { still: true })), st = {};
  await h.open(o.subject === null ? undefined : o.subject);
  h.lacking = [];
  for (const s of h.steps) {
    if ((o.steps || []).indexOf(s.id) < 0 || h._ask(s.id) === null) continue;      // a node's picture reads no recording's step
    const v = await h._load(s.id), want = (o.digests || {})[s.id];
    if (want && (v === null || h.records[h._key()][s.id].digest !== want)) throw { name: 'The result changed', line: h._title({ layout: h.layoutId, step: s.id }), what: 'It was computed again after the list was made: look at the list again.' };
    if (v !== null) st[s.id] = { state: 'done', reasons: [] }; else h.lacking.push({ step: s.id, name: s.name });
  }
  h.states[h._key()] = st;
  h.drawnFrom = {};
  Object.keys(h.records[h._key()] || {}).forEach(function (s) { h.drawnFrom[h.layoutId + ':' + s] = h.records[h._key()][s].digest; });
  return h;
}
