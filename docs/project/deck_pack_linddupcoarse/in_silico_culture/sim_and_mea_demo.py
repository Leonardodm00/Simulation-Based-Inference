
"""sim_and_mea_demo.py -- one neurons-only run of the pipeline + virtual-MEA traces.

Usage: python sim_and_mea_demo.py <repo>/hpc <out_dir> <conn_prob> <simtime_s>
Needs brian2 and a C++ compiler. Runs HPC_single_run.py (mode Neuronal, 159
neurons, 350 um square, flat wiring, every model parameter at its registry
nominal value), then the modules of "MEA Traces" with PipelineConfig defaults,
and writes <out_dir>/mea_demo.npz for designer_figures.py.
The recording noise seed (1) and the template seed are this demo's own, not
those of a campaign.
"""
import os, sys, subprocess
import numpy as np

hpc, out, conn_prob, simtime = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
lib = os.path.join(hpc, "Phenomenological_finalv1")
os.makedirs(out, exist_ok=True)
subprocess.run([sys.executable, os.path.join(lib, "HPC_single_run.py"), "--out_dir", out,
                "--lib_dir", lib, "--mode", "Neuronal", "--simtime", str(simtime), "--Nn", "159",
                "--c_max", "350", "--conn_rule", "flat", "--conn_prob", conn_prob, "--dpi", "60"],
               check=True, cwd=out, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(hpc, "MEA Traces"))
import process_campaign as PC, mea_probe as P, mea_synthesis as S, mea_detection as D
import eap_template_library as EAP

topo = np.load(os.path.join(out, "topology.npz")); d = np.load(os.path.join(out, "iter_0000000.npz"))
N_pos = np.asarray(topo["N_pos"], float)
spk_t = np.asarray(d["spk_N_t"], float); spk_i = np.asarray(d["spk_N_i"], np.int64)
Nn = N_pos.shape[0]; cnt = np.bincount(spk_i, minlength=Nn) / simtime
print("neurons", Nn, "synapses", topo["S_i"].size, "spikes", spk_t.size,
      "mean rate Hz %.2f" % (spk_t.size / Nn / simtime),
      "per-neuron rate min/median/max Hz %.2f %.2f %.2f" % (cnt.min(), np.median(cnt), cnt.max()))
cfg = PC.PipelineConfig()
probe = P.make_probe(350.0, cfg.probe_cfg()); W = P.compute_weights(N_pos, probe, cfg.scaling())
reach = P.reach_mask(W, floor=cfg.gamma * cfg.target_noise_uv)
lib_e = EAP.generate_template_library(n_templates=30, seed=0)
lib_fs = S.prepare_library_at_fs(lib_e, cfg.fs)
ta = S.assign_templates(Nn, lib_e["templates"].shape[0], seed=cfg.tmpl_seed_base)
nr = S.calibrate_noise_rms(cfg.fs, (cfg.band_lo, cfg.band_hi), cfg.target_noise_uv, order=cfg.filt_order)
traces, t = S.synthesize_traces(spk_t, spk_i, W, lib_fs, ta, cfg.fs, simtime, noise_rms=nr, reach=reach, seed=1)
det = D.detect(traces, cfg.fs, cfg.detect_cfg())
filt = S.bandpass(traces, cfg.fs, cfg.band_lo, cfg.band_hi, order=cfg.filt_order)
print("detections", det["t"].size, "per electrode", np.bincount(det["ch"], minlength=9).tolist(),
      "noise level uV", np.round(det["sigma"], 1).tolist())
h, _ = np.histogram(spk_t, bins=np.arange(0, simtime + 0.1, 0.1))
print("population spikes per 100 ms:", h.tolist())
np.savez_compressed(os.path.join(out, "mea_demo.npz"), filt=filt.astype(np.float32), t=t, det_t=det["t"],
                    det_ch=det["ch"], sigma=det["sigma"], centers=probe["centers"], N_pos=N_pos,
                    spk_t=spk_t, spk_i=spk_i, S_i=topo["S_i"], S_j=topo["S_j"])
