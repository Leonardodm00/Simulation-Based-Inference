const { H, drive } = require('./driver.js');
const D = drive('bench', { layer: 'author', preset: 'Everything' }); D.settle(); console.log('rest:', /time_range/.test(D.text()));
D.click('expand-raster'); D.settle(); const t = D.text(); console.log('expanded raster:', /time_range/.test(t), t.slice(t.indexOf('Fit') - 100, t.indexOf('Fit') + 200));
D.click('explain-switch'); const ib = H.find(D.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i').map(b => H.norm(H.vtext(b.parent)).slice(0, 60)); console.log('i rows in expanded:', ib);
const A = drive('analysis', { layer: 'author', mode: 'Spikes' }); A.settle(); A.click('more-raster'); console.log('analysis raster more:', A.text('p-raster').slice(0, 400));
