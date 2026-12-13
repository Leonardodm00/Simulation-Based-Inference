"""An independent loop rewrite of specs/LINDDUP_FIRST_LOOK.md sec. 7.1
(H1)-(H9) and of the window rows of amendment 1, written by the tester from
the spec only (not from look_hier.py). Inputs are the files of the
contract: L1's shards (joined in bank order), L4's terms files, the gate's
flags (computed by the caller with ev_gate) and the ANN campaign's
description written by _hier_chain.write_campaign.

Pure python loops in float64 for the sums; numpy only for the quantile m_i
(the spec names numpy.quantile, method inverted_cdf) and for reading.

Pure ASCII, LF only.
"""

import math
import re
import statistics

import numpy as np

CONN = "conn_prob"


def enumerate_levels(win, levels):
    """[{name, by, keys (sorted), label, node_of (list per window), parent
    (list per node), cls (list per node)}] in the configuration's order."""
    n = len(win["rows"])
    out = []
    for e in levels:
        by = list(e["by"])
        kt = [tuple(int(win[b][i]) for b in by) for i in range(n)]
        keys = sorted(set(kt))
        idx = dict((k, j) for j, k in enumerate(keys))
        node_of = [idx[k] for k in kt]
        labels = [";".join("%s=%d" % (b, v) for b, v in zip(by, k)) for k in keys]
        cls = []
        for j in range(len(keys)):
            cs = set(int(win["cls"][i]) for i in range(n) if node_of[i] == j)
            assert len(cs) == 1
            cls.append(cs.pop())
        out.append({"name": e["name"], "by": by, "keys": keys, "labels": labels,
                    "node_of": node_of, "cls": cls, "parent": [-1] * len(keys)})
    for a, b in zip(out[:-1], out[1:]):
        for j in range(len(a["keys"])):
            ups = set(b["node_of"][i] for i in range(n) if a["node_of"][i] == j)
            assert len(ups) == 1
            a["parent"][j] = ups.pop()
    return out


def medians(draws):
    d = np.asarray(draws, dtype=np.float64)
    return np.quantile(d, 0.5, axis=1, method="inverted_cdf")


def sd(values):
    return statistics.stdev(values) if len(values) >= 2 else float("nan")


def to_phys(u, bounds, names, ann):
    """(E5)-(E6) by hand: t = lo + u (hi - lo); v = exp(t) on a log axis."""
    t, v = [], []
    for k, nm in enumerate(names):
        lo, hi = float(bounds[k][0]), float(bounds[k][1])
        tk = lo + float(u[k]) * (hi - lo)
        t.append(tk)
        is_log = nm != CONN and ann["cols"][nm] in ann["log"]
        v.append(math.exp(tk) if is_log else tk)
    return t, v


def vec37(t, names, ann):
    th = list(ann["theta_const"])
    pa = list(ann["params_const"])
    for k, nm in enumerate(names):
        if nm == CONN:
            continue
        c = ann["cols"][nm]
        th[c] = t[k]
        f = math.exp(t[k]) if c in ann["log"] else t[k]
        pa[c] = ann["s"][nm] * f
    return th, pa


def unit_tag(nm, ann):
    if nm == CONN:
        return "1"
    return re.sub(r"[^A-Za-z0-9]", "_", ann["units"][ann["cols"][nm]])


def reference(win, terms, flag, levels, exclude, control, names, bounds, ann, replay_levels,
              replay_seeds):
    """Returns dict: windows (rows of dicts), nodes (rows of dicts, the CSV
    order), sets (rows of dicts), counts."""
    n = len(win["rows"])
    rows = [int(r) for r in win["rows"]]
    contam = [bool(c) for c in win["contaminated"]]
    used = [(not contam[i]) and (not (exclude and bool(flag[i]))) for i in range(n)]
    med = medians(win["draws"])
    lv = enumerate_levels(win, levels)
    L = len(lv)
    p = len(names)
    top_of_window = [None] * n
    for i in range(n):
        top_of_window[i] = lv[-1]["node_of"][i]
    # per group: column of each bank row
    gcol = {}
    for g, (arr, _js) in terms.items():
        gcol[g] = dict((int(r), c) for c, r in enumerate(arr["rows"]))
    win_index = dict((r, i) for i, r in enumerate(rows))

    def jraw(g, members_rows, c):
        arr = terms[g][0]
        s = 0.0
        for r in members_rows:
            s += float(arr["terms"][c, gcol[g][r]])
        return s

    res = []          # per level: list of dict per node
    nonfinite = 0
    for l in range(L):
        level = []
        for j in range(len(lv[l]["keys"])):
            wins = [i for i in range(n) if lv[l]["node_of"][i] == j]
            g = top_of_window[wins[0]]
            arr = terms[g][0]
            I = [rows[i] for i in wins if used[i]]
            Iset = set(I)
            C = [c for c in range(arr["cand_win"].shape[0])
                 if int(arr["rows"][int(arr["cand_win"][c])]) in Iset]
            best, best_key, best_J = -1, None, None
            for c in C:
                Jc = jraw(g, I, c)
                if not math.isfinite(Jc):
                    nonfinite += 1
                    continue
                key = (-Jc, int(arr["rows"][int(arr["cand_win"][c])]), int(arr["cand_rank"][c]))
                if best_key is None or key < best_key:
                    best, best_key, best_J = c, key, Jc
            level.append({"wins": wins, "g": g, "I": I, "C": C, "pick": best, "J": best_J})
        res.append(level)
    # (H6)
    for l in range(L):
        for j, nd in enumerate(res[l]):
            nd["loss"] = float("nan")
            if l == L - 1 or nd["pick"] < 0:
                continue
            par = res[l + 1][lv[l]["parent"][j]]
            if par["pick"] < 0:
                continue
            a = jraw(nd["g"], nd["I"], nd["pick"])
            b = jraw(nd["g"], nd["I"], par["pick"])
            v = (a - b) / len(nd["I"])
            nd["loss"] = v if math.isfinite(v) else float("nan")
    # u per node
    for l in range(L):
        for nd in res[l]:
            if nd["pick"] >= 0:
                nd["u"] = [float(x) for x in terms[nd["g"]][0]["cand_u"][nd["pick"]]]
            else:
                nd["u"] = None
    # (H7)
    for l in range(L):
        for j, nd in enumerate(res[l]):
            uw = [i for i in nd["wins"] if used[i]]
            nd["s"] = [sd([float(med[i, k]) for i in uw]) for k in range(p)]
            if l == 0:
                nd["d"] = [float("nan")] * p
            else:
                ch = [res[l - 1][c] for c in range(len(res[l - 1]))
                      if lv[l - 1]["parent"][c] == j and res[l - 1][c]["u"] is not None]
                nd["d"] = [sd([c["u"][k] for c in ch]) for k in range(p)]
    # tables
    wrows, nrows, srows = [], [], []
    for i in range(n):
        wrows.append({"row": rows[i], "used": used[i], "flag": bool(flag[i]),
                      "m": [float(x) for x in med[i]]})
    for i in range(n):
        g = top_of_window[i]
        arr = terms[g][0]
        region = lv[0]["node_of"][i]
        d = {"level": "window", "node": "row=%d" % rows[i], "parent": lv[0]["labels"][region],
             "group": g, "cls": int(win["cls"][i]), "control": int(win["cls"][i]) == control,
             "n_windows": 1, "n_contaminated": int(contam[i]),
             "n_flagged": int(bool(flag[i]) and not contam[i]), "n_used": int(used[i])}
        if contam[i]:
            d.update(n_candidates=0, has_set=False, joint=float("nan"), loss=float("nan"),
                     u=None, cand_row=None, cand_draw=None, cand_rank=None)
        else:
            col = gcol[g][rows[i]]
            mine = [c for c in range(arr["cand_win"].shape[0]) if int(arr["cand_win"][c]) == col]
            first = [c for c in mine if int(arr["cand_rank"][c]) == 0][0]
            joint = float(arr["terms"][first, col])
            loss = float("nan")
            rp = res[0][region]["pick"]
            if used[i] and rp >= 0:
                loss = joint - float(arr["terms"][rp, col])
                loss = loss if math.isfinite(loss) else float("nan")
            d.update(n_candidates=len(mine), has_set=True, joint=joint, loss=loss,
                     u=[float(x) for x in arr["cand_u"][first]], cand_row=rows[i],
                     cand_draw=int(arr["cand_draw"][first]), cand_rank=0)
        d["jpw"] = d["joint"]
        d["s"] = [float("nan")] * p
        d["d"] = [float("nan")] * p
        nrows.append(d)
    without = {"window": [r["node"] for r in nrows if not r["has_set"]]}
    for l in range(L):
        name = lv[l]["name"]
        without[name] = []
        for j, nd in enumerate(res[l]):
            arr = terms[nd["g"]][0]
            has = nd["pick"] >= 0
            d = {"level": name, "node": lv[l]["labels"][j],
                 "parent": lv[l + 1]["labels"][lv[l]["parent"][j]] if l < L - 1 else "",
                 "group": nd["g"], "cls": lv[l]["cls"][j], "control": lv[l]["cls"][j] == control,
                 "n_windows": len(nd["wins"]),
                 "n_contaminated": sum(1 for i in nd["wins"] if contam[i]),
                 "n_flagged": sum(1 for i in nd["wins"] if flag[i] and not contam[i]),
                 "n_used": len(nd["I"]), "n_candidates": len(nd["C"]), "has_set": has,
                 "joint": nd["J"] if has else float("nan"),
                 "jpw": nd["J"] / len(nd["I"]) if has else float("nan"),
                 "loss": nd["loss"], "u": nd["u"],
                 "cand_row": int(arr["rows"][int(arr["cand_win"][nd["pick"]])]) if has else None,
                 "cand_draw": int(arr["cand_draw"][nd["pick"]]) if has else None,
                 "cand_rank": int(arr["cand_rank"][nd["pick"]]) if has else None,
                 "s": nd["s"] if has else [float("nan")] * p,
                 "d": nd["d"] if has else [float("nan")] * p}
            nrows.append(d)
            if not has:
                without[name].append(d["node"])
                continue
            if name in replay_levels:
                t, v = to_phys(nd["u"], bounds, names, ann)
                th, pa = vec37(t, names, ann)
                srows.append({"set_id": "%s:%s" % (name, d["node"]), "level": name,
                              "node": d["node"], "group": nd["g"], "cls": d["cls"],
                              "control": d["control"], "n_used": d["n_used"],
                              "n_seeds": replay_seeds, "joint": d["joint"], "jpw": d["jpw"],
                              "u": nd["u"], "v": v, "theta37": th, "params37": pa})
    for d in nrows:
        d["v"] = to_phys(d["u"], bounds, names, ann)[1] if d["u"] is not None else None
    counts = {"n_windows": n, "n_contaminated": sum(contam),
              "n_flagged": sum(1 for i in range(n) if flag[i] and not contam[i]),
              "n_used": sum(used), "nonfinite_joint": nonfinite,
              "nodes_per_level": dict([("window", n)] + [(x["name"], len(x["keys"])) for x in lv]),
              "nodes_without_set": without, "replay_sets": len(srows),
              "replay_simulations": len(srows) * replay_seeds}
    return {"windows": wrows, "nodes": nrows, "sets": srows, "counts": counts, "levels": lv}
