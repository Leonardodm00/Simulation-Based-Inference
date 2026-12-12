"""Generates Dynamics.dc.html: the Neuronal dynamics layout (contract V13) on the kit (frames/shared/kit).
Usage: node dyn_dump.js; python3 dyn_data.py; python3 gen_dyn.py [out_dir]   (default /home/claude/work/frames_d232/dyn)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.join(os.path.dirname(HERE.rstrip('/')), 'shared', 'kit'))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/dyn'
data = json.load(open(os.path.join(OUT, 'data', 'dyn_data.json')))
data['model'] = kit_build.placeholder_model()
data['subject_options'] = kit_build.subject_options(data['order'])   # U4: the recordings from the illustrative project, with their batch   # the frames' ONE placeholder model (D-241; kit README 2026-12-02 (3))
tours = json.load(open(HERE + 'dynamics.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["overview", "playback", "playall", "single"], "default": "overview"}}
print('written', kit_build.build('Neuronal dynamics', [HERE + 'dyn_layout.js'], data, os.path.join(OUT, 'Dynamics.dc.html'), tours=tours, props=props))
