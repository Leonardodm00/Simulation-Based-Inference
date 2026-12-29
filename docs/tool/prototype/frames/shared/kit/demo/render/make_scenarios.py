"""Writes the demo's render scenarios: sc_walk.json (the screens the kit's report shows, 1440 x 900) and
sc_<layer>.json (every layer at the three sizes: rest, run, each popover kind, each rail page, the Run panel).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/kit/KitDemo.dc.html'
I = 'window.__dc.inst'
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:{summaries:true,embedding:true}},function(){c._runGo()});return 1})()" % I
THAW = "(function(){var c=%s;c._hostExtra=null;c._compute('summaries','local');c._compute('embedding','local');c.setState({running:null});return 1})()" % I


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


walk = {'frame': FRAME, 'sizes': ['1440x900'], 'steps': [
    S('rest'),
    S('ran', click='tour:run-go', waitMax=20000),
    S('info', click='tour:info-hist'), {'key': 'Escape'},
    S('params', click='tour:params-rate'), {'key': 'Escape'},
    S('flag', click='tour:status-corr'), {'key': 'Escape'},
    S('more', click='tour:more-cloud'), {'key': 'Escape'},
    S('running', eval=FREEZE, wait=600), {'eval': THAW},
    S('runpanel-local', click='tour:run-open'), {'key': 'Escape'},
    {'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), {'key': 'Escape'}, {'click': 'tour:route-local'},
    S('problems', eval="(function(){var c=%s;c._setParam('smooth',0.2);c.setState({rp:true,probOpen:'smooth-narrow'});return 1})()" % I), {'key': 'Escape'},
    {'eval': "%s._setParam('smooth',1.0)" % I},
    S('config', click='tour:rail-config'), {'click': 'tour:sheet-close'},
    S('arrange', click='tour:rail-arrange'), {'click': 'tour:sheet-close'},
    S('split-drag', eval="(function(){var c=%s;c.setState({dragKey:'root:0'});c._moveSplit('root',0,-110);return 1})()" % I),
    S('split-after', eval="%s.setState({dragKey:null})" % I),
    S('dim1', click='tour:dim-cloud-1'), S('dim2', click='tour:dim-cloud-2'), S('dim3', click='tour:dim-cloud-3'),
    S('select', eval="%s.kitSelect(['w3','w9','b2'],'set')" % I),
    S('rotated', eval="%s.setState({cams:{cloud:{3:{dim:3,ax:[0,1,2],z:1,px:0,py:0,yaw:1.75,pitch:0.78}}}})" % I),
    S('field', eval="%s.setState({more:{cloud:{field:'diff',sim:false}}})" % I),
    S('space', click='text:The space'),
    S('light', eval="%s.setState({pal:'forest'})" % I),
    S('layouts-menu', click='tour:layouts-open'), {'key': 'Escape'},
    S('explain-on', eval="(function(){var c=%s;c.setState({explain:true,rp:true,runSel:{summaries:true},exOpen:'par:burst_min_spikes',pal:'rose'});return 1})()" % I), {'key': 'Escape'}, {'eval': "%s.setState({explain:false,exOpen:null})" % I},
    S('pal-teal', eval="%s.setState({pal:'teal'})" % I), S('pal-olive', eval="%s.setState({pal:'olive'})" % I),
    # added 2026-12-02 (2)
    {'eval': "%s.setState({pal:'rose',cams:{},more:{},sel:[]})" % I},
    {'click': 'text:Overview'}, S('x-more-disabled', click='tour:more-hist'), {'key': 'Escape'},
    S('x-tools-preset', click='text:Probe and rows'),
    S('x-tool-open', click='tour:tool-rate-pick'),
    S('x-regions', click='tour:tool-picker-regions'),
    S('x-row-hover', eval="(function(){var c=%s;c.kitHover('r2');return 1})()" % I),
    S('x-select-region', click='tour:row-regions-r3'),
    S('x-exclude', click='tour:act-picker-exclude'),
    {'key': 'Escape'}, {'key': 'Escape'},
    S('x-companions', click='tour:expand-rate'),
    {'click': 'tour:expand-rate'},
    S('x-stack-scrolled', eval="(function(){var c=%s;c._scrollBy('stack',260);return 1})()" % I),
    S('x-run-groups', click='tour:run-open'), {'key': 'Escape'},
    S('x-subject-2', set={'target': 'tour:subject-chooser', 'value': 'c2'}),
]}
json.dump(walk, open(HERE + 'sc_walk.json', 'w'), indent=1)
for L in ('guided', 'standard', 'expert', 'author'):
    sc = {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': [
        S('rest'), S('ran', click='tour:run-go', waitMax=20000),
        S('info', click='tour:info-cloud'), {'key': 'Escape'},
        S('params', click='tour:params-hist'), {'key': 'Escape'},
        S('status', click='tour:status-corr'), {'key': 'Escape'},
        S('more', click='tour:more-cloud'), {'key': 'Escape'},
        S('arrange', click='tour:rail-arrange'), S('config', click='tour:rail-config'), S('tours', click='tour:rail-tours'), S('data', click='tour:rail-data'), {'click': 'tour:sheet-close'},
        S('runpanel', click='tour:run-open'), {'key': 'Escape'},
        S('settings', click='tour:settings-open'), {'key': 'Escape'},
        S('expanded', click='tour:expand-cloud'), {'click': 'tour:expand-cloud'},
        S('x-tools', click='text:Probe and rows'), S('x-tool-open', click='tour:tool-rate-pick'), S('x-regions', click='tour:tool-picker-regions'), {'key': 'Escape'}, {'key': 'Escape'},
        S('x-companions', click='tour:expand-rate')]}
    json.dump(sc, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
print('written', HERE)
# U13: every step of every demo tour at three sizes, 1750 x 1245 included: the highlight contains its target (within 4 px), the
# document never scrolls sideways, the coach card does not cover the target. Measured by tour_measure.js from report.json.
T = json.load(open(os.path.join(HERE, '..', 'demo.tours.json')))
MEAS = ("(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');"
        "var se=document.scrollingElement||document.documentElement;function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height];}"
        "return JSON.stringify({target:R(t),ring:R(r),coach:R(c),scrollLeft:se.scrollLeft,step:'%s'})})()")
steps = [{'name': 'rest', 'wait': 'idle'}]
for t in T['tours']:
    for i, st in enumerate(t['steps']):
        steps.append({'name': 'tour-%s-%d' % (t['id'], i), 'eval': "%s.setState({tour:{id:'%s',i:%d}})" % (I, t['id'], i)})
        steps.append({'name': 'measure-%s-%d' % (t['id'], i), 'eval': MEAS % (st['target'], t['id'] + ':' + str(i)), 'screenshot': True})
json.dump({'frame': FRAME, 'sizes': ['1440x900', '1100x760', '1750x1245'], 'steps': steps}, open(HERE + 'sc_tours.json', 'w'), indent=1)
# (2026-12-29, README (18)) the board with one, three and four stages: the same steps for each frame (--frame .../KitDemoStages<n>.dc.html)
INST = 'window.__dc.inst'
DONE = "(function(){var c=%s;c._vw().stages.slice(0,%%s).forEach(function(g){g.steps.forEach(function(s){if(!c._done(s))c._compute(s,'local',c._runSubj)})});c.setState({});return 1})()" % INST
OPEN = "(function(){var c=%s,V=c._vw().stages,g=V[Math.min(1,V.length-1)],s=g.steps.filter(function(x){return c._bdOwn(x).length})[0];c._bdOpen(s,c._bdOwn(s)[0]);return 1})()" % INST
OLD = "(function(){var c=%s,V=c._vw().stages,g=V[Math.min(1,V.length-1)],q=c._par(g.steps.map(function(x){return c._bdOwn(x)[0]}).filter(Boolean)[0]);c._setParam(q.id,q.options.filter(function(o){return !c._eq(o.v,q.default)})[0].v);return 1})()" % INST
def P(name, js=None):
    return dict({'name': name, 'screenshot': True, 'audit': True, 'wait': 700}, **({'eval': js} if js else {}))
st = [P('rest'), P('layouts', "(function(){document.querySelector('[data-tour=layouts-open]').click();return 1})()"), {'key': 'Escape', 'wait': 200}, P('open', OPEN), {'eval': "(function(){%s._bdSet({open:{},par:null});return 1})()" % INST}] + [P('computed-%d' % k, DONE % k) for k in (1, 2, 3, 4)] + [P('out-of-date', OLD), P('results', "(function(){%s.kitSetPhase('results');return 1})()" % INST), P('changed', "(function(){document.querySelector('[data-tour=\"bar-info\"]').click();return 1})()"), P('light', "(function(){var c=%s;c.setState({barPop:null,pal:'teal'});c.kitSetPhase('settings');return 1})()" % INST)]
json.dump({'frame': 'KitDemoStages3', 'sizes': ['1440x900', '1280x800', '1100x760', '900x800'], 'props': {'layer': 'standard'}, 'steps': st}, open(HERE + 'sc_stages.json', 'w'), indent=1)
