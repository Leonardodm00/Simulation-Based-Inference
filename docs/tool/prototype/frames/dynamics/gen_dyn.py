"""Generates Dynamics.dc.html: the Neuronal dynamics layout (contract V13) on the kit (frames/shared/kit).
Usage: node dyn_dump.js; python3 dyn_data.py; python3 gen_dyn.py [out_dir]   (default /home/claude/work/frames_d232/dyn)

page_data() puts dyn_data.json in the form the layout reads (the head of dyn_layout.js): what the application's adapter
gives too, `rec`, and apart from it `planted`, what only the frame has: each electrode's own bursts, from which its
first step makes the recording's (in the application the engine reads them from Processing), and the seed."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.join(os.path.dirname(HERE.rstrip('/')), 'shared', 'kit'))
import kit_build  # noqa: E402


def recording(d):
    """One recording of dyn_data.json as kit.data.rec[<name>]: lists by position become objects by electrode."""
    by = lambda values: dict(zip(d['ids'], values))
    return {'name': d['recording'], 'T': d['T'], 'ids': d['ids'], 'place': by(d['coords']), 'rows': d['patch'], 'cols': d['patch'],
            'pitch_um': d['pitch_um'], 'active': {e: True for e, a in zip(d['ids'], d['active']) if a}, 'mfr': by(d['mfr']),
            'mfr_threshold_hz': d['mfr_threshold_hz'], 'mfr_max_hz': None, 'excluded': 0, 'trains': by(d['trains']), 'activity': d['act'], 'activity_dt': d['act_dt'],
            'windows': d['windows'], 'W': d['W'], 'w_size_s': d['w_size_s'], 'subregions': [{'members': s['members']} for s in d['subregions']]}


def page_data(data):
    recs = data['recs']
    return {'rec': {k: recording(d) for k, d in recs.items()},
            'planted': {k: {'bursts': dict(zip(d['ids'], d['electrode_bursts'])), 'seed': d['seed']} for k, d in recs.items()},
            'order': data['order'],
            'subject_options': kit_build.subject_options(data['order'])}   # U4: the recordings from the illustrative project, with their batch


if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/dyn'
    data = page_data(json.load(open(os.path.join(OUT, 'data', 'dyn_data.json'))))
    tours = json.load(open(HERE + 'dynamics.tours.json', encoding='utf8'))
    props = {"preset": {"editor": "enum", "options": ["overview", "rates", "playback", "playall", "single"], "default": "overview"},
             "phase": {"editor": "enum", "options": ["auto", "settings", "results"], "default": "auto"}}   # the view it opens in (README (16) of the kit)
    print('written', kit_build.build('Neuronal dynamics', [HERE + 'dyn_layout.js'], data, os.path.join(OUT, 'Dynamics.dc.html'), tours=tours, props=props))
