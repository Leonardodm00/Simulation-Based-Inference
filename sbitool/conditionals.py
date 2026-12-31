"""Block 85: conditionals of a hierarchy node's posterior (specs/SPEC.md block 85
and the rulings of blocks 84, 85, 89; D-280 (1b), (1d), (2), D-305 (3)).

One- and two-dimensional conditional distributions of a density on the unit box
at one point, and the conditional correlation matrix averaged over draws of that
density (Goncalves et al., eLife 2020;9:e56261, Methods, "Identifying
conditional correlations"). Arrays in, arrays out: no bundle, no file, no
sampling, no plotting, no global state.

The density is ANY object with `log_prob(u)`: u a (B, p) float64 torch tensor of
points in the unit box -> a (B,) tensor [nats, up to a constant], -infinity where
the density is zero. Block 84's NodeDensity is one.

Notation (units in brackets; shapes in parentheses)
    p, k, a, b       number of parameters; parameter axes, 0-based in arrays
    u                (p,) a point of the open unit box, THE coordinate of every
                     density, grid and correlation here [dimensionless]; the
                     physical value is an increasing affine map of u axis by
                     axis, so a Pearson correlation in u equals the physical one
    J(u)             density.log_prob(u) [nats]: the node's J_n(u) up to a constant
    pi_n(u)          exp(J(u)) / Z_n, the node's posterior; Z_n is never computed
    EPS              1e-6, the margin kept from the box's faces
    G                grid points per axis; t, t' = 0..G-1 the grid's indices
    lo, hi           (p,) in u, or one number for every axis: the grid's limits
    lo'_a, hi'_a     max(lo_a, EPS), min(hi_a, 1 - EPS)
    h_a              (hi'_a - lo'_a) / (G - 1), axis a's grid step [u]
    g_a,t            lo'_a + t h_a, the grid (rounded to float32 by sbi's torch.linspace)
    u*               (p,) the conditioning point; u*_{-a}: u* without its entry a
    f_a(t)           pi_n(u_a = g_a,t | u_{-a} = u*_{-a})
                     = c exp(J(u* with u_a = g_a,t)), sum_t f_a(t) h_a = 1        (C1) [1/u]
    f_ab(t, t')      pi_n(u_a = g_a,t, u_b = g_b,t' | u_{-ab} = u*_{-ab})
                     = c exp(J(u* with those two)), sum f_ab h_a h_b = 1          (C2) [1/u^2]
    w_tt'            f_ab(t, t') h_a h_b; E, Var, Cov: the moments under w
    r_ab(u*)         Cov(g_a,t, g_b,t') / sqrt(Var(g_a,t) Var(g_b,t'))            (C3)
    narrow           of a pair: sqrt(smallest eigenvalue of the 2 x 2 covariance of
                     (t, t') under w), i.e. in GRID STEPS (each axis in its own);
                     of one axis: SD of t under f_a(t) h_a
    NARROW_MIN       0.6: a pair or an axis below it, or a non-finite r, is UNRESOLVED
    N, u^(j)         number of conditioning draws; the j-th, j = 1..N
    Rc_ab            mean of r_ab(u^(j)) over the draws where it is resolved
    ESS              effective number of draws of the sample the u^(j) come from

What `narrow` cannot show: it is measured on the grid, so a conditional much
narrower than one step has narrow between 0 and about 0.5 whatever its true
width (where it falls between the points decides). It is then UNRESOLVED, as it
must be, but `grid_needed` computed from it is only a first guess: evaluate
again with that grid and look at `narrow` again. A guess above MAX_G, the largest
grid the configuration accepts, is not a number to act on (far below one step it
grows without bound): `grid_needed` is then None and `grid_exceeds` True.

Pure ASCII, LF only.
"""

import math
import numbers

import numpy as np

from sbitool import progress as PG
from sbitool import toolconfig
from sbitool.problems import CANCELLED_WHAT, Cancelled, Refusal

EPS = 1e-6               # margin from the box's faces [u]: density is -inf on them (block 84)
NARROW_MIN = 0.6         # smallest resolved width [grid steps] (SPEC 85.2)
MIN_STEP = 100 * 2.0 ** -24   # smallest grid step [u]: float32 rounding of a point <= 0.5 % of a step
MIN_G = 2                # a grid has two ends
MIN_COMMON_CELLS = 5     # `on_common_grid`: the cells a node's range must cover, on each axis
MAX_G = toolconfig.row("inference.conditional.grid")["range"][1]   # the largest grid that can be set

NAME_FEW = "Fewer than two parameters"
NAME_DRAWS = "More conditioning draws than draws"
NAME_OUTSIDE = "Conditioning point outside the box"
NAME_ZERO = "No density on the grid"
NAME_SETTING = "Invalid setting"
NAME_DATA = "Invalid data"

STEP_DISTRIBUTIONS = "Conditional distributions"
STEP_CORRELATIONS = "Conditional correlations"
KEPT_WHAT = "The finished parts are kept: running it again goes on from them."


class ConditionalsRefused(Refusal):
    """The conditionals refuse their input (name, line, what, key)."""


# ------------------------------------------------------------ checks of the input

def _int(v, label, least):
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Integral) or v < least:
        raise ConditionalsRefused(NAME_SETTING, "%s is %r" % (label, v),
                                  "%s must be an integer of at least %d." % (label, least))
    return int(v)


def _array(v, label, shape_text, ndim):
    a = np.asarray(v, dtype=np.float64)
    if a.ndim != ndim:
        raise ConditionalsRefused(NAME_DATA, "%s has shape %r" % (label, a.shape),
                                  "%s must have shape %s." % (label, shape_text))
    return a


def _inside(points):
    """Refuse the first coordinate of points (n, p) that is not in (0, 1)."""
    bad = np.argwhere(~((points > 0.0) & (points < 1.0)))
    if bad.size:
        j, k = bad[0]
        raise ConditionalsRefused(NAME_OUTSIDE, "axis %d = %g" % (k, points[j, k]),
                                  "Every coordinate of a conditioning point must lie strictly "
                                  "between 0 and 1.")


def _axes(p, subset):
    """The chosen axes, (n_axes,) int64, increasing."""
    p = _int(p, "the number of parameters", 0)
    axes = list(range(p)) if subset is None else [_int(a, "an axis of the subset", 0) for a in subset]
    if len(axes) < 2:
        raise ConditionalsRefused(NAME_FEW, "%d chosen" % len(axes),
                                  "A conditional of two parameters needs at least two.")
    if any(b <= a for a, b in zip(axes, axes[1:])) or axes[-1] >= p:
        raise ConditionalsRefused(NAME_SETTING, "subset is %r" % (axes,),
                                  "The subset must list distinct axes below %d in increasing "
                                  "order." % p)
    return np.array(axes, dtype=np.int64)


def _limits(lo, hi, p, G):
    """(p, 2) float64: [lo'_k, hi'_k], the first and last grid point of every axis [u]."""
    try:
        lo, hi = (np.broadcast_to(np.asarray(v, dtype=np.float64), (p,)) for v in (lo, hi))
    except ValueError:
        raise ConditionalsRefused(NAME_DATA, "lo and hi do not have %d values" % p,
                                  "The grid's limits are one number, or one per parameter.") from None
    lim = np.stack([np.maximum(lo, EPS), np.minimum(hi, 1.0 - EPS)], axis=1)
    ok = (lo >= 0.0) & (hi <= 1.0) & ((lim[:, 1] - lim[:, 0]) / (G - 1) >= MIN_STEP)
    if not np.all(ok):
        k = int(np.argmin(ok))
        raise ConditionalsRefused(NAME_SETTING, "axis %d: grid from %g to %g" % (k, lo[k], hi[k]),
                                  "The grid's limits must satisfy 0 <= lo < hi <= 1, with steps of "
                                  "at least %.1g (the densities are evaluated in single "
                                  "precision)." % MIN_STEP)
    return lim


# ------------------------------------------------------------ one conditional

def _log_grid(density, u_star, lim, a, b, G):
    """J on the grid at u* (p,): (G,) float64 when a == b, else (G, G) float64 AS SBI
    RETURNS IT, axis b along the first array axis."""
    import torch
    from sbi.analysis import eval_conditional_density
    with torch.no_grad():
        L = eval_conditional_density(density, torch.as_tensor(u_star, dtype=torch.float64)[None, :],
                                     torch.as_tensor(lim), dim1=int(a), dim2=int(b), resolution=G,
                                     return_raw_log_prob=True)
    return L.detach().cpu().numpy().astype(np.float64)


def _weights(L):
    """exp(L - max L), float64; None when the density is zero everywhere on the grid or
    any value is NaN or +infinity."""
    top = np.max(L)
    return np.exp(L - top) if np.isfinite(top) else None


def _narrow(w):
    """The `narrow` of weights w (G,) or (G, G), in grid steps."""
    steps = np.indices(w.shape).reshape(w.ndim, -1)
    cov = np.atleast_2d(np.cov(steps, aweights=w.ravel(), ddof=0))
    return math.sqrt(max(float(np.linalg.eigvalsh(cov)[0]), 0.0))


def _corr(w):
    """(C3) of weights w (G, G) by sbi's compute_corrcoeff; NaN when a variance is zero.

    The function is given the axes in grid STEPS (0..G-1) instead of u: r does not
    change under an affine map of either axis, and sbi's products of coordinates,
    which it forms in float32, are then exact integers. In u they are rounded,
    which spoils r when the grid spans a small part of the box."""
    import torch
    from sbi.utils.conditional_density_utils import compute_corrcoeff
    G = w.shape[0]
    steps = torch.tensor([[0.0, G - 1.0]] * 2, dtype=torch.float64)
    return float(compute_corrcoeff(torch.as_tensor(w), steps))


def _weights_or_refuse(L, what):
    w = _weights(L)
    if w is None and not np.all(np.isneginf(L)):
        raise ConditionalsRefused(NAME_DATA, "%s: the density is not a number" % what,
                                  "The density returned NaN or +infinity on the grid.")
    if w is None:
        raise ConditionalsRefused(NAME_ZERO, "%s: the density is zero at every grid point" % what,
                                  "The conditional has no mass on this grid; a finer grid, or one "
                                  "placed around the point, is needed.")
    return w


# ------------------------------------------------------------ progress, cancel, checkpoint

def _reporter(step, callback):
    if callback is None:
        return PG.null()
    if not callable(callback):
        raise ConditionalsRefused(NAME_SETTING, "progress is %r" % (callback,),
                                  "progress must be a callable or None.")
    return PG.Reporter(step, ("pairs",), callback=callback)


def _poll(cancel, step, checkpoint):
    if cancel is not None and cancel():
        raise Cancelled("%s: cancelled" % step, CANCELLED_WHAT if checkpoint is None else KEPT_WHAT)


def _load(checkpoint, identity):
    """The checkpoint's state, or None when there is none. identity: {key: array} that
    must equal the state's; else the checkpoint belongs to another computation."""
    state = None if checkpoint is None else checkpoint.load()
    if state is None:
        return None
    for key, value in identity.items():
        if not np.array_equal(state.get(key), value):
            raise ConditionalsRefused(NAME_DATA, "the saved parts have another %s" % key,
                                      "They were computed for another point, grid or subset and "
                                      "cannot be continued.")
    return state


# ------------------------------------------------------------ public: indices and counts

def pairs(p, subset=None):
    """(n_pairs, 2) int64: the pairs a < b of the p axes, or of the increasing list
    `subset` of at least two of them, in the order of numpy.triu_indices."""
    axes = _axes(p, subset)
    i, j = np.triu_indices(len(axes), 1)
    return np.stack([axes[i], axes[j]], axis=1)


def condition_indices(S, N, seed):
    """(N,) int64: which of the S draws to condition on: the first N entries of a
    permutation of 0..S-1 fixed by (S, seed), so a larger N keeps the smaller one's."""
    S, N, seed = _int(S, "the number of draws", 1), _int(N, "the number of conditioning draws", 1), \
        _int(seed, "the seed", 0)
    if N > S:
        raise ConditionalsRefused(NAME_DRAWS, "%d conditioning draws of %d" % (N, S),
                                  "Each draw is used once: ask for fewer, or draw more from the "
                                  "posterior first.", values={"N": N, "S": S})
    order = np.random.default_rng(np.random.SeedSequence([seed, 1])).permutation(S)
    return order[:N].astype(np.int64)


def part_of(N, part, n_parts):
    """(N_part,) int64: arange(part, N, n_parts), the positions (0-based, among the N
    conditions) that part `part` of `n_parts` computes; empty when part >= N."""
    N, n_parts = _int(N, "the number of conditioning draws", 1), _int(n_parts, "the number of parts", 1)
    part = _int(part, "the part", 0)
    if part >= n_parts:
        raise ConditionalsRefused(NAME_SETTING, "part %d of %d" % (part, n_parts),
                                  "Parts are counted from 0.")
    return np.arange(part, N, n_parts, dtype=np.int64)


def evaluations(p_or_subset_size, G, N=None):
    """int: points at which the density is evaluated. N None: `distributions`' grids,
    n_axes G + n_pairs G^2 (its `log_joint_at_point` is one point more); N given:
    `correlations_at` N conditions, N n_pairs G^2. n_pairs = n_axes (n_axes - 1) / 2."""
    n = _int(p_or_subset_size, "the number of parameters", 2)
    G = _int(G, "the grid", MIN_G)
    n_pairs = n * (n - 1) // 2
    if N is None:
        return n * G + n_pairs * G * G
    return _int(N, "the number of conditioning draws", 0) * n_pairs * G * G


def _points_needed(narrow, G):
    """float: 1 + (G - 1) NARROW_MIN / narrow, not rounded [points per axis]; None when narrow
    [grid steps] is 0 or not finite (all mass on one grid point: nothing can be said)."""
    G = _int(G, "the grid", MIN_G)
    narrow = float(narrow)
    if not (math.isfinite(narrow) and narrow > 0.0):
        return None
    return 1 + (G - 1) * (NARROW_MIN / narrow)


def grid_needed(narrow, G):
    """int: ceil(1 + (G - 1) NARROW_MIN / narrow), the points per axis that would bring a
    conditional of width `narrow` [steps of a grid of G points] to NARROW_MIN steps.
    None when that number exceeds MAX_G (`grid_exceeds` says so), and when narrow is 0 or
    not finite (nothing can be said). A first guess only when narrow is below about 0.5
    (module docstring)."""
    need = _points_needed(narrow, G)
    return None if need is None or need > MAX_G else int(math.ceil(need))


def grid_exceeds(narrow, G):
    """bool: whether the number `grid_needed` would give exceeds MAX_G, the maximum of the
    configuration's inference.conditional.grid. False when nothing can be said."""
    need = _points_needed(narrow, G)
    return need is not None and need > MAX_G


def resolved(narrow, r=None):
    """Boolean array: where the grid resolves the conditional: narrow >= NARROW_MIN and,
    when r is given, r finite (SPEC 85.2)."""
    ok = np.asarray(narrow) >= NARROW_MIN
    return ok if r is None else ok & np.isfinite(r)


# ------------------------------------------------------------ public: the conditionals

def distributions(density, u_star, G, subset=None, lo=0.0, hi=1.0, progress=None, cancel=None,
                  checkpoint=None):
    """The one- and two-dimensional conditionals (C1), (C2) at the point u_star (p,).

    G         points per axis; lo, hi: the grid's limits [u] (module docstring), one
              number or (p,); subset: None (every axis) or an increasing list of >= 2.
    progress  None or a callable given block 71's record; unit: one pair.
    cancel    None or a callable; True raises problems.Cancelled before the next pair.
    checkpoint  None or an object with load() -> dict | None and save(dict); saved
              after every pair: what is needed to go on, as arrays and one int.

    Returns {"grid": (n_axes, G) float64 [u], one row per chosen axis,
             "one": (n_axes, G) float32, f_a; "two": (n_pairs, G, G) float32, f_ab with
             axis a (the smaller) along the first array axis, pairs in `pairs`' order,
             "narrow_one": (n_axes,), "narrow_two": (n_pairs,) float64 [grid steps]: judge
             them with `resolved`; "log_joint_at_point": J(u_star) [nats]}."""
    import torch
    u_star = _array(u_star, "the conditioning point", "(p,)", 1)
    p = u_star.size
    axes, ab = _axes(p, subset), pairs(p, subset)
    G = _int(G, "the grid", MIN_G)
    lim = _limits(lo, hi, p, G)
    _inside(u_star[None, :])
    h = (lim[:, 1] - lim[:, 0]) / (G - 1)
    rep = _reporter(STEP_DISTRIBUTIONS, progress)
    two = np.empty((len(ab), G, G), dtype=np.float32)
    narrow_two = np.empty(len(ab))
    identity = {"u_star": u_star, "axes": axes, "limits": lim, "G": G}

    state = _load(checkpoint, identity)
    rep.start("pairs", total=len(ab))
    if state is None:
        _poll(cancel, STEP_DISTRIBUTIONS, checkpoint)
        done = 0
        one, narrow_one = np.empty((len(axes), G), dtype=np.float32), np.empty(len(axes))
        for i, a in enumerate(axes):
            w = _weights_or_refuse(_log_grid(density, u_star, lim, a, a, G), "axis %d" % a)
            one[i] = w / (w.sum() * h[a])
            narrow_one[i] = _narrow(w)
        with torch.no_grad():
            log_joint = float(density.log_prob(torch.as_tensor(u_star)[None, :])[0])
    else:
        done = int(state["done"])
        one, narrow_one, log_joint = state["one"], state["narrow_one"], float(state["log_joint_at_point"])
        two[:done], narrow_two[:done] = state["two"], state["narrow_two"]
    rep.update(done=done)
    for i in range(done, len(ab)):
        _poll(cancel, STEP_DISTRIBUTIONS, checkpoint)
        a, b = ab[i]
        w = _weights_or_refuse(_log_grid(density, u_star, lim, a, b, G), "axis %d and axis %d" % (a, b)).T
        two[i] = w / (w.sum() * h[a] * h[b])
        narrow_two[i] = _narrow(w)
        if checkpoint is not None:
            checkpoint.save(dict(identity, done=i + 1, one=one.copy(), narrow_one=narrow_one.copy(),
                                 log_joint_at_point=log_joint, two=two[:i + 1].copy(),
                                 narrow_two=narrow_two[:i + 1].copy()))
        rep.update(done=i + 1)
    rep.finish()
    # the points sbi evaluated: its own torch.linspace call, float32
    grid = np.stack([torch.linspace(float(lim[a, 0]), float(lim[a, 1]), G).numpy() for a in axes])
    return {"grid": grid.astype(np.float64), "one": one, "two": two, "narrow_one": narrow_one,
            "narrow_two": narrow_two, "log_joint_at_point": log_joint}


def on_common_knots(grids, curves):
    """(knots, values): K nodes' one-dimensional conditionals of one axis at common points (block
    E8, point 5 (iii)).

    grids, curves  K arrays (G,) each: g_k, increasing, and f_k there (`distributions`' "one"). Node
                   k's density is read as the piecewise-linear function through its values, 0 outside
                   [g_k[0], g_k[-1]].
    knots          the sorted union of the grids' points, and beside every end of a grid that lies
                   inside the union's range the next float64 outside that grid, where that node's
                   density is 0 already: a density that is not 0 at its grid's end stops there
                   instead of sloping down to another node's next point
    values         K arrays, numpy.interp of each at the knots

    The mean of the K functions is linear between two knots, so its values there are the whole of
    it, without a resampling error, and its trapezoid integral is the mean of the K trapezoid
    integrals. Each of those is 1 - h_k (f_k[0] + f_k[-1]) / 2 and not 1: (C1) is normalised by the
    sum over the G points times the step h_k, which counts the two end points whole."""
    ends = np.concatenate([[np.nextafter(g[0], -np.inf), np.nextafter(g[-1], np.inf)]
                           for g in grids])
    lo, hi = min(g[0] for g in grids), max(g[-1] for g in grids)
    knots = np.unique(np.concatenate(list(grids) + [ends[(ends > lo) & (ends < hi)]]))
    return knots, [np.interp(knots, g, f, left=0.0, right=0.0) for g, f in zip(grids, curves)]


def on_common_grid(grids_a, grids_b, tables, G):
    """(grid_a, grid_b, values): K nodes' two-dimensional conditionals of one pair on a common grid
    (block E8, point 5 (iv)), or None when they are not resolved on it.

    grids_a, grids_b, tables   K of each: (G_k,), (G_k,) and f_ab (G_k, G_k), axis a first
    grid_a, grid_b (G,)        equally spaced over the union of the nodes' ranges
    values                     K arrays (G, G) float64: the table by bilinear interpolation, 0
                               outside the node's own rectangle, normalised as (C2) is: its sum
                               times the area of a cell is 1
    None: on some axis a node's own range spans fewer than MIN_COMMON_CELLS steps of the common
    grid, or its table is 0 at every common point."""
    from scipy.interpolate import RegularGridInterpolator
    axes, steps = [], []
    for grids in (grids_a, grids_b):
        lo, hi = min(g[0] for g in grids), max(g[-1] for g in grids)
        steps.append((hi - lo) / (G - 1))
        if min(g[-1] - g[0] for g in grids) < MIN_COMMON_CELLS * steps[-1]:
            return None
        axes.append(np.linspace(lo, hi, G))
    points, values = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1), []
    for ga, gb, f in zip(grids_a, grids_b, tables):
        v = RegularGridInterpolator((ga, gb), np.asarray(f, dtype=np.float64), method="linear",
                                    bounds_error=False, fill_value=0.0)(points)
        mass = v.sum() * steps[0] * steps[1]
        if not mass > 0.0:
            return None
        values.append(v / mass)
    return axes[0], axes[1], values


def correlations_at(density, conditions, G, subset=None, lo=0.0, hi=1.0, progress=None, cancel=None,
                    checkpoint=None):
    """(C3) of every pair at every condition.

    conditions  (n_c, p) points of the open box, n_c >= 0. G, subset, lo, hi, progress,
              cancel: as `distributions` (progress counts pairs over all conditions).
    checkpoint  as `distributions`, saved after every CONDITION. A checkpoint of the
              first conditions of a longer list is continued (N raised), and one of a
              longer list is cut.

    Returns {"r": (n_c, n_pairs) float32, "narrow": (n_c, n_pairs) float32 [grid steps]},
    as computed, UNRESOLVED PAIRS INCLUDED: `resolved(narrow, r)` marks them and
    `average` leaves them out. r is NaN when a variance is zero; r NaN and narrow 0 when
    the density is zero (or not a number) on the pair's whole grid. A row depends on its
    condition only, so conditions computed in parts and put together are bit-equal to
    one run."""
    conditions = _array(conditions, "the conditions", "(n_c, p)", 2)
    n_c, p = conditions.shape
    axes, ab = _axes(p, subset), pairs(p, subset)
    G = _int(G, "the grid", MIN_G)
    lim = _limits(lo, hi, p, G)
    _inside(conditions)
    rep = _reporter(STEP_CORRELATIONS, progress)
    r, narrow = (np.empty((n_c, len(ab)), dtype=np.float32) for _ in range(2))
    identity = {"axes": axes, "limits": lim, "G": G}

    state = _load(checkpoint, identity)
    done = 0
    if state is not None:
        done = min(int(state["done"]), n_c)
        if not np.array_equal(state["conditions"][:done], conditions[:done]):
            raise ConditionalsRefused(NAME_DATA, "the saved parts have other conditions",
                                      "They were computed at other draws and cannot be continued.")
        r[:done], narrow[:done] = state["r"][:done], state["narrow"][:done]
    rep.start("pairs", total=n_c * len(ab))
    rep.update(done=done * len(ab))
    for j in range(done, n_c):
        for i, (a, b) in enumerate(ab):
            _poll(cancel, STEP_CORRELATIONS, checkpoint)
            w = _weights(_log_grid(density, conditions[j], lim, a, b, G))
            r[j, i], narrow[j, i] = (np.nan, 0.0) if w is None else (_corr(w), _narrow(w))
            rep.update(advance=1)
        if checkpoint is not None:
            checkpoint.save(dict(identity, done=j + 1, conditions=conditions[:j + 1].copy(),
                                 r=r[:j + 1].copy(), narrow=narrow[:j + 1].copy()))
    rep.finish()
    return {"r": r, "narrow": narrow}


def average(r, narrow, ess):
    """The conditional correlation matrix from `correlations_at`'s arrays.

    r, narrow  (N, n_pairs), n_pairs = q (q - 1) / 2, q the number of chosen axes;
    ess        ESS > 0 of the sample the conditions were drawn from.
    With n_ab the number of conditions at which pair ab is resolved:
      R (q, q)           Rc_ab = mean of r_ab over those conditions, NaN when
                         n_ab < N / 2; Rc_aa = 1; symmetric
      se (q, q)          sd (ddof 1) of r_ab over them / sqrt(min(n_ab, ESS)); NaN where
                         R is NaN or n_ab < 2; 0 on the diagonal
      n_resolved (q, q)  n_ab, int64; N on the diagonal
      unresolved_share   share of the N n_pairs values that were left out
    Where n_ab < N the mean is over a SUBSET of the conditions, the wider ones."""
    r = _array(r, "r", "(N, n_pairs)", 2)
    narrow = np.asarray(narrow)
    N, n_pairs = r.shape
    q = (1 + math.isqrt(1 + 8 * n_pairs)) // 2
    if narrow.shape != r.shape or N < 1 or n_pairs < 1 or q * (q - 1) // 2 != n_pairs:
        raise ConditionalsRefused(NAME_DATA, "r has shape %r, narrow %r" % (r.shape, narrow.shape),
                                  "Both must be (N, n_pairs), N >= 1, n_pairs the number of pairs of "
                                  "two or more axes.")
    if not float(ess) > 0.0:
        raise ConditionalsRefused(NAME_SETTING, "the effective number of draws is %r" % (ess,),
                                  "It must be greater than 0.")
    ok = resolved(narrow, r)
    n = ok.sum(axis=0)
    mean, se = np.full(n_pairs, np.nan), np.full(n_pairs, np.nan)
    for i in range(n_pairs):
        if n[i] >= N / 2:
            x = r[ok[:, i], i]
            mean[i] = x.mean()
            if n[i] > 1:
                se[i] = x.std(ddof=1) / math.sqrt(min(n[i], float(ess)))
    iu = np.triu_indices(q, 1)

    def matrix(values, diagonal, dtype=np.float64):
        out = np.full((q, q), diagonal, dtype=dtype)
        out[iu] = values
        out.T[iu] = values
        return out

    return {"R": matrix(mean, 1.0), "se": matrix(se, 0.0), "n_resolved": matrix(n, N, np.int64),
            "unresolved_share": float(1.0 - ok.mean())}
