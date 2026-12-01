"""Spec tests for block 56 (sbitool.runner_local), written from SPEC block 56
before the module was read. The runner is driven through the four commands
it installs (on PATH, as the sequencer finds them), and every qstat record
is read by the pipeline's own pbs.parse_qstat (hpc/pipeline/pbs.py).

Run: python3 -m pytest -q tests/spec/test_spec_block56_runner.py
"""

import os
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "hpc", "pipeline"))

from sbitool import runner_local as RL  # noqa: E402
import pbs  # noqa: E402  (the pipeline's scheduler adapter)


@pytest.fixture()
def env(tmp_path):
    bin_ = tmp_path / "bin"
    RL.install(str(bin_))
    e = dict(os.environ)
    e.update(RL.environment(str(bin_), str(tmp_path / "spool"), cores=2))
    e["WORK"] = str(tmp_path)
    return e


def sh(cmd, env, cwd):
    return subprocess.run(["bash", "-c", cmd], env=env, cwd=str(cwd), capture_output=True,
                          text=True, timeout=120)


def wait_finished(job, env, cwd, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = sh("qstat -x -f %s" % job, env, cwd)
        st = pbs.parse_qstat(job, r.stdout)
        if st.state == "F":
            return st
        time.sleep(0.2)
    raise AssertionError("job %s did not finish" % job)


def script(path, body):
    path.write_text("#!/bin/bash\n" + body + "\n")
    return str(path)


def test_install_and_environment(tmp_path):
    files = RL.install(str(tmp_path / "b"))
    assert sorted(os.path.basename(f) for f in files) == ["qdel", "qselect", "qstat", "qsub"]
    for f in files:
        assert os.access(f, os.X_OK) and b"\r" not in open(f, "rb").read()
    e = RL.environment(str(tmp_path / "b"), str(tmp_path / "s"), cores=3)
    assert e["PATH"].split(os.pathsep)[0] == str(tmp_path / "b")
    assert e["SBITOOL_LOCAL_SPOOL"] == str(tmp_path / "s") and e["SBITOOL_LOCAL_CORES"] == "3"


def test_cap_and_order(env, tmp_path):
    s = script(tmp_path / "j.sh", 'echo "start $(date +%s.%N)" > $WORK/$NAME.t; sleep 1.5; '
                                  'echo "end $(date +%s.%N)" >> $WORK/$NAME.t')
    ids = []
    for k in range(3):
        r = sh("qsub -N j%d -l select=1:ncpus=1 -v NAME=j%d %s" % (k, k, s), env, tmp_path)
        assert r.returncode == 0, r.stderr
        ids.append(r.stdout.strip())
        assert ids[-1].endswith(".local")
    for j in ids:
        assert wait_finished(j, env, tmp_path).exit_status == 0
    iv = []
    for k in range(3):
        lines = (tmp_path / ("j%d.t" % k)).read_text().split()
        iv.append((float(lines[1]), float(lines[3])))
    # never more than two at once; the third starts after one of the first two ended
    assert iv[2][0] >= min(iv[0][1], iv[1][1]) - 0.05
    assert iv[0][0] <= iv[2][0] and iv[1][0] <= iv[2][0]


def test_big_job_runs_alone(env, tmp_path):
    s = script(tmp_path / "b.sh", 'echo "$(date +%s.%N)" > $WORK/$NAME.s; sleep 1; '
                                  'echo "$(date +%s.%N)" > $WORK/$NAME.e')
    a = sh("qsub -N a -l select=1:ncpus=1 -v NAME=a %s" % s, env, tmp_path).stdout.strip()
    b = sh("qsub -N b -l select=1:ncpus=4 -v NAME=b %s" % s, env, tmp_path).stdout.strip()
    for j in (a, b):
        wait_finished(j, env, tmp_path)
    a_end = float((tmp_path / "a.e").read_text())
    b_start = float((tmp_path / "b.s").read_text())
    assert b_start >= a_end - 0.05


def test_dependencies(env, tmp_path):
    bad = script(tmp_path / "bad.sh", "exit 3")
    good = script(tmp_path / "good.sh", "exit 0")
    dep = script(tmp_path / "dep.sh", "echo ran > $WORK/$NAME.ran")
    jb = sh("qsub -N bad %s" % bad, env, tmp_path).stdout.strip()
    jg = sh("qsub -N good %s" % good, env, tmp_path).stdout.strip()
    d1 = sh("qsub -N d1 -v NAME=d1 -W depend=afterok:%s %s" % (jb, dep), env, tmp_path).stdout.strip()
    d2 = sh("qsub -N d2 -v NAME=d2 -W depend=afterok:%s %s" % (jg, dep), env, tmp_path).stdout.strip()
    d3 = sh("qsub -N d3 -v NAME=d3 -W depend=afterany:%s:%s %s" % (jb, jg, dep), env,
            tmp_path).stdout.strip()
    assert wait_finished(jb, env, tmp_path).exit_status == 3
    s1 = wait_finished(d1, env, tmp_path)
    assert s1.exit_status == -1 and not (tmp_path / "d1.ran").exists()
    assert wait_finished(d2, env, tmp_path).exit_status == 0 and (tmp_path / "d2.ran").exists()
    assert wait_finished(d3, env, tmp_path).exit_status == 0 and (tmp_path / "d3.ran").exists()


def test_array_and_variables(env, tmp_path):
    s = script(tmp_path / "a.sh", 'echo "$PBS_ARRAY_INDEX $PBS_JOBID $FOO $NCPUS"')
    j = sh("qsub -N arr -J 0-3 -l select=1:ncpus=1 -v FOO=bar -o %s/out.^array_index^ %s"
           % (tmp_path, s), env, tmp_path).stdout.strip()
    assert j.endswith("[].local")
    st = wait_finished(j, env, tmp_path)
    assert "array_state_count" in st.raw
    for i in range(4):
        words = (tmp_path / ("out.%d" % i)).read_text().split()
        assert words[0] == str(i) and words[2] == "bar" and words[3] == "1"
        assert words[1].startswith(j.split("[")[0] + "[%d]" % i)


def test_walltime_hold_delete_qselect_unknown(env, tmp_path):
    s = script(tmp_path / "long.sh", "sleep 30")
    j = sh("qsub -N lw -l walltime=00:00:01 %s" % s, env, tmp_path).stdout.strip()
    assert wait_finished(j, env, tmp_path, timeout=30).exit_status == 271
    h = sh("qsub -N held -h %s" % s, env, tmp_path).stdout.strip()
    st = pbs.parse_qstat(h, sh("qstat -x -f %s" % h, env, tmp_path).stdout)
    assert st.state == "H"
    assert h in sh("qselect -N held", env, tmp_path).stdout
    assert sh("qdel %s" % h, env, tmp_path).returncode == 0
    st = wait_finished(h, env, tmp_path)
    assert st.exit_status is None
    r = sh("qstat -x -f 999999.local", env, tmp_path)
    assert r.returncode == 153 and "Unknown Job Id" in (r.stdout + r.stderr)
    r = sh("qsub -m abe %s" % s, env, tmp_path)
    assert r.returncode == 2 and "-m" in (r.stdout + r.stderr)
    r = sh("qstat -u $(whoami)", env, tmp_path)
    assert r.returncode == 0


def test_pbs_directives_and_precedence(env, tmp_path):
    s = tmp_path / "d.sh"
    s.write_text("#!/bin/bash\n#PBS -N fromscript\n#PBS -l select=1:ncpus=1\n"
                 "#PBS -l walltime=00:00:01\n\necho x\nsleep 5\n")
    j = sh("qsub -l walltime=00:00:30 %s" % s, env, tmp_path).stdout.strip()
    st = wait_finished(j, env, tmp_path, timeout=40)
    assert st.exit_status == 0                     # the command line's walltime wins
    assert "fromscript" in sh("qstat -x -f %s" % j, env, tmp_path).stdout
    s2 = tmp_path / "d2.sh"
    s2.write_text("#!/bin/bash\n#PBS -m abe\necho x\n")
    assert sh("qsub %s" % s2, env, tmp_path).returncode == 2
