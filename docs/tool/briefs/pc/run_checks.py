#!/usr/bin/env python3
"""The portable runner of the project's checks (specs/SPEC.md, 'Plan F, block P0').

It does on any computer (made for the user's Windows 11 one) what the gate scripts do on the session's Linux machine: it prepares
a workspace, brings a commit there through git, and runs suites, node checks, frames' builds, renders and the pages' suites one
at a time, with a log and a summary for each call. No shell is used. Python's standard library, `filelock` and `psutil` only.

    python run_checks.py setup                                    clones, worktrees, node modules, the fixture (idempotent)
    python run_checks.py sync <ref> <name>                        the worktree wt/<name> at a branch or a commit
    python run_checks.py suite <name> <suite[:check,check]>...    python -m sbitool.tests.test_smoke_tool_<suite>
    python run_checks.py node [--build b] <name> <script> [args]  a frame's node check; an argument BUILD/... is a file of the
                                                                  frames' folder
    python run_checks.py frames <name> <out> [from]               the frames' build folder; `from`: an earlier build's data
    python run_checks.py render <scenario> --out <dir> [--name <name>] [--build <build>] [--exact]
    python run_checks.py pages <name> [suite ...]                 build, --check, the pages' suites

The workspace (ROOT) is <W>/.cache/sbi, <W> being $CS_WORKDIR, or --root, or $SBI_PC_ROOT. Options before the sub-command:
--root, --timeout <s>; after it, for suite, node, render and pages: --build <build>, the frames' folder (default <name>).
Every call takes one machine lock, prints the free memory before each command and does not START a command under its threshold:
such a command ends with exit 75 and the state 'refused', never mistaken for a failure of the code. A check that stops because a
package cannot be installed here gets a line of its own with the state 'not run here' and its reason, neither a pass nor a fail.
Exit code: 0 when no command failed and none was refused, 1 otherwise, 2 for a wrong call.
Logs: ROOT/logs/<time>_<what>.log, one per command; ROOT/logs/<time>_<sub-command>.summary.json and its copy logs/summary.json:
{what, ref, commit, results: [{name, exit, last_line, seconds, state, ...}], memory_free_gb, platform}.
"""
import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import filelock
import psutil

# ------------------------------------------------------------------ parameters: all of them, nowhere else
CONFIG = {
    "repo_url": "https://github.com/Leonardodm00/Simulation-Based-Inference.git",
    "sbix_url": "https://github.com/Leonardodm00/Sbi-extractor.git",
    "sbix_branch": "feat/real-arm-parity",
    "side_branches": {"coarse": "sci/coarse", "pipeline": "sci/pipeline"},   # folder of ROOT -> branch of the repository
    "setup_ref": "wave-v",              # the worktree the setup takes the renderer and the fixture's script from, unless --ref
    "gp_seed": 6,                       # docs/tool/briefs/ENVIRONMENT.md, point 4
    "omp_threads": 2,                   # as on Linux: emb_data.py's numbers depend on it
    "node_heap_mb": 3000,               # as the Linux gates
    "lock_wait_s": 6 * 3600,
    # free memory [GB] under which a command of this weight is not started (ENVIRONMENT.md says what was measured)
    "min_free_gb": {"light": 0.4, "suite": 0.8, "heavy": 1.5},
    "heavy_suites": ["conditionals", "poststruct", "posteriors", "exporting", "jobs", "kithost", "page_processing",
                     "page_diagnostics", "page_posteriors", "page_embeddings", "embeddings"],
    "memory_wait_s": 120,               # how long a command waits for memory before it is refused
    "timeout_s": 3600,                  # one command
    "sample_s": 0.5,                    # how often a command's memory and processes are looked at
    # variables of a Claude Science cell that a user's own python has not: with the first `python -m sbitool...` does not find the
    # worktree it is started in; the second would hide a file that the tool reads or writes in the system's encoding
    "not_passed_on": ["PYTHONSAFEPATH", "PYTHONUTF8"],
    "chrome": ["C:/Program Files/Google/Chrome/Application/chrome.exe",
               "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
               "/usr/bin/google-chrome"],
    "page_suites": ["web", "toolconfig", "kithost", "server_project", "page_processing", "page_diagnostics", "page_posteriors",
                    "page_embeddings"],
    # a package that cannot be installed here -> why: a check that stops because it is not there is 'not run here'
    "missing": {"sbi": "sbi cannot be installed (nflows has no wheel)"},
    # frames: folder of the build, folder under docs/tool/prototype, data script with its output folder, generator
    "frames": [["proc", "frames/processing", "proc_data.py", "proc/data", "gen_proc.py"],
               ["post", "frames/posteriors", "post_data.py", "post/data", "gen_post.py"],
               ["diag", "frames/diagnostics", "diag_data.py", "diag", "gen_diag.py"],
               ["emb", "frames/embeddings", "emb_data.py", "emb", "gen_emb.py"],
               ["kit", "frames/shared/kit/demo", "demo_data.py", "kit/data", "gen_demo.py"],
               ["main", "viewer", None, None, "gen3.py"]],
}
if os.environ.get("SBI_PC_CONFIG"):     # a JSON file of other values for this block (the runner's own test uses it)
    CONFIG.update(json.loads(Path(os.environ["SBI_PC_CONFIG"]).read_text(encoding="utf-8")))

REFUSED, TIMED_OUT, NOT_RUN = 75, 124, "not run here"
GIT = ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "-c", "credential.helper=",
       "-c", "http.proxyAuthMethod=basic"]      # the cells' own proxy closes the connection when it is asked how to sign in
# The Claude Science cells of the Windows computer may not read the folders ABOVE their work folder. Three programs look at them:
# git (its search for a repository: GIT_CEILING_DIRECTORIES ends it at the workspace; its files of references: the store
# `reftable` does not look), and node (the real path of every module: --preserve-symlinks). Nothing above is read by these settings.
GIT_INIT = ["--ref-format=reftable"] if os.name == "nt" else []
NODE_OPTIONS = "--preserve-symlinks --preserve-symlinks-main" if os.name == "nt" else ""
GB = 1024.0 ** 3


def free_gb():
    return psutil.virtual_memory().available / GB


def posix(p):
    """A path with forward slashes: it is pasted into JavaScript and Python sources by some checks."""
    return Path(p).resolve().as_posix()


def chrome():
    for p in [os.environ.get("SBITOOL_CHROME")] + CONFIG["chrome"]:
        if p and os.path.exists(p):
            return str(p)
    return None


def stop(procs):
    """Ends the given processes, and only them (psutil checks a pid together with its start time)."""
    alive = []
    for p in procs:
        try:
            if p.is_running():
                p.kill()
                alive.append(p)
        except psutil.Error:
            pass
    psutil.wait_procs(alive, timeout=10)
    return len(alive)


def last_line(text):
    """The line that says how a command ended; a list of checks without a closing line (host.test.mjs) is counted."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines and re.match(r"(PASS|FAIL) \S+/", lines[-1]):
        return "%d PASS, %d FAIL" % tuple(sum(ln.startswith(k + " ") for ln in lines) for k in ("PASS", "FAIL"))
    return lines[-1][:300] if lines else ""


class Runner:
    def __init__(self, root, what, timeout=None):
        self.root, self.what = Path(root), what
        self.logs = self.root / "logs"
        self.logs.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout or CONFIG["timeout_s"]
        self.stamp = time.strftime("%Y%m%d-%H%M%S")
        self.ref = self.commit = None
        self.results = []
        self.free0 = free_gb()
        # short names: Windows refuses a path above 260 characters, and the work folder alone has 151
        (self.root / "t").mkdir(exist_ok=True)
        self.tmp = str(self.root / "t" / ("%x" % (int(time.time()) % 0xFFFFF)))
        os.makedirs(self.tmp, exist_ok=True)
        os.environ.update({"GIT_CEILING_DIRECTORIES": str(self.root.parent), "GIT_TERMINAL_PROMPT": "0",
                           "NODE_OPTIONS": (os.environ.get("NODE_OPTIONS", "") + " " + NODE_OPTIONS).strip()})

    # ---- one command
    def run(self, name, argv, cwd=None, env=None, weight="light", fatal=False):
        """Runs `argv`; its output goes to a log of its own. Returns the result's dictionary."""
        need, t0 = CONFIG["min_free_gb"][weight], time.time()
        while free_gb() < need and time.time() - t0 < CONFIG["memory_wait_s"]:
            time.sleep(2)
        free = free_gb()
        safe = re.sub(r"[^\w.-]+", "_", name)[:60]
        log = self.logs / ("%s_%02d_%s.log" % (self.stamp, len(self.results), safe))
        print("[%s] %s: free memory %.2f GB (threshold %.2f)" % (time.strftime("%H:%M:%S"), name, free, need), flush=True)
        if free < need:
            return self.add(name, REFUSED, "NOT STARTED: %.2f GB of memory free, %.2f needed" % (free, need), 0.0, "refused",
                            fatal=fatal, free_before_gb=round(free, 2))
        e = {k: v for k, v in os.environ.items() if k.upper() not in CONFIG["not_passed_on"]}
        e.update({"TMP": self.tmp, "TEMP": self.tmp, "TMPDIR": self.tmp})
        e.update(env or {})
        t0, seen, peak, low, timed_out = time.time(), {}, 0.0, free, False
        with open(log, "wb") as fh:
            fh.write(("$ %s\n# cwd %s\n" % (" ".join(map(str, argv)), cwd or os.getcwd())).encode("utf-8"))
            fh.flush()
            try:
                p = subprocess.Popen([str(a) for a in argv], cwd=str(cwd) if cwd else None, env=e, stdin=subprocess.DEVNULL,
                                     stdout=fh, stderr=subprocess.STDOUT)
            except OSError as err:
                return self.add(name, 127, "NOT STARTED: %s" % err, 0.0, "fail", log=log, fatal=fatal)
            try:
                me = psutil.Process(p.pid)
                seen[p.pid] = me
                self.mark(seen)
                while p.poll() is None:
                    used = 0
                    try:
                        for c in me.children(recursive=True):
                            if c.pid not in seen:
                                seen[c.pid] = c
                                self.mark(seen)
                        used = sum(_rss(c) for c in seen.values())
                    except psutil.Error:
                        pass
                    peak, low = max(peak, used / GB), min(low, free_gb())
                    if time.time() - t0 > self.timeout:
                        timed_out = True
                        break
                    try:
                        p.wait(CONFIG["sample_s"])
                    except subprocess.TimeoutExpired:
                        pass
            except psutil.Error:            # it ended before it could be looked at
                p.wait()
            finally:
                left = stop([c for pid, c in seen.items() if pid != p.pid or p.poll() is None])
                p.wait()
                self.mark({})
        text = log.read_text(encoding="utf-8", errors="replace").split("\n", 2)[-1]
        code = TIMED_OUT if timed_out else p.returncode
        line = ("TIMED OUT after %d s; " % self.timeout if timed_out else "") + last_line(text)
        return self.add(name, code, line, time.time() - t0, "fail" if code else "pass", log=log, fatal=fatal,
                        free_before_gb=round(free, 2), free_lowest_gb=round(low, 2), peak_gb=round(peak, 2), left_running=left)

    def add(self, name, code, line, seconds, state, log=None, fatal=False, **more):
        r = dict({"name": name, "exit": code, "last_line": line, "seconds": round(seconds, 1), "state": state}, **more)
        if log:
            r["log"] = log.name
        self.results.append(r)
        print("    %-12s exit %s  %6.1f s  %s%s" % (state, code, seconds, line, "  [lowest free %s GB, peak %s GB]" % (
            more["free_lowest_gb"], more["peak_gb"]) if "peak_gb" in more else ""), flush=True)
        if fatal and code:
            raise Stop(name)
        return r

    def mark(self, procs):
        """Which processes this call has started: what the next call stops if this one is killed."""
        rows = []
        for p in procs.values():
            try:
                rows.append([p.pid, p.create_time()])
            except psutil.Error:
                pass
        try:
            (self.logs / "running.json").write_text(json.dumps(rows), encoding="utf-8")
        except OSError:
            pass

    def sweep(self):
        """The lock is ours, so what an earlier call marked as running belongs to a call that was killed."""
        try:
            rows = json.loads((self.logs / "running.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        mine = []
        for pid, t in rows:
            try:
                p = psutil.Process(pid)
                if abs(p.create_time() - t) < 0.01:
                    mine.append(p)
            except psutil.Error:
                pass
        n = stop(mine)
        if n:
            print("stopped %d processes left by a call that was killed" % n, flush=True)

    def finish(self):
        out = {"what": self.what, "ref": self.ref, "commit": self.commit, "results": self.results,
               "memory_free_gb": round(self.free0, 2), "platform": platform.platform(), "python": platform.python_version()}
        text = json.dumps(out, indent=1, ensure_ascii=True) + "\n"
        for f in (self.logs / ("%s_%s.summary.json" % (self.stamp, self.what.split()[0])), self.logs / "summary.json"):
            f.write_text(text, encoding="utf-8", newline="\n")
        shutil.rmtree(self.tmp, ignore_errors=True)
        bad = [r["name"] for r in self.results if r["state"] in ("fail", "refused")]
        print("%d commands, %d not run here, failed or refused: %s" % (
            len(self.results), sum(r["state"] == NOT_RUN for r in self.results), ", ".join(bad) or "none"), flush=True)
        return 1 if bad else 0

    # ---- git and the workspace
    def git(self, *args, cwd=None):
        return subprocess.run(GIT + list(args), cwd=str(cwd or self.root / "repo"), capture_output=True, encoding="utf-8",
                              errors="replace", stdin=subprocess.DEVNULL)

    def clone(self, folder, url):
        d = self.root / folder
        if not (d / ".git").exists():
            d.mkdir(exist_ok=True)          # init and fetch, not clone: clone has no folder to look up from
            self.run("init " + folder, GIT + ["init", "-q"] + GIT_INIT + ["."], cwd=d, fatal=True)
            self.git("remote", "add", "origin", url, cwd=d)
        # core.abbrev: every built page carries the kit's commit as `git log --format=%h` writes it, whose length follows the clone's size
        for k, v in (("core.autocrlf", "false"), ("core.longpaths", "true"), ("core.abbrev", "7")):
            self.git("config", k, v, cwd=d)
        self.run("fetch " + folder, GIT + ["fetch", "--prune", "origin"], cwd=d, fatal=True)
        return d

    def resolve(self, ref, repo=None):
        """A branch of the remote first (the local one may be old), then a commit or a tag."""
        for r in ("refs/remotes/origin/" + ref, ref):
            got = self.git("rev-parse", "--verify", "--quiet", r + "^{commit}", cwd=repo)
            if got.returncode == 0:
                return got.stdout.strip()
        self.add("resolve " + ref, 1, "no such branch or commit: " + ref, 0.0, "fail", fatal=True)

    def worktree(self, folder, ref, repo=None):
        """The folder of ROOT at `ref`, detached. What a check left changed in a worktree is undone; nothing is written there by hand."""
        commit, d = self.resolve(ref, repo), self.root / folder
        if not (d / ".git").exists():
            self.git("worktree", "prune", cwd=repo)
            home = repo or self.root / "repo"
            self.run("worktree " + folder, GIT + ["worktree", "add", "--force", "--detach", Path(os.path.relpath(d, home)).as_posix(),
                                                  commit], cwd=home, fatal=True)     # a relative path: see GIT_INIT's remark
        elif self.git("rev-parse", "HEAD", cwd=d).stdout.strip() != commit or self.git("status", "--porcelain", cwd=d).stdout.strip():
            self.run("checkout " + folder, GIT + ["checkout", "--force", "--detach", commit], cwd=d, fatal=True)
            self.run("clean " + folder, GIT + ["clean", "-fd"], cwd=d, fatal=True)
        else:
            self.add("worktree " + folder, 0, "already at " + commit[:7], 0.0, "pass")
        return d, commit

    def tree(self, name):
        """The worktree of a run: its folder; notes its commit for the summary."""
        d = self.root / "wt" / name
        if not (d / ".git").exists():
            self.add("worktree " + name, 1, "no worktree wt/%s: run `sync <ref> %s` first" % (name, name), 0.0, "fail", fatal=True)
        self.commit = self.git("rev-parse", "HEAD", cwd=d).stdout.strip()
        self.ref = self.ref or name
        return d

    def env(self, tree, build):
        """The suites' and the checks' environment (ENVIRONMENT.md, point 4), for this computer."""
        r, t = self.root, str(CONFIG["omp_threads"])
        e = {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "OMP_NUM_THREADS": t,
             "SBITOOL_FRAMES_BUILD": posix(r / "build" / build), "SBIX_CLONE": posix(r / "sbix"), "SBIX_DIR": posix(r / "sbix"),
             "SCI_COARSE": posix(r / "coarse"), "PIPELINE": posix(r / "pipeline"), "SBITOOL_TOOL": posix(tree),
             "SBITOOL_BENCH": posix(r / "bench"), "MAIN_DIR": posix(r / "build" / build / "main"),
             "SBITOOL_PYTHON": posix(sys.executable), "SBITOOL_WEB_NODE_MODULES": posix(r / "render" / "node_modules"),
             "NODE_PATH": str(r / "render" / "node_modules")}
        fixture = r / "fixture" / "path.txt"
        if fixture.exists():
            e["REC_FIXTURE"] = fixture.read_text(encoding="utf-8").strip()
        if chrome():
            e["SBITOOL_CHROME"] = chrome()
        return e

    def node_modules(self, tree):
        """ROOT/render: the worktree's renderer with its node modules, installed again only when the lock file changed."""
        src, dst = tree / "docs" / "tool" / "prototype" / "render", self.root / "render"
        dst.mkdir(exist_ok=True)
        for f in src.iterdir():
            if f.is_file():
                shutil.copyfile(f, dst / f.name)
        stamp, lock = dst / "node_modules" / ".installed-from", (dst / "package-lock.json").read_text(encoding="utf-8")
        if stamp.exists() and stamp.read_text(encoding="utf-8") == lock:
            return self.add("node modules", 0, "already installed", 0.0, "pass")
        npm = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
        r = self.run("node modules", [npm, "ci", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=dst,
                  # the certificates this computer trusts, as its browser and git do: node alone knows only its own list
                  env={"NODE_USE_SYSTEM_CA": "1", "NODE_OPTIONS": "", "npm_config_cache": str(self.root / "npm")})
        if not r["exit"]:
            stamp.write_text(lock, encoding="utf-8", newline="\n")
        return r


class Stop(Exception):
    """A command without which the rest of the call has no meaning failed."""


def _rss(p):
    try:
        return p.memory_info().rss
    except psutil.Error:
        return 0


# ------------------------------------------------------------------ the sub-commands
def do_setup(R, a):
    R.clone("repo", CONFIG["repo_url"])
    R.ref = a.ref
    tree, R.commit = R.worktree("wt/setup", a.ref)
    for folder, branch in CONFIG["side_branches"].items():
        R.worktree(folder, branch)
    sbix = R.clone("sbix", CONFIG["sbix_url"])
    head = R.resolve(CONFIG["sbix_branch"], repo=sbix)
    R.run("checkout sbix", GIT + ["checkout", "--force", "--detach", head], cwd=sbix, fatal=True)
    R.node_modules(tree)
    path = R.root / "fixture" / "path.txt"
    if path.exists() and os.path.isdir(path.read_text(encoding="utf-8").strip()):
        R.add("fixture", 0, "already built", 0.0, "pass")
    elif importlib.util.find_spec("sbi") is None and "sbi" in CONFIG["missing"]:
        R.add("fixture", None, CONFIG["missing"]["sbi"], 0.0, NOT_RUN)
    else:
        path.parent.mkdir(exist_ok=True)
        keep = {"TMP": str(path.parent), "TEMP": str(path.parent), "TMPDIR": str(path.parent)}   # the folder stays
        r = R.run("fixture", [sys.executable, tree / "docs/tool/briefs/build_fixture.py", tree, CONFIG["gp_seed"]], cwd=tree,
                  env=dict(R.env(tree, "setup"), **keep), weight="heavy")
        if not r["exit"]:                   # the script prints the folder, then a line that it was kept
            lines = (R.logs / r["log"]).read_text(encoding="utf-8", errors="replace").splitlines()
            kept = [ln.strip() for ln in lines if os.path.isabs(ln.strip()) and os.path.isdir(ln.strip())]
            if not kept:
                return R.add("fixture's folder", 1, "the script named no folder", 0.0, "fail")
            path.write_text(kept[-1] + "\n", encoding="utf-8", newline="\n")


def do_sync(R, a):
    R.run("fetch repo", GIT + ["fetch", "--prune", "origin"], cwd=R.root / "repo", fatal=True)
    R.ref = a.ref
    R.worktree("wt/" + a.name, a.ref)
    R.tree(a.name)


def lacking(text):
    """Why a check whose message is `text` could not run, when that is a package this computer cannot have; else None."""
    for name in re.findall(r"No module named '([\w.]+)'", text):
        if name.split(".")[0] in CONFIG["missing"]:
            return CONFIG["missing"][name.split(".")[0]]
    return None


def one_suite(R, tree, env, spec):
    """`<suite>` or `<suite>:<check>,<check>`. Reads the suite's own table: what stopped for a package that cannot be installed here
    is listed apart as 'not run here', and the suite fails only if something else failed."""
    suite, _, names = spec.partition(":")
    weight = "heavy" if suite in CONFIG["heavy_suites"] else "suite"
    r = R.run(spec, [sys.executable, "-m", "sbitool.tests.test_smoke_tool_" + suite] + [c for c in names.split(",") if c], cwd=tree,
              env=env, weight=weight)
    if "log" not in r:
        return
    text = (R.logs / r["log"]).read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"^\| (test_\w+) \| ([A-Z]+) \|", text, re.M)
    if not rows:
        why = lacking(text[-4000:]) if r["exit"] else None
        if why:
            r.update(state=NOT_RUN, last_line=why)
        return
    r["checks"] = {k: sum(x[1] == k for x in rows) for k in sorted({x[1] for x in rows})}
    said = dict(re.findall(r"^== (test_\w+): [A-Z]+\n(.*?)(?=^== test_|\Z)", text, re.M | re.S))
    apart = [(c, k, lacking(said.get(c, ""))) for c, k in rows if k != "PASS"]
    for c, k, why in apart:
        if why:
            R.add("%s:%s" % (suite, c), None, why, 0.0, NOT_RUN)
        elif k == "SKIP":
            r.setdefault("skipped", {})[c] = " ".join(said.get(c, "").split())[:300]
        else:
            r.setdefault("failed", []).append(c)
    if r["state"] == "fail" and not r.get("failed") and r["exit"] not in (TIMED_OUT, REFUSED) and any(w for _, _, w in apart):
        r["state"] = "pass"


def do_suite(R, a):
    tree = R.tree(a.name)
    env = R.env(tree, a.build or a.name)
    for s in a.suites:
        if s == "smoke_average_nodes":      # a script of its own, run by the engine's gates
            R.run(s, [sys.executable, "sbitool/tests/smoke_average_nodes.py"], cwd=tree, env=env, weight="suite")
        else:
            one_suite(R, tree, env, s)


def do_node(R, a):
    tree = R.tree(a.name)
    node, heap = shutil.which("node") or "node", "--max-old-space-size=%d" % CONFIG["node_heap_mb"]
    build = posix(R.root / "build" / (a.build or a.name))
    argv = [node, heap, tree / a.script] + [build + x[5:] if x.startswith("BUILD/") else x for x in a.args]
    R.run("node " + Path(a.script).name, argv, cwd=tree, env=R.env(tree, a.build or a.name), weight="light" if a.script.endswith(".test.mjs") else "heavy")


def do_frames(R, a):
    tree, out = R.tree(a.name), R.root / "build" / a.out
    if out.exists():
        R.add("frames " + a.out, 1, "%s exists: give a new name (a folder left by an older run keeps stale data)" % out, 0.0, "fail",
              fatal=True)
    out.mkdir(parents=True)
    proto, env = tree / "docs" / "tool" / "prototype", R.env(tree, a.out)
    src = R.root / "build" / a.source if a.source else None
    if not src:                             # what the Processing frame's data and check read of the workbench
        bench = R.root / "bench"
        bench.mkdir(exist_ok=True)
        shutil.copyfile(proto / "frames/bench/ref/bench_ref.json", bench / "bench_ref.json")
        made = proto / "frames/bench/bench_meta.json"
        r = R.run("data bench", [sys.executable, "bench_meta.py"], cwd=proto / "frames/bench", env=env, weight="heavy")
        if not r["exit"]:
            shutil.move(str(made), str(bench / "bench_meta.json"))
    for sub, folder, data, data_out, gen in CONFIG["frames"]:
        (out / sub).mkdir()
        if src and (src / sub).is_dir():
            for f in (src / sub).iterdir():
                if f.is_dir():
                    shutil.copytree(f, out / sub / f.name)
                elif not f.name.endswith(".dc.html"):
                    shutil.copyfile(f, out / sub / f.name)
        elif data:
            (out / data_out).mkdir(exist_ok=True)
            if R.run("data " + sub, [sys.executable, data, posix(out / data_out)], cwd=proto / folder, env=env, weight="heavy")["exit"]:
                continue
        R.run("gen " + sub, [sys.executable, gen, posix(out / sub)], cwd=proto / folder, env=env, weight="suite")


def do_render(R, a):
    tree = R.tree(a.name)
    R.node_modules(tree)
    scenario = Path(a.scenario) if os.path.isabs(a.scenario) else tree / a.scenario
    argv = [shutil.which("node") or "node", R.root / "render" / ("render_exact.js" if a.exact else "render.js"), scenario]
    frame = Path(json.loads(scenario.read_text(encoding="utf-8")).get("frame", ""))
    mine = R.root / "build" / (a.build or a.name) / frame.parent.name / frame.name      # the scenario names the Linux build
    if mine.is_file():
        argv += ["--frame", mine]
    R.run("render " + scenario.stem, argv + ["--out", R.root / "build" / a.out if not os.path.isabs(a.out) else a.out], cwd=tree,
          env=R.env(tree, a.build or a.name), weight="heavy")


def do_pages(R, a):
    tree = R.tree(a.name)
    env = R.env(tree, a.build or a.name)
    script = "sbitool/web/pages/src/build_pages.py"
    R.run("pages build", [sys.executable, script], cwd=tree, env=env, weight="suite")
    R.run("pages check", [sys.executable, script, "--check"], cwd=tree, env=env, weight="suite")
    changed = R.git("status", "--porcelain", cwd=tree).stdout.split("\n")
    print("    changed by the build: %s" % (", ".join(c.strip() for c in changed if c.strip()) or "nothing"), flush=True)
    for s in a.suites or CONFIG["page_suites"]:
        one_suite(R, tree, env, s)


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", default=os.environ.get("SBI_PC_ROOT"))
    p.add_argument("--timeout", type=float, help="seconds for one command")
    s = p.add_subparsers(dest="cmd", required=True)
    build = argparse.ArgumentParser(add_help=False)
    build.add_argument("--build", help="the frames' folder under build/ (default: the worktree's name)")
    c = s.add_parser("setup")
    c.add_argument("--ref", default=CONFIG["setup_ref"])
    c = s.add_parser("sync")
    c.add_argument("ref")
    c.add_argument("name")
    c = s.add_parser("suite", parents=[build])
    c.add_argument("name")
    c.add_argument("suites", nargs="+")
    c = s.add_parser("node", parents=[build])
    c.add_argument("name")
    c.add_argument("script", help="from the worktree's root")
    c.add_argument("args", nargs=argparse.REMAINDER, help="an argument BUILD/... is a file of the frames' folder")
    c = s.add_parser("frames")
    c.add_argument("name")
    c.add_argument("out")
    c.add_argument("source", nargs="?", metavar="from")
    c = s.add_parser("render", parents=[build])
    c.add_argument("scenario")
    c.add_argument("--out", required=True)
    c.add_argument("--name", default="setup")
    c.add_argument("--exact", action="store_true", help="one raster thread (render_exact.js)")
    c = s.add_parser("pages", parents=[build])
    c.add_argument("name")
    c.add_argument("suites", nargs="*")
    a = p.parse_args(argv)
    if not a.root:
        if not os.environ.get("CS_WORKDIR"):
            p.error("where is the workspace? give --root, or set SBI_PC_ROOT or CS_WORKDIR")
        a.root = os.path.join(os.environ["CS_WORKDIR"], ".cache", "sbi")
    return a


COMMANDS = {"setup": do_setup, "sync": do_sync, "suite": do_suite, "node": do_node, "frames": do_frames, "render": do_render,
            "pages": do_pages}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    a = parse(argv)
    root = Path(a.root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    lock = filelock.FileLock(os.environ.get("SBI_PC_LOCK") or str(root / "machine.lock"), timeout=CONFIG["lock_wait_s"])
    try:
        with lock:
            R = Runner(root, " ".join(argv), a.timeout)
            R.what = a.cmd + " " + " ".join(str(x) for x in argv[argv.index(a.cmd) + 1:])
            R.sweep()
            try:
                COMMANDS[a.cmd](R, a)
            except Stop as err:
                print("stopped at: %s" % err, flush=True)
            except Exception as err:        # the summary is written whatever happens
                R.add("runner", 1, "%s: %s" % (type(err).__name__, err), 0.0, "fail")
                raise
            finally:
                code = R.finish()
            return code
    except filelock.Timeout:
        print("the machine lock is held by another call for more than %d s" % CONFIG["lock_wait_s"])
        return 1


if __name__ == "__main__":
    sys.exit(main())
