// node demo_check.js [frame] : the kit demo checked by the kit's own check (kit_check.js), then the demo's numbers.
const K = require(__dirname + '/../kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/kit/KitDemo.dc.html';
const F = K.load(FRAME);
K.all(F);
// the demo's own: the histogram's counts against a recount, the flag, the problem's fix, the sources pure ASCII
const D = JSON.parse(fs.readFileSync('/home/claude/work/frames_d232/kit/data/demo_data.json', 'utf8'));
const c = F.mk({}); F.render(c); c._runGo(); c._flush();
const H = c._results().summaries.hist, iv = []; for (let i = 1; i < D.events.length; i++) iv.push(1000 * (D.events[i] - D.events[i - 1]));
F.need(H.counts.reduce((s, x) => s + x, 0) + H.over === iv.length, 'demo: the histogram holds every interval');
F.need(c._status('corr').kind === 'flag', 'demo: the correlation matrix is flagged (a pair beyond 0.8)');
c._setParam('smooth', 0.2); F.need(c._problems().some(q => q.severity === 'refuse') && c.renderVals().runDis, 'demo: a refusal blocks the run');
const fx = c.renderVals().rpProbs[0].fixes[0]; fx.apply(); F.need(c._params().smooth === 0.5 && !c.renderVals().runDis, 'demo: the fix applies');
const src = ['kit_parts.js', 'kit_probe.js', 'kit_stepper.js', 'kit_core.js', 'kit_view.js', 'kit_draw.js', 'kit_nav.js', 'kit_check.js', 'kit_build.py', 'kit.css', 'kit_markup.html', 'kit_colors.js', 'demo/demo_layout.js', 'demo/demo_data.py', 'demo/gen_demo.py', 'demo/demo_check.js'].map(f => fs.readFileSync(__dirname + '/../' + f, 'utf8')).join('');
F.need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
K.asyncRun(F).then(() => process.exit(K.report(F)), e => { console.log('FAIL async: ' + (e && e.stack || e)); process.exit(1); });
