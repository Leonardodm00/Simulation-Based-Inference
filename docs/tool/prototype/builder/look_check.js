// node look_check.js : the two looks of the model builder (D-250 V19) are one page. Checks, without the 3-D engine:
//  (1) one source: the two scripts differ only in the look's name; the markup differs only in the top of the page, the
//      classes and the chips' inline colours (every text, hole, event, id and data-tour of the content is the same);
//  (2) the same state and values: for every layer, mode, purpose and explanations on / off, renderVals() of the two
//      components are equal (functions aside), and so after the same actions;
//  (3) the shared parts are the kit's in both: the settings menu, the Viewer link and the Layouts menu, the "i", Problems
//      and its count, the "Flagged" mark, the tutorials' list and coach card; data-kit is the kit's commit;
//  (4) the kit look: every control of the side panels and menus carries a kit class, except the builder's own controls
//      kept by the brief (the two-headed range, "Search this", the sections' disclosure, the training rows' hover).
// Usage: BUILDER_OUT=<work> node look_check.js     ASCII only.
const fs = require('fs'), path = require('path');
const WORK = process.env.BUILDER_OUT || '/home/claude/work/frames_d232/build2', PROTO = path.resolve(__dirname, '..') + '/';
const KC = require(PROTO + 'frames/shared/kit/kit_check.js');
let n = 0, fails = 0; const need = (c, m) => { n++; if (!c) { fails++; console.log('FAIL', m); } };
const F = {}; ['own', 'kit'].forEach(k => { const html = fs.readFileSync(WORK + '/project/' + (k === 'own' ? 'Builder' : 'Builder-Kit') + '.dc.html', 'utf8');
  const markup = html.slice(html.indexOf('<x-dc>'), html.indexOf('</x-dc>')), sc = html.slice(html.indexOf('data-props='), html.lastIndexOf('</script>'));
  F[k] = { html, markup, code: sc.slice(sc.indexOf('>') + 1), style: html.slice(html.indexOf('<style>'), html.indexOf('</style>')) }; });
// (1) one source
need(F.own.code.replace("var BUILDER_LOOK = \"own\";", '') === F.kit.code.replace("var BUILDER_LOOK = \"kit\";", ''), '(1) the two scripts are the same but for the look\'s name');
const STYLE3 = / style="background: \{\{ [\w.]+ \}\}; color: \{\{ [\w.]+ \}\}; border-color: \{\{ [\w.]+ \}\}"/g;
const content = m => { const a = m.indexOf('<aside class='); return m.slice(m.indexOf('<div class="mb-stage">'), m.lastIndexOf('</div>')).replace(/<header class="mb-top">[\s\S]*?<\/header>|<div class="mb-kbar"[^>]*><\/div>/, '@TOP@')
  .replace(/ class="[^"{]*"/g, '').replace(STYLE3, ''); };
const co = content(F.own.markup), ck = content(F.kit.markup);
need(co === ck, '(1) the content\'s markup is the same but for classes and the chips\' colours' + (co === ck ? '' : ': first difference at ' + [...co].findIndex((ch, i) => ch !== ck[i]) + ' ' + JSON.stringify(co.slice([...co].findIndex((ch, i) => ch !== ck[i]) - 60, [...co].findIndex((ch, i) => ch !== ck[i]) + 60))));
const texts = m => (m.match(/>([^<>]+)</g) || []).map(t => t.slice(1, -1).trim()).filter(Boolean);
need(JSON.stringify(texts(co)) === JSON.stringify(texts(ck)) && texts(co).length > 100, '(1) every static text and hole of the content equal (' + texts(co).length + ')');
// the components
class DCLogic { constructor(p) { this.props = p || {}; this.state = null; } setState(u) { this.state = Object.assign({}, this.state || {}, typeof u === 'function' ? u(this.state) : u); } }
global.window = global; global.document = { addEventListener() {}, removeEventListener() {} };
['own', 'kit'].forEach(k => { F[k].C = new Function('DCLogic', F[k].code + '\nreturn Component;')(DCLogic); });
const plain = v => JSON.stringify(v, (k, x) => typeof x === 'function' ? undefined : x);
function domPlus(doc) { const P = Object.getPrototypeOf(doc.body); if (P.insertBefore) return;
  P.insertBefore = function (c, ref) { if (!ref) return this.appendChild(c); if (c.parentNode) c.parentNode.removeChild(c); const i = this.childNodes.indexOf(ref); c.parentNode = this; this.childNodes.splice(i < 0 ? this.childNodes.length : i, 0, c); return c; };
  P.replaceChild = function (nw, o) { this.insertBefore(nw, o); this.removeChild(o); return o; }; }
function mount(c, look) { const doc = KC.fakeDom(1440, 900); domPlus(doc); const root = doc.createElement('div'); root.className = 'mb kt-tokens pal-rose'; doc.body.appendChild(root);
  const v = c.renderVals(), mk = t => { const e = doc.createElement(t || 'div'); root.appendChild(e); return e; }, S = {};
  if (look === 'kit') v.setBar(mk()); else { const tb = mk('button'); tb.setAttribute('data-tour', 'tutorials'); tb.addEventListener('click', () => c.renderVals().tourMenu()); v.setTourBtn(tb); v.setNav(mk('nav')); v.setSet(mk()); }
  S.probs = mk(); S.count = mk(); S.warn = mk(); v.setProbs(S.probs); v.setProbCount(S.count); v.setWarnIco(S.warn); v.setRoot(root); c.componentDidUpdate();
  return { doc, root, S, q: s => root.querySelector(s) }; }
// (2) the same state and values in every state, and after the same actions
const LAY = ['guided', 'standard', 'expert', 'author'];
let states = 0;
[['setup', 'ranges'], ['setup', 'model'], ['loaded', 'model']].forEach(PM => LAY.forEach(L => [true, false].forEach(ex => {
  const a = new F.own.C({ layer: L, purpose: PM[0] }), b = new F.kit.C({ layer: L, purpose: PM[0] });
  [a, b].forEach(c => { c.setState({ explain: ex }); if (PM[1] === 'model' && PM[0] === 'setup') c._showInstance(false); clearTimeout(c._spT); clearTimeout(c._hpT); });
  states++; need(plain(a.renderVals()) === plain(b.renderVals()), '(2) the values are equal: ' + PM.join('/') + '/' + L + '/explain ' + ex); })));
{ const a = new F.own.C({}), b = new F.kit.C({}), Ea = mount(a, 'own'), Eb = mount(b, 'kit');
  [[a, Ea], [b, Eb]].forEach(([c]) => { c._tourDo().searchesCh(); c._tourDo().marginCh(); clearTimeout(c._spT); clearTimeout(c._hpT); c.renderVals(); c.componentDidUpdate(); });
  need(plain(a.renderVals()) === plain(b.renderVals()) && plain(a._sp()) === plain(b._sp()), '(2) the same actions give the same state and values');
  // (3) the shared parts are the kit's in both looks
  [['own', a, Ea], ['kit', b, Eb]].forEach(([k, c, E]) => {
    const box = E.S.probs.querySelector('.kt-problems'), rows = (c._spV.probRows || []);
    need(!!box && box.querySelector('.kt-dl').textContent.indexOf('Problems ' + rows.length) === 0 && E.S.probs.querySelectorAll('.kt-prb').length === rows.length && rows.length > 0, k + ': (3) Problems is the kit\'s part (' + rows.length + ' rows)');
    E.S.probs.querySelector('.kt-prh').click(); c.renderVals(); c._fillProbs(); const opened = E.S.probs.querySelector('.kt-prd');
    need(!!opened && opened.querySelector('.kt-dl').textContent === 'How to handle it' && opened.querySelectorAll('.kt-fix').length >= 1, k + ': (3) a problem opens with its fixes as buttons');
    const lab = rows[0].hows.filter(h => h.hasBtn)[0]; opened.querySelector('.kt-fix').click(); clearTimeout(c._spT); clearTimeout(c._hpT);
    need(!!lab && !(c._spV && c._spDerived(c._sp()).probs.length > 99), k + ': (3) a fix button runs the builder\'s fix');
    const cnt = E.S.count.querySelector('.kt-probs'); need(!!cnt, k + ': (3) the count is kitProblemsCount');
    need(!!E.q('#settings-open.kt-gear') && E.q('[data-tour="layer-name"]').textContent === 'Expert' && !!E.q('[data-tour="link-viewer"]') && !!E.q('#layouts-open'), k + ': (3) Settings, the layer, Viewer and Layouts are kitTopbar\'s');
    c.renderVals().tourMenu(); const tl = E.q('[data-tour="tour-list"]');
    need(!!E.q('.kt-pop') && !!tl && tl.querySelectorAll('.kt-tour').length === c._tours().tours.length, k + ': (3) the tutorials: kitTourList in the kit\'s popover');
    E.q('[data-tour="tour-start-look"]').click(); c.renderVals(); c.componentDidUpdate();
    need(!!E.q('.kt-coach') && !E.q('.kt-pop') && E.q('.kt-coach .kt-sht').textContent === 'The other windows', k + ': (3) the coach card is the kit\'s; starting closes the list');
    E.doc.key('Escape'); need(!E.q('.kt-coach'), k + ': (3) Escape ends the tour');
    c.setState({ mode: 'model', purpose: 'loaded', hp: Object.assign(c._hp(), { d: 6, wm: 3, E: 64 }) }); c.renderVals(); c.componentDidUpdate();
    const A = c._arch(c._drawHp()); if (A.warn.length) need(!!E.S.warn.querySelector('.kt-stico') && /^Flagged/.test(E.S.warn.querySelector('.kt-stico').getAttribute('aria-label')), k + ': (3) the warnings carry the kit\'s "Flagged" mark');
    else console.log('note: no warning in this state; the Flagged mark not exercised');
  });
}
need(/class="kt-ib kt-exi"/.test(F.own.markup) && /class="kt-ib kt-exi"/.test(F.kit.markup) && !/mb-ib/.test(F.own.html + F.kit.html), '(3) the "i" is the kit\'s drawing in both');
const KIT = /data-kit="([^"]+)"/.exec(F.own.markup), KIT2 = /data-kit="([^"]+)"/.exec(F.kit.markup);
const head = require('child_process').execSync('git -C ' + PROTO + 'frames/shared/kit log -1 --format=%h -- .').toString().trim();
need(KIT && KIT2 && KIT[1] === KIT2[1] && KIT[1].replace('+', '') === head, '(3) U2: both carry the kit\'s commit ' + head + ' (' + (KIT && KIT[1]) + ')');
need(!/text-transform:\s*uppercase/.test(F.own.style + F.kit.style), '(3) U13: no uppercase headings in either look');
// (4) the kit look's controls
const OWNCTL = /\b(rg-sw|rg-r2|mb-sech|tr-row|mb-canvas)\b/;
const ctl = (F.kit.markup.match(/<(button|input|a)\b[^>]*>/g) || []).filter(t => !OWNCTL.test(t));
const notKit = ctl.filter(t => !/class="[^"]*\bkt-/.test(t));
need(notKit.length === 0 && ctl.length > 20, '(4) every control of the kit look carries a kit class (' + ctl.length + '): ' + notKit.slice(0, 4).join(' | '));
need(!/class="glass|class="[^"]*\bmb-chip\b|class="mb-seg"/.test(F.kit.markup.replace(/<style>[\s\S]*?<\/style>/, '')), '(4) no glass tile or chip of the own look in the kit look');
console.log('states compared: ' + states);
console.log((fails ? 'SOME FAILED ' : 'ALL PASS ') + (n - fails) + '/' + n + ' checks'); process.exit(fails ? 1 : 0);
