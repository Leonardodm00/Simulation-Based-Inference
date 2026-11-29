const { H, drive } = require('./driver.js'); const fs = require('fs');
const out = {};
function pairs(sec) { // rows rendered as key/value: collect mono texts pairwise from the rendered section
  return H.norm(H.vtext(sec)); }
{ const D = drive('bench', { layer: 'author' }); D.settle(); D.click('rail-meta'); const v = D.c.renderVals();
  out.bench_meta = v.metaGroups.map(g => ({ key: g.key, title: g.title, items: g.items.map(i => [i.key, i.value]) })); out.bench_channels = v.chTable || null;
  out.bench_meta_text = D.text('sheet'); out.bench_rec = D.c._recMeta().name;
  D.click('rail-meta'); D.click('rail-state'); out.bench_state_text_default = D.text('sheet');
  // a chain with band-pass and reference (preparing a model, author)
  const D2 = drive('bench', { layer: 'author', model: 'preparing' }); D2.settle();
  D2.c._setParam('raw_bandpass_hz', '300-3000'); D2.c._setParam('raw_reference', 'median'); D2.settle(); D2.click('rail-state'); out.bench_state_text_chain = D2.text('sheet'); out.bench_state_prop = D2.c._prop();
  D2.click('rail-state'); D2.click('rail-settings'); out.bench_settings_text = D2.text('sheet'); out.bench_block = D2.c._block();
  const D3 = drive('bench', { layer: 'author', source: 'trains' }); D3.set({ kind: 'trains' }); D3.settle(); D3.click('rail-meta'); out.bench_meta_trains = D3.text('sheet');
  for (const L of ['guided', 'standard', 'expert']) { const D4 = drive('bench', { layer: L, model: 'preparing' }); D4.settle(); D4.click('rail-state'); out['bench_state_' + L] = D4.text('sheet'); D4.click('rail-state'); D4.click('rail-settings'); out['bench_settings_' + L] = D4.text('sheet'); D4.click('rail-settings'); D4.click('rail-arrange'); out['bench_arrange_' + L] = D4.text('sheet'); }
}
{ const D = drive('analysis', { layer: 'author' }); D.settle(); D.click('rail-meta'); out.an_meta_text = D.text(); const c = D.c; out.an_meta = c._meta(); out.an_state = c._data().state; out.an_det = c._data().detection;
  D.click('rail-meta'); D.click('rail-state'); out.an_state_text = H.norm(H.vtext(H.find(D.last.root, n => n.tag === 'aside')[0]));
  D.click('rail-state'); D.click('rail-settings'); out.an_settings_text = H.norm(H.vtext(H.find(D.last.root, n => n.tag === 'aside')[0]));
  D.click('rail-settings'); D.click('rail-arrange'); out.an_arrange_text = H.norm(H.vtext(H.find(D.last.root, n => n.tag === 'aside')[0]));
  for (const L of ['guided', 'standard', 'expert']) { const D4 = drive('analysis', { layer: L }); D4.settle(); D4.click('rail-state'); out['an_state_' + L] = H.norm(H.vtext(H.find(D4.last.root, n => n.tag === 'aside')[0])); D4.click('rail-state'); D4.click('rail-settings'); out['an_settings_' + L] = H.norm(H.vtext(H.find(D4.last.root, n => n.tag === 'aside')[0])); for (const p of ['raster', 'isi', 'trace']) { try { D4.set({ mode: 'Spikes' }); D4.click('more-' + p); out['an_more_' + p + '_' + L] = D4.text('p-' + p); D4.click('more-' + p); } catch (e) {} } }
}
fs.writeFileSync(__dirname + '/data/meta_dump.json', JSON.stringify(out, null, 1)); console.log(Object.keys(out).join(' '));
