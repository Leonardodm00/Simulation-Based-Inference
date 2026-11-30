"""Generates project/Arms.dc.html: animated explanations of the three training arms of the joint model (D-202, block 1).
The builder's palettes and the CSS rules of the classes reused here are taken verbatim from Builder.dc.html, so the two
frames read as one application.  The narration (arms_story.js), the shared explanation runtime and texts, and the
display names (shared/names.json, D-203) are inlined into the component.  Usage: python3 gen_arms.py [out_dir]"""
import json
import os
import re
import subprocess
import sys

HERE = '/home/claude/work/proto/arms/'
SHARED = '/home/claude/work/proto/shared/'
TEXTS = '/home/claude/work/proto/texts/explain.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
BUILDER = '/home/claude/work/viewer_mock/project/Builder.dc.html'


subprocess.check_call(['node', HERE + 'gen_tours.js'])     # tours/arms.tours.json and tours/arms.md, from the narration


def read(path):
    return open(path, encoding='utf8').read()


# ---- the builder's CSS: palettes and the reused classes, line by line
bcss = read(BUILDER)
bcss = bcss[bcss.index('<style>') + 7:bcss.index('</style>')]
REUSE = ('.pal-', 'body{', 'a{', '.glass{', '.mb-brand{', '.mb-h1{', '.mb-sub{', '.mb-chip', '.mb-pals{', '.mb-dot', '.mb-tools{',
         '.mb-kicker{', '.mb-note{', '.mb-ctlnote{', '.mb-rangew{', '.mb-track{', '.mb-range', '.mb-segs{', '.mb-seg{', '.mb-h2{',
         '.mb-dl{', '.mb-dp{', '.mb-nums{', '.mb-numr{', '.mb-numk{', '.mb-numv{', '.mb-list{', '.mb-item', '.mb-itn{', '.mb-its{',
         '.mb-itp{', '.mb-draft{', 'sub,sup{', 'button:focus-visible{', '@keyframes mbIn', 'sc-if,sc-for{')
lines = [ln for ln in bcss.split('\n') if ln.startswith(REUSE)]
assert sum(ln.startswith('.pal-') for ln in lines) == 4, 'four palettes'
BASE_CSS = '\n'.join(lines)
PALS = {}
for ln in lines:
    m = re.match(r'\.pal-(\w+)\{(.*)\}$', ln)
    if m:
        PALS[m.group(1)] = {k.strip('-'): v for k, v in re.findall(r'(--[\w-]+):([^;]+)', m.group(2))}
for k, v in PALS.items():
    v['ink'], v['ground']   # every palette has the keys the painter reads
    assert all(x in v for x in ('ground', 'surface', 'ink', 'muted', 'accent', 'flag', 'sel', 'hair2')), k

MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = BASE_CSS + """
.ar{position:relative;width:100%;min-height:100vh;background:var(--ground);color:var(--ink);font-family:Lato,system-ui,sans-serif;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s;box-sizing:border-box;padding:14px}
.ar-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.ar-grow{flex:1}
.ar-back{display:inline-flex;align-items:center;gap:7px;text-decoration:none;color:var(--ink);border:1px solid var(--hair2);font-size:13px;font-weight:500;padding:0 13px;min-height:38px;border-radius:11px}
.ar-back:hover{border-color:var(--accent);color:var(--ink)}
.ar-main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:12px;align-items:start}
.ar-stage{padding:14px 16px 12px;min-width:0}
.ar-armh{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 8px}
.ar-armn{margin:0;font-size:21px;font-weight:600;letter-spacing:-.015em}
.ar-arms{margin:0;font-size:13.5px;color:var(--muted)}
.ar-cvw{position:relative;width:100%;aspect-ratio:1000/540;border-radius:12px;background:var(--ground);border:1px solid var(--hair)}
.ar-cv{position:absolute;inset:0;width:100%;height:100%;display:block}
.ar-tr{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:10px}
.ar-tr .mb-seg{min-height:38px}
.ar-time{font-family:@MONO@;font-size:12px;color:var(--muted);margin-left:auto}
.ar-scrub{flex:1 1 260px;min-width:200px}
.ar-steps{display:flex;gap:4px;flex-wrap:wrap;margin-top:8px}
.ar-step{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--hair2);font:inherit;font-size:12px;padding:0 10px;min-height:38px;border-radius:9px;cursor:pointer;transition:background .25s,color .25s,border-color .25s}
.ar-stepn{font-family:@MONO@;font-weight:600}
.ar-cap{margin-top:12px;padding:12px 14px;border-radius:12px;background:var(--sel);animation:mbIn .35s ease both}
.ar-caph{margin:0 0 2px;font-size:15px;font-weight:600}
.ar-capm{font-family:@MONO@;font-size:12px}
.ar-right{padding:16px 18px 14px;min-width:0}
.ar-strip{margin-top:12px;padding:14px 16px;overflow-x:auto}
.ar-tab{width:100%;border-collapse:collapse;font-size:13px;min-width:620px}
.ar-tab th,.ar-tab td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--hair);vertical-align:top}
.ar-tab th{font-weight:600}
.ar-rowk{color:var(--muted);font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;white-space:nowrap}
.ar-head{display:flex;flex-direction:column;align-items:flex-start;gap:2px;border:1px solid var(--hair2);font:inherit;font-size:13px;font-weight:600;padding:6px 12px;min-height:38px;border-radius:10px;cursor:pointer;text-align:left}
.ar-heads{font-size:11.5px;font-weight:400;opacity:.85}
.ar-kind{font-size:10.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.ar-menu{margin:0 0 12px;padding:14px 16px;animation:mbIn .3s ease both}
.ar-tours{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:6px}
.ar-tour{display:flex;flex-direction:column;gap:3px;text-align:left;border:1px solid var(--hair2);background:transparent;color:var(--ink);font:inherit;border-radius:12px;padding:10px 12px;min-height:44px;cursor:pointer}
.ar-tour:hover{border-color:var(--accent);background:var(--sel)}
.ar-tourt{font-size:13.5px;font-weight:600}
.ar-toura{font-size:12px;color:var(--muted);line-height:1.4}
.ar-tourm{font-size:11px;font-family:@MONO@;color:var(--accent)}
.ar-coach{position:fixed;z-index:20;width:340px;max-width:calc(100vw - 32px);max-height:60vh;overflow-y:auto;padding:14px 16px;box-sizing:border-box}
.ar-coachb{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.ar-wait{margin:8px 0 0;font-size:12px;font-weight:600;color:var(--flag)}
.ar-ring{position:absolute;z-index:15;pointer-events:none;border:2px solid var(--flag);border-radius:14px;box-shadow:0 0 0 4px var(--sel);transition:left .3s,top .3s,width .3s,height .3s}
.ar-syn{margin:14px 0 0;padding:10px 12px;border-radius:10px;border:1px dashed var(--hair2)}
.mb-chip[disabled]{opacity:.45;cursor:default}
@media (max-width:1100px){.ar-main{grid-template-columns:minmax(0,1fr)}}
@media (prefers-reduced-motion:reduce){.ar-cap,.ar-menu{animation:none}.ar-ring{transition:none}.mb-chip,.mb-seg,.ar-step{transition:none}}
""".replace('@MONO@', MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline (the builder's pattern)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


def chipbtn(v, cls='mb-seg', inner='{{ %s.label }}'):
    return ('<button type="button" class="%s" aria-pressed="{{ %s.on }}" onClick="{{ %s.pick }}" style="background: {{ %s.bg }}; '
            'color: {{ %s.fg }}; border-color: {{ %s.bd }}">%s</button>' % (cls, v, v, v, v, v, inner.replace('%s', v)))


MARK = ''.join('<circle cx="%g" cy="%g" r="%g" fill="%s"></circle>' % (4 + 9 * (i % 3), 4 + 9 * (i // 3), 2.1 if i % 4 else 2.7,
               'var(--accent)' if i in (0, 4, 8) else 'var(--muted)') for i in range(9))
ICON = {'play': '<path d="M3 2l7 4-7 4z" fill="currentColor"></path>',
        'prev': '<path d="M9 2L4 6l5 4z M2.5 2v8" fill="currentColor" stroke="currentColor" stroke-width="1.2"></path>',
        'next': '<path d="M3 2l5 4-5 4z M9.5 2v8" fill="currentColor" stroke="currentColor" stroke-width="1.2"></path>',
        'back': '<path d="M9 3L4 7l5 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path>'}


def icon(k, size=12):
    return '<svg width="%d" height="%d" viewBox="0 0 12 14" aria-hidden="true">%s</svg>' % (size, size, ICON[k])


MARKUP = """<div class="ar pal-{{ pal }}" ref="{{ setRoot }}">
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="ar-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<header class="ar-top">
<div class="glass mb-brand">
<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">%(mark)s</svg>
<div><p class="mb-h1">Training arms</p><p class="mb-sub">One step of the joint encoder and flow, arm by arm</p></div>
</div>
<div class="glass mb-tools"><button type="button" class="mb-chip" data-tour="tutorials" aria-pressed="{{ tutPressed }}" onClick="{{ tutToggle }}" style="background: {{ tutBg }}; color: {{ tutFg }}; border-color: {{ tutBd }}">Tutorials</button></div>
<div class="glass mb-tools" role="group" aria-label="Data" data-tour="src"><sc-for list="{{ srcs }}" as="d" hint-placeholder-count="2">%(srcchip)s</sc-for></div>
<div class="glass mb-tools" role="group" aria-label="Arm" data-tour="arms"><sc-for list="{{ arms }}" as="a" hint-placeholder-count="3">%(armchip)s</sc-for></div>
<div class="ar-grow"></div>
<div class="glass mb-tools" role="group" aria-label="Layer of detail" data-tour="layers"><sc-for list="{{ layers }}" as="l" hint-placeholder-count="4">%(layerchip)s</sc-for></div>
<div class="glass mb-tools"><a class="ar-back" data-tour="back" href="Builder.dc.html">%(backicon)s<span>Back to the builder</span></a></div>
<div class="glass mb-pals" role="group" aria-label="Palette" data-tour="palettes">
<sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="mb-dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for>
</div>
</header>
<sc-if value="{{ tourMenuOn }}" hint-placeholder-val="{{ false }}"><section class="glass ar-menu" aria-label="Tutorials">
<p class="mb-kicker">Tutorials</p><p class="mb-note">{{ tourData }}</p>
<div class="ar-tours"><sc-for list="{{ tourList }}" as="u" hint-placeholder-count="9"><button type="button" class="ar-tour" onClick="{{ u.pick }}"><span class="ar-tourt">{{ u.title }}</span><span class="ar-toura">{{ u.about }}</span><span class="ar-tourm">{{ u.minutes }} &#183; {{ u.steps }}</span></button></sc-for></div>
</section></sc-if>
<sc-if value="{{ coachOn }}" hint-placeholder-val="{{ false }}"><aside class="glass ar-coach" aria-label="Tutorial" aria-live="polite" style="left: {{ coachL }}; right: {{ coachR }}; top: {{ coachT }}; bottom: {{ coachB }}">
<p class="mb-kicker">{{ coachTitle }} &#183; step {{ coachCount }}</p><p class="ar-caph">%(coachstep)s</p><p class="mb-dp">%(coachtext)s</p>
<sc-if value="{{ coachWaiting }}" hint-placeholder-val="{{ true }}"><p class="ar-wait">Waiting for you</p></sc-if>
<div class="ar-coachb"><sc-if value="{{ coachDoOn }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ coachDo }}">Do it for me</button></sc-if><button type="button" class="mb-chip" onClick="{{ coachBack }}" disabled="{{ coachBackOff }}">Back</button><button type="button" class="mb-chip" onClick="{{ coachNext }}" disabled="{{ coachNextOff }}">{{ coachNextLabel }}</button><button type="button" class="mb-chip" onClick="{{ coachEnd }}">End</button></div>
</aside></sc-if>
<div class="ar-main">
<section class="glass ar-stage" aria-label="The animation">
<div class="ar-armh"><h2 class="ar-armn">{{ armName }}</h2><p class="ar-arms">{{ armSummary }}</p></div>
<div class="ar-cvw" data-tour="stage"><canvas ref="{{ setCanvas }}" class="ar-cv" role="img" aria-label="{{ canvasAria }}"></canvas></div>
<div class="ar-tr" role="toolbar" aria-label="Playback">
<button type="button" class="mb-chip" data-tour="prev" onClick="{{ prev }}" aria-label="Previous step">%(previcon)s</button>
<button type="button" class="mb-chip" data-tour="play" aria-pressed="{{ playing }}" onClick="{{ play }}" style="background: {{ playBg }}; color: {{ playFg }}; border-color: {{ playBd }}">%(playicon)s<span>{{ playLabel }}</span></button>
<button type="button" class="mb-chip" data-tour="next" onClick="{{ next }}" aria-label="Next step">%(nexticon)s</button>
<button type="button" class="mb-chip" data-tour="restart" onClick="{{ restart }}">Restart</button>
<div class="mb-rangew ar-scrub" data-tour="scrub"><div class="mb-track"></div><input class="mb-range" type="range" min="0" max="{{ scrubMax }}" step="10" value="{{ scrubV }}" onChange="{{ scrub }}" aria-label="Position in the step"></div>
<div class="mb-segs" role="group" aria-label="Speed" data-tour="speed" style="margin-top: 0"><sc-for list="{{ speeds }}" as="v" hint-placeholder-count="3">%(speedchip)s</sc-for></div>
<span class="ar-time">{{ timeLabel }}</span>
</div>
<div class="ar-steps" role="group" aria-label="Steps of the animation" data-tour="steps"><sc-for list="{{ phases }}" as="q" hint-placeholder-count="8"><button type="button" class="ar-step" aria-label="{{ q.aria }}" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="background: {{ q.bg }}; color: {{ q.fg }}; border-color: {{ q.bd }}"><span class="ar-stepn">{{ q.n }}</span><span>{{ q.title }}</span></button></sc-for></div>
<div class="ar-cap" aria-live="polite" data-tour="caption">
<p class="mb-kicker">Step {{ stepNo }} of {{ stepOf }}</p>
<p class="ar-caph">{{ stepTitle }}</p>
<sc-for list="{{ caption }}" as="c" hint-placeholder-count="2"><p class="mb-dl">{{ c.label }}</p><sc-if value="{{ c.mono }}" hint-placeholder-val="{{ false }}"><p class="mb-dp ar-capm">%(capm)s</p></sc-if><sc-if value="{{ c.plainp }}" hint-placeholder-val="{{ true }}"><p class="mb-dp">%(cap)s</p></sc-if></sc-for>
</div>
<p class="mb-draft">The drawing and its timing are illustrative: nothing in it is computed from data. Its routes follow the training loop of the code: which batches enter, where each term attaches, where its gradient reaches.</p>
</section>
<aside class="glass ar-right" aria-label="Inspector" data-tour="inspector">
<p class="mb-kicker">Inspector &#183; {{ insKind }}</p>
<h2 class="mb-h2">%(institle)s</h2>
<sc-if value="{{ hasUnit }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">Unit: {{ insUnit }}</p></sc-if>
<sc-for list="{{ insSecs }}" as="x" hint-placeholder-count="3"><p class="mb-dl">{{ x.label }}</p><p class="mb-dp">%(insx)s</p></sc-for>
<p class="mb-dl">In this arm</p>
<div class="mb-list" data-tour="list"><sc-for list="{{ list }}" as="it" hint-placeholder-count="3"><button type="button" class="mb-item" aria-pressed="{{ it.on }}" onClick="{{ it.pick }}" style="background: {{ it.bg }}"><span class="mb-itn">%(itlabel)s</span><span class="mb-its">{{ it.kind }}</span><span class="mb-itp"><sc-if value="{{ it.hasValue }}" hint-placeholder-val="{{ false }}">%(itval)s</sc-if></span></button></sc-for></div>
<sc-if value="{{ hasDefaultsNote }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">{{ defaultsNote }}</p></sc-if>
<sc-if value="{{ synOn }}" hint-placeholder-val="{{ false }}"><div class="ar-syn"><p class="mb-kicker">{{ synTitle }}</p><sc-for list="{{ synFacts }}" as="f" hint-placeholder-count="7"><p class="mb-dl">{{ f.k }}</p><p class="mb-dp">%(synf)s</p></sc-for><p class="mb-draft">Read from the synthetic project's configuration and the code that builds its data.</p></div></sc-if>
<p class="mb-draft">Explanations come from the shared texts; select an item to open its explanation.</p>
</aside>
</div>
<section class="glass ar-strip" aria-label="What differs between the arms" data-tour="strip">
<p class="mb-kicker">What differs</p>
<table class="ar-tab"><thead><tr data-tour="strip-heads"><th></th><sc-for list="{{ heads }}" as="h" hint-placeholder-count="3"><th><button type="button" class="ar-head" aria-pressed="{{ h.on }}" onClick="{{ h.pick }}" style="background: {{ h.bg }}; color: {{ h.fg }}; border-color: {{ h.bd }}"><span>{{ h.label }}</span><span class="ar-heads">{{ h.summary }}</span></button></th></sc-for></tr></thead>
<tbody><sc-for list="{{ strip }}" as="r" hint-placeholder-count="6"><tr><td class="ar-rowk">{{ r.k }}</td><sc-for list="{{ r.cells }}" as="cl" hint-placeholder-count="3"><td style="background: {{ cl.bg }}">%(cell)s</td></sc-for></tr></sc-for></tbody></table>
</section>
</div>""" % dict(
    mark=MARK, armchip=chipbtn('a', 'mb-chip'), srcchip=chipbtn('d', 'mb-chip'), coachstep=seg('coachStepS', 'g5'), coachtext=seg('coachTextS', 'g6'), synf=seg('f.textS', 'g7'), layerchip=chipbtn('l', 'mb-chip'), speedchip=chipbtn('v'),
    backicon=icon('back', 14), previcon=icon('prev'), nexticon=icon('next'), playicon=icon('play'),
    capm=seg('c.textS'), cap=seg('c.textS', 'g2'), institle=seg('insTitleS'), insx=seg('x.textS'),
    itlabel=seg('it.labelS'), itval=seg('it.valueS', 'g3'), cell=seg('cl.textS', 'g4'))

# ---- the logic, with its inlined sources
logic = read(HERE + 'arms_logic.js')
story = read(HERE + 'arms_story.js')
story = story[story.index('function armsStory() {'):story.index('if (typeof module')].rstrip()
rt = read(SHARED + 'explain_rt.js')
rt = rt[rt.index('function explainFor('):rt.index('if (typeof module')].rstrip()
db_path = TEXTS if os.path.exists(TEXTS) else SHARED + 'explain_stub.json'
DB = json.load(open(db_path, encoding='utf8'))
NAMES = json.load(open(SHARED + 'names.json', encoding='utf8'))
if 'names' not in DB:            # explain_rt.js fills @A1@ tokens from DB.names; a file without the key gets names.json's
    DB['names'] = dict(NAMES['arms'])
names = {'arms': NAMES['arms'], 'arm_summary': NAMES['arm_summary'], 'presets': {'synth': NAMES['presets']['synth']}}
TOURS = json.load(open('/home/claude/work/proto/tours/arms.tours.json', encoding='utf8'))
trt = read(SHARED + 'tour_rt.js')
trt = trt[trt.index('function tourList('):trt.index('if (typeof module')].rstrip()
for tok, val in (('/*STORY*/', story), ('/*EXPLAIN_RT*/', rt), ('/*EXPLAIN_DB*/', json.dumps(DB, ensure_ascii=False)),
                 ('/*NAMES*/', json.dumps(names, ensure_ascii=False)), ('/*PALS*/', json.dumps(PALS)),
                 ('/*TOURS*/', json.dumps(TOURS, ensure_ascii=False)), ('/*TOUR_RT*/', trt)):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "arm": {"editor": "enum", "options": ["A1", "A2", "A5"], "default": "A1"},
         "$preview": {"width": 1440, "height": 1100}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Training arms: one step of the joint model</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
%s
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>
%s
</script>
</body>
</html>
""" % (CSS, MARKUP, json.dumps(PROPS, separators=(',', ':')), logic)
assert "'" not in json.dumps(PROPS)
out = OUT + '/Arms.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; texts from', os.path.basename(db_path))
