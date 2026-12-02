# Audit of the frames' uniformity (D-245)

| Date | Change |
|---|---|
| 2026-12-02 | v1. The independent auditor's findings (an Opus agent that built none of the frames; read-only; nothing rendered: existing screenshots and sources), condensed by the orchestrator from its report. The decisions taken on each row are rules U1 to U14 of `docs/tool/prototype/frames/shared/CONTRACT.md` (section "Uniformity", D-246). |

Scope: front page (Main), model builder (Bld), Network diagnostics (Dia), Embeddings (Emb), Neuronal dynamics
(Dyn), Processing (Pro: old on the canvas, new in work), Posteriors (Pos: old on the canvas, new in work), the
kit's demo, the loading screen. State of sci/tool: 4be88e7. 44 differences: 18 seen at a glance (H), 21 seen in
use (M), 5 details (L). "P" = visible in a published frame; "W" = only in an in-work frame.

## The fact behind many rows
Each kit frame carries the kit as it was when the frame was generated. At the audit three kit versions were
inlined: published Dia / Emb / Dyn (core md5 1974290f); in-work Pro / Pos (e811aaef: callback guard, tick
decimals); the demo alone (2a5ef6ad: Sources literature only, playback speeds and modes, new run counts). No
version had the D-245 stepper. The three published kit frames agree with one another in everything the kit owns.

## Differences (id, severity, where seen, what differs) -> rule
| id | sev | seen | what differs | rule |
|---|---|---|---|---|
| A-01 | H | P+W | a run is shown in six ways (kit card with count and bar; old Pro's two run cards; old Pos's numbered row and "finished in 3 s"; Main's Start / Running / Passed with sentences; Bld none) | U1 |
| A-02 | H | P | four shells: kit bar 46 px; old 48 px with titled right menu; Main about 61 px with 44 px pills; Bld floating glass tiles | U14 (asked) |
| A-03 | H | P | four settings menus (checks and On/Off; dot and mono on/off; Main uppercase headings, radios, extra sections, role dialog; Bld uppercase, radios, toggles) | U3 |
| A-04 | H | P | defaults differ: palette forest (Main) or rose; layer expert (Bld) or guided; explanations on in Main / Bld shots | U3 |
| A-05 | H | P+W | three kit versions inlined | U2 |
| A-06 | H | P | placeholder names: Emb's own 23, Dia the shared file, old Pos bare theta indices | U4 |
| A-07 | H | P | rail pages differ (Model, Data, Metadata, State, none) | U5 |
| A-08 | M | P+W | "Model" has two icons; Dyn "Data" has none; Pro "Metadata" = the Configuration drawing | U5 |
| A-09 | H | P+W | links between layouts are not one set; one-way links; Bld cannot return to the Viewer; "Processing" vs "Processing layout" | U6 |
| A-10 | H | P+W | subject and model in the top bar: chooser or static, order, ".sbibundle" or not | U6 |
| A-11 | M | P | "Standard" vs "Layer Standard" | U3 |
| A-12 | H | P | status bars differ; span with 1, 2 or 3 decimals | U7 |
| A-13 | H | P+W | card counts ticked steps, bar counts done steps ("0 of 5 steps" beside "5 of 5 steps done"); button wordings | U1 |
| A-14 | M | P+W | step groups in some layouts only; no short step names | U1 |
| A-15 | M | P | three or four drawings for "computing" | U1 |
| A-16 | H | P | panel heads of the old frames (words, text under heads, no i) | U8 (rebuilds) |
| A-17 | H | P+W | Sources with class tags in all but the demo's kit; old Pos other parts | U8 |
| A-18 | M | P | four drawings of the "i" | U8 |
| A-19 | H | P+W | numeric parameters: chips only (declared `choice`), or slider and field, never chips and field | U8 |
| A-20 | M | P | default / on-off / changed marks differ | U8 |
| A-21 | M | P | buttons, chips, segments: four families | U14 (asked) |
| A-22 | H | P | status marks and their names (done / Up to date / Passed; not started / Not run) | U9 |
| A-23 | H | P | marker shapes and dashes still in old Pos, old Pro, Main | U9 (rebuilds, V16) |
| A-24 | H | P+W | a flagged item is a dot, a flag glyph, a curve or a cross | U9 |
| A-25 | H | P+W | the same thing in different colours (this recording, simulations, subregions, windows) | U10 |
| A-26 | M | P+W | names of the same thing (model file, subregion, route, example data, Panels / Windows, View / Visualization, steps / stages, builder) | U11 |
| A-27 | M | P+W | three illustrative projects (layouts, Main, Bld) | U4 |
| A-28 | M | P+W | units and notation (um vs micro sign; ASCII powers on axes; four range forms; two minus signs; one number in two formats) | U7 |
| A-29 | M | P+W | axis titles' case; the time unit's place | U7 |
| A-30 | M | P+W | option labels' case; levels as percent or decimals; raw identifiers shown | U7 |
| A-31 | M | P | articles in some step and panel names; a panel and its step named differently | U7 |
| A-32 | M | P+W | the `list` icon means three things; two labels for the probe tool | U12 |
| A-33 | M | P | tutorials reached and listed in four ways | U13 |
| A-34 | M | P | right menu: titles, collapse, card heads | U13 (rebuilds) |
| A-35 | M | P | section headings uppercase (Main, Bld) or sentence case | U13 |
| A-36 | M | P | the Explanations switch changes nothing in kit frames | U13 |
| A-37 | M | P | what each layer adds is not the same | U13 |
| A-38 | M | P+W | time navigator full or compact without a rule | U13 |
| A-39 | M | P | Problems in three forms | U9 |
| A-40 | L | P | typography of shared roles | U14 (asked) |
| A-41 | L | P | focus rings | U13 |
| A-42 | L | P | brand "sbitool" in Main and Loading only | U14 (asked) |
| A-43 | L | P | popover titles follow three patterns | U8 |
| A-44 | L | P+W | the first preset is "Overview", "Map and test" or "Verdict" | U13 |

## Agreed everywhere (checked)
The three published kit frames share an identical kit, hence the same top-bar form, rail icons of the kit's
pages, Run card, popovers, parameter rows, status icons, splitters, navigator, 3-D view, focus rings, status
bar. Palette values (shared/palettes.json) in every frame, Loading included. The V1 ids in every frame.
Sentence case for titles and buttons. "95 %" with a space. Colour-only marks in every kit frame. "Computing" as
the only word in kit frames. Run first and View last in every kit side menu.

## Not checked
Nothing was rendered (the machine's lock queue): Main's "Progress of the job" was read from the source, not
seen. Not exercised: Escape / outside click / focus return in Main's and Bld's menus; splitter keys; the
independence of views (D-243.3); hover linking; playback keys. Bld's screenshots predate its published file by
an hour (menu and top bar were checked against the published markup). Old Processing has no "running"
screenshot (wording from its source). In-work frames were noted, not judged. Whether the two panels named
"Effective rank" (Dia, Emb) draw the same picture was not compared.
