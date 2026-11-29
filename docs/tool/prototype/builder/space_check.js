// node space_check.js : space.js against space_ref.json (the real joint_space.py and config.py).
const S = require('./space.js')(), ref = require('./space_ref.json');
let fails = 0, n = 0;
function need(c, m) { n++; if (!c) { fails++; if (fails < 20) console.log('FAIL', m); } }
function eq(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
need(eq(S.ORDER, ref.order), 'axis order = JOINT_KNOB_ORDER');
S.ORDER.forEach(a => need(S.PROV[a] && ref.prov[a] && S.PROV[a].split(' ')[0] === ref.prov[a].split(' ')[0], 'provenance of ' + a));
for (const k in ref.canon) need(eq(S.CANON[k], ref.canon[k]), 'canonical value of ' + k + ' js ' + S.CANON[k] + ' py ' + ref.canon[k]);
ref.defaults.forEach(d => {
  const js = S.defaults(d.shape).ranges;
  S.ORDER.forEach(a => {
    const py = d.ranges[a], j = js[a];
    const same = j.length === py.length && j.every((x, i) => typeof x === 'string' ? x === py[i] : Math.abs(x - py[i]) < 1e-12);
    need(same, 'default range of ' + a + ' at ' + JSON.stringify(d.shape) + ': js ' + JSON.stringify(j) + ' py ' + JSON.stringify(py));
  });
});
const camps0 = S.campaigns();
for (const nme in ref.free) need(eq(S.free(camps0[nme]), ref.free[nme]), 'free axes of ' + nme + ': js ' + S.free(camps0[nme]).length + ' py ' + ref.free[nme].length);
const base = S.defaults({ p: 23, embedding_dim: 64, d_theta: 23 }).ranges;
ref.overrides.forEach(o => {
  const r = S.applyOverrides(base, o.ov, S.campaigns());
  need((r.errors.length > 0) === (o.error !== null), 'apply_overrides ' + JSON.stringify(o.ov) + ': js ' + JSON.stringify(r.errors) + ' py ' + o.error);
  if (!o.error) {
    for (const a in o.ranges) need(eq(r.ranges[a], o.ranges[a]), 'range after override ' + a);
    for (const c in o.pinned) {
      const pj = r.camps[c].pinned, pp = o.pinned[c];
      const keys = new Set(Object.keys(pj).concat(Object.keys(pp)));
      let ok = true; keys.forEach(k => { const a = pj[k], b = pp[k]; if (!((a === null && b === null) || eq(a, b))) ok = false; });
      need(ok, 'pins of ' + c + ' after ' + JSON.stringify(o.ov) + ': js ' + JSON.stringify(pj) + ' py ' + JSON.stringify(pp));
    }
  }
  const sj = S.schema(o.ov);
  need((sj === null) === (o.schema === null), 'schema ' + JSON.stringify(o.ov) + ': js ' + sj + ' py ' + o.schema);
});
// invariants: the narrowed margin breaks S-A2 and S-A2-only (under joint / joint_sep the margin is canonicalised to 0.2)
const r1 = S.applyOverrides(base, { margin: [0.3, 0.6] }, S.campaigns());
const inv = S.invariants(r1.ranges, r1.camps, ['S-A1', 'S-A2', 'S-A2-only', 'S-A5'], { d_theta: 23 });
need(inv.some(x => x.campaign === 'S-A2' && x.axis === 'margin') && inv.some(x => x.campaign === 'S-A2-only' && x.axis === 'margin'),
     'margin [0.3, 0.6] flagged under S-A2 and S-A2-only');
need(!inv.some(x => x.campaign === 'S-A1' || x.campaign === 'S-A5'), 'nothing flagged where the metric term is pinned off');
const inv0 = S.invariants(base, S.campaigns(), Object.keys(S.campaigns()), { d_theta: 23 });
need(inv0.length === 0, 'the default space passes every invariant (J27): ' + JSON.stringify(inv0));
const r2 = S.applyOverrides(base, { n_posterior_draws: [50, 400] }, S.campaigns());
need(S.invariants(r2.ranges, r2.camps, ['S-A5'], { d_theta: 23 }).some(x => x.axis === 'n_posterior_draws'), 'draws below 4 d_theta flagged');
const r3 = S.applyOverrides(base, { loss_type: ['joint', 'joint_sep'] }, S.campaigns());
const inv3 = S.invariants(r3.ranges, r3.camps, ['S-A2'], { d_theta: 23 });
need(inv3.some(x => x.axis === 'loss_type'), 'S-A2 without triplet: the off-term canonical loss type is outside the levels');
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks');
process.exit(fails ? 1 : 0);
