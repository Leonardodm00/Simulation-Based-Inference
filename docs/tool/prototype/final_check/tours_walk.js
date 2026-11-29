// node tours_walk.js <Frame> <toursFile> [propsJSON] : walk every tour by its actions, at each starting layer.
// Per step: target rendered (before and after the action), the card shows "i of n" and the step's text at the current
// layer, a step with a predicate does not advance on Next before its action, the action makes it pass, the end is reached.
'use strict';
const H = require('./harness.js');
const fs = require('fs');
const [, , name, tfile, pj] = process.argv; const props = pj ? JSON.parse(pj) : {};
const fr = H.loadFrame(name); fr.needsThree = name === 'Builder';
const T = JSON.parse(fs.readFileSync(tfile, 'utf8'));
const KEYS = { Main: ['tcDo', 'tcNext', 'tcEnd'], Builder: ['tvDo', 'tvNext', 'tvEnd'], Arms: ['coachDo', 'coachNext', 'coachEnd'], Preprocess: ['tDo', 'tNext', 'tEnd'], Inspect: ['tDo', 'tNext', 'tEnd'], PrepBench: ['tDo', 'tNext', 'tEnd'] }[name];
const FORBID = /S-A\d|Giulia|LindDUP|\bD-\d{2,3}\b/;
const L = ['guided', 'standard', 'expert', 'author'];
const assisted = []; const issues = []; let nSteps = 0, nChecks = 0;
const markupTargets = new Set(); (fr.markup.match(/data-tour="[^"]*"/g) || []).forEach(x => markupTargets.add(x.slice(11, -1)));
const dynTargets = (fr.markup.match(/data-tour="\{\{[^"]*"/g) || []);
function norm(s) { return String(s).replace(/_\{([^}]*)\}|\^\{([^}]*)\}/g, '$1$2').replace(/[\s ]+/g, ''); }
function rv(c) { const v = c.renderVals(); return { v, R: H.render(fr.tree, v) }; }
function findStarter(v, title) {
  let hit = null; const seen = new Set();
  (function w(o, d) { if (!o || typeof o !== 'object' || seen.has(o) || d > 4 || hit) return; seen.add(o);
    if (o.title === title || o.title === title.replace(/@(A\d)@/g, '$1')) { for (const k of ['pick', 'start', 'go', 'open', 'run']) if (typeof o[k] === 'function') { hit = o[k]; return; } }
    (Array.isArray(o) ? o : Object.values(o)).forEach(x => w(x, d + 1)); })(v, 0);
  return hit;
}
function layerOf(c) { const s = c.state || {}; return s.layer || c.props.layer || (name === 'Builder' ? 'expert' : 'guided'); }
const visited = new Set();
for (const tour of T.tours) {
  if (!tour.title || !tour.steps || !tour.steps.length) issues.push(tour.id + ': no title or steps');
  tour.steps.forEach((s, i) => { if (!s.title) issues.push(tour.id + '#' + i + ' no title'); L.forEach(l => { if (!s.text || typeof s.text !== 'object' || !s.text[l]) issues.push(tour.id + '#' + i + ' no ' + l + ' text'); });
    if (!markupTargets.has(s.target)) visited.add('(dyn)' + s.target); else visited.add(s.target);
    [s.title, ...Object.values(s.text || {})].forEach(t => { if (FORBID.test(t)) issues.push(tour.id + '#' + i + ' forbidden name in text: ' + t.match(FORBID)[0]); }); });
  for (const L0 of L) {
    H.clearQueues(); global.__EX = [];
    const c = H.makeComponent(fr, Object.assign({}, props, { layer: L0 }));
    if (name === 'Inspect' || name === 'PrepBench') { global.__now = 1.7e12; global.__Q = []; c._hostExtra = { now: () => global.__now, setTimeout: (f) => { global.__Q.push(f); return 1; }, clearTimeout: () => {}, raf: (f) => 1, caf: () => {}, reduced: false, timer: { set: (f) => { global.__Q.push(f); return 1; }, clear: () => {} } }; }
    const settle = () => { if (name !== 'Inspect' && name !== 'PrepBench') return; for (let k = 0; k < 4000 && (global.__Q.length || (c._jobs ? Object.keys(c._jobs()).length : 0)); k++) { global.__now += 30; const q = global.__Q; global.__Q = []; q.forEach(f => { try { f(); } catch (e) {} }); } };
    let { v, R } = rv(c);
    Object.keys(v).forEach(k => { if (/^set[A-Z]/.test(k) && typeof v[k] === 'function') try { v[k](H.mkEl('canvas', 1200, 700)); } catch (e) {} });
    if (c.componentDidMount) try { c.componentDidMount(); } catch (e) {}
    ({ v, R } = rv(c));
    let start = name === 'Main' ? (() => c._tourStart(tour.id)) : findStarter(v, tour.title);
    if (!start) { // maybe needs the menu opened
      for (const k of ['toggleTours', 'tourMenu', 'tutToggle', 'toggleMenu', 'tMenu', 'tours']) if (typeof v[k] === 'function') { v[k](H.fakeEvent()); ({ v, R } = rv(c)); start = findStarter(v, tour.title); if (start) break; }
    }
    if (!start) { issues.push(tour.id + ' [' + L0 + ']: no way to start it found'); break; }
    if (name === 'Main') { if (typeof v.skip === 'function') v.skip(H.fakeEvent()); ({ v, R } = rv(c)); }
    start(H.fakeEvent()); H.flush(2, 5); settle();
    let guard = 0, i = 0;
    while (guard++ < 200) {
      ({ v, R } = rv(c)); if (c.componentDidUpdate) try { c.componentDidUpdate({}, {}); } catch (e) {}
      ({ v, R } = rv(c));
      const st = (c.state || {}).tour; if (!st) { if (i < tour.steps.length) issues.push(tour.id + ' [' + L0 + ']: tour ended early at step ' + i); break; }
      if (st.i !== i) { issues.push(tour.id + ' [' + L0 + ']: at step ' + st.i + ' expected ' + i); i = st.i; }
      const step = tour.steps[i]; nSteps++;
      const unres = [...R.unresolved]; if (unres.length) issues.push(tour.id + '#' + i + ' [' + L0 + '] unresolved: ' + unres.join(','));
      const allText = norm(R.texts.map(x => x.t).join(''));
      nChecks++; if (!allText.includes(norm((i + 1) + ' of ' + tour.steps.length))) issues.push(tour.id + '#' + i + ' [' + L0 + '] card count not shown');
      const lay = layerOf(c);
      const want = step.text[lay] || step.text.guided;
      nChecks++; if (!String(want).split(/@\w+@/).every(piece => norm(piece).length < 4 || allText.includes(norm(piece)))) issues.push(tour.id + '#' + i + ' [' + L0 + '->' + lay + '] step text of the layer not rendered');
      nChecks++; if (!R.tours.has(step.target)) issues.push(tour.id + '#' + i + ' [' + L0 + '] target "' + step.target + '" not rendered on entering the step');
      if (step.expect) {
        // Next before the action must not advance
        const before = JSON.stringify(c.state.tour);
        const nextShown = R.events.some(e => e.raw && e.raw.includes('{{ ' + KEYS[1] + ' }}') && e.el.attrs['aria-disabled'] !== true && e.el.attrs['aria-disabled'] !== 'true' && e.el.attrs.disabled !== true && e.el.attrs.disabled !== 'true');
        if (nextShown && typeof v[KEYS[1]] === 'function') v[KEYS[1]](H.fakeEvent()); H.flush(1, 3);
        nChecks++;
        if (JSON.stringify((c.state || {}).tour) !== before) {
          // could be that the predicate already holds (e.g. after a previous layer)
          issues.push(tour.id + '#' + i + ' [' + L0 + '] predicate step "' + step.expect + '" passed by Next before its action');
          i = ((c.state || {}).tour || { i: i + 1 }).i; if (!(c.state || {}).tour) break; continue;
        }
        if (step.action) {
          ({ v, R } = rv(c));
          if (typeof v[KEYS[0]] !== 'function') issues.push(tour.id + '#' + i + ' no Do-it function');
          else { const doShown = R.events.some(e => e.raw && e.raw.includes(KEYS[0])); if (!doShown) issues.push(tour.id + '#' + i + ' [' + L0 + '] "Do it for me" not rendered on a step with action');
            v[KEYS[0]](H.fakeEvent()); H.flush(3, 10); settle();
            if (name === 'Builder' && step.action === 'played' && !c._eng) { c.setState({ playN: ((c.state || {}).playN || 0) + 1 }); assisted.push(tour.id + '#' + i + ' played (no WebGL engine in node: playN incremented by the harness)'); } }
        } else issues.push(tour.id + '#' + i + ' expect without action (user must act; harness cannot)');
      } else if (step.action) { ({ v } = rv(c)); if (typeof v[KEYS[0]] === 'function') { v[KEYS[0]](H.fakeEvent()); H.flush(3, 10); settle(); } }
      ({ v, R } = rv(c)); if (c.componentDidUpdate) try { c.componentDidUpdate({}, {}); } catch (e) {}
      ({ v, R } = rv(c));
      R.texts.forEach(x => { const m = FORBID.exec(x.t); if (m && !(/^\s*\{/.test(x.t))) issues.push(tour.id + '#' + i + ' forbidden rendered: ' + x.t.slice(Math.max(0, m.index - 40), m.index + 30)); });
      nChecks++; if (!R.tours.has(step.target)) issues.push(tour.id + '#' + i + ' [' + L0 + '] target "' + step.target + '" not rendered after the action');
      const before2 = JSON.stringify(c.state.tour);
      if (i === tour.steps.length - 1) { // last: Next/End finishes
        v[KEYS[1]](H.fakeEvent()); H.flush(1, 3);
        const t2 = (c.state || {}).tour;
        if (t2 && JSON.stringify(t2) === before2) { v[KEYS[2]](H.fakeEvent()); }
        if (step.expect && (c.state || {}).tour && JSON.stringify(c.state.tour) === before2) issues.push(tour.id + '#' + i + ' last step could not be finished');
        i++; break;
      }
      if (!R.events.some(e => e.raw && e.raw.includes('{{ ' + KEYS[1] + ' }}'))) issues.push(tour.id + '#' + i + ' [' + L0 + '] Next not rendered after the action');
      v[KEYS[1]](H.fakeEvent()); H.flush(2, 5);
      const after = (c.state || {}).tour;
      nChecks++;
      if (!after || after.i !== i + 1) { issues.push(tour.id + '#' + i + ' [' + L0 + '] Next did not advance after the action (predicate ' + step.expect + ' false?) state.tour=' + JSON.stringify(after).slice(0, 80)); break; }
      i++;
    }
    if (i < tour.steps.length) issues.push(tour.id + ' [' + L0 + '] did not reach its end (stopped at ' + i + ' of ' + tour.steps.length + ')');
    const exNotFound = global.__EX.filter(e => !e.found && e.id).map(e => e.id); if (exNotFound.length) issues.push(tour.id + ' [' + L0 + '] explanation not found: ' + [...new Set(exNotFound)].join(','));
  }
}
const markupList = [...markupTargets].sort();
const notVisited = markupList.filter(t => !visited.has(t));
const res = { frame: name, tours: T.tours.length, steps: T.tours.reduce((a, t) => a + t.steps.length, 0), stepVisits: nSteps, checks: nChecks, issues: [...new Set(issues)], assisted: [...new Set(assisted)], markupTargets: markupList.length, dynamicTargetHoles: dynTargets.length, targetsNotInMarkup: [...visited].filter(x => x.startsWith('(dyn)')), markupTargetsNeverVisited: notVisited, errors: [...new Set(H.flush.errors)].slice(0, 5) };
fs.writeFileSync('/home/claude/work/final_check/out_tours_' + name + (pj ? '_' + Object.values(props).join('_') : '') + '.json', JSON.stringify(res, null, 1));
console.log(JSON.stringify({ frame: name, props, tours: res.tours, steps: res.steps, visits: nSteps, checks: nChecks, issues: res.issues.length, targetsNotInMarkup: res.targetsNotInMarkup.length, neverVisited: notVisited.length }));
