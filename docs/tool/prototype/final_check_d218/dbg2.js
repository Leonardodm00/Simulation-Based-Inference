const { H, drive } = require('./driver.js'); const fs = require('fs');
const explainFor = require('/home/claude/work/proto/shared/explain_rt.js'); const DB = JSON.parse(fs.readFileSync('/home/claude/work/proto/texts/explain.json', 'utf8'));
for (const [label, layer, page, idx] of [['raster_order', 'standard', 'settings', 11], ['mfr_threshold_hz', 'expert', 'settings', 14], ['analysis_mode', 'standard', null, 0]]) {
  const D = drive('analysis', { layer }); D.settle(); D.click('explain-switch'); if (page) D.click('rail-' + page);
  const ibs = H.find(D.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i'); D.clickNode(ibs[idx]);
  const E = explainFor(DB, D.c.state.xsel, layer); const all = D.text();
  console.log(label, '| xsel', D.c.state.xsel, 'xat', D.c.state.xat, 'page', D.c.state.page, '| first section visible anywhere:', all.indexOf(H.norm(E.sections[0].text).slice(0, 30)) >= 0, '| name visible:', all.split(E.name).length - 1);
  // open the raster popover: is it there?
  if (D.c.state.xat === 'raster') { D.click('more-raster'); const a2 = D.text(); console.log('   after opening the raster popover: visible', a2.indexOf(H.norm(E.sections[0].text).slice(0, 30)) >= 0, 'xsel now', D.c.state.xsel); }
}
