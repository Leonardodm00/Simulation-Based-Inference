"""Writes the Neuronal dynamics frame's render scenarios: sc_<layer>.json (every layer at the three sizes, both views:
Settings with nothing run, each step open, a stage while it runs and after it, a refusal, the job; Results with nothing
computed, on each stage's preset, with electrodes left out, the popovers, the rail's pages, the other recording),
sc_light.json (the same in Standard on a light palette), sc_walk.json (the layout's own pictures, 1440 x 900: the three
dimensions, the playback at several times, a selected burst, the rate, a refused PCA, the four palettes) and
sc_tours.json (every tour, step by step).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/dyn/Dynamics.dc.html'
I = 'window.__dc.inst'
SIZES = ['1440x900', '1280x800', '1100x760']
# a stage frozen while it runs (the clock's timer does nothing): the picture of a run that is under way
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('%%s');setTimeout(function(){c.setState({running:Object.assign({},c._running(),{frac:0.6})});},60);return 1})()" % I
THAW = {'eval': "(function(){var c=%s;c._hostExtra=null;c.setState({running:null});return 1})()" % I, 'wait': 300}
SOME = "%s.kitSelect(['e104','e151','e152','e198','e199','e200'],'set')" % I


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def do(js, **k):
    return dict({'eval': js.replace('$c', I)}, **k)


def view(phase, more=''):
    return do("$c.kitSetPhase('%s',{%s})" % (phase, more), wait=500)


def run(stage):
    return {'click': 'tour:run-' + stage, 'waitMax': 60000, 'wait': 4500}


def esc():
    return {'key': 'Escape'}


RUNALL = do("(function(){var c=$c;c._runGo();return 1})()", waitMax=60000, wait=6000)

both = [
    # Settings: nothing run, each step open, a popover, a refusal, the job
    S('set-rest'), S('set-open-rates', click='tour:row-rates', wait=500), S('set-info-par', click='tour:i-par-electrodes', wait=300), esc(),
    S('set-info-stage', click='tour:i-stage-rates', wait=300), esc(), S('set-info-step', click='tour:i-step-pca', wait=300), esc(),
    S('set-open-pca', click='tour:row-pca', wait=500),
    S('set-refused', eval="%s._setParam('span_start',29.5)" % I, wait=400), S('set-problems', click='tour:badge-rates', wait=300), esc(),
    do("(function(){var c=$c;c._setParam('span_start',0);c._bdSet({open:{},pop:null});return 1})()", wait=300),
    {'click': 'tour:route-hpc', 'wait': 200}, S('set-job', click='tour:write-rates', wait=400), esc(), {'click': 'tour:route-local', 'wait': 200},
    # Results with nothing computed
    dict(view('results', "preset:'overview'"), **S('res-empty')), S('res-empty-rates', click='tour:preset-rates', wait=600), view('settings'),
    # the rates: running, computed, looked at, electrodes left out
    S('set-running', eval=FREEZE % 'rates', wait=600), THAW,
    dict(run('rates'), **S('set-rates-ran')), S('res-rates', click='tour:open-results-rates', wait=1500),
    S('res-rates-info', click='tour:info-activity', wait=300), esc(), S('res-rates-more', click='tour:more-activity', wait=300), esc(),
    S('res-rates-picker', click='tour:tool-activity-pick', wait=500), S('res-rates-picked', eval=SOME, wait=500), esc(),
    S('res-left-out', click='tour:tool-activity-leave-out', wait=600), S('res-left-out-list', click='tour:bar-info', wait=300), esc(),
    S('res-left-out-values', click='tour:params-activity', wait=300), esc(),
    S('set-left-out', click='tour:bar-change', wait=500), S('set-left-out-open', eval="%s.kitSetPhase('settings',{param:'electrodes'})" % I, wait=600),
    dict(run('rates'), **S('set-rates-again')),
    do("(function(){var c=$c;c._setParam('electrodes',[]);c.kitSelect([],'set');c._bdSet({open:{},pop:null});return 1})()", wait=300), run('rates'),
    # the trajectories
    S('set-pca-running', eval=FREEZE % 'pca', wait=600), THAW,
    dict(run('pca'), **S('set-pca-ran')), S('res-pca', click='tour:open-results-pca', wait=1500),
    S('res-info', click='tour:info-path', wait=300), esc(), S('res-values', click='tour:params-path', wait=300), esc(), S('res-status', click='tour:status-path', wait=300), esc(),
    S('res-more', click='tour:more-loadings', wait=300), esc(), S('res-loadings-tools', click='tour:expand-loadings', wait=800), {'click': 'tour:expand-loadings', 'wait': 500},
    S('res-playback', click='tour:preset-playback', wait=1200), S('res-play-t14', eval="%s.setState({play:14.3})" % I, wait=400), {'click': 'tour:preset-overview', 'wait': 800},
    S('res-stale', eval="%s._setParam('smooth_s',0.2)" % I, wait=500), dict(view('settings'), **S('set-stale')), do("$c._setParam('smooth_s',0.1)"), view('results'),
    S('rail-arrange', click='tour:rail-arrange', wait=300), S('rail-config', click='tour:rail-config', wait=300), S('rail-tours', click='tour:rail-tours', wait=300), S('rail-data', click='tour:rail-data', wait=300), {'click': 'tour:sheet-close', 'wait': 300},
    S('menu', click='tour:settings-open', wait=300), esc(),
    S('culture03', set={'target': 'tour:subject-chooser', 'value': 'culture_03'}, wait=1000), dict(view('settings'), **S('culture03-settings')),
]


def write(name, steps, sizes, **props):
    json.dump({'frame': FRAME, 'sizes': sizes, 'props': props, 'steps': steps}, open(HERE + 'sc_%s.json' % name, 'w'), indent=1)


for L in ('guided', 'standard', 'expert', 'author'):
    write(L, both + ([view('results'), S('playall', eval="%s._applyPreset('playall')" % I)] if L != 'guided' else []), SIZES, layer=L)
write('light', [do("$c.setState({pal:'forest'})", wait=300)] + both, SIZES, layer='standard')


def at(t, dims=None):
    return "%s.setState({playing:false,play:%s%s})" % (I, t, ",dims:%s" % json.dumps(dims) if dims else '')


walk = [RUNALL, view('results', "preset:'overview'"), S('overview'), S('path2d', click='tour:dim-path-2'), S('path1d', click='tour:dim-path-1'), {'click': 'tour:dim-path-3'},
    S('rotated', eval="%s.setState({cams:{path:{3:{dim:3,ax:[0,1,2],z:1.15,px:0,py:0,yaw:1.9,pitch:0.25}}}})" % I),
    S('select-burst', eval="%s.kitSelect(['b3','w3'],'set')" % I), do("$c.kitSelect([],'set')"),
    S('decay-all', eval="%s.setState({more:{decay:{kmax:1000},loadings:{comp:2}}})" % I), do("$c.setState({more:{}})"),
    S('expanded', click='tour:expand-path'), {'click': 'tour:expand-path'},
    S('picker-loadings', click='tour:tool-loadings-pick', wait=400), S('picker-regions', click='tour:tool-picker-regions', wait=300), esc(), esc(),
    do("$c._applyPreset('playback')"), S('play-t4.2', eval=at(4.2)), S('play-t16.9', eval=at(16.9)),
    S('play-window', eval="(function(){var c=%s;c.kitSetTime(10,17.5,'move');c.setState({play:14.3,more:{play:{tail:5}}});return 1})()" % I),
    S('play-trail', eval="%s.setState({more:{play:{tail:2,reveal:'trail'}},play:14.25,scrubbed:true})" % I),
    S('play-2d', eval=at(14.3, {'play': 2})), S('play-1d', eval=at(14.3, {'play': 1})), do(at(10.0, {'play': 3})),
    S('rate', eval="%s.setState({more:{activity:{show:'rate'}}})" % I), S('motion-off', eval="%s.setState({motion:false,playing:false})" % I), do("$c.setState({motion:true,more:{}})"),
    S('playall', eval="%s._applyPreset('playall')" % I), S('single', eval="%s._applyPreset('single')" % I)]
for pal in ('olive', 'teal', 'rose', 'forest'):
    walk += [S('pal-%s-overview' % pal, eval="(function(){var c=%s;c.setState({pal:'%s'});c._applyPreset('overview');return 1})()" % (I, pal), wait=800), S('pal-%s-playback' % pal, eval="%s._applyPreset('playback')" % I, wait=800)]
walk += [do("(function(){var c=$c;c.setState({pal:null});c._setParam('electrodes',[0,104]);c._setParam('n_keep',1);c.kitSetPhase('settings');return 1})()", wait=300),   # a PCA the engine refuses: electrode 0 is silent
    run('rates'), dict(run('pca'), **S('pca-refused-settings')), dict(view('results', "preset:'overview'"), **S('pca-refused')),
    {'name': 'cberr', 'eval': "(function(){return {cbErr:(%s._cbErr||[]).slice(0,5)}})()" % I}]
write('walk', walk, ['1440x900'], layer='standard')

TOURS = json.load(open(os.path.join(HERE, '..', 'dynamics.tours.json')))['tours']
tr = []
for t in TOURS:   # the cards beside their targets; a step that waits for something has its action done
    tr += [do("$c.setState({page:'tours'})", wait=300), S('tour-%s-1' % t['id'], click='tour:tour-start-' + t['id'], wait=900)]
    for k in range(2, len(t['steps']) + 1):
        if t['steps'][k - 2].get('expect'):
            tr.append({'click': 'tour:tour-do', 'wait': 5000, 'waitMax': 60000})
        tr.append(S('tour-%s-%d' % (t['id'], k), click='tour:tour-next', wait=900))
    tr += [{'click': 'tour:tour-end'}, do("$c.setState({route:'local',zoom:null,lp:[]})")]
write('tours', tr, ['1440x900', '1100x760'], layer='guided')
print('written', HERE)
