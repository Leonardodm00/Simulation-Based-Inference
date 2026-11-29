// Shared runtime for the explanations (D-202).  explainFor(DB, id, layer) -> the sections to show at that layer.
// Every layer shows an explanation; detail is cumulative: guided < standard < expert < author.
// DB = texts/explain.json: { params: { id: { name, unit, guided, standard: {interacts, changes, typical},
//      expert: {math, range, code}, author: {bundle, match} } } }.  Texts may carry _{sub} and ^{sup}.
function explainFor(DB, id, layer) {
  var p = DB && DB.params && DB.params[id], L = ['guided', 'standard', 'expert', 'author'], k = L.indexOf(layer);
  if (k < 0) k = 0;
  if (!p) return { found: false, name: id, unit: '', sections: [{ label: 'What it does', text: 'No explanation is written for this setting yet.' }] };
  var N = (DB && DB.names) || {};   // arm names are written @A1@, @A2@, @A5@ in the texts and filled from the names table (D-203)
  function nm(t) { return typeof t === 'string' ? t.replace(/@(A\d+)@/g, function (m, a) { return N[a] || a; }) : t; }
  var s = [{ label: 'What it does', text: p.guided }];
  if (k >= 1) s.push({ label: 'Works together with', text: p.standard.interacts }, { label: 'What it changes', text: p.standard.changes }, { label: 'Typical values', text: p.standard.typical });
  if (k >= 2) s.push({ label: 'In formulas', text: p.expert.math }, { label: 'Range in the code', text: p.expert.range }, { label: 'Where the code reads it', text: p.expert.code });
  if (k >= 3) s.push({ label: 'In the bundle', text: p.author.bundle }, { label: 'Must match', text: p.author.match });
  return { found: true, name: nm(p.name), unit: p.unit || '', sections: s.filter(function (x) { return x.text; }).map(function (x) { return { label: x.label, text: nm(x.text) }; }) };
}
if (typeof module !== 'undefined') module.exports = explainFor;
