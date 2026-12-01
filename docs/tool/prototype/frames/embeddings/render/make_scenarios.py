"""Writes the render scenarios of the Embeddings layout (one per layer, the three sizes; and a walk of the examples).
Usage: python3 make_scenarios.py ; then, in /home/claude/work/proto/render:
  flock /tmp/heavy.lock node render.js <this folder>/sc_<layer>.json --out <out>/<layer>"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = '/home/claude/work/frames_d232/emb/Embeddings.dc.html'
SIZES = ['1440x900', '1280x800', '1100x760']


def st(name, **k):
    d = {'name': name}
    d.update(k)
    return d


SA = {'screenshot': True, 'audit': True}
for L in ('guided', 'standard', 'expert', 'author'):
    steps = [st('rest', wait='idle', **SA),
             st('settings', click='tour:settings-open', check={'exists': ['tour:settings-menu']}, **SA),
             st('close', key='Escape', check={'absent': ['tour:settings-menu']}),
             st('info', click='tour:info-map', check={'exists': ['tour:bar-card']}, **SA),
             st('info-close', key='Escape', check={'absent': ['tour:bar-card']}),
             st('more', click='tour:more-map', check={'exists': ['tour:popover']}, **SA),
             st('more-close', key='Escape'),
             st('bulk', click='tour:chip-bulk', **SA),
             st('support', click='tour:chip-support', **SA),
             st('collapsed', click='tour:chip-collapsed', **SA),
             st('well', click='tour:chip-well'),
             st('contrast', click='tour:chip-contrast', **SA),
             st('flag', click='tour:chip-flag', **SA),
             st('page-settings', click='tour:rail-settings', check={'exists': ['tour:page-settings']}, **SA),
             st('page-arrange', click='tour:rail-arrange', check={'exists': ['tour:page-arrange']}, **SA),
             st('page-tours', click='tour:tutorials', check={'exists': ['tour:tour-list']}, **SA),
             st('page-close', click='tour:sheet-close'),
             st('rm-strip', click='tour:rmenu-collapse', check={'exists': ['tour:rmenu-strip']}, **SA),
             st('rm-open', click='tour:rmenu-expand'),
             st('expand', click='tour:expand-map', **SA),
             st('back', click='tour:expand-map')]
    if L != 'guided':
        steps += [st('neighbours', click='tour:preset-neighbours', **SA), st('ov-nbrs', click='tour:ov-nbrs', **SA),
                  st('structure', click='tour:preset-structure', **SA), st('overview', click='tour:preset-overview', **SA),
                  st('expand-path', click='tour:expand-path', **SA), st('back-path', click='tour:expand-path'),
                  st('support2', click='tour:chip-support', **SA), st('expand-test', click='tour:expand-test', **SA), st('back-test', click='tour:expand-test')]
    if L in ('expert', 'author'):
        steps += [st('witness', click='tour:preset-witness', **SA), st('wview-z', click='tour:wview-z', **SA), st('bulk2', click='tour:chip-bulk', **SA),
                  st('more-witness', click='tour:more-witness', check={'exists': ['tour:popover']}, **SA), st('more-witness-close', key='Escape'),
                  st('tsne', click='tour:chip-tsne', **SA), st('tsne-collapsed', click='tour:chip-collapsed', **SA)]
    sc = {'frame': FRAME, 'sizes': SIZES, 'props': {'layer': L}, 'steps': steps}
    json.dump(sc, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
    print('sc_%s.json' % L, len(steps), 'steps')
# the tour walk, at one size: every step of the four tours, "Do it for me" where there is an action
walk = [st('rest', wait='idle')]
T = json.load(open(HERE + '../embeddings.tours.json'))
for t in T['tours']:
    walk.append(st(t['id'] + '-open', click='tour:tutorials'))
    walk.append(st(t['id'] + '-start', click='text:' + t['title'], **SA))
    for i, s in enumerate(t['steps']):
        if s.get('action') and i > 0:   # the first step's action runs when the tour starts
            walk.append(st('%s-%02d-do' % (t['id'], i), click='text:Do it for me'))
        walk.append(st('%s-%02d' % (t['id'], i), click='text:Next' if i < len(t['steps']) - 1 else 'text:Finish', **({'screenshot': True, 'audit': True} if i % 3 == 0 else {})))
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'guided'}, 'steps': walk}, open(HERE + 'sc_tours.json', 'w'), indent=1)
print('sc_tours.json', len(walk), 'steps')
