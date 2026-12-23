"""Writes the Embeddings layout's render scenarios (the kit demo's form): sc_walk.json (the screens of the report at
1440 x 900) and sc_<layer>.json (each layer at the three sizes: rest, running, ran, each popover kind, the rail's pages,
the Run panel on both routes, a splitter dragged, the dimensions, the examples).
Usage: python3 make_scenarios.py [frame]; then in the render tool's folder:
flock /tmp/heavy.lock node render.js <this folder>/sc_<name>.json --out <out>/<name>"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/emb/Embeddings.dc.html'
I = 'window.__dc.inst'
STEPS = ['load', 'test', 'witness', 'nullmap', 'nbrs']
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:{%s}},function(){c._runGo()});return 1})()" % (I, ','.join('%s:true' % s for s in STEPS))
THAW = "(function(){var c=%s;c._hostExtra=null;%sc.setState({running:null});return 1})()" % (I, ''.join("c._compute('%s','local');" % s for s in STEPS))


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def layer_steps(L, expert):
    st = [S('rest'), S('rest-1d', click='tour:dim-map-1'), {'click': 'tour:dim-map-2'},
          S('ran', click='tour:run-go', waitMax=20000),
          S('pal-teal', eval="%s.setState({pal:'teal'})" % I), S('pal-rose', eval="%s.setState({pal:'rose'})" % I), S('pal-olive', eval="%s.setState({pal:'olive'})" % I), S('pal-forest', eval="%s.setState({pal:'forest'})" % I),
          S('info', click='tour:info-map'), {'key': 'Escape'},
          S('params', click='tour:params-test'), {'key': 'Escape'},
          S('status', click='tour:status-test'), {'key': 'Escape'},
          S('more', click='tour:more-map'), {'key': 'Escape'},
          S('windows', click='tour:tool-map-near'), {'key': 'Escape'},
          S('map-1d', click='tour:dim-map-1'), S('map-3d', click='tour:dim-map-3'), {'click': 'tour:dim-map-2'},
          S('arrange', click='tour:rail-arrange'), S('config', click='tour:rail-config'), S('tours', click='tour:rail-tours'), {'click': 'tour:sheet-close'},
          S('runpanel', click='tour:run-open'), {'key': 'Escape'},
          {'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), {'key': 'Escape'}, {'click': 'tour:route-local'},
          S('split', eval="(function(){var c=%s;c.setState({dragKey:'root:0'});c._moveSplit('root',0,-90);return 1})()" % I), {'eval': "%s.setState({dragKey:null})" % I},
          S('settings', click='tour:settings-open'), {'key': 'Escape'},
          {'click': 'tour:example-bulk'}, S('bulk', click='tour:run-go', waitMax=30000),
          S('layouts-menu', click='tour:layouts-open'), {'key': 'Escape'},
          S('explain-on', eval="(function(){var c=%s;c.setState({explain:true,rp:true,runSel:{load:true},exOpen:'par:perplexity'});return 1})()" % I), {'key': 'Escape'}, {'eval': "%s.setState({explain:false,exOpen:null})" % I},
          S('tsne', eval="(function(){var c=%s;c.kitSetView('map','space','tsne');c.kitSetView('map','by','flag');return 1})()" % I),
          S('culture02', set={'target': 'tour:subject-chooser', 'value': 'culture_02'}), S('culture02-running', eval=FREEZE, wait=600), {'eval': THAW}, S('culture02-ran', wait='idle'),
          {'set': {'target': 'tour:subject-chooser', 'value': 'culture_01'}},
          S('expanded', click='tour:expand-map'), {'click': 'tour:expand-map'},
          # commit B of block 102: another recording from the list, the path by subregion
          {'eval': "(function(){var c=%s;c.kitSetView('map','space','pca');c.kitSetView('map','by','rec');return 1})()" % I}, {'click': 'tour:more-map'}, S('other-list', click='tour:pick-more-map-other'), {'key': 'Escape'}, {'key': 'Escape'},
          S('other', eval="%s.kitSetView('map','other','culture_02')" % I), S('other-tsne', eval="%s.kitSetView('map','space','tsne')" % I), {'eval': "(function(){var c=%s;c.kitSetView('map','space','pca');c.kitSetView('map','other','');return 1})()" % I},
          S('path-s3', eval="%s.kitSetView('path','sub',2)" % I), S('path-all', eval="%s.kitSetView('path','sub','all')" % I), S('test-info', click='tour:info-test'), {'key': 'Escape'}, {'eval': "(function(){var c=%s;c.kitSetView('path','sub',0);c.kitSetView('map','space','tsne');c.kitSetView('map','by','flag');return 1})()" % I}]
    if L != 'guided':
        st += [S('map-and-test', eval="%s.renderVals().arrPresets.filter(function(p){return p.title==='Map and test'})[0].pick()" % I), S('support', eval="(function(){var c=%s;c.setState({ex:'support'},function(){c._runGo()});return 1})()" % I, wait=12000, waitMax=30000),
               S('select', eval="%s.kitSelect(['w1_21','w1_22','w1_23','w1_24','w1_25','w1_26','w1_27','w1_28'],'set')" % I),
               S('space', eval="%s.renderVals().arrPresets.filter(function(p){return p.title==='The space'})[0].pick()" % I), S('collapsed', eval="(function(){var c=%s;c.setState({ex:'collapsed'},function(){c._runGo()});return 1})()" % I, wait=12000, waitMax=30000),
               S('neighbours', eval="%s.renderVals().arrPresets.filter(function(p){return p.title==='Neighbours'})[0].pick()" % I), S('nbrs-on-map', eval="%s.kitSetView('map','nbrs',true)" % I)]
    if expert:
        st += [S('witness', eval="%s.renderVals().arrPresets.filter(function(p){return p.title==='Witness'})[0].pick()" % I), S('witness-bulk', eval="(function(){var c=%s;c.setState({ex:'bulk'},function(){c._runGo()});return 1})()" % I, wait=12000, waitMax=30000),
               S('witness-contrast', eval="(function(){var c=%s;c.kitSetView('witness','space','contrast');c.kitSetView('nullmap','space','contrast');return 1})()" % I),
               S('witness-1d', click='tour:dim-witness-1'), S('nullmap-1d', click='tour:dim-nullmap-1')]
    return st


for L in ('guided', 'standard', 'expert', 'author'):
    json.dump({'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': layer_steps(L, L in ('expert', 'author'))}, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'expert'}, 'steps': layer_steps('expert', True)}, open(HERE + 'sc_walk.json', 'w'), indent=1)
print('written', HERE)

# the colours round: rest, a real run by click, then the four palettes (Standard, 1440 x 900)
COLOURS = [S('rest'), S('ran', click='tour:run-go', waitMax=20000)] + \
    [S('pal-' + q, eval="%s.setState({pal:'%s'})" % (I, q)) for q in ('forest', 'teal', 'rose', 'olive')]
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': COLOURS}, open(HERE + 'sc_colours.json', 'w'), indent=1)

# wave 0 (the freeze): rest and a real run at Standard, and every tour step measured at 1440 x 900 (the kit's tour_measure.js)
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': [S('rest'), S('ran', click='tour:run-go', waitMax=20000)]},
          open(HERE + 'sc_freeze.json', 'w'), indent=1)
T = json.load(open(os.path.join(HERE, '..', 'embeddings.tours.json')))
MEAS = ("(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');"
        "var se=document.scrollingElement||document.documentElement;function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height];}"
        "return JSON.stringify({target:R(t),ring:R(r),coach:R(c),scrollLeft:se.scrollLeft,step:'%s'})})()")
TS = [{'name': 'rest', 'wait': 'idle'}]
for t in T['tours']:
    for i, st in enumerate(t['steps']):
        TS.append({'name': 'tour-%s-%d' % (t['id'], i), 'eval': "%s.setState({tour:{id:'%s',i:%d}})" % (I, t['id'], i)})
        TS.append({'name': 'measure-%s-%d' % (t['id'], i), 'eval': MEAS % (st['target'], t['id'] + ':' + str(i)), 'screenshot': True})
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': TS}, open(HERE + 'sc_tours.json', 'w'), indent=1)
