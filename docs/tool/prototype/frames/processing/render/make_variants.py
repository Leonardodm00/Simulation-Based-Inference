"""TRIAL (SPEC 106.3): the scenario of the three versions of the Settings view, sc_variants.json. The same steps for the three:
  python3 make_variants.py; node render.js <this folder>/sc_variants.json --frame <variants>/SettingsPath.dc.html --out <out>"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
I = 'window.__dc.inst'


def S(name, **k):
    return dict({'name': name, 'screenshot': True, 'audit': True, 'wait': 700}, **k)


def ev(js):
    return "(function(){var c=%s;%s;return 1})()" % (I, js)


FREEZE = ev("c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('pre');setTimeout(function(){var r=c._running();r.steps.slice(0,2).forEach(function(id){c._compute(id,'local',c._runSubj)});c.setState({running:Object.assign({},r,{i:2,frac:0.6})})},60)")
THAW = ev("c._hostExtra=null;c._resLatest=c._ranLatest=null;c.setState({running:null,results:{},ranWith:{}})")
ESC = {'key': 'Escape', 'wait': 300}
steps = [S('nothing-run'), S('changed', eval=ev("c._setParam('detect_threshold',7);c.kitSetPhase('settings',{param:'detect_threshold'})")),
         S('info', click='tour:i-par-detect_threshold'), ESC, S('info-step', click='tour:i-step-det'), ESC, S('changed-list', click='tour:set-changed'), ESC,
         S('many', eval=ev("c.kitSetPhase('settings',{param:'n_subsets'})")), {'eval': ev("c._tSet({open:{}})")},
         {'eval': ev("c._setParam('detect_threshold',5);c._setParam('n_subsets',16)")}, S('refused', eval=ev("c._tGo('run:pre')")), S('problems', click='tour:badge-pre'), ESC, {'eval': ev("c._setParam('n_subsets',9)")},
         S('ready', wait=500), S('steps', click='tour:steps-pre'), ESC, {'click': 'tour:route-hpc-pre', 'wait': 300}, S('cluster', wait=300), S('job', click='tour:write-pre'), ESC, {'click': 'tour:route-local-pre', 'wait': 300},
         S('running', eval=FREEZE, wait=900), {'eval': THAW, 'wait': 400}, {'eval': ev("c._runStage('pre')"), 'wait': 6000, 'waitMax': 60000}, S('computed'),
         S('analysis', eval=ev("c._tGo('bursts')")), S('analysis-ready', eval=ev("c._tGo('run:an')")),
         {'eval': ev("c._runStage('an')"), 'wait': 6000, 'waitMax': 60000}, S('all-computed'), S('stale', eval=ev("c._setParam('mfr_threshold_hz',0.5);c._tGo('win')"))]
json.dump({'frame': '/home/claude/work/b106/variants/SettingsPath.dc.html', 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': steps}, open(HERE + 'sc_variants.json', 'w'), indent=1)
print('written', HERE + 'sc_variants.json')
