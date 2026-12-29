// node tour_measure.js <report.json> : every tour step measured by sc_tours.json -- the highlight contains its target within 4 px,
// scrollLeft is 0, the coach card does not cover the target. Exit 1 on any failure.
const r = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8')); let n = 0, bad = 0;
r.runs.forEach(run => run.steps.filter(s => /^measure-/.test(s.name)).forEach(s => { n++; const m = JSON.parse(s.eval || s.evalResult || '{}'), why = [];
  if (!m.target) why.push('target not found'); else if (!m.ring) why.push('no highlight');
  else { const [tx, ty, tw, th] = m.target, [rx, ry, rw, rh] = m.ring; if (!(rx <= tx + 4 && ry <= ty + 4 && rx + rw >= tx + tw - 4 && ry + rh >= ty + th - 4)) why.push('highlight ' + m.ring.map(Math.round) + ' does not contain the target ' + m.target.map(Math.round)); }
  if (m.exact && m.target && m.ring && m.ring.some((v, k) => Math.abs(v - (m.target[k] + [-3, -3, 6, 6][k])) > 1)) why.push('highlight ' + m.ring.map(Math.round) + ' is not the target\'s rectangle and 3 px around it, ' + m.target.map(Math.round));   // sc_ring.json, README (22)
  if (m.scrollLeft) why.push('scrollLeft ' + m.scrollLeft);
  if (m.coach && m.target) { const [cx, cy, cw, ch] = m.coach, [tx, ty, tw, th] = m.target; if (cx < tx + tw && cx + cw > tx && cy < ty + th && cy + ch > ty) why.push('the coach card covers the target'); }
  if (why.length) { bad++; console.log('FAIL', run.size, m.step, why.join('; ')); } }));
console.log((bad ? 'FAILED ' : 'ALL PASS ') + (n - bad) + ' of ' + n + ' tour steps'); process.exit(bad ? 1 : 0);
