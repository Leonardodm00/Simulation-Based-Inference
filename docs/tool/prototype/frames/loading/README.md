# The loading screen's background (`Loading-A/B/C.dc.html`)

The screen that shows the logo alone while the tool loads, on a background of dotted waves: sheets of small round
dots on a parametric surface, folding over one another, coloured by a gradient through the palette's three ramps,
moving slowly (contract `../shared/CONTRACT.md`, section "The front page and the loading screen", rule V17; the
user's decision D-242). The user's picture was the reference for the look only; nothing of it is in the sources.

| File | What it is |
|---|---|
| `waves.js` | The surface, its motion, the colours, the batched drawing. Every number is in `WAVES` at its top, the three versions' in `WAVES.V`. |
| `loading_logic.js` | The component: one animation loop for the background and the logo, the clock, the aid under the screen. |
| `gen_loading.py` | Writes the three frames. The logo's data and player are imported from `../../viewer/gen3.py` (`LOGO`, `LOGO_METHODS`), unchanged. |
| `loading_check.js` | The node check (V17.6), on the frames' own scripts in a stand-in for the browser. |
| `render/` | The render scenarios: `sc_forest_<V>.json` (three sizes, three times, logo shown and hidden), `sc_palettes_<V>.json` (the other palettes and the light ground at 1440 x 900), `sc_live_<V>.json` (live clock, cost per frame, keyboard), `sc_reduced.json`. |

## Regenerate and check

```sh
cd docs/tool/prototype/frames/loading
MAIN_LOGO_CACHE=/home/claude/work/frames_d232/main/logo_cache.json python3 gen_loading.py   # -> /home/claude/work/frames_d232/load/
flock /tmp/heavy.lock node loading_check.js
cd /home/claude/work/proto/render                     # the render tool
for f in <repo>/docs/tool/prototype/frames/loading/render/sc_*.json; do
  flock /tmp/heavy.lock node render.js $f --out /home/claude/work/frames_d232/load/shots/$(basename $f .json); done
```
Without `MAIN_LOGO_CACHE` the logo's data is recomputed (minutes). The frames take the props `palette`, `ground`
(dark, light), `logo`, `motion`, `clean` (no aid: the screenshots named "clean"), and `at` (seconds: freezes the clock).

## The three versions (`WAVES.V`)

| | colour | focus |
|---|---|---|
| A | the gradient at OKLab lightness 0.72 on the dark ground (the ramps' steps nearest it) | sharp |
| B | A with chroma x 0.72 and lightness + 0.05 (OKLCH) | sharp |
| C | A | the background canvas under a css blur of 1.3 px at a 900 px short side, scaled with the screen |

They are the same picture at the same moment: the clock is the wall clock (seconds since 1970 modulo the period), so
the three frames, open side by side, show the same waves; the dots' positions, sizes and opacities are computed by
the same function in all three (the check compares them).

## The surface and the motion (`WAVES`)

A grid of 170 x 36 = 6120 dots on a sheet 2.1 x 1.0 (normalised units; one unit is the screen's half-diagonal),
X along the sheet, Z across. Its height is a sum of five travelling waves
`Y = sum_k A_k (1 + e_k sin(2 pi m_k t / TW + q_k)) sin(kx_k X + kz_k Z - 2 pi n_k t / TW + p_k)`, the sheet is bent
in Z by `0.12 sin(2.2 X + 2 pi 8 t / TW + 0.7)`, seen from an elevation of 0.45 rad with a focal distance of 4
units, rolled by 0.50 rad (upper left to lower right) and swayed by 6 x 4 px over 90 s. The two large waves'
slopes exceed tan(elevation), so the sheet turns edge-on and folds over: the dense bright bands are where it turns,
the sparse areas where it faces the viewer. Dot radius 1.35 px x perspective (at a 900 px short side), opacity 1,
dimmed by 15 % at the far side, faded over the sheet's outer 12 % on every side.

| wave | kx, kz | A | period | breathing |
|---|---|---|---|---|
| 1 | 1.6, 5.0 | 0.120 | 420 s | +-15 % over 630 s |
| 2 | -2.4, 3.0 | 0.060 | 280 s | +-20 % over 504 s |
| 3 | 4.0, -2.0 | 0.018 | 30 s | +-25 % over 56 s |
| 4 | 1.2, 7.0 | 0.012 | 40 s | +-25 % over 63 s |
| 5 | -5.0, 1.5 | 0.012 | 24 s | +-25 % over 72 s |

The period of the whole is TW = 2520 s: every motion has an integer number of cycles in it, so the clock's wrap is
continuous. The quiet centre: around the logo (centre 33 px above the screen's centre, side S = min(520 px, 72
vmin)) the dots are dimmed to 22 % and thinned to 25 % within 0.38 S, untouched beyond 0.72 S, a smooth step
between; a dot is thinned by fading as the kept share passes its key, never by vanishing.

## Colours

The gradient runs through one step of each sequential ramp (`seq1` to `seq3` of `palettes.json`, whose hues are the
accent's, accent2's and accent3's): the step whose OKLab lightness is nearest 0.72 on the dark ground and 0.50 on the
light one, in the order of `RAMP_ORDER` (the shortest path round the hue circle, the warm end first), interpolated in
OKLCH (L and C linear, the hue along the shorter arc), clipped to sRGB by reducing chroma as `make_palettes.py` does.
Straight lines in OKLab between the same anchors would pass close to grey (forest's chroma would fall to 0.037,
teal's to 0.041), which is why the hue is interpolated. The dark ground is a dark palette's own black, or a light
palette's darkest `seq1` step taken to L 0.13; the light ground is a light palette's own ground or, for rose and
olive (whose ground is black), their ink. The logo's ink and accent are set for each ground (`screenColours`).

## Cost

One 2-D canvas, device-pixel-ratio aware, redrawn at most 30 times per second; the dots are drawn in about 430
batched fills (40 colours x 16 opacity levels); the loop stops while the page is hidden. Motion off (the aid) or
`prefers-reduced-motion`: one still frame at t = 1234 s and the logo's still picture.
