# The machinery behind the tool: plan (v1, approved 2026-12-29, D-337)

| Date | Change |
|---|---|
| 2026-12-31 | An addition by the user (D-350), built and gated `[gate: SPEC, 'Blocks E8 and 107f: as built', 'Blocks E8b and V3d: as built', 'Block G4c: as built']`: in Posteriors SEVERAL nodes of one level may be chosen (regions or windows, even all) and the results are shown per node or as the average of the nodes' results (weight 1/K; no average for the stiff and sloppy directions). Blocks E8 and E8b (engine: sets of nodes, the average on read), 107f (kit: a list in which several options are chosen, kit id 46da9c0), V3d (frame), G4c (page, with optional adapter members in the host) merged; sci/tool at the engine blocks, wave-v at 6f3b136; canvas 1798724682-48a9. Decisions D-350, D-351, D-355. The plan's remaining blocks are unchanged: G6, V6/G7, E4, E6 (its list longer), R1, R2, R3. |
| 2026-12-30 | Status, no change of the plan `[gate: SPEC, 'Wave G: the gate']`. Wave G's four analysis pages (Processing, Network diagnostics, Posteriors, Embeddings) run on their two-view frames against the engines: merged into `wave-v` at 9a5b454, kit id f35f400, the gate's results in SPEC. With them: the host for two views (G0, G0b), the kit's items 31 to 37 and Processing's settings per recording (107e), a Problem that names its step, a subregion numbered by its index before removal in every layout (E7, V4b), the frames' follow-ups V3b, V3c. NOT started: G6 (the front page as an application page), V6 and G7 (the builder), E4 (the predictive check: needs the simulator at chosen parameters and the user's agreement on the test), E6, R1 to R3. `wave-v` is not yet merged back into sci/tool. |
| 2026-12-30 | Status, no change of the plan `[gate: SPEC, 'Blocks 107d and X1: as built']`. Block 107d (the Board's stages under one straight track) and block X1 (Neuronal dynamics removed: frames, front page, engine, page, settings, tests) are merged: sci/tool b7d6e7e, `wave-v` 076b81e, kit id e76d70e; the canvas holds the four analyses and the front page on it. Wave G starts with block G0 (the host for two views, Processing's page as the pilot), specified; then the pages of Diagnostics, Posteriors and Embeddings (G3 to G5) and the front page (G6). Not started: V6 and G7 (the builder: its frame cannot be rendered here), E4 (the predictive check, to be built with the mark 'draws do not mix'), R1 to R3. |
| 2026-12-30 | Status, no change of the plan `[gate: SPEC, the 'as built' sections of blocks E1, E2, E3, E5, 107 to 107c, V1 to V5]`: **wave E**: E1, E2, E3, E5 merged into sci/tool; E4 (the predictive check) held: it would use a node's draws, and on the tests' bundle the sampler of a node of 4 or more windows does not pass the mixing rule (D-338; the user's). **Wave V**: the five analyses in two views (V1 to V4 and Processing) and the front page (V5) merged into `wave-v` on kit 7c6ebee and on the canvas for the user's inspection; V6 (the builder's frame) not started: it cannot be rendered on this machine. **Waves G and R** wait for the user's inspection of the canvas, for D6 (a real recording and model) and for the answer on the evaluation's settings (shown as proposed on the front page). |
| 2026-12-30 | The user's answers of 12:34 (D-343, D-344). The layout Neuronal dynamics is DROPPED: blocks V1 and G2 fall away, block X1 removes it (engine, page, frame, front-page entry); four analyses remain. The Board loses the winding connector between its stages (block 107d). The frames "For now ... look ok": wave G may start once 107d and X1 are in. The real project (R2, D6) is the last block, "after everything has been built". No roadmap stage. Open with the user: the evaluation's settings (shown as proposed), the sampler of a node's posterior (kept as it is meanwhile). |
| 2026-12-29 | Status, no change of the plan `[gate: SPEC, 'Block E1: as built', 'Block E5: as built']`: blocks E1 (exclusions per recording) and E5 (the pipeline from the tool) are merged into sci/tool (2059a35, 5e98746). Block E2 is specified (SPEC) and starts after E3 is merged. Block E3 is at its follow-up, with one ruling (D-338: conditionals at a draw run with advice when the node's draws do not mix) and one finding put to the user: on the tests' bundle the sampler of a node of 4 or more windows does not pass the mixing rule. Block E4 (the predictive check) stays held: it takes the node's draws, which that finding puts in question. Block 107 (the Board for one to four stages) and the study of four suites that fail on the base (`wip/threads-fix`) are running. |
| 2026-12-29 | v1. APPROVED by the user with the proposals D1 to D7 of part D (D-337); D6 (the real project) is still his to name. Change to block V0 by the orchestrator: block 106 is not merged into sci/tool; the frames of wave V live on the integration branch `wave-v` until wave G has rebuilt the pages (SPEC, 'Wave V goes on'). Block E6 is dissolved into the blocks whose files its items touch (E3, 107, V1 to V4, G1, G5). |
| 2026-12-28 | v0. Written by the orchestrator on the user's request (D-334), with the scope of D-335 and the decision D-336 (search and training can be started on this computer; the cluster is recommended). Revises `docs/tool/APPLICATION_PLAN_STEP2.md` (approved in D-280) for the two-view design (D-327 to D-333). No implementer starts on it before the user approves it (directive 6) and settles part D (directive 3). |

Reader: the orchestrator of a later session, and the implementers' briefs. Facts tagged `[read]` were read in the repository on 2026-12-28 (sci/tool d29f873); `[gate]` were verified at a gate recorded in `specs/SPEC.md`; everything else is the plan.

## A. What exists today

| part | state | where |
|---|---|---|
| Engines of the five analyses | built `[gate: wave E2, wave P]` | `sbitool/processing.py`, `dyn_engine.py`, `dynamics.py`, `diagnostics.py`, `posteriors.py`, `nodes.py`, `poststruct.py`, `conditionals.py`, `embeddings.py` |
| Project, configuration, records, stepping, problems | built `[gate]` | `project.py`, `toolconfig.py`, `results.py`, `stepping.py`, `problems.py` |
| The server over a project | built `[gate]` | `server.py`, `server_project.py` (port 8765) |
| A layout's steps as a command, and its job text (cluster route of the analyses) | built `[read]`; never run on a cluster, never loaded back through a browser | `steps.py`, `jobs.py` |
| Export sets | built `[read]` | `exporting.py` |
| Builder engine: architecture of a bundle, the search's space, validation by the pipeline's validator, read and write of the search block | built `[read]` | `builder.py` |
| One call that runs the pipeline on a project (smoke, dry run, chain) | built `[read: SPEC block 55]` | `run.py` |
| The local runner (PBS's four commands over local processes) | built `[read: SPEC block 56]` | `runner_local.py` |
| The model bundle: read, check, inference, training records | built `[read]` | `bundle.py`, `model.py`, `infer.py`, `verify.py`, `training_info.py` |
| The joint DSN and NPE: search, training of the best fit, evaluation | built, in the PIPELINE, maintained by the pipeline chat `[read]` | `hpc/pipeline/` (branch `sci/pipeline`) |
| The host of the pages and the page builder | built `[gate: 96, 96b to 96e]` | `web/host/kit_host.js`, `figures.js`, `web/pages/src/build_pages.py` |
| The five analysis PAGES | built on the ONE-view design, kit bd7ee79 `[gate]` | `web/pages/{processing,dynamics,diagnostics,posteriors,embeddings}.dc.html` |
| The front page's model of the project | built `[read]`; the page itself is not | `web/front_model.js`, `web/opening.js` |
| Older pages (blocks 52 to 54) | still served; to retire with the user's yes | `web/pages/{analysis,session,workbench}.dc.html` |
| Frames | Processing in two views with the Board (branch `wip/block-106`, not merged); the four other layouts in one view; front page, builder, preprocessing tutorial, logo | `docs/tool/prototype/` |

Not built anywhere: the front page and the builder as application pages; starting the pipeline (search, training, evaluation) from the tool and bringing its model back; the posterior predictive check (block 92, held); exclusions per recording; the choice of the regions and windows fed to the posterior; any run on a real model and a real recording at real size; the cluster round trip; the final independent check (block 105).

## B. The waves

Each block: one implementer (Opus), its own files, its interface written in `specs/SPEC.md` before it starts, a smoke test, the gate by the orchestrator. Heavy suites serialise on this machine (2 cores), so a wave's wall time is set by its tests.

### Wave V: the two views in every layout (frames; design first)

| block | what | depends on |
|---|---|---|
| V0 | merge block 106 (the kit's two views, the Board, Processing) into sci/tool; pages rebuilt on the new kit id only where they still pass (the Processing PAGE is rebuilt in wave G) | the user's OK on the refined Board |
| V1 to V4 | Neuronal dynamics, Network diagnostics, Posteriors, Embeddings in two views: stages, icons, one line of values per step, the check preset, `sets` tools where something is discarded on a picture; Results by D-330 (names and values; the rest behind the info button). Posteriors gains the stage 'Regions and windows' before the evaluation | V0 |
| V5 | the front page frame: one entry per analysis (it opens Settings while nothing is computed, Results otherwise); the Model part (builder, search, training, evaluation) with its two routes and the recommendation of the cluster; fewer words (D-330) | V0 |
| V6 | the builder frame on the current kit, in the same two views: Settings = the architecture and the search's space; Results = the search's trials and the training, as records | V0 |

The user inspects V1 to V6 on the canvas before wave G starts.

### Wave E: what the engines lack

| block | what | science to settle (part D) |
|---|---|---|
| E1 | exclusions per recording: electrodes and whole subregions excluded for ONE recording (today one list for the whole project); read by Processing and by every analysis that takes its windows | D1 |
| E2 | the regions and windows fed to the encoder and the NPE: a selection stored in the configuration (by subregion, by time, flagged windows), shown and checked before the evaluation; the node's set of windows follows it | D2 |
| E3 | a node's conditionals: the point they are taken at and the range of their grid | D3 (held since 2026-12-23) |
| E4 | the posterior predictive check (block 92) | D4 (held) |
| E5 | the pipeline from the tool: an engine `pipeline` in the server that starts the smoke tests, the dry run and the chain through `run.py` on this computer (the local runner), reports progress from the pipeline's own state and stops it; writes the job folder for the cluster; 'Load results' brings back the model bundle and the run's records into the project. The tool trains with the pipeline's code only | D5; an agreement with the pipeline chat on what progress the pipeline records |
| E6 | small debts recorded at the gates: `grid_needed` never prints a number above the maximum; `expected_cost` independent of the machine's load; raw floats in one engine sentence; the raster and pooled traces cached; `emb_data.py` fixes its threads; every frame check awaits `host`, `pageNeeds`, `pageFaults`; `exporting.py` accepts panels without a step | none |

### Wave G: the pages on the two views

| block | what | depends on |
|---|---|---|
| G0 | the host for two views: the phase from the records, a stage's run (its steps in order), 'Computed with' from the records, a `sets` tool as a configuration write, the out-of-date bar; the shared browser driver | V0 |
| G1 to G5 | the five analysis pages rebuilt from their two-view frames: adapter, tours, tests Txa to Txg rewritten for Settings and Results | G0, V1 to V4, E1 to E3 |
| G6 | the front page as an application page (block 103): create and open a project, its recordings and their levels, the workflow with one entry per analysis, the Model part, Summary and saving | V5, E5 |
| G7 | the builder page (block 104) | V6, E5 |
| G8 | the older pages of blocks 52 to 54 retired in one commit | G1 to G5, the user's yes |

### Wave R: for real

| block | what | needs |
|---|---|---|
| R1 | the cluster round trip: a layout's job folder written by the tool, run on the cluster by the user, its results loaded back; the same for the pipeline's job | the user runs it on davinci; the cluster-side checks of the `hpc-git-delivery` skill |
| R2 | one real project at real size: a real model bundle and a real recording through every page; timing and memory | data from the user (D6) |
| R3 | the final independent check (block 105): Opus testers that wrote none of the code, over the assembled application: every number against the pipeline's functions, every key written, the notation the same in every layout, every word the same for the same thing; then the change report (directive 8) | everything above |

Order: V0, then V1 to V6 in parallel with E1 to E6; the user's inspection of the frames; G0; G1 to G7; R1 to R3. Outside this plan, on the roadmap and not asked for here: the community hub (S8), the test on LindDUP as a study (S9), the release (S10).

## C. What the two views change in what is already built

- The engines do not change for the views: a stage is a set of steps run in order, and the engines already run step by step.
- The server gains nothing for the views except what E5 adds.
- The pages' adapters and browser tests are rewritten (wave G): the Run card and panel they drive are gone in a two-view layout.
- The kit's contract gains the Settings view and the rule of D-330.

## D. To settle with the user before any logic is written

| # | question | the orchestrator's proposal |
|---|---|---|
| D1 | What is discarded, and for whom. Today `processing.excluded_electrodes` holds for the whole project, and a subregion can only be dropped by excluding its electrodes and lowering the number of subregions, also for the whole project | exclusions per recording, of electrodes and of whole subregions; an excluded subregion forms no windows and no other subregion takes its place |
| D2 | What 'the regions and the windows to feed the joint DSN and NPE' can select | whole subregions, a span of time, and the windows the pipeline flags; the selection is part of the configuration and is shown before the evaluation |
| D3 | A node's conditionals | taken at draws of the node's own posterior (one for the picture, the correlation matrix averaged over many, as Goncalves et al. 2020 do); the grid spans the node's draws |
| D4 | The predictive check: which draws, how many windows, where the simulations run | the node's recommended draws; 400 windows; the cluster |
| D5 | A local search and training: any limit | none imposed; the tool shows the estimate and the recommendation before the start, and uses all cores but one |
| D6 | The real project of R2 | the user names a recording and a model bundle |
| D7 | Words: 'Out of date' and 'A job for the cluster', or 'Stale' and 'The HPC' | the first pair, everywhere |

## E. Risks

- The pipeline's progress while it trains: the tool can only show what the pipeline records. E5 starts with reading what `hpc/pipeline/state.py` holds; anything missing is asked of the pipeline chat, not rebuilt in the tool.
- A local training can run for hours: the server must survive a closed browser (the run is a detached process; the page finds it again on reload, as it already does for a running step).
- Real sizes are untested: R2 may send blocks back to their engines.
- Two chats write to sci/tool: every block fetches before it starts and the orchestrator merges.
