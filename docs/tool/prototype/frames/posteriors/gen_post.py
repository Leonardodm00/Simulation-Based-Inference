"""Generates Posteriors.dc.html on the shared kit (contract GD0-GD11, V14; D-240, D-241): the layout is post_layout.js
(content only) with post_core.js (the computations); the shell is the kit's (../shared/kit/kit_build.py).
Usage: flock /tmp/heavy.lock python3 post_data.py; python3 make_tours.py; python3 gen_post.py [out_dir]
(default /home/claude/work/frames_d232/post). The data: <out_dir>/data/post_data.json (post_data.py; illustrative)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.join(os.path.dirname(HERE.rstrip('/')), 'shared', 'kit'))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post'
data = json.load(open(os.path.join(OUT, 'data', 'post_data.json')))
# U4: the recordings from the kit's illustrative project; the frame's data are those of culture_01 (DIV21)
data['subject'] = 'culture_01'
data['subjects'] = kit_build.subject_options(['culture_01', 'culture_02', 'culture_03'])
tours = json.load(open(HERE + 'posteriors.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["verdict", "structure", "conditional", "predictive", "ensemble"], "default": "verdict"},
         "example": {"editor": "enum", "options": ["well", "mis"], "default": "well"}}
print('written', kit_build.build('Posteriors', [HERE + 'post_layout.js', HERE + 'post_core.js'], data, os.path.join(OUT, 'Posteriors.dc.html'), tours=tours, props=props))
