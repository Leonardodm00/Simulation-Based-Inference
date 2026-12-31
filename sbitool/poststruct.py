"""Block 84: the node's posterior -- density, draws and structure (specs/SPEC.md block 84
and the orchestrator's rulings P4 and P5 of 2026-12-22).

The posterior pi_n of a hierarchy node n (a set of windows) as an object with a log density;
its candidates and best vector; draws from it by sbi's vectorised slice sampler, resumable;
the diagnostic that says whether the draws can be used; and, from draws, the marginals, pairs,
correlations and stiff / sloppy directions. Arrays in, arrays out: projects, recordings,
records and configuration keys are block 89's.

Libraries: sbi.samplers.mcmc.slice_numpy.SliceSamplerVectorized (the sampler), numpy
(quantile, histogram, histogram2d, corrcoef, cov, linalg.eigh, fft), scipy.stats (rankdata,
norm.ppf), scipy.special.logsumexp. Custom, each marked `# Custom:` with its reason: the
product density (NodeDensity) and the mixing diagnostic (mixing).

Notation (units in brackets; shapes in parentheses; axes 0-based in arrays)
    p, M, d_z     parameters; members of the ensemble; the embedding's size
    u             (p,) a point of the open unit box (0,1)^p, THE coordinate of this module; the prior
                  is uniform on the box
    theta_k       lo_k + u_k (hi_k - lo_k), the physical value [the parameter's unit]
    I_n, |I_n|    the node's used windows and their number (`n_used`)
    z_{m,i}       (d_z,) member m's embedding of window i
    q_m(u | x_i)  member m's density in u given window i (through z_{m,i})
    log q_E       log q_E(u | x_i) = logsumexp_m log q_m(u | x_i) - log M  [nats]          (E1)
    J_n(u)        sum_{i in I_n} log q_E(u | x_i) in the box, -infinity outside [nats]     (E2)
    pi_n(u)       exp(J_n(u)) / Z_n; Z_n is never computed                                 (E3)
    C_n, u_n      the candidates (each window's K_h draws of highest log q_E) and the best vector,
                  u_n = argmax_{u in C_n} J_n(u)
    u^(s)         s = 1..S, draws from pi_n; C chains of K kept draws each

Pure ASCII, LF only.
"""

import math
import numbers
import time

import numpy as np
from scipy.special import logsumexp
from scipy.stats import norm, rankdata

from sbitool.problems import Cancelled, Refusal

# ------------------------------------------------------------ constants

MAX_PAIRS = 20000         # (point, window) pairs per forward pass of the flows
# the sampler: the measured setting of risk test B
GROUP = 10                # chains sampled together, at most
PART = 25                 # iterations per part; warm-up and kept draws are multiples of it
TUNING = 50               # the first part's bracket-tuning iterations, before the warm-up
INIT_WIDTH = 0.05         # the first bracket width, in u
JITTER = 0.001            # SD of the starting points' jitter, in u
START_EPS = 1e-4          # jittered starts are clipped to [START_EPS, 1 - START_EPS]
INIT_WIDTH_W = 1.0        # the first bracket width in whitened coordinates, in SDs
MIN_WARMUP_WHITEN = 150   # the least warm-up with whiten=True
CALLS_PER_UPDATE = 6.1    # density calls per coordinate update, measured (risk test B)
MIN_CHAINS = 4            # Vehtari et al. 2021: at least four chains
MIN_KEEP = 50             # kept draws per chain, at least
# the diagnostic (Vehtari et al. 2021, doi 10.1214/20-BA1221, sec. 2)
RHAT_MAX = 1.01
ESS_MIN = 400.0
MIN_DRAWS_MIXING = 4      # two halves of two draws
# structure
PRIOR_VAR_U = 1.0 / 12.0  # the variance of the uniform prior on (0, 1)
LIMIT_PAD = 0.05          # `limits`: the range widened by 5 % on each side
PAIR_BINS = 20
STIFF_NOTE = ("the covariance of the posterior's draws in log-parameters stands in for the "
              "Fisher information matrix; it describes this posterior only")

NAME_NO_COMMON = "No common parameter set"
NAME_START = "The sampler cannot start"
NAME_FEW = "Too few draws"
NAME_DATA = "Invalid data"
NAME_FEW_NODES = "Too few nodes"
NAME_GRIDS = "The nodes' grids differ"
NAME_SETTING = "Invalid setting"

_CHECKPOINT_KEYS = ("x", "width", "rng_keys", "rng_pos", "rng_has_gauss", "rng_cached", "phase",
                    "done", "draws", "log_joint", "calls", "elapsed_s")
_WHITEN_KEYS = ("whitened", "c", "L", "pool")          # beside those, when whiten=True


class PostStructRefused(Refusal):
    """The node's posterior refuses its input (name, line, what)."""


# ------------------------------------------------------------ helpers

def _data(line, what):
    return PostStructRefused(NAME_DATA, line, what)


def _int(v, label, least, multiple=None):
    """v as an int >= least (and a multiple of `multiple`), else PostStructRefused."""
    ok = isinstance(v, numbers.Integral) and not isinstance(v, (bool, np.bool_)) and v >= least
    if not ok or (multiple is not None and v % multiple):
        rule = "a whole number of at least %d" % least
        if multiple is not None:
            rule += " and a multiple of %d" % multiple
        raise PostStructRefused(NAME_SETTING, "%s is %r" % (label, v),
                                "%s must be %s." % (label, rule))
    return int(v)


def _finite(a, label, ndim):
    """a as a finite float64 array of `ndim` axes, none of them empty."""
    a = np.asarray(a, dtype=np.float64)
    if a.ndim != ndim or 0 in a.shape:
        raise _data("%s has shape %s" % (label, a.shape),
                    "%s must have %d axes, none of them empty." % (label, ndim))
    if not np.all(np.isfinite(a)):
        raise _data("%s holds values that are not finite" % label,
                    "Every value must be a finite number.")
    return a


def _in_box(a, label, ndim):
    """As _finite, and every value in [0, 1] (draws stored as float32 may round to an end)."""
    a = _finite(a, label, ndim)
    if np.any(a < 0) or np.any(a > 1):
        raise _data("%s has points outside the unit box" % label,
                    "The draws are expected in the unit box, before the bounds are applied.")
    return a


def _bounds(bounds, p):
    """The manifest's `parameters.bounds` as (lo (p,), hi (p,)) float64."""
    b = _finite(bounds, "bounds", 2)
    if b.shape != (p, 2) or np.any(b[:, 1] <= b[:, 0]):
        raise _data("bounds do not fit the draws",
                    "The bounds must be %d pairs [lo, hi] with lo < hi." % p)
    return b[:, 0], b[:, 1]


# ------------------------------------------------------------ 84.1 the density

class NodeDensity:
    """J_n(u) of (E2) for the windows I_n, evaluated many times at new points.

    models      the M members of model.load(bundle) (joint_model.JointDSNNPE, eval mode)
    Z           (M, n_used, d_z) float32, z_{m,i}: the used windows' embeddings. They ARE the
                output of the embedding net, which is not applied again
    max_pairs   at most this many (point, window) pairs per forward pass

    Attributes: p, M, n_used; offset (float [nats], default 0.0; the caller sets J_n(u_n));
    evaluations, the (point, window) pairs evaluated so far; n_nan, the pairs whose density came
    back as NaN or +infinity.

    Two rules the flow does not provide: a point with any u_k <= 0 or >= 1 has log density
    -infinity (the flow returns finite values there, and the sampler would leave the box); a NaN
    is returned as -infinity and counted (sbi's slice sampler accepts a point whose log density
    is NaN). The box is tested on the float32 values that the flow receives, so that a point
    which rounds to 0 or 1 is outside.

    # Custom: ev_sample.logq_draws_of evaluates each window at its OWN draws and embeds the
    # windows at every call; the product needs all windows at the SAME points, many thousand
    # times. The same reach into `est.net` as that function; test T84a holds the two equal.
    """

    def __init__(self, models, Z, max_pairs=MAX_PAIRS):
        import torch
        self._torch = torch
        models = list(models)
        Z = np.asarray(Z, dtype=np.float32)
        if Z.ndim != 3 or 0 in Z.shape or Z.shape[0] != len(models):
            raise _data("the embeddings have shape %s for %d members" % (Z.shape, len(models)),
                        "The embeddings must be an array (members, windows, embedding size).")
        if not np.all(np.isfinite(Z)):
            raise _data("the embeddings hold values that are not finite",
                        "Every value must be a finite number.")
        self.max_pairs = _int(max_pairs, "max_pairs", 1)
        self.M, self.n_used = int(Z.shape[0]), int(Z.shape[1])
        self.p = int(models[0].estimator.input_shape[0])
        self.offset = 0.0
        self.evaluations = 0
        self.n_nan = 0
        # one conditioned distribution per member and slice of windows, kept
        self._slices = [slice(s, min(s + self.max_pairs, self.n_used))
                        for s in range(0, self.n_used, self.max_pairs)]
        with torch.no_grad():
            self._dists = [[m.estimator.net(torch.from_numpy(np.array(Z[k, sl])))
                            for sl in self._slices] for k, m in enumerate(models)]

    def _points(self, U):
        """U as (B, p) float32, and the mask (B,) of the points inside the open box."""
        U = np.asarray(U, dtype=np.float64)
        if U.ndim != 2 or U.shape[1] != self.p:
            raise _data("points of shape %s for %d parameters" % (U.shape, self.p),
                        "The points must be an array (points, parameters).")
        U = U.astype(np.float32)
        return U, np.all((U > 0) & (U < 1), axis=1)      # a NaN coordinate is outside

    def logq_windows(self, U):
        """(E1): (B, n_used) float64, log q_E(u_b | x_i) [nats] at U (B, p) in u."""
        torch = self._torch
        U, inside = self._points(U)
        out = np.full((U.shape[0], self.n_used), -np.inf)
        rows = np.flatnonzero(inside)
        with torch.no_grad():
            for w, sl in enumerate(self._slices):
                n = sl.stop - sl.start
                step = max(1, self.max_pairs // n)
                for s in range(0, rows.size, step):
                    r = rows[s:s + step]
                    u = torch.from_numpy(U[r])[:, None, :].expand(-1, n, -1)
                    lm = np.stack([d[w].log_prob(u).numpy() for d in self._dists]).astype(np.float64)
                    out[r, sl] = logsumexp(lm, axis=0) - math.log(self.M)
        self.evaluations += int(rows.size) * self.n_used
        bad = np.isnan(out) | np.isposinf(out)
        if bad.any():
            self.n_nan += int(bad.sum())
            out[bad] = -np.inf
        return out

    def log_joint(self, U):
        """(E2): (B,) float64, J_n(u_b) [nats] at U (B, p) in u; -infinity outside the box."""
        return self.logq_windows(U).sum(axis=1)

    def log_prob(self, theta):
        """(B,) torch.float64: J_n(u) - offset, for sbi's functions; theta (B, p) or (p,), a
        tensor IN U (sbi's name for the argument)."""
        torch = self._torch
        theta = torch.atleast_2d(torch.as_tensor(theta)).detach().cpu().numpy()
        return torch.from_numpy(self.log_joint(theta) - self.offset)


# ------------------------------------------------------------ 84.2 candidates, best vector

def candidates(draws, logq_draws, K_h):
    """C_n: per window the K_h draws of highest finite log q_E, ties by the lower draw index.

    draws (n_used, n_post, p) in u; logq_draws (n_used, n_post) [nats] (infer.ARRAYS).
    Returns {"u": (n_c, p) float32, "window": (n_c,) int64, "draw": (n_c,) int64}, window by
    window, best first; n_c = n_used min(K_h, n_post) when every density is finite.
    """
    K_h = _int(K_h, "candidates per window", 1)
    U = _in_box(draws, "the windows' draws", 3)
    lq = np.asarray(logq_draws, dtype=np.float64)
    if lq.shape != U.shape[:2]:
        raise _data("densities of shape %s for draws of shape %s" % (lq.shape, U.shape),
                    "There must be one log density per window and draw.")
    key = np.where(np.isfinite(lq), lq, -np.inf)
    top = np.argsort(-key, axis=1, kind="stable")[:, :K_h]              # stable: lower index first
    window = np.repeat(np.arange(U.shape[0]), top.shape[1])
    draw = top.ravel()
    ok = np.isfinite(lq[window, draw])
    window, draw = window[ok], draw[ok]
    return {"u": np.asarray(draws)[window, draw].astype(np.float32),
            "window": window.astype(np.int64), "draw": draw.astype(np.int64)}


def best_vector(density, cand, progress=None, cancel=None):
    """u_n = argmax over the candidates of J_n (E2), ties by the lowest index.

    cand: `candidates`' result. progress: None or a callable (points done, points in all);
    cancel: None or a callable, asked before every batch (problems.Cancelled when True).
    Returns {"u": (p,) float64, "J": J_n(u_n) [nats], "index": int, "J_all": (n_c,) float64,
    "logq_at_best": (n_used,) float64 [nats]}. Cost: n_c n_used pairs.
    """
    U = np.asarray(cand["u"], dtype=np.float64)
    n_c = U.shape[0]
    J = np.full(n_c, -np.inf)
    step = max(1, density.max_pairs // density.n_used)
    for s in range(0, n_c, step):
        if cancel is not None and cancel():
            raise Cancelled("best vector: cancelled")
        J[s:s + step] = density.log_joint(U[s:s + step])
        if progress is not None:
            progress(min(s + step, n_c), n_c)
    if not np.any(np.isfinite(J)):
        raise PostStructRefused(
            NAME_NO_COMMON,
            "no candidate has a finite joint density over the %d windows" % density.n_used,
            "Every candidate is excluded by at least one window: the windows share no parameter "
            "set among the draws. Look at the windows one by one, or choose a smaller node.")
    i = int(np.argmax(J))
    return {"u": U[i].copy(), "J": float(J[i]), "index": i, "J_all": J,
            "logq_at_best": density.logq_windows(U[i:i + 1])[0]}


# ------------------------------------------------------------ 84.3 the sampler

def _evenly(n, m):
    """m <= n indices evenly spaced through 0..n-1: the middles of m equal stretches."""
    return ((2 * np.arange(m) + 1) * n) // (2 * m)


def chain_starts(cand, best, chains):
    """The chains' starting points before the jitter (ruling P4).

    Chain 0 starts at u_n, and no other chain does: u_n's candidate is left out of what follows.
    The others start at the candidate of largest finite J_n among those of ONE window each, the
    windows evenly spaced through I_n in its stored order; with fewer windows than chains, every
    window gives its best, then its second best, ..., the last, incomplete round being evenly
    spaced again. Windows without a finite candidate (other than u_n) are passed over; when all
    candidates are used the rounds begin again. Only when u_n is the one finite candidate of the
    whole node do all chains start there: there is no other point.
    cand, best: `candidates`' and `best_vector`'s results.
    Returns {"u": (chains, p) float64, "index": (chains,) int64 into cand, "window": (chains,)}.
    """
    chains = _int(chains, "chains", MIN_CHAINS)
    J, window = np.asarray(best["J_all"]), np.asarray(cand["window"])
    order = np.lexsort((np.arange(J.size), -J))                         # J descending, then index
    order = order[np.isfinite(J[order])]
    if order.size > 1:
        order = order[order != int(best["index"])]
    ranked = [order[window[order] == w] for w in np.unique(window[order])]
    index, rank, deepest = [int(best["index"])], 0, max(len(r) for r in ranked)
    while len(index) < chains:
        have = [r[rank % deepest] for r in ranked if len(r) > rank % deepest]
        take = min(len(have), chains - len(index))
        index += [int(have[j]) for j in _evenly(len(have), take)]
        rank += 1
    index = np.array(index, dtype=np.int64)
    return {"u": np.asarray(cand["u"], dtype=np.float64)[index], "index": index,
            "window": window[index].astype(np.int64)}


def group_slices(chains):
    """The chains' groups: [slice, ...] of at most GROUP consecutive chains; the position in the
    list is the group's index g."""
    chains = _int(chains, "chains", MIN_CHAINS)
    return [slice(s, min(s + GROUP, chains)) for s in range(0, chains, GROUP)]


def sampler_calls(p, warmup, keep, whiten=False):
    """The expected calls of the density per group:
    CALLS_PER_UPDATE p (TUNING + warmup + keep). The same with `whiten`: its second tuning is
    inside the warm-up (`whiten_schedule`), and the calls per update were measured alike."""
    if whiten:
        whiten_schedule(warmup)
    return float(CALLS_PER_UPDATE * p * (TUNING + warmup + keep))


def whiten_schedule(warmup):
    """(W_u, W_w), the iterations of a whitened run's two warm-up stretches: TUNING + W_u in u,
    then TUNING + W_w in w, with W_u + TUNING + W_w = warmup, so that the run is as long as an
    unwhitened one. W_u : W_w = 3 : 2, W_u rounded to the nearest multiple of PART (150 and 100
    at warmup = 300, the measured setting). warmup >= MIN_WARMUP_WHITEN (50 and 50), else
    refused."""
    warmup = _int(warmup, "warm-up with whitening", MIN_WARMUP_WHITEN, multiple=PART)
    n = (warmup - TUNING) // PART
    n_u = (3 * n + 2) // 5
    return n_u * PART, (n - n_u) * PART


def _whitening(pool):
    """(c, L) from pool (n_chains, k, p) in u: the mean and the Cholesky factor of the covariance
    (ddof 1) of the pooled draws; None when the covariance is not positive definite (numerical
    rank below p, e.g. no more draws than parameters, or no Cholesky factor)."""
    X = pool.reshape(-1, pool.shape[2])
    S = np.atleast_2d(np.cov(X.T))
    if np.linalg.matrix_rank(S, hermitian=True) < S.shape[0]:
        return None
    try:
        return X.mean(axis=0), np.linalg.cholesky(S)
    except np.linalg.LinAlgError:
        return None


def _rng_state(rng):
    _, keys, pos, has_gauss, cached = rng.get_state()
    return {"rng_keys": np.array(keys, dtype=np.uint32), "rng_pos": int(pos),
            "rng_has_gauss": int(has_gauss), "rng_cached": float(cached)}


def _start(log_joint, u_start, rng):
    """The jittered starts (n_chains, p): clip(u + JITTER e, START_EPS, 1 - START_EPS), e standard
    normal; the unjittered point where that has no finite density. A start of log density
    -infinity would never end (the sampler's bracket grows for ever), so it is refused."""
    x = np.clip(u_start + JITTER * rng.standard_normal(u_start.shape), START_EPS, 1 - START_EPS)
    ok = np.isfinite(log_joint(x))
    if not ok.all():
        x[~ok] = u_start[~ok]
        ok = np.isfinite(log_joint(x))
    return x, ok


def _check_checkpoint(st, n_chains, p, warmup, whiten):
    missing = [k for k in _CHECKPOINT_KEYS if k not in st]
    if "whitened" in st or whiten:
        missing += [k for k in _WHITEN_KEYS if k not in st]
    if missing and ("whitened" in st) == whiten:
        raise _data("the saved run lacks %s" % ", ".join(missing),
                    "The saved state of this run is incomplete; delete it and sample again.")
    d = np.shape(st.get("draws", ()))
    done, phase = int(st.get("done", -1)), str(st.get("phase"))
    kept = done if phase == "keep" else 0
    if (("whitened" in st) != whiten or np.shape(st["x"]) != (n_chains, p) or d != (n_chains, kept, p)
            or phase not in ("warmup", "warmup_w", "keep") or (phase != "keep" and done > warmup)):
        raise _data("the saved run does not fit this one",
                    "The saved state has other chains, parameters, warm-up or whitening; delete "
                    "it and sample again.")


def sample_group(density, u_start, group, n_chains, seed, warmup, keep, checkpoint=None,
                 progress=None, cancel=None, whiten=False):
    """One group of chains on pi_n, by coordinate-wise slice sampling with stepping out and
    shrinkage (sbi's SliceSamplerVectorized), in parts of PART iterations.

    density     an object with `p` and `log_joint(U (B, p)) -> (B,)` [nats], -infinity outside
                the box and never NaN (NodeDensity)
    u_start     (n_chains, p) in u: the group's rows of chain_starts(...)["u"]
    group       g >= 0, the group's index; n_chains in 1..GROUP
    seed        int >= 0; the group's generator is RandomState(MT19937(SeedSequence([seed, g]))),
                so the draws depend neither on numpy's global state nor on where or in which
                order the groups run
    warmup, keep  iterations dropped (after TUNING further ones, also dropped) and kept, per
                chain; multiples of PART, warmup >= 25, keep >= 50
    checkpoint  None, or an object with load() -> dict | None and save(dict): the state after
                every part. The same call goes on from it BIT-EQUALLY to an uninterrupted run; a
                larger `keep` extends the run (the kept draws are its prefix). The caller
                answers for the identity: density, starts, seed, chains, warm-up and whitening
    progress    None or a callable (iterations done, warmup + keep), after every part
    cancel      None or a callable, asked at every call of the density; when True
                problems.Cancelled is raised and the last complete part stays saved
    whiten      False: every iteration moves one u_k at a time. True: the sampler moves the
                coordinates of w = L^{-1} (u - c), whose log density is J_n(c + L w) up to the
                constant log |det L| (-infinity where u leaves the box). With (W_u, W_w) =
                whiten_schedule(warmup), at warmup = 300 (150, 100): TUNING + W_u iterations in u;
                c (p,) and L (p, p) = the mean and the Cholesky factor of the covariance (ddof 1)
                of the LAST W_u // 2 of these (75), pooled over the group's chains; TUNING + W_w
                iterations in w, the first bracket width 1; then the kept draws. (c, L) is fixed
                before the first kept draw, so the kept chain has one fixed transition rule, and
                each group has its own. If that covariance is not positive definite (or a chain's
                state, carried to w and back, has no finite density) the run is NOT whitened: it
                goes on in u and is, draw for draw, the run of whiten=False; `whitened` says so.

    Returns {"draws": (n_chains, keep, p) float64 in u, "log_joint": (n_chains, keep) float64
    [nats], "calls": int, the density's calls, "elapsed_s": float [s], "whitened": bool} and,
    when whitened, "c" (p,) and "L" (p, p).
    """
    from sbi.samplers.mcmc.slice_numpy import SliceSamplerVectorized
    group = _int(group, "group", 0)
    seed = _int(seed, "seed", 0)
    warmup = _int(warmup, "warm-up", PART, multiple=PART)
    keep = _int(keep, "draws per chain", MIN_KEEP, multiple=PART)
    n_chains = _int(n_chains, "chains of the group", 1)
    if n_chains > GROUP:
        raise PostStructRefused(NAME_SETTING, "chains of the group is %d" % n_chains,
                                "A group has at most %d chains." % GROUP)
    whiten = bool(whiten)
    W_u, W_w = whiten_schedule(warmup) if whiten else (warmup, 0)
    p = int(density.p)
    u_start = _in_box(u_start, "the starting points", 2)
    if u_start.shape != (n_chains, p):
        raise _data("starting points of shape %s for %d chains and %d parameters"
                    % (u_start.shape, n_chains, p), "There must be one starting point per chain.")

    calls = [0]

    def log_joint(U):
        if cancel is not None and cancel():
            raise Cancelled("sampling: cancelled",
                            what="The parts already saved are kept; sampling again goes on from "
                                 "them.")
        calls[0] += 1
        return density.log_joint(U)

    # the sampled coordinate: u, or w once `whitened`
    whitened, c, L = False, np.zeros(p), np.eye(p)
    pool = np.empty((n_chains, 0, p))                 # u-draws that (c, L) will come from

    def to_u(Y):
        return c + Y @ L.T if whitened else Y

    t0, before = time.monotonic(), 0.0
    rng = np.random.RandomState(np.random.MT19937(np.random.SeedSequence([seed, group])))
    st = checkpoint.load() if checkpoint is not None else None
    if st is not None:
        _check_checkpoint(st, n_chains, p, warmup, whiten)
        rng.set_state(("MT19937", np.asarray(st["rng_keys"], dtype=np.uint32), int(st["rng_pos"]),
                       int(st["rng_has_gauss"]), float(st["rng_cached"])))
        x, width = np.array(st["x"], dtype=np.float64), np.array(st["width"], dtype=np.float64)
        phase, done = str(st["phase"]), int(st["done"])
        draws = [np.array(st["draws"], dtype=np.float64)]
        logs = [np.array(st["log_joint"], dtype=np.float64)]
        calls[0], before = int(st["calls"]), float(st["elapsed_s"])
        if whiten:
            whitened, pool = bool(st["whitened"]), np.array(st["pool"], dtype=np.float64)
            c, L = np.array(st["c"], dtype=np.float64), np.array(st["L"], dtype=np.float64)
    else:
        x, ok = _start(log_joint, u_start, rng)
        if not ok.all():
            k = int(np.flatnonzero(~ok)[0])
            line = ("the best vector has no finite density" if group == 0 and k == 0 else
                    "the start of chain %d has no finite density" % (group * GROUP + k + 1))
            raise PostStructRefused(NAME_START, line,
                                    "A chain can only start where every window allows the "
                                    "parameters.")
        width, phase, done = None, "warmup", 0
        draws, logs = [np.empty((n_chains, 0, p))], [np.empty((n_chains, 0))]

    while True:
        # the phases: "warmup" (in u) -> "warmup_w" (in w, only when whitened) -> "keep"
        if whiten and phase == "warmup" and done == W_u:
            found = _whitening(pool)
            if found is not None:
                y = np.linalg.solve(found[1], (x - found[0]).T).T
                if np.isfinite(log_joint(found[0] + y @ found[1].T)).all():
                    (c, L), whitened = found, True
                    x, width, phase, done = y, None, "warmup_w", 0
            pool = pool[:, :0]
        if (phase, done) in (("warmup", warmup), ("warmup_w", W_w)):
            phase, done = "keep", 0
        if phase == "keep" and done >= keep:
            break
        first = width is None
        # a NEW object per part: a second run() of the same one is wrong (its counter is not reset)
        sampler = SliceSamplerVectorized(lambda Y: log_joint(to_u(Y)), x, num_chains=n_chains,
                                         thin=1, tuning=TUNING if first else 0, verbose=False,
                                         init_width=(width if not first else
                                                     INIT_WIDTH_W if whitened else INIT_WIDTH),
                                         max_width=float("inf"), num_workers=1)
        sampler.rng = rng                             # instead of the global numpy.random
        X = sampler.run(PART)                         # (n_chains, PART, p)
        if first:
            width = np.mean([sampler.state[k]["width"] for k in range(n_chains)], axis=0)
        x = X[:, -1].copy()
        done += PART
        if whiten and phase == "warmup" and done <= W_u:
            pool = np.concatenate([pool, X], axis=1)[:, -(W_u // 2):]
        if phase == "keep":
            U = to_u(X)
            logs.append(np.asarray(log_joint(U.reshape(-1, p))).reshape(n_chains, PART))
            draws.append(U)
        if checkpoint is not None:
            state = dict(x=x.copy(), width=width.copy(), phase=phase, done=done,
                         draws=np.concatenate(draws, axis=1),
                         log_joint=np.concatenate(logs, axis=1), calls=calls[0],
                         elapsed_s=before + time.monotonic() - t0, **_rng_state(rng))
            if whiten:                                # x and width are in w when `whitened`
                state.update(whitened=whitened, c=c.copy(), L=L.copy(), pool=pool.copy())
            checkpoint.save(state)
        if progress is not None:
            progress({"warmup": 0, "warmup_w": W_u + TUNING, "keep": warmup}[phase] + done,
                     warmup + keep)
    out = {"draws": np.concatenate(draws, axis=1)[:, :keep],
           "log_joint": np.concatenate(logs, axis=1)[:, :keep], "calls": calls[0],
           "elapsed_s": before + time.monotonic() - t0, "whitened": whitened}
    if whitened:
        out.update(c=c, L=L)
    return out


# ------------------------------------------------------------ 84.4 the diagnostic
# Custom: rank-normalised split R-hat and bulk effective sample size (Vehtari et al. 2021).
# ArviZ would bring its dependency tree to the cluster for two functions, and neither sbi 0.27.0
# nor the pipeline requires it (ruling P5). Test T84f compares both with ArviZ and AR(1) theory.

def _halves(x):
    """(C, K) -> (2C, floor(K/2)): each chain's first and last half (the middle draw of an odd K
    is left out)."""
    h = x.shape[1] // 2
    return np.concatenate([x[:, :h], x[:, x.shape[1] - h:]])


def _normal_scores(x):
    """y = Phi^{-1}((r - 3/8) / (S + 1/4)), r the average rank among all S values of x."""
    r = rankdata(x, method="average").reshape(x.shape)
    return norm.ppf((r - 0.375) / (x.size + 0.25))


def _w_v(y):
    """(W_y, V_y, s_c^2) of the sequences y (C', K'): the mean within-sequence variance, V_y =
    ((K' - 1) W_y + B_y) / K' with B_y = K' var(sequence means), the sequences' variances
    (ddof 1 throughout)."""
    K = y.shape[1]
    s2 = y.var(axis=1, ddof=1)
    W, B = s2.mean(), K * y.mean(axis=1).var(ddof=1)
    return W, ((K - 1) * W + B) / K, s2


def _rhat(y):
    W, V, _ = _w_v(y)
    return math.sqrt(V / W) if W > 0 else math.inf


def _ess(y):
    """C' K' / tau, tau = -1 + 2 sum_j P_j, P_j = rho_{2j} + rho_{2j+1} up to the last j before
    P_j first turns negative and made non-increasing;
    rho_t = 1 - (W_y - mean_c s_c^2 rho_{t,c}) / V_y."""
    n_seq, K = y.shape
    W, V, s2 = _w_v(y)
    if not W > 0:
        return 0.0
    d = y - y.mean(axis=1, keepdims=True)
    f = np.fft.rfft(d, n=2 * K, axis=1)
    acov = np.fft.irfft(f * np.conj(f), n=2 * K, axis=1)[:, :K]
    a0 = np.where(acov[:, :1] > 0, acov[:, :1], 1.0)                    # a constant sequence: s_c^2 = 0
    rho = 1.0 - (W - np.mean(s2[:, None] * acov / a0, axis=0)) / V
    P = rho[0:K - K % 2:2] + rho[1:K:2]
    neg = np.flatnonzero(P < 0)
    P = np.minimum.accumulate(P[:neg[0]] if neg.size else P)
    S = n_seq * K
    # tau of strongly alternating chains can reach 0: bounded as Stan and ArviZ bound it
    return S / max(-1.0 + 2.0 * P.sum(), 1.0 / math.log10(S))


def _rhat_ess(x):
    """(R-hat, effective size) of one quantity, x (C, K). (inf, 0) when it does not vary."""
    x = _halves(x)
    if np.ptp(x) == 0:
        return math.inf, 0.0
    y = _normal_scores(x)
    return max(_rhat(y), _rhat(_normal_scores(np.abs(x - np.median(x))))), _ess(y)


def mixing(draws, log_joint, names=None):
    """Whether the chains agree and how many draws they are worth (Vehtari et al. 2021,
    Bayesian Analysis 16:667, doi 10.1214/20-BA1221).

    draws (C, K, p) in u, log_joint (C, K) [nats]: C chains of K kept draws. names: None or the
    p axes' names for the lines (without them "axis <k>", k 0-based).
    Per axis, and for log_joint: `rhat`, the larger of the split R-hat of the rank-normalised
    values and of the folded ones, 1 when the chains agree; `ess`, the bulk effective size.
    Returns {"rhat": (p,), "ess": (p,), "rhat_J", "ess_J", "rhat_max", "ess_min" (over the p
    axes), "worst_axis": int, "mixed": rhat_max < RHAT_MAX and ess_min > ESS_MIN, "reasons":
    [str]}. worst_axis is the axis of rhat_max when that fails, else the one of ess_min.

    `mixed` True does not exclude a mode of pi_n that no chain started near. `mixed` False on a
    SHORT run need not mean disagreement: with 10 chains of 200 draws and 14 axes the largest
    R-hat of chains started at exact draws of a diagonal Gaussian exceeded 1.01 in 7 of 16 runs
    (the folded values, whose autocorrelation is longer), at 400 draws in none.
    """
    U = _finite(draws, "the chains' draws", 3)
    J = _finite(log_joint, "the draws' log densities", 2)
    C, K, p = U.shape
    if J.shape != (C, K) or K < MIN_DRAWS_MIXING:
        raise _data("draws of shape %s with log densities of shape %s" % (U.shape, J.shape),
                    "There must be one log density per draw, and at least %d draws per chain."
                    % MIN_DRAWS_MIXING)
    rhat, ess = np.array([_rhat_ess(U[:, :, k]) for k in range(p)]).T
    rhat_J, ess_J = _rhat_ess(J)
    kr, ke = int(np.argmax(rhat)), int(np.argmin(ess))
    label = (lambda k: "axis %d" % k) if names is None else (lambda k: str(names[k]))
    agree, enough = bool(rhat[kr] < RHAT_MAX), bool(ess[ke] > ESS_MIN)
    reasons = []
    if not agree:
        reasons.append("R-hat %.3f on %s: the chains do not agree" % (rhat[kr], label(kr)))
    if not enough:
        reasons.append("%d effective draws on %s, of %d: too few"
                       % (math.floor(ess[ke]), label(ke), 2 * C * (K // 2)))
    return {"rhat": rhat, "ess": ess, "rhat_J": float(rhat_J), "ess_J": float(ess_J),
            "rhat_max": float(rhat[kr]), "ess_min": float(ess[ke]),
            "worst_axis": ke if agree else kr, "mixed": agree and enough, "reasons": reasons}


# ------------------------------------------------------------ 84.5 structure from draws
# U (S, p) float64 in u: draws of pi_n, chains concatenated.

def to_physical(U, bounds):
    """theta (S, p) = lo + u (hi - lo) [each parameter's unit]; u itself when bounds is None."""
    U = _in_box(U, "the draws", 2)
    if bounds is None:
        return U
    lo, hi = _bounds(bounds, U.shape[1])
    return lo + U * (hi - lo)


def quantiles(U):
    """{"q05", "q50", "q95", "mean", "sd" (ddof 1), "contraction"}, each (p,), in u;
    contraction_k = 1 - sd_k^2 / (1/12), 1/12 the prior's variance."""
    U = _in_box(U, "the draws", 2)
    if U.shape[0] < 2:
        raise PostStructRefused(NAME_FEW, "%d draws for %d parameters" % U.shape,
                                "A spread needs at least two draws.")
    q05, q50, q95 = np.quantile(U, [0.05, 0.5, 0.95], axis=0)
    sd = U.std(axis=0, ddof=1)
    return {"q05": q05, "q50": q50, "q95": q95, "mean": U.mean(axis=0), "sd": sd,
            "contraction": 1.0 - sd ** 2 / PRIOR_VAR_U}


def marginals(U, bins):
    """{"counts": (p, bins) int64, "edges": (bins + 1,), "density": (p, bins)} on [0, 1];
    density = counts / (S / bins), the density in u (1 = the prior)."""
    U = _in_box(U, "the draws", 2)
    bins = _int(bins, "bins", 1)
    H = [np.histogram(U[:, k], bins=bins, range=(0.0, 1.0)) for k in range(U.shape[1])]
    counts = np.stack([h[0] for h in H]).astype(np.int64)
    return {"counts": counts, "edges": H[0][1], "density": counts / (U.shape[0] / bins)}


def limits(U):
    """(p, 2): each axis' range of the draws widened by 5 % of it on each side, within [0, 1]."""
    U = _in_box(U, "the draws", 2)
    lo, hi = U.min(axis=0), U.max(axis=0)
    pad = LIMIT_PAD * (hi - lo)
    return np.stack([np.maximum(0.0, lo - pad), np.minimum(1.0, hi + pad)], axis=1)


def pair_hists(U, lim, bins=PAIR_BINS):
    """(p (p - 1) / 2, bins, bins) int32: the counts of the pairs a < b in the order of
    numpy.triu_indices(p, 1) over lim (p, 2); the first bin index is axis a."""
    U = _in_box(U, "the draws", 2)
    bins = _int(bins, "bins", 1)
    p = U.shape[1]
    lim = _finite(lim, "the limits", 2)
    if lim.shape != (p, 2):
        raise _data("limits of shape %s for %d parameters" % (lim.shape, p),
                    "There must be one pair of limits per parameter.")
    out = np.empty((p * (p - 1) // 2, bins, bins), dtype=np.int32)
    for j, (a, b) in enumerate(zip(*np.triu_indices(p, 1))):
        out[j] = np.histogram2d(U[:, a], U[:, b], bins=bins, range=[lim[a], lim[b]])[0]
    return out


def correlation(U, ess=None):
    """{"r": (p, p), "se": (p, p)}: Pearson's r IN U (equal to the one in theta, an increasing
    affine map axis by axis) and se_ab = (1 - r_ab^2) / sqrt(min(ess_a, ess_b)), the
    large-sample error for a near-Gaussian pair; ess (p,), the draws' number S when None. An
    axis that does not vary has r = NaN."""
    U = _in_box(U, "the draws", 2)
    S, p = U.shape
    if S < 2:
        raise PostStructRefused(NAME_FEW, "%d draws for %d parameters" % (S, p),
                                "A correlation needs at least two draws.")
    e = np.full(p, float(S)) if ess is None else np.asarray(ess, dtype=np.float64)
    if e.shape != (p,) or not np.all(e >= 0):
        raise _data("effective sizes of shape %s for %d parameters" % (e.shape, p),
                    "There must be one effective size per parameter.")
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.atleast_2d(np.corrcoef(U, rowvar=False))
        se = (1.0 - r ** 2) / np.sqrt(np.minimum(e[:, None], e[None, :]))
    return {"r": r, "se": se}


def order_contraction(contraction):
    """(p,) int64: the axes by decreasing contraction, ties by the lower index (the frame's)."""
    c = _finite(contraction, "the contractions", 1)
    return np.argsort(-c, kind="stable").astype(np.int64)


def order_angular(R):
    """(p,) int64: the axes by their angle atan2(e2_k, e1_k) in the plane of the two leading
    eigenvectors e1, e2 of the correlation matrix R (p, p), the circle cut at its widest gap
    (post_core.js `aoe`; unique up to reflection)."""
    R = _finite(R, "the correlations", 2)
    p = R.shape[0]
    if R.shape != (p, p):
        raise _data("correlations of shape %s" % (R.shape,), "The matrix must be square.")
    if p < 3:
        return np.arange(p, dtype=np.int64)
    V = np.linalg.eigh(R)[1]
    ang = np.arctan2(V[:, -2], V[:, -1])
    o = np.argsort(ang, kind="stable")
    gaps = np.diff(ang[o], append=ang[o[0]] + 2 * math.pi)
    return np.roll(o, -(int(np.argmax(gaps)) + 1)).astype(np.int64)


def _log_uniform_var(lo, hi):
    """Var[ln theta] for theta uniform on [lo, hi], 0 < lo < hi: 1 - (h / sinh h)^2 with
    h = ln(hi / lo) / 2. The same number as the entry's
    [H(hi) - H(lo)] / (hi - lo) - ([F(hi) - F(lo)] / (hi - lo))^2, F(t) = t (ln t - 1),
    H(t) = t (ln^2 t - 2 ln t + 2), without its cancellation when hi / lo is near 1 (ln hi -
    ln theta is a unit exponential truncated at 2 h)."""
    h = 0.5 * math.log(hi / lo)
    return 1.0 - (h / math.sinh(h)) ** 2


def stiff_sloppy(U, bounds):
    """The principal directions of the draws' covariance in log-parameters (see STIFF_NOTE).

    y_k = ln(theta_k) where lo_k > 0 ("log"), else theta_k / (hi_k - lo_k) ("scaled"; u_k when
    bounds is None). Sigma = cov(y) (ddof 1) = V diag(lambda) V^T.
    Returns {"lambda": (p,) ascending, "V": (p, p), column 0 the STIFFEST direction, the last
    column the sloppiest, each column's entry of largest magnitude positive, "y_kind": [str],
    "prior_var": (p,), Var[y_k] under the uniform prior, exact}.
    """
    U = _in_box(U, "the draws", 2)
    S, p = U.shape
    if S <= p:
        raise PostStructRefused(NAME_FEW, "%d draws for %d parameters" % (S, p),
                                "The directions need more draws than parameters.")
    Y, kind, prior_var = U.copy(), ["scaled"] * p, np.full(p, PRIOR_VAR_U)
    if bounds is not None:
        lo, hi = _bounds(bounds, p)
        theta = to_physical(U, bounds)
        for k in range(p):
            if lo[k] > 0:
                Y[:, k], kind[k] = np.log(theta[:, k]), "log"
                prior_var[k] = _log_uniform_var(lo[k], hi[k])
            else:
                Y[:, k] = theta[:, k] / (hi[k] - lo[k])
    lam, V = np.linalg.eigh(np.atleast_2d(np.cov(Y, rowvar=False)))
    big = V[np.argmax(np.abs(V), axis=0), np.arange(p)]
    return {"lambda": lam, "V": V * np.where(big < 0, -1.0, 1.0), "y_kind": kind,
            "prior_var": prior_var}


def pairs_on_common_bins(draws, lims, bins=PAIR_BINS):
    """(lim, tables): the pairs of K nodes on bins common to them (block E8, point 5 (ii)).

    draws  U_1, ..., U_K, each (S_k, p), the draws of pi_{n_k}; lims their `limits`, each (p, 2)
    lim (p, 2): per axis j, [min_k lims_k[j, 0], max_k lims_k[j, 1]]; tables: K arrays (p (p - 1)
    / 2, bins, bins), densities in u: `pair_hists` of U_k over lim, divided by S_k and by the
    cell's area. Counted again from the draws: nothing is interpolated."""
    lims = np.stack([_finite(q, "the limits", 2) for q in lims])                    # (K, p, 2)
    lim = np.stack([lims[:, :, 0].min(axis=0), lims[:, :, 1].max(axis=0)], axis=1)
    side = (lim[:, 1] - lim[:, 0]) / bins
    a, b = np.triu_indices(lim.shape[0], 1)
    area = (side[a] * side[b])[:, None, None]
    return lim, [pair_hists(U, lim, bins) / (len(U) * area) for U in draws]


def average_nodes(values, kind, grids=None, holes=False):
    """The average of one result over K >= 2 nodes, every node with the weight 1/K (block E8,
    D-350).

    values  s_1, ..., s_K, arrays of one shape, s_k the result of node n_k: of its own posterior
            pi_{n_k}(u) = (1 / Z_{n_k}) prod_{i in I_{n_k}} q_E(u | x_i)
    kind    "density": curves or surfaces on one grid; "number": a matrix or numbers
    grids   None, or the K arrays that say where the values lie: they must be identical
    holes   for matrices with cells that are no number in some nodes (a pair that a node's grid does
            not resolve): such a cell is NaN in the average, never a mean over some of the nodes,
            and "n_missing" (int64, the shape of s_k) counts the nodes that lack it. Without it a
            value that is not finite is refused

    Returns {"kind", "mean": (1/K) sum_k s_k, "min": min_k s_k, "max": max_k s_k}, element by
    element, float64, and for "number" "sd": sqrt((1/(K-1)) sum_k (s_k - mean)^2). For "density"
    [min, max] is the envelope.

    It is the mean of the nodes' results: neither a result of the product posterior of all their
    windows (the node of the level above), nor a statistic of the pooled draws. A quantile averaged
    so is the mean of the K quantiles, not the quantile of the mean density. A mean of correlation
    matrices is one too (unit diagonal, positive semi-definite), but not that of the pooled draws,
    which also holds the scatter of the nodes' means.
    PostStructRefused: fewer than two nodes, shapes that differ, NAME_GRIDS, a value that is not
    finite."""
    if kind not in ("density", "number"):
        raise PostStructRefused(NAME_SETTING, "kind %r" % (kind,), "It is density or number.")
    v = [np.asarray(a, dtype=np.float64) for a in values]
    if len(v) < 2:
        raise PostStructRefused(NAME_FEW_NODES, "%d of them" % len(v),
                                "An average is over two nodes or more.")
    if any(a.shape != v[0].shape for a in v):
        raise _data("the nodes' results have the shapes %s"
                    % ", ".join(sorted({str(a.shape) for a in v})), "They must have one shape.")
    if grids is not None and (len(grids) != len(v) or any(
            not np.array_equal(g, grids[0]) for g in grids)):
        raise PostStructRefused(NAME_GRIDS, "%d nodes, not one grid" % len(v),
                                "Each node's values lie at points of its own: nothing is "
                                "interpolated, so they are shown per node.")
    s = np.stack(v)
    missing = ~np.isfinite(s)
    bad = (np.flatnonzero(missing.reshape(len(v), -1).any(axis=1)) + 1).tolist()
    if holes:
        s = np.where(missing, np.nan, s)
    elif bad:
        raise _data("a value of node %s of %d is not a number" % (
            ", ".join(map(str, bad)), len(v)), "An average needs every node's value.")
    out = {"kind": kind, "mean": s.mean(axis=0), "min": s.min(axis=0), "max": s.max(axis=0)}
    if kind == "number":
        out["sd"] = s.std(axis=0, ddof=1)
    if holes:
        out["n_missing"] = missing.sum(axis=0)
    return out


def members(draws, draw_member, M):
    """Each member's marginals over the windows' OWN draws: {"q05", "q50", "q95": (M, p) in u,
    "spread": (p,)}, spread_k = (max_m q50_mk - min_m q50_mk) / (q95_k - q05_k) of all draws.
    draws (n_used, n_post, p), draw_member (n_post,) in 0..M-1 (infer.ARRAYS). Of the MIXTURE
    over the windows, not of pi_n: a draw of a product belongs to no member."""
    U = _in_box(draws, "the windows' draws", 3)
    M = _int(M, "members", 1)
    who = np.asarray(draw_member)
    if who.shape != (U.shape[1],) or set(np.unique(who).tolist()) != set(range(M)):
        raise _data("the draws' members do not fit %d draws and %d members" % (U.shape[1], M),
                    "Every draw names its member, 0 to %d, and every member has draws." % (M - 1))
    p = U.shape[2]
    q = np.stack([np.quantile(U[:, who == m].reshape(-1, p), [0.05, 0.5, 0.95], axis=0)
                  for m in range(M)], axis=1)                           # (3, M, p)
    a05, a95 = np.quantile(U.reshape(-1, p), [0.05, 0.95], axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        spread = np.ptp(q[1], axis=0) / (a95 - a05)
    return {"q05": q[0], "q50": q[1], "q95": q[2], "spread": spread}
