# The working machine: how its state is rebuilt, and what must never live only on it

| Date | Change |
|---|---|
| 2027-01-01 | v2. Block P0 (D-359, D-369): the last section, 'The user's computer', from runs there. |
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
   version after reading it; last version written by the orchestrator: 1798807879-04b3 (2027-01-01: the old comparison Board `SettingsBoard.dc.html` and its note removed, D-359; the version found before writing was 1798806965-e9a3); before it 1798724682-48a9 (2026-12-31: Posteriors with several nodes and their average, Processing, Network diagnostics and Embeddings on kit 46da9c0, from `wave-v` at 7d7e581; builds /home/claude/work/gateV3d/<post|proc|diag|emb>/; the front page not replaced; the version found before writing was 1798707845-bb3b, not the orchestrator's, with the same files); before it 1798666139-a440 (2026-12-30: Processing, Network diagnostics, Posteriors, Embeddings and the front page on kit f35f400, from `wave-v` at 9a5b454; builds /home/claude/work/gateV34b/<proc|diag|main>/ and /home/claude/work/gateG/<post|emb>/; before it 1798660600-9f74 and 1798641673-65bc, the straight track on kit e76d70e with the artboard Neuronal dynamics removed, D-344). Use a NEW gate folder each time: a folder left by an older gate keeps stale data files. The frames' build folder for the suites: `docs/tool/briefs/make_frames.sh <worktree> <an earlier build for the data> <a NEW folder>`, never under an outer flock.
   the four other layouts and the front page on kit 8b0ce64, from the branch wip/block-106; builds under /home/claude/work/b106 and
   /home/claude/work/gateV/v3). Before it: 1798475416-8cb1 (2026-12-28: three trial boards of the Settings
   view, kit f928f28, from /home/claude/work/b106/variants, and canvas.json with them). Before it: 1798399007-ef8d (2026-12-27: the pilot of wave V, Processing with
   two views, and the other four layouts and the front page on kit 081d945, all from the BRANCH wip/block-106, builds under
   /home/claude/work/b106 and /home/claude/work/gateV). Before it: 1798056544-72ff (2026-12-23, over 1798041675-64dd: Processing,
   Neuronal dynamics, Network diagnostics, Embeddings, Posteriors and the front page on kit bd7ee79, from sci/tool 61bb60c; the Builder on
   the canvas is still the build on kit ef074ea: its check passes on bd7ee79 but it cannot be rendered here, and a frame goes to the
   canvas only after its screens were looked at, D-248). [corrected 2026-12-23: before, 1797997021-0412, seven frames on kit ef074ea]

Packages found missing later (2026-12-23): `pytorch-metric-learning==2.9.0` (below 3), installed by block 100's implementer on the rebuilt machine [reported; which import needs it was not checked by the orchestrator].

## The user's computer (block P0, 2027-01-01)

State on 2027-01-01, 22:00 CET: the computer went off line twice and the baseline is NOT made. Run there: the runner's own test (7 of 7),
`setup`, `sync`, `suite` with the cheap suites. Not run there yet: `frames`, `node`, `render`, `pages` (all run on Linux through the same
runner), and every suite that needs a package not yet installed.

Everything there goes through the Claude Science tools of the linked computer and through one runner, `docs/tool/briefs/pc/run_checks.py`;
its docstring gives every sub-command, its `CONFIG` block every parameter. Nothing is written outside the Claude Science work folder `<W>`
(`$CS_WORKDIR`), nothing of the user's is read, no browser profile of the user's is opened.

**Layout**, under `<W>/.cache/sbi/`: `repo/` (the clone; the runner is called from it), `wt/<name>/` (worktrees), `sbix/` (Sbi-extractor at
`feat/real-arm-parity`), `coarse/`, `pipeline/` (worktrees of `sci/coarse`, `sci/pipeline`), `render/` (the renderer and its node modules),
`bench/` (what Processing's data and check read of the workbench), `build/<name>/` (frames, pictures), `fixture/path.txt` (the model bundle's
folder), `t/` (temporary folders, removed after each call), `logs/`, `machine.lock`.

**A call**, from a cell that is a job of its own (`kernel: {language: python, lifetime: fresh}`, a real `timeoutS`, a short `waitMs`, then
`await`). First bring the runner up to date, then call it:

```python
import os, subprocess, sys
W = os.environ["CS_WORKDIR"]; root = os.path.join(W, ".cache", "sbi"); repo = root + "/repo"
E = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CEILING_DIRECTORIES=os.path.dirname(root))
G = ["git", "-c", "http.proxyAuthMethod=basic", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "-c", "credential.helper="]
for a in (["fetch", "-q", "origin"], ["checkout", "-q", "--force", "--detach", "refs/remotes/origin/wave-v"]):
    subprocess.run(G + a, cwd=repo, env=E, check=True)
run = [sys.executable, repo + "/docs/tool/briefs/pc/run_checks.py"]
for a in (["sync", "wave-v", "a"], ["suite", "a", "nodes", "results"]):
    print(subprocess.run(run + a, capture_output=True, text=True, encoding="utf-8").stdout)
```

The first time the clone is made by hand, because the runner is in it: `git init --ref-format=reftable .` in `repo/`, `git remote add origin
<url>`, then the two commands above, then `run_checks.py setup`. A gate is: `sync <ref> <name>`, `frames <name> <new build> [<earlier build>]`,
`node --build <build> <name> <script> BUILD/<file>` for each frame, `pages --build <build> <name>`, `suite --build <build> <name> ...`.

**What is different there, and what the runner does about it**
- The cells may not read the folders above their work folder. git then fails at once ("failed to stat", "unable to create directory"): the
  clones keep their references in the `reftable` store, git's search stops at the workspace (`GIT_CEILING_DIRECTORIES`), worktrees are added by
  relative path. node fails on every module ("EPERM, lstat 'C:\Users'"): `--preserve-symlinks --preserve-symlinks-main`. Chrome starts only
  with `--no-sandbox`, which the renderer and the page tests pass already.
- The cells' proxy closes a connection that asks how to sign in: `http.proxyAuthMethod=basic`. Something on the computer signs its HTTPS
  traffic again: node needs `NODE_USE_SYSTEM_CA=1` for npm (the check of certificates stays on).
- A cell sets `PYTHONSAFEPATH` and `PYTHONUTF8`; the runner takes both away, so that the tool runs as in the user's own python.
- `core.abbrev=7` in the clones: a built page carries the kit's commit as git abbreviates it, and a larger clone abbreviates to 8 digits; the
  pages then look stale though they are not (met on Linux too, in a fresh clone).
- Long paths are off in Windows, and `<W>` alone has 151 characters of the 260: the temporary folders have very short names.
- `bash` and `sh` there belong to another program and do not start in a cell: nothing may rely on them.
- Packages installed by the `packages` tool: python 3.12.15, numpy 2.6.0 (the tool moved it from 2.5.5), scipy 1.18.1, matplotlib 3.11.2,
  pandas 3.1.2, flask 3.1.3, h5py 3.16.0, safetensors 0.8.0, pyyaml 6.0.5, psutil 7.2.2, filelock 4.7.0, and scikit-learn, scikit-optimize,
  threadpoolctl (versions to be read there). NOT installed: torch 2.15.0 (a wheel exists, 121 MB; five attempts timed out), spikeinterface and tqdm
  (the last attempt was running when the computer went off line), pytorch-metric-learning 2.9.0; sbi 0.27.0 cannot be: it needs nflows,
  which has no wheel. What a check lacks for sbi is listed by the runner as 'not run here'.
- Free memory [GB] asked for before a command starts: light 0.4, a suite 0.8, a heavy suite, a frame's data or check and a render 1.5; a
  command waits 120 s for it. These are first values: 0.9 to 2.8 GB were free there, and on Linux the largest peaks (the sum over a command's
  processes, Chrome's shared pages counted more than once) were 1.6 GB for an engine suite, 2.6 GB for a page suite, 1.4 GB for a node check.
- PyPI downloads stall there for 15 s and more at times, and the `packages` tool gives up at 15 s: repeat the call. It installs wheels only and
  has no conda.
