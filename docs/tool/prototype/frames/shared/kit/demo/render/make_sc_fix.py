"""sc_fix.json (2026-12-02): the probe and the simulated density on the four palettes (1440 x 900), and a SHORT panel while
it computes (the spiral and "Computing" on their chip) at 1440 x 900, 1280 x 800 and 1100 x 760."""
import json
import os
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
F = '/home/claude/work/frames_d232/kit/KitDemo.dc.html'
I = 'window.__dc.inst'
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:{summaries:true,embedding:true}},function(){c._runGo()});return 1})()" % I


def S(n, **k):
    d = {'name': n, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


pal = [{'name': 'rest', 'wait': 'idle'}, {'click': 'tour:run-go', 'waitMax': 20000}]
for p in ['forest', 'teal', 'rose', 'olive']:
    pal += [S('probe-' + p, eval="(function(){var c=%s;c.setState({pal:'%s',layer:'standard'});c._applyPreset('nine');c.kitHover(null);return 1})()" % (I, p), wait=400),
            S('bursts-' + p, eval="(function(){var c=%s;c._applyPreset('bursts');return 1})()" % I, wait=400),
            S('density-' + p, eval="(function(){var c=%s;c.kitHover(null);c._applyPreset('overview');return 1})()" % I, wait=400)]
json.dump({'frame': F, 'sizes': ['1440x900'], 'steps': pal}, open(HERE + 'sc_palettes.json', 'w'), indent=1)
short = [{'name': 'rest', 'wait': 'idle'}, {'eval': "(function(){var c=%s;c.setState({dragKey:'g0:0'});c._moveSplit('g0',0,1000);c.setState({dragKey:null});return 1})()" % I},
         S('short-running', eval=FREEZE, wait=800)]
legend = [{'name': 'rest', 'wait': 'idle'}, {'click': 'tour:run-go', 'waitMax': 20000}, S('legend', eval="(function(){var c=%s;c._applyPreset('overview');return 1})()" % I, wait=300)]
json.dump({'frame': F, 'sizes': ['1440x900', '1280x800', '1100x760'], 'steps': legend}, open(HERE + 'sc_legend.json', 'w'), indent=1)
json.dump({'frame': F, 'sizes': ['1440x900', '1280x800', '1100x760'], 'steps': short}, open(HERE + 'sc_short.json', 'w'), indent=1)
