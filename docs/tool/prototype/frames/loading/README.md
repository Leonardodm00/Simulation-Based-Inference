# The opening on one background of waves (`waves.js`, `Opening-Demo.dc.html`)

One canvas of dotted waves behind the whole page, from the first frame of the loading screen to the front page in
use (contract `../shared/CONTRACT.md`, V18; the user's decisions D-249, D-250). Stage 1: the waves sharp, the logo
in front, the wave thinned where the logo stands. Stage 2: the logo's final cloud of 512 points flies into the
wave, each point onto one missing dot, landing on the moving sheet with that dot's size, colour and opacity; the
hole closes with no trace. Stage 3: the page fades in while the background racks from sharp to blurred and veiled,
the same over the whole canvas (no quiet zone, no halo). Earlier rounds (the Loading frames, the band behind the
flow) are in this folder's history (7a35b2f, a70425d).

| File | What it is |
|---|---|
| `waves.js` | The module: one global, `Waves`. Every constant is in `Waves.WAVES` at its top (`ABSORB`, `FOCUS`, `V`). |
| `opening.js` | The opening itself (block 97): one global, `Opening`. The logo's player, the sequence, when it plays, the slow machine. The front page's generator inlines it (`Opening.FRAME`: the frame's own behaviour) and the application loads it built. Its interface is in its header. |
| `gen_loading.py` | `waves_script()`, `opening_script()` and `logo_methods()` for another generator to inline; `--app` writes `sbitool/web/opening.js` (waves.js, the palettes, opening.js) and `sbitool/web/shared/logo.json`; run as a script it writes `Opening-Demo.dc.html` (the logo's data imported from `../../viewer/gen3.py`, its player from `opening.js`). |
| `loading_check.js` | The node check: one canvas, the assignment, the landing, the wave after, opacity continuity, motion off, colours, contrasts, the mount. |
| `render/` | `sc_final.json` (stage 1 A/B, the transition frame by frame, the page in four palettes, at 1360 x 1360, 1440 x 900, 1750 x 1245), `sc_live.json` (live: cost per frame, one canvas throughout). |

## Interface

```js
const h = Waves.mount(canvas, { palette, ground: 'page', version: 'A' | 'B', motion, clock: () => seconds,
  quiet: [Waves.logoQuiet(cx, cy, S, nPoints)] });          // css px of the canvas; S the logo's side
h.absorb(points, { start: 12.2 }).then(plan => ...);         // points [{x, y, r, color, alpha, vx, vy}]: the logo's last form
h.setFocus({ blur: 0, veil: 0 }, 0, -1e9);                    // stage 1 sharp
h.setFocus(Waves.focusFor(lightGround, width), 1000, plan.end - 0.3);   // the rack of focus (or setFocus(blurPx, veil, ms, start))
h.setTime(t) / h.setTime(null); h.setPalette(name); h.setVersion('A' | 'B'); h.setMotion(b); h.resize(); h.pause(b); h.destroy();
h.contrast(rect, t, inkHex); Waves.behind(spec, rect, t, inkHex)   // luminance and WCAG contrast behind a rectangle
```
The sequence clock drives the absorption and the focus; the waves' time is the same clock (or a still instant with
motion off, when the flight becomes a fade in place and the rack a cross-fade of two blurs). `absorb` computes the
assignment at once (Hungarian method, about 0.4 s): call it at mount, not during an animation.

## Regenerate and check

```sh
cd docs/tool/prototype/frames/loading
python3 gen_loading.py                       # -> /home/claude/work/frames_d232/load2/Opening-Demo.dc.html
flock /tmp/heavy.lock node loading_check.js
cd /home/claude/work/proto/render
flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/loading/render/sc_final.json --out <out>/final
```

## The numbers

- The logo's region: radius 0.30 S, thinning calibrated per canvas so that its holes add up to 1.05 x 512 dots;
  dimmed to 55 % at its centre, released as the region closes.
- The absorption: a pool of 1.25 x 512 candidate holes (deepest first), assignment by squared distance less a
  bonus for depth; starts spread over 0.8 s from the cloud's outside in (35 % jitter); flights of 1.3 to 2.1 s
  (longer paths longer), quintic Hermite from the point's own velocity, bowed sideways by 16 % of the path (at most
  36 px) with a sign field smooth over the cloud; the point takes its dot's size, colour and opacity between 5 %
  and 65 % of its flight; the region closes from 25 % of the absorption to its end; total about 3.0 s.
- The front page's focus: light grounds blur 6 px, veil 0.72; dark grounds blur 5 px, veil 0.60 (css px at a 1440 px
  wide canvas). Under a blur of 2.5 px or more the canvas is drawn at half resolution, as squares of the dots' area,
  at 15 frames per second.
- Variants: A the gradient at OKLab L 0.50 (light ground) / 0.80 (dark) with boundary chroma up to 0.14; B chroma
  x 0.72 and lightness + 0.05.
