#!/usr/bin/env python3
"""After the sequencer's best fit: the recorded evaluation, then the first look,
started by themselves (specs/POST_FIT_CHAIN.md; D-293, D-297).

    post_fit_chain.py --config <project.json> --eval-config <e.json> --look-config <l.json>
                      --control-cls <k> [--real-bank <dir>] [--view-root <dir>]
                      [--after <file>] [--poll-s 120] [--max-wait-h 240]
                      plan | submit [--dry-run] | run | status | stop

plan    prints what would happen and checks the inputs; writes nothing.
submit  writes the view (below) and submits ONE small job that executes `run`.
run     (in that job) waits for the best fit's BEST_FIT_COMPLETE.json, launches the
        recorded evaluation, waits for its REC_REPORT_COMPLETE.json, launches the
        first look. Each launcher submits its own jobs; this job only waits.
status  the chain's state file and which markers exist.
stop    asks a running chain to end at its next poll (a STOP file).

The view. With --real-bank the evaluation and the first look read the recordings
from that folder instead of <banks_root>/<dataset>_real: a copy of the project
configuration whose paths.banks_root is <view-root>/banks, holding two links,
<dataset>_sim -> the project's simulated bank and <dataset>_real -> --real-bank.
Nothing of the project's own folders is changed. Without --real-bank the project
configuration is used as it is.

Nothing here knows a data set: every path comes from the three configurations.
Pure ASCII, LF only.
"""

import argparse
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EXIT_OK, EXIT_USAGE, EXIT_REFUSE, EXIT_QSUB, EXIT_FAILED = 0, 2, 3, 4, 5
STATE = "chain_state.json"
STOP = "STOP"
BEST = "BEST_FIT_COMPLETE.json"
REPORT = "REC_REPORT_COMPLETE.json"
# The job's walltime is --max-wait-h itself (a queue's limit is a round number of
# hours: davinci refused 244 h); each wait gives up this long before it, so that
# the chain ends by its own message and not by the scheduler's kill.
WAIT_MARGIN_H = 1.0


class Refuse(Exception):
    """An input the chain cannot run with; the message says which and why."""


# ----------------------------------------------------------------------------
# reading
# ----------------------------------------------------------------------------
def read_json(path, what):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise Refuse("cannot read %s %s: %s" % (what, path, exc))


def need(d, dotted, what):
    cur = d
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            raise Refuse("%s has no %s" % (what, dotted))
        cur = cur[k]
    return cur


def write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def scale_convention(bank_dir):
    """The scale_convention of a bank folder's first shard's sidecar, or None
    when the folder holds no shard yet."""
    shards = sorted(glob.glob(os.path.join(bank_dir, "shard_*.npz")))
    if not shards:
        return None
    side = read_json(os.path.splitext(shards[0])[0] + ".json", "the sidecar")
    return side.get("scale_convention")


# ----------------------------------------------------------------------------
# the plan: every path the chain uses, from the configurations alone
# ----------------------------------------------------------------------------
def make_plan(args):
    cfg = read_json(args.config, "the project configuration")
    ecfg = read_json(args.eval_config, "the evaluation configuration")
    lcfg = read_json(args.look_config, "the first look's configuration")
    ds = need(cfg, "dataset", args.config)
    paths = need(cfg, "paths", args.config)
    for k in ("banks_root", "runs_root", "work_root", "sbi_dir"):
        need(paths, k, args.config + " paths")
    searches = need(cfg, "searches", args.config)
    if not isinstance(searches, list) or not searches:
        raise Refuse("%s: searches is empty" % args.config)
    after = [os.path.abspath(a) for a in (args.after or [])] or [
        os.path.join(paths["runs_root"], need(s, "name", "a search"), ds + "_best", BEST)
        for s in searches]
    view_root = os.path.abspath(args.view_root or os.path.join(paths["runs_root"], "post_fit_chain"))
    sim_dir = os.path.join(paths["banks_root"], ds + "_sim")
    plan = {
        "dataset": ds, "after": after, "view_root": view_root,
        "config": os.path.abspath(args.config), "eval_config": os.path.abspath(args.eval_config),
        "look_config": os.path.abspath(args.look_config), "control_cls": int(args.control_cls),
        "sim_bank": sim_dir, "real_bank": None, "view_config": os.path.abspath(args.config),
        "links": [], "eval_out": need(ecfg, "out_root", args.eval_config),
        "look_out": need(lcfg, "out_root", args.look_config),
        "sbi_dir": paths["sbi_dir"], "work_root": paths["work_root"],
        "env": need(cfg, "envs.train", args.config),
        "poll_s": float(args.poll_s), "max_wait_h": float(args.max_wait_h),
    }
    plan["report"] = os.path.join(plan["eval_out"], REPORT)
    if args.real_bank:
        real = os.path.abspath(args.real_bank)
        if not glob.glob(os.path.join(real, "shard_*.npz")):
            raise Refuse("--real-bank %s holds no shard_*.npz" % real)
        banks = os.path.join(view_root, "banks")
        plan["real_bank"] = real
        plan["view_config"] = os.path.join(view_root, "configs", os.path.basename(args.config))
        plan["links"] = [[os.path.join(banks, ds + "_sim"), sim_dir],
                         [os.path.join(banks, ds + "_real"), real]]
    return plan, cfg


def check_plan(plan):
    """Refusals that do not need the best fit: a link in the way, and banks of
    different scale conventions once both exist. Returns the notes to print."""
    notes = []
    for link, target in plan["links"]:
        if os.path.islink(link):
            cur = os.path.abspath(os.path.join(os.path.dirname(link), os.readlink(link)))
            if cur != os.path.abspath(target):
                raise Refuse("%s is a link to %s, not to %s" % (link, cur, target))
        elif os.path.exists(link):
            raise Refuse("%s exists and is not a link" % link)
    if plan["real_bank"]:
        real_c = scale_convention(plan["real_bank"])
        sim_c = scale_convention(plan["sim_bank"])
        if sim_c is None:
            notes.append("the simulated bank %s holds no shard yet: its scale convention is "
                         "compared with the recordings' (%r) when the chain runs"
                         % (plan["sim_bank"], real_c))
        elif sim_c != real_c:
            raise Refuse("scale_convention differs: the simulated bank %s has %r, the "
                         "recordings' bank %s has %r" % (plan["sim_bank"], sim_c,
                                                         plan["real_bank"], real_c))
        else:
            notes.append("both banks have scale_convention %r" % sim_c)
    return notes


def write_view(plan, cfg):
    """The view's configuration copy and links (idempotent)."""
    os.makedirs(plan["view_root"], exist_ok=True)
    if not plan["real_bank"]:
        return
    banks = os.path.join(plan["view_root"], "banks")
    os.makedirs(banks, exist_ok=True)
    os.makedirs(os.path.dirname(plan["view_config"]), exist_ok=True)
    pc = json.loads(json.dumps(cfg))
    pc["paths"]["banks_root"] = banks
    write_json_atomic(plan["view_config"], pc)
    for link, target in plan["links"]:
        if not os.path.islink(link):
            os.symlink(target, link)


# ----------------------------------------------------------------------------
# the launch commands
# ----------------------------------------------------------------------------
def eval_cmd(plan, dry_run=False):
    # ev_rec_submit.py itself, not submit_rec_eval.sh: the wrapper activates conda
    # (absent on some nodes) and exports PIPELINE_SKIP_CONDA, which the jobs it
    # submits would inherit. The chain's job already runs in envs.train.
    cmd = [sys.executable, os.path.join(plan["sbi_dir"], "hpc", "pipeline", "evaluation",
                                        "ev_rec_submit.py"),
           "--config", plan["view_config"], "--eval-config", plan["eval_config"]]
    return cmd + (["--dry-run"] if dry_run else [])


def look_cmd(plan, dry_run=False):
    cmd = [sys.executable, os.path.join(plan["sbi_dir"], "hpc", "pipeline", "projects", "linddup",
                                        "first_look", "submit_look.py"),
           "--config", plan["view_config"], "--eval-config", plan["eval_config"],
           "--look-config", plan["look_config"], "--control-cls", str(plan["control_cls"])]
    return cmd + (["--dry-run"] if dry_run else [])


def chain_argv(plan, args):
    # "python", not sys.executable: the job's wrapper activates envs.train and the
    # chain must run there (the submitter's shell may be in another environment);
    # inside the job, sys.executable is then that environment's interpreter, which
    # the two launch commands use.
    argv = ["python", os.path.abspath(__file__), "--config", plan["config"],
            "--eval-config", plan["eval_config"], "--look-config", plan["look_config"],
            "--control-cls", str(plan["control_cls"]), "--view-root", plan["view_root"],
            "--poll-s", str(plan["poll_s"]), "--max-wait-h", str(plan["max_wait_h"])]
    if plan["real_bank"]:
        argv += ["--real-bank", plan["real_bank"]]
    for a in (args.after or []):
        argv += ["--after", os.path.abspath(a)]
    return argv + ["run"]


def qsub_line(plan, argv_file, log, job):
    sbi = plan["sbi_dir"]
    v = ",".join(["ARGV_FILE=%s" % argv_file, "ENV_NAME=%s" % plan["env"], "WORKDIR=%s" % sbi,
                  "SKIP_CONDA=0", "JOBS_DIR=%s" % os.path.join(sbi, "hpc", "pipeline", "jobs"),
                  "WORK_ROOT=%s" % plan["work_root"], "ROADMAP_STAGE="])
    for path in (argv_file, log, sbi, plan["work_root"]):
        if "," in path or " " in path:
            raise Refuse("a path with a comma or a space cannot go through qsub -v: %r" % path)
    return ["qsub", "-N", job["name"], "-q", job["queue"],
            "-l", "select=1:ncpus=%d:mem=%s" % (job["ncpus"], job["mem"]),
            "-l", "walltime=%s" % job["walltime"], "-j", "oe", "-o", log, "-v", v,
            os.path.join(sbi, "hpc", "pipeline", "evaluation", "jobs", "eval_run.pbs")]


# ----------------------------------------------------------------------------
# run: wait, launch, wait, launch
# ----------------------------------------------------------------------------
def failed_logs(log_dir, since):
    """Logs under log_dir changed after `since` whose last line is a non-zero
    'EVAL JOB EXIT: n' (the job wrapper's last line)."""
    bad = []
    for p in sorted(glob.glob(os.path.join(log_dir, "*.log"))):
        try:
            if os.path.getmtime(p) < since:
                continue
            with open(p, errors="replace") as fh:
                lines = [ln.strip() for ln in fh.read().splitlines() if ln.strip()]
        except OSError:
            continue
        for ln in reversed(lines[-3:]):
            if ln.startswith("EVAL JOB EXIT:"):
                if ln.split(":", 1)[1].strip() != "0":
                    bad.append(p)
                break
    return bad


def wait_for(paths, plan, state, what, out, sleep=time.sleep, now=time.time, fail_dir=None):
    """Blocks until every path exists. Returns 'ok', 'stop', 'timeout' or
    'failed' (a failed job log under fail_dir since the wait began)."""
    t0 = now()
    stop = os.path.join(plan["view_root"], STOP)
    first = True
    while True:
        missing = [p for p in paths if not os.path.isfile(p)]
        if not missing:
            return "ok"
        if os.path.exists(stop):
            return "stop"
        if fail_dir and failed_logs(fail_dir, t0):
            return "failed"
        if now() - t0 > max(plan["max_wait_h"] - WAIT_MARGIN_H, 0.5 * plan["max_wait_h"]) * 3600.0:
            return "timeout"
        if first:
            out("CHAIN WAIT: %s -- %d file(s) missing, first %s" % (what, len(missing), missing[0]))
            first = False
        state.update(step="waiting: " + what, updated=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        write_json_atomic(os.path.join(plan["view_root"], STATE), state)
        sleep(plan["poll_s"])


def run_chain(plan, cfg, out=print, call=None, sleep=time.sleep, now=time.time):
    """The chain itself. `call(cmd, env) -> (exit code, text)` runs a launcher."""
    if call is None:
        def call(cmd, env):
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               universal_newlines=True, env=env)
            return p.returncode, p.stdout
    write_view(plan, cfg)
    state = {"plan": plan, "step": "started", "launched": []}
    sfile = os.path.join(plan["view_root"], STATE)

    def end(step, code):
        state.update(step=step, updated=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        write_json_atomic(sfile, state)
        out("CHAIN %s" % step)
        return code

    def launch(name, cmd):
        env = dict(os.environ)
        env.pop("PIPELINE_SKIP_CONDA", None)   # the launched jobs activate their environment
        code, text = call(cmd, env)
        for ln in (text or "").strip().splitlines()[-12:]:
            out("  [%s] %s" % (name, ln))
        state["launched"].append({"what": name, "cmd": cmd, "exit": code})
        return code

    r = wait_for(plan["after"], plan, state, "the best fit", out, sleep, now)
    if r != "ok":
        return end("ENDED (%s) while waiting for the best fit" % r, EXIT_OK if r == "stop" else EXIT_FAILED)
    for note in check_plan(plan):
        out("CHAIN NOTE: " + note)
    if os.path.isfile(plan["report"]):
        out("CHAIN: the evaluation is already complete (%s)" % plan["report"])
    else:
        if launch("evaluation", eval_cmd(plan)) != 0:
            return end("FAILED: the evaluation's launcher refused", EXIT_FAILED)
        r = wait_for([plan["report"]], plan, state, "the evaluation", out, sleep, now,
                     fail_dir=os.path.join(plan["eval_out"], "jobs", "logs"))
        if r != "ok":
            return end("ENDED (%s) while waiting for the evaluation" % r,
                       EXIT_OK if r == "stop" else EXIT_FAILED)
    if launch("first look", look_cmd(plan)) != 0:
        return end("FAILED: the first look's launcher refused", EXIT_FAILED)
    return end("DONE: evaluation complete, first look submitted", EXIT_OK)


# ----------------------------------------------------------------------------
# commands
# ----------------------------------------------------------------------------
def cmd_plan(plan, out=print):
    out("post-fit chain of %s" % plan["dataset"])
    for a in plan["after"]:
        out("  waits for      %s  [%s]" % (a, "present" if os.path.isfile(a) else "absent"))
    if plan["real_bank"]:
        out("  recordings     %s (in place of the project's own real bank)" % plan["real_bank"])
        out("  view           %s; configuration copy %s" % (plan["view_root"], plan["view_config"]))
        for link, target in plan["links"]:
            out("  link           %s -> %s" % (link, target))
    else:
        out("  recordings     the project's own real bank (no view)")
    out("  evaluation     %s" % " ".join(eval_cmd(plan)))
    out("  then waits for %s  [%s]" % (plan["report"], "present" if os.path.isfile(plan["report"]) else "absent"))
    out("  first look     %s" % " ".join(look_cmd(plan)))
    for note in check_plan(plan):
        out("  note           " + note)
    return EXIT_OK


def cmd_submit(plan, cfg, args, out=print):
    cmd_plan(plan, out)
    jobs = os.path.join(plan["view_root"], "jobs")
    argv_file = os.path.join(jobs, "chain.argv")
    log = os.path.join(jobs, "chain.log")
    job = {"name": ("pfc_" + plan["dataset"])[:15], "queue": args.queue, "ncpus": 1, "mem": "4gb",
           "walltime": "%d:00:00" % max(1, int(plan["max_wait_h"]))}
    line = qsub_line(plan, argv_file, log, job)
    if args.dry_run:
        out("CHAIN SUBMIT: would be submitted:\n    %s" % " ".join(line))
        out("CHAIN DRY RUN: 1 job would be submitted; nothing written")
        return EXIT_OK
    write_view(plan, cfg)
    os.makedirs(jobs, exist_ok=True)
    stop = os.path.join(plan["view_root"], STOP)
    if os.path.exists(stop):
        os.remove(stop)
    with open(argv_file, "w") as fh:
        fh.write("\n".join(chain_argv(plan, args)) + "\n")
    try:
        p = subprocess.run(line, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True)
    except OSError as exc:
        out("REFUSE: qsub cannot run: %s" % exc)
        return EXIT_QSUB
    if p.returncode != 0:
        out("REFUSE: qsub exited %d: %s" % (p.returncode, p.stdout.strip()[-400:]))
        out("  the job asked for queue %s, 1 core, 4gb, walltime %s; if the walltime is over the "
            "queue's limit (qstat -Qf %s | grep -i walltime), give a smaller --max-wait-h"
            % (job["queue"], job["walltime"], job["queue"]))
        return EXIT_QSUB
    out("CHAIN SUBMIT OK: job %s, log %s" % (p.stdout.strip().split()[-1] if p.stdout.strip() else "?", log))
    return EXIT_OK


def cmd_status(plan, out=print):
    sfile = os.path.join(plan["view_root"], STATE)
    if os.path.isfile(sfile):
        st = read_json(sfile, "the chain's state")
        out("chain: %s (updated %s)" % (st.get("step"), st.get("updated")))
        for it in st.get("launched", []):
            out("  launched %s: exit %s" % (it.get("what"), it.get("exit")))
    else:
        out("chain: no state file at %s (not started)" % sfile)
    for a in plan["after"]:
        out("  best fit    %s  %s" % ("present" if os.path.isfile(a) else "absent ", a))
    out("  evaluation  %s  %s" % ("present" if os.path.isfile(plan["report"]) else "absent ", plan["report"]))
    n = len(glob.glob(os.path.join(plan["look_out"], "samples", "look_sample_s*.npz")))
    out("  first look  %d sample file(s) in %s" % (n, os.path.join(plan["look_out"], "samples")))
    return EXIT_OK


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--eval-config", required=True)
    ap.add_argument("--look-config", required=True)
    ap.add_argument("--control-cls", required=True, type=int)
    ap.add_argument("--real-bank")
    ap.add_argument("--view-root")
    ap.add_argument("--after", action="append")
    ap.add_argument("--poll-s", type=float, default=120.0)
    ap.add_argument("--max-wait-h", type=float, default=240.0)
    ap.add_argument("--queue", default="intel")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("command", choices=("plan", "submit", "run", "status", "stop"))
    args = ap.parse_args(argv)
    try:
        if args.poll_s <= 0 or args.max_wait_h <= 0:
            raise Refuse("--poll-s and --max-wait-h must be > 0")
        plan, cfg = make_plan(args)
        if args.command == "plan":
            return cmd_plan(plan)
        if args.command == "submit":
            return cmd_submit(plan, cfg, args)
        if args.command == "status":
            return cmd_status(plan)
        if args.command == "stop":
            os.makedirs(plan["view_root"], exist_ok=True)
            with open(os.path.join(plan["view_root"], STOP), "w") as fh:
                fh.write("asked %s\n" % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            print("CHAIN STOP asked: the running chain ends at its next poll")
            return EXIT_OK
        return run_chain(plan, cfg)
    except Refuse as exc:
        print("REFUSE: %s" % exc)
        return EXIT_REFUSE


if __name__ == "__main__":
    sys.exit(main())
