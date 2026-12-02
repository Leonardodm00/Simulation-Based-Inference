# Implementing everything agreed (D-226): plan and state

| Date | Change |
|---|---|
| 2026-11-30 | v1. Written at the start of the work, after wave G's first merges. Waves G, H, I (the package), P (the pipeline side), V (the viewer). |
| 2026-12-02 | v26. D-242 (the user, 14:49): the front page gains substep icons, animated step icons, labelled data sources, a flexible Summary and saving, and projects (a name and a folder holding all that is generated locally; the project control takes the workflow control's place, which moves right); a loading background of dotted waves in three versions. Contract V16 and V17 written (7feff20). Running: the front page implementer (wip/frame6-main) and the loading-background implementer (wip/frame6-load), beside the kit fixes (wip/kit3) and the four layouts still being rebuilt (Processing, Neuronal dynamics, Posteriors, Embeddings); Network diagnostics on the kit is merged (ebcf1a1) and on the canvas. Carried to the engines' step: every writer puts its files under the project's folder; the session knows several labelled sources; the layouts' subject chooser groups recordings by label; D-206 amended (a project always has its project file). |
| 2026-12-02 | v25. D-241: parameter names are the loaded model's data (placeholders in the frames). The front page of D-240 is merged and published (2815394; canvas 1796213094-702d). THE KIT is gated and merged (009922e): docs/tool/prototype/frames/shared/kit/ (kit_core.js, kit_markup.html, kit.css, kit_draw.js, kit_view.js, kit_nav.js, kit_colors.*, kit_build.py, kit_check.js, README.md = the interface, demo/); demo frame /home/claude/work/frames_d232/kit/KitDemo.dc.html (not on the canvas). STEP B RUNNING, five implementers on the kit: wt-m-proc (Processing, V12), wt-m-dyn (NEW Neuronal dynamics, V13, frames/dynamics/), wt-m-diag and wt-m-emb (V15), wt-m-post (V14: pairs for any number of parameters, conditional distributions, posterior predictive check); branches wip/frame5-*; briefs /home/claude/work/frame_brief_kit.md. A layout that needs something the kit lacks STOPS AND REPORTS: the orchestrator then extends the kit ONCE for all (a kit fix is a quick fix or a resumed kit agent, then every worktree is fast-forwarded). After the gates: merge, tours, add a Dynamics board to the LIVE canvas.json (read it first), publish, the user looks. Kit findings to tell the user: with colour only, from about 7 colours on some pairs nearly merge for colour-blind readers; every configuration key of the new sections is a proposal (config.py has no processing / dynamics / diagnostics / embeddings sections); the HPC job's command line (python3 -m sbitool <id> --config ... --steps ...) is proposed. |
| 2026-12-02 | v24. D-240 (the user's review of the six frames): GENERAL directives for all layouts and per-layout changes; contract section GD0-GD11 and V11-V15 (b4f2b86). ORDER OF WORK: (A) RUNNING NOW: the shared kit (worktree wt-k-kit, branch wip/kit, frames/shared/kit/, demo KitDemo.dc.html, output /home/claude/work/frames_d232/kit/) and the front page (wt-k-main, wip/frame4-main: circles x1.8, legend behind an information button). (B) WHEN THE KIT IS GATED AND MERGED: five implementers in parallel rebuild on it -- Processing (V12), the NEW Neuronal dynamics layout (V13, frames/dynamics/), Posteriors (V14: pairs for any number of parameters, conditional distributions, posterior predictive check, the run's checklist), Network diagnostics and Embeddings (V15: 1D/2D/3D views). Each is told: read kit/README.md, supply panels / params / steps / data, do not fork the kit. (C) gate, merge, tours, canvas (add a Dynamics board to the LIVE canvas.json), publish, the user looks. ASKED OF THE USER: the model's parameter names, units, prior ranges (GD11; placeholder table until then). The builder is not touched. The engines (step 2 of D-233) still wait for the user's approval of the frames. |
| 2026-12-01 | v23. The three results layouts are gated, merged and PUBLISHED (Posteriors e46b5d8, Diagnostics e43f8c1, Embeddings this commit; the canvas has a results row at y 3520). ALL SIX FRAMES of D-232 / D-236 / D-238 are on the canvas; no implementer is running. WAITING for the user's look. Then step 2 of D-233 (engines), now larger: traces by stage and electrode list with overlays; a processing run plan (local / HPC job text); the workflow's state with substeps; the search's ranges with sci/pipeline's block-62 validation and the problems catalogue; the diagnostics' arrays (npe_diagnostics, npe_local, joint_diagnostics, replicate_statistic); the embeddings' arrays and the gate / witness (npe_misspec); the posterior's structure (correlation, eigen-directions). Open items collected from the frames' reports: parameter names, units and ranges come from the model file only (frames show theta 1..d on the 0-to-1 scale); explanation ids missing for GP seed, training seed, GP noise sigma and for the Embeddings and Posteriors view options (texts to write); shared/panels.json has no entries for the four new layouts (kept inside each frame); the Summary window of the front page still shows the old illustrative table; the HPC job of Processing is a proposal (no pipeline stage reads it); old boards Analysis and PrepBench still on the canvas until the user approves Processing. |
| 2026-12-01 | v22. D-239: inference settings in the Posteriors layout, Summary stays. Gated, merged and PUBLISHED to the canvas: the front page (66ce696; canvas 1796143059-3707), the builder (51ae3e6; 1796147073-41cb; in Search ranges the camera frames the range, an [orchestrator] rule in the contract), Processing (this commit). Still running: wt-h-diag, wt-h-post, wt-h-emb (the three results layouts; additions sent to diag and post: what the removed Model / Inference / Posterior windows held). When they are gated: merge, tours, add the three boards to the LIVE canvas.json (read it from the artifact first: the user moves boards; viewer/canvas.json has them at y 3520), publish. The canvas gets versions the user makes: always publish over the live version and never send a stale canvas.json. Carried into the application: the Run panel's HPC job is PROPOSED (no stage of hpc/pipeline reads a 'processing' section; nearest real_extraction); the navigator's window is limited to the preview span; nine region colours per palette in frames/processing/region_colors.json. |
| 2026-12-01 | v21. D-238 (17:16): Optimisation AND Training steps removed from the front page; one Results step with three substeps and three new layouts (network diagnostics, posteriors, embeddings) replaces Model, Inference, Posterior; Processing gets y axes on all statistics and a local / HPC run panel. D-237 [orchestrator]: the builder mirrors sci/pipeline's block-62 validation. Literature note written: docs/tool/RESULTS_LAYOUTS_WHAT_TO_SHOW.md; contract V8, V9, V10 (b5f8086). RUNNING, six implementers: wt-g-proc (Processing: gate round + V8), wt-g-main (front page: V6 done at eda9308, now V6.4 corrected + V9), wt-g-build (builder: V7 with D-237), wt-h-diag, wt-h-post, wt-h-emb (the three new frames; branches wip/frame3-*; outputs /home/claude/work/frames_d232/{diag,post,emb}/). After the gates: merge, tours/tutorials copies, canvas.json with the three new boards, publish (last canvas version 1796126753-5406). Noted from the front page's V6 report: steps per epoch are not shown (no key holds the training rows; the code's formula is ceil(passes / epochs x n_train / b_sim), run_joint_arms.py --passes, not the contract's ceil(rows / batch)); GP seed, training seed and GP noise sigma have no explanation id in explain_ids.json (texts to add). |
| 2026-12-01 | v20. The user reviewed the frames: builder drawing restored (D-234), flow added to the range drawing and the builder approved (D-235), then a second review of all three (D-236; rules V5-V7 at the end of the frames' contract, 76e8c0d). Running: the three frame implementers resumed (worktrees wt-g-proc, wt-g-main, wt-g-build; branches wip/frame2-*; outputs /home/claude/work/frames_d232/). After their gates: merge, copy tours/tutorials, publish to the canvas (last version 1796126753-5406), the user looks; the engines (step 2 of D-233) start only after that. OPEN with the user: the builder at 1100x760 (largest flow under the right panel; options given). |
| 2026-12-01 | v19. Step 1 of D-233 done: the three frames (front page, Processing, builder) built, gated in two rounds, merged (3b22072) and PUBLISHED to the design canvas (version 1796120683-8626; the Arms board removed, a Processing board added). WAITING for the user's one look. Then step 2 (engines: traces by stage and electrode list with spikes and burst intervals; the workflow's state; the search's ranges), step 3 (drawings; shell with settings menu and right menus), step 4 (pages), step 5 (independent check, change report). Carried into the application from the frames' gate: no whitening stage exists in any engine; the analysis layout's ISI distribution, burst list and one-electrode train panels are not in the Processing frame. |
| 2026-12-01 | v18. The third independent check returned (report 2026-12-01_0803 at 95b9bd1, PASS WITH ISSUES; 29 of 29 suites; its tests on branch tester/2026-12-01_d226c): F1 MAJOR (the session page threw on a bundle with the draft card) and F3 fixed, F2 already gone with the excluded-list fix, F4 a note; the reproducers pass on the fixed tree. The front page's frame is back and gated (wip/frame-main 72f90e8; frames in /home/claude/work/frames_d232/main/final/); at its merge frames/tours/main.tours.json and main.md are to be replaced by viewer/'s new ones and the README's viewer row updated. Waiting for the Processing and builder frames before publishing all three to the canvas. |
| 2026-12-01 | v17. Wave P done and delivered: Sbi-extractor `feat/real-arm-parity` at 78ec33a (its SPEC Blocks 11 and 12: `mfr_max` on the real arm, optional and byte-identical without it; the banks' sidecars record `provenance.extraction`), `sci/pipeline` at b4584cf (Block 77: `CohortConfig.mfr_max`). The two repositories must be pulled together on the cluster. The session's checkout /home/claude/sbix stays at 0ff531d (the tool's suites read it) until the third tester ends. The excluded-list fix is merged (a64fbd6). Still running: the three frame implementers, the third tester. |
| 2026-12-01 | v16. The user reworked the viewer (D-232) and approved a stepped plan, frames first (D-233). Running now: three frame implementers (worktrees wt-f-proc, wt-f-main, wt-f-build; branches wip/frame-*; rules V1-V4 at the end of prototype/frames/shared/CONTRACT.md; outputs under /home/claude/work/frames_d232/); the third tester (wt-tester-d226c); wave P's two implementers (Sbi-extractor wip/mfr-max and wip/bank-extraction, sci/pipeline wip/pipe-mfr-max; D-231). Parked: branch wip/excluded-read (the server reads a listed value; the session page reads the engine's excluded list at mount) until the session page's suite passes on it. AFTER the frames: publish them to the design canvas (project/<Name>.dc.html, canvas.json), the user looks once, then steps 2 to 5 of D-233. The Arms frame and the old workbench/analysis pages are superseded by D-232; blocks 52 and 53 will be replaced by one Processing page. |
| 2026-12-01 | v15. Block 54 merged: the three pages of the viewer run on live engines. Open small fix: `Session.excluded` is a property listed in the server's METHODS (404). NEXT: an independent check of blocks 54 and 76 and of the shell's fix; wave P (the pipeline side); then what the entries list as NOT BUILT. |
| 2026-12-01 | v14. Block 76 merged; block 54's agent told to merge sci/tool and finish the standard, expert and author layers. D-230 logged (no batch-size setting). |
| 2026-12-01 | v13. Block 54's implementer stopped before writing: the session engine gave only the pooled result; settled as block 76 (running), block 54 building what does not need it. When 76 returns: gate, merge, message block 54's agent to `git merge sci/tool` and finish. |
| 2026-12-01 | v12. Block 54's SPEC entry written and its implementer launched. The second tester's report and tests: branch tester/2026-12-01_d226b. Next for the orchestrator while it runs: wave P's SPEC entries. |
| 2026-12-01 | v11. The second independent check returned (report 2026-12-01_0246, at 9b11836: PASS WITH ISSUES; all 28 suites pass through `sbitool smoke`; every finding of the first check fixed but the known F6). Its one MAJOR (the analysis page drew stale values after a setting was changed in the workbench) is fixed in the shell by the orchestrator and its reproducer passes; its notes are settled in the SPEC. Step (1) of v10's list is done; next is (2) block 54, then (3) wave P. |
| 2026-12-01 | v10. Block 53 merged (3daca1e): both working layouts run on a live engine. On the merged tree the orchestrator ran, under the lock, the two page suites, the web suite and the draw suite through `sbitool smoke`: all pass (page_workbench 61 s, page_analysis 3/3 in 61 s, web 3/3, draw 3/3). NEXT, in this order: (1) a second independent check, of blocks 52, 53, 73, 74, 75 (incremental since 34981c8); (2) block 54, the session's pages (needs its SPEC entry: the result, the windows and the model's views on `Session`, in the pages' format, from the prototype's viewer frame); (3) wave P, the pipeline side (P1, P2: SPEC entries in the Sbi-extractor's SPEC.md and on sci/pipeline first; another chat works on sci/pipeline: fetch and rebase); (4) what is listed as NOT BUILT in the entries of blocks 51 to 53 and 75 (the tours, the probe's zoom, a hook per member in the inference for its progress, methods that take the recording's name); (5) the change report to the user. Small: the workbench page's suite prints a table `sbitool smoke` cannot read (its counts show as "-"). |
| 2026-12-01 | v9. Block 75 merged: the independent check's findings are fixed (F6 left as known). Running: block 53. Machine rule from now on: run a suite as `flock /tmp/heavy.lock <command>`; the suites take no lock themselves. |
| 2026-12-01 | v8. Block 52 merged (eb0e648): the data-analysis page on a live engine. Running: block 53 (the workbench page), block 75 (the fixes after the check). |
| 2026-12-01 | v7. The independent check returned (PASS WITH ISSUES); its findings settled as SPEC block 75, running; S1, S3, S4 corrected in the SPEC text. Blocks 73 and 74 were merged after the tested commit and are smoke-tested only. |
| 2026-12-01 | v6. Block 74 merged (de2f5f3), on the five issues block 52's implementer raised before writing (D-229); the two pages told to merge sci/tool and finish; the cloud environment restarted once (agents told to re-read their files). |
| 2026-12-01 | v5. Block 73 merged; blocks 52 and 53 running in parallel (each owns its page and its own line of shell.js); the independent check still running. Next after them: gate and merge, settle the check's findings (directive 7), block 54 (the session's pages), the pipeline side (P1, P2), then the change report. |
| 2026-12-01 | v4. Blocks 68 and 72 merged; block 73 running; the independent check running; SPEC entries of 52, 53, 73 written. |
| 2026-12-01 | v3. Blocks 50, 51, 60, 61, 65 (with the session), 70, 71 merged; 68 and 72 running; the front end's pages split into 52, 53, 54 over the drawings of block 72. Decisions logged: D-226, D-227, D-228. |
| 2026-11-30 | v2. State after the merges of 55, 56, 59, 61, 64, 65, 67, 69; the viewer split into waves V1 to V5 (blocks 67 to 71, 50, 51-54); the server's framework. |

Reader: a later session that picks the work up. The contract of every block is its entry in
`specs/SPEC.md` (section 5); this file only says in which order the blocks are built, what state each is
in, and what was settled on the way. Update the state table in the same turn as a merge.

## State of the blocks

Branch `sci/tool` unless said otherwise. "impl" = merged; "checked" = the independent check of its wave
passed.

| Wave | Block | What | Files | State | Commit |
|---|---|---|---|---|---|
| - | 63 | upper rate threshold in the extraction | schema, windows, card | impl (inline) | 1702cda |
| G | 57 | `python3 -m sbitool smoke` | smoke.py | impl | bbc2cff |
| G | 58 | folders of recordings; saved results | recordings/listing.py, cache.py | impl | 1a1c339, 1deb8ec |
| G | 59 | band-pass and reference before detection | recordings/si.py, schema.py | impl | 3bd1389, ef07a92 |
| G | 64 | burst statistic | bursts.py, session.py | impl | bb5a31f, fb56eec |
| H | 56 | local runner | runner_local.py | impl | 1512f50, 102ff62 |
| H | 60 | noise level and peak amplitude per electrode | si.py, interfaces.py, session.py | impl | a85ccec |
| H | 61 | W and smoothing checked against the bank | export.py, schema.py | impl | 88d6d6d |
| H | 65 | the bundle's preprocessing reaches the reader (and the session) | windows.py, infer.py, session.py | impl | 8689e8e, 631af17 |
| I | 55 | `python3 -m sbitool run` | run.py | impl | 867f46a |
| V1 | 67 | the computations of the working layouts | analysis.py | impl | 03effd4 |
| V1 | 69 | what a recording object records about itself | recmeta.py | impl | b5b67df |
| V1 | 71 | the progress record | progress.py | impl | c4589f8 |
| V2 | 70 | the panels' numbers from a recording | panels.py, session.py, export.py | impl | 5cdcb9e |
| V3 | 68 | the workbench engine | workbench.py, si.py | impl (the real server run on it by hand) | 24a7e91 |
| V4 | 50 | the server and the command `view` | server.py | impl (fake engines only) | c0a9e84 |
| V5 | 51 | the application's frame (runtime, client, data layer, shell) | sbitool/web/ | impl | a268165 |
| V6 | 72 | the panels' drawings (`window.SbiDraw`) | web/draw.js | impl | 5b7b48d |
| V7 | 73 | two additions to the engine (the whole-well histogram; the compliance sidecar by its path) | analysis.py, workbench.py, server.py, web/draw.js | impl | 2dfce5d |
| V7 | 74 | the electrodes' status (hand, below, above; D-224, D-229) and four additions the pages need | panels.py, workbench.py, server.py, recmeta.py, web/draw.js | impl; the drawings' browser check T72c NOT RUN after it (with the user) | b035587, e271ef3 |
| V7 | 52 | the data-analysis layout on recordings | web/pages/analysis.dc.html, web/pages/src/analysis/ | impl (its suite 3 of 3: the implementer's run; the orchestrator looked at one screenshot and ran the file check only) | 458c85b, 53c5465 |
| V7 | 53 | the preprocessing workbench on recordings | web/pages/workbench.dc.html, web/pages/src/workbench/ | impl | f5aeb36 |
| V8 | 76 | what the session gives of an inference and of its model | session.py, server.py METHODS | impl; no batch setting (D-230: the batch size changes the draws) | a10eb0a, a7972fe |
| V8 | 54 | the session's page (sec. 2.8's layers on a live Session) | web/pages/session.dc.html, web/pages/src/session/, new functions of web/draw.js | impl | dfecdc5 |
| - | - | the engines use the store (58) and the progress record (71) in the session; the builder, the arms, the guided flows of the prototypes | - | not planned in detail yet | - |
| P | P1 | `mfr_max` on the real arm of the Sbi-extractor (cohort field, fragment, manifest; recorded on the sim arm, D-227) | Sbi-extractor repo (branch feat/real-arm-parity); `hpc/dsn/cohort.py` on `sci/pipeline` | impl | 78ec33a / b4584cf |
| P | P2 | the banks' sidecars record `provenance.extraction` (read by block 61) | Sbi-extractor `export_windows/bank_export.py`, `bank_real.py`; `hpc/joint/stage1/build_latent_bank.py` on `sci/pipeline` | impl | 78ec33a |
| - | - | the independent check of the package (an Opus agent that wrote none of it) | report specs/test_reports/2026-12-01_0052_incremental.md; its spec tests on branch tester/2026-12-01_d226 | DONE at 34981c8: PASS WITH ISSUES (F1 MAJOR: session jobs fail, no `progress` argument; F2-F4 MINOR; F5-F7 NOTE; S1-S6) | 9aa579e |
| V7 | 75 | the fixes after that check (F1, F2, F3, F5, S5, F7, F4) | session.py, listing.py, cache.py, panels.py, requirements.txt, two suites' lock and table | impl; the tester's four failing reproducers pass | 9fa1025 |

## Procedure (the coding directives, in short)

SPEC entry with the full interface -> contract commit with stubs -> one worktree per block
(`git worktree add ../wt-<w>-<n> -b wip/tool-block-<n> <contract commit>`, never pushed) -> one Opus
implementer per block, launched together -> issues settled by the orchestrator, SPEC corrected first ->
gate (only its own files; the orchestrator re-reads the diff against the entry and runs the suite) ->
merge `--no-ff` -> an independent Opus check of the whole wave -> statuses, roadmap, decision log, change
report to the user. Heavy commands under `flock /tmp/heavy.lock` (2 cores, 7 GB); since block 75 no suite takes that lock itself.

## Settled on the way (each also in its SPEC entry; the science ones in the decision log)

| What | Settled as | Where |
|---|---|---|
| Upper rate threshold on simulated data | recorded, never applied (D-005 extended); applied on recordings only | D-227 |
| Block 64, the parameters' bounds | those of sec. 2.8 (a > 0, b >= a, g >= 0, D_min >= 0, m >= 2), not "all > 0" | SPEC block 64, 2f5a43d |
| Block 64 and block 49's T49b | `STAT_KEYS` keeps three keys, `BURST_STAT_KEYS` added; T49b compares block 49's three keys | SPEC block 64 |
| Block 58, a folder recording's name | its whole base name (what `recordings.read` names it), not its stem | SPEC block 58, 6210977 |
| Block 56, the hand-over to a runner | none needed in the sequencer: `hpc/pipeline/pbs.py` already takes its four commands from PATH or PIPELINE_QSUB etc.; the local runner is those four commands | SPEC block 56 |
| Block 55, the dry run | the entry point's own (plan and refusals, trains nothing); a reduced chain that trains is not invented | SPEC block 55 |
| Block 61, a bank written before the record | accepted; the manifest's `provenance.extraction_vs_bank` says what was not compared | SPEC block 61 |

## The viewer (wave V): what the outlines do not cover yet

Read 2026-11-30: `Session` (block 49) needs a bundle; the prototypes' Preprocessing workbench and Data
analysis layouts work on a recording without one (raw voltage, band-pass and reference tried live,
detection, statistics, ISI, box plots, maps across cultures). So the viewer needs, before its server:

1. a workbench engine (plain data in and out, no network, as block 49 is): a folder of recordings
   (block 58's listing), raw traces by span and electrode with block 59's steps, detection with block 60's
   noise and amplitudes, the statistics of blocks 49, 60 and 64, the ISI histogram, the whole-well curve
   and the box-plot summaries of D-224, every result through block 58's store;
2. the server (block 50) over both engines;
3. the front end (blocks 51 to 54), taking its drawing code from the prototypes' frames
   (`docs/tool/prototype/frames/`), which are checked against `shared/CONTRACT.md`.

Installed here (2026-11-30, `pip list`): Flask 3.1.3, Werkzeug 3.1.9, Starlette 1.7.0, uvicorn 0.54.0.
Choice for block 50 (to be written in its entry): Flask. Compared with Starlette + uvicorn: both serve static
files and JSON on 127.0.0.1; the engines are synchronous and not thread-safe, so async handlers buy nothing;
Flask's test client needs no extra package (Starlette's needs httpx, not installed), so the server is tested
without a socket. Long calls: one worker thread and a polled job record (block 71), no websocket.

## Open with the user

- Keep or relax the draws bound of D-219 (overrides below 4 d_theta refused).
- "Burst detection" as a roadmap theory topic.
- The two prototypes share only planted spike trains, not one recording (the user: not important for the
  prototype, D-225).
