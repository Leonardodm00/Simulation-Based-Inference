"""Writes the Network diagnostics layout's render scenarios (the kit's form, shared/kit/demo/render/make_scenarios.py):
sc_<layer>.json (every layer at the three sizes, in both views: Settings with nothing computed, while the held-out set is
filled, when it is filled, with a setting changed and a problem, while a stage runs and after each stage; Results after each
stage and on the other presets; the popovers, the rail's pages, the examples, what a held-out set can never serve);
sc_walk.json (the same at 1440 x 900 in Standard); sc_light.json (both views in the light palettes, and the flag colour
on each) and sc_tours.json (every tour, step by step, each step measured).
Usage: python3 make_scenarios.py [frame [folder]]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <folder>/sc_<name>.json --size 1440x900 --out <out>/<name>"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag/Diagnostics.dc.html'
TO = os.path.join(sys.argv[2], '') if len(sys.argv) > 2 else HERE
I = 'window.__dc.inst'
SIZES = ['1440x900', '1280x800', '1100x760']
# what a small held-out set with one window of each network can never serve, in the engine's words
NEVER = {'replicate': {'name': 'No replicate pairs', 'line': 'one row per simulated network', 'what': 'Replicate consistency compares two simulated recordings of one network; compute the held-out arrays from a bank with two rows per network.'},
         'info': {'name': 'Too few held-out networks', 'line': '8 simulated networks for 23 parameters', 'what': 'The covariance of the parameters cannot be estimated from so few.'}}


def js(code):
    return "(function(){var c=%s;%s;return 1})()" % (I, code)


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def ev(code, **k):
    return dict({'eval': js(code)}, **k)


def view(phase):
    return ev("c.kitSetPhase('%s')" % phase, wait=500)


ESC = {'key': 'Escape'}


def pop(name, target):
    """A popover opened, looked at, closed."""
    return [S(name, click='tour:' + target, wait=300), ESC]


def press(name, target, wait=600):
    return S(name, click='tour:' + target, wait=wait)


def run(stage, name=None):
    q = {'click': 'tour:run-' + stage, 'waitMax': 120000, 'wait': 1200}
    return S(name, **q) if name else q


def fill(name=None):
    """The held-out set by its button: the frame's action takes about two seconds."""
    q = {'click': 'tour:act-data', 'wait': 3200}
    return S(name, **q) if name else q


# a stage frozen while it runs (the clock's timer does nothing), at its step k; then let go
FREEZE = "c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('%s');setTimeout(function(){var r=c._running(),k=%d;r.steps.slice(0,k).forEach(function(id){c._compute(id,'local',c._runSubj)});c.setState({running:Object.assign({},r,{i:k,frac:0.6})});},60)"
THAW = ev("c._hostExtra=null;c.setState({running:null})", wait=300)


def frozen(name, stage, k):
    return [S(name, eval=js(FREEZE % (stage, k)), wait=900), THAW]


def example(ex):
    """Another example, the NPE's checks run again, back in Results on their preset."""
    return [ev("c.setState({ex:'%s'})" % ex, wait=300), view('settings'), run('npe'), press(ex + '-calibration', 'open-results-npe', 1000)]


def steps(layer):
    st = [S('set-rest'), press('set-open-heldout', 'row-heldout')]
    st += pop('set-info-step', 'i-step-heldout') + pop('set-info-stage', 'i-stage-data') + pop('set-info-stage-enc', 'i-stage-enc')
    st += [S('set-filling', eval=js("c.kitPatch({running:{step:'heldout',subject:'_',frac:0.4,note:'sampling the model',elapsed:12,cancel:function(){}}})"), wait=600), ev("c.kitPatch({running:null})", wait=300),
           view('results'), S('res-empty'), view('settings'), press('set-config', 'rail-config', 300), press('set-arrange', 'rail-arrange', 300), press('set-tours', 'rail-tours', 300), {'click': 'tour:sheet-close', 'wait': 300}]
    # the first stage: its button loads the evaluation
    st += [fill('set-filled'), ev("c._bdSet({open:{}})", wait=400), S('set-ran-data'), view('results'), S('data-results'), view('settings')]
    # the NPE's settings
    st += [press('set-open-coverage', 'row-coverage'), press('set-changed', 'minus-draws', 400)] + pop('set-info-par', 'i-par-cov_level')
    st += [S('set-changed-list', click='tour:set-changed', wait=300), press('set-reset', 'set-reset-all', 400), press('set-open-sbc', 'row-sbc')] + [press('set-open-' + q, 'row-' + q) for q in ('tarp', 'contraction', 'local')] + [ev("c.kitSetPhase('settings',{param:'sbc_bins'})", wait=500)]
    st += [S('set-refused', eval=js("c._setParam('split','calibration');c._setParam('sbc_bins',30)"), wait=400)] + pop('set-problems', 'badge-npe') + [ev("c._setParam('split','test');c._setParam('sbc_bins',10);c._bdSet({open:{}})", wait=300)]
    st += pop('set-steps', 'stage-steps-npe') + [{'click': 'tour:route-hpc', 'wait': 200}] + pop('set-job', 'write-npe') + [{'click': 'tour:route-local', 'wait': 200}, ev("c.setState({jobStage:null,simJob:null})")]
    # the encoder alone, then the NPE
    st += [run('enc', 'set-ran-enc-only'), press('encoder', 'open-results-enc', 1000)] + pop('encoder-info', 'info-embedding') + pop('encoder-values', 'params-spectrum') + pop('encoder-more', 'more-embedding')
    st += [press('encoder-1d', 'dim-embedding-1', 400), press('encoder-3d', 'dim-embedding-3', 500), {'click': 'tour:dim-embedding-2', 'wait': 300}, S('encoder-param', eval=js("c.kitSetView('embedding','by','param')"), wait=500)]
    st += pop('encoder-focus', 'tool-embedding-params') + [ev("c.kitSetView('embedding','by','class')"), view('settings')]
    st += frozen('set-running-npe', 'npe', 3) + [run('npe', 'set-ran-npe'), press('calibration', 'open-results-npe', 1000)]
    st += pop('calibration-info', 'info-coverage') + pop('calibration-info-tarp', 'info-tarp') + pop('calibration-status', 'status-coverage') + pop('calibration-values', 'params-sbc')
    st += [press('overview', 'preset-overview', 900), S('select', eval=js("c.kitSelect(['par:2'],'set')"), wait=400), press('expanded', 'expand-sbcgrid', 600), {'click': 'tour:expand-sbcgrid', 'wait': 400}]
    if layer != 'guided':
        st += [press('accuracy', 'preset-accuracy', 800)] + pop('accuracy-info', 'info-contraction')
    if layer in ('expert', 'author'):
        st += [press('networks', 'preset-networks', 800)] + pop('networks-info', 'info-trials') + pop('networks-status', 'status-curves') + [press('encoder-all', 'preset-encoder-all', 900)] + pop('replicate-info', 'info-replicate')
    # a setting changed: the bar, the board
    st += [{'click': 'tour:preset-overview', 'wait': 600}, S('changed', eval=js("c._setParam('cov_level',0.99)"), wait=500), press('changed-list', 'bar-info', 300), ESC, press('set-out-of-date', 'bar-change', 500), ev("c._setParam('cov_level',0.95);c._bdSet({open:{}})", wait=300)]
    st += example('overconfident') + pop('overconfident-tarp', 'info-tarp') + example('biased') + [ev("c.setState({ex:'calibrated'})", wait=300)]
    # computed from simulations: every check is out of date; then a set that can never serve two of the steps
    st += [view('settings'), {'click': 'tour:row-heldout', 'wait': 500}, S('set-from-simulations', click='tour:cardbtn-heldout-compute', wait=3200),
           S('set-never', eval=js("var H=Object.assign({},c._results().heldout,{pairs:0,N:8,refused:%s});c.setState({results:{_:{heldout:H}},ranWith:{_:{heldout:c._ranWith().heldout}},runSel:null,bd:{}});c._resLatest=c._ranLatest=null" % json.dumps(NEVER)), wait=600)]
    st += pop('set-never-step', 'i-step-replicate') + [press('config', 'rail-config', 300), press('model', 'rail-model', 300), {'click': 'tour:sheet-close', 'wait': 300}] + pop('menu', 'settings-open') + pop('layouts', 'layouts-open')
    return st


def write(name, sizes, props, st):
    json.dump({'frame': FRAME, 'sizes': sizes, 'props': props, 'steps': st}, open(TO + 'sc_%s.json' % name, 'w', newline='\n'), indent=1)


write('walk', SIZES[:1], {'layer': 'standard'}, steps('standard'))
for L in ('guided', 'standard', 'expert', 'author'):
    write(L, SIZES, {'layer': L}, steps(L))


# the colours: the Board and the Results in the four palettes (Standard); the flag colour in the overconfident example
def pals(name):
    return [S(name + '-' + q, eval=js("c.setState({pal:'%s'})" % q), wait=600) for q in ('forest', 'teal', 'rose', 'olive')]


write('light', SIZES, {'layer': 'standard'}, pals('set-rest') + [fill()] + pals('set-ran-data') + [ev("c.setState({ex:'overconfident'})", wait=300), run('npe')] + pals('set-ran-npe') + [press('calibration', 'open-results-npe', 1000)] + pals('calibration')
      + [view('settings'), run('enc'), press('encoder', 'open-results-enc', 1000)] + pals('encoder') + [{'click': 'tour:preset-overview', 'wait': 900}] + pals('overview'))
# every tour walked, each step measured (the kit's demo/render/tour_measure.js); the second one from a page with nothing computed
T = json.load(open(os.path.join(HERE, '..', 'diagnostics.tours.json')))
MEAS = ("(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');"
        "var se=document.scrollingElement||document.documentElement;function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height];}"
        "return JSON.stringify({target:R(t),ring:R(r),coach:R(c),scrollLeft:se.scrollLeft,step:'%s'})})()")
TS = [S('rest')]
for t in T['tours']:
    TS += [ev("c.setState({results:{},ranWith:{},page:'tours'});c._resLatest=c._ranLatest=null", wait=400)]
    for i, q in enumerate(t['steps']):
        TS.append(S('tour-%s-%d' % (t['id'], i + 1), click='tour:tour-start-' + t['id'] if i == 0 else 'tour:tour-next', wait=1000))
        TS.append({'name': 'measure-%s-%d' % (t['id'], i + 1), 'eval': MEAS % (q['target'], t['id'] + ':' + str(i + 1))})
        if q.get('action'):
            TS.append({'click': 'tour:tour-do', 'waitMax': 120000, 'wait': 3000})
    TS.append({'click': 'tour:tour-end', 'wait': 300})
write('tours', ['1440x900', '1100x760'], {'layer': 'guided'}, TS)
print('written', TO)
