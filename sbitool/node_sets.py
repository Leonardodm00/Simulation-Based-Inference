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

What is averaged (AVERAGED), each with the weight 1/K whatever |I_{n_k}|:
    node       best_u, best_theta: the mean of the K best vectors (a point of no node)
    structure  marginals f_{k,j}(u_j), density in u on the bins of (0, 1); mix_marginals, the same of
               the pooled mixture of the node's windows; the numbers q05, q50, q95, mean, contraction,
               mix_q05, mix_q50, mix_q95 per parameter; r = R_k, the correlation matrix of the draws
    cond       one = c_{k,a}(u_a | u_{-a} = u*_{k,-a}) and two = c_{k,ab}, densities, each at its own
               node's conditioning point u*_k; only when the K nodes' grids are identical arrays
    ccorr      Rc = C_k, the conditional correlation matrix (itself a mean over N conditions)
Never averaged: the eigenvalues and eigenvectors of the stiff and sloppy directions (PER_NODE), and
the sampler's diagnostics, of which the WORST value over the nodes is given (R-hat the largest,
effective sample size the smallest).

Pure ASCII, LF only.
"""

import numpy as np

from sbitool import nodes, stepping
from sbitool import poststruct as PS
from sbitool import progress as PG
from sbitool.problems import Cancelled, Refusal, problem

DONE, FAILED, STALE, NOT_RUN = "done", "failed", "stale", "not_run"
_WORST_FIRST = (FAILED, STALE, NOT_RUN)     # the order in which one node decides the set's state
PER_NODE = ("lambda", "V", "prior_var")     # of `structure`: shown per node only
NAME_INCOMPLETE = "Not every node is computed"
NAME_NO_COMMON_BINS = "The pairs have no common bins"

DENSITY, NUMBER = "density", "number"
AVERAGED = {
    "node": (("best_u", NUMBER), ("best_theta", NUMBER)),
    "sample": (),
    "structure": (("marginals", DENSITY), ("pairs", DENSITY), ("mix_marginals", DENSITY)) + tuple(
        (k, NUMBER) for k in ("q05", "q50", "q95", "mean", "contraction", "mix_q05", "mix_q50",
                              "mix_q95", "r")),
    "cond": (("one", DENSITY), ("two", DENSITY)),
    "ccorr": (("Rc", NUMBER),),
}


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
def _values(step, name, rec):
    """The result `name` of one node's record, as it is averaged."""
    a = rec["arrays"]
    if name in ("marginals", "mix_marginals"):
        counts = a["counts" if name == "marginals" else "mix_counts"]       # (p, bins), of S draws
        return counts / (counts.sum(axis=1, keepdims=True) / counts.shape[1])
    return a[name]


def _worst(records, names):
    """The sampler's diagnostics, never averaged: per parameter the worst over the nodes and whose
    it is (its place in the set); a node of one window has independent draws and no R-hat."""
    rhat = np.stack([r["arrays"]["rhat"] for r in records])
    ess = np.stack([r["arrays"]["ess"] for r in records])
    out = {"ess": {"value": ess.min(axis=0), "node": ess.argmin(axis=0)}, "rhat": None}
    if not np.isnan(rhat).all():
        filled = np.where(np.isnan(rhat), -np.inf, rhat)
        value = filled.max(axis=0)
        out["rhat"] = {"value": np.where(np.isfinite(value), value, np.nan),
                       "node": filled.argmax(axis=0)}
    return out


def _not_mixed(records, names):
    """The nodes whose draws do not mix, or None: they are in the average all the same."""
    bad = [n for n, r in zip(names, records) if r["summary"].get("mixed") is False]
    return None if not bad else {
        "count": len(bad), "of": len(names), "names": bad,
        "line": "the draws of %d of %d nodes do not mix: %s" % (len(bad), len(names),
                                                                ", ".join(bad))}


def average(step, names, records):
    """The averaged view of one step, a pure function of its K >= 2 nodes' records.

    names    the nodes' names; records: theirs of `step`, with arrays, in the same order
    Returns {
      "K", "names",
      "results"    {name of AVERAGED[step]: poststruct.average_nodes' dict, for "cond" with
                   "grid" (p, G) [u]},
      "refused"    {name: problem} of the results that have no average here,
      "not_mixed"  {"count", "of", "names", "line"} or None,
      "worst"      for "sample": {"rhat", "ess": {"value" (p,), "node" (p,) index into names}},
                   else None,
      "order_contraction", "order_angular"  for "structure": the parameters' orders by the averaged
                   contraction and the averaged matrix (None without it), else absent}"""
    out = {"K": len(names), "names": list(names), "results": {}, "refused": {},
           "not_mixed": _not_mixed(records, names),
           "worst": _worst(records, names) if step == "sample" else None}
    grids = [r["arrays"]["grid"] for r in records] if step == "cond" else None
    for name, kind in AVERAGED[step]:
        if name == "pairs":
            # each node's histogram is over the range of its own draws (poststruct.limits)
            out["refused"][name] = problem(
                NAME_NO_COMMON_BINS, "each node's bins span its own draws", "The counts of two "
                "nodes are of different cells: the pairs are shown per node.", severity="report",
                step=step)
            continue
        try:
            got = PS.average_nodes([_values(step, name, r) for r in records], kind, grids)
        except PS.PostStructRefused as exc:
            out["refused"][name] = problem(exc.name, exc.line, exc.what, severity="report",
                                           step=step)
            continue
        out["results"][name] = got if grids is None else dict(got, grid=grids[0])
    if step == "structure":
        c, r = (out["results"].get(k) for k in ("contraction", "r"))
        out["order_contraction"] = None if c is None else PS.order_contraction(c["mean"])
        out["order_angular"] = None if r is None else PS.order_angular(r["mean"])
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
        out["average"] = average(step, s["names"], recs)
    else:
        out["refused"] = problem(NAME_INCOMPLETE, st["line"], "The average is over every chosen "
                                 "node: run the others, or show one node.", severity="report",
                                 step=step)
    out["nodes"] = [dict(row, spec=n["spec"], record=r if arrays or r is None else
                         {k: v for k, v in r.items() if k != "arrays"})
                    for n, row, r in zip(s["nodes"], st["nodes"], recs)]
    return out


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
