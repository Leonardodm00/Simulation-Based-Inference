"""Stage S8, the best fit: the search's finalist trained as an ensemble
of M members on one shared donor split, and the ensemble's report-split
NLL (block 7; D-089; specs/SPEC.md sec. 2.3).

    members   one job per seed in `best_fit.member_seeds` (the runner
              through the tuner's `argv`, so the finalist's configuration
              reaches the runner by the same translation as in the search),
              `--split-seed best_fit.split_seed`, `--passes`, `--epochs`,
              `--patience`, `--n-posterior-draws` (diagnostics), the
              resources of `best_fit`; a member whose job ends with no
              record is resubmitted with --resume up to `max_resubmits`
              times, then the stage fails (every member is needed); a
              member that failed of a node fault (SIGBUS or a file-system
              error in its log) is resubmitted the same way instead of
              failing as a refusal (D-096, `best_fit.resubmit_node_faults`);
              a checkpoint whose zip CRCs fail is moved aside before a
              submission (D-097); a member whose record exists when the
              stage starts is not re-run (resumable); a member record that
              exists but cannot be read is read again for RECORD_GRACE_S
              (at the stage's start: at once), then set aside as
              `<name>.unreadable<k>` and taken as no record (amended
              2026-10-19); a host with AVOID_FAULTS node faults in this run
              is written to the work root's avoid list, a member job that
              lands there holds its slot and exits AVOID_EXIT, and the
              member is submitted again at once, not counted as a
              resubmission (D-102, amended 2026-10-21)
    ensemble  `tools/ensemble_nll.py` over the members' per-row files:
              L_bar = -(1/n) sum_i [logsumexp_m(-l_{m,i}) - log M]
    artefact  `<runs_root>/<tag>_best/BEST_FIT_COMPLETE.json`

[block 18] The other arm's best fit of a synthetic search
(stages/synthetic.py, `RunAltBestFitStage`) is this class with its own
folder suffix (`_best_alt`), job-name prefix (`ba`) and finalist.

[block 7 (i), 2026-11-14, D-134 (2)] The best fit follows its search's
finalist. done(s) holds when the artefact exists, SEARCH_COMPLETE.json
exists and the artefact's finalist is the search's (the other arm's fit:
the search finalist it recorded is the search's). At the start, before
anything is written or submitted, the root is examined against the current
finalist: a root that belongs to another finalist (a finalist_config.json
or an artefact naming another trial, or member records with no readable
finalist_config.json naming the current one) is moved aside whole
(`<root>.set_aside<k>`, D-095) and the finalist is fitted again; a root of
the current finalist is kept and its member records are reused.

[block 30, amendment 6, 2026-11-28, D-185] A best fit stopped by hand (`pipeline.py
stop-best-fit`, stages/best_fit_stop.py): a STOP_REQUEST.json in the root
naming the trial the stage fits (or that cannot be read) is acted on at the
start or at the next poll of the phase members, and kept in the state
(`stop_request`) to its end: nothing is submitted or resubmitted, the last
job of each running member is deleted, a member whose job ended is ok with a
readable record and killed without one, the waiting members are cancelled,
no ensemble is computed; when no member runs, BEST_FIT_STOPPED.json is
written and the stage ends done (done(s) reads it, S8 and F_q only).

Pure ASCII, LF only; stdlib only; Python 3.6 syntax.
"""

import copy
import glob
import os
import shutil
import tempfile

from . import DEPS, Stage
from . import best_fit_stop as BFS    # [block 30 (6)] a best fit stopped by hand
from . import common as CM
from . import replicate as RP    # [block 31] the replicate flags

COMPLETE_FILE = "BEST_FIT_COMPLETE.json"


def _trial_of(fin):
    """The `trial_id` of a finalist object, or None."""
    if isinstance(fin, dict) and fin.get("trial_id"):
        return fin["trial_id"]
    return None


class BestFitStage(Stage):
    name = "best_fit"
    deps = DEPS["best_fit"]
    max_resubmits = 0           # the members carry their own resubmissions
    # [block 18] the folder's suffix and the members' job-name prefix; the
    # other arm's best fit (stages/synthetic.py) sets its own
    root_suffix = "_best"
    job_prefix = "bf"

    # ------------------------------------------------------------ paths ---

    def _dirs(self, cfg):
        d = cfg.data
        root = os.path.join(d["paths"]["runs_root"], d["dataset"] + self.root_suffix)
        return {"root": root, "jobs": os.path.join(root, "jobs"),
                "finalist_config": os.path.join(root, "finalist_config.json"),
                "ensemble": os.path.join(root, "ensemble_nll.json"),
                "complete": os.path.join(root, COMPLETE_FILE),
                # [block 30 (6)] the stop by hand: the request and the stopped record
                "stop_request": os.path.join(root, BFS.STOP_FILE),
                "stopped": os.path.join(root, BFS.STOPPED_FILE),
                "search_complete": os.path.join(d["paths"]["tune_root"], d["search"]["campaign"],
                                                "SEARCH_COMPLETE.json")}

    def _member_dir(self, cfg, seed):
        return os.path.join(self._dirs(cfg)["root"], "member_seed%d" % int(seed))

    def _member_record(self, cfg, seed):
        """The runner's record of a member, or None: `<stem>.json` with the
        stem ending `_seed<k>` (block 6's naming); the per-row file beside it."""
        found = sorted(glob.glob(os.path.join(self._member_dir(cfg, seed),
                                              "*_seed%d.json" % int(seed))))
        return found[0] if found else None

    def _member_perrow(self, cfg, seed):
        found = sorted(glob.glob(os.path.join(self._member_dir(cfg, seed),
                                              "*_seed%d_perrow.npz" % int(seed))))
        return found[0] if found else None

    # --------------------------------------------------------- finalist ---

    def _finalist(self, cfg, st):
        """The finalist's configuration from SEARCH_COMPLETE.json, written
        to the best-fit folder in the tuner's --config-json shape."""
        sub = st["sub"]
        dirs = self._dirs(cfg)
        if sub.get("finalist"):
            return sub["finalist"]
        sc = CM.read_json(dirs["search_complete"])
        fin = sc["finalist"]
        CM.write_json(dirs["finalist_config"],
                      {"trial_id": fin["trial_id"], "campaign": sc["campaign"],
                       "nll_search": fin["nll"], "config": fin["config"],
                       "search_complete": dirs["search_complete"]})
        sub["finalist"] = {"trial_id": fin["trial_id"], "nll_search": fin["nll"],
                           "identity": sc["identity"], "config_file": dirs["finalist_config"]}
        sub.setdefault("members", {})
        return sub["finalist"]

    # ------------------------------ the finalist followed (block 7 (i)) ---

    def _fits_search_finalist(self):
        """True when the stage fits the search's own finalist (S8, F_q);
        False for a stage whose finalist is its own (block 18's G_q, which
        overrides `_finalist`)."""
        return type(self)._finalist is BestFitStage._finalist

    def is_done(self, cfg):
        """(done, reason): BEST_FIT_COMPLETE.json exists, SEARCH_COMPLETE.json
        exists, and the trial the artefact names as its finalist is the
        search's finalist (G_q: the search finalist the artefact recorded is
        the search's). The reason names the condition that fails. [block 30 (6)]
        Without the artefact, S8 and F_q are also done when BEST_FIT_STOPPED.json
        names the search's finalist (a best fit stopped by hand)."""
        dirs = self._dirs(cfg)
        art, sc_path = dirs["complete"], dirs["search_complete"]
        if not os.path.isfile(art):
            if self._fits_search_finalist() and os.path.lexists(dirs["stopped"]):
                return self._stopped_done(cfg)
            return False, "%s absent" % art
        if not os.path.isfile(sc_path):
            return False, ("%s exists, but %s is absent: the search's finalist cannot be checked"
                           % (art, sc_path))
        obj, problem = CM.try_read_json(art)
        if obj is None:
            return False, "%s unreadable (%s)" % (art, problem)
        sc, problem = CM.try_read_json(sc_path)
        if sc is None:
            return False, "%s exists, but %s is unreadable (%s)" % (art, sc_path, problem)
        want = _trial_of(sc.get("finalist"))
        if want is None:
            return False, "%s exists, but %s names no finalist" % (art, sc_path)
        fin = obj.get("finalist")
        if self._fits_search_finalist():
            got = _trial_of(fin)
            if got != want:
                return False, ("%s names the finalist %s, but the search's finalist is %s (%s)"
                               % (art, got or "(none)", want, sc_path))
        else:
            got = _trial_of(fin.get("search_finalist") if isinstance(fin, dict) else None)
            if got != want:
                return False, ("%s was fitted for the search's finalist %s, but the search's "
                               "finalist is %s (%s)" % (art, got or "(none)", want, sc_path))
        return True, art

    def _stopped_done(self, cfg):
        """[block 30 (6)] (done, reason) of a root holding BEST_FIT_STOPPED.json:
        done when SEARCH_COMPLETE.json exists and both name the same
        finalist; the reason names the condition that fails."""
        dirs = self._dirs(cfg)
        sp, sc_path = dirs["stopped"], dirs["search_complete"]
        if not os.path.isfile(sc_path):
            return False, ("%s exists, but %s is absent: the search's finalist cannot be checked"
                           % (sp, sc_path))
        obj, problem = CM.try_read_json(sp)
        if obj is None:
            return False, "%s unreadable (%s)" % (sp, problem)
        sc, problem = CM.try_read_json(sc_path)
        if sc is None:
            return False, "%s exists, but %s is unreadable (%s)" % (sp, sc_path, problem)
        want = _trial_of(sc.get("finalist"))
        if want is None:
            return False, "%s exists, but %s names no finalist" % (sp, sc_path)
        got = _trial_of(obj.get("finalist"))
        if got != want:
            return False, ("%s names the finalist %s, but the search's finalist is %s (%s)"
                           % (sp, got or "(none)", want, sc_path))
        req = obj.get("stop_request")
        utc = req.get("requested_utc") if isinstance(req, dict) else None
        return True, ("stopped by hand (stop-best-fit, requested %s): no ensemble; %s"
                      % (utc or "?", sp))

    def _current_finalist_id(self, cfg):
        """The trial this stage fits now, read without writing in its root:
        SEARCH_COMPLETE.json's finalist (S8, F_q); for a stage with its own
        `_finalist` (G_q), that method run on a copy of the configuration
        whose runs_root is a scratch folder, removed afterwards (its files
        are written again in the root by the start)."""
        dirs = self._dirs(cfg)
        if self._fits_search_finalist():
            tid = _trial_of(CM.read_json(dirs["search_complete"]).get("finalist"))
            if tid is None:
                raise RuntimeError("%s names no finalist" % dirs["search_complete"])
            return tid
        scratch = tempfile.mkdtemp(prefix="best_fit_finalist_")
        try:
            probe = copy.copy(cfg)
            probe.data = copy.deepcopy(cfg.data)
            probe.data["paths"]["runs_root"] = scratch
            fin = self._finalist(probe, {"sub": {}})
            return fin["trial_id"]
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def _member_records_any(self, cfg):
        """Every member record under the root, whatever its seed."""
        return sorted(glob.glob(os.path.join(glob.escape(self._dirs(cfg)["root"]),
                                             "member_seed*", "*_seed*.json")))

    def _root_owner(self, cfg, current):
        """None when the root is absent or is the current finalist's; else a
        text saying what in it names another finalist (block 7 (i), the
        start). An unreadable finalist_config.json or artefact, or an
        artefact naming no trial, counts as another finalist's: kept aside
        rather than overwritten."""
        dirs = self._dirs(cfg)
        if not os.path.lexists(dirs["root"]):
            return None
        names_current = False
        if os.path.lexists(dirs["finalist_config"]):
            obj, problem = CM.try_read_json(dirs["finalist_config"])
            if obj is None:
                return "its finalist_config.json is unreadable (%s)" % problem
            tid = obj.get("trial_id")
            if tid != current:
                return "its finalist_config.json names trial %s" % (tid or "(none)")
            names_current = True
        if os.path.lexists(dirs["complete"]):
            obj, problem = CM.try_read_json(dirs["complete"])
            if obj is None:
                return "its %s is unreadable (%s)" % (COMPLETE_FILE, problem)
            tid = _trial_of(obj.get("finalist"))
            if tid != current:
                return "its %s names trial %s" % (COMPLETE_FILE, tid or "(none)")
        if os.path.lexists(dirs["stopped"]):
            # [block 30 (6)] a stopped record of another trial: as the artefact's
            obj, problem = CM.try_read_json(dirs["stopped"])
            if obj is None:
                return "its %s is unreadable (%s)" % (BFS.STOPPED_FILE, problem)
            tid = _trial_of(obj.get("finalist"))
            if tid != current:
                return "its %s names trial %s" % (BFS.STOPPED_FILE, tid or "(none)")
        if not names_current:
            recs = self._member_records_any(cfg)
            if recs:
                return ("it holds %d member record(s) and no finalist_config.json naming the "
                        "current finalist" % len(recs))
        return None

    def _follow_finalist(self, cfg, st, log):
        """Block 7 (i), the start: the root of another finalist is moved
        aside whole, and the state's finalist and members of another
        finalist are forgotten, before anything is written or submitted."""
        sub = st["sub"]
        dirs = self._dirs(cfg)
        if not os.path.lexists(dirs["root"]) and not sub.get("finalist"):
            return                                   # a first run: nothing to examine
        current = self._current_finalist_id(cfg)
        cached = sub.get("finalist")
        if cached and cached.get("trial_id") != current:
            sub.pop("finalist", None)
            sub.pop("members", None)
        other = self._root_owner(cfg, current)
        if other is None:
            return
        carried = self._request_to_carry(cfg, current)
        aside = CM.set_aside(dirs["root"], "set_aside")
        sub.pop("finalist", None)
        sub.pop("members", None)
        log("best_fit: the root %s belongs to another finalist (%s; the current finalist is "
            "trial %s): moved aside as %s (D-095); the finalist is fitted again (%d member "
            "job(s))" % (dirs["root"], other, current, aside,
                         len(cfg.data["best_fit"]["member_seeds"])))
        if carried is not None:
            # [block 30 (6), the final check's F1] the request follows its finalist
            CM.write_json(dirs["stop_request"], carried)
            log("best_fit: the stop request of %s for trial %s was carried into the new root "
                "(%s): the stop stands, nothing is fitted" % (carried.get("requested_utc") or "?",
                                                              current, dirs["stop_request"]))

    def _request_to_carry(self, cfg, current):
        """[block 30 (6), the final check's F1] The root's STOP_REQUEST.json when
        it names the current finalist (S8 and F_q), to be written again in the
        new root after the set-aside; None otherwise (no request, another
        trial's, one that cannot be read: it stays with the root set aside)."""
        if not self._fits_search_finalist():
            return None
        req = BFS.read_request_at(self._dirs(cfg)["stop_request"])
        if req is None or req.get("problem") or req.get("finalist") != current:
            return None
        return dict(req)

    def _dry_run_root_lines(self, cfg):
        """The dry run's word on the root (block 7 (i)); reads only."""
        dirs = self._dirs(cfg)
        if not os.path.lexists(dirs["root"]):
            return []
        if not self._fits_search_finalist():
            obj, _ = (CM.try_read_json(dirs["finalist_config"])
                      if os.path.lexists(dirs["finalist_config"]) else (None, None))
            held = _trial_of(obj) if obj else None
            return ["root: %s exists%s; at the start the other arm's finalist is computed and the "
                    "root is moved aside (kept, D-095) if it belongs to another finalist"
                    % (dirs["root"], (" (it holds the fit of trial %s)" % held) if held else "")]
        sc, _ = (CM.try_read_json(dirs["search_complete"])
                 if os.path.isfile(dirs["search_complete"]) else (None, None))
        current = _trial_of(sc.get("finalist")) if sc else None
        if current is None:
            return ["root: %s exists; it is examined against the search's finalist at the start"
                    % dirs["root"]]
        other = self._root_owner(cfg, current)
        if other is None:
            return ["root: %s is the current finalist's (trial %s): kept, its member records "
                    "reused" % (dirs["root"], current)]
        if self._request_to_carry(cfg, current) is not None:
            return ["root: %s belongs to another finalist (%s; the search's finalist is trial %s): "
                    "it would be moved aside as %s.set_aside<k> (D-095), and its stop request for "
                    "trial %s carried into the new root, so nothing would be fitted (block 30, "
                    "amendment 6); nothing is moved by the dry run"
                    % (dirs["root"], other, current, dirs["root"], current)]
        return ["root: %s belongs to another finalist (%s; the search's finalist is trial %s): "
                "it would be moved aside as %s.set_aside<k> (D-095) and the finalist fitted again "
                "(%d member job(s)); nothing is moved by the dry run"
                % (dirs["root"], other, current, dirs["root"],
                   len(cfg.data["best_fit"]["member_seeds"]))]

    # ---------------------------------------------------------- members ---

    def _member_argv_file(self, cfg, st, seed, resume, log_path):
        """The runner's argv of one member through the tuner's `argv`."""
        d = cfg.data
        b = d["best_fit"]
        s = d["search"]
        sub = st["sub"]
        dirs = self._dirs(cfg)
        sim, real = CM.shard_globs(cfg)
        n = len(sub["members"][str(seed)]["jobs"])
        if not os.path.isdir(dirs["jobs"]):
            os.makedirs(dirs["jobs"])
        argv_file = os.path.join(dirs["jobs"], "member_seed%d.%d.argv" % (int(seed), n))
        common = CM.tuner_common_args(cfg, sub["finalist"]["identity"])
        # the member's training seed replaces the search's --seed
        i = common.index("--seed")
        common[i + 1] = str(int(seed))
        args = (["argv"] + common
                + ["--config-json", sub["finalist"]["config_file"],
                   "--sim-shards", sim, "--out-dir", self._member_dir(cfg, seed),
                   "--epochs", str(int(b["epochs"])), "--passes", repr(float(b["passes"])),
                   "--patience", str(int(b["patience_epochs"])),
                   "--split-seed", str(int(b["split_seed"])),
                   "--split-fracs"] + [repr(float(f)) for f in d["split"]["fractions"]]
                + ["--flow-hidden-layers", str(int(s["flow"]["conditioner_hidden_layers"])),
                   "--buffer-shards", str(int(d["loader"]["buffer_shards"])),
                   "--threads", str(int(b["ncpus"])),
                   "--runner-extra", RP.runner_extra(
                       cfg, "--n-posterior-draws %d" % int(b["n_posterior_draws"])),
                   "--argv-file", argv_file])
        if real:
            args += ["--real-shards", real]
        # D-111: always --resume (the runner starts fresh without a checkpoint), so a
        # job that PBS runs again continues where its first run stopped
        args += ["--resume"]
        CM.run_tuner(cfg, args, log_path=log_path)
        return argv_file

    def _submit_member(self, cfg, st, pbs, seed, resume=False):
        b = cfg.data["best_fit"]
        dirs = self._dirs(cfg)
        m = st["sub"]["members"][str(seed)]
        # D-097: a checkpoint whose zip CRCs fail is moved aside (kept) first
        CM.set_aside_bad_checkpoints(self._member_dir(cfg, seed), pbs.log, self.name,
                                     "member seed %d" % int(seed))
        # a checkpoint left by an earlier job (a --retry after a kill): continue it
        if glob.glob(os.path.join(self._member_dir(cfg, seed), "*_train_ckpt.pt")):
            resume = True
        argv_file = self._member_argv_file(cfg, st, seed, resume, self._log_path(cfg))
        n = len(m["jobs"])
        log_path = os.path.join(dirs["jobs"], "member_seed%d.%d.log" % (int(seed), n))
        name = "%s_%s_s%d" % (self.job_prefix, cfg.data["dataset"][:6], int(seed))
        line = CM.qsub_line(cfg, name, b["queue"], b["ncpus"], b["mem"], b["walltime"], log_path,
                            argv_file,
                            CM.paths_of(cfg)["stage4"], avoid_file=CM.avoid_file(cfg))
        job_id = pbs.submit(line, role="member seed %d%s" % (int(seed), " resume" if resume else ""),
                            log_path=log_path)
        m["jobs"].append(job_id)
        m["status"] = "running"
        m["argv_file"] = argv_file
        return job_id

    def _member_unreadable(self, cfg, st, seed, rec, problem, log, job=None, grace=True,
                           then="the member is taken as a job that ended without a record"):
        """common.unreadable_record for a member's record, with the host of
        its last job's log (amended 2026-10-19)."""
        text = CM.read_log_tail(job.get("log")) if job else None
        return CM.unreadable_record(st["sub"]["members"][str(seed)], rec, problem, log,
                                    "best_fit: member seed %d" % int(seed), what="record",
                                    grace=grace, host=CM.host_of_log(text), then=then)

    def _finish_member_job(self, cfg, st, pbs, seed, job, log):
        b = cfg.data["best_fit"]
        m = st["sub"]["members"][str(seed)]
        rec = self._member_record(cfg, seed)
        if rec is not None:
            obj, problem = CM.try_read_json(rec)
            if obj is not None:
                m.pop("record_unreadable_since", None)
                m["status"] = "ok"
                m["record"] = rec
                m["L"] = obj.get("L")
                CM.clear_env_fault_streak(st["sub"])      # the job ran (D-111)
                log("best_fit: member seed %d done: L %s (%s)" % (int(seed), m["L"], rec))
                return
            # amended 2026-10-19: read again for RECORD_GRACE_S, then set aside
            if self._member_unreadable(cfg, st, seed, rec, problem, log, job=job):
                return
        if CM.held_off_node(job):
            # D-102: the job started on a listed host, held its slot and exited:
            # submitted again at once, not a resubmission; --resume as the held job had it
            text = CM.read_log_tail(job.get("log"))
            host = CM.host_of_log(text) or "?"
            held_resume = False
            try:
                held_resume = "--resume" in CM.read_argv_file(m.get("argv_file") or "")
            except OSError:
                pass
            m.setdefault("avoid_holds", []).append({"host": host, "job": job["id"],
                                                    "utc": CM.utc_now()})
            if pbs.fits(int(b["ncpus"])):
                self._submit_member(cfg, st, pbs, seed, resume=held_resume)
                how = "submitted again at once (not a resubmission)"
            else:
                m["status"] = "waiting"
                if held_resume:
                    m["resume_next"] = True
                how = "queued again (not a resubmission): it starts when the cores allow (D-099)"
            log("best_fit: member seed %d landed on %s, which is on the avoid list (D-102): its job "
                "%s held the slot and exited; %s" % (int(seed), host, job["id"], how))
            return
        text = CM.read_log_tail(job.get("log"))
        why = CM.env_fault(job, text)
        if why is not None:
            # D-111: the job could not start its environment, or PBS could not start it
            self._after_env_fault(cfg, st, pbs, seed, job, why, text, log)
            return
        CM.clear_env_fault_streak(st["sub"])              # the job ran (D-111)
        if b["resubmit_node_faults"]:
            # D-096 applied to the members: a node fault is not a refusal
            text = CM.read_log_tail(job.get("log"))
            why = CM.node_fault(None, text)
            if why is not None:
                host = CM.host_of_log(text) or "?"
                m.setdefault("node_faults", []).append({"host": host, "why": why, "job": job["id"],
                                                        "utc": CM.utc_now()})
                CM.note_node_fault(st["sub"], host, why, self.name, log, CM.avoid_file(cfg))
                if m["resubmits"] < int(b["max_resubmits"]):
                    m["resubmits"] += 1
                    self._resubmit_member(cfg, st, pbs, seed)
                    log("best_fit: member seed %d NODE FAULT on %s (%s); resubmitted with --resume "
                        "(%d of %d)%s" % (int(seed), host, why, m["resubmits"], int(b["max_resubmits"]),
                                          "" if m["status"] == "running"
                                          else ": it starts when the cores allow (D-099)"))
                    return
                m["status"] = "failed"
                m["why"] = ("member seed %d: node fault on %s (%s) after %d resubmission(s); raise "
                            "best_fit.max_resubmits, then --retry %s (finished members are "
                            "kept)" % (int(seed), host, why, m["resubmits"], self.name))
                log("best_fit: member seed %d NODE FAULT on %s (%s); no resubmission left"
                    % (int(seed), host, why))
                return
        if job.get("exit_status") not in (None, 0) and self._refused(job):
            m["status"] = "failed"
            m["why"] = "member seed %d refused (job %s exit %s); see %s" % (
                int(seed), job["id"], job.get("exit_status"), job.get("log"))
            return
        if m["resubmits"] < int(b["max_resubmits"]):
            m["resubmits"] += 1
            self._resubmit_member(cfg, st, pbs, seed)
            log("best_fit: member seed %d ended without a record (job %s exit %s); resubmitted "
                "with --resume (%d of %d)%s" % (int(seed), job["id"], job.get("exit_status"),
                                                 m["resubmits"], int(b["max_resubmits"]),
                                                 "" if m["status"] == "running"
                                                 else ": it starts when the cores allow (D-099)"))
            return
        m["status"] = "failed"
        m["why"] = ("member seed %d: %d job(s) ended without a record (last %s exit %s); "
                    "raise best_fit.max_resubmits or fix the cause, then --retry %s "
                    "(finished members are kept)" % (int(seed), len(m["jobs"]), job["id"],
                                                     job.get("exit_status"), self.name))

    def _after_env_fault(self, cfg, st, pbs, seed, job, why, text, log):
        """D-111: the member's job ended without a record because it could not
        start on its node -- a node fault there (D-102's list), recorded in
        the member's `env_faults`, the member submitted again at once when it
        fits, else `waiting`; `resubmits` unchanged. At the guard's streak
        the stage stops instead, the member left waiting."""
        b = cfg.data["best_fit"]
        sub = st["sub"]
        m = sub["members"][str(seed)]
        host = CM.host_of_log(text) or job.get("host") or "?"
        m.setdefault("env_faults", []).append({"host": host, "job": job["id"], "why": why,
                                               "utc": CM.utc_now()})
        n, stop = CM.note_env_fault(sub, host, why, self.name, log, CM.avoid_file(cfg))
        if stop is not None:
            m["status"] = "waiting"
            m["resume_next"] = True
            sub["env_stop"] = stop
            log("best_fit: member seed %d could not start on %s (%s): an environment fault "
                "(D-111); the guard stops the stage" % (int(seed), host, why))
            return
        if pbs.fits(int(b["ncpus"])):
            self._submit_member(cfg, st, pbs, seed, resume=True)
            how = "submitted again at once (not a resubmission)"
        else:
            m["status"] = "waiting"
            m["resume_next"] = True
            how = "queued again (not a resubmission): it starts when the cores allow (D-099)"
        log("best_fit: member seed %d could not start on %s (%s): an environment fault, not the "
            "member's (D-111); %s; %d node fault(s) on %s so far"
            % (int(seed), host, why, how, n, host))

    def _resubmit_member(self, cfg, st, pbs, seed):
        """A member's next job with --resume: at once when it fits under
        resources.max_cores, else waiting for the stage's own throttle."""
        m = st["sub"]["members"][str(seed)]
        if pbs.fits(int(cfg.data["best_fit"]["ncpus"])):
            self._submit_member(cfg, st, pbs, seed, resume=True)
        else:
            m["status"] = "waiting"
            m["resume_next"] = True

    def _refused(self, job):
        """A member job that printed a refusal (a traceback or a REFUSE/
        FATAL line) rather than being killed: read from its log."""
        p = job.get("log")
        if not p or not os.path.isfile(p):
            return False
        try:
            with open(p, "rb") as fh:
                tail = fh.read()[-20000:].decode("ascii", "replace")
        except OSError:
            return False
        return any(k in tail for k in ("Traceback (most recent call last)", "REFUSE", "FATAL",
                                        "usage: run_joint_arms"))

    # ------------------------- a stop by hand (block 30, amendment 6) ---

    def _stop_request(self, cfg, st, log):
        """The stop request this stage acts on, or None: the one kept in the
        state once acted on (`stop_request`), else the root's STOP_REQUEST.json
        when it names the trial the stage fits or cannot be read (then taken
        as one for that trial). A request naming another trial is not acted
        on, logged once. S8 and F_q only: G_q fits a finalist of its own and
        no command writes its request."""
        if not self._fits_search_finalist():
            return None
        sub = st["sub"]
        current = _trial_of(sub.get("finalist"))
        held = sub.get("stop_request")
        if held is not None:
            if held.get("finalist") in (None, current):
                return held
            sub.pop("stop_request", None)        # another finalist's: the root was followed
        path = self._dirs(cfg)["stop_request"]
        req = BFS.read_request_at(path)
        if req is None:
            return None
        if not req.get("problem") and req.get("finalist") != current:
            key = [req.get("requested_utc"), req.get("finalist")]
            if sub.get("stop_ignored") != key:
                sub["stop_ignored"] = key
                log("best_fit: the stop request %s names trial %s, not the finalist %s this best "
                    "fit fits: not acted on" % (path, req.get("finalist") or "(none)", current))
            return None
        if req.get("problem"):
            log("best_fit: the stop request %s cannot be read (%s): taken as a request for trial %s"
                % (path, req["problem"], current))
        sub["stop_request"] = dict(req)
        n = sum(1 for m in sub.get("members", {}).values() if m.get("status") == "running")
        log("best_fit: stop requested %s (stop-best-fit): the best fit of trial %s is abandoned: "
            "%d running member job(s) to delete, nothing submitted, no ensemble"
            % (req.get("requested_utc") or "?", current, n))
        return sub["stop_request"]

    def _poll_stop(self, cfg, st, pbs, req, by_id, log):
        """A poll (or the start) under a stop request: nothing is submitted or
        resubmitted; the last job of each running member whose job has not
        ended is deleted (`stop_deleted`; asked again at each poll until the
        scheduler accepts it); a running member whose job has ended is ok
        with a readable record, else killed; when no member runs, the waiting
        ones are cancelled, BEST_FIT_STOPPED.json is written, the phase is
        `stopped` and the stage finishes."""
        b = cfg.data["best_fit"]
        members = st["sub"]["members"]
        for seed in b["member_seeds"]:
            m = members[str(seed)]
            if m["status"] != "running":
                continue
            if not m["jobs"]:
                m["status"] = "cancelled"              # never submitted: nothing to delete
                continue
            jid = m["jobs"][-1]
            job = by_id.get(jid)
            if job is not None and job.get("finished"):
                self._stop_member_ended(cfg, st, seed, job, log)
                continue
            sd = m.get("stop_deleted")
            if sd is not None and sd.get("accepted"):
                continue                               # deleted: it ends when the scheduler says
            accepted = BFS.delete_job(pbs, jid)
            if sd is None:
                m["stop_deleted"] = {"job": jid, "utc": CM.utc_now(), "accepted": accepted,
                                     "attempts": 1}
                log("best_fit: member seed %d: its job %s %s (stop-best-fit)"
                    % (int(seed), jid, "deleted" if accepted
                       else "not deleted (the scheduler refused or had it ended already): asked "
                            "again at each tick until it ends"))
            else:
                sd["attempts"] = int(sd.get("attempts", 1)) + 1
                if accepted:
                    sd["accepted"] = True
                    sd["accepted_utc"] = CM.utc_now()
                    log("best_fit: member seed %d: its job %s deleted (stop-best-fit, attempt %d)"
                        % (int(seed), jid, sd["attempts"]))
        if any(members[str(s)]["status"] == "running" for s in b["member_seeds"]):
            return "running"
        for seed in b["member_seeds"]:
            m = members[str(seed)]
            if m["status"] == "waiting":
                m["status"] = "cancelled"
                m.pop("resume_next", None)
        self._write_stopped(cfg, st, req, log)
        st["sub"]["phase"] = "stopped"
        return "finished"

    def _stop_member_ended(self, cfg, st, seed, job, log):
        """A running member whose last job ended under a stop request: ok when
        its record exists and can be read (it ended before the deletion took
        effect), else killed with the stop's reason; never resubmitted."""
        m = st["sub"]["members"][str(seed)]
        rec = self._member_record(cfg, seed)
        if rec is not None:
            obj, _ = CM.try_read_json(rec)
            if obj is not None:
                m["status"] = "ok"
                m["record"] = rec
                m["L"] = obj.get("L")
                log("best_fit: member seed %d ended with its record before the stop took effect: "
                    "kept, L %s (%s)" % (int(seed), m["L"], rec))
                return
        # [the final check's F2] the stop's reason only when the scheduler accepted the deletion
        sd = m.get("stop_deleted")
        why = BFS.STOP_KILLED if (sd and sd.get("accepted")) else BFS.STOP_ENDED
        m["status"] = "killed"
        m["why"] = "member seed %d: %s (last job %s exit %s)" % (int(seed), why, job["id"],
                                                                 job.get("exit_status"))
        log("best_fit: member seed %d %s (job %s exit %s): killed, not resubmitted"
            % (int(seed), why, job["id"], job.get("exit_status")))

    def _write_stopped(self, cfg, st, req, log):
        """BEST_FIT_STOPPED.json: the finalist, the request acted on, every
        member as it ended (block 30, amendment 6)."""
        d = cfg.data
        sub = st["sub"]
        dirs = self._dirs(cfg)
        members, counts = [], {}
        for seed in d["best_fit"]["member_seeds"]:
            m = sub["members"][str(seed)]
            members.append({"seed": int(seed), "status": m["status"], "jobs": list(m["jobs"]),
                            "resubmits": m.get("resubmits", 0), "record": m.get("record"),
                            "L": m.get("L"), "stop_deleted": m.get("stop_deleted")})
            counts[m["status"]] = counts.get(m["status"], 0) + 1
        rec = {"schema": BFS.STOPPED_SCHEMA, "dataset": d["dataset"], "finalist": sub["finalist"],
               "stop_request": dict(req), "members": members, "stopped_utc": CM.utc_now(),
               "config_sha256": cfg.sha256}
        CM.write_json(dirs["stopped"], rec)
        log("best_fit: BEST FIT STOPPED (stop-best-fit): members ok %d, killed %d, cancelled %d%s; "
            "no ensemble; %s" % (counts.get("ok", 0), counts.get("killed", 0),
                                 counts.get("cancelled", 0),
                                 (", failed %d" % counts["failed"]) if counts.get("failed") else "",
                                 dirs["stopped"]))

    def _dry_run_stop_lines(self, cfg, st):
        """The dry run's word on a stop request (block 30, amendment 6); reads
        only."""
        if not self._fits_search_finalist():
            return []
        dirs = self._dirs(cfg)
        sub = st.get("sub") or {}
        req = sub.get("stop_request") or BFS.read_request_at(dirs["stop_request"])
        if req is None:
            return []
        sc, _ = (CM.try_read_json(dirs["search_complete"])
                 if os.path.isfile(dirs["search_complete"]) else (None, None))
        current = _trial_of(sc.get("finalist")) if sc else None
        fin = req.get("finalist")
        if not req.get("problem") and fin is not None and current is not None and fin != current:
            return ["stop (block 30, amendment 6): the stop request %s names trial %s, not the "
                    "search's finalist %s: not acted on" % (dirs["stop_request"], fin, current)]
        return ["stop (block 30, amendment 6): a stop request stands (%s, finalist %s): at its "
                "next tick the sequencer deletes the running member jobs, submits none, cancels "
                "the waiting members and ends the stage once no member job runs (%s; no ensemble)"
                % (req.get("requested_utc") or "?", fin or current or "?", dirs["stopped"])]

    # --------------------------------------------------------- ensemble ---

    def _ensemble(self, cfg, st, log_path, log):
        d = cfg.data
        b = d["best_fit"]
        sub = st["sub"]
        dirs = self._dirs(cfg)
        p = CM.paths_of(cfg)
        files = []
        for seed in b["member_seeds"]:
            pr = self._member_perrow(cfg, seed)
            if pr is None:
                sub["fail"] = "member seed %d has a record but no per-row file" % int(seed)
                return False
            files.append(pr)
        argv = [CM.E.python_in_env(), p["ensemble_tool"], "--out", dirs["ensemble"],
                "--members"] + files
        rc, out = CM.E.run_in_env(d["envs"]["train"], argv, log_path=log_path)
        if rc != 0 or not os.path.isfile(dirs["ensemble"]):
            sub["fail"] = "ensemble NLL failed (exit %d): %s" % (rc, out.strip()[-1500:])
            return False
        ens = CM.read_json(dirs["ensemble"])
        members = []
        for seed in b["member_seeds"]:
            m = sub["members"][str(seed)]
            members.append({"seed": int(seed), "record": m.get("record"), "L": m.get("L"),
                            "jobs": m["jobs"], "resubmits": m["resubmits"],
                            "dir": self._member_dir(cfg, seed)})
        rec = {"schema": "best_fit_complete/1", "dataset": d["dataset"],
               "finalist": sub["finalist"], "split_seed": int(b["split_seed"]),
               "split_fracs": list(d["split"]["fractions"]),
               "member_seeds": [int(x) for x in b["member_seeds"]], "members": members,
               "ensemble": {"M": ens["M"], "n_report": ens["n_report"], "L_bar": ens["L_bar"],
                            "L_members": ens["L_members"], "file": dirs["ensemble"],
                            "formula": ens["formula"]},
               "passes": float(b["passes"]), "epochs": int(b["epochs"]),
               "patience_epochs": int(b["patience_epochs"]),
               "n_posterior_draws": int(b["n_posterior_draws"]),
               "finished_utc": CM.utc_now(), "config_sha256": cfg.sha256}
        CM.write_json(dirs["complete"], rec)
        log("best_fit: BEST FIT COMPLETE: M=%d members, ensemble L_bar %.6f nats/row (members %s)"
            % (ens["M"], ens["L_bar"], ", ".join("%.4f" % x for x in ens["L_members"])))
        return True

    # -------------------------------------------------------- interface ---

    def _log_path(self, cfg):
        return os.path.join(self._dirs(cfg)["jobs"], "login_node.log")

    def start(self, cfg, st, pbs):
        b = cfg.data["best_fit"]
        sub = st["sub"]
        dirs = self._dirs(cfg)
        if not os.path.isfile(dirs["search_complete"]):
            raise RuntimeError("no %s: the search has not completed" % dirs["search_complete"])
        # block 7 (i): before anything is written or submitted
        self._follow_finalist(cfg, st, pbs.log)
        self._finalist(cfg, st)
        for seed in b["member_seeds"]:
            m = sub["members"].setdefault(str(seed), {"jobs": [], "resubmits": 0,
                                                       "status": "waiting"})
            rec = self._member_record(cfg, seed)
            obj = None
            if rec is not None:
                obj, problem = CM.try_read_json(rec)
                if obj is None:
                    # no member job runs at the stage's start: set aside at once
                    self._member_unreadable(cfg, st, seed, rec, problem, pbs.log, grace=False,
                                            then="the member runs again")
            if obj is not None:
                m["status"] = "ok"
                m["record"] = rec
                m["L"] = obj.get("L")
                pbs.log("best_fit: member seed %d already has a record: %s" % (int(seed), rec))
            elif m["status"] == "failed":
                m["status"] = "waiting"                # a --retry: the member again
        sub["phase"] = "members"
        # [block 30 (6)] a stop request: nothing is submitted, the stage stops
        req = self._stop_request(cfg, st, pbs.log)
        if req is not None:
            self._poll_stop(cfg, st, pbs, req, {}, pbs.log)
            return
        self._submit_waiting(cfg, st, pbs)

    def _submit_waiting(self, cfg, st, pbs):
        """The waiting members, in seed order, as long as they fit under
        resources.max_cores (D-099)."""
        b = cfg.data["best_fit"]
        for seed in b["member_seeds"]:
            m = st["sub"]["members"][str(seed)]
            if m["status"] != "waiting":
                continue
            if not pbs.fits(int(b["ncpus"])):
                break
            resume_next = m.pop("resume_next", False)
            self._submit_member(cfg, st, pbs, seed, resume=bool(m["jobs"]) or resume_next)

    def poll(self, cfg, st, pbs):
        b = cfg.data["best_fit"]
        sub = st["sub"]
        log = pbs.log
        for job in st["jobs"]:
            if job.get("finished"):
                continue
            js = pbs.status(job["id"])
            if js.finished:
                job["finished"] = True
                job["exit_status"] = js.exit_status
                job["walltime_s"] = js.walltime_s
                job["state"] = js.state
                job["host"] = getattr(js, "exec_host", None)       # D-111
        by_id = dict((j["id"], j) for j in st["jobs"])
        if sub.get("phase") == "stopped":
            return "finished"                          # [block 30 (6)] stopped at the start
        if sub.get("phase") == "members":
            # [block 30 (6)] a stop request: the members' jobs deleted, nothing submitted
            req = self._stop_request(cfg, st, log)
            if req is not None:
                return self._poll_stop(cfg, st, pbs, req, by_id, log)
            for seed in b["member_seeds"]:
                m = sub["members"][str(seed)]
                if m["status"] != "running" or not m["jobs"]:
                    continue
                job = by_id.get(m["jobs"][-1])
                if job is not None and job.get("finished"):
                    self._finish_member_job(cfg, st, pbs, seed, job, log)
            if sub.get("env_stop"):
                # D-111's guard: environment faults on many nodes in a row
                sub["phase"] = "failed"
                sub["fail"] = sub.pop("env_stop")
                return "finished"
            # D-102: a host cleared from the avoid list by hand is counted again from now
            CM.sync_avoid_list(sub, CM.avoid_file(cfg), log, self.name)
            self._submit_waiting(cfg, st, pbs)
            statuses = [sub["members"][str(s)]["status"] for s in b["member_seeds"]]
            if any(s_ in ("running", "waiting") for s_ in statuses):
                return "running"
            failed = [sub["members"][str(s)] for s in b["member_seeds"]
                      if sub["members"][str(s)]["status"] == "failed"]
            if failed:
                sub["phase"] = "failed"
                sub["fail"] = "; ".join(m.get("why", "member failed") for m in failed)
                return "finished"
            sub["phase"] = "ensemble"
        if sub.get("phase") == "ensemble":
            ok = self._ensemble(cfg, st, self._log_path(cfg), log)
            sub["phase"] = "complete" if ok else "failed"
            return "finished"
        return "finished"

    def verify(self, cfg, st):
        ok, why = self.is_done(cfg)
        if ok:
            return True, why
        fail = st["sub"].get("fail")
        if fail:
            return False, fail
        return False, "killed: " + why

    def on_killed(self, cfg, st, pbs):
        return False

    def dry_run(self, cfg, st):
        d = cfg.data
        b = d["best_fit"]
        dirs = self._dirs(cfg)
        p = CM.paths_of(cfg)
        sim, real = CM.shard_globs(cfg)
        q = CM.qsub_line(cfg, self.job_prefix + "_<tag>_s<k>", b["queue"], b["ncpus"], b["mem"],
                         b["walltime"],
                         os.path.join(dirs["jobs"], "member_seed<k>.<n>.log"),
                         os.path.join(dirs["jobs"], "member_seed<k>.<n>.argv"), p["stage4"],
                         avoid_file=CM.avoid_file(cfg))
        q[2] = "%s_%s_s<k>" % (self.job_prefix, d["dataset"][:6])
        return self._dry_run_root_lines(cfg) + self._dry_run_stop_lines(cfg, st) + [
                "cores (D-099): at most %s member(s) at once -- the cap leaves room for %s of %d "
                "cores each" % (CM.cap_room(cfg, b["ncpus"], len(b["member_seeds"])),
                                CM.cap_room(cfg, b["ncpus"]), int(b["ncpus"])),
                "finalist: the lowest report-split nll of %s" % dirs["search_complete"],
                "members: one job per seed %s, split seed %d, passes %g in %d epochs, patience %d:"
                % (b["member_seeds"], int(b["split_seed"]), float(b["passes"]), int(b["epochs"]),
                   int(b["patience_epochs"])),
                "    " + " ".join(q),
                "    argv: %s %s --arm <finalist's arm> --sim-shards %s%s --out-dir %s/member_seed<k> "
                "--seed <k> --split-seed %d --split-fracs %s --epochs %d --passes %g --patience %d "
                "--buffer-shards %d --threads %d --flow-hidden-layers %d <the finalist's axes> "
                "%s [--resume on a resubmission, at most %d]"
                % (CM.E.python_in_env(), p["runner"], sim, (" --real-shards " + real) if real else "",
                   dirs["root"], int(b["split_seed"]),
                   " ".join(str(f) for f in d["split"]["fractions"]), int(b["epochs"]),
                   float(b["passes"]), int(b["patience_epochs"]), int(d["loader"]["buffer_shards"]),
                   int(b["ncpus"]), int(d["search"]["flow"]["conditioner_hidden_layers"]),
                   # [block 30, amendment 3] the --runner-extra text the member's argv carries,
                   # appended last by the tuner's `argv` (the replicate flags of block 31)
                   RP.runner_extra(cfg, "--n-posterior-draws %d" % int(b["n_posterior_draws"])),
                   int(b["max_resubmits"])),
                "node faults (D-096): %s; checkpoints whose zip CRCs fail are moved aside "
                "before a submission (D-097)"
                % ("a member failed of SIGBUS or a file-system error is resubmitted with --resume "
                   "(within max_resubmits)" if b["resubmit_node_faults"]
                   else "off (best_fit.resubmit_node_faults false): such a member fails the stage"),
                "avoid list (D-102): %s; a host with >= %d node faults in this run is added; a "
                "member that lands there holds its slot %d s and is submitted again at once (not a "
                "resubmission); delete its line to lift the ban"
                % (CM.avoid_file(cfg), CM.AVOID_FAULTS, CM.AVOID_HOLD_S),
                "environment faults (D-111): a member whose job cannot start its environment, or "
                "that PBS cannot start, is submitted again at once (not a resubmission); %d in a "
                "row on %d node(s) stop the stage; every member runs with --resume"
                % (CM.ENV_FAULT_STREAK, CM.ENV_FAULT_HOSTS),
                "ensemble: %s --members <M per-row files> -> %s (L_bar, D-089)"
                % (p["ensemble_tool"], dirs["ensemble"]),
                "artefact: %s" % dirs["complete"]]
