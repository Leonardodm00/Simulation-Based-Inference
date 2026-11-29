// The shell of a working layout (D-218 "The shell", C10, C11), on both frames, every layer.
const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('shell');
const fs = require('fs');
const LAYERS = ['guided', 'standard', 'expert', 'author'];
const CFG = {
  bench: { pages: ['meta', 'state', 'settings', 'comply', 'arrange'], wide: ['meta', 'state'], name: 'Preprocessing workbench', link: 'Analysis.dc.html', top: 'topbar', status: 'statusbar' },
  analysis: { pages: ['meta', 'state', 'settings', 'arrange'], wide: ['meta', 'state'], name: 'Data analysis', link: 'PrepBench.dc.html', top: 'top', status: 'status' } };
const words = s => (String(s).match(/[A-Za-z]{2,}/g) || []).length;
function textNodes(n, out, inTour) { out = out || []; for (const ch of n.children || []) { if (ch.text !== undefined) { const t = H.norm(ch.text); if (t) out.push(t); } else if (!(ch.attrs && ch.attrs['aria-hidden'] === 'true')) textNodes(ch, out); } return out; }
for (const kind of ['bench', 'analysis']) {
  const K = CFG[kind];
  for (const layer of LAYERS) {
    const D = drive(kind, { layer }); D.settle();
    const tag = kind + '/' + layer;
    T.ok(D.last.miss.size === 0, tag + ': every hole resolves at rest', [...D.last.miss]);
    // at rest: top bar, rail, centre with panels, status bar; no sheet, no popover
    const top = D.tour(K.top)[0];
    T.ok(!!top, tag + ': a top bar');
    const kids = top.children.filter(x => x.tag && !(x.attrs.class || '').match(/grow/));
    const roles = kids.map(x => x.attrs['data-tour'] || x.tag + '.' + (x.attrs.class || ''));
    const want = kind === 'bench' ? ['layout-name', 'workflow', 'link-analysis', 'layers', 'explain-switch', 'pause', 'palettes'] : ['analyses', 'workflow', 'link', 'layers', 'explain-switch', 'pause', 'palettes'];
    const extra = roles.filter(r => !want.includes(r) && !/^span\.brand$|^button\.wb-i$/.test(r));
    T.ok(extra.length === 0 && want.every(w => roles.includes(w)), tag + ': top bar holds name, workflow, link, layer chips, Explanations, Pause motion, palettes and nothing else', roles);
    const topTxt = H.norm(H.vtext(top));
    T.ok(topTxt.indexOf(K.name) >= 0, tag + ': layout name in top bar', topTxt);
    T.ok(!/Tutorial/i.test(topTxt), tag + ': no Tutorials chip in the top bar (C10)', topTxt);
    const links = H.find(top, x => x.tag === 'a');
    T.ok(links.length === 1 && links[0].attrs.href === K.link, tag + ': the top bar links only to the connected layout (C11)', links.map(l => l.attrs.href));
    T.ok(links[0] && /not carried over/.test(links[0].attrs.title || ''), tag + ': link hover says the selection is not carried over', links[0] && links[0].attrs.title);
    // layer chips exactly four
    const lchips = H.find(D.tour('layers')[0], x => x.tag === 'button').map(b => H.norm(H.vtext(b)));
    T.ok(JSON.stringify(lchips) === JSON.stringify(['Guided', 'Standard', 'Expert', 'Author']), tag + ': four layer chips', lchips);
    // explanations off by default
    const ex = D.tour('explain-switch')[0];
    T.ok(ex.attrs['aria-checked'] === 'false' || /off/.test(H.vtext(ex)), tag + ': Explanations off by default', ex.attrs);
    // at rest: no sheet, no popover
    const all = [...H.tours(D.last.root)];
    T.ok(!all.some(t => /^(sheet|page-|pop-|popover)/.test(t)) && !H.find(D.last.root, x => /sheet|pop/.test(x.attrs.class || '') && x.tag !== 'button').length, tag + ': at rest no sheet and no popover', all.filter(t => /sheet|page|pop/.test(t)));
    // at rest no running text anywhere (explanations off): text nodes with > 8 words
    const tn = textNodes(D.last.root).filter(t => words(t) > 8);
    T.ok(tn.length === 0, tag + ': at rest no running text (no text node above 8 words)', tn.slice(0, 3));
    // the centre: only panels
    const centre = D.tour('centre')[0];
    const nonPanel = H.find(centre, x => x.parent === centre || (x.parent && x.parent.attrs && /zones/.test(x.parent.attrs.class || '') && x.parent.parent === centre)).filter(x => x.tag !== 'section' && !/zones/.test(x.attrs.class || ''));
    T.ok(nonPanel.length === 0, tag + ': the centre holds panels only', nonPanel.map(x => x.tag + '.' + x.attrs.class + ' ' + H.norm(H.vtext(x)).slice(0, 60)));
    // rail
    const rail = D.tour('rail')[0], rb = H.find(rail, x => x.tag === 'button');
    const rtours = rb.map(b => b.attrs['data-tour']);
    T.ok(JSON.stringify(rtours) === JSON.stringify(K.pages.map(p => 'rail-' + p).concat(['tutorials'])), tag + ': rail = one button per page, Tutorials last', rtours);
    T.ok(rb.every(b => (b.attrs['aria-label'] || '').length && (b.attrs.title || '').length), tag + ': each rail button has an aria-label and a hover label', rb.map(b => [b.attrs['aria-label'], b.attrs.title]));
    const gi = rail.children.filter(x => x.tag).findIndex(x => /grow/.test(x.attrs.class || ''));
    T.ok(gi === rail.children.filter(x => x.tag).length - 2, tag + ': Tutorials apart at the foot of the rail (a spacer before it)', gi);
    // status bar: one row
    const sb = D.tour(K.status)[0]; const sbt = H.norm(H.vtext(sb));
    T.ok(!!sb && /\d+(\.\d+)? s/.test(sbt) && /span/.test(sbt), tag + ': status bar has recording, duration, span', sbt);
    // each page: open, width, one at a time, second click / Escape / close closes
    for (const p of K.pages.concat(['tours'])) {
      const rt = p === 'tours' ? 'tutorials' : 'rail-' + p;
      D.click(rt); const sheet = H.find(D.last.root, x => x.tag === 'aside');
      const st = D.c.state.page;
      T.ok(st === p && sheet.length === 1, tag + ': rail ' + p + ' opens one sheet', [st, sheet.length]);
      const bodyN = H.find(D.last.root, x => /grid-template-columns/.test(x.attrs.style || '') && x.attrs.class === 'body')[0];
      const w = kind === 'bench' ? (sheet[0] && /width:\s*(\d+)px/.exec(sheet[0].attrs.style || '')) : bodyN && /(\d+)px\s+1fr|px (\d+)px/.exec(bodyN.attrs.style) && [0, (/(?:^|\s)(360|460)px/.exec(bodyN.attrs.style) || [])[1]];
      if (kind === 'analysis' && p === 'meta' && layer === 'guided') T.info('analysis body grid with meta open', bodyN && bodyN.attrs.style);
      const ww = K.wide.includes(p) ? 460 : 360;
      T.ok(w && +w[1] === ww, tag + ': sheet ' + p + ' width ' + ww, sheet[0] && sheet[0].attrs.style);
      T.ok(D.last.miss.size === 0, tag + ': holes resolve on page ' + p, [...D.last.miss].slice(0, 5));
      const tnp = textNodes(sheet[0] || { children: [] }).filter(t => words(t) > 8 && !/^[\[{]/.test(t) && /\s/.test(t));
      if (p === 'tours') { if (tnp.length) T.info(tag + ': tours page carries running text with Explanations off', tnp.slice(0, 2)); } else T.ok(tnp.length === 0, tag + ': page ' + p + ' with Explanations off has no running text', tnp.slice(0, 4));
      // close by second click
      D.click(rt); T.ok(!D.c.state.page && !H.find(D.last.root, x => x.tag === 'aside').length, tag + ': second click closes ' + p, D.c.state.page);
      D.click(rt); D.esc(); T.ok(!D.c.state.page, tag + ': Escape closes ' + p, D.c.state.page);
      D.click(rt); const cl = H.find(H.find(D.last.root, x => x.tag === 'aside')[0], x => x.tag === 'button' && /close/i.test(x.attrs['aria-label'] || ''))[0];
      if (cl) { D.clickNode(cl); T.ok(!D.c.state.page, tag + ': close button closes ' + p, D.c.state.page); } else T.ok(false, tag + ': page ' + p + ' has a close button', 'none');
    }
    // one at a time
    D.click('rail-meta'); D.click('rail-settings'); T.ok(D.c.state.page === 'settings' && H.find(D.last.root, x => x.tag === 'aside').length === 1, tag + ': one page at a time');
    D.click('rail-settings');
    // prop page
    const D2 = drive(kind, { layer, page: 'settings' }); T.ok(H.find(D2.last.root, x => x.tag === 'aside').length === 1, tag + ': prop page=settings opens the sheet');
    const D3 = drive(kind, { layer, page: 'none' }); T.ok(H.find(D3.last.root, x => x.tag === 'aside').length === 0, tag + ': prop page=none closed');
    // panels: header one row: title, provenance, more, expand
    const secs = H.find(D.tour('centre')[0], x => x.tag === 'section');
    for (const s of secs) {
      const hdr = s.children.filter(x => x.tag)[0]; const pid = (s.attrs['data-tour'] || '').replace(/^(panel-|p-)/, '');
      const btns = H.find(hdr, x => x.tag === 'button' || x.tag === 'a');
      const hasMore = btns.some(b => /more|options/i.test((b.attrs['aria-label'] || '') + (b.attrs['data-tour'] || '')));
      const hasExp = btns.some(b => /expand/i.test((b.attrs['aria-label'] || '') + (b.attrs['data-tour'] || '')));
      const ht = H.norm(H.vtext(hdr));
      T.ok(hasMore && hasExp, tag + ': panel ' + pid + ' header has more and expand', btns.map(b => b.attrs['aria-label']));
      T.ok(/saved|computed|computing|—/.test(ht + JSON.stringify(H.find(hdr, x => x.attrs.title).map(x => x.attrs.title))) || pid === 'probe' || pid === 'checks', tag + ': panel ' + pid + ' header has a provenance mark', ht);
    }
  }
}
T.done();
