# Implementer brief, wave P, part 2: COMMIT B of your frame, then the adapter, the page and its tests

(Restored 2026-12-23 after the machine's replacement; read `ENVIRONMENT.md` in this folder FIRST: its rule "commit early, push every
commit" replaces "do not push" in every earlier message.)

Your frame's commit A is merged on sci/tool. Work in your own worktree on a branch `wip/block-<n>b` (or the name your message gives).

Read, on that tree: specs/SPEC.md "### Blocks 98 to 102, section 0", your block's entry, "#### Wave P (blocks 96b, 98 to 102): the
orchestrator's rulings", "### Block <n>, commit A: as built, and the orchestrator's rulings for its commit B" (BINDING, it overrides the
entry), "### Block 96b: as built" and "### Block 96d: as built" (the adapter's form; what a layout or adapter gives for the kit's K
parts), "### The kit commit ef074ea: as built" (H10 to H13, K-a to K-h; the kit's README (13), (14)), "### Wave P, part 2: blocks 98,
100 and 102 as built ... rulings at their gates", "### Block 99, part 2" and "### Block 99, follow-up" (the first page: the model of an
adapter and its tests is `sbitool/web/pages/src/diagnostics/adapt.js`, `tests/test_smoke_tool_page_diagnostics.py`,
`web/tests/diagnostics_*.mjs`), and `frames/shared/CONTRACT.md` "GD2 extended: an EMPTY picture says why".

## Step 1: commit B of the frame (your frame's folder only)
The design changes that make the frame follow its engine AS BUILT. Two kinds:
(a) what the rulings of "Block <n>, commit A ... rulings for its commit B" list, and what your entry's section x.2 lists that does NOT
    depend on a question of the user: do them all.
(b) what depends on a question of the user: the user has NOT answered. Do the FIRST option ONLY where the frame cannot follow the engine
    otherwise (your message says which); everything else stays as the frame has it. Every such line is listed in your report under
    "built on a default, the user may change it", with what he would see.
Use the kit's parts (K-a to K-h: `panel.pending`, `step.unavailable`, `step.line`, card buttons, long lists, `Dr.matrix` with undefined
cells, a group's note, `model: null`), never a part of your own for the same thing. A step the engine refuses at the run is a FAILED
step (a `run` that rejects with {name, line, what}), never a done step with a reason; a step the DATA can never satisfy is UNAVAILABLE
with the engine's reason and does not stop the run.
Proof (C4): `before` (sci/tool's frame) and `after` rendered with `render_exact.js`; the list of states that differ equals the list of
your changes, one visible change per line in the commit message and the frame's README; texts and audit compared; no "high" or "medium"
audit finding; the frame's own check ALL PASS, extended for what changed (the numerical comparisons against the frame's reference kept;
where the illustrative computation changes to follow the engine, the reference script changes with it and you say so). LOOK at the
pictures of the changed states yourself and say what you saw. A data script must not depend on the caller's number of threads.

## Step 2: the adapter, the page, the tests
Files: `sbitool/web/pages/src/<L>/adapt.js`, `tours.json`; the built `sbitool/web/pages/<L>.dc.html`; `sbitool/web/tests/<L>_adapt.test.mjs`,
`<L>_check.mjs`; `sbitool/tests/test_smoke_tool_page_<L>.py` (tests Txa to Txg of section 0.5). No statistic computed on the page that
a record holds (C11); a missing value gives the empty panel with its reason (K-b), never a number; older records without a new summary
field are handled. Numbers on the page equal the records bit for bit, on the three transports. Txg (headless Chrome, the real server, a
real project on the suites' small case) is required; say exactly what it covered. Your page's browser test must pass with the OTHER
pages present (the export's panel list opens other layouts off screen: see block 96e in the SPEC when it is merged).

## Rules
Your own files only. Not the kit, the host, an engine, another frame, specs/SPEC.md, the kithost suite, unless your message orders one
edit by name. A problem beyond your block: STOP that part and report it. Notation and formulas exactly as ruled, every symbol defined in
the texts that show them. ASCII, LF. The machine's rules: ENVIRONMENT.md, point 6. Commit messages end with:
  Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_015FuK9waJUq8JtaZq99jETA
PUSH your branch after every commit. Do not merge. Confidential, unpublished project: nothing leaves this machine and the repository.

Final message (to the orchestrator): the commits (pushed: say so); files; commit B's changes one per line with the states that differ
and what you saw; what was built on a default; the adapter's functions; every test with counts and what it covered; what was run and
what only read; what was not run; the drawing time of your heaviest panel on synthetic arrays of real size; open issues. Concise.
