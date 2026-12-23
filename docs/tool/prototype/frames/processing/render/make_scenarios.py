"""Writes the Processing layout's render scenarios (the kit's form, shared/kit/demo/render/make_scenarios.py):
sc_walk.json (the screens of the report, 1440 x 900) and sc_<layer>.json (every layer at the three sizes: rest, the
spiral while running, ran, each popover kind, the layout's tools and popovers, each rail page, the Run panel on both
routes, the Configuration page, a splitter dragged, the expanded raster with its companions, the other recording).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/proc/Processing.dc.html'
I = 'window.__dc.inst'
ALL = "{filt:true,ref:true,det:true,win:true,rates:true,bursts:true,stats:true,hist:true}"
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:%s},function(){c._runGo()});return 1})()" % (I, ALL)
THAW = "(function(){var c=%s;c._hostExtra=null;c.setState({running:null,runSel:null});return 1})()" % I   # back to rest: the run below is a real click
SEL = "%s.kitSelect(['e148','e149','e150','e196','e197','e198','e244','e245','e246','e292','e293','e294'],'set')" % I


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def esc():
    return {'key': 'Escape'}


common = [
    S('rest'),
    S('running', eval=FREEZE, wait=800), {'eval': THAW, 'wait': 500},
    S('ran', click='tour:run-go', waitMax=120000, wait=6000),
    S('info', click='tour:info-raster'), esc(),
    S('params', click='tour:params-raster'), esc(),
    S('more', click='tour:more-raster'), esc(),
    S('status-trace', click='tour:status-trace'), esc(),
    S('regions', click='tour:tool-probe-regions'), S('regions-hover', eval="%s.kitHover('r3')" % I), {'eval': "%s.kitHover(null)" % I},
    S('region-selected', click='tour:row-regions-r3'), esc(),
    S('picker', click='tour:tool-raster-pick'), S('picker-regions', click='tour:tool-picker-regions'), esc(), esc(),
    S('select', eval=SEL, wait=3000),
    S("playing", eval="%s.setState({play: 14.2})" % I, wait=500),
    S('expanded', click='tour:expand-raster', wait=3000), {'click': 'tour:expand-raster'},
    S('activity', click='tour:preset-activity', wait=1500),
    S('map-more', click='tour:more-map'), esc(),
    S('summaries', click='tour:preset-summaries', wait=1500),
    S('well-params', click='tour:params-well'), esc(),
    S('stats-info', click='tour:info-stats'), esc(),
    'EVERYTHING',
    S('stale', eval="%s._setParam('detect_threshold',7)" % I, wait=800),
    S('problem', eval="(function(){var c=%s;c._setParam('n_subsets',16);c.setState({rp:true});return 1})()" % I), esc(),
    {'eval': "(function(){var c=%s;c._setParam('n_subsets',9);c._setParam('detect_threshold',5);return 1})()" % I},
    S('runpanel-local', click='tour:run-open'), esc(),
    {'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), esc(), {'click': 'tour:route-local'},
    S('config', click='tour:rail-config'), S('arrange', click='tour:rail-arrange'), S('tours', click='tour:rail-tours'),
    S('meta', click='tour:rail-metadata'), S('state', click='tour:rail-state'), {'click': 'tour:sheet-close'},
    S('split-drag', eval="(function(){var c=%s;c.setState({dragKey:'root:0'});c._moveSplit('root',0,-90);return 1})()" % I),
    S('split-after', eval="%s.setState({dragKey:null})" % I),
    S('settings', click='tour:settings-open'), esc(),
    S('layouts', click='tour:layouts-open'), esc(),
    {'eval': "%s.setState({explain: true})" % I}, {'click': 'tour:params-raster'}, S('explanation-open', click='tour:explain-par-detect_threshold'), esc(), esc(), {'eval': "%s.setState({explain: false})" % I},
    {'click': 'tour:preset-overview', 'wait': 1500}, {'eval': "%s.kitHover(null)" % I},
    S('pal-forest', eval="%s.setState({pal:'forest'})" % I, wait=1200), S('pal-teal', eval="%s.setState({pal:'teal'})" % I, wait=1200),
    S('pal-rose', eval="%s.setState({pal:'rose'})" % I, wait=1200), S('pal-olive', eval="%s.setState({pal:'olive'})" % I, wait=1200),
    {'eval': "%s.setState({pal:null})" % I},
    S('trains', set={'target': 'tour:subject-chooser', 'value': 'culture_03'}, wait=1500),
    S('trains-ran', click='tour:run-go', waitMax=60000, wait=3000),
]
EV = [S('probemap', click='tour:preset-probemap', wait=1500), S('checks-status', click='tour:status-checks'), esc()]


def steps(layer):
    out = []
    for q in common:
        if q == 'EVERYTHING':
            out += EV if layer != 'guided' else []
        else:
            out.append(q)
    return out


walk = {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': steps('standard') + [S('light', eval="%s.setState({pal:'forest'})" % I)]}
json.dump(walk, open(HERE + 'sc_walk.json', 'w'), indent=1)
for L in ('guided', 'standard', 'expert', 'author'):
    sc = {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': steps(L)}
    json.dump(sc, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
pal = [S('rest'), S('ran', click='tour:run-go', waitMax=120000, wait=6000),
       {'click': 'tour:preset-overview', 'wait': 1500}, {'eval': "%s.kitHover(null)" % I}]
for P in ('forest', 'teal', 'rose', 'olive'):
    pal.append(S('pal-' + P, eval="%s.setState({pal:'%s'})" % (I, P), wait=1200))
for P in ('forest', 'teal', 'rose', 'olive'):   # the burst bands behind the voltage lines, then behind the raster's ticks
    pal.append(S('bursts-traces-' + P, eval="(function(){var c=%s;c.setState({pal:'%s'});c.kitSetView('raster','view','traces');c.kitSetView('raster','as','lines');return 1})()" % (I, P), wait=1500))
    pal.append(S('bursts-raster-' + P, eval="%s.kitSetView('raster','view','raster')" % I, wait=1500))
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': pal}, open(HERE + 'sc_palettes.json', 'w'), indent=1)   # the colours round: rest, ran, the four palettes
TOURS = json.load(open(os.path.join(HERE, '..', 'processing.tours.json')))['tours']
fz = [S('rest'), S('ran', click='tour:run-go', waitMax=120000, wait=6000)]
for t in TOURS:   # every tour, step by step: the cards beside their targets
    fz += [{'click': 'tour:rail-tours'}, S('tour-%s-1' % t['id'], click='tour:tour-start-' + t['id'], wait=800)]
    for k in range(2, len(t['steps']) + 1):
        fz.append(S('tour-%s-%d' % (t['id'], k), click='tour:tour-next', wait=800))
    fz += [{'click': 'tour:tour-end'}, esc()]
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': fz}, open(HERE + 'sc_freeze.json', 'w'), indent=1)   # wave 0: rest, ran, the tours
# what follows the engine (block 98, commit B): the voltage's last stage with its threshold, Filtering alone run again, the
# interpolated map, the compliance that differs, the dead time refused, the information that names the engine
ONLY = "(function(){var c=%s;c._setParam('raw_bandpass_hz','300-5000');c.setState({runSel:{filt:true,ref:false,det:false,win:false,rates:false,bursts:false,stats:false,hist:false}},function(){c._runGo()});return 1})()" % I
fo = [S('rest'), S('ran', click='tour:run-go', waitMax=120000, wait=6000), S('referenced', eval="%s.kitSetView('raster','stage','referenced')" % I, wait=1500),
      S('threshold-near', eval="%s.kitSetTime(12.01,12.29)" % I, wait=800), {'eval': "%s.kitSetTime(10,20)" % I},
      S('info-raster', click='tour:info-raster'), esc(), S('filtering-alone', eval=ONLY, wait=3000), {'eval': "%s._setParam('raw_bandpass_hz','300-3000')" % I},
      {'eval': "(function(){var c=%s;c.setState({runSel:null},function(){c._runGo()});return 1})()" % I, 'wait': 3000, 'waitMax': 120000}, {'click': 'tour:preset-probemap', 'wait': 1500},
      S('map-interpolated', eval="%s.kitSetView('map','mode','interp')" % I, wait=800), S('map-smoothed', eval="%s.kitSetView('map','smooth',120)" % I, wait=800), S('info-map', click='tour:info-map'), esc(), S('info-checks', click='tour:info-checks'), esc(),
      S('bank-differs', eval="(function(){var c=%s;c._setParam('w_size_s',0.01);c._setParam('window_bins',128);c._setParam('electrodes_per_subset',4);c.setState({rp:true});return 1})()" % I, wait=800), esc(), S('bank-status', click='tour:status-checks'), esc(),
      S('dead-time', eval="(function(){var c=%s;c._setParam('detect_exclude_sweep_ms',0.05);c.setState({rp:true});return 1})()" % I, wait=800)]
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'expert'}, 'steps': fo}, open(HERE + 'sc_follow.json', 'w'), indent=1)
print('written', HERE)
