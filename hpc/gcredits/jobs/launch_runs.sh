#!/bin/bash
# hpc/gcredits/jobs/launch_runs.sh -- Block K of specs/GCREDITS_TIMINGS.md:
# check | plan | submit [NAME ...] for the new measurements (G2, G3,
# sigma_trial, G5, G8). DRYRUN=1 prints and submits nothing.
#
#   bash hpc/gcredits/jobs/launch_runs.sh check
#   bash hpc/gcredits/jobs/launch_runs.sh plan [NAME ...]
#   DRYRUN=1 bash hpc/gcredits/jobs/launch_runs.sh submit [NAME ...]
#   bash hpc/gcredits/jobs/launch_runs.sh submit [NAME ...]
#
# Run it from the caller's sbi_env shell on a login node: it needs only
# python3 (with numpy) and activates nothing. GC_CONFIG names the
# configuration (default: gc_davinci.json beside make_runs.py), GC_PYTHON the
# interpreter (default python3).
#
# check   read-only facts for the plan: the GPU nodes (pbsnodes -a, the nodes
#         with resources_available.ngpus > 0), the queues' limits (qmgr -c
#         "list queue <q>" for gpu, intel and cpu, when allowed), the sources
#         of the configuration, the checkouts' commits, the runs as
#         make_runs.py would write them (nothing written) and whether each
#         runner declares every flag of its command; and, as information that
#         fails nothing, the sigma runs' source checkout: its HEAD (short sha,
#         commit date, subject), the tracked files changed under its hpc/ and
#         the moves of its HEAD since 2026-11-20 (git reflog), to compare with
#         the end of the A1 search (2026-12-03 03:55; amendment 2). Last line
#         `CHECK OK` or `CHECK FAILED: <what>`.
# plan    make_runs.py plan [--only NAME ...]: writes the run folders and
#         submits nothing; prints each run's qsub line and `PLAN OK: <n>
#         run(s)`.
# submit  for each named run (default: every run of the kit whose folder holds
#         a run.json, in the kit's order): refused when its run.json is missing
#         or its folder holds anything besides run.argv and run.json (a log,
#         the marker run.jobid, a timing or measure JSON, outputs: a run is
#         never submitted twice nor overwritten); else the qsub line of its
#         run.json is run, the job id written to <run>/run.jobid and
#         `SUBMITTED <name> <job id>` printed. With DRYRUN=1: `DRYRUN <name>:
#         <qsub line>`, nothing submitted or written. Exit 0; 2 when a run was
#         refused (the others are still submitted); 1 when a qsub failed (the
#         runs after it are not tried).
#
# Pure ASCII, LF only.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIT="$(cd "$HERE/.." && pwd)"
CONFIG="${GC_CONFIG:-$KIT/gc_davinci.json}"
PY="${GC_PYTHON:-python3}"
DRYRUN="${DRYRUN:-0}"

usage() {
    echo "usage: launch_runs.sh {check|plan|submit} [NAME ...]   (DRYRUN=1 for submit: print only)" >&2
}

# python with the kit importable: kit_py '<code>' [args...]; the code sees
# sys.argv[1:] = args
kit_py() {
    local code="$1"
    shift
    "$PY" -c "import sys; sys.path.insert(0, sys.argv.pop(1)); $code" "$KIT" "$@"
}

gc_root() {
    kit_py 'import gc_common as GC; print(GC.load_config(sys.argv[1])["gc_root"])' "$CONFIG"
}

PROBLEMS=""
add_problem() {
    PROBLEMS="${PROBLEMS:+$PROBLEMS; }$1"
}

do_check() {
    local out q lines
    echo "== GPU nodes (pbsnodes -a; resources_available.ngpus > 0)"
    if ! command -v pbsnodes >/dev/null 2>&1; then
        add_problem "pbsnodes not found"
    elif out="$(pbsnodes -a 2>&1)"; then
        printf '%s\n' "$out" | kit_py 'import make_runs as M; sys.exit(0 if M.print_gpu_nodes(sys.stdin.read()) else 3)' \
            || add_problem "pbsnodes -a lists no node with resources_available.ngpus > 0"
    else
        add_problem "pbsnodes -a failed: $(printf '%s' "$out" | head -n 1)"
    fi

    echo "== queues (qmgr -c \"list queue <q>\")"
    for q in gpu intel cpu; do
        out=""
        if command -v qmgr >/dev/null 2>&1 && out="$(qmgr -c "list queue $q" 2>&1)"; then
            echo "  queue $q:"
            lines="$(printf '%s\n' "$out" | grep -E 'queue_type|resources_(max|min|default|available)|max_run|max_queued|enabled|started' || true)"
            if [ -n "$lines" ]; then
                printf '%s\n' "$lines" | sed 's/^[[:space:]]*/    /'
            else
                echo "    (no limit lines)"
            fi
        else
            echo "  queue $q: not listed (qmgr not found, not allowed or no such queue): $(printf '%s' "$out" | head -n 1)"
        fi
    done

    echo "== sources, commits and runs (make_runs.py; nothing written)"
    if ! kit_py 'import gc_common as GC, make_runs as M
p = M.check_report(GC.load_config(sys.argv[1]))
for x in p:
    print("PROBLEM: %s" % x)
sys.exit(1 if p else 0)' "$CONFIG"; then
        add_problem "sources, runs or runner flags (the PROBLEM lines above)"
    fi

    if [ -z "$PROBLEMS" ]; then
        echo "CHECK OK"
        return 0
    fi
    echo "CHECK FAILED: $PROBLEMS"
    return 1
}

do_plan() {
    if [ "$#" -gt 0 ]; then
        "$PY" "$KIT/make_runs.py" --config "$CONFIG" plan --only "$@"
    else
        "$PY" "$KIT/make_runs.py" --config "$CONFIG" plan
    fi
}

do_submit() {
    local root names name dir others qs jid errf out n_ok=0 n_refused=0
    local -a QSUB
    root="$(gc_root)"
    if [ "$#" -gt 0 ]; then
        names="$(printf '%s\n' "$@")"
    else
        names="$(kit_py 'import os, make_runs as M
print("\n".join(n for n in M.RUN_NAMES if os.path.isfile(os.path.join(sys.argv[1], "runs", n, "run.json"))))' "$root")"
    fi
    if [ -z "$names" ]; then
        echo "REFUSE: no run folder with a run.json under $root/runs (launch_runs.sh plan first)"
        return 2
    fi
    while IFS= read -r name; do
        [ -n "$name" ] || continue
        if ! [[ "$name" =~ ^[A-Za-z0-9_]+$ ]]; then
            echo "REFUSE $name: not a run name"
            n_refused=$((n_refused + 1))
            continue
        fi
        dir="$root/runs/$name"
        if [ ! -f "$dir/run.json" ]; then
            echo "REFUSE $name: no $dir/run.json (launch_runs.sh plan first)"
            n_refused=$((n_refused + 1))
            continue
        fi
        others="$(ls -A "$dir" </dev/null | grep -v -x -e run.argv -e run.json || true)"
        if [ -n "$others" ]; then
            echo "REFUSE $name: $dir already holds $(printf '%s' "$others" | tr '\n' ' ')(submitted or ran: a run is never submitted twice)"
            n_refused=$((n_refused + 1))
            continue
        fi
        if ! qs="$(kit_py 'import json
d = json.load(open(sys.argv[1]))
q = d.get("qsub")
ok = isinstance(q, list) and len(q) > 1 and q[0] == "qsub" and all(isinstance(a, str) and "\n" not in a for a in q)
ok = ok and d.get("name") == sys.argv[2] and (sys.argv[3] + "/run.log") in q
if not ok:
    sys.exit("its run.json holds no qsub line for this folder")
print("\n".join(q))' "$dir/run.json" "$name" "$dir" 2>&1 </dev/null)"; then
            echo "REFUSE $name: $qs"
            n_refused=$((n_refused + 1))
            continue
        fi
        mapfile -t QSUB <<< "$qs"
        if [ "$DRYRUN" = "1" ]; then
            printf 'DRYRUN %s: ' "$name"
            printf '%q ' "${QSUB[@]}"
            echo
            n_ok=$((n_ok + 1))
            continue
        fi
        errf="$(mktemp)"
        if out="$("${QSUB[@]}" 2>"$errf" </dev/null)"; then
            jid="$(printf '%s\n' "$out" | head -n 1 | tr -d '[:space:]')"
        else
            jid=""
        fi
        if [ -z "$jid" ]; then
            echo "SUBMIT FAILED $name: $(head -c 400 "$errf" | tr '\n' ' ')$(printf '%s' "$out" | head -c 200)"
            rm -f "$errf"
            echo "SUBMIT STOPPED: $n_ok run(s) submitted before $name; the runs after it were not tried"
            return 1
        fi
        rm -f "$errf"
        printf '%s\t%s\n' "$jid" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$dir/run.jobid.tmp"
        mv -f "$dir/run.jobid.tmp" "$dir/run.jobid"
        echo "SUBMITTED $name $jid"
        n_ok=$((n_ok + 1))
    done <<< "$names"
    if [ "$DRYRUN" = "1" ]; then
        echo "DRYRUN: $n_ok run(s) printed, $n_refused refused; nothing submitted"
    else
        echo "SUBMIT: $n_ok run(s) submitted, $n_refused refused"
    fi
    [ "$n_refused" -eq 0 ] || return 2
    return 0
}

ACTION="${1:-}"
if [ "$#" -gt 0 ]; then
    shift
fi
case "$ACTION" in
    check)
        if [ "$#" -gt 0 ]; then usage; exit 2; fi
        do_check ;;
    plan)
        do_plan "$@" ;;
    submit)
        do_submit "$@" ;;
    *)
        usage
        exit 2 ;;
esac
