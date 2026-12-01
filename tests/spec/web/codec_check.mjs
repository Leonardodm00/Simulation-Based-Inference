// The tester's check of block 51's api.decode against arrays Python's
// server.encode wrote (argv[2]: a JSON file {name: {"enc": ..., "values": [...] | null, "dtype"}}).
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const api = await import(pathToFileURL(process.argv[3]).href);
const cases = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const out = {};
for (const [name, c] of Object.entries(cases)) {
  try {
    const v = api.decode(c.enc);
    out[name] = { ok: true, ctor: v.constructor.name, shape: v.shape,
                  values: Array.from(v, (x) => (Number.isNaN(x) ? 'NaN' : x)) };
  } catch (e) {
    out[name] = { ok: false, error: String(e && (e.error || e.message || e)) };
  }
}
process.stdout.write(JSON.stringify(out));
