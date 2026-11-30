# Independent check of the two working layouts (D-221 and D-223, with their rounds)

You are an independent checker. You wrote none of what you check, and you know nothing of how it was built beyond
what the files say. Write only inside `/home/claude/work/proto/final_check_d223/`; edit no other file; fix
nothing. The machine has 7 GB and 2 cores: run every heavy command (Node with a large heap, Chrome, Python on the
raw data) as `flock /tmp/heavy.lock <command>`, one at a time.

## What is checked
Two interactive prototypes ("frames") of a scientific tool's working layouts, as built files:
- `/home/claude/work/viewer_mock/project/Analysis.dc.html` (Data analysis)
- `/home/claude/work/viewer_mock/project/PrepBench.dc.html` (Preprocessing workbench)

Their specification is `/home/claude/work/proto/shared/CONTRACT.md`. Later sections override earlier ones wherever
they differ, so read them from the end backwards:
- "Round 6" (S1 to S5), the last section;
- "The working layouts after the user's second review (D-223, ...)": V1 to V8, and "Presentation rules from the
  literature" (P1 to P9);
- "Round 4" (R6a, R6b, R2a, R7a) and "Round 3" (R1 to R9);
- "The working layouts after the user's review (D-221, ...)": G1 to G9, G4a, G4b, "The map across removed
  electrodes", A1 to A8, the workbench paragraph, Ids;
- and, wherever none of those override them, the D-218 section with its corrections C1 to C16, and the general
  sections (format, layers, explanations, truth, display names, tutorials).
Shared data the frames must follow: `shared/panels.json`, `shared/arrangements.json`, `shared/meta_labels.json`,
`shared/palettes.json`, `shared/bursts.md`, `shared/explain_ids.json`; the explanation texts: `texts/explain.json`.

A frame is one HTML file: an `<x-dc>` element with markup (`{{holes}}`, `<sc-if>`, `<sc-for>`) and a script with
`class Component extends DCLogic` and `renderVals()` (the contract's section on the `.dc.html` format). A
real-browser harness exists at `/home/claude/work/proto/render/` (its README says how): it loads a frame in
headless Chrome with a stand-in for the canvas runtime, drives it step by step, takes screenshots and audits
overlaps. Use it to look at the screens; keep your scenarios and outputs in your own folder (`--out`).

The frames' sources are in `/home/claude/work/proto/analysis/` and `/home/claude/work/proto/bench/`. You may read
them to learn how to drive a frame. Do NOT run or rely on the frames' own checks and reference scripts
(`an_check*.js`, `an_ref.py`, `bench_check.js`, `bench_ref.py`, their `*_ref.json` and `*_cases.json`): your tests
are your own, written from the contract.

## What to do
1. Read the contract's sections named above and list every statement that can be tested.
2. Recompute independently, in Python (NumPy, SciPy; SpikeInterface 0.106.0 and matplotlib are installed), from
   the data embedded in the built frames (extract them from the files), and compare with what each frame computes
   and draws (drive the frame's logic in Node with your own stand-in for the runtime, or through the harness):
   - the map: the fill on the removed electrodes, the colour field, the opacity field, the smoothed colour field,
     the scale's ends, the colour rule;
   - the per-electrode statistics, the mean ISI, and the burst statistics from `shared/bursts.md` (write the
     detector from the definition);
   - the whole well: the histogram, its smoothing, the quartiles; the box plots' numbers, their dots, their
     counts, and the comparison of two recordings (the second recording's statistics recomputed from its
     spike trains, the common axis, the spans);
   - the ISI view's bars, counts and axes; every axis's quantity and unit;
   - the raster and the raw traces: what is drawn in each view, the choice between lines and a map, the map's
     cell values and its scale, the lines' common scale and its bar, the bursts' bands, the windows' shades,
     the threshold line, the trace laid over the raster;
   - the status of each electrode, the counts, the legend;
   - the arrangements in both forms: every arrangement at the three sizes, which slots are wide, that a panel
     with a time axis is never in a narrow slot by any route, a panel as large as its content, the miniature;
   - Metadata and State: every row against the dumped value, the plain names, the merging of equal names, the
     plain writing of values, what each layer shows;
   - the span's control; the recordings and the tutorial's data; the words the contract withdraws from the
     screen; the text shown while waiting; the font.
3. Truth of the texts: take at least 40 statements from `texts/explain.json`, among the ids these two frames
   show, that say something checkable about a library (SpikeInterface, SciPy, NumPy, matplotlib) or about the
   package (`/home/claude/tool/sbitool/`), and verify each against the installed source or by running it. Give,
   for each: confirmed, wrong, incomplete or not checkable, with the evidence.
4. Render both frames at 1440 x 900, 1280 x 800 and 1100 x 760, in the four layers, with each page of the rail
   open and each panel's options open, plus the views the contract describes (the three analyses and the four
   presets of the workbench, the map in its modes with and without smoothing, the raw traces with few and with
   all electrodes, the bursts and the windows shown, the trace over the raster, the smoothed histogram, the box
   plots with one and with two recordings, each arrangement, a wait in progress). LOOK at the screenshots yourself and report
   every overlap, cut word, empty band, unreadable drawing, and every difference between the two layouts'
   shells, naming the screenshot.
5. The built files: their sizes (the contract's budget for the analysis frame), no network access other than the
   fonts' link, the two frames linked to each other.

## Report
Write `/home/claude/work/proto/final_check_d223/REPORT.md` and return it:
- the verdict: PASS, PASS WITH ISSUES or FAIL;
- the findings by severity -- high: a number or a statement that is wrong, or a rule of the contract not met;
  medium: a defect a user would see; low: cosmetic -- each with its evidence (file, command, numbers, screenshot)
  and the contract's clause;
- what you recomputed, on how many cases, and the largest differences found;
- the table of the texts' statements;
- what you could not check, and why.
