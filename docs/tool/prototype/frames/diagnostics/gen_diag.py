"""Generates Diagnostics.dc.html, the Network diagnostics layout, on the shared kit (contract V15, GD0-GD11): the layout
object is diag_layout.js; the shell, panels, popovers, run panel, configuration, colours and views are the kit's
(frames/shared/kit/, inlined unchanged by kit_build.py). The data: diag_data.json, written by diag_data.py (seeded,
illustrative). Usage: python3 diag_data.py; python3 gen_diag.py [out_dir]   (default /home/claude/work/frames_d232/diag)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.join(os.path.dirname(HERE.rstrip('/')), 'shared', 'kit'))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag'
data = json.load(open(os.path.join(OUT, 'diag_data.json')))
tours = json.load(open(HERE + 'diagnostics.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["overview", "calibration", "accuracy", "networks", "encoder", "encoder-all"], "default": "overview"},
         "example": {"editor": "enum", "options": ["calibrated", "overconfident", "biased"], "default": "calibrated"},
         "phase": {"editor": "enum", "options": ["auto", "settings", "results"], "default": "auto"}}   # the view it opens in (README (16) of the kit)
print('written', kit_build.build('Network diagnostics', [HERE + 'diag_layout.js'], data, os.path.join(OUT, 'Diagnostics.dc.html'), tours=tours, props=props))
