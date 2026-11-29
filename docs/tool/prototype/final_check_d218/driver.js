const H = require('./harness.js'); H.setupGlobals();
const FR = { bench: H.loadFrame('/home/claude/work/viewer_mock/project/PrepBench.dc.html'), analysis: H.loadFrame('/home/claude/work/viewer_mock/project/Analysis.dc.html') };
const COMP = { bench: H.makeComponent(FR.bench.code), analysis: H.makeComponent(FR.analysis.code) };
function drive(kind, props) {
  const host = kind === 'bench' ? H.benchHost() : H.anHost();
  const c = new COMP[kind](props || {}); c._hostExtra = host.extra;
  const R = H.makeRenderer(FR[kind].markup);
  const D = { kind, c, host, R, last: null };
  D.render = () => { D.last = R.render(c.renderVals()); return D.last; };
  D.render(); if (c.componentDidMount) c.componentDidMount(); D.render();
  D.settle = () => { host.flush(); return D.render(); };
  D.tour = (t) => H.byTour(D.last.root, t);
  D.has = (t) => D.tour(t).length > 0;
  D.ev = (extra) => Object.assign({ preventDefault() {}, stopPropagation() {}, key: '', clientX: 10, clientY: 10, target: { value: '' }, currentTarget: H.stubEl('ev', 400, 300) }, extra || {});
  D.clickNode = (n, ev) => { if (!n || !n.on.onclick) throw new Error('no onClick on ' + (n && (n.attrs['data-tour'] || n.tag))); n.on.onclick(D.ev(ev)); return D.render(); };
  D.click = (t, i) => { const L = D.tour(t); if (!L.length) throw new Error('no target ' + t); let n = L[i || 0]; while (n && !n.on.onclick) n = n.children.find(x => x.tag && x.on && x.on.onclick) || null; if (!n) n = H.find(L[i || 0], x => !!x.on.onclick)[0]; return D.clickNode(n, {}); };
  D.esc = () => { const root = H.find(D.last.root, x => !!x.on.onkeydown)[0]; if (root) root.on.onkeydown(D.ev({ key: 'Escape' })); else { const r2 = H.find(D.last.root, x => x.el && x.el.L && x.el.L.keydown && x.parent && x.parent.tag === '#root')[0]; if (!r2) throw new Error('no Escape handler'); r2.el.L.keydown(D.ev({ key: 'Escape' })); } return D.render(); };
  D.text = (t) => H.norm(H.vtext(t ? (D.tour(t)[0] || { children: [] }) : D.last.root));
  D.set = (st) => { c.setState(st); return D.render(); };
  return D;
}
module.exports = { H, FR, drive };
