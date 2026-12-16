#!/usr/bin/env python3
"""Plot the preprocessed real windows of a bank: one trace per window.

Usage:
  python3 view_real_bank.py <bank_dir> [out.png]
  e.g. python3 view_real_bank.py /davinci-1/home/ldellamea/banks/linddupcoarse_real ~/real_windows.png

Reads every shard_*.npz of the bank ("x": (n, W) the preprocessed window,
"well", "cls") and its .json sidecar (W, fs or T_win, class names). Plots
the windows as stored -- what the network receives -- one row per window,
grouped by class and well, each row on its own scale. Loading and plotting
are separate functions; nothing is recomputed.
"""
import glob
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_bank(bank_dir):
    """(x (n, W) float, well (n,), cls (n,), sidecar dict) over all shards."""
    paths = sorted(glob.glob(os.path.join(bank_dir, "shard_*.npz")))
    if not paths:
        raise SystemExit("no shard_*.npz in %s" % bank_dir)
    xs, wells, clss = [], [], []
    for p in paths:
        with np.load(p) as z:
            xs.append(np.asarray(z["x"], dtype=float))
            wells.append(np.asarray(z["well"]))
            clss.append(np.asarray(z["cls"]))
    with open(os.path.splitext(paths[0])[0] + ".json") as fh:
        side = json.load(fh)
    return np.concatenate(xs), np.concatenate(wells), np.concatenate(clss), side


def time_axis(n_samples, side):
    """Seconds per sample from the sidecar: T_win / W if present, else 1 / fs,
    else the sample index (unit said on the axis)."""
    if side.get("T_win") and side.get("W"):
        return np.arange(n_samples) * float(side["T_win"]) / float(side["W"]), "time (s)"
    if side.get("fs"):
        return np.arange(n_samples) / float(side["fs"]), "time (s)"
    return np.arange(n_samples), "sample"


def plot_windows(x, well, cls, side, out):
    order = np.lexsort((np.arange(len(cls)), well, cls))      # by class, then well
    names = (side.get("latent_spec") or {}).get("classes") or []
    t, xlabel = time_axis(x.shape[1], side)
    colours = ["#d9578a", "#5b4fcf", "#2a9d8f", "#e9a23b"]
    fig, axes = plt.subplots(len(order), 1, figsize=(11, 0.55 * len(order) + 1.2),
                             sharex=True, squeeze=False)
    for ax, i in zip(axes[:, 0], order):
        c = int(cls[i])
        ax.plot(t, x[i], lw=0.5, color=colours[c % len(colours)])
        label = names[c] if c < len(names) else "class %d" % c
        ax.set_ylabel("%s\nwell %s" % (label, well[i]), rotation=0, ha="right",
                      va="center", fontsize=7)
        ax.set_yticks([])
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
    axes[-1, 0].set_xlabel(xlabel)
    fig.suptitle("Preprocessed real windows as stored in the bank (%d windows, W = %d); "
                 "each row on its own vertical scale" % (x.shape[0], x.shape[1]), fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    bank = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "real_windows.png"
    x, well, cls, side = load_bank(bank)
    print("windows %d, W %d, T_win %s, fs %s, classes %s"
          % (x.shape[0], x.shape[1], side.get("T_win"), side.get("fs"),
             (side.get("latent_spec") or {}).get("classes")))
    print("per window: min %.3g, mean %.3g, max %.3g (over all)" % (x.min(), x.mean(), x.max()))
    plot_windows(x, well, cls, side, out)
    print("VIEW OK: %s" % out)


if __name__ == "__main__":
    main()
