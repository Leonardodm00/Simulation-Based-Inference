// Pause motion, the waiting mark, provenance and Recompute; a newer request replaces an older one.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('motion');
function rafCount(D) { return D.kind === 'bench' ? D.host.frames.length : D.host.rafs.length; }
function runFrames(D, n) { for (let i = 0; i < n; i++) { if (D.kind === 'bench') { const f = D.host.frames.splice(0); f.forEach(x => x(1000 + i * 16)); } else D.host.extra && (() => { const r = D.host.rafs; D.host.rafs = []; r.forEach(x => x.f(1000 + i * 16)); })(); } }
for (const kind of ['bench', 'analysis']) {
  // waiting: a request shows the waiting mark in the affected panel and in the status bar, labelled simulated
  const D = drive(kind, { layer: 'expert', preset: kind === 'bench' ? 'Activity' : 'Culture', source: kind === 'bench' ? 'trains' : undefined }); if (kind === 'bench') D.set({ kind: 'trains' }); D.settle();
  if (kind === 'bench') D.set({ t0: 33 }); else D.set({ span: [3, 21] });
  const sb = D.text(kind === 'bench' ? 'statusbar' : 'status'), cen = D.text('centre');
  T.info(kind + ': during a wait, status bar', sb); T.info(kind + ': during a wait, centre', cen.slice(0, 300));
  T.ok(/[Cc]omputing/.test(sb) && H.find(D.tour(kind === 'bench' ? 'statusbar' : 'status')[0], n => n.tag === 'canvas').length >= 1, kind + ': the status bar says what is computed, with the waiting mark (canvas)', sb);
  T.ok(/simulated/i.test(JSON.stringify(D.last.root, (k, v) => k === 'parent' ? undefined : v)), kind + ': the wait is labelled simulated');
  // controls stay usable while waiting: open a page and switch layer
  D.click('rail-settings'); T.ok(D.c.state.page === 'settings', kind + ': controls usable during a wait'); D.click('rail-settings');
  // newer request replaces the older one
  if (kind === 'bench') { D.set({ t0: 50 }); D.settle(); const R = D.c._R.stats; T.ok(R && R.key === D.c._want().stats && D.c._landLog.every(k => !/^\["stats",33,/.test(k)), 'bench: a newer request replaces the older one (span 33 never lands)', D.c._landLog.filter(k => /stats/.test(k)).slice(-3)); }
  else { D.set({ span: [4, 22] }); D.settle(); const CA = D.c._cache().stats; T.ok(!Object.keys(CA).some(k => /^3\|21\|/.test(k)) && Object.keys(CA).some(k => /^4\|22\|/.test(k)), 'analysis: a newer request replaces the older one (span 3-21 never lands)', Object.keys(CA)); }
  // provenance after the wait
  const ct = D.text('centre');
  T.ok(/computed now/.test(ct) && /Recompute/.test(ct) || /computed now/.test(ct), kind + ': provenance "computed now" after a computation', ct.slice(0, 300));
  // Recompute action present and works
  const rc = H.find(D.tour('centre')[0], n => n.tag === 'button' && /Recompute/.test(H.vtext(n)));
  if (!rc.length) { D.click(kind === 'bench' ? 'more-map' : 'more-map'); }
  const rc2 = H.find(D.tour('centre')[0], n => n.tag === 'button' && /Recompute/.test(H.vtext(n)));
  T.ok(rc2.length >= 1, kind + ': a Recompute action', rc2.length);
  if (rc2.length) { D.clickNode(rc2[0]); const busy = D.text(kind === 'bench' ? 'statusbar' : 'status'); T.ok(/[Cc]omputing/.test(busy), kind + ': Recompute starts a computation', busy); D.settle(); }
  // read from the saved results with a date
  const D0 = drive(kind, { layer: 'expert', preset: kind === 'bench' ? 'Activity' : 'Culture' }); D0.settle();
  const allTitles = H.find(D0.last.root, n => /saved/.test(n.attrs.title || '')).map(n => n.attrs.title).concat([D0.text('centre')]);
  T.info(kind + ': provenance at start', allTitles.slice(0, 6));
  // pause motion
  const P = drive(kind, { layer: 'expert', preset: kind === 'bench' ? 'Activity' : 'Culture', source: kind === 'bench' ? 'trains' : undefined }); if (kind === 'bench') P.set({ kind: 'trains' }); P.settle();
  P.click('pause'); T.ok(P.c.state.paused === true && /Resume/.test(P.text('pause')), kind + ': Pause motion toggles', P.text('pause'));
  if (kind === 'bench') P.host.frames.length = 0; else P.host.rafs = [];
  if (kind === 'bench') P.set({ t0: 70 }); else P.set({ span: [5, 25] });
  runFrames(P, 3); const n1 = rafCount(P);
  T.ok(n1 === 0, kind + ': paused: no animation frame is requested while a computation waits', n1);
  P.settle(); P.click('pause'); if (kind === 'bench') P.set({ t0: 90 }); else P.set({ span: [6, 26] });
  const n2 = rafCount(P); T.info(kind + ': unpaused frames requested during a wait', n2);
  // reduced motion in CSS
  const css = require('./driver.js').FR[kind].css; T.ok(/prefers-reduced-motion/.test(css), kind + ': CSS respects prefers-reduced-motion');
  // hidden document stops the loop
}
T.done();
