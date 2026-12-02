# The dotted waves (`waves.js`) and their demo (`Waves-Demo.dc.html`)

Sheets of small round dots on a parametric surface, folding over one another, coloured by a gradient through the
palette's three ramps, moving slowly. They stand behind the front page's flow of steps (contract
`../shared/CONTRACT.md`, section "The waves move to the front page": V17 amended and V16.7; the user's decisions
D-242 and D-247). The loading screen itself has a clean ground. The Loading-A/B/C frames of the first round are
in this folder's history (commit 7a35b2f).

| File | What it is |
|---|---|
| `waves.js` | The module: one global, `Waves`. Every number is in `Waves.WAVES` at its top. |
| `gen_loading.py` | `waves_script()` returns the script with `Waves.palettes` attached, for another generator to inline. Run as a script, it writes the demo frame. |
| `loading_check.js` | The node check: the module, its mount, its colours, the quiet zones, the fade, the wrap, the contrast helper. |
| `render/` | `sc_demo.json` (four palettes, three times, motion off, three sizes), `sc_demo_live.json` (live clock, cost per frame). |

## Use

```js
// generator: js = gen_loading.waves_script()   (inline it before the component's code)
const h = Waves.mount(canvas, { palette: 'forest', ground: 'page', version: 'C', motion: true, fade: 80,
  quiet: [{ x, y, r }, ...] });               // css px of the canvas; r = 1.3 radii round a circle, half a name's width
h.setPalette('rose'); h.setMotion(false); h.setQuiet([...]); h.resize(); h.pause(true); h.destroy();
const c = Waves.behind({ palette, ground: 'page', version: 'C', w, h, quiet, fade }, { x, y, w, h }, t, inkHex);
// -> { mean, min, max, ground, worstRatio, groundRatio }   (relative luminance; contrast ratios of inkHex)
```
`ground: 'page'` draws on the palette's own ground (the canvas is transparent; light grounds take the ramps' colours
at OKLab L 0.50, dark ones at 0.80). Version C, the deliverable, blurs its own canvas by 1.3 px x width / 1440. The
clock is the wall clock (the same picture in every mount of one size); `prefers-reduced-motion` and Motion off give one
still frame; the loop stops while the page is hidden; `pause(true)` stops redraws while a window covers the flow.

## Regenerate and check

```sh
cd docs/tool/prototype/frames/loading
python3 gen_loading.py                        # -> /home/claude/work/frames_d232/load/Waves-Demo.dc.html
flock /tmp/heavy.lock node loading_check.js
cd /home/claude/work/proto/render
flock /tmp/heavy.lock node render.js <repo>/docs/tool/prototype/frames/loading/render/sc_demo.json --out <out>/demo
```

## The surface and the motion

Rows of dots (lines of constant v) on a sheet LX x LZ = 2.8 x 2.2 normalised units (one unit = SCALE of the canvas's
half-diagonal): 320 x 140 = 44 800 dots on a screen-like canvas; on a wide, short canvas (w >= 2.5 h, the band)
224 x 100 = 22 400 dots framed closer (SCALE 0.75), the same spacing on the screen. Height: five travelling waves,
`Y = sum_k A_k (1 + e_k sin(2 pi m_k t / TW + q_k)) sin(kx_k X + kz_k Z - 2 pi n_k t / TW + p_k)`, seen from an elevation
of 0.40 rad (focal distance 3.6), rolled 0.55 rad (less on a wide canvas), swayed 6 x 4 px over 90 s.

| wave | kx, kz | A | period | breathing | role |
|---|---|---|---|---|---|
| 1 | 1.4, 5.5 | 0.110 | 420 s | +-15 % over 630 s | fold |
| 2 | -2.2, 3.2 | 0.080 | 280 s | +-20 % over 504 s | fold |
| 3 | 4.0, -2.0 | 0.020 | 30 s | +-25 % over 56 s | ripple |
| 4 | 44, 6 | 0.006 | 40 s | +-25 % over 63 s | the rows' wiggle |
| 5 | -34, 10 | 0.005 | 24 s | +-25 % over 72 s | its crossing wiggle |

TW = 2520 s; every motion has an integer number of cycles in it (continuous wrap). Near dots 1.9 px in radius at
1440 x 900 (scaled with the canvas's diagonal), fully opaque; the farthest keep 55 % of their opacity and 60 % of
their size (on top of the perspective). Quiet zone {x, y, r}: dimmed to 6 % and thinned to 20 % within r, untouched
beyond 1.6 r. Fade: opacity to 0 over the last `fade` px of every side.

## Colours

The gradient runs along the sheet (0.55 of its length, 0.45 across) through the hues of the palette's three ramps
(those of accent, accent2, accent3), in the order of `RAMP_ORDER`, interpolated in OKLCH at a fixed lightness, with
the chroma at the sRGB boundary for that lightness and hue, at most 0.14 (the ramps' own steps stop near 0.11).
Version B: chroma x 0.72, lightness + 0.05; C: A's colours, blurred.
