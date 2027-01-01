#!/usr/bin/env python3
"""Smoke test of block 96: the kit as the shell of the application's pages
(specs/SPEC.md block 96, checks T96*, and wave S's rulings).

The pages are built from the frames' own files into temporary folders: no
page of this block is committed (a layout has one when its page block writes
its adapter, blocks 98 to 102). PROOF is an adapter for Processing written
for this check only: it gives the frame's layout the server's records, in
the value forms of that layout's file (block 98, commit A).
Every comparison is exact (arrays bit for bit); no tolerance is used.

Checks
    test_t96a_build        the four layouts built: links, no other host, no
                           @illustrative text, the script compiled with a host;
                           the frames' files read and not changed; --check fails
                           on a changed kit file; two frames' generators give the
                           same bytes before and after a build
    test_t96b_node         host.test.mjs (T96c to T96h, and block G0's points 1 to 7, on a stand-in server) and
                           figures.test.mjs; the kit's own check of the demo with
                           and without a host
    test_t96c_rows         the 76 rows of the configuration against the five
                           layouts: declared, or listed by key; 95 for the PCA's
                           variance refused through the server
    test_t96e_record       a record of `rates` and arrays of the four wire dtypes
                           through the three transports into records.js
    test_t96j_browser      Processing end to end in headless Chrome over a real
                           project with the Processing suite's raw recording
                           (host_check.mjs): the shell's table, a run, a reload
                           during it, Cancel, a refusal, a step that fails, the address of
                           each view, the pictures of an export
                           ... and, since block 96b, what depends on the page's
                           state (`processing.view`, a job of the lane "show"):
                           asked again for another span, refused while Processing
                           runs, bit for bit the engine's; a record among the
                           page's data
    test_t96k_port         the default port, twice, and when it is taken

Run
    PYTHONDONTWRITEBYTECODE=1 SBIX_CLONE=/path/to/Sbi-extractor SBITOOL_TEST_LOCK=/tmp/heavy.lock \\
        python3 sbitool/tests/test_smoke_tool_kithost.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored. Chrome and the
        kit's check run under `flock $SBITOOL_TEST_LOCK` when it is set.
    SBITOOL_FRAMES_BUILD=<dir>: the built frames' folder (their data).
    SBITOOL_KITHOST_KEEP=<dir>: the browser's pictures and observations are kept there.

Not run here: the four real pages (blocks 98 and 100 to 102), a recording or a model of
real size, a browser other than Chrome.

Pure ASCII, LF only.
"""

import hashlib
import http.client
import json
import logging
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import results as R  # noqa: E402
from sbitool import server as S  # noqa: E402
from sbitool import toolconfig as T  # noqa: E402
from sbitool.tests import test_smoke_tool_web as TW  # noqa: E402

WEB = os.path.join(_REPO, "sbitool", "web")
TESTS = os.path.join(WEB, "tests")
FRAMES = os.path.join(_REPO, "docs", "tool", "prototype", "frames")
KIT = os.path.join(FRAMES, "shared", "kit")
BUILT = os.environ.get("SBITOOL_FRAMES_BUILD", "/home/claude/work/frames_d232")
sys.path.insert(0, os.path.join(WEB, "pages", "src"))
import build_pages as BP  # noqa: E402

TOKEN = "t0ken-of-the-kit-host-test"
SEED = 20261222
WAIT_S = 60.0
BROWSER_TIMEOUT_S = 900
RAW = "batch1/rec_A"
BANK = {"w_size": 0.02, "W": 32}         # a bank's sidecar: the values of the project's own extraction
_TMP = []
# the rows whose controls come with blocks 98 (2) and 101 (6): until then the host tells them as `unlisted`
# excluded_electrodes: the project's one list, which has no control since block 107e (each recording has its own)
LATER = {"excluded_electrodes", "raw_filter_order", "raw_reference_by", "node_exclude_flagged",
         "node_candidates", "node_chains", "node_warmup", "node_draws", "node_whiten"}

# Processing's records in the value forms of its frame's layout (block 98, commit A: the head of proc_layout.js and the
# README's "The data a drawing reads"). The page's own adapter comes with block 98's commit B; this one serves the check.
PROOF = r"""
var kitAdapt = (function () {
  var IDS = { n: 'n', rate_hz: 'rate', isi_cv: 'cv', mean_isi_s: 'meanIsi', burst_rate_per_min: 'burstRate', burst_spike_fraction: 'burstFrac', burst_count: 'burstCount' };
  var STATS = ['n', 'rate_hz', 'isi_cv', 'mean_isi_s', 'burst_rate_per_min', 'burst_spike_fraction', 'burst_count'], STATUS = ['ok', 'hand', 'below', 'above'];
  var ACTIVITY_S = 0.25;                                              // the bins of the navigator
  function num(v) { return v === v ? v : null; }                     // NaN: not defined for this electrode
  function rows(a) { var n = a.shape[0], m = a.shape[1], out = []; for (var i = 0; i < n; i++) out.push(a.subarray(i * m, (i + 1) * m)); return out; }
  function trainsOf(s, a) { var out = {}, i = 0; Array.from(a.electrodes).forEach(function (e, k) { out[e] = a.samples.subarray(i, i + a.counts[k]); i += a.counts[k]; }); return out; }
  function detected(data, subj, s, a) {                               // what Detection's record tells of the recording
    var R = data.rec[subj] = Object.assign({ rate: null }, data.rec[subj]), n = new Array(Math.ceil(s.T_rec_s / ACTIVITY_S)).fill(0), trains = trainsOf(s, a), g = s.grid;
    a.samples.forEach(function (q) { n[Math.min(n.length - 1, Math.floor(q / s.fs_hz / ACTIVITY_S))]++; });
    Object.assign(R, { T: s.T_rec_s, fs: s.fs_hz, ids: Array.from(a.electrodes), kind: s.kind, place: g ? g.cell : null, rows: g ? g.rows : null, cols: g ? g.cols : null, pitch_um: g ? g.pitch_um : null, trains: s.kind === 'raw' ? null : trains });
    data.activity[subj] = n; return trains; }
  return { engine: 'processing', layout: 'processing',
    subject: function (c) { return { subject: c.subj, node: null }; },
    extra: [['processing', 'metadata', function (c) { return { subject: c.subject }; }], { record: ['processing', 'det'], arrays: ['samples'] }],
    live: { view: { engine: 'processing', method: 'view', job: true, panels: ['raster'], on: function (c) { return [c.values['processing.extraction.preprocessing.bandpass_filter'], c.values['processing.extraction.preprocessing.common_reference.operator'], c.digests.det || null]; },
        args: function (c) { return c.S && c.data.request ? c.data.request.view(c.S, c.size('raster')) : null; },
        form: function (v, q) { return { subject: q.subject, stage: q.stage, t0: q.t0, t1: q.t1, n_px: q.n_px, electrodes: Array.from(v.electrodes), min: rows(v.min), max: rows(v.max), unit: v.unit, noise: v.noise_level, thr: v.threshold }; } },
      compliance: { engine: 'processing', method: 'compliance', args: function (c) { return { subject: c.subject }; }, on: function (c) { return [c.values, c.digests]; }, form: function (v) { return Object.assign({ label: v.source }, v); } } },
    data: function (project, extra, c) {
      var m = extra[0], det = extra[1], D = c.data;
      if (!D.rec) { D.rec = {}; D.activity = {}; D.metaRows = {}; }
      if (m) { var q = m.recording, ids = m.spikeinterface ? m.channels.ids : null;
        D.rec[c.subj] = Object.assign({ T: q.duration_s, fs: m.spikeinterface ? q.sampling_frequency_hz : q.fs_raw_hz, ids: ids && ids.every(Number.isInteger) ? ids : null, kind: m.spikeinterface ? 'raw' : 'spikes', place: null, rate: null, trains: null }, D.rec[c.subj]);
        D.metaRows[c.subj] = [{ head: true, k: 'Recording' }].concat(Object.keys(q).map(function (k) { return { k: k, v: String(q[k]) }; })); }
      if (det) detected(D, c.subj, det.summary, det.arrays);
      return { subjects: c.recordings.map(function (r) { return { id: r.subject, name: r.name, batch: r.label }; }), detRecord: det }; },
    arrays: { det: ['samples'], win: function (panels) { return panels.indexOf('trace') >= 0 ? ['traces', 'sub_members'] : ['sub_members']; }, rates: ['n', 'rate_hz', 'isi_cv', 'mean_isi_s'],
      bursts: ['burst_times', 'burst_rate_per_min', 'burst_spike_fraction', 'burst_counts'], stats: ['values'], hist: [] },
    result: function (step, record, a, results, c) { var v = this.form(step, record, a, c); v.rec = record.summary.rec; v.digest = record.digest; return v; },
    form: function (step, record, a, c) { var s = record.summary, out, i = 0;
      if (step === 'filt') return { band: s.band, order: s.filter_order, given: s.given };
      if (step === 'ref') return { operator: s.operator, by: s.by, given: s.given };
      if (step === 'det') return { given: s.given, fs: s.fs_hz, T: s.T_rec_s, ids: Array.from(a.electrodes), trains: detected(c.data, c.subj, s, a), counts: Array.from(a.counts), thr: record.params['processing.extraction.detection.detect_threshold'],
        sweep: record.params['processing.extraction.detection.exclude_sweep_ms'], sweepSamples: s.sweep_samples, grid: s.grid };
      if (step === 'win') { out = { status: {}, err: null, none: s.n_none, K: s.K, dt: s.dt_s, W: s.W, starts: Array.from(a.window_start), subs: [], traces: [] }; var rate = {};
        Array.from(a.electrodes).forEach(function (e, k) { out.status[e] = STATUS[a.status[k]]; rate[e] = a.rate_hz[k]; });
        for (i = 0; i < s.C; i++) { var m = Array.from(a.sub_members.subarray(i * a.sub_members.shape[1], (i + 1) * a.sub_members.shape[1])); out.subs.push({ center: a.sub_center[i], members: m, mean_mfr: m.reduce(function (t, e) { return t + rate[e]; }, 0) / m.length });
          if (a.traces) out.traces.push(a.traces.subarray(i * s.K, (i + 1) * s.K)); }
        return out; }
      if (step === 'rates') { out = { per: {} }; Array.from(a.electrodes).forEach(function (e, k) { out.per[e] = { n: num(a.n[k]), rate: num(a.rate_hz[k]), cv: num(a.isi_cv[k]), meanIsi: num(a.mean_isi_s[k]) }; }); (c.data.rec[c.subj] || {}).rate = Object.keys(out.per).reduce(function (o, e) { o[e] = out.per[e].rate; return o; }, {}); return out; }
      if (step === 'bursts') { out = { per: {}, stats: {}, total: s.total }; Array.from(a.electrodes).forEach(function (e, k) { out.per[e] = [];
          for (var j = 0; j < a.burst_counts[k]; j++, i++) out.per[e].push([a.burst_times[2 * i], a.burst_times[2 * i + 1]]);
          out.stats[e] = { burstRate: num(a.burst_rate_per_min[k]), burstFrac: num(a.burst_spike_fraction[k]), burstCount: a.burst_counts[k] }; }); return out; }
      if (step === 'stats') { out = { per: {}, other: null, otherName: null }; var n = a.ok_electrodes.length;
        STATS.forEach(function (q, j) { var pts = []; for (var k = 0; k < n; k++) { var v = a.values[j * n + k]; if (v === v) pts.push({ e: a.ok_electrodes[k], v: v }); } out.per[IDS[q]] = { n: pts.length, pts: pts, box: s.box[q] }; }); return out; }
      out = { per: {}, rule: s.rule }; STATS.forEach(function (q) { var p = s.per[q]; out.per[IDS[q]] = p && a['counts_' + q] ? { counts: Array.from(a['counts_' + q]), edges: Array.from(a['edges_' + q]), n: p.n, w: p.w, med: p.med, kde: a['kde_x_' + q] ? { x: Array.from(a['kde_x_' + q]), y: Array.from(a['kde_y_' + q]), h: p.kde_h } : null } : { n: 0 }; });
      return out; } };
})();
"""


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _need_node():
    if not shutil.which("node"):
        raise unittest.SkipTest("node is not installed")


def _node(args, timeout=600, heavy=False):
    cmd = [shutil.which("node")] + args
    return subprocess.run(TW._heavy(cmd) if heavy else cmd, capture_output=True, text=True,
                          timeout=timeout, cwd=_REPO)


def _digests(folder):
    out = {}
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            p = os.path.join(base, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, folder)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def _generate(layout, script, inputs, page):
    """The bytes of a frame by its own generator, its data copied from BUILT."""
    out = _tmpdir("frame")
    for rel in inputs:
        os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
        shutil.copy(os.path.join(BUILT, layout, rel), os.path.join(out, rel))
    r = subprocess.run([sys.executable, os.path.join(FRAMES, script), out], capture_output=True,
                       text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 0, r.stderr[-2000:]
    with open(os.path.join(out, page), "rb") as f:
        return f.read()


# ------------------------------------------------------------------ T96a
def test_t96a_build():
    before = _digests(FRAMES)
    two = [("proc", "processing/gen_proc.py", ["data/proc_data.json"], "Processing.dc.html"),
           ("emb", "embeddings/gen_emb.py", ["data/emb_data.json"], "Embeddings.dc.html")]
    have = [t for t in two if all(os.path.isfile(os.path.join(BUILT, t[0], x)) for x in t[2])]
    frames = [_generate(*t) for t in have]
    d, pages = _tmpdir("pages"), {}
    for k in BP.LAYOUTS:
        t = pages[k] = BP.build(k)
        assert t == BP.build(k), "%s: two builds differ" % k
        assert ".dc.html" not in t and "@illustrative" not in t and "googleapis" not in t, k
        assert t.count('href="#/"') == 1 and "KIT_HOST.layout(kitLayout0(kit), kit)" in t, k
        for name in ("KIT_DATA", "KIT_PROJECT"):
            assert re.findall(r"^var %s = (.*)$" % name, t, re.M) == [
                "KIT_HOST.%s;" % name[4:].lower()], (k, name)
        others = {u for u in re.findall(r"https?://([^\s\"'<>)/]+)", t)} - {"www.w3.org", "doi.org"}
        assert not others, (k, others)      # a namespace, and the literature's links
        for f in BP.LAYOUTS[k].files:       # the layout's own code is in the page as it is in the frame
            with open(os.path.join(FRAMES, f), encoding="utf8") as fh:
                src = BP.kit_build.strip_module(BP.strip(fh.read(), f))
            for name, to in BP.routes().items():
                src = src.replace(name, to)
            assert src in t, (k, f)
        with open(os.path.join(d, k + ".html"), "w", encoding="utf8") as fh:
            fh.write(t)
    # Processing's page without the generated recordings; a page's own tours, when it has them
    assert "function prepCore()" not in pages["processing"]
    own = os.path.join(d, "own", "embeddings")
    for k in BP.LAYOUTS:                    # every layout that has its sources, but for these tours
        if os.path.isdir(os.path.join(BP.HERE, k)):
            shutil.copytree(os.path.join(BP.HERE, k), os.path.join(d, "own", k))
    os.makedirs(own, exist_ok=True)
    with open(BP.tours_of("embeddings"), encoding="utf8") as fh:
        tours = json.load(fh)
    mark = "a tour of the page's own"
    one = json.loads(json.dumps(tours))
    first = (one["tours"] if isinstance(one, dict) else one)[0]
    key = next(k for k in ("title", "name") if k in first)
    first[key] = mark
    with open(os.path.join(own, "tours.json"), "w") as fh:
        json.dump(one, fh)
    with mock.patch.object(BP, "HERE", os.path.dirname(own)):
        assert mark in BP.build("embeddings")
        assert all(BP.build(k) == pages[k] for k in BP.LAYOUTS if k != "embeddings")
    assert mark not in pages["embeddings"]
    names = json.load(open(os.path.join(FRAMES, "shared", "names.json")))
    assert all('"file":"#/%s"' % e["id"] in pages["processing"] for e in names["layouts"])
    if shutil.which("node"):                # the scripts compile with the host's name in their scope, and need it
        r = _node(["--input-type=module", "-e", """
import { readFileSync } from 'node:fs'; import { parsePage } from '%s/runtime.js';
for (const k of process.argv.slice(1)) { const s = parsePage(readFileSync('%s/' + k + '.html', 'utf8')).script;
  let told = 0; const H = { data: {}, project: {}, colors: function (K) { told += Object.keys(K.palettes).length; } };
  const C = new Function('DCLogic', 'KIT_HOST', s + '\\nreturn Component;')(class {}, H);
  let bare = null; try { new Function('DCLogic', s)(class {}); } catch (e) { bare = e.name; }
  console.log(k, typeof C, told, bare); }""" % (WEB, d)] + list(BP.LAYOUTS))
        assert r.returncode == 0, r.stderr[-2000:]
        assert r.stdout.split("\n")[:-1] == ["%s function 4 ReferenceError" % k for k in BP.LAYOUTS]
    # a link that opens a view (block G0, point 1): each becomes that view's address, one that names no view is refused
    links = ' '.join('href="%s%s"' % (e["file"], v) for e in names["layouts"] for v in ("", "#settings", "#results"))
    want = ' '.join('href="#/%s%s"' % (e["id"], v) for e in names["layouts"] for v in ("", "/settings", "/results"))
    assert BP.readdress(links + ' href="Main.dc.html"', "f") == want + ' href="#/"'
    for bad in ("Processing.dc.html#result", "Processing.dc.html#", "Main.dc.html#results", "Other.dc.html"):
        try:
            BP.readdress("a %s b" % bad, "f")
        except AssertionError:
            continue
        raise AssertionError("accepted %r" % bad)
    # an illustrative part goes, an unpaired mark is refused
    cut = "a\n  // @illustrative the generator\n  x();\n  // @end\nb\n"
    assert BP.strip(cut, "f") == "a\nb\n"
    for bad in ("// @illustrative\nx\n", "x\n// @end\n"):
        try:
            BP.strip(bad, "f")
        except AssertionError:
            continue
        raise AssertionError("accepted %r" % bad)
    # --check: equal after a build; a kit file that moved fails it
    src, out = os.path.join(d, "src", "processing"), os.path.join(d, "out")
    os.makedirs(src)
    os.makedirs(out)
    with open(os.path.join(src, "adapt.js"), "w") as fh:
        fh.write(PROOF)
    real = BP.kit_build.read
    with mock.patch.object(BP, "HERE", os.path.dirname(src)), mock.patch.object(BP, "PAGES", out), \
            mock.patch("builtins.print"):
        assert BP.ready() == ["processing"]
        assert BP.main(["--check"]) == 1 and BP.main([]) == 0 and BP.main(["--check"]) == 0
        with mock.patch.object(BP.kit_build, "read", lambda p: real(p) + (
                "\n" if p.endswith("kit_core.js") else "")):
            assert BP.main(["--check"]) == 1
        with mock.patch.object(BP.kit_build, "kit_commit", lambda: "another"):
            assert BP.main(["--check"]) == 1
        with mock.patch("sys.stderr"):
            assert BP.main(["embeddings"]) == 2 and BP.main(["nothing"]) == 2
    assert BP.main(["--check"]) == 0        # the committed pages, as many as there are
    assert _digests(FRAMES) == before, "a build changed the frames' files"
    again = [_generate(*t) for t in have]
    assert frames == again, "a build changed what a frame's generator gives"
    print("[T96a] 4 pages of %s bytes; %d frames' files unchanged; generators run before and after, "
          "byte for byte: %s" % ([len(p) for p in pages.values()], len(before),
                                 ", ".join(t[3] for t in have) or "none (no data under %s)" % BUILT))


# ------------------------------------------------------------------ T96b
def _lines(r, what):
    good = [ln for ln in r.stdout.splitlines() if ln.startswith("PASS ")]
    bad = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL ")]
    assert r.returncode == 0 and good and not bad, "%s: exit %d\n%s\n%s" % (
        what, r.returncode, "\n".join(bad or r.stdout.splitlines()[-20:]), r.stderr[-3000:])
    for ln in good:
        print("    " + ln)
    return len(good)


def test_t96b_node():
    _need_node()
    n = {f: _lines(_node([os.path.join(TESTS, f)]), f) for f in ("host.test.mjs", "figures.test.mjs")}
    data = os.path.join(BUILT, "kit", "data", "demo_data.json")
    if not os.path.isfile(data):
        print("[T96b] %s; the kit's demo NOT checked: no %s" % (n, data))
        return
    out = _tmpdir("demo")
    os.makedirs(os.path.join(out, "data"))
    shutil.copy(data, os.path.join(out, "data"))
    subprocess.run([sys.executable, os.path.join(KIT, "demo", "gen_demo.py"), out], check=True,
                   stdout=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    r = _node([os.path.join(KIT, "demo", "demo_check.js"), os.path.join(out, "KitDemo.dc.html")],
              heavy=True)
    assert r.returncode == 0 and re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-2000:]
    print("[T96b] %s; the kit's demo: %s" % (n, r.stdout.strip().splitlines()[-1]))


# ------------------------------------------------------------------ T96c
def _app(tag, web_root=None):
    from sbitool.tests import test_smoke_tool_server_project as TS
    prj = TS._project(tag)
    return TS, prj, TS._open(prj)


def test_t96c_rows():
    _need_node()
    page = {"processing": "proc/Processing.dc.html",
            "diagnostics": "diag/Diagnostics.dc.html", "inference": "post/Posteriors.dc.html",
            "embeddings": "emb/Embeddings.dc.html"}
    missing = [p for p in page.values() if not os.path.isfile(os.path.join(BUILT, p))]
    if missing:
        raise unittest.SkipTest("the built frames are not under %s: %s" % (BUILT, missing))
    r = _node([os.path.join(_HERE, "frames_params.js"), BUILT], heavy=True)
    assert r.returncode == 0, r.stderr[-2000:]
    got, declared, listed = json.loads(r.stdout), [], []
    text = json.dumps(got)
    for sec in T.SECTIONS:
        for q in T.params_for_kit(sec):
            assert q["id"] != q["key"], q["key"]        # every row has its id (block 96b, E-a)
            (declared if '"%s"' % q["key"] in text else listed).append(q["id"])
    # the eight of blocks 98 and 101 until their frames declare them
    assert set(listed) <= LATER and len(declared) + len(listed) == len(T.KEYS) == 66, listed
    TS, prj, c = _app("t96c")
    b = c.call("config", "set_value", 400, key="embeddings.witness.level", value=95)
    assert b["problem"]["key"] == "embeddings.witness.level" and T.stored(prj) == {}, b
    print("[T96c] 66 rows: %d declared by a frame, %d not yet (%s)" % (
        len(declared), len(listed), ", ".join(listed)))


# ------------------------------------------------------------------ T96e
def test_t96e_record():
    """records.js against the server's three forms, over a real socket."""
    _need_node()
    from sbitool.tests import test_smoke_tool_server_project as TS
    prj, rng = TS._project("t96e"), np.random.default_rng(SEED)
    x = rng.standard_normal((40, 300))
    x[3, 7], x[0, 0] = np.nan, np.nan
    arrays = {"x": x, "small": np.array([1.5, np.nan, -2.0]), "f4": rng.standard_normal((3, 50)).astype(np.float32),
              "i8": np.arange(130, dtype=np.int64) * 2 ** 44, "b1": rng.random((10, 20)) < 0.5,
              "tiny": np.array([[1, 2], [3, 4]], dtype=np.int64)}
    TS._write(prj, "embeddings", TS.SUBJ, "load", arrays=arrays, summary={"n": 1})
    c = TS._open(prj, cls=TS.Socket)
    how = c.call("embeddings", "read", subject=TS.SUBJ, step="load")["arrays"]
    forms = {k: "list" if isinstance(v, list) else "ref" if "__array_ref__" in v else "b64"
             for k, v in how.items()}
    assert forms == {"x": "ref", "small": "list", "f4": "b64", "i8": "b64", "b1": "b64",
                     "tiny": "list"}, forms
    try:
        r = _node(["--input-type=module", "-e", """
globalThis.sessionStorage = { getItem: function () { return '%s'; } };
const real = fetch; let asked = 0; globalThis.fetch = function (p, o) { if (p.indexOf('/api/array') === 0) asked++; return real('http://127.0.0.1:%d' + p, o); };
const api = await import('%s/api.js'), R = await import('%s/host/records.js');
const cache = new R.ArrayCache(api), o = { api: api, cache: cache, engine: 'embeddings', layout: 'embeddings', subject: '%s', step: 'load' };
const none = await R.readRecord(Object.assign({ names: null }, o)), all = await R.readRecord(Object.assign({ names: ['x'] }, o));
await R.readRecord(Object.assign({ names: 'all' }, o));
const out = { waiting: Object.keys(none.waiting), without: Object.keys(none.arrays).sort(), asked: asked, kept: cache.bytes, a: {} };
Object.keys(all.arrays).forEach(function (n) { const a = all.arrays[n]; out.a[n] = [a.constructor.name, a.shape, Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('hex')]; });
const row = R.rows(all.arrays.x)[2], col = R.cols(all.arrays.x)[5];
out.view = [row.buffer === all.arrays.x.buffer, row.length, row[5] === col[2], col.length];
console.log(JSON.stringify(out));""" % (TS.TOKEN, c.port, WEB, WEB, TS.SUBJ)])
    finally:
        c.close()
    assert r.returncode == 0, r.stderr[-3000:]
    got = json.loads(r.stdout)
    assert got["waiting"] == ["x"] and "x" not in got["without"] and len(got["without"]) == 5, got["waiting"]
    assert got["asked"] == 1 and got["kept"] == x.nbytes, (got["asked"], got["kept"])
    assert got["view"] == [True, 300, True, 40]
    cls = {"x": ("Float64Array", "<f8"), "small": ("Float64Array", "<f8"), "f4": ("Float32Array", "<f4"),
           "i8": ("Float64Array", "<f8"), "b1": ("Uint8Array", "|u1"), "tiny": ("Float64Array", "<f8")}
    for n, a in arrays.items():
        kind, shape, hexed = got["a"][n]
        assert kind == cls[n][0] and shape == list(a.shape), (n, kind, shape)
        assert np.array_equal(np.frombuffer(bytes.fromhex(hexed), dtype=cls[n][1]),
                              a.astype(cls[n][1]).ravel(), equal_nan=a.dtype.kind == "f"), n
        if n in ("x", "f4", "b1"):
            assert hexed == a.astype(cls[n][1]).tobytes().hex(), n
    print("[T96e] %s; the reference asked for once and kept; rows are views" % forms)


# ------------------------------------------------------------------ T96j
def _no_generator(page):
    """The page holds no name of the frame's generators: the list `gone` of proc_check.js, section
    (3), read from there, over the whole page but proc_core.js (the ports: it has a blockOf and a
    voltageSpan of its own, which the page never calls), and that check's pattern over the layout."""
    with open(os.path.join(FRAMES, "processing", "proc_check.js"), encoding="utf8") as f:
        check = f.read()
    gone = re.findall(r"'(\w+)'", re.search(r"const gone = \[(.*?)\]", check).group(1))
    assert len(gone) > 20 and {"recOf", "columnsSim", "statsAll", "jobSim"} <= set(gone), gone
    with open(os.path.join(FRAMES, "processing", "proc_core.js"), encoding="utf8") as f:
        core = BP.kit_build.strip_module(BP.strip(f.read(), "proc_core.js"))
    assert page.count(core) == 1
    rest = page.replace(core, "")
    left = [n for n in gone if re.search(r"\b%s\b\s*\(" % n, rest)]
    assert not left and "function prepCore" not in page and "__memo['rec:" not in page, left
    with open(os.path.join(FRAMES, "processing", "proc_layout.js"), encoding="utf8") as f:
        layout = BP.strip(f.read(), "proc_layout.js")
    bad = re.findall(r"@illustrative|\bPc\b|\bSIM\b|\bBK\b|voltageSpan\(|(?<!\bC)\.recording\(|"
                     r"\bD\.(?:recordings|meta|bank|fs|grid_width|pitch_um)\b", layout)
    assert not bad, bad
    return gone


def _site(adapt):
    """A copy of the web folder whose only page of a frame is Processing's, with this adapter.
    Nothing that generates a recording is left in it (_no_generator)."""
    root = os.path.join(_tmpdir("site"), "web")
    shutil.copytree(WEB, root, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    for k in BP.LAYOUTS:
        if os.path.exists(os.path.join(root, "pages", k + ".dc.html")):
            os.remove(os.path.join(root, "pages", k + ".dc.html"))
    page = BP.build("processing", adapt)
    _no_generator(page)
    with open(os.path.join(root, "pages", "processing.dc.html"), "w", encoding="utf8") as f:
        f.write(page)
    return root


def _drive(root, detections=4):
    """host_check.mjs over a real server; (what it saw, the project's folder)."""
    from sbitool import workbench as WB
    from sbitool.tests import test_smoke_tool_processing as TP
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    keep = os.environ.get("SBITOOL_KITHOST_KEEP")
    work, top = _tmpdir("kithost"), _tmpdir("projects")
    shots = keep or os.path.join(work, "shots")
    for d in (shots, os.path.join(work, "profile"), os.path.join(work, "hold")):
        os.makedirs(d, exist_ok=True)
    out, n, real = os.path.join(shots, "observed.json"), [0], WB.Workbench.detect

    def held(*a, **k):
        fail = os.path.join(work, "hold", "fail")
        if os.path.exists(fail):
            os.remove(fail)
            raise RuntimeError("the detection fails, as the driver asked")
        n[0] += 1
        if n[0] <= detections:
            i, end = n[0], time.time() + WAIT_S
            with open(os.path.join(work, "hold", "inside-%d" % i), "w"):
                pass
            while not os.path.exists(os.path.join(work, "hold", "go-%d" % i)):
                assert time.time() < end, "the driver never let detection %d end" % i
                time.sleep(0.02)
        return real(*a, **k)
    app = S.create_app({}, TOKEN, web_root=root)
    server, base = S.serve(app, "127.0.0.1", 0)
    t = threading.Thread(target=server.serve_forever)
    t.start()
    audit = os.path.join(_REPO, "docs", "tool", "prototype", "render", "audit.js")
    cfg = {"base": base, "token": TOKEN, "outdir": shots, "out": out, "chrome": TW._chrome(),
           "userDataDir": os.path.join(work, "profile"), "puppeteerDir": TW._puppeteer_dir(),
           "top": top, "recordings": TP._data(), "sourceOptions": TP.RAW_OPT,
           "settings": TP.SETTINGS, "hold": os.path.join(work, "hold"),
           "audit": audit if os.path.isfile(audit) else None}
    with open(os.path.join(_tmpdir("bank"), "shard_000.json"), "w") as f:
        json.dump(BANK, f)
    cfg["bank"] = os.path.dirname(f.name)
    path = os.path.join(work, "config.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    try:
        with mock.patch.object(WB.Workbench, "detect", held), mock.patch.object(S, "B64_MAX", 1000):
            r = subprocess.run(TW._heavy([shutil.which("node"),
                                          os.path.join(TESTS, "host_check.mjs"), path]),
                               capture_output=True, text=True, timeout=BROWSER_TIMEOUT_S)
    finally:
        for i in range(1, detections + 1):
            open(os.path.join(work, "hold", "go-%d" % i), "w").close()
        app.extensions["sbitool"].desk.stop()
        server.shutdown()
        server.server_close()
        t.join(30)
    assert os.path.exists(out), "the driver wrote nothing: %s" % r.stderr[-3000:]
    with open(out) as f:
        obs = json.load(f)
    assert r.returncode == 0 and "error" not in obs, "%s\nconsole: %s\n%s" % (
        obs.get("error"), obs["console"][-8:], obs.get("appErrors"))
    left = TW._leftovers(os.path.join(work, "profile"))
    assert not left, left
    return obs, os.path.join(top, "prj"), base


def _as_own(q, what):
    """A run the page did not start is shown as one it did: no notice, no Problem (H10)."""
    assert q["cancel"] and q["button"] == "Cancel" and q["mine"] == 0 and not q["notice"] \
        and q["det"] == "kt-bdci run", (what, q)
    assert not [p for p in q["problems"] if p[0] == "A run is in progress"], (what, q["problems"])
    assert q["other"]["of"] == {"step": "det", "subj": RAW, "action": None} \
        and q["running"] == {"step": "det", "action": None, "subject": RAW, "own": False} and q["other"]["elapsed"] > 0, (what, q)


def test_t96j_browser():
    _need_node()
    if not TW._chrome():
        raise unittest.SkipTest("no Chrome or Chromium found (set SBITOOL_CHROME)")
    if not TW._puppeteer_dir():
        raise unittest.SkipTest("puppeteer-core not found (SBITOOL_WEB_NODE_MODULES)")
    from sbitool.tests import test_smoke_tool_processing as TP
    TP._need(True)
    from sbitool import project as P
    obs, folder, base = _drive(_site(PROOF))
    s, prj = obs["steps"], P.open(folder)
    # the shell: no project, a project made, a layout without a recording or without a page
    assert s["front"]["hash"] == "#/" and s["front"]["at"] == "No project is open" \
        and s["front"]["links"] == 0 and s["front"]["refused"], s["front"]
    names = json.load(open(os.path.join(WEB, "shared", "names.json")))["layouts"]
    assert s["created"] == {"title": "prj", "at": folder, "links": ["#/" + e["id"] for e in names]}
    assert s["noRecording"] == "No recording: this project lists no recording"
    assert s["later"] == "This layout comes with a later block"
    # the page's state is the server's
    o = s["opened"]
    assert o["subjects"] == [{"id": "batch1/" + n, "name": n, "batch": "batch1"} for n in
                             ("rec_A", "rec_B")] and not o["bar"], o["subjects"]
    assert o["values"]["processing.extraction.n_subsets"] == 2 == o["params"]["n_subsets"]
    assert o["params"]["mfr_max_hz"] == 0 and o["n_subsets"]["range"] == [1, 16], o["n_subsets"]
    with open(os.path.join(FRAMES, "processing", "proc_layout.js"), encoding="utf8") as f:
        frame = f.read()
    later = [q for q in T.params_for_kit("processing") if "'%s'" % q["key"] not in frame]
    assert {q["id"] for q in later} <= LATER and o["listed"] == [], (later, o["listed"])
    assert o["errors"] == [] and o["unlisted"] == [q["id"] for q in later], (o["errors"], o["unlisted"])
    told = [m["text"] for m in obs["console"] if m["type"] == "info" and "no control for" in m["text"]]
    assert bool(told) == bool(later) and all(t.count("[sbitool] processing") == 1 for t in told), told
    assert "#/" in o["links"] and not [x for x in o["links"] if ".html" in x], o["links"]
    # a parameter goes through set_value; a refused one is back in its row with the server's line
    assert s["stored"]["processing.extraction.detection.detect_threshold"] == 6
    assert "processing.bursts.max_begin_isi_s" not in s["stored"]
    assert s["refused"]["value"] == "0.17" and s["refused"]["err"] and s["refused"]["focus"], s["refused"]
    # the run, seen again after a reload
    assert (s["running"]["steps"]["filt"], s["running"]["steps"]["det"]) == ("done", None)
    assert s["running"]["run"] == 3, s["running"]
    q = s["reloaded"]
    assert q["states"]["ref"] == "done" and q["states"]["det"] is None, q
    _as_own(q, "at opening")
    # ... then cancelled from the page loaded again: the server's line, nothing recorded; Run is there again
    q = s["again"]
    _as_own(q, "at opening, to be cancelled")
    assert "SpikeInterface's detection is one call" in q["line"], q["line"]
    assert not q["after"]["cancel"] and q["after"]["button"] == "Run again" and q["after"]["other"] is None, q
    # a run of another tab, seen by this page, its records on this page when it has ended
    q = s["second"]
    _as_own(q, "from another tab")
    q = q["after"]
    assert not q["cancel"] and q["other"] is None and q["mine"] == 0 and q["status"] == "8 of 8", q
    assert q["digests"] == q["records"] and len(q["records"]) == 8, q
    # opened with every step done: each filled, all counted (H13)
    q = s["loaded"]
    assert set(q["states"].values()) == {"done"} and q["status"] == "8 of 8" and [x[0] for x in q["steps"]] == list(TP.ORDER) \
        and all(x[1:] == ["kt-bdci done", "Done"] for x in q["steps"]), q
    # the view: the records' at opening (G0-2), then the address's; an address is written in place, and followed (G0-1)
    assert (s["openedIn"]["hash"], s["openedIn"]["view"]) == ("#/processing", "settings"), s["openedIn"]
    assert (s["reloadedIn"]["hash"], s["reloadedIn"]["view"]) == ("#/processing", "results"), s["reloadedIn"]
    assert (s["againIn"]["hash"], s["againIn"]["view"]) == ("#/processing/settings", "settings"), s["againIn"]
    x = s["address"]
    for k in ("settings", "results", "byHand", "back"):
        v = "results" if k == "results" else "settings"
        assert (x[k]["hash"], x[k]["view"]) == ("#/processing/" + v, v), (k, x[k])
    assert x["results"]["entries"] == x["settings"]["entries"] and x["byHand"]["same"], x
    assert (x["unknown"]["hash"], x["unknown"]["view"], x["unknown"]["line"], x["unknown"]["errors"]) == (
        "#/processing/nothing", "results", None, 0), x["unknown"]
    # a stage's run (G0-3): its button, the lock, a step that fails
    assert s["running"]["stage"]["main"] == "Cancel" and "Computing" in s["running"]["stage"]["state"], s["running"]
    q = s["between"]
    assert q["pre"]["main"] == "Open the results" and not q["an"]["locked"] and q["an"]["main"] == "Run analysis", q
    q = s["failed"]
    assert (q["states"]["det"], q["states"]["win"], q["status"]) == ("stale", "stale", "2 of 8") and q["stage"]["main"] == "Run again" \
        and [x[1] for x in q["steps"][:4]] == ["kt-bdci done", "kt-bdci done", "kt-bdci warn", "kt-bdci stale"] \
        and "as the driver asked" in q["stage"]["state"] and q["an"]["locked"], q
    # the user's own values: marked, taken back one by one, a default that does not fit refused in its row
    o = s["own"]
    assert not o["before"]["button"] and o["before"]["dot"] == "kt-bdd", o["before"]
    assert o["set"]["button"] and "Your own value" in o["set"]["title"] and o["set"]["dot"] == "kt-bdd on", o["set"]
    assert o["refused"]["value"] == "0.6" and o["refused"]["button"] and o["refused"]["err"], o["refused"]
    assert "equal to the default" in o["equal"]["title"] and o["equal"]["button"] and o["equal"]["value"] == "0.3"
    assert not o["after"]["button"] and o["after"]["dot"] == "kt-bdd" and o["after"]["value"] == "0.3"
    assert s["found"]["det"] == "done"
    # the engine's refusal as the kit's Problem
    p = [x for x in s["problem"]["list"] if x["severity"] == "refuse"]
    assert s["problem"]["runDisabled"] is True and len(p) == 1 and p[0]["cause"] == "n_subsets" \
        and p[0]["name"] in s["problem"]["text"] and p[0]["line"] in s["problem"]["text"], s["problem"]
    # the arrays on the page are the records'
    assert set(s["done"].values()) == {"done"} and len(s["done"]) == 8, s["done"]
    win, rates = R.read(prj, "processing", RAW, "win"), R.read(prj, "processing", RAW, "rates")
    a = s["arrays"]
    assert a["traces"] == [x.astype("<f4").tobytes().hex() for x in win["arrays"]["traces"]]
    for i, e in enumerate(rates["arrays"]["electrodes"]):
        w = rates["arrays"]["isi_cv"][i]
        assert a["rate"][str(e)]["rate"] == rates["arrays"]["rate_hz"][i]
        assert a["rate"][str(e)]["cv"] == (None if np.isnan(w) else w)
    bu = R.read(prj, "processing", RAW, "bursts")["arrays"]
    assert [q for e in bu["electrodes"] for q in a["bursts"][str(e)]] == bu["burst_times"].tolist()
    assert a["edges"] == R.read(prj, "processing", RAW, "hist")["arrays"]["edges_rate_hz"].tolist()
    assert a["cached"] > 0
    # Cancel: the server's line, nothing recorded
    assert "SpikeInterface's detection is one call" in s["cancelled"]["line"], s["cancelled"]
    assert s["cancelled"]["det"] is None and s["cancelled"]["after"]["det"] == "stale"
    # kept between pages and with the project
    assert s["kept"]["settings"]["explanations"] is True and s["kept"]["view"] == "activity", s["kept"]
    assert s["kept"]["states"]["a"] == 1 and s["kept"]["states"]["b"] == 3, s["kept"]
    # live data: the engine's own view for the span and the width on the page; another layout's way to a record
    from sbitool import processing as PR
    v = s["live"]
    everyone = [int(e) for e in win["arrays"]["electrodes"]]
    for k, span in (("first", (0, 4)), ("after", (1, 3))):
        q = v[k]["args"]        # all eight electrodes, chosen on the page; the plot's own columns
        assert (q["t0"], q["t1"]) == span and q["n_px"] == int(v[k]["size"]["w"] - 68) and \
            q["electrodes"] == everyone and q["stage"] == "filtered" and \
            v[k]["problem"] is None and not v[k]["waiting"], v[k]["args"]
        w = PR.view(prj, RAW, *span, q["n_px"], stage="filtered")
        assert v[k]["shape"] == list(w["min"].shape) and v[k]["unit"] == w["unit"] and all(
            v[k][x] == w[x].astype("<f4").tobytes().hex() for x in ("min", "max")), k
        assert v[k]["hits"] == ["e%d" % e for e in everyone], v[k]["hits"]      # drawn from it
    det = R.read(prj, "processing", RAW, "det")
    T_s = det["summary"]["T_rec_s"]
    t = det["arrays"]["samples"] / det["summary"]["fs_hz"]
    n = int(np.ceil(T_s / 0.25))
    assert v["first"]["activity"] == np.bincount(np.minimum((t / 0.25).astype(int), n - 1), minlength=n).tolist()
    assert sorted(v["first"]["digests"]) == sorted(TP.ORDER)        # those of the records: s["second"]
    assert v["busy"]["problem"]["name"] == "A run is in progress" and \
        [v["busy"][k] for k in ("args", "min")] == [v["first"][k] for k in ("args", "min")], v["busy"]["problem"]
    c = dict(PR.compliance(prj, RAW), label="bank_A")
    assert v["first"]["compliance"] == c and c["state"] == "known" and c["ok"], v["first"]["compliance"]
    assert v["first"]["det"]["samples"] == R.read(prj, "processing", RAW, "det")["arrays"]["samples"].size \
        and v["first"]["det"]["waiting"] == [], v["first"]["det"]
    # the export's pictures are the bytes the export stored
    x = s["export"]
    assert x["state"] == "done" and x["r"]["missing"] == [] and x["problems"] == [], x
    assert set(x["panels"]) == {"processing"} and x["r"]["sent"] == len(x["figures"]) == len(x["sent"])
    stored = {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in x["files"]
              if f.endswith(".png")}
    if os.environ.get("SBITOOL_KITHOST_KEEP"):
        for f in stored:
            shutil.copy(f, os.path.join(os.environ["SBITOOL_KITHOST_KEEP"], "export_" + os.path.basename(f)))
    # rec_B has no result: no figure of it is asked for
    assert sorted(stored.values()) == sorted(v["sha"] for v in x["sent"].values()), stored
    for name, v in x["sent"].items():
        assert v["w"] == 1920 and v["h"] >= 1200 and v["colours"] > 20 and v["clear"] == 0, (name, v)
        for k, dg in v["drawn"].items():
            assert dg == R.digest(prj, "processing", RAW, k.split(":")[1]), (name, k)
    assert x["told"] == list(range(len(x["figures"]) + 1))
    # a picture is the page's own drawing, pixel for pixel, its legend under it
    d = s["sameDrawing"]
    assert d["picture"]["w"] == d["page"][0] and d["picture"]["h"] == d["page"][1] and \
        d["bytes"] > 0 and d["differ"] == 0 and d["legend"] == ["8 analysed"], d
    # palettes, sizes
    assert ["pal-" + n["name"].split("_")[1] == n["html"] for n in s["looks"]] == [True] * 6, s["looks"]
    high = [(n["name"], f) for n in s["looks"] for f in n["findings"] or [] if f["severity"] == "high"]
    # the server away; another project; a wrong key
    assert s["offline"]["notice"] == "The server does not answer" and s["offline"]["drawn"] \
        and "The server does not answer" in s["offline"]["problems"], s["offline"]
    assert s["other"] == {"line": "Another project was opened in another tab", "act": "Show it",
                          "recent": ["prj"]}, s["other"]
    assert "open the address printed in the terminal" in s["key"], s["key"]
    # the kit's own checks of its host's side and of what pages need, on this page with these values
    rec, page = os.path.join(_tmpdir("recorded"), "recorded.json"), os.path.join(_tmpdir("built"), "page.html")
    with open(rec, "w") as f:
        json.dump(s["recorded"], f)
    with open(page, "w", encoding="utf8") as f:
        f.write(BP.build("processing", PROOF))
    r = _node([os.path.join(TESTS, "host_kit_check.mjs"), page, rec, os.path.join(KIT, "kit_check.js")])
    assert r.returncode == 0 and re.search(r"ALL PASS (\d+) of \1 checks", r.stdout), r.stdout[-3000:] + r.stderr[-2000:]
    said = re.search(r"host (\d+), pageNeeds (\d+), views (\d+)", r.stdout)      # G0-8
    assert said and int(said.group(3)) > 500, r.stdout[-600:]
    print("[T96j] kit_check on the built page: %s" % "; ".join(r.stdout.strip().splitlines()[-2:]))
    # no other host, no error of the page
    away = {q["url"] for q in obs["requests"] if not q["url"].startswith((base, "data:", "blob:"))}
    assert not away, away
    calls = [q for q in obs["requests"] if "/api/call/" in q["url"]]
    assert calls and all(q["epoch"] for q in calls)
    q = obs["unexpected"]       # beside the answers that the driver provokes and names
    assert q == {"errors": [], "unused": []}, (q["errors"][:5], q["unused"])
    assert not [e for e in obs["appErrors"] or []], obs["appErrors"]
    print("[T96j] %d pictures of the page; %d figures exported; audit: %d findings, high: %s" % (
        len(obs["shots"]), len(stored), sum(len(n["findings"] or []) for n in s["looks"]), high))


# ------------------------------------------------------------------ T96k
def _view(*args):
    p = subprocess.Popen([sys.executable, "-m", "sbitool", "view", "--no-browser"] + list(args),
                         cwd=_REPO, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    line = p.stdout.readline()
    m = re.fullmatch(r"sbitool view: http://127\.0\.0\.1:(\d+)/\?token=(\S+)\n", line)
    assert m, (line, p.stderr.read() if p.poll() is not None else "")
    return p, int(m.group(1)), m.group(2)


def _end(p):
    if os.name == "nt":                     # no SIGINT to another process there; what it said is read all the same
        p.kill()
    else:
        p.send_signal(signal.SIGINT)
    try:
        said = p.communicate(timeout=30)[1]         # without the lines of the requests answered
        return "".join(ln for ln in said.splitlines(True) if ln.startswith("sbitool"))
    finally:
        if p.poll() is None:
            p.kill()


def test_t96k_port():
    with socket.socket() as s:              # a port of this machine's, free now, in the default's place
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with mock.patch.object(S, "DEFAULT_PORT", port), socket.socket() as s:
        assert S._choose_port() == port
        s.bind(("127.0.0.1", port))
        s.listen(1)
        assert S._choose_port() not in (0, port)
    assert S.DEFAULT_PORT == 8765
    if not S._port_is_free(8765):
        raise unittest.SkipTest("port 8765 is taken on this machine: only the choice was checked")
    for _i in range(2):
        p, got, token = _view()
        h = http.client.HTTPConnection("127.0.0.1", got, timeout=30)
        h.request("GET", "/api/project", headers={"X-Sbitool-Token": token})
        assert h.getresponse().status == 200
        h.close()
        said = _end(p)
        assert got == 8765 and said == "", (got, said)
    p, got, _t = _view()
    q, other, _t = _view()
    z, free, _t = _view("--port", "0")
    try:
        assert got == 8765 and other == 8766 and free not in (8765, 8766), (got, other, free)
    finally:
        said = [_end(x) for x in (p, q, z)]
    assert said == ["", "sbitool view: port 8765 is taken; the browser's saved choices are those of "
                    "port 8766\n", ""], said
    print("[T96k] 8765 at two starts; taken: 8766, said; --port 0: %d, nothing said" % free)


CHECKS = [(k, v) for k, v in list(globals().items()) if k.startswith("test_t96")]


def main():
    rows, bad, t0, only = [], 0, time.time(), set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-4000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-4000:], time.time() - t1))
    finally:
        for d in _TMP:
            shutil.rmtree(d, ignore_errors=True)
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
