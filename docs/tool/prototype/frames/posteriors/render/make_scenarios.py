"""Writes the Posteriors layout's render scenarios (the kit's form, shared/kit/demo/render/make_scenarios.py):
sc_<layer>.json, every layer at the three sizes, both views: the Board with nothing run, a step open, a setting changed, the
popovers, a stage while it runs, the job, after each stage; Results with nothing computed, the regions, a subregion left out,
the presets of the layer with each panel's information, values and options, the misspecified example, the rail's pages;
sc_light.json, the main screens in one light palette; sc_node.json, the node: its card, its levels, its panels for a region, a
window and a batch, the node whose draws do not mix, the conditionals at a chosen draw and at the best candidate, a gate
without a band; sc_tours.json, every tour walked; sc_stages_<layer>.json and sc_stages_light.json, the short round: the Board and the
Results stage by stage.
Usage: python3 ../make_tours.py; python3 make_scenarios.py [frame]; then, in the render tool's folder,
for L in guided standard expert author light node tours; do flock /tmp/heavy.lock node render.js <this folder>/sc_$L.json --out <out>/$L; done"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post/Posteriors.dc.html'
I = 'window.__dc.inst'
SIZES = ['1440x900', '1280x800', '1100x760']
# a stage frozen while it runs (the clock's timer does nothing), at its step k: the picture of a run that is under way
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c._runStage('%%s');setTimeout(function(){var r=c._running(),k=%%d;r.steps.slice(0,k).forEach(function(id){c._compute(id,'local',c._runSubj)});c.setState({running:Object.assign({},r,{i:k,frac:0.6})});},60);return 1})()" % I
THAW = "(function(){var c=%s;c._hostExtra=null;c.setState({running:null});return 1})()" % I
LAYERS = ['guided', 'standard', 'expert', 'author']
PRESETS = [('structure', ['corr', 'pairs', 'sloppy'], 0), ('conditional', ['ccorr', 'cond'], 1), ('predictive', ['ppc', 'windows'], 0), ('ensemble', ['members', 'local'], 2)]
MORE = {'marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy', 'windows', 'window1', 'members'}
PARAMS = {'marginals', 'cond', 'ccorr', 'ppc'}
WAIT = {'win': 3000, 'eval': 9000, 'node': 14000}


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def ev(s, **k):
    return dict({'eval': "(function(){var c=%s;%s;return 1})()" % (I, s), 'wait': 300}, **k)


def E(name, s, **k):
    return S(name, **ev(s, **k))


def esc():
    return {'key': 'Escape'}


def view(phase, more='', **k):
    return ev("c.kitSetPhase('%s',{%s})" % (phase, more), wait=600, **k)


def stage(g):
    return dict(click='tour:run-' + g, waitMax=60000, wait=WAIT[g])


def panel(tag, p):
    out = [S('%s-info-%s' % (tag, p), click='tour:info-' + p), esc()]
    if p in PARAMS:
        out += [S('%s-values-%s' % (tag, p), click='tour:params-' + p), esc()]
    if p in MORE:
        out += [S('%s-more-%s' % (tag, p), click='tour:more-' + p), esc()]
    return out


def scenario(li):
    st = [S('board-rest'), S('board-open-windows', click='tour:row-windows', wait=500), S('board-info-stage', click='tour:i-stage-win'), esc(), S('board-info-left-out', click='tour:i-par-left_out_here'), esc(),
          S('board-info-step', click='tour:i-step-gate'), esc(), S('board-open-draws', click='tour:row-draws', wait=500), S('board-open-sample', click='tour:row-sample', wait=500), S('board-open-cond', click='tour:row-cond', wait=500), S('board-info-draw', click='tour:i-par-cond_draw'), esc(),
          E('board-changed', "c._setParam('n_post',50)"), S('board-changed-list', click='tour:set-changed'), esc(), ev("c._setParam('n_post',100);c._bdSet({open:{}})"),
          S('board-steps-node', click='tour:stage-steps-node'), esc(), S('board-info-ppc', click='tour:i-stage-ppc'), esc(),
          {'click': 'tour:route-hpc', 'wait': 200}, S('board-job', click='tour:write-win', wait=400), esc(), {'click': 'tour:route-local', 'wait': 200},
          dict(view('results')), S('results-empty'), dict(view('settings'))]
    st += [S('board-win', **stage('win')), S('regions', click='tour:open-results-win', wait=2500), S('regions-info-subs', click='tour:info-subs'), esc(), S('regions-info-strip', click='tour:info-strip'), esc(), S('regions-values', click='tour:params-strip'), esc(), S('regions-list', click='tour:tool-subs-regions'), esc(),
           E('regions-selected', "c._P('strip').click('r3',c._kitApi(),{})", wait=700), S('regions-left-out', click='tour:tool-subs-leave-out', wait=700), S('regions-bar', click='tour:bar-info'), esc(), S('board-left-out', click='tour:bar-change', wait=700), S('board-left-out-row', **view('settings', "param:'left_out_here'")),
           S('board-win-again', **stage('win')), S('regions-again', click='tour:open-results-win', wait=2000), E('regions-time', "c.kitSetTime(5.12,20.48)", wait=700), S('regions-span', click='tour:tool-strip-span', wait=700),
           ev("c._setParam('span_a',0);c._setParam('span_b',30);c._setParam('left_out_here',[]);c.kitSetTime(0,30);c.kitSelect([],'set')"), dict(view('settings')), dict(stage('win'))]
    st += [S('board-running', eval=FREEZE % ('eval', 1), wait=700), {'eval': THAW, 'wait': 300}, S('board-eval', **stage('eval')), S('evaluation', click='tour:open-results-eval', wait=2500)]
    for p in ('misspec', 'local', 'windows', 'window1'):
        st += panel('evaluation', p)
    st += [dict(view('settings')), S('board-node', **stage('node')), S('structure', click='tour:open-results-node', wait=2500), S('overview-full', click='tour:preset-verdict', wait=1500)] + panel('overview', 'marginals') + [
           E('window-selected', "c.kitSelect(['w1-7'],'set')"), S('window-detail', click='tour:tool-windows-detail'), esc(), E('marginals-selected', "c.kitSelect(['g_AMPA','tau_m','rate_bg'],'set')"), E('marginals-scrolled', "c._scrollBy('marginals',400);c.setState({})"), ev("c.kitSelect([],'set')")]
    for ps, panels, least in PRESETS:
        if li < least:
            continue
        st.append(S(ps, click='tour:preset-' + ps, wait=1500))
        for p in panels:
            st += [q for q in panel(ps, p) if ps != 'predictive' or p == 'ppc']
        if ps == 'structure':
            st += [S('pairs-chooser', click='tour:tool-pairs-pick'), esc(), E('pairs-all', "c.setState({more:{pairs:{pick:'all'}}})"), S('pairs-expanded', click='tour:expand-pairs', wait=800), {'click': 'tour:expand-pairs', 'wait': 500},
                   E('pairs-enlarged', "var o=c._results().structure.order;c.setState({more:{pairs:{pick:'corr',n:6}},hov:'cell:'+o[3]+','+o[1]})"), ev("c.setState({hov:null})")]
        if ps == 'conditional':
            st += [S('cond-chooser', click='tour:tool-cond-pick'), esc(), E('cond-all', "c.setState({more:{cond:{pick:'all'}}})"),
                   E('cond-enlarged', "var o=c._results().structure.order;c.setState({more:{cond:{pick:'all'}},hov:'cell:'+o[3]+','+o[1]})"), ev("c.setState({hov:null,more:{}})")]
        st += [S(ps + '-expand', click='tour:expand-' + panels[-1], wait=800), {'click': 'tour:expand-' + panels[-1], 'wait': 500}]
    st += [S('regions-full', click='tour:preset-regions', wait=1500), S('regions-expand', click='tour:expand-strip', wait=800), {'click': 'tour:expand-strip', 'wait': 500},
           S('config', click='tour:rail-config'), S('arrange', click='tour:rail-arrange'), S('model', click='tour:rail-model'), S('tours', click='tour:rail-tours'), {'click': 'tour:sheet-close', 'wait': 300},
           S('menu', click='tour:settings-open'), esc(), S('layouts', click='tour:layouts-open'), esc(), S('recordings', click='tour:subject-chooser'), esc(),
           {'click': 'tour:preset-verdict', 'wait': 1000}, S('mis', click='tour:example-mis', wait=800), S('board-mis', click='tour:bar-change', wait=700), dict(stage('win')), dict(stage('eval')), S('mis-evaluation', click='tour:open-results-eval', wait=2000), S('mis-flag', click='tour:status-misspec'), esc()]
    return {'frame': FRAME, 'sizes': SIZES, 'props': {'layer': LAYERS[li]}, 'steps': st}


ALL = [dict(stage('win')), dict(stage('eval')), dict(stage('node'))]


def light_scenario():
    out = [ev("c.setState({pal:'forest'})", wait=1000), S('board-rest'), S('board-win', **stage('win')), S('regions', click='tour:open-results-win', wait=2500), E('regions-selected', "c._P('strip').click('r3',c._kitApi(),{})", wait=700), S('regions-left-out', click='tour:tool-subs-leave-out', wait=700), S('board-left-out', click='tour:bar-change', wait=700),
           dict(stage('win')), S('regions-again', click='tour:open-results-win', wait=2000), dict(view('settings')), S('board-eval', **stage('eval')), S('evaluation', click='tour:open-results-eval', wait=2500), dict(view('settings')), S('board-node', **stage('node'))]
    out += [S('structure', click='tour:open-results-node', wait=2000), S('conditional', click='tour:preset-conditional', wait=1500), S('predictive', click='tour:preset-predictive', wait=1500), S('verdict', click='tour:preset-verdict', wait=1500)]
    return {'frame': FRAME, 'sizes': SIZES, 'props': {'layer': 'standard'}, 'steps': out}


def node_scenario():
    card = "c.kitSetPhase('settings',{stage:'node'});c._bdOpen('node');c._L().cards[0].rows(c._S())"   # the node is chosen in its step
    run = "c.setState({phase:'results'});c._runGo()"
    st = ALL + [dict(view('results', "preset:'verdict'")), E('marginals-mixture', "c.setState({more:{marginals:{of:'mix'}}})"), ev("c.setState({more:{}})"), S('node-said'), S('node-from-results', click='tour:change-card-node', wait=700), S('level-list', click='tour:pick-card-node-level'), esc(),
           E('node-region', card + "[0].set('region')"), E('node-region-ran', run, wait=14000), ev("c.kitSelect(['w1-7'],'set')"), E('node-window', card + "[2].buttons[0].do()"), E('node-window-ran', run, wait=14000),
           E('node-batch', card + "[0].set('batch')"), S('node-batch-board'), ev(card + "[0].set('region');c._L().cards[0].rows(c._S())[1].set(['node:region:culture_01:3']);c.kitSelect([],'set')"), dict(view('results', "preset:'conditional'")),
           E('unmixed', run, wait=14000), S('unmixed-info', click='tour:info-cond'), esc(), S('unmixed-status', click='tour:status-ccorr'), esc(), dict(view('settings')), S('unmixed-board'), S('unmixed-problems', click='tour:badge-node'), esc(),
           ev("c._setParam('cond_point','best')"), S('best-board', **view('settings', "param:'cond_point'")), dict(view('results')), E('best-ran', run, wait=6000), ev(card + "[0].set('well');c._setParam('cond_point','draw');c._setParam('cond_draw',123);c._setParam('cond_grid',200)"),
           E('cond-draw-200', run, wait=12000), E('cond-draw-200-enlarged', "c.setState({hov:c._hits.cond[4*6+2].id})"), ev("c.setState({hov:null})"), {'click': 'tour:preset-ensemble', 'wait': 800}, E('local-window', "c.kitSelect(['w1-7'],'set')"), {'click': 'tour:preset-verdict', 'wait': 800},
           E('gate-no-band', "var k=c._skey(),R={},W={};R[k]={gate:Object.assign({},c._results().gate,{tCrit:null,size:null,verdict:null})};W[k]={gate:c._ranWith().gate};c.kitPatch({results:R,ran:W})"),
           dict(view('settings')), {'click': 'tour:stage-steps-node', 'wait': 400}, E('estimate', "['node','sample','cond','ccorr'].forEach(function(s){c._L().steps.filter(function(q){return q.id===s})[0].line(c._S()).buttons[0].do()})", wait=600)]
    return {'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'expert'}, 'steps': st}


def stages_scenario(layer, pal=None):
    """The Board with nothing run, each step of the node open, after each stage; the Results of each stage; the node that does not mix."""
    st = [ev("c.setState({pal:'%s'})" % pal, wait=1000)] if pal else []
    st += [S('board-rest'), S('board-open-windows', click='tour:row-windows', wait=500), ev("c._bdSet({open:{}})")]
    for q in ('node', 'sample', 'structure', 'cond', 'ccorr'):
        st.append(S('board-open-' + q, click='tour:row-' + q, wait=700))
        if q == 'structure':
            st.append(esc())
    st += [ev("c._bdSet({open:{},pop:null});c._setParam('n_post',50)"), S('board-changed-list', click='tour:set-changed'), esc(), ev("c._setParam('n_post',100)"), S('board-steps-node', click='tour:stage-steps-node'), esc(),
           S('board-win', **stage('win')), S('regions', click='tour:open-results-win', wait=2000), E('regions-selected', "c._P('strip').click('r3',c._kitApi(),{})", wait=500), S('regions-left-out', click='tour:tool-subs-leave-out', wait=500),
           S('board-left-out', **view('settings', "param:'left_out_here'")), dict(stage('win')), S('regions-again', click='tour:open-results-win', wait=2000), ev("c._setParam('left_out_here',[]);c.kitSelect([],'set');c.kitSetPhase('settings');c._bdSet({open:{}})"), dict(stage('win')),
           S('board-eval', **stage('eval')), S('evaluation', click='tour:open-results-eval', wait=2000), dict(view('settings')), S('board-node', **stage('node')), S('structure', click='tour:open-results-node', wait=2000),
           dict(view('settings')), S('board-done-open-cond', click='tour:row-cond', wait=700), S('board-done-open-node', click='tour:row-node', wait=700),
           E('board-region', "c._L().cards[0].rows(c._S())[0].set('region');c._L().cards[0].rows(c._S())[1].set(['node:region:culture_01:3'])", wait=700), S('board-unmixed'), S('unmixed-structure', click='tour:open-results-node', wait=2000)]
    if layer != 'guided':
        st += [S('unmixed', click='tour:preset-conditional', wait=1500), S('unmixed-info', click='tour:info-cond'), esc()]
    return {'frame': FRAME, 'sizes': SIZES, 'props': {'layer': layer}, 'steps': st}


def several_scenario(pal=None):
    """Several nodes (D-350): the checklist, the average and one node, the directions, each mark, none chosen."""
    N = lambda *k: '[' + ','.join("'node:region:culture_01:%d'" % i for i in k) + ']'     # noqa: E731
    choose = lambda *k: "c.kitSetPhase('settings',{stage:'node'});c._bdOpen('node');c._L().cards[0].rows(c._S())[1].set(%s)" % N(*k)     # noqa: E731
    run = "c.setState({phase:'results'});c._runGo()"
    res = lambda p: dict(view('results', "preset:'%s'" % p))     # noqa: E731
    st = [ev("c.setState({pal:'%s'})" % pal, wait=1000)] if pal else []
    st += [dict(stage('win')), dict(stage('eval')), S('nodes-open', click='tour:row-node', wait=700), S('nodes-info', click='tour:i-step-node'), esc(), dict(stage('node')), S('nodes-ran'), S('draws-worst', click='tour:stage-steps-node'), esc(), S('avg-structure', click='tour:open-results-node', wait=2000), E('avg-pairs-inset', "var o=c._results().structure.average.order;c.setState({hov:'cell:'+o[3]+','+o[1]})"), ev("c.setState({hov:null})"),
           S('avg-sloppy', click='tour:expand-sloppy', wait=800), {'click': 'tour:expand-sloppy', 'wait': 500}, res('conditional'), S('avg-conditional'), S('avg-conditional-info', click='tour:info-cond'), esc(), res('verdict'), S('avg-overview'), E('avg-each', "c._kitApi().setView('marginals','each','on')"), S('avg-marginals', click='tour:expand-marginals', wait=800), {'click': 'tour:expand-marginals', 'wait': 500},
           ev("c._kitApi().setView('marginals','each','off')"), S('card-explained', eval="%s.setState({exOpen:'card:node'})" % I, wait=400), ev("c.setState({exOpen:null})"), S('show-list', click='tour:pick-card-node-show', wait=400), esc(), E('one-overview', "c._kitApi().setView('marginals','show','node:region:culture_01:1')", wait=700), res('structure'), S('one-structure'), res('conditional'), S('one-conditional'),
           ev("c._kitApi().setView('marginals','show','average');c._setParam('cond_grid',16)"), E('mark-grid', run, wait=14000), S('mark-grid-all', **ev("c.setState({more:{cond:{pick:'all'}}})", wait=700)), ev("c._setParam('cond_grid',50);c.setState({more:{}})"), ev(run, wait=14000),
           ev(choose(0, 2)), S('mark-count-board'), res('structure'), S('mark-count'), res('verdict'), S('mark-count-overview'), E('none-board', choose(), wait=700), E('windows-list', "c._L().cards[0].rows(c._S())[0].set('window')", wait=700)]
    return {'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'standard'}, 'steps': st}


def tours_scenario():
    st = []
    for t in json.load(open(os.path.join(HERE, '..', 'posteriors.tours.json')))['tours']:
        st += [{'eval': "%s.setState({page:'tours'})" % I, 'wait': 300}, S('tour-%s-1' % t['id'], click='tour:tour-start-' + t['id'], wait=900)]
        for k in range(1, len(t['steps'])):
            if t['steps'][k - 1].get('expect') and not (t['id'] == 'regions' and k == 1):   # the windows are cut already there: nothing to do
                st.append({'click': 'tour:tour-do', 'waitMax': 60000, 'wait': {'runWin': 2500, 'runEval': 8000, 'runNode': 13000}.get(t['steps'][k - 1]['action'], 600)})
            st.append(S('tour-%s-%d' % (t['id'], k + 1), click='tour:tour-next', wait=900))
        if t['steps'][-1].get('action') == 'openNode':
            st.append(S('tour-%s-done' % t['id'], click='tour:tour-do', wait=700))
        st += [{'click': 'tour:tour-end'}, {'eval': "%s.setState({route:'local'})" % I, 'wait': 300}]
    return {'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'guided'}, 'steps': st}


OUT = [(L, scenario(li)) for li, L in enumerate(LAYERS)] + [('light', light_scenario()), ('node', node_scenario()), ('tours', tours_scenario())] + [('stages_' + L, stages_scenario(L)) for L in LAYERS] + [('stages_light', stages_scenario('standard', 'forest')), ('several', several_scenario()), ('several_light', several_scenario('forest'))]
for name, sc in OUT:
    with open(HERE + 'sc_%s.json' % name, 'w') as fh:
        json.dump(sc, fh, indent=1)
        fh.write('\n')
print('written', ', '.join('sc_%s.json' % name for name, _ in OUT))
