"""Writes the Embeddings layout's render scenarios (the kit's form, shared/kit/demo/render/make_scenarios.py):
sc_walk.json (the screens of the report, 1440 x 900) and sc_<layer>.json (every layer at the three sizes, in both views:
Settings with nothing run, changed, with a problem, while a stage runs and after each stage; Results with nothing computed,
on the space, on the witness and the other presets; the popovers, the rail's pages, the examples, the other recording);
sc_colours.json (the four palettes, both views) and sc_tours.json (every tour, step by step); sc_aside_<palette>.json
(block V4b: a recording with a subregion discarded and one without).
Usage: python3 make_scenarios.py [frame [folder]]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/emb/Embeddings.dc.html'
TO = os.path.join(sys.argv[2], '') if len(sys.argv) > 2 else HERE
I = 'window.__dc.inst'
SIZES = ['1440x900', '1280x800', '1100x760']
# a stage frozen while it runs (the clock's timer does nothing), at its step k: the picture of a run that is under way
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('%%s');setTimeout(function(){var r=c._running(),k=%%d;r.steps.slice(0,k).forEach(function(id){c._compute(id,'local',c._runSubj)});c.setState({running:Object.assign({},r,{i:k,frac:0.6})});},60);return 1})()" % I
THAW = "(function(){var c=%s;c._hostExtra=null;c._resLatest=c._ranLatest=null;c.setState({running:null,results:{},ranWith:{}});return 1})()" % I
THAW2 = "(function(){var c=%s;c._hostExtra=null;c.setState({running:null});return 1})()" % I


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def ev(js, **k):
    return dict({'eval': "(function(){var c=%s;%s;return 1})()" % (I, js)}, **k)


def view(phase, more=''):
    return ev("c.kitSetPhase('%s',{%s})" % (phase, more), wait=500)


def esc():
    return {'key': 'Escape'}


def pop(name, target):
    """A popover opened, looked at, closed."""
    return [S(name, click='tour:' + target, wait=300), esc()]


def run(stage, name=None):
    q = {'click': 'tour:run-' + stage, 'waitMax': 120000, 'wait': 1500}
    return S(name, **q) if name else q


def example(ex):
    """Another example, both stages run again, back in Results."""
    return [ev("c.setState({ex:'%s'})" % ex, wait=300), view('settings'), run('load'), run('cmp'), view('results')]


def steps(layer):
    high = layer in ('expert', 'author')
    st = [S('set-rest'), S('set-open', click='tour:row-load', wait=500), S('set-changed', click='tour:plus-perplexity', wait=400)]
    st += pop('set-info-par', 'i-par-perplexity') + pop('set-info-step', 'i-step-load') + pop('set-info-stage', 'i-stage-load') + pop('set-info-stage-cmp', 'i-stage-cmp')
    st += [S('set-changed-list', click='tour:set-changed', wait=300), S('set-reset', click='tour:set-reset-all', wait=400), S('set-open-test', click='tour:row-test', wait=500),
           S('set-advice', eval="(function(){var c=%s;c._setParam('n_null',100);c._setParam('alpha',0.01);return 1})()" % I, wait=400)] + pop('set-problems', 'badge-cmp')
    st += [ev("c._setParam('n_null',400);c._setParam('alpha',0.05);c._bdSet({open:{}})", wait=300)] + pop('set-steps', 'stage-steps-cmp')
    st += [{'click': 'tour:route-hpc', 'wait': 200}] + pop('set-job', 'write-load') + [{'click': 'tour:route-local', 'wait': 200},
           S('set-running', eval=FREEZE % ('load', 0), wait=600), {'eval': THAW, 'wait': 300},
           S('set-config', click='tour:rail-config', wait=300), S('set-arrange', click='tour:rail-arrange', wait=300), S('set-tours', click='tour:rail-tours', wait=300), {'click': 'tour:sheet-close', 'wait': 300}]
    # Results with nothing computed
    st += [view('results'), S('res-empty'), S('res-empty-space', click='tour:preset-space', wait=600), S('res-empty-witness', click='tour:preset-witness', wait=600), view('settings')]
    # the first stage, looked at
    st += [run('load', 'set-ran-load'), S('space', click='tour:open-results-load', wait=1200)]
    st += pop('space-info-rank', 'info-rank') + pop('space-info-map', 'info-map') + pop('space-status', 'status-map') + pop('space-values', 'params-map') + pop('space-more', 'more-map') + pop('space-windows', 'tool-map-near')
    st += [S('space-2d', click='tour:dim-map-2', wait=400), S('space-1d', click='tour:dim-map-1', wait=400), S('space-expanded', click='tour:expand-map', wait=600), {'click': 'tour:expand-map', 'wait': 400}]
    # the second
    st += [S('set-to-cmp', click='tour:bar-next', wait=500), S('set-running-cmp', eval=FREEZE % ('cmp', 2), wait=900), {'eval': THAW2, 'wait': 300}, run('cmp', 'set-ran-cmp'), S('witness', click='tour:open-results-cmp', wait=1200)]
    st += pop('witness-info', 'info-witness') + pop('witness-status', 'status-witness') + pop('witness-values', 'params-witness') + pop('nullmap-info', 'info-nullmap') + pop('nullmap-status', 'status-nullmap')
    st += [S('witness-1d', click='tour:dim-witness-1', wait=400), S('witness-contrast', eval="(function(){var c=%s;c.setState({dims:{}});c.kitSetView('witness','space','contrast');c.kitSetView('nullmap','space','contrast');return 1})()" % I, wait=600), ev("c.kitSetView('witness','space','pca');c.kitSetView('nullmap','space','pca')")]
    st += [S('overview', click='tour:preset-overview', wait=1000)] + pop('test-info', 'info-test') + pop('test-status', 'status-test') + pop('test-values', 'params-test') + pop('path-more', 'more-path')
    st += [S('path-all', eval="%s.kitSetView('path','sub','all')" % I, wait=500), ev("c.kitSetView('path','sub',0)"), S('select', eval="%s.kitSelect(['w1_3','w1_4','w1_5'],'set')" % I, wait=500), ev("c.kitSelect([],'set')"),
           S('other', eval="%s.kitSetView('map','other','culture_02')" % I, wait=500), S('tsne-flag', eval="(function(){var c=%s;c.kitSetView('map','other','');c.kitSetView('map','space','tsne');c.kitSetView('map','by','flag');return 1})()" % I, wait=600), ev("c.kitSetView('map','space','pca');c.kitSetView('map','by','rec')"),
           S('map-and-test', click='tour:preset-map-test', wait=800)]
    if layer != 'guided':
        st += [S('neighbours', click='tour:preset-neighbours', wait=800), S('neighbours-on-map', eval="%s.kitSetView('map','nbrs',true)" % I, wait=500), ev("c.kitSetView('map','nbrs',false)")] + pop('neighbours-info', 'info-nbrs')
    # a setting changed: the bar, the board
    st += [{'click': 'tour:preset-overview', 'wait': 600}, S('changed', eval="(function(){var c=%s;c._setParam('alpha',0.1);return 1})()" % I, wait=600), S('changed-list', click='tour:bar-info', wait=300), esc(), S('set-out-of-date', click='tour:bar-change', wait=500), ev("c._setParam('alpha',0.05);c._bdSet({open:{}})"),
           S('set-first-out-of-date', eval="(function(){var c=%s;c._setParam('perplexity',20);return 1})()" % I, wait=500), ev("c._setParam('perplexity',30)"), view('results')]
    # the examples
    st += example('bulk') + [S('bulk', wait=600), {'click': 'tour:preset-witness', 'wait': 600}, S('bulk-witness')] + example('support') + [{'click': 'tour:preset-overview', 'wait': 600}, S('support')] + example('collapsed') + [{'click': 'tour:preset-space', 'wait': 600}, S('collapsed')]
    st += [ev("c.setState({ex:'well'})", wait=300), S('culture02', set={'target': 'tour:subject-chooser', 'value': 'culture_02'}, wait=800), S('culture02-settings', eval="%s.kitSetPhase('settings')" % I, wait=500), run('load'), run('cmp', 'culture02-ran'), S('culture02-witness', click='tour:open-results-cmp', wait=800), {'set': {'target': 'tour:subject-chooser', 'value': 'culture_01'}, 'wait': 500}]
    st += [S('config', click='tour:rail-config', wait=300), S('arrange', click='tour:rail-arrange', wait=300), {'click': 'tour:sheet-close', 'wait': 300}] + pop('menu', 'settings-open') + pop('layouts', 'layouts-open')
    return st


def write(name, sizes, props, st):
    json.dump({'frame': FRAME, 'sizes': sizes, 'props': props, 'steps': st}, open(TO + 'sc_%s.json' % name, 'w', newline='\n'), indent=1)


write('walk', SIZES[:1], {'layer': 'standard'}, steps('standard'))
for L in ('guided', 'standard', 'expert', 'author'):
    write(L, SIZES, {'layer': L}, steps(L))
# the colours round: the Board and the Results of both stages in the four palettes (Standard)
PAL = ('forest', 'teal', 'rose', 'olive')


def pals(name):
    return [S(name + '-' + q, eval="%s.setState({pal:'%s'})" % (I, q), wait=600) for q in PAL]


write('colours', SIZES, {'layer': 'standard'}, [S('set-rest')] + pals('set-rest') + [run('load', 'set-ran-load')] + pals('set-ran-load') + [{'click': 'tour:open-results-load', 'wait': 800}] + pals('space')
      + [view('settings'), run('cmp', 'set-ran-cmp')] + pals('set-ran-cmp') + [{'click': 'tour:open-results-cmp', 'wait': 800}] + pals('witness') + [{'click': 'tour:preset-overview', 'wait': 800}] + pals('overview'))
# what Processing has set aside (block V4b): the whole recording, then the one with a discard; Settings, both stages' presets, the path
def aside(tag, rec):
    return [{'set': {'target': 'tour:subject-chooser', 'value': rec}, 'wait': 500}, view('settings'), run('load'), run('cmp'), S(tag + '-settings'), view('results'),
            S(tag + '-space', click='tour:preset-space', wait=1200), S(tag + '-witness', click='tour:preset-witness', wait=1000), {'click': 'tour:preset-overview', 'wait': 800},
            S(tag + '-overview', eval="%s.kitSetView('path','sub','all')" % I, wait=600)]


for q in ('forest', 'olive'):
    write('aside_' + q, ['1440x900', '1100x760'], {'layer': 'standard'}, [ev("c.setState({pal:'%s'})" % q, wait=500)] + aside('whole', 'culture_01') + aside('discard', 'culture_02')
          + [ev("c.kitSetView('path','sub',0)", wait=500)] + pop('discard-more', 'more-path') + pop('discard-info-path', 'info-path') + pop('discard-info-map', 'info-map') + [ev("c.setState({explain:true})", wait=300), S('discard-info-card', click='tour:explain-card-mapview', wait=400)])
# every tour walked from a fresh frame's state, each step measured (the kit's demo/render/tour_measure.js)
T = json.load(open(os.path.join(HERE, '..', 'embeddings.tours.json')))
MEAS = ("(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');"
        "var se=document.scrollingElement||document.documentElement;function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height];}"
        "return JSON.stringify({target:R(t),ring:R(r),coach:R(c),scrollLeft:se.scrollLeft,step:'%s'})})()")
TS = [S('rest')]
for t in T['tours']:
    TS += [ev("c.setState({page:'tours'})", wait=300)]
    for i, q in enumerate(t['steps']):
        TS.append(S('tour-%s-%d' % (t['id'], i + 1), click='tour:tour-start-' + t['id'] if i == 0 else 'tour:tour-next', wait=900))
        TS.append({'name': 'measure-%s-%d' % (t['id'], i + 1), 'eval': MEAS % (q['target'], t['id'] + ':' + str(i + 1))})
        if q.get('action'):
            TS.append({'click': 'tour:tour-do', 'waitMax': 120000, 'wait': 1500})
    TS.append({'click': 'tour:tour-end', 'wait': 300})
write('tours', ['1440x900', '1100x760'], {'layer': 'guided'}, TS)
print('written', TO)
