/* figures.js -- the figures of an export, drawn off the page by the layouts' own drawing functions (specs/SPEC.md
 * 96.6; ruling P13 of wave E3, U3 of wave S: each panel in its standard view), for the front page's Summary (block 103).
 *
 * panels({api, source, names, subject, layouts, stepless})
 *     -> {layout: [{id, title, step}]} of the layouts that have a page (and, for a layout of recordings, a
 *     recording): the argument `panels` of export.plan. The step of a
 *     panel fed by several is the last of them in the run's order; a panel drawn from no step is left out,
 *     because the plan has no place for it (exporting.py: a figure belongs to a record); with stepless: true it is listed
 *     with step null. drawFigures draws one all the same when a plan names it, its digests {}. No page's data is asked for.
 *     layouts: only these are asked for (an export's `contents`), else all: the page of a layout that is not built is a 404,
 *     which the browser writes into the console.
 * drawFigures({api, plan, source, names, onProgress, cancelled})
 *     -> {upload, sent, missing: [{name, line}]}: the pictures plan.figures asks for ({name, layout, subject, panel,
 *     digests}), one at a time, each uploaded with the digest of every record it was drawn from. A digest that is not the
 *     plan's stops everything ("The result changed"): the plan is no longer what the project holds.
 *     cancelled() is asked before each figure; when true, {upload, sent, missing, cancelled: true}.
 *     What a panel draws besides (its `reads`, a list of steps) is read too; one of them without a result does not stop the
 *     picture: a line under it says so. The panel's live data (kit_host.js) is awaited; refused, the picture is missing with
 *     that line. The arrays read are those the page's adapter names for the panels of the plan.
 *   source(layout) -> a promise of the page's text, or null when it has none (pageSource(url) of the shell)
 *
 * A picture is SIZE at SCALE pixels per CSS pixel, on the palette's surface, with the project's palette and layer, and
 * otherwise as the panel stands when a page is opened for the first time.
 *
 * Pure ASCII, LF only.
 */

import { instantiate, adapterOf } from '../runtime.js';
import { createStillHost, newStore, NO_RECORDING, PICTURE } from './kit_host.js';

export const SIZE = PICTURE;
export const SCALE = 2;
const LAYOUTS = ['processing', 'dynamics', 'diagnostics', 'posteriors', 'embeddings'];
const NOTE_H = 22, NOTE_FONT = '12px Lato, sans-serif', NOTE_X = 10;      // CSS px: the line under a picture that lacks something
const FONTS = ['400 12px Lato', '700 12px Lato', '400 12px "JetBrains Mono"'];

/** The steps whose results a panel's drawing may read: its own, those that feed it, and what they need. */
export function stepsOf(L, panel) {
  const out = {}, add = function (id) {
    const s = L.steps.filter(function (q) { return q.id === id; })[0];
    if (!s || out[id]) return;
    out[id] = true;
    (s.needs || []).forEach(add);
  };
  (panel.step ? [panel.step] : panel.feeds || []).forEach(add);
  return L.steps.map(function (s) { return s.id; }).filter(function (id) { return out[id]; });
}
function panelsOf(L) {
  const order = L.steps.map(function (s) { return s.id; });
  return L.panels.map(function (p) {
    const from = p.step ? [p.step] : (p.feeds || []).slice().sort(function (a, b) { return order.indexOf(a) - order.indexOf(b); });
    return { id: p.id, title: p.title, step: from[from.length - 1] || null };
  });
}

/** The line under a picture of `panel` when some of what it `reads` has no result; '' when nothing lacks. */
export function lackingLine(panel, lacking) {
  const names = lacking.filter(function (q) { return (panel.reads || []).indexOf(q.step) >= 0; }).map(function (q) { return q.name; });
  return names.length ? 'Drawn without ' + names.join(', ') + ': not run' : '';
}
// the picture with `line` under it, in the page's own colours
function withLine(canvas, line, C) {
  const out = document.createElement('canvas'), c = out.getContext('2d');
  out.width = canvas.width; out.height = canvas.height + NOTE_H * SCALE;
  c.fillStyle = C.surface; c.fillRect(0, 0, out.width, out.height);
  c.drawImage(canvas, 0, 0);
  c.setTransform(SCALE, 0, 0, SCALE, 0, 0);
  c.font = NOTE_FONT; c.fillStyle = C.muted; c.textBaseline = 'middle';
  c.fillText(line, NOTE_X, canvas.height / SCALE + NOTE_H / 2);
  canvas.width = canvas.height = 0;
  return out;
}

// one layout's page as it opens for `subject` with the records of `steps`: {host, page}; null without a page
async function still(o, layout, subject, steps, digests, store, panels, bare) {
  const text = await o.source(layout);
  if (text === null) return null;
  const host = await createStillHost({ api: o.api, layout: layout, adapt: adapterOf(text), store: store, names: o.names, subject: subject, steps: steps, digests: digests, panels: panels, bare: bare });
  return { host: host, page: instantiate(text, {}, { KIT_HOST: host }) };
}

export async function panels(o) {
  const out = {}, store = newStore(o.api);
  for (const layout of LAYOUTS.filter(function (l) { return !o.layouts || o.layouts.indexOf(l) >= 0; })) {
    const q = await still(o, layout, o.subject === undefined ? null : o.subject, [], {}, store, null, true)
      .catch(function (err) { if (err && err.name === NO_RECORDING) return null; throw err; });      // a project of a model alone: no figure of a recording to list
    if (q) out[layout] = panelsOf(q.host.L).filter(function (p) { return o.stepless || p.step; });
  }
  return out;
}

function png(canvas) {
  return new Promise(function (ok, no) { canvas.toBlob(function (b) { if (b) ok(b); else no(new Error('the browser made no PNG of the picture')); }, 'image/png'); });
}

export async function drawFigures(o) {
  const api = o.api, figures = o.plan.figures, store = newStore(api), layouts = {}, missing = [];
  let sent = 0, last = null;
  if (typeof document !== 'undefined' && document.fonts) {
    await Promise.all(FONTS.map(function (f) { return document.fonts.load(f); }));
    await document.fonts.ready;
  }
  const upload = await api.newUpload();
  for (let i = 0; i < figures.length; i++) {
    const f = figures[i];
    if (o.cancelled && o.cancelled()) return { upload: upload, sent: sent, missing: missing, cancelled: true };
    if (o.onProgress) o.onProgress({ done: i, total: figures.length, name: f.name });
    const digests = {};
    Object.keys(f.digests).forEach(function (k) { const at = k.indexOf(':'); if (k.slice(0, at) === f.layout) digests[k.slice(at + 1)] = f.digests[k]; });
    try {
      if (!(f.layout in layouts)) { const q = await still(o, f.layout, f.subject, [], {}, store, null, true); layouts[f.layout] = q && q.host.L; }
      const L = layouts[f.layout], panel = L && L.panels.filter(function (p) { return p.id === f.panel; })[0];
      if (!L) { missing.push({ name: f.name, line: 'this layout has no page yet' }); continue; }
      if (!panel) { missing.push({ name: f.name, line: 'the layout has no panel "' + f.panel + '"' }); continue; }
      const steps = stepsOf(L, panel);
      Object.keys(digests).concat(panel.reads || []).forEach(function (s) { if (steps.indexOf(s) < 0) steps.push(s); });
      const key = JSON.stringify([f.layout, f.subject, steps, digests]);
      if (!last || last.key !== key) last = Object.assign({ key: key }, await still(o, f.layout, f.subject, steps, digests, store,
        figures.filter(function (g) { return g.layout === f.layout && g.subject === f.subject; }).map(function (g) { return g.panel; })));
      await last.host.settle(f.panel);
      let canvas = last.page.kitFigure(f.panel, { w: SIZE.w, h: SIZE.h, scale: SCALE });
      if (!canvas) { missing.push({ name: f.name, line: steps.length ? 'its step has no result' : 'it has nothing to draw' }); continue; }
      const line = lackingLine(panel, last.host.lacking);
      if (line) canvas = withLine(canvas, line, last.host.kit.state().C);
      const bytes = await png(canvas);
      canvas.width = canvas.height = 0;                    // its memory is given back now, not at the next collection
      await api.putUpload(upload, f.name, bytes, last.host.drawnFrom);
      sent++;
    } catch (err) {
      const p = api.problemOf(err);
      // the project changed, or the server is gone: nothing that follows could be right
      if (p.name === 'The result changed' || (err && (err.status === 0 || err.status === 401 || err.error === 'another project'))) throw Object.assign({ upload: upload }, p);
      missing.push({ name: f.name, line: p.line });
    }
  }
  if (o.onProgress) o.onProgress({ done: figures.length, total: figures.length, name: null });
  return { upload: upload, sent: sent, missing: missing };
}
