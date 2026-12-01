"""Writes the render scenarios of the Network diagnostics layout: sc_<layer>.json (every layer at the three sizes, the three
examples, the pages of the rail, a panel's "i" and options, Compute, Expand). Usage: python3 make_scenarios.py [frame]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag/Diagnostics.dc.html'


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def scenario(layer):
    first = {'guided': 'coverage', 'standard': 'sbc', 'expert': 'local', 'author': 'replicate'}[layer]
    steps = [S('rest', wait='idle'),
             S('settings', click='tour:settings-open', check={'exists': ['tour:settings-menu']}),
             {'name': 'settings-close', 'key': 'Escape', 'check': {'absent': ['tour:settings-menu']}},
             S('overconfident', click='tour:ex-overconfident'),
             S('biased', click='tour:ex-biased'),
             {'name': 'calibrated', 'click': 'tour:ex-calibrated'},
             S('info', click='tour:info-' + first, check={'exists': ['tour:popover-info']}),
             {'name': 'info-close', 'key': 'Escape', 'check': {'absent': ['tour:popover-info']}},
             S('more', click='tour:more-' + first, check={'exists': ['tour:popover']}),
             {'name': 'more-close', 'key': 'Escape'},
             S('model', click='tour:rail-model', check={'exists': ['tour:page-model']}),
             S('arrange', click='tour:rail-arrange', check={'exists': ['tour:page-arrange']}),
             S('settings-page', click='tour:rail-settings', check={'exists': ['tour:page-settings']}),
             S('tutorials', click='tour:tutorials', check={'exists': ['tour:tour-list']}),
             {'name': 'close-page', 'click': 'tour:sheet-close', 'check': {'absent': ['tour:sheet']}},
             {'name': 'compute', 'click': 'tour:compute'},
             S('computed', wait=1600),
             S('expand', click='tour:expand-' + first),
             {'name': 'back', 'click': 'tour:expand-' + first},
             S('collapsed', click='tour:rmenu-collapse'),
             {'name': 'reopen', 'click': 'tour:rmenu-expand'},
             S('scrolled', eval="document.querySelector('[data-tour=scroll]').scrollTop = 100000", wait=300)]
    return {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': layer}, 'steps': steps}


def walk():
    steps = [{'name': 'list', 'click': 'tour:tutorials'}, S('start', click='text:Reading the checks')]
    for i in range(3):
        steps.append({'name': 'next%d' % i, 'click': 'text:Next'})
    steps += [S('info-step'), {'name': 'do', 'click': 'text:Do it for me'}, S('done'), {'name': 'end', 'click': 'text:End'},
              {'name': 'list2', 'click': 'tour:tutorials'}, {'name': 'start2', 'click': 'text:Seeing a failure'}, {'name': 'do2', 'click': 'text:Do it for me'}, S('failure')]
    return {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': 'guided'}, 'steps': steps}


with open(HERE + 'sc_walk.json', 'w') as fh:
    json.dump(walk(), fh, indent=1)
    fh.write('\n')
for L in ('guided', 'standard', 'expert', 'author'):
    with open(HERE + 'sc_%s.json' % L, 'w') as fh:
        json.dump(scenario(L), fh, indent=1)
        fh.write('\n')
print('written', HERE + 'sc_<layer>.json')
