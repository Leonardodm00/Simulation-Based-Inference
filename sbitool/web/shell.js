/* shell.js -- the shell of the viewer (specs/SPEC.md block 51; CONTRACT.md "The shell of a working layout",
 * "Layers of use", "Palettes", G1, V7).
 *
 * Reads /api/info and shared/palettes.json; routes #/workbench, #/analysis, #/session (ROUTES); a route
 * whose engine is not open says so in one line; otherwise the route's page is mounted in the centre (block
 * 51: a placeholder page per route; the layouts are blocks 52 to 54 and are registered in ROUTES[i].page).
 * The top bar: the layout's name, the link to the connected layout, the four layer chips, Explanations
 * (off by default), Pause motion, the palette dots. The status bar: the waiting mark with the single word
 * "Computing" while a request of the data layer or a job is in flight (V7). The palettes are CSS custom
 * properties (html.pal-<name>); the layer, the palette and the motion are kept in localStorage.
 *
 * A page receives these props (and gets them again, through componentDidUpdate, when one changes):
 *   layer, palette, colors (the palette's entry of palettes.json), explain, paused, calm (paused or
 *   reduced motion), route, engine, info (/api/info), api (api.js), data (the shared DataLayer), marks
 *   ({waiting, spinner, word}: the waiting mark of data.js).
 *
 * Diagnostics: window.__app.shell = {api, data, routes, ready, route, page(), show(source)}.
 *
 * Pure ASCII, LF only.
 */

import { mount, DCLogic, app } from './runtime.js';
import * as api from './api.js';
import { DataLayer, spinner, waiting, WORD } from './data.js';

/** The layouts. page: null (the placeholder) or the URL of the page's source, e.g. '/web/pages/x.dc.html'. */
export const ROUTES = [
  { id: 'workbench', engine: 'workbench', name: 'Preprocessing workbench', link: 'analysis', page: '/web/pages/workbench.dc.html',
    start: 'python3 -m sbitool view --recordings FOLDER --adapter NAME' },
  { id: 'analysis', engine: 'workbench', name: 'Data analysis', link: 'workbench', page: '/web/pages/analysis.dc.html',
    start: 'python3 -m sbitool view --recordings FOLDER --adapter NAME' },
  { id: 'session', engine: 'session', name: 'Session', link: null, page: '/web/pages/session.dc.html',
    start: 'python3 -m sbitool view --bundle FILE --recording PATH --adapter NAME' }
];
export const LAYERS = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']];
export const DEFAULTS = { layer: 'guided', palette: 'rose' };
/** The waiting mark's drawing, for the pages (their logic is classic JS and cannot import). */
export const MARKS = { waiting: waiting, spinner: spinner, word: WORD };
export const STORE = { layer: 'sbitool.layer', palette: 'sbitool.palette', motion: 'sbitool.motion' };

function stored(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
function store(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* storage refused */ } }
function routeOf(id) { return ROUTES.filter(function (r) { return r.id === id; })[0] || null; }
function hashRoute() { const m = /^#\/([a-z]+)/.exec(location.hash || ''); return m ? m[1] : null; }
function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
function reducedMotion() { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }

/** CSS rules html.pal-<name> {--ground: ...; ...} from palettes.json (the names of CONTRACT.md "Palettes"):
 *  a list becomes --<key>-1 .. --<key>-n, "on" becomes --on-accent, "dark" the color-scheme. */
export function paletteCss(P) {
  return P.order.map(function (name) {
    const p = P.palettes[name], decl = [];
    Object.keys(p).sort().forEach(function (k) {
      const v = p[k];
      if (k === 'dark') decl.push('color-scheme:' + (v ? 'dark' : 'light'));
      else if (Array.isArray(v)) v.forEach(function (c, i) { decl.push('--' + k + '-' + (i + 1) + ':' + c); });
      else decl.push('--' + (k === 'on' ? 'on-accent' : k) + ':' + v);
    });
    return 'html.pal-' + name + '{' + decl.join(';') + '}';
  }).join('\n');
}

/** The placeholder page of a route, in the pages' format (block 51 only). */
export function placeholderSource(route) {
  const schema = JSON.stringify({ layer: { editor: 'enum', options: LAYERS.map(function (l) { return l[0]; }), default: DEFAULTS.layer } });
  return '<x-dc><helmet><style>.ph-page .ph-name{color:var(--ink);font-weight:var(--wb)}</style></helmet>' +
    '<div class="ph-page" data-page="{{ id }}" data-layer="{{ layer }}"><p class="ph-name">{{ name }}</p>' +
    '<p>{{ line }}</p></div></x-dc>\n' +
    "<script type=\"text/x-dc\" data-dc-script data-props='" + schema + "'>\n" +
    'class Component extends DCLogic {\n' +
    '  renderVals() { var p = this.props; return { id: ' + JSON.stringify(route.id) + ', name: ' + JSON.stringify(route.name) + ',\n' +
    '    layer: p.layer, line: "The panels of this layout come in a later version." }; }\n' +
    '}\n</script>\n';
}

const MARKUP =
  '<div class="shell" data-route="{{ routeId }}">' +
  '<header class="top" data-tour="top"><span class="brand">{{ name }}</span>' +
  '<sc-if value="{{ link.show }}" hint-placeholder-val="{{ true }}"><a class="btn quiet" data-tour="link" href="{{ link.href }}">{{ link.label }}</a></sc-if>' +
  '<span class="grow"></span>' +
  '<nav class="tabs" data-tour="layers" aria-label="Layer of use"><sc-for list="{{ layers }}" as="q" hint-placeholder-count="4">' +
  '<button type="button" class="tab" data-layer="{{ q.id }}" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}">{{ q.label }}</button></sc-for></nav>' +
  '<button type="button" class="btn" data-tour="explain-switch" role="switch" aria-checked="{{ explain }}" onClick="{{ toggleExplain }}">{{ explainLabel }}</button>' +
  '<button type="button" class="btn" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>' +
  '<div class="grp" data-tour="palettes" role="group" aria-label="Palette"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4">' +
  '<button type="button" class="sw" data-palette="{{ p.id }}" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}">' +
  '<span style="background: {{ p.ground }}; border: 1px solid {{ p.line }}"><span style="background: {{ p.accent }}"></span></span></button></sc-for></div>' +
  '</header>' +
  '<sc-if value="{{ closed }}" hint-placeholder-val="{{ false }}"><p class="closed" data-tour="closed">{{ closed }}</p></sc-if>' +
  '<main class="centre" data-tour="centre" ref="{{ setCentre }}"></main>' +
  '<footer class="status" data-tour="status"><span class="grow"></span>' +
  '<sc-if value="{{ waiting }}" hint-placeholder-val="{{ false }}"><span class="wait" role="status" data-tour="waiting">' +
  '<canvas width="32" height="32" aria-hidden="true" ref="{{ setSpin }}"></canvas><span>{{ word }}</span></span></sc-if>' +
  '</footer></div>';

class Shell extends DCLogic {
  constructor(props) {
    super(props);
    const self = this;
    const pal = stored(STORE.palette), layer = stored(STORE.layer);
    this.state = {
      layer: LAYERS.some(function (l) { return l[0] === layer; }) ? layer : DEFAULTS.layer,
      palette: pal || DEFAULTS.palette, paused: stored(STORE.motion) === 'paused', explain: false,
      route: hashRoute(), info: null, infoError: null, pals: null, pending: 0, jobs: 0
    };
    this.data = new DataLayer(function () { if (self._page) self._page.forceUpdate(); },
      { waitForJob: api.waitForJob, onPending: function (n) { self.setState({ pending: n }); } });
    this._page = null; this._pageFor = null; this._mountSeq = 0; this._centre = null;
    this._spin = null; this._raf = 0; this._t0 = 0;
    this.setCentre = function (el) { self._centre = el; };
    this.setSpin = function (el) { self._spin = el; self._animate(); };
    this.toggleExplain = function () { self.setState({ explain: !self.state.explain }); };
    this.togglePause = function () { const p = !self.state.paused; store(STORE.motion, p ? 'paused' : 'running'); self.setState({ paused: p }); };
    this._picks = {};
    LAYERS.forEach(function (l) { self._picks['layer:' + l[0]] = function () { store(STORE.layer, l[0]); self.setState({ layer: l[0] }); }; });
    api.onActivity(function (n) { self.setState({ jobs: n }); });
    window.addEventListener('hashchange', function () { self.setState({ route: hashRoute() }); });
    app.shell = { api: api, data: this.data, routes: ROUTES, ready: false, route: null,
      page: function () { return self._page; }, show: function (source) { return self._show(source, 'custom'); } };
  }

  componentDidMount() {
    const self = this;
    this._applyHtml();
    fetch('/web/shared/palettes.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (P) {
      const st = document.createElement('style');
      st.setAttribute('data-palettes', '');
      st.textContent = paletteCss(P);
      document.head.appendChild(st);
      P.order.forEach(function (name) { self._picks['pal:' + name] = function () { store(STORE.palette, name); self.setState({ palette: name }); }; });
      self.setState({ pals: P, palette: P.palettes[self.state.palette] ? self.state.palette : DEFAULTS.palette });
    }).catch(function (err) { console.error('[sbitool] palettes: ' + err); });
    api.info().then(function (info) { self.setState({ info: info }); },
      function (err) { self.setState({ infoError: err && err.error ? err.error : String(err) }); });
  }

  componentDidUpdate(prevProps, prev) {
    const s = this.state;
    if (s.palette !== prev.palette || s.pals !== prev.pals) this._applyHtml();
    if (s.info && !routeOf(s.route)) { this._goDefault(); return; }
    this._syncPage();
    if (this._page && (s.layer !== prev.layer || s.palette !== prev.palette || s.explain !== prev.explain ||
        s.paused !== prev.paused || s.pals !== prev.pals)) this._page.setProps(this._pageProps());
    if (s.paused !== prev.paused || s.palette !== prev.palette) this._animate();
    app.shell.ready = !!(s.info && s.pals);
    app.shell.route = s.route;
  }

  _applyHtml() {
    const cl = document.documentElement.classList;
    Array.from(cl).forEach(function (c) { if (c.indexOf('pal-') === 0) cl.remove(c); });
    cl.add('pal-' + this.state.palette);
  }

  _goDefault() {
    const info = this.state.info;
    const first = ROUTES.filter(function (r) { return info.engines[r.engine]; })[0] || ROUTES[0];
    history.replaceState(history.state, '', location.pathname + location.search + '#/' + first.id);
    this.setState({ route: first.id });
  }

  _colors() { const P = this.state.pals; return P ? P.palettes[this.state.palette] : null; }

  _pageProps() {
    const s = this.state, r = routeOf(s.route);
    return { layer: s.layer, palette: s.palette, colors: this._colors(), explain: s.explain, paused: s.paused,
      calm: s.paused || reducedMotion(), route: s.route, engine: r ? r.engine : null, info: s.info, api: api, data: this.data,
      marks: MARKS };
  }

  _syncPage() {
    const s = this.state, r = routeOf(s.route);
    const want = s.info && s.pals && r && s.info.engines[r.engine] ? r.id : null;
    if (this._pageFor === 'custom' && s.route === this._customRoute) return;
    if (want === this._pageFor) return;
    if (!want) { this._unmountPage(); this._pageFor = null; return; }
    if (r.page) {
      const self = this, seq = ++this._mountSeq;
      this._unmountPage(); this._pageFor = want;
      fetch(r.page, { cache: 'no-store' }).then(function (res) { return res.text(); }).then(function (src) {
        if (seq === self._mountSeq) self._mountPage(src);
      }).catch(function (err) { console.error('[sbitool] page ' + r.page + ': ' + err); });
    } else this._show(placeholderSource(r), want);
  }

  _show(source, tag) {
    ++this._mountSeq;
    this._unmountPage();
    this._pageFor = tag;
    this._customRoute = this.state.route;
    return this._mountPage(source);
  }

  _mountPage(source) {
    if (!this._centre) return null;
    // A page keeps nothing in the shared data layer between two mounts (SPEC blocks 52 and 53, settled
    // 2026-12-01 on the second tester's F1): the two layouts share one engine and its settings, so what
    // one page changed makes the other's cached answers stale. Every key is forgotten here; a panel's
    // last drawing stays available through data.previous() until its new answer comes.
    this.data.invalidate('');
    this._page = mount(source, this._centre, this._pageProps());
    return this._page;
  }

  _unmountPage() { if (this._page) { this._page.unmount(); this._page = null; } }

  _animate() {
    const self = this, el = this._spin;
    if (this._raf) { cancelAnimationFrame(this._raf); this._raf = 0; }
    if (!el) return;
    const calm = this.state.paused || reducedMotion();
    const draw = function (now) {
      if (self._spin !== el) return;
      const c = self._colors(), dpr = window.devicePixelRatio || 1, px = Math.round(16 * dpr);
      if (el.width !== px) { el.width = px; el.height = px; }
      const ctx = el.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, 16, 16);
      if (!self._t0) self._t0 = now || 0;
      spinner(ctx, 8, 8, 7, ((now || 0) - self._t0) / 1000, c ? c.accent : '#888', calm);
      if (!calm) self._raf = requestAnimationFrame(draw);
    };
    if (calm) draw(0); else this._raf = requestAnimationFrame(draw);
  }

  componentWillUnmount() { if (this._raf) cancelAnimationFrame(this._raf); this._unmountPage(); }

  renderVals() {
    const self = this, s = this.state, r = routeOf(s.route), P = s.pals;
    let closed = null;
    if (s.infoError) closed = 'The server cannot be reached: ' + s.infoError;
    else if (s.info && r && !s.info.engines[r.engine]) closed = 'No ' + r.engine + ' is open: start the viewer with ' + r.start + '.';
    const lk = r && r.link ? routeOf(r.link) : null;
    return {
      routeId: r ? r.id : '', name: r ? r.name : 'sbitool',
      link: { show: !!lk, href: lk ? '#/' + lk.id : '#', label: lk ? lk.name : '' },
      layers: LAYERS.map(function (l) { return { id: l[0], label: l[1], on: s.layer === l[0], pick: self._picks['layer:' + l[0]] }; }),
      explain: s.explain, explainLabel: s.explain ? 'Explanations on' : 'Explanations off', toggleExplain: this.toggleExplain,
      paused: s.paused, pauseLabel: s.paused ? 'Resume motion' : 'Pause motion', togglePause: this.togglePause,
      palettes: P ? P.order.map(function (name) {
        const p = P.palettes[name];
        return { id: name, name: cap(name), on: s.palette === name, ground: p.ground, line: p.line, accent: p.accent, pick: self._picks['pal:' + name] };
      }) : [],
      closed: closed, setCentre: this.setCentre,
      waiting: s.pending > 0 || s.jobs > 0, word: WORD, setSpin: this.setSpin
    };
  }
}

api.token();   // read once, before anything else touches the address
mount({ markup: MARKUP, Component: Shell }, document.body, {});
