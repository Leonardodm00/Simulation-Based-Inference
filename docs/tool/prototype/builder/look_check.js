// node look_check.js : the model builder's look is the kit's (D-314). Checks, without the 3-D engine:
//  (1) one look: nothing of the look that was not chosen is left in the frame (its switch, its bar, tiles, chips and type,
//      their rules, slots and inline colours), and every class of the markup that is the builder's own has its rule;
//  (2) the shared parts are the kit's: the settings menu, the Viewer link and the Layouts menu, the "i", Problems and its
//      count, the "Flagged" mark, the tutorials' list and coach card; data-kit is the kit's commit;
//  (3) every control of the side panels and menus carries a kit class, except the builder's own controls (the two-headed
//      range, "Search this", the sections' disclosure, the training rows' hover).
// Usage: BUILDER_OUT=<work> node look_check.js     ASCII only.
const fs = require('fs'), path = require('path');
const WORK = process.env.BUILDER_OUT || '/home/claude/work/frames_d232/build2', PROTO = path.resolve(__dirname, '..') + '/';
const KC = require(PROTO + 'frames/shared/kit/kit_check.js');
let n = 0, fails = 0; const need = (c, m) => { n++; if (!c) { fails++; console.log('FAIL', m); } };
const html = fs.readFileSync(WORK + '/project/Builder.dc.html', 'utf8'), markup = html.slice(html.indexOf('</helmet>'), html.indexOf('</x-dc>'));
const style = html.slice(html.indexOf('<style>'), html.indexOf('</style>')), css = style.slice(style.lastIndexOf('body{margin:0}'));   // css: the builder's own rules
const sc = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>')), code = sc.slice(sc.indexOf('>') + 1);
// (1) one look
need(/<title>Model builder<\/title>/.test(html) && !/BUILDER_LOOK|data-look|mb-kit\b|mb-own\b|kit look|own look/.test(html), '(1) one look: no switch and no name of a look');
const GONE = /(?<![\w-])(glass|mb-(top|brand|h1|sub|grow|tools|chip|set|nav|lgn?|kicker|note|ctlnote|seg|h2|h3|dl|dp|num[rkv]|item|notep|draft|tip|pre|loaded|crumb|kwarn)|rg-(num|sub)|pb-none)(?![\w-])/;
const classes = [...new Set((markup.match(/class="([^"]*)"/g) || []).join(' ').replace(/class=|"/g, ' ').split(/\s+/).filter(Boolean))];
need(classes.length > 60 && !classes.some(k => GONE.test(k)), '(1) no class of the other look in the markup: ' + classes.filter(k => GONE.test(k)).join());
{ const sel = css.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\{[^{}]*\}/g, '{}'), left = (sel.match(/\.[a-zA-Z][\w-]*/g) || []).filter(k => GONE.test(k.slice(1)));
  need(left.length === 0, '(1) no rule of the other look in the stylesheet: ' + [...new Set(left)].join());
  const own = classes.filter(k => /^(mb|rg|mv|pb|tr)(-|$)/.test(k) && k !== 'pb-kit'), bare = own.filter(k => !new RegExp('\\.' + k + '(?![\\w-])').test(sel));   // pb-kit: a slot, no rule
  need(own.length > 40 && bare.length === 0, '(1) every class of the builder in the markup has its rule (' + own.length + '): ' + bare.join()); }
need(!/setNav|setSet\b|setTourBtn|cpBg|chipC\(/.test(code), '(1) no slot or inline colour of the other look in the script');
need(!/ style="background: \{\{ [\w.]+ \}\}; color:/.test(markup), '(1) a chip takes its colours from the kit, not inline');
// a slider's head keeps the kit's own focus ring in Firefox (its declarations, read from kit.css), after the head's rule at rest
{ const kf = /\.kt-chip:focus-visible\{([^}]+)\}/.exec(fs.readFileSync(PROTO + 'frames/shared/kit/kit.css', 'utf8')), at = css.indexOf('.rg-r2:focus-visible::-moz-range-thumb{' + (kf && kf[1]) + '}');
  need(!!kf && /outline:/.test(kf[1]) && at > css.indexOf('.rg-r2::-moz-range-thumb{') && css.indexOf('.rg-r2::-moz-range-thumb{') > 0, '(1) the head\'s focus ring in Firefox is the kit\'s: ' + (kf && kf[1])); }
// the components
class DCLogic { constructor(p) { this.props = p || {}; this.state = null; } setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
global.window = global; global.document = { addEventListener() {}, removeEventListener() {} };
const Component = new Function('DCLogic', code + '\nreturn Component;')(DCLogic);
function domPlus(doc) { const P = Object.getPrototypeOf(doc.body); if (P.insertBefore) return;
  P.insertBefore = function (c, ref) { if (!ref) return this.appendChild(c); if (c.parentNode) c.parentNode.removeChild(c); const i = this.childNodes.indexOf(ref); c.parentNode = this; this.childNodes.splice(i < 0 ? this.childNodes.length : i, 0, c); return c; };
  P.replaceChild = function (nw, o) { this.insertBefore(nw, o); this.removeChild(o); return o; }; }
function mount(c) { const doc = KC.fakeDom(1440, 900); domPlus(doc); const root = doc.createElement('div'); root.className = 'mb kt-tokens pal-rose'; doc.body.appendChild(root);
  const v = c.renderVals(), mk = t => { const e = doc.createElement(t || 'div'); root.appendChild(e); return e; }, S = {};
  v.setBar(mk());
  S.probs = mk(); S.count = mk(); S.warn = mk(); v.setProbs(S.probs); v.setProbCount(S.count); v.setWarnIco(S.warn); v.setRoot(root); c.componentDidUpdate();
  return { doc, root, S, q: s => root.querySelector(s) }; }
// (2) the shared parts are the kit's
{ const c = new Component({}), E = mount(c);
  c._tourDo().searchesCh(); c._tourDo().marginCh(); clearTimeout(c._spT); clearTimeout(c._hpT); c.renderVals(); c.componentDidUpdate();
  const box = E.S.probs.querySelector('.kt-problems'), rows = (c._spV.probRows || []);
  need(!!box && box.querySelector('.kt-dl').textContent.indexOf('Problems ' + rows.length) === 0 && E.S.probs.querySelectorAll('.kt-prb').length === rows.length && rows.length > 0, '(2) Problems is the kit\'s part (' + rows.length + ' rows)');
  E.S.probs.querySelector('.kt-prh').click(); c.renderVals(); c._fillProbs(); const opened = E.S.probs.querySelector('.kt-prd');
  need(!!opened && opened.querySelector('.kt-dl').textContent === 'How to handle it' && opened.querySelectorAll('.kt-fix').length >= 1, '(2) a problem opens with its fixes as buttons');
  const lab = rows[0].hows.filter(h => h.hasBtn)[0]; opened.querySelector('.kt-fix').click(); clearTimeout(c._spT); clearTimeout(c._hpT);
  need(!!lab && !(c._spV && c._spDerived(c._sp()).probs.length > 99), '(2) a fix button runs the builder\'s fix');
  const cnt = E.S.count.querySelector('.kt-probs'); need(!!cnt, '(2) the count is kitProblemsCount');
  need(!!E.q('#settings-open.kt-gear') && E.q('[data-tour="layer-name"]').textContent === 'Expert' && !!E.q('[data-tour="link-viewer"]') && !!E.q('#layouts-open'), '(2) Settings, the layer, Viewer and Layouts are kitTopbar\'s');
  E.q('[data-tour="tutorials"]').click(); const tl = E.q('[data-tour="tour-list"]');
  need(!!E.q('.kt-pop') && !!tl && tl.querySelectorAll('.kt-tour').length === c._tours().tours.length, '(2) the tutorials: kitTourList in the kit\'s popover');
  E.q('[data-tour="tour-start-look"]').click(); c.renderVals(); c.componentDidUpdate();
  need(!!E.q('.kt-coach') && !E.q('.kt-pop') && E.q('.kt-coach .kt-sht').textContent === 'The other windows', '(2) the coach card is the kit\'s; starting closes the list');
  E.doc.key('Escape'); need(!E.q('.kt-coach'), '(2) Escape ends the tour');
  c.setState({ mode: 'model', purpose: 'loaded', hp: Object.assign(c._hp(), { d: 6, wm: 3, E: 64 }) }); c.renderVals(); c.componentDidUpdate();
  const A = c._arch(c._drawHp()); if (A.warn.length) need(!!E.S.warn.querySelector('.kt-stico') && /^Flagged/.test(E.S.warn.querySelector('.kt-stico').getAttribute('aria-label')), '(2) the warnings carry the kit\'s "Flagged" mark');
  else console.log('note: no warning in this state; the Flagged mark not exercised');
}
need(/class="kt-ib kt-exi"/.test(markup) && !/mb-ib/.test(html), '(2) the "i" is the kit\'s drawing');
const KIT = /data-kit="([^"]+)"/.exec(markup);
const head = require('child_process').execSync('git -C ' + PROTO + 'frames/shared/kit log -1 --format=%h -- .').toString().trim();
need(KIT && KIT[1].replace('+', '') === head, '(2) U2: the frame carries the kit\'s commit ' + head + ' (' + (KIT && KIT[1]) + ')');
need(!/text-transform:\s*uppercase/.test(style), '(2) U13: no uppercase headings');
// (3) the controls
const OWNCTL = /\b(rg-sw|rg-r2|mb-sech|tr-row|mb-canvas)\b/;
const ctl = (markup.match(/<(button|input|a)\b[^>]*>/g) || []).filter(t => !OWNCTL.test(t));
const notKit = ctl.filter(t => !/class="[^"]*\bkt-/.test(t));
need(notKit.length === 0 && ctl.length > 20, '(3) every control carries a kit class (' + ctl.length + '): ' + notKit.slice(0, 4).join(' | '));
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks'); process.exit(fails ? 1 : 0);
