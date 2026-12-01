"""Writes the render scenarios of the Posteriors layout: sc_<layer>.json, every layer at the three sizes (contract G8):
at rest, the settings menu, a run (and its progress), the Run panel on both routes, each preset with each panel's
options and information, an expanded panel, one window opened, the misspecified example, the pages of the rail, the
right menu collapsed. Usage: python3 make_scenarios.py [frame]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post/Posteriors.dc.html'
LAYERS = ['guided', 'standard', 'expert', 'author']
PRESETS = {'guided': [('verdict', ['misspec', 'marginals', 'windows'])],
           'standard': [('verdict', ['misspec', 'marginals', 'windows']), ('structure', ['corr', 'cond', 'pairs', 'sloppy']), ('recording', ['windows', 'marginals']), ('checks', ['misspec', 'ppc'])],
           'expert': [('verdict', ['misspec', 'marginals', 'windows']), ('structure', ['corr', 'cond', 'pairs', 'sloppy']), ('recording', ['windows', 'members']), ('checks', ['misspec', 'local', 'ppc'])]}
PRESETS['author'] = PRESETS['expert']
OPTS = {'marginals', 'pairs', 'corr', 'sloppy', 'windows', 'members'}


def S(name, shot=True, **kw):
    o = {'name': name}
    o.update(kw)
    if shot:
        o['screenshot'] = True
        o['audit'] = True
    return o


def scenario(layer):
    st = [S('rest', wait='idle'), S('settings', click='tour:settings-open', check={'exists': ['tour:settings-menu']}), S('close', shot=False, key='Escape', check={'absent': ['tour:settings-menu']}),
          S('running', click='tour:infer-run', wait=1200), S('ran', wait=3500, check={'exists': ['tour:verdict-misspec']})]
    st += [S('runpanel', click='tour:route-open', check={'exists': ['tour:run-panel']}), S('hpc', click='tour:route-hpc', check={'exists': ['tour:run-job']}),
           S('local', shot=False, click='tour:route-local'), S('closerp', shot=False, key='Escape', check={'absent': ['tour:run-panel']})]
    for ps, panels in PRESETS[layer]:
        if ps != 'verdict':
            st.append(S('preset-' + ps, click='tour:preset-' + ps))
        for p in panels:
            st.append(S(ps + '-info-' + p, click='tour:info-' + p, check={'exists': ['tour:info-card']}))
            st.append(S('x', shot=False, key='Escape'))
            if p in OPTS:
                st.append(S(ps + '-more-' + p, click='tour:more-' + p, check={'exists': ['tour:popover']}))
                st.append(S('x', shot=False, key='Escape'))
        st.append(S(ps + '-expand', click='tour:expand-' + panels[-1]))
        st.append(S('x', shot=False, key='Escape'))
    st.append(S('verdict-again', shot=False, click='tour:preset-verdict'))
    # one window opened: clicks down the column of window 3 of subregion 1 until its card appears
    js = ("(function(){var c=document.querySelector('[data-tour=\"panel-windows\"] canvas.wb-cv');var r=c.getBoundingClientRect();"
          "var x=r.left+46+(2*2.56+0.512)/30*(r.width-46-84);for(var y=r.top+30;y<r.bottom-20;y+=3){c.dispatchEvent(new MouseEvent('click',{clientX:x,clientY:y,bubbles:true}));"
          "if(document.querySelector('[data-tour=\"window-card\"]'))return 'opened at '+Math.round(y-r.top);}return 'none';})()")
    st.append(S('window-open', shot=False, eval=js))
    st.append(S('window', wait='idle', check={'exists': ['tour:window-card']}))
    st.append(S('x', shot=False, key='Escape'))
    st.append(S('mis', click='tour:example-mis', check={'exists': ['tour:flagmark-marginals']}))
    st.append(S('arrange', click='tour:rail-arrange', check={'exists': ['tour:page-arrange']}))
    st.append(S('tours', click='tour:tutorials', check={'exists': ['tour:tour-list']}))
    st.append(S('closepage', shot=False, click='tour:sheet-close'))
    st.append(S('collapse', click='tour:rmenu-collapse', check={'exists': ['tour:rmenu-strip']}))
    st.append(S('expandmenu', shot=False, click='tour:rmenu-expand'))
    st.append(S('explain', shot=False, click='tour:settings-open'))
    st.append(S('explain-on', shot=False, click='tour:settings-explain'))
    st.append(S('explained', key='Escape'))
    return {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': layer}, 'steps': st}


for L in LAYERS:
    with open(HERE + 'sc_%s.json' % L, 'w') as fh:
        json.dump(scenario(L), fh, indent=1)
        fh.write('\n')
print('written', ', '.join('sc_%s.json' % L for L in LAYERS))


def tour_scenario():
    """Each tour walked with "Do it for me" and Next, a screenshot and an audit at every step (the coach card, the ring)."""
    T = json.load(open(os.path.join(HERE, '..', 'posteriors.tours.json')))
    st = []
    for t in T['tours']:
        st.append(S(t['id'] + '-list', shot=False, click='tour:tutorials'))
        st.append(S(t['id'] + '-start', shot=False, click='tour:tour-' + t['id'], check={'exists': ['tour:coach']}))
        for i, s in enumerate(t['steps']):
            if s.get('action'):
                st.append(S('%s-%02d-do' % (t['id'], i), shot=False, click='tour:tour-do', waitMax=20000))
                st.append(S('%s-%02d-wait' % (t['id'], i), shot=False, wait=1500))
            st.append(S('%s-%02d' % (t['id'], i), check={'exists': ['tour:' + s['target']]}))
            if i < len(t['steps']) - 1:
                st.append(S('%s-%02d-next' % (t['id'], i), shot=False, click='tour:tour-next'))
        st.append(S(t['id'] + '-end', shot=False, click='text:End'))
    return {'frame': FRAME, 'sizes': ['1440x900', '1100x760'], 'props': {'layer': 'guided'}, 'steps': st}


with open(HERE + 'sc_tours.json', 'w') as fh:
    json.dump(tour_scenario(), fh, indent=1)
    fh.write('\n')
print('written sc_tours.json')
