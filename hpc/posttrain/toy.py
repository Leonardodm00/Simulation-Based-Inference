"""The toy problem and its exact posterior -- Block 1 of specs/POSTTRAIN.md.

A three-parameter simulator whose posterior p(theta | x) is known on a grid,
with a corner of the prior where simulated windows are sparse. Later blocks
are tested on it; it is never run on real data.

Notation (specs/POSTTRAIN.md, sec. 2 and Block 1): theta in (0, 1)^3, prior
pi uniform; x in R^D, D = dim_x; f : (0, 1)^3 -> R^5 the signals; B in
R^{D x 5} with orthonormal columns; sigma the noise's standard deviation.
Units: theta and x dimensionless; log densities, KL and entropies in nats.

Identification codes defined here (one marker comment each, in the symbol
named): PT-TOY-SIG-01 in signals; PT-TOY-SIM-01 in Simulator.sample (with
Simulator.__init__, which draws B); PT-TOY-POST-01 in
Simulator.posterior_draws (with Simulator.log_lik and Simulator.log_evidence);
PT-TOY-ERR-01 in kl_and_entropy; PT-TOY-CFG-01 in ToyConfig; PT-TOY-PRIOR-01
in prior_draws (with corner_draws and in_corner).

Pure ASCII, LF only.
"""

import math
from dataclasses import dataclass
from numbers import Integral
from typing import Optional, Tuple

import numpy as np
import torch

_EDGE = 2.0 ** -24       # theta drawn here stays in [_EDGE, 1 - _EDGE], exact in float32
_CHUNK_CELLS = 2 ** 18   # grid cells evaluated at once (memory only, never the result's definition)
_W_SUM_TOL = 1e-9        # kl_and_entropy: how far a row of weights may sum from 1


@dataclass(frozen=True)
class ToyConfig:
    """Parameters of the toy problem. Contract: fields and defaults are fixed by the SPEC."""

    # PT-TOY-CFG-01
    dim_x: int = 16                            # D, the dimension of a window x; int >= 6
    sigma: float = 0.3                         # standard deviation of the noise; > 0
    grid: Tuple[int, int, int] = (96, 96, 32)  # cells of the midpoint grid along theta_1, theta_2, theta_3
    kappa: float = 0.943                       # the corner is theta_1 > kappa and theta_2 > kappa; in (0, 1)


def _check_count(name: str, n) -> int:
    if isinstance(n, bool) or not isinstance(n, Integral) or n < 1:
        raise ValueError("%s must be an int >= 1, got %r" % (name, n))
    return int(n)


def _check_grid(grid) -> Tuple[int, int, int]:
    if not isinstance(grid, (tuple, list)) or len(grid) != 3:
        raise ValueError("grid must be three ints >= 1, got %r" % (grid,))
    return tuple(_check_count("grid", n) for n in grid)


def _check_cfg(cfg: ToyConfig) -> None:
    if _check_count("dim_x", cfg.dim_x) < 6:
        raise ValueError("dim_x must be >= 6, got %r" % (cfg.dim_x,))
    if not 0.0 < cfg.sigma < math.inf:
        raise ValueError("sigma must be finite and > 0, got %r" % (cfg.sigma,))
    _check_grid(cfg.grid)
    if not 0.0 < cfg.kappa < 1.0:
        raise ValueError("kappa must lie in (0, 1), got %r" % (cfg.kappa,))


def _check_theta(theta: torch.Tensor, ndim: Optional[int] = None) -> None:
    """ValueError unless theta is float32 or float64, (..., 3) (with `ndim`
    dimensions when given), every entry in (0, 1); a NaN fails the comparison."""
    if not torch.is_tensor(theta) or theta.dtype not in (torch.float32, torch.float64):
        raise ValueError("theta must be a float32 or float64 tensor")
    if theta.ndim < 1 or theta.shape[-1] != 3 or (ndim is not None and theta.ndim != ndim):
        raise ValueError("theta has the wrong shape: %s" % (tuple(theta.shape),))
    if not bool(((theta > 0.0) & (theta < 1.0)).all()):
        raise ValueError("theta has a non-finite entry or an entry outside (0, 1)")


def _to_open_box(theta: torch.Tensor) -> torch.Tensor:
    """The float32 cast clamped to [2^-24, 1 - 2^-24]."""
    return theta.to(torch.float32).clamp(_EDGE, 1.0 - _EDGE)


def _g(u: torch.Tensor) -> torch.Tensor:
    return 6.0 * torch.expm1(3.0 * u) / math.expm1(3.0)


def signals(theta: torch.Tensor) -> torch.Tensor:
    """The signals f(theta).

    With g(u) = 6 (exp(3 u) - 1) / (exp(3) - 1), a = g(theta_1), b = g(theta_2),
    c = 2 theta_3 - 1:
        f(theta) = ( a, b, 1.5 sin(a - b), 2 c cos(pi (a + b) / 6), sin(2 a) cos(b) ).

    theta: tensor (..., 3), every entry in (0, 1), float32 or float64.
    Returns: tensor (..., 5) in the dtype of theta.
    Raises ValueError for a last dimension other than 3, a non-finite entry or
    an entry outside (0, 1).
    """
    # PT-TOY-SIG-01
    _check_theta(theta)
    a, b, c = _g(theta[..., 0]), _g(theta[..., 1]), 2.0 * theta[..., 2] - 1.0
    return torch.stack((a, b, 1.5 * torch.sin(a - b),
                        2.0 * c * torch.cos(math.pi * (a + b) / 6.0),
                        torch.sin(2.0 * a) * torch.cos(b)), dim=-1)


# Custom: the grid posterior with its draws and weights (log_lik to
# posterior_draws). No library gives the posterior of this simulator.
# Checked: scipy.integrate.nquad (the evidence of one window, no draws).
class Simulator:
    """x | theta = B f(theta) + sigma eps, eps ~ N(0, I_D), and its exact posterior on a grid.

    Attribute B: float32 tensor (dim_x, 5) with orthonormal columns.
    """

    def __init__(self, cfg: ToyConfig, gen: torch.Generator):
        """Draw B: the first five columns of the Q factor (torch.linalg.qr) of a
        dim_x x dim_x matrix of standard normal entries drawn in float64 from
        `gen`; stored float32. Raises ValueError for a cfg outside its ranges
        (dim_x >= 6, sigma > 0, grid of three ints >= 1, kappa in (0, 1)).
        """
        _check_cfg(cfg)
        self.cfg = cfg
        normal = torch.randn(cfg.dim_x, cfg.dim_x, generator=gen, dtype=torch.float64)
        self.B = torch.linalg.qr(normal)[0][:, :5].to(torch.float32).contiguous()
        self._grid_signals = None  # f at the centres of cfg.grid, filled at the first use

    def sample(self, theta: torch.Tensor, gen: torch.Generator) -> torch.Tensor:
        """One window per row of theta: x = B f(theta) + sigma eps.

        theta: float32 (n, 3) in (0, 1)^3. gen: the generator of eps.
        Returns: float32 (n, dim_x). Raises ValueError as `signals` does.
        """
        # PT-TOY-SIM-01
        _check_theta(theta, ndim=2)
        f = signals(theta).to(torch.float32)
        eps = torch.randn(f.shape[0], self.cfg.dim_x, generator=gen, dtype=torch.float32)
        return f @ self.B.T + self.cfg.sigma * eps

    def _project(self, x: torch.Tensor) -> torch.Tensor:
        """B^T x in float64, (5,), of one checked window x."""
        if not torch.is_tensor(x) or tuple(x.shape) != (self.cfg.dim_x,):
            raise ValueError("x must be one window, a tensor (%d,)" % self.cfg.dim_x)
        x = x.to(torch.float64)
        if not bool(torch.isfinite(x).all()):
            raise ValueError("x has a non-finite entry")
        return self.B.to(torch.float64).T @ x

    def _log_lik_of(self, f: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        """l from the signals f (g, 5) and y = B^T x (5,), both float64: (g,)."""
        return -((y - f) ** 2).sum(dim=-1) / (2.0 * self.cfg.sigma ** 2)

    @staticmethod
    def _signals_by_chunk(grid: Tuple[int, int, int]):
        """Yield f at the centres of `grid`, float64 (cells, 5), theta_3 running
        fastest: cell (i1, i2, i3) has the index (i1 n_2 + i2) n_3 + i3."""
        m1, m2, m3 = ((torch.arange(n, dtype=torch.float64) + 0.5) / n for n in grid)
        for part in m1.split(max(1, _CHUNK_CELLS // (grid[1] * grid[2]))):
            centres = torch.meshgrid(part, m2, m3, indexing="ij")
            yield signals(torch.stack(centres, dim=-1).reshape(-1, 3))

    def _cells_log_lik(self, y: torch.Tensor) -> torch.Tensor:
        """l(theta_c; x) at every centre of cfg.grid, float64 (G,)."""
        if self._grid_signals is None:
            self._grid_signals = torch.cat(list(self._signals_by_chunk(_check_grid(self.cfg.grid))))
        return self._log_lik_of(self._grid_signals, y)

    def log_lik(self, theta: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        """l(theta; x) = - | B^T x - f(theta) |_2^2 / (2 sigma^2), the log likelihood
        up to a term without theta, for one window x.

        theta: (g, 3) in (0, 1)^3; x: (dim_x,). Both are cast up to float64.
        Returns: float64 (g,), nats.
        """
        _check_theta(theta, ndim=2)
        return self._log_lik_of(signals(theta.to(torch.float64)), self._project(x))

    def log_evidence(self, x: torch.Tensor, grid: Optional[Tuple[int, int, int]] = None) -> float:
        """log Z_grid(x) = log sum_c exp(l(theta_c; x)) - log G on the midpoint grid of
        G = n_1 n_2 n_3 cells with centres theta_c (grid None: cfg.grid).

        x: (dim_x,). Returns: a Python float, nats.
        """
        grid = _check_grid(self.cfg.grid if grid is None else grid)
        y = self._project(x)
        if grid == tuple(self.cfg.grid):
            log_sum = torch.logsumexp(self._cells_log_lik(y), dim=0)
        else:
            log_sum = torch.logsumexp(torch.stack([
                torch.logsumexp(self._log_lik_of(f, y), dim=0)
                for f in self._signals_by_chunk(grid)]), dim=0)
        return float(log_sum) - math.log(math.prod(grid))

    def posterior_draws(self, x: torch.Tensor, n_post: int, gen: torch.Generator):
        """Weighted draws of the exact posterior p(. | x) of one window.

        A cell c(s) ~ P(x), P_c(x) = softmax_c l(theta_c; x) on cfg.grid; theta_s
        uniform in that cell; weight w_s proportional to
        exp(l(theta_s; x) - l(theta_{c(s)}; x)), normalised over the n_post draws;
        log p_hat(theta_s | x) = l(theta_s; x) - log Z_grid(x).

        x: (dim_x,); n_post: int >= 1; gen: the generator of the cells and of
        the positions inside them (no global generator is used).
        Returns (theta, log_p, w): theta float32 (n_post, 3) in (0, 1)^3; log_p
        float64 (n_post,), nats; w float64 (n_post,), summing to 1.
        The positions are computed in float64; the returned theta is the float32
        cast clamped to [2^-24, 1 - 2^-24] (a cast can round a draw to 0 or 1),
        and l(theta_s; x) is evaluated at the returned theta.
        """
        # PT-TOY-POST-01
        n_post = _check_count("n_post", n_post)
        y = self._project(x)
        l_cells = self._cells_log_lik(y)
        cell = torch.multinomial(torch.softmax(l_cells, dim=0), n_post, replacement=True, generator=gen)
        _, n2, n3 = self.cfg.grid
        index = torch.stack((torch.div(cell, n2 * n3, rounding_mode="floor"),
                             torch.div(cell, n3, rounding_mode="floor") % n2, cell % n3), dim=-1)
        inside = torch.rand(n_post, 3, generator=gen, dtype=torch.float64)
        theta = _to_open_box((index + inside) / torch.tensor(self.cfg.grid, dtype=torch.float64))
        l_draws = self._log_lik_of(signals(theta.to(torch.float64)), y)
        w = torch.softmax(l_draws - l_cells[cell], dim=0)
        return theta, l_draws - self.log_evidence(x), w


def prior_draws(n: int, gen: torch.Generator) -> torch.Tensor:
    """n draws of the prior: float32 (n, 3), uniform on (0, 1)^3, entries clamped to
    [2^-24, 1 - 2^-24] so that none is exactly 0 or 1."""
    # PT-TOY-PRIOR-01
    n = _check_count("n", n)
    return _to_open_box(torch.rand(n, 3, generator=gen, dtype=torch.float64))


def corner_draws(n: int, cfg: ToyConfig, gen: torch.Generator) -> torch.Tensor:
    """n draws of the prior restricted to the corner: float32 (n, 3), theta_1 and
    theta_2 uniform on (kappa, 1), theta_3 uniform on (0, 1); entries clamped to
    [2^-24, 1 - 2^-24], and theta_1, theta_2 strictly above kappa."""
    n = _check_count("n", n)
    _check_cfg(cfg)
    lowest = np.float32(cfg.kappa)  # becomes the smallest float32 strictly above kappa
    while float(lowest) <= cfg.kappa:
        lowest = np.nextafter(lowest, np.float32(2.0))
    if float(lowest) > 1.0 - _EDGE:
        raise ValueError("no float32 lies in (kappa, 1) for kappa = %r" % (cfg.kappa,))
    u = torch.rand(n, 3, generator=gen, dtype=torch.float64)
    u[:, :2] = cfg.kappa + (1.0 - cfg.kappa) * u[:, :2]
    theta = _to_open_box(u)
    theta[:, :2] = theta[:, :2].clamp(min=float(lowest))
    return theta


def in_corner(theta: torch.Tensor, cfg: ToyConfig) -> torch.Tensor:
    """Bool tensor (n,): theta_1 > kappa and theta_2 > kappa. theta: (n, 3)."""
    _check_theta(theta, ndim=2)
    _check_cfg(cfg)
    # float64: a float32 comparison would round kappa first
    return (theta[:, :2].to(torch.float64) > cfg.kappa).all(dim=1)


def kl_and_entropy(log_p, log_q, w):
    """Errors against the exact posterior, per window.

    KL_hat(x_i) = sum_s w_is (log_p_is - log_q_is);  H_hat(x_i) = - sum_s w_is log_p_is.

    log_p, log_q, w: arrays or tensors (n, S); every weight >= 0 and each row
    of w sums to 1 (within 1e-9; else ValueError). Returns (kl, entropy): two
    numpy float64 arrays (n,), nats. Raises ValueError for mismatched shapes, a
    non-finite entry or a negative weight.
    """
    # PT-TOY-ERR-01
    log_p, log_q, w = (
        np.asarray(v.detach().cpu().numpy() if torch.is_tensor(v) else v, dtype=np.float64)
        for v in (log_p, log_q, w))
    if log_p.ndim != 2 or not log_p.shape == log_q.shape == w.shape:
        raise ValueError("log_p, log_q and w must share one shape (n, S), got %s, %s, %s"
                         % (log_p.shape, log_q.shape, w.shape))
    if not all(np.isfinite(v).all() for v in (log_p, log_q, w)):
        raise ValueError("log_p, log_q or w has a non-finite entry")
    if np.any(w < 0.0):
        raise ValueError("w has a negative weight")
    if np.any(np.abs(w.sum(axis=1) - 1.0) > _W_SUM_TOL):
        raise ValueError("a row of w does not sum to 1")
    return (w * (log_p - log_q)).sum(axis=1), -(w * log_p).sum(axis=1)
