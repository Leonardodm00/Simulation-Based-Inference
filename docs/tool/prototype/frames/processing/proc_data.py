"""The Processing layout's data (seeded, illustrative; not in the repository): python3 proc_data.py [out_dir]
writes <out_dir>/proc_data.json (default /home/claude/work/frames_d232/proc/data). What it holds:
  recordings: the two recordings the layout opens (the example switch of the kit): culture_01, raw voltage, 30 s,
    and culture_03, spike trains as given, 24 s -- the folder entries 0 and 2 of prep_core.js folder('illustrative')
    (seed = 20261129 + 1000 k, the lengths of that list); the voltage and the trains themselves are generated in
    the page from these seeds by prep_core.js recording() and proc_core.js voltageSpan() (the same generator the
    earlier frames used, checked there against NumPy / SciPy / SpikeInterface by prep_ref.py and bench_ref.py);
  defaults: the extractor's and SpikeInterface's defaults the parameters start from (sbitool/schema.py
    DETECTION_DEFAULT, Sbi-extractor channel_subset_extraction.py; read in prep_core.js, repeated here for the
    configuration page's file);
  bank: the illustrative simulated bank's sidecar the compliance panel compares with (w_size 0.02 s, W 256,
    T_win 5.12 s, n_e 9: the Sbi-extractor banks' form, labelled illustrative);
  meta: the recordings' metadata as SpikeInterface reports them, read from bench_meta.json (written by
    frames/bench/bench_meta.py; read, not written), in its list form.
ASCII only."""
import json
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/proc/data'
META = os.path.join(os.environ.get('SBITOOL_BENCH', '/home/claude/work/proto/bench'), 'bench_meta.json')
SEED = 20261129
LENGTHS = [30, 36, 24, 42, 30, 27]          # prep_core.js folder('illustrative')


def rec(name, k, kind):
    return {'id': name, 'label': name + (' (voltage)' if kind == 'raw' else ' (spike trains)'), 'kind': kind,
            'T': LENGTHS[k], 'seed': SEED + 1000 * k, 'k': k}


meta = json.load(open(META, encoding='utf8'))
# U4: the recordings are the illustrative project's (kit/illustrative_project.json): in its first batch, the first
# voltage recording and the first spike-train recording (culture_01 and culture_03 of DIV21); their illustrative
# signals use prep_core's folder entries 0 and 2 (seeds and lengths below)
PROJ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared', 'kit', 'illustrative_project.json'), encoding='utf8'))
B0 = PROJ['batches'][0]['recordings']
VOLT = [r['id'] for r in B0 if r['kind'] == 'voltage'][0]
TRAINS = [r['id'] for r in B0 if r['kind'] == 'spike trains'][0]
data = {
    'recordings': [rec(VOLT, 0, 'raw'), rec(TRAINS, 2, 'trains')],
    'fs': 10110.09, 'grid_width': 48, 'index_base': 0, 'pitch_um': 60.0,
    'bank': {'label': 'bank_01 (illustrative)', 'path': '/data/simulations/bank_01/',
             'sidecar': {'w_size': 0.02, 'T_win': 5.12, 'W': 256, 'latent_spec': {'n_e': 9}}},
    'meta': {},
}
for r in data['recordings']:
    m = meta['recs'][r['id']]
    blocks = m['raw'] if r['kind'] == 'raw' else {'recording': m['trains']}
    out = []
    for name, items in blocks.items():
        if not isinstance(items, list):
            continue
        out.append({'head': True, 'k': name})
        for q in items[:40]:
            out.append({'k': q['key'].replace('(segment_index=0)', '()'), 'v': q['value']})
    data['meta'][r['id']] = out
os.makedirs(OUT, exist_ok=True)
txt = json.dumps(data, ensure_ascii=True, separators=(',', ':'))
open(os.path.join(OUT, 'proc_data.json'), 'w').write(txt)
print('written', os.path.join(OUT, 'proc_data.json'), len(txt), 'bytes')
