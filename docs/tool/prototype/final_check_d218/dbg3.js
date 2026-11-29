const { H, drive } = require('./driver.js'); const fs = require('fs');
const explainFor = require('/home/claude/work/proto/shared/explain_rt.js'); const DB = JSON.parse(fs.readFileSync('/home/claude/work/proto/texts/explain.json', 'utf8'));
for (const openMore of [false, true]) {
  const D = drive('analysis', { layer: 'standard', mode: 'Electrode' }); D.settle(); D.click('explain-switch'); if (openMore) D.click('more-probe');
  const b = H.find(D.last.root, n => n.tag === 'button' && n.attrs['aria-label'] === 'Explain Burst duration')[0]; D.clickNode(b);
  const E = explainFor(DB, 'burst_duration_s', 'standard'); console.log('probe popover open:', openMore, '| state', D.c.state.xsel, D.c.state.xat, D.c.state.more, '| visible:', D.text().indexOf(H.norm(E.sections[0].text).slice(0, 30)) >= 0);
}
