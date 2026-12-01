// The tester's check of block 72's raster and ticks on a recording context (argv[2]: draw.js, argv[3]: palettes.json).
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const g = { console };
vm.createContext(g);
vm.runInContext(readFileSync(process.argv[2], 'utf8'), g);
const D = g.SbiDraw;
const pal = JSON.parse(readFileSync(process.argv[3], 'utf8')).palettes.forest;
const calls = [];
const ctx = new Proxy({}, {
  get(t, k) {
    if (k in t) return t[k];
    if (k === 'measureText') return (s) => ({ width: String(s).length * 6 });
    return (...a) => { calls.push([k, ...a]); };
  },
  set(t, k, v) { t[k] = v; return true; },
});
const rect = { x: 0, y: 0, w: 600, h: 300 };
const spikes = { '0': [0.5, 1.0, 1.99, 2.0, 3.0], '1': [0.1, 1.5], '2': [] };
const out = D.raster(ctx, rect, { spikes }, { colors: pal, view: [0.5, 2.0] });
const X = D.time(rect, 0.5, 2.0);
const r = out.dotSide;
const dots = calls.filter((c) => c[0] === 'fillRect' && Math.abs(c[3] - r) < 1e-12 && Math.abs(c[4] - r) < 1e-12);
process.stdout.write(JSON.stringify({
  dots: out.dots, n_dot_rects: dots.length,
  dot_x: dots.map((c) => c[1] + r / 2), expected_x: [0.5, 1.0, 1.99, 1.5].map((t) => X(t)),
  rows: out.rows.map((q) => [q.e, q.y]),
  ticks: [D.ticks(0, 1, 5), D.ticks(0, 7, 6), D.ticks(0.13, 0.91, 4)],
}));
