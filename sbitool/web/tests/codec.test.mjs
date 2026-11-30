/* codec.test.mjs -- api.js's decode against values that the Python server.encode produced (specs/SPEC.md
 * block 51, test part 1). The cases file (written by sbitool/tests/test_smoke_tool_web.py) holds, per case,
 * the encoded value and what the decoding must give: for an array its typed-array class, its shape and the
 * hex of its bytes; for a refusal the start of the error.
 * Run: node sbitool/web/tests/codec.test.mjs CASES.json   (prints PASS / FAIL lines; exit 1 on a failure)
 * Pure ASCII, LF only. */

import { readFileSync } from 'node:fs';
import { decode } from '../api.js';

const path = process.argv[2] || process.env.SBITOOL_CODEC_CASES;
if (!path) { console.log('SKIP codec: no cases file given (the Python suite writes it)'); process.exit(0); }
const cases = JSON.parse(readFileSync(path, 'utf8'));

function canon(v) { if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']'; if (v && typeof v === 'object') return '{' + Object.keys(v).sort().map(function (k) { return JSON.stringify(k) + ':' + canon(v[k]); }).join(',') + '}'; return JSON.stringify(v); }
function hex(ta) { return Buffer.from(ta.buffer, ta.byteOffset, ta.byteLength).toString('hex'); }

let bad = 0;
function line(okk, name, detail) { if (!okk) bad++; console.log((okk ? 'PASS' : 'FAIL') + ' codec/' + name + (detail ? ': ' + detail : '')); }

cases.forEach(function (c) {
  try {
    if (c.refused) {
      let threw = null;
      try { decode(c.encoded); } catch (e) { threw = e; }
      const okk = threw && threw.status === null && typeof threw.error === 'string' && threw.error.indexOf(c.refused) === 0;
      line(okk, c.name, okk ? 'refused: ' + threw.error : 'expected a refusal starting "' + c.refused + '", got ' + JSON.stringify(threw));
      return;
    }
    const v = decode(c.encoded);
    if (c.array) {
      const a = c.path ? c.path.reduce(function (o, k) { return o[k]; }, v) : v;
      const got = { cls: a.constructor.name, shape: a.shape, hex: hex(a) };
      const okk = got.cls === c.array.cls && JSON.stringify(got.shape) === JSON.stringify(c.array.shape) && got.hex === c.array.hex;
      line(okk, c.name, okk ? got.cls + ' shape ' + JSON.stringify(got.shape) + ', ' + a.length + ' values bit for bit'
        : 'expected ' + c.array.cls + ' ' + JSON.stringify(c.array.shape) + ', got ' + got.cls + ' ' + JSON.stringify(got.shape) + (got.hex === c.array.hex ? '' : ' (bytes differ)'));
    } else {
      const okk = canon(v) === canon(c.expected);   // key order is not part of the value
      line(okk, c.name, okk ? 'equal' : 'expected ' + JSON.stringify(c.expected) + ', got ' + JSON.stringify(v));
    }
  } catch (err) { line(false, c.name, String(err && err.stack || JSON.stringify(err))); }
});
process.exit(bad ? 1 : 0);
