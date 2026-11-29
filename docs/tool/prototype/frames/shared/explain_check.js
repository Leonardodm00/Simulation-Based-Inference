// node explain_check.js [explain.json] : every id of explain_ids.json has every text of every layer, non-empty,
// no "{{", guided text without formula marks; unknown ids are reported.
const fs = require('fs'), ids = require('./explain_ids.json'), explainFor = require('./explain_rt.js');
const DB = JSON.parse(fs.readFileSync(process.argv[2] || '../texts/explain.json', 'utf8'));
let n = 0, fails = 0; function need(c, m) { n++; if (!c) { fails++; if (fails < 40) console.log('FAIL', m); } }
const all = [].concat(...Object.values(ids.groups));
need(new Set(all).size === all.length, 'ids unique');
all.forEach(id => { const p = DB.params[id]; need(!!p, id + ': missing'); if (!p) return;
  const str = (v, w) => need(typeof v === 'string' && v.trim().length >= 12 && v.indexOf('{{') < 0, id + '.' + w + ': empty or too short');
  need(typeof p.name === 'string' && p.name.length > 1, id + '.name'); need(typeof p.unit === 'string', id + '.unit (a string, may be empty)');
  str(p.guided, 'guided'); need(!/[_^]\{|=|\\/.test(p.guided || ''), id + '.guided: no formula in the guided text');
  ['interacts', 'changes', 'typical'].forEach(k => str((p.standard || {})[k], 'standard.' + k));
  ['math', 'range', 'code'].forEach(k => str((p.expert || {})[k], 'expert.' + k));
  ['bundle', 'match'].forEach(k => str((p.author || {})[k], 'author.' + k));
  const c = ids.layers.map(l => explainFor(DB, id, l).sections.length); need(c[0] === 1 && c[1] === 4 && c[2] === 7 && c[3] === 9, id + ': sections per layer ' + c); });
const NAMES = require('./names.json').arms;
need(JSON.stringify(DB.names) === JSON.stringify(NAMES), 'explain.json "names" equals names.json arms');
all.forEach(id => { const p = DB.params[id]; if (!p) return;   // visible fields: arm names only as tokens; no code identifiers, project names, decision IDs
  const vis = [p.name, p.guided].concat(Object.values(p.standard || {}), Object.values(p.author || {}), [(p.expert || {}).math]).join(' \n ');
  need(!/(^|[^@\w])A(1|2|5|25)(?![\w@])/.test(vis), id + ': an arm named literally (write @A1@, @A2@, @A5@)');
  need(!/S-A\d|Giulia|LindDUP|\bD-\d{2,3}\b/i.test(vis), id + ': an identifier, project name or decision ID in a visible field');
  const every = vis + ' \n ' + Object.values(p.expert || {}).join(' \n ');   // range and code are shown at the expert layer: no decision IDs or project names there either
  need(!/\bD-\d{2,3}\b|Giulia|LindDUP|S-A\d/i.test(every), id + ': a decision ID, project name or campaign identifier in a shown field (expert.range / expert.code included)');
  ids.layers.forEach(l => explainFor(DB, id, l).sections.forEach(x => need(x.text.indexOf('@') < 0, id + ': an unfilled token at ' + l))); });
Object.keys(DB.params).forEach(id => need(all.indexOf(id) >= 0, id + ': not in explain_ids.json'));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n); process.exit(fails ? 1 : 0);
