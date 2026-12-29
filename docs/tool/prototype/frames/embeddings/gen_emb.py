"""Generates Embeddings.dc.html on the kit (contract V15, GD0-GD11): the layout object emb_layout.js, the data written
by emb_data.py (seeded, illustrative), the tours embeddings.tours.json (make_tours.py); everything else is the kit's.
Usage: python3 emb_data.py; python3 make_tours.py; python3 gen_emb.py [out_dir]   (default /home/claude/work/frames_d232/emb)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.join(os.path.dirname(HERE.rstrip('/')), 'shared', 'kit'))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/emb'
data = json.load(open(os.path.join(OUT, 'data', 'emb_data.json')))
tours = json.load(open(HERE + 'embeddings.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["overview", "map-test", "space", "neighbours", "witness"], "default": "overview"},
         "example": {"editor": "enum", "options": ["well", "bulk", "support", "collapsed"], "default": "well"},
         "phase": {"editor": "enum", "options": ["auto", "settings", "results"], "default": "auto"}}   # the view it opens in (README (16) of the kit)
print('written', kit_build.build('Embeddings', [HERE + 'emb_layout.js'], data, os.path.join(OUT, 'Embeddings.dc.html'), tours=tours, props=props))
