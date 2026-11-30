#!/usr/bin/env node
/* compare_texts.js -- the DOM texts of a browser render (render.js --texts) against the texts that the node stand-in
 * (/home/claude/work/proto/final_check_d218/harness.js, written independently from the contract) gives for the same state.
 * usage: node compare_texts.js <frame> <browser _texts.json> [--props '{..}'] [--click <data-tour>]...
 * The props given to node are the frame's data-props defaults overlaid by --props, as support.js does.
 * Prints: the multiset differences (node only / browser only), and the texts that are in the DOM but not visible.
 */
'use strict';
const fs = require('fs');
const HARN = '/home/claude/work/proto/final_check_d218/';
const H = require(HARN + 'harness.js'); H.setupGlobals();
const args = process.argv.slice(2);
const frame = args[0], bfile = args[1];
let props = {}; const clicks = [];
for (let i = 2; i < args.length; i++) { if (args[i] === '--props') props = JSON.parse(args[++i]); else if (args[i] === '--click') clicks.push(args[++i]); else if (args[i] === '--click-text') clicks.push('text:' + args[++i]); }
const file = fs.existsSync(frame) ? frame : '/home/claude/work/viewer_mock/project/' + frame.replace(/\.dc\.html$/, '') + '.dc.html';
const FR = H.loadFrame(file);
const defaults = {}; Object.entries(FR.props).forEach(([k, v]) => { if (k[0] !== '$' && v && 'default' in v) defaults[k] = v.default; });
const P = Object.assign({}, defaults, props);

function target(root, t) {
  let n;
  if (t.startsWith('text:')) { const w = t.slice(5); n = H.find(root, x => !!x.on.onclick && (H.norm(H.vtext(x)) === w || x.attrs['aria-label'] === w))[0]; }
  else { n = H.byTour(root, t)[0]; if (n && !n.on.onclick) n = H.find(n, x => !!x.on.onclick)[0]; }
  if (!n) throw new Error('node: no clickable ' + t); return n;
}
// node side: the harness's own drivers for the two working layouts, the bare harness for any other frame
let root;
const kind = /PrepBench/.test(file) ? 'bench' : /Analysis/.test(file) ? 'analysis' : null;
if (kind) {
  const host = kind === 'bench' ? H.benchHost() : H.anHost();
  const C = H.makeComponent(FR.code), c = new C(P); c._hostExtra = host.extra;
  const R = H.makeRenderer(FR.markup);
  let last = R.render(c.renderVals()); if (c.componentDidMount) c.componentDidMount(); host.flush(); last = R.render(c.renderVals());
  for (const t of clicks) {
    const n = target(last.root, t);
    n.on.onclick({ preventDefault() {}, stopPropagation() {}, key: '', clientX: 10, clientY: 10, target: { value: '' }, currentTarget: H.stubEl('ev', 400, 300) });
    host.flush(); last = R.render(c.renderVals());
  }
  root = last.root;
} else {
  const C = H.makeComponent(FR.code), c = new C(P), R = H.makeRenderer(FR.markup);
  let last = R.render(c.renderVals()); if (c.componentDidMount) c.componentDidMount(); last = R.render(c.renderVals());
  for (const t of clicks) {
    const n = target(last.root, t);
    n.on.onclick({ preventDefault() {}, stopPropagation() {}, key: '', clientX: 10, clientY: 10, target: { value: '' }, currentTarget: H.stubEl('ev', 400, 300) });
    last = R.render(c.renderVals());
  }
  root = last.root;
}
const nodeTexts = [];
(function walk(n, inField) { for (const ch of n.children || []) { if (ch.text !== undefined) { const t = H.norm(ch.text); if (t && !inField) nodeTexts.push(t); } else walk(ch, inField || ch.tag === 'textarea'); } })(root, false);

const B = JSON.parse(fs.readFileSync(bfile, 'utf8')).filter(x => !x.field);
const browserTexts = B.map(x => H.norm(x.text));
function bag(L) { const m = new Map(); L.forEach(t => m.set(t, (m.get(t) || 0) + 1)); return m; }
function minus(a, b) { const out = []; a.forEach((n, t) => { const k = n - (b.get(t) || 0); if (k > 0) out.push(k > 1 ? t + '  (x' + k + ')' : t); }); return out; }
const bn = bag(nodeTexts), bb = bag(browserTexts);
const onlyNode = minus(bn, bb), onlyBrowser = minus(bb, bn);
const hidden = B.filter(x => !x.visible);
console.log(file.split('/').pop() + '  props ' + JSON.stringify(props) + (clicks.length ? '  after clicks ' + clicks.join(', ') : ''));
console.log('  text nodes: node stand-in ' + nodeTexts.length + ', browser DOM ' + browserTexts.length + ' (visible ' + (B.length - hidden.length) + ')');
console.log('  only in node (' + onlyNode.length + '): ' + JSON.stringify(onlyNode.slice(0, 25)));
console.log('  only in browser (' + onlyBrowser.length + '): ' + JSON.stringify(onlyBrowser.slice(0, 25)));
// the node stand-in does not decode HTML entities (a browser does): compare again with them decoded
const ENT = { middot: '·', rsquo: '’', lsquo: '‘', ldquo: '“', rdquo: '”', amp: '&', lt: '<', gt: '>', quot: '"', minus: '−', rsaquo: '›', lsaquo: '‹', times: '×', nbsp: ' ', hellip: '…', ndash: '–', mdash: '—', apos: "'" };
const dec = t => H.norm(t.replace(/&(#x?[0-9a-fA-F]+|[a-z]+);/g, (m, e) => e[0] === '#' ? String.fromCodePoint(e[1] === 'x' ? parseInt(e.slice(2), 16) : +e.slice(1)) : ENT[e] !== undefined ? ENT[e] : m));
const bd = bag(nodeTexts.map(dec)), od = minus(bd, bb), ob = minus(bb, bd);
if (onlyNode.length || onlyBrowser.length) console.log('  with the node texts\' HTML entities decoded: only in node ' + od.length + ' ' + JSON.stringify(od.slice(0, 10)) + ', only in browser ' + ob.length + ' ' + JSON.stringify(ob.slice(0, 10)));
console.log('  in the DOM but not visible (' + hidden.length + '): ' + JSON.stringify(hidden.slice(0, 12).map(x => x.text.slice(0, 40) + ' @ ' + x.path.split(' > ').slice(-2).join(' > '))));
process.exit(0);
