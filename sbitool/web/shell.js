/* shell.js -- the shell of the viewer (specs/SPEC.md blocks 51 and 96; CONTRACT.md "The shell of a working layout",
 * "Layers of use", "Palettes", G1, V7).
 *
 * Over a project (block 96, 96.7; `view` without the old engines): #/ the front page (a plain one until block 103), and
 * a route per layout of shared/names.json, #/processing ..., with or without the view it opens in (#/processing/results;
 * host/address.js): a view chosen in the page is written into the address in place, so that a reload and the browser's
 * Back keep it, and an address changed to the other view turns the page that stands. A layout's page is built from its frame (pages/src/
 * build_pages.py) and mounted with its host (host/kit_host.js) as the name KIT_HOST; it brings its own bar, so the shell
 * draws none: only one line at the bottom when there is something to say (the server does not answer, a run of another
 * page). What is kept between pages lives in the store of kit_host.js, one per project opened. Without a project every
 * route is the front page. A page not built yet: LATER.
 *
 * With the old engines (`view --recordings`, `--bundle`; until block 101), as in block 51:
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
 * Diagnostics: window.__app.shell = {api, data, routes, ready, route, page(), show(source)}; over a project also host()
 * (the page's KIT_HOST), figures(o) and panels(o) (host/figures.js, for block 103), pageSource(layout). A callback of a
 * layout that throws is the kit's to survive; it is counted in window.__app.errors.
 *
 * Pure ASCII, LF only.
 */

import { mount, adapterOf, DCLogic, app } from './runtime.js';
import * as api from './api.js';
import { DataLayer, spinner, waiting, WORD } from './data.js';
import { createKitHost, newStore } from './host/kit_host.js';
import { drawFigures, panels } from './host/figures.js';
import { pickFolder } from './host/folders.js';
import { readAddress, addressOf } from './host/address.js';
import { readRecent, addRecent, removeRecent, setRecentFound } from './front_model.js';

/** The layouts. page: null (the placeholder) or the URL of the page's source, e.g. '/web/pages/x.dc.html'. */
export const ROUTES = [
  { id: 'workbench', engine: 'workbench', name: 'Preprocessing workbench', link: 'analysis', page: '/web/pages/workbench.dc.html',
    start: 'python3 -m sbitool view --recordings FOLDER --adapter NAME' },
  { id: 'analysis', engine: 'workbench', name: 'Data analysis', link: 'workbench', page: '/web/pages/analysis.dc.html',
    start: 'python3 -m sbitool view --recordings FOLDER --adapter NAME' },
  { id: 'session', engine: 'session', name: 'Session', link: null, page: '/web/pages/session.dc.html',
    start: 'python3 -m sbitool view --bundle FILE --recording PATH --adapter NAME' }
];
export const FRONT = 'front';
export const LATER = 'This layout comes with a later block';
export const LINES = {
  down: 'The server does not answer',
  key: 'This address has no valid key: open the address printed in the terminal',
  project: 'Another project was opened in another tab',
  none: 'No project is open'
};
/** The text of a layout's page, or null when it is not built yet. */
export async function pageSource(layout) {
  const r = await fetch('/web/pages/' + layout + '.dc.html', { cache: 'no-store' });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error('the page of ' + layout + ': HTTP ' + r.status);
  return r.text();
}
export const LAYERS = [['guided', 'Guided'], ['standard', 'Standard'], ['expert', 'Expert'], ['author', 'Author']];
export const DEFAULTS = { layer: 'guided', palette: 'rose' };
/** The waiting mark's drawing, for the pages (their logic is classic JS and cannot import). */
export const MARKS = { waiting: waiting, spinner: spinner, word: WORD };
export const STORE = { layer: 'sbitool.layer', palette: 'sbitool.palette', motion: 'sbitool.motion' };

function stored(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
function store(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* storage refused */ } }
function routeOf(id) { return ROUTES.filter(function (r) { return r.id === id; })[0] || null; }
function here() { return readAddress(location.hash); }
/** The address changed in place: no entry in the browser's history, no event. */
function writeAddress(route, view) { history.replaceState(history.state, '', location.pathname + location.search + addressOf(route, view)); }
function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
/** Whether `view` was started with an engine of block 50: then this is its shell, and no project can be opened. */
function isOld(info) { return !!(info.engines.workbench || info.engines.session); }
function tag(name, cls, text) { const e = document.createElement(name); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
function button(label, tour, act, cls) { const b = tag('button', cls || 'btn', label); b.type = 'button'; b.setAttribute('data-tour', tour); b.addEventListener('click', act); return b; }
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
  '<sc-if value="{{ old }}" hint-placeholder-val="{{ true }}"><header class="top" data-tour="top"><span class="brand">{{ name }}</span>' +
  '<sc-if value="{{ link.show }}" hint-placeholder-val="{{ true }}"><a class="btn quiet" data-tour="link" href="{{ link.href }}">{{ link.label }}</a></sc-if>' +
  '<span class="grow"></span>' +
  '<nav class="tabs" data-tour="layers" aria-label="Layer of use"><sc-for list="{{ layers }}" as="q" hint-placeholder-count="4">' +
  '<button type="button" class="tab" data-layer="{{ q.id }}" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}">{{ q.label }}</button></sc-for></nav>' +
  '<button type="button" class="btn" data-tour="explain-switch" role="switch" aria-checked="{{ explain }}" onClick="{{ toggleExplain }}">{{ explainLabel }}</button>' +
  '<button type="button" class="btn" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>' +
  '<div class="grp" data-tour="palettes" role="group" aria-label="Palette"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4">' +
  '<button type="button" class="sw" data-palette="{{ p.id }}" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}">' +
  '<span style="background: {{ p.ground }}; border: 1px solid {{ p.line }}"><span style="background: {{ p.accent }}"></span></span></button></sc-for></div>' +
  '</header></sc-if>' +
  '<sc-if value="{{ closed }}" hint-placeholder-val="{{ false }}"><p class="closed" data-tour="closed">{{ closed }}</p></sc-if>' +
  '<main class="centre" data-tour="centre" ref="{{ setCentre }}"></main>' +
  '<sc-if value="{{ line }}" hint-placeholder-val="{{ false }}"><div class="app-line" role="alert" data-tour="app-line"><p>{{ line }}</p>' +
  '<sc-if value="{{ lineAct.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" data-tour="app-act" onClick="{{ lineAct.go }}">{{ lineAct.label }}</button></sc-if></div></sc-if>' +
  '<sc-if value="{{ opening }}" hint-placeholder-val="{{ false }}"><div class="app-line" role="status" data-tour="opening"><canvas class="app-spin" width="88" height="88" aria-hidden="true" ref="{{ setSpin }}"></canvas><p>{{ word }}</p></div></sc-if>' +
  '<sc-if value="{{ notice }}" hint-placeholder-val="{{ false }}"><p class="app-notice" role="status" data-tour="notice">{{ notice }}</p></sc-if>' +
  '<sc-if value="{{ old }}" hint-placeholder-val="{{ true }}"><footer class="status" data-tour="status"><span class="grow"></span>' +
  '<sc-if value="{{ waiting }}" hint-placeholder-val="{{ false }}"><span class="wait" role="status" data-tour="waiting">' +
  '<canvas width="32" height="32" aria-hidden="true" ref="{{ setSpin }}"></canvas><span>{{ word }}</span></span></sc-if>' +
  '</footer></sc-if></div>';

class Shell extends DCLogic {
  constructor(props) {
    super(props);
    const self = this;
    const pal = stored(STORE.palette), layer = stored(STORE.layer);
    this.state = {
      layer: LAYERS.some(function (l) { return l[0] === layer; }) ? layer : DEFAULTS.layer,
      palette: pal || DEFAULTS.palette, paused: stored(STORE.motion) === 'paused', explain: false,
      route: here().route, view: here().view, info: null, infoError: null, pals: null, pending: 0, jobs: 0,
      names: null, project: undefined, epoch: null, line: null, act: null, opening: false, notice: null, server: 'up'
    };
    // over a project
    this._store = null; this._host = null; this._at = null; this._openSeq = 0; this._watchT = 0; this._ping = 0;
    this._showIt = function () { self._newProject(); };
    api.onServer(function (what) { self._serverIs(what); });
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
    window.addEventListener('hashchange', function () {
      const a = here(), stays = a.route === self.state.route;
      self.setState(a);
      if (stays && a.view && self._host) self._host.showView(a.view);      // the page stands: it turns to that view
    });
    app.shell = { api: api, data: this.data, routes: ROUTES, ready: false, route: null,
      host: function () { return self._host; }, pageSource: pageSource,
      figures: function (o) { return drawFigures(Object.assign({ api: api, source: pageSource, names: self._layoutNames() }, o)); },
      panels: function (o) { return panels(Object.assign({ api: api, source: pageSource, names: self._layoutNames() }, o)); },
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
    fetch('/web/shared/names.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (n) { self.setState({ names: n }); })
      .catch(function (err) { console.error('[sbitool] names: ' + err); });
    api.info().then(function (info) { self.setState({ info: info }); if (!isOld(info)) self._newProject(); },
      function (err) { self.setState({ infoError: err && err.status === 401 ? LINES.key : 'The server cannot be reached: ' + (err && err.error ? err.error : String(err)) }); });
  }

  componentDidUpdate(prevProps, prev) {
    const s = this.state;
    if (s.palette !== prev.palette || s.pals !== prev.pals) this._applyHtml();
    if (s.info && !isOld(s.info)) { this._syncProject(); app.shell.ready = !!(s.pals && s.names && s.project !== undefined && !s.opening); app.shell.route = s.route || FRONT; return; }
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
    writeAddress(first.id, null);
    this.setState({ route: first.id, view: null });
  }

  // ---------------------------------------------------------------- over a project (block 96)
  _layouts() { return this.state.names ? this.state.names.layouts : []; }
  _layoutNames() { const o = {}; this._layouts().forEach(function (l) { o[l.id] = l.name; }); return o; }

  /** Asks which project is open now; every page opened from here on is that project's. */
  async _newProject() {
    this._leave();
    this.setState({ line: null, act: null, project: undefined });
    try {
      const d = await api.project();
      this._store = newStore(api, d.project ? d.project.folder : null);
      if (d.project) { addRecent({ name: d.project.name, folder: d.project.folder }); this._palette(d.project.settings.palette); }
      this.setState({ project: d.project, epoch: d.epoch });
    } catch (err) { if (err.status !== 401) this.setState({ line: api.problemOf(err).line, act: null }); }
  }
  _palette(name) { const P = this.state.pals; if (!P || P.palettes[name]) { store(STORE.palette, name); this.setState({ palette: name }); } }

  _serverIs(what) {
    const self = this;
    clearInterval(this._ping);
    if (what === 'down') this._ping = setInterval(function () { api.info().catch(function () { /* asked again */ }); }, api.RETRY_MS);
    this.setState({ server: what });
    if (what === 'key') { this._leave(); this.setState({ line: LINES.key, act: null }); }
    if (what === 'project') { this._leave(); this.setState({ line: LINES.project, act: { label: 'Show it', go: self._showIt } }); }
  }

  /** Brings the centre to the route and the project of the state. */
  _syncProject() {
    const s = this.state;
    if (!s.pals || !s.names || s.project === undefined || s.server === 'key' || s.server === 'project' || !this._centre) return;
    const layout = this._layouts().filter(function (l) { return l.id === s.route; })[0];
    if (s.route && (!layout || !s.project)) { writeAddress(null, null); this.setState({ route: null, view: null }); return; }
    const want = (layout ? layout.id : FRONT) + ' ' + s.epoch;
    if (want === this._at) return;
    this._leave();
    this._at = want;
    if (layout) this._openLayout(layout.id); else this._front();
  }

  _leave() {
    this._openSeq++;
    this._at = null;
    clearInterval(this._watchT);
    if (this._host) this._host.dispose();
    this._unmountPage();                               // after dispose: the kit tells its last changes while it leaves
    this._host = null;
    if (this._centre) this._centre.textContent = '';
    if (this.state.opening || this.state.line || this.state.notice) this.setState({ opening: false, line: null, act: null, notice: null });
  }

  async _openLayout(id) {
    const self = this, seq = this._openSeq, live = function () { return seq === self._openSeq; };
    this.setState({ opening: true, line: null, act: null });
    let host = null;
    try {
      const text = await pageSource(id);
      if (!live()) return;
      const adapt = text === null ? null : adapterOf(text);
      if (!adapt) { this.setState({ opening: false, line: LATER, act: { label: 'Front page', go: function () { location.hash = '#/'; } } }); return; }
      host = await createKitHost({ api: api, layout: id, adapt: adapt, store: this._store, names: this._layoutNames(), pick: pickFolder,
        notice: function (t) { if (live()) self.setState({ notice: t }); } });
      if (!live()) { host.dispose(); return; }
      host.onView = function (v) { if (live() && here().route === id) { writeAddress(id, v); self.setState({ view: v }); } };      // the user's switch, told by the kit (H7)
      host.onSetting = function (key, value) { if (key === 'pal') self._palette(value); };
      host.view = here().route === id ? here().view : null;      // the address as it is now, after the host's questions
      this._host = host;
      this._palette(host.settings.palette);
      this._page = mount(text, this._centre, {}, { KIT_HOST: host });
      this._watchT = setInterval(function () { self._countErrors(); }, 500);
      this.setState({ opening: false });
    } catch (err) {
      if (!live()) return;
      if (host && !this._page) { host.dispose(); this._host = null; }
      const p = api.problemOf(err);
      if (!err || err.status === undefined && !err.line) { app.errors.push('page ' + id + ': ' + (err && err.stack ? err.stack : err)); console.error('[sbitool] page ' + id + ': ', err); }
      if (this.state.server !== 'key' && this.state.server !== 'project') {
        this.setState({ opening: false, line: p.name + ': ' + p.line, act: { label: 'Front page', go: function () { location.hash = '#/'; } } });
      }
    }
  }
  // the kit survives a layout's callback that throws and records it in _cbErr (kit README, 2026-12-02 (3))
  _countErrors() {
    const c = this._page && this._page.instance, all = (c && c._cbErr) || [], n = this._page ? this._page._counted || 0 : 0;
    all.slice(n).forEach(function (e) { app.errors.push('layout: ' + e); });
    if (this._page) this._page._counted = all.length;
  }

  // The front page until block 103: which project is open, the way to another one, the layouts.
  _front() {
    const self = this, P = this.state.project, root = document.createElement('div'), line = tag('p', 'fr-problem', '');
    root.className = 'fr';
    line.setAttribute('role', 'alert');
    const tell = function (err) { const p = api.problemOf(err); line.textContent = (err.problems && err.problems.length ? err.problems.map(function (q) { return q.line; }).join('; ') : p.line); };
    const go = function (ask, failed) { line.textContent = ''; ask.then(function () { self._newProject(); }, function (err) { tell(err); if (failed) failed(err); }); };
    const open = function (folder) { go(api.openProject(folder), function (err) { if (err.status === 400) setRecentFound(folder, false); }); };
    root.appendChild(tag('h1', '', P ? P.name : 'sbitool'));
    root.appendChild(tag('p', 'fr-at mono', P ? P.folder : LINES.none));
    const row = tag('div', 'fr-row');
    row.appendChild(button('New', 'fr-new', function () { form.hidden = !form.hidden; if (!form.hidden) name.focus(); }));
    row.appendChild(button('Open', 'fr-open', async function () {
      const d = await pickFolder({ api: api, title: 'Open a project', button: 'Open', start: P ? P.folder.slice(0, P.folder.lastIndexOf('/')) : null, accept: function () { return true; } });
      if (d !== null) open(d);
    }));
    root.appendChild(row);
    const form = tag('form', 'fr-form'), name = tag('input', 'fd-path'), parent = tag('input', 'fd-path mono');
    form.hidden = true;
    name.setAttribute('aria-label', 'Name'); name.placeholder = 'Name'; parent.setAttribute('aria-label', 'In the folder'); parent.placeholder = 'In the folder';
    form.appendChild(name); form.appendChild(parent);
    form.appendChild(button('Browse', 'fr-browse', async function () { const d = await pickFolder({ api: api, title: 'In the folder', button: 'Choose', start: parent.value || null }); if (d !== null) parent.value = d; }));
    const create = button('Create', 'fr-create', function () {});
    create.type = 'submit'; form.appendChild(create);
    form.addEventListener('submit', function (e) { e.preventDefault(); go(api.createProject({ parent: parent.value.trim(), name: name.value.trim() })); });
    root.appendChild(form); root.appendChild(line);
    if (P) {
      const nav = tag('nav', 'fr-list'); nav.setAttribute('aria-label', 'Layouts');
      this._layouts().forEach(function (l) { const a = tag('a', 'btn', l.name); a.href = '#/' + l.id; nav.appendChild(a); });
      root.appendChild(nav);
    }
    const old = readRecent().filter(function (r) { return !P || r.folder !== P.folder; });
    if (old.length) {
      root.appendChild(tag('h2', '', 'Recent projects'));
      const ul = tag('ul', 'fr-recent');
      old.forEach(function (r) {
        const li = tag('li', ''), b = button(r.name, 'fr-recent-open', function () { open(r.folder); });
        b.appendChild(tag('span', 'fd-kind mono', r.folder + (r.found ? '' : ' \u00b7 not found')));
        li.appendChild(b); li.appendChild(button('Remove', 'fr-recent-remove', function () { removeRecent(r.folder); li.remove(); }, 'btn quiet'));
        ul.appendChild(li);
      });
      root.appendChild(ul);
    }
    this._centre.appendChild(root);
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
      const c = self._colors(), dpr = window.devicePixelRatio || 1, side = el.className === 'app-spin' ? 44 : 16, px = Math.round(side * dpr);
      if (el.width !== px) { el.width = px; el.height = px; }
      const ctx = el.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, side, side);
      if (!self._t0) self._t0 = now || 0;
      spinner(ctx, side / 2, side / 2, 7 * side / 16, ((now || 0) - self._t0) / 1000, c ? c.accent : '#888', calm);
      if (!calm) self._raf = requestAnimationFrame(draw);
    };
    if (calm) draw(0); else this._raf = requestAnimationFrame(draw);
  }

  componentWillUnmount() { if (this._raf) cancelAnimationFrame(this._raf); this._unmountPage(); }

  renderVals() {
    const self = this, s = this.state, r = routeOf(s.route), P = s.pals;
    const old = !!s.info && isOld(s.info), over = !!s.info && !old;
    let closed = null;
    if (s.infoError) closed = s.infoError;
    else if (s.info && old && r && !s.info.engines[r.engine]) closed = 'No ' + r.engine + ' is open: start the viewer with ' + r.start + '.';
    const lk = r && r.link ? routeOf(r.link) : null;
    return {
      old: old, line: over ? s.line : null, lineAct: { show: !!s.act, label: s.act ? s.act.label : '', go: s.act ? s.act.go : null },
      opening: over && s.opening, notice: over ? (s.server === 'down' ? LINES.down : s.notice) : null,
      routeId: over ? s.route || FRONT : r ? r.id : '', name: r ? r.name : 'sbitool',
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
