#!/usr/bin/env python3
"""Smoke test of block 91's job folder (sbitool/jobs.py and the stage `check` of sbitool/steps.py;
specs/SPEC.md block 91, T91d to T91i).

The cluster is another folder of this computer: the recordings and the model are copied there, the
job's folder is moved there, and its own submit.sh is run under the pipeline's fake PBS
(hpc/pipeline/tests/fake_pbs) with SKIP_CONDA=1. The projects are those of
test_smoke_tool_steps.py: block 89's with its stand-in density (the stand-in python of that suite),
block 86's raw recordings. The jobs get NCPUS = this process's torch threads, so that the draws of
the flows can be compared bit for bit.

Tolerance: none (records as in test_smoke_tool_steps.py; the fraction of T91h is exact in binary).

Checks
    test_t91c_environment   run_task.pbs with a stub conda whose hook and activation read an unset
                            variable: without and with the pipeline's activate_env.sh; an
                            environment that cannot start: 96; the markers only with a
                            stage, "done" by the last one alone (the real helper, a scratch origin)
    test_t91d_write         the stages and tasks of a well with one member not drawn, 40 chains, 500
                            conditions in 100 parts; project/ opens with the cluster's paths; this
                            project's file byte-equal; no recording in the folder; every text file
                            ASCII without a carriage return, `bash -n` clean; the dry run
    test_t91d_refusals      each refusal of `write`, nothing written; what is sent
    test_t91d_advice        "One part", "The walltime may be too short", `expected`
    test_t91e_processing    two recordings, an array, there and back: the records equal the engine's
                            (but for the recording's path in Detection's summary); then two of
                            its steps again, task by task, from the records that came back
    test_t91e_model         Network diagnostics from a bank and from an evaluation, task by task;
                            the stages of an Embeddings job
    test_t91e_node          a batch of two, one member not cut nor drawn, two rounds, there and
                            back: every record equal; submitted again: nothing is computed again
    test_te8_set            (block E8) a job for a set of three regions, one done here: there and back
    test_t91f_element       an array element that never starts: the merge refuses "1 of 3 parts are
                            not there"; the parts loaded; submitted again, it ends
    test_t91f_stopped       SIGTERM to an array element's job: exit 4, state "stopped"; run
                            again, it goes on: the unit equal to an uninterrupted one's
    test_t91g_load          a record made here after the job was written is not replaced by the one
                            sent along; the node's are then refused; a folder that is no job
    test_t91g_units         a unit sent half done and finished there replaces the one here; one that
                            changed here meanwhile is kept, and named
    test_t91g_again         loaded while it runs, then again: the record equals an uninterrupted
                            run's; what a run here changed between the two is kept, and named; an
                            older record is replaced; without the project's copy of the job
    test_t91h_progress      counts and fraction from hand-written task files; the table
    test_t91i_cluster       config/cluster.json: each refusal; cluster_from_pipeline
    test_t91j_check         the stage `check`: a missing package named (numpy too), the extractor's
                            checkout, another model, another or an absent recording, a damaged
                            record, an engine's refusal

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=<Sbi-extractor> flock /tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_jobs.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every failure. Exit 1
        if any check failed or errored. REC_FIXTURE=<dir> reuses a kept fixture tree.

Only on the cluster: the real qsub, qdel and conda, the environment's packages, its times, the push
of the roadmap's markers.

Pure ASCII, LF only.
"""

import copy
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import jobs as J  # noqa: E402
from sbitool import nodes as N  # noqa: E402
from sbitool import posteriors as PO  # noqa: E402
from sbitool import poststruct as PS  # noqa: E402
from sbitool import processing as PR  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import steps as ST  # noqa: E402
from sbitool.tests import test_smoke_tool_posteriors as TP  # noqa: E402
from sbitool.tests import test_smoke_tool_processing as TPR  # noqa: E402
from sbitool.tests import test_smoke_tool_steps as TS  # noqa: E402

FAKE_PBS = os.path.join(_REPO, "hpc", "pipeline", "tests", "fake_pbs")
LINDDUP = os.path.join(_REPO, "hpc", "pipeline", "projects", "linddup", "linddup.json")
BATCH, WAIT_S = "node:batch:b", 600
CC, A1, A2, WELL = TS.CC, TP.A1, TP.A2, TP.WELL
NODE_STEPS = ["node", "sample", "structure", "cond", "ccorr"]
_tmpdir, same, refused = TS._tmpdir, TP.same, TP.refused


# ------------------------------------------------------------------ the cluster
def resources(rounds=1):
    return {k: {"ncpus": 2, "mem": "4gb", "walltime": "01:00:00",
                "rounds": rounds if k == "part" else 1} for k in J.KINDS}


def cluster_of(there, labels, **over):
    c = {"schema": J.CLUSTER_SCHEMA, "name": "here", "sbi_dir": _REPO,
         "sbix_dir": os.environ.get("SBIX_CLONE"), "env": "sbi_env", "queue": "q",
         "max_running": 2, "roadmap_stage": None, "resources": resources(),
         "paths": {"model": os.path.join(there, "model.sbibundle"), "simulations": {},
                   "recordings": {x: os.path.join(there, "data") for x in labels}}}
    c.update(over)
    return c


def well_project(tag, gone=(), **over):
    """(block 89's project, the cluster's folder): the records `gone` [(subject, step)] deleted;
    the recordings and the model copied to the cluster."""
    prj, there = TP.clone(tag), os.path.join(_tmpdir(tag + "_there"), "home")
    shutil.copytree(TP.ctx().data, os.path.join(there, "data"))
    shutil.copy(TP.ctx().model, os.path.join(there, "model.sbibundle"))
    for s, step in gone:
        for ext in (".json", ".npz"):
            os.remove(os.path.join(R.record_dir(prj, "posteriors", s), step + ext))
    J.save_cluster(prj, cluster_of(there, ["b"], **over))
    return prj, there


def send(job, there):
    """The job's folder moved to the cluster."""
    to = os.path.join(there, "jobs", os.path.basename(job["folder"]))
    os.makedirs(os.path.dirname(to), exist_ok=True)
    return shutil.move(job["folder"], to)


def fake(cheap=2, **more):
    import torch
    env = TS.environment(cheap=cheap, SKIP_CONDA="1", NCPUS=str(torch.get_num_threads()),
                         FAKE_PBS_SPOOL=os.path.join(_tmpdir("t91_spool"), "s"),
                         FAKE_PBS_DELAY="0.05", **more)
    env["PATH"] = FAKE_PBS + os.pathsep + env["PATH"]
    return env


def submit(folder, env, *args, code=0):
    q = subprocess.run(["bash", os.path.join(folder, "submit.sh")] + list(args), env=env,
                       cwd="/", capture_output=True, text=True, timeout=WAIT_S)
    assert q.returncode == code, (q.returncode, q.stdout, q.stderr)
    return q.stdout


def finish(folder, env):
    """Waits for every job submitted; {stage: [exit status of each round]}."""
    out, t0 = {}, time.time()
    with open(os.path.join(folder, "jobs.ids")) as fh:
        ids = [x.split() for x in fh]
    for stage, job in ids:
        f = os.path.join(env["FAKE_PBS_SPOOL"], "%d.json" % int(re.match(r"\d+", job).group()))
        while True:
            with open(f) as fh:
                rec = json.load(fh)
            if rec["state"] == "F":
                break
            assert time.time() - t0 < WAIT_S, (stage, logs(folder))
            time.sleep(0.1)
        out.setdefault(stage, []).append(rec["exit_status"])
    return out


def logs(folder, stage=""):
    d, out = os.path.join(folder, "logs"), {}
    for f in sorted(os.listdir(d)):
        if f.startswith(stage):
            with open(os.path.join(d, f)) as fh:
                out[f] = fh.read()
    return out


def files_under(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder)
                  for d, _s, fs in os.walk(folder) for f in fs)


def check_bytes(folder):
    """Every text file of a job: no byte above 127, no carriage return; `bash -n` of the scripts."""
    n = 0
    for rel in files_under(folder):
        if rel.endswith((".npz", ".png")):
            continue
        with open(os.path.join(folder, rel), "rb") as fh:
            data = fh.read()
        assert max(data, default=0) < 128 and b"\r" not in data, rel
        n += 1
    for f in (J.SCRIPT, J.SUBMIT):
        q = subprocess.run(["bash", "-n", os.path.join(folder, f)], capture_output=True, text=True)
        assert q.returncode == 0 and not q.stderr, (f, q.stderr)
    return n


def equal_records(here, there, subject, steps_, layout="posteriors", moved=None):
    """moved: (folder there, folder here) of the recordings; the summary of Detection says where the
    recording was read, which is the one thing that differs."""
    for s in steps_:
        a, b = R.read(here, layout, subject, s), R.read(there, layout, subject, s)
        assert a is not None and b is not None, (subject, s)
        assert set(a["needs"]) == set(b["needs"])       # digests of files that hold their timing
        if moved is not None:
            b["summary"] = json.loads(json.dumps(b["summary"]).replace(*moved))
        same(dict(a, needs=0), dict(b, needs=0))


# ------------------------------------------------------------------ the environment block
def _bin(d, name, text):
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name)
    with open(p, "w") as fh:
        fh.write(text)
    os.chmod(p, 0o755)


def _markers(script, bin_, home):
    """The repository's own helper on a scratch repository with a scratch origin: what the branch
    hpc-status holds after each job of a check, an array of 2, a failure and a last stage."""
    top = _tmpdir("t91_marks")
    origin, code = os.path.join(top, "origin.git"), os.path.join(top, "SBI")

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t"] + list(args),
                              check=True, capture_output=True, text=True,
                              env=dict(os.environ, HOME=home)).stdout
    git("init", "-q", "--bare", origin)
    git("init", "-q", code)
    os.makedirs(os.path.join(code, "specs", "roadmap"))
    shutil.copy(os.path.join(_REPO, "specs", "roadmap", "hpc_status.sh"),
                os.path.join(code, "specs", "roadmap"))
    git("-C", code, "add", "specs")
    git("-C", code, "commit", "-q", "-m", "x")
    git("-C", code, "remote", "add", "origin", origin)
    # job, element, tasks, last, exit -> the state of that job's marker then
    for job, k, n, last_, code_, want in (
            ("1", None, 1, 0, 0, "running"), ("2[]", 0, 2, 0, 0, "running"),
            ("2[]", 1, 2, 0, 0, "running"), ("3", None, 1, 0, 4, "failed"),
            ("4", None, 1, 1, 0, "done"), ("5", None, 1, 1, 3, "failed")):
        env = {"PATH": bin_ + ":/usr/bin:/bin", "HOME": home, "JOB_DIR": "/j", "STAGE": "s",
               "SBI_DIR": code, "ENV_NAME": "good", "ROADMAP_STAGE": "I91", "N_TASKS": str(n),
               "ROADMAP_LAST": str(last_), "PBS_JOBID": job + ".fake", "STUB_EXIT": str(code_)}
        if k is not None:
            env["PBS_ARRAY_INDEX"] = str(k)
        q = subprocess.run(["bash", script], env=env, capture_output=True, text=True, timeout=60)
        assert q.returncode == code_, (q.stdout, q.stderr)
        mark = json.loads(git("-C", origin, "show", "hpc-status:runs/I91/%s.fake.json"
                              % job.replace("[]", "")))
        assert (mark["state"], mark["n_tasks"]) == (want, n), (job, mark)


def test_t91c_environment():
    top = _tmpdir("t91_env")
    code, bin_ = os.path.join(top, "SBI"), os.path.join(top, "bin")
    os.makedirs(os.path.join(code, "hpc", "pipeline", "jobs"))
    os.makedirs(os.path.join(code, "specs", "roadmap"))
    # as a foreign activate.d script: a variable nobody set, read by the hook AND the activation
    _bin(bin_, "conda", "#!/bin/bash\n[ \"$2\" = hook ] || exit 1\ncat <<'EOF'\n"
         "echo \"hook ${-//[^eu]/} $_CONDA_SET_NOBODY\"\n"
         "conda() { [ \"$2\" = good ] || return 1; echo \"activate $2 $_CONDA_SET_NOBODY2\"; "
         "export CONDA_DEFAULT_ENV=\"$2\"; }\nEOF\n")
    _bin(bin_, "python3", "#!/bin/bash\necho \"STUB-PY: $* flags\"\nexit ${STUB_EXIT:-0}\n")
    _bin(os.path.join(code, "specs", "roadmap"), "hpc_status.sh",
         "roadmap_job_start() { echo \"MARK start $ROADMAP_STAGE of $ROADMAP_N_TASKS\"; }\n"
         "roadmap_job_end() { echo \"MARK end $1\"; }\n")
    script = os.path.join(top, "run_task.pbs")
    with open(script, "w") as fh:
        fh.write(J.RUN_TASK)
    home = os.path.join(top, "home")
    os.makedirs(home)

    def run(want, marked=False, **more):
        env = {"PATH": bin_ + os.pathsep + "/usr/bin:/bin", "HOME": home, "JOB_DIR": "/j",
               "STAGE": "sample", "SBI_DIR": code, "ENV_NAME": "good", "N_TASKS": "4",
               "PBS_ARRAY_INDEX": "2"}
        env.update(more)
        q = subprocess.run(["bash", script], env=env, capture_output=True, text=True, timeout=60)
        assert q.returncode == want, (q.returncode, q.stdout, q.stderr)
        assert q.stdout.strip().splitlines()[-2 if marked else -1] == \
            "STEPS JOB EXIT: %d" % want, q.stdout
        return q.stdout
    call = "STUB-PY: -m sbitool steps task --job /j --stage sample --task 2 flags"
    out = run(0)
    assert "activate good" in out and call in out and "env good" in out and "MARK" not in out
    assert "hook e" in out, "set +u stands before the hook: %s" % out
    shutil.copy(os.path.join(_REPO, "hpc", "pipeline", "jobs", "activate_env.sh"),
                os.path.join(code, "hpc", "pipeline", "jobs"))
    out = run(0)
    assert "activate good" not in out.split("STEPS JOB:")[1] and call in out
    out = run(96, ENV_NAME="bad")
    assert "RUN_ARGV ENV FAULT" in out and "STUB-PY" not in out
    # "done" is the last stage's word; the others say when they start, and when they fail
    for last_, code_, end in (("1", 0, True), ("1", 4, True), ("0", 0, False), ("0", 4, True)):
        out = run(code_, STUB_EXIT=str(code_), ROADMAP_STAGE="I91", ROADMAP_LAST=last_, marked=end)
        assert "MARK start I91 of 4" in out and ("MARK end %d" % code_ in out) == end, out
    # the repository's own helper, in a folder that is no git checkout: it says so, the job goes on
    shutil.copy(os.path.join(_REPO, "specs", "roadmap", "hpc_status.sh"),
                os.path.join(code, "specs", "roadmap"))
    q = subprocess.run(["bash", script], env={
        "PATH": bin_ + ":/usr/bin:/bin", "HOME": home, "JOB_DIR": "/j", "STAGE": "check",
        "SBI_DIR": code, "ENV_NAME": "good", "ROADMAP_STAGE": "I91"},
        capture_output=True, text=True)
    assert q.returncode == 0 and call.replace("sample --task 2", "check --task 0") in q.stdout
    assert "[roadmap] repository not found" in q.stderr, q.stderr
    _markers(script, bin_, home)
    # the block of the delivery rules, in its order
    lines = [x.strip() for x in J.RUN_TASK.splitlines()]
    at = [lines.index(x) for x in ("set -euo pipefail", "set +u",
                                   'eval "$(conda shell.bash hook)"',
                                   'conda activate "$ENV_NAME"', "set -u")]
    assert at == sorted(at) and at[4] - at[1] == 3, at


# ------------------------------------------------------------------ T91d
def test_t91d_write():
    gone = [(A1, "summaries"), (A1, "gate"), (A1, "draws")]
    prj, there = well_project("t91d", gone)
    with open(prj.file, "rb") as fh:
        mine = fh.read()
    before = TP.snapshot(prj.folder)
    p = dict(CC, **{PO.K_CHAINS: 40, PO.K_N: 500})
    job = J.write(prj, "posteriors", [WELL], list(reversed(NODE_STEPS)), params=p, n_parts=100)
    got = [(s["name"], s["kind"], len(s["tasks"])) for s in job["stages"]]
    assert got == [("check", "check", 1), ("draws", "run", 1), ("node", "run", 1),
                   ("sample", "part", 4), ("sample_merge", "merge", 1), ("cond", "run", 1),
                   ("ccorr", "part", 100), ("ccorr_merge", "merge", 1)], got
    by = {s["name"]: s for s in job["stages"]}
    nid = "node:" + N.resolve(prj, WELL)["id"]
    base = {"layout": "posteriors", "subject": nid}
    assert by["draws"]["tasks"] == [[dict(base, form="run", subject=A1, steps=["draws"])]]
    assert by["node"]["tasks"] == [[dict(base, form="run", subject=WELL, steps=["node"])]]
    assert by["sample"]["tasks"][3] == [dict(base, form="part", step="sample", part=3, n_parts=4)]
    assert by["sample_merge"]["tasks"] == [[dict(base, form="merge", step="sample"),
                                            dict(base, form="run", steps=["structure"])]]
    assert all(re.fullmatch(r"[a-z_]{1,12}", s["name"]) for s in job["stages"])
    # the folder
    folder = job["folder"]
    assert os.path.dirname(folder) == os.path.join(prj.folder, "jobs")
    assert re.fullmatch(r"posteriors-\d{8}T\d{6}-[0-9a-f]{4}", os.path.basename(folder))
    with open(job["file"]) as fh:
        assert fh.read() == job["text"] and job["file"] == os.path.join(folder, "submit.sh")
    rec = "project/results/posteriors/b/A1/windows"
    assert files_under(folder) == sorted(["plan.json", "run_task.pbs", "submit.sh",
                                          "project/project.json", "project/config/sbitool.json",
                                          rec + ".json", rec + ".npz"]), files_under(folder)
    n = check_bytes(folder)
    plan = J.read_plan(folder)
    assert plan["given"] == {f[8:]: R.digest_file(os.path.join(folder, f))
                             for f in files_under(folder) if f.startswith("project/")}
    # this project is as it was; the other one opens with the cluster's paths
    with open(prj.file, "rb") as fh:
        assert fh.read() == mine
    after = {k: v for k, v in TP.snapshot(prj.folder).items() if k in before}
    assert after == before
    other = P.open(os.path.join(folder, "project"))
    d, e = (x.describe(list_sources=False) for x in (prj, other))
    assert e["model"]["path"] == os.path.join(there, "model.sbibundle")
    s0, s1 = d["sources"]["recordings"][0], e["sources"]["recordings"][0]
    assert s1 == dict(s0, path=os.path.join(there, "data")) and s0["path"] == TP.ctx().data
    # the dry run: one qsub line a stage and round, nothing submitted
    out = submit(folder, dict(os.environ, PATH="/usr/bin:/bin"), "--dry-run")
    lines = [x for x in out.splitlines() if x.startswith("qsub ")]
    assert len(lines) == 8 and out.strip().endswith("STEPS DRY RUN OK: nothing submitted")
    assert "-J 0-3%2" in lines[3] and " -J " not in lines[0] and "depend" not in lines[0]
    assert "depend=afterok:<ccorr.1>" in lines[7] and "ncpus=2:mem=4gb" in lines[7]
    assert not os.path.exists(os.path.join(folder, "jobs.ids"))
    assert ["ROADMAP_LAST=1" in x for x in lines] == [False] * 7 + [True]
    submit(folder, dict(os.environ), "--nope", code=2)
    print("[T91d] %d text files checked byte by byte, 2 scripts by bash -n" % n)


def test_t91d_refusals():
    prj, there = well_project("t91d_ref")
    path = prj.path_for("config", "cluster.json")
    jobs_dir = os.path.join(prj.folder, "jobs")
    good = J.read_cluster(prj)

    def no(name, line, subjects, steps_, layout="posteriors", **more):
        exc = refused(lambda: J.write(prj, layout, subjects, steps_, more.pop("params", CC),
                                      **more), name, line)
        assert os.listdir(jobs_dir) == [], line
        return exc

    def with_cluster(**over):
        c = copy.deepcopy(good)
        for k, v in over.items():
            (c["paths"] if k in c["paths"] else c)[k] = v
        J.save_cluster(prj, c)
    os.remove(path)
    no("The cluster", "config/cluster.json is not there", [WELL], ["node"])
    with_cluster()
    no("The job", "no step chosen", [WELL], [])
    no("The job", A1 + ": posteriors has no such step: sample", [A1], ["sample"])
    no("The job", WELL + ": posteriors has no such step: gate", [WELL], ["gate", "node"])
    no("The job", A1 + ": processing has no such step: nope", [A1], ["nope"], "processing")
    no("The job", "b/none: not a recording of this project", ["b/none"], ["windows"])
    no("The node", "Node: b/none is not a recording of this project", ["node:well:b/none"],
       ["node"])
    for who, more in ((A1, []), (WELL, ["node"])):
        no("Not available yet", "the predictive check is not built", [who], ["ppc"] + more)
    no("Run the earlier step first", "Posteriors, Node: not run", [WELL], ["sample"])
    no("Run the earlier step first", "Processing, Detection: not run", [A1], ["win"], "processing")
    no("Configuration", None, [WELL], ["node"], params={"no.such": 1})
    no("The job", "the held-out arrays need a source", None, ["heldout"], "diagnostics")
    no("The job", "nope: not a simulations source of this project", None, ["heldout"],
       "diagnostics", heldout={"simulations": "nope"})
    with_cluster(recordings={})
    no("The job", "b: no path on the cluster", [A1], ["windows"])
    with_cluster(model=None)
    no("The job", "the model file has no path on the cluster", [WELL], ["node"])
    with_cluster(sbix_dir=None)
    no("The cluster", "sbix_dir: empty, and the job needs the Sbi-extractor", [A1], ["windows"])
    # a step that the job's own steps make stale
    with_cluster()
    with TP.cheap():
        for s in ("node", "sample"):
            PO.run(prj, WELL, s, CC)
        no("Run the earlier step first", "Posteriors, Draws of the node: stale", [WELL],
           ["node", "ccorr"])
        no("Run the earlier step first", "Posteriors, Node: stale", [A1, WELL],
           ["windows", "draws", "sample"])
        no("Parts", "0 parts", [WELL], ["ccorr"], n_parts=0)
        # the values of the job, not the project's: `node` ran with others
        no("Run the earlier step first", "Posteriors, Node: stale", [WELL], ["sample"],
           params=dict(CC, **{PO.K_CANDIDATES: 6}))
        # what is sent: the records read, each member's, and the units already here
        job = J.write(prj, "posteriors", [WELL], ["ccorr", "sample"], CC)
    nid = N.resolve(prj, WELL)["id"]
    sent = {os.path.dirname(f) + "/" + os.path.basename(f).split(".")[0]
            for f in J.read_plan(job["folder"])["given"] if not J.is_part(f)}
    assert sent == {"/project", "config/sbitool", "results/nodes/%s/node" % nid,
                    "results/posteriors/b/A1/windows", "results/posteriors/b/A1/draws"}, sent
    units = [f for f in J.read_plan(job["folder"])["given"] if J.is_part(f)]
    assert len(units) == 3, units


def test_t91d_advice():
    prj, _there = well_project("t91d_adv", resources=dict(
        resources(), run=dict(ncpus=1, mem="1gb", walltime="00:00:01", rounds=1)))
    e = J.expected(prj, "posteriors", WELL, ["sample", "node", "structure"], CC)
    assert [x["stage"] for x in e] == ["node", "sample", "sample_merge"]
    assert e[0]["seconds"] > 0 and PO.NOTE_HPC in e[0]["note"]
    assert e[1]["seconds"] is None and e[1]["note"] == "Posteriors, Node: not run"
    assert e[2]["note"] == "not estimated"
    assert J.expected(prj, "posteriors", A1, ["draws"])[0]["seconds"] is None
    assert J.expected(prj, "processing", A1, ["det"]) == [
        {"stage": "recordings", "seconds": None, "parts": 1, "seconds_per_part": None,
         "basis": None, "note": "not estimated"}]
    PO.run(prj, WELL, "node", CC)               # on the real flows, so that a call takes long
    p = dict(CC, **{PO.K_GRID: 60})
    job = J.write(prj, "posteriors", [WELL], ["cond", "sample"], p)
    by = {q["name"]: q for q in job["problems"]}
    assert set(by) == {"One part", "The walltime may be too short"}, by
    assert by["One part"]["line"] == \
        "the draws of the node run as one task: 10 chains or fewer are one group"
    assert re.fullmatch(r"about \d+\.\d h for one part on this computer, 00:00:01 asked",
                        by["The walltime may be too short"]["line"]), by
    assert {q["severity"] for q in job["problems"]} == {"advise"}
    st = {s["name"]: s for s in job["stages"]}
    assert st["cond"]["expected"][0]["seconds"] > 1 and st["check"]["expected"] == []


# ------------------------------------------------------------------ T91e
def test_t91e_processing():
    TPR._need(extractor=True)
    prj = TPR._project("t91e_proc")
    there, ref = os.path.join(_tmpdir("t91e_proc_there"), "a b"), TS.copy_of(prj, "t91e_ref")
    shutil.copytree(TPR._data(), os.path.join(there, "data"))
    J.save_cluster(prj, cluster_of(there, ["batch1"], paths={
        "model": None, "simulations": {},
        "recordings": {"batch1": os.path.join(there, "data")}}))      # a blank: it is in JSON
    subjects = ["batch1/rec_A", "batch1/rec_B"]
    job = J.write(prj, "processing", subjects, TPR.ORDER)
    assert [(s["name"], len(s["tasks"])) for s in job["stages"]] == [("check", 1),
                                                                     ("recordings", 2)]
    # copied beside, a path without a blank: qsub -v
    folder = send(job, _tmpdir("t91e_proc_job"))
    env = fake(cheap=None)
    out = submit(folder, env)
    assert out.strip().endswith("STEPS SUBMIT OK")
    assert finish(folder, env) == {"check": [0], "recordings": [0]}, logs(folder)
    assert "STEPS CHECK OK: 2 source(s), model none" in logs(folder, "check")["check.1.log"]
    for k, s in enumerate(subjects):
        text = logs(folder)["recordings.1.%d.log" % k]
        assert "STEPS OK: processing %s: 8 run, 0 already done" % s in text
        assert "STEPS TASK OK: recordings %d" % k in text
        assert text.strip().endswith("STEPS JOB EXIT: 0")
        for step in TPR.ORDER:
            PR.run(ref, s, step)
    got = J.load(prj, folder)
    assert len(got["loaded"]) == 16 and got["refused"] == [] and got["parts"] == 0, got
    assert [q["fraction"] for q in got["progress"]["stages"]] == [1.0, 1.0]
    for s in subjects:
        equal_records(ref, prj, s, TPR.ORDER, "processing",
                      moved=(os.path.join(there, "data"), TPR._data()))
        assert {v["state"] for v in PR.states(prj, s).values()} == {"done"}
    assert R.read_record(prj, "processing", subjects[0], "det")["route"] == "hpc"
    # two steps from the records that came back: what is sent is what they need, at any depth
    for s in ("stats", "hist"):
        for ext in (".json", ".npz"):
            f = os.path.join(R.record_dir(prj, "processing", subjects[0]), s + ext)
            if os.path.exists(f):
                os.remove(f)
    job = J.write(prj, "processing", subjects[:1], ["hist", "stats"])
    folder = send(job, there)           # its path may hold a blank when nothing is submitted
    sent = [f for f in J.read_plan(folder)["given"] if f.endswith(".json") and "/" in f]
    assert sorted(sent) == ["analysis/batch1/rec_A/processing/%s.json" % s
                            for s in ("det", "filt", "ref", "win")] + [
                                "config/sbitool.json"], sent
    for st in job["stages"]:
        TS.steps("task", "--job", folder, "--stage", st["name"], "--task", 0)
    got = J.load(prj, folder)
    assert [q["step"] for q in got["loaded"]] == ["hist", "stats"] and got["refused"] == [], got
    equal_records(ref, prj, subjects[0], ("stats", "hist"), "processing")
    submit(folder, env, "--dry-run", code=3)    # and is refused by submit.sh
    print("[T91e] Processing there and back: 16 records equal bit for bit; two of them again")


def test_t91e_model():
    """Network diagnostics from a bank and from an evaluation; the stages of an Embeddings job."""
    from sbitool import diagnostics as D
    from sbitool.tests import test_smoke_tool_diagnostics as TD
    T41 = TD._t41()
    c = T41._ctx()
    name = T41.ENSEMBLES[0]
    sim, samples = os.path.dirname(c["view"].sim_glob), os.path.join(c["out_root"], "samples")
    prj = TD._fixture_project("t91_model", c["bundles"][name][0], sim)
    TS._TMP.append(os.path.dirname(prj.folder))
    there, ref = _tmpdir("t91_model_there"), TS.copy_of(prj, "t91_model_ref")
    shutil.copytree(sim, os.path.join(there, "bank"))
    shutil.copy(c["bundles"][name][0], os.path.join(there, "model.sbibundle"))
    J.save_cluster(prj, cluster_of(there, [], paths={
        "model": os.path.join(there, "model.sbibundle"), "recordings": {},
        "simulations": {"sims": os.path.join(there, "bank")}}))
    refused(lambda: J.write(prj, "diagnostics", None, ["sbc"]), "Run the earlier step first",
            "Network diagnostics, Held-out simulations: not run")
    for held, fill in (({"simulations": "sims", "rows_per_network": 1},
                        lambda: D.compute_heldout(ref, "sims", 1)),
                       ({"evaluation": samples}, lambda: D.load_evaluation(ref, samples))):
        fill()
        D.run(ref, None, "logprob")
        job = J.write(prj, "diagnostics", None, ["logprob", "heldout"], heldout=held)
        assert job["stages"][1]["tasks"] == [[{
            "form": "run", "layout": "diagnostics", "subject": None,
            "steps": ["heldout", "logprob"], "heldout": held}]]
        assert job["stages"][1]["name"] == "model"
        folder = send(job, there)
        out, _err = TS.steps("check", "--job", folder)
        assert TS.last(out).startswith("STEPS CHECK OK: 1 source(s), model "), out
        TS.steps("task", "--job", folder, "--stage", "model", "--task", 0)
        assert {q["step"] for q in J.load(prj, folder)["loaded"]} == {"heldout", "logprob"}
        # the summary names the bank's folder, the cluster's
        equal_records(ref, prj, None, ("heldout", "logprob"), "diagnostics",
                      moved=(os.path.join(there, "bank"), sim))
    # Embeddings: the recording and the model there, the needed records
    prj, there = well_project("t91_emb")
    job = J.write(prj, "embeddings", [A1, A2], ["nbrs", "load"])
    assert [(s["name"], len(s["tasks"])) for s in job["stages"]] == [("check", 1),
                                                                     ("recordings", 2)]
    plan = J.read_plan(job["folder"])
    assert plan["reads"] == {"recordings": [A1, A2], "extractor": True, "spikeinterface": False}
    assert job["stages"][1]["tasks"][1][0]["steps"] == ["load", "nbrs"]
    refused(lambda: J.write(prj, "embeddings", [A1], ["nbrs"]), "Run the earlier step first",
            "Embeddings, Embeddings and projections: not run")


def test_t91e_node():
    gone = [(A2, s) for s in ("summaries", "gate", "draws", "windows")]
    prj, there = well_project("t91e", gone, resources=resources(rounds=2))
    ref = TS.copy_of(TP.ctx().prj, "t91e_noderef")
    with TP.cheap():
        for s in NODE_STEPS:
            PO.run(ref, BATCH, s, CC)
        job = J.write(prj, "posteriors", [BATCH], NODE_STEPS, CC, n_parts=3)
    assert [(s["name"], len(s["tasks"])) for s in job["stages"]] == [
        ("check", 1), ("draws", 1), ("node", 1), ("sample", 3), ("sample_merge", 1), ("cond", 1),
        ("ccorr", 3), ("ccorr_merge", 1)]
    assert job["stages"][1]["tasks"][0][0]["steps"] == ["windows", "draws"]
    folder, env = send(job, there), fake()
    submit(folder, env)
    codes = finish(folder, env)
    assert codes == dict({s["name"]: [0] for s in job["stages"]}, sample=[0, 0], ccorr=[0, 0]), \
        (codes, logs(folder))
    text = logs(folder)
    assert re.search(r"STEPS CHECK OK: 2 source\(s\), model %s"
                     % R.digest_file(TP.ctx().model)[:12], text["check.1.log"])
    assert "STEPS PART OK: sample part 2 of 3" in text["sample.1.2.log"]
    assert all(x.strip().endswith("STEPS JOB EXIT: 0") and "STEPS TASK OK: " in x
               for x in text.values())
    out, _err = TS.steps("status", "--job", folder)
    assert TS.last(out) == "STEPS STATUS OK" and out.count("100 %") == 8, out
    inner = P.open(os.path.join(folder, "project"))
    nid = "node:" + N.resolve(ref, BATCH)["id"]
    digests = {s: R.digest(inner, "posteriors", nid, s) for s in NODE_STEPS}
    # back, from yet another place
    back = shutil.copytree(folder, os.path.join(_tmpdir("t91e_back"), "x"))
    got = J.load(prj, back)
    assert got["refused"] == [] and got["parts"] == 3 + 5, got
    assert {(q["subject"], q["step"]) for q in got["loaded"]} == \
        {(A2, "windows"), (A2, "draws")} | {(nid, s) for s in NODE_STEPS}
    equal_records(ref, prj, A2, ("windows", "draws"))
    equal_records(ref, prj, nid, NODE_STEPS)
    with TP.cheap():
        assert {v["state"] for v in PO.states(prj, BATCH, CC).values()} == {"done"}
    # submitted again: nothing is computed again
    submit(folder, env)
    assert set(sum(finish(folder, env).values(), [])) == {0}, logs(folder)
    assert digests == {s: R.digest(inner, "posteriors", nid, s) for s in NODE_STEPS}
    assert "0 run, 2 already done" in logs(folder)["draws.1.log"]
    print("[T91e] a node of two recordings there and back: 7 records equal bit for bit")


def test_te8_set():
    """Block E8: a job for a set of three regions, one of them done here: the tasks of the other
    two, there and back; the set is then done, its average that of a local run."""
    names = TP.REGIONS[:3]
    of = {"level": "region", "names": names}
    prj, there = well_project("te8j", ())
    ref = TS.copy_of(TP.ctx().prj, "te8j_ref")
    with TP.cheap():
        for s in NODE_STEPS:
            PO.run(ref, of, s, CC)
            PO.run(prj, "node:region:" + names[0], s, CC)
        spec = N.resolve_set(prj, of)["spec"]
        job = J.write(prj, "posteriors", [spec], NODE_STEPS, CC, n_parts=2)
        cost = J.expected(prj, "posteriors", spec, ["node"], CC)
        assert [(c["stage"], c["seconds"] is not None) for c in cost] == [("node", True)]
    left = ["node:region:" + n for n in names[1:]]
    assert [(s["name"], len(s["tasks"])) for s in job["stages"]] == [
        ("check", 1), ("node", 2), ("sample", 4), ("sample_merge", 2), ("cond", 2), ("ccorr", 4),
        ("ccorr_merge", 2)]
    assert [t[0]["subject"] for t in job["stages"][1]["tasks"]] == left
    assert [e["subject"] for e in job["stages"][1]["expected"]] == left
    folder, env = send(job, there), fake()
    inner = P.open(os.path.join(folder, "project"))
    sid = N.SET_PREFIX + N.resolve_set(prj, of)["id"]
    assert N.resolve_set(inner, sid)["names"] == names      # its description went along
    submit(folder, env)
    assert set(sum(finish(folder, env).values(), [])) == {0}, logs(folder)
    got = J.load(prj, folder)
    assert got["refused"] == [], got
    with TP.cheap():
        for s in NODE_STEPS:
            a, b = (PO.read(q, sid, s, CC) for q in (prj, ref))
            assert (a["state"], a["line"]) == ("done", "3 of 3 nodes computed"), (s, a["reasons"])
            for k, v in b["average"]["results"].items():
                m, n = v["mean"], a["average"]["results"][k]["mean"]
                for x, y in zip(m, n) if isinstance(m, list) else [(m, n)]:     # `one`: a list
                    assert np.array_equal(x, y, equal_nan=True), (s, k)
        # every node done: the job is written for all of them, as for one node asked for again
        job = J.write(prj, "posteriors", [spec], ["cond"], CC)
    assert len(job["stages"][1]["tasks"]) == 3


# ------------------------------------------------------------------ T91f
def _sampling(tag, **over):
    """A project whose node is there, and a job of `sample` alone."""
    prj, there = well_project(tag, **over)
    with TP.cheap():
        PO.run(prj, WELL, "node", CC)
        job = J.write(prj, "posteriors", [WELL], ["sample", "structure"], CC)
        ref = TS.copy_of(prj, tag + "_ref")
        for s in ("sample", "structure"):
            PO.run(ref, WELL, s, CC)
    return prj, there, job, ref


def test_t91f_element():
    prj, there, job, ref = _sampling("t91f")
    folder, env = send(job, there), fake(FAKE_PBS_FAIL_ONCE="1")
    submit(folder, env)
    codes = finish(folder, env)
    assert codes == {"check": [0], "sample": [0], "sample_merge": [3]}, (codes, logs(folder))
    assert "STEPS REFUSE: Draws of the node: 1 of 3 parts are not there: " in \
        logs(folder)["sample_merge.1.log"]
    q = {s["name"]: s for s in J.progress(folder)["stages"]}
    assert (q["sample"]["not_started"], q["sample"]["done"], q["sample"]["fraction"]) == (1, 2, 2/3)
    assert q["sample_merge"]["refused"] == 1 and q["sample_merge"]["problems"] == [
        dict(q["sample_merge"]["problems"][0], task=0, line="1 of 3 parts are not there")]
    # what there is, here: it can be finished here
    here = TS.copy_of(prj, "t91f_here")
    got = J.load(here, folder)
    assert (got["loaded"], got["refused"], got["parts"], got["kept"]) == ([], [], 2, []), got
    with TP.cheap():
        assert PO.parts(here, WELL, "sample", CC)["done"] == 2
        PO.run(here, WELL, "sample", CC)
    equal_records(ref, here, WELL_ID(ref), ["sample"])
    submit(folder, env)
    assert finish(folder, env) == {"check": [0], "sample": [0], "sample_merge": [0]}, logs(folder)
    assert J.load(prj, folder)["refused"] == []
    equal_records(ref, prj, WELL_ID(ref), ["sample", "structure"])


def WELL_ID(prj):
    return "node:" + N.resolve(prj, WELL)["id"]


def test_t91f_stopped():
    prj, there, job, ref = _sampling("t91f_stop")
    folder = send(job, there)
    env = dict(TS.environment(cheap=2, slow=0.002), JOB_DIR=folder, STAGE="sample", N_TASKS="3",
               SBI_DIR=_REPO, SBIX_DIR=os.environ["SBIX_CLONE"], ENV_NAME="none", SKIP_CONDA="1",
               PBS_ARRAY_INDEX="1", PBS_JOBID="7[1].fake")
    env["NCPUS"] = "2"
    script = os.path.join(folder, "run_task.pbs")
    q = subprocess.Popen(["bash", script], env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
    inner = os.path.join(folder, "project", "results", "nodes")
    t0 = time.time()
    while not any(f == "part-1.npz" for _d, _s, fs in os.walk(inner) for f in fs):
        assert q.poll() is None and time.time() - t0 < WAIT_S, q.communicate()
        time.sleep(0.02)
    with open(os.path.join(folder, "progress", "sample-1.json")) as fh:
        s = json.load(fh)
    assert s["state"] == "running" and s["job_id"] == "7[1].fake" and s["stage"] == "sample"
    os.killpg(q.pid, signal.SIGTERM)            # as PBS: every process of the job
    out, _ = q.communicate(timeout=WAIT_S)
    assert q.returncode == ST.EXIT_STOPPED and "STEPS STOPPED: sample: " in out, out
    assert out.strip().endswith("STEPS JOB EXIT: 4") and "STEPS TASK OK" not in out
    row = {r["name"]: r for r in J.progress(folder)["stages"]}["sample"]
    assert (row["stopped"], row["not_started"]) == (1, 2)
    assert row["problems"][0]["name"] == "Cancelled"
    # the element again, then the others
    env.update(STEPS_SLOW="0")
    for k in (1, 0, 2):
        env["PBS_ARRAY_INDEX"] = str(k)
        q = subprocess.run(["bash", script], env=env, capture_output=True, text=True)
        assert q.returncode == 0 and "STEPS PART OK: sample part %d of 3" % k in q.stdout, q.stdout
    env.update(STAGE="sample_merge", PBS_ARRAY_INDEX="0")
    q = subprocess.run(["bash", script], env=env, capture_output=True, text=True)
    assert q.returncode == 0, (q.stdout, q.stderr)
    assert J.load(prj, folder)["refused"] == []
    equal_records(ref, prj, WELL_ID(ref), ["sample", "structure"])


# ------------------------------------------------------------------ T91g
def test_t91g_again():
    """The project keeps its copy of the job; the cluster's is another."""
    prj, there = well_project("t91g_again")
    with TP.cheap():
        PO.run(prj, WELL, "node", CC)
        nid, ref = WELL_ID(prj), TS.copy_of(prj, "t91g_again_ref")
        for s in ("sample", "structure"):
            PO.run(ref, WELL, s, CC)
        job = J.write(prj, "posteriors", [WELL], ["sample", "structure"], CC)
        name = os.path.basename(job["folder"])
        folder = shutil.copytree(job["folder"], os.path.join(there, "jobs", name))
        inner = P.open(os.path.join(folder, "project"))
        units = PO._under_checks(inner, nid, "sample", CC, PO._units)
        rel = [os.path.relpath(units.file(u), inner.folder) for u in range(3)]
        calls, n = PS.sampler_calls(10, CC[PO.K_WARMUP], CC[PO.K_KEEP]), [0]

        def cancel():
            n[0] += 1
            return n[0] > n[1]

        def stop(project, unit, share):
            n[:] = [0, share * calls]
            refused(lambda: PO.run_part(project, nid, "sample", unit, 3, CC, cancel=cancel),
                    "Cancelled")
        # during the run: one group done, the second half done, the third not begun
        PO.run_part(inner, nid, "sample", 0, 3, CC)
        stop(inner, 1, 0.7)
        got = J.load(prj, folder)
        assert (got["loaded"], got["parts"], got["kept"], got["problems"]) == ([], 2, [], []), got
        ledger = os.path.join(job["folder"], "loaded.json")
        with open(ledger, "rb") as fh:
            raw = fh.read()
        assert max(raw) < 128 and json.loads(raw)["files"] == {
            r: R.digest_file(os.path.join(inner.folder, r)) for r in rel[:2]}
        gone = TS.copy_of(prj, "t91g_again_gone")
        shutil.rmtree(os.path.join(gone.folder, "jobs", name))
        local = TS.copy_of(prj, "t91g_again_local")
        # the cluster ends; loaded again: the uninterrupted run's record
        for k in (1, 2):
            PO.run_part(inner, nid, "sample", k, 3, CC)
        PO.merge(inner, nid, "sample", CC, route="hpc")
        PO.run(inner, nid, "structure", CC, route="hpc")
        got = J.load(prj, folder)
        assert (got["parts"], got["kept"], got["refused"]) == (2, [], []), got
        assert {q["step"] for q in got["loaded"]} == {"sample", "structure"}
        equal_records(ref, prj, nid, ["sample", "structure"])
        assert {v["state"] for k, v in PO.states(prj, nid, CC).items()
                if k in ("sample", "structure")} == {"done"}
        # the half-done group went on here between the two loads: kept, and named
        stop(local, 1, 0.25)
        mine = R.digest_file(os.path.join(local.folder, rel[1]))
        assert mine != json.loads(raw)["files"][rel[1]]
        got = J.load(local, folder)
        assert (got["parts"], got["kept"]) == (1, [rel[1]]), got
        assert R.digest_file(os.path.join(local.folder, rel[1])) == mine
        # a record loaded, then computed again here: kept too, at every later load
        time.sleep(1.1)                         # the records' times are in whole seconds
        PO.run(prj, nid, "structure", CC)
        mine = R.digest(prj, "posteriors", nid, "structure")
        for _again in range(2):
            got = J.load(prj, folder)
            assert got["kept"] == ["results/nodes/%s/structure.json" % nid[5:]], got
            assert R.digest(prj, "posteriors", nid, "structure") == mine
        # a record older than the job is what it was asked to compute again: replaced
        old = TS.copy_of(ref, "t91g_again_old")
        assert R.read_record(old, "posteriors", nid, "sample")["route"] == "local"
        got = J.load(old, folder)
        assert len(got["loaded"]) == 2 and all(q["replaced"] for q in got["loaded"]), got
        assert all(J.is_part(r) for r in got["kept"]), "its own units are kept, no record is"
        assert R.read_record(old, "posteriors", nid, "sample")["route"] == "hpc"
        # without the project's copy of the job: what is here is the user's, and it is said
        got = J.load(gone, folder)
        assert (got["parts"], got["kept"]) == (1, [rel[1]]), got
        assert [q["line"] for q in got["problems"]] == ["jobs/%s is not there" % name]
        assert not os.path.exists(os.path.join(gone.folder, "jobs", name))


def test_t91g_units():
    prj, there = well_project("t91g_units")
    calls, n = PS.sampler_calls(10, CC[PO.K_WARMUP], CC[PO.K_KEEP]), [0]

    def cancel():
        n[0] += 1
        return n[0] > 0.7 * calls               # past a checkpoint of the first group, not its end
    with TP.cheap():
        PO.run(prj, WELL, "node", CC)
        nid = WELL_ID(prj)
        refused(lambda: PO.run_part(prj, nid, "sample", 0, 3, CC, cancel=cancel), "Cancelled")
        units = PO._under_checks(prj, nid, "sample", CC, PO._units)
        assert 0 < units.iterations(0)[0] < 125
        job = J.write(prj, "posteriors", [WELL], ["sample"], CC)
        rel = os.path.relpath(units.file(0), prj.folder)
        assert rel in J.read_plan(job["folder"])["given"]
        folder = send(job, there)
        inner = P.open(os.path.join(folder, "project"))
        for k in (0, 1):                        # finished there; the merge never ran
            PO.run_part(inner, nid, "sample", k, 3, CC)
        as_sent, changed = TS.copy_of(prj, "t91g_sent"), TS.copy_of(prj, "t91g_changed")
        got = J.load(as_sent, folder)
        assert (got["parts"], got["kept"]) == (2, []), got
        assert PO.parts(as_sent, nid, "sample", CC)["done"] == 2
        got = J.load(as_sent, folder)
        assert (got["parts"], got["kept"]) == (0, []), "equal files are neither copied nor named"
        # gone on here meanwhile, not finished: kept, and named
        n[0] = int(0.45 * calls)                # 0.25 of the calls more: another checkpoint
        refused(lambda: PO.run_part(changed, nid, "sample", 0, 3, CC, cancel=cancel), "Cancelled")
        mine = R.digest_file(os.path.join(changed.folder, rel))
        assert mine != J.read_plan(folder)["given"][rel]
        got = J.load(changed, folder)
        assert (got["parts"], got["kept"]) == (1, [rel]), got
        assert R.digest_file(os.path.join(changed.folder, rel)) == mine


def test_t91g_load():
    prj, there, job, ref = _sampling("t91g")
    folder = send(job, there)
    inner = P.open(os.path.join(folder, "project"))
    with TP.cheap():                            # the cluster's work, in process
        for s in ("sample", "structure"):
            PO.run(inner, WELL_ID(ref), s, CC, route="hpc")
    good = TS.copy_of(prj, "t91g_good")
    # here meanwhile: the member drawn again with another seed
    PO.run(prj, A1, "draws", {PO.K_SEED: 7})
    newer = R.digest(prj, "posteriors", A1, "draws")
    sent = R.digest(inner, "posteriors", A1, "draws")
    assert sent is not None and newer != sent
    got = J.load(prj, folder)
    assert R.digest(prj, "posteriors", A1, "draws") == newer, "the older one sent along came back"
    assert got["loaded"] == [] and [q["line"] for q in got["refused"]] == \
        ["computed on other windows"] * 2, got
    # without `only`, as before block 91, it is replaced
    every = TS.copy_of(prj, "t91g_all")
    R.load_folder(every, inner.folder)
    assert R.digest(every, "posteriors", A1, "draws") == sent
    got = J.load(good, folder)
    assert {q["step"] for q in got["loaded"]} == {"sample", "structure"} and not got["refused"]
    equal_records(ref, good, WELL_ID(ref), ["sample", "structure"])
    refused(lambda: J.load(good, there), "Load results", "no plan.json in " + there)


# ------------------------------------------------------------------ T91h
def test_t91h_progress():
    d = _tmpdir("t91h")
    os.makedirs(os.path.join(d, "progress"))
    stage = {"kind": "part", "tasks": [[{}]] * 4}
    with open(os.path.join(d, "plan.json"), "w") as fh:
        json.dump({"schema": J.JOB_SCHEMA, "id": "x", "stages": [
            dict(stage, name="sample"), dict(stage, name="later"), dict(stage, name="bad")]}, fh)

    def put(name, k, state, t, record=None, prob=None):
        with open(os.path.join(d, "progress", "%s-%d.json" % (name, k)), "w") as fh:
            json.dump({"schema": ST.TASK_SCHEMA, "stage": name, "task": k, "state": state,
                       "call": 0, "record": record, "problem": prob, "host": "h", "job_id": None,
                       "started_utc": "2026-12-22T00:00:00Z",
                       "updated_utc": "2026-12-22T00:00:%02dZ" % t}, fh)
    put("sample", 0, "done", 1)
    put("sample", 1, "done", 9)
    put("sample", 2, "running", 5, {"done": 5, "total": 10})
    why = {"name": "n", "line": "l", "what": "w"}
    put("bad", 0, "refused", 2, prob=why)
    put("bad", 1, "failed", 3, prob=why)
    put("bad", 2, "running", 4, {"done": 3, "total": None})
    with open(os.path.join(d, "progress", "bad-3.json"), "w") as fh:
        fh.write("{half")
    got = J.progress(d)
    a, b, c = got["stages"]
    assert a == {"name": "sample", "kind": "part", "n_tasks": 4, "not_started": 1, "running": 1,
                 "done": 2, "stopped": 0, "refused": 0, "failed": 0, "fraction": 0.625,
                 "problems": [], "updated_utc": "2026-12-22T00:00:05Z"}, a
    assert (b["not_started"], b["fraction"], b["updated_utc"]) == (4, None, None)
    assert (c["refused"], c["failed"], c["not_started"], c["fraction"]) == (1, 1, 1, 0.0)
    assert c["problems"] == [dict(why, task=0), dict(why, task=1)]
    assert (got["id"], got["updated_utc"]) == ("x", "2026-12-22T00:00:09Z")
    out, _err = TS.steps("status", "--job", d)
    assert "62 %" in out and "bad 1: n: l: w" in out, out


# ------------------------------------------------------------------ T91i
def test_t91i_cluster():
    prj = P.create(_tmpdir("t91i"), "prj")
    assert J.read_cluster(prj) is None
    good = cluster_of("/c", ["b"], sbix_dir=None)
    path = J.save_cluster(prj, good)
    assert J.read_cluster(prj) == good
    with open(path, "rb") as fh:
        was = fh.read()

    def bad(line, change):
        c = copy.deepcopy(good)
        change(c)
        exc = refused(lambda: J.save_cluster(prj, c), "The cluster", line)
        with open(path, "rb") as fh:
            assert fh.read() == was
        return exc

    def put(*keys):
        def change(c):
            for k in keys[:-2]:
                c = c[k]
            c[keys[-2]] = keys[-1]
        return change
    for p in ("/a b", "/a,b"):
        bad("%s: a path with a comma or a blank cannot be passed to the job" % p,
            put("sbi_dir", p))
    bad("/x y: a path with a comma or a blank cannot be passed to the job", put("sbix_dir", "/x y"))
    for keys, line in (
            (("sbi_dir", "rel"), "sbi_dir: not an absolute path"),
            (("sbi_dir", None), "sbi_dir: not an absolute path"),
            (("sbi_dir", "/a$(x)"), None), (("sbi_dir", "/a\"b"), None),
            (("sbi_dir", "/\u00e9"), None),
            (("schema", "x"), "schema: 'x' is not sbitool_cluster/1"),
            (("name", " "), "name: empty"),
            (("env", "a;b"), None), (("queue", None), None), (("roadmap_stage", "a b"), None),
            (("max_running", 0), "max_running: not a whole number of at least 1"),
            (("max_running", True), None),
            (("paths", "model", "m"), "paths.model: not an absolute path"),
            (("paths", "recordings", {"b": "~/x"}), "paths.recordings.b: not an absolute path"),
            (("resources", "run", "mem", "32"), "resources.run.mem: not a size such as 32gb"),
            (("resources", "run", "walltime", "1:00"), "resources.run.walltime: not hh:mm:ss"),
            (("resources", "part", "rounds", 0),
             "resources.part.rounds: not a whole number of at least 1"),
            (("extra", 1), "extra: unknown key")):
        bad(line, put(*keys))
    exc = bad("resources.merge: missing", lambda c: c["resources"].pop("merge"))
    assert exc.key == "resources.merge"
    exc = bad(None, lambda c: c.update(env="", queue=""))
    assert len(exc.problems) == 2
    with open(path, "w") as fh:
        fh.write("{")
    refused(lambda: J.read_cluster(prj), "The cluster", "cluster.json: not a readable JSON file")
    got = J.cluster_from_pipeline(LINDDUP)
    with open(LINDDUP) as fh:
        paths = json.load(fh)["paths"]
    assert got == {"env": "sbi_env", "queue": "intel", "sbi_dir": paths["sbi_dir"],
                   "sbix_dir": paths["sbix_dir"]}, got
    refused(lambda: J.cluster_from_pipeline("/no/such.json"), "The cluster")


# ------------------------------------------------------------------ the stage `check`
def test_t91j_check():
    prj, there, job, _ref = _sampling("t91j")
    folder = send(job, there)

    def check(code, env=None, where=folder, form=("check",)):
        out, err = TS.steps(*form, "--job", where, code=code,
                            env=env or TS.environment(cheap=2, SBIX_DIR=os.environ["SBIX_CLONE"]))
        assert "Traceback" not in err, err
        return out if code == 0 else [x for x in err.splitlines()
                                      if x.startswith("STEPS REFUSE: ")]
    out = check(0)
    assert re.fullmatch(r"STEPS CHECK OK: 1 source\(s\), model [0-9a-f]{12}", TS.last(out)), out
    for more in (("nope", 0), ("sample", 3), ("sample", -1)):
        _out, err = TS.steps("task", "--job", folder, "--stage", more[0], "--task", more[1], code=2)
        assert err.startswith("steps: ") and "stage" in err, err
    # a package that is not there: named, by the task's file too
    for name, friendly in (("safetensors", "safetensors"), ("yaml", "PyYAML"), ("numpy", "numpy")):
        d = _tmpdir("t91j_mod")
        with open(os.path.join(d, name + ".py"), "w") as fh:
            fh.write("raise ModuleNotFoundError(\"No module named '%s'\", name='%s')\n"
                     % (name, name))
        env = TS.environment(PYTHONPATH=d, SBIX_DIR=os.environ["SBIX_CLONE"],
                             CONDA_DEFAULT_ENV="sbi_env")
        lines = check(3, env, form=("task", "--stage", "check", "--task", "0"))
        want = "STEPS REFUSE: A package is missing: %s: No module named '%s': " % (friendly, name)
        assert any(x.startswith(want) and "sbi_env" in x for x in lines), lines
        with open(os.path.join(folder, "progress", "check-0.json")) as fh:
            s = json.load(fh)
        assert s["state"] == "refused" and s["problem"]["name"] == "A package is missing", s
    env = {k: v for k, v in TS.environment(cheap=2).items() if not k.startswith("SBIX_")}
    lines = check(3, env)
    assert len(lines) == 1 and lines[0].startswith("STEPS REFUSE: A checkout is missing: "), lines

    # what differs there, every problem at once
    def other(tag, change):
        d = shutil.copytree(folder, os.path.join(_tmpdir(tag), "job"))
        change(d)
        return check(3, where=d)
    rec = "results/posteriors/b/A1/draws.npz"

    def damage(d):
        with open(os.path.join(d, "project", rec), "ab") as fh:
            fh.write(b"x")
        with open(os.path.join(there, "model.sbibundle"), "ab") as fh:
            fh.write(b"\0")
    keep = os.path.join(there, "keep")
    shutil.copy2(os.path.join(there, "model.sbibundle"), keep)
    lines = other("t91j_a", damage)
    assert any("another file than where the job was written" in x for x in lines), lines
    assert any(x.startswith("STEPS REFUSE: The job's files: %s: missing, or not as it was sent"
                            % rec) for x in lines), lines
    shutil.copy2(keep, os.path.join(there, "model.sbibundle"))
    check(0)
    # a job that reads its recording: another content, then none; an engine's refusal
    J.save_cluster(prj, cluster_of(there, ["b"]))
    read = send(J.write(prj, "posteriors", [A1], ["windows"]), there)
    check(0, where=read)
    T = PO.read(prj, A1, "windows")["summary"]["T_rec"]
    span = send(J.write(prj, "posteriors", [A1], ["windows"],
                        {PO.K_START: 1.0, PO.K_END: 2.0}), there)
    assert T > 2.0
    check(0, where=span)                        # seen by the step only: the page's own refusal
    whiten = {PO.K_WHITEN: True}
    with TP.cheap():
        PO.run(prj, WELL, "node", dict(CC, **whiten))
        short = J.write(prj, "posteriors", [WELL], ["node"], dict(CC, **whiten))
    lines = check(3, where=send(short, there))
    assert lines and all(x.startswith("STEPS REFUSE: Invalid setting: ") for x in lines), lines
    a1 = os.path.join(there, "data", "A1")
    f = sorted(os.listdir(a1))[0]
    with open(os.path.join(a1, f), "ab") as fh:
        fh.write(b"\0" * 8)
    lines = check(3, where=read)
    assert lines[0].startswith("STEPS REFUSE: The recordings: b/A1: another content than"), lines
    shutil.rmtree(a1)
    lines = check(3, where=read)
    assert lines[0].startswith("STEPS REFUSE: The recordings: b/A1: not in "), lines


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith(("test_t91", "test_te8"))]

if __name__ == "__main__":
    sys.exit(TS.run_checks(CHECKS, TS.cleanup))
