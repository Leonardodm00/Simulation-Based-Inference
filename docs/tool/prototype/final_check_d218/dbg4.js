const { H, drive } = require('./driver.js'); const fs = require('fs');
for (const kind of ['bench', 'analysis']) {
const TJ = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/' + kind + '.tours.json', 'utf8'));
const D = drive(kind, { layer: 'author' }); D.settle(); D.click('tutorials');
const it = H.find(H.find(D.last.root, n => n.tag === 'aside')[0], n => n.tag === 'button' && H.norm(H.vtext(n)).indexOf(TJ.tours[0].title) >= 0)[0]; D.clickNode(it); D.settle();
console.log(kind, 'WANT:', TJ.tours[0].steps[0].text.author.slice(0, 120)); const t = D.text(); const k = t.indexOf('of ' + TJ.tours[0].steps.length); console.log('PAGE near coach:', t.slice(Math.max(0, k - 300), k + 500)); }
