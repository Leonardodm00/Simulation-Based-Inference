const H = require('./harness.js'); H.setupGlobals();
for (const [f, host] of [['PrepBench', H.benchHost], ['Analysis', H.anHost]]) {
  const F = H.loadFrame('/home/claude/work/viewer_mock/project/' + f + '.dc.html');
  const C = H.makeComponent(F.code), R = H.makeRenderer(F.markup), h = host();
  const c = new C({}); c._hostExtra = h.extra;
  let r = R.render(c.renderVals()); c.componentDidMount && c.componentDidMount();
  h.flush(); r = R.render(c.renderVals());
  console.log(f, 'miss', [...r.miss].slice(0, 10), 'tours', [...H.tours(r.root)].length, 'pending', h.pending());
  console.log(H.norm(H.vtext(H.byTour(r.root, 'topbar')[0])).slice(0, 400));
  console.log(H.norm(H.vtext(H.byTour(r.root, 'status')[0] || {children: []})).slice(0, 400));
}
