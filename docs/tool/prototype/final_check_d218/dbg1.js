const { H, drive } = require('./driver.js');
const D = drive('analysis', { layer: 'standard', preset: 'Electrode', mode: 'Electrode' }); D.settle(); D.click('explain-switch');
let ibs = H.find(D.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i'); console.log('i buttons at rest', ibs.map(b => b.attrs['aria-label']));
D.clickNode(ibs[0]); console.log('state', D.c.state.xsel, D.c.state.xat, D.c.state.page); console.log(D.text().slice(0, 600));
const D3 = drive('analysis', { layer: 'standard' }); D3.settle(); D3.click('explain-switch'); D3.click('rail-settings');
ibs = H.find(D3.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i'); console.log(ibs.map(b => b.attrs['aria-label']).join(' | '));
D3.clickNode(ibs[11]); console.log(D3.c.state.xsel, D3.c.state.xat, D3.c.state.page); const t = D3.text('sheet') || H.norm(H.vtext(H.find(D3.last.root, n => n.tag === 'aside')[0])); console.log(t.slice(0, 1500));
