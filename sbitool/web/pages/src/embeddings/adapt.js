/* adapt.js -- the adapter of the Embeddings page (specs/SPEC.md block 102): the server's records in the forms the layout reads
 * (the head of docs/tool/prototype/frames/embeddings/emb_layout.js). Its own form: web/host/kit_host.js.
 *
 * Nothing is computed here but the edges of a field from its grid (half a step beyond its first and last points) and the end of
 * a window from its start and the record's window length. THE TWO FORMS OF THE TEST are mapped by their meaning: `pOneGroup`,
 * the recording as one group, is the engine's p_one; `pSubregionGroups`, its subregions as groups, is the engine's p_group. The
 * verdict is asked of the engine (embeddings.verdict), never made here. load `z`, the witness's simulated places and the null
 * map's raw fields are never asked for: nothing draws them.
 *
 * Asked while the page is looked at (live): the verdict; the neighbours' parameters (null without the model's evaluation);
 * another recording, chosen on the map, on the axes of this one, with its test's flags and its verdict.
 *
 * What the recording leaves out (blocks E1, E7) is the record's: a window's subregion c is the index in the recording's
 * partition BEFORE any removal; centres, the centre electrode of each subregion that is left, in the order of the indices;
 * dropped, the centres of those discarded; excluded, the electrodes left out: the frame says them by count and by name.
 * excludedAbsent and dropAbsent, ids that the recording does not have, are the engine's advice. A record from before E7 has
 * no centres (null), and its c numbers the subregions that were left; one from before E1 has no list at all: empty ones.
 *
 * Pure ASCII, LF only. */
var kitAdapt = (function () {
  var FORMS = { p_one: 'pOneGroup', p_group: 'pSubregionGroups' }, PLANES = ['pca', 'contrast'];
  function plain(a) { return Array.prototype.slice.call(a); }
  function given(v) { return v === undefined ? null : v; }
  function flags(a) { return a ? plain(a).map(function (v) { return v !== 0; }) : null; }
  // an array of the server as its rows: views of a typed array, or the nested lists a small one comes as; null without it
  function rows(a) { if (!a) return null; if (!a.shape) return a; var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function model(M) {
    var man = M && M.manifest, p = man && man.parameters; if (!p) return null;
    return { name: man.name, placeholder: false, member: 0, M: given(man.M), parameters: p.names.map(function (q, k) {
      return { id: 'par' + k, name: q, symbol: q, unit: p.bounds ? (p.units && p.units[k]) || '' : '0 to 1 scale', range: p.bounds ? p.bounds[k] : [0, 1] }; }) };
  }
  function windowS(M) { var man = M && M.manifest, x = man && man.extraction; return x && man.W ? man.W * x.w_size_s : null; }
  function load(s, a) {
    function space(k, held) { return a[k + '_sim'] && a[k + '_real'] ? { sim: rows(a[k + '_sim']), real: rows(a[k + '_real']), held: held } : null; }
    return { win: a.subregion && a.window_idx && a.t_start_s ? plain(a.subregion).map(function (c, j) { return { w: j, c: c, k: a.window_idx[j], t0: a.t_start_s[j], t1: a.t_start_s[j] + s.window_s }; }) : null,
      T: s.T_rec, n: s.n, d: s.d, nSim: s.N_ref + s.N_rank + s.N_null, spaces: { pca: space('pca', s.held_pca), contrast: space('contrast', s.held_contrast), tsne: space('tsne', null) },
      trust: s.trust, rankSim: s.rank_sim, rankReal: s.rank_real, evSim: a.share_sim ? plain(a.share_sim) : null, evReal: a.share_real ? plain(a.share_real) : null,
      centres: s.centres || null, excluded: s.excluded || [], excludedAbsent: s.excluded_absent || [], dropped: s.dropped || [], dropAbsent: s.drop_absent || [] };
  }
  function test(s, a) {
    return { t: a.t ? plain(a.t) : null, p: a.p ? plain(a.p) : null, flag: flags(a.flag), nullT: a.t_null ? plain(a.t_null) : null, T: s.T, crit: s.crit, kFlag: s.k_flag,
      size: s.size_lo === null || s.size_lo === undefined ? null : [s.size_lo, s.size_hi], alpha: s.alpha, nRef: s.n_reference_used, nNull: s.n_null_used, nSub: s.R,
      pOneGroup: s.p_one, pSubregionGroups: s.p_group, discrepant: null };
  }
  // the record holds the grid's points, the picture wants the edges of its cells
  function edges(x, y) { if (!x || !y) return {}; var hx = (x[1] - x[0]) / 2, hy = (y[1] - y[0]) / 2; return { x0: x[0] - hx, x1: x[x.length - 1] + hx, y0: y[0] - hy, y1: y[y.length - 1] + hy, n: x.length }; }
  function planes(make) { var out = {}; PLANES.forEach(function (k) { out[k] = make(k); }); return out; }
  function witness(s, a) { return { sp: planes(function (k) { return Object.assign(edges(a[k + '_x'], a[k + '_y']), { v: given(a[k + '_g']), rho: s[k].rho, scope: s[k].scope, faithful: s[k].faithful, real: rows(a[k + '_real']), varFrac: s[k].var_frac }); }) }; }
  function nullmap(s, a, record) { return { sp: planes(function (k) { return Object.assign(edges(a[k + '_x'], a[k + '_y']), { rel: given(a[k + '_rel']), tNeg: s[k].t_neg, tPos: s[k].t_pos, nNeg: s[k].n_neg, nPos: s[k].n_pos }); }), from: record.needs['embeddings:witness'] }; }
  function nbrs(s, a) { var I = rows(a.index), X = rows(a.distance); return { nn: I && X ? I.map(function (q, j) { return plain(q).map(function (i, h) { return [i, X[j][h]]; }); }) : null, ref: s.ref, theta: null }; }
  // (n, k, p) as [n of [k of the p values]]
  function theta(a) { if (!a.shape) return a; var n = a.shape[0], k = a.shape[1], p = a.shape[2], out = []; for (var j = 0; j < n; j++) { out.push([]); for (var h = 0; h < k; h++) out[j].push(a.subarray((j * k + h) * p, (j * k + h + 1) * p)); } return out; }
  function other(c) { var v = c.S && c.S.views && c.S.views.map && c.S.views.map.other; return v && v !== c.subj && c.digests.load ? v : null; }
  var MAKE = { load: load, test: test, witness: witness, nullmap: nullmap, nbrs: nbrs };
  return {
    engine: 'embeddings', layout: 'embeddings',
    subject: function (c) { return { subject: c.subj, node: null }; },
    extra: [['processing', 'metadata', function (c) { return { subject: c.subject }; }]],
    data: function (project, extra, c) {
      return { subjects: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }), model: model(c.model), windowS: windowS(c.model),
        duration: extra[0] && extra[0].recording ? given(extra[0].recording.duration_s) : null };
    },
    arrays: { load: ['subregion', 'window_idx', 't_start_s', 'share_sim', 'share_real', 'pca_sim', 'pca_real', 'contrast_sim', 'contrast_real', 'tsne_sim', 'tsne_real'], test: ['t', 'p', 'flag', 't_null'],
      witness: ['pca_g', 'pca_x', 'pca_y', 'pca_real', 'contrast_g', 'contrast_x', 'contrast_y', 'contrast_real'], nullmap: ['pca_rel', 'pca_x', 'pca_y', 'contrast_rel', 'contrast_x', 'contrast_y'], nbrs: ['index', 'distance'] },
    result: function (step, record, arrays) { return Object.assign(MAKE[step](record.summary, arrays, record), { digest: record.digest }); },
    live: {
      verdict: { engine: 'embeddings', method: 'verdict', panels: ['test'], on: function (c) { return c.digests.test; }, args: function (c) { return c.digests.test ? { subject: c.subject } : null; },
        form: function (v) { return { form: FORMS[v.from], p: v.p, alpha: v.alpha, discrepant: v.discrepant }; } },
      theta: { engine: 'embeddings', method: 'neighbour_parameters', panels: ['nbrs'], on: function (c) { return c.digests.nbrs; }, args: function (c) { return c.digests.nbrs ? { subject: c.subject } : null; }, form: theta },
      other: { engine: 'embeddings', method: 'overlay', panels: ['map'], on: function (c) { return c.digests.load; }, args: function (c) { var o = other(c); return o ? { subject: c.subject, other: o } : null; },
        form: function (v, args) { return { id: args.other, pca: rows(v.pca), contrast: rows(v.contrast) }; } },
      otherTest: { record: ['embeddings', 'test'], arrays: ['flag'], panels: ['map'], subject: other, form: function (v, args) { return { id: args.subject, flag: flags(v.arrays.flag) }; } },
      otherVerdict: { engine: 'embeddings', method: 'verdict', panels: ['test'], args: function (c) { var o = other(c); return o ? { subject: o } : null; }, form: function (v, args) { return { id: args.subject, discrepant: v.discrepant, p: v.p }; } }
    }
  };
})();
