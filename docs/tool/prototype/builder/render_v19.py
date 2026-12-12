"""The render scenarios of the two looks (D-250 V19) for the render tool (render/README.md; the builder's copy, with WebGL:
DC_GL=1). Usage: python3 render_v19.py [<work>]  (default $BUILDER_OUT or /home/claude/work/frames_d232/build2); writes
<work>/scen/*.json:
  cmp_<pub|own|kit>[_loaded]  the drawing's canvas (toDataURL) at rest, after "Show an instance" and with a loaded model,
                              motion off, to compare the published builder with both looks pixel by pixel (canvas_diff.py)
  lay_<own|kit>_<layer>       the four layers at three sizes: rest, the settings menu, the Layouts menu, the tutorials'
                              list, explanations on, an advice and its row open, the instance; screenshots, audit, texts
  tours_<own|kit>             every step of every tour at 1440x900, 1100x760 and 1750x1245: the highlight, the target, the
                              coach card and scrollLeft measured (tour_measure.js of the kit), shots at the first steps
ASCII only."""
import json
import os
import sys

WORK = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build2')
PUB = '/home/claude/work/frames_d232/build/project/Builder.dc.html'   # the published builder (read only)
FR = {'pub': PUB, 'own': WORK + '/project/Builder.dc.html', 'kit': WORK + '/project/Builder-Kit.dc.html'}
SIZES = ['1440x900', '1280x800', '1100x760']
I = 'window.__dc.inst'
CANVAS = "document.querySelector('canvas.mb-canvas').toDataURL('image/png')"
FREE = ("(function(){var e=%s._eng;if(!e)return null;var b=e._t.rangeScreenBox(),F=e._t.freeRect();var r=function(x){return Math.round(x)};"
        "return JSON.stringify({scene:e.scene(),box:[r(b.x0),r(b.x1),r(b.y0),r(b.y1)],free:[r(F.x0),r(F.x1),r(F.y0),r(F.y1)]})})()" % I)
MEASURE = ("(function(){var c=%s,R=c._runner(),st=R&&R.state();if(!st)return JSON.stringify({step:'none'});var T=c._tours().tours.filter(function(t){return t.id===st.id})[0],"
           "s=T.steps[st.i],el=document.querySelector('[data-tour=\"'+s.target+'\"]'),q=function(e){if(!e)return null;var b=e.getBoundingClientRect();return b.width>0?[b.left,b.top,b.width,b.height]:null};"
           "var ring=document.querySelector('.kt-ring'),k=document.querySelector('.kt-coach');return JSON.stringify({step:st.id+'#'+(st.i+1)+' '+s.target,target:q(el),"
           "ring:ring&&ring.style.display!=='none'?q(ring):null,coach:q(k),scrollLeft:(document.scrollingElement||{}).scrollLeft||0})})()" % I)


def S(name, **kw):
    d = {'name': name}
    d.update(kw)
    return d


def write(name, sc):
    os.makedirs(WORK + '/scen', exist_ok=True)
    json.dump(sc, open(WORK + '/scen/%s.json' % name, 'w'), indent=1)


def main():
    for k, f in FR.items():
        write('cmp_' + k, {'frame': f, 'sizes': SIZES, 'reducedMotion': True, 'props': {'layer': 'expert', 'palette': 'rose'}, 'steps': [
            S('rest', wait=4000, eval=FREE), S('canvas_rest', eval=CANVAS),
            S('instance', click='tour:show-instance', wait=4000, eval=FREE), S('canvas_instance', eval=CANVAS)]})
        write('cmp_%s_prob' % k, {'frame': f, 'sizes': SIZES, 'reducedMotion': True, 'props': {'layer': 'expert', 'palette': 'rose'}, 'steps': [
            S('a2', wait=3000, eval="%s._tourDo().searchesCh()" % I), S('margin', wait=3000, eval="%s._tourDo().marginCh()" % I),
            S('prob', wait=3000, eval=FREE), S('canvas_prob', eval=CANVAS),
            S('hud', eval="JSON.stringify(document.querySelector('.mb-hud').getBoundingClientRect())")]})
        write('cmp_%s_loaded' % k, {'frame': f, 'sizes': SIZES, 'reducedMotion': True, 'props': {'layer': 'expert', 'palette': 'rose', 'purpose': 'loaded'}, 'steps': [
            S('loaded', wait=4000, eval=FREE), S('canvas_loaded', eval=CANVAS)]})
    for look in ('own', 'kit'):
        for L in ('guided', 'standard', 'expert', 'author'):
            write('lay_%s_%s' % (look, L), {'frame': FR[look], 'sizes': SIZES, 'props': {'layer': L}, 'steps': [
                S('rest', wait=3000, screenshot=True, audit=True, texts=True),
                S('settings', click='tour:settings-open', screenshot=True, audit=True), {'key': 'Escape'},
                S('layouts', click='tour:layouts-open', screenshot=True, audit=True), {'key': 'Escape'},
                S('tutorials', click='tour:tutorials', screenshot=True, audit=True), {'key': 'Escape'},
                S('explain', eval="%s._setSetting('explain',true)" % I, screenshot=True, audit=True, texts=True),
                S('search_a2', eval="%s._tourDo().searchesCh()" % I, wait=1500),
                S('advice', eval="%s._tourDo().marginCh()" % I, wait=1500),
                S('problem_open', click='css:.kt-prh', screenshot=True, audit=True, texts=True),
                S('instance', click='tour:show-instance', wait=3000, screenshot=True, audit=True, texts=True)]})
        write('pal_%s' % look, {'frame': FR[look], 'sizes': SIZES, 'props': {'layer': 'standard'}, 'steps': [
            S('pal_' + p, eval="%s._setSetting('palette','%s')" % (I, p), wait=1500, screenshot=True, audit=True) for p in ('forest', 'teal', 'rose', 'olive')]})
        T = json.load(open(WORK + '/tours/builder.tours.json'))
        steps = []
        for t in T['tours']:
            steps.append({'eval': "%s._tourStart('%s')" % (I, t['id'])})
            for i, s in enumerate(t['steps']):
                shot = i < 2
                steps.append(S('measure-%s-%d' % (t['id'], i + 1), eval=MEASURE, screenshot=shot))
                if s.get('expect'):
                    steps.append({'click': 'css:.kt-coach [data-tour="tour-do"]', 'wait': 700})
                    steps.append(S('measure-%s-%d-done' % (t['id'], i + 1), eval=MEASURE))
                steps.append({'click': 'css:.kt-coach [data-tour="%s"]' % ('tour-end' if i == len(t['steps']) - 1 else 'tour-next')})
        write('tours_' + look, {'frame': FR[look], 'sizes': ['1440x900', '1100x760', '1750x1245'], 'props': {'layer': 'expert'}, 'steps': steps})
    print('written', WORK + '/scen')


main()
