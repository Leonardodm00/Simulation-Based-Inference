# The kit (`frames/shared/kit/`): one implementation for every layout (contract GD0 to GD11)

Processing, Network diagnostics, Posteriors and Embeddings are rebuilt on this kit. A layout is a
JavaScript object; the kit renders everything else: the shell, the panels and their heads, the status icons and their
popovers, the information and parameters panels, the Run card and Run panel, the problems, the Configuration page, the
splitters, the presets and arrangements, the settings menu, the time navigator, the n-dimensional view, the colours,
the tours. A difference between two layouts in anything the kit owns is a defect (GD0). A layout that needs something
the kit lacks stops and reports; it does not fork the kit and adds no CSS, no markup and no shell code.

## Files

| File | What it is |
|---|---|
| `kit_core.js` | The component (`class Component extends DCLogic`): state, shell, panels, runs, staleness, problems, configuration, splitters, arrangements, popovers, navigator and view gestures, tours, `renderVals()`. |
| `kit_markup.html` | The one markup (macros `@ICON_*@`, `@SEG(list,var)@`, `@PROWS(list)@` expanded by `kit_build.py`). |
| `kit.css` | The one stylesheet (class prefix `kt-`); the palettes' variables are written by `kit_build.py` from `shared/palettes.json`. |
| `kit_draw.js` | `kitDraw()`: axes and ticks (V8.1), histogram, curve with band, ECDF, matrix with its colour bar, interval rows, small multiples, kernel density. Colour only. |
| `kit_view.js` | `kitView(D)`: the n-dimensional view (GD10) in 1D, 2D, 3D on a 2-D canvas. |
| `kit_nav.js` | `kitNav(D)`: the time navigator's drawing and hit test (V5.4); its gestures are in `kit_core.js`. |
| `kit_parts.js` | The parts usable OUTSIDE a kit layout (2026-12-02 (7)) and the tables the shell shares with them (`KIT_STATES`, `KIT_LAYOUTS`, `KIT_PAGE_KINDS`, read from `shared/names.json` where it holds them). |
| `kit_probe.js` | The probe picker (step 2c): `kitProbe(probe)` and `kitProbeMerge(layout)`; a layout declares `probe`. |
| `kit_colors.js` -> `kit_colors.json` | The colour sets (GD9): per palette, 2 to 12 categorical colours, measured; the sequential and diverging ramps. |
| `kit_build.py` | `build(title, layout_js, data, out, tours, props)`: writes one self-contained `.dc.html`. |
| `kit_check.js` | `load(frame)`, `all(F)`, `report(F)`: the node harness and the assertions of GD1 to GD11, V1, V5.4, V8.1 that every layout's check runs on itself. |
| `demo/` | The demo frame `KitDemo.dc.html` (the worked example): `demo_data.py`, `demo_layout.js`, `demo_host.js` (13), `demo_needs.js` (14) (15), `demo_views.js` (16), `audit_rules.js` (15), `gen_demo.py`, `demo_check.js`, `demo.tours.json`, `render/make_scenarios.py`. |

Reads, never writes: `shared/palettes.json`, `shared/arrangements.json`, `shared/logo_spinner.js`, `shared/tour_rt.js`,
`processing/region_colors.json` (the nine colours of V5.1, the base of the sets of 4 to 12).

## Build, check, render (the demo; a layout does the same with its own files)

```sh
cd docs/tool/prototype/frames/shared/kit
node kit_colors.js                                  # only when palettes.json or region_colors.json change
cd demo
flock /tmp/heavy.lock python3 demo_data.py          # /home/claude/work/frames_d232/kit/data/demo_data.json
python3 gen_demo.py                                 # /home/claude/work/frames_d232/kit/KitDemo.dc.html
flock /tmp/heavy.lock node demo_check.js            # ends with ALL PASS n of n checks
python3 render/make_scenarios.py
cd /home/claude/work/proto/render
flock /tmp/heavy.lock node render.js <kit>/demo/render/sc_walk.json --out <out>/walk
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <kit>/demo/render/sc_$L.json --out <out>/$L; done
```

A layout's generator: `sys.path.insert(0, '<frames>/shared/kit'); import kit_build; kit_build.build('Posteriors',
['post_layout.js', 'post_core.js'], data, out_path, tours=tours, props={...})`. Every file in `layout_js` is inlined
in order before `kit_core.js`; a trailing `if (typeof module ...` line is dropped, so the same files load in node.
Props the kit always declares: `palette`, `layer`, `page` (none, arrange, config, tours), `font`, `explanations`,
`route` (local, hpc); a layout adds its own (`preset`, `example`) through `props`.

## The interface: a layout is `kitLayout(kit)`

A layout's JS defines ONE function, `function kitLayout(kit) { return {...}; }`, called once. `kit.data` is the data
the generator passed (`KIT_DATA`); `kit.draw()` the drawing helpers; `kit.select(ids, how)`, `kit.hover(id)`,
`kit.setTime(a, b)`, `kit.setParam(id, v)`, `kit.state()` the kit's API (below). Fields, all required unless marked
optional:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | file-safe id (`posteriors`): the job's file, the saved arrangement |
| `name` | string | the layout's name in the top bar |
| `section` | string | the configuration file's section (GD7: `processing`, `diagnostics`, `inference`, `embeddings`) |
| `configPath` | string | the configuration file's path shown on the Configuration page |
| `topbar` | `{items: [{text, title, tour}], links: [{label, href, title}]}` | the recording and / or the model the layout works on (mono text); the links to the layouts it leads to. "Viewer" (to `Main.dc.html`) is the kit's. |
| `model` | `null` (none: (14), K-h), or `{name, placeholder: bool, parameters: [{id, name, symbol, unit, range: [lo, hi]}]}` | GD11 / D-241: the names are DATA OF THE LOADED MODEL. The kit reads them only from here (`S.pname(i)`, `S.model`); a layout never holds a names constant of its own. `placeholder: true` puts "Placeholder names" once on the Configuration page; an empty `parameters` list puts "shown by index" there and `S.pname(i)` gives `parameter i+1`. |
| `params` | `[{id, name, unit, kind, range, options, default, step, key}]` | every parameter of a computation (GD4). `kind`: `int`, `float` (with `range`, `step`), `choice` (with `options: [{v, label}]`), `bool`. `key`: the configuration key, dotted, starting with `section` (`inference.draws.n`). One table for the layout; a panel and a step name the ids they use. |
| `steps` | `[{id, name, needs: [ids], params: [ids], route: 'both'|'hpc', needsWhat, ms, compute(P, data, results, example)}]` | the run's checklist (GD6), in the chain's order. `compute` returns the step's results (any value); it runs only at Run or Load results, with the parameters' values at that moment, which the kit keeps (`S.ran[step].params`). `route: 'hpc'` steps are disabled on this computer with `needsWhat` as the reason. `ms` the simulated duration on this computer. |
| `panels` | `[panel]` (below) | the panels' content |
| `presets` | `[{id, title, min, arrangement, slots: {s1: panelId, ...}, sizes, dims}]` | named arrangements (`arrangement` is a key of `shared/arrangements.json`; a `wide` panel only in a wide slot); `min` the first layer (0 to 3) that offers it; optional `sizes` (`{root: [fractions], g0: [...]}`) and `dims` (`{panelId: 1|2|3}`). The first is the default. |
| `time` (optional) | `{T, unit, def: [a, b], minLen, play: bool, activity(S) -> [values over 0..T], marks(S) -> [{id, t0, t1, kind, name}], kinds: {kind: {color(C)}}}` | the time navigator's data (V5.4). A mark whose `id` is also a view point's `id` is the same item: selecting either selects both. |
| `views` (optional) | `{stages: [...]}` | two views of the layout, Settings and Results: section (16) |
| `problems` (optional) | `(S) -> [{id, severity: 'refuse'|'advice', name, line, what, cause: paramId, step: stepId, why, fixes: [{label, patch: {paramId: value}} or {label, text: true}]}]` | GD5 / V7.4: what prevents a run (`refuse`) or deserves a warning (`advice`). A refusal disables Run and Load results; one with `step`, only where that step is to run ((28), 35). A fix with `patch` is a button; never applied silently. |
| `job` (optional) | `(stepIds, S) -> {text, file}` | the HPC job's text and file (V8.2). Default: a PBS job calling `python3 -m sbitool <id> --config <configPath> --steps ...` with the section as comments. |
| `example` (optional) | `{name, default, options: [{id, label}]}` | the example switch in the View card (Diagnostics, Posteriors, Embeddings); `S.example`. A step that ran on another example is stale. |
| `cards` (optional) | `[{id, title, rows(S) -> [{name, options: [{v, label, dis, title}], value, set(v)} or {name, text}]}]` | the layout's own cards, between Run and View: view choices only (a computation's choice is a parameter). `panel` (optional): the panel a card belongs to (19) |
| `railPages` (optional) | `[{id, title, icon (SVG path, 20 x 20), rows(S) -> [{head: true, k} or {k, v}]}]` | the layout's own pages, after Arrangement, Configuration, Tutorials. |
| `tourDo`, `tourOk` (optional) | `{key: (kit, component) => void}`, `{key: (S) => bool}` | the tours' actions and predicates (the format of `shared/tour_rt.js`; the tours JSON goes to `build(tours=...)`). |

### A panel

| Field | Type | Meaning |
|---|---|---|
| `id`, `title` | string | `title` is the head's only words (GD2) |
| `shape` | `'wide'|'free'|'square'` | `wide` panels take wide slots only |
| `min` (optional) | 0 to 3 | the first layer that shows it |
| `step` (optional) | step id | the step whose results it draws; without one it is drawn from the data at once |
| `params` (optional) | `[paramId]` | its parameters (the sliders button; disabled with the reason when empty) |
| `draw(ctx, rect, S, D)` | function | draws on its canvas (CSS pixels; the kit set the device pixel ratio and cleared it); returns hit regions `[{x0, y0, x1, y1, id, text}]` for hover and focus text. Called only when the step has results. Use `D` (`kit_draw.js`) for every axis. |
| `view(S)` (instead of `draw`) | function -> view spec | the n-dimensional view (GD10, below) |
| `dims` (optional) | `[1, 2, 3]` | the dimensions offered (default all three); `dim` the default (2), `axes` the default components (`[0, 1, 2]`) |
| `nav` (optional) | `'full'|'compact'|'alone'` | the time navigator under the picture; `'alone'`: only while no other panel shown has one (19) |
| `legend(S)` (optional) | -> `[{name, color, form: 'dot'|'line'|'band', id}]` | the legend of its series, under the picture (GD2; colour only, GD9). An `id` links hover to the view. |
| `count(S)` (optional) | -> string or null | the selection's count beside the title |
| `status(S)` (optional) | -> `{kind: 'flag'|'ok'|'needs', reason}` | its own status; the kit adds computing, not run, stale, needs (HPC only) and the availability line |
| `info` | `{result(S), what: {plain, formal}, read: [strings], sources: [{tag, text}], estimator, code, keys}` | GD3. `result` is computed from the results (shown only after a run); `what.plain` for every layer, `what.formal` from Standard (notation with `_{sub}` and `^{sup}`), `estimator`, `code`, `keys` from Expert; `tag`: `kb` (knowledge base, full text), `abstract`, `docs` (the pipeline's documents), `own` (own reasoning). |
| `more` (optional) | `[{id, name, options: [{v, label}], default, min}]` | view options (not configuration): `S.view[id]`; for a view panel the kit adds the axes' components |
| `selects`, `click(id, kit, event)`, `timeLink` (optional) | | `selects: true` makes hit `id`s the kit's selection; `click` a panel's own reaction to a click; `timeLink: false` stops a view fading the points outside the navigator's range |

### What a drawing receives: `S`

`S.params` (current values), `S.results` (per step), `S.ran` (per step: `{params, at, route, ex}`, the values the
results were computed with: draw labels from these, never from `S.params`), `S.data`, `S.view` (this panel's `more`
values), `S.C` (colours: `ink, muted, line, hair, hair2, surface, ground, accent, accent2, accent3, flag, ok, sel`;
`cat(n)` the categorical set for n things; `seq(t)`, `div(t)` the ramps, t in 0..1), `S.font`, `S.layer` (0 to 3),
`S.example`, `S.sel` (`{id: true}`), `S.hov`, `S.time` (`{a, b, T}`), `S.play` (playback time), `S.model`,
`S.pname(i)`, `S.dpr`, `S.motion`, `S.route`.

### The view spec (`kit_view.js`)

`{key, comps: ['PC1', ...], held: [fractions] | null, pts: [{c: [scores], g, id, name, t0, t1}], groups: [{name, color}],
density: {c: [[scores]], name} | null, field: {comps: [i, j], x0, x1, y0, y1, nx, ny, v: [ny * nx], ramp: 'seq'|'div', lo, hi, name, unit} | null,
paths: [{c: [[scores]], t: [times], name, color: 'time' | colour}], tail: seconds}`. `key` must change when the data
change (the kit caches ranges and densities under it). The kit fills `sel`, `hov`, `play`, `win`. Axes carry the
component's name and the variance it holds (`PC1 . 57 %`). In 3D the field and the simulated density lie on the floor
(the plane of the first two shown axes), the points above it; in 1D the field is its profile along the axis.
Gestures: 2D drag pans, wheel zooms about the pointer, Shift+drag selects a rectangle (Alt+release removes); 3D drag
orbits, Alt+drag or the middle button pans, wheel zooms, Shift+drag selects; 1D drag and wheel along the axis;
double-click or the corner button resets the view; arrows walk the points (focus text), Enter selects, + and - zoom.
The camera is part of the arrangement, not of the configuration (GD7).

### The kit's API (for a layout's `click`, `tourDo`)

`kit.select(ids, 'set'|'add'|'remove'|'toggle')`, `kit.hover(id)`, `kit.setTime(a, b)` (clamped, limits stated),
`kit.setParam(id, value)` (clamped to its range), `kit.state()` (the `S` of the whole layout).

### A layout must supply / must not touch

Supply: the object above (content, parameters with their keys, steps with their computations, presets, the model, the
data), its data script and its generator, its tours JSON, its check (`kit_check.js`'s `all(F)` first, then its own
numbers), its render scenarios. Must not: write markup, CSS, a top bar, a rail, a status bar, a popover, a run panel,
a spinner, a navigator, a 3-D view, a colour list or a names table; print a sentence under a panel's head (verdicts
go to `info.result`); draw marker shapes or dash patterns to tell series apart; recompute in a drawing what a step
computes; change any file in `shared/kit/`.

## A worked example

`demo/demo_layout.js` is the whole of the demo layout. A one-panel layout:

```js
function kitLayout(kit) {
  var D = kit.data;
  return { id: 'mini', name: 'Mini', section: 'processing', configPath: 'project/sbitool.json',
    topbar: { items: [{ text: 'culture_01', title: 'The recording' }], links: [] },
    model: { name: 'm', placeholder: true, parameters: [] },
    params: [{ id: 'bins', name: 'Bins', unit: '', kind: 'int', range: [5, 100], default: 30, step: 1, key: 'processing.isi.bins' }],
    steps: [{ id: 'isi', name: 'Intervals', needs: [], params: ['bins'], route: 'both',
      compute: function (P) { return histogramOf(D.intervals, P.bins); } }],
    presets: [{ id: 'one', title: 'One', arrangement: 'one', slots: { s1: 'isi' } }],
    panels: [{ id: 'isi', title: 'Intervals', shape: 'free', step: 'isi', params: ['bins'],
      draw: function (ctx, r, S, Dr) { var H = S.results.isi; return Dr.hist(ctx, r, S, { counts: H.counts, edges: H.edges, x: { name: 'interval', unit: 'ms' } }); },
      info: { result: function (S) { return S.results.isi.n + ' intervals in ' + S.ran.isi.params.bins + ' bins.'; },
        what: { plain: 'How long the recording waits between events.', formal: 'd_{i} = t_{i+1} - t_{i}' },
        read: ['A peak at short intervals is the mark of bursts.'], sources: [{ tag: 'own', text: 'An illustration.' }] } }] };
}
```

## The kit's decisions (the rules leave them open)

- Head: icons of one size (16 px, stroke 1.4) in 28 px buttons, in the order status, information, parameters, more,
  Expand; the buttons are always present (parameters and more disabled with their reason), so that every head's icons
  line up. The status icon appears whenever the panel has a step or a status of its own.
- Popovers (information, parameters, status, more) are drawn over the page, their right edge on their button's right
  edge, their top under the head; widths 340, 340, 280, 260 px; closed by Escape, the close button, a click outside;
  the focus returns to the button. One popover at a time; the Run panel closes them.
- Before a run a panel shows a faint ring (the "not run" glyph) and no words; the reason is in the status popover.
- While computing: the spiral (shared/logo_spinner.js, 44 px) and the word "Computing" over each panel that will
  change, the picture dimmed to 0.3; the Run card and the status bar show the progress and the same word.
- Information depth: Guided parts 1 to 3 in plain words and the sources; Standard adds the definition in notation;
  Expert and Author add the estimator, the function and the result keys. Sources at the bottom in every layer.
- Parameters: one row = name (with a dot when it differs from the default), the current value with its unit, a
  slider and a typed field (or chips, or a switch), the default and the key. Typed values commit on Enter or blur,
  clamped to the range. Locked while running.
- Run card: route, Run (runs the checklist here; on the cluster it opens the job), "n of m steps" (opens the Run panel),
  the progress, the problems' count. Run panel: route with one line each on what differs, Problems (when any), the
  checklist, the parameters grouped by step, then Run or the job with Copy, its file and Load results.
- Checklist: by default every step not done and up to date is checked; a needed step is checked and locked with
  "Needed by"; a done step is unchecked and marked "can be skipped"; HPC-only steps are disabled on this computer.
- Staleness: a step is stale when one of its parameters, or a parameter of a panel it feeds, differs from the value
  it ran with, when the example changed, or when a step it needs ran after it or is stale.
- Splitters: 8 px invisible handles on every inner border, a 2 px accent line on hover, focus and drag; arrows move
  16 px (Shift 48), Enter or Home and double-click restore the preset's split; the two neighbours share the change;
  minimum 220 px wide and head + 92 px picture (+ navigator, + legend) tall. The outer bottom and right handles grow
  the centre beyond the window, which then scrolls. The right menu's width (240 to 440 px) and the cards' heights
  resize the same way. Sizes, the menu, the dimensions and the cameras are saved with "My arrangement" (and in
  localStorage per layout) and restored by Reset (the default preset).
- While a page of the rail is open the right menu stands as its strip (so the panels keep room for their heads at
  1100 x 760).
- Colours: n <= 3 things the palette's accents; 4 to 9 the subset of V5.1's nine with the largest smallest
  difference; 10 to 12 the nine extended (kit_colors.js). One sequential ramp (`seq1`), the diverging ramp `div`.
- 3D: orthographic, the cube of the three shown axes each scaled to [-1, 1] over the real points and the paths (the
  simulated density may reach past it and is clipped to the floor), scaled to fit the canvas at every yaw; depth by
  size (2.2 to 4.6 px) and fade (0.35 to 1); the floor's outline and three axes from its corner; no ticks in 3D.
- Navigator: the strip is always the whole recording; the wheel zooms the window about the pointer; a click on a
  mark selects its item (Shift toggles, Alt removes); a click inside the window moves the playback time there;
  `[` and `]` step the playback, Space plays; with motion off the play button only says so and playback steps by keys.
- The path is drawn whole and quiet, coloured by time on the sequential ramp, with the last `tail` seconds before the
  playback time strong and the marker at that time.
- The status bar's fields, in order: what the layout works on, the span (with a navigator), the route, the run's
  state, the problems' count (when any); the spinner and "Computing" at the right end.

## Added 2026-12-02 (2): a layout's tools, popovers, companions, and items 4 to 11

Everything above stands unchanged; these fields only ADD to the interface (contract "GD2 / GD5 extended").

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `panel.tools` | `[{id, icon, label, pressed(S), opens: popoverId, do(kit)}]`, at most 3 | head buttons BEFORE the status icon, the kit's size and weight: title, [tools], status, information, parameters, more, Expand. `icon` is a name from the kit's set (`probe`, `regions`, `list`, `layers`, `info`, `params`, `flag`, ...) or an SVG path on 16 x 16 drawn at stroke 1.4. `pressed(S)` optional (default: its popover is open). Ids: `tool-<panel>-<id>`. |
| 2 | `layout.popovers` | `[{id, title, width, tools, blocks}]` | opened by a tool; drawn by the kit BESIDE the panel the tool belongs to, never over its picture: to its right, or to its left when there is no room (over a neighbour, never pushing it); a popover opened from another popover's tool stands beside that one, further out, or on the panel's other side when there is no room. One backdrop: a click outside closes them all; Escape closes the top one; the focus returns to the tool. `tools` as in 1 (ids `tool-<popover>-<id>`); ids `lpop-<id>`, blocks `blk-<id>-<i>`. |
| | block `canvas` | `{kind, height(S, w), draw(ctx, rect, S, D) -> hits, selects (default true), click(id, kit, e)}` | a panel's semantics: hover text, click selects (Shift toggles, Alt removes, empty clears), Shift+drag a rectangle (Alt on release removes), arrows walk the items, Enter selects |
| | block `list` | `{kind, rows(S) -> [{id, color, name, value, hoverId, selectIds, onClick(kit, e)}]}` | a row: colour dot, name, value; hover and focus call `kit.hover(hoverId or id)`, leaving clears it; a click selects `selectIds` (Shift adds, Alt removes) unless `onClick` is given. Row ids `row-<popover>-<id>`. |
| | block `actions` | `{kind, buttons: [{id, label, do(kit), dis(S), title}]}` | buttons (`act-<popover>-<id>`) |
| | block `text` | `{kind, text(S)}` | one mono line (a count) |
| 3 | `panel.companions` | `[popoverId]` | while the panel is EXPANDED these stand open beside its picture, the first at the right, the next to its left; the picture keeps the remaining width. The tools then show or hide them. |
| 4 | `steps[].group`, `layout.stepGroups` | `stepGroups: [{id, name, links: [{label, href}]}]` | the Run card lists each group with "k of n done" and its links; the Run panel's checklist is grouped under the names with the links. Steps in no group fall under "Other steps". |
| 5 | `more[].options[].dis(S)`, `title` | | a disabled option with its reason (the title) in "more" and in a card |
| 6 | `panel.contentHeight(S, w)` | number | a drawn panel taller than its box scrolls inside itself: wheel, PageUp / PageDown, Home / End, a thin scrollbar of the kit; `draw` receives the whole height (`rect.y` is negative when scrolled); words within 12 px of the box's edges are not drawn; hit regions are only those visible |
| 7 | param `kind: 'ids'` | `{id, name, kind: 'ids', noun, noun1, default: [], key}` | a list of ids: its row shows the count with its noun ("3 electrodes") and Clear; set by `kit.setParam(id, [...])` (duplicates dropped); written to the configuration as a JSON list; staleness as for any parameter |
| 8 | `panel.feeds` | `[stepIds]` | a panel drawn from the data BEFORE any step (no "not run" ring: `draw` is always called; test `S.results[step]` inside it) and changed by those steps: the spiral while any of them computes; status and staleness follow them; "This result" once any has results. `panel.step` keeps its meaning; use one or the other. |
| 9 | card row `{more: '<panelId>.<optId>'}`, `kit.setView(panelId, optId, v)`, `S.views[panelId][optId]` | | one view value, two places: the card shows that "more" option's control with its options and disabled reasons; either click sets the one value; every drawing, popover and card reads it from `S.views` |
| 10 | `time.T`, `time.def` (and `activity`, `marks`) as functions | `function (S0)`; `S0 = {params, results, data, example, subject}` | read wherever the kit reads them (navigator, `kit.setTime`, status bar); the window is clamped to the current T and kept per subject |
| 11 | `topbar.subject` | `{name, default, options: [{id, name}]}` | the recording (or model) the layout works on: the kit's chooser in the top bar (`subject-chooser`), `S.subject`; a step's `compute` receives it as its fifth argument; results, their parameters and the time window are kept PER SUBJECT (switching keeps the other's results; the panels show the chosen one's state). `example` stays for the illustrative well / badly specified switch; a layout that used it to choose recordings moves to `subject`. |

What changed in the existing behaviour (no interface change): a panel with `selects: true` and no `click` now selects
its hit ids on a click (Shift toggles, Alt removes, an empty click clears), as the contract's point 2 asks of a canvas
block; `compute` receives a fifth argument (the subject, or null); the kit's own popovers are unchanged.

The demo shows each: the rate panel `feeds` the step "Summaries" and carries the tool "Probe: pick electrodes" with
the popover "Probe" (canvas, count, All / Clear / Invert / Exclude, its own tool "Regions") and the popover "Regions"
(list), both its companions when expanded; the parameter "Excluded by hand" (`ids`); the step groups "Preprocessing"
and "Analysis" with the link "Network diagnostics"; "Between bursts" disabled in the histogram's "more"; the card "Map"
showing two "more" options; the panel "Windows, one row each" scrolling; two recordings, culture_01 (60 s) and
culture_02 (40 s), with T from the subject. Preset "Probe and rows".

## Added 2026-12-02 (3)

- **The frames' ONE placeholder model** (D-241): `placeholder_model.json` holds the 23 parameters exactly as the
  Network diagnostics layout names them (id, name, symbol, unit, prior range, `log`). Every layout shows THIS model:
  its data script reads the JSON (or its generator calls `kit_build.placeholder_model(n)`) and passes it as the
  layout's `model`; a layout with fewer parameters takes the first n. No layout writes a names table of its own.
- **Callbacks never break the page**: every layout callback the kit calls (draw, view, legend, count, status, rows,
  text, height, dis, pressed, contentHeight, the card rows, the navigator's marks and activity) runs through
  `_cb`; a throw is recorded in the component's `_cbErr` and its fallback used. `kit_check.js` fails on any record.
- **Before a run** a view panel's "more" offers no axis choice (its title says the axes are chosen once the run has
  drawn the view); a tall panel does not scroll before its step has run.
- **Tick labels** (`D.fmt`, `D.decimals`): as many decimals as the tick step needs (0.25 -> two, 0.5 -> one, 1 ->
  none), the same along an axis; scientific (`2e-4`, `3e6`) when the step is below 0.001 or the values reach 1e6.
- **`kit_check.sweep(F)`** (run by `all`): every preset in every layer, every placed panel in every dimension,
  BEFORE any run: each popover (status, information, parameters, more), each tool and the tools inside its
  popovers, the expanded view with its companions, a tall panel's scroll; no throw and no callback error. Then the
  tick labels on a set of ranges.
- The demo's view panel now starts in 2D; its model is the shared placeholder's first six parameters.


## Added 2026-12-02 (4): fields, the view's state, playback speed and reveal, chips' ids, companions at narrow sizes

All additions are optional fields; nothing earlier changed meaning except the tour ids and the wording noted below.

| Item | Field / behaviour | Meaning |
|---|---|---|
| A | (kit) | The view's range at rest covers the points, the paths, a field's extent (`field.x0..x1`, `y0..y1` on its `comps`) and the simulated density's 1st to 99th percentiles, in 1D, 2D and 3D; Reset view returns to it. The kit's caches are keyed by what is drawn (switching a field on or off never reads a stale cache). |
| B | `field.label`, `field.center` | A panel that draws a field gets, in its legend, a colour bar of the ramp used (sequential, or diverging with its centre, `center` or the middle of `lo..hi`), its ends and the centre by the tick rule, and `label` (or `unit`, or `name`) beside it. Id `field-scale`. |
| C | `field.contours: [levels]` | Iso-lines at those levels (field units) in ink, one weight, no dash, in 2D and on the 3-D floor (not in 1D); each named "level x" in the legend. |
| D | `S.viewState = {dim, axes, view}`, `S.dim`, `S.axes` | For a view panel, the state given to `info.result`, `status`, `draw` and `view` says what is shown: the dimension, the component indices on the axes (as many as the dimension), the "more" values. |
| E | tour ids | The View card's preset chips are `preset-<id>`, its example chips `example-<id>`. The Arrangement page's preset chips are now `arr-preset-<id>` (they were `preset-<id>`: a tour that pointed at the page's chip must use the new id). |
| F | `topbar.items[].keep` | Items shrink with an ellipsis only when the bar overflows; an item with `keep: true` (or the tour `model-name` / `rec-name`) shrinks last; the subject chooser shrinks last of all. Each item's title holds its full text. |
| G | (kit) wording | The Run card's count is what the NEXT run will do: "k of n to run", or "all n done" when nothing is checked and every step is up to date, or "nothing to run". The status bar's is the state of the results: "k of n done" or "k of n stale" (stale wins), with ", k to run" when something is checked. After a change of example the steps are stale by the kit's rule (their results were computed with another example) and both say so. |
| H | `time.speeds`, `time.speed` | A speed chooser beside play / pause (`timenav-speed`) where the layout has playback: multiples of real time (default list 0.25, 0.5, 1, 2, 4) and `'fit'` (the window in 8 s, the default). A view setting, saved with the arrangement; `S.speed`, `S.playing`, `S.scrubbed`. With motion off the keys step as before. |
| I | `paths[].reveal: 'dim' | 'hide'`, `paths[].marker: false` | While playing or after the playback time was moved, the path after that time is dimmed or hidden; the tail and the marker as before; the axes' range stays the whole path's. `marker: false` draws no marker for that path (secondary stretches). |
| J | `ids` parameters | Any default list is allowed; the ids keep their type (numbers stay numbers in the state, in `compute`'s P and in the configuration written). The check changes a parameter of any kind. |
| K | (kit) companions | When the companions beside the expanded picture would leave it narrower than its head, they stand in one column (each scrolling in its share) and, if that is still too wide, in a row under the picture. The head never clips. |

## Added 2026-12-02 (5): D-243, D-244, D-245

| Item | Field / behaviour | Meaning |
|---|---|---|
| L (D-243.1) | (kit) | In the Run panel a parameter used by several chosen steps is listed once, under the first of them in run order (by its configuration key); a step left with none shows no block. The panel's own parameters popover is unchanged. |
| M (D-243.2) | `int` / `float`: `range` (required), `options` (chips, optional), `stepOnly`, `list` | Every numeric parameter has ONE typed field beside its chips (or its slider when it has no `options`), showing the current value; Enter or leaving the field commits; the value is checked (a number, a whole number for `int`, inside `range`, a multiple of `step` from `range[0]` when `stepOnly: true`) and, if refused, the field says why in place (`role="alert"`) and the value does not change. A value that is no chip leaves no chip pressed. `list: true` takes a list typed with commas, checked item by item, written to the configuration as a JSON list. A float is no longer rounded to `step` unless `stepOnly`. `choice` and `bool` have no field. The check refuses a numeric parameter without a range. |
| N (D-243.3) | (kit) | Every view is its own: the runtime may hand a canvas element to another panel when the centre is rearranged or a panel expanded; the kit now REPLACES the element's wheel listener (it used to add one per panel, so one wheel moved two views) and forgets an element only when it is no longer that panel's; the wheel's commit timer is per panel. Selection, hover, time and an option declared once for several panels (X9) stay common. |
| O (D-243.4) | `info.sources: [{tag, text, doi}]` | Only literature references are shown (`tag` one of `kb`, `full`, `abstract`, `preprint`): the text, then the DOI as a link to doi.org; no tag, no comment. Other tags (`own`, `docs`, ...) are not shown in any layer. A panel with no literature reference has no Sources part at all. |
| D-244 | `paths[].reveal: 'shadow' | 'trail'` (true, 'dim' -> shadow; 'hide' -> trail), `paths[].width` | While playing or once the playback time was moved: 'shadow' draws the whole path quietly and the recent `tail` strongly, with the marker; 'trail' only the marker and a trail that fades out. The user switches between them in the panel's "more" ("Path while playing", added by the kit; a layout may show it on a card with `{more: '<panel>.reveal'}` after declaring a `reveal` option). The axes' range is the whole path's. `width`: the line's weight (default 1.6). Speeds as in (4), H. |
| Q (D-245) | `steps[].short`; `kit_stepper.js` | THE RUN STEPPER replaces the Run card's count: one dot per step the run performs (the chosen steps, in run order; after a run, those of the last run until unticked), its short name, the step groups as muted labels with their links; states by colour and fill alone (not run, waiting, running with the kit's motion and the line filled down to it, done, stale as a ring, refused with its reason); the running step's elapsed time; one muted "total" line after a run; a step's state and duration on hover and focus; a click opens the Run panel at that step. On the HPC the same dots carry the job's states (named on hover) and the job's id stands under the route switch. The button always reads "Run" (disabled with its reason); "Run all again" is in the Run panel. The status bar shows the same dots in miniature with "k of n" (k done). `kit_stepper.js` also works outside a kit layout: `kitStepper(element, {steps: [{id, name, short, group, groupName, links, state, elapsed, duration, reason, hover}], onPick, total})`, with kit.css; `kitStepperModel` is its pure model. |

## Added 2026-12-02 (6): uniformity (D-246, step 2a) and the gate's fixes

| Rule | Field / behaviour | What a layout does |
|---|---|---|
| D-245.7 | Run runs the chosen steps that are NOT done or are stale; with nothing to run it is disabled, "Nothing to run: every chosen step is done". | nothing |
| U1 | The stepper's running dot is the kit's spiral in miniature (14 px; static, in the accent, with motion off); no other motion. Every step has `short` (at most 24 characters, (15); a noun phrase). | give each step `short` (the check warns) |
| U2 | Every frame carries `data-kit` = the kit folder's last commit (with `+` when the folder had changes not committed); `kit_check` fails when it is not the kit's head. | regenerate after every kit change |
| U4 | `illustrative_project.json` (project "cortical", batches DIV21 / DIV28 / TTX with their recordings, culture_01 to culture_03 in DIV21; the banks; the model file); `kit_build.illustrative_project()`, `kit_build.subject_options(ids)` -> `[{id, name, batch}]`; the subject chooser grouped by batch label; `kit.project` in the API. | take recordings and names from it; the subject's options from `subject_options` |
| U5 | `railPages: [{kind, rows}]`: kinds `model`, `data`, `metadata`, `state`, `compliance`, `recordings`, `simulations`, `help` give the page's name and icon (no two alike). `id` / `title` / `icon` still work, with a check warning. | name a `kind` |
| U6 | The top bar in its fixed order: name, recording chooser, the model's name without extension (from `model.name`; `topbar.model: false` hides it), the layout's static items, "Viewer", the "Layouts" menu (Processing, Network diagnostics, Posteriors, Embeddings, Model builder; the current one checked, by `id` or `name`), layer, Settings. `topbar.links` is ignored; an item with the tour `model-name` or `rec-name` is dropped. | remove `links` and the model / recording items (the check warns) |
| U7 | ONE formatter, `kit.fmt` (= `kitDraw().fmtx`): `num(v, dec)` (true minus), `span(a, b, unit)` ("0.00 - 30.00 s" with an en dash), `range`, `pct(x, dec=1)`, `level(x)` ("95 %"), `alpha(x)` ("0.05"), `unit(u)` (micro sign), `axis(q, unit)` (lowercase "quantity, unit"). Tick labels use the true minus; axis titles render `_{}` and `^{}` (`D.rich`); the navigator's strip ends with "time, s"; the status bar's span and the navigator's fields have two decimals; a held variance has one decimal. | write numbers through `kit.fmt` |
| U8 | Popover titles: the panel's title, then the kind as a muted word. A `bool` reads "On" / "Off" in its whole row. A `choice` whose options are all numbers FAILS the check: declare it `int` / `float` with `range` and `options`. | re-declare numeric choices |
| U8 (fixed) | A `choice` with fewer than two options, or any parameter with `fixed: '<why>'`, is drawn as plain text: name, value, key, the muted word "fixed" with the reason on hover; no chips, no field, no default line; it never makes a step stale. | nothing |
| U9 | The eight states, one name and one mark each (`kit.states`): Not run, Waiting, Running, Done, Out of date, Failed, Blocked, Flagged; a panel's status kinds map onto them (ok -> Done, flag -> Flagged, needs -> Blocked, computing -> Running). The stepper's "refused" is now "blocked" (`kt-st-blocked`; `refused` still accepted). Problems: "Problems n" with "a cannot be written - b advice". `D.flagged(S)`: the flag colour for a flagged item. | draw flagged items in `D.flagged(S)`, no glyph |
| U10 | `S.C.role`: `chosen`, `recording` (per recording id, fixed by the project's order), `simulations`, `bursts`, `subregion` (the nine; `S.C.subregion(k)`, k from 1), `window`, `flagged`, `selection`, `hover`; `S.C.recording(id)`. Measured in `kit_colors.json` (`roleMeasures`). | use the roles |
| U12 | Icons `focus`, `neighbours`; `list` means "choose the items shown". | |
| U13 | With Explanations on, a small "i" beside every parameter row and card heading whose `explain` id (default: its own id) the shared explanations hold; it opens the explanation in place at the current layer. The layers' table: `KIT_LAYER_TABLE` (Guided: the plain parts; Standard: definitions and estimators; Expert: every panel, keys and code; Author: what writes the project). The navigator is full where `time.play` is set, compact elsewhere, whatever `panel.nav` says (the check warns). The first preset must be "Overview". | name your presets; set `explain` ids where they differ |
| K | Every expanded panel's companions are laid out; `_layout()` always has `companions` (an empty list outside the expanded view). | nothing |
| Tours (U13) | A tour step may carry `open: {page, rp, pop, zoom}` (the state that shows its target). The highlight is computed from the target's rectangle after layout and scroll and recomputed on every update, resize and scroll; a target outside the view is scrolled into view inside its scroller, never the document sideways; a target that cannot be found draws no frame (the Author layer says which); the coach card stands right, left, below or above its target, never over it. Checked in node (every step's target on the page) and in the render (`demo/render/sc_tours.json` + `tour_measure.js`: at 1440 x 900, 1100 x 760 and 1750 x 1245 the highlight contains its target within 4 px, scrollLeft 0, the card clear of the target). | give `open` to a step whose target lies in a page, a popover or the Run panel |
| GD6 (HPC) | On "This computer" an HPC-only step is shown disabled with its reason and takes no part in a run; on "The cluster" it is chosen and its needs follow; Load results marks every loaded step done. | nothing |

## Added 2026-12-02 (7): the Posteriors fixes, and step 2b (the parts outside a layout, names.json, the display scale, long keys)

### The Posteriors fixes (commit 7a1f46b, merged as 1e751ee)

| Item | Field / behaviour | What a layout does |
|---|---|---|
| X11 | A subject never run shows what a fresh frame shows: Not run, or Blocked for a step the route cannot perform (an HPC-only step on "This computer"). | nothing |
| Tours | A step's `open` is applied in full and in this order: `layer`, `route`, `preset` (applied first, so a panel of another preset is placed), then `page`, `rp`, `pop`, `zoom`. Zooming an available panel lays it out whether it is placed or not. The check applies `open` the same way before looking for the target. | give `open.layer` / `open.route` / `open.preset` where a target needs them |
| Popovers | A tool's first popover goes beside-right, beside-left, below, above or over its own panel: the place that covers the least of the other panels and of the right menu; its own panel is the last resort before covering others; `popover.side` (or `side`) breaks ties. Checked for every tool in every preset (`placing`); the demo's audit with a popover from a panel in each column: 0 medium at three sizes. | `side` only if the kit's choice is wrong |
| U10 floor | Two colours that must never be mistaken are at least 15 apart (OKLab x 100, normal vision) and at least 8 (the worst of protan and deutan). Required: flagged against EVERY role (chosen, identities, simulations, bursts, the nine subregions, window, hover); simulations against chosen, identities, bursts, window, hover; bursts against chosen, subregions, window, hover. `kit_colors.js` re-picks only the failing pair's free member (never the flag, never the ink): the nearest colour that meets the floor, the nine and the identities never less separated than they started; `roleMeasures` holds the minima, the pairs under the floor (none) and every colour re-picked. The check fails below the floor. | draw with `S.C.role`, `S.C.subregion(k)`, `S.C.recording(id)` |

Simulations against subregions is not a required pair (confirmed by the orchestrator, 2026-12-02): **in a picture that holds
both, the simulations are a filled band or a density, never dots or lines of the same form as the subregions.** The nine
subregion colours of the roles now differ from `processing/region_colors.json` (V5.1), which they supersede for every
drawing; hover is no longer the palette's accent in teal, rose and olive, and the window band no longer the muted tone.

### names.json (U11)

`shared/names.json` holds `layouts` (the six entries of every "Layouts" menu: `{id, name, file}`, in order) and `states`
(the eight names). `kit_build` inlines it as `KIT_NAMES`; `kit_parts.js` builds `KIT_LAYOUTS` and `KIT_STATES` from it.

### The display scale of a parameter

`display: {factor, unit}`: the value, the chips' state, the typed field, the slider and the default are shown through the
factor; the configuration and compute's `P` keep the stored value. Levels are FRACTIONS in the configuration of every
layout ([orchestrator]): `{ id: 'level', kind: 'float', range: [0.5, 0.999], step: 0.001, default: 0.95, display: {factor:
100, unit: '%'}, options: [{v: 0.95, label: '95 %'}] }` shows 95 and takes 95; it stores 0.95. A typed value is checked against
the shown range in the shown unit ("120 is outside 50 to 99.9 %."). The check FAILS a float or int whose id or key says
"level" with a range beyond 1, and says what to change.

### Long keys

A configuration key in a parameter row wraps (never cut with an ellipsis); its full text is also its title.

### The parts outside a layout (`kit_parts.js`, `kit_stepper.js`)

A page that is not a panel layout (the front page, the model builder, in either look of V19) inlines
`kit_build.parts_js()` in its script and `kit_build.parts_css()` in its style, and gives an ancestor of the parts the classes
`kt-tokens pal-<palette>` (`kitApplySettings(root, {palette, motion})` does it). Each part builds plain DOM into the
document of the element it gets; its floating boxes (menus, popovers, the coach card) go into that ancestor, fixed to the
window. The shell of every layout uses the same models (`kitSettingsModel`, `kitProblemsHead`, `kitLitSources`,
`kitSegs`, `kitTourRect`, `kitCoachPlace`), so a part outside reads as the same part inside.

| Part | Signature | What it is |
|---|---|---|
| top bar | `kitTopbar(el, {name, subject, model, items, viewer, layouts, layer, settings})` | a layout's bar: name, recording chooser, model, items, "Viewer", "Layouts" (the current page checked), layer, Settings; `header.kitSetLayer(id)` |
| settings | `kitSettingsMenu(doc, {value, onChange(key, v), page: {title, items}, palettes})` | U3: Layer, Explanations, Motion, Palette, then the page's own section (an item with `on` is a switch); 230 px; arrows, Escape |
| "i" | `kitInfoButton(doc, {title, kind, parts: [{head, paras, sources}], small})` | U8: the popover in four parts; literature sources only, the DOI a link; `_{}` / `^{}` rendered |
| status | `kitStatusIcon(doc, kind, {reason, onClick})`, `KIT_STATES` | U9: the eight marks, names and colours (a CSS variable each) |
| controls | `kitButton(doc, label, {kind: 'primary' / 'quiet', small, href, icon, disabled})`, `kitChip(doc, label, {on})`, `kitSeg(doc, options, value, onPick)` | `kt-btn`, `kt-chip`, `kt-seg` |
| card, row, field | `kitCard(doc, title, {explain})` (`card.kitBody`), `kitRow(doc, label, kids)`, `kitField(doc, {label, value, range, int, unit, display, onCommit})` | the Run panel's typed value (D-243.2): refused in place with its reason, Escape restores |
| text field (2026-12-12) | `kitTextField(doc, {label, value, placeholder, mono, width, problem, onInput, onCommit, id})` | `kt-text`: the typed field's height, border, radius and problem state, the kit's focus ring; the full width of its row unless `width`; `mono` for paths. Commits on Enter and on leaving it (only when changed), Escape restores; `problem` shows under it in the flag colour. `wrapper.kitUpdate({value, problem})` changes it in place: the same input keeps focus, caret and a draft through a page's re-render. Example: `var f = kitTextField(document, { label: 'Project folder', value: '/home/you/sbi-projects/cortical', mono: true, id: 'project-folder', onCommit: function (v) { f.kitUpdate({ problem: /^\//.test(v) ? '' : 'Write the folder\u2019s full path.' }); } }); row.appendChild(f);` |
| Problems | `kitProblems(el, problems, {onFix, onCause})`, `kitProblemsCount(doc, problems, onClick)` | V7.4: "Problems n", "a cannot be written - b advice", each problem opening to what, why and the fixes |
| tutorials | `kitTourList(el, tours, onStart)`, `kitTourRunner({tours, root, layer, ok, doIt, onOpen, top})` | the list; the highlight and the coach card placed safely (the rules of (6)): `start(id)`, `next()`, `back()`, `stop()`, `update()` |
| stepper | `kitStepper(el, {steps, onPick, total, motion})` | GD7 amended (D-245); the running dot's spiral starts once the element is in the page |

A whole page, in ten lines (`demo/parts/gen_parts.py`, `kitExamplePage`; rendered at 1440 x 900, 1100 x 760 and 1750 x 1245):

```js
var set = { layer: 'standard', explain: false, motion: true, palette: 'forest' }; kitApplySettings(root, set);
kitTopbar(root, { name: 'Front page', model: 'cortical_9el_v2', layouts: '', settings: { value: set, onChange: function (k, v) { set[k] = v; kitApplySettings(root, set); }, page: { title: 'Front page', items: [{ id: 'logo', label: 'Play the opening logo again' }] } } });
var card = kitCard(document, 'Parameters'), lvl = kitField(document, { label: 'Band level', value: 0.95, range: [0.5, 0.999], display: { factor: 100, unit: '%' }, onCommit: save });
card.kitBody.appendChild(kitRow(document, 'Band level', [kitChip(document, '95 %', { on: true, onClick: function () { lvl.kitSet(0.95); } }), lvl])); grid.appendChild(card);
card.kitBody.appendChild(kitRow(document, 'Where', [kitSeg(document, [{ v: 'local', label: 'This computer' }, { v: 'hpc', label: 'The cluster' }], 'local', setRoute)]));
head.appendChild(kitInfoButton(document, { title: 'Discrepancy test', parts: [{ head: 'What it is', paras: ['T = |s_{obs} - s_{sim}|^{2}'] }] }));
head.appendChild(kitStatusIcon(document, 'flagged', { reason: 'the test did not pass' }));
kitStepper(runEl, { steps: [{ id: 'a', name: 'Summaries', state: 'done', duration: 1.6 }, { id: 'b', name: 'Embedding', state: 'running', elapsed: 0.8 }], total: 2.4 });
kitProblems(probEl, problems, { onFix: function (fix) { applyPatch(fix.patch); } });
var runner = kitTourRunner({ tours: TOURS, root: root, layer: function () { return set.layer; }, top: 46 }); kitTourList(tourEl, TOURS, runner.start);
```

Checked in node by `kit_check.parts` (a minimal DOM: every part's markup, order, state, keys and focus; names.json read by
the parts and by the frame; the coach card clear of its target, a missing target with no frame) and in the render
(`demo/parts/sc_parts.json`: the Layouts menu, Settings and a palette change, the "i", a refused typed value, the tour with
each step measured by `demo/render/tour_measure.js`).

## Added 2026-12-02 (8): the probe picker (`kit_probe.js`, step 2c)

ONE component, taken from Processing (`probeGeo`, `drawProbe`, `regionRows`, `selIds` / `allIds`, `PICK_ACTIONS`, the
popovers "picker" and "regions"). A layout declares

```js
probe: { electrodes: function (S) { return { rows: 8, cols: 8, list: [{ id: 12, row: 1, col: 3 }, ...] }; },   // id: the electrode's number
         regions: function (S) { return [{ members: [12, 13], name: 'S1' }, ...]; },                         // [] before they exist
         status: function (S) { return { 12: 'ok', 13: 'hand' }; },                                          // optional
         kinds: { ok: { name: 'analysed', color: 'ok' }, hand: { name: 'excluded by hand', color: 'flag' } }, // color: a key of S.C
         actions: [{ id: 'use', label: 'Use for the computation', dis: function (S) { ... }, do: function (k) { ... } }],
         count: function (S) { return '...'; },                                                               // optional first line
         panels: ['raster', 'activity'] }                                                                    // the panels with the tool
```

and the kit adds: the tool "Choose electrodes" (icon `probe`) on the named panels, with `companions: ['picker', 'regions']`
where the panel names none; the popover `picker` ("Electrodes", 212 px: the count, the probe, the actions All, Clear,
Invert, then the layout's; its own tool "Regions") and the popover `regions` (one row per subregion in
`S.C.subregion(k)`: hover rings its electrodes and dims the others, click selects them; the count in no subregion). A popover
the layout defines with the same id wins. Picking is the kit's `selects`: click sets, Shift+click toggles, Alt+click
removes, a dragged rectangle the same. The selection is the kit's ONE selection (`'e<id>'`), shared by every panel and
popover. A panel that draws the probe itself uses `kit.probe().draw(ctx, r, S)` (with `selects: true`) and may take
`kit.probe().legend(S)` (the status kinds present, with their counts). `kit.probe()` also gives `selIds(S)`, `allIds(S)`,
`regionRows(S)`, `regionOf(S)`, `eid(n)`, `idOf(id)`. Checked by `kit_check.probe` (the popovers, the tool and companions on
each named panel, one hit per electrode, the regions in the role colours, the actions, one shared selection).

What Processing (`processing/proc_layout.js`) replaces:
- delete `probeGeo`, `drawProbe`, `regionRows`, `selIds`, `allIds`, `hovReg` (if nothing else uses it), `regColors` where it
  serves only the probe, `PICK_ACTIONS`, and the popovers `picker` and `regions`;
- add `probe: { electrodes: function (S) { var rec = recOf(recDef(S)); return { rows: rec.P, cols: rec.P, list: rec.ids.map(function (e) { return { id: e, row: rec.coords[e][0], col: rec.coords[e][1] }; }) }; },
  regions: function (S) { var W = S.results && S.results.win; return W ? W.subs.map(function (s) { return { members: s.members }; }) : []; },
  status: function (S) { var W = S.results && S.results.win; return W ? W.status : {}; },
  kinds: { ok: { name: STATUS.ok, color: 'ok' }, hand: { name: STATUS.hand, color: 'flag' }, below: { name: STATUS.below, color: 'muted' }, above: { name: STATUS.above, color: 'accent3' } },
  actions: [the two entries "exclude" and "unexclude" of PICK_ACTIONS, with `selIds(S)` read as `kit.probe().selIds(S)`], count: <the picker's text block>, panels: ['raster'] }`;
- the probe panel: `draw: function (ctx, r, S) { return kit.probe().draw(ctx, r, S); }` and DROP its `click` (the kit's
  `selects` picks: click sets, Shift toggles, Alt removes; a `click` of its own would override that); its `legend` may be
  `kit.probe().legend(S)`;
- the raster panel: drop `tools: [pick]` and `companions` (the kit adds them), keep any other tool;
- subregion colours everywhere else (the smoothed trace, the map) from `S.C.subregion(k)` (U10), not `S.C.cat(9)`;
- `shown(S)` and the other readers of `S.sel` are unchanged (ids `'e<n>'`).

## Added 2026-12-02 (9): colours (second pass), the "Computing" chip, explanations a layout writes, legends, the model card

| Item | Field / behaviour | What a layout does |
|---|---|---|
| U10 nine | The nine subregion colours are chosen as a SET: pairwise at least 15 (normal) / 8 (worst CVD) -- the V5.1 nine reached only 7.5 to 8.9 / 0.3 to 2.1 -- and each at least 15 / 8 from the flag and from bursts; numbered S1..S9 by nearness to V5.1's. `roleMeasures.nine`, `nineV51`, `nineFloor` hold the measures; the check fails below the floor. | `S.C.subregion(k)` |
| U10 simulations | A density or a field of simulations is drawn with `C.sim(t)` (`C.simStops`, `role.simRamp`): the ramp from the surface to `role.simulations`, in every palette; the recordings' identity colours are at least 15 / 8 from its visible range (t 0.25 to 1), checked. The n-D view's `density` and every non-`div` field use it; `field.sim: false` keeps the palette's sequential ramp for a field that is not of simulations. The legend's swatch of simulations is `S.C.role.simulations`. | name simulated series with `S.C.role.simulations`, never `C.seq` |
| Busy | The spiral and "Computing" sit on one opaque chip of the panel's surface; in a panel lower than 190 px they stand side by side (28 px spiral). Never over the dimmed picture's text (`demo/render/sc_short.json`: 0 medium at three sizes). | nothing |
| Problems | The "advice" badge differs from "cannot be written" by colour alone (no dashes, GD9). | nothing |
| U13 own explanations | `params[].explain` and `cards[].explain` may be `{plain, formal}`: the small "i" shows "What it does" (plain) and, from Standard up, "Formally" (each formal line). A string still names an entry of the shared explanations. The check WARNS for every parameter and card without one (a failure once the layouts have written them). | write `explain: {plain, formal}` for each parameter and card |
| Legends | A legend's `name` takes the axis titles' markup: `_{...}` and `^{...}` render as subscripts and powers. | write notation in legends as on axes |
| U4 model card | `illustrative_project.json` `model.card`: `title`, `rows` (Title, Scientific question, Infers, Trained on, Reads, Authors and licence), `fields`, `todo`, `file`, `sha256`, `check`, `software`, `configuration`, `arm`, `networks` (`{name, gate}`), `checks`. Every Model page reads it from `kit.project.model.card`. | read the card from `kit.project`, write none |
| U4 filesystem (2026-12-12) | `illustrative_project.json` `filesystem`: the folders the project dialogs browse, folder -> entries `{name, kind}` (kind `project`, `empty` or `files`): `/home/you/sbi-projects` (cortical, hippocampal_slices, scratch, notes), `/data/lab/projects`, `/home/you`. Read through `kit_build.illustrative_project()` / `kit.project.filesystem`. | read it, write none |
| U4 candidate sources (2026-12-12) | `candidate_sources`: folders that exist and are not yet sources of the project, `{path, kind, campaigns}`: the bank `/data/simulations/cortical_v4_gap` (simulations, 6 campaigns). | read it, write none |

## Added 2026-12-12 (10): the nine against the ink, the flag at 20 from the nine, legend markup

- The nine subregion colours and the recordings' identity colours stand at least 15 / 8 (normal / the worst colour-vision
  deficiency) from the ink (`role.chosen`) and from the muted ink; the flag stands at least 20 / 10 from each of the nine
  (`FLAG_SUB`); the nine keep inside V5.1's lightness band, 0.05 darker and 0.12 lighter (`roleMeasures.nineBand`), never
  near black nor near the ground. Still chosen as one set (with 40 more starting points). The check fails below these floors.
- With these, the nine's own pairwise floor of 15 / 8 (README (9)) does NOT hold any more: the nine's floor is V5.1's own
  smallest pair (`nineFloor`), and the measured smallest pairs are:

| Palette | nine, closest pair (normal / CVD) | nine vs ink | flag vs nine | identities vs ink | V5.1's nine |
|---|---|---|---|---|---|
| forest | 10.6 / 5.5 (S3/7, S4/8) | 15.6 / 8.7 | 20.5 / 10.1 | 15.2 / 10.8 | 7.5 / 2.1 |
| teal | 11 / 6 (S5/8, S3/4) | 15.1 / 10.1 | 20 / 15.8 | 16.5 / 8.9 | 8.4 / 0.3 |
| rose | 14.2 / 7 (S5/7, S6/8) | 15 / 8.2 | 20 / 12.9 | 16 / 8.5 | 8.9 / 1.3 |
| olive | 12.8 / 6.7 (S1/8, S1/5) | 15.8 / 8.4 | 20 / 12.1 | 15.4 / 10.8 | 8.4 / 0.5 |

  Without the lightness band the nine reach 11.7 to 15.7 / 6.2 to 8.1; with the flag at 15 / 8 instead of 20 / 10 and no
  band and no ink floor (README (9)), 16.6 to 18.2 / 8.9 to 10. By eye, on an un-dimmed probe of small dots on the four
  palettes (`demo/render/sc_palettes.json`, the demo's probe now has nine subregions), the flag is plainly apart from every
  subregion; the weakest pairs are among the purples and blues (forest S1 / S3 and S6 / S7, teal S4 / S7, olive S4 / S7).
- Legends: a legend name's markup sits in ONE inline element (`.kt-lgt`) with the axis titles' sub / sup sizes, so
  "target T = p_{eff}" and "k^{*} = 4" render as on an axis (the demo's histogram legend; `sc_legend.json` at three sizes).

### Ruling of 2026-12-12 ([orchestrator]): what has no second cue must be unmistakable; what has one may be closer

- KEPT: the flag at least 20 / 10 from each of the nine (a flagged item has no other cue); the nine and the identities at
  least 15 / 8 from the ink and the muted ink.
- DROPPED: the lightness band. In its place each of the nine stands at least 15 / 8 from the panel's ground (the surface)
  and the page's ground.
- The nine among themselves: the closest pair maximised as one set under the above; the floor is 11 / 6 (they always carry
  a second cue: their place on the probe, their name "Sk", the hover that rings one and dims the rest). The check fails
  below it.
- S1 to S4 are the best-separated four of the set (from each other, from the ink and the muted ink, and from the flag):
  the Posteriors layout draws them beside the pooled ink line and flagged windows.

| Palette | nine, closest pair | nine vs ink / muted | flag vs nine | nine vs ground | identities vs ink / muted | S1-S4: among themselves / vs ink / vs flag |
|---|---|---|---|---|---|---|
| forest | 13.9 / 8.2 | 15.5 / 8.7 | 20.1 / 10.1 | 31.6 / 26.5 | 15.2 / 10.8 | 17.1 / 16.8 / 16.5 / 13.3 / 20.5 / 10.1 |
| teal | 12.5 / 6.7 | 16.4 / 9.6 | 20 / 18 | 31.6 / 26.8 | 16.5 / 8.9 | 21 / 13.6 / 16.4 / 13.5 / 20 / 18 |
| rose | 15.9 / 9.2 | 15.5 / 8.3 | 21.9 / 10.9 | 32.5 / 28.8 | 16 / 8.5 | 19.6 / 9.6 / 19.5 / 13.9 / 21.9 / 15.5 |
| olive | 16.1 / 8.5 | 15.9 / 8.2 | 20.1 / 10.4 | 32.7 / 25.5 | 15.4 / 10.8 | 18.3 / 17.6 / 17.6 / 9.5 / 20.1 / 10.4 |

(Every value normal / worst colour-vision deficiency, OKLab x 100; `kit_colors.json` `roleMeasures`: `nine`, `nineVsInk`, `flagVsNine`, `nineVsGround`, `identitiesVsInk`, `firstFour`, `nineFloor`, `flagSubFloor`.) The table above this ruling is superseded [corrected 2026-12-12]. This table is in turn superseded by D-274 below [corrected 2026-12-12].

### D-274 ([orchestrator], 2026-12-12, amends D-269): the nine before the burst colour, at most one extreme colour

- Cause (verified in `rolesFor`): the burst colour was chosen BEFORE the nine, and the nine's pool then had to stand 15 / 8
  from it as well as 20 / 10 from the flag; on teal that removed yellow, olive, green and brown, leaving the nine to blues,
  purples and pinks.
- Rule 1, now: the nine are chosen before the burst colour. Because the burst colour must still stand 15 / 8 from each of
  the nine (and from ink, window, hover, flag and simulations), the nine are searched once for each of the 12 burst colours
  that meet those other floors (farthest first, at least 6 apart), and the pair whose nine have the largest closest pair
  wins. `roleMeasures.nineWithoutBurstFloor` is the nine's closest pair with no burst constraint at all (the bound).
- Rule 2 as applied: among the nine at most ONE colour darker than OKLab L 0.40 on a light ground (lighter than 0.85 on a
  dark one) (`EXTREME`, `roleMeasures.extreme`). The ruling allowed two; with two, the search put the two dark colours
  side by side in hue -- forest navy #180B96 against plum #310E4D (14.1 / 12.9, both L < 0.33), teal #670E78 against
  #2D025E (14.0 / 7.7) -- the very pairs seen on Processing's probe: OKLab overstates how far apart two near-black colours
  look as small dots and thin lines. With one, no pair of near-black colours can exist. Cost, closest pair of the nine
  (two allowed -> one allowed): forest 14.1 / 7.2 -> 13.2 / 7.4, teal 14.0 / 7.2 -> 13.7 / 7.0, rose and olive unchanged or
  better (they had at most one already).
- Target among the nine 15 / 8, floor 11 / 6; S1 to S4 the best-separated four. Every other floor of D-269 stands. The
  identities do not depend on this order (their pool depends only on the flag, the simulations' colour and its ramp, and the
  inks): unchanged.
- The check fails below each floor, on rule 2, and if the burst colour is under 15 / 8 from any of the nine or from ink,
  window, hover, flag or simulations.

| Palette | Version | nine, closest pair | nine vs inks | nine vs grounds | flag vs nine | burst vs nine | S1-S4 among themselves |
|---|---|---|---|---|---|---|---|
| forest | baf210f | 13.9 / 8.2 | 15.5 / 8.7 | 31.6 / 26.5 | 20.1 / 10.1 | 15.1 / 9.1 (all theirs) | 17.1 / 16.8 |
| forest | D-274 | 13.2 / 7.4 | 15.5 / 8.5 | 32.2 / 26.6 | 20.4 / 10.1 | 15.1 / 14 | 21.7 / 11.8 |
| teal | baf210f | 12.5 / 6.7 | 16.4 / 9.6 | 31.6 / 26.8 | 20 / 18 | 16.1 / 10.6 (all theirs) | 21 / 13.6 |
| teal | D-274 | 13.7 / 7 | 16.4 / 10.8 | 32.1 / 26.8 | 20 / 10.3 | 15.1 / 8.2 | 20.3 / 10.9 |
| rose | baf210f | 15.9 / 9.2 | 15.5 / 8.3 | 32.5 / 28.8 | 21.9 / 10.9 | 15.5 / 8.8 (all theirs) | 19.6 / 9.6 |
| rose | D-274 | 16.7 / 9 | 16.4 / 8.2 | 37.5 / 32.9 | 20 / 10.5 | 16.3 / 9.6 | 24.3 / 10.7 |
| olive | baf210f | 16.1 / 8.5 | 15.9 / 8.2 | 32.7 / 25.5 | 20.1 / 10.4 | 18.6 / 8.6 (all theirs) | 18.3 / 17.6 |
| olive | D-274 | 15.9 / 8.7 | 15.9 / 8.2 | 33 / 26.5 | 21.3 / 10.2 | 17.3 / 9.6 | 17.4 / 9.5 |

(normal / worst colour-vision deficiency, OKLab x 100; for baf210f "burst vs nine" is the burst against all its roles.)

The nine and the burst colour (D-274):
- forest: S1 #F45693, S2 #9B6EFA, S3 #342EB3, S4 #7C9217, S5 #4F99BC, S6 #B139AB, S7 #310E4D, S8 #6F3486, S9 #1463DC; bursts #560703
- teal: S1 #74177B, S2 #99933A, S3 #9B6EFA, S4 #F1579E, S5 #079279, S6 #6F90C6, S7 #AB3DB3, S8 #2D025E, S9 #315FDD; bursts #0C2CAA
- rose: S1 #EC4B7F, S2 #EEEF08, S3 #738800, S4 #9172FE, S5 #F281F9, S6 #934B98, S7 #5CE4B1, S8 #0559D2, S9 #3595A4; bursts #8C5331
- olive: S1 #1B6C8C, S2 #EEEF08, S3 #0C84FA, S4 #8840C6, S5 #04A3AA, S6 #BC1E72, S7 #AA9AFC, S8 #1EDFF9, S9 #6FDB55; bursts #7E5D1D

The demo has a preset "Nine subregions" (probe with nine subregions and a panel "Subregion rates" with nine 1.5 px lines);
`demo/render/sc_palettes.json` renders it on the four palettes at 1440 x 900.

### Markup: a mark in a mark, one level [corrected 2026-12-22: before, marks did not nest]

`_{...}` and `^{...}` may hold marks, ONE level: `m^{k_{j}}`, `ℝ^{n_{ops} Σ_{s} w_{s}}`. Rendered in every place the kit writes
marked text: the information panel (all its parts), the explanations of parameters and cards, the legends, the tours' coach
card (kit markup, `@SEG@`, `kit_build.seg(list, var)` for a page's own); `kitInfoButton`'s paragraphs, `kitPopover`'s title and
`kitTourRunner`'s card (`kitRich`); axis titles and an exported picture's legend (`D.rich` on a canvas). Names read aloud or
shown on hover take `kitPlain`.

| | text | mark | mark in a mark | moved from its own line |
|---|---|---|---|---|
| information, explanations, coach, popover title | 12.5 px | 0.72: 9 px | 0.82 of it: 7.4 px | by the browser (sub, super), line height 0 |
| legend | 11.5 px | 8.3 px | 6.8 px | the same |
| canvas (axis titles 10.5 px) | 10.5 px | 0.75: 7.9 px | 0.82 of it: 6.5 px | 0.25 of the size of the line it leaves, down; 0.35 up |

Measured in headless Chrome on the shared explanations `depth_exponent`, `embedding_size`, `head_fusion`, `members` (Expert): every
line keeps its 18.75 px, no word's ink meets another's, the smallest gap between two lines' ink is 0.25 px (`head_fusion`), nothing is
clipped. A mark THREE deep is read flat, and `kit_check.markup` fails on it, naming the layout key
(`params[id].explain.formal`, `panels[id].info.what.plain`, `panels[id].legend()[i].name`, ...); `kit_check.nested(text)` tells for
a page's own texts, `kit_check.markDepth(text)` how deep.
`kitSegs(text)` gives `{t, pl, sub, sup, h, kids}`: a page with markup of its own that writes only `t` shows such a mark flat (`kj`);
one that writes `h`, then `kids`, shows it whole.

### D-277 ([orchestrator], 2026-12-12): the burst colour against the accent, the time ramp and the grounds

- Cause (verified in `rolesFor`): the burst colour's floors named ink, window, hover, flag, simulations and the nine, but not
  the palette's accent (which draws activity lines), the strong end of the time ramp (`C.seq(1)`, what draws a trajectory),
  nor the grounds; on rose and olive the farthest candidate was a dark brown near the trajectory and barely visible on the
  dark ground.
- Now the burst colour is chosen LAST, against the nine as they stand (the nine and the identities are exactly those of
  225759f in every palette): at least 15 / 8 from ink, window, hover, flag, simulations, the accent, the time ramp's strong
  end (`seq1`'s last step) and each of the nine, and at least 30 (normal vision) from the panel's and the page's ground
  (`BURST_GROUND`); the farthest such candidate. Every palette has one (`roleMeasures.burstMeetsAll`). The check fails below
  each of these floors.

| Palette | burst (225759f) | burst (D-277) | vs accent | vs ramp end | vs grounds | vs the nine |
|---|---|---|---|---|---|---|
| forest | #560703 | #720500 | 19.9 / 11.9 | 20 / 9.9 | 62 (panel 64.5, page 62) | 19.2 / 15 |
| teal | #0C2CAA | #0C2CAA | 22 / 19 | 21 / 20 | 61.3 (panel 63.5, page 61.3) | 15.1 / 8.2 |
| rose | #8C5331 | #944E21 | 34 / 33.4 | 40.6 / 39.9 | 33.7 (panel 33.7, page 51.3) | 17 / 8.8 |
| olive | #7E5D1D | #9B5824 | 16.9 / 12.6 | 38.5 / 36.8 | 36.4 (panel 36.4, page 54) | 17.4 / 9.5 |

The demo's preset "Bursts" (panel "Bursts on the activity": bursts as bands at 35 % opacity and as points on a line in the
accent and on a line in the time colour) renders on the four palettes in `demo/render/sc_palettes.json`. Seen there: on the
dark palettes (rose, olive) the burst colour itself is a medium brown-orange, 33.7 / 36.4 from the panel's ground, and a band
drawn at 35 % opacity over that ground stays faint: the ground floor applies to the solid colour, not to a translucent band.


## Added 2026-12-13 (11): an asynchronous step (risk test A for block 96, D-280)

A step may declare `run(ctx)`, returning a promise (or a value). When it does, the kit awaits it instead of simulating `ms`;
a step without `run` behaves exactly as before (a frame that declares none is unchanged: checked).

| Item | Behaviour |
|---|---|
| `ctx` | `{step, params, data, results, subject, example, progress(frac, note), onCancel(fn)}`: `params` is a COPY taken when the step starts; `results` this subject's results so far (earlier steps of the same run included). |
| resolve | the value is stored as `compute`'s result would be, with the parameters of the step's START; the next step of the run starts. |
| reject | with an Error or `{name, line, what}`: the step is Failed (stepper and the panels it fills, reason shown), the run stops, later steps never start; Run again clears the failure. |
| progress | `ctx.progress(frac, note)` sets the running step's fraction, note and elapsed time. |
| cancel | while an asynchronous step runs the Run card shows **Cancel**: the host is told through `onCancel`, nothing of that step is recorded, steps already done stay done; an answer arriving after Cancel is ignored. |
| a parameter changed during a step | the step records the values it started with, so it is out of date after; a later step of the same run starts with the new value. |
| a second Run during a run | REFUSED (Run disabled, "A run is in progress: cancel it to start another"): a queued run would start from parameters the user may still be changing, and its first steps would only redo what the running ones are about to deliver; refusing keeps one run, one set of records. |
| refusal before start | unchanged: a Problem of severity `refuse` disables Run. |
| HPC route | unchanged: Run writes the job; Load results as before. |

The demo `KitDemoAsync.dc.html` (`gen_demo.py`, data `asyncDemo`) runs "Summaries" and "Embedding" through a fake host (ten
ticks of progress over 2.4 s each, cancel honoured, `asyncDemo.fail` names a step to reject); `demo/render/sc_async.json`
renders it at rest, during the first and the second step, done, and cancelled. `kit_check.asyncRun` checks resolve,
reject, cancel, a parameter changed during a step, a second Run, and the HPC route, with deferred promises.

The host's interface (for SPEC.md, block 96): `kitHost` gives each step `run(ctx) -> Promise<result>`:
- inputs: `ctx.step` (the step id), `ctx.params` (the configuration values by parameter id, as at the step's start),
  `ctx.subject` (the recording id or null), `ctx.results` (earlier results by step id), `ctx.example`;
- output: the result record the layout's drawings read (`S.results[step]`), the same shape the step's `compute` returns;
- progress: `ctx.progress(frac in [0, 1], note)` as the engine reports it;
- errors: reject with `{name, line, what}` (a refusal of the engine: `name` the short title, `line` one line, `what` the
  explanation); any other rejection is shown as "The step failed" with its message;
- cancel: `ctx.onCancel(fn)`: `fn` must stop the server job; the kit ignores anything the promise delivers afterwards.

## Added 2026-12-13 (12): the coach card placed with its measured height; the Run card's row

- `kitCoachPlace(ring, vw, vh, top, ch)`: `ch` is the card's MEASURED height (its content's `scrollHeight`, at most the
  300 px the card may take); the sides are tried in the same order (right, left, below, above) and the first where a card
  of that height does not cover the target wins; when none is free, the side that covers the least of the target's area.
  The kit's tours measure the card after every render and place it again on resize; `kitTourRunner` measures the card once
  its content is in. Without a measurement (`ch` 0) it places as a 300 px card, as before. Returns `{x, y, w, h, used,
  side, cover}`. Which tour screens can change: a step whose card is shorter than 300 px and whose target left no side
  free for a 300 px card -- the card now stands beside or above the target instead of over it; every other step is placed
  exactly as before.
- The Run card's row stays on one line when Cancel shows (`kt-runrow`: Cancel small, "Steps and parameters" shrinks).

## Added 2026-12-22 (13): the host's seam (H1 to H13), and five parts for a page that is not a layout

### The seam (block 96, SPEC 96.2; H10 to H13 added on the host's implementer's findings)

In the application a page is the frame's own script with one more name in its scope, `KIT_HOST` (`new Function('DCLogic',
'KIT_HOST', code)`). In a frame the name does not exist, and `typeof KIT_HOST === 'undefined'` is the kit's test (`_hs()`):
without a host nothing below is reached and every frame is the frame it was. Every member is OPTIONAL: one that is missing
leaves that part as it is in a frame.

| # | Member of `KIT_HOST`, or method of the component | What the kit does |
|---|---|---|
| H1 | `initial() -> {params, results, ran, layer, explain, motion, pal, route, subj, time, view}` | the state the page opens with; every key optional; the forms are those of the table below |
| H2 | `setParam(id, v) -> promise`, `reset(ids) -> promise` | (in Results a refusal shows in the bar's slot: (28), 33) told of every change (slider, chip, typed value, `kit.setParam`, a Problem's fix), after the kit's own check of kind and range. The value shows at once. A rejection `{name, line, what, id}` puts back the last value the host accepted and shows `line` in the row (`kt-perr`); `id` says which row of a Reset, else each of them. Only the last change of a parameter speaks |
| H3 | `state(step, subject) -> {state: 'done', 'stale' or 'not_run', reasons: [text]} or null` | `_done`, `_stale`, the stepper, the checklist and the panels' status use it; `reasons` are the status' words when no parameter of the page explains it. A parameter that differs from `ran[...].params` is stale at once, whatever the answer; a parameter the record does not hold is left to the answer. `done` or `stale` without a result in the page: the panel shows Computing until the host puts it in. `null`: the kit's own rule |
| H4 | `openEnd(row) -> text`; a row's `range` with `null` at an end (or `range: null`); a row's `none_at` | an open end: no slider, the typed field with the note beside it ("no upper limit" without a host), nothing clamped to it or refused against it. `none_at`: that value is accepted wherever the range lies, reads "none" (or its option's label), and `null` reads as it. A row with `default: null` takes `null`: an empty field, the note as its value |
| H5 | `writeJob(steps) -> promise {text, folder, id}`, `loadResults(steps) -> promise` | "The cluster": Run and "Load results", with the busy chip, no Cancel. The Run panel shows the text, the folder and "Copy this folder to the cluster", and says so when the steps or parameters changed since. `loadResults` resolves with what `kitPatch` takes and an optional `line` (what was kept), or with `null` (no folder chosen: nothing changes). A rejection is the failure of (11), on the step `e.step` or the first one, and in the Run panel |
| H6 | `kitFigure(panelId, {w: 960, h: 600, scale: 2, surface}) -> canvas` | the panel's own drawing (`_paint`, the page's) in the view it is shown in, opaque on `surface` (the palette's), without selection, hover or playback, and under it its legend with the field's colour bar. `canvas.kitPicture` `{x, y, w, h}` and `canvas.kitLegend` say where they are (CSS px). A panel that scrolls is drawn whole, so taller than `h`. `null` when the step has no result; a drawing that fails throws |
| H7 | `changed(key, value)` | the keys and forms of H1 except `params`, `results`, `ran`: `layer`, `explain`, `motion`, `pal`, `route`, `subj` at once; `time` and `view` 250 ms after their last change, and when the page is left. What `initial` or `kitPatch` set is not told back |
| H8 | `kitPatch({results, ran, params, layer, explain, motion, pal, route, subj, time, view, fail, jobEnded})` | the host puts in what it read; only what is named changes; `kitPatch({})` draws again (after `state` or the problems changed) |
| H9 | `cancelLine` (text or function) | shown in the Run card after Cancel, until it is empty (then `kitPatch({})`) or `kitPatch({jobEnded: true})` |
| H10 | `kitPatch({running: {step, subject, frac, note, elapsed, cancel}})`, or `running` in `initial()` | a run this page did not start is shown as one of its own: dot, panels, progress, Run disabled, Cancel (when `cancel` is given: it is called, and H9's line shows). The same step again brings its progress; what is not named stays. It ends when the step's result or `fail` is put in, with `jobEnded`, or with `running: null` (which also drops one that waits). While another run is shown, the page's own or an adopted one, it WAITS: the last one told is kept and shows when the first has ended. The page's own run told back is ignored, and so is a cancelled one until it has ended |
| H11 | `routeLines` (`{local, hpc}`, each optional, or a function) | the Run panel's line for a route; with two views, the title of its 'where' button ((28), 34). A member of the host and not a key of `initial()`: it is the page's wording, not a state, so it is neither patched nor told back |
| H12 | `stored` (`{configuration key: value}`, a list of keys, or a function) | the value is the user's own. The kit had one mark: the filled dot beside the name, "differs from the default". Kept; added: the same dot as a RING when the user's own value equals the default, "Your own value" in the title, here and on the Configuration page. A row has no menu, so "Reset to default" is a small button after the name, there only for such a value; it calls `reset([id])` (H2). "Reset to defaults" is enabled by such a value too |
| H13 | (nothing to give) | with a host, a step that is done or stale has its dot and counts in the status bar though this page never ran it; unticked, it has none, as before |

| Key | Form |
|---|---|
| `results` | `{subject: {step: value}}`, `value` what `compute` returns; `null` takes it away. `_` is the subject of a layout without a chooser |
| `ran` | `{subject: {step: {params, route, at, when, ex}}}`: `params` in the kit's values (what the rows show); `at` orders the runs (given in run order without it) and, given in ms since the epoch, is the time shown; `when` [ms] the time of a run of the page's own, written by the page and shown before `at` ((28), 32) |
| `params` | `{id: value}`; a change of the user's that is on its way to the host is not overwritten |
| `time` | `{subject: [a, b]}` |
| `view` | `{arr, slots, sizes, ext, preset, rmW, rmFold, cardH, dims, cams, more, speed, runSel}`: the arrangement, dimensions, cameras, "more" values and checklist |
| `fail` | `{step: {name, line, what}}`, `null` clears it |

What the host must hold to: `state` is asked many times in one drawing, so it answers from memory; it returns `null` for a step
from the moment its run starts until the files have been asked again (an old answer would show the new result as stale). The
layout's `kit` has `kit.patch` and `kit.figure`, the same two methods. The kit draws no other LAYOUT's run (H10
is for this layout's steps): a Problem of severity `refuse` disables Run.

The demo `KitDemoHost.dc.html` (`demo/demo_host.js`, timers in place of a server; `demo/render/sc_host.json`) shows a saved
result arriving, a refused slider, an open end, `none_at`, Cancel with its line, a job written, a load refused, three pictures.
`kit_check.host(F)` checks H1 to H13 with deferred promises on any layout's frame, and is not part of `all`; `kit_check.load(path,
{host})` runs `all` with a host.

### Five parts for a page that is not a layout (each optional; `kit_check.pageParts`)

| # | Part | Use |
|---|---|---|
| 1 | `kitLayoutsMenu(button, {current, host, onOpen, onClose})` -> `{open, close, isOpen}` | the "Layouts" menu under any button of the page's own bar; `kitTopbar` uses the same one |
| 2 | `kitSettingsMenu(doc, {..., onOpen(btn), onClose(btn), buttonClass, button})` | the callbacks after the menu opened and closed, however it was; `buttonClass` replaces the kit's classes on its button; `button`, an element of the page, is the button as it is |
| 3 | `kitFormat()` -> `{decimals, fmt, fmtx}` (in `kit_parts.js`, so in `parts_js()`) | the ONE formatter; `kitDraw()` takes it from there. `fmtx.num(v, dec, sep)`: `sep` true puts a thin space between thousands, a text that text |
| 4 | `kitPopover`, `kitInfoButton`: `title` with `_{}` and `^{}` | set as sub and sup, read plainly in the accessible name. A mark in a mark is written too; `kit_check.nested(text)` finds one three deep |
| 5 | `kitStatusIcon(doc, 'listed')`, `kitStatusIcon(doc, 'notlisted')` | a row that names a source. Not states of a run: their names are `names.json`'s `row_states: {listed, notlisted}`; until it holds them, the kit's "Listed" and "Not listed yet" |

## Added 2026-12-22 (14): what the application's pages need (K-a to K-h)

Each is a key of the layout, optional; a layout that names none is drawn as before. A function gets the state `S0` (`params`,
`results`, `route`, `subject`), or `S` where the table says so. `kit` is the object of `kitLayout(kit)`: after a value of the
layout's own has changed, `kit.patch({})` (13) draws again.

| # | Key | What the kit does |
|---|---|---|
| K-a | `list: true` on a panel's `more` option (its `options` may then be a function), or a card's row `{id, name, list: true, options, value, set(v)}`; an option is `{v, label, group, dis, title}` | one button that names the current choice; the list opens under it, grouped, the current one checked, with a search field from 11 options on (every word typed must be in the name or its group). Down, Up, Page Down, Page Up, Enter, Escape (Home and End too where there is no field); an option with `dis` is passed over, `title` says why. `{more: 'panel.option'}` puts the panel's choice on a card, the same value. Ids `pick-more-<panel>-<option>`, `pick-card-<card>-<row>`, with `-in` (the field) and `-list` |
| K-b | `panel.pending(S)` -> `null`, `{wait: true or text}`, or `{none: reason, link: {label, href}}` | asked whatever the step's state, so also when it is done or the panel has `feeds`. `wait`: the Computing chip, over the last picture if there is one. `none`: the empty ring with the reason under it, IN the picture, for a panel with `draw` and one with `view` alike; no legend, no result to export (`kitFigure` gives `null`). It is the one sentence a picture may hold (against GD2's letter; the orchestrator's ruling for block 100). The status is the ring of "not run", named "Nothing yet" when the panel's step is done or it has none (never "blocked"), its popover has the reason and the link (`status-link`); the picture's accessible name has it too. On hover only where it does not fit |
| K-c | `step.unavailable`: a reason, or a function of `S0` that returns one or `null` | on both routes the step has the muted "blocked" dot in the stepper, its checkbox is off and cannot be ticked, its panel is grey with the reason in the picture (K-b), and the reason is in the Run panel, the dot's label and the panel's status. Run, "Run all again" and a job leave it out, and so the steps that need it ("Waits for “Name”: reason"). A result it already has is still shown. The status bar's count is of the steps that can run |
| K-d | `step.line(S0)` -> text, or `{text, busy, buttons: [{id, label, do(kit), dis, title}]}` | a line under the step in the Run panel (`step-line-<step>`), with its buttons (`step-act-<step>-<id>`); `busy` shows Computing and disables them |
| K-e | a card's row `{buttons: [{id, label, do(kit), dis(S), title, primary}], name}` | buttons on a card (`cardbtn-<card>-<id>`); `title` says why one is disabled |
| K-f | `NaN`, `null` or `undefined` in `Dr.matrix`'s values; `undefinedText` | the cell is empty, with a hairline round it and no colour; hover says "not resolved" (or `undefinedText`). The colour range is the layout's `lo` and `hi`: leave such cells out when computing it |
| K-g | `stepGroups[].note`: text, or a function of `S0` | beside the group's name in the stepper and in the Run panel. `kitStepper` takes `groupNote` and `off` (K-c) for a page that is not a layout |
| K-h | `model: null`, or no `model` | a layout that works on no model: no name in the top bar, no note about parameter names on the Configuration page; `S.model` is `{name: '', parameters: []}`. `kit_check` then also asks that no rail page is of the kind `model` and no top-bar item is `model-name` |

The demo `KitDemoNeeds.dc.html` (`demo/demo_needs.js`, preset "Needs"; `demo/render/sc_needs.json`) has each once.
`kit_check.pageNeeds(F)` checks K-a to K-h on any layout's frame and, like `host`, is not part of `all`; `all` leaves a step that
is unavailable out of what it expects of a run.

## Added 2026-12-23 (15): what the five page blocks found (the third commit of wave P)

`kit_check.pageFaults(F)` (a promise) checks 1 to 5 on any layout's frame; like `host` and `pageNeeds` it is not part of `all`. The three
expect a page where Run can start the first step: a layout whose steps wait for one that Run never starts gives itself without that step
(`diag_check.js`; `host` compiles the component again, so `F.compile` is wrapped too), and awaits `host` and `pageFaults`. They now also hold
on a layout with a `run` that is a getter, or with step lines, group notes and options that are off of its own. The demo: `KitDemoNeeds.dc.html` with `demo/render/sc_faults.json`.

| # | What | Key and behaviour |
|---|---|---|
| 1 | a Problem's details | FAULT: `aria-expanded` and an `sc-if` read one value, the text ‘true’ or ‘false’, and the text ‘false’ counts as true. `rpProbs[].open` is now a boolean and `exp` the text. In the kit the text form is for `aria-` attributes only, never for an `sc-if` |
| 2 | a failed step in the Run panel | its line reads "Failed: name: line" in the flag's colour, `what` on hover; it comes before "stale" and "needed by". "Load results" without a host performs the `run` of a step that declares one, and ends with its result or its failure (the steps after a failed one have none). With a host, `loadResults` may resolve with `fail: {step: {name, line, what}}` beside the results (the form of `kitPatch`): the Run panel stays open and shows it |
| 3 | an option that is off | `dis: true`, or a function of `S0`, on an option of a parameter (choice or number), with `title`, the reason: the chip is grey, the reason is on hover and in the row ("Label: reason"). A value typed, set by a Problem's fix or by the host is not stopped: a layout that must refuse it says so in `problems` |
| 4 | `Dr.ecdf` | the sorted values of the last 32 series are kept and found again by their values (a new array with the same values is found, a change in place is seen). The same drawing calls as before; the ends of the axis no longer fail on very long series (300,000 values in all threw) |
| 5 | a field in 1D | the strip under the curves has no colour where the field has no value |
| 6 | `kit_check.host`, H6 | a panel whose `pending` gives `none` has no picture and is not asked for one |
| 7 | overlays and the audit | the three pictures are right, and three rules of `prototype/render/audit.js` were corrected, each with its reason beside it: text under its own scroller’s opaque sticky header, when it can be scrolled clear; text on an opaque plate of its own over a canvas word; which of two texts is on top when the point falls beside the letters. `demo/audit_rules.js` holds each rule with a twin that must still be reported |
| 8 | a step's `short` | at most 24 characters (was 18). Measured in the stepper: "Conditional correlations" is 135 px; at the menu's own width (288 px) it is whole in every state (141 px beside "12 min 30 s"); at the narrowest (240 px) it is whole too, except while the step runs, when it ends in an ellipsis beside the time, the full name on hover. A wrapped name would break the 22 px rows the line and the dots are placed by |

## Added 2026-12-27 (16): two views of one layout, Settings and Results (D-327 to D-329, SPEC 106.1)

A layout opts in with one field; a layout without it is drawn as before (the four one-view layouts: no pixel changed). In **Settings** every
parameter is chosen and a run is started; **Results** is for looking. The first layout: Processing. The demo: `KitDemoViews.dc.html`
(`demo/demo_views.js`).

```js
views: { stages: [{ id: 'pre', name: 'Preprocessing', steps: ['filt', 'ref', 'det', 'win'], intro: 'One or two sentences.',
                    check: 'check', next: 'an', guide: 'What to look at here, and what to do then.' }, ...] }
```

| Field | Meaning |
|---|---|
| `steps` | the stages cut the layout's `steps` into consecutive parts, in the chain's order; each is run on its own |
| `intro` | what the stage computes, in one or two plain sentences: behind the info button of the stage's name |
| `check` (optional) | the preset "Open the results" leads to; it is offered in every layer. Without it the stage has nothing to look at (block 107c): once computed its button reads "Done" and is off, the main button is the next stage's, and no guide line is tied to it |
| `next` | the stage that follows, or `null` |
| `run` (optional) | the words of the stage's Run button, 28 characters at most, for a stage whose name is not a verb's object: `run: 'Form the windows'` (21) |
| `guide` (optional) | one short sentence (ten words at most) over that preset while the next stage has no result, beside the button "Go to <next>"; without it "Look at these results." |

**The phase.** `kit.state().phase` is `'settings'` or `'results'` (`null` for a layout with one view). `kit.setPhase(p, {stage, param,
preset})` switches; in Settings it scrolls to the stage or the parameter and puts the focus there. At opening: Results when a step has a
result (H1, H3), else Settings; settled once, so a run that ends or a result that arrives never switches. The generator's prop `phase`
(`settings`, `results`; anything else: the rule), `initial().phase` and `kitPatch({phase})` decide otherwise. It is saved with "My arrangement"
and told to the host in `view` (H7); a `phase` inside `view` is not used at opening. It is never in the configuration (GD7).

**Settings.** A board, described in (17) [corrected 2026-12-28: before, a page with every explanation written out].
- A ticked step runs, also when it is done. Not run and out of date are ticked by default; a choice is forgotten once the step has run.
- Only the stage's OWN problems stop its run. A stage whose steps need an earlier one says which.
- The time is `step.expected` [s] (new, optional: a number, or a function of S0; `null`: not known), else `ms` for a step without `run`; if one
  is not known, none is shown, nor for a job.
- Cancel is there for every run, simulated ones too.
- With a host: `writeJob`, `loadResults`, `cancelLine`, `stored`, `step.line` and the group's note (K-g) stand in the stage.

**Results.** The Run card and the Run panel are not there: "Computed with" has a line per stage (state icon, name, time; the rest in its tooltip; a stage that waits for another has the hollow "not run" mark), which leads to
its settings. The sliders button lists the values the picture was computed with (`S.ran`), each with "Change in Settings". A panel whose `step` has no result says
so in its place, with "Go to Settings" (a panel with `feeds` still draws its data). Results older than the settings: a bar with a count, "Change settings" and
"Put the settings back"; what changed, and a tool's `then`, stand behind its info button (`bar-info`, `bar-list`). [corrected 2026-12-29: before, written out on the bar]

**A tool that changes a setting** declares it: `sets: 'paramId'` (or a list) on a panel's tool, on a button of a popover's `actions` block or on
the probe's `actions`. On a panel it is drawn as a button with its words in a row under the picture, not as an icon in the head; the row is
left out where the panel is lower than 230 px (expanded, or in a taller place, it is there). Such a tool may have `title`, `dis(S)`, `then` (a text or a function of S: what the next run does with the change, the
bar's list) or `proposed: true` (shown, marked, never enabled). `kit.setParam` from any other callback is REFUSED in Results and recorded
as a callback error.

**Words.** Every layout, with one view or two, says "Out of date", "The cluster" (the choice) and "A job for the cluster" (a run's place) [corrected 2026-12-29, D7: before,
one-view layouts said "Stale" and "The HPC"]. In a layout with two views the button of the menu with layer and palette shows its icon alone, since "Settings" is the view.

**The probe** (`kit.probe().draw(ctx, r, S, {values: {v: {electrode: number or null}, name, unit, dec}})`, any layout): each cell in its value's colour with
the colour bar beside the probe; without `values`, as before.

**Tours.** A step's `open` may hold `phase`, and with it `param` (17): the step that holds the parameter is opened. Ids: `view-switch`, `phase-settings`,
`phase-results`, `card-with`, `change-settings-<stage>`, `guide-line`, `changed-bar`, `bar-back`, `acts-<panel>`, `tool-<panel>-<tool>`; those of Settings: (17).

**Checks.** `kit_check.views(F)` (a promise; not part of `all`). `F.mk` opens a two-view layout in Results, where the panels are, unless `phase` is given;
`all` then asks of "Computed with" what it asks of the Run card, and leaves the Run panel's markup, the job's text and the tick of a step
to `views`; `host`, `pageNeeds` and `pageFaults` look at Settings for what the Run card and panel show.

## Added 2026-12-28 (17): the Settings view is a board (D-333, SPEC 106.4)

It replaces the Settings view of (16) and the three versions tried in between (106.3; their files are gone). The stages, the phase, the
switch, the Results view and `sets` tools are those of (16).

**What it shows.** The steps of a stage are rows on a vertical line and the stage's button stands at its end; the stages' headers are the steps of one straight horizontal track
(27) [corrected 2026-12-30: before, a line led from the button to the next stage's first step]. At rest there are names, values, units and buttons; an explanation opens from an info button.

- **The line and the circles are the state.** A step's circle is hollow (not run), has the kit's spinner around it (running), is filled with a check
  (done), or carries the refresh mark (out of date) or the warning mark (failed, or a problem that prevents the run caused by one of its
  settings). The line is filled down to the first step that is not done; under a running step it follows the step's progress. The lock on
  a stage opens and fades when that stage can run (18) (27).
- **One main button**, filled with the accent: the next thing to do (`_bdNextDo`) [corrected 2026-12-29, block 107b]. In this order: the first stage that is out of
  date, "Run again"; a stage with a failed step, or whose job is written ("Load results"); "Open the results" of the stage computed last, until its results were
  looked at; then "Run" (for the cluster "Write the job") of the first stage not computed that can run; with everything computed, "Open the results" of the last
  stage. None while a stage runs (its button is Cancel, with the progress along its lower edge) or while a problem prevents the run (the button then opens the
  Problems). The button of a stage is one element, so the focus stays on it; a press within 400 ms of the start does not cancel.
  Looked at: "Open the results" was pressed, or Results stood on that stage's `check` preset, since the stage was computed. It is kept with the view's state (`opened`:
  in "My arrangement" and in what the host is told, never in the configuration) and forgotten when a step of the stage is computed again.
- **A step opens in place**, one per stage; a step with nothing to set opens its info. A number has minus and plus (to the next suggested value, else by
  `step`), a choice is a segmented control. The suggested values show under the setting that has the focus. A press moves nothing until the pointer is up.
- **The popover** (`bd.pop`): a parameter (its explanation, plain, and formal from Standard; default; range; key from Expert), a step (`about`, state, its fixed
  parameters with the reason, the parameters it shares, each a way to its control), a stage (`intro`, state), the changed settings with "Reset all", the steps to run
  (with `step.line`), the Problems, the job.
- **Keys**: up and down between the rows of a stage, left and right between the stages, Enter or Space opens, Escape closes the popover, then the step.
- Under 900 px of width the stages stand one under the other.

**What a layout may give**, each optional: `step.icon` (a line path on 20 x 20; a generic one if missing), `step.about` (one sentence), `step.brief(P)`
(`[{t, ids}]`: the step's values in one line; its first three parameters' values if missing) and `params[].short` (a name for the row; the full name is in the popover).

**Ids**: `set-top`, `set-where`, `route-local`, `route-hpc`, `set-changed`, `stage-<stage>`, `stage-head-<stage>`, `i-stage-<stage>`, `set-step-<step>`, `row-<step>`,
`i-step-<step>`, `par-<parameter>`, `i-par-<parameter>`, `minus-`, `plus-` and `par-default-<parameter>`, `opt-<parameter>-<n>`, `stage-foot-<stage>`, `run-`, `write-`,
`load-`, `cancel-` and `open-results-<stage>` (the main button's id follows what it does: a tour that must find it in any state targets `stage-foot-<stage>`),
`stage-steps-<stage>`, `badge-<stage>`, `job-open-<stage>`, `lock-<stage>`; in the popover `set-pop`, `set-reset-all`, `step-<step>`, `also-<step>-<parameter>`.

## Added 2026-12-29 (18): the board for one to four stages (D-337, SPEC block 107)

`views.stages` has one to four stages. One: a lane in the middle. Two and three: side by side. Four: one row where there is room, else two rows of two
(27) [corrected 2026-12-30: before, always two rows, joined by a path that turned]. Under 900 px of the view's width the stages stand one under the other.

- **A stage can run when every step that its own steps need, through the whole chain of `needs`, and that lies outside it is done** [corrected 2026-12-29, block 107b: before, when every
  stage before it was computed]. Until then it is dim and has a lock. A stage none of whose steps is available is passed over by the main button
  and by the guide line of Results (block 107c).
- **A stage whose steps all have `route: 'hpc'`** is a job whatever is chosen for the others: "Write the job", then "Load results". A stage with some such steps runs the
  others here.
- In a lane under 440 px the stage's quiet buttons stand under its main one; at 400 px or less a setting's control stands under its name [corrected 2026-12-30: 360 before; between the two its info button fell on a line of its own]. A value too long for
  the lane stands under its name in any lane.
- An open step takes only the height that leaves its stage's button in the view; beyond it its settings scroll inside [corrected 2026-12-29, item 17: how the other rows give it room is in (20);
  before, the button stood over the rows]. Its settings are never fewer than fit in 110 px, or the rows scroll.

**A step that a card fills: `step.card`** (optional; the id of one of the layout's `cards`). For a step that no run fills (`unavailable`), such as Network diagnostics' held-out set: the
card's rows stand in the open step, and while the step has no result and nothing else in its stage can run, the stage's button is the card's first button that can be pressed. The card
stays in the menu of Results, to read only (23) [corrected 2026-12-30: before, with its buttons]. `kit_check.stepCard(F)` checks it; `all`, `host`, `pageNeeds` and `pageFaults` fill such a step first (20).

**An empty list that means something: `params[].empty`** (optional; a short text, for `kind: 'ids'`). Where `[]` means "all", as for a list of electrodes: the kit prints that text for the
empty list instead of "none" or "0 electrodes", and a change gives the old and the new value ("every active electrode", then "114 electrodes") instead of "114 added".

The demo: `KitDemoStages1`, `3` (its third stage needs the first only), `4`, `KitDemoStagesCard` and `KitDemoStagesHeld.dc.html` (`demo/demo_stages.js`). `kit_check.views` asserts each number of stages.

## Added 2026-12-29 (19): a card of one panel, a navigator where no other is (block 107c)

Both optional; without them nothing changes. The demo: `KitDemoViews.dc.html` (`demo/demo_views.js`).

- `cards[].panel: '<panel id>'`, or a list: the card stands in the right column only while one of those panels is shown (placed by a preset or by hand, or expanded). A tour step whose target is
  such a card needs an `open.preset` that places its panel. In an open step (`step.card`) the card's rows stand in any case.
- `panels[].nav: 'alone'`: the time navigator stands under this panel only while no other panel shown has one; of several such panels, under the first. The panel's smallest height and
  the height of its picture follow. It is the full navigator where the layout's `time.play` is set, the compact one elsewhere, as for any panel.
- A stage's name in its button is lowered ("Run analysis"), an acronym is not ("Run NPE"): `kitLowerFirst` in `kit_parts.js`.

**`kit_check.views` on any first stage** (block 107c). It follows the first stage that has a setting and a step to run; what stands before that stage is put there first (a step a card fills, by the card's first
button). For results that are out of date it takes the first setting whose other value the layout accepts. A part that a layout cannot have is left out, and a printed line says which ("views: left out, ...").
`host` expands a panel that is not placed before it opens its values.

## Added 2026-12-29 (20): a stage of many steps, narrow heads, the way through the stages (block 107c, items 17 to 21)

Nothing here is declared by a layout.

**No row under a stage's button.** The kit shares the height between a stage's rows before they are drawn (`_bdFit`), so that the button stands under them and in the view:

1. Where the rows fit as they are, or the open step keeps 158 px for its settings, nothing changes: rows of 64 px.
2. Else the other rows come closer (56, then 48 px), then stand on one line each (36 px): the circle and the name, and the values after it where the lane is wider than 440 px. The open step gets what they
   give and scrolls inside beyond it. So seven steps fit at 1100 x 760.
3. Only where the open step would still have less than 110 px (a window under about 700 px, or more steps) do the rows scroll, in a box of their own above the button with a soft edge at both ends.

With no step open the rows come closer only as far as the height asks for. The lines between the circles and from stage to stage follow the rows' heights. Opening a step brings its stage into the view.
The demo: the stage 'NPE' of `KitDemoStagesCard.dc.html` has seven steps. `kit_check.views` adds up the heights with every step open; `demo/render/board_fit.js` measures the same in a browser
(`sc_fit.json` is its scenario): the button in the view with nothing over it, every row and setting reached, no overlap, the page not scrolled.

**A panel's title keeps its first word.** Where a head has no room for it beside the controls, the dimension control goes into "more" (a row "Dimensions", `more-<panel>-dims`), then the panel's own
tools (`more-<panel>-tools`); the buttons every panel has stay. The full title is in the tooltip and the accessible label as before. A tour step whose target is `dim-<panel>-<n>` rings "more" then.

**The focus.** Settings opened on a setting puts the focus on its field or its choice; a row without either (a list of ids) gives it to its info button, never to the button that resets or clears it.

**The main button when stages were computed out of their order.** The rule of (17) also holds once everything is computed: the stage computed last, until its results were looked at, wherever it stands; then the last stage.

**Checks and a step a card fills.** `kit_check`'s `all`, `host`, `pageNeeds` and `pageFaults` take each page with such a step filled, by the card's first button that can be pressed, run through at once; Run neither
ticks nor unticks it. A layout need not cut the step for them.

## Added 2026-12-29 (21): one word for none, faint electrodes, a card shown in a step, a stage's own Run words (block 107c, items 22 to 25)

All optional; a layout that declares none of them is as before, but for the first point.

- **`none_at`** (H4): the value reads as its option's label wherever the kit prints it (the board's row, its field and its suggested values, "Computed with", "Changed", the bar's list), else "none"; an option whose
  label is only the number reads "none" too. Before, the board said "none" in any case.
- **`probe.kinds.<kind>.dim`**: `true` (0.28), or an opacity between 0 and 1. The dot and the value of an electrode of that kind are drawn that faint; its outline keeps its colour.
- **`step.shows: '<card id>'`**: the open step holds the card's rows above its own settings, and the step runs by Run as any other (`step.card` is for a step that no run fills; a step has one of the two). What is chosen there
  is a setting of the step: the values of the card's rows that have `set` and `options` are kept with the result (`ran.<step>.shown`), one that differs puts the step and what needs it out of date, the bar
  lists it ("Node: A to B") and "Put the settings back" sets it back. Without a `brief` the step's row names the choices. During a run the rows are read only. A result that comes without `shown` (a host's
  file, or a layout that keeps a result for each choice) is not judged by it. The card has no default, so it does not count in "n changed"; in Results it is read only (23).
- **`stages[].run`**: the words of the stage's Run button, and of its accessible name; "Run <name> first." and "run <name> in Settings" say them too. "Run again", "Write the job", "Open the results" and "Done" are unchanged.

`kit_check.views` asserts each where a layout has it, and that up to seven steps stand above the button at 1100 x 760 without the box of (20); `probe` asserts `dim`. The demo: `KitDemoStages3.dc.html` (`run`, `shows`), `KitDemo.dc.html` (`dim`).

## Added 2026-12-30 (22): a tour's highlight on what slides in (block 107c, item 26)

A step that goes from Results to Settings points at a row, a name or a button of the board while it still slides in (up to 0.4 s). The highlight is placed again at the end of every animation and transition of the page,
beside every update, resize and scroll as before; without motion nothing slides and it is right at once. `kit_check.views` asserts it; `demo/render/sc_ring.json` (on `KitDemoStages3`, whose third stage slides in last) with `tour_measure.js` measures it in a browser: the
highlight is the target's rectangle and 3 px around it, within 1 px, with and without motion.

## Added 2026-12-30 (23): a card that a step holds is read only in Results (block 107c, item 27)

Every choice is made in Settings; Results is for looking. A card named by a step's `card` or `shows` stands in the right column of Results with its values as text, without its buttons, choices and lists, and with one
line, "Change in Settings" (`change-card-<id>`), that opens Settings on that step. A row that is a panel's view choice (`more`), chips or a list, stays a choice there and puts nothing out of date. In Settings, in a layout with one view, and for a card no step
holds, nothing changes. A card's button that needs something selected in a picture still works: the selection is kept when the view changes. `kit_check.views` asserts it; the demo: `KitDemoStagesCard.dc.html`.

## Added 2026-12-30 (24): a link that opens a view (block 107c, item 28)

`<frame>#settings` and `<frame>#results` open a layout with two views in that view. At opening the order is: the generator's prop `phase`, the fragment, then the rule of (16) (Results when a step has a result, else
Settings). What was saved ("My arrangement", a host's `view`) decides nothing at opening, as before. Any other fragment is ignored. It is read once: the switch, a tour or a host changes the view afterwards as ever.

## Added 2026-12-30 (25): a popover of a page's parts stands at its button (block 107c, item 30)

`kitPopover` (and `kitInfoButton`) measures its own height once it is drawn: it stands 4 px under its button where it fits, else 4 px above it, held by its lower edge, so that a text that changes in it does not
move it away. Before, one opened above was placed by the largest height it could have. Its largest height is the room of the side it stands on.

## Added 2026-12-30 (26): a setting that does not apply under another's value (block 107c, item 29)

**`params[].off: function (S0) -> null | {why, value}`** (optional; layouts with two views). `S0` is `{params, results, data, example, subject}`. While it returns something, the board's row shows `value` (28 characters at most)
as muted text, without minus, plus, field, choice or suggested values, with `why` on hover and in the setting's popover. The step's line of values, "Changed" and "Computed with" print the same words; "Computed with" asks
it with the values the run had, so a picture says what it was computed with. The value set, its key, its reset and what is out of date are as they are, and the control is back when the setting applies again.
Example, a span that may run to the recording's end: `off: function (S0) { return S0.params.span_to_end ? { value: 'the recording\u2019s end', why: 'The span runs to the recording\u2019s end.' } : null; }`. `params[].fixed` is another thing: a value that can never be
set. A layout's own `brief` says it itself. `kit_check.views` asserts it; the demo: `KitDemoStages3.dc.html`, "Draws per window".

## Added 2026-12-30 (27): the stages under one straight track (D-343, SPEC block 107d)

The layouts' interface is unchanged. The connector that ran from a stage's button through the gap to the next stage, with its turns and its lock, is gone; nothing leaves a button.

- **A stage's header is one step of a horizontal track**: a node of 28 px with the stage's number, its centre 32 px from the lane's left edge, over the steps' circles; the name; the note; the lock; the info button; then a
  straight segment of 2 px at the node's height, through the gap, to the next node of the same row. In a lane of 440 px or less the note stands under the name; at 360 px or less the name is 17 px, not 19.
- **The node is the stage's state** (its word is in the title and the accessible name, "Stage 2: Not run"). In this order: running, a step failed (`--flag`), out of date (`--accent3`), computed and up to date (filled), the
  stage of the page's main button (`--accent`), else a hairline ring with a muted number.
- **The segment** is filled, from the left, while the stage on its left is computed and up to date.
- **The lock** ("Needs <stage>") stands on the stage that waits, also at the start of a row and in the stacked form. It opens and fades in 0.45 s when the stage is free, and is then gone; at once without motion.
- **Where the lanes stand** (`_bdCols`, and the same numbers in `kit.css`): one, centred, 560 px; two, 1136 px in all, 64 px apart; three, 1480 px, 48 px apart; four, in one row where the board is 1320 px wide or more, up to
  1760 px, 40 px apart, else two rows of two as for two stages, 56 px between the rows and nothing drawn there. Under 900 px of the view's width one under the other, without segments. The board follows the window's size.
- **Ids**: `lock-<stage>` keeps the name it had, that of the stage BEFORE the one that waits (`lock-pre` is on the header of the stage after `pre`), and is on the page only while that stage waits;
  `track-<stage>` (new) is the segment that leaves the stage's header.

`kit_check.views` asserts all of it. The demo: `KitDemoStages1`, `3`, `4`, `KitDemoViews` (two stages).

## Added 2026-12-30 (28): what the application's page asked for (SPEC block 107e, items 31 to 37)

- **31. A key under a key that holds a value** (`a.b` = "300-3000" beside `a.b.order` = 4): `_configText` no longer throws. The rest of the longer path is one dotted key beside the value
  (`"b": "300-3000", "b.order": 4`), whatever the order of the parameters. Keys that do not clash are written as before.
- **32. The time of a result** is `ran[subject][step].when` where the page ran it, else `at` where that is a time (ms since the epoch; a small number is the order of the runs): in "Computed with", in the stage's state. What
  `opened` keeps for a stage is that time, the newest of its steps, as one number; the stage is looked at while nothing newer is there. So a run of the page and its record, read after a reload, are one result. A mark kept by an
  earlier kit (a text) counts as not looked at.
- **33. A write refused in Results** (a tool's `sets`, "Put the settings back"): the last value the host accepted is back, as in (13) H2, and the refusal's name and line stand in the bar's slot (`refused-bar`) with "Close" (`bar-close`),
  before any other bar, until closed, until a later write is accepted, or until another recording is chosen. One answer that comes for a write already replaced by another says nothing. In Settings the row says it, as before.
- **34. `routeLines`** are also the titles of the two 'where' buttons, the first letter made a capital; without a host, "Run on this computer" and "Write a job for the cluster". No sentence is added at rest.
- **35. A Problem that names its step**: `step` (optional), the id of a step of the layout. It belongs to the stage that holds that step and to no other: that stage's Run, its badge, "A problem prevents the run", and the warning mark on
  that step's circle. In a layout with one view it disables Run and "Load results" only while that step is among those to run. With both `cause` and `step`, `step` says the stage and the step, `cause` still marks its setting's row.
  With neither, or with a `step` the layout does not have, it is every stage's, as before. The engine's Problem carries the field and the host passes it on (`kitProblem`).
- **36. A refused value does not stay in its row.** Refused by the host (H2) or by the kit's own check of kind and range, a typed value leaves the field: the row shows the value in force, with the refusal's line, which names the value
  refused. The line goes at the next change of that row, however it is made, accepted or not, and when the row's step is closed.
- **37. A refusal's tag** says what it prevents on the route in force: "prevents the run" on this computer, "cannot be written" on the cluster; the count beside "Problems n" likewise. For a page that is not a layout, `kitProblems(el, problems,
  {route: 'local'})` and `kitProblemsHead(problems, 'local')`; without a route they read as before.
- **Tools** (X1): at most three in a panel's head and, with two views, at most three under its picture (those with `sets`); the check counted the two together.
- **`params[].per: 'subject'`** (optional): the value belongs to the recording. Without a host the kit keeps one for each recording and changes it with the chooser; with a host the host does, and puts it in. The configuration's text
  writes the key as a mapping, `{recording: list}`, as the project's file holds it; with a host it knows only the recording shown.
- **`probe.regions(S)[].note`** (optional): a word in the list of Regions in place of the number of electrodes ("discarded").

`kit_check.all` asserts 31, `kit_check.host` 32 to 34 and 36, `kit_check.views` 35 and 37 (`kit_check.host` for a layout with one view); Processing's check the last two.

## Added 2026-12-31 (29): a card's row in which several options are chosen (D-350, SPEC block 107f)

**`{id, name, many: true, options: [{v, label, group, note, dis, title}], value: [v, ...], set(list)}`**, a row of a card beside those with one value. `v` is a text or a number; `options` may be a function, `dis` a value or a function.

- **In the open step, in Settings** (and in the card of a layout with one view): the name, the count ("2 of 3"), "All" and "None", and under them a list: a check mark, the label, `note` at the right in the muted tone, a heading for each
  `group` (options of one group stand together). Beyond about six rows it scrolls in its own box, 198 px high at most (less, from 98 px, where the open step has less room), so the step does not grow with the options.
- **`set(list)`** gets the whole new list, in the options' order. The empty list is allowed; what it means, and the Problem, are the layout's. An option with `dis` cannot be turned on or off: "All" and "None" leave it as it is.
- **Keys**: one tab stop, a `listbox` with `aria-multiselectable` whose current option is `aria-activedescendant`. Up and Down (they stop at the ends and pass over `dis`), Page Up and Page Down by six, Home, End; Space or Enter turns the option on or off.
- **Read only** (in Results, and during a run): the labels joined with commas, up to four, "k of n" beyond, "none" when empty.
- **With `step.shows`** (21): `ran.<step>.shown.<row>` is `{v: [...], t: words, n: number of options}`; `t` and `n` may be missing in a host's record. Two lists are equal whatever their order. The bar: "Nodes: S1, S2 -> S1, S2, S3"; when one of the
  two has more than four, "3 of 40 -> 39 of 40", and "5 of 40 -> 5 of 40 (2 replaced)" when only the members differ. "Put the settings back" sets the list the result had.
- **Ids**: `many-card-<card>-<row>` (the list), `-all`, `-none`, and `-<i>` for the option of index i (from 0).

The kit does not tell the host of a card's row: `set` is the layout's function, as for the rows with one value. A host that puts in a result with `kitPatch({results, ran})` must give `shown` in its `ran`, else the step is not judged by the card after it
(21). `kit_check.views` asserts all of it for every such row; the demo: `KitDemoStages3.dc.html`, "Parameter recovery".
