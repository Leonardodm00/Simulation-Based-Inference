# The in silico neuronal culture of LCDUP15 (campaigns n01 and n02): a plain note

Date: 2026-12-16. Repository state read: `Leonardodm00/Astro-Neuron-Network`, branch `main`, commit `01ca0cc`.
Each statement names its source in brackets. **[CODE]** = read in the code; **[CAMPAIGN]** = read in a campaign file or in a count made on the cluster; **[RUN]** = produced by running the code for this note; **NOT VERIFIED** = could not be confirmed, do not put it on a slide as a fact.

Short names for the sources: *launcher* = `hpc/Phenomenological_finalv1/LindaColloDUP/launch_LCDUP.sh`; *driver* = `.../HPC_single_run.py`; *model* = `.../ASD_fun_BD_cpp.py`; *MEA code* = `hpc/MEA Traces/` (`process_campaign.py`, `mea_probe.py`, `mea_detection.py`); *n02 handoff* = `docs/project/HANDOFF_2026-12-12_ANN_reply_to_SBI_n02_facts.md` (the record of what was launched and counted for n02).

## 1. The network in plain words

- **Confirmed: 159 neurons, all excitatory, 1300 neurons/mm², a 350 µm square, neurons only.** The launcher sets the side to 350 µm, the density to 1300 neurons/mm² and the mode to "Neuronal", with the astrocyte fraction required to stay 0 [CODE: launcher]. The number of neurons is density × area, rounded: 1300 × 0.35² = 159.25 → 159 [CODE: driver, `resolve_population_from_density`]. One correction of wording: the neuron model is called **CAdEx** (conductance-based adaptive exponential integrate-and-fire) [CODE: model].
- **All of one kind.** Every neuron has the same equations and every synapse is excitatory (glutamate acting on AMPA and NMDA receptors); the model has no inhibitory neuron in this mode [CODE: model]. Neurons differ only by a small fixed random offset in their resting drive and by their position and wiring [CODE: model].
- **Where they sit.** Positions are drawn at random, uniformly over the square [CODE: driver]. Figure 1.
- **How they are connected.** For every ordered pair of neurons (A→B and B→A are separate), a connection is made with the same probability `conn_prob`, whatever the distance between them; a neuron never connects to itself; the square has hard edges (no wrap-around) [CODE: driver, launcher]. `conn_prob` is therefore the wiring density: 0.01 gives about 1.6 outgoing connections per neuron, 0.4 about 63 (159 − 1 possible targets × `conn_prob`; arithmetic, not a count). It is drawn once per network, between 0.01 and 0.4, and shared by the simulations run on that network [CODE: launcher].
- **What drives the activity.** Nothing stimulates the culture from outside. Each neuron's voltage is jostled by its own random noise; `Sigma` (in mV) sets how strong that jostling is. Spikes that the noise triggers then spread through the connections [CODE: model, `noise` term].
- **Astrocytes.** The code contains an astrocyte model, but it is switched off in both campaigns: no astrocyte is simulated [CODE: launcher; CAMPAIGN: n02 handoff].

## 2. The neuron and the synapse

**Neuron (CAdEx).** Each neuron is a single point with one voltage. The voltage leaks back to rest, and near threshold it accelerates by itself; when it passes −40 mV a spike is counted and the voltage is reset and held for 3 ms [CODE: model]. **Adaptation** is the neuron's tiredness: a braking current that grows a little with every spike (`delta_gA`) and with sustained excitation (`gbarA`), then fades with a time constant `tauA`. A neuron pushed steadily therefore fires fast at first and then slows down (Figure 3) [CODE: model; RUN].

**Synapse.** Each connection has a limited stock of neurotransmitter. A spike releases a fraction of what is available; the stock then refills slowly. **Short-term plasticity** is this bookkeeping: over a burst of spikes a synapse gets weaker as its stock runs down (depression) and can get briefly stronger because each spike raises the released fraction (facilitation). Besides the release locked to each spike ("synchronous"), the synapse also leaks single packets at random for a while after activity ("asynchronous" release) [CODE: model, Tsodyks–Markram-type equations].

**Receptors.** The released glutamate opens two receptor types on the receiving neuron: **AMPA** (strength `g_ampa`) and **NMDA** (strength `g_nmda`); the NMDA current includes the usual voltage-dependent magnesium block, so it passes more current when the neuron is already excited [CODE: model]. No GABA (inhibitory) receptor is modelled [CODE: model].

## 3. The free parameters of n02

Fourteen quantities change from one simulation to the next: 13 model parameters, each drawn independently inside its range, plus `conn_prob`, drawn per network. Ranges, units and scales: [CAMPAIGN: n02 handoff, section 2, taken from the patched launch]; meanings: [CODE: model and the comments of the driver's parameter registry]. "Log" means values are spread evenly across orders of magnitude.

| Name in the code | Plain meaning | Unit | Range | Scale |
|---|---|---|---|---|
| `Sigma` | how strong the random jostling of each neuron's voltage is | mV | 1 – 15 | linear |
| `gbarA` | how hard the brake pulls when a neuron stays excited | nS | 0.01 – 10 | log |
| `tauA` | how long a neuron stays tired after firing | ms | 3 – 20000 | log |
| `delta_gA` | how much each spike adds to the neuron's tiredness | nS | 0.005 – 30 | log |
| `U_0_sr` | share of a synapse's available stock released by a spike | none | 0.01 – 0.7 | log |
| `Omega_f_sr` | how quickly the spike-by-spike boost of release fades | 1/s | 0.1 – 4.5 | log |
| `Omega_d` | how quickly a synapse refills its stock | 1/s | 0.02 – 4.5 | log |
| `U_0_ar` | how much each spike raises the random, delayed release | none | 0.0001 – 0.05 | log |
| `U_max` | ceiling of the random, delayed release rate | 1/ms | 0.1 – 1 | log |
| `Omega_f_ar` | how quickly the random, delayed release dies out | 1/s | 0.1 – 4.5 | log |
| `x0` | size of one packet of neurotransmitter, as a share of the stock | none | 0.05 – 0.5 | log |
| `g_ampa` | strength of the fast (AMPA) part of a connection | nS | 0.01 – 10 | log |
| `g_nmda` | strength of the slow (NMDA) part of a connection | nS | 0.01 – 30 | log |
| `conn_prob` | chance that one neuron connects to another (wiring density) | none | 0.01 – 0.4 | linear |

**Fixed in n02** [CAMPAIGN: n02 handoff; values as in the driver's registry]: membrane capacitance 17.25 pF; leak 1.15 nS; spike-initiation threshold −51 mV with sharpness 2 mV; reset voltage −58.2 mV; adaptation activation −48 mV with slope 5 mV; scale of the neuron-to-neuron offset in resting drive 4 pA (each neuron gets a fixed offset between −2 and +2 pA); receptor sensitivities (half-activation) 8.6 mM for AMPA and 3.0 mM for NMDA. All astrocyte parameters, and the three synapse parameters that only act through astrocytes, are present in the files at their default values but have no effect, because no astrocyte is simulated.

n01 used the same model and the same list of free parameters, with narrower ranges for six of them (`Sigma` 3–15, `tauA` 10–2000, `U_0_sr` 0.1–1, `Omega_d` 0.1–4.5, `g_nmda` 0.01–10, `delta_gA` 0.005–10) [CAMPAIGN: n02 handoff]. n01 also had a defect: the per-simulation random seed did not reach the program, fixed in n02 [CAMPAIGN: n02 handoff].

## 4. From a simulation to "a recording"

- **What the simulation itself saves:** the time of every spike of every neuron, for **180 s** of simulated time, computed in steps of 0.05 ms [CODE: launcher `SIMTIME`, driver]. This is the ground truth; a real experiment never has it.
- **Virtual electrodes** are added afterwards by a separate program [CODE: MEA code]. With its default settings it places **9 electrodes in a 3 × 3 grid at the centre of the square**, 60 µm apart, each a 25 µm square (Figure 1). Every spike of every neuron adds a small standard spike shape to each electrode, larger the closer the neuron is; recording noise is added; the signal is sampled about 10,110 times per second.
- **How a spike is detected on an electrode:** the trace is filtered (300–3000 Hz); the program measures the noise level of that electrode and marks a spike each time the trace dips below −5 times that level, ignoring anything within 2 ms of the previous mark [CODE: `mea_detection.py`]. Electrodes therefore see only part of what the neurons do: in the two seconds of Figure 2, the 159 neurons fired 246 spikes and the nine electrodes marked 115 events [RUN].
- **What is discarded at the start:** the simulation discards nothing; it saves from time 0 [CODE: driver]. The network needs a moment to settle (in the demonstration run the first 0.1 s held 65 spikes against 4–27 in every later 0.1 s [RUN]); one of the project's checking tools ignores the first 2 s for that reason [CODE: `hpc/range_check/range_analysis.py`]. Whether the analysis that will be shown on the slides discards a start-up period, and how long: **NOT VERIFIED**.
- **NOT VERIFIED:** that the virtual-electrode step has been run on all simulations of n01 and n02, and that it used the default settings above. The settings are the program's defaults; I did not see the command or the output files for these two campaigns.

## 5. Size of the two campaigns

| Campaign | Simulations | Networks (wirings) | Source |
|---|---|---|---|
| n01 | 476,005 | 5,962 complete + 22 partial | [CAMPAIGN] index built on the cluster on 2026-11-20 (inspection report); 475,439 of them belong to complete networks |
| n02 | 306,530 | 6,392 | [CAMPAIGN] files counted on the cluster on 2026-12-14, just before the campaign was stopped (n02 handoff, section 5) |

The n02 figure was taken while the last jobs were still being stopped; the **final n02 count is NOT VERIFIED**. Both campaigns were stopped before their planned size. Each network in n02 carries up to 48 simulations, each with its own parameter values [CAMPAIGN: n02 handoff].

## 6. Figures

All three are made by `designer_figures.py`; the simulated data behind Figures 1 and 2 is made by `sim_and_mea_demo.py`, which runs the campaign's own programs once. They show **one demonstration run made for this note, not a simulation taken from the campaigns**: 12 s, all model parameters at the code's default values, `conn_prob` 0.03 (inside the campaign range).

- `fig1_network_schematic.png`: the 350 µm square, the 159 neurons, the nine virtual electrodes, and the outgoing connections of three neurons.
- `fig2_raster_and_electrodes.png`: two seconds of activity, every neuron on top (one dot per spike), the nine electrode traces below with detected spikes marked. This run is quiet and irregular (about 1 spike per neuron per second [RUN]). Simulations in the campaigns range from silent to very active (in n01: 1.3 % silent, 52.1 % active, 46.4 % highly active, 0.3 % saturated [CAMPAIGN: inspection report of 2026-11-20]), so this picture is an example, not a typical case.
- `fig3_neuron_step_response.png`: one isolated model neuron given a constant push for one second; it fires 8 times, the gaps between spikes growing from 35 ms to 157 ms as adaptation builds up [RUN]. The campaigns never apply such a push; it only illustrates adaptation.

## 7. What the model leaves out (so the slides do not overclaim)

Compared with a real culture on a multi-electrode array, this model has **no inhibitory neurons**, **no astrocytes** in these campaigns (the code can simulate them; here they are off), and **no growth or development**: the wiring is drawn once and never changes, and connections do not depend on distance, whereas real neurons connect mostly to neighbours. Neurons are **points without shape** (no dendrites or axons) and are all of one type; the spike itself has no shape in the simulation. The synapses change strength only over fractions of a second to seconds (short-term); a learning rule that changes connections lastingly, and a travel time for signals between neurons, appear in the code's parameter lists, but whether either is active in these runs is NOT VERIFIED. The culture is a 350 µm patch of 159 cells, far smaller than a real well. The electrode signals are not computed from the physics of the tissue: they are assembled from the spike times using standard spike shapes, a distance rule and added noise, on 9 electrodes. A fair one-line description is: *a small, purely excitatory, randomly wired network of simplified neurons, driven by noise, observed through nine simulated electrodes.*
