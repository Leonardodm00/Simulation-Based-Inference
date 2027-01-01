"""The toy's estimator -- Block 2 of specs/POSTTRAIN.md.

A small copy of the project's estimator: an encoder onto the unit sphere and
a conditional neural spline flow on the widened box, joint training with
early stopping, HPD values. Its interface is the one the post-training of
step S3 trains through: embed, log_q on a stored embedding, draw,
flow_parameters.

Units: theta, x and z dimensionless; log densities in nats; HPD values in [0, 1].

Identification codes defined here (one marker comment each, in the symbol
named): PT-TOY-ENC-01 in ToyNet.embed (with ToyNet.__init__); PT-TOY-FLOW-01
in ToyNet.log_q (with ToyNet.draw); PT-TOY-FIT-01 in fit; PT-TOY-HPD-01 in hpd.

Pure ASCII, LF only.
"""

from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class NetConfig:
    """Sizes of the toy's estimator. Contract: fields and defaults are fixed by the SPEC."""

    dim_x: int = 16        # dimension of a window
    dim_z: int = 8         # dimension of the embedding (unit sphere of R^dim_z)
    hidden: int = 128      # width of the encoder's two hidden layers
    flow_hidden: int = 128  # width of the flow's two hidden layers
    transforms: int = 4    # spline transforms of the flow
    bins: int = 8          # bins of each spline
    pad: float = 0.02      # the flow lives on the widened box (-pad, 1 + pad)^3; > 0


@dataclass(frozen=True)
class FitConfig:
    """Training of the toy's estimator. Contract: fields and defaults are fixed by the SPEC."""

    batch: int = 256       # rows per batch
    lr: float = 1e-3       # Adam's learning rate (1e-3 for the joint training; pass 3e-4 for a flow-only stage)
    epochs: int = 80       # at most this many epochs
    patience: int = 8      # stop after this many epochs without a decrease of more than 1e-6
    clip: float = 5.0      # gradient-norm clipping (torch.nn.utils.clip_grad_norm_)


class ToyNet(torch.nn.Module):
    """Encoder onto the unit sphere and conditional flow on the widened box."""

    def __init__(self, cfg: NetConfig):
        """The encoder h: Linear(dim_x, hidden), ReLU, Linear(hidden, hidden), ReLU,
        Linear(hidden, dim_z). The flow q_u: zuko.flows.NSF(features=3,
        context=dim_z, transforms=transforms, bins=bins,
        hidden_features=(flow_hidden, flow_hidden)). Raises ValueError for pad <= 0.
        """
        raise NotImplementedError

    def embed(self, x: torch.Tensor) -> torch.Tensor:
        """z = h(x) / | h(x) |_2.  x: float32 (n, dim_x). Returns float32 (n, dim_z), rows of norm 1."""
        # PT-TOY-ENC-01
        raise NotImplementedError

    def log_q(self, theta: torch.Tensor, z: torch.Tensor) -> torch.Tensor:
        """log q(theta | z) on the widened box.

        With t_j = (theta_j + pad) / (1 + 2 pad), u_j = log t_j - log(1 - t_j):
            log q(theta | z) = log q_u(u | z) - sum_j [log t_j + log(1 - t_j)] - 3 log(1 + 2 pad).

        theta: float32 (n, 3) in (-pad, 1 + pad)^3; z: float32 (n, dim_z).
        Returns float32 (n,), nats. Raises ValueError for a theta outside the
        widened box, a non-finite input or mismatched shapes.
        """
        # PT-TOY-FLOW-01
        raise NotImplementedError

    def draw(self, z: torch.Tensor, n: int, seed: int) -> torch.Tensor:
        """n draws theta ~ q(. | z) for one embedding, never clipped:
        theta = (1 + 2 pad) sigmoid(u) - pad with u ~ q_u(. | z).

        zuko samples from torch's global generator: the draws are made inside
        torch.random.fork_rng() after torch.manual_seed(seed), which leaves the
        global generator as it was. z: float32 (dim_z,); n: int >= 1.
        Returns float32 (n, 3) in the widened box; no gradient.
        """
        raise NotImplementedError

    def flow_parameters(self):
        """The flow's parameters (a list), for an optimiser of the flow alone."""
        raise NotImplementedError

    def encoder_parameters(self):
        """The encoder's parameters (a list)."""
        raise NotImplementedError


def fit(net, theta, x, theta_sel, x_sel, cfg: FitConfig, gen: torch.Generator,
        train_encoder: bool, draw_batch=None, w_sel=None) -> dict:
    """Train `net` by minimising the mean over a batch of - log q(theta_i | h(x_i)).

    Adam(lr) on all parameters (train_encoder True) or on the flow's alone
    (False; the embeddings of the training and selection rows are then computed
    once, without gradient). One epoch is floor(n / batch) batches. A batch is
    `batch` consecutive rows of a fresh permutation (torch.randperm with `gen`)
    of the n training rows or, when `draw_batch` is given, the rows
    draw_batch(gen) returns (an int64 tensor (batch,) of training-row indices).
    Gradients are clipped to the norm cfg.clip.

    The selection loss is the mean of - log q over the selection pairs, weighted
    by w_sel when given (sum_i w_i (- log q_i) / sum_i w_i). It is computed
    before the first epoch (epoch 0) and after each epoch; the state with the
    smallest selection loss is kept and loaded back at the end; training stops
    after cfg.patience epochs without a decrease of more than 1e-6, or after
    cfg.epochs.

    theta: float32 (n, 3) in (0, 1)^3; x: float32 (n, dim_x); theta_sel, x_sel:
    the selection pairs, (n_sel, 3) and (n_sel, dim_x); w_sel: None or float
    (n_sel,) >= 0 with a positive sum.
    Returns {"best_epoch": int (0 = before any training), "epochs": int (epochs
    run), "train_last": float or None (mean training loss of the last epoch
    run), "sel_best": float}; the net is left in its best state, in eval mode.
    Raises ValueError for mismatched shapes, n < batch, or a w_sel that is
    negative somewhere or sums to 0.
    """
    # PT-TOY-FIT-01
    raise NotImplementedError


def hpd(net, x, theta, n_draws: int, seed: int):
    """HPD values of true parameters under the flow's posteriors.

    hpd_i = the share of n_draws draws theta' ~ q(. | z_i), z_i = embed(x_i),
    with log q(theta' | z_i) >= log q(theta_i | z_i), by npe_local.hpd_values
    (hpc/npe_local.py; import _ptpath first). The draws are made as in
    ToyNet.draw, inside one torch.random.fork_rng() seeded with `seed`.

    x: float32 (n, dim_x); theta: float32 (n, 3) in (0, 1)^3; n_draws: int >= 1.
    Returns numpy float64 (n,) in [0, 1]. No gradient.
    """
    # PT-TOY-HPD-01
    raise NotImplementedError
