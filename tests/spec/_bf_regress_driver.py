"""Driver of test_spec_block30_regression.py (not a test): runs one scripted
best fit (best_fit_A2 of a linddup.json copy) WITHOUT any stop request on the
pipeline tree given as argv[1], in the scratch folder argv[2], with the
configuration file argv[3], and prints one JSON document: every submission,
deletion and log line, the polls' answers, the final stage state, verify's
answer, BEST_FIT_COMPLETE.json, and the stage's dry-run lines -- with the
scratch folder and the UTC times replaced by placeholders, so that the head
and the base commit can be compared byte for byte.

The tuner is stubbed (it writes the member's argv file) and the ensemble tool
replaced by a writer of its output; the scheduler is a recorder. Nothing here
is the code under test.
"""

import json
import os
import re
import sys

PIPE, SCRATCH, CFG = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, PIPE)
sys.dont_write_bytecode = True

import config as C           # noqa: E402
import envs as E             # noqa: E402
import pbs as PBS            # noqa: E402
import stages as S           # noqa: E402
import stages.common as CM   # noqa: E402

TID = "a1b2c3d4e5f6" + "0" * 16


def write_json(path, obj):
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)


def fake_tuner(cfg, args, log_path=None, timeout=None):
    args = [str(a) for a in args]
    if "--argv-file" in args:
        with open(args[args.index("--argv-file") + 1], "w") as fh:
            fh.write(" ".join(a for a in args if not a.startswith(SCRATCH)) + "\n")
    return ""


ENS = []


def fake_env(env_name, argv, cwd=None, log_path=None, timeout=None):
    argv = [str(a) for a in argv]
    ENS.append(len(argv))
    out = argv[argv.index("--out") + 1]
    files = argv[argv.index("--members") + 1:]
    write_json(out, {"M": len(files), "n_report": 7, "L_bar": 1.5, "L_members": [1.6] * len(files),
                     "formula": "-(1/n) sum_i [logsumexp_m(-l_mi) - log M]"})
    return 0, "ENSEMBLE OK"


CM.run_tuner = fake_tuner
E.run_in_env = fake_env


class Rec(object):
    def __init__(self, st):
        self.st, self.n = st, 0
        self.submitted, self.deleted, self.logs, self.states = [], [], [], {}

    def fits(self, n):
        return sum(1 for j in self.st["jobs"] if self.states.get(j["id"], ("F",))[0] == "R") < 3

    def check(self, n):
        return True

    def submit(self, argv, role, log_path=None, cwd=None, env=None, ncpus=None, after=None):
        self.n += 1
        jid = "%d.fake" % (1000 + self.n)
        self.st["jobs"].append({"id": jid, "role": role, "cmd": list(argv), "log": log_path,
                                "ncpus": 48, "submitted_utc": CM.utc_now()})
        self.submitted.append([jid, role])
        self.states[jid] = ("R", None)
        return jid

    def status(self, jid):
        s, e = self.states.get(jid, ("R", None))
        return PBS.JobStatus(jid, s, exit_status=e)

    def log(self, text):
        self.logs.append(str(text))

    def delete(self, jid):
        self.deleted.append(jid)
        return True


def norm(obj):
    text = json.dumps(obj, sort_keys=True)
    text = text.replace(SCRATCH, "<ROOT>")
    text = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", "<UTC>", text)
    return json.loads(text)


def main():
    cfg = C.load_config(CFG)
    d = cfg.data
    stage = [s for s in S.default_graph(cfg) if s.name == "best_fit_A2"][0]
    tune = os.path.join(d["paths"]["tune_root"], "A2", "S-A2-only")
    write_json(os.path.join(tune, "SEARCH_COMPLETE.json"),
               {"campaign": "S-A2-only", "ended_by": "rounds",
                "finalist": {"trial_id": TID, "nll": 1.25, "config": {"lr": 1e-3}},
                "identity": {"n_train": 12, "split_hash": "ab" * 8, "contract_digest": "cd" * 8},
                "n_trials": {"ok": 3}})
    root = os.path.join(d["paths"]["runs_root"], "A2", d["dataset"] + "_best")
    st = {"status": "pending", "jobs": [], "sub": {}, "resubmits": 0}
    rec = Rec(st)
    doc = {"dry_run_before": stage.dry_run(cfg, st)}
    stage.start(cfg, st, rec)
    st["status"] = "running"
    polls = []
    script = {  # per poll: job index (1-based submission order) -> (exit, record L or None, log)
        1: {1: (0, 2.0, None), 2: (271, None, None), 3: (135, None, "Bus error (core dumped)\n")},
    }
    for k in range(1, 30):
        for i, (ex, L, logtext) in script.get(k, {}).items():
            jid, role = rec.submitted[i - 1]
            seed = int(role.split()[2])
            if L is not None:
                write_json(os.path.join(root, "member_seed%d" % seed, "A2_split1_seed%d.json" % seed),
                           {"L": L})
                with open(os.path.join(root, "member_seed%d" % seed,
                                       "A2_split1_seed%d_perrow.npz" % seed), "wb") as fh:
                    fh.write(b"x")
            if logtext:
                job = [j for j in st["jobs"] if j["id"] == jid][0]
                with open(job["log"], "w") as fh:
                    fh.write("RUN_ARGV: host nodeA\n" + logtext)
            rec.states[jid] = ("F", ex)
        if k >= 2:      # from poll 2 on: every running job ends with its record
            for jid, role in rec.submitted:
                if rec.states[jid][0] == "R":
                    seed = int(role.split()[2])
                    md = os.path.join(root, "member_seed%d" % seed)
                    write_json(os.path.join(md, "A2_split1_seed%d.json" % seed), {"L": 2.0 + seed})
                    with open(os.path.join(md, "A2_split1_seed%d_perrow.npz" % seed), "wb") as fh:
                        fh.write(b"x")
                    rec.states[jid] = ("F", 0)
        r = stage.poll(cfg, st, rec)
        polls.append(r)
        if r == "finished":
            break
    doc.update({"submitted": rec.submitted, "deleted": rec.deleted, "logs": rec.logs,
                "polls": polls, "sub": st["sub"], "verify": list(stage.verify(cfg, st)),
                "ensemble_calls": ENS, "files": sorted(os.listdir(root)),
                "dry_run_after": stage.dry_run(cfg, st)})
    with open(os.path.join(root, "BEST_FIT_COMPLETE.json")) as fh:
        bfc = json.load(fh)
    doc["complete"] = bfc
    print(json.dumps(norm(doc), sort_keys=True, indent=1))


main()
