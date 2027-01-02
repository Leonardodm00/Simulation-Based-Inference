# Register of identification codes -- Simulation-Based-Inference

Every equation and every implementation of an algorithm in the scripts has an identification code
(`scientific-coding`, section 12; the user's directive, D-370). This file is the register's index: the rules,
and the areas with the table that holds each area's codes. The tables are under `specs/register/`. Together
they are the only place where the codes and their history are kept; they are updated in the commit that
changes the code they describe. The specification is `specs/CODES.md`.

Format of a code: `<AREA>-<PART>-...-<NN>` (capitals, digits and hyphens; `<NN>` is the revision, two digits,
from `01`). A change that can change a result raises the revision by one, in the same commit; a rewrite that
leaves every result identical keeps the code, and the table's section 3 records it with the evidence. A code
is never reused.

**What a code covers.** Its region: the lines of one file that the cell "Where" of its row names by symbols.
A symbol is a function, a class, `Class.member`, an assigned name, or one of two wider names: `<module>`, the
module's own statements (its imports, its constants, whatever runs at import: every line outside the
module-level functions and classes), and `Class.<class>`, a class's own statements (its header, its fields:
every line outside its methods and nested classes). `name#2` is the second function of that name in its
scope, such as a property's setter. The fingerprint in the row is computed from the region's text with
comments, docstrings and spacing left out. `python3 specs/register_check.py` recomputes every fingerprint and
fails when a region changed and its code did not.

**First pass (D-373).** The codes of the areas TOOL, PIPE, JOINT, DSN, HPC and ROOT (4,815 codes) were assigned
mechanically by `specs/register_adopt.py` on the source as it stood at commit `5b3d3418`: one per module for
its own statements, one per function and method, one per class for its own statements (one for a whole class
without methods). The name of a code is the area, the file's path below the area's folder, and the function
or class, in capitals: `sbitool/progress.py`, function `_is_int`, is `TOOL-PROGRESS-ISINT-01`. Their cell
"Statement" reads `not yet stated`: what each code names (the equation in full notation, or the
specification's item) is written area by area in the campaign's third wave. No source file was touched, so
these codes have no marker comment yet (markers `later`); the markers, and the codes in the records of every
run, come in the fourth wave. The five codes of the area REG, the register's own tools, are written by hand
and have their markers.

**Not registered**, and not checked: the shell and job scripts (61 files); `Inference_object.py`, which does
not parse (listed whole in section 5 of the table of ROOT); the Python files under `docs/` (85) and
`specs/roadmap/roadmap.py`; the test files (in a folder named `tests`, or with a name that starts with `test_`:
87 in the areas' folders, and the three of `specs/`), which hold citations and no equation. The codes of the post-training
(`hpc/posttrain/`, area PT, 19 codes) are on the branch `sci/posttrain` and join this register when that work
is added to the reference branch.

**Limits of the check, stated** (`specs/CODES.md`, Block 1):

- The code of a module's own statements, and of a class's, does not see where the functions stand among
  those statements: a constant moved from above a function to below it keeps the fingerprint, also when it
  changes a default value of that function. Such a move is left to the change audit, which reads every
  changed line (`specs/CODES.md`, sec. 7, question 4).
- The check asks that every function, class and assigned name lie in a code's region. It does not ask it of
  the other lines: a script made of statements only, the imports of a module, the header of a class without
  a field can lose their code, or never get one, unnoticed (sec. 7, question 3).
- The order of the functions and classes of a file among themselves is in no fingerprint.
- Whitespace inside a string literal is collapsed like any other, and a blank line inside one is dropped;
  only the length of a run of blanks is ignored (`x=1` and `x = 1` differ); a statement that shares a line
  with the end of a function or class goes with that function or class.
- A file listed whole as not registered is searched as plain text only; once it can be parsed the check
  says so. Whether a file can be parsed depends on the Python that runs the check.
- In a table with an adoption line the check cannot tell a code adopted at `01` from one created later at
  `01`: the cell "Since" and section 2 say which it is.

## Areas

| Area | What it covers | Scanned | Table | Markers |
|---|---|---|---|---|
| TOOL | the tool: the package that builds, checks and shows a model bundle | `sbitool/**/*.py` | `specs/register/TOOL.md` | later |
| PIPE | the one-command pipeline | `hpc/pipeline/**/*.py` | `specs/register/PIPE.md` | later |
| JOINT | the joint training of the embedding network and the posterior estimator | `hpc/joint/**/*.py` | `specs/register/JOINT.md` | later |
| DSN | the embedding network and its training | `hpc/dsn/**/*.py` | `specs/register/DSN.md` | later |
| HPC | the scripts at the top of `hpc/` | `hpc/*.py` | `specs/register/HPC.md` | later |
| ROOT | the scripts at the top of the repository | `*.py` | `specs/register/ROOT.md` | later |
| REG | the register's own check, generator and paths | `specs/register_check.py`, `specs/register_adopt.py`, `specs/register_paths.py` | `specs/register/REG.md` | required |

## How to use it

- Before changing a registered part: find its code in the area's table (search the file's name), and name
  in the block's change scope each code the change revises, adds or retires. Every other code must not
  change.
- After the change: raise the revision of each code whose result can change, add its row to the table's
  section 2 (date, commit, decision, what changed and why), and put the new fingerprint in section 1
  (`python3 specs/register_check.py --print --area <AREA>` prints them).
- A new function or class needs a row before the check passes: a code at `01`, with its own commit in the
  cell "Since" and a row `01` in the table's section 2 (the adopted codes have none: their `01` is the code
  as it stood at the adoption commit), or a row in the table's section 5 with the reason why it has none.
- The check starts from any folder: `python3 specs/register_check.py`, also with `python3 -I`, and
  `python3 -m specs.register_check` from the repository's top. It writes nothing.
