// Item 4: the explanation texts of the new ids (found at every layer, 1/4/7/9 sections), forbidden names in
// visible text, texts and tours; every "i" shown opens a found explanation.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('texts');
const fs = require('fs');
const explainFor = require('/home/claude/work/proto/shared/explain_rt.js');
const DB = JSON.parse(fs.readFileSync('/home/claude/work/proto/texts/explain.json', 'utf8'));
const IDS = require('/home/claude/work/proto/shared/explain_ids.json');
const NAMES = require('/home/claude/work/proto/shared/names.json');
const NEW = [].concat(IDS.groups.layout, IDS.groups.maps, IDS.groups.bursts, IDS.groups.analysis, IDS.groups.metadata, ['stat_burst', 'stat_mean_isi', 'stat_burst_count', 'stat_burst_spike_fraction']);
const LAY = ['guided', 'standard', 'expert', 'author'], NSEC = [1, 4, 7, 9];
const BAD = [[/Giulia|LindDUP/i, 'project name'], [/\bD-\d{2,3}\b/, 'decision ID'], [/\bS-A\d/, 'campaign identifier']];
const ARMOK = new Set(Object.values(NAMES.arms).concat(Object.values(NAMES.campaigns).map(c => c.label)));
function scan(s, where, out) { BAD.forEach(([re, w]) => { const m = re.exec(s); if (m) out.push(where + ' [' + w + ']: ...' + s.slice(Math.max(0, m.index - 40), m.index + 40) + '...'); });
  (s.match(/\bA\d{1,2}\b/g) || []).forEach(a => { if (!ARMOK.has(a) && a !== 'A25') out.push(where + ' [arm name not in names table]: ' + a); }); }
const badIds = [];
for (const id of NEW) { for (let k = 0; k < 4; k++) { const E = explainFor(DB, id, LAY[k]); if (!E.found || E.sections.length !== NSEC[k] || E.sections.some(s => !String(s.text).trim())) badIds.push([id, LAY[k], E.found, E.sections.length]); } }
T.ok(badIds.length === 0, 'the ' + NEW.length + ' new ids: found at every layer with 1, 4, 7, 9 non-empty sections', badIds.slice(0, 10));
const tb = []; for (const id of NEW) { const p = DB.params[id]; if (p) scan(JSON.stringify(p), 'explain ' + id, tb); }
T.ok(tb.length === 0, 'the new texts carry no decision ID, project name, campaign identifier or unknown arm name', tb.slice(0, 6));
// ids used by the frames' logic (info()/ib() calls and the id: fields) are known ids
const ALL = new Set([].concat(...Object.values(IDS.groups)));
for (const [kind, f] of [['bench', '/home/claude/work/proto/bench/bench_logic.js'], ['analysis', '/home/claude/work/proto/analysis/an_logic.js']]) {
  const src = fs.readFileSync(f, 'utf8');
  const used = new Set([...src.matchAll(/\b(?:info|ib|ro)\('([a-z0-9_]+)'/g)].map(m => m[1]).concat([...src.matchAll(/\bid: '([a-z0-9_]+)'/g)].map(m => m[1])).concat([...src.matchAll(/\['[a-z]+', '(stat_[a-z_]+|burst_[a-z_]+)'/g)].map(m => m[1])));
  const unk = [...used].filter(x => !ALL.has(x));
  T.ok(unk.length === 0, kind + ': every id the logic names is in explain_ids.json (' + used.size + ' ids)', unk);
}
// runtime: with explanations on, open each page and popover, click every "i": the explanation is found, sections per layer
const PANELS = require('/home/claude/work/proto/shared/panels.json');
for (const kind of ['bench', 'analysis']) for (let k = 0; k < 4; k++) {
  const layer = LAY[k]; let nI = 0; const bad = [], vis = [];
  const views = [['page', 'meta'], ['page', 'state'], ['page', 'settings'], ['page', 'arrange']].concat(kind === 'bench' ? [['page', 'comply']] : []);
  const presets = kind === 'bench' ? ['Everything'] : ['Electrode', 'Culture', 'Spikes', 'Bursts'];
  for (const pre of presets) for (const p of Object.values(PANELS.presets[kind][pre])) views.push(['more', p, pre]);
  views.push(['rest']);
  for (const v of views) {
    const D = drive(kind, { layer, preset: v[2] || (kind === 'bench' ? 'Everything' : 'Culture'), mode: kind === 'analysis' ? (v[2] || 'Culture') : undefined, explanations: true }); if (!D.c.state || !(D.c.state.explain || D.c.state.explOn)) D.click('explain-switch'); D.settle();
    if (v[0] === 'page') D.click('rail-' + v[1]); if (v[0] === 'more') { try { D.click('more-' + v[1]); } catch (e) { continue; } }
    const ibs = H.find(D.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i');
    for (let j = 0; j < ibs.length; j++) { nI++;
      const D2 = drive(kind, { layer, preset: v[2] || (kind === 'bench' ? 'Everything' : 'Culture'), mode: kind === 'analysis' ? (v[2] || 'Culture') : undefined, explanations: true }); if (!D2.c.state || !(D2.c.state.explain || D2.c.state.explOn)) D2.click('explain-switch'); D2.settle();
      if (v[0] === 'page') D2.click('rail-' + v[1]); if (v[0] === 'more') D2.click('more-' + v[1]);
      const b = H.find(D2.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i')[j]; D2.clickNode(b);
      const sid = D2.c.state.sel || D2.c.state.xsel; const E = explainFor(DB, sid, layer);
      const shown = D2.text();
      if (!sid || !E.found || E.sections.length !== NSEC[k] || !E.sections.every(s => shown.indexOf(H.norm(s.text.replace(/[_^]\{([^}]*)\}/g, '$1')).slice(0, 25)) >= 0 || shown.indexOf(s.label) >= 0)) bad.push([v.join(':'), j, sid, E.found, E.sections.length, b.attrs['aria-label']]);
    }
    // forbidden names in everything visible, attributes included
    const all = []; for (const n of H.nodes(D.last.root)) { if (n.attrs) ['aria-label', 'title', 'placeholder'].forEach(a => n.attrs[a] && all.push(n.attrs[a])); }
    scan(D.text() + ' ' + all.join(' '), kind + '/' + layer + '/' + v.join(':'), vis);
  }
  T.ok(bad.length === 0, kind + '/' + layer + ': every "i" (' + nI + ') opens a found explanation with ' + NSEC[k] + ' sections, shown', bad);
  T.ok(vis.length === 0, kind + '/' + layer + ': no forbidden name in visible text or labels (pages, popovers, at rest)', vis.slice(0, 5));
}
// the canvases' text
const cv = H.canvasLog.filter(x => x.text !== undefined).map(x => x.text).join(' | '); const cb = []; scan(cv, 'canvas text', cb); T.ok(cb.length === 0, 'canvas text carries no forbidden name', cb.slice(0, 3));
// tours and the written pages
for (const f of ['bench', 'analysis']) { const tj = fs.readFileSync('/home/claude/work/proto/tours/' + f + '.tours.json', 'utf8'), md = fs.readFileSync('/home/claude/work/proto/tours/' + f + '.md', 'utf8'); const o = [];
  scan(tj, f + '.tours.json', o); scan(md, f + '.md', o); T.ok(o.length === 0, f + ' tours and page: no forbidden name', o.slice(0, 4));
  T.ok(/^[\x00-\x7F]*$/.test(md), f + '.md is ASCII only', (md.match(/[^\x00-\x7F]/g) || []).slice(0, 5)); }
T.done();
