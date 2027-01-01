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
PT-TOY-ERR-01 in kl_and_entropy.

Pure ASCII, LF only.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np  # noqa: F401  (kl_and_entropy returns numpy arrays)
import torch


@dataclass(frozen=True)
class ToyConfig:
    """Parameters of the toy problem. Contract: fields and defaults are fixed by the SPEC."""

    dim_x: int = 16                            # D, the dimension of a window x; int >= 6
    sigma: float = 0.3                         # standard deviation of the noise; > 0
    grid: Tuple[int, int, int] = (96, 96, 32)  # cells of the midpoint grid along theta_1, theta_2, theta_3
    kappa: float = 0.943                       # the corner is theta_1 > kappa and theta_2 > kappa; in (0, 1)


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
    raise NotImplementedError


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
        raise NotImplementedError

    def sample(self, theta: torch.Tensor, gen: torch.Generator) -> torch.Tensor:
        """One window per row of theta: x = B f(theta) + sigma eps.

        theta: float32 (n, 3) in (0, 1)^3. gen: the generator of eps.
        Returns: float32 (n, dim_x). Raises ValueError as `signals` does.
        """
        # PT-TOY-SIM-01
        raise NotImplementedError

    def log_lik(self, theta: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        """l(theta; x) = - | B^T x - f(theta) |_2^2 / (2 sigma^2), the log likelihood
        up to a term without theta, for one window x.

        theta: (g, 3) in (0, 1)^3; x: (dim_x,). Both are cast up to float64.
        Returns: float64 (g,), nats.
        """
        raise NotImplementedError

    def log_evidence(self, x: torch.Tensor, grid: Optional[Tuple[int, int, int]] = None) -> float:
        """log Z_grid(x) = log sum_c exp(l(theta_c; x)) - log G on the midpoint grid of
        G = n_1 n_2 n_3 cells with centres theta_c (grid None: cfg.grid).

        x: (dim_x,). Returns: a Python float, nats.
        """
        raise NotImplementedError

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
        raise NotImplementedError


def prior_draws(n: int, gen: torch.Generator) -> torch.Tensor:
    """n draws of the prior: float32 (n, 3), uniform on (0, 1)^3, entries clamped to
    [2^-24, 1 - 2^-24] so that none is exactly 0 or 1."""
    raise NotImplementedError


def corner_draws(n: int, cfg: ToyConfig, gen: torch.Generator) -> torch.Tensor:
    """n draws of the prior restricted to the corner: float32 (n, 3), theta_1 and
    theta_2 uniform on (kappa, 1), theta_3 uniform on (0, 1); entries clamped to
    [2^-24, 1 - 2^-24], and theta_1, theta_2 strictly above kappa."""
    raise NotImplementedError


def in_corner(theta: torch.Tensor, cfg: ToyConfig) -> torch.Tensor:
    """Bool tensor (n,): theta_1 > kappa and theta_2 > kappa. theta: (n, 3)."""
    raise NotImplementedError


def kl_and_entropy(log_p, log_q, w):
    """Errors against the exact posterior, per window.

    KL_hat(x_i) = sum_s w_is (log_p_is - log_q_is);  H_hat(x_i) = - sum_s w_is log_p_is.

    log_p, log_q, w: arrays or tensors (n, S); each row of w sums to 1 (within
    1e-9; else ValueError). Returns (kl, entropy): two numpy float64 arrays
    (n,), nats. Raises ValueError for mismatched shapes or a non-finite entry.
    """
    # PT-TOY-ERR-01
    raise NotImplementedError
