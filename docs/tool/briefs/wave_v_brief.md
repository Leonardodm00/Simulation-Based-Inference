# Brief of wave V: one layout in two views (blocks V1 to V4)

| Date | Change |
|---|---|
| 2026-12-29 | v1, written by the orchestrator for the implementers of blocks V1 to V4. The interface is `specs/SPEC.md`, 'Wave V, blocks V1 to V4'; this file says how to work. |

Reader: the implementer of ONE block (one layout). You are an independent implementer; the orchestrator (the main session) gates your work and settles every issue beyond your block.

## What you build

Your layout, today drawn in one view, in the kit's two views 'Settings | Results', exactly as `specs/SPEC.md` says in 'Wave V, blocks V1 to V4' (the common points 1 to 7 and your row of the table). Read that section first, then the kit's README sections 16, 17 and 18 (`docs/tool/prototype/frames/shared/kit/README.md`: the fields `views`, `step.icon`, `step.about`, `step.brief`, `params[].short`, `sets`, the ids for tours, `kit_check.views`), then the pilot: `docs/tool/prototype/frames/processing/proc_layout.js` (search `views:`), `proc_check.js` (how it awaits `views`, `host`, `pageNeeds`, `pageFaults`) and its tours. Processing is the worked example: do as it does unless the SPEC says otherwise.

Design rules of the user that bind every screen (decision log D-330): few words; an explanation is behind a small info button, not written on the page; the page must not be boring or crowded. Words (D7): 'Out of date', 'The cluster' (the choice), 'A job for the cluster' (a run's place); never 'Stale', never 'The HPC'.

## Where

- Your worktree and branch are named in your task message (`/home/claude/wt-v<n>`, `wip/v<n>-<layout>`, made from `wave-v`). Work only there.
- Your files: `docs/tool/prototype/frames/<layout>/**` and `docs/tool/prototype/frames/tours/<layout>.tours.json`. Everything else is read-only: the kit, the contract, the other layouts, `sbitool/`, `specs/`. If the kit lacks something, or its README and its code disagree, STOP on that point and report it to the orchestrator at once (a short message, with the file and line); go on with what does not depend on it. Never work around the kit in a layout, never edit another block's file, never coordinate with another agent.
- Build folder: `/home/claude/work/v<n>/` (yours alone). The frame's data: copy the layout's data folder from `/home/claude/work/gate107/<proc|dyn|post|diag|emb>/` (the files that are not `.html`) rather than recomputing it, unless your block changes the data script; say which you did.
- How to generate, check and render a frame: `docs/tool/briefs/ENVIRONMENT.md` (points 5 and 6) and the kit's README, 'Build, check, render'. The render tools: `docs/tool/prototype/render/render.js`, `render_exact.js`; the audit rules: `frames/shared/kit/demo/audit_rules.js`.

## Rules

1. Commit in small steps and `git push` after EVERY commit (the machine can be replaced at any time; what is not pushed is lost). Commit messages end with the two lines:
   `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`
   `Claude-Session: https://claude.ai/code/session_015FuK9waJUq8JtaZq99jETA`
2. The machine has 2 cores and 7 GB and is shared with other agents. Every command above about 20 s (a frame's check, a render, a data script) runs as `flock /tmp/heavy.lock <one command>`; a script that only chains the steps of ONE check or ONE render may hold the lock once. The queue is slow: a long wait is not a hang. Never leave a process running that only waits. Kill only processes you started.
3. Never run anything detached with `nohup ... &` (such a process ignores SIGINT; two gates failed that way).
4. Never do what a permission or safety check refused, by another route either: report it.
5. A check is never loosened to pass. An assertion you change or remove is named in your report with its reason.
6. Verify twice: read your layout against the SPEC's points 1 to 7, then run the frame's check and LOOK at your renders (both views, the Board with nothing run and with each stage computed, each layer, the three sizes) before you report. Apply at least five deliberate faults to your layout (a stage's step missing, a wrong `check`, a `sets` tool that sets nothing, an old word, a tour step that points at an id that is gone) and say which assertion caught each.
7. ASCII only in `.py`; LF line endings everywhere.
8. Nothing of this work is shared outside this session (the user's request).

## Report (your final message; bottom line first)

- Branch, head, pushed (checked with `git ls-remote`), working tree clean.
- The frame's check as printed (the last line), and each changed or removed assertion with its reason.
- Each sentence moved behind an info button or cut (point 2 of the SPEC), as a list.
- What the kit lacked or where its README and code disagree, if anything.
- The renders: where they are (`/home/claude/work/v<n>/shots/`), named so that the orchestrator finds the Board and the Results of each stage; the audit's findings.
- The deliberate faults and what caught them.
- What you did not check.
