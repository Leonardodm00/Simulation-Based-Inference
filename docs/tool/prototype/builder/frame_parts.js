// ---------------------------------------------------------------- the shell's shared parts (D-246 U3, U6, U9, U13; D-250 V19)
// Inlined into the component by gen_builder.py at /*PARTS*/. The kit's parts (shared/kit/kit_parts.js, inlined unchanged
// before the component) are mounted into elements given by refs ("slots"); the template never draws them. Both looks use
// the same calls; only where they stand differs:
//   kitTopbar        -- "kit look": the page's bar, mounted in the slot `bar`, with the mode switch (kitSeg) and Tutorials
//                       (kitButton) placed after Layouts; "own look": built off the page, and its Viewer link and Layouts
//                       menu moved into the glass tile `nav`, its layer name and Settings into the glass tile `set`
//   kitSettingsMenu  -- inside kitTopbar: Layer, Explanations, Motion, Palette (U3); the builder has no extra section
//   kitPopover + kitTourList + kitTourRunner -- the tutorials: the list under the Tutorials button, the highlight and the
//                       coach card placed safely (U13); the builder's own predicates and actions (_tourOk, _tourDo)
//   kitProblems, kitProblemsCount, kitProblemsHead -- Problems (V7.4, U9) in the right panel and its count in the bottom panel
//   kitStatusIcon    -- the "Flagged" mark of the model's warnings (U9)
// ASCII only.
_look() { return typeof BUILDER_LOOK !== 'undefined' ? BUILDER_LOOK : 'own'; }
_kitSet() { return { layer: this._layer(), explain: this._explainOn(), motion: this._motionOn(), palette: this._pal() }; }
_setSetting(k, v) {           // the one entry of the tool's four settings (U3): the kit's menu and the tours' actions
  var s = this.state || {};
  if (k === 'layer') this.setState({ layer: v, lyN: (s.lyN || 0) + 1 });
  else if (k === 'explain') this.setState({ explain: !!v, explainN: (s.explainN || 0) + 1 });
  else if (k === 'motion') this._setMotion(!!v);
  else if (k === 'palette') this._pickPal(v);
}
_menuIsOpen() { var g = this._P && this._P.gear; return !!(g && g.getAttribute && g.getAttribute('aria-expanded') === 'true'); }
_menuToggle() { var g = this._P && this._P.gear; if (g && g.click) g.click(); }
_slots() {                    // stable ref functions, one per slot: a slot that (re)appears is filled again
  var self = this;
  if (!this._slotFns) {
    this._SL = {}; this._slotFns = {};
    ['bar', 'nav', 'set', 'tourBtn', 'probs', 'probCount', 'warnIco'].forEach(function (k) {
      self._slotFns[k] = function (el) { var old = self._SL[k]; self._SL[k] = el || null; if (el && el !== old) self._fill(k, true); }; });
  }
  return this._slotFns;
}
_docOf() { var e = this._rootEl || this._SL && (this._SL.bar || this._SL.nav || this._SL.set); return e && e.ownerDocument ? e.ownerDocument : (typeof document !== 'undefined' ? document : null); }
_barOpts() {
  var self = this, P = BUILDER_PROJECT;
  return { name: 'Model builder', model: BUILDER_MODEL, items: [{ text: 'project ' + P.project.name, title: 'The example project', tour: 'top-project' }], layouts: 'builder',
    layer: this._layer(), settings: { value: this._kitSet(), onChange: function (k, v) { if (k !== 'page') self._setSetting(k, v); } } };
}
_barEnsure() {                // kitTopbar, built once: in the slot `bar` (kit look) or off the page (own look)
  if (!this._P) this._P = {};
  var P = this._P, kit = this._look() === 'kit', self = this;
  if (P.header) return P.header;
  var doc = this._docOf(); if (!doc) return null;
  var holder = kit ? this._SL.bar : doc.createElement('div'); if (!holder) return null;
  var h = kitTopbar(holder, this._barOpts());
  P.header = h; P.lyr = this._layer();
  P.gear = h.querySelector('#settings-open'); P.viewer = h.querySelector('[data-tour="link-viewer"]'); P.layouts = h.querySelector('#layouts-open'); P.lname = h.querySelector('[data-tour="layer-name"]');
  P.setSig = JSON.stringify(this._kitSet());
  // the tours' "Open the settings" waits for the menu to be opened: the gear's own state is read after its click
  P.gear.addEventListener('click', function () { if (self._menuIsOpen()) { var s = self.state || {}; self.setState({ menuN: (s.menuN || 0) + 1 }); } });
  if (kit) {                  // the page's two controls of the bar, after Layouts (kitTopbar's items are static texts)
    var grow = h.querySelector('.kt-grow');
    P.tbtn = kitButton(doc, 'Tutorials', { kind: 'quiet', tour: 'tutorials', onClick: function () { self._tourMenu(); } });
    P.tbtn.setAttribute('aria-haspopup', 'dialog'); P.tbtn.setAttribute('aria-expanded', 'false');
    h.insertBefore(P.tbtn, grow);
    this._modeSeg();
  }
  return h;
}
_modeSeg() {                  // kit look: the mode switch as the kit's segments in the bar; rebuilt when the mode changes
  var P = this._P || {}, h = P.header, self = this; if (!h || this._look() !== 'kit') return;
  var mode = this._mode(), setup = this._purpose() === 'setup', sig = mode + '|' + setup;
  if (P.segSig === sig && P.seg) return;
  var doc = this._docOf(), seg = kitSeg(doc, [{ v: 'ranges', label: 'Search ranges', tour: 'mode-ranges', disabled: !setup, title: setup ? '' : 'A loaded model has no search to set' },
    { v: 'model', label: 'Model', tour: 'mode-model' }], mode, function (v) { self._pickMode(v); }, { label: 'Mode', tour: 'mode' });
  if (P.seg && P.seg.parentNode) P.seg.parentNode.replaceChild(seg, P.seg); else h.insertBefore(seg, P.tbtn || h.querySelector('.kt-grow'));
  P.seg = seg; P.segSig = sig;
}
_pickMode(v) {                // the mode switch (D-232 V4.1), the same in both looks
  var setup = this._purpose() === 'setup', mode = this._mode();
  if (v === 'ranges') { if (setup) this._showRanges(); }
  else if (mode !== 'model') this._showInstance(false);
}
_fill(k) {
  var P = this._P || (this._P = {}), el = this._SL[k], kit = this._look() === 'kit', self = this;
  if (k === 'bar' && kit) this._barEnsure();
  if (k === 'nav' && !kit && el) { if (this._barEnsure()) { el.appendChild(P.viewer); el.appendChild(P.layouts); } }
  if (k === 'set' && !kit && el) { if (this._barEnsure()) { el.appendChild(P.lname); el.appendChild(P.gear); } }
  if (k === 'tourBtn' && el) P.tbtn = el;
  if (k === 'probs') { P.probSig = null; this._fillProbs(); }
  if (k === 'probCount') { P.cntSig = null; this._fillCount(); }
  if (k === 'warnIco') { P.warnSig = null; this._fillWarn(); }
}
// ---- Problems (V7.4) through the kit's part: the builder's rows, word for word, in kitProblems' form
_kitProbs() {
  var rows = (this._spV && this._spV.probRows) || [];
  return rows.map(function (r, i) {
    var fixes = [];
    r.hows.forEach(function (h, j) { fixes.push({ label: h.text + (h.noBtnNote || '') }); if (h.hasBtn) fixes.push({ label: h.btnLabel, patch: { row: i, how: j } }); });
    var why = [r.hasWhy ? r.why : '', r.hasCode ? 'The code\u2019s words: ' + r.code : '', r.hasSrc ? r.src : ''].filter(Boolean).join(' ');
    return { id: r.id, severity: r.sevRefusal ? 'refuse' : 'advice', name: r.name, line: r.line, what: r.means, why: why,
      cause: r.hasCtl ? r.ctlLabel.replace(/^Go to /, '') : '', fixes: fixes };
  });
}
_fillProbs() {
  var P = this._P || (this._P = {}), el = this._SL && this._SL.probs, self = this; if (!el) return;
  var probs = this._kitProbs(), open = this._probOpenId(), sig = JSON.stringify([probs, open]);
  if (P.probSig === sig && P.probEl === el) return;
  P.probSig = sig; P.probEl = el;
  if (!P.probOpts) P.probOpts = { onFix: function (f) { var r = ((self._spV || {}).probRows || [])[f.patch.row], h = r && r.hows[f.patch.how]; if (h && h.hasBtn) h.apply(); },
    onCause: function (q) { var r = ((self._spV || {}).probRows || []).filter(function (x) { return x.id === q.id; })[0]; if (r && r.hasCtl) r.ctlGo(); } };
  P.probOpts.open = open;
  if (!el.__mbObs) {          // kitProblems keeps the open row in its options; the builder keeps it in its state (the tours read it)
    el.__mbObs = true;
    el.addEventListener('click', function () { var o = P.probOpts.open || null; if (o !== self._probOpenId()) { var s = self.state || {}, m = {}; if (o) m[o] = true; self.setState({ probOpen: m, probN: (s.probN || 0) + (o ? 1 : 0) }); } });
  }
  kitProblems(el, probs, P.probOpts);
}
_probOpenId() { var m = (this.state || {}).probOpen || {}, ids = ((this._spV || {}).probRows || []).map(function (r) { return r.id; }); return Object.keys(m).filter(function (k) { return m[k] && ids.indexOf(k) >= 0; })[0] || null; }
_fillCount() {
  var P = this._P || (this._P = {}), el = this._SL && this._SL.probCount, self = this; if (!el) return;
  var probs = this._kitProbs(), sig = JSON.stringify(probs.map(function (q) { return q.severity; }));
  if (P.cntSig === sig && P.cntEl === el) return; P.cntSig = sig; P.cntEl = el;
  el.innerHTML = ''; el.style.display = probs.length ? '' : 'none'; el.appendChild(kitProblemsCount(this._docOf(), probs, function () { var r = self._rootEl, sec = r && r.querySelector && r.querySelector('#problems');
    if (sec && sec.scrollIntoView) sec.scrollIntoView({ block: 'start', inline: 'nearest' }); var b = sec && sec.querySelector && sec.querySelector('.kt-prh'); if (b && b.focus) b.focus(); }));
}
_fillWarn() {
  var P = this._P || (this._P = {}), el = this._SL && this._SL.warnIco; if (!el) return;
  var A = this._arch(this._drawHp()), n = A.warn.length, sig = String(n) + '|' + A.warn.map(function (w) { return w.text; }).join('|');
  if (P.warnSig === sig && P.warnEl === el) return; P.warnSig = sig; P.warnEl = el;
  el.innerHTML = ''; if (n) el.appendChild(kitStatusIcon(this._docOf(), 'flagged', { reason: n + ' warning' + (n > 1 ? 's' : '') + ' about this architecture' }));
}
// ---- the tutorials: the kit's list in the kit's popover, under the Tutorials button; the kit's runner
_tourMenu() {
  var P = this._P || (this._P = {}), btn = P.tbtn, self = this, T = this._tours();
  if (!btn) return;
  if (P.tpop && P.tpop.el.parentNode) { P.tpop.close(); return; }
  P.tpop = kitPopover(btn, { title: 'Tutorials', width: 360, tour: 'tour-menu', onClose: function () { P.tpop = null; },
    fill: function (body) { var doc = self._docOf(), p = doc.createElement('p'); p.className = 'kt-note'; p.textContent = T.data; body.appendChild(p);
      var list = doc.createElement('div'); body.appendChild(list); kitTourList(list, T, function (id) { if (P.tpop) P.tpop.close(); self._tourStart(id); }); } });
  var s = this.state || {}; this.setState({ tourMenuN: (s.tourMenuN || 0) + 1 });
}
_runner() {
  var P = this._P || (this._P = {}), self = this;
  if (P.runner) return P.runner;
  var root = this._rootEl; if (!root) return null;
  P.runner = kitTourRunner({ tours: this._tours(), root: root, top: this._look() === 'kit' ? 46 : 66,
    layer: function () { return self._layer(); },
    ok: function (expect) {   // the builder's predicates ask whether the step was done since it began: a snapshot at its start
      var st = P.runner && P.runner.state(), key = st ? st.id + ':' + st.i : '';
      if (key !== self._tourKey) { self._tourKey = key; self._tourAt = self._tourSnap(); }
      var f = self._tourOk()[expect]; return !!(f && f(self.state || {}, self._tourAt));
    },
    doIt: function (action) { var f = self._tourDo()[action]; if (f) f(); },
    onEnd: function () { self._tourKey = null; var s = self.state || {}; self.setState({ tourEndN: (s.tourEndN || 0) + 1 }); } });
  return P.runner;
}
_tourStart(id) { var R = this._runner(); if (!R) return; this._tourKey = null; R.start(id); var s = this.state || {}; this.setState({ tourStartN: (s.tourStartN || 0) + 1 }); }
_partsSync() {                // after every render: the parts follow the state they show
  var P = this._P; if (!P) return;
  var sig = JSON.stringify(this._kitSet());
  if (P.gear && P.setSig !== sig) { P.setSig = sig; P.gear.kitSet(this._kitSet()); }
  if (P.header && P.lyr !== this._layer()) { P.lyr = this._layer(); P.header.kitSetLayer(P.lyr); }
  this._modeSeg(); this._fillProbs(); this._fillCount(); this._fillWarn();
  if (P.runner && P.runner.state()) P.runner.update();
}
_partsOff() { var P = this._P; if (!P) return; if (P.runner) P.runner.stop(); if (P.tpop) P.tpop.close(); if (P.gear && P.gear.kitClose) P.gear.kitClose(); if (P.header && P.header.kitCloseLayouts) P.header.kitCloseLayouts(); }
