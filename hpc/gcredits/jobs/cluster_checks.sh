#!/bin/bash
# cluster_checks.sh -- the kit's checks on davinci's login node, before the
# harvest and before any submission (hpc-python-compat's cluster-side block,
# made a script so that nothing multi-line is pasted into a terminal).
#
#   conda activate sbi_env
#   bash ~/SBI_gcredits/hpc/gcredits/jobs/cluster_checks.sh
#
# In order: the interpreter; line endings (no CR byte in any .sh, .pbs, .py,
# .json or .md of the kit) and pure-ASCII Python and shell; every .py of the
# kit compiled in memory (compile(): no bytecode written; tests/spec/ too
# when present); bash -n of the two job scripts; the kit's own tests
# (tests/test_gc_common.py and tests/test_smoke_*.py, run with no bytecode
# written: synthetic data in temporary folders, fake PBS commands first on
# PATH, nothing submitted, nothing written outside the temporary folders).
# The last line is `CLUSTER CHECKS OK` or `CLUSTER CHECKS FAILED: <what>`
# (exit 1). Read-only for every file outside the temporary folders.
#
# Pure ASCII, LF only.

set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1        # no __pycache__ in the checkout (amendment 6, F3)

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIT="$(cd "$HERE/.." && pwd)"
PY="${GC_PYTHON:-python3}"
FAILED=""

fail() {
    FAILED="${FAILED:+$FAILED; }$1"
}

echo "== interpreter"
"$PY" --version 2>&1
echo "conda env: ${CONDA_DEFAULT_ENV:-none}"
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' \
    || fail "python3 is older than 3.8"
"$PY" -c 'import numpy; print("numpy", numpy.__version__)' || fail "numpy does not import"

echo "== line endings and bytes"
if ! "$PY" - "$KIT" <<'EOF'
import os
import sys

root = sys.argv[1]
bad = []
for d, dirs, files in os.walk(root):
    dirs[:] = sorted(x for x in dirs if x not in ("__pycache__", ".git", "artifacts"))
    for f in sorted(files):
        if not f.endswith((".sh", ".pbs", ".py", ".json", ".md")):
            continue
        p = os.path.join(d, f)
        with open(p, "rb") as fh:
            b = fh.read()
        if b"\r" in b:
            bad.append("CR byte(s) in %s" % p)
        if f.endswith((".py", ".sh", ".pbs")) and any(c > 127 for c in bytearray(b)):
            bad.append("non-ASCII byte(s) in %s" % p)
for x in bad:
    print(x)
print("bytes OK" if not bad else "bytes FAILED: %d problem(s)" % len(bad))
sys.exit(1 if bad else 0)
EOF
then
    fail "line endings or bytes (above)"
fi

echo "== compile (in memory: no bytecode written)"
if ! "$PY" - "$KIT" <<'PYEOF'
import os
import sys

root = sys.argv[1]
n, bad = 0, []
for d, dirs, files in os.walk(root):
    dirs[:] = sorted(x for x in dirs if x not in ("__pycache__", ".git", "artifacts"))
    for f in sorted(files):
        if not f.endswith(".py"):
            continue
        p = os.path.join(d, f)
        with open(p, "rb") as fh:
            src = fh.read()
        try:
            compile(src, p, "exec")
            n += 1
        except (SyntaxError, ValueError) as exc:
            bad.append("%s: %s" % (p, exc))
for x in bad:
    print("COMPILE ERROR %s" % x)
print(("compile OK: %d file(s)" % n) if not bad else ("compile FAILED: %d file(s)" % len(bad)))
sys.exit(1 if bad else 0)
PYEOF
then
    fail "compile (above)"
fi
for s in "$KIT/jobs/launch_runs.sh" "$HERE/cluster_checks.sh"; do
    if bash -n "$s"; then
        echo "bash -n OK: $(basename "$s")"
    else
        fail "bash -n $(basename "$s")"
    fi
done

echo "== the kit's tests"
for t in "$KIT"/tests/test_gc_common.py "$KIT"/tests/test_smoke_*.py; do
    [ -f "$t" ] || continue
    out="$("$PY" -B "$t" 2>&1 </dev/null)"
    rc=$?
    echo "$(basename "$t"): exit $rc; $(printf '%s\n' "$out" | tail -n 1)"
    if [ "$rc" -ne 0 ]; then
        printf '%s\n' "$out" | tail -n 25 | sed 's/^/    /'
        fail "$(basename "$t") (exit $rc)"
    fi
done

if [ -z "$FAILED" ]; then
    echo "CLUSTER CHECKS OK"
    exit 0
fi
echo "CLUSTER CHECKS FAILED: $FAILED"
exit 1
