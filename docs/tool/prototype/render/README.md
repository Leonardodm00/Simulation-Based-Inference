# render: see a `.dc.html` frame in a real browser, and audit it

This folder mounts a `.dc.html` frame in headless Chrome with a **stand-in** for the format's runtime, drives it
through a small scenario (clicks, keys, inputs), and writes screenshots plus an audit of layout defects: words on
top of other words or elements, clipped text, text leaving its box, covered controls, blank canvases.
It serves rule G8 of `shared/CONTRACT.md` (D-221).

**Machine rule: run every Chrome or heavy node command under the lock**, `flock /tmp/heavy.lock <command>`.
The machine has 7 GB and two cores and other agents run heavy jobs. `shoot.sh` takes the lock itself. Do not
wrap it in another `flock`, because the inner one would wait for the outer one for ever.

## The three commands

```sh
cd /home/claude/work/proto/render

# 1. A frame at rest at 1440x900, 1280x800 and 1100x760, with screenshots, audit and DOM texts, into out/<frame>/
./shoot.sh Analysis                      # or: npm run shoot -- Analysis ; a path to any .dc.html also works

# 2. A scenario (pages, clicks, keys), with screenshots and audits at the steps that ask for them
flock /tmp/heavy.lock node render.js scenarios/analysis_pages.json --out out/analysis_pages

# 3. Quick one-off from the command line: open the Arrangement page in the expert layer and audit it
flock /tmp/heavy.lock node render.js Analysis --props '{"layer":"expert"}' --step 'click tour:rail-arrange' --shot --audit
```

Frames are looked up by name in `/home/claude/work/viewer_mock/project/` (`Analysis` means `Analysis.dc.html`).
A path works too. Every run prints a short summary and writes `report.json` in its output folder. A step's files
are `<size>_<nn>_<name>.png` (`@2x.png` at scale 2), `_audit.json` and `_texts.json`. The exit code is 0 when
everything mounted and ran with no runtime error and every `check` passed. It is 1 otherwise. Audit findings do
not change the exit code: read the summary.

Open the PNGs and look at them. The audit finds the defects it was written for, and only those.

## What happens in a run

1. Chrome loads the frame from a local route `http://dc.local/<file>`. `./support.js` is answered with this
   folder's `support.js`, the stand-in runtime.
2. The Google Fonts stylesheet request is answered with local `@font-face` rules built from the `@fontsource`
   packages in `node_modules`: Lato, Lora, JetBrains Mono, and Inter (which the frames used before G1). The text
   therefore has its real metrics offline. A family or weight with no package is listed in the summary as
   "fonts NOT available offline" and falls back to the browser's default face.
3. Every other request is blocked and listed (`blocked` in the summary and in `report.json`). The canvas's
   Three.js blob `/_blob/17c0a0dc…` is answered with `/home/claude/work/builder/bundle/three-bundle.js`.
4. `support.js` mounts the component. The steps run one after the other. After each step the run waits until the
   frame is idle: no pending `setTimeout`, no re-render for 300 ms, fonts loaded. The longest wait is 20 s,
   `waitMax` per step. `requestAnimationFrame` loops and `setInterval` do not count against idle, because the
   logo and the waiting marks animate for ever.

## The scenario format (JSON)

```json
{
  "frame": "Analysis",                 // name in viewer_mock/project, or a path
  "sizes": ["1440x900", "1100x760"],   // each size runs the whole scenario in a fresh page (default 1440x900)
  "scales": [1, 2],                    // device scale factors of the screenshots (default [1])
  "props": { "layer": "expert" },      // over the defaults of the frame's data-props
  "reducedMotion": false,              // true: emulate prefers-reduced-motion: reduce
  "steps": [ { ... }, { ... } ]
}
```
JSON does not allow comments: they are here only to explain. On the command line, `--frame`, `--size` and
`--out` override the file.

A **step** has at most one action, then any of the outputs:

| key | meaning |
|---|---|
| `"click": <target>` | a real mouse click at the target's centre, after it is scrolled into view. If the centre is covered by another element, the run says so in a WARNING and uses `element.click()` instead |
| `"key": "Escape"` | a key press (puppeteer key names: `Enter`, `ArrowLeft`, `a`, ...) |
| `"set": {"target": <target>, "value": "abc"}` | sets an input's value and fires `input` and `change` (a checkbox is clicked if it must change) |
| `"props": {...}` | new props, as the canvas's props panel would set them (`componentDidUpdate` runs) |
| `"wait": 500` or `"wait": "idle"` | waits that many ms (every step also waits for idle at its end) |
| `"eval": "<js expression>"` | evaluates in the page; the value is stored in `report.json` |
| `"name": "arrangement"` | the step's name in the file names |
| `"screenshot": true` or `{"scale": [1, 2]}` | PNG of the viewport; add `"fullPage": true` for the whole page |
| `"audit": true` | runs the audit (below); `"auditOptions": {"tol": 1}` |
| `"texts": true` | dumps every text node of the DOM with its visibility (for `compare_texts.js`) |
| `"check": {"exists": [<target>...], "absent": [<target>...]}` | assertions; a failure sets exit code 1 |
| `"waitMax": 20000` | the longest wait for idle after this step |

A **target** is a string. `tour:rail-arrange` matches `[data-tour="rail-arrange"]`. If that element has no click
handler, the first control inside it that has one is used. `css:button.zc` is a CSS selector. `name:Close the
page` is the accessible name (aria-label, then title, then text). `text:Spikes` is the visible text, exact first
and then contained. Name and text matches prefer elements a pointer can reach, then controls, then the shortest
text. Append `#2` for the third match (`tour:zc#2`; this suffix does not work with `css:`).

### Worked example 1: a frame's pages, one after the other (`scenarios/analysis_pages.json`)
```json
{ "frame": "Analysis", "sizes": ["1440x900"], "steps": [
  { "name": "rest", "wait": "idle", "screenshot": true, "audit": true, "texts": true },
  { "name": "arrangement", "click": "tour:rail-arrange", "check": { "exists": ["tour:page-arrange"] }, "screenshot": true, "audit": true },
  { "name": "metadata", "click": "tour:rail-meta", "check": { "exists": ["tour:page-meta"], "absent": ["tour:page-arrange"] }, "screenshot": true, "audit": true },
  { "name": "filter", "set": { "target": "tour:meta-filter", "value": "sampling" }, "screenshot": true },
  { "name": "close", "click": "tour:sheet-close", "check": { "absent": ["tour:sheet"] } },
  { "name": "spikes", "click": "text:Spikes", "screenshot": true, "audit": true } ] }
```
`flock /tmp/heavy.lock node render.js scenarios/analysis_pages.json --out out/analysis_pages`

### Worked example 2: every layer at the three sizes, with a panel's options open (command line)
```sh
for L in guided standard expert author; do
  flock /tmp/heavy.lock node render.js PrepBench --size 1440x900,1280x800,1100x760 --props "{\"layer\":\"$L\"}" \
    --step 'click tour:more-raster' --shot --audit --out out/PrepBench_$L
done
```
`--step` takes `click <target>`, `key <Key>`, `set <target>=<value>`, `wait <ms|idle>` or `props <json>`. With
`--shot`, `--audit` and `--texts` every step is shot, audited and dumped, including the first one, `rest`. `more-raster` is the
"⋯" options button of the workbench's raster panel. To list a frame's targets, run an `eval` step such as
`Array.from(document.querySelectorAll('[data-tour]')).map(e => e.getAttribute('data-tour')).join(' ')`.

### Worked example 3: from the logo to the first step of Main, checking that the DOM changed
```json
{ "frame": "Main", "steps": [
  { "name": "rest", "screenshot": true, "texts": true },
  { "name": "skip", "click": "text:Skip", "check": { "exists": ["tour:flow"] }, "screenshot": true, "audit": true, "texts": true },
  { "name": "load", "click": "text:Load", "screenshot": true, "audit": true } ] }
```
After it, compare the browser's texts with the node stand-in's for the same state:
`flock /tmp/heavy.lock node compare_texts.js Main out/main/1440x900_01_skip_texts.json --click-text Skip`
(`--click <data-tour>` and `--click-text <text>` replay the same clicks in node; `--props '{...}'` sets the same
props.)

## The audit

The audit runs over the rendered document. Coordinates are CSS px in the viewport, which are the screenshot's
coordinates. Each finding gives `a` and, where there is one, `b`: a short selector path (anchored at the nearest
`data-tour` or `id`), the text and the rect. Findings are sorted by severity.

| kind | severity | what it means |
|---|---|---|
| `text_overlap` | high | two text boxes of different elements, neither inside the other, intersect by > 1 px in both directions. Boxes are the client rects of the text nodes' ranges, clipped by every ancestor that clips. Field values and placeholders count as text |
| `text_covered` | high (opaque cover) / medium | the centre of a text box is under an element the text does not belong to (`elementFromPoint`) |
| `covered` | high | a control's centre (button, link, input, an element with a click, pointer or mouse handler) is covered by an element that is neither its descendant nor its ancestor. Controls outside the viewport are scrolled into view first |
| `covered_by_overlay` | low | a control or a text box covered by an overlay: an element with `role=dialog/menu/listbox/tooltip` or `aria-modal`, or one with `position: absolute/fixed` and a positive `z-index`. This is usually an open popover doing its job. For the same reason, text of an overlay crossing what lies beneath it (and the reverse) is not reported as `text_on_element` but counted in `suppressed.overlay_over_page` |
| `text_on_element` | medium | a text box crosses the edge of a painted element (one with a background or a border) that the text does not belong to, such as a neighbouring chip or panel. Text wholly inside such an element is left to `text_covered` |
| `clipped` | medium | an element with `overflow: hidden/clip` cuts text without `text-overflow: ellipsis` (or `line-clamp` vertically). Scroll containers (`auto`/`scroll`) are not clipping |
| `leaves_container` | medium | a text box goes past its nearest ancestor-or-self that has a background or a border |
| `control_clipped` / `graphic_clipped` | medium | a control or a canvas cut, or wholly hidden, by an ancestor that clips without scrolling, or by the edge of a page that does not scroll that way |
| `control_leaves_container` | medium | a control (its visible part) sticks out of its nearest ancestor that has a background or a border, as when a bar wraps onto a second row |
| `page_overflow_x` | medium | the page is wider than the viewport. The elements that stick out are listed |
| `blank_canvas` | medium (low under 40 px) | a visible canvas whose pixels are all one colour |
| `canvas_text_overlap`, `canvas_text_clipped`, `text_over_canvas_text` | medium | words drawn with `fillText` and `strokeText` that overlap each other, run past the canvas's edge, or lie under DOM text. `support.js` logs each drawn word's box with `measureText` and the current transform. The log of a canvas is reset when the canvas is cleared whole or resized |
| `text_over_graphic` | low | DOM text lying over a canvas, svg or img that it does not belong to. This is often on purpose (a legend on a chart). Check it in the screenshot |

`canvases` in the JSON lists every canvas with its CSS box, its backing size, whether anything was drawn, the
share of non-background pixels and the number of drawn words. `suppressed` counts what was deliberately not
reported:

- `occluded_overlaps`: two texts overlap, but an opaque surface holding one hides the other, as with a popover
  over a panel, or a DOM text on an opaque plate of its own (the "Computing" chip) hides a word of the canvas under it.
- `ellipsis_clips`: cut text that has an ellipsis.
- `screen_reader_only`: the 1 px visually-hidden pattern.
- `hidden_in_scroller`: a control scrolled out of an inner scroll container.
- `under_sticky`: text or a control scrolled under an opaque sticky header (or foot) of its own scroller, when some
  scroll position shows it clear of the header. The reader scrolls it back, as with `hidden_in_scroller`. Text that the
  header hides at every scroll position, or shows through a translucent header, is still reported (2026-12-23).

### False positives and blind spots that remain
- `text_over_graphic`, `covered_by_overlay` and the small `blank_canvas` (an idle 16 px waiting mark) are often
  intended. That is why they are low.
- The occlusion filter treats a surface as opaque when its background alpha is >= 0.5, or it has a background
  image or a `backdrop-filter`. A translucent glass panel over text therefore counts as an overlap. If the text
  on top has `pointer-events: none`, `elementFromPoint` sees through it and the pair is reported, not suppressed.
- `text_on_element` skips text wholly inside an unrelated painted element, such as a badge placed on purpose.
  Text that is hidden there is caught by `text_covered` only at the text box's centre.
- Canvas words: a canvas that is redrawn in parts without being cleared whole can keep stale words in the log.
  Identical words at the same place are ignored.
- Text produced by CSS (`::before`, `::after` content) is not audited. SVG `<text>` is audited as DOM text, but
  its clipping by the SVG viewport is not modelled.
- Clipping follows the containing-block chain approximately (`position: absolute` skips to `offsetParent`, `fixed`
  to the viewport). Transforms, `clip-path` and `contain: paint` are not modelled.
- `covered` samples only the centre of each control. A control half covered at its edge passes.

## `support.js`: what the stand-in runtime implements

It was written from the contract's "rules that bite", from the generators (`analysis/gen_analysis.py`,
`bench/gen_bench.py`, `viewer_mock/gen3.py`) and from the two node stand-ins (`final_check_d218/harness.js`,
`driver.js`). It implements:

- **Mounting.** It reads the frame's raw source with `fetch(location.href)`, because the browser's own parse of
  `<x-dc>` would mangle `<sc-for>` inside tables and compile `onclick="{{ ... }}"`. The parsed copy is removed.
  The helmet's `<link>` and `<style>` move to `<head>`, and the markup mounts into
  `<x-dc-root style="display: contents">` at the top of `<body>`.
- **Script and props.** The `data-dc-script` is compiled as `new Function('DCLogic', code + 'return Component')`.
  Props are the `default` of each `data-props` entry (keys starting with `$` skipped), overlaid by the scenario's
  props or `?props=<json>`.
- **Holes.** `{{ a.b.c }}` are dotted lookups through the `sc-for` scopes, then `renderVals()`. `{{ true }}`,
  `{{ false }}`, `{{ null }}` and numbers are literals. A missing path gives `undefined` and is counted in
  `report.json` (`missingHoles`).
- **`<sc-if value>` and `<sc-for list as>`.** The `hint-placeholder-*` attributes are ignored.
- **Events.** `onXxx="{{ fn }}"` binds a native listener calling `fn(event)`. `onDoubleClick` becomes `dblclick`.
  `onChange` on input, textarea and select listens to `input`, as React does. Other names are lower-cased
  (`onPointerDown` becomes `pointerdown`). The events seen in the frames: Click, Change, KeyDown,
  PointerDown/Move/Up/Leave, DoubleClick, Scroll, DragStart/DragOver/Drop/DragEnd, MouseDown/Move/Up/Leave.
- **Refs.** `ref="{{ fn }}"` is called with the element after it is in the document, and with `null` when it
  leaves or when the function identity changes. With a stable function, a ref is called once.
- **State.** `setState(objectOrUpdater, callback)` is batched in a microtask and re-renders. A positional diff
  keeps the DOM nodes, so focus, scroll positions and canvases with their drawings survive. `sc-if` and `sc-for`
  keep their slots, so siblings do not shift. Then `componentDidUpdate(prevProps, prevState)` and the callbacks
  run. `forceUpdate` is also implemented. More than 200 re-renders in one task stops the run as an update loop.
- **Lifecycle.** `componentDidMount` runs after the first render, `componentWillUnmount` through
  `window.__dc.unmount()`. React's `constructor(props)` is respected: `this.state` is null until set.
- **Attributes.** `value` and `checked` on form fields are properties. The boolean attributes (`disabled`,
  `hidden`, ...) are present or absent. `aria-*` and `data-*` take `true`/`false` as strings. For other
  attributes, `false`, `null` and `undefined` remove the attribute. SVG elements are created in the SVG namespace
  with case-sensitive attributes (`viewBox`). HTML entities in the markup are decoded.

## LIMITS: this is a stand-in, not the canvas's runtime

- It is not the design canvas's own runtime, which we do not have. Anything that runtime does differently is
  invisible here. Where the contract is silent, the following were chosen and may differ:
  - A boolean or `null` in a text hole renders as nothing, as React does. The node harness prints `true`/`false`.
  - Element identity is positional per template node. The canvas may key `sc-for` items differently, so the order
    of ref calls may differ after a reorder.
  - `onChange` fires on every `input` event.
  - The root is a `display: contents` wrapper. Whatever the canvas puts around a frame (its own `<x-dc>` box, a
    preview size of `$preview`) is not reproduced: the frame fills the viewport.
  - Props are the defaults from `data-props`. Whether the canvas passes the defaults or nothing is not known.
  - React's synthetic events are native events here, with `nativeEvent` and `persist()` added.
    `stopPropagation` works between native listeners in the same way.
- Not implemented because no frame uses them: `getDerivedStateFromProps`, `shouldComponentUpdate`,
  `getSnapshotBeforeUpdate`, error boundaries, keys, string refs, and `<template>` or `<slot>`.
- Unknown: whether the canvas runs `componentDidUpdate` for `setState` calls made during `componentDidMount` in
  the same batch. Here it does, in the next microtask.
- `file://` does not work, because `fetch(location.href)` is refused. Always go through `render.js`.
- The node stand-ins resolve the same markup into a tree. `compare_texts.js` compares the multiset of text nodes.
  The known difference is HTML entities, which the node harness does not decode and a browser does. The script
  also prints the comparison with them decoded.
