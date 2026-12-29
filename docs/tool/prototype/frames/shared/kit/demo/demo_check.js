// node demo_check.js [frame] : the kit demo checked by the kit's own check (kit_check.js), then the demo's numbers.
const K = require(__dirname + '/../kit_check.js');
const fs = require('fs');
const FRAME = process.argv[2] || '/home/claude/work/frames_d232/kit/KitDemo.dc.html';
const F = K.load(FRAME);
K.all(F);
// the demo's own: the histogram's counts against a recount, the flag, the problem's fix, the sources pure ASCII
const D = JSON.parse(fs.readFileSync(require('path').dirname(FRAME) + '/data/demo_data.json', 'utf8'));
const c = F.mk({}); F.render(c); c._runGo(); c._flush();
const H = c._results().summaries.hist, iv = []; for (let i = 1; i < D.events.length; i++) iv.push(1000 * (D.events[i] - D.events[i - 1]));
F.need(H.counts.reduce((s, x) => s + x, 0) + H.over === iv.length, 'demo: the histogram holds every interval');
F.need(c._status('corr').kind === 'flag', 'demo: the correlation matrix is flagged (a pair beyond 0.8)');
c._setParam('smooth', 0.2); F.need(c._problems().some(q => q.severity === 'refuse') && c.renderVals().runDis, 'demo: a refusal blocks the run');
const fx = c.renderVals().rpProbs[0].fixes[0]; fx.apply(); F.need(c._params().smooth === 0.5 && !c.renderVals().runDis, 'demo: the fix applies');
const src = ['kit_parts.js', 'kit_probe.js', 'kit_stepper.js', 'kit_core.js', 'kit_view.js', 'kit_draw.js', 'kit_nav.js', 'kit_check.js', 'kit_build.py', 'kit.css', 'kit_markup.html', 'kit_colors.js', 'demo/demo_layout.js', 'demo/demo_host.js', 'demo/demo_needs.js', 'demo/demo_views.js', 'demo/demo_stages.js', 'demo/demo_data.py', 'demo/gen_demo.py', 'demo/demo_check.js'].map(f => fs.readFileSync(__dirname + '/../' + f, 'utf8')).join('');
F.need(!/[^\x00-\x7f]/.test(src) && src.indexOf('\r') < 0, 'the sources are pure ASCII with LF');
// (13) the seam: the page's own parts, H1 to H9 with a host of the check, and everything all() asserts with an idle host too
const FH = K.load(FRAME, { host: { initial: () => ({}), setParam: () => Promise.resolve(), reset: () => Promise.resolve(), state: () => null, openEnd: () => 'no limit yet', changed: () => {}, cancelLine: '' } });
const n0 = F.n; K.pageParts(F); const n1 = F.n; K.pageNeeds(F); console.log('page needs ' + (F.n - n1) + ' checks');
const NEEDS = FRAME.replace('KitDemo.', 'KitDemoNeeds.'); if (fs.existsSync(NEEDS)) { const FN = K.load(NEEDS); K.all(FN); F.need(!FN.fails, 'the demo with K-a to K-h: all(): ' + FN.failed.slice(0, 4).join(' | ')); console.log('the demo with the needs: ' + (FN.n - FN.fails) + ' of ' + FN.n); }
// (15): on the demo; and H6 with a panel whose `pending` gives `none` at rest
function need1(n) { F.need(n === 7, 'views() on a layout with one view: ' + n + ' checks, nothing of the two views shows'); }
const NONE = require('path').join(require('os').tmpdir(), 'kit_none_' + process.pid + '.html'); fs.writeFileSync(NONE, fs.readFileSync(FRAME, 'utf8').replace("id: 'corr', title:", "id: 'corr', pending: function () { return { none: 'Not stored.' }; }, title:"));
const nF = F.n; K.pageFaults(F).then(() => { console.log('page faults ' + (F.n - nF) + ' checks'); const FO = K.load(NONE); return K.host(FO).then(() => { fs.unlinkSync(NONE); F.need(!FO.fails && FO.n > 50, 'host() where a panel has nothing to draw: ' + FO.failed.slice(0, 3).join(' | ')); }); }).then(() => { if (!fs.existsSync(NEEDS)) return; const FD = K.load(NEEDS);   // a layout with a `run` that is a getter, and a line, a note and an option that is off of its own
  return K.host(FD).then(() => { K.pageNeeds(FD); return K.pageFaults(FD); }).then(() => { F.need(!FD.fails && FD.n > 300, 'host(), pageNeeds() and pageFaults() on the demo with the needs: ' + FD.failed.slice(0, 3).join(' | ')); console.log('host, pageNeeds, pageFaults with the needs: ' + (FD.n - FD.fails) + ' of ' + FD.n); }); })
  // (16): one view has none of the two views; the demo with two passes all(), views() and the seam's checks
  .then(() => K.views(F)).then(n => { need1(n); const TV = FRAME.replace('KitDemo.', 'KitDemoViews.'); if (!fs.existsSync(TV)) { F.need(false, 'KitDemoViews.dc.html is built'); return; } const FV = K.load(TV); K.all(FV); const nv = FV.n;
    return K.views(FV).then(m => K.host(FV).then(() => { K.pageNeeds(FV); return K.pageFaults(FV); }).then(() => { F.need(!FV.fails && m > 200, 'the demo with two views: all(), views(), host(), pageNeeds(), pageFaults(): ' + FV.failed.slice(0, 4).join(' | ')); console.log('the demo with two views: ' + (FV.n - FV.fails) + ' of ' + FV.n + ' (all ' + nv + ', views ' + m + ')'); })); })
  // (18): one, three and four stages
  .then(async () => { for (const k of [1, 3, 4, 'Held']) { const TS = FRAME.replace('KitDemo.', 'KitDemoStages' + k + '.'); if (!fs.existsSync(TS)) { F.need(false, 'KitDemoStages' + k + '.dc.html is built'); continue; } const FS = K.load(TS); K.all(FS); const n8 = FS.n, m = await K.views(FS); await K.host(FS); F.need(!FS.fails && m > 150, 'the demo with ' + k + ' stage(s): all(), views(), host(): ' + FS.failed.slice(0, 4).join(' | ')); console.log('the demo with ' + k + ' stage(s): ' + (FS.n - FS.fails) + ' of ' + FS.n + ' (all ' + n8 + ', views ' + m + ')'); } })
  .then(async () => { const TC = FRAME.replace('KitDemo.', 'KitDemoStagesCard.'), FC = K.load(TC), m = await K.stepCard(FC), mv = await K.views(FC); K.all(FC); await K.host(FC); K.pageNeeds(FC); await K.pageFaults(FC); F.need(!FC.fails && m > 4 && mv > 200, 'the demo with a step filled by a card: stepCard(), views(), all(), host(), pageNeeds(), pageFaults(): ' + FC.failed.slice(0, 4).join(' | ')); console.log('the demo with a step filled by a card: ' + (FC.n - FC.fails) + ' of ' + FC.n + ' (stepCard ' + m + ', views ' + mv + ')'); })
  .then(() => K.asyncRun(F)).then(() => { const n2 = F.n; return K.host(F).then(() => { console.log('page parts ' + (n1 - n0) + ', host ' + (F.n - n2) + ' checks; pictures ' + JSON.stringify(F.hostFigures)); K.all(FH); F.need(!FH.fails, 'all() with an idle host: ' + FH.failed.slice(0, 5).join(' | ')); console.log('with an idle host: ' + (FH.n - FH.fails) + ' of ' + FH.n); }); }).then(() => process.exit(K.report(F)), e => { console.log('FAIL async: ' + (e && e.stack || e)); process.exit(1); });
