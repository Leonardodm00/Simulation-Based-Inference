"""Spec tests for blocks 55 (`sbitool run`) and 57 (`sbitool smoke`),
written from their SPEC entries before the modules were read. Block 55 is
driven with a stub entry point (the module's one private hook, `_ENTRY`)
and the smoke stage stubbed; block 57 on a folder of tiny fake suites.

Run: python3 -m pytest -q tests/spec/test_spec_block55_57_run_smoke.py
"""

import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from sbitool import run as RUN  # noqa: E402
from sbitool import smoke as SM  # noqa: E402

STUB = r"""#!/bin/bash
mode=""
for a in "$@"; do case "$a" in --dry-run|--status|--foreground) mode="$a";; esac; done
echo "ARGS $*"
echo "PATH0 ${PATH%%:*}"
echo "SPOOL ${SBITOOL_LOCAL_SPOOL:-} CORES ${SBITOOL_LOCAL_CORES:-}"
case "$mode" in
  --dry-run) [ -n "${DRY_REFUSE:-}" ] && echo "2026-12-01 10:00:00 REFUSE: no bank"; exit 0;;
  --status)
     n=$(cat "$STATE" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$STATE"
     if [ -n "${NEVER_END:-}" ] || [ $n -lt 3 ]; then echo "stage x: running"; else
     echo "chain: ended on purpose at 2026-12-01T10:00:00Z by 7.pbs: done (exit 0) (D-111)"; fi; exit 0;;
  --foreground) echo "PIPELINE DONE: every stage done or skipped"; exit 0;;
  *) [ -n "${NO_SUBMIT:-}" ] || echo "SUBMITTED the sequencer: job 42.pbs"; exit 0;;
esac
"""


@pytest.fixture()
def stub(tmp_path, monkeypatch):
    p = tmp_path / "run_pipeline.sh"
    p.write_text(STUB)
    monkeypatch.setattr(RUN, "_ENTRY", str(p))
    cfg = tmp_path / "p.json"
    cfg.write_text("{}")
    monkeypatch.setenv("STATE", str(tmp_path / "state"))
    monkeypatch.setattr(RUN._smoke, "run", lambda **k: [{"name": "s", "result": "PASS"}])
    return str(cfg), tmp_path


def _stages(rep):
    return [(s["name"], s["result"]) for s in rep["stages"]]


def test_three_stages_and_report(stub):
    cfg, d = stub
    rep = RUN.run(cfg, str(d / "o"), log=lambda *a: None)
    assert RUN.stages() == ("smoke", "dry", "chain")
    assert _stages(rep) == [("smoke", "PASS"), ("dry", "PASS"), ("chain", "PASS")]
    assert rep["result"] == "PASS"
    on_disk = json.load(open(str(d / "o" / "report.json")))
    assert on_disk["result"] == "PASS" and set(on_disk) == {"config", "started_utc", "local",
                                                            "stages", "result"}
    assert os.path.isfile(str(d / "o" / "2_dry.log")) and os.path.isfile(str(d / "o" / "3_chain.log"))
    assert "42.pbs" in rep["stages"][2]["detail"]


def test_failures_stop_the_next(stub, monkeypatch):
    cfg, d = stub
    monkeypatch.setattr(RUN._smoke, "run", lambda **k: [{"name": "s", "result": "FAIL"}])
    rep = RUN.run(cfg, str(d / "a"), log=lambda *a: None)
    assert _stages(rep) == [("smoke", "FAIL"), ("dry", "NOT RUN"), ("chain", "NOT RUN")]
    assert rep["result"] == "FAIL"
    monkeypatch.setattr(RUN._smoke, "run", lambda **k: [])
    monkeypatch.setenv("DRY_REFUSE", "1")
    rep = RUN.run(cfg, str(d / "b"), log=lambda *a: None)
    assert _stages(rep)[1:] == [("dry", "FAIL"), ("chain", "NOT RUN")]
    monkeypatch.delenv("DRY_REFUSE")
    monkeypatch.setenv("NO_SUBMIT", "1")
    rep = RUN.run(cfg, str(d / "c"), log=lambda *a: None)
    assert _stages(rep)[2] == ("chain", "FAIL")


def test_until_skip_passthrough(stub):
    cfg, d = stub
    rep = RUN.run(cfg, str(d / "u"), until="dry", skip=("smoke",), passthrough=["--retry", "x"],
                  log=lambda *a: None)
    assert _stages(rep) == [("smoke", "SKIPPED"), ("dry", "PASS"), ("chain", "NOT RUN")]
    assert rep["result"] == "PASS"
    assert "--retry x" in open(str(d / "u" / "2_dry.log")).read()


def test_follow_and_timeout(stub, monkeypatch):
    cfg, d = stub
    rep = RUN.run(cfg, str(d / "f"), skip=("smoke",), follow=True, poll_s=0.01,
                  log=lambda *a: None)
    assert _stages(rep)[2] == ("chain", "PASS")
    monkeypatch.setenv("NEVER_END", "1")
    rep = RUN.run(cfg, str(d / "g"), skip=("smoke",), follow=True, poll_s=0.05, timeout_s=0.3,
                  log=lambda *a: None)
    assert _stages(rep)[2] == ("chain", "FAIL")


def test_local_environment_and_foreground(stub):
    cfg, d = stub
    rep = RUN.run(cfg, str(d / "l"), local=True, cores=3, skip=("smoke",), follow=True,
                  timeout_s=30, log=lambda *a: None)
    log = open(str(d / "l" / "2_dry.log")).read()
    spool = str(d / "l" / "local_scheduler")
    assert "PATH0 %s" % os.path.join(spool, "bin") in log
    assert "SPOOL %s CORES 3" % spool in log
    assert _stages(rep)[2] == ("chain", "PASS")
    assert os.path.isfile(str(d / "l" / "sequencer.pid"))
    assert "--foreground" in open(str(d / "l" / "3_chain.log")).read()


def test_refuse_line_rule():
    assert RUN.refuse_lines("2026-12-01 10:00:00 REFUSE: x\nREFUSE: y\nnot REFUSE\n") == \
        ["2026-12-01 10:00:00 REFUSE: x", "REFUSE: y"]


def test_main_exit_codes(stub, tmp_path):
    cfg, d = stub
    assert RUN.main([str(tmp_path / "missing.json")]) == 3
    assert RUN.main([cfg, "--until", "nope"]) == 2
    assert RUN.main([cfg, "--out", str(d / "m"), "--skip", "smoke", "--until", "dry"]) == 0


# ------------------------------------------------------------------ block 57

FAKE = {
    "test_smoke_tool_ok.py": "print('| a | PASS | 0.1 |')\nprint('| b | PASS | 0.2 |')\n",
    "test_smoke_tool_bad.py": "print('| a | PASS | 0.1 |')\nprint('| b | FAIL | 0.2 |')\nraise SystemExit(1)\n",
    "test_smoke_tool_slow.py": "import time\ntime.sleep(5)\n",
    # the package suites' format: the table, then a section per message, then the count
    "test_smoke_tool_skip.py": ("print('| c | SKIP | 0.0 |')\nprint('| d | PASS | 0.1 |')\n"
                                "print()\nprint('== c: SKIP')\nprint('no extractor here')\n"
                                "print()\nprint('1 of 2 checks pass in 0 s')\n"),
    "test_smoke_tool_smoke.py": "raise SystemExit(9)\n",
}


@pytest.fixture()
def fake_repo(tmp_path):
    t = tmp_path / "sbitool" / "tests"
    t.mkdir(parents=True)
    for n, body in FAKE.items():
        (t / n).write_text(body)
    return str(tmp_path)


def test_smoke_suites_and_results(fake_repo):
    s = SM.suites(root=fake_repo)
    names = [x["name"] for x in s]
    assert names == sorted(names) and "test_smoke_tool_smoke" not in names and len(names) == 4
    by = {x["name"]: x for x in s}
    r = SM.run_suite(by["test_smoke_tool_ok"])
    assert (r["result"], r["passed"], r["total"], r["skipped"]) == ("PASS", 2, 2, [])
    r = SM.run_suite(by["test_smoke_tool_bad"])
    assert (r["result"], r["passed"], r["total"]) == ("FAIL", 1, 2) and r["tail"]
    r = SM.run_suite(by["test_smoke_tool_slow"], timeout_s=1.0)
    assert r["result"] == "TIMEOUT" and r["passed"] is None
    r = SM.run_suite(by["test_smoke_tool_skip"])
    assert r["result"] == "PASS" and r["skipped"] == [("c", "no extractor here")]


def test_smoke_main_on_this_repo():
    listed = [x["name"] for x in SM.suites()]
    on_disk = sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "sbitool", "tests"))
                     if f.startswith("test_smoke_tool_") and f.endswith(".py")
                     and f != "test_smoke_tool_smoke.py")
    assert listed == on_disk
    assert SM.main(["--list"]) == 0
    assert SM.main(["no_such_suite"]) == 3
    assert SM.main(["--timeout", "-1"]) == 2
