# The working machine: how its state is rebuilt, and what must never live only on it

| Date | Change |
|---|---|
| 2026-12-23 | v1. Written after the session's cloud environment was REPLACED (2026-12-23, about 14:20 CET) and everything that was only on it was lost: the unpushed branches of three blocks (96e merged locally, 100c and 101b in progress), the renderer's single-thread copy, the briefs, the notes, the frames' build folder, the proof pictures. What was pushed survived (sci/tool f80da97, main). |

## Rule (binding for the orchestrator and every implementer, from 2026-12-23)
- COMMIT EARLY, PUSH EVERY COMMIT. An implementer pushes its own branch to `origin` after each commit (`git push -u origin wip/block-<n>...`);
  the orchestrator pushes every merge at once. "Nothing pushed" is no longer a rule: a branch that is only on the machine can vanish.
  A `wip/` branch on the remote is not merged work: only the orchestrator merges into `sci/tool`.
- Tools, briefs and notes that the work needs live IN THE REPOSITORY (this folder, `docs/tool/prototype/render/`), not in `/home/claude/work`.
- `/home/claude/work` and `/tmp` hold only what can be made again: pictures, build folders, logs.

## Rebuild (verified by running on 2026-12-23 where marked [run])
1. Clones [run]: `/home/claude/simulation-based-inference` (main: the decision log) exists with the session; fetch the branches
   (`git fetch origin sci/tool:refs/remotes/origin/sci/tool sci/coarse:refs/remotes/origin/sci/coarse sci/pipeline:refs/remotes/origin/sci/pipeline`),
   then `git worktree add -B sci/tool /home/claude/tool origin/sci/tool` and `git worktree add --detach /home/claude/sci_coarse origin/sci/coarse`.
   The extractor [run]: `/home/claude/sbi-extractor` exists with the session but on `main`, which has NO `extractor/` folder; the
   suites need its branch `feat/real-arm-parity`: `git -C /home/claude/sbi-extractor fetch origin feat/real-arm-parity:refs/remotes/origin/feat/real-arm-parity`,
   `git -C /home/claude/sbi-extractor worktree add --detach /home/claude/sbix_parity origin/feat/real-arm-parity`,
   `ln -sfn /home/claude/sbix_parity /home/claude/sbix` (found by block 96's implementer; done 2026-12-23).
   An implementer's worktree: `cd /home/claude/tool && git worktree add -b wip/block-<n> /home/claude/wt-<n> sci/tool`.
2. Python [run]: numpy, scipy, scikit-learn, flask, matplotlib, pillow, threadpoolctl are there; install
   `pip install --break-system-packages sbi==0.27.0 spikeinterface h5py scikit-optimize safetensors==0.8.0` (sbi as
   `hpc/requirements.txt` pins it; then `pip install --break-system-packages torch==2.15.0`, the version the SPEC records (sbi alone brings the newest torch from PyPI); the PyTorch index is not reachable
   from this machine).
3. The renderer [run]: `cp -r /home/claude/tool/docs/tool/prototype/render /home/claude/work/proto/render && cd /home/claude/work/proto/render && npm install`
   (Chrome is `/usr/bin/google-chrome`). `render.js` is the plain renderer, `render_exact.js` the one on ONE raster thread: use it for
   every pixel comparison (its first screenshot sometimes times out: repeat that run).
4. The suites' environment: `PYTHONDONTWRITEBYTECODE=1 SBITOOL_FRAMES_BUILD=/home/claude/work/frames_d232 SBIX_CLONE=/home/claude/sbix
   SBIX_DIR=/home/claude/sbix SCI_COARSE=/home/claude/sci_coarse OMP_NUM_THREADS=2`; a suite is `python3 -m sbitool.tests.test_smoke_tool_<name>`
   from `/home/claude/tool`. `REC_FIXTURE` is the tests' REAL model bundle (the cluster pipeline run end to end with a fake scheduler,
   about 2 minutes): build it ONCE with `python3 docs/tool/briefs/build_fixture.py /home/claude/tool 6` [run], which prints its folder
   (`/tmp/rec_fixture_<random>`; do not move it: its configurations hold absolute paths), and export `REC_FIXTURE=<that folder>`. Without it
   every suite builds its own. The wrapper sets the search's `gp_seed` to 6: with the pipeline's own value the bundle's build depends on the
   last digits of two losses and fails on some machines (`rec_fixture_gp_seed.patch` in this folder is the one-line fix proposed for the
   pipeline's test file `hpc/pipeline/tests/rec_fixture.py`; not applied on sci/tool: the pipeline is another chat's).
5. The frames' build folder `/home/claude/work/frames_d232` [run 2026-12-23, about 25 minutes], from `docs/tool/prototype/frames`,
   with `OMP_NUM_THREADS=2` (`emb_data.py`'s t-SNE differs with one thread) and `B=/home/claude/work/frames_d232`:
   - first `mkdir -p /home/claude/work/proto/bench && (cd bench && python3 bench_meta.py && mv bench_meta.json /home/claude/work/proto/bench/)`
     (the Processing data script reads it; it writes into the repository's folder: move it out);
   - `cp bench/ref/bench_ref.json /home/claude/work/proto/bench/` (the Processing page's T98b reads it there). The file is KEPT IN THE
     REPOSITORY because its script `bench/bench_ref.py` no longer runs on today's code (it builds a `Session` by hand); it was made
     on 2026-12-23 by block 96's implementer from the `sbitool` of commit 782d8fd, the last that changed the script;
   - `(cd processing && python3 proc_data.py; python3 gen_proc.py $B/proc)`;
   - `(cd dynamics && node dyn_dump.js; python3 dyn_data.py $B/dyn/data; python3 gen_dyn.py $B/dyn)`;
   - `(cd posteriors && python3 post_data.py $B/post/data; python3 gen_post.py $B/post)`;
   - `(cd diagnostics && python3 diag_data.py $B/diag; python3 gen_diag.py $B/diag)`;
   - `(cd embeddings && python3 emb_data.py $B/emb; python3 gen_emb.py $B/emb)`;
   - `(cd shared/kit/demo && python3 demo_data.py $B/kit/data; python3 gen_demo.py $B/kit)`.
   The front page (`viewer/gen3.py <dir>`) and the builder (`BUILDER_OUT=<dir> python3 builder/gen_builder.py`, which needs its tours
   and space files) are regenerated when the canvas is updated [run 2026-12-23 on kit bd7ee79]:
   - the pipeline's code, read by both checks: `git -C /home/claude/simulation-based-inference worktree add --detach /home/claude/wt-pipeline origin/sci/pipeline`;
   - front page: `(cd viewer && python3 gen3.py $B/main)`, check `MAIN_DIR=$B/main node viewer/main_check.js`;
   - builder: `export BUILDER_OUT=$B/builder PIPELINE=/home/claude/wt-pipeline THREE_BUNDLE=/home/claude/work/builder/bundle/three-bundle.js`, then in `builder/`:
     `python3 tours_src.py; python3 gen_builder.py; python3 -I space_check.py /home/claude/wt-pipeline; node frame_check.js`;
   - the Three.js bundle of the canvas is an uploaded asset and is not in the repository. For the node checks a stand-in is built from the
     registry: `mkdir -p /home/claude/work/builder/bundle && cd /home/claude/work/builder/bundle && npm init -y && npm i three@0.187.0`, then
     copy `docs/tool/briefs/three_bundle_standin.js` there as `three-bundle.js`. It serves the checks' logic only; nothing is rendered with it.
6. The machine: 2 cores, 7 GB. Anything above about 20 s: `flock /tmp/heavy.lock <command>`, one command per lock (not a script of many
   renders: it starves the others), long limits, never a short `timeout` around the lock. A check that is not a pixel-exact render may run
   outside the lock at low priority (`nice -n 10`, `OMP_NUM_THREADS=1`) when the queue is long.
7. The decision log: `python3 docs/tool/briefs/log_entry.py <log.md> <entry.txt>` (its docstring gives the entry file's form) in the
   clone of `main`, after `git pull --rebase`; commit and push at once.
8. The canvas: artifact slug 2d1ea56e-06ab-47ff-b36e-572192d1419f; files `project/<Name>.dc.html`; update with a patch over the LIVE
   version after reading it; last version written by the orchestrator: 1798599654-df0e (2026-12-30: the five analyses and the front page on the last kit of wave V, 7c6ebee, from `wave-v` at 6112fdd, builds /home/claude/work/gateLast/<proc|dyn|diag|post|emb|main>; `project/Builder.dc.html` is still the build of kit ef074ea, `SettingsBoard`, `Logo`, `Preprocess` and `canvas.json` untouched); before it 1798597855-ce71 (2026-12-30: `project/Main.dc.html`, the front page of block V5 from `wave-v` at 60a66a7, build /home/claude/work/gateV5/main); before it 1798597135-055d (2026-12-30: the five analyses in two views on kit f86fe7f, `project/Processing`, `Dynamics`, `Diagnostics`, `Posteriors`, `Embeddings.dc.html` from `wave-v` at fcfd11c, builds /home/claude/work/gateV23/<proc|dyn|diag|post|emb>; the front page, the builder, the logo and the preprocessing page as before; `canvas.json` untouched); before it 1798586786-db84 (2026-12-30: `project/Diagnostics.dc.html` in two views, block V2 on kit 4003dc7, build /home/claude/work/gateFin/diag); before it 1798580147-99cf (2026-12-29: `project/Dynamics.dc.html` in two views, block V1 on kit c18fc65, build /home/claude/work/gateV1/dyn); before it 1798574881-e80b (2026-12-29, over the live 1798537751-1f38, which was not the orchestrator's: `canvas.json` left untouched; `project/Processing.dc.html` from `wave-v` on kit 0f6032b, build /home/claude/work/gate107b/proc; `project/Embeddings.dc.html` in two views, block V4, build /home/claude/work/gateV4/emb; the other frames as before); before it 1798491345-5239 (2026-12-28: Processing with the refined Board,
   the four other layouts and the front page on kit 8b0ce64, from the branch wip/block-106; builds under /home/claude/work/b106 and
   /home/claude/work/gateV/v3). Before it: 1798475416-8cb1 (2026-12-28: three trial boards of the Settings
   view, kit f928f28, from /home/claude/work/b106/variants, and canvas.json with them). Before it: 1798399007-ef8d (2026-12-27: the pilot of wave V, Processing with
   two views, and the other four layouts and the front page on kit 081d945, all from the BRANCH wip/block-106, builds under
   /home/claude/work/b106 and /home/claude/work/gateV). Before it: 1798056544-72ff (2026-12-23, over 1798041675-64dd: Processing,
   Neuronal dynamics, Network diagnostics, Embeddings, Posteriors and the front page on kit bd7ee79, from sci/tool 61bb60c; the Builder on
   the canvas is still the build on kit ef074ea: its check passes on bd7ee79 but it cannot be rendered here, and a frame goes to the
   canvas only after its screens were looked at, D-248). [corrected 2026-12-23: before, 1797997021-0412, seven frames on kit ef074ea]

Packages found missing later (2026-12-23): `pytorch-metric-learning==2.9.0` (below 3), installed by block 100's implementer on the rebuilt machine [reported; which import needs it was not checked by the orchestrator].
