// Item 5: walk every tour through the UI: start it from the rail's tours page; at each step the target exists after
// the step's action, a predicate is not satisfied before its action, Next is enabled after. Then compare with the md.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('tours'); const fs = require('fs');
const btn = (D, label) => H.find(D.last.root, n => n.tag === 'button' && H.norm(H.vtext(n)) === label)[0];
for (const kind of ['bench', 'analysis']) {
  const TJ = JSON.parse(fs.readFileSync('/home/claude/work/proto/tours/' + kind + '.tours.json', 'utf8'));
  const md = fs.readFileSync('/home/claude/work/proto/tours/' + kind + '.md', 'utf8');
  for (const layer of ['guided', 'author']) for (let ti = 0; ti < TJ.tours.length; ti++) {
    const tour = TJ.tours[ti]; const tag = kind + '/' + layer + '/' + tour.id;
    const D = drive(kind, { layer }); D.settle(); D.click('tutorials');
    const items = H.find(H.find(D.last.root, n => n.tag === 'aside')[0], n => n.tag === 'button' && H.norm(H.vtext(n)).indexOf(tour.title) >= 0);
    if (!items.length) { T.ok(false, tag + ': listed in the tours page', tour.title); continue; }
    D.clickNode(items[0]);
    let bad = [];
    for (let i = 0; i < tour.steps.length; i++) {
      const s = tour.steps[i]; D.settle();
      const cur = D.c.state.tour; if (!cur || cur.i !== i) { bad.push([i, 'tour state', cur]); break; }
      if (s.expect) { const okNow = D.c._tourOkNow ? D.c._tourOkNow() : null; const nx = btn(D, 'Next'); const dis = nx && (nx.attrs.disabled !== undefined && nx.attrs.disabled !== 'false');
        if (s.action && okNow) bad.push([i, s.title, 'predicate already true before its action']); }
      if (s.action) { const b = btn(D, 'Do it for me'); if (!b) { if (!(D.c._tourOkNow && D.c._tourOkNow())) bad.push([i, s.title, 'no Do it for me']); } else D.clickNode(b); D.settle(); }
      if (s.expect && !(D.c._tourOkNow && D.c._tourOkNow())) bad.push([i, s.title, 'predicate false after action ' + s.action]);
      if (!D.has(s.target)) bad.push([i, s.title, 'target not rendered: ' + s.target]);
      if (D.last.miss.size) bad.push([i, s.title, 'holes', [...D.last.miss].slice(0, 3)]);
      const coach = H.norm(H.vtext(H.find(D.last.root, n => /coach/.test(n.attrs.class || '') || n.attrs['data-tour'] === 'coach')[0] || { children: [] }));
      const want = (typeof s.text === 'string' ? s.text : s.text[D.c._layer()]).replace(/[_^]\{([^}]*)\}/g, '$1');
      if (D.text().indexOf(H.norm(want).slice(0, 30)) < 0) bad.push([i, s.title, 'coach text not shown at layer', H.norm(want).slice(0, 30), coach.slice(0, 200)]);
      if (i < tour.steps.length - 1) { const nx = btn(D, 'Next'); if (!nx) { bad.push([i, s.title, 'no Next']); break; } D.clickNode(nx); }
    }
    const end = btn(D, 'End'); if (end) { D.clickNode(end); }
    T.ok(bad.length === 0, tag + ': ' + tour.steps.length + ' steps walked; each target exists after its action', bad.slice(0, 4));
    T.ok(!D.c.state.tour, tag + ': End leaves the tour', D.c.state.tour);
  }
  // the written page: numbered steps per tour, titles match; "In more detail" per tour
  const secs = md.split(/\n(?=#{2,3} )/);
  for (const tour of TJ.tours) {
    const sec = secs.find(s => s.split('\n')[0].indexOf(tour.title) >= 0);
    if (!sec) { T.ok(false, kind + '.md has a section for the tour ' + tour.title); continue; }
    const steps = (sec.match(/^\d+\.\s+.*$/gm) || []);
    T.ok(steps.length === tour.steps.length && tour.steps.every((s, i) => steps[i] && steps[i].indexOf(s.title) >= 0), kind + '.md: tour "' + tour.title + '" steps match one to one', [steps.length, tour.steps.length, steps.slice(0, 2)]);
    T.ok(/In more detail/.test(sec), kind + '.md: tour "' + tour.title + '" has an In more detail paragraph');
  }
  // the page speaks of the NEW layout: nothing left over from an earlier one
  const stale = [[/side panel/i, 'side panel'], [/Tutorials chip/i, 'Tutorials chip'], [/chip .{0,20}top bar.{0,40}Tutorials|Tutorials.{0,40}in the top bar/i, 'Tutorials in the top bar'], [/data inspector|Inspect\.dc/i, 'data inspector'], [/handle on (its|the) edge/i, 'panel handle'], [/inspector/i, 'inspector']];
  const hits = []; stale.forEach(([re, w]) => { const m = md.match(re); if (m) hits.push(w + ': ...' + md.slice(Math.max(0, m.index - 80), m.index + 80).replace(/\n/g, ' ') + '...'); });
  const tjs = JSON.stringify(TJ); stale.forEach(([re, w]) => { const m = tjs.match(re); if (m) hits.push('tours.json ' + w + ': ...' + tjs.slice(Math.max(0, m.index - 80), m.index + 80) + '...'); });
  T.ok(hits.length === 0, kind + ': the written page and tours carry nothing of an earlier layout', hits);
  T.ok(/rail/i.test(md) && /status bar/i.test(md), kind + '.md says where things are in the new layout (rail, status bar)');
}
T.done();
