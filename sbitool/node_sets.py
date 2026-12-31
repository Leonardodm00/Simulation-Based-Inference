"""Block E8: the steps of Posteriors on a SET of nodes of one level, and the average over them
(specs/SPEC.md "Blocks E8, V3d, G4c"; D-350).

A set {n_1, ..., n_K} is described and resolved by nodes.py. It has NO record: every record is a
node's, as posteriors.py writes it, so a node computed for one set is found done by every other,
and what this module gives of a set is worked out from its nodes' records when it is asked for.
posteriors.py's functions hand a set of two nodes or more over to the function of the same name
here; a set of one node never comes here, it IS that node.

Notation (posteriors.py's and poststruct.py's; units in brackets)
    p, u          parameters; u in (0, 1)^p, the parameters rescaled to the unit box
    x_i           window i; q_E(u | x_i) the ensemble's density of u given window i alone
    n_k, I_{n_k}  the k-th node of the set in the hierarchy's order, k = 1 .. K; its windows
    pi_{n_k}(u)   (1 / Z_{n_k}) prod_{i in I_{n_k}} q_E(u | x_i), node n_k's own posterior
    s_k, s_bar    a result of node n_k; s_bar = (1/K) sum_k s_k (poststruct.average_nodes)

What is averaged, each with the weight 1/K whatever |I_{n_k}|:
    node       best_u, best_theta: the mean of the K best vectors (a point of no node)
    structure  marginals f_{k,j}(u_j) on the records' bins of (0, 1), and mix_marginals, the same
               of the pooled mixture of the node's windows; pairs g_{k,jl}(u_j, u_l), the nodes'
               DRAWS counted again on common bins (poststruct.pairs_on_common_bins), a node's own
               table being over the range of its own draws; NUMBERS per parameter; r = R_k, the
               correlation matrix of the draws
    cond       c_{k,a}(u_a | u_{-a} = u*_{k,-a}) and c_{k,ab}(u_a, u_b | u_{-ab} = u*_{k,-ab}), each
               at its own node's conditioning point u*_k and on its own node's grid: brought to
               common points by conditionals.on_common_knots (exact) and on_common_grid (bilinear;
               a pair that a node would hold too few cells of is withheld); one that a node's own
               grid does not resolve is withheld too
    ccorr      Rc = C_k, the conditional correlation matrix (itself a mean over N conditions), a
               pair only where all K nodes have it
Never averaged: the eigenvalues and eigenvectors of the stiff and sloppy directions (PER_NODE), and
the sampler's diagnostics, of which the WORST value over the nodes is given (R-hat the largest,
effective sample size the smallest).

Pure ASCII, LF only.
"""

import numpy as np

from sbitool import conditionals as CO
from sbitool import nodes, stepping
from sbitool import poststruct as PS
from sbitool import progress as PG
from sbitool.problems import Cancelled, Refusal, problem

DONE, FAILED, STALE, NOT_RUN = "done", "failed", "stale", "not_run"
_WORST_FIRST = (FAILED, STALE, NOT_RUN)     # the order in which one node decides the set's state
PER_NODE = ("lambda", "V", "prior_var")     # of `structure`: shown per node only
NAME_INCOMPLETE = "Not every node is computed"
_EVERY_NODE = "The average is over every chosen node: run the others, or show one node."
NAME_COMMON_GRID = "Some pairs have no average"
NAME_HOLES = "Not resolved in every node"

DENSITY, NUMBER = "density", "number"       # poststruct.average_nodes' kinds
NUMBERS = ("q05", "q50", "q95", "mean", "sd", "contraction", "mix_q05", "mix_q50", "mix_q95", "r")


# ------------------------------------------------------------------ helpers
def _po():
    from sbitool import posteriors      # posteriors imports this module
    return posteriors


def _node_step(step):
    """Refuses a step that is not a node's, as posteriors.run does for one node."""
    PO = _po()
    PO._step_known(step)
    if step not in PO.NODE_STEPS:
        raise PO.PosteriorsRefused(PO._step(step).name, "a step of %s, not of a set of nodes"
                                   % PO.SUBJECT[False], "Choose %s." % PO.SUBJECT[False])


def _named(node, exc):
    """The refusal `exc` of one node, with the node's name before its line."""
    out = _po().PosteriorsRefused(exc.name, "%s: %s" % (node["name"], exc.line), exc.what,
                                  key=exc.key, problems=exc.problems, values=exc.values)
    return out


def _subject(node):
    return nodes.PREFIX + node["id"]


# ------------------------------------------------------------------ the state
def state_of(states):
    """(state, k) of a step for a set from its nodes' states: done if and only if every node is;
    else failed if one failed, else stale if one is stale, else not run. k: how many are done.
    (A failure leaves no record: only a caller that knows of one passes "failed".)"""
    k = sum(s == DONE for s in states)
    return next((w for w in _WORST_FIRST if w in states), DONE), k


def _line(k, K):
    return "%d of %d nodes computed" % (k, K)


def _state(s, members):
    """The state of one step: `members` [{"state", "reasons"}] in the set's order."""
    state, k = state_of([m["state"] for m in members])
    rows = [{"name": n["name"], "subject": _subject(n), "state": m["state"],
             "reasons": list(m["reasons"])} for n, m in zip(s["nodes"], members)]
    return {"state": state, "reasons": ["%s: %s" % (r["name"], t) for r in rows
                                        for t in r["reasons"]],
            "done": k, "of": len(rows), "line": _line(k, len(rows)), "nodes": rows}


def states(project, s, params=None):
    """{step id: {"state", "reasons" (each after its node's name), "done": k, "of": K, "line":
    "k of K nodes computed", "nodes": [{"name", "subject", "state", "reasons"}]}}."""
    each = [_po().states(project, n["spec"], params) for n in s["nodes"]]
    return {step: _state(s, [e[step] for e in each]) for step in each[0]}


def state(project, s, step, params=None):
    _node_step(step)
    return states(project, s, params)[step]


# ------------------------------------------------------------------ running
def _telling(progress, node, k, K):
    """`progress` with the node added to the record's `detail`: {"node", "index", "of", "line"}."""
    if progress is None:
        return None
    more = {"node": node["name"], "index": k, "of": K, "line": "%s, %d of %d" % (node["name"], k, K)}
    return lambda rec: progress(dict(rec, detail=dict(rec["detail"] or {}, **more)))


def run(project, s, step, params=None, progress=None, cancel=None, route="local"):
    """posteriors.run for each node in the set's order, those already done left out; `read` without
    the arrays. A cancel stops at the node under way and a refusal at the node that is refused,
    named in its line: the nodes finished before keep their records."""
    PO = _po()
    _node_step(step)
    K = len(s["nodes"])
    nodes.save_set(project, s)
    for k, node in enumerate(s["nodes"], 1):
        try:
            stepping.check(cancel, PO._step(step).name)
            if PO.state(project, node["spec"], step, params)["state"] == DONE:
                continue
            tell = _telling(progress, node, k, K)
            if tell is not None:            # the name at once: some steps report nothing
                PG.Reporter("%s:%s" % (PO.LAYOUT_ID, step), [PO._step(step).name],
                            callback=tell).start(PO._step(step).name)
            PO.run(project, node["spec"], step, params, tell, cancel, route)
        except Cancelled as exc:
            raise Cancelled(exc.line, "%s Stopped at %s, %d of %d; the nodes finished before it are "
                            "kept." % (exc.what, node["name"], k, K)) from None
        except Refusal as exc:
            raise _named(node, exc) from exc
    return read(project, s, step, params, arrays=False)


def _of_a_node(what):
    raise _po().PosteriorsRefused("Parts", "a set of nodes has no %s" % what,
                                  "Parts are a node's: ask for each of its nodes.")


def run_part(project, s, step, *_a, **_k):
    _of_a_node("part")


def merge(project, s, step, *_a, **_k):
    _of_a_node("merge")


def parts(project, s, step, params=None):
    """posteriors.parts summed over the nodes."""
    each = [_each(node, _po().parts, project, node["spec"], step, params) for node in s["nodes"]]
    return {k: sum(e[k] for e in each) for k in each[0]}


def _each(node, fn, *args):
    try:
        return fn(*args)
    except Refusal as exc:
        raise _named(node, exc) from exc


# ------------------------------------------------------------------ the average
def _density(counts):
    """(p, bins) density in u of the counts of S draws on equal bins of (0, 1), as
    poststruct.marginals gives it."""
    return counts / (counts.sum(axis=1, keepdims=True) / counts.shape[1])


def _worst(records):
    """The sampler's diagnostics, never averaged: per parameter the worst over the nodes and whose
    it is (its place in the set). A node of one window has independent draws and no R-hat: None when
    no node has one."""
    rhat = np.stack([r["arrays"]["rhat"] for r in records])
    ess = np.stack([r["arrays"]["ess"] for r in records])
    out = {"ess": {"value": ess.min(axis=0), "node": ess.argmin(axis=0)}, "rhat": None}
    if not np.isnan(rhat).all():
        filled = np.where(np.isnan(rhat), -np.inf, rhat)
        out["rhat"] = {"value": filled.max(axis=0), "node": filled.argmax(axis=0)}
    return out


def _not_mixed(records, names):
    """The nodes whose draws do not mix, or None: they are in the average all the same."""
    bad = [n for n, r in zip(names, records) if r["summary"].get("mixed") is False]
    return None if not bad else {
        "count": len(bad), "of": len(names), "names": bad,
        "line": "the draws of %d of %d nodes do not mix: %s" % (len(bad), len(names),
                                                                ", ".join(bad))}


def _numbers(names, arrays, holes=()):
    return {k: PS.average_nodes([a[k] for a in arrays], NUMBER, holes=k in holes) for k in names}


def _average_structure(arrays, draws):
    out = {"marginals": PS.average_nodes([_density(a["counts"]) for a in arrays], DENSITY),
           "mix_marginals": PS.average_nodes([_density(a["mix_counts"]) for a in arrays], DENSITY)}
    lim, tables = PS.pairs_on_common_bins(draws, [a["lim"] for a in arrays])
    out["pairs"] = dict(PS.average_nodes(tables, DENSITY), lim=lim)
    out.update(_numbers(NUMBERS, arrays, holes=("r",)))
    return out, {}


def _average_cond(arrays, only=None):
    """`one` and `two` of `average`. A conditional that the OWN grid of one node does not resolve
    (conditionals.resolved, block E3's rule) has no average, as a cell of C_bar has none.
    only: None, or the indices of the pairs whose tables are wanted; the others stay empty."""
    PO, (p, G) = _po(), arrays[0]["grid"].shape
    ab = CO.pairs(p)
    lacks1, lacks2 = (sum((~CO.resolved(a[k])).astype(np.int64) for a in arrays)
                      for k in ("narrow_one", "narrow_two"))
    one = {"kind": DENSITY, "knots": [], "mean": [], "min": [], "max": [],
           "withheld": lacks1 > 0, "n_unresolved": lacks1}
    two = {"kind": DENSITY, "grid": np.empty((p, G)), "withheld": lacks2 > 0,
           "n_unresolved": lacks2}
    for k in range(p):
        knots, values = CO.on_common_knots([a["grid"][k] for a in arrays],
                                           [a["one"][k] for a in arrays])
        got = PS.average_nodes(values, DENSITY)
        one["knots"].append(knots)
        for q in ("mean", "min", "max"):
            one[q].append(np.full(knots.size, np.nan) if lacks1[k] else got[q])
        two["grid"][k] = np.linspace(knots[0], knots[-1], G)
    two.update((k, np.full((len(ab), G, G), np.nan)) for k in ("mean", "min", "max"))
    for i, (a, b) in enumerate(ab):
        if two["withheld"][i] or only is not None and i not in only:
            continue
        common = CO.on_common_grid([q["grid"][a] for q in arrays], [q["grid"][b] for q in arrays],
                                   [q["two"][i] for q in arrays], G)
        if common is None:
            two["withheld"][i] = True
            continue
        got = PS.average_nodes(common[2], DENSITY)
        for k in ("mean", "min", "max"):
            two[k][i] = got[k]
    told, own, apart = {}, int((lacks2 > 0).sum()), int((two["withheld"] & (lacks2 == 0)).sum())
    if one["withheld"].any():
        n = int(one["withheld"].sum())
        told["one"] = problem(
            NAME_HOLES, "%d of %d parameters: not resolved in every node" % (n, p), "At least one "
            "node's own grid does not resolve them, so they have no average: use a finer grid.",
            key=PO.K_GRID, severity="report", values={"withheld": n, "parameters": p, "grid": G},
            step="cond")
    if own or apart:
        told["two"] = problem(
            NAME_COMMON_GRID, "of %d pairs %s" % (len(ab), " and ".join(
                "%d %s" % q for q in ((own, "not resolved in every node"),
                                      (apart, "not resolved on the common grid")) if q[0])),
            "At least one node's own grid does not resolve them, or the nodes lie so far apart that "
            "one covers fewer than %d cells of a grid over all of them: these pairs are shown per "
            "node. Use a finer grid, or fewer nodes." % CO.MIN_COMMON_CELLS, key=PO.K_GRID,
            severity="report", values={"withheld": own + apart, "own_grid": own,
                                       "common_grid": apart, "pairs": len(ab), "grid": G},
            step="cond")
    return {"one": one, "two": two}, told


def _average_ccorr(records):
    arrays = [r["arrays"] for r in records]
    share = PS.average_nodes([r["summary"]["unresolved_share"] for r in records], NUMBER)
    C = PS.average_nodes([a["Rc"] for a in arrays], NUMBER, holes=True)
    n, told = int(np.triu(C["n_missing"] > 0, 1).sum()), {}
    if n:
        told["Rc"] = problem(
            NAME_HOLES, "%d of %d pairs" % (n, len(CO.pairs(len(C["mean"])))), "At least one node's "
            "grid does not resolve them, so the average leaves them empty: use a finer grid.",
            key=_po().K_GRID, severity="report", step="ccorr")
    return {"Rc": C, "unresolved_share": share}, told


def average(step, names, records, samples=None):
    """The averaged view of one step, a pure function of its K >= 2 nodes' records.

    names    the nodes' names; records: theirs of `step`, with arrays, in the same order; samples:
             for "structure" also their records `sample`, whose draws the pairs are counted from

    Returns {"K", "names",
      "results"    {name: average}, each poststruct.average_nodes' dict: "kind", "mean", "min",
                   "max", for a number also "sd"; all in u, float64. Beside them
                     structure  marginals, mix_marginals (p, bins) on equal bins of (0, 1); pairs
                                (n_pairs, 20, 20) with "lim" (p, 2), the common range; the NUMBERS
                                (p,), and r (p, p) with "n_missing" (p, p)
                     cond       one: "knots", "mean", "min", "max" are LISTS of p arrays (n_a,), one
                                per parameter; two: (n_pairs, G, G), with "grid" (p, G). Both with
                                "withheld" (p,) or (n_pairs,), where the values are NaN, and
                                "n_unresolved" (the same shape), how many nodes' OWN grids do not
                                resolve it: one is enough to withhold; a pair withheld with 0 there
                                is not resolved on the common grid
                     ccorr      Rc (p, p) with "n_missing" (p, p): NaN where it is not 0;
                                unresolved_share, a number: of the nodes' N n_pairs conditionals
                     node       best_u, best_theta (p,)
                     sample     nothing
      "problems"   {name: problem} of a result that is there in part
      "not_mixed"  {"count", "of", "names", "line"}, or None
      "worst"      for "sample" {"rhat" (or None), "ess": {"value" (p,), "node" (p,) index into
                   names}}, else None
      "points", "point"   for "cond" only, per node and not averaged: (K, p), row k the conditioning
                   point u*_k of node n_k, in u; and K times "draw" or "best", what that point is
      "order_contraction", "order_angular"   for "structure" only: the parameters' orders (p,) by the
                   averaged contraction and by the averaged matrix, as poststruct orders one node's}"""
    arrays = [r["arrays"] for r in records]
    out = {"K": len(names), "names": list(names), "results": {}, "problems": {},
           "not_mixed": _not_mixed(records, names),
           "worst": _worst(records) if step == "sample" else None}
    if step == "node":
        out["results"] = _numbers(("best_u", "best_theta"), arrays)
    elif step == "structure":
        out["results"], out["problems"] = _average_structure(
            arrays, [s["arrays"]["u"].astype(np.float64) for s in samples])
        out["order_contraction"] = PS.order_contraction(out["results"]["contraction"]["mean"])
        out["order_angular"] = PS.order_angular(out["results"]["r"]["mean"])
    elif step == "cond":
        out["results"], out["problems"] = _average_cond(arrays)
        out["points"] = np.stack([a["u_star"] for a in arrays]).astype(np.float64)
        out["point"] = [r["summary"]["point"] for r in records]
    elif step == "ccorr":
        out["results"], out["problems"] = _average_ccorr(records)
    return out


def read(project, s, step, params=None, arrays=True):
    """What a step holds for the set, or None when no node has a record of it.

    {"subject": "nodes:<id>", "spec", "level", "K", "step",
     "state", "reasons", "done", "of", "line"      `states`' of this step under `params`,
     "nodes": [{"name", "subject", "spec", "state", "reasons", "record": posteriors.read's record
               or None}], in the set's order; its "arrays" only when `arrays`,
     "average": `average`'s dict, or None,
     "refused": None, or the problem that says why there is no average: not every node is done
               under the values in force (never an average of some of them),
     "per_node": the names of the record's arrays that have no averaged form by definition}"""
    PO = _po()
    st = state(project, s, step, params)
    recs = [PO.read(project, n["spec"], step) for n in s["nodes"]]
    if all(r is None for r in recs):
        return None
    out = {"subject": nodes.SET_PREFIX + s["id"], "spec": s["spec"], "level": s["level"],
           "K": len(recs), "step": step, "average": None, "refused": None,
           "per_node": list(PER_NODE) if step == "structure" else []}
    out.update((k, st[k]) for k in ("state", "reasons", "done", "of", "line"))
    if st["state"] == DONE and all(r is not None for r in recs):
        out["average"] = average(step, s["names"], recs, None if step != "structure" else [
            PO.read(project, n["spec"], "sample") for n in s["nodes"]])
    else:
        out["refused"] = problem(NAME_INCOMPLETE, st["line"], _EVERY_NODE, severity="report",
                                 step=step)
    out["nodes"] = [dict(row, spec=n["spec"], record=r if arrays or r is None else
                         {k: v for k, v in r.items() if k != "arrays"})
                    for n, row, r in zip(s["nodes"], st["nodes"], recs)]
    return out


def average_pairs(project, s, pairs, params=None):
    """The averaged two-dimensional conditionals of the pairs asked for, as `read`'s average of
    "cond" holds them in "two", without the others: {
      "pairs"     the pairs [[a, b], ...], 0 <= a < b < p, as asked
      "mean"      (n, G, G) float32, axis a first, on the rows a and b of two's "grid"; NaN where
                  "withheld" (n,)
      "digests"   the digest of each node's record `cond`: those of `read` if nothing ran since}
    Refused with `read`'s own problem when there is no average."""
    PO = _po()
    st = state(project, s, "cond", params)
    recs = [PO.read(project, n["spec"], "cond") for n in s["nodes"]]
    if st["state"] != DONE or any(r is None for r in recs):
        raise PO.PosteriorsRefused(NAME_INCOMPLETE, st["line"], _EVERY_NODE)
    known = [tuple(ab) for ab in CO.pairs(recs[0]["arrays"]["grid"].shape[0]).tolist()]
    ok = isinstance(pairs, (list, tuple)) and len(pairs) > 0
    at = [known.index(tuple(q)) if isinstance(q, (list, tuple)) and tuple(q) in known else None
          for q in (pairs if ok else ())]
    if not ok or None in at:
        raise PO.PosteriorsRefused("The pairs", "not a list of pairs of parameters", "Each is "
                                   "[a, b] with 0 <= a < b < %d." % (known[-1][1] + 1))
    two = _average_cond([r["arrays"] for r in recs], set(at))[0]["two"]
    return {"pairs": [list(known[i]) for i in at], "mean": two["mean"][at].astype(np.float32),
            "withheld": two["withheld"][at], "digests": [r["digest"] for r in recs]}


# ------------------------------------------------------------------ problems, cost, plan
def _problems(project, s, params=None):
    """posteriors.problems of every node: what is the same for all of them once, the rest with the
    node's name before its line."""
    each = [_po().problems(project, n["spec"], params) for n in s["nodes"]]
    out = []
    for node, mine in zip(s["nodes"], each):
        for p in mine:
            if not all(p in e for e in each):
                p = dict(p, line="%s: %s" % (node["name"], p["line"]))
            if p not in out:
                out.append(p)
    return out


def expected_cost(project, s, step, params=None):
    """posteriors.expected_cost summed over the nodes still to run (0 s when all are done):
    "seconds" None when one of them has no estimate; "nodes": [{"name", "subject", and that
    node's own estimate}]."""
    PO = _po()
    _node_step(step)
    left = [n for n in s["nodes"] if PO.state(project, n["spec"], step, params)["state"] != DONE]
    each = [_each(n, PO.expected_cost, project, n["spec"], step, params) for n in left]
    seconds = None if any(e["seconds"] is None for e in each) else \
        float(sum(e["seconds"] for e in each))
    notes = list(dict.fromkeys(e["note"] for e in each if e["note"]))
    out = PO._cost(seconds, max(1, sum(e["parts"] for e in each)), None, "; ".join(
        ["%d of %d nodes still to run" % (len(left), len(s["nodes"]))] + notes))
    if each and seconds is not None:
        out["basis"].update(calls=sum(e["basis"]["calls"] for e in each), p=each[0]["basis"]["p"])
    return dict(out, nodes=[dict(e, name=n["name"], subject=_subject(n))
                            for n, e in zip(left, each)])


def job_plan(project, s, step, params=None, n_parts=None):
    """{"array": the tasks of all the nodes, "nodes": [posteriors.job_plan's dict with "name",
    "subject"]}: a job for a set is a job for its nodes (jobs.py)."""
    each = [dict(_each(n, _po().job_plan, project, n["spec"], step, params, n_parts),
                 name=n["name"], subject=_subject(n)) for n in s["nodes"]]
    return {"array": sum(e["array"] for e in each), "nodes": each}


def nodes_to_run(project, s, steps, params=None):
    """The descriptions of the set's nodes of which one of `steps` is not done; all of them when
    every one is (a job asked for again, as for one node)."""
    left = []
    for n in s["nodes"]:
        st = _po().states(project, n["spec"], params)
        if any(st[x]["state"] != DONE for x in steps if x in st):
            left.append(n["spec"])
    return left or [n["spec"] for n in s["nodes"]]
