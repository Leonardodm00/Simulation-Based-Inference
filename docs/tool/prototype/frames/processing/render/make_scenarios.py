"""Writes the Processing layout's render scenarios (the kit's form, shared/kit/demo/render/make_scenarios.py):
sc_walk.json (the screens of the report, 1440 x 900) and sc_<layer>.json (every layer at the three sizes, in both views:
Settings with nothing run, changed, refused, while a stage runs and after it, the job; Results with nothing computed, on
the preprocessing check, after an exclusion, with everything computed; the popovers, the rail's pages, the other recording).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/proc/Processing.dc.html'
I = 'window.__dc.inst'
ALL = "{filt:true,ref:true,det:true,win:true,rates:true,bursts:true,stats:true,hist:true}"
# a stage frozen while it runs (the clock's timer does nothing), at its step k: the picture of a run that is under way
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('%%s');setTimeout(function(){var r=c._running(),k=%%d;r.steps.slice(0,k).forEach(function(id){c._compute(id,'local',c._runSubj)});c.setState({running:Object.assign({},r,{i:k,frac:0.6})});},60);return 1})()" % I
THAW = "(function(){var c=%s;c._hostExtra=null;c._resLatest=c._ranLatest=null;c.setState({running:null,results:{},ranWith:{}});return 1})()" % I
THAW2 = "(function(){var c=%s;c._hostExtra=null;c.setState({running:null});return 1})()" % I
SEL = "%s.kitSelect(['e148','e149','e150','e196','e197','e198','e244','e245','e246','e292','e293','e294'],'set')" % I
REGION = "(function(){var c=%s,W=c._results().win;c.kitSelect(W.subs[2].members.map(function(e){return 'e'+e}),'set');return 1})()" % I


def view(phase, more=''):
    """The view, as kit.setPhase sets it (a stage or a parameter to scroll to in `more`)."""
    return {'eval': "%s.kitSetPhase('%s',{%s})" % (I, phase, more), 'wait': 500}


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def esc():
    return {'key': 'Escape'}


# Settings: nothing run, a step open, a setting changed, the popovers, a refusal, a stage while it runs, after it; the job; the rail's pages
settings = [
    S('set-rest'), S('set-choice', click='tour:row-filt', wait=500), S('set-open', click='tour:row-det', wait=500), dict(view('settings', "param:'detect_threshold'")), S('set-changed', eval="%s._setParam('detect_threshold',7)" % I, wait=400),
    S('set-info', click='tour:i-par-detect_threshold', wait=300), esc(), S('set-info-step', click='tour:i-step-det', wait=300), esc(), S('set-info-shared', click='tour:row-stats', wait=300), esc(), S('set-info-stage', click='tour:i-stage-pre', wait=300), esc(),
    S('set-changed-list', click='tour:set-changed', wait=300), S('set-reset-done', click='tour:set-reset-all', wait=400),
    dict(view('settings', "param:'n_subsets'")), S('set-many'), S('set-refused', eval="%s._setParam('n_subsets',16)" % I, wait=400), S('set-refused-closed', eval="%s._bdSet({open:{}})" % I, wait=500),
    S('set-problems', click='tour:badge-pre', wait=300), S('set-problem', click='css:[data-tour^="prob-"] .kt-prh', wait=300), esc(), {'eval': "%s._setParam('n_subsets',9)" % I},
    S('set-steps', click='tour:stage-steps-pre', wait=300), esc(), {'click': 'tour:route-hpc', 'wait': 200}, S('set-job', click='tour:write-pre', wait=400), esc(), S('set-job-written', wait=300), {'click': 'tour:route-local', 'wait': 200},
    S('set-running', eval=FREEZE % ('pre', 1), wait=600), S('results-running', eval="%s.kitSetPhase('results',{preset:'check'})" % I, wait=800), dict(view('settings')), {'eval': THAW, 'wait': 300},
    S('set-config', click='tour:rail-config', wait=300), S('set-arrange', click='tour:rail-arrange', wait=300), S('set-tours', click='tour:rail-tours', wait=300), {'click': 'tour:sheet-close', 'wait': 300},
]
# Results with nothing computed: every preset says so
empty = [dict(view('results')), S('res-empty', wait=600), S('res-empty-activity', click='tour:preset-activity', wait=800), S('res-empty-values', click='tour:params-raster', wait=300), esc(),
    S('res-empty-status', click='tour:status-map', wait=300), esc(), dict(view('settings', "stage:'pre'"))]
# the preprocessing, looked at, something left out, run again
pre = [
    S('set-ran', click='tour:run-pre', waitMax=120000, wait=6000), S('check', click='tour:open-results-pre', wait=3000),
    S('check-probe-info', click='tour:info-probe', wait=300), esc(), S('check-values', click='tour:params-probe', wait=300), esc(), S('check-more', click='tour:more-probe', wait=300), esc(),
    S('check-regions', click='tour:tool-trace-regions', wait=300), S('check-region-hover', eval="%s.kitHover('r3')" % I, wait=300), {'eval': "%s.kitHover(null)" % I}, esc(),
    S('check-region', eval=REGION, wait=2500), S('check-picker', click='tour:tool-raster-pick', wait=500), esc(),
    S('check-discarded', click='tour:tool-trace-drop-region', wait=600), S('check-taken-back', click='tour:tool-trace-take-back', wait=500), {'click': 'tour:tool-trace-drop-region', 'wait': 300},
    {'eval': "%s.kitSelect(['e148'],'set')" % I, 'wait': 300}, S('check-excluded', click='tour:tool-probe-exclude', wait=600), S('check-excluded-values', click='tour:params-probe', wait=300), esc(), S('check-excluded-status', click='tour:status-trace', wait=300), esc(),
    S('set-after-exclusion', click='tour:bar-change', wait=500), S('set-excluded-row', eval="%s.kitSetPhase('settings',{param:'dropped_here'})" % I, wait=500),
    S('set-ran-again', click='tour:run-pre', waitMax=120000, wait=3000), S('check-again', click='tour:open-results-pre', wait=2500), S('check-again-regions', click='tour:tool-trace-regions', wait=300), esc(),
    {'eval': "(function(){var c=%s;c._setParam('excluded_here',[]);c._setParam('dropped_here',[]);return 1})()" % I, 'wait': 200}, S('bar-back', click='tour:bar-back', wait=500), {'eval': "(function(){var c=%s;c._setParam('excluded_here',[]);c._setParam('dropped_here',[]);return 1})()" % I, 'wait': 200}, dict(view('settings')), {'click': 'tour:run-pre', 'waitMax': 120000, 'wait': 2500}, {'eval': "%s.kitSelect([],'set')" % I},
]
# the analysis, and everything computed
an = [
    S('set-an-running', eval=FREEZE % ('an', 2), wait=600), {'eval': THAW2, 'wait': 300}, S('set-an-ran', click='tour:run-an', waitMax=120000, wait=5000), S('set-stale', eval="%s._setParam('detect_threshold',6)" % I, wait=500), S('set-stale-open', click='tour:row-det', wait=500), {'eval': "(function(){var c=%s;c._setParam('detect_threshold',5);c._bdSet({open:{}});return 1})()" % I, 'wait': 300}, S('activity', click='tour:open-results-an', wait=2500),
    S('info', click='tour:info-raster'), esc(), S('with-raster', click='tour:params-raster'), esc(), S('more', click='tour:more-raster'), esc(),
    S('select', eval=SEL, wait=2500), S('playing', eval="%s.setState({play: 14.2})" % I, wait=500), S('expanded', click='tour:expand-raster', wait=3000), {'click': 'tour:expand-raster'},
    S('map-more', click='tour:more-map'), esc(), S('summaries', click='tour:preset-summaries', wait=1500), S('well-with', click='tour:params-well'), esc(), S('stats-info', click='tour:info-stats'), esc(),
    'EVERYTHING',
    S('stale', eval="(function(){var c=%s;c._setParam('detect_threshold',7);c._setParam('hist_bins','sqrt');return 1})()" % I, wait=800), {'eval': "(function(){var c=%s;c._setParam('detect_threshold',5);c._setParam('hist_bins','sturges');return 1})()" % I},
    S('config', click='tour:rail-config'), S('arrange', click='tour:rail-arrange'), S('meta', click='tour:rail-metadata'), S('state', click='tour:rail-state'), {'click': 'tour:sheet-close'},
    S('menu-folded', click='tour:rmenu-collapse', wait=600), {'click': 'tour:rmenu-expand', 'wait': 300},
    S('settings-menu', click='tour:settings-open'), esc(), S('layouts', click='tour:layouts-open'), esc(), S('overview', click='tour:preset-overview', wait=1500),
    S('trains', set={'target': 'tour:subject-chooser', 'value': 'culture_03'}, wait=1500), S('trains-settings', eval="%s.kitSetPhase('settings',{stage:'pre'})" % I, wait=400),
    {'click': 'tour:run-pre', 'waitMax': 60000, 'wait': 2500}, S('trains-check', click='tour:open-results-pre', wait=1500),
]
common = settings + empty + pre + an
EV = [S('probemap', click='tour:preset-probemap', wait=1500), S('checks-with', click='tour:params-checks', wait=300), esc(), S('checks-status', click='tour:status-checks'), esc()]
RUNALL = {'eval': "(function(){var c=%s;c.setState({phase:'results'});c._runGo();return 1})()" % I, 'waitMax': 120000, 'wait': 6000}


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
pal = [S('rest'), dict(RUNALL, name='ran', screenshot=True, audit=True),
       {'click': 'tour:preset-overview', 'wait': 1500}, {'eval': "%s.kitHover(null)" % I}]
for P in ('forest', 'teal', 'rose', 'olive'):
    pal.append(S('pal-' + P, eval="%s.setState({pal:'%s'})" % (I, P), wait=1200))
for P in ('forest', 'teal', 'rose', 'olive'):   # the burst bands behind the voltage lines, then behind the raster's ticks
    pal.append(S('bursts-traces-' + P, eval="(function(){var c=%s;c.setState({pal:'%s'});c.kitSetView('raster','view','traces');c.kitSetView('raster','as','lines');return 1})()" % (I, P), wait=1500))
    pal.append(S('bursts-raster-' + P, eval="%s.kitSetView('raster','view','raster')" % I, wait=1500))
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': pal}, open(HERE + 'sc_palettes.json', 'w'), indent=1)   # the colours round: rest, ran, the four palettes
TOURS = json.load(open(os.path.join(HERE, '..', 'processing.tours.json')))['tours']
fz = [S('rest'), dict(RUNALL, name='ran', screenshot=True, audit=True), view('settings')]
for t in TOURS:   # every tour, step by step: the cards beside their targets
    fz += [{'eval': "%s.setState({page:'tours'})" % I, 'wait': 300}, S('tour-%s-1' % t['id'], click='tour:tour-start-' + t['id'], wait=800)]
    for k in range(2, len(t['steps']) + 1):
        if t['steps'][k - 2].get('expect') in ('region', 'dropped'):
            fz.append({'click': 'tour:tour-do', 'wait': 400})
        fz.append(S('tour-%s-%d' % (t['id'], k), click='tour:tour-next', wait=800))
    fz += [{'click': 'tour:tour-end'}, {'eval': "%s.setState({route:'local'})" % I}]
json.dump({'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'guided'}, 'steps': fz}, open(HERE + 'sc_freeze.json', 'w'), indent=1)   # rest, ran, the tours
# what follows the engine (block 98, commit B): the voltage's last stage with its threshold, Filtering alone run again, the
# interpolated map, the compliance that differs, the dead time refused, the information that names the engine
ONLY = "(function(){var c=%s;c._setParam('raw_bandpass_hz','300-5000');c.setState({runSel:{filt:true,ref:false,det:false,win:false,rates:false,bursts:false,stats:false,hist:false}},function(){c._runGo()});return 1})()" % I
fo = [S('rest'), dict(RUNALL, name='ran', screenshot=True, audit=True), S('referenced', eval="%s.kitSetView('raster','stage','referenced')" % I, wait=1500),
      S('threshold-near', eval="%s.kitSetTime(12.01,12.29)" % I, wait=800), {'eval': "%s.kitSetTime(10,20)" % I},
      S('info-raster', click='tour:info-raster'), esc(), S('filtering-alone', eval=ONLY, wait=3000), {'eval': "%s._setParam('raw_bandpass_hz','300-3000')" % I},
      {'eval': "(function(){var c=%s;c.setState({runSel:null},function(){c._runGo()});return 1})()" % I, 'wait': 3000, 'waitMax': 120000}, {'click': 'tour:preset-probemap', 'wait': 1500},
      S('map-interpolated', eval="%s.kitSetView('map','mode','interp')" % I, wait=800), S('map-smoothed', eval="%s.kitSetView('map','smooth',120)" % I, wait=800), S('info-map', click='tour:info-map'), esc(), S('info-checks', click='tour:info-checks'), esc(),
      S('bank-differs', eval="(function(){var c=%s;c._setParam('w_size_s',0.01);c._setParam('window_bins',128);c._setParam('electrodes_per_subset',4);c.kitSetPhase('settings',{stage:'pre'});setTimeout(function(){c._bdPop('probs','pre',{x:0,y:0,mid:true},'badge-pre');c.setState({probOpen:c._problems()[0].id})},200);return 1})()" % I, wait=800), dict(view('results')), S('bank-status', click='tour:status-checks'), esc(),
      S('dead-time', eval="(function(){var c=%s;c._setParam('detect_exclude_sweep_ms',0.05);c.kitSetPhase('settings',{param:'detect_exclude_sweep_ms'});return 1})()" % I, wait=800)]
json.dump({'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'expert'}, 'steps': fo}, open(HERE + 'sc_follow.json', 'w'), indent=1)
print('written', HERE)
