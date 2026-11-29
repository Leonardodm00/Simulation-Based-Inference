// node ex_cover.js <Frame> <tours.json> : replay every tour (Do it for me + Next) and, at every step and in every layer,
// open every rendered explanation control on a copy of the state; record the ids opened, found or not, and the section
// labels per layer. Also list rendered rows (objects of a rendered list with a label and a value) that carry no
// explanation opener: settings shown with a value and without an explanation.
'use strict';
const H = require('./harness.js'); const fs = require('fs');
const [, , name, tf] = process.argv;
const fr = H.loadFrame(name); fr.needsThree = name === 'Builder';
const T = JSON.parse(fs.readFileSync(tf, 'utf8'));
const KEYS = { Main: ['tcDo', 'tcNext'], Builder: ['tvDo', 'tvNext'], Arms: ['coachDo', 'coachNext'], Preprocess: ['tDo', 'tNext'], Inspect: ['tDo', 'tNext'] }[name];
const L = ['guided', 'standard', 'expert', 'author'];
const WANT = { guided: 1, standard: 4, expert: 7, author: 9 };
const opened = {}, noEx = {}, short = new Set();
const EXRAW = /(\.|\{\{ )(ex|info|explain|exp|showEx|openEx)(\w*)? \}\}|ex\.[a-z0-9_]+ \}\}/;
function mk(props, st) { const c = H.makeComponent(fr, props); if (st) c.state = JSON.parse(JSON.stringify(st)); if (name === 'Inspect') c._hostExtra = { now: () => 1.7e12, setTimeout: () => 1, clearTimeout() {}, raf: () => 1, caf() {}, reduced: false }; return c; }
function rowsWithoutEx(v) {
  const seen = new Set();
  (function w(o, d, path) { if (!o || typeof o !== 'object' || seen.has(o) || d > 5) return; seen.add(o);
    if (Array.isArray(o)) { o.forEach((x, i) => w(x, d + 1, path)); return; }
    const hasLabel = typeof o.label === 'string' || typeof o.name === 'string';
    const hasVal = ['value', 'val', 'v', 'shown'].some(k => typeof o[k] === 'string' || typeof o[k] === 'number');
    const hasEx = Object.keys(o).some(k => /^(ex|info|explain|pick|go|open|sel|select)$/i.test(k) && typeof o[k] === 'function') || typeof o.pid === 'string' || typeof o.exId === 'string';
    if (hasLabel && hasVal && !hasEx) { const k = (o.label || o.name) + ' = ' + (o.value !== undefined ? o.value : o.val !== undefined ? o.val : o.v !== undefined ? o.v : o.shown); noEx[k.slice(0, 90)] = path; }
    Object.keys(o).forEach(k => w(o[k], d + 1, path + '.' + k)); })(v, 0, 'v');
}
const SEEN = new Set();
function probe(st, layer, tag) {
  const key = layer + JSON.stringify(st); if (SEEN.has(key)) return; SEEN.add(key);
  const c0 = mk({ layer }, Object.assign({}, st, { layer }));
  let v = c0.renderVals(); const R = H.render(fr.tree, v);
  rowsWithoutEx(v);
  const evs = R.events.map((e, i) => [e, i]).filter(([e]) => (EXRAW.test(e.raw || '') || /\.(ex|info|exp|explain|ix|pickEx|showEx)\b/.test(e.raw || '') || /explain|explanation/i.test(String(e.el.attrs['aria-label'] || '') + String(e.el.attrs.title || '')) || e.el.text === 'i' || (process.env.ALLPICK && /\.pick \}\}/.test(e.raw || ''))) && !/tour|coach/i.test(e.raw || ''));
  for (const [e, i] of evs) {
    const c = mk({ layer }, Object.assign({}, st, { layer })); global.__EX = [];
    let v2 = c.renderVals(); const R2 = H.render(fr.tree, v2); const e2 = R2.events[i]; if (!e2 || typeof e2.fn !== 'function') continue; global.__EX = [];
    try { e2.fn(H.fakeEvent(e2.el)); } catch (x) {}
    try { v2 = c.renderVals(); H.render(fr.tree, v2); } catch (x) {}
    (global.__EX || []).forEach(x => { if (!x.id) return; const k = x.id; opened[k] = opened[k] || { found: true, layers: {}, at: tag + ' ' + e2.raw };
      if (!x.found) opened[k].found = false; opened[k].layers[x.layer] = x.labels.length; if (x.found && x.labels.length < WANT[x.layer]) short.add(k + '@' + x.layer + ':' + x.labels.length); });
  }
}
for (const tour of T.tours) {
  const c = mk({ layer: 'guided' });
  let v = c.renderVals(); if (v.skip) v.skip(H.fakeEvent());
  if (name === 'Main') c._tourStart(tour.id); else c.setState({ tour: { id: tour.id, i: 0, at: c._tourSnap ? c._tourSnap() : undefined } });
  for (let i = 0; i < tour.steps.length; i++) {
    v = c.renderVals();
    if (tour.steps[i].action && typeof v[KEYS[0]] === 'function') { try { v[KEYS[0]](H.fakeEvent()); } catch (x) {} H.flush(2, 5); if (name === 'Inspect') { for (let k = 0; k < 200 && Object.keys(c._jobs()).length; k++) { c._hostExtra.now = ((n) => () => n)(1.7e12 + 1e7 * (k + 1)); c._tick(); } } }
    if (name === 'Builder' && tour.steps[i].action === 'played') c.setState({ playN: ((c.state || {}).playN || 0) + 1 });
    const st = Object.assign({}, c.state, { tour: null });
    for (const lay of L) probe(st, lay, tour.id + '#' + i);
    v = c.renderVals(); try { v[KEYS[1]](H.fakeEvent()); } catch (x) {} H.flush(1, 3);
    if (!c.state || !c.state.tour) break;
  }
}
const ids = Object.keys(opened).sort();
const notFound = ids.filter(k => !opened[k].found);
const missingLayer = ids.filter(k => L.some(l => !(l in opened[k].layers)));
fs.writeFileSync('out_excover_' + name + '.json', JSON.stringify({ opened, notFound, short: [...short], missingLayer, noEx }, null, 1));
console.log(JSON.stringify({ frame: name, idsOpened: ids.length, notFound, short: [...short].slice(0, 20), notOpenedInEveryLayer: missingLayer.slice(0, 20), rowsWithValueNoExplanation: Object.keys(noEx).length }));
