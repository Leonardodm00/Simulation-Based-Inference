const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('shell2');
const PANELS = require('/home/claude/work/proto/shared/panels.json');
const LAYERS = ['guided', 'standard', 'expert', 'author'];
const words = s => (String(s).match(/[A-Za-z]{2,}/g) || []).length;
function textNodes(n, out) { out = out || []; for (const ch of n.children || []) { if (ch.text !== undefined) { const t = H.norm(ch.text); if (t) out.push(t); } else if (!(ch.attrs && ch.attrs['aria-hidden'] === 'true')) textNodes(ch, out); } return out; }
const secOf = (D) => H.find(D.tour('centre')[0], x => x.tag === 'section');
const pidOf = s => (s.attrs['data-tour'] || '').replace(/^(panel-|p-)/, '');
function moreBtn(sec) { return H.find(sec.children.filter(x => x.tag)[0], x => x.tag === 'button' && /more|options/i.test((x.attrs['aria-label'] || '') + (x.attrs['data-tour'] || '')))[0]; }
function popover(D) { return H.find(D.last.root, x => /pop|more-pop|wb-pop/.test(x.attrs.class || '') || /^pop-/.test(x.attrs['data-tour'] || '')); }
for (const kind of ['bench', 'analysis']) {
  const presets = Object.keys(PANELS.presets[kind]);
  for (const layer of LAYERS) for (const preset of presets) {
    const tag = kind + '/' + layer + '/' + preset;
    const D = drive(kind, { layer, preset, mode: kind === 'analysis' ? preset : undefined }); D.settle();
    // the panels shown = the preset's panels (bench: checks only in state iii; default reference bank -> known)
    const shown = secOf(D).map(pidOf).sort(), want = Object.values(PANELS.presets[kind][preset]).sort();
    T.ok(JSON.stringify(shown) === JSON.stringify(want), tag + ': the panels drawn are the preset\'s', [shown, want]);
    for (const sec0 of secOf(D)) {
      const pid = pidOf(sec0);
      D.clickNode(moreBtn(sec0)); const pop = popover(D);
      T.ok(pop.length >= 1 && (D.c.state.more === pid), tag + ': more opens the options of ' + pid, [D.c.state.more, pop.length]);
      T.ok(D.last.miss.size === 0, tag + ': holes resolve with more ' + pid, [...D.last.miss].slice(0, 4));
      const tn = textNodes(pop[0] || { children: [] }).filter(t => words(t) > 8 && /\s/.test(t));
      T.ok(tn.length === 0, tag + ': popover ' + pid + ' has no running text with Explanations off', tn.slice(0, 3));
      const ib = H.find(pop[0] || { children: [] }, x => x.tag === 'button' && H.norm(H.vtext(x)) === 'i');
      T.ok(ib.length === 0, tag + ': no i buttons in popover ' + pid + ' with Explanations off', ib.length);
      // the popover sits inside the panel (only that panel's options)
      const inside = pop[0] && H.find(sec0, x => x === pop[0]).length; // stale sec0; re-find
      const sec1 = secOf(D).find(s => pidOf(s) === pid); const inside1 = pop[0] && H.find(sec1, x => x.attrs.class === pop[0].attrs.class).length > 0;
      T.ok(inside1, tag + ': popover of ' + pid + ' is in its panel', pop[0] && pop[0].attrs.class);
      // explanations on, pick each option's "i": explanation in the popover's foot, found
      D.click('explain-switch');
      const pop2 = popover(D)[0];
      if (!pop2) { T.ok(false, tag + ': popover ' + pid + ' stays open when Explanations is switched on', D.c.state.more); D.click('explain-switch'); continue; }
      const ib2 = H.find(pop2, x => x.tag === 'button' && H.norm(H.vtext(x)) === 'i');
      if (ib2.length) { D.clickNode(ib2[0]); const pop3 = popover(D)[0]; const ptxt = pop3 ? H.norm(H.vtext(pop3)) : '';
        const sheet = H.find(D.last.root, x => x.tag === 'aside');
        T.ok(pop3 && words(ptxt) > 25 && !sheet.length, tag + ': an option\'s explanation shows in the popover of ' + pid, [ptxt.slice(-200), sheet.length]); }
      D.click('explain-switch');
      D.esc(); T.ok(!D.c.state.more, tag + ': Escape closes the popover ' + pid);
    }
  }
}
// ---- explanations on at rest: what appears
for (const kind of ['bench', 'analysis']) for (const layer of LAYERS) {
  const D = drive(kind, { layer }); D.settle(); D.click('explain-switch');
  const tag = kind + '/' + layer;
  T.ok(D.last.miss.size === 0, tag + ': explanations on: holes resolve');
  const ib = H.find(D.last.root, x => x.tag === 'button' && H.norm(H.vtext(x)) === 'i');
  T.info(tag + ': i buttons at rest with explanations on', ib.length);
  const tn = textNodes(D.last.root).filter(t => words(t) > 8 && /\s/.test(t));
  T.ok(tn.length === 0, tag + ': explanations on, at rest, still no running text in the centre (a panel has no explanatory text)', tn.slice(0, 2));
}
// ---- the workflow chip opens a list; tours page links (C11)
for (const kind of ['bench', 'analysis']) {
  const D = drive(kind, {}); D.settle(); D.click('workflow');
  const list = H.find(D.last.root, x => /listbox|dialog/.test(x.attrs.role || '') && /Workflow/.test(x.attrs['aria-label'] || ''));
  T.ok(list.length === 1, kind + ': the workflow chip opens a list', list.length);
  T.info(kind + ': workflows', H.find(list[0], x => x.tag === 'button').map(b => H.norm(H.vtext(b))));
  D.click('workflow');
  D.click('tutorials'); const aside = H.find(D.last.root, x => x.tag === 'aside')[0];
  const as = H.find(aside, x => x.tag === 'a').map(a => a.attrs.href);
  T.ok(as.includes('Preprocess.dc.html') && as.includes('Main.dc.html'), kind + ': the tours page links to the explainer and the main view (C11)', as);
  const items = H.find(aside, x => x.tag === 'button').map(b => H.norm(H.vtext(b)));
  T.info(kind + ': tours page buttons', items.slice(0, 12));
}
// ---- analyses in the top bar (analysis)
{ for (const m of ['Electrode', 'Culture', 'Spikes', 'Bursts']) { const D = drive('analysis', {}); D.settle(); const b = H.find(D.tour('analyses')[0], x => x.tag === 'button' && H.norm(H.vtext(x)) === m)[0]; D.clickNode(b); D.settle();
    const shown = secOf(D).map(pidOf).sort(), want = Object.values(PANELS.presets.analysis[m]).sort();
    T.ok(D.c.state.mode === m && JSON.stringify(shown) === JSON.stringify(want), 'analysis: picking ' + m + ' applies its default arrangement', [D.c.state.mode, shown, want]); }
  const D = drive('analysis', { mode: 'Bursts' }); D.settle(); T.ok(JSON.stringify(secOf(D).map(pidOf).sort()) === JSON.stringify(Object.values(PANELS.presets.analysis.Bursts).sort()), 'analysis: prop mode=Bursts');
  T.ok(!D.has('rail-comply') && !/Compliance/.test(D.text()), 'analysis: no compliance page or mark', D.text().match(/compl\w*/gi));
}
T.done();
