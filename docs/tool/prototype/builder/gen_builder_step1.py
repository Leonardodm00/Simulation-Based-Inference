"""Generates project/Builder.dc.html: the model builder (D-195, D-199) as a canvas frame.
The 3-D engine (engine_*.js) and the architecture port (arch.js) are inlined into the component class; Three.js r187 is
loaded from the canvas asset uploaded on 2026-11-28.  Usage: python3 gen_builder.py <out_dir>"""
import json
import re
import sys

HERE = '/home/claude/work/builder/'
THREE_URL = '/_blob/17c0a0dc284869b7baed0a48de8ee9ee'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'


def read(name):
    return open(HERE + name, encoding='utf8').read()


arch = read('arch.js')
arch = arch[arch.index('function builderArch(hp) {'):arch.index('if (typeof module')].rstrip()
engine = '\n'.join(read(f) for f in ('engine_1_core.js', 'engine_2_parts.js', 'engine_3_model.js', 'engine_4_loop.js'))
space = read('space.js')
space = space[space.index('function builderSpace() {'):space.index('if (typeof module')].rstrip()
space_methods = read('frame_space.js').replace('/*SPACE*/', space)
logic = read('frame_logic.js').replace('/*ARCH*/', arch).replace('/*ENGINE*/', engine).replace('/*SPACEMETHODS*/', space_methods)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

PALS = {
    'forest': dict(ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#0F4454', muted='#47656E', accent='#0F4454',
                   on='#F5EFEA', flag='#A6461C', glass='rgba(251,248,245,.82)', hair='rgba(15,68,84,.10)',
                   hair2='rgba(15,68,84,.24)', sel='rgba(15,68,84,.08)', shadow='0 12px 40px rgba(15,68,84,.10)'),
    'teal': dict(ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#3F3838', muted='#5F5A57', accent='#1A6B67',
                 on='#FFFFFF', flag='#AE3F2C', glass='rgba(251,248,245,.82)', hair='rgba(63,56,56,.10)',
                 hair2='rgba(63,56,56,.24)', sel='rgba(26,107,103,.10)', shadow='0 12px 40px rgba(63,56,56,.10)'),
    'rose': dict(ground='#000000', surface='#121212', line='#2C2C2C', ink='#F4ECEC', muted='#BBAAC0', accent='#E9BCB9',
                 on='#000000', flag='#ED9E59', glass='rgba(14,14,14,.70)', hair='rgba(244,236,236,.09)',
                 hair2='rgba(244,236,236,.24)', sel='rgba(233,188,185,.12)', shadow='0 12px 48px rgba(0,0,0,.55)'),
    'olive': dict(ground='#000000', surface='#121212', line='#2C2C2C', ink='#ECE9E2', muted='#BDB7AB', accent='#8A9A5B',
                  on='#000000', flag='#E27D60', glass='rgba(14,14,14,.70)', hair='rgba(236,233,226,.09)',
                  hair2='rgba(236,233,226,.24)', sel='rgba(138,154,91,.16)', shadow='0 12px 48px rgba(0,0,0,.55)'),
}
pal_css = '\n'.join('.pal-%s{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;--flag:%s;'
                    '--glass:%s;--hair:%s;--hair2:%s;--sel:%s;--shadow:%s}' % (k, v['ground'], v['surface'], v['line'],
                    v['ink'], v['muted'], v['accent'], v['on'], v['flag'], v['glass'], v['hair'], v['hair2'], v['sel'], v['shadow'])
                    for k, v in PALS.items())
MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = """body{margin:0}
a{color:var(--accent)}a:hover{color:var(--ink)}
%s
.mb{position:relative;width:100%%;height:100vh;min-height:720px;background:var(--ground);color:var(--ink);font-family:Inter,system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s}
.mb-stage{position:absolute;inset:0}
.mb-canvas{position:absolute;inset:0;width:100%%;height:100%%;display:block;touch-action:none;cursor:grab;outline:none}
.glass{background:var(--glass);backdrop-filter:blur(18px) saturate(1.25);-webkit-backdrop-filter:blur(18px) saturate(1.25);border:1px solid var(--hair);box-shadow:var(--shadow);border-radius:16px}
.mb-top{position:absolute;top:14px;left:14px;right:14px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;pointer-events:none;z-index:3}
.mb-top>*{pointer-events:auto}
.mb-brand{display:flex;align-items:center;gap:12px;padding:9px 16px 9px 12px}
.mb-h1{margin:0;font-size:15px;font-weight:600;letter-spacing:-.01em}
.mb-sub{margin:0;font-size:12px;color:var(--muted)}
.mb-crumbs{display:flex;align-items:center;gap:2px;padding:5px 8px;min-height:40px;flex-wrap:wrap}
.mb-crumb{background:none;border:0;color:var(--ink);font:inherit;font-size:13px;padding:6px 8px;border-radius:9px;cursor:pointer;min-height:32px}
.mb-crumb:hover{background:var(--sel)}
.mb-sep{color:var(--muted);font-size:12px;padding:0 1px}
.mb-grow{flex:1}
.mb-tools{display:flex;gap:6px;padding:6px;flex-wrap:wrap}
.mb-chip{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--hair2);background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:500;padding:0 13px;min-height:38px;border-radius:11px;cursor:pointer;transition:background .25s,color .25s,border-color .25s}
.mb-chip:hover{border-color:var(--accent)}
.mb-pals{display:flex;gap:4px;padding:6px}
.mb-dot{width:38px;height:38px;border-radius:50%%;border:1px solid var(--hair2);cursor:pointer;display:grid;place-items:center;padding:0;transition:box-shadow .25s}
.mb-dot>span{width:13px;height:13px;border-radius:50%%}
.mb-left{position:absolute;top:86px;left:14px;bottom:112px;width:320px;overflow-y:auto;padding:16px 16px 8px;box-sizing:border-box;z-index:2}
.mb-right{position:absolute;top:86px;right:14px;bottom:112px;width:360px;overflow-y:auto;padding:18px 18px 14px;box-sizing:border-box;z-index:2}
.mb-hud{position:absolute;left:348px;right:388px;bottom:14px;min-height:84px;display:flex;align-items:center;gap:28px;padding:12px 22px;flex-wrap:wrap;box-sizing:border-box;z-index:2}
.mb-kicker{margin:0 0 4px;font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-note{margin:0 0 10px;font-size:12px;color:var(--muted);line-height:1.45}
.mb-sec{border-top:1px solid var(--hair);padding:2px 0}
.mb-sech{display:flex;align-items:center;gap:9px;width:100%%;background:none;border:0;color:var(--ink);font:inherit;padding:10px 2px;cursor:pointer;min-height:42px;text-align:left}
.mb-sech svg{transition:transform .3s ease;flex:none}
.mb-sect{font-size:14px;font-weight:600}
.mb-secs{font-size:13px;color:var(--muted);font-family:%s}
.mb-ctl{padding:7px 2px 10px;animation:mbIn .4s ease both}
.mb-ctlh{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.mb-ctln{font-size:13px}
.mb-ctlv{font-family:%s;font-size:12.5px;color:var(--accent);font-weight:500}
.mb-ctlnote{margin:4px 0 0;font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-rangew{position:relative;height:30px;margin-top:2px}
.mb-track{position:absolute;left:0;right:0;top:13px;height:4px;border-radius:2px;background:var(--hair2)}
.mb-band{position:absolute;top:13px;height:4px;border-radius:2px;background:var(--accent);opacity:.5}
.mb-range{-webkit-appearance:none;appearance:none;position:relative;z-index:1;width:100%%;height:30px;margin:0;background:transparent;cursor:pointer}
.mb-range::-webkit-slider-runnable-track{height:30px;background:transparent}
.mb-range::-moz-range-track{height:4px;background:transparent}
.mb-range::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;margin-top:6px;border-radius:50%%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent),0 2px 8px rgba(0,0,0,.25);transition:transform .15s}
.mb-range::-webkit-slider-thumb:hover{transform:scale(1.15)}
.mb-range::-moz-range-thumb{width:13px;height:13px;border-radius:50%%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent)}
.mb-range:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.mb-segs{display:flex;flex-wrap:wrap;gap:4px;margin-top:7px}
.mb-seg{border:1px solid var(--hair2);font:inherit;font-size:12.5px;padding:0 11px;min-height:34px;border-radius:9px;cursor:pointer;transition:background .25s,color .25s,border-color .25s}
.mb-h2{margin:2px 0 10px;font-size:21px;font-weight:600;letter-spacing:-.015em;line-height:1.25}
.mb-dl{margin:13px 0 3px;font-size:11px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.mb-dp{margin:0;font-size:13.5px;line-height:1.55}
.mb-nums{margin-top:14px;border-top:1px solid var(--hair)}
.mb-numr{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid var(--hair);font-size:12.5px}
.mb-numk{color:var(--muted)}
.mb-numv{font-family:%s;text-align:right}
.mb-list{display:flex;flex-direction:column;gap:2px}
.mb-item{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:center;text-align:left;width:100%%;border:0;border-radius:10px;padding:8px 10px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;transition:background .2s}
.mb-item:hover{background:var(--sel)}
.mb-itn{font-size:13px;font-weight:500}
.mb-its{grid-column:1/2;font-size:11.5px;color:var(--muted);font-family:%s}
.mb-itp{grid-column:2/3;grid-row:1/3;font-size:12px;font-family:%s;color:var(--accent)}
.mb-notes{margin-top:14px;display:flex;flex-direction:column;gap:8px}
.mb-notep{margin:0;font-size:12.5px;line-height:1.5;padding:10px 12px;border-radius:10px;background:var(--sel)}
.mb-noteb{font-weight:600}
.mb-rfoot{margin-top:16px;display:flex;gap:8px}
.mb-draft{margin:12px 0 0;font-size:11px;line-height:1.45;color:var(--muted)}
.mb-hb{display:flex;flex-direction:column;gap:1px;min-width:0}
.mb-hk{margin:0;font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-hv{margin:0;font-size:25px;font-weight:600;letter-spacing:-.02em;font-family:%s;color:var(--accent)}
.mb-hm{margin:0;font-size:14px;font-family:%s}
.mb-hs{margin:0;font-size:11.5px;color:var(--muted)}
.mb-hwide{flex:1}
.mb-warn{border:1px solid var(--flag);color:var(--flag);background:transparent;font:inherit;font-size:13px;font-weight:600;padding:0 14px;min-height:38px;border-radius:11px;cursor:pointer}
.mb-tip{position:absolute;z-index:4;pointer-events:none;padding:7px 11px;border-radius:10px;background:var(--glass);border:1px solid var(--hair2);font-size:12.5px;font-weight:500;white-space:nowrap;backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);box-shadow:var(--shadow);animation:mbIn .18s ease both}
.mb-err{position:absolute;left:50%%;top:50%%;transform:translate(-50%%,-50%%);margin:0;padding:14px 18px;border-radius:12px;background:var(--glass);border:1px solid var(--flag);color:var(--flag);font-size:14px;z-index:5}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@keyframes mbIn{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.mb-left::-webkit-scrollbar,.mb-right::-webkit-scrollbar{width:8px}
.mb-left::-webkit-scrollbar-thumb,.mb-right::-webkit-scrollbar-thumb{background:var(--hair2);border-radius:4px}
@media (max-width:1100px){
.mb{height:auto;min-height:0;overflow:visible;display:flex;flex-direction:column}
.mb-top{position:relative;top:auto;left:auto;right:auto;padding:12px;order:0;box-sizing:border-box}
.mb-stage{position:relative;height:64vh;min-height:420px;order:1}
.mb-hud{position:relative;left:auto;right:auto;bottom:auto;margin:12px;order:2;min-height:0}
.mb-right{position:relative;top:auto;right:auto;bottom:auto;width:auto;margin:0 12px 12px;order:3}
.mb-left{position:relative;top:auto;left:auto;bottom:auto;width:auto;margin:0 12px 12px;order:4}
}
@media (prefers-reduced-motion:reduce){.mb-ctl,.mb-tip{animation:none}.mb-sech svg{transition:none}}""" % (
    pal_css, MONO, MONO, MONO, MONO, MONO, MONO, MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


CHEV = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" style="transform: {{ sec.chev }}"><path d="M5 3l4 4-4 4" '
        'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>')
ARROW = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M3 7h8M8 4l3 3-3 3" fill="none" '
         'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg>')
PLAY = ('<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 2l7 4-7 4z" fill="currentColor"></path></svg>')
MARK = ''.join('<circle cx="%g" cy="%g" r="%g" fill="%s"></circle>' % (4 + 9 * (i % 3), 4 + 9 * (i // 3), 2.1 if i % 4 else 2.7,
               'var(--accent)' if i in (0, 4, 8) else 'var(--muted)') for i in range(9))


def chip(label_html, pressed, on, bg, fg, bd):
    return ('<button type="button" class="mb-chip" aria-pressed="{{ %s }}" onClick="{{ %s }}" style="background: {{ %s }}; '
            'color: {{ %s }}; border-color: {{ %s }}">%s</button>' % (pressed, on, bg, fg, bd, label_html))


MARKUP = """<div class="mb pal-{{ pal }}">
<div class="mb-stage">
<canvas ref="{{ setCanvas }}" class="mb-canvas" role="img" aria-label="Three-dimensional drawing of the joint model: the window, the encoder's stem and stages, the head, the embedding on its sphere, the flow's transforms and the posterior. Drag to turn, scroll to zoom, click a part to open it, click empty space to go up."></canvas>
<sc-if value="{{ hasErr }}" hint-placeholder-val="{{ false }}"><p class="mb-err">{{ err }}</p></sc-if>
<sc-if value="{{ tipOn }}" hint-placeholder-val="{{ false }}"><div class="mb-tip" style="left: {{ tipX }}px; top: {{ tipY }}px">%(tip)s</div></sc-if>
</div>
<header class="mb-top">
<div class="glass mb-brand">
<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">%(mark)s</svg>
<div><p class="mb-h1">Architecture</p><p class="mb-sub">The joint DSN and NPE &#183; expert layer</p></div>
</div>
<nav class="glass mb-crumbs" aria-label="Where you are in the model">
<sc-for list="{{ crumbs }}" as="c" hint-placeholder-count="2"><span class="mb-sep" aria-hidden="true" style="display: {{ c.sep }}">/</span><button type="button" class="mb-crumb" onClick="{{ c.go }}" style="font-weight: {{ c.weight }}">%(crumb)s</button></sc-for>
</nav>
<div class="mb-grow"></div>
<div class="glass mb-tools" role="toolbar" aria-label="View">
%(chips)s
<button type="button" class="mb-chip" onClick="{{ reset }}">Reset view</button>
</div>
<div class="glass mb-pals" role="group" aria-label="Palette">
<sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="mb-dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for>
</div>
</header>
<aside class="glass mb-left" aria-label="Hyper-parameters">
<p class="mb-kicker">Hyper-parameters</p>
<p class="mb-note">The band on a slider is the search&#8217;s range (JointSpaceSpec). Every change rebuilds the drawing.</p>
<sc-for list="{{ sections }}" as="sec" hint-placeholder-count="3">
<section class="mb-sec">
<button type="button" class="mb-sech" aria-expanded="{{ sec.open }}" onClick="{{ sec.toggle }}">%(chev)s<span class="mb-sect">{{ sec.title }}</span><span class="mb-secs">%(secsub)s</span></button>
<sc-if value="{{ sec.open }}" hint-placeholder-val="{{ true }}">
<sc-for list="{{ sec.items }}" as="c" hint-placeholder-count="4">
<div class="mb-ctl">
<div class="mb-ctlh"><span class="mb-ctln">%(cname)s</span><span class="mb-ctlv">{{ c.shown }}</span></div>
<sc-if value="{{ c.isRange }}" hint-placeholder-val="{{ true }}"><div class="mb-rangew"><div class="mb-track"></div><sc-if value="{{ c.bandOn }}" hint-placeholder-val="{{ true }}"><div class="mb-band" style="left: {{ c.bandL }}%%; width: {{ c.bandW }}%%"></div></sc-if><input class="mb-range" type="range" id="{{ c.id }}" min="{{ c.min }}" max="{{ c.max }}" step="{{ c.step }}" value="{{ c.v }}" onChange="{{ c.set }}" aria-label="{{ c.plain }}"></div></sc-if>
<sc-if value="{{ c.isSeg }}" hint-placeholder-val="{{ false }}"><div class="mb-segs" role="group" aria-label="{{ c.plain }}"><sc-for list="{{ c.opts }}" as="o" hint-placeholder-count="2"><button type="button" class="mb-seg" aria-pressed="{{ o.on }}" onClick="{{ o.pick }}" style="background: {{ o.bg }}; color: {{ o.fg }}; border-color: {{ o.bd }}">{{ o.label }}</button></sc-for></div></sc-if>
<sc-if value="{{ c.hasNote }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ c.note }}</p></sc-if>
</div>
</sc-for>
</sc-if>
</section>
</sc-for>
</aside>
<aside class="glass mb-right" aria-label="Inspector">
<p class="mb-kicker">Inspector</p>
<h2 class="mb-h2">%(title)s</h2>
<p class="mb-dl">What it is</p>
<p class="mb-dp">%(what)s</p>
<sc-if value="{{ hasHere }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">In this model</p><p class="mb-dp">%(here)s</p></sc-if>
<sc-if value="{{ hasWhy }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Why it is there</p><p class="mb-dp">%(why)s</p></sc-if>
<div class="mb-nums"><sc-for list="{{ nums }}" as="r" hint-placeholder-count="4"><div class="mb-numr"><span class="mb-numk">%(nk)s</span><span class="mb-numv">%(nv)s</span></div></sc-for></div>
<sc-if value="{{ hasOps }}" hint-placeholder-val="{{ false }}"><p class="mb-dl">Operations, in order</p><div class="mb-list"><sc-for list="{{ ops }}" as="o" hint-placeholder-count="4"><button type="button" class="mb-item" aria-pressed="{{ o.on }}" onClick="{{ o.go }}" style="background: {{ o.bg }}"><span class="mb-itn">{{ o.name }}</span><span class="mb-its">%(osub)s</span><span class="mb-itp">{{ o.params }}</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasKids }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Open</p><div class="mb-list"><sc-for list="{{ kids }}" as="k" hint-placeholder-count="4"><button type="button" class="mb-item" onClick="{{ k.go }}"><span class="mb-itn">%(kt)s</span><span class="mb-itp">%(arrow)s</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasNotes }}" hint-placeholder-val="{{ false }}"><div class="mb-notes"><sc-for list="{{ notes }}" as="n" hint-placeholder-count="1"><p class="mb-notep"><span class="mb-noteb" style="color: {{ n.col }}">{{ n.mark }}</span> {{ n.text }}</p></sc-for></div></sc-if>
<sc-if value="{{ canUp }}" hint-placeholder-val="{{ false }}"><div class="mb-rfoot"><button type="button" class="mb-chip" onClick="{{ up }}">Up one level</button></div></sc-if>
<p class="mb-draft">Descriptions are drafts written from the code (hpc/dsn/backbone.py, hpc/joint/stage2/joint_model.py, sbi and zuko). The drawing shows the architecture; its cell values, trace and particles are illustrative and computed from nothing.</p>
</aside>
<footer class="glass mb-hud" aria-label="Live numbers">
<div class="mb-hb"><p class="mb-hk">Parameters per member</p><p class="mb-hv">{{ hudTot }}</p><p class="mb-hs">encoder {{ hudEnc }} &#183; flow {{ hudFlow }}</p></div>
<div class="mb-hb"><p class="mb-hk">All {{ hudM }} members</p><p class="mb-hv">{{ hudAll }}</p><p class="mb-hs">equal-weight mixture</p></div>
<div class="mb-hb mb-hwide"><p class="mb-hk">Length through the encoder</p><p class="mb-hm">{{ hudLen }}</p><p class="mb-hs">receptive field {{ hudRf }} bins</p></div>
<sc-if value="{{ hasWarn }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-warn" onClick="{{ showWarn }}">{{ hudWarn }}</button></sc-if>
</footer>
</div>""" % dict(
    tip=seg('tipS'), mark=MARK, crumb=seg('c.titleS'), chev=CHEV, secsub=seg('sec.subS'), cname=seg('c.nameS'),
    title=seg('titleS'), what=seg('whatS'), here=seg('hereS'), why=seg('whyS'), nk=seg('r.k', 'g1'), nv=seg('r.v', 'g2'),
    osub=seg('o.subS'), kt=seg('k.titleS'), arrow=ARROW,
    chips='\n'.join([chip(PLAY + '<span>{{ playLabel }}</span>', 'playing', 'play', 'cpBg', 'cpFg', 'cpBd'),
                     chip('Training objective', 'vLoss', 'tLoss', 'cvBg', 'cvFg', 'cvBd'),
                     chip('Search range', 'vRange', 'tRange', 'crBg', 'crFg', 'crBd'),
                     chip('Ensemble', 'vGhosts', 'tGhosts', 'cgBg', 'cgFg', 'cgBd'),
                     chip('Labels', 'vLabels', 'tLabels', 'clBg', 'clFg', 'clBd')]))

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Model builder: the joint DSN and NPE in 3-D</title>
<script src="./support.js"></script>
<script src="%s"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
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
""" % (THREE_URL, CSS, MARKUP, json.dumps(PROPS, separators=(',', ':')), logic)
out = OUT + '/Builder.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
