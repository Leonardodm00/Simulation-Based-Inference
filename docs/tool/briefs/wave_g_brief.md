# Wave G: how a page block works (blocks G3 to G5; written 2026-12-30 by the orchestrator)

Reader: the implementer of ONE page block. The specification is `specs/SPEC.md`, entry 'Wave G, blocks G3 to G5'; this file is how to work. Where the two differ, SPEC wins; say so in your report.

## What a page is
Each analysis is designed as a self-contained frame (`docs/tool/prototype/frames/<layout>/`, built with the shared kit in `frames/shared/kit/`). A page of the application (`sbitool/web/pages/<layout>.dc.html`) is that frame built by `sbitool/web/pages/src/build_pages.py` with a HOST in its scope (`KIT_HOST`, `sbitool/web/host/kit_host.js`) that joins it to the Python server, plus the page's adapter (`sbitool/web/pages/src/<layout>/adapt.js`) and tours. The frames have two views, 'Settings' (a board of numbered stages with steps and a Run button each) and 'Results'. Block G0 made the host and the browser driver serve the two views and rebuilt Processing's page as the pilot. You do the same for one other page.

## Read first, in this order
1. `specs/SPEC.md`: 'Wave G, blocks G3 to G5' (yours: 'For every page', your layout's paragraph, 'Checks'); 'Wave G, block G0' and 'Block G0: as reported' (what the host and the driver give you; the driver's members); search for 'Carried to wave G'.
2. `docs/tool/briefs/ENVIRONMENT.md` (machine, fixtures, suites, browser tests) and `docs/tool/briefs/block_brief_p2.md` (how the one-view page blocks worked).
3. The pilot, as the model to copy: `sbitool/web/pages/src/processing/adapt.js`, `sbitool/web/tests/processing_*`, `sbitool/tests/test_smoke_tool_page_processing.py` (T98a to T98j), `sbitool/web/tests/page_drive.mjs`, `sbitool/web/host/kit_host.js` (the adapter's form is documented at its top).
4. Your layout: its frame (`frames/<layout>/`: layout file, check, `make_tours.py`, README), its page's adapter, web tests and suite as they stand (written for one view), its engine module in `sbitool/`.
5. The kit's README (`frames/shared/kit/README.md`), sections (13) and (16) to the end, for what the kit asks of a host.

## What G0's implementer listed for you
1. Make your own frames folder for the suites: `/home/claude/work/g0/make_frames.sh <your worktree> /home/claude/work/gateX1 <a NEW folder under /home/claude/work/<your block>/>`; give it to the suites as `SBITOOL_FRAMES_BUILD`. Run the script WITHOUT `flock`: it takes `/tmp/heavy.lock` itself for each generator, and under an outer `flock` it waits on itself for ever while holding the lock against everybody (this happened on 2026-12-30). If a run was interrupted, give it another new folder.
2. Rebuild the page's tours with the layout's `make_tours.py --page`; correct the counts and action names in the build test.
3. Bring the adapter to the frame's present steps and data.
4. A setting kept per recording: `perRecording: {<frame's id>: <configuration key>}` in the adapter; take its id out of the suite's list of rows without a control.
5. Driver: `run-go` becomes `runStage`; `run-open` and typing into `params-*` become `typeRow`; `problems` becomes `badge-<stage>` then `openProblems`; call `toView('results')` before `live`, pictures, presets or anything read from a drawing. In Results `kit.setParam` is refused outside a `sets` tool.
6. A page with records opens in Results after a reload when its address names no view.
7. Run `host_kit_check.mjs` on the page (copy T98i and the adapter test's mode 'record').
8. A cluster test can copy `_cluster_file` and T98j.

## Your files, and nothing else
`sbitool/web/pages/src/<layout>/`, the built `sbitool/web/pages/<layout>.dc.html`, `sbitool/web/tests/<layout>_*`, `sbitool/tests/test_smoke_tool_page_<layout>.py`. Three page blocks run at the same time and share the host, the driver, the kit and the engines: NONE of you edits them, and none of you rebuilds or commits another layout's page. If you need something of them, STOP that part and report exactly what is missing (which member, which call, what you observed); go on with what does not depend on it. Never reach into the kit's internals from an adapter to get around a gap. The kit's editor is changing the kit in parallel (block 107e): build your page on the kit as it is on your branch; the orchestrator rebuilds every page on the final kit at the gate.

## Rules of the project
- The science is the engines': an adapter passes numbers on and never computes a statistic that an engine should; where it must reshape, the shape is tested against the engine's record. Full notation in comments where a quantity is named (conditioning, subscripts, units).
- Established libraries and the code's helpers first; no new dependency; no hard-coded parameter; separation of concerns as it stands.
- Pure ASCII and LF in every file you write (scan before each commit).
- Every behaviour ships with a test. Verify twice: (a) re-read your diff against each sentence of the SPEC entry that is yours, (b) run the checks and report real output. Never claim a check you did not run.

## Running things
- Suites, from your worktree's root: `PYTHONDONTWRITEBYTECODE=1 SBITOOL_FRAMES_BUILD=<your folder> SBIX_CLONE=/home/claude/sbix SBIX_DIR=/home/claude/sbix SCI_COARSE=/home/claude/sci_coarse REC_FIXTURE=/tmp/rec_fixture_current OMP_NUM_THREADS=2 python3 -m sbitool.tests.test_smoke_tool_<name>`.
- The machine has 2 cores and 7 GB and FOUR implementers are working: every heavy command (a suite, a page build, a browser run, a frame check, a generator) runs as `flock /tmp/heavy.lock <one command>`, the lock taken PER COMMAND, never held for a list. While you wait for the lock, read or write code. Never `nohup ... &`. The harness kills long background commands: run long ones in the foreground with a long timeout. Kill only processes you started. After any interruption trust the disk, not your memory.
- First of all, the baseline: your page suite once on the untouched branch, each failing test with its cause, saved under `/home/claude/work/<your block>/base.txt`.

## Git
Commit small and often; `git push origin <your branch>` after EVERY commit. Trailer on every commit, exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_015FuK9waJUq8JtaZq99jETA

## Final report (plain text, complete: the orchestrator sees only this)
The last commit; for each sentence of 'For every page' and of your layout's paragraph, what was built and the test that shows it; every test of the suite with its result, baseline beside final; every changed or removed test with its reason; every step, setting, panel or tool of the frame that the page does NOT serve, with the reason; every gap met in the host, the driver, the kit, the frame or an engine (what, where, what you did or that it waits); the screens you looked at and what you saw; what you could not run and why.
