"""Writes the Posteriors layout's render scenarios (the kit's form, kit/demo/render/make_scenarios.py): sc_<layer>.json,
every layer at the three sizes: rest (not run), running (the spiral on every panel, frozen), ran, each panel's
information, parameters, status and view options, a flag's popover, the Run panel on both routes with Load results,
the Configuration page, the Arrangement page, a splitter dragged, the misspecified example, the layout's own presets and
interactions (a window selected, a cell of the pairs enlarged, the conditionals, the predictive check's place); sc_node.json,
the node: its card, its levels, its panels for a region, a window and a batch, the mixture, the problems, the estimate, the
conditionals at a draw, a gate without a band; sc_tours.json, every step of the tours as they stand in posteriors.tours.json.
Usage: python3 ../make_tours.py; python3 make_scenarios.py [frame]; then, in the render tool's folder,
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <this folder>/sc_$L.json --out <out>/$L; done"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post/Posteriors.dc.html'
I = 'window.__dc.inst'
STEPS = "{windows:true,draws:true,gate:true,summaries:true,local:true,node:true,sample:true,structure:true,cond:true,ccorr:true}"
# the run through the kit's own path: Run with the timer held (the "running" shot), then the held callbacks released to
# the real timer, and the run left to finish by itself (lastRun, the total, the stepper as a user sees it)
HOLD = "(function(){var c=%s;window.__pq=[];c._hostExtra={timer:{set:function(f){window.__pq.push(f);return window.__pq.length},clear:function(){}}};c.setState({runSel:%s});return 1})()" % (I, STEPS)   # the timer held; Run is then CLICKED
THAW = "(function(){var c=%s,q=window.__pq||[];c._hostExtra=null;window.__pq=[];q.forEach(function(f){setTimeout(f,0)});return 1})()" % I
LAYERS = ['guided', 'standard', 'expert', 'author']
PRESETS = {0: [('verdict', ['misspec', 'window1', 'marginals', 'windows'])],
           1: [('verdict', ['misspec', 'window1', 'marginals', 'windows']), ('structure', ['corr', 'pairs', 'sloppy']), ('conditional', ['ccorr', 'cond']), ('predictive', ['ppc', 'windows'])],
           2: [('verdict', ['misspec', 'window1', 'marginals', 'windows']), ('structure', ['corr', 'pairs', 'sloppy']), ('conditional', ['ccorr', 'cond']), ('predictive', ['ppc', 'windows']), ('ensemble', ['members', 'local'])]}
PRESETS[3] = PRESETS[2]
TITLES = {'verdict': 'Overview', 'structure': 'Structure', 'conditional': 'Conditionals', 'predictive': 'Predictive check', 'ensemble': 'Ensemble and calibration'}
MORE = {'marginals', 'pairs', 'corr', 'cond', 'ccorr', 'sloppy', 'windows', 'window1', 'members'}
PARAMS = {'marginals', 'cond', 'ccorr', 'ppc'}


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def scenario(li):
    L = LAYERS[li]
    st = [S('rest'),
          {'name': 'hold', 'eval': HOLD, 'wait': 200}, S('running', click='tour:run-go', wait=600), {'name': 'thaw', 'eval': THAW, 'wait': 400},
          S('ran', wait=22000),
          S('rec-chooser', click='tour:subject-chooser'), {'name': 'esc', 'key': 'Escape'},
          S('layouts', click='tour:layouts-open'), {'name': 'esc', 'key': 'Escape'},
          S('explain-on', eval="(function(){var c=%s;c.setState({explain:true,rp:true,exOpen:'par:n_post'});return 1})()" % I), {'name': 'explain-off', 'eval': "%s.setState({explain:false,rp:false,exOpen:null})" % I},
          S('runpanel-local', click='tour:run-open'), {'name': 'esc', 'key': 'Escape'},
          {'name': 'hpc', 'click': 'tour:route-hpc'}, {'name': 'bins', 'eval': "%s._setParam('bins',26)" % I}, S('runpanel-hpc', click='tour:run-open'), S('loaded', click='tour:load-results'),   # every step is done: a changed number of bins leaves two to load
          {'name': 'bins-back', 'eval': "%s._setParam('bins',25)" % I, 'wait': 300}, {'name': 'load-again', 'eval': "%s._loadResults()" % I, 'wait': 300}, {'name': 'local', 'click': 'tour:route-local'},
          S('config', click='tour:rail-config'), S('arrange', click='tour:rail-arrange'), S('model', click='tour:rail-model'), {'name': 'close', 'click': 'tour:sheet-close'},
          S('split-drag', eval="(function(){var c=%s;c.setState({dragKey:'root:0'});c._moveSplit('root',0,-90);return 1})()" % I), {'name': 'split-end', 'eval': "%s.setState({dragKey:null})" % I}]
    for ps, panels in PRESETS[li]:
        st.append(S('preset-' + ps, click='tour:preset-' + ps))
        for p in panels:
            st.append(S(ps + '-info-' + p, click='tour:info-' + p)); st.append({'name': 'x', 'key': 'Escape'})
            if p in PARAMS:
                st.append(S(ps + '-params-' + p, click='tour:params-' + p)); st.append({'name': 'x', 'key': 'Escape'})
            if p in MORE:
                st.append(S(ps + '-more-' + p, click='tour:more-' + p)); st.append({'name': 'x', 'key': 'Escape'})
        if ps == 'verdict':
            st.append(S('window-selected', eval="%s.kitSelect(['w1-7'],'set')" % I))
            st.append(S('window-detail', click='tour:tool-windows-detail')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('marginals-scrolled', eval="(function(){var c=%s;c._scrollBy('marginals',400);c.setState({});return 1})()" % I))
            st.append(S('marginals-selected', eval="%s.kitSelect(['g_AMPA','tau_m','rate_bg'],'set')" % I)); st.append({'name': 'clear', 'eval': "%s.kitSelect([],'set')" % I})
        if ps == 'structure':
            st.append(S('pairs-chooser', click='tour:tool-pairs-pick')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('pairs-all', eval="%s.setState({more:{pairs:{pick:'all'}}})" % I))
            st.append(S('pairs-expanded', click='tour:expand-pairs')); st.append({'name': 'unexpand', 'click': 'tour:expand-pairs'})
            st.append(S('pairs-enlarged', eval="(function(){var c=%s,o=c._results().structure.order;c.setState({more:{pairs:{pick:'corr',n:6}},hov:'cell:'+o[3]+','+o[1]});return 1})()" % I))
            st.append({'name': 'unhover', 'eval': "%s.setState({hov:null})" % I})
        if ps == 'conditional':
            st.append(S('cond-chooser', click='tour:tool-cond-pick')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('cond-all', eval="%s.setState({more:{cond:{pick:'all'}}})" % I))
            st.append(S('cond-enlarged', eval="(function(){var c=%s,o=c._results().structure.order;c.setState({more:{cond:{pick:'all'}},hov:'cell:'+o[3]+','+o[1]});return 1})()" % I))
            st.append({'name': 'unhover', 'eval': "%s.setState({hov:null})" % I})
        st.append(S(ps + '-expand', click='tour:expand-' + panels[-1])); st.append({'name': 'unexpand', 'click': 'tour:expand-' + panels[-1]})
    st += [{'name': 'to-verdict', 'click': 'tour:preset-verdict'}, S('mis', click='tour:example-mis', waitMax=20000), S('mis-ran', click='tour:run-go', waitMax=40000, wait=18000), S('flag', click='tour:status-misspec'), {'name': 'x', 'key': 'Escape'},
           S('mis-verdict', click='tour:preset-verdict'), S('mis-flag', click='tour:status-marginals'), {'name': 'x', 'key': 'Escape'},
           S('settings', click='tour:settings-open'), {'name': 'x', 'key': 'Escape'}]
    return {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': st}


def node_scenario():
    """What commit B added, in the Expert layer."""
    ev = lambda s: "(function(){var c=%s;%s;return 1})()" % (I, s)     # noqa: E731
    run = dict(click='tour:run-go', waitMax=40000, wait=9500)
    x = {'name': 'x', 'key': 'Escape'}
    st = [{'name': 'run', 'click': 'tour:run-go', 'waitMax': 40000, 'wait': 18000},
          S('marginals-mixture', eval=ev("c.setState({more:{marginals:{of:'mix'}}})")), {'name': 'node-back', 'eval': ev("c.setState({more:{}})")},
          S('problems', click='tour:problems-count'), {'name': 'close', 'eval': ev("c.setState({rp:false})")},
          S('estimate', eval=ev("['node','sample','cond','ccorr'].forEach(function(s){c._L().steps.filter(function(q){return q.id===s})[0].line(c._S()).buttons[0].do()});c.setState({rp:true})"), wait=300), S('estimate-lines', eval="(function(){document.querySelector('[data-tour=step-line-sample]').scrollIntoView({block:'center'});return 1})()"), {'name': 'close', 'eval': ev("c.setState({rp:false})")},
          S('level-list', click='tour:pick-card-node-level'), x,
          {'name': 'to-region', 'eval': ev("c._L().cards[0].rows(c._S())[0].set('region')")}, S('node-region'), S('node-region-ran', **run),
          {'name': 'pick', 'eval': "%s.kitSelect(['w1-7'],'set')" % I}, S('node-window', eval=ev("c._L().cards[0].rows(c._S())[2].buttons[0].do()")), S('node-window-ran', **run),
          S('node-batch', eval=ev("c._L().cards[0].rows(c._S())[0].set('batch')")), S('node-well-again', eval=ev("c._L().cards[0].rows(c._S())[0].set('well')")), {'name': 'clear', 'eval': "%s.kitSelect([],'set')" % I},
          {'name': 'conditional', 'click': 'tour:preset-conditional'}, S('cond-stale', eval=ev("c._setParam('cond_point','draw');c._setParam('cond_draw',123);c._setParam('cond_grid',200)")), S('cond-draw-200', **run),
          S('cond-draw-200-all', eval=ev("c.setState({more:{cond:{pick:'all'}}})")), {'name': 'few', 'eval': ev("c.setState({more:{}})"), 'wait': 400}, S('cond-draw-200-enlarged', eval=ev("c.setState({hov:c._hits.cond[4*6+2].id})")), {'name': 'unhover', 'eval': ev("c.setState({hov:null})")},
          {'name': 'ensemble', 'click': 'tour:preset-ensemble'}, S('local-window', eval="%s.kitSelect(['w1-7'],'set')" % I),
          {'name': 'verdict', 'click': 'tour:preset-verdict'}, S('gate-no-band', eval=ev("var k=c._skey(),R={},W={};R[k]={gate:Object.assign({},c._results().gate,{tCrit:null,size:null,verdict:null})};W[k]={gate:c._ranWith().gate};c.kitPatch({results:R,ran:W})"))]
    return {'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'expert'}, 'steps': st}


def tours_scenario():
    T = json.load(open(os.path.join(HERE, '..', 'posteriors.tours.json')))['tours']
    st = [{'name': 'run', 'click': 'tour:run-go', 'waitMax': 40000, 'wait': 18000}]
    for t in T:
        for i, s in enumerate(t['steps']):
            st.append({'name': 'tour-%s-%d' % (t['id'], i), 'wait': 400, 'eval':
                       "(function(){var c=%s,o=%s;var s={tour:{id:'%s',i:%d},zoom:null,page:null};s.rp=o.rp!==undefined?o.rp:false;if(o.layer)s.layer=o.layer;if(o.route)s.route=o.route;"
                       "if(o.page!==undefined)s.page=o.page;if(o.zoom!==undefined)s.zoom=o.zoom;c.setState(s);if(o.preset)c._applyPreset(o.preset);return 1})()" % (I, json.dumps(s.get('open', {})), t['id'], i)})
            st.append(S('shot-%s-%d' % (t['id'], i)))
        st.append({'name': 'end-' + t['id'], 'wait': 300, 'eval': "%s.setState({tour:null,zoom:null,rp:false,page:null,layer:'standard',route:'local'})" % I})
    return {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': st}


for li, L in enumerate(LAYERS):
    with open(HERE + 'sc_%s.json' % L, 'w') as fh:
        json.dump(scenario(li), fh, indent=1)
        fh.write('\n')
for name, sc in (('node', node_scenario()), ('tours', tours_scenario())):
    with open(HERE + 'sc_%s.json' % name, 'w') as fh:
        json.dump(sc, fh, indent=1)
        fh.write('\n')
print('written', ', '.join('sc_%s.json' % L for L in LAYERS + ['node', 'tours']))
