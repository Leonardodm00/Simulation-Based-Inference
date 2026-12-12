"""Writes the Posteriors layout's render scenarios (the kit's form, kit/demo/render/make_scenarios.py): sc_<layer>.json,
every layer at the three sizes: rest (not run), running (the spiral on every panel, frozen), ran, each panel's
information, parameters, status and view options, a flag's popover, the Run panel on both routes with Load results,
the Configuration page, the Arrangement page, a splitter dragged, the misspecified example, the layout's own presets and
interactions (a window selected, a cell of the pairs enlarged, the conditionals, the predictive check).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
for L in guided standard expert author; do flock /tmp/heavy.lock node render.js <this folder>/sc_$L.json --out <out>/$L; done"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post/Posteriors.dc.html'
I = 'window.__dc.inst'
STEPS = "{windows:true,draws:true,gate:true,summaries:true,cond:true}"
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
          S('ran', wait=10000),
          S('rec-chooser', click='tour:subject-chooser'), {'name': 'esc', 'key': 'Escape'},
          S('layouts', click='tour:layouts-open'), {'name': 'esc', 'key': 'Escape'},
          S('explain-on', eval="(function(){var c=%s;c.setState({explain:true,rp:true,exOpen:'par:n_post'});return 1})()" % I), {'name': 'explain-off', 'eval': "%s.setState({explain:false,rp:false,exOpen:null})" % I},
          S('runpanel-local', click='tour:run-open'), {'name': 'esc', 'key': 'Escape'},
          {'name': 'hpc', 'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), S('loaded', click='tour:load-results'), {'name': 'local', 'click': 'tour:route-local'},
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
            st.append(S('window-selected', eval="%s.kitSelect(['w18'],'set')" % I))
            st.append(S('window-detail', click='tour:tool-windows-detail')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('marginals-scrolled', eval="(function(){var c=%s;c._scrollBy('marginals',400);c.setState({});return 1})()" % I))
            st.append(S('marginals-selected', eval="%s.kitSelect(['g_AMPA','tau_m','rate_bg'],'set')" % I)); st.append({'name': 'clear', 'eval': "%s.kitSelect([],'set')" % I})
        if ps == 'structure':
            st.append(S('pairs-chooser', click='tour:tool-pairs-pick')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('pairs-all', eval="%s.setState({more:{pairs:{pick:'all'}}})" % I))
            st.append(S('pairs-expanded', click='tour:expand-pairs')); st.append({'name': 'unexpand', 'click': 'tour:expand-pairs'})
            st.append(S('pairs-enlarged', eval="(function(){var c=%s,o=c._results().draws.order;c.setState({more:{pairs:{pick:'corr',n:6}},hov:'cell:'+o[3]+','+o[1]});return 1})()" % I))
            st.append({'name': 'unhover', 'eval': "%s.setState({hov:null})" % I})
        if ps == 'conditional':
            st.append(S('cond-chooser', click='tour:tool-cond-pick')); st.append({'name': 'x', 'key': 'Escape'})
            st.append(S('cond-all', eval="%s.setState({more:{cond:{pick:'all'}}})" % I))
            st.append(S('cond-enlarged', eval="(function(){var c=%s,o=c._results().draws.order;c.setState({more:{cond:{pick:'all'}},hov:'cell:'+o[3]+','+o[1]});return 1})()" % I))
            st.append({'name': 'unhover', 'eval': "%s.setState({hov:null})" % I})
        st.append(S(ps + '-expand', click='tour:expand-' + panels[-1])); st.append({'name': 'unexpand', 'click': 'tour:expand-' + panels[-1]})
    st += [{'name': 'to-verdict', 'click': 'tour:preset-verdict'}, S('mis', click='tour:example-mis', waitMax=20000), S('mis-ran', click='tour:run-go', waitMax=30000), S('flag', click='tour:status-misspec'), {'name': 'x', 'key': 'Escape'},
           S('mis-verdict', click='tour:preset-verdict'), S('mis-flag', click='tour:status-marginals'), {'name': 'x', 'key': 'Escape'},
           S('settings', click='tour:settings-open'), {'name': 'x', 'key': 'Escape'}]
    return {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': st}


for li, L in enumerate(LAYERS):
    with open(HERE + 'sc_%s.json' % L, 'w') as fh:
        json.dump(scenario(li), fh, indent=1)
        fh.write('\n')
print('written', ', '.join('sc_%s.json' % L for L in LAYERS))
