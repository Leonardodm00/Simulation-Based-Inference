/* audit.js -- injected into the page by render.js. Defines window.__dcAudit(opts) and window.__dcTexts().
 * Coordinates are CSS px in the viewport (the screenshot's coordinates) at the current scroll.
 * Kinds of finding (severity): text_overlap (high), covered (high), covered_by_overlay (low), clipped (medium),
 * leaves_container (medium), blank_canvas (medium; low if the canvas is under 40 px), canvas_text_overlap (medium),
 * canvas_text_clipped (medium), text_over_canvas_text (medium), text_over_graphic (low),
 * text_on_element (medium: text crossing the edge of a painted element it does not belong to),
 * text_covered (high if the cover is opaque, else medium: the centre of a text box is under another element),
 * control_leaves_container (medium: a control sticking out of its nearest painted container),
 * graphic_clipped (medium: a canvas cut by a clipping ancestor that does not scroll),
 * page_overflow_x (medium: the page scrolls sideways; the elements that stick out are listed),
 * control_clipped (medium: a control cut by a clipping ancestor that does not scroll, or by the edge of a page that does not scroll).
 */
(function () {
  'use strict';
  var SEV = { text_overlap: 3, text_covered: 3, covered: 3, text_on_element: 2, control_clipped: 2, control_leaves_container: 2, graphic_clipped: 2, page_overflow_x: 2, clipped: 2, leaves_container: 2, blank_canvas: 2, canvas_text_overlap: 2, canvas_text_clipped: 2, text_over_canvas_text: 2, covered_by_overlay: 1, text_over_graphic: 1 };
  var SEVN = { 3: 'high', 2: 'medium', 1: 'low' };

  function rootEl() { return document.querySelector('x-dc-root') || document.body; }
  function r1(x) { return Math.round(x * 10) / 10; }
  function box(r) { return r ? { x: r1(r.left), y: r1(r.top), w: r1(r.right - r.left), h: r1(r.bottom - r.top) } : null; }
  function inter(a, b) { var l = Math.max(a.left, b.left), t = Math.max(a.top, b.top), r = Math.min(a.right, b.right), bo = Math.min(a.bottom, b.bottom); return r > l && bo > t ? { left: l, top: t, right: r, bottom: bo } : null; }
  function rr(r) { return { left: r.left, top: r.top, right: r.right, bottom: r.bottom }; }
  function alphaOf(c) { if (!c || c === 'transparent') return 0; var m = /rgba?\(([^)]+)\)/.exec(c); if (!m) return 1; var p = m[1].split(/[ ,\/]+/).filter(Boolean); return p.length > 3 ? parseFloat(p[3]) : 1; }
  function short(s, n) { s = String(s || '').replace(/\s+/g, ' ').trim(); n = n || 70; return s.length > n ? s.slice(0, n - 1) + '…' : s; }

  function selPath(el) {
    var root = rootEl(), parts = [], cur = el, depth = 0;
    while (cur && cur.nodeType === 1 && cur !== root && depth < 7) {
      var p = cur.tagName.toLowerCase();
      if (cur.id) p += '#' + cur.id;
      var dt = cur.getAttribute('data-tour'); if (dt) p += '[data-tour="' + dt + '"]';
      var cls = (cur.getAttribute('class') || '').trim().split(/\s+/).filter(function (c) { return c && !/^pal-/.test(c); }).slice(0, 2);
      if (cls.length) p += '.' + cls.join('.');
      var par = cur.parentElement;
      if (!dt && !cur.id && par) { var same = Array.prototype.filter.call(par.children, function (c) { return c.tagName === cur.tagName; }); if (same.length > 1) p += ':nth-of-type(' + (same.indexOf(cur) + 1) + ')'; }
      parts.unshift(p);
      if ((dt || cur.id) && depth > 0) break;
      cur = par; depth++;
    }
    return parts.join(' > ');
  }
  function who(el, rect, text) {
    var lab = el.getAttribute && (el.getAttribute('aria-label') || el.getAttribute('title'));
    return { path: selPath(el), text: short(text != null ? text : (el.textContent || lab || '')), label: lab || undefined, rect: box(rect || el.getBoundingClientRect()) };
  }

  // ------------------------------------------------------------------ visibility and clipping
  var CS = new Map(); function cs(el) { var s = CS.get(el); if (!s) { s = getComputedStyle(el); CS.set(el, s); } return s; }
  var OP = new Map();
  function opacity(el) { if (!el || el.nodeType !== 1) return 1; if (OP.has(el)) return OP.get(el); var o = parseFloat(cs(el).opacity); o = (isNaN(o) ? 1 : o) * opacity(el.parentElement); OP.set(el, o); return o; }
  function shown(el) { var s = cs(el); return s.visibility === 'visible' && s.display !== 'none' && opacity(el) > 0.05; }
  function docRect() {
    var de = document.documentElement, b = document.body, hid = /hidden|clip/.test(cs(de).overflow + cs(b).overflow);
    return hid ? { left: 0, top: 0, right: innerWidth, bottom: innerHeight } : { left: -scrollX, top: -scrollY, right: Math.max(de.scrollWidth, innerWidth) - scrollX, bottom: Math.max(de.scrollHeight, innerHeight) - scrollY };
  }
  var VIEW = null, CC = new Map(), AC = new Map();
  // clip imposed on el's box by its ancestors: {rect, chain: [clipping elements]}
  function ancClip(el) {
    if (AC.has(el)) return AC.get(el);
    var s = cs(el), res;
    if (s.position === 'fixed') res = { rect: { left: 0, top: 0, right: innerWidth, bottom: innerHeight }, chain: [] };
    else if (s.position === 'absolute') { var cb = el.offsetParent; res = cb ? contentClip(cb) : { rect: VIEW, chain: [] }; }
    else res = el.parentElement && el.parentElement !== document.documentElement ? contentClip(el.parentElement) : { rect: VIEW, chain: [] };
    AC.set(el, res); return res;
  }
  // clip that applies to el's content (its own overflow included)
  function contentClip(el) {
    if (CC.has(el)) return CC.get(el);
    var res;
    if (el === document.body || el === document.documentElement) res = { rect: VIEW, chain: [] };
    else {
      var a = ancClip(el), s = cs(el), ox = s.overflowX !== 'visible', oy = s.overflowY !== 'visible';
      if (!ox && !oy) res = a;
      else {
        var b = el.getBoundingClientRect(), l = b.left + el.clientLeft, t = b.top + el.clientTop;
        var own = { left: ox ? l : -1e9, top: oy ? t : -1e9, right: ox ? l + el.clientWidth : 1e9, bottom: oy ? t + el.clientHeight : 1e9 };
        res = { rect: a.rect ? inter(a.rect, own) : null, chain: a.chain.concat([el]) };
      }
    }
    CC.set(el, res); return res;
  }

  // ------------------------------------------------------------------ the text boxes
  var TEXTUAL = /^(text|search|email|url|tel|number|password|)$/;
  function textItems() {
    var root = rootEl(), out = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n, range = document.createRange();
    while ((n = w.nextNode())) {
      var t = n.nodeValue; if (!t || !t.trim()) continue;
      var el = n.parentElement; if (!el || el.closest('script,style,textarea,select')) continue;
      var item = { node: n, el: el, text: t.trim(), all: [], vis: [] };
      out.push(item);
      if (!shown(el) || alphaOf(cs(el).color) === 0) continue;
      range.selectNodeContents(n);
      var clip = contentClip(el).rect;
      Array.prototype.forEach.call(range.getClientRects(), function (r) {
        if (r.width < 0.5 || r.height < 0.5) return;
        item.all.push(rr(r)); var c = clip && inter(r, clip);
        if (c && c.right - c.left > 2 && c.bottom - c.top > 2) item.vis.push(c); // 2 px or less: a screen-reader-only text, not seen
      });
    }
    // the text drawn inside form fields (value or placeholder)
    root.querySelectorAll('input,textarea,select').forEach(function (el) {
      if (el.tagName === 'INPUT' && !TEXTUAL.test(el.type || '')) return;
      var t = el.tagName === 'SELECT' ? (el.selectedOptions[0] || {}).textContent : (el.value || el.placeholder);
      if (!t || !String(t).trim() || !shown(el)) return;
      var b = el.getBoundingClientRect(), s = cs(el);
      var r = { left: b.left + el.clientLeft + parseFloat(s.paddingLeft), top: b.top + el.clientTop + parseFloat(s.paddingTop), right: b.left + el.clientLeft + el.clientWidth - parseFloat(s.paddingRight), bottom: b.top + el.clientTop + el.clientHeight - parseFloat(s.paddingBottom) };
      var c = ancClip(el).rect && inter(r, ancClip(el).rect);
      out.push({ node: null, el: el, field: true, text: String(t).trim(), all: [r], vis: c ? [c] : [] });
    });
    return out;
  }
  function related(a, b) { return a === b || a.contains(b) || b.contains(a); }
  function hasPaint(el) {
    var s = cs(el);
    if (alphaOf(s.backgroundColor) > 0.02 || s.backgroundImage !== 'none') return true;
    return ['Top', 'Right', 'Bottom', 'Left'].some(function (k) { return parseFloat(s['border' + k + 'Width']) > 0 && s['border' + k + 'Style'] !== 'none' && alphaOf(s['border' + k + 'Color']) > 0.02; });
  }
  function opaque(el) { var s = cs(el); return alphaOf(s.backgroundColor) >= 0.5 || (s.backdropFilter && s.backdropFilter !== 'none') || s.backgroundImage !== 'none'; }
  // an overlay: a popover, menu or dialog drawn over the page (role, or positioned with a z-index), not holding `under`
  function overlayOf(el, under) {
    for (var e = el; e && e !== rootEl(); e = e.parentElement) {
      if (under && e.contains(under)) return null;
      var s = cs(e);
      if (e.matches('[role=dialog],[role=menu],[role=listbox],[role=tooltip],[aria-modal]') || ((s.position === 'absolute' || s.position === 'fixed') && s.zIndex !== 'auto' && +s.zIndex > 0)) return e;
    }
    return null;
  }
  // text or a control scrolled under a sticky header (or foot) of ITS OWN scroller: the header stays where it is on purpose and the
  // reader scrolls the text back into view, as with text scrolled past the scroller's edge, which is not reported either. Only when
  // all of it holds: the cover is opaque (else the two are read over each other), it is stuck now, it is in the same scroller, and
  // some scroll position of that scroller shows the text clear of it. A header that hides text at every position is still reported
  // (the kit's editor, by the orchestrator's order, 2026-12-23: the Run panel's text under its header).
  function underSticky(cover, el) {
    for (var s = cover; s && s !== rootEl() && !s.contains(el); s = s.parentElement) {
      if (cs(s).position !== 'sticky' || !opaque(s)) continue;
      var c = s.parentElement; while (c && c !== rootEl() && !/auto|scroll/.test(cs(c).overflowY)) c = c.parentElement;
      if (!c || c === rootEl() || !c.contains(el)) return false;
      var b = c.getBoundingClientRect(), top = b.top + c.clientTop, bot = top + c.clientHeight, S = s.getBoundingClientRect(), E = el.getBoundingClientRect(), max = c.scrollHeight - c.clientHeight;
      if (cs(s).top !== 'auto' && S.top - top < (bot - top) / 2) return c.scrollTop > 0 && E.top + c.scrollTop >= S.bottom - 1;
      return cs(s).bottom !== 'auto' && c.scrollTop < max - 0.5 && E.bottom - (max - c.scrollTop) <= S.top + 1;
    }
    return false;
  }
  function inView(x, y) { return x >= 0 && y >= 0 && x < innerWidth && y < innerHeight; }

  window.__dcTexts = function () {
    VIEW = docRect(); CS.clear(); OP.clear(); CC.clear(); AC.clear();
    return textItems().map(function (it) { return { text: it.text.replace(/\s+/g, ' '), visible: it.vis.length > 0, field: !!it.field, path: selPath(it.el) }; });
  };

  window.__dcAudit = function (opts) {
    opts = opts || {}; var TOL = opts.tol == null ? 1 : opts.tol;
    VIEW = docRect(); CS.clear(); OP.clear(); CC.clear(); AC.clear();
    var root = rootEl(), F = [], suppressed = { screen_reader_only: 0, occluded_overlaps: 0, ellipsis_clips: 0, offscreen_controls: 0, hidden_in_scroller: 0 };
    var items = textItems(), vis = items.filter(function (it) { return it.vis.length; });
    function sticky() { suppressed.under_sticky = (suppressed.under_sticky || 0) + 1; }
    function add(kind, o) { o.kind = kind; o.severity = o.severity || SEVN[SEV[kind]]; F.push(o); }

    // (a) text boxes of different, unrelated elements that intersect by more than TOL in both directions
    var seen = new Set();
    for (var i = 0; i < vis.length; i++) for (var j = i + 1; j < vis.length; j++) {
      var A = vis[i], B = vis[j]; if (related(A.el, B.el)) continue;
      var best = null;
      A.vis.forEach(function (ra) { B.vis.forEach(function (rb) { var x = inter(ra, rb); if (x && x.right - x.left > TOL && x.bottom - x.top > TOL) { var ar = (x.right - x.left) * (x.bottom - x.top); if (!best || ar > best.ar) best = { x: x, ra: ra, rb: rb, ar: ar }; } }); });
      if (!best) continue;
      var key = A.el === B.el ? null : [selPath(A.el), selPath(B.el), A.text, B.text].join('|'); if (seen.has(key)) continue; seen.add(key);
      // is one of the two hidden under an opaque surface that holds the other?
      var cx = (best.x.left + best.x.right) / 2, cy = (best.x.top + best.x.bottom) / 2, occl = false;
      if (inView(cx, cy)) {
        var hit = document.elementFromPoint(cx, cy);
        if (hit) {
          var top = (hit === A.el || A.el.contains(hit)) ? A : (hit === B.el || B.el.contains(hit)) ? B : null;
          // the point may fall beside the letters, on the element that holds one of the two texts and not the other (a paragraph around a
          // subscript): that text is the one on top (2026-12-23: a legend under an open popover was reported against a subscript of it)
          if (!top && hit.contains(A.el) !== hit.contains(B.el)) top = hit.contains(A.el) ? A : B;
          var under = top === A ? B : top === B ? A : null;
          // walking up from the topmost element: an opaque surface met before reaching the hidden one's branch hides it
          for (var e = hit; e && e !== root; e = e.parentElement) {
            if (under ? e.contains(under.el) : (e.contains(A.el) || e.contains(B.el))) break;
            if (opaque(e) && inter(e.getBoundingClientRect(), best.x)) { occl = true; break; }
          }
        }
      }
      if (occl) { suppressed.occluded_overlaps++; continue; }
      add('text_overlap', { a: who(A.el, best.ra, A.text), b: who(B.el, best.rb, B.text), overlap: box(best.x), area: r1(best.ar) });
    }

    // (g) text that crosses the edge of another painted element (a chip, a button, a panel) it does not belong to;
    // (h) text whose centre is covered by an element it does not belong to
    var painted = Array.prototype.filter.call(root.querySelectorAll('*'), function (el) { return shown(el) && hasPaint(el) && el.getBoundingClientRect().width > 1; });
    var gseen = new Set();
    vis.forEach(function (it) {
      painted.forEach(function (p) {
        if (related(it.el, p)) return;
        var ov = overlayOf(it.el, p) || overlayOf(p, it.el); if (ov) { suppressed.overlay_over_page = (suppressed.overlay_over_page || 0) + 1; return; }
        if (underSticky(p, it.el) || underSticky(it.el, p)) { sticky(); return; }
        var pb = p.getBoundingClientRect(), pc = ancClip(p).rect, pv = pc && inter(pb, pc); if (!pv) return;
        it.vis.forEach(function (r) {
          var x = inter(r, pv); if (!x || x.right - x.left <= TOL || x.bottom - x.top <= TOL) return;
          var inside = r.left >= pv.left - TOL && r.right <= pv.right + TOL && r.top >= pv.top - TOL && r.bottom <= pv.bottom + TOL;
          if (inside) return; // wholly inside: layered on purpose (a badge) or hidden -- (h) decides
          var k = selPath(it.el) + '|' + it.text + '|' + selPath(p); if (gseen.has(k)) return; gseen.add(k);
          add('text_on_element', { a: who(it.el, r, it.text), b: who(p, pb), overlap: box(x), area: r1((x.right - x.left) * (x.bottom - x.top)) });
        });
      });
      if (it.field || cs(it.el).pointerEvents === 'none') return;
      var r0 = it.vis[0], cx = (r0.left + r0.right) / 2, cy = (r0.top + r0.bottom) / 2; if (!inView(cx, cy)) return;
      var hit = document.elementFromPoint(cx, cy);
      if (hit && !related(hit, it.el) && overlayOf(hit, it.el)) add('covered_by_overlay', { a: who(it.el, r0, it.text), b: who(hit, hit.getBoundingClientRect()), at: { x: r1(cx), y: r1(cy) }, note: 'text under an open popover, menu or dialog' });
      else if (hit && !related(hit, it.el) && underSticky(hit, it.el)) sticky();
      else if (hit && !related(hit, it.el)) add('text_covered', { a: who(it.el, r0, it.text), b: who(hit, hit.getBoundingClientRect()), at: { x: r1(cx), y: r1(cy) }, severity: opaque(hit) ? 'high' : 'medium' });
    });

    // (i) the page is wider than the viewport: a horizontal scroll bar, and whatever sticks out
    var deX = document.documentElement;
    if (deX.scrollWidth > innerWidth + TOL && !/hidden|clip/.test(cs(deX).overflowX + cs(document.body).overflowX)) {
      var culprits = Array.prototype.filter.call(root.querySelectorAll('*'), function (el) {
        var b = el.getBoundingClientRect(), pb = el.parentElement && el.parentElement.getBoundingClientRect();
        return b.width > 0 && b.right + scrollX > innerWidth + TOL && (!pb || pb.right + scrollX <= innerWidth + TOL) && shown(el);
      }).slice(0, 5);
      add('page_overflow_x', { a: { path: 'html', text: 'the page is ' + deX.scrollWidth + ' px wide in a ' + innerWidth + ' px viewport', rect: null },
        culprits: culprits.map(function (el) { return who(el); }), beyond: deX.scrollWidth - innerWidth });
    }

    // (b) clipped text: an element that hides overflow, whose text goes past its padding box, without an ellipsis
    root.querySelectorAll('*').forEach(function (el) {
      var s = cs(el); if (s.display === 'none') return;
      var hx = /hidden|clip/.test(s.overflowX), hy = /hidden|clip/.test(s.overflowY); if (!hx && !hy) return;
      if (!el.getClientRects().length) return; // no box (inside a display: none)
      if (el.clientWidth <= 2 || el.clientHeight <= 2) { suppressed.screen_reader_only++; return; } // the visually-hidden pattern
      var ovx = hx && el.scrollWidth > el.clientWidth + TOL, ovy = hy && el.scrollHeight > el.clientHeight + TOL; if (!ovx && !ovy) return;
      var b = el.getBoundingClientRect(), l = b.left + el.clientLeft, t = b.top + el.clientTop, pr = { left: l, top: t, right: l + el.clientWidth, bottom: t + el.clientHeight };
      var ellX = s.textOverflow === 'ellipsis', clampY = s.webkitLineClamp && s.webkitLineClamp !== 'none';
      var lost = [], px = 0, py = 0;
      items.forEach(function (it) {
        if (!it.all.length || !el.contains(it.el) || contentClip(it.el).chain.indexOf(el) < 0 || !shown(it.el)) return;
        it.all.forEach(function (r) {
          var dx = ovx ? Math.max(0, pr.left - r.left, r.right - pr.right) : 0, dy = ovy ? Math.max(0, pr.top - r.top, r.bottom - pr.bottom) : 0;
          if (dx > TOL && ellX) { suppressed.ellipsis_clips++; dx = 0; }
          if (dy > TOL && clampY) { suppressed.ellipsis_clips++; dy = 0; }
          // text that is wholly outside is "hidden", text cut across the edge is "clipped": both are lost to the reader
          if (dx > TOL || dy > TOL) { lost.push(short(it.text, 40)); px = Math.max(px, dx); py = Math.max(py, dy); }
        });
      });
      if (lost.length) add('clipped', { a: who(el, b), lost: Array.from(new Set(lost)).slice(0, 6), nLost: lost.length, beyond: { x: r1(px), y: r1(py) }, note: 'overflow ' + s.overflowX + '/' + s.overflowY + ', text-overflow ' + s.textOverflow });
    });

    // (c) text that leaves its nearest container with a background or a border
    vis.forEach(function (it) {
      var c = it.el; while (c && c !== root && !hasPaint(c)) c = c.parentElement;
      if (!c || c === root) return;
      var cb = c.getBoundingClientRect(), worst = null;
      it.vis.forEach(function (r) { var d = Math.max(cb.left - r.left, r.right - cb.right, cb.top - r.top, r.bottom - cb.bottom); if (d > TOL && (!worst || d > worst.d)) worst = { d: d, r: r }; });
      if (worst) add('leaves_container', { a: who(it.el, worst.r, it.text), b: who(c, cb, ''), beyond: r1(worst.d) });
    });

    // (d) controls whose centre is covered by an element that is neither their descendant nor their ancestor
    var sx = scrollX, sy = scrollY;
    var ctl = Array.prototype.filter.call(root.querySelectorAll('*'), function (el) {
      return el.matches('button,a[href],input,select,textarea,[role=button],[role=switch],[role=tab],[role=checkbox],[role=slider]') ||
        (window.__dc && window.__dc.hasHandler(el, 'click')) || (window.__dc && window.__dc.hasHandler(el, 'pointerdown')) || (window.__dc && window.__dc.hasHandler(el, 'mousedown'));
    });
    ctl.forEach(function (el) {
      if (!shown(el)) return;
      var b = el.getBoundingClientRect(); if (b.width < 1 || b.height < 1) return;
      var ac = ancClip(el), a = ac.rect, v = a && inter(b, a);
      // a control cut by a clipping ancestor that does not scroll, or by the edge of a page that does not scroll that way
      var scroller = ac.chain.some(function (c) { return /auto|scroll/.test(cs(c).overflowX + cs(c).overflowY); });
      if (!v) { if (scroller) suppressed.hidden_in_scroller++; else add('control_clipped', { a: who(el, b), b: { path: '(nothing visible: cut away by ' + (ac.chain.length ? selPath(ac.chain[ac.chain.length - 1]) : 'the viewport') + ')', text: '', rect: null }, beyond: r1(Math.max(b.right - b.left, b.bottom - b.top)) }); return; }
      var de = document.documentElement, hs = de.scrollWidth > innerWidth && !/hidden|clip/.test(cs(de).overflowX + cs(document.body).overflowX);
      var vs = de.scrollHeight > innerHeight && !/hidden|clip/.test(cs(de).overflowY + cs(document.body).overflowY);
      var vv = inter(v, { left: hs ? -1e9 : 0, right: hs ? 1e9 : innerWidth, top: vs ? -1e9 : 0, bottom: vs ? 1e9 : innerHeight });
      var cut = !vv ? Math.max(b.right - b.left, b.bottom - b.top) : Math.max((b.right - b.left) - (vv.right - vv.left), (b.bottom - b.top) - (vv.bottom - vv.top));
      if (!scroller && cut > TOL) add('control_clipped', { a: who(el, b), b: vv ? { path: '(visible part)', text: '', rect: box(vv) } : { path: '(nothing visible)', text: '', rect: null }, beyond: r1(cut) });
      if (!vv) return;
      // a control that sticks out of its nearest painted container (a bar, a panel, a sheet)
      var pc = el.parentElement; while (pc && pc !== root && !hasPaint(pc)) pc = pc.parentElement;
      if (pc && pc !== root && !overlayOf(el, pc)) { var pcb = pc.getBoundingClientRect(), dd = Math.max(pcb.left - vv.left, vv.right - pcb.right, pcb.top - vv.top, vv.bottom - pcb.bottom);
        if (dd > TOL) add('control_leaves_container', { a: who(el, b), b: who(pc, pcb, ''), beyond: r1(dd) }); }
      var cx = (v.left + v.right) / 2, cy = (v.top + v.bottom) / 2;
      if (!inView(cx, cy)) {
        if (opts.scrollControls === false) { suppressed.offscreen_controls++; return; }
        window.scrollTo(scrollX + cx - innerWidth / 2, scrollY + cy - innerHeight / 2);
        b = el.getBoundingClientRect(); CC.clear(); AC.clear(); VIEW = docRect(); a = ancClip(el).rect; v = a && inter(b, a); if (!v) return;
        cx = (v.left + v.right) / 2; cy = (v.top + v.bottom) / 2; if (!inView(cx, cy)) { suppressed.offscreen_controls++; return; }
      }
      var hit = document.elementFromPoint(cx, cy);
      if (!hit || related(hit, el)) return;
      var pe = cs(el).pointerEvents === 'none' ? ' (the control has pointer-events: none)' : '';
      var overlay = overlayOf(hit, el); if (!overlay && underSticky(hit, el)) { sticky(); return; }
      add(overlay ? 'covered_by_overlay' : 'covered', { a: who(el, b), b: who(hit, hit.getBoundingClientRect()), at: { x: r1(cx), y: r1(cy) }, note: 'scroll ' + Math.round(scrollX) + ',' + Math.round(scrollY) + pe });
    });
    window.scrollTo(sx, sy); CC.clear(); AC.clear(); VIEW = docRect();

    // (e) canvases: box, drawn or blank; (f) the words drawn inside them
    var canvases = [];
    root.querySelectorAll('canvas').forEach(function (cv) {
      var b = cv.getBoundingClientRect(), info = { path: selPath(cv), rect: box(b), backing: [cv.width, cv.height], shown: shown(cv) && b.width > 0 && b.height > 0 };
      try {
        var ctx = cv.getContext('2d');
        if (ctx && cv.width && cv.height) {
          var d = ctx.getImageData(0, 0, cv.width, cv.height).data, n = cv.width * cv.height, cnt = new Map(), opaqueN = 0;
          var step = n > 400000 ? 3 : 1, m = 0;
          for (var p = 0; p < n; p += step) { var k = 4 * p; if (d[k + 3]) opaqueN++; var key = (d[k] >> 3) + ',' + (d[k + 1] >> 3) + ',' + (d[k + 2] >> 3) + ',' + (d[k + 3] >> 3); cnt.set(key, (cnt.get(key) || 0) + 1); m++; }
          var top = 0; cnt.forEach(function (c) { if (c > top) top = c; });
          info.nonBackground = r1(100 * (m - top) / m); info.colours = cnt.size; info.opaque = r1(100 * opaqueN / m);
          info.drawn = (m - top) / m > 0.0005 && cnt.size > 1;
        } else info.drawn = null;
      } catch (err) { info.drawn = null; info.error = String(err); }
      var sxs = b.width / (cv.width || 1), sys = b.height / (cv.height || 1), ox = b.left + cv.clientLeft, oy = b.top + cv.clientTop;
      info.texts = (cv.__dcText || []).map(function (t) { return { text: t.text, r: { left: ox + t.box[0] * sxs, top: oy + t.box[1] * sys, right: ox + t.box[2] * sxs, bottom: oy + t.box[3] * sys } }; });
      canvases.push(info);
      if (info.shown) { var gc = ancClip(cv), gsc = gc.chain.some(function (c) { return /auto|scroll/.test(cs(c).overflowX + cs(c).overflowY); }), gv = gc.rect && inter(b, gc.rect);
        var gcut = !gv ? Math.max(b.width, b.height) : Math.max(b.width - (gv.right - gv.left), b.height - (gv.bottom - gv.top));
        if (!gsc && gcut > TOL) add('graphic_clipped', { a: { path: info.path, text: '(canvas)', rect: info.rect }, b: { path: gv ? '(visible part)' : '(nothing visible)', text: '', rect: box(gv) }, beyond: r1(gcut) }); }
      if (info.shown && info.drawn === false) add('blank_canvas', { a: { path: info.path, text: '', rect: info.rect }, note: 'nothing drawn: ' + info.colours + ' colour(s)' + (b.width < 40 || b.height < 40 ? '; a small canvas (an idle waiting mark?)' : ''), severity: b.width < 40 || b.height < 40 ? 'low' : undefined });
      if (!info.shown) return;
      var T = info.texts, cr = rr(b), cseen = new Set();
      T.forEach(function (t, i2) {
        var d2 = Math.max(cr.left - t.r.left, t.r.right - cr.right, cr.top - t.r.top, t.r.bottom - cr.bottom);
        if (d2 > TOL) add('canvas_text_clipped', { a: { path: info.path, text: t.text, rect: box(t.r) }, b: { path: info.path, text: '(the canvas)', rect: info.rect }, beyond: r1(d2) });
        for (var j2 = i2 + 1; j2 < T.length; j2++) {
          var u = T[j2], x2 = inter(t.r, u.r); if (!x2 || x2.right - x2.left <= TOL || x2.bottom - x2.top <= TOL) continue;
          if (t.text === u.text && Math.abs(t.r.left - u.r.left) < 1 && Math.abs(t.r.top - u.r.top) < 1) continue; // the same word drawn twice
          var k2 = t.text + '|' + u.text; if (cseen.has(k2)) continue; cseen.add(k2);
          add('canvas_text_overlap', { a: { path: info.path, text: t.text, rect: box(t.r) }, b: { path: info.path, text: u.text, rect: box(u.r) }, overlap: box(x2) });
        }
      });
      vis.forEach(function (it) {
        if (related(it.el, cv)) return;
        // text in an opaque overlay (an open popover, a sheet) that lies over the canvas hides the canvas's own
        // words on purpose: the same exemption as the element pairs above (the orchestrator, 2026-11-30)
        if (overlayOf(it.el, cv)) { suppressed.overlay_over_page = (suppressed.overlay_over_page || 0) + 1; return; }
        it.vis.forEach(function (r) {
          if (!inter(r, cr)) return;
          var hitText = T.filter(function (t) { var x3 = inter(r, t.r); return x3 && x3.right - x3.left > TOL && x3.bottom - x3.top > TOL; });
          // text on an opaque plate of its own over the canvas (the "Computing" chip): what the plate covers of a canvas word is hidden, not
          // read through the text, as for two DOM texts above. Only the words whose overlap with the text lies on that plate; a plate that
          // is translucent, or text without one, is still reported (the kit's editor, by the orchestrator's order, 2026-12-23)
          var plate = null; for (var e2 = it.el; e2 && e2 !== root && !e2.contains(cv); e2 = e2.parentElement) if (alphaOf(cs(e2).backgroundColor) >= 0.95 && opacity(e2) >= 0.95) { plate = e2.getBoundingClientRect(); break; }
          if (plate) hitText = hitText.filter(function (t) { var x5 = inter(r, t.r), hid = x5.left >= plate.left - TOL && x5.right <= plate.right + TOL && x5.top >= plate.top - TOL && x5.bottom <= plate.bottom + TOL; if (hid) suppressed.occluded_overlaps++; return !hid; });
          if (hitText.length) add('text_over_canvas_text', { a: who(it.el, r, it.text), b: { path: info.path, text: hitText.map(function (t) { return t.text; }).slice(0, 4).join(' / '), rect: box(hitText[0].r) } });
        });
      });
    });
    // text that lies over a drawing (canvas, svg, img) it does not belong to
    var gfx = Array.prototype.filter.call(root.querySelectorAll('canvas,svg,img'), function (g) { return !(g.parentElement && g.parentElement.closest('svg')) && shown(g); });
    vis.forEach(function (it) {
      gfx.forEach(function (g) {
        if (related(it.el, g)) return; var gb = g.getBoundingClientRect(); if (gb.width < 2 || gb.height < 2) return;
        var c2 = ancClip(g).rect, gv = c2 && inter(gb, c2); if (!gv) return;
        var hitr = null; it.vis.forEach(function (r) { var x4 = inter(r, gv); if (x4 && x4.right - x4.left > TOL && x4.bottom - x4.top > TOL) hitr = hitr || { r: r, x: x4 }; });
        if (hitr) add('text_over_graphic', { a: who(it.el, hitr.r, it.text), b: who(g, gb, '(' + g.tagName.toLowerCase() + ')'), overlap: box(hitr.x) });
      });
    });

    var SR = { high: 3, medium: 2, low: 1 };
    F.sort(function (p, q) { return SR[q.severity] - SR[p.severity] || SEV[q.kind] - SEV[p.kind] || (q.area || 0) - (p.area || 0); });
    var counts = {}, bySeverity = { high: 0, medium: 0, low: 0 }; F.forEach(function (f) { counts[f.kind] = (counts[f.kind] || 0) + 1; bySeverity[f.severity]++; });
    return { viewport: [innerWidth, innerHeight], scroll: [scrollX, scrollY], textBoxes: vis.length, textNodes: items.length, controls: ctl.length,
      counts: counts, bySeverity: bySeverity, suppressed: suppressed, canvases: canvases.map(function (c) { var o = Object.assign({}, c); o.texts = c.texts.length; return o; }), findings: F };
  };
})();
