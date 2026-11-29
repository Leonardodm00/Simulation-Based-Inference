const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('comply');
const LAYERS = ['guided', 'standard', 'expert', 'author'];
const flagCol = n => /var\(--flag\)/.test(JSON.stringify(n.attrs) + H.find(n, x => /--flag/.test(x.attrs.style || '') || /flag/.test(x.attrs.class || '')).length);
for (const layer of LAYERS) for (const wf of ['infer', 'quick', 'full', 'prepro']) for (const ref of ['none', 'bank']) for (const bank of ['synth', 'illustrative']) {
  const tag = `bench/${layer}/${wf}/${ref}/${bank}`;
  const D = drive('bench', { layer, workflow: wf, reference: ref, bank }); D.settle();
  const want = wf === 'prepro' ? 'off' : ref === 'none' ? 'none' : 'known';
  const sb = D.tour('statusbar')[0], mark = D.tour('status-comply');
  const sbt = D.text('statusbar');
  if (want === 'off') T.ok(mark.length === 0 && !/compl|simulated/i.test(sbt), tag + ': (i) status bar shows no compliance mark', sbt);
  else T.ok(mark.length === 1, tag + ': status bar shows a compliance mark', sbt);
  if (want === 'none') { T.ok(/No simulated data given: nothing is checked/.test(H.norm(H.vtext(mark[0]))), tag + ': (ii) status bar says No simulated data given', H.norm(H.vtext(mark[0])));
    T.ok(/--flag/.test(JSON.stringify(mark[0].attrs)) || H.find(mark[0], x => /--flag/.test(x.attrs.style || '')).length > 0 || /flag/.test(mark[0].attrs.class || ''), tag + ': (ii) in the flag colour', mark[0].attrs); }
  if (want === 'known') T.ok(/compl|differs|refused/i.test(H.norm(H.vtext(mark[0]))), tag + ': (iii) mark states the result', H.norm(H.vtext(mark[0] || { children: [] })));
  D.click('rail-comply'); const aside = H.find(D.last.root, x => x.tag === 'aside')[0]; const at = H.norm(H.vtext(aside));
  T.ok(D.last.miss.size === 0, tag + ': holes resolve on compliance page');
  if (want === 'off') { T.ok(/not part of this workflow/i.test(at), tag + ': (i) page says not part of this workflow', at.slice(0, 200));
    T.ok(!/✓|✗|equal|refused/.test(at.replace(/✓ (Infer|Preprocess|Full)/g, '')), tag + ': (i) page makes no check', at.slice(0, 300)); }
  if (want === 'none') { T.ok(/No simulated data given: nothing is checked/.test(at) && !/✓/.test(at.replace(/Prototype[^·]*/, '')), tag + ': (ii) page says nothing is checked, nothing marked compliant', at.slice(0, 400));
    const inputs = H.find(aside, x => (x.tag === 'input' || x.tag === 'button') && !/close|prototype|reference/i.test((x.attrs['aria-label'] || '') + H.vtext(x)));
    T.info(tag + ': (ii) fields offered', H.find(aside, x => x.tag === 'input' || x.tag === 'button').map(x => x.tag + ':' + (x.attrs['aria-label'] || '') + ':' + H.norm(H.vtext(x)).slice(0, 40)));
  }
  if (want === 'known') { T.ok(/refused by the code|compared by the code|equal/i.test(at) && /not recorded/i.test(at), tag + ': (iii) checks with their classes', at.slice(0, 500)); }
  // the prototype control switching reference, labelled
  T.ok(/prototype/i.test(at), tag + ': a labelled prototype control switches the reference', at.slice(-300));
  // checks panel only in state iii
  const D2 = drive('bench', { layer, workflow: wf, reference: ref, bank, preset: 'Everything' }); D2.settle();
  const has = H.find(D2.tour('centre')[0], x => x.tag === 'section' && x.attrs['data-tour'] === 'panel-checks').length;
  T.ok((want === 'known') === (has === 1), tag + ': the checks panel only in state (iii)', has);
}
// state ii -> iii through the page's prototype control
{ const D = drive('bench', { reference: 'none', layer: 'expert' }); D.settle(); D.click('rail-comply'); const aside = H.find(D.last.root, x => x.tag === 'aside')[0];
  T.info('bench (ii) page text, expert', H.norm(H.vtext(aside)));
  const btn = H.find(aside, x => x.tag === 'button' && /bank|simulat|reference/i.test(H.vtext(x)));
  T.info('bench (ii) buttons', btn.map(b => H.norm(H.vtext(b))));
}
{ const D = drive('bench', { layer: 'expert' }); D.settle(); D.click('rail-comply'); T.info('bench (iii) synth page text, expert', D.text('sheet')); }
{ const D = drive('bench', { layer: 'expert', bank: 'illustrative' }); D.settle(); D.click('rail-comply'); T.info('bench (iii) illustrative page text, expert', D.text('sheet')); }
T.done();
