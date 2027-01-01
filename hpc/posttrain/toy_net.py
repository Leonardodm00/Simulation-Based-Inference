"""The toy's estimator -- Block 2 of specs/POSTTRAIN.md.

A small copy of the project's estimator: an encoder onto the unit sphere and
a conditional neural spline flow on the widened box, joint training with
early stopping, HPD values. Its interface is the one the post-training of
step S3 trains through: embed, log_q on a stored embedding, draw,
flow_parameters.

Units: theta, x and z dimensionless; log densities in nats; HPD values in [0, 1].

Identification codes defined here (one marker comment each, in the symbol
named): PT-TOY-ENC-01 in ToyNet.embed (with ToyNet.__init__); PT-TOY-FLOW-01
in ToyNet.log_q (with ToyNet.draw); PT-TOY-FIT-02 in fit; PT-TOY-HPD-01 in hpd;
PT-TOY-NETCFG-01 in NetConfig (with FitConfig).

Pure ASCII, LF only.
"""

from dataclasses import dataclass
import math
import numbers

import numpy as np
import torch
import zuko

import _ptpath  # noqa: F401  (puts hpc/ on sys.path)
from npe_local import hpd_values

# Evaluations of the flow per pass in hpd (rows times draws): memory, not science.
_HPD_CHUNK = 32768


def _check_int(name, value):
    """ValueError unless `value` is an integer >= 1; a bool is not one."""
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value < 1:
        raise ValueError("%s must be an int >= 1, got %r" % (name, value))


def _check_positive(name, value):
    """ValueError unless `value` is a finite number > 0; a bool is not one."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real) \
            or not (math.isfinite(value) and value > 0):
        raise ValueError("%s must be finite and > 0, got %r" % (name, value))


def _check_net_config(cfg):
    """The ranges of NetConfig."""
    for name in ("dim_x", "dim_z", "hidden", "flow_hidden", "transforms", "bins"):
        _check_int(name, getattr(cfg, name))
    _check_positive("pad", cfg.pad)


def _check_fit_config(cfg, n):
    """The ranges of FitConfig, for n training rows."""
    for name in ("batch", "epochs", "patience"):
        _check_int(name, getattr(cfg, name))
    for name in ("lr", "clip"):
        _check_positive(name, getattr(cfg, name))
    if cfg.batch > n:
        raise ValueError("batch must be in 1 to n = %d, got %r" % (n, cfg.batch))


def _check_float32(name, a):
    """ValueError unless `a` is a float32 torch tensor."""
    if not isinstance(a, torch.Tensor) or a.dtype != torch.float32:
        raise ValueError("%s must be a float32 torch tensor, got %s"
                         % (name, getattr(a, "dtype", type(a).__name__)))


def _check_matrix(name, a, width):
    """ValueError unless `a` is a finite float32 (n, width) tensor."""
    _check_float32(name, a)
    if a.ndim != 2 or a.shape[1] != width:
        raise ValueError("%s must be (n, %d), got %s" % (name, width, tuple(a.shape)))
    if not torch.isfinite(a).all():
        raise ValueError("%s has a non-finite entry" % name)


def _check_pairs(name, theta, x, net):
    """ValueError unless (theta, x) are matching rows, theta in the widened box."""
    _check_matrix("theta%s" % name, theta, 3)
    _check_matrix("x%s" % name, x, net.cfg.dim_x)
    if theta.shape[0] != x.shape[0]:
        raise ValueError("theta%s has %d rows, x%s has %d"
                         % (name, theta.shape[0], name, x.shape[0]))
    net._edge_distances(theta, "theta%s" % name)


@dataclass(frozen=True)
class NetConfig:
    """Sizes of the toy's estimator. Contract: fields and defaults are fixed by the SPEC.
    Ranges (checked by ToyNet, ValueError naming the field): every size an int >= 1;
    pad finite and > 0."""

    # PT-TOY-NETCFG-01
    dim_x: int = 16        # dimension of a window
    dim_z: int = 8         # dimension of the embedding (unit sphere of R^dim_z)
    hidden: int = 128      # width of the encoder's two hidden layers
    flow_hidden: int = 128  # width of the flow's two hidden layers
    transforms: int = 4    # spline transforms of the flow
    bins: int = 8          # bins of each spline
    pad: float = 0.02      # the flow lives on the widened box (-pad, 1 + pad)^3; > 0


@dataclass(frozen=True)
class FitConfig:
    """Training of the toy's estimator. Contract: fields and defaults are fixed by the SPEC.
    Ranges (checked by fit, ValueError naming the field): batch an int in 1 to n; lr finite
    and > 0; epochs and patience ints >= 1; clip finite and > 0."""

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
        hidden_features=(flow_hidden, flow_hidden)). Raises ValueError naming the
        field for a cfg outside its ranges (every size an int >= 1; pad finite, > 0).
        """
        super().__init__()
        _check_net_config(cfg)
        self.cfg = cfg
        self.encoder = torch.nn.Sequential(
            torch.nn.Linear(cfg.dim_x, cfg.hidden), torch.nn.ReLU(),
            torch.nn.Linear(cfg.hidden, cfg.hidden), torch.nn.ReLU(),
            torch.nn.Linear(cfg.hidden, cfg.dim_z))
        self.flow = zuko.flows.NSF(
            features=3, context=cfg.dim_z, transforms=cfg.transforms,
            bins=cfg.bins, hidden_features=(cfg.flow_hidden, cfg.flow_hidden))

    def embed(self, x: torch.Tensor) -> torch.Tensor:
        """z = h(x) / | h(x) |_2.  x: float32 (n, dim_x). Returns float32 (n, dim_z), rows of norm 1.
        Raises ValueError for an x that is not a float32 tensor (n, dim_x) or is not finite."""
        # PT-TOY-ENC-01
        _check_matrix("x", x, self.cfg.dim_x)
        h = self.encoder(x)
        return h / torch.linalg.vector_norm(h, dim=1, keepdim=True)

    def _edge_distances(self, theta, name="theta"):
        """theta_j + pad and 1 + pad - theta_j, both > 0 inside the widened box.

        Taken apart, neither loses digits near its own edge. ValueError outside.
        """
        low, high = theta + self.cfg.pad, (1.0 + self.cfg.pad) - theta
        if not ((low > 0).all() and (high > 0).all()):
            raise ValueError("%s outside the widened box (-pad, 1 + pad)^3" % name)
        return low, high

    def _sample(self, z, n):
        """n draws for each row of z, from torch's global generator: (n, rows, 3)."""
        u = self.flow(z).sample((n,))
        return (1.0 + 2.0 * self.cfg.pad) * torch.sigmoid(u) - self.cfg.pad

    def log_q(self, theta: torch.Tensor, z: torch.Tensor) -> torch.Tensor:
        """log q(theta | z) on the widened box.

        With t_j = (theta_j + pad) / (1 + 2 pad), u_j = log t_j - log(1 - t_j):
            log q(theta | z) = log q_u(u | z) - sum_j [log t_j + log(1 - t_j)] - 3 log(1 + 2 pad).

        theta: float32 (n, 3) in (-pad, 1 + pad)^3; z: float32 (n, dim_z).
        Returns float32 (n,), nats. Raises ValueError for a theta outside the
        widened box, a non-finite input, mismatched shapes, or a theta or z that
        is not a float32 tensor.
        """
        # PT-TOY-FLOW-01
        # Custom: the logit of the widened box with its log determinant, written
        # out as in the SPEC. Checked: zuko.transforms, torch.distributions
        # (SigmoidTransform, AffineTransform), which would hide the refusals.
        _check_matrix("theta", theta, 3)
        _check_matrix("z", z, self.cfg.dim_z)
        if theta.shape[0] != z.shape[0]:
            raise ValueError("theta has %d rows, z has %d" % (theta.shape[0], z.shape[0]))
        width = 1.0 + 2.0 * self.cfg.pad
        low, high = self._edge_distances(theta)
        log_t, log_1mt = torch.log(low / width), torch.log(high / width)
        log_qu = self.flow(z).log_prob(log_t - log_1mt)
        return log_qu - (log_t + log_1mt).sum(dim=1) - 3.0 * math.log(width)

    def draw(self, z: torch.Tensor, n: int, seed: int) -> torch.Tensor:
        """n draws theta ~ q(. | z) for one embedding, never clipped:
        theta = (1 + 2 pad) sigmoid(u) - pad with u ~ q_u(. | z).

        zuko samples from torch's global generator: the draws are made inside
        torch.random.fork_rng() after torch.manual_seed(seed), which leaves the
        global generator as it was. z: float32 (dim_z,); n: int >= 1.
        Returns float32 (n, 3) in the widened box; no gradient.
        """
        _check_float32("z", z)
        if z.ndim != 1:
            raise ValueError("z must be (%d,), got %s" % (self.cfg.dim_z, tuple(z.shape)))
        _check_matrix("z", z[None], self.cfg.dim_z)
        _check_int("n", n)
        with torch.no_grad(), torch.random.fork_rng():
            torch.manual_seed(seed)
            return self._sample(z[None], n)[:, 0]

    def flow_parameters(self):
        """The flow's parameters (a list), for an optimiser of the flow alone."""
        return list(self.flow.parameters())

    def encoder_parameters(self):
        """The encoder's parameters (a list)."""
        return list(self.encoder.parameters())


def _check_weights(w_sel, n_sel):
    """The selection weights as float64, normalised to sum 1 (equal when None)."""
    if w_sel is None:
        return torch.full((n_sel,), 1.0 / n_sel, dtype=torch.float64)
    w = torch.as_tensor(w_sel, dtype=torch.float64)
    if w.shape != (n_sel,):
        raise ValueError("w_sel must be (%d,), got %s" % (n_sel, tuple(w.shape)))
    if not (torch.isfinite(w).all() and (w >= 0).all() and w.sum() > 0):
        raise ValueError("w_sel must be finite, >= 0, with a positive sum")
    return w / w.sum()


def _epoch_batches(n, cfg, gen, draw_batch):
    """The floor(n / batch) index tensors of one epoch."""
    perm = torch.randperm(n, generator=gen) if draw_batch is None else None
    for b in range(n // cfg.batch):
        if draw_batch is None:
            yield perm[b * cfg.batch:(b + 1) * cfg.batch]
            continue
        rows = draw_batch(gen)
        if not (hasattr(rows, "shape") and hasattr(rows, "dtype")):  # a list, None, ...
            raise ValueError("draw_batch must return an int64 torch tensor (%d,), got %s"
                             % (cfg.batch, type(rows).__name__))
        if rows.shape != (cfg.batch,) or rows.dtype != torch.int64:
            raise ValueError("draw_batch must return int64 (%d,), got %s %s"
                             % (cfg.batch, rows.dtype, tuple(rows.shape)))
        if rows.min() < 0 or rows.max() >= n:
            raise ValueError("draw_batch returned a row outside 0 .. %d" % (n - 1))
        yield rows


def fit(net, theta, x, theta_sel, x_sel, cfg: FitConfig, gen: torch.Generator,
        train_encoder: bool, draw_batch=None, w_sel=None) -> dict:
    """Train `net` by minimising the mean over a batch of - log q(theta_i | h(x_i)).

    Adam(lr) on all parameters (train_encoder True) or on the flow's alone
    (False; the embeddings of the training and selection rows are then computed
    once, without gradient). One epoch is floor(n / batch) batches. A batch is
    `batch` consecutive rows of a fresh permutation (torch.randperm with `gen`)
    of the n training rows or, when `draw_batch` is given, the rows
    draw_batch(gen) returns (an int64 torch tensor (batch,) of training-row indices).
    Gradients are clipped to the norm cfg.clip.

    The selection loss is the mean of - log q over the selection pairs, weighted
    by w_sel when given (sum_i w_i (- log q_i) / sum_i w_i). It is computed
    before the first epoch (epoch 0) and after each epoch; the state with the
    smallest selection loss is kept and loaded back at the end; training stops
    after cfg.patience epochs without a decrease of more than 1e-6, or after
    cfg.epochs. A selection loss that is NaN counts as no decrease.

    Divergence: when an embedding computed here (of a batch or of the selection
    rows, train_encoder True) has a non-finite entry, or a batch's training loss
    is not finite, the state with the smallest selection loss so far is loaded
    into the net, the net is put in eval mode and RuntimeError names the epoch.

    theta: float32 (n, 3) in the widened box (the toy's own pairs lie in
    (0, 1)^3); x: float32 (n, dim_x); theta_sel, x_sel: the selection pairs,
    (n_sel, 3) and (n_sel, dim_x); w_sel: None or float (n_sel,) >= 0 with a
    positive sum.
    Returns {"best_epoch": int (0 = before any training), "epochs": int (epochs
    run, at least 1), "train_last": float (mean training loss of the last epoch
    run), "sel_best": float}; the net is left in its best state, in eval mode.
    Raises ValueError for mismatched shapes, a tensor that is not float32, a
    theta outside the widened box, n < batch, an empty selection set, a cfg
    field outside its range (naming it), a draw_batch result that is not a torch
    int64 tensor (batch,) within 0 to n - 1, or a w_sel that is negative or
    non-finite somewhere or sums to 0; RuntimeError for a training that diverges.
    """
    # PT-TOY-FIT-02
    # Custom: a short training loop. Checked: the pipeline's train_joint, which
    # needs the pipeline's batcher, shards and config.
    _check_pairs("", theta, x, net)
    _check_pairs("_sel", theta_sel, x_sel, net)
    n, n_sel = theta.shape[0], theta_sel.shape[0]
    _check_fit_config(cfg, n)
    if n_sel < 1:
        raise ValueError("no selection pairs")
    w = _check_weights(w_sel, n_sel)

    def snapshot():
        return {k: v.detach().clone() for k, v in net.state_dict().items()}

    epoch, best_epoch, best_state = 0, 0, snapshot()

    def diverged(what):
        """Leave the net in its best state so far; the error to raise."""
        net.load_state_dict(best_state)
        net.eval()
        return RuntimeError("training diverged in epoch %d: %s is not finite; the net holds "
                            "the state of epoch %d" % (epoch, what, best_epoch))

    if train_encoder:
        params, ctx, ctx_sel = list(net.parameters()), x, x_sel

        def embed(windows):
            z = net.embed(windows)
            if not torch.isfinite(z).all():
                raise diverged("an embedding")
            return z
    else:  # the stored embeddings take the windows' place
        params = net.flow_parameters()
        with torch.no_grad():
            ctx, ctx_sel = net.embed(x), net.embed(x_sel)

        def embed(z):
            return z

    def selection_loss():
        with torch.no_grad():
            log_q = net.log_q(theta_sel, embed(ctx_sel))
        return float(-(w * log_q.double()).sum())

    opt = torch.optim.Adam(params, lr=cfg.lr)
    best = selection_loss()
    reference, stale = best, 0  # the last value that counted as a decrease; epochs since
    train_last = None
    net.train()
    while epoch < cfg.epochs and stale < cfg.patience:
        epoch += 1
        losses = []
        for rows in _epoch_batches(n, cfg, gen, draw_batch):
            loss = -net.log_q(theta[rows], embed(ctx[rows])).mean()
            losses.append(loss.item())
            if not math.isfinite(losses[-1]):
                raise diverged("a batch's training loss")
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, cfg.clip)
            opt.step()
        train_last = float(np.mean(losses))
        sel = selection_loss()
        if sel < best:
            best, best_epoch, best_state = sel, epoch, snapshot()
        if sel < reference - 1e-6:
            reference, stale = sel, 0
        else:
            stale += 1
    net.load_state_dict(best_state)
    net.eval()
    return {"best_epoch": best_epoch, "epochs": epoch,
            "train_last": train_last, "sel_best": best}


def hpd(net, x, theta, n_draws: int, seed: int):
    """HPD values of true parameters under the flow's posteriors.

    hpd_i = the share of n_draws draws theta' ~ q(. | z_i), z_i = embed(x_i),
    with log q(theta' | z_i) >= log q(theta_i | z_i), by npe_local.hpd_values
    (hpc/npe_local.py; import _ptpath first). The draws are made as in
    ToyNet.draw, inside one torch.random.fork_rng() seeded with `seed`.

    x: float32 (n, dim_x); theta: float32 (n, 3) in the widened box; n_draws:
    int >= 1; seed: int. Returns numpy float64 (n,) in [0, 1]. No gradient.
    Raises ValueError as log_q does, and for an n_draws that is not an int >= 1.
    """
    # PT-TOY-HPD-01
    _check_pairs("", theta, x, net)
    _check_int("n_draws", n_draws)
    n, step = x.shape[0], max(1, _HPD_CHUNK // n_draws)
    out = np.empty(n, dtype=np.float64)
    with torch.no_grad(), torch.random.fork_rng():
        torch.manual_seed(seed)
        for a in range(0, n, step):
            z = net.embed(x[a:a + step])
            draws = net._sample(z, n_draws).transpose(0, 1)  # (rows, n_draws, 3)
            log_draws = net.log_q(draws.reshape(-1, 3), z.repeat_interleave(n_draws, dim=0))
            out[a:a + step] = hpd_values(net.log_q(theta[a:a + step], z).numpy(),
                                         log_draws.reshape(-1, n_draws).numpy())
    return out
