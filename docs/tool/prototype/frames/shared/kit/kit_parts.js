// The kit's parts usable OUTSIDE a kit layout (D-246, step 2b): the front page and the model builder take them from here,
// and the kit's own shell takes its tables and models from here too, so that there is ONE of each.
// Each part is a function that builds plain DOM into the document of the element it is given, and needs only kit.css
// (kit_build.parts_css(): the palettes' classes and the kt- classes) with `kt-tokens pal-<name>` on an ancestor.
//   names:     KIT_NAMES (shared/names.json, inlined by kit_build), KIT_STATES, KIT_LAYOUTS, KIT_PAGE_KINDS
//   models:    kitSegs(text), kitLitSources(sources), kitProblemsHead(problems), kitSettingsModel(v, pals, page),
//              kitTourRect(rect), kitCoachPlace(ring, vw, vh, top), kitFormat() (the ONE formatter), kitPlain(text)
//   parts:     kitIcon, kitButton, kitChip, kitSeg, kitStatusIcon, kitInfoButton, kitPopover, kitSettingsMenu,
//              kitApplySettings, kitLayoutsMenu, kitTopbar, kitCard, kitRow, kitField, kitTextField, kitProblems, kitProblemsCount, kitTourList, kitTourRunner
// (kit_stepper.js is the seventh part: kitStepper.) README.md, "Added 2026-12-02 (7)", has a usage example of each.
// ASCII only.
var KIT_N = (typeof KIT_NAMES !== 'undefined' && KIT_NAMES) || {};
// the eight states (U9): one name (shared/names.json "states") and one mark each; the colour is a palette variable
var KIT_STATES = (function () {
  var N = KIT_N.states || {}, D = { notrun: 'Not run', waiting: 'Waiting', running: 'Running', done: 'Done', stale: 'Out of date', failed: 'Failed', blocked: 'Blocked', flagged: 'Flagged' };
  var I = { notrun: 'M8 2.6a5.4 5.4 0 1 0 .01 0z', waiting: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M8 8h.01',
    running: 'M8 2.6v1.8 M8 11.6v1.8 M2.6 8h1.8 M11.6 8h1.8 M4.2 4.2l1.3 1.3 M10.5 10.5l1.3 1.3 M4.2 11.8l1.3-1.3 M10.5 5.5l1.3-1.3',
    done: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M5.4 8.2l1.8 1.8 3.5-3.7', stale: 'M12.9 6.4A5.2 5.2 0 1 0 13.2 9.4 M13.2 3.2v3.3H9.9',
    failed: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M5.8 5.8l4.4 4.4 M10.2 5.8l-4.4 4.4', blocked: 'M8 2.6l5.9 10.4H2.1z M8 6.6v3 M8 11.3v.05',
    flagged: 'M4 13.5V2.5 M4 3h7.5l-1.8 2.7 1.8 2.7H4' };
  var V = { notrun: 'muted', waiting: 'ink', running: 'accent', done: 'ok', stale: 'accent3', failed: 'flag', blocked: 'flag', flagged: 'flag' }, S = {};
  Object.keys(D).forEach(function (k) { S[k] = { id: k, name: N[k] || D[k], icon: I[k], cssVar: '--' + V[k] }; });
  // a row that names a source (2026-12-22): listed, or not listed yet; not a run's state, so names.json keeps them apart ("row_states")
  var RN = KIT_N.row_states || {}; S.listed = { id: 'listed', name: RN.listed || 'Listed', icon: 'M3 4.5h10 M3 8h4.5 M3 11.5h3.5 M8.9 10.9l1.7 1.7 3-3.4', cssVar: '--ok' };
  S.notlisted = { id: 'notlisted', name: RN.notlisted || 'Not listed yet', icon: 'M3 4.5h10 M3 8h4.5 M3 11.5h3.5 M11.3 8.7a2.2 2.2 0 1 0 .01 0z', cssVar: '--muted' };
  // the panels' older kind names, kept as aliases
  S.computing = S.running; S.ok = S.done; S.needs = S.blocked; S.refused = S.blocked; S.flag = S.flagged; return S; })();
// the rail's page kinds (U5): kind -> name and icon; no two icons alike
var KIT_PAGE_KINDS = { model: { name: 'Model', icon: 'M4 3.5h12v13H4z M7 7h6 M7 10h6 M7 13h3' }, data: { name: 'Data', icon: 'M4 5c0-1.4 2.7-2.5 6-2.5s6 1.1 6 2.5v10c0 1.4-2.7 2.5-6 2.5s-6-1.1-6-2.5z M4 5c0 1.4 2.7 2.5 6 2.5s6-1.1 6-2.5 M4 10c0 1.4 2.7 2.5 6 2.5s6-1.1 6-2.5' },
  metadata: { name: 'Metadata', icon: 'M5 3.5h10v13H5z M7.5 7h5 M7.5 10h5 M7.5 13h2.5 M3 6.5h2 M3 10h2 M3 13.5h2' }, state: { name: 'State', icon: 'M4 5h3v3H4z M13 5h3v3h-3z M8.5 14h3v3h-3z M7 6.5h6 M5.5 8v4.5 M14.5 8v4.5 M5.5 12.5l3.5 3 M14.5 12.5l-3.5 3' },
  compliance: { name: 'Compliance', icon: 'M10 2.5l6 2.5v4.5c0 4-2.7 6.9-6 8-3.3-1.1-6-4-6-8V5z M7 10l2.2 2.2L13.5 8' }, recordings: { name: 'Recordings', icon: 'M2.5 10h2l1.5-4 2 8 2-10 2 9 1.5-3h4' },
  simulations: { name: 'Simulations', icon: 'M4 16V8 M8 16V4 M12 16V10 M16 16V6 M2.5 16.5h15' }, help: { name: 'Help', icon: 'M10 3a7 7 0 1 0 .01 0z M10 9v5 M10 6.5v.5' } };
// the layouts and the model builder, in one fixed order (U6), from shared/names.json "layouts" (U11)
var KIT_LAYOUTS = KIT_N.layouts || [{ id: 'processing', name: 'Processing', file: 'Processing.dc.html' }, { id: 'diagnostics', name: 'Network diagnostics', file: 'Diagnostics.dc.html' },
  { id: 'posteriors', name: 'Posteriors', file: 'Posteriors.dc.html' }, { id: 'embeddings', name: 'Embeddings', file: 'Embeddings.dc.html' }, { id: 'builder', name: 'Model builder', file: 'Builder.dc.html' }];
var KIT_PART_ICONS = { gear: 'M8 5.6a2.4 2.4 0 1 0 .01 0z M8 1.6v1.9 M8 12.5v1.9 M1.6 8h1.9 M12.5 8h1.9 M3.5 3.5l1.3 1.3 M11.2 11.2l1.3 1.3 M3.5 12.5l1.3-1.3 M11.2 4.8l1.3-1.3',
  info: 'M8 2.6a5.4 5.4 0 1 0 .01 0z M8 7.3v4 M8 5.1v.05', close: 'M4 4l8 8 M12 4l-8 8', warn: 'M8 2.6l5.9 10.4H2.1z M8 6.6v3 M8 11.3v.05' };
var KIT_LAYER_IDS = ['guided', 'standard', 'expert', 'author'];
// ------------------------------------------------------------------ models (pure; the kit's shell uses them too)
// text with _{sub} and ^{sup} -> segments {t, pl, sub, sup, h, kids}. A mark may hold marks, one level (m^{k_{j}}): then `kids` are
// its own segments, `t` its text read flat and `h` is empty; without marks inside `h` is `t` and `kids` is empty. So the markup
// writes h, then the kids (kit_build.seg). A mark three deep is read flat (kit_check fails on it); one never closed is text.
function kitSegs(t, deep) { var out = [], i = 0, last = 0, n, e; t = String(t || ''); deep = deep || 0;
  function open(k) { return (t.charAt(k) === '_' || t.charAt(k) === '^') && t.charAt(k + 1) === '{'; }
  function plain(a, b) { if (b > a) out.push({ t: t.slice(a, b), pl: true, sub: false, sup: false, h: '', kids: [] }); }
  while (i < t.length) { if (!open(i)) { i++; continue; }
    for (e = i + 2, n = 1; e < t.length; e++) { if (open(e)) { n++; e++; } else if (t.charAt(e) === '}' && --n === 0) break; }
    if (e >= t.length) { i += 2; continue; }
    plain(last, i); var c = t.slice(i + 2, e), K = /[_^]\{/.test(c) ? kitSegs(c, deep + 1) : [], f = K.length ? K.map(function (g) { return g.t; }).join('') : c;
    if (deep) K = []; out.push({ t: f, pl: false, sub: t.charAt(i) === '_', sup: t.charAt(i) === '^', h: K.length ? '' : f, kids: K }); i = last = e + 1; }
  plain(last, t.length); return out.length ? out : [{ t: '', pl: true, sub: false, sup: false, h: '', kids: [] }]; }
// D-243 point 4: the Sources part holds literature only (tags kb, full, abstract, preprint), plain, the DOI as a link
function kitLitSources(sources) { var LIT = { kb: 1, full: 1, abstract: 1, preprint: 1 };
  return (sources || []).filter(function (q) { return LIT[q.tag]; }).map(function (q) { var doi = q.doi ? String(q.doi).replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:)/, '') : ''; return { text: q.text, hasDoi: !!doi, doi: doi, href: doi ? 'https://doi.org/' + doi : '' }; }); }
// U9 / V7.4: "Problems n", then "a cannot be written \u00b7 b advice"
// a Problem's tag: advice, or what the refusal prevents on the route: 'local' the run, else the writing (README (28), 37)
function kitSev(q, route) { return q.severity !== 'refuse' ? 'advice' : route === 'local' ? 'prevents the run' : 'cannot be written'; }
function kitProblemsHead(probs, route) { probs = probs || []; var w = route === 'local' ? function (n) { return n + (n === 1 ? ' prevents' : ' prevent') + ' the run'; } : function (n) { return n + ' cannot be written'; }; var r = probs.filter(function (q) { return q.severity === 'refuse'; }).length, a = probs.length - r;
  return { n: probs.length, refuse: r, advice: a, head: 'Problems ' + probs.length, sub: (r ? w(r) : '') + (r && a ? ' \u00b7 ' : '') + (a ? a + ' advice' : ''), label: 'Problems ' + probs.length + ' \u00b7 ' + (r ? w(r) : '') + (r && a ? ', ' : '') + (a ? a + ' advice' : '') }; }
// U3: the settings menu's sections; v = {layer, explain, motion, palette}; page = {title, items: [{id, label, on?, checked?}]}
function kitSettingsModel(v, pals, page) { v = v || {}; pals = pals || (typeof KIT_PALS !== 'undefined' ? KIT_PALS : { order: [], palettes: {} });
  function cap(n) { return n.charAt(0).toUpperCase() + n.slice(1); }
  var S = [{ head: 'Layer', items: KIT_LAYER_IDS.map(function (n) { var on = v.layer === n; return { id: 'settings-layer-' + n, role: 'menuitemradio', key: 'layer', value: n, on: on, mark: on ? '\u2713' : '', label: cap(n), tag: '' }; }) },
    { head: 'Explanations', items: [{ id: 'settings-explain', role: 'menuitemcheckbox', key: 'explain', value: !v.explain, on: !!v.explain, mark: '', label: 'Explanations', tag: v.explain ? 'On' : 'Off' }] },
    { head: 'Motion', items: [{ id: 'settings-motion', role: 'menuitemcheckbox', key: 'motion', value: v.motion === false, on: v.motion !== false, mark: '', label: 'Motion', tag: v.motion === false ? 'Off' : 'On' }] },
    { head: 'Palette', items: pals.order.map(function (n) { var on = v.palette === n, p = pals.palettes[n]; return { id: 'settings-palette-' + n, role: 'menuitemradio', key: 'palette', value: n, on: on, mark: on ? '\u2713' : '', label: cap(n), tag: '', ground: p.ground, accent: p.accent }; }) }];
  if (page && (page.items || []).length) S.push({ head: page.title, page: true, items: page.items.map(function (q) { var sw = q.on !== undefined; return { id: 'settings-page-' + q.id, role: sw ? 'menuitemcheckbox' : 'menuitem', key: 'page', value: q.id, on: !!q.on, mark: q.checked ? '\u2713' : '', label: q.label, tag: sw ? (q.on ? 'On' : 'Off') : '', item: q }; }) });
  return S; }
// the tour's highlight: the target's rectangle, 3 px out
function kitTourRect(b) { return { x: Math.round(b.left - 3), y: Math.round(b.top - 3), w: Math.round(b.width + 6), h: Math.round(b.height + 6) }; }
// the coach card (320 px): right of the target, else left, else below, else above; never over it; inside the window under `top`
// the coach card (320 px wide): right of the target, else left, else below, else above, the first side where a card of its
// MEASURED height (ch; 300 when not measured yet) does not cover the target; when none is free, the side that covers the
// least of the target's area (2026-12-13). Inside the window under `top`; the card's height is at most the window allows.
function kitCoachPlace(r, vw, vh, top, ch) { var cw = 320, maxH = Math.min(300, vh - top - 16), h = ch > 0 ? Math.min(ch, maxH) : maxH, best = null, cands = [];
  [[r.x + r.w + 12, r.y], [r.x - cw - 12, r.y], [r.x, r.y + r.h + 12], [r.x, r.y - h - 12]].forEach(function (c, i) { var x = Math.max(8, Math.min(vw - cw - 8, c[0])), y = Math.max(top + 4, Math.min(vh - h - 8, c[1]));
    var ix = Math.max(0, Math.min(x + cw, r.x + r.w) - Math.max(x, r.x)), iy = Math.max(0, Math.min(y + h, r.y + r.h) - Math.max(y, r.y)); cands.push({ x: x, y: y, cover: ix * iy, side: ['right', 'left', 'below', 'above'][i] }); });
  cands.forEach(function (c) { if (!best || (best.cover > 0 && c.cover < best.cover)) best = c; });   // the first free side in order; else the least covered
  return { x: best.x, y: best.y, w: cw, h: maxH, used: h, side: best.side, cover: best.cover }; }
// ------------------------------------------------------------------ the formatter (U7), one for the layouts, the pages and the drawings
// kitFormat() -> {decimals(step), fmt(v, ticks), fmtx: {num, unit, span, range, pct, level, alpha, axis, minus}}. fmtx.num(v, dec,
// sep): `sep` true puts a thin space between the thousands of a count (303 303), a text puts that text; without it none.
function kitFormat() { var D = {};
  // a tick's label: as many decimals as the tick step needs (0.25 -> 2, 0.5 -> 1, 5 -> 0), the same for every tick of
  // an axis; scientific form when the step is below 0.001 or the values reach 1e6
  D.decimals = function (step) { step = Math.abs(step); if (!(step > 0) || !isFinite(step)) return 0;
    for (var d = 0; d <= 6; d++) { var x = step * Math.pow(10, d); if (Math.abs(x - Math.round(x)) < 1e-6 * Math.max(1, x)) return d; } return 6; };
  D.fmt = function (v, ticks) {
    var st = ticks && ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 0, mx = ticks && ticks.length ? Math.max.apply(null, ticks.map(Math.abs)) : Math.abs(v);
    if (st > 0 && (st < 1e-3 || mx >= 1e6)) { var e = Math.floor(Math.log10(Math.max(mx, st))), dm = Math.min(4, D.decimals(st / Math.pow(10, e))); return v === 0 ? '0' : v.toExponential(dm).replace('e+', 'e').replace(/-/g, '\u2212'); }
    var s = v.toFixed(st > 0 ? D.decimals(st) : (Math.abs(v) >= 100 || v === Math.round(v) ? 0 : 2)); if (/^-0(\.0*)?$/.test(s)) s = s.slice(1); return s.replace(/^-/, '\u2212');
  };
  D.fmtx = {
    minus: function (s) { return String(s).replace(/(^|[\s(\[])-(?=\d)/g, '$1\u2212'); },
    num: function (v, dec, sep) { if (!isFinite(v)) return String(v); var s = Number(v).toFixed(dec === undefined ? D.decimals(Math.abs(v)) : dec); if (/^-0(\.0*)?$/.test(s)) s = s.slice(1); if (sep) s = s.replace(/^(-?\d+)/, function (w) { return w.replace(/\B(?=(\d{3})+$)/g, sep === true ? '\u2009' : sep); }); return s.replace(/^-/, '\u2212'); },
    unit: function (u) { return String(u || '').replace(/(^|[^A-Za-z])u(?=[sVAm]\b|Hz\b)/g, '$1\u00b5').replace(/\bmicro/g, '\u00b5'); },
    span: function (a, b, unit) { return D.fmtx.num(a, 2) + ' \u2013 ' + D.fmtx.num(b, 2) + (unit ? ' ' + D.fmtx.unit(unit) : ''); },
    range: function (a, b, unit, dec) { return D.fmtx.num(a, dec) + ' \u2013 ' + D.fmtx.num(b, dec) + (unit ? ' ' + D.fmtx.unit(unit) : ''); },
    pct: function (x, dec) { return D.fmtx.num(100 * x, dec === undefined ? 1 : dec) + ' %'; },
    level: function (x) { return D.fmtx.num(100 * x, D.decimals(100 * x)) + ' %'; },
    alpha: function (x) { return D.fmtx.num(x, Math.max(2, D.decimals(x))); },
    axis: function (q, unit) { q = String(q || ''); if (/^[A-Z][a-z]/.test(q)) q = q.charAt(0).toLowerCase() + q.slice(1); return unit ? q + ', ' + D.fmtx.unit(unit) : q; }
  };
  return D; }
// a typed number outside its range, in words ('' when inside); an end of null or an infinite one is open: nothing is refused there
function kitOutside(what, x, lo, hi, unit) { lo = lo === null || lo === undefined ? -Infinity : lo; hi = hi === null || hi === undefined ? Infinity : hi; if (!(x < lo || x > hi)) return '';
  return what + (hi === Infinity ? ' is below ' + lo + unit + ', the smallest value allowed.' : lo === -Infinity ? ' is above ' + hi + unit + ', the largest value allowed.' : ' is outside ' + lo + ' to ' + hi + unit + '.'); }
// text with _{sub} and ^{sup} as plain text, for a name read aloud or shown on hover
function kitPlain(t) { return kitSegs(t === undefined || t === null ? '' : t).map(function (g) { return g.t; }).join(''); }
// ------------------------------------------------------------------ DOM helpers
function kitDoc(x) { return x && x.createElement ? x : x && x.ownerDocument ? x.ownerDocument : document; }
function kitEl(doc, tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = String(text); return e; }
function kitIcon(doc, path, size) { doc = kitDoc(doc); size = size || 16; var NS = 'http://www.w3.org/2000/svg', s = doc.createElementNS(NS, 'svg'), p = doc.createElementNS(NS, 'path');
  s.setAttribute('width', size); s.setAttribute('height', size); s.setAttribute('viewBox', '0 0 ' + size + ' ' + size); s.setAttribute('aria-hidden', 'true');
  p.setAttribute('d', path); p.setAttribute('fill', 'none'); p.setAttribute('stroke', 'currentColor'); p.setAttribute('stroke-width', size > 16 ? '1.5' : '1.4'); p.setAttribute('stroke-linecap', 'round'); p.setAttribute('stroke-linejoin', 'round');
  s.appendChild(p); return s; }
function kitRich(el, text) { var doc = kitDoc(el); function put(to, gs) { gs.forEach(function (g) { if (g.pl) to.appendChild(doc.createTextNode(g.t)); else if (g.kids.length) { var m = kitEl(doc, g.sub ? 'sub' : 'sup', ''); put(m, g.kids); to.appendChild(m); } else to.appendChild(kitEl(doc, g.sub ? 'sub' : 'sup', '', g.t)); }); } put(el, kitSegs(text)); return el; }
// where a part's floating boxes go: the nearest ancestor carrying the tokens (kt-tokens, or a kit layout's root kt), so that
// they take its palette; the body otherwise
function kitHost(el) { var doc = kitDoc(el); for (var e = el; e && e !== doc; e = e.parentNode) { var c = ' ' + (e.className && e.className.baseVal === undefined ? e.className : '') + ' '; if (c.indexOf(' kt-tokens ') >= 0 || c.indexOf(' kt ') >= 0) return e; }
  var t = doc.querySelector ? doc.querySelector('.kt-tokens') : null; return t || doc.body; }
// a click handler on a page's own button: a part mounted again on the same button replaces its handler, never adds a second
function kitClick(btn, key, fn) { if (btn[key]) btn.removeEventListener('click', btn[key]); btn[key] = fn; btn.addEventListener('click', fn); }
function kitTour(el, t) { if (t) el.setAttribute('data-tour', t); return el; }
// ------------------------------------------------------------------ buttons, chips, segments
// o: {kind: 'primary' | 'quiet' | '', small, onClick, title, disabled, href, icon (a path), tour, id}
function kitButton(doc, label, o) { doc = kitDoc(doc); o = o || {}; var e = kitEl(doc, o.href ? 'a' : 'button', 'kt-btn' + (o.kind === 'primary' ? ' kt-pri' : o.kind === 'quiet' ? ' kt-quiet' : '') + (o.small ? ' kt-sm' : ''));
  if (o.href) e.href = o.href; else e.type = 'button'; if (o.id) e.id = o.id; kitTour(e, o.tour); if (o.title) e.title = o.title; if (o.disabled) e.disabled = true;
  if (o.icon) e.appendChild(kitIcon(doc, o.icon, 16)); if (label) e.appendChild(kitEl(doc, 'span', '', label)); if (o.onClick) e.addEventListener('click', function (ev) { if (!e.disabled) o.onClick(ev); }); return e; }
// o: {on, onClick, disabled, title, tour}; aria-pressed carries the state
function kitChip(doc, label, o) { doc = kitDoc(doc); o = o || {}; var e = kitEl(doc, 'button', 'kt-chip', label); e.type = 'button'; e.setAttribute('aria-pressed', o.on ? 'true' : 'false'); kitTour(e, o.tour);
  if (o.title) e.title = o.title; if (o.disabled) e.disabled = true; if (o.onClick) e.addEventListener('click', function (ev) { if (!e.disabled) o.onClick(ev); }); return e; }
// one choice among a few, as joined segments: options [{v, label, title, disabled}]; o: {label (the group's name), small, tour}
function kitSeg(doc, options, value, onPick, o) { doc = kitDoc(doc); o = o || {}; var g = kitEl(doc, 'div', o.small ? 'kt-dim' : 'kt-route'); g.setAttribute('role', 'group'); if (o.label) g.setAttribute('aria-label', o.label); kitTour(g, o.tour);
  options.forEach(function (q) { var b = kitEl(doc, 'button', 'kt-seg', q.label); b.type = 'button'; b.setAttribute('aria-pressed', q.v === value ? 'true' : 'false'); if (q.title) b.title = q.title; if (q.disabled) b.disabled = true; kitTour(b, q.tour);
    b.addEventListener('click', function () { if (b.disabled) return; Array.prototype.forEach.call(g.childNodes, function (c) { c.setAttribute('aria-pressed', c === b ? 'true' : 'false'); }); if (onPick) onPick(q.v); }); g.appendChild(b); });
  return g; }
// ------------------------------------------------------------------ the status icon set (U9)
// kind: one of the eight states (or an alias), or 'listed' / 'notlisted' for a row that names a source; o: {onClick, reason, size, tour}; a button when it has onClick, else a span
function kitStatusIcon(doc, kind, o) { doc = kitDoc(doc); o = o || {}; var S = KIT_STATES[kind] || KIT_STATES.notrun, e = kitEl(doc, o.onClick ? 'button' : 'span', 'kt-ib kt-stico');
  if (o.onClick) { e.type = 'button'; e.setAttribute('aria-haspopup', 'dialog'); e.addEventListener('click', o.onClick); } else e.setAttribute('role', 'img');
  var t = S.name + (o.reason ? ': ' + o.reason : ''); e.setAttribute('aria-label', t); e.title = t; e.style.color = 'var(' + S.cssVar + ')'; kitTour(e, o.tour); e.appendChild(kitIcon(doc, S.icon, o.size || 16)); return e; }
// ------------------------------------------------------------------ the popover (the information panel's box, outside a layout)
// opens a kt-pop under the anchor, or above it where its own height, measured once it is drawn, does not fit below; above, it is held by its lower edge, so that it stands at
// the anchor whatever its height, also when its text changes. Its right edge is on the anchor's, inside the window; Escape or a click
// outside closes it and gives the focus back to the anchor. o: {title, kind (a muted word), width, fill(body), id, tour, onClose}
function kitPopover(anchor, o) { var doc = kitDoc(anchor), host = o.host || kitHost(anchor), W = o.width || 340, vw = (doc.defaultView || {}).innerWidth || 1440, vh = (doc.defaultView || {}).innerHeight || 900;
  var back = kitEl(doc, 'div', 'kt-back'); back.setAttribute('aria-hidden', 'true');
  var pop = kitEl(doc, 'div', 'kt-pop'); pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', kitPlain(o.title)); if (o.id) pop.id = o.id; kitTour(pop, o.tour || 'part-pop');
  var h = kitEl(doc, 'div', 'kt-poph'); h.appendChild(kitRich(kitEl(doc, 'span', 'kt-popt'), o.title || ''));   /* the title takes _{} and ^{} (2026-12-22) */ if (o.kind) h.appendChild(kitEl(doc, 'span', 'kt-popk', o.kind)); h.appendChild(kitEl(doc, 'span', 'kt-grow'));
  var x = kitEl(doc, 'button', 'kt-ib'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.title = 'Close'; kitTour(x, 'pop-close'); x.appendChild(kitIcon(doc, KIT_PART_ICONS.close, 16)); h.appendChild(x); pop.appendChild(h);
  var body = kitEl(doc, 'div', ''); pop.appendChild(body); if (o.fill) o.fill(body);
  var b = anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : { left: 0, right: W, top: 0, bottom: 0 }, below = vh - b.bottom - 12, above = b.top - 12;
  var M = o.maxHeight || 560, left = Math.max(8, Math.min(vw - W - 8, b.right - W));
  function place(h) { var under = h <= below || below >= 260 || below >= above; pop.style.top = under ? Math.round(b.bottom + 4) + 'px' : 'auto'; pop.style.bottom = under ? 'auto' : Math.round(vh - b.top + 4) + 'px'; pop.style.maxHeight = Math.round(Math.min(M, under ? below : above)) + 'px'; }
  pop.style.position = 'fixed'; pop.style.left = Math.round(left) + 'px'; pop.style.width = W + 'px'; pop.style.top = '8px'; pop.style.maxHeight = Math.round(Math.min(M, vh - 16)) + 'px'; back.style.position = 'fixed';
  function close() { if (!pop.parentNode) return; host.removeChild(back); host.removeChild(pop); doc.removeEventListener('keydown', key, true); anchor.setAttribute('aria-expanded', 'false'); if (anchor.focus) anchor.focus(); if (o.onClose) o.onClose(); }
  function key(e) { if (e.key === 'Escape') { if (e.stopPropagation) e.stopPropagation(); close(); } }
  back.addEventListener('click', close); x.addEventListener('click', close); doc.addEventListener('keydown', key, true);
  host.appendChild(back); host.appendChild(pop); place(pop.getBoundingClientRect ? pop.getBoundingClientRect().height : M); anchor.setAttribute('aria-expanded', 'true'); return { el: pop, body: body, close: close }; }
// ------------------------------------------------------------------ the information "i" (U8)
// o: {title, kind ('information' by default), parts: [{head, paras: [text with _{} ^{}], sources: [{text, tag, doi}]}],
//     label (the button's name; "Information: <title>"), tour, small (the 22 px "i" of a row, as the Explanations' i)}
function kitInfoButton(doc, o) { doc = kitDoc(doc); var e = kitEl(doc, 'button', 'kt-ib' + (o.small ? ' kt-exi' : '')), cur = null; e.type = 'button'; e.setAttribute('aria-haspopup', 'dialog'); e.setAttribute('aria-expanded', 'false');
  var lab = o.label || 'Information: ' + kitPlain(o.title); e.setAttribute('aria-label', lab); e.title = lab; kitTour(e, o.tour); e.appendChild(kitIcon(doc, KIT_PART_ICONS.info, 16));
  e.addEventListener('click', function () { if (cur && cur.el.parentNode) { cur.close(); return; }
    cur = kitPopover(e, { title: o.title, kind: o.kind === undefined ? 'information' : o.kind, width: o.width || 340, tour: o.popTour || 'part-info', onClose: function () { cur = null; },
      fill: function (body) { (o.parts || []).forEach(function (pt) { var d = kitEl(doc, 'div', ''); kitTour(d, pt.tour); d.appendChild(kitEl(doc, 'p', 'kt-dl', pt.head)); (pt.paras || []).forEach(function (t) { d.appendChild(kitRich(kitEl(doc, 'p', 'kt-dp'), t)); });
        kitLitSources(pt.sources).forEach(function (s) { var p = kitEl(doc, 'p', 'kt-src'), sp = kitEl(doc, 'span', '', s.text); if (s.hasDoi) { sp.appendChild(doc.createTextNode(' ')); var a = kitEl(doc, 'a', '', 'doi:' + s.doi); a.href = s.href; a.target = '_blank'; a.rel = 'noopener'; sp.appendChild(a); } p.appendChild(sp); d.appendChild(p); });
        body.appendChild(d); }); } }); });
  return e; }
// ------------------------------------------------------------------ the settings menu (U3)
// o: {value: {layer, explain, motion, palette}, onChange(key, value, item), page: {title, items: [{id, label, on? (a switch),
//     checked?, onClick}]}, palettes (KIT_PALS by default), label ('Settings')}. Returns the gear button; the menu (230 px,
// headings in sentence case, the chosen item checked, switches On / Off, palette as ring and name, the page's section last)
// opens under it, right-aligned. Keys: arrows, Home, End move; Escape closes and gives the focus back.
// A button in the page's style (2026-12-22): `buttonClass` replaces the kit's classes on the button (its icon, label, id and behaviour
// stay), so that a page's pill needs no CSS against the kit's; or `button`, an element of the page, becomes the button as it is
// (only its aria attributes, and an id when it has none, are set). onOpen(btn) and onClose(btn) are called after the menu opened
// and closed, however it was.
function kitSettingsMenu(doc, o) { doc = kitDoc(doc); var v = Object.assign({ layer: 'guided', explain: false, motion: true, palette: null }, o.value || {}), menu = null, back = null;
  var btn = o.button || kitButton(doc, o.label || 'Settings', { kind: 'quiet', icon: KIT_PART_ICONS.gear, id: 'settings-open', tour: 'settings-open' }); if (o.button) { if (!btn.id) btn.id = 'settings-open'; } else if (o.buttonClass) btn.className = o.buttonClass; else btn.className += ' kt-gear'; btn.setAttribute('aria-haspopup', 'menu'); btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', 'settings-menu');
  function close(refocus) { if (!menu) return; menu.parentNode.removeChild(menu); back.parentNode.removeChild(back); menu = back = null; doc.removeEventListener('keydown', esc, true); btn.setAttribute('aria-expanded', 'false'); if (refocus !== false && btn.focus) btn.focus(); if (o.onClose) o.onClose(btn); }
  function esc(e) { if (e.key === 'Escape') { if (e.stopPropagation) e.stopPropagation(); close(); } }
  function items() { return menu ? Array.prototype.slice.call(menu.querySelectorAll('[role^="menuitem"]')) : []; }
  function render() { menu.innerHTML = ''; kitSettingsModel(v, o.palettes, o.page).forEach(function (sec) { menu.appendChild(kitEl(doc, 'p', 'kt-seth', sec.head));
    sec.items.forEach(function (it) { var b = kitEl(doc, 'button', 'kt-seti'); b.type = 'button'; b.id = it.id; kitTour(b, it.id); b.setAttribute('role', it.role); if (it.role !== 'menuitem') b.setAttribute('aria-checked', it.on ? 'true' : 'false');
      b.appendChild(kitEl(doc, 'span', 'kt-mk', it.mark)); if (it.ground) { var sw = kitEl(doc, 'span', 'kt-sw'); sw.style.background = it.ground; sw.style.border = '3px solid ' + it.accent; b.appendChild(sw); } b.appendChild(kitEl(doc, 'span', '', it.label)); if (it.tag) b.appendChild(kitEl(doc, 'span', 'kt-tg', it.tag));
      b.addEventListener('click', function () { if (it.key === 'page') { if (it.item.onClick) it.item.onClick(it.item); if (o.onChange) o.onChange('page', it.item.id, it.item); if (it.item.on !== undefined) { it.item.on = !it.item.on; var id = b.id; render(); var nb = menu.querySelector('#' + id); if (nb && nb.focus) nb.focus(); } else close(); return; }
        v[it.key] = it.value; if (o.onChange) o.onChange(it.key, it.value); var id2 = b.id; render(); var n2 = menu.querySelector('#' + id2); if (n2 && n2.focus) n2.focus(); });
      menu.appendChild(b); }); }); }
  kitClick(btn, '__kitSet', function () { if (menu) { close(); return; } var host = o.host || kitHost(btn), r = btn.getBoundingClientRect ? btn.getBoundingClientRect() : { right: 240, bottom: 44 }, vw = (doc.defaultView || {}).innerWidth || 1440;
    back = kitEl(doc, 'div', 'kt-back'); back.setAttribute('aria-hidden', 'true'); back.style.position = 'fixed'; back.addEventListener('click', function () { close(); });
    menu = kitEl(doc, 'div', 'kt-set'); menu.id = 'settings-menu'; kitTour(menu, 'settings-menu'); menu.setAttribute('role', 'menu'); menu.setAttribute('aria-label', o.label || 'Settings');
    menu.style.position = 'fixed'; menu.style.top = Math.round(r.bottom + 2) + 'px'; menu.style.right = Math.max(8, Math.round(vw - r.right)) + 'px';
    menu.addEventListener('keydown', function (e) { var k = e.key; if (k !== 'ArrowDown' && k !== 'ArrowUp' && k !== 'Home' && k !== 'End') return; var it = items(), i = it.indexOf(doc.activeElement), n = k === 'Home' ? 0 : k === 'End' ? it.length - 1 : (i + (k === 'ArrowDown' ? 1 : -1) + it.length) % it.length; if (it[n] && it[n].focus) it[n].focus(); if (e.preventDefault) e.preventDefault(); });
    render(); host.appendChild(back); host.appendChild(menu); doc.addEventListener('keydown', esc, true); btn.setAttribute('aria-expanded', 'true'); var f = items()[0]; if (f && f.focus) f.focus(); if (o.onOpen) o.onOpen(btn); });
  btn.kitSet = function (nv) { Object.assign(v, nv || {}); if (menu) render(); }; btn.kitClose = function () { close(false); }; return btn; }
// the root's classes for the settings: the palette (pal-<name>), the tokens, Motion off (kt-calm)
function kitApplySettings(el, v) { var c = (el.className || '').split(/\s+/).filter(function (x) { return x && !/^pal-/.test(x) && x !== 'kt-calm' && x !== 'kt-tokens'; });
  c.push('kt-tokens'); if (v.palette) c.push('pal-' + v.palette); if (v.motion === false) c.push('kt-calm'); el.className = c.join(' '); return el; }
// a name within a sentence: its first letter lowered, but not an acronym's ("Run analysis", "Run NPE")
function kitLowerFirst(t) { return String(t).replace(/^[A-Z](?=[a-z])/, function (c) { return c.toLowerCase(); }); }
// where the Layouts menu stands: its left edge on the button's, its 230 px inside the window; one rule for a layout and for a page
function kitLayoutsX(left, vw) { return Math.max(8, Math.min(vw - 238, Math.round(left))); }
// ------------------------------------------------------------------ the Layouts menu (U6, U11) under any button of a page's own bar (2026-12-22)
// btn: the page's button, in the page's style (kitTopbar uses it for its own); o: {current: the page's id in KIT_LAYOUTS ('' or none:
// none marked), host, onOpen(btn), onClose(btn)}. The menu's entries, names and order are names.json's; its left edge stands on
// the button's, inside the window; Escape or a click outside closes it and gives the focus back. The button gets its aria
// attributes. Returns {open(), close(refocus = true), isOpen()}.
function kitLayoutsMenu(btn, o) {   /* the left edge: kitLayoutsX */ var doc = kitDoc(btn), lay = null; o = o || {}; btn.setAttribute('aria-haspopup', 'menu'); btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', 'layouts-menu');
  function close(refocus) { if (!lay) return; lay.m.parentNode.removeChild(lay.m); lay.b.parentNode.removeChild(lay.b); doc.removeEventListener('keydown', lay.k, true); lay = null; btn.setAttribute('aria-expanded', 'false'); if (refocus !== false && btn.focus) btn.focus(); if (o.onClose) o.onClose(btn); }
  function open() { if (lay) return; var host = o.host || kitHost(btn), r = btn.getBoundingClientRect ? btn.getBoundingClientRect() : { left: 0, bottom: 44 }, vw = (doc.defaultView || {}).innerWidth || 1440;
    var b = kitEl(doc, 'div', 'kt-back'); b.setAttribute('aria-hidden', 'true'); b.style.position = 'fixed'; b.addEventListener('click', function () { close(); });
    var mm = kitEl(doc, 'div', 'kt-set kt-laymenu'); mm.id = 'layouts-menu'; kitTour(mm, 'layouts-menu'); mm.setAttribute('role', 'menu'); mm.setAttribute('aria-label', 'Layouts'); mm.style.position = 'fixed'; mm.style.top = Math.round(r.bottom + 2) + 'px'; mm.style.left = kitLayoutsX(r.left, vw) + 'px'; mm.style.right = 'auto';
    KIT_LAYOUTS.forEach(function (q) { var cur = q.id === o.current, a = kitEl(doc, 'a', 'kt-seti'); kitTour(a, 'layout-' + q.id); a.setAttribute('role', 'menuitem'); a.setAttribute('aria-current', cur ? 'true' : 'false'); a.href = q.file; a.appendChild(kitEl(doc, 'span', 'kt-mk', cur ? '\u2713' : '')); a.appendChild(kitEl(doc, 'span', '', q.name)); mm.appendChild(a); });
    var k = function (e) { if (e.key === 'Escape') { if (e.stopPropagation) e.stopPropagation(); close(); } }; doc.addEventListener('keydown', k, true); host.appendChild(b); host.appendChild(mm); lay = { m: mm, b: b, k: k }; btn.setAttribute('aria-expanded', 'true'); var f = mm.querySelector('a'); if (f && f.focus) f.focus(); if (o.onOpen) o.onOpen(btn); }
  kitClick(btn, '__kitLay', function () { if (lay) close(); else open(); }); return { open: open, close: close, isOpen: function () { return !!lay; } }; }
// ------------------------------------------------------------------ the top bar (U6; V19.4, D-250): a layout's bar, for a page that is not a layout
// o: {name, subject: {name, groups: [{label, opts: [{v, label}]}], value, onChange(v)}, model (a name without extension),
//     items: [{text, title, tour}], viewer (href, 'Main.dc.html' by default; false: none), layouts: the current page's id in
//     KIT_LAYOUTS ('' or an id not in it: none marked), layer (its id; the name shown), settings (kitSettingsMenu's options)}
// The fixed order: name, recording chooser, model, the page's items, Viewer, Layouts, (space), layer, Settings.
// Returns the header; header.kitSetLayer(id) updates the layer's name (a layer chosen in Settings updates it by itself).
function kitTopbar(el, o) { var doc = kitDoc(el); o = o || {}; var h = kitEl(doc, 'header', 'kt-top'), lay = null; kitTour(h, 'topbar');
  kitTour(h.appendChild(kitEl(doc, 'span', 'kt-name', o.name || '')), 'layout-name');
  if (o.subject) { var sel = kitEl(doc, 'select', 'kt-sel kt-subjsel'); sel.id = 'subject-chooser'; kitTour(sel, 'subject-chooser'); sel.setAttribute('aria-label', o.subject.name || 'Recording'); sel.title = o.subject.name || 'Recording';
    (o.subject.groups || []).forEach(function (g) { var og = kitEl(doc, 'optgroup', ''); og.setAttribute('label', g.label); g.opts.forEach(function (q) { var op = kitEl(doc, 'option', '', q.label); op.value = q.v; if (q.v === o.subject.value) op.selected = true; og.appendChild(op); }); sel.appendChild(og); });
    sel.addEventListener('change', function (e) { if (o.subject.onChange) o.subject.onChange(e.target.value); }); h.appendChild(sel); }
  if (o.model) { var m = kitEl(doc, 'span', 'kt-mono kt-subj', o.model); kitTour(m, 'model-name'); m.title = 'The model'; m.style.flexShrink = '0.15'; h.appendChild(m); }
  (o.items || []).forEach(function (q) { var s = kitEl(doc, 'span', 'kt-mono kt-subj', q.text); kitTour(s, q.tour); if (q.title) s.title = q.title; h.appendChild(s); });
  if (o.viewer !== false) h.appendChild(kitButton(doc, 'Viewer', { kind: 'quiet', href: o.viewer || 'Main.dc.html', tour: 'link-viewer', title: 'Back to the front page' }));
  var lb = kitButton(doc, 'Layouts', { kind: 'quiet', id: 'layouts-open', tour: 'layouts-open' }); h.appendChild(lb);
  lay = kitLayoutsMenu(lb, { current: o.layouts });
  h.appendChild(kitEl(doc, 'span', 'kt-grow'));
  var ln = kitEl(doc, 'span', 'kt-lname'); kitTour(ln, 'layer-name'); h.appendChild(ln); h.kitSetLayer = function (id) { ln.textContent = id ? id.charAt(0).toUpperCase() + id.slice(1) : ''; }; h.kitSetLayer(o.layer || (o.settings && o.settings.value && o.settings.value.layer) || 'guided');
  var so = Object.assign({}, o.settings || {}), on = so.onChange; so.onChange = function (key, v, it) { if (key === 'layer') h.kitSetLayer(v); if (on) on(key, v, it); }; if (!so.value) so.value = { layer: o.layer || 'guided' };
  h.appendChild(kitSettingsMenu(doc, so)); h.kitCloseLayouts = function () { lay.close(false); }; el.appendChild(h); return h; }
// ------------------------------------------------------------------ a card, and a typed field (D-243.2) for a page that is not a layout
// kitCard(doc, title, {tour, explain: kitInfoButton's options}) -> the card; card.kitBody is where its rows go
function kitCard(doc, title, o) { doc = kitDoc(doc); o = o || {}; var s = kitEl(doc, 'section', 'kt-card'); s.setAttribute('aria-label', title); kitTour(s, o.tour); var h = kitEl(doc, 'div', 'kt-ch'); h.appendChild(kitEl(doc, 'span', 'kt-cht', title));
  if (o.explain) h.appendChild(kitInfoButton(doc, Object.assign({ small: true, label: 'Explain: ' + title }, o.explain))); s.appendChild(h); var b = kitEl(doc, 'div', 'kt-cb'); s.appendChild(b); s.kitBody = b; return s; }
// kitRow(doc, label, children) -> a labelled row of a card (kt-crow / kt-cl)
function kitRow(doc, label, kids, o) { doc = kitDoc(doc); var r = kitEl(doc, 'div', 'kt-crow'); kitTour(r, (o || {}).tour); r.appendChild(kitEl(doc, 'span', 'kt-cl', label)); var w = kitEl(doc, 'div', 'kt-row'); [].concat(kids || []).forEach(function (k) { w.appendChild(k); }); r.appendChild(w); return r; }
// kitField(doc, {label, value, unit, range: [lo, hi], int, display: {factor, unit}, onCommit(v), tour}) -> a typed field with its
// message: the text is checked on Enter or on leaving it (a number, whole for int, inside range), refused in place with the
// reason, Escape restores; with `display` the field shows and takes the value through the factor, onCommit gets the stored one
function kitField(doc, o) { doc = kitDoc(doc); var f = (o.display && o.display.factor) || 1, U = o.display && o.display.unit !== undefined ? o.display.unit : (o.unit || ''), toD = function (v) { return f === 1 ? v : +(v * f).toPrecision(10); };
  var w = kitEl(doc, 'span', 'kt-field'), inp = kitEl(doc, 'input', 'kt-num'), msg = kitEl(doc, 'p', 'kt-perr'), id = 'kt-f-' + (o.tour || Math.random().toString(36).slice(2)), cur = o.value; kitTour(inp, o.tour);
  inp.value = String(toD(cur)); inp.setAttribute('aria-label', o.label + (U ? ', in ' + U : '')); msg.id = id + '-err'; msg.setAttribute('role', 'alert'); msg.style.display = 'none'; inp.setAttribute('aria-describedby', msg.id);
  function err(t) { msg.textContent = t || ''; msg.style.display = t ? '' : 'none'; inp.setAttribute('aria-invalid', t ? 'true' : 'false'); }
  function commit() { var t = String(inp.value).trim(), x = Number(t), lo = o.range && o.range[0] !== null ? toD(o.range[0]) : -Infinity, hi = o.range && o.range[1] !== null ? toD(o.range[1]) : Infinity;
    if (t === '' || !isFinite(x)) return err('\u201c' + t + '\u201d is not a number.'); if (o.int && Math.round(x) !== x) return err(t + ' is not a whole number.'); var why = kitOutside(t, x, lo, hi, U ? ' ' + U : ''); if (why) return err(why);
    err(''); cur = f === 1 ? x : +(x / f).toPrecision(10); if (o.onCommit) o.onCommit(cur); }
  inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') commit(); if (e.key === 'Escape') { inp.value = String(toD(cur)); err(''); } }); inp.addEventListener('blur', commit);
  w.appendChild(inp); if (U) w.appendChild(kitEl(doc, 'span', 'kt-mono kt-mut', U)); w.appendChild(msg); w.kitSet = function (v) { cur = v; inp.value = String(toD(v)); err(''); }; w.kitInput = inp; return w; }
// kitTextField(doc, {label, value, placeholder, mono, width, problem, onInput(v), onCommit(v), id, tour}) -> a text field
// (2026-12-12): the kit's field style (kt-text: kt-num's height, border, radius and problem state; the kit's focus ring),
// the full width of its row unless `width` (px) is given, monospace with `mono` (paths). It commits on Enter and on leaving
// it (onCommit, only when the text changed), Escape restores the committed text; `problem` (a sentence) shows under it in
// the flag colour and marks it invalid. wrapper.kitUpdate({value, problem}) changes it IN PLACE: the input element is kept,
// so focus and caret survive a page's re-render, and a draft being typed is not overwritten unless the value changes.
function kitTextField(doc, o) { doc = kitDoc(doc); o = o || {}; var w = kitEl(doc, 'span', 'kt-tfield'), inp = kitEl(doc, 'input', 'kt-text' + (o.mono ? ' kt-mono' : '')), msg = kitEl(doc, 'p', 'kt-perr'), cur = o.value === undefined || o.value === null ? '' : String(o.value);
  if (o.width) w.style.width = o.width + 'px'; inp.type = 'text'; if (o.id) inp.id = o.id; kitTour(inp, o.tour || o.id); inp.value = cur; if (o.placeholder) inp.setAttribute('placeholder', o.placeholder);
  inp.setAttribute('aria-label', o.label || ''); inp.setAttribute('spellcheck', 'false'); msg.id = (o.id || 'kt-t-' + Math.random().toString(36).slice(2)) + '-problem'; msg.setAttribute('role', 'alert'); inp.setAttribute('aria-describedby', msg.id);
  function problem(t) { msg.textContent = t || ''; msg.style.display = t ? '' : 'none'; inp.setAttribute('aria-invalid', t ? 'true' : 'false'); }
  function commit() { var v = inp.value; if (v === cur) return; cur = v; if (o.onCommit) o.onCommit(v); }
  inp.addEventListener('input', function () { if (o.onInput) o.onInput(inp.value); });
  inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') commit(); if (e.key === 'Escape') { inp.value = cur; if (o.onInput) o.onInput(cur); } });
  inp.addEventListener('blur', commit); problem(o.problem);
  w.appendChild(inp); w.appendChild(msg); w.kitInput = inp;
  w.kitUpdate = function (n) { n = n || {}; if (n.value !== undefined && String(n.value) !== cur) { var drafting = doc.activeElement === inp && inp.value !== cur; cur = String(n.value); if (!drafting) inp.value = cur; } if (n.problem !== undefined) problem(n.problem); return w; };
  w.kitValue = function () { return inp.value; }; return w; }
// ------------------------------------------------------------------ the Problems block (V7.4, U9)
// problems: [{id, severity: 'refuse' | 'advice', name, line, what, why, cause (a parameter's name), fixes: [{label, patch?}]}]
// o: {onFix(fix, problem) (a fix with a patch is a button), onCause(problem), open (the id open at first)}
function kitProblems(el, problems, o) { var doc = kitDoc(el); o = o || {}; var open = o.open || null; el.innerHTML = '';
  if (!(problems || []).length) return kitProblemsHead([]);
  var H = kitProblemsHead(problems, o.route), box = kitEl(doc, 'div', 'kt-problems'); kitTour(box, 'problems'); var hd = kitEl(doc, 'p', 'kt-dl', H.head + ' '), sub = kitEl(doc, 'span', 'kt-mut', H.sub); sub.style.fontWeight = '400'; hd.appendChild(sub); box.appendChild(hd);
  problems.forEach(function (q) { var row = kitEl(doc, 'div', 'kt-prb'); kitTour(row, 'prob-' + q.id); var isOpen = open === q.id, h = kitEl(doc, 'button', 'kt-prh'); h.type = 'button'; h.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    h.appendChild(kitEl(doc, 'span', 'kt-sev ' + (q.severity === 'refuse' ? 'kt-refuse' : 'kt-advice'), kitSev(q, o.route))); var t = kitEl(doc, 'span', ''); t.appendChild(kitEl(doc, 'b', '', q.name)); t.appendChild(doc.createTextNode(' ')); t.appendChild(kitEl(doc, 'span', 'kt-mut', q.line || '')); h.appendChild(t);
    h.addEventListener('click', function () { o.open = isOpen ? null : q.id; kitProblems(el, problems, o); var nb = el.querySelector('[data-tour="prob-' + q.id + '"] .kt-prh'); if (nb && nb.focus) nb.focus(); }); row.appendChild(h);
    if (isOpen) { var d = kitEl(doc, 'div', 'kt-prd'); d.appendChild(kitEl(doc, 'p', 'kt-dp', q.what || ''));
      if (q.cause) { var c = kitEl(doc, 'p', 'kt-note', 'Caused by '); c.appendChild(kitButton(doc, q.cause, { kind: 'quiet', small: true, onClick: function () { if (o.onCause) o.onCause(q); } })); d.appendChild(c); }
      d.appendChild(kitEl(doc, 'p', 'kt-note', q.why || '')); d.appendChild(kitEl(doc, 'p', 'kt-dl', 'How to handle it'));
      (q.fixes || []).forEach(function (f) { if (f.patch) { var b = kitButton(doc, f.label, { small: true, onClick: function () { if (o.onFix) o.onFix(f, q); } }); b.className += ' kt-fix'; d.appendChild(b); } else d.appendChild(kitEl(doc, 'p', 'kt-note', f.label)); });
      row.appendChild(d); }
    box.appendChild(row); });
  el.appendChild(box); return H; }
// the compact count (the Run card's): "Problems n \u00b7 a cannot be written, b advice", opening the block
function kitProblemsCount(doc, problems, onClick) { doc = kitDoc(doc); var H = kitProblemsHead(problems), b = kitEl(doc, 'button', 'kt-probs'); b.type = 'button'; kitTour(b, 'problems-count'); b.appendChild(kitIcon(doc, KIT_PART_ICONS.warn, 16)); b.appendChild(kitEl(doc, 'span', '', H.label)); if (onClick) b.addEventListener('click', onClick); if (!H.n) b.style.display = 'none'; return b; }
// ------------------------------------------------------------------ tutorials (shared/tour_rt.js): the list and the coach card
// T: a tour file ({tours: [...]}, the format of shared/tour_rt.js). onStart(id) is called by a row's Start.
function kitTourList(el, T, onStart) { var doc = kitDoc(el); el.innerHTML = ''; var box = kitEl(doc, 'div', ''); kitTour(box, 'tour-list');
  (T.tours || []).forEach(function (t) { var r = kitEl(doc, 'div', 'kt-tour'), d = kitEl(doc, 'div', ''), h = kitEl(doc, 'p', 'kt-dp', t.title); h.style.fontWeight = 'var(--bold)'; d.appendChild(h); d.appendChild(kitEl(doc, 'p', 'kt-note', t.about || '')); r.appendChild(d);
    r.appendChild(kitButton(doc, 'Start', { small: true, tour: 'tour-start-' + t.id, onClick: function () { if (onStart) onStart(t.id); } })); box.appendChild(r); });
  el.appendChild(box); return box; }
// the runner: one tour at a time, its highlight and its coach card, both fixed to the window and placed SAFELY (the kit's
// rule): the highlight from the target's rectangle after layout and scroll, recomputed on scroll (capture), resize and
// update(); an off-screen target scrolled into view inside its own scroller, never the document sideways; a step's `open`
// handed to o.onOpen(open, step) first; a target not on the page shows no frame (with o.layer() 'author', the card names it);
// the card stands where it does not cover the target.
// o: {tours: T, root (where data-tour targets are looked up; the document by default), layer: function -> layer id,
//     ok: function (expect) -> bool, doIt: function (action), onOpen: function (open, step), onEnd: function, top (px kept
//     free at the top; 0)}. Returns {start(id), stop(), next(), back(), update(), state()}.
function kitTourRunner(o) { var doc = kitDoc(o.root || (typeof document !== 'undefined' ? document : null)), root = o.root || doc, win = doc.defaultView || (typeof window !== 'undefined' ? window : {}), st = null, ring = null, card = null, opened = null;
  function layer() { return o.layer ? o.layer() : 'guided'; }
  function ok(step) { return !step.expect || !o.ok || !!o.ok(step.expect); }
  function stop() { st = null; opened = null; if (ring && ring.parentNode) ring.parentNode.removeChild(ring); if (card && card.parentNode) card.parentNode.removeChild(card); ring = card = null; if (win.removeEventListener) { win.removeEventListener('scroll', update, true); win.removeEventListener('resize', update); } doc.removeEventListener('keydown', esc, true); if (o.onEnd) o.onEnd(); }
  function esc(e) { if (e.key === 'Escape' && st) stop(); }
  function go(ns) { if (!ns) { stop(); return; } st = ns; opened = null; update(); }
  function noSide() { var s = doc.scrollingElement; if (s && s.scrollLeft) s.scrollLeft = 0; }
  function update() { if (!st) return; var step = tourStep(o.tours, st); if (!step) { stop(); return; }
    if (step.open && opened !== st.id + ':' + st.i) { opened = st.id + ':' + st.i; if (o.onOpen) o.onOpen(step.open, step); }
    var vw = win.innerWidth || 1440, vh = win.innerHeight || 900, top = o.top || 0, el = root.querySelector('[data-tour="' + step.target + '"]'), b = el && el.getBoundingClientRect ? el.getBoundingClientRect() : null, missing = !b || !(b.width > 0);
    if (!missing && (b.top < 0 || b.bottom > vh || b.left < 0 || b.right > vw) && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} b = el.getBoundingClientRect(); }
    noSide();
    if (!ring) { ring = kitEl(doc, 'div', 'kt-ring'); ring.setAttribute('aria-hidden', 'true'); kitHost(o.root && o.root.nodeType === 1 ? o.root : doc).appendChild(ring); }
    if (!card) { card = kitEl(doc, 'div', 'kt-coach'); kitTour(card, 'coach'); card.setAttribute('role', 'dialog'); card.setAttribute('aria-live', 'polite'); kitHost(o.root && o.root.nodeType === 1 ? o.root : doc).appendChild(card); }
    var r = missing ? { x: 0, y: 0, w: 0, h: 0 } : kitTourRect(b), pl = missing ? { x: Math.max(8, vw - 330), y: top + 8, w: 320, h: Math.min(300, vh - top - 16) } : kitCoachPlace(r, vw, vh, top, card && card.__h);
    ring.style.display = missing ? 'none' : ''; ring.style.left = r.x + 'px'; ring.style.top = r.y + 'px'; ring.style.width = r.w + 'px'; ring.style.height = r.h + 'px';
    card.style.left = pl.x + 'px'; card.style.top = pl.y + 'px'; card.style.width = pl.w + 'px'; card.style.maxHeight = pl.h + 'px';
    var V = tourView(o.tours, st, layer(), ok(step)), key = [st.id, st.i, V.waiting, missing, layer()].join('|');
    if (card.__k !== key) { card.__k = key; card.innerHTML = ''; card.setAttribute('aria-label', V.title); var g = kitEl(doc, 'p', 'kt-gt', V.title + ' \u00b7 ' + V.count); g.style.marginTop = '0'; card.appendChild(g); var h = kitEl(doc, 'p', 'kt-sht', V.stepTitle); h.style.margin = '0 0 6px'; card.appendChild(h); card.appendChild(kitRich(kitEl(doc, 'p', 'kt-dp'), V.text));
      if (missing && layer() === 'author') { var mn = kitEl(doc, 'p', 'kt-note', 'This step\u2019s target \u201c' + step.target + '\u201d is not on the page.'); mn.setAttribute('role', 'alert'); kitTour(mn, 'coach-missing'); card.appendChild(mn); }
      if (V.waiting) card.appendChild(kitEl(doc, 'p', 'kt-note', 'Waiting for you: do it in the page, or let the tour do it.'));
      var row = kitEl(doc, 'div', 'kt-row'); row.style.marginTop = '8px';
      if (V.hasAction) row.appendChild(kitButton(doc, 'Do it for me', { kind: 'primary', tour: 'tour-do', onClick: function () { if (o.doIt) o.doIt(step.action); update(); } }));
      if (!V.isFirst) row.appendChild(kitButton(doc, 'Back', { onClick: function () { go(tourPrev(o.tours, st)); } }));
      if (V.canNext && !V.isLast) row.appendChild(kitButton(doc, 'Next', { tour: 'tour-next', onClick: function () { go(tourNext(o.tours, st)); } }));
      row.appendChild(kitButton(doc, 'End', { tour: 'tour-end', onClick: stop })); card.appendChild(row); }
    // the card's real height, measured now that its content is in, places it (once more when it changed)
    var mh = card.scrollHeight || 0; if (!missing && mh > 0 && mh !== card.__h) { card.__h = mh; update(); } }
  return { start: function (id) { if (!st && win.addEventListener) { win.addEventListener('scroll', update, true); win.addEventListener('resize', update); doc.addEventListener('keydown', esc, true); } go({ id: id, i: 0 }); },
    stop: stop, next: function () { if (st) go(tourNext(o.tours, st)); }, back: function () { if (st) go(tourPrev(o.tours, st)); }, update: update, state: function () { return st; } }; }
if (typeof module !== 'undefined') module.exports = { KIT_STATES: KIT_STATES, KIT_LAYOUTS: KIT_LAYOUTS, KIT_PAGE_KINDS: KIT_PAGE_KINDS, kitSegs: kitSegs, kitLitSources: kitLitSources, kitProblemsHead: kitProblemsHead, kitFormat: kitFormat, kitOutside: kitOutside, kitPlain: kitPlain, kitLayoutsMenu: kitLayoutsMenu, kitSettingsModel: kitSettingsModel, kitTourRect: kitTourRect, kitCoachPlace: kitCoachPlace,
  kitIcon: kitIcon, kitButton: kitButton, kitChip: kitChip, kitSeg: kitSeg, kitStatusIcon: kitStatusIcon, kitPopover: kitPopover, kitInfoButton: kitInfoButton, kitSettingsMenu: kitSettingsMenu, kitApplySettings: kitApplySettings, kitTopbar: kitTopbar, kitCard: kitCard, kitRow: kitRow, kitField: kitField, kitTextField: kitTextField, kitProblems: kitProblems, kitProblemsCount: kitProblemsCount, kitTourList: kitTourList, kitTourRunner: kitTourRunner };
