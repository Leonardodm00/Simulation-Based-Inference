
"""designer_figures.py -- the three figures of the LCDUP15 designer note.

Usage:  python designer_figures.py mea_demo.npz
mea_demo.npz is written by sim_and_mea_demo.py (one 12 s neurons-only run of
HPC_single_run.py at the registry's nominal parameters, conn_prob 0.03, then the
virtual-MEA code of hpc/MEA Traces with its default settings).
Figure 3 needs no input: it integrates the CAdEx equations of
ASD_fun_BD_cpp.py (lines 980-981, reset at line 1303) for ONE isolated neuron,
noise and synapses off, with the nominal values of HPC_single_run.py.
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

C_MAX = 350.0      # um, launch_LCDUP.sh C_MAX
EDGE = 25.0        # um, mea_probe.py ProbeConfig.edge
K_THR = 5.0        # mea_detection.py DetectConfig.k
T0, T1 = 6.0, 8.0  # s, window shown in figure 2
NEURON = "#3B6FB6"; ELEC = "#C8102E"; GREY = "#6B6B6B"


def fig_network(d, path):
    # Shows: Network schematic: map of the 350 um square with the 159 simulated neurons as dots, the nine virtual electrodes as squares in a 3 x 3 grid at the centre, and the outgoing connections of three example neurons as lines.
    # Methods:
    # 1. Neuron positions and connections are those of one topology built by the pipeline's own code (uniform random positions, each ordered pair connected with probability 0.03).
    # 2. Electrode positions come from the virtual-MEA code with its default settings (3 x 3, 60 um pitch, 25 um side, centred on the square).
    # 3. Only the outgoing connections of three neurons are drawn, to keep the map readable.
    P = d["N_pos"]; S_i = d["S_i"]; S_j = d["S_j"]
    fig, ax = plt.subplots(figsize=(4.6, 4.6))
    ax.add_patch(Rectangle((0, 0), C_MAX, C_MAX, fill=False, ec="black", lw=0.8))
    rng = np.random.default_rng(3)
    for n in rng.choice(P.shape[0], 3, replace=False):
        for j in S_j[S_i == n]:
            ax.plot([P[n, 0], P[j, 0]], [P[n, 1], P[j, 1]], color=GREY, lw=0.35, alpha=0.6, zorder=1)
    ax.scatter(P[:, 0], P[:, 1], s=14, color=NEURON, zorder=3, label="neuron (159)")
    for k, (cx, cy) in enumerate(d["centers"]):
        ax.add_patch(Rectangle((cx - EDGE / 2, cy - EDGE / 2), EDGE, EDGE, fc="none", ec=ELEC, lw=1.4, zorder=4,
                               label="virtual electrode (9)" if k == 0 else None))
    ax.plot([0, 0], [0, 0], color=GREY, lw=0.6, label="connections of 3 neurons")
    ax.plot([250, 350], [-14, -14], color="black", lw=2, clip_on=False)
    ax.text(300, -20, "100 um", ha="center", va="top", fontsize=8)
    ax.set_xlim(-6, C_MAX + 6); ax.set_ylim(-6, C_MAX + 6); ax.set_aspect("equal"); ax.axis("off")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.10), ncol=3, fontsize=7, handlelength=1.2, columnspacing=1.0)
    fig.savefig(path, dpi=400, bbox_inches="tight"); return fig


def fig_raster(d, path):
    # Shows: Two seconds of a simulated recording: top, raster with time across and the 159 neurons up, one dot per spike; bottom, the nine virtual-electrode voltage traces stacked, with the spikes the detector found marked above each trace.
    # Methods:
    # 1. One 12 s run of the pipeline at the registry's nominal parameters, neurons only, 159 neurons, connection probability 0.03; the two seconds from 6 s to 8 s are shown.
    # 2. Electrode traces are synthesised from the neurons' spike times by the virtual-MEA code (default settings) and band-pass filtered 300-3000 Hz.
    # 3. A spike is marked where a trace falls below -5 times its robust noise level (median absolute value / 0.6745), with a 2 ms dead time.
    t = d["t"]; f = d["filt"]; m = (t >= T0) & (t < T1)
    s = (d["spk_t"] >= T0) & (d["spk_t"] < T1)
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 6.4), sharex=True, gridspec_kw=dict(height_ratios=[1, 1.5], hspace=0.08))
    a.scatter(d["spk_t"][s] - T0, d["spk_i"][s], s=5, color=NEURON, lw=0)
    a.set_ylabel("neuron number"); a.set_ylim(-2, 160); a.set_title("Simulated activity: every neuron (top) and what the nine electrodes record (bottom)")
    a.margins(x=0)
    step = 150.0
    for e in range(9):
        off = (8 - e) * step
        b.plot(t[m] - T0, f[e, m] + off, color="black", lw=0.4)
        dm = (d["det_ch"] == e) & (d["det_t"] >= T0) & (d["det_t"] < T1)
        b.scatter(d["det_t"][dm] - T0, np.full(dm.sum(), off + 55.0), marker="|", s=22, color=ELEC, lw=0.9)
    b.set_yticks([(8 - e) * step for e in range(9)]); b.set_yticklabels(["%d" % (e + 1) for e in range(9)])
    b.set_ylabel("electrode number (red ticks: detected spikes)"); b.set_xlabel("time (s)"); b.set_xlim(0, T1 - T0); b.set_ylim(-110, 8 * step + 95)
    b.plot([(T1 - T0) * 1.012, (T1 - T0) * 1.012], [0, 100], color="black", lw=2, clip_on=False)
    b.text((T1 - T0) * 1.02, 50, "100 uV", va="center", fontsize=7, clip_on=False)
    fig.savefig(path, dpi=400, bbox_inches="tight"); return fig


def cadex_step(I_pA=15.0, T_ms=1500.0, on=250.0, off=1250.0, dt=0.05):
    # nominal values, HPC_single_run.py NOMINAL_PARAMS and ASD_fun_BD_cpp.py params_NN
    Cm, gl, El, DT, VT = 17.25, 1.15, -58.2, 2.0, -51.0          # pF nS mV mV mV
    EA, VA, DA, VR, VD = -70.0, -48.0, 5.0, -58.2, -40.0          # mV
    gbarA, dgA, tauA, tref = 0.9, 0.135, 200.0, 3.0               # nS nS ms ms
    n = int(round(T_ms / dt)); t = np.arange(n) * dt
    V = np.empty(n); g = np.empty(n); V[0] = El
    g[0] = gbarA / (1 + np.exp((VA - El) / DA)); hold = -1.0; spikes = []
    for k in range(n - 1):
        I = I_pA if on <= t[k] < off else 0.0
        g[k + 1] = g[k] + dt * (gbarA / (1 + np.exp((VA - V[k]) / DA)) - g[k]) / tauA
        if t[k] < hold:
            V[k + 1] = VR
        else:
            V[k + 1] = V[k] + dt * (gl * (El - V[k]) + gl * DT * np.exp((V[k] - VT) / DT) + g[k] * (EA - V[k]) + I) / Cm
            if V[k + 1] > VD:
                spikes.append(t[k + 1]); V[k + 1] = VR; g[k + 1] += dgA; hold = t[k + 1] + tref
    return t, V, g, np.array(spikes), (on, off, I_pA)


def fig_neuron(path):
    # Shows: Response of one model neuron to a current step: three stacked traces against time, the injected current, the membrane voltage with a tick at each spike, and the adaptation conductance.
    # Methods:
    # 1. One isolated neuron of the model (the CAdEx equations in the pipeline's code) is integrated with the registry's nominal values; noise and synapses are switched off.
    # 2. A constant current of 15 pA is injected for one second; the campaigns themselves never inject such a step, it is only a way to show the neuron's behaviour.
    # 3. The model has no spike shape: when the voltage passes -40 mV a spike is counted and the voltage is reset; the ticks mark those moments.
    t, V, g, sp, (on, off, I) = cadex_step()
    fig, ax = plt.subplots(3, 1, figsize=(7.2, 4.6), sharex=True, gridspec_kw=dict(height_ratios=[0.5, 1.6, 1], hspace=0.12))
    ax[0].plot(t / 1000, np.where((t >= on) & (t < off), I, 0.0), color="black", lw=1)
    ax[0].set_ylabel("current\n(pA)"); ax[0].set_ylim(-2, 19)
    ax[0].set_title("One model neuron, constant push for one second: it fires fast, then slows down (adaptation)")
    ax[1].plot(t / 1000, V, color=NEURON, lw=0.7); ax[1].scatter(sp / 1000, np.full(sp.size, -36.5), marker="|", s=40, color="black", lw=0.8)
    ax[1].set_ylabel("membrane voltage\n(mV)"); ax[1].set_ylim(-62, -34)
    ax[2].plot(t / 1000, g, color="#B8860B", lw=1); ax[2].set_ylabel("adaptation\nconductance (nS)"); ax[2].set_xlabel("time (s)")
    ax[2].set_ylim(0, None)
    fig.savefig(path, dpi=400, bbox_inches="tight"); return fig, sp


if __name__ == "__main__":
    d = dict(np.load(sys.argv[1]))
    plt.close(fig_network(d, "fig1_network_schematic.png"))
    plt.close(fig_raster(d, "fig2_raster_and_electrodes.png"))
    f, sp = fig_neuron("fig3_neuron_step_response.png"); plt.close(f)
