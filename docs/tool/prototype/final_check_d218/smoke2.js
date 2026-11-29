const H = require('./harness.js'); H.setupGlobals();
for (const [f, host] of [['PrepBench', H.benchHost], ['Analysis', H.anHost]]) {
  const F = H.loadFrame('/home/claude/work/viewer_mock/project/' + f + '.dc.html');
  const C = H.makeComponent(F.code), R = H.makeRenderer(F.markup), h = host();
  const c = new C({}); c._hostExtra = h.extra;
  let r = R.render(c.renderVals()); c.componentDidMount && c.componentDidMount(); h.flush(); r = R.render(c.renderVals());
  console.log(f, [...H.tours(r.root)].join(' '));
  // top-level structure
  const top = r.root.children.filter(x => x.tag)[0];
  const desc = (n, d) => { if (d > 3) return; for (const ch of n.children) if (ch.tag) { console.log('  '.repeat(d) + ch.tag + ' ' + (ch.attrs.class || '') + ' [' + (ch.attrs['data-tour'] || '') + '] ' + H.norm(H.vtext(ch)).slice(0, 90)); desc(ch, d + 1); } };
  desc(top, 0);
}
