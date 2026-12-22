// The run stepper (contract GD7 amended, D-245): ONE component shows a run in every layout and on the front page. A
// vertical line of small round dots joined by a thin line, one dot per step the run performs (the chosen steps, in run
// order), each with its short name; step groups as small muted labels; states by colour and fill alone:
//   notrun (hollow, muted), waiting (hollow, ink), running (the accent, with the kit's motion; the line filled down to
//   it), done (filled), stale (the done colour as a ring), refused / failed (the flag colour; the reason on click).
// Two uses:
//   kitStepperModel(steps, opts) -> {rows, line, fill, total, k, n}: the pure model, used by the kit's markup.
//   kitStepper(el, {steps, onPick, total, motion}) renders the same DOM into any element (outside a kit layout: the
//   front page's Run step); it needs kit.css (the kt- classes and the palette's variables on an ancestor).
// steps: [{id, name, short, group, groupName, links: [{label, href}], state, elapsed, duration, reason, hover}]
// (group rows are made from `group` / `groupName` / `groupNote` where they change; `off`: a blocked step that no run can start, muted). ASCII only.
var KIT_STEP = { row: 22, group: 20 };
function kitStepperFmt(sec) { if (typeof sec !== 'number' || !(sec >= 0)) return '';   /* null (a step loaded from the HPC has no duration) passed `!(sec >= 0)` and threw on toFixed (orchestrator, 2026-12-02; found by the Posteriors implementer) */ return sec < 10 ? sec.toFixed(1) + ' s' : sec < 120 ? Math.round(sec) + ' s' : Math.floor(sec / 60) + ' min ' + Math.round(sec % 60) + ' s'; }
function kitStepperModel(steps, opts) {
  opts = opts || {}; var rows = [], y = 0, lastG = null, centres = [], fillTo = null, k = 0, NAMES = { notrun: 'not run', waiting: 'waiting', running: 'running', done: 'done', stale: 'stale', blocked: 'blocked', refused: 'blocked', failed: 'failed', flagged: 'flagged' };
  steps.forEach(function (s, i) {
    if (s.group && s.group !== lastG) { rows.push({ isGroup: true, isStep: false, id: 'g-' + s.group, name: s.groupName || s.group, note: s.groupNote || '', links: s.links || [], y: y }); y += KIT_STEP.group; }
    lastG = s.group || lastG;
    var st = s.state === 'refused' ? 'blocked' : (s.state || 'notrun'), c = y + KIT_STEP.row / 2, time = st === 'running' && s.elapsed >= 0 ? kitStepperFmt(s.elapsed) : '';
    var aria = (s.name || s.short) + ': ' + (s.hover || NAMES[st] || st) + (s.duration >= 0 && (st === 'done' || st === 'stale') ? ', ' + kitStepperFmt(s.duration) : '') + (s.reason ? '. ' + s.reason : '');
    rows.push({ isGroup: false, isStep: true, id: s.id, name: s.short || s.name, state: st, cls: 'kt-stp kt-st-' + st + (s.off ? ' kt-stoff' : ''), time: time, aria: aria, y: y, centre: c });
    centres.push(c); if (st === 'done' || st === 'stale' || st === 'running') { fillTo = c; } if (st === 'done') k++;
    y += KIT_STEP.row; });
  var n = centres.length, line = n > 1 ? { top: centres[0], height: centres[n - 1] - centres[0] } : { top: 0, height: 0 };
  var fill = n > 1 && fillTo !== null ? { top: centres[0], height: fillTo - centres[0] } : { top: 0, height: 0 };
  return { rows: rows, line: line, fill: fill, height: y, k: k, n: steps.filter(function (s) { return !s.off; }).length, total: opts.total >= 0 ? kitStepperFmt(opts.total) : '' };
}
function kitStepper(el, o) {
  var M = kitStepperModel(o.steps || [], o), doc = el.ownerDocument || document; el.innerHTML = '';
  var ol = doc.createElement('ol'); ol.className = 'kt-stepper'; ol.setAttribute('aria-label', o.label || 'The run\u2019s steps'); ol.style.height = M.height + 'px';
  var ln = doc.createElement('li'); ln.className = 'kt-stline'; ln.setAttribute('aria-hidden', 'true'); ln.style.top = M.line.top + 'px'; ln.style.height = M.line.height + 'px'; ol.appendChild(ln);
  var fl = doc.createElement('li'); fl.className = 'kt-stfill'; fl.setAttribute('aria-hidden', 'true'); fl.style.top = M.fill.top + 'px'; fl.style.height = M.fill.height + 'px'; ol.appendChild(fl);
  M.rows.forEach(function (r) { var li = doc.createElement('li');
    if (r.isGroup) { li.className = 'kt-stg'; var sp = doc.createElement('span'); sp.textContent = r.name; li.appendChild(sp); if (r.note) { var nt = doc.createElement('span'); nt.className = 'kt-stgn'; nt.textContent = r.note; nt.title = r.note; li.appendChild(nt); }
      r.links.forEach(function (l) { var a = doc.createElement('a'); a.className = 'kt-stlink'; a.href = l.href; a.textContent = l.label; li.appendChild(a); }); }
    else { li.className = r.cls; var b = doc.createElement('button'); b.type = 'button'; b.className = 'kt-stb'; b.setAttribute('aria-label', r.aria); b.title = r.aria;
      b.addEventListener('click', function () { if (o.onPick) o.onPick(r.id); });
      var d; if (r.state === 'running' && typeof logoSpinner === 'function') { d = doc.createElement('canvas'); d.className = 'kt-sdspin'; var dp = (typeof devicePixelRatio === 'number' && devicePixelRatio) || 1; d.width = 14 * dp; d.height = 14 * dp;
        var g = d.getContext('2d'), calm = o.motion === false, was = false;
        // the colour is read once the element is in the page (a part may be built before it is attached); the loop ends when it leaves
        (function frame(t) { if (d.isConnected) was = true; else if (was || (t || 0) > 10000) return; var cs = d.isConnected && typeof getComputedStyle === 'function' ? getComputedStyle(d) : null, col = (cs && cs.getPropertyValue('--accent').trim()) || 'transparent';
          g.setTransform(dp, 0, 0, dp, 0, 0); g.clearRect(0, 0, 14, 14); logoSpinner(g, 7, 7, 5.9, (t || 0) / 1000, col, calm); if ((!calm || !d.isConnected) && typeof requestAnimationFrame === 'function') requestAnimationFrame(frame); })(0); }
      else { d = doc.createElement('i'); d.className = 'kt-sd'; } b.appendChild(d); var nm = doc.createElement('span'); nm.className = 'kt-stn2'; nm.textContent = r.name; b.appendChild(nm);
      var t = doc.createElement('span'); t.className = 'kt-stt'; t.textContent = r.time; b.appendChild(t); li.appendChild(b); }
    ol.appendChild(li); });
  el.appendChild(ol);
  if (M.total) { var p = doc.createElement('p'); p.className = 'kt-sttot'; p.textContent = M.total; el.appendChild(p); }
  return M;
}
if (typeof module !== 'undefined') module.exports = { kitStepper: kitStepper, kitStepperModel: kitStepperModel, kitStepperFmt: kitStepperFmt };
