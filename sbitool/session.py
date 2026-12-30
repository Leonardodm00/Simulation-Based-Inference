"""Block 49: the session engine (specs/SPEC.md sec. 2.9 and block 49;
D-189, D-190).

CONTRACT (wave A of S6): the names, signatures and RESULT_KEYS below are
fixed by specs/SPEC.md; the bodies are block 49's. Everything the viewer
computes, with plain data in and out: no server, no browser. Nothing is
estimated here that another block estimates (the subregions, traces and
windows are block 44's, the inference block 45's); the statistics are
counts on the spike times (numpy), the CV scipy.stats.variation (contract
amendment 1 of wave A).

Pure ASCII, LF only.
"""

import copy
import os
import shlex

import numpy as np

from sbitool import panels

RESULT_KEYS = ("n", "n_post", "seed", "batch_rows", "span", "excluded", "parameters", "coordinate",
               "gate", "windows", "files")
PARAMETER_KEYS = ("name", "unit", "bounds", "pooled", "windows_q50")
POOLED_KEYS = ("q05", "q50", "q95")
GATE_KEYS = ("alpha", "n_flagged", "share_flagged", "flag", "p")
WINDOW_KEYS = ("subregion", "window_idx", "t_start_s")
# the statistics' keys live in sbitool.panels since block 70; these names are its aliases
STAT_KEYS = panels.SPIKE_STAT_KEYS                  # block 49
BURST_STAT_KEYS = panels.BURST_STAT_KEYS            # block 64
SIGNAL_STAT_KEYS = panels.SIGNAL_STAT_KEYS          # block 60
CV_MIN_SPIKES = panels.CV_MIN_SPIKES
# block 49's amendment 2 (block 75, F1): the stages of block 71's record
_WINDOWS_STAGES = ("regions", "trace", "cut")


class SessionError(ValueError):
    """What a session refuses; the message says why."""


def _one_line(exc):
    return " ".join(str(exc).split())


def _refusals():
    """The refusals of blocks 41, 43, 44, 45 (and the sources'), which a
    session turns into SessionError."""
    from sbitool import _sources, bundle, infer, recordings, windows
    return (bundle.BundleError, recordings.RecordingError, windows.WindowsError,
            infer.InferRefused, _sources.SourceError)


def _jsonable(v):
    from sbitool import windows
    return windows._jsonable(v)


def _quiet(*_a, **_k):
    return None


def _torch_threads():
    """The number of torch threads of the CALLING thread: a limit set in one
    thread (threadpoolctl's, OpenMP's) does not hold in another, so it is read
    by the thread that samples. Read only; nothing here sets it."""
    import torch
    return int(torch.get_num_threads())


def _reporter(operation, stages, callback):
    """Block 71's record through a progress.Reporter, given to `callback`;
    progress.null() when callback is None (block 49's amendment 2)."""
    from sbitool import progress as PG
    if callback is None:
        return PG.null()
    if not callable(callback):
        raise SessionError("progress must be a callable or None, got %r" % (callback,))
    return PG.Reporter(operation, stages, callback=callback)


def _member_stages(M):
    """The stages of the operation "infer": "member k of M", k = 1..M."""
    return tuple("member %d of %d" % (k, M) for k in range(1, M + 1))


def model_of(bundle):
    """The model as `bundle` (a bundle.Bundle) holds it (SPEC block 76; a
    function of the bundle alone since block 88), JSON-serialisable:
    {"bundle": {path, name, sha256, schema, size_bytes}, "manifest",
    "card": {"header" (None when the card does not parse), "body" (its
    Markdown; the whole text when it does not parse)}, "evaluation":
    Bundle.sim_metrics() (evaluation/sim.json, the held-out evaluation),
    "training": Bundle.training() or None, "check": bundle.check(path)
    ([] when none), "software": {"manifest": the manifest's software
    record, "running": the versions running now, the same keys}}. The
    members are read from the file now: when the file has changed since
    the bundle was opened, a member that cannot be read is None and
    check() names the problem."""
    from sbitool import bundle as bundle_mod
    from sbitool import card as CARD
    from sbitool import infer as INF
    b = bundle
    man = b.manifest
    try:
        header, body = CARD.parse(b.card)
    except CARD.CardError:
        header, body = None, b.card
    problems = bundle_mod.check(b.path)
    reads = {}
    for key, fn in (("evaluation", b.sim_metrics), ("training", b.training)):
        try:
            reads[key] = fn()
        except bundle_mod.BundleError:
            reads[key] = None
    size = os.path.getsize(b.path) if os.path.isfile(b.path) else None
    out = {"bundle": {"path": b.path, "name": man["name"], "sha256": b.sha256,
                      "schema": man["schema"], "size_bytes": size},
           "manifest": copy.deepcopy(man),
           "card": {"header": header, "body": body},
           "evaluation": reads["evaluation"], "training": reads["training"],
           "check": list(problems),
           "software": {"manifest": copy.deepcopy(man["software"]),
                        "running": INF._software()}}
    return _jsonable(out)


class Session:
    """A bundle and a recording opened together (SPEC block 49)."""

    def __init__(self, bundle_path, recording_path, adapter, options=None):
        """Reads the bundle (block 41) and the recording (block 44's
        from_file route: the bundle's detection for raw voltage).
        SessionError for any refusal of blocks 41, 43, 44."""
        from sbitool import bundle as bundle_mod
        from sbitool import windows as WIN
        options = dict(options or {})
        # the options that are the bundle's, never the user's (block 49's detection; block
        # 65's preprocessing, D-190 (4)): one sentence, the name changed
        for key in ("detection", "preprocessing"):
            if key in options:
                raise SessionError("the option %s is refused: the %s is the bundle's (its "
                                   "extraction.%s), never the user's" % (key, key, key))
        try:
            try:
                b = bundle_mod.read(bundle_path)
            except OSError as exc:
                raise bundle_mod.BundleError("the bundle %s cannot be read: %s"
                                             % (bundle_path, exc))
            extraction = b.manifest.get("extraction")
            if extraction is None:
                raise WIN.WindowsError("the bundle has no extraction (null): it accepts windows "
                                       "only, not a recording")
            try:
                rec, applied = WIN._read_recording(recording_path, adapter, options,
                                                   extraction.get("detection"),
                                                   preprocessing=extraction.get("preprocessing"))
            except (OSError, TypeError) as exc:
                raise SessionError("the recording %s cannot be read with the adapter %r: %s"
                                   % (recording_path, adapter, _one_line(exc)))
            WIN.grid_of(rec, extraction)     # the device must fit the bundle (block 44's Rule)
        except _refusals() as exc:
            raise SessionError(_one_line(exc)) from exc
        self._bundle = b
        self._extraction = extraction
        self._recording = rec
        self._detection_applied = applied
        # [block 65] the bundle's steps were applied exactly when the detection was (raw
        # voltage) and the key is not None (windows._read_recording's rule)
        pre = extraction.get("preprocessing")
        self._preprocessing_applied = (copy.deepcopy(pre)
                                       if applied is not None and pre is not None else None)
        self._fs = float(rec.fs_raw_hz)
        self._duration = float(rec.duration_s)
        self._ids = sorted(int(e) for e in rec.spikes)
        # spike times [s] = sample index / fs_raw_hz (sec. 2.7, "A recording")
        self._times = {e: np.asarray(rec.spikes[e], dtype=np.float64) / self._fs
                       for e in self._ids}
        # block 60: the noise level and the spikes' amplitudes (raw voltage), None otherwise
        self._signal = rec.signal
        self._W = int(b.manifest["W"])
        self._excluded = frozenset()
        self._dropped = frozenset()     # block E1: centres of the subregions discarded
        self._cache = {}
        # block 76: what reproduce() writes, and the inference kept (None until one is run)
        self._recording_path = os.path.abspath(recording_path)
        self._adapter = adapter
        self._options = copy.deepcopy(options)
        self._kept = None

    # ------------------------------------------------------------ helpers

    def _span(self, t0, t1):
        """(t0, t1) with the defaults 0 and duration_s; SessionError for a
        span outside [0, duration_s] or with t1 <= t0."""
        t0 = 0.0 if t0 is None else t0
        t1 = self._duration if t1 is None else t1
        for name, v in (("t0", t0), ("t1", t1)):
            if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer,
                                                                     np.floating)):
                raise SessionError("%s must be a number [s], got %r" % (name, v))
        t0, t1 = float(t0), float(t1)
        if not (np.isfinite(t0) and np.isfinite(t1)):
            raise SessionError("the span [%r, %r) is not finite" % (t0, t1))
        if not (0.0 <= t0 < t1 <= self._duration):
            raise SessionError("the span [%r, %r) s is not inside [0, %r] s with t0 < t1"
                               % (t0, t1, self._duration))
        return t0, t1

    def _in_span(self, e, t0, t1):
        t = self._times[e]
        return t[(t >= t0) & (t < t1)]

    def _fs_ifr(self):
        return self._traces()[1]

    def _subs(self):
        from sbitool import windows as WIN
        if "subs" not in self._cache:
            try:
                self._cache["subs"] = WIN.subregions(self._recording, self._extraction,
                                                     exclude=sorted(self._excluded),
                                                     drop=sorted(self._dropped))
            except _refusals() as exc:
                raise SessionError(_one_line(exc)) from exc
        return self._cache["subs"]

    def _traces(self):
        from sbitool import windows as WIN
        if "traces" not in self._cache:
            subs = self._subs()
            try:
                self._cache["traces"] = WIN.traces(self._recording, subs, self._extraction)
            except _refusals() as exc:
                raise SessionError(_one_line(exc)) from exc
        return self._cache["traces"]

    def _cut(self):
        """Block 44's cut of the whole recording's traces: (windows, ids)."""
        from sbitool import windows as WIN
        if "cut" not in self._cache:
            x, fs_ifr = self._traces()
            try:
                self._cache["cut"] = WIN.cut(x, self._W, fs_ifr)
            except _refusals() as exc:
                raise SessionError(_one_line(exc)) from exc
        return self._cache["cut"]

    def _selected(self, t0, t1):
        """(t0, t1, mask) of the cut's windows whose span lies inside
        [t0, t1]: t0 <= t_start_s and t_start_s + window_s <= t1."""
        t0, t1 = self._span(t0, t1)
        _w, ids = self._cut()
        window_s = self._W / self._fs_ifr()
        ts = ids["t_start_s"]
        return t0, t1, (ts >= t0) & (ts + window_s <= t1)

    # ------------------------------------------------------------ the API

    def describe(self):
        """{"bundle": {...}, "recording": {...}, "W": int, "window_s": float,
        "signal_unit": "uV" | "raw" | None, "detection_applied",
        "preprocessing_applied"} as SPEC block 49 lists them, with block 60's
        unit of the noise levels and amplitudes (None for spike trains) and
        block 65's two keys: the bundle's detection when the file was read as
        raw voltage, else None; a copy of the bundle's preprocessing steps
        when they were applied (raw voltage and the key not None), else None.
        JSON-serialisable."""
        from sbitool import card as CARD
        from sbitool.plotting import device
        man = self._bundle.manifest
        try:
            header = CARD.parse(self._bundle.card)[0]
        except CARD.CardError:
            header = None
        try:
            pos, unit = device.positions(self._recording)
        except device.FigureError as exc:
            raise SessionError(_one_line(exc)) from exc
        rec = self._recording
        electrodes = [{"id": e, "x": float(pos[e][0]), "y": float(pos[e][1]),
                       "n_spikes": int(self._times[e].size)} for e in self._ids]
        out = {"bundle": {"name": man["name"], "sha256": self._bundle.sha256,
                          "card_complete": bool(man["card_complete"]), "card": header,
                          "parameters": man["parameters"], "extraction": man["extraction"],
                          "sample": man["sample"], "gate": man["gate"]},
               "recording": {"name": rec.name, "duration_s": self._duration,
                             "fs_raw_hz": self._fs, "n_electrodes": len(self._ids),
                             "position_unit": unit, "electrodes": electrodes},
               "W": self._W, "window_s": self._W / self._fs_ifr(),
               "signal_unit": None if self._signal is None else self._signal["unit"],
               "detection_applied": copy.deepcopy(self._detection_applied),
               "preprocessing_applied": copy.deepcopy(self._preprocessing_applied)}
        return _jsonable(out)

    def grid(self):
        """panels.grid of the recording (block E7): {"rows", "cols", "pitch_um",
        "cell": {electrode id: [row, column]}}, every electrode of the recording,
        excluded or not. SessionError when it has no place on a grid."""
        try:
            return panels.grid(self._recording)
        except panels.PanelsError as exc:
            raise SessionError(_one_line(exc)) from exc

    def spikes(self, t0=None, t1=None, electrodes=None):
        """{electrode id: [spike times, s, sorted]} with t0 <= t < t1."""
        t0, t1 = self._span(t0, t1)
        if electrodes is None:
            ids = self._ids
        else:
            if isinstance(electrodes, (str, bytes)) or not hasattr(electrodes, "__iter__"):
                raise SessionError("electrodes must be an iterable of electrode ids, got %r"
                                   % (electrodes,))
            ids = list(electrodes)
            bad = [e for e in ids if isinstance(e, (bool, np.bool_))
                   or not isinstance(e, (int, np.integer)) or int(e) not in self._times]
            if bad:
                raise SessionError("the recording %r has no electrode(s) %s"
                                   % (self._recording.name, bad[:10]))
            ids = sorted(set(int(e) for e in ids))
        return {e: self._in_span(e, t0, t1).tolist() for e in ids}

    def _burst_params(self, bursts):
        """The burst parameters (block 64): None = bursts.DEFAULTS; validated,
        SessionError otherwise."""
        from sbitool import bursts as BU
        params = dict(BU.DEFAULTS) if bursts is None else bursts
        problems = BU.validate(params)
        if problems:
            raise SessionError("the burst parameters are not valid: %s" % "; ".join(problems))
        return params

    def statistics(self, t0=None, t1=None, bursts=None):
        """{electrode id: {"n", "rate_hz", "isi_cv", "burst_count",
        "burst_rate_per_min", "burst_spike_fraction", "noise_level",
        "amp_median", "amp_q25", "amp_q75", "snr"}} over [t0, t1): the
        spike count, n / (t1 - t0) [Hz], and the coefficient of variation of
        the n - 1 inter-spike intervals, scipy.stats.variation (std with
        ddof 0 over the mean), for n >= CV_MIN_SPIKES, None otherwise. The
        intervals are positive (a train's sample indices strictly increase),
        so the mean is never 0. Then block 64's burst statistic
        (BURST_STAT_KEYS, sbitool.bursts.summary) on the same spikes, with
        the burst parameters `bursts` (None = bursts.DEFAULTS). Then block
        60's SIGNAL_STAT_KEYS, in the unit describe()["signal_unit"] names.
        Computed by panels.statistics (block 70), without its mean_isi_s."""
        t0, t1 = self._span(t0, t1)
        params = self._burst_params(bursts)
        try:
            st = panels.statistics(self._recording, t0, t1, bursts=params)
        except panels.PanelsError as exc:
            raise SessionError(_one_line(exc)) from exc
        keys = STAT_KEYS + BURST_STAT_KEYS + SIGNAL_STAT_KEYS
        return {e: {k: v[k] for k in keys} for e, v in st.items()}

    def bursts(self, t0=None, t1=None, bursts=None):
        """{electrode id: (K_e, 2) float64}: the first and the last spike time
        [s] of each burst of the electrode's spikes in [t0, t1) (block 64),
        with the burst parameters `bursts` (None = bursts.DEFAULTS); computed
        by panels.bursts (block 70)."""
        t0, t1 = self._span(t0, t1)
        params = self._burst_params(bursts)
        try:
            return panels.bursts(self._recording, t0, t1, bursts=params)
        except panels.PanelsError as exc:
            raise SessionError(_one_line(exc)) from exc

    def set_excluded(self, ids):
        """The electrodes left out of the algorithm (D-189)."""
        if ids is None:
            ids = ()
        if isinstance(ids, (str, bytes)) or not hasattr(ids, "__iter__"):
            raise SessionError("the excluded electrodes must be an iterable of ids, got %r"
                               % (ids,))
        ids = list(ids)
        bad = [e for e in ids if isinstance(e, (bool, np.bool_))
               or not isinstance(e, (int, np.integer)) or int(e) not in self._times]
        if bad:
            raise SessionError("the recording %r has no electrode(s) %s to exclude"
                               % (self._recording.name, bad[:10]))
        new = frozenset(int(e) for e in ids)
        if new != self._excluded:
            self._excluded = new
            self._cache = {}
            self._kept = None        # block 76: the inference kept is stale

    @property
    def excluded(self):
        return sorted(self._excluded)

    def set_dropped(self, centers):
        """The subregions discarded, by their centre electrode ids (block E1;
        D-337, D1): removed from the partition once it is formed, no other one
        formed in their place (windows.subregions(..., drop=...)). An id that
        is the centre of no subregion is no error: `drop_absent` names it. When
        every subregion is discarded, what needs them refuses ("No subregion is
        left"). A change drops the inference kept, as set_excluded's does."""
        if centers is None:
            centers = ()
        if isinstance(centers, (str, bytes)) or not hasattr(centers, "__iter__"):
            raise SessionError("the discarded subregions must be an iterable of centre electrode "
                               "ids, got %r" % (centers,))
        centers = list(centers)
        bad = [c for c in centers if isinstance(c, (bool, np.bool_))
               or not isinstance(c, (int, np.integer))]
        if bad:
            raise SessionError("a discarded subregion is named by its centre electrode's id (an "
                               "integer), got %s" % (bad[:10],))
        new = frozenset(int(c) for c in centers)
        if new != self._dropped:
            self._dropped = new
            self._cache = {}
            self._kept = None

    @property
    def dropped(self):
        """The centres set by set_dropped, those that are no centre included."""
        return sorted(self._dropped)

    @property
    def drop_absent(self):
        """The ids of `dropped` that are the centre of no subregion under the
        current exclusion, sorted (the partition is formed when it was not)."""
        return list(self._subs().drop_absent)

    def subregions(self):
        """[{"index", "center", "members", "mean_mfr", "center_mfr"}] under
        the current exclusion (windows.subregions(..., exclude=..., drop=...));
        "index" numbers the subregions that are left."""
        return [{"index": j, "center": int(s.center), "members": [int(m) for m in s.members],
                 "mean_mfr": float(s.mean_mfr), "center_mfr": float(s.center_mfr)}
                for j, s in enumerate(self._subs())]

    def traces(self):
        """{"fs_ifr_hz": float, "x": (n_sub, K) float32 [spikes per bin per
        electrode]}: block 44's traces of the current subregions."""
        x, fs_ifr = self._traces()
        return {"fs_ifr_hz": float(fs_ifr), "x": x}

    def windows(self, t0=None, t1=None, progress=None):
        """{"n", "per_subregion", "subregion", "window_idx", "t_start_s"}:
        the windows of the whole recording's traces with t0 <= t_start_s
        and t_start_s + window_s <= t1. per_subregion: the number of those
        windows of each subregion, in subregion order; the three ids as
        lists, in the cut's order.

        progress: None, or a callable given block 71's record (operation
        "windows"; the stages _WINDOWS_STAGES "regions", "trace", "cut", each
        of total 1: block 44's subregions, traces and cut, each done once
        per exclusion and kept, so a stage already computed ends at once).
        The value returned does not depend on it."""
        rep = _reporter("windows", _WINDOWS_STAGES, progress)
        self._span(t0, t1)                       # a bad span is refused before any record
        rep.start("regions", total=1)
        self._subs()
        rep.update(done=1)
        rep.start("trace", total=1)
        self._traces()
        rep.update(done=1)
        rep.start("cut", total=1)
        _t0, _t1, sel = self._selected(t0, t1)
        _w, ids = self._cut()
        n_sub = len(self._subs())
        sub = ids["subregion"][sel]
        out = {"n": int(sel.sum()),
               "per_subregion": np.bincount(sub, minlength=n_sub).astype(int).tolist(),
               "subregion": sub.tolist(), "window_idx": ids["window_idx"][sel].tolist(),
               "t_start_s": ids["t_start_s"][sel].tolist()}
        rep.finish()
        return out

    def infer(self, t0=None, t1=None, n_post=None, seed=None, out_dir=None, log=None,
              progress=None):
        """Block 45's inference on the windows of the span; the summary,
        exactly RESULT_KEYS. SessionError when the span holds no window.

        progress: None, or a callable given block 71's record (operation
        "infer"; one stage per member network, _member_stages(M): "member k
        of M", each of total 1). Block 45's infer.run samples every member
        in one call and gives no hook per member, per window or per batch
        (its `log` is called once, after every member's draws), so the
        member stages end together when the call returns; the record says
        that the inference is running and, at its end, that it is done. The
        value returned does not depend on it."""
        from sbitool import infer as INF
        t0, t1, sel = self._selected(t0, t1)
        windows, ids = self._cut()
        if not sel.any():
            raise SessionError("no window: the span [%r, %r) s holds no whole window of %r s"
                               % (t0, t1, self._W / self._fs_ifr()))
        stages = _member_stages(int(self._bundle.manifest["M"]))
        rep = _reporter("infer", stages, progress)
        x = windows[sel]
        wids = {k: ids[k][sel] for k in WINDOW_KEYS}
        rep.start(stages[0], total=1)
        try:
            res = INF.run(self._bundle, x, ids=wids, n_post=n_post, seed=seed,
                          log=_quiet if log is None else log)
            threads = _torch_threads()
            files = None if out_dir is None else [str(p) for p in INF.write(res, out_dir)]
        except _refusals() as exc:
            raise SessionError(_one_line(exc)) from exc
        for stage in stages[1:]:
            rep.update(done=1)
            rep.start(stage, total=1)
        rep.update(done=1)
        out = self._summary(res, t0, t1, files)
        # block 76: the inference is kept (replacing the one before) only when it succeeded
        self._kept = {"arrays": res["arrays"], "json": res["json"], "span": [t0, t1],
                      "excluded": self.excluded, "dropped": self.dropped, "views": None,
                      "threads": threads}
        rep.finish()
        return out

    def _phys(self, j, u):
        """Axis j's values u (block 35's unit box) in the result's
        coordinate: lo_j + u (hi_j - lo_j) in float64 where the manifest
        declares bounds, u as float64 otherwise (block 49's map)."""
        bounds = self._bundle.manifest["parameters"]["bounds"]
        u = np.asarray(u, dtype=np.float64)
        if bounds is None:
            return u
        lo, hi = float(bounds[j][0]), float(bounds[j][1])
        return lo + u * (hi - lo)

    def _summary(self, res, t0, t1, files):
        A, js = res["arrays"], res["json"]
        par = self._bundle.manifest["parameters"]
        bounds = par["bounds"]
        p = len(par["names"])
        phys = self._phys

        params = []
        for j in range(p):
            params.append({"name": par["names"][j], "unit": par["units"][j],
                           "bounds": None if bounds is None else list(bounds[j]),
                           "pooled": {k: float(phys(j, A["mix_" + k][j])) for k in POOLED_KEYS},
                           "windows_q50": phys(j, A["q50"][:, j]).tolist()})
        flag = A["gate_flag"]
        out = {"n": int(js["n"]), "n_post": int(js["n_post"]), "seed": int(js["seed"]),
               "batch_rows": int(js["batch_rows"]), "span": [t0, t1], "excluded": self.excluded,
               "parameters": params, "coordinate": "unit_box" if bounds is None else "physical",
               "gate": {"alpha": float(js["gate"]["alpha"]),
                        "n_flagged": int(js["gate"]["n_flagged"]),
                        "share_flagged": float(js["gate"]["share_flagged"]),
                        "flag": [bool(f) for f in flag], "p": A["gate_p"].tolist()},
               "windows": {k: A[k].tolist() for k in WINDOW_KEYS},
               "files": files}
        assert tuple(out) == RESULT_KEYS
        return out

    # ------------------------------------------------------------ block 76

    def _need_kept(self):
        if self._kept is None:
            raise SessionError("no inference: run infer first")
        return self._kept

    def inferred(self):
        """The settings of the inference kept, None when there is none:
        {"span": [t0, t1] s, "n_post", "seed", "batch" (the bundle's
        sample.batch_rows, which the session always uses: SPEC block 76),
        "excluded": [ids], "n": the number of windows}. An inference is kept
        from a successful infer() until the next successful one, or until
        set_excluded or set_dropped changes what is left out (a refused infer()
        leaves the one kept as it was)."""
        if self._kept is None:
            return None
        k, js = self._kept, self._kept["json"]
        return {"span": list(k["span"]), "n_post": int(js["n_post"]), "seed": int(js["seed"]),
                "batch": int(js["batch_rows"]), "excluded": list(k["excluded"]),
                "n": int(js["n"])}

    def _views(self):
        """The arrays of window_posteriors, computed once per inference kept."""
        k = self._need_kept()
        if k["views"] is None:
            A = k["arrays"]
            p = int(k["json"]["p"])
            v = {}
            for q in ("q05", "q50", "q95"):
                v[q] = np.stack([self._phys(j, A[q][:, j]) for j in range(p)], axis=1) \
                    if A[q].shape[0] else np.zeros((0, p), dtype=np.float64)
            v["contraction"] = A["contraction"]
            k["views"] = v
        return k["views"]

    def window_posteriors(self):
        """The per-window posteriors of the inference kept (SPEC block 76),
        in the order of the result's `windows`:
        {"windows": {subregion, window_idx, t_start_s: lists (n)},
         "parameters": [{"name", "unit"}],
         "q05", "q50", "q95": (n, p) float64, the quantiles infer.run STORES
             (block 36's window_summary, kept as float32 in the arrays), each
             mapped to the result's coordinate exactly as the summary's
             windows_q50 (so q50[:, j] equals windows_q50 of axis j bit for
             bit); numpy.quantile is not called here,
         "contraction": (n, p) float32 as infer.run stores it: 1 - sigma^2 /
             (1/12) in block 35's unit box, dimensionless and unchanged by
             the affine map to physical values, so it is not mapped,
         "gate_T", "gate_p": (n,) float64, "flag": (n,) bool (gate_flag)}.
        SessionError when no inference is kept."""
        k = self._need_kept()
        A = k["arrays"]
        par = self._bundle.manifest["parameters"]
        v = self._views()
        return {"windows": {w: A[w].tolist() for w in WINDOW_KEYS},
                "parameters": [{"name": n, "unit": u} for n, u in zip(par["names"], par["units"])],
                # copies (the third check's F3): a caller that edits an answer must
                # not change the session's later answers
                "q05": v["q05"].copy(), "q50": v["q50"].copy(), "q95": v["q95"].copy(),
                "contraction": v["contraction"].copy(), "gate_T": A["gate_T"].copy(),
                "gate_p": A["gate_p"].copy(), "flag": A["gate_flag"].copy()}

    def window_posterior(self, row, max_draws=2000):
        """One window of the inference kept, row in [0, n) (the order of the
        result's `windows`): {"row", "window": {subregion, window_idx,
        t_start_s}, "q05", "q50", "q95": (p,) float64, "contraction": (p,)
        float32 (as window_posteriors), "gate_T", "gate_p": float, "flag":
        bool, "draws": (m, p) float32, its first m = min(n_post, max_draws)
        posterior draws in stored order, mapped to the result's coordinate in
        float64 (as the quantiles) then cast to float32, "n_draws_total":
        n_post, "members": [{"member": k, "gate_t", "gate_r", "gate_p" (the
        gate's gate_t, gate_r, gate_p_member of network k at this window),
        "n_draws": the draws of the window network k drew (draw_member ==
        k), "mean_logq_own": the mean in float64 of logq_draws_own [nats] at
        those draws, None when it drew none}]}.
        SessionError when no inference is kept, for a row out of range, or
        max_draws < 1."""
        k = self._need_kept()
        A, js = k["arrays"], k["json"]
        n, n_post, M, p = int(js["n"]), int(js["n_post"]), int(js["M"]), int(js["p"])
        for name, v, lo in (("row", row, 0), ("max_draws", max_draws, 1)):
            if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)):
                raise SessionError("%s must be an integer, got %r" % (name, v))
        row, max_draws = int(row), int(max_draws)
        if not 0 <= row < n:
            raise SessionError("row %d is out of range: the inference kept has %d window(s), "
                               "rows 0 to %d" % (row, n, n - 1))
        if max_draws < 1:
            raise SessionError("max_draws must be >= 1, got %d" % max_draws)
        v = self._views()
        m = min(n_post, max_draws)
        d = A["draws"][row, :m, :]
        draws = np.stack([self._phys(j, d[:, j]) for j in range(p)], axis=1).astype(np.float32)
        dm = A["draw_member"]
        members = []
        for mk in range(M):
            own = A["logq_draws_own"][row, dm == mk]
            members.append({"member": mk, "gate_t": float(A["gate_t"][mk, row]),
                            "gate_r": float(A["gate_r"][mk, row]),
                            "gate_p": float(A["gate_p_member"][mk, row]),
                            "n_draws": int(own.size),
                            "mean_logq_own": (float(np.mean(own, dtype=np.float64))
                                              if own.size else None)})
        return {"row": row, "window": {w: A[w][row].item() for w in WINDOW_KEYS},
                "q05": v["q05"][row].copy(), "q50": v["q50"][row].copy(),
                "q95": v["q95"][row].copy(),
                "contraction": v["contraction"][row].copy(), "gate_T": float(A["gate_T"][row]),
                "gate_p": float(A["gate_p"][row]), "flag": bool(A["gate_flag"][row]),
                "draws": draws, "n_draws_total": n_post, "members": members}

    def model(self):
        """model_of(the session's bundle): the model as its bundle holds it
        (no inference needed; SPEC block 76)."""
        return model_of(self._bundle)

    def reproduce(self, out_dir="OUT"):
        """The command line of `python3 -m sbitool infer` that repeats the
        inference kept (SPEC block 76): {"argv": [...], "line": str,
        "covers": [...], "not_expressed": [...], "threads": int | None}. The
        command (infer.main) takes the bundle, the recording with its
        adapter and options (each --option KEY=<JSON of the value>), --n-post,
        --seed and --out; it always cuts the whole recording with no
        electrode excluded and samples with the bundle's batch size, as the
        session does. So not_expressed names the span when it is not the
        whole recording [0, duration_s], the excluded electrodes and the
        discarded subregions when there are any, and an option whose value has
        no JSON form; nothing else.
        threads is the number of torch threads the kept inference ran with,
        read in the thread that sampled; `line`, for a POSIX shell, is
        "OMP_NUM_THREADS=<threads> " and shlex.join(argv), and argv is the
        command without the variable: whoever runs argv sets it. The line as
        given writes the kept arrays bit for bit on the same machine and
        libraries; with another number the last float32 digits can differ
        (infer.run). For an inference kept without the number, threads is None
        and the line is shlex.join(argv) alone.
        SessionError when no inference is kept."""
        import json
        k = self._need_kept()
        js = k["json"]
        argv = ["python3", "-m", "sbitool", "infer", "--bundle", self._bundle.path,
                "--recording", self._recording_path, "--adapter", str(self._adapter)]
        covers = ["bundle", "recording", "adapter"]
        not_expressed = []
        for key in sorted(self._options or {}):
            try:
                text = json.dumps(self._options[key], allow_nan=False)
            except (TypeError, ValueError):
                not_expressed.append("option %s = %r (no JSON form)" % (key, self._options[key]))
                continue
            argv += ["--option", "%s=%s" % (key, text)]
            covers.append("option " + key)
        argv += ["--n-post", str(int(js["n_post"])), "--seed", str(int(js["seed"])),
                 "--out", str(out_dir)]
        covers += ["n_post", "seed", "batch (the bundle's, the command's default)", "out"]
        t0, t1 = k["span"]
        if not (t0 == 0.0 and t1 == self._duration):
            not_expressed.append("span [%r, %r] s (the command cuts the whole recording, "
                                 "[0, %r] s)" % (t0, t1, self._duration))
        if k["excluded"]:
            not_expressed.append("excluded electrodes %s (the command excludes none)"
                                 % (k["excluded"],))
        if k["dropped"]:
            not_expressed.append("discarded subregions, by centre %s (the command discards none)"
                                 % (k["dropped"],))
        threads, line = k.get("threads"), shlex.join(argv)
        if threads is not None:
            line = "OMP_NUM_THREADS=%d %s" % (threads, line)
            covers.append("torch threads")
        return {"argv": argv, "line": line, "covers": covers, "not_expressed": not_expressed,
                "threads": threads}
