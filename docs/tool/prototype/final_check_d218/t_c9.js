const { H, drive } = require('./driver.js'); const T = require('./rec.js').recorder('c9');
function rowsWithI(node) { // for each "i" button: the text of its parent row
  return H.find(node, n => n.tag === 'button' && H.norm(H.vtext(n)) === 'i').map(b => H.norm(H.vtext(b.parent)).slice(0, 70)); }
for (const [kind, panels, mode] of [['bench', ['raw', 'raster', 'trace', 'windows'], null], ['analysis', ['raster', 'trace', 'train', 'bursts', 'isi'], 'Electrode'], ['analysis', ['raster', 'trace', 'bursts'], 'Bursts']]) for (const layer of ['standard', 'author']) {
  for (const p of panels) {
    const D = drive(kind, { layer, preset: kind === 'bench' ? 'Everything' : mode, mode: mode || undefined }); D.settle(); D.click('explain-switch');
    if (!D.has('more-' + p)) continue; D.click('more-' + p);
    const sec = D.tour(kind === 'bench' ? 'panel-' + p : 'p-' + p)[0]; const rows = rowsWithI(sec);
    const timeRows = rows.filter(r => /time_range|shown|window \d|zoom|cursor|start|\d+(\.\d+)?\s*–\s*\d+(\.\d+)?\s*s\b/i.test(r) && !/span|Preview/i.test(r));
    T.ok(timeRows.length === 0, `${kind}/${mode || ''}/${layer}/${p}: no "i" on a time coordinate or the time view (C9)`, timeRows);
    T.info(`${kind}/${mode || ''}/${layer}/${p} rows with i`, rows);
    const txt = H.norm(H.vtext(sec)); if (layer === 'author') T.info(`${kind}/${p} popover text`, txt.slice(0, 400));
    if (layer === 'author' && /raster|trace|raw|train/.test(p)) T.ok(/time_range/.test(txt), `${kind}/${mode || ''}/${p}: the time view carries the library's name time_range at author`, txt.slice(0, 300));
  }
}
T.done();
