"""Writes sc_parts.json: the parts' demo (KitParts.dc.html) at 1440 x 900, 1100 x 760 and 1750 x 1245 -- the settings menu,
a palette change, the "i", and the tour with each step measured (demo/render/tour_measure.js reads the report)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
F = '/home/claude/work/frames_d232/kit/KitParts.dc.html'


def S(n, **k):
    d = {'name': n, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def M(i, target):
    return {'name': 'measure-parts-%d' % i, 'eval': "(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');var se=document.scrollingElement||document.documentElement;function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [b.left,b.top,b.width,b.height];}return JSON.stringify({target:R(t),ring:R(r),coach:R(c),scrollLeft:se.scrollLeft,step:'parts:%d'})})()" % (target, i)}


steps = [S('rest'), S('layouts', click='tour:layouts-open'), {'key': 'Escape'}, S('settings', click='tour:settings-open'), S('settings-teal', click='tour:settings-palette-teal'), {'key': 'Escape'},
         S('info', click='tour:part-info-i'), {'key': 'Escape'}, S('field-refused', eval="(function(){var i=document.querySelector('[data-tour=\"field-level\"]');i.focus();i.value='120';i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));return i.getAttribute('aria-invalid')})()"),
         S('tour1', click='tour:tour-start-parts'), M(0, 'settings-open'), S('tour2', click='tour:tour-next'), M(1, 'part-info-i'),
         S('tour3', click='tour:tour-next'), M(2, 'run-stepper'), S('tour4', click='tour:tour-next'), S('tour-end', click='tour:tour-end')]
json.dump({'frame': F, 'sizes': ['1440x900', '1100x760', '1750x1245'], 'steps': steps}, open(HERE + 'sc_parts.json', 'w'), indent=1)
