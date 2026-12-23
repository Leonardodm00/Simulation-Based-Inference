"""Writes the render scenarios of the Network diagnostics layout on the kit: sc_<layer>.json (every layer at the three
sizes: rest, running, ran, each popover kind, the rail's pages, the Run panel on both routes, the settings menu, a
splitter dragged, the examples, the embedding in 1D / 2D / 3D, an expanded panel) sc_tarp.json (TARP's
reading, the steps a held-out set can never serve) and sc_walk.json (the presets at 1440 x 900). Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_<layer>.json --out <out>/<layer>"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag/Diagnostics.dc.html'
I = 'window.__dc.inst'
STEPS = ['coverage', 'sbc', 'tarp', 'recovery', 'contraction', 'local', 'logprob', 'spectrum', 'embedding', 'info', 'replicate']
FREEZE = ("(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:%s},function(){c._runGo()});return 1})()"
          % (I, json.dumps(dict((s, True) for s in STEPS))))
THAW = "(function(){var c=%s;c._hostExtra=null;%sc.setState({running:null});return 1})()" % (I, ''.join("c._compute('%s','local');" % s for s in STEPS))


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


ESC = {'key': 'Escape'}
FIRST = {'guided': 'coverage', 'standard': 'sbcgrid', 'expert': 'recovery', 'author': 'spectrum'}
for L in ('guided', 'standard', 'expert', 'author'):
    p = FIRST[L]
    steps = [S('rest')]
    if L != 'guided':   # the embedding before any run, in 1D, 2D and 3D (the kit's view; no logged copy)
        steps += [S('pre-encoder', eval="%s._applyPreset('encoder')" % I), S('pre-dim1', click='tour:dim-embedding-1'), S('pre-dim3', click='tour:dim-embedding-3'),
                  {'click': 'tour:dim-embedding-2'}, S('pre-params', click='tour:params-embedding'), ESC, {'eval': "%s._applyPreset('overview')" % I}]
    steps += [
             S('ran', click='tour:run-go', waitMax=30000),          # a real run, by click
             S('layouts', click='tour:layouts-open'), ESC,
             {'eval': "%s.setState({ex:'overconfident'})" % I},      # stale, so that a run has something to do
             S('running', eval=FREEZE, wait=600), {'eval': THAW}, {'eval': "%s.setState({ex:'calibrated'})" % I},
             S('ran-again', click='tour:run-go', waitMax=30000),
             S('info', click='tour:info-' + p), ESC,
             S('params', click='tour:params-coverage'), ESC,
             S('status', click='tour:status-coverage'), ESC,
             S('more', click='tour:more-recovery'), ESC,
             S('runpanel-local', click='tour:run-open'), ESC,
             {'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), ESC, {'click': 'tour:route-local'},
             S('config', click='tour:rail-config'), S('arrange', click='tour:rail-arrange'), S('tours', click='tour:rail-tours'), S('model', click='tour:rail-model'), {'click': 'tour:sheet-close'},
             S('settings', click='tour:settings-open'), ESC,
             S('card-heldout', eval="(function(){document.querySelector('[data-tour=card-heldout]').scrollIntoView();return 1})()"),
             S('split-drag', eval="(function(){var c=%s;var s=c._layout().splits.filter(function(q){return q.kind==='root'||q.kind[0]==='g'})[0];c.setState({dragKey:s.kind+':'+s.i});c._moveSplit(s.kind,s.i,-90);return 1})()" % I),
             {'eval': "%s.setState({dragKey:null})" % I},
             S('overconfident', eval="%s.setState({ex:'overconfident'})" % I), S('overconfident-ran', click='tour:run-go', waitMax=30000),
             S('biased', eval="(function(){var c=%s;c.setState({ex:'biased'},function(){c._runGo()});return 1})()" % I, waitMax=30000),
             S('select', eval="%s.kitSelect(['par:2'],'set')" % I),
             S('expanded', click='tour:expand-' + p), {'click': 'tour:expand-' + p}]
    if L != 'guided':
        steps += [S('encoder', eval="%s._applyPreset('encoder')" % I), S('dim1', click='tour:dim-embedding-1'), S('dim3', click='tour:dim-embedding-3'),
                  S('by-param', eval="%s.setState({more:{embedding:{by:'param'}}})" % I), S('param-list', click='tour:tool-embedding-params')]
    if L in ('expert', 'author'):
        steps += [S('networks', eval="%s._applyPreset('networks')" % I), S('info-nosources', click='tour:info-curves'), ESC, S('encoder-all', eval="%s._applyPreset('encoder-all')" % I)]
    if L != 'guided':
        steps += [S('calibration', eval="%s._applyPreset('calibration')" % I), S('accuracy', eval="%s._applyPreset('accuracy')" % I)]
    steps += [{'eval': "%s._applyPreset('overview')" % I}, S('explanations', eval="%s.setState({explain:true})" % I), S('explanations-params', click='tour:params-coverage'), S('explanation-level', click='tour:explain-par-cov_level'), ESC, ESC]
    # the held-out set: none yet, being filled by its action, the other split refused
    steps += [S('no-heldout', eval="(function(){var c=%s;c.kitPatch({results:{_:{heldout:null}}});c.setState({results:{_:{}},ranWith:{_:{}},explain:false,runSel:null});c._resLatest={_:{}};c._ranLatest={_:{}};return 1})()" % I),
              S('no-heldout-panel', click='tour:run-open'), ESC, S('no-heldout-status', click='tour:status-coverage'), ESC,
              S('filling', eval="(function(){%s.kitPatch({running:{step:'heldout',subject:'_',frac:0.4,note:'sampling the model',elapsed:12,cancel:function(){}}});return 1})()" % I, wait=600),
              S('filling-panel', click='tour:run-open'), ESC, {'eval': "%s.kitPatch({running:null})" % I},
              S('filled', click='tour:cardbtn-heldout-load', waitMax=8000), S('refused-split', eval="%s._setParam('split','calibration')" % I), S('refused-split-panel', click='tour:run-open'), ESC]
    json.dump({'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': steps}, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
walk = {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'author'}, 'steps': [
    S('ran', click='tour:run-go', waitMax=30000), S('light', eval="%s.setState({pal:'forest'})" % I),
    {'eval': "%s.setState({pal:'rose'})" % I}, {'click': 'tour:rail-tours'}, S('tour', click='tour:tour-start-failure'), S('tour-do', click='tour:tour-do', waitMax=30000)]}
json.dump(walk, open(HERE + 'sc_walk.json', 'w'), indent=1)
# TARP's reading on the three examples, and the steps that a held-out set can never serve (a small set, one window each)
NEVER = {'replicate': {'name': 'No replicate pairs', 'line': 'one row per simulated network', 'what': 'Replicate consistency compares two simulated recordings of one network; compute the held-out arrays from a bank with two rows per network.'},
         'info': {'name': 'Too few held-out networks', 'line': '8 simulated networks for 23 parameters', 'what': 'The covariance of the parameters cannot be estimated from so few.'}}
tarp = [{'eval': "%s._applyPreset('calibration')" % I}]
for ex in ('calibrated', 'overconfident', 'biased'):
    tarp += [S('tarp-' + ex, eval="(function(){var c=%s;c.setState({ex:'%s'},function(){c._runGo()});return 1})()" % (I, ex), waitMax=30000), S('tarp-info-' + ex, click='tour:info-tarp'), ESC]
tarp += [{'eval': "%s.setState({explain:true})" % I}, S('tarp-params', click='tour:params-tarp'), S('tarp-level', click='tour:explain-par-tarp_level'), ESC, ESC, {'eval': "%s.setState({explain:false})" % I},
         {'eval': "%s._applyPreset('encoder-all')" % I},
         S('never', eval="(function(){var c=%s,H=Object.assign({},c._results().heldout,{pairs:0,refused:%s});c.kitPatch({results:{_:{heldout:H}}});c.setState({results:{_:{heldout:H}},ranWith:{_:{}},runSel:null});c._resLatest={_:{heldout:H}};c._ranLatest={_:{}};return 1})()" % (I, json.dumps(NEVER))),
         S('never-panel', click='tour:run-open'), ESC, S('never-status', click='tour:status-info'), ESC, S('never-ran', click='tour:run-go', waitMax=30000)]
json.dump({'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': 'author'}, 'steps': tarp}, open(HERE + 'sc_tarp.json', 'w'), indent=1)
# the flag colour against the ensemble, the networks and the classes on the four palettes (kit 1e751ee re-picked the roles)
pal = []
for P in ('forest', 'teal', 'rose', 'olive'):
    pal += [{'eval': "%s.setState({pal:'%s'})" % (I, P)},
            S(P + '-overconfident', eval="(function(){var c=%s;c.setState({ex:'overconfident'},function(){c._runGo()});return 1})()" % I, waitMax=30000),
            S(P + '-biased', eval="(function(){var c=%s;c.setState({ex:'biased'},function(){c._runGo()});return 1})()" % I, waitMax=30000),
            S(P + '-biased-networks', eval="%s._applyPreset('networks')" % I),
            S(P + '-biased-encoder', eval="(function(){var c=%s;c._applyPreset('encoder-all');c.kitSelect(['par:2'],'set');c.setState({more:{embedding:{by:'class'}}});return 1})()" % I),
            {'eval': "%s._applyPreset('overview')" % I}, S(P + '-focus-list', click='tour:tool-recovery-params'), ESC]
json.dump({'frame': FRAME, 'sizes': ['1440x900', '1280x800'], 'props': {'layer': 'author'}, 'steps': pal}, open(HERE + 'sc_palettes.json', 'w'), indent=1)
print('written', HERE)
