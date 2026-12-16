#!/usr/bin/env python3
"""Smoke test of tools/post_fit_chain.py (specs/POST_FIT_CHAIN.md).

Run:  python3 hpc/pipeline/tests/test_smoke_post_fit_chain.py
Every check builds a throwaway world (project, evaluation and first-look
configurations, two bank folders); the launchers are injected, the clock is
fake. Pure ASCII.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "tools", "post_fit_chain.py")
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import post_fit_chain as P  # noqa: E402


def world(conv_sim="per_electrode_normalised", conv_real="per_electrode_normalised", sim_shard=True):
    root = tempfile.mkdtemp(prefix="pfc_")
    j = lambda *a: os.path.join(root, *a)
    for d in ("banks/dsx_sim", "banks/dsx_real", "wt/N/real", "runs", "work", "sbi"):
        os.makedirs(j(d))
    def bank(d, conv):
        open(j(d, "shard_0000.npz"), "w").close()
        json.dump({"scale_convention": conv}, open(j(d, "shard_0000.json"), "w"))
    if sim_shard:
        bank("banks/dsx_sim", conv_sim)
    bank("wt/N/real", conv_real)
    cfg = {"dataset": "dsx", "envs": {"train": "envT", "extract": "envX"},
           "paths": {"banks_root": j("banks"), "runs_root": j("runs"), "work_root": j("work"),
                     "sbi_dir": j("sbi")},
           "searches": [{"name": "A1"}]}
    json.dump(cfg, open(j("p.json"), "w"))
    json.dump({"out_root": j("runs", "evaluation_rec")}, open(j("e.json"), "w"))
    json.dump({"out_root": j("runs", "first_look")}, open(j("l.json"), "w"))
    return root, j


def args_for(j, real=True, extra=()):
    a = ["--config", j("p.json"), "--eval-config", j("e.json"), "--look-config", j("l.json"),
         "--control-cls", "0", "--poll-s", "1", "--max-wait-h", "0.01"]
    if real:
        a += ["--real-bank", j("wt", "N", "real")]
    return a + list(extra)


def parse(argv):
    import argparse
    ap = argparse.ArgumentParser()
    for f in ("--config", "--eval-config", "--look-config", "--real-bank", "--view-root", "--queue"):
        ap.add_argument(f)
    ap.add_argument("--control-cls", type=int)
    ap.add_argument("--after", action="append")
    ap.add_argument("--poll-s", type=float, default=120.0)
    ap.add_argument("--max-wait-h", type=float, default=240.0)
    ap.add_argument("--dry-run", action="store_true")
    return ap.parse_args(argv)


class Clock(object):
    def __init__(self):
        self.t = 1000.0
        self.hooks = []
    def now(self):
        return self.t
    def sleep(self, s):
        self.t += s
        for h in list(self.hooks):
            h(self)


def t1_plan_and_view():
    root, j = world()
    try:
        plan, cfg = P.make_plan(parse(args_for(j)))
        assert plan["after"] == [j("runs", "A1", "dsx_best", "BEST_FIT_COMPLETE.json")], plan["after"]
        assert plan["report"] == j("runs", "evaluation_rec", "REC_REPORT_COMPLETE.json")
        assert plan["view_config"] == j("runs", "post_fit_chain", "configs", "p.json")
        notes = P.check_plan(plan)
        assert any("both banks" in n for n in notes), notes
        before = sorted(os.listdir(j("runs")))
        lines = []
        assert P.cmd_plan(plan, lines.append) == 0
        assert sorted(os.listdir(j("runs"))) == before, "plan wrote something"
        P.write_view(plan, cfg)
        P.write_view(plan, cfg)                                   # idempotent
        vc = json.load(open(plan["view_config"]))
        assert vc["paths"]["banks_root"] == j("runs", "post_fit_chain", "banks")
        assert vc["paths"]["runs_root"] == j("runs") and vc["dataset"] == "dsx"
        assert os.path.realpath(j("runs", "post_fit_chain", "banks", "dsx_real")) == os.path.realpath(j("wt", "N", "real"))
        assert os.path.realpath(j("runs", "post_fit_chain", "banks", "dsx_sim")) == os.path.realpath(j("banks", "dsx_sim"))
        assert json.load(open(j("p.json")))["paths"]["banks_root"] == j("banks"), "project config changed"
        # no --real-bank: no view, the project configuration itself
        plan2, _c = P.make_plan(parse(args_for(j, real=False)))
        assert plan2["view_config"] == j("p.json") and plan2["links"] == []
        return "paths from the configurations; plan writes nothing; view = config copy + 2 links, idempotent"
    finally:
        shutil.rmtree(root)


def t2_refusals():
    root, j = world(conv_sim="per_electrode_mean")
    try:
        plan, _c = P.make_plan(parse(args_for(j)))
        try:
            P.check_plan(plan); raise AssertionError("conventions accepted")
        except P.Refuse as e:
            assert "scale_convention differs" in str(e)
        os.makedirs(j("empty"))
        a = args_for(j, real=False) + ["--real-bank", j("empty")]
        try:
            P.make_plan(parse(a)); raise AssertionError("empty bank accepted")
        except P.Refuse as e:
            assert "no shard" in str(e)
        # a link pointing elsewhere
        root2, j2 = world()
        try:
            plan2, cfg2 = P.make_plan(parse(args_for(j2)))
            os.makedirs(j2("runs", "post_fit_chain", "banks"))
            os.symlink(j2("work"), j2("runs", "post_fit_chain", "banks", "dsx_real"))
            try:
                P.check_plan(plan2); raise AssertionError("wrong link accepted")
            except P.Refuse as e:
                assert "is a link to" in str(e)
        finally:
            shutil.rmtree(root2)
        # the command line: exit 3 and REFUSE
        r = subprocess.run([sys.executable, TOOL] + a + ["plan"], stdout=subprocess.PIPE,
                           universal_newlines=True)
        assert r.returncode == 3 and r.stdout.startswith("REFUSE:"), (r.returncode, r.stdout)
        # the simulated bank not built yet: a note, not a refusal
        root3, j3 = world(sim_shard=False)
        try:
            plan3, _c = P.make_plan(parse(args_for(j3)))
            assert any("no shard yet" in n for n in P.check_plan(plan3))
        finally:
            shutil.rmtree(root3)
        return "different scale conventions, an empty --real-bank, a foreign link refused; exit 3"
    finally:
        shutil.rmtree(root)


def t3_run_order():
    root, j = world()
    try:
        plan, cfg = P.make_plan(parse(args_for(j, extra=["--max-wait-h", "10"])))
        ck = Clock(); calls = []; lines = []
        best = plan["after"][0]
        def hook(c):
            if c.t >= 1005 and not os.path.isfile(best):          # the best fit appears at t = 1005
                os.makedirs(os.path.dirname(best), exist_ok=True); open(best, "w").close()
        ck.hooks.append(hook)
        def call(cmd, env):
            assert "PIPELINE_SKIP_CONDA" not in env
            calls.append((ck.t, cmd))
            if cmd[1].endswith("ev_rec_submit.py"):
                assert os.path.isfile(best), "evaluation launched before the best fit"
                assert cmd[cmd.index("--config") + 1] == plan["view_config"]
                def rep(c, t0=ck.t):
                    if c.t >= t0 + 3 and not os.path.isfile(plan["report"]):
                        os.makedirs(plan["eval_out"], exist_ok=True); open(plan["report"], "w").close()
                ck.hooks.append(rep)
            else:
                assert os.path.isfile(plan["report"]), "first look launched before the report"
                assert cmd[-2:] == ["--control-cls", "0"], cmd
            return 0, "ok"
        code = P.run_chain(plan, cfg, lines.append, call, ck.sleep, ck.now)
        assert code == 0 and len(calls) == 2, (code, calls, lines)
        assert calls[0][1][1].endswith("ev_rec_submit.py") and calls[1][1][1].endswith("submit_look.py")
        assert calls[0][0] >= 1005 and calls[1][0] >= calls[0][0] + 3
        st = json.load(open(j("runs", "post_fit_chain", "chain_state.json")))
        assert st["step"].startswith("DONE") and [x["what"] for x in st["launched"]] == ["evaluation", "first look"]
        # run again: the evaluation is complete, only the first look is launched
        calls[:] = []
        assert P.run_chain(plan, cfg, lines.append, call, ck.sleep, ck.now) == 0
        assert len(calls) == 1 and calls[0][1][1].endswith("submit_look.py")
        return "evaluation only after the best fit, first look only after the report; a rerun skips the finished evaluation"
    finally:
        shutil.rmtree(root)


def t4_failures_and_stop():
    # a launcher that refuses
    root, j = world()
    try:
        plan, cfg = P.make_plan(parse(args_for(j, extra=["--max-wait-h", "10"])))
        os.makedirs(os.path.dirname(plan["after"][0])); open(plan["after"][0], "w").close()
        ck = Clock(); lines = []
        assert P.run_chain(plan, cfg, lines.append, lambda c, e: (3, "REFUSE: x"), ck.sleep, ck.now) == P.EXIT_FAILED
        assert any("launcher refused" in ln for ln in lines)
        # an evaluation job that fails: a fresh log ending EVAL JOB EXIT: 1
        ck = Clock(); lines = []; n = [0]
        def call(cmd, env):
            n[0] += 1
            d = os.path.join(plan["eval_out"], "jobs", "logs"); os.makedirs(d, exist_ok=True)
            p = os.path.join(d, "sample.log"); open(p, "w").write("Traceback\nEVAL JOB EXIT: 1\n")
            os.utime(p, (ck.t + 1, ck.t + 1))
            return 0, "submitted"
        code = P.run_chain(plan, cfg, lines.append, call, ck.sleep, ck.now)
        assert code == P.EXIT_FAILED and n[0] == 1, (code, n, lines)
        assert any("(failed) while waiting for the evaluation" in ln for ln in lines), lines
        # an OLD failed log does not stop a later run
        os.utime(os.path.join(plan["eval_out"], "jobs", "logs", "sample.log"), (10, 10))
        assert P.failed_logs(os.path.join(plan["eval_out"], "jobs", "logs"), 1000.0) == []
    finally:
        shutil.rmtree(root)
    # timeout and STOP while waiting for the best fit
    root, j = world()
    try:
        plan, cfg = P.make_plan(parse(args_for(j)))               # max wait 0.01 h = 36 s
        ck = Clock(); lines = []
        assert P.run_chain(plan, cfg, lines.append, None, ck.sleep, ck.now) == P.EXIT_FAILED
        assert any("(timeout)" in ln for ln in lines) and 1018 < ck.t < 1036   # half of 36 s: the margin's floor
        ck = Clock(); lines = []
        ck.hooks.append(lambda c: open(os.path.join(plan["view_root"], "STOP"), "w").close())
        assert P.run_chain(plan, cfg, lines.append, None, ck.sleep, ck.now) == 0
        assert any("(stop)" in ln for ln in lines)
        return "a refusing launcher, a failed evaluation job, the timeout: exit 5; STOP: exit 0; an old failed log ignored"
    finally:
        shutil.rmtree(root)


def t5_submit_dry_run_and_argv():
    root, j = world()
    try:
        a = args_for(j)
        r = subprocess.run([sys.executable, TOOL] + a + ["--dry-run", "submit"], stdout=subprocess.PIPE,
                           universal_newlines=True)
        assert r.returncode == 0 and "CHAIN DRY RUN: 1 job would be submitted; nothing written" in r.stdout, r.stdout
        assert not os.path.exists(j("runs", "post_fit_chain")), "the dry run wrote the view"
        q = [ln for ln in r.stdout.splitlines() if ln.strip().startswith("qsub")][0]
        assert "walltime=1:00:00" in q, q                         # --max-wait-h 0.01 -> the 1 h floor
        for need in ("-N pfc_dsx", "ncpus=1", "ENV_NAME=envT", "SKIP_CONDA=0", "eval_run.pbs", "WORKDIR=" + j("sbi")):
            assert need in q, (need, q)
        plan, _c = P.make_plan(parse(a))
        av = P.chain_argv(plan, parse(a))
        assert av[0] == "python", "the job must use the activated environment's interpreter: %r" % av[0]
        assert av[-1] == "run" and "--real-bank" in av and av[av.index("--real-bank") + 1] == j("wt", "N", "real")
        # the argv reproduces the plan
        plan_b, _c = P.make_plan(parse(av[2:-1]))
        assert plan_b == plan
        # status before anything ran
        r = subprocess.run([sys.executable, TOOL] + a + ["status"], stdout=subprocess.PIPE, universal_newlines=True)
        assert r.returncode == 0 and "not started" in r.stdout
        # stop writes the STOP file
        r = subprocess.run([sys.executable, TOOL] + a + ["stop"], stdout=subprocess.PIPE, universal_newlines=True)
        assert r.returncode == 0 and os.path.isfile(j("runs", "post_fit_chain", "STOP"))
        d = open(TOOL, "rb").read()
        assert not any(b > 127 for b in d) and b"\r" not in d
        return "dry run writes nothing; the qsub line and the job's argv reproduce the plan; status, stop; ASCII, LF"
    finally:
        shutil.rmtree(root)


CHECKS = [("T1", t1_plan_and_view), ("T2", t2_refusals), ("T3", t3_run_order),
          ("T4", t4_failures_and_stop), ("T5", t5_submit_dry_run_and_argv)]

if __name__ == "__main__":
    bad = 0
    for name, fn in CHECKS:
        try:
            print("PASS %s: %s" % (name, fn()))
        except Exception as exc:                                   # noqa: BLE001
            bad += 1
            import traceback
            traceback.print_exc()
            print("FAIL %s: %s" % (name, exc))
    print("%d of %d passed" % (len(CHECKS) - bad, len(CHECKS)))
    sys.exit(1 if bad else 0)
