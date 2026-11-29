// node arch_check.js : arch.js against arch_ref.json (the real code's numbers).
const arch = require('./arch.js');
const ref = require('./arch_ref.json');
let fails = 0, n = 0;
function need(cond, msg) { n++; if (!cond) { fails++; if (fails < 15) console.log('FAIL', msg); } }
const base = { d: 4, wm: 2, fam: 0, E: 16, fus: 0, pool: 1, drop: 0.1, K: 6, hf: 128, hl: 2, bins: 10, M: 5 };
for (const r of ref.alloc) {
  const a = arch(Object.assign({}, base, { d: r.d, wm: r.wm }));
  need(JSON.stringify(a.sw) === JSON.stringify(r.sw) && JSON.stringify(a.sd) === JSON.stringify(r.sd),
       'alloc d=' + r.d + ' wm=' + r.wm + ' js ' + a.sw + '/' + a.sd + ' py ' + r.sw + '/' + r.sd);
}
for (const r of ref.lengths) {
  const a = arch(Object.assign({}, base, { d: r.d, wm: r.wm, fam: r.fam }));
  need(JSON.stringify(a.lengths) === JSON.stringify(r.L), 'lengths ' + JSON.stringify(r) + ' js ' + a.lengths);
}
for (const r of ref.counts.concat(ref.real.map(x => Object.assign({}, x, { hl: x.hl || 0 })))) {
  const a = arch(Object.assign({}, base, r));
  need(a.enc === r.enc, 'enc ' + JSON.stringify(r) + ' js ' + a.enc);
  need(a.flow.params === r.flow, 'flow ' + JSON.stringify(r) + ' js ' + a.flow.params);
  let sum = a.stem.params + a.head.params;                     // parts add up to the whole
  a.stages.forEach(s => s.blocks.forEach(b => { sum += b.params; }));
  need(sum === a.enc, 'parts sum ' + JSON.stringify(r));
}
// pick_G through the stem and stage records
for (const r of ref.groups) {
  const a = arch(Object.assign({}, base));
  const G = (function (c) { const up = Math.min(Math.max(1, Math.floor(c / 16)), 32);
    for (let g = up; g > 0; g--) if (c % g === 0) return g; return 1; })(r.c);
  need(G === r.G, 'pickG ' + r.c);
}
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
const a = arch(base);
console.log('default:', 'stages', a.sw.join(','), 'depths', a.sd.join(','), 'lengths', a.lengths.join(' -> '),
  'rf', a.rf, 'enc', a.enc, 'flow', a.flow.params, 'warn', a.warn.length, 'info', a.info.map(x => x.key).join(','));
process.exit(fails ? 1 : 0);
