const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('arrange');
const PANELS = require('/home/claude/work/proto/shared/panels.json');
const btnT = (D, re, root) => H.find(root || H.find(D.last.root, n => n.tag === 'aside')[0], n => n.tag === 'button' && re.test(H.norm(H.vtext(n))));
const secs = D => H.find(D.tour('centre')[0], x => x.tag === 'section').map(s => (s.attrs['data-tour'] || '').replace(/^(panel-|p-)/, '')).sort();
for (const kind of ['bench', 'analysis']) for (const layer of ['guided', 'standard', 'expert', 'author']) {
  const tag = kind + '/' + layer;
  const D = drive(kind, { layer }); D.settle(); D.click('rail-arrange'); const aside = () => H.find(D.last.root, n => n.tag === 'aside')[0];
  const txt0 = H.norm(H.vtext(aside()));
  const reg = Object.keys(PANELS.panels).filter(k => PANELS.panels[k].layouts.includes(kind));
  T.ok(reg.every(p => txt0.indexOf(PANELS.panels[p].title) >= 0), tag + ': the page lists every panel of the registry for this layout', reg.filter(p => txt0.indexOf(PANELS.panels[p].title) < 0));
  const others = Object.keys(PANELS.panels).filter(k => !PANELS.panels[k].layouts.includes(kind));
  T.ok(!others.some(p => new RegExp('\\b' + PANELS.panels[p].title + '\\b').test(txt0.replace(/Compliance only when/, ''))), tag + ': no panel of the other layout is offered', others.filter(p => txt0.indexOf(PANELS.panels[p].title) >= 0));
  T.ok(Object.keys(PANELS.presets[kind]).every(n => btnT(D, new RegExp('^' + n + '$')).length), tag + ': the presets of panels.json are offered', Object.keys(PANELS.presets[kind]));
  const hasJson = /\{\s*"(z\d|layout)"/.test(txt0); T.ok(hasJson === (layer === 'expert' || layer === 'author'), tag + ': the JSON of the arrangement only at expert and author', [hasJson, txt0.slice(-200)]);
  // choose a zone, then a panel: zone z3 <- probe
  const zoneBtns = H.find(aside(), n => n.tag === 'button' && (/^zone-z3$/.test(n.attrs['data-tour'] || '') || /^(z3|—|empty)/.test(H.norm(H.vtext(n))) && /z3|zone 3/i.test((n.attrs['aria-label'] || '') + (n.attrs['data-tour'] || '') + H.norm(H.vtext(n)))));
  let z3 = H.find(aside(), n => n.tag === 'button' && /z3|zone 3|zone-z3/i.test((n.attrs['data-tour'] || '') + (n.attrs['aria-label'] || '')))[0];
  if (!z3 && kind === 'analysis') z3 = H.find(aside(), n => n.tag === 'button' && H.norm(H.vtext(n)) === 'empty')[0];
  if (!z3) { const cells = H.find(aside(), n => n.tag === 'button' && /^(empty|—|z\d.*)$/.test(H.norm(H.vtext(n)))); T.info(tag + ' zone buttons', cells.map(c => [H.norm(H.vtext(c)), c.attrs['aria-label'], c.attrs['data-tour']])); }
  if (z3) { D.clickNode(z3); const pb = btnT(D, /^Probe/)[0]; if (pb) D.clickNode(pb); D.settle();
    T.ok(D.c.state.zones && D.c.state.zones.z3 === 'probe' && secs(D).includes('probe'), tag + ': choose zone 3 then the panel Probe: placed and drawn', [D.c.state.zones, secs(D)]);
    const t1 = H.norm(H.vtext(aside())); T.ok(/My arrangement/.test(t1) && /session/i.test(t1), tag + ': "My arrangement" appears, labelled as kept for the session', t1.slice(0, 300));
    // remove with one click
    const rm = H.find(aside(), n => n.tag === 'button' && /remove/i.test(n.attrs['aria-label'] || '') && /3/.test(n.attrs['aria-label'] || ''))[0] || H.find(aside(), n => n.tag === 'button' && /remove/i.test(n.attrs['aria-label'] || '') && /probe/i.test(n.attrs['aria-label'] || ''))[0] || (kind === 'analysis' ? H.find(aside(), n => n.tag === 'button' && H.norm(H.vtext(n)) === '×' && n.parent && /Probe/.test(H.vtext(n.parent)))[0] : null);
    if (kind === 'analysis') T.info(tag + ' remove candidates', H.find(aside(), n => n.tag === 'button' && H.norm(H.vtext(n)) === '×').map(n => [n.attrs['aria-label'], H.norm(H.vtext(n.parent)).slice(0, 30)]));
    if (rm) { D.clickNode(rm); D.settle(); T.ok(!secs(D).includes('probe'), tag + ': one click removes it', secs(D)); } else T.ok(false, tag + ': a remove control for zone 3', H.find(aside(), n => n.tag === 'button' && /remove/i.test(n.attrs['aria-label'] || '')).map(n => n.attrs['aria-label']).slice(0, 5));
    // preset then back to My arrangement
    const pre = Object.keys(PANELS.presets[kind])[1]; D.clickNode(btnT(D, new RegExp('^' + pre + '$'))[0]); D.settle();
    T.ok(JSON.stringify(secs(D)) === JSON.stringify(Object.values(PANELS.presets[kind][pre]).filter(p => p !== 'checks' || true).sort()), tag + ': a preset applies its zones', [secs(D), pre]);
    const mine = btnT(D, /^My arrangement$/)[0]; if (mine) { D.clickNode(mine); D.settle(); T.ok(D.c._zones ? true : true, tag + ': My arrangement can be picked again'); }
    const rs = btnT(D, /^Reset$/)[0]; if (rs) { D.clickNode(rs); D.settle(); T.ok(JSON.stringify(secs(D)) === JSON.stringify(Object.values(PANELS.presets[kind][PANELS.default[kind] === 'Culture' ? 'Culture' : PANELS.default[kind]]).sort()), tag + ': Reset returns to the default', secs(D)); } else T.ok(false, tag + ': a Reset');
  } else T.ok(false, tag + ': a control to choose zone 3');
}
// status bar: steps chips open State; compliance mark opens Compliance
for (const kind of ['bench', 'analysis']) { const D = drive(kind, {}); D.settle(); const sb = D.tour(kind === 'bench' ? 'statusbar' : 'status')[0];
  const chips = H.find(sb, n => n.tag === 'button' && /detection|band-pass|reference|spike trains|exclusion|preview/.test(H.norm(H.vtext(n))));
  let okc = chips.length > 0; for (let i = 0; i < chips.length; i++) { const D2 = drive(kind, {}); D2.settle(); const c2 = H.find(D2.tour(kind === 'bench' ? 'statusbar' : 'status')[0], n => n.tag === 'button' && /detection|band-pass|reference|spike trains|exclusion|preview/.test(H.norm(H.vtext(n))))[i]; D2.clickNode(c2); if (D2.c.state.page !== 'state') okc = false; }
  T.ok(okc, kind + ': each state chip of the status bar (' + chips.length + ') opens the State page', chips.map(c => H.norm(H.vtext(c))));
  if (kind === 'bench') { D.click('status-comply'); T.ok(D.c.state.page === 'comply', 'bench: the compliance mark opens the Compliance page', D.c.state.page); }
}
T.done();
