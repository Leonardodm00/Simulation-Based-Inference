"""Generates Processing.dc.html on the shared kit (contract V12, GD0 to GD11; shared/kit/README.md).
Usage: python3 proc_data.py; python3 gen_proc.py [out_dir]   (default /home/claude/work/frames_d232/proc)
The layout is proc_layout.js (one kitLayout object); before it the earlier frames' computational ports are inlined
unchanged: frames/prep/prep_core.js (the recording's generator, the detection, the partition, the pooled trace) and
proc_core.js (the band-pass, the reference, the noise levels, the statistics, the bursts, the box plots, the
histograms, the map's interpolation). Nothing of the shell is written here."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FR = os.path.dirname(HERE.rstrip('/')) + '/'
sys.path.insert(0, FR + 'shared/kit')
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/proc'
data = json.load(open(os.path.join(OUT, 'data', 'proc_data.json')))
# U4: the recordings' names and batches from the illustrative project (the seeds and lengths of the illustrative
# signal stay the data script's)
data['subjects'] = kit_build.subject_options([r['id'] for r in data['recordings']])
assert [q['id'] for q in data['subjects']] == [r['id'] for r in data['recordings']], data['subjects']
tours = json.load(open(HERE + 'processing.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["overview", "check", "activity", "summaries", "probemap"], "default": "overview"},
         "phase": {"editor": "enum", "options": ["auto", "settings", "results"], "default": "auto"}}   # the view it opens in (README (16) of the kit)
# prep_core.js (frames/prep, read-only here) says in a comment that its text holds no double opening brace, and so
# writes two of them; kit_build refuses any. A copy with that comment's two characters replaced goes to the output's
# data folder and is inlined instead (the code is unchanged; the check compares the two copies' code).
src = open(FR + 'prep/prep_core.js', encoding='utf8').read()
PREP = os.path.join(OUT, 'data', 'prep_core_inlined.js')
open(PREP, 'w', encoding='utf8').write(src.replace('No "{' + '{" and no closing', 'No double opening brace and no closing'))
print('written', kit_build.build('Processing', [PREP, HERE + 'proc_core.js', HERE + 'proc_layout.js'], data,
                                 os.path.join(OUT, 'Processing.dc.html'), tours=tours, props=props))
# TRIAL (SPEC 106.3, D-330): the same layout with three other versions of the Settings view, into <variants_dir> when it is given:
#   python3 gen_proc.py <out_dir> <variants_dir>
if len(sys.argv) > 2:
    p2 = dict(props, phase=dict(props['phase'], default='settings'))
    for v, name in (('path', 'SettingsPath'), ('board', 'SettingsBoard'), ('sheet', 'SettingsSheet')):
        print('written', kit_build.build('Processing, settings: ' + v, [PREP, HERE + 'proc_core.js', HERE + 'proc_layout.js'], data,
                                         os.path.join(sys.argv[2], name + '.dc.html'), tours={'frame': name, 'data': tours['data'], 'tours': []}, props=p2, settings=v))
