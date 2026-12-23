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
   The extractor: `/home/claude/sbi-extractor` exists with the session; `ln -sfn /home/claude/sbi-extractor /home/claude/sbix`.
   An implementer's worktree: `cd /home/claude/tool && git worktree add -b wip/block-<n> /home/claude/wt-<n> sci/tool`.
2. Python [run]: numpy, scipy, scikit-learn, flask, matplotlib, pillow, threadpoolctl are there; install
   `pip install --break-system-packages sbi spikeinterface h5py` (it brings torch from PyPI; the PyTorch index is not reachable
   from this machine).
3. The renderer [run]: `cp -r /home/claude/tool/docs/tool/prototype/render /home/claude/work/proto/render && cd /home/claude/work/proto/render && npm install`
   (Chrome is `/usr/bin/google-chrome`). `render.js` is the plain renderer, `render_exact.js` the one on ONE raster thread: use it for
   every pixel comparison (its first screenshot sometimes times out: repeat that run).
4. The suites' environment: `PYTHONDONTWRITEBYTECODE=1 SBITOOL_FRAMES_BUILD=/home/claude/work/frames_d232 SBIX_CLONE=/home/claude/sbix
   SBIX_DIR=/home/claude/sbix SCI_COARSE=/home/claude/sci_coarse OMP_NUM_THREADS=2`; a suite is `python3 -m sbitool.tests.test_smoke_tool_<name>`
   from `/home/claude/tool`. `REC_FIXTURE` (a recording fixture some suites use) was a folder under /tmp made by a helper: the suite that
   needs it says how to make it [not rebuilt yet].
5. The frames' build folder `/home/claude/work/frames_d232/<proc|dyn|diag|post|emb|main|build>`: each frame's data script, then its
   generator (the frame's README says which; e.g. `python3 frames/dynamics/dyn_data.py <dir>/data` after `node dyn_dump.js`, then
   `python3 frames/dynamics/gen_dyn.py <dir>`). `emb_data.py` must run with `OMP_NUM_THREADS=2` (its t-SNE differs with one thread) [not rebuilt yet].
6. The machine: 2 cores, 7 GB. Anything above about 20 s: `flock /tmp/heavy.lock <command>`, one command per lock (not a script of many
   renders: it starves the others), long limits, never a short `timeout` around the lock. A check that is not a pixel-exact render may run
   outside the lock at low priority (`nice -n 10`, `OMP_NUM_THREADS=1`) when the queue is long.
7. The decision log: `python3 docs/tool/briefs/log_entry.py <log.md> <entry.txt>` (its docstring gives the entry file's form) in the
   clone of `main`, after `git pull --rebase`; commit and push at once.
8. The canvas: artifact slug 2d1ea56e-06ab-47ff-b36e-572192d1419f; files `project/<Name>.dc.html`; update with a patch over the LIVE
   version after reading it; last version written by the orchestrator: 1797997021-0412 (seven frames on kit ef074ea, 2026-12-23).
