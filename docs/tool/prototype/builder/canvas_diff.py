"""Compares the drawing's canvas of the published builder with the two looks (D-250 V19; D-234: the drawing must stay the
previous one): the render runs cmp_pub, cmp_own, cmp_kit (and *_loaded) of render_v19.py store each canvas as a PNG data
URL; this decodes them and counts the pixels that differ, per size and state, and compares the drawing's free view.
Usage: python3 canvas_diff.py [<work>]   (exit 1 when any pixel differs). ASCII only."""
import base64
import io
import json
import os
import sys

import numpy as np
from PIL import Image

WORK = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build2')


def runs(name):
    r = json.load(open('%s/shots/%s/report.json' % (WORK, name)))
    out = {}
    for run in r['runs']:
        for s in run['steps']:
            v = s.get('eval', s.get('evalResult'))
            if isinstance(v, str) and v.startswith('data:image/png;base64,'):
                out[(run['size'], s['name'])] = np.asarray(Image.open(io.BytesIO(base64.b64decode(v.split(',', 1)[1]))).convert('RGBA'))
            elif isinstance(v, str) and v.startswith('{') and '"scene"' in v:
                out[(run['size'], s['name'] + ':free')] = v
    return out


bad = 0
for suf in ('', '_loaded', '_prob'):
    P, O, K = runs('cmp_pub' + suf), runs('cmp_own' + suf), runs('cmp_kit' + suf)
    for key in sorted(P):
        for nm, X in (('own', O), ('kit', K)):
            a, b = P[key], X.get(key)
            if isinstance(a, str):
                same = a == b or json.loads(a)['scene'] == 'model'   # the model's framing does not read the free view (D-234)
                print('%-9s %-22s %s free view %s' % (key[0], key[1], nm, 'equal' if same else 'DIFFERS: %s vs %s' % (a, b)))
                bad += 0 if same else 1
                continue
            if b is None or a.shape != b.shape:
                print('%-9s %-22s %s MISSING or other size' % (key[0], key[1], nm)); bad += 1; continue
            d = int(np.any(a != b, axis=2).sum())
            print('%-9s %-22s %s %dx%d px, differing %d' % (key[0], key[1], nm, a.shape[1], a.shape[0], d))
            bad += 1 if d else 0
print('ALL EQUAL' if not bad else 'DIFFERENCES: %d' % bad)
sys.exit(1 if bad else 0)
