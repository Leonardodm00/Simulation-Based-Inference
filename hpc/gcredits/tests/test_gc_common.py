"""Checks of gc_common.py (the kit's plumbing; specs/GCREDITS_TIMINGS.md sec. 2).

    python3 hpc/gcredits/tests/test_gc_common.py      # prints PASS/FAIL per check; exit 1 on a failure

Pure ASCII, LF only.
"""

import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import gc_common as GC  # noqa: E402


def test_pbs_mem():
    # PBS Pro's units are binary: 1 kb = 1024 bytes (exact powers of two here)
    assert GC.pbs_mem_to_gib("120gb") == 120.0
    assert GC.pbs_mem_to_gib("1048576kb") == 1.0
    assert GC.pbs_mem_to_gib("2048mb") == 2.0
    assert GC.pbs_mem_to_gib("1073741824b") == 1.0
    assert GC.pbs_mem_to_gib("1tb") == 1024.0
    assert GC.pbs_mem_to_gib("16GB") == 16.0
    assert GC.pbs_mem_to_gib("nonsense") is None
    assert GC.pbs_mem_to_gib(None) is None


def test_parse_select():
    cmd = ["qsub", "-N", "x", "-q", "gpu", "-l", "select=1:ncpus=12:ngpus=1:mem=120gb",
           "-l", "walltime=08:00:00"]
    assert GC.parse_select(cmd) == {"ncpus": 12, "ngpus": 1, "mem_gib": 120.0}
    assert GC.parse_select("qsub -l select=1:ncpus=48:mem=160gb x.pbs") == \
        {"ncpus": 48, "ngpus": None, "mem_gib": 160.0}
    assert GC.parse_select(["launch_bank.sh", "array"]) == \
        {"ncpus": None, "ngpus": None, "mem_gib": None}
    # amendment 6 (F6): a chunk count multiplies, chunks joined by + add up
    # (PBS allocates count x each chunk); 2 x (4 cores, 8 GiB) = 8 cores, 16 GiB
    assert GC.parse_select("qsub -l select=2:ncpus=4:mem=8gb x.pbs") == \
        {"ncpus": 8, "ngpus": None, "mem_gib": 16.0}
    # 1 x 4 cores + 2 x (8 cores, 1 GPU, 1 GiB) = 20 cores, 2 GPUs, 2 GiB
    assert GC.parse_select("qsub -l select=1:ncpus=4+2:ncpus=8:ngpus=1:mem=1gb x") == \
        {"ncpus": 20, "ngpus": 2, "mem_gib": 2.0}
    # no count: 1
    assert GC.parse_select("qsub -l select=ncpus=6:mem=1gb,walltime=01:00:00 x") == \
        {"ncpus": 6, "ngpus": None, "mem_gib": 1.0}
    # amendment 7 (S9): a value that does not parse makes that total None;
    # a chunk naming no value of a key adds nothing to it
    assert GC.parse_select("qsub -l select=1:ncpus=4:mem=8gb+1:ncpus=2:mem=100mw x") == \
        {"ncpus": 6, "ngpus": None, "mem_gib": None}
    assert GC.parse_select("qsub -l select=1:ncpus=4+2:mem=1gb x") == \
        {"ncpus": 4, "ngpus": None, "mem_gib": 2.0}


def test_walltime_and_qstat():
    assert GC.walltime_to_s("01:02:03") == 3723.0
    assert GC.walltime_to_s("00:48:31") == 2911.0
    assert GC.walltime_to_s("bad") is None
    # a value wrapped at 80 columns continues after newline + TAB (qstat -f)
    text = ("Job Id: 123.pbs\n    resources_used.cput = 03:12:08\n    resources_used.mem = 1048"
            "\n\t576kb\n    resources_used.walltime = 00:48:31\n    Exit_status = 0\n"
            "    Resource_List.ncpus = 4\n")
    f = GC.parse_qstat_text(text)
    assert f["resources_used.mem"] == "1048576kb", f
    u = GC.qstat_usage(f)
    assert u == {"walltime_s": 2911.0, "cput_s": 11528.0, "mem_gib": 1.0, "ncpus": 4,
                 "exit_status": 0}, u
    assert GC.qstat_usage({"_error": "Unknown Job"})["walltime_s"] is None
    assert GC.qstat_fields(["1"], enabled=False) == {}


def test_gpu_log():
    d = tempfile.mkdtemp()
    log = os.path.join(d, "x.log")
    with open(log, "w") as fh:
        fh.write("host : n\ngpu choice       : index 2 (GPU-abc): 0 other process(es), 3 MiB "
                 "in use, 0 % busy at the start -> idle; CUDA_VISIBLE_DEVICES=2\n")
    assert GC.gpu_index_from_log(log) == 2
    csv = os.path.join(d, "x.gpu_util.csv")
    with open(csv, "w") as fh:
        fh.write("timestamp, index, utilization.gpu [%], memory.used [MiB]\n")
        rows = [("2026/12/16 10:00:00.000", 0, 90, 37000), ("2026/12/16 10:00:00.000", 2, 10, 500),
                ("2026/12/16 10:00:05.000", 2, 50, 20000), ("2026/12/16 10:00:10.000", 2, 60, 27000)]
        for ts, i, u, m in rows:
            fh.write("%s, %d, %d %%, %d MiB\n" % (ts, i, u, m))
    s = GC.gpu_util_summary(csv, 2)
    assert s["n_samples"] == 3 and abs(s["mean_util"] - 40.0) < 1e-12, s
    assert s["median_util"] == 50.0 and s["max_util"] == 60.0 and s["max_mem_mib"] == 27000.0, s
    assert GC.gpu_util_summary(csv, 7)["n_samples"] == 0
    assert GC.gpu_util_summary(os.path.join(d, "none.csv"), 2)["why"].startswith("absent")


def test_resolve_and_state():
    home = tempfile.mkdtemp()
    keep = os.path.join(home, "gcredits", "keep")
    os.makedirs(os.path.join(keep, "pipeline", "lc"))
    cfg = {"home": home, "keep_root": keep}
    real = os.path.join(home, "pipeline", "lc", "state.json")
    kept = os.path.join(keep, "pipeline", "lc", "state.json")
    assert GC.resolve(real, cfg) == real                 # missing, nothing kept: unchanged
    with open(kept, "w") as fh:
        json.dump({"stages": {"x": {}}}, fh)
    assert GC.resolve(real, cfg) == kept                 # missing, kept: the kept copy
    st, why = GC.load_state(os.path.join(home, "pipeline", "lc"), cfg)
    assert st == {"stages": {"x": {}}} and why is None, (st, why)
    os.makedirs(os.path.dirname(real))
    with open(real + ".prev", "w") as fh:
        json.dump({"stages": {"prev": {}}}, fh)
    with open(real, "w") as fh:
        fh.write("{bad")
    st, why = GC.load_state(os.path.dirname(real), cfg)  # bad state.json: the .prev copy
    assert st == {"stages": {"prev": {}}}, st
    st, why = GC.load_state(os.path.join(home, "nowhere"), cfg)
    assert st is None and "no readable" in why


def test_load_config_normalises():
    """amendment 6 (F4): gc_root, home and keep_root lose a trailing slash
    and `..`; nothing else changes."""
    import json
    import tempfile
    d = tempfile.mkdtemp()
    p = os.path.join(d, "c.json")
    with open(p, "w") as fh:
        json.dump({"schema": "gc_config/1", "gc_root": d + "/gc/", "home": d + "/x/../h/",
                   "keep_root": d + "/k/", "runs": {"checkout": d + "/co/"}}, fh)
    c = GC.load_config(p)
    assert c["gc_root"] == d + "/gc", c["gc_root"]
    assert c["home"] == d + "/h", c["home"]
    assert c["keep_root"] == d + "/k", c["keep_root"]
    assert c["runs"]["checkout"] == d + "/co/"      # other keys untouched


def test_fmt_and_row():
    assert GC.fmt_value(None) == "not recorded"
    assert GC.fmt_value(float("nan")) == "not recorded"
    assert GC.fmt_value(476005) == "476,005"
    assert GC.fmt_value(7.353e-07) == "7.353e-07"
    assert GC.fmt_value(0.0673) == "0.0673"
    assert GC.fmt_value(True) == "yes"
    r = GC.row("G2", "q", 1.5, "h", "src")
    assert set(r) == {"item", "quantity", "value", "unit", "source", "commit", "date", "note"}


def main():
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS  %s" % name)
            except Exception:
                fails += 1
                print("FAIL  %s\n%s" % (name, traceback.format_exc()))
    print("%d check(s) failed" % fails if fails else "ALL GC_COMMON CHECKS PASSED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
