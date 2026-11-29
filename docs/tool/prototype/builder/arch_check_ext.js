// node arch_check_ext.js : arch.js against arch_ref_ext.json, the real code on the search UI's whole domain.
const arch = require('./arch.js');
const ref = require('./arch_ref_ext.json');
let fails = 0, n = 0;
function need(cond, msg) { n++; if (!cond) { fails++; if (fails < 15) console.log('FAIL', msg); } }
const base = { d: 4, wm: 2, fam: 0, E: 16, fus: 0, pool: 1, drop: 0.1, K: 6, hf: 128, hl: 2, bins: 10, M: 5, D: 4 };
for (const r of ref.alloc) {
  const a = arch(Object.assign({}, base, { d: r.d, wm: r.wm }));
  need(JSON.stringify(a.sw) === JSON.stringify(r.sw) && JSON.stringify(a.sd) === JSON.stringify(r.sd),
       'alloc d=' + r.d + ' wm=' + r.wm + ' js ' + a.sw + '/' + a.sd + ' py ' + r.sw + '/' + r.sd);
}
for (const r of ref.real.concat(ref.formula)) {
  const a = arch(Object.assign({}, base, r));
  need(a.enc === r.enc, 'enc ' + JSON.stringify(r) + ' js ' + a.enc);
}
for (const r of ref.lengths) {
  const a = arch(Object.assign({}, base, { d: r.d, wm: r.wm, fam: r.fam }));
  need(JSON.stringify(a.lengths) === JSON.stringify(r.L), 'lengths ' + JSON.stringify(r) + ' js ' + a.lengths);
}
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks (' + ref.alloc.length + ' allocations, ' +
  ref.real.length + ' real counts, ' + ref.formula.length + ' formula counts, ' + ref.lengths.length + ' forward passes)');
process.exit(fails ? 1 : 0);
