/* front_model.js -- the front page's state from the server's answers (specs/SPEC.md block 97, 97.5), for block 103.
 *
 * Pure functions: no request is made here and no word is invented (the lines are the front page's frame's,
 * docs/tool/prototype/viewer/gen3.py, or the SPEC's; where neither has one, the line is '').
 *
 *   frontModel({project, entries, model, states, search, jobs, workflow})
 *     project   project.describe() (with its listing), or null: no project is open
 *     entries   results.entries()
 *     model     what tells that a model is loaded: an answer about it, or null; left out: project.model.found
 *     states    {layout: <layout>.states(the recording shown)}, any layout left out
 *     search    builder.read_search(), or null
 *     jobs      GET /api/jobs, or its list
 *     workflow  'infer' | 'full' (default) | 'diag' | 'prepro': the frame's; it says whether the networks are waited for
 *               from the Run step or from the model file chosen in Results
 *   -> {project: {name, folder} | null, steps: [{id, state, line, blockedBy, substeps: [{id, state, done?, of?}]}]}
 *   All six steps, in the frame's order; the page shows those of its workflow. A substep's id is its name in the frame (the
 *   key of its icon there). state: a key of names.json "states". done, of: how many of the recordings have the record.
 *   The step's state follows from its substeps as in the frame; a stale one makes it stale, a running one running.
 *
 *   readRecent(store), addRecent({name, folder}, store), removeRecent(folder, store), setRecentFound(folder, found, store)
 *     -> [{name, folder, found}], the last opened first, at most RECENT_MAX.
 *
 * Pure ASCII, LF only.
 */

export const STEPS = ['proc', 'sim', 'arch', 'run', 'results', 'summary'];
const WITH_RUN = { full: true };                                       // the workflows that hold the Run step (the frame's WF)
/** Processing's substeps that rest on records: [the frame's name, the records' steps (sbitool.processing.STEPS)]. */
export const PROC = [['Detection', ['det']], ['Regions', ['win']], ['Preprocessing', ['filt', 'ref']]];
/** The Results step's layouts: [the frame's name, the layout, its steps' ids]. Not here: Posteriors' node steps (a node is
 *  made on demand, it is no recording's) and its "ppc", which the engine refuses until block 92. */
export const RESULTS = [
  ['Network diagnostics', 'diagnostics', ['heldout', 'coverage', 'sbc', 'tarp', 'recovery', 'contraction', 'local', 'logprob', 'spectrum', 'embedding', 'info', 'replicate']],
  ['Posteriors', 'posteriors', ['windows', 'draws', 'gate', 'summaries', 'local']],
  ['Embeddings', 'embeddings', ['load', 'test', 'witness', 'nullmap', 'nbrs']]];
export const LINES = {
  procNone: 'Not set: add the sources of the recordings here.',
  simNone: 'Not set: add the sources of the simulations here.',
  archDefaults: 'The search\u2019s ranges are the defaults: review them in the model builder before the dry runs.',
  archModel: 'Open it to look at the loaded model.',
  archBlocked: 'Choose the model file in the Results step first.',
  run: 'The search and the training are started on the cluster by hand',
  resultsRun: 'The networks are trained by the Run step\u2019s whole chain.',
  resultsModel: 'Not set: choose the model file here; the three layouts then open.',
  summaryReady: 'Ready: the networks, their results and the settings on one page, to export.',
  summaryBlocked: 'It gathers the results, which need the networks.'
};
const NOT_FOUND = 'not found';

/** The step's state from its substeps' (the frame's fromSub, with the states the frame has no case of put first). */
export function stepState(subs) {
  const has = function (s) { return subs.some(function (q) { return q.state === s; }); };
  if (subs[0].state === 'blocked') return 'blocked';
  if (has('running')) return 'running';
  if (has('waiting')) return 'waiting';
  if (has('stale')) return 'stale';
  if (has('flagged')) return 'flagged';
  return subs.every(function (q) { return q.state === 'done'; }) ? 'done' : 'notrun';
}

function sub(id, state, more) { return Object.assign({ id: id, state: state }, more || {}); }
function all(names, state) { return names.map(function (n) { return sub(n, state); }); }
function step(id, subs, line, by) { const state = stepState(subs); return { id: id, state: state, line: line, blockedBy: state === 'blocked' ? by || null : null, substeps: subs }; }
function labels(list) { return list.map(function (q) { return q.label; }).join(', '); }

/** {"layout|step": the set of the subjects with a readable record}; a subject of a source no longer in the project is left
 *  out; the diagnostics' subject is null (the model's). */
function recorded(entries, sources) {
  const known = {}, out = {};
  sources.forEach(function (s) { known[s.label] = true; });
  (entries || []).forEach(function (e) {
    if (!e.valid || (e.subject != null && !known[String(e.subject).split('/')[0]])) return;
    const k = e.layout + '|' + e.step;
    (out[k] = out[k] || new Set()).add(e.subject == null ? '' : e.subject);
  });
  return out;
}

/** The jobs' word on a layout's steps: 'running', 'waiting' (queued) or null. */
function active(jobs, layout, steps) {
  const list = Array.isArray(jobs) ? jobs : (jobs && jobs.jobs) || [];
  const of = function (state) { return list.some(function (j) { return j.state === state && j.about && j.about.layout === layout && steps.indexOf(j.about.step) >= 0; }); };
  return of('running') ? 'running' : of('queued') ? 'waiting' : null;
}

/** One substep that rests on the records of `steps` of `layout`, for `n` recordings (n null: the model's own records). */
function onRecords(id, layout, steps, n, rec, states, jobs) {
  const sets = steps.map(function (s) { return rec[layout + '|' + s] || new Set(); });
  const have = Array.from(sets[0]).filter(function (x) { return sets.every(function (q) { return q.has(x); }); }).length;
  const of = n == null ? 1 : n, done = Math.min(have, of), now = (states || {})[layout] || {};
  const stale = steps.some(function (s) { return now[s] && now[s].state === 'stale'; });
  const state = active(jobs, layout, steps) || (stale ? 'stale' : of > 0 && done === of ? 'done' : 'notrun');
  return sub(id, state, n == null ? null : { done: done, of: n });
}

export function frontModel(a) {
  const P = a.project;
  if (!P) return { project: null, steps: [] };
  const recs = P.sources.recordings, sims = P.sources.simulations, jobs = a.jobs, states = a.states;
  const withRun = !!WITH_RUN[a.workflow || 'full'];
  const model = a.model === undefined ? !!(P.model && P.model.found) : !!a.model && a.model.found !== false;
  const rec = recorded(a.entries, recs), n = recs.reduce(function (s, q) { return s + (q.n_recordings || 0); }, 0);

  // Processing: the recordings found, then one record of each kind for every recording
  let proc;
  if (!n) {
    const bad = recs.filter(function (q) { return !q.found || q.problem; })[0];
    proc = step('proc', [sub('Recording', 'notrun')].concat(all(PROC.map(function (q) { return q[0]; }), 'blocked')),
      !recs.length ? LINES.procNone : bad ? bad.label + ': ' + (bad.found ? bad.problem : NOT_FOUND) : '0 recordings');
  } else {
    const subs = PROC.map(function (q) { return onRecords(q[0], 'processing', q[1], n, rec, states, jobs); });
    const open = subs.filter(function (q) { return q.done < q.of; })[0];
    proc = step('proc', [sub('Recording', 'done')].concat(subs), open ? open.id + ': ' + open.done + ' of ' + open.of
      : recs.length + (recs.length === 1 ? ' source (' : ' sources (') + labels(recs) + ') processed with the same settings.');
  }
  const processed = Array.from(rec['processing|det'] || []).some(function (x) {
    return PROC.every(function (q) { return q[1].every(function (s) { return (rec['processing|' + s] || new Set()).has(x); }); }); });

  // Simulation: its sources found
  const lost = sims.filter(function (q) { return !q.found; })[0], simOn = sims.length > 0 && !lost;
  const sim = step('sim', [sub('Folder', simOn ? 'done' : 'notrun'), sub('Listing', simOn ? 'done' : 'blocked')],
    !sims.length ? LINES.simNone : lost ? lost.label + ': ' + NOT_FOUND
      : 'The simulations are named and listed: ' + sims.length + (sims.length === 1 ? ' bank (' : ' banks (') + labels(sims) + ').');

  // Architecture: the search saved in the project, or a model loaded
  const RANGES = ['Ranges', 'GP\u2019s search', 'Training'], NETS = ['Encoder', 'Flow'];
  const arch = withRun && a.search ? step('arch', all(RANGES, 'done'), '')
    : model ? step('arch', all(NETS, 'done'), LINES.archModel)
      : withRun ? step('arch', [sub(RANGES[0], 'flagged'), sub(RANGES[1], 'notrun'), sub(RANGES[2], 'notrun')], LINES.archDefaults)
        : step('arch', all(NETS, 'blocked'), LINES.archBlocked, 'results');

  // Run: nothing of it is behind the tool in this step of the application (P9)
  const run = step('run', all(['Route', 'Smoke tests', 'Dry runs', 'Whole chain'], 'notrun'), LINES.run);

  // Results: the diagnostics need the networks; the posteriors and the embeddings a processed recording as well
  const res = RESULTS.map(function (q, i) {
    if (!model || (i > 0 && !processed)) return sub(q[0], 'blocked');
    return onRecords(q[0], q[1], q[2], q[1] === 'diagnostics' ? null : n, rec, states, jobs); });
  const results = step('results', res, model ? 'The networks are there: open the diagnostics' + (processed ? ', the posteriors or the embeddings.'
    : '; the posteriors and the embeddings wait for a processed recording.') : withRun ? LINES.resultsRun : LINES.resultsModel, withRun ? 'run' : null);

  // Summary: blocked until one result of the three layouts exists
  const any = model && RESULTS.some(function (q) { return Object.keys(rec).some(function (k) { return k.indexOf(q[1] + '|') === 0; }); });
  const summary = any ? step('summary', [sub('Networks', 'done'), sub('Results', results.state === 'done' ? 'done' : 'notrun'), sub('Export', 'notrun')], LINES.summaryReady)
    : step('summary', all(['Networks', 'Results', 'Export'], 'blocked'), LINES.summaryBlocked, 'results');

  return { project: { name: P.name, folder: P.folder }, steps: [proc, sim, arch, run, results, summary] };
}

// ------------------------------------------------------------------ the projects opened last
export const RECENT_KEY = 'sbitool.recent', RECENT_MAX = 8;
function storage(store) { if (store !== undefined) return store; try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (e) { return null; } }
function save(list, store) { const s = storage(store); try { if (s) s.setItem(RECENT_KEY, JSON.stringify(list)); } catch (e) { /* storage refused: nothing kept */ } return list; }

export function readRecent(store) {
  let v = null;
  try { const s = storage(store); v = s ? JSON.parse(s.getItem(RECENT_KEY)) : null; } catch (e) { v = null; }
  return (Array.isArray(v) ? v : []).filter(function (q) { return q && typeof q.name === 'string' && typeof q.folder === 'string'; })
    .map(function (q) { return { name: q.name, folder: q.folder, found: q.found !== false }; }).slice(0, RECENT_MAX);
}
export function addRecent(q, store) {
  const rest = readRecent(store).filter(function (r) { return r.folder !== q.folder; });
  return save([{ name: q.name, folder: q.folder, found: true }].concat(rest).slice(0, RECENT_MAX), store);
}
export function removeRecent(folder, store) { return save(readRecent(store).filter(function (r) { return r.folder !== folder; }), store); }
/** Marks an entry whose folder is gone (found false: the page says "not found"); it stays until it is removed. */
export function setRecentFound(folder, found, store) {
  return save(readRecent(store).map(function (r) { return r.folder === folder ? Object.assign(r, { found: !!found }) : r; }), store);
}
