"""Generates project/Builder.dc.html: the model builder (D-195, D-199) as a canvas frame.
The 3-D engine (engine_*.js) and the architecture port (arch.js) are inlined into the component class; Three.js r187 is
loaded from the canvas asset uploaded on 2026-11-28.  Usage: python3 gen_builder.py <out_dir>"""
import json
import os
import re
import sys

HERE = '/home/claude/work/builder/'
THREE_URL = '/_blob/17c0a0dc284869b7baed0a48de8ee9ee'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
SHARED = '/home/claude/work/proto/shared/'
# the explanations' texts (D-202): an optional second argument, else texts/explain.json if it exists, else the stub
if len(sys.argv) > 2:
    EXPLAIN = sys.argv[2]
elif os.path.exists('/home/claude/work/proto/texts/explain.json'):
    EXPLAIN = '/home/claude/work/proto/texts/explain.json'
else:
    EXPLAIN = SHARED + 'explain_stub.json'


def read(name):
    return open(HERE + name, encoding='utf8').read()


arch = read('arch.js')
arch = arch[arch.index('function builderArch(hp) {'):arch.index('if (typeof module')].rstrip()
engine = '\n'.join(read(f) for f in ('engine_1_core.js', 'engine_2_parts.js', 'engine_3_model.js', 'engine_4_loop.js'))
space = read('space.js')
space = space[space.index('function builderSpace() {'):space.index('if (typeof module')].rstrip()
space_methods = read('frame_space.js').replace('/*SPACE*/', space)
rt = open(SHARED + 'explain_rt.js', encoding='utf8').read()
rt = rt[rt.index('function explainFor('):rt.index('if (typeof module')].rstrip()
xdb = json.dumps(json.load(open(EXPLAIN, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
names = json.dumps(json.load(open(SHARED + 'names.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
for t in (xdb, names):
    assert '{{' not in t and '</' not in t and '\u2028' not in t, 'a text cannot be inlined'
logic = read('frame_logic.js').replace('/*ARCH*/', arch).replace('/*ENGINE*/', engine).replace('/*SPACEMETHODS*/', space_methods)
logic = logic.replace('/*EXPLAIN_RT*/', rt).replace('/*EXPLAIN_DB*/', xdb).replace('/*NAMES*/', names)
TOURS_PATH = '/home/claude/work/proto/tours/builder.tours.json'
trt = open(SHARED + 'tour_rt.js', encoding='utf8').read()
trt = trt[trt.index('function tourList('):trt.index('if (typeof module')].rstrip()
tours = json.dumps(json.load(open(TOURS_PATH, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
assert '{{' not in tours and '</' not in tours, 'the tours cannot be inlined'
logic = logic.replace('/*TOUR_RT*/', trt).replace('/*TOURS*/', tours)
for tok in ('/*EXPLAIN_RT*/', '/*EXPLAIN_DB*/', '/*NAMES*/', '/*TOUR_RT*/', '/*TOURS*/'):
    assert tok not in logic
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
.mb{position:relative;width:100%%;height:100vh;min-height:720px;background:var(--ground);color:var(--ink);font-family:Lato,system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s}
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
.mb-item{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:center;text-align:left;width:100%%;border:0;background:transparent;border-radius:10px;padding:8px 10px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;transition:background .2s}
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
.mb-view{left:0;right:0;top:0;bottom:0}
.mb-tmenu{position:fixed;top:12px;right:12px}
.mb{height:auto;min-height:0;overflow:visible;display:flex;flex-direction:column}
.mb-top{position:relative;top:auto;left:auto;right:auto;padding:12px;order:0;box-sizing:border-box}
.mb-stage{position:relative;height:64vh;min-height:420px;order:1}
.mb-hud{position:relative;left:auto;right:auto;bottom:auto;margin:12px;order:2;min-height:0}
.mb-right{position:relative;top:auto;right:auto;bottom:auto;width:auto;margin:0 12px 12px;order:3}
.mb-left{position:relative;top:auto;left:auto;bottom:auto;width:auto;margin:0 12px 12px;order:4}
}
@media (prefers-reduced-motion:reduce){.mb-ring{transition:none}.mb-coach,.mb-tmenu{animation:none}.mb-ctl,.mb-tip{animation:none}.mb-sech svg{transition:none}}""" % (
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


def ibtn(v):
    """The "i" button of a parameter (D-202): 38 px target; selects the parameter, the inspector explains it."""
    pre = v + '.' if v else ''
    return ('<button type="button" class="mb-i" aria-label="{{ %sexAria }}" onClick="{{ %sex }}"><span class="mb-ib" aria-hidden="true">i</span></button>'
            % (pre, pre))


def chip(label_html, pressed, on, bg, fg, bd, tour):
    return ('<button type="button" class="mb-chip" data-tour="%s" aria-pressed="{{ %s }}" onClick="{{ %s }}" style="background: {{ %s }}; '
            'color: {{ %s }}; border-color: {{ %s }}">%s</button>' % (tour, pressed, on, bg, fg, bd, label_html))

# --- the search's space (D-200): tabs, the left panel, the configuration card, the HUD.  Built by token replacement,
# not % formatting, so percent signs and braces stay literal.
TABS = """<div class="mb-tabs" role="tablist" aria-label="What the builder sets">
<button type="button" role="tab" class="mb-tab" data-tour="tab-model" aria-selected="{{ tabModel }}" onClick="{{ toModel }}" style="box-shadow: inset 0 -2px 0 {{ tmLine }}">One model</button>
<button type="button" role="tab" class="mb-tab" data-tour="tab-space" aria-selected="{{ tabSpace }}" onClick="{{ toSpace }}" style="box-shadow: inset 0 -2px 0 {{ tsLine }}">The search&#8217;s space</button>
</div>"""
CHIPBTN = ('<button type="button" class="mb-seg" aria-pressed="{{ @V@.on }}" onClick="{{ @V@.pick }}" style="background: {{ @V@.bg }}; '
           'color: {{ @V@.fg }}; border-color: {{ @V@.bd }}">{{ @V@.label }}</button>')
SPANEL = """<sc-if value="{{ tabSpace }}" hint-placeholder-val="{{ false }}">
<sc-if value="{{ spSumOn }}" hint-placeholder-val="{{ false }}">
<p class="mb-kicker">The search&#8217;s space</p>
<sc-if value="{{ spLoaded }}" hint-placeholder-val="{{ false }}"><p class="mb-note mb-loaded">This model is loaded: it can be inspected, not changed. The search&#8217;s space is set when a training is set up.</p></sc-if>
<sc-if value="{{ spGuidedPick }}" hint-placeholder-val="{{ false }}">
<p class="mb-note">Choose where the search starts and which arms it searches; the rest is summarised below. Each value has its explanation.</p>
<div data-tour="sp-presets"><p class="mb-dl">Start from</p>
<div class="mb-segs" role="group" aria-label="Start from"><sc-for list="{{ spPresets }}" as="pq" hint-placeholder-count="4">@CHIPP@</sc-for></div>
<p class="mb-ctlnote">{{ spPresetNote }}</p></div>
<div data-tour="sp-searches"><div class="mb-dlr"><p class="mb-dl">Searches</p>@ICAMP@</div>
<div class="mb-segs" role="group" aria-label="Searches"><sc-for list="{{ spCamps }}" as="cq" hint-placeholder-count="3">@CHIPC@</sc-for></div>
<p class="mb-ctlnote">{{ spCampNote }}</p></div>
</sc-if>
<div class="mb-nums" data-tour="sp-summary"><sc-for list="{{ spSum }}" as="r" hint-placeholder-count="5"><div class="mb-numr"><span class="mb-numk">{{ r.k }}</span><span class="mb-ctlr"><span class="mb-numv">{{ r.v }}</span>@IR@</span></div></sc-for></div>
<p class="mb-ctlnote">{{ spSumNote }}</p>
</sc-if>
<sc-if value="{{ spFull }}" hint-placeholder-val="{{ true }}">
<p class="mb-kicker">The search&#8217;s space</p>
<sc-if value="{{ spEdit }}" hint-placeholder-val="{{ true }}"><p class="mb-note">Each axis is searched over a range or held at one value. The thin grey line under a slider is the code&#8217;s range. The block for the configuration, and its checks, are on the right.</p></sc-if>
<sc-if value="{{ spRO }}" hint-placeholder-val="{{ false }}"><p class="mb-note">The encoder&#8217;s and the flow&#8217;s axes can be changed here: searched or held, their ranges and the suggestions. The other blocks, the anchors and the GP&#8217;s budget are read only in this layer; open &#8220;Expert&#8221; to change them.</p></sc-if>
<div data-tour="sp-presets"><p class="mb-dl">Start from</p>
<div class="mb-segs" role="group" aria-label="Start from"><sc-for list="{{ spPresets }}" as="pq" hint-placeholder-count="4">@CHIPP@</sc-for></div>
<p class="mb-ctlnote">{{ spPresetNote }}</p></div>
<div data-tour="sp-searches"><div class="mb-dlr"><p class="mb-dl">Searches</p>@ICAMP@</div>
<div class="mb-segs" role="group" aria-label="Searches"><sc-for list="{{ spCamps }}" as="cq" hint-placeholder-count="6">@CHIPC@</sc-for></div>
<p class="mb-ctlnote">{{ spCampNote }}</p></div>
<div data-tour="sp-anchors"><p class="mb-dl">Shape anchors</p>
<div class="mb-anchors"><sc-for list="{{ spAnchors }}" as="aq" hint-placeholder-count="3"><div class="mb-anc"><div class="mb-anch"><span>{{ aq.label }}</span>@IA@</div><sc-if value="{{ anchorEdit }}" hint-placeholder-val="{{ true }}"><input class="mb-num" type="number" min="1" step="1" value="{{ aq.v }}" onChange="{{ aq.set }}" aria-label="{{ aq.label }}"></sc-if><sc-if value="{{ anchorRO }}" hint-placeholder-val="{{ false }}"><span class="mb-ancv">{{ aq.v }}</span></sc-if></div></sc-for></div>
<p class="mb-ctlnote">{{ spAnchorNote }}</p></div>
<div data-tour="sp-blocks">
<sc-for list="{{ spBlocks }}" as="b" hint-placeholder-count="5">
<section class="mb-sec" data-tour="{{ b.tour }}">
<button type="button" class="mb-sech" aria-expanded="{{ b.open }}" onClick="{{ b.toggle }}">@CHEVB@<span class="mb-sect">{{ b.title }}</span><span class="mb-secs">{{ b.count }}</span></button>
<sc-if value="{{ b.open }}" hint-placeholder-val="{{ true }}">
<sc-for list="{{ b.axes }}" as="x" hint-placeholder-count="4">
<div class="mb-ax" data-tour="{{ x.tour }}">
<div class="mb-ctlh"><span class="mb-ctln">@XLABEL@</span><span class="mb-ctlr"><span class="mb-ctlv">{{ x.shown }}</span>@IX@</span></div>
<p class="mb-axst">{{ x.status }}</p>
<sc-if value="{{ x.isSwitch }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">{{ x.switchNote }}</p></sc-if>
<sc-if value="{{ x.pinnedNote }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">Every search you chose holds it, because its term is off there: nothing to set.</p></sc-if>
<sc-if value="{{ x.editOn }}" hint-placeholder-val="{{ true }}">
<div class="mb-segs" role="group" aria-label="{{ x.plain }}: searched or held"><button type="button" class="mb-seg" aria-pressed="{{ x.sOn }}" onClick="{{ x.toSearch }}" style="background: {{ x.sBg }}; color: {{ x.sFg }}; border-color: {{ x.sBd }}">Searched</button><button type="button" class="mb-seg" aria-pressed="{{ x.hOn }}" onClick="{{ x.toHold }}" style="background: {{ x.hBg }}; color: {{ x.hFg }}; border-color: {{ x.hBd }}">Held</button>@ISO@</div>
<sc-if value="{{ x.dualOn }}" hint-placeholder-val="{{ true }}"><div class="mb-dual"><div class="mb-track"></div><div class="mb-codeb" style="left: {{ x.codeL }}%; width: {{ x.codeW }}%"></div><div class="mb-band" style="left: {{ x.bandL }}%; width: {{ x.bandW }}%"></div><input class="mb-r2" type="range" min="{{ x.min }}" max="{{ x.max }}" step="{{ x.step }}" value="{{ x.uLo }}" onChange="{{ x.setLo }}" aria-label="{{ x.plain }}: lower end"><input class="mb-r2" type="range" min="{{ x.min }}" max="{{ x.max }}" step="{{ x.step }}" value="{{ x.uHi }}" onChange="{{ x.setHi }}" aria-label="{{ x.plain }}: upper end"></div></sc-if>
<sc-if value="{{ x.singleOn }}" hint-placeholder-val="{{ false }}"><div class="mb-rangew"><div class="mb-track"></div><div class="mb-codeb" style="left: {{ x.codeL }}%; width: {{ x.codeW }}%"></div><input class="mb-range" type="range" min="{{ x.min }}" max="{{ x.max }}" step="{{ x.step }}" value="{{ x.uV }}" onChange="{{ x.setV }}" aria-label="{{ x.plain }}: held value"></div></sc-if>
<sc-if value="{{ x.levelsOn }}" hint-placeholder-val="{{ false }}"><div class="mb-segs" role="group" aria-label="{{ x.plain }}: levels"><sc-for list="{{ x.levels }}" as="l" hint-placeholder-count="2">@CHIPL@</sc-for></div></sc-if>
<sc-if value="{{ x.hasProb }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ x.probs }}" as="pr" hint-placeholder-count="1"><p class="mb-prob" style="color: {{ pr.col }}">{{ pr.text }}</p></sc-for></sc-if>
<sc-if value="{{ x.hasSugg }}" hint-placeholder-val="{{ false }}"><div class="mb-sugg"><sc-for list="{{ x.sugg }}" as="g3" hint-placeholder-count="1"><button type="button" class="mb-sg" onClick="{{ g3.apply }}"><span class="mb-sgh"><span class="mb-sgk">{{ g3.kind }}</span><span class="mb-sgl">{{ g3.label }}</span></span><span class="mb-sgw">{{ g3.why }}</span></button></sc-for></div></sc-if>
</sc-if>
<sc-if value="{{ x.roOn }}" hint-placeholder-val="{{ false }}">
<sc-if value="{{ x.roSoOn }}" hint-placeholder-val="{{ false }}"><div class="mb-ror"><span class="mb-rot">{{ x.roMode }}</span>@ISO@</div></sc-if>
<sc-if value="{{ x.roNum }}" hint-placeholder-val="{{ false }}"><div class="mb-rangew mb-rov" aria-hidden="true"><div class="mb-track"></div><div class="mb-codeb" style="left: {{ x.codeL }}%; width: {{ x.codeW }}%"></div><div class="mb-band mb-roband" style="left: {{ x.bandL }}%; width: {{ x.bandW }}%"></div></div></sc-if>
<sc-if value="{{ x.roCat }}" hint-placeholder-val="{{ false }}"><div class="mb-segs"><sc-for list="{{ x.levels }}" as="l" hint-placeholder-count="2">@SPANL@</sc-for></div></sc-if>
<sc-if value="{{ x.hasProb }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ x.probs }}" as="pr" hint-placeholder-count="1"><p class="mb-prob" style="color: {{ pr.col }}">{{ pr.text }}</p></sc-for></sc-if>
</sc-if>
<sc-if value="{{ x.hasMap }}" hint-placeholder-val="{{ false }}">
<div class="mb-map" data-tour="sp-map" role="group" aria-label="Encoder parameters over depth and width multiplier">
<sc-for list="{{ mapRows }}" as="row" hint-placeholder-count="6"><div class="mb-maprow"><span class="mb-mapy">{{ row.d }}</span><sc-for list="{{ row.cells }}" as="cl" hint-placeholder-count="25"><button type="button" class="mb-cell" aria-label="{{ cl.aria }}" onClick="{{ cl.pick }}" style="background: {{ cl.bg }}; box-shadow: {{ cl.ring }}; opacity: {{ cl.op }}; cursor: {{ cl.cur }}"><sc-if value="{{ cl.dot }}" hint-placeholder-val="{{ false }}"><span class="mb-celld" style="background: {{ cl.dotC }}"></span></sc-if></button></sc-for></div></sc-for>
<div class="mb-mapx"><span>&#215;1.2</span><span>multiplier</span><span>&#215;3.6</span></div>
</div>
<p class="mb-ctlnote">{{ mapNote }}</p>
</sc-if>
</div>
</sc-for>
</sc-if>
</section>
</sc-for>
</div>
<p class="mb-dl">Fixed by the plan, outside the space</p>
<div class="mb-nums" data-tour="sp-fixed"><sc-for list="{{ spFixed }}" as="f" hint-placeholder-count="8"><div class="mb-numr"><span class="mb-numk">{{ f.k }}</span><span class="mb-ctlr"><span class="mb-numv">{{ f.v }}</span>@IF@</span></div></sc-for></div>
<div data-tour="sp-gp"><p class="mb-dl">The GP&#8217;s budget</p>
<sc-for list="{{ gpItems }}" as="gq" hint-placeholder-count="3"><div class="mb-ctl"><div class="mb-ctlh"><span class="mb-ctln">{{ gq.name }}</span><span class="mb-ctlr"><span class="mb-ctlv">{{ gq.shown }}</span>@IG@</span></div><sc-if value="{{ gpEdit }}" hint-placeholder-val="{{ true }}"><div class="mb-rangew"><div class="mb-track"></div><input class="mb-range" type="range" id="{{ gq.id }}" min="{{ gq.min }}" max="{{ gq.max }}" step="{{ gq.step }}" value="{{ gq.v }}" onChange="{{ gq.set }}" aria-label="{{ gq.name }}"></div></sc-if></div></sc-for>
<p class="mb-ctlnote">{{ gpNote }}</p>
<sc-if value="{{ gpEdit }}" hint-placeholder-val="{{ true }}"><div class="mb-rfoot"><button type="button" class="mb-chip" onClick="{{ gpSugg }}">{{ gpSuggLabel }}</button></div></sc-if></div>
</sc-if>
</sc-if>"""
SCARD = """<sc-if value="{{ tabSpace }}" hint-placeholder-val="{{ false }}"><sc-if value="{{ spFull }}" hint-placeholder-val="{{ true }}">
<div class="mb-card" data-tour="cfg">
<p class="mb-kicker">The configuration</p>
<p class="mb-valid" style="color: {{ cfgValidCol }}">{{ cfgValidText }}</p>
<sc-for list="{{ cfgProbs }}" as="pr" hint-placeholder-count="1"><p class="mb-prob" style="color: {{ pr.col }}">{{ pr.text }}</p></sc-for>
<div class="mb-nums"><sc-for list="{{ cfgNums }}" as="r" hint-placeholder-count="6"><div class="mb-numr"><span class="mb-numk">@NK@</span><span class="mb-numv">@NV@</span></div></sc-for></div>
<sc-if value="{{ cfgJsonOn }}" hint-placeholder-val="{{ true }}">
<p class="mb-dl">The search keys, for the project&#8217;s configuration</p>
<pre class="mb-pre" data-tour="cfg-json">{{ cfgJson }}</pre>
<p class="mb-ctlnote">{{ cfgMergeNote }}</p>
<div class="mb-rfoot"><button type="button" class="mb-chip" data-tour="cfg-copy" onClick="{{ copyCfg }}">{{ copyLabel }}</button></div>
</sc-if>
<sc-if value="{{ spAuthorOn }}" hint-placeholder-val="{{ false }}">
<p class="mb-dl">What a shared model fixes</p>
<div class="mb-nums" data-tour="cfg-author"><sc-for list="{{ spAuthor }}" as="w" hint-placeholder-count="8"><div class="mb-numr"><span class="mb-numk">{{ w.k }}</span><span class="mb-ctlr"><span class="mb-autht">@WT@</span>@IW@</span></div></sc-for></div>
</sc-if>
<p class="mb-draft">Checked here with the rules of hpc/pipeline/config.py and hpc/joint/stage4/joint_space.py, ported to this page and compared with the code. Below: the part of the drawing you opened.</p>
</div>
</sc-if></sc-if>"""

SHUD = """<sc-if value="{{ tabSpace }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ hudSpace }}" as="h" hint-placeholder-count="3"><div class="mb-hb"><p class="mb-hk">{{ h.k }}</p><p class="mb-hm">{{ h.v }}</p></div></sc-for><sc-if value="{{ hasHudProb }}" hint-placeholder-val="{{ false }}"><span class="mb-hprob">{{ hudProb }}</span></sc-if></sc-if>"""
SPANQ = '<span class="mb-seg mb-ro" style="background: {{ @V@.bg }}; color: {{ @V@.fg }}; border-color: {{ @V@.bd }}">{{ @V@.label }}</span>'
SPANEL = (SPANEL.replace('@CHIPQ@', CHIPBTN.replace('@V@', 'q')).replace('@CHIPL@', CHIPBTN.replace('@V@', 'l'))
          .replace('@SPANQ@', SPANQ.replace('@V@', 'q')).replace('@SPANL@', SPANQ.replace('@V@', 'l'))
          .replace('@CHIPP@', CHIPBTN.replace('@V@', 'pq')).replace('@CHIPC@', CHIPBTN.replace('@V@', 'cq'))
          .replace('@IR@', ibtn('r')).replace('@ICAMP@', ibtn('spCampI')).replace('@IA@', ibtn('aq')).replace('@IG@', ibtn('gq')).replace('@IX@', ibtn('x'))
          .replace('@ISO@', ibtn('x.so')).replace('@IF@', ibtn('f'))
          .replace('@CHEVB@', CHEV.replace('sec.chev', 'b.chev')).replace('@XLABEL@', seg('x.labelS')))
SCARD = SCARD.replace('@NK@', seg('r.k', 'g1')).replace('@NV@', seg('r.v', 'g2')).replace('@WT@', seg('w.tS', 'g4')).replace('@IW@', ibtn('w'))
for piece in (TABS, SPANEL, SCARD, SHUD):
    assert '@' not in piece.replace('aria-label', ''), 'a token was left'
SPACE_CSS = """sc-if,sc-for{display:contents}
.mb-tabs{display:flex;gap:4px;margin:-6px -4px 12px;border-bottom:1px solid var(--hair)}
.mb-tab{flex:1;background:none;border:0;color:var(--ink);font:inherit;font-size:13px;font-weight:600;padding:10px 6px;min-height:42px;cursor:pointer;transition:box-shadow .3s,color .3s}
.mb-tab[aria-selected="false"]{color:var(--muted)}
.mb-ax{padding:10px 2px 12px;border-top:1px dashed var(--hair);animation:mbIn .4s ease both}
.mb-axst{margin:2px 0 0;font-size:11.5px;color:var(--muted);font-family:@MONO@}
.mb-dual{position:relative;height:30px;margin-top:6px}
.mb-r2{-webkit-appearance:none;appearance:none;position:absolute;left:0;top:0;z-index:1;width:100%;height:30px;margin:0;background:transparent;pointer-events:none}
.mb-r2::-webkit-slider-runnable-track{height:30px;background:transparent}
.mb-r2::-moz-range-track{height:4px;background:transparent}
.mb-r2::-webkit-slider-thumb{-webkit-appearance:none;pointer-events:auto;width:18px;height:18px;margin-top:6px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent),0 2px 8px rgba(0,0,0,.25);cursor:pointer;transition:transform .15s}
.mb-r2::-webkit-slider-thumb:hover{transform:scale(1.15)}
.mb-r2::-moz-range-thumb{pointer-events:auto;width:13px;height:13px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent);cursor:pointer}
.mb-r2:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.mb-codeb{position:absolute;top:21px;height:2px;border-radius:1px;background:var(--muted);opacity:.55}
.mb-anchors{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.mb-anc{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}
.mb-num{width:100%;box-sizing:border-box;min-height:36px;border:1px solid var(--hair2);border-radius:9px;background:transparent;color:var(--ink);font-family:@MONO@;font-size:13px;padding:0 10px}
.mb-num:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.mb-sugg{display:flex;flex-direction:column;gap:5px;margin-top:8px}
.mb-sg{display:flex;flex-direction:column;gap:2px;text-align:left;width:100%;border:1px dashed var(--hair2);background:transparent;color:var(--ink);font:inherit;border-radius:10px;padding:7px 10px;cursor:pointer;transition:border-color .2s,background .2s}
.mb-sg:hover{border-color:var(--accent);background:var(--sel)}
.mb-sgh{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.mb-sgk{font-size:10.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--accent)}
.mb-sgl{font-family:@MONO@;font-size:12px}
.mb-sgw{font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-prob{margin:6px 0 0;font-size:11.5px;line-height:1.45}
.mb-map{margin-top:10px;display:flex;flex-direction:column;gap:1px}
.mb-maprow{display:flex;align-items:center;gap:1px}
.mb-mapy{width:12px;flex:none;margin-right:5px;font-size:10px;color:var(--muted);font-family:@MONO@;text-align:right}
.mb-cell{flex:1 1 0;min-width:0;height:14px;padding:0;border:0;border-radius:2px;display:grid;place-items:center;transition:opacity .25s,box-shadow .25s}
.mb-celld{width:4px;height:4px;border-radius:50%}
.mb-mapx{display:flex;justify-content:space-between;margin:4px 0 0 17px;font-size:10px;color:var(--muted);font-family:@MONO@}
.mb-card{padding:0 0 16px;margin-bottom:16px;border-bottom:1px solid var(--hair)}
.mb-valid{margin:0 0 4px;font-size:13.5px;font-weight:600;line-height:1.45}
.mb-pre{margin:6px 0 0;padding:10px 12px;border-radius:10px;background:var(--sel);font-family:@MONO@;font-size:11.5px;line-height:1.5;white-space:pre;overflow:auto;max-height:340px;color:var(--ink)}
.mb-ctlr{display:inline-flex;align-items:center;gap:2px;min-width:0}
.mb-i{flex:none;width:38px;height:38px;margin:-9px -9px -9px -2px;padding:0;border:0;border-radius:50%;background:transparent;color:var(--muted);display:inline-grid;place-items:center;cursor:pointer;transition:color .2s}
.mb-i:hover{color:var(--accent)}
.mb-ib{width:17px;height:17px;border-radius:50%;border:1px solid currentColor;display:grid;place-items:center;font-size:11px;font-weight:600;font-style:italic;font-family:Georgia,serif;line-height:1}
.mb-dlr{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:4px}
.mb-dlr .mb-dl{margin:9px 0 3px}
.mb-anch{display:flex;align-items:center;justify-content:space-between;gap:2px;min-height:30px}
.mb-ancv{font-family:@MONO@;font-size:13px;color:var(--ink);padding:6px 0}
.mb-ro{display:inline-flex;align-items:center;cursor:default}
.mb-ror{display:flex;align-items:center;justify-content:space-between;margin-top:6px}
.mb-rot{font-size:12.5px;color:var(--ink)}
.mb-roband{min-width:3px}
.mb-autht{font-size:12px;line-height:1.4;text-align:right}
.mb-exh{display:flex;align-items:center;justify-content:space-between;gap:10px}
.mb-exu{font-size:14px;font-weight:500;color:var(--muted)}
a.mb-chip{text-decoration:none}
.mb-view{position:absolute;left:348px;right:388px;top:86px;bottom:112px;pointer-events:none}
.mb-ring{position:absolute;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:12px;box-shadow:0 0 0 4px var(--sel),0 0 22px var(--accent);transition:left .25s,top .25s,width .25s,height .25s}
.mb-coach{position:absolute;z-index:9;width:340px;max-width:calc(100% - 28px);padding:14px 16px 12px;box-sizing:border-box;animation:mbIn .25s ease both}
.mb-coachh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.mb-coacht{margin:0 0 2px;font-size:15px;font-weight:600;line-height:1.3}
.mb-wait{margin:8px 0 0;font-size:12px;color:var(--accent);font-weight:600}
.mb-coachb{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.mb-tmenu{position:absolute;z-index:9;top:86px;right:14px;width:400px;max-width:calc(100% - 28px);max-height:calc(100% - 120px);overflow-y:auto;padding:14px 16px;box-sizing:border-box;animation:mbIn .25s ease both}
.mb-titem{display:flex;flex-direction:column;gap:3px;text-align:left;width:100%;border:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;border-radius:12px;padding:10px 12px;margin-top:6px;cursor:pointer;min-height:42px}
.mb-titem:hover{border-color:var(--accent);background:var(--sel)}
.mb-titn{font-size:13.5px;font-weight:600}
.mb-tits{font-size:12px;color:var(--muted);line-height:1.4}
.mb-loaded{color:var(--ink);padding:9px 11px;border-radius:10px;background:var(--sel)}
.mb-hprob{display:inline-flex;align-items:center;border:1px solid var(--flag);color:var(--flag);border-radius:11px;padding:0 14px;min-height:38px;font-size:13px;font-weight:600}
""".replace('@MONO@', MONO)
CSS = CSS.replace('@media (max-width:1100px){', SPACE_CSS + '@media (max-width:1100px){', 1)
CSS = CSS.replace('.mb-ctl,.mb-tip{animation:none}', '.mb-ctl,.mb-tip,.mb-ax{animation:none}', 1)
assert 'sc-if,sc-for{display:contents}' in CSS and '.mb-ctl,.mb-tip,.mb-ax{animation:none}' in CSS


MARKUP = """<div class="mb pal-{{ pal }}" ref="{{ setRoot }}">
<div class="mb-stage">
<div class="mb-view" data-tour="drawing" aria-hidden="true"></div>
<canvas ref="{{ setCanvas }}" class="mb-canvas" role="img" aria-label="Three-dimensional drawing of the joint model: the window, the encoder's stem and stages, the head, the embedding on its sphere, the flow's transforms and the posterior. Drag to turn, scroll to zoom, click a part to open it, click empty space to go up."></canvas>
<sc-if value="{{ hasErr }}" hint-placeholder-val="{{ false }}"><p class="mb-err">{{ err }}</p></sc-if>
<sc-if value="{{ tipOn }}" hint-placeholder-val="{{ false }}"><div class="mb-tip" style="left: {{ tipX }}px; top: {{ tipY }}px">%(tip)s</div></sc-if>
</div>
<header class="mb-top">
<div class="glass mb-brand">
<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">%(mark)s</svg>
<div><p class="mb-h1">Architecture</p><p class="mb-sub">The joint DSN and NPE &#183; {{ layerSub }}</p></div>
</div>
<nav class="glass mb-crumbs" data-tour="crumbs" aria-label="Where you are in the model">
<sc-for list="{{ crumbs }}" as="c" hint-placeholder-count="2"><span class="mb-sep" aria-hidden="true" style="display: {{ c.sep }}">/</span><button type="button" class="mb-crumb" onClick="{{ c.go }}" style="font-weight: {{ c.weight }}">%(crumb)s</button></sc-for>
</nav>
<div class="mb-grow"></div>
<div class="glass mb-tools" role="group" aria-label="Purpose" data-tour="purpose"><sc-for list="{{ purposes }}" as="pu" hint-placeholder-count="2"><button type="button" class="mb-chip" aria-pressed="{{ pu.on }}" onClick="{{ pu.pick }}" style="background: {{ pu.bg }}; color: {{ pu.fg }}; border-color: {{ pu.bd }}">{{ pu.label }}</button></sc-for></div>
<div class="glass mb-tools" role="group" aria-label="Layer of use" data-tour="layers"><sc-for list="{{ layers }}" as="ly" hint-placeholder-count="4"><button type="button" class="mb-chip" aria-pressed="{{ ly.on }}" onClick="{{ ly.pick }}" style="background: {{ ly.bg }}; color: {{ ly.fg }}; border-color: {{ ly.bd }}">{{ ly.label }}</button></sc-for></div>
<div class="glass mb-tools"><button type="button" class="mb-chip" data-tour="tutorials" aria-expanded="{{ tourMenuOn }}" onClick="{{ tourMenu }}">Tutorials</button></div>
<nav class="glass mb-tools" aria-label="Other windows" data-tour="links"><a class="mb-chip" href="Arms.dc.html">The three arms</a><a class="mb-chip" href="Preprocess.dc.html">Preprocessing</a></nav>
<div class="glass mb-tools" role="toolbar" aria-label="View" data-tour="view-tools">
%(chips)s
<button type="button" class="mb-chip" onClick="{{ reset }}">Reset view</button>
</div>
<div class="glass mb-pals" role="group" aria-label="Palette" data-tour="palettes">
<sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="mb-dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for>
</div>
</header>
<aside class="glass mb-left" aria-label="The model's hyper-parameters and the search's space">
%(tabs)s
<sc-if value="{{ tabModel }}" hint-placeholder-val="{{ true }}">
<p class="mb-kicker">Hyper-parameters</p>
<p class="mb-note">The band on a slider is the search&#8217;s range (JointSpaceSpec). Every change rebuilds the drawing.</p>
<sc-for list="{{ sections }}" as="sec" hint-placeholder-count="3">
<section class="mb-sec" data-tour="{{ sec.tour }}">
<button type="button" class="mb-sech" aria-expanded="{{ sec.open }}" onClick="{{ sec.toggle }}">%(chev)s<span class="mb-sect">{{ sec.title }}</span><span class="mb-secs">%(secsub)s</span></button>
<sc-if value="{{ sec.open }}" hint-placeholder-val="{{ true }}">
<sc-for list="{{ sec.items }}" as="c" hint-placeholder-count="4">
<div class="mb-ctl">
<div class="mb-ctlh"><span class="mb-ctln">%(cname)s</span><span class="mb-ctlr"><span class="mb-ctlv">{{ c.shownAll }}</span>%(ic)s</span></div>
<sc-if value="{{ c.editRange }}" hint-placeholder-val="{{ true }}"><div class="mb-rangew"><div class="mb-track"></div><sc-if value="{{ c.bandOn }}" hint-placeholder-val="{{ true }}"><div class="mb-band" style="left: {{ c.bandL }}%%; width: {{ c.bandW }}%%"></div></sc-if><input class="mb-range" type="range" id="{{ c.id }}" min="{{ c.min }}" max="{{ c.max }}" step="{{ c.step }}" value="{{ c.v }}" onChange="{{ c.set }}" aria-label="{{ c.plain }}"></div></sc-if>
<sc-if value="{{ c.editSeg }}" hint-placeholder-val="{{ false }}"><div class="mb-segs" role="group" aria-label="{{ c.plain }}"><sc-for list="{{ c.opts }}" as="o" hint-placeholder-count="2"><button type="button" class="mb-seg" aria-pressed="{{ o.on }}" onClick="{{ o.pick }}" style="background: {{ o.bg }}; color: {{ o.fg }}; border-color: {{ o.bd }}">{{ o.label }}</button></sc-for></div></sc-if>
<sc-if value="{{ c.hasGt }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">%(gt)s</p></sc-if>
<sc-if value="{{ c.hasNote }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ c.note }}</p></sc-if>
</div>
</sc-for>
</sc-if>
</section>
</sc-for>
</sc-if>
%(spanel)s
</aside>
<aside class="glass mb-right" aria-label="Inspector" data-tour="inspector">
<sc-if value="{{ exOn }}" hint-placeholder-val="{{ false }}">
<div class="mb-card" role="region" aria-label="This setting" data-tour="excard">
<div class="mb-exh"><p class="mb-kicker">This setting</p><button type="button" class="mb-chip" onClick="{{ exClose }}" aria-label="Close the explanation">Close</button></div>
<h2 class="mb-h2">%(exname)s<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><span class="mb-exu"> &#183; {{ exUnit }}</span></sc-if></h2>
<sc-for list="{{ exSecs }}" as="xs" hint-placeholder-count="4"><p class="mb-dl">{{ xs.label }}</p><p class="mb-dp">%(extext)s</p></sc-for>
</div>
</sc-if>
%(scard)s
<p class="mb-kicker">Inspector</p>
<h2 class="mb-h2">%(title)s</h2>
<p class="mb-dl">What it is</p>
<p class="mb-dp">%(what)s</p>
<sc-if value="{{ hasHere }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">In this model</p><p class="mb-dp">%(here)s</p></sc-if>
<sc-if value="{{ hasWhy }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Why it is there</p><p class="mb-dp">%(why)s</p></sc-if>
<sc-if value="{{ showNums }}" hint-placeholder-val="{{ true }}"><div class="mb-nums"><sc-for list="{{ nums }}" as="r" hint-placeholder-count="4"><div class="mb-numr"><span class="mb-numk">%(nk)s</span><span class="mb-numv">%(nv)s</span></div></sc-for></div></sc-if>
<sc-if value="{{ hasOps }}" hint-placeholder-val="{{ false }}"><p class="mb-dl">Operations, in order</p><div class="mb-list"><sc-for list="{{ ops }}" as="o" hint-placeholder-count="4"><button type="button" class="mb-item" aria-pressed="{{ o.on }}" onClick="{{ o.go }}" style="background: {{ o.bg }}"><span class="mb-itn">{{ o.name }}</span><span class="mb-its">%(osub)s</span><span class="mb-itp">{{ o.params }}</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasKids }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Open</p><div class="mb-list"><sc-for list="{{ kids }}" as="k" hint-placeholder-count="4"><button type="button" class="mb-item" onClick="{{ k.go }}"><span class="mb-itn">%(kt)s</span><span class="mb-itp">%(arrow)s</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasNotes }}" hint-placeholder-val="{{ false }}"><div class="mb-notes"><sc-for list="{{ notes }}" as="n" hint-placeholder-count="1"><p class="mb-notep"><span class="mb-noteb" style="color: {{ n.col }}">{{ n.mark }}</span> {{ n.text }}</p></sc-for></div></sc-if>
<sc-if value="{{ canUp }}" hint-placeholder-val="{{ false }}"><div class="mb-rfoot"><button type="button" class="mb-chip" data-tour="up" onClick="{{ up }}">Up one level</button></div></sc-if>
<p class="mb-draft">Descriptions are drafts written from the code (hpc/dsn/backbone.py, hpc/joint/stage2/joint_model.py, sbi and zuko). The drawing shows the architecture; its cell values, trace and particles are illustrative and computed from nothing.</p>
</aside>
<footer class="glass mb-hud" aria-label="Live numbers" data-tour="hud">
<sc-if value="{{ tabModel }}" hint-placeholder-val="{{ true }}">
<div class="mb-hb"><p class="mb-hk">Parameters per member</p><p class="mb-hv">{{ hudTot }}</p><p class="mb-hs">encoder {{ hudEnc }} &#183; flow {{ hudFlow }}</p></div>
<div class="mb-hb"><p class="mb-hk">All {{ hudM }} members</p><p class="mb-hv">{{ hudAll }}</p><p class="mb-hs">equal-weight mixture</p></div>
<div class="mb-hb mb-hwide"><p class="mb-hk">Length through the encoder</p><p class="mb-hm">{{ hudLen }}</p><p class="mb-hs">receptive field {{ hudRf }} bins</p></div>
<sc-if value="{{ hasWarn }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-warn" onClick="{{ showWarn }}">{{ hudWarn }}</button></sc-if>
</sc-if>
%(shud)s
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="mb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourMenuOn }}" hint-placeholder-val="{{ false }}"><div class="glass mb-tmenu" role="dialog" aria-label="Tutorials">
<div class="mb-coachh"><p class="mb-kicker">Tutorials</p><button type="button" class="mb-chip" onClick="{{ tourMenu }}">Close</button></div>
<p class="mb-note">{{ tourData }}</p>
<sc-for list="{{ tourItems }}" as="ti" hint-placeholder-count="8"><button type="button" class="mb-titem" onClick="{{ ti.pick }}"><span class="mb-titn">{{ ti.title }}</span><span class="mb-tits">{{ ti.about }}</span><span class="mb-tits">{{ ti.minutes }} &#183; {{ ti.steps }}</span></button></sc-for>
</div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="glass mb-coach" ref="{{ setCard }}" role="dialog" aria-label="Tutorial step" style="left: {{ cardX }}px; top: {{ cardY }}px">
<div class="mb-coachh"><p class="mb-kicker">{{ tvTitle }}</p><p class="mb-kicker">Step {{ tvCount }}</p></div>
<p class="mb-coacht">{{ tvStepTitle }}</p>
<p class="mb-dp">%(tvtext)s</p>
<sc-if value="{{ tvWaiting }}" hint-placeholder-val="{{ true }}"><p class="mb-wait">Waiting for you</p></sc-if>
<div class="mb-coachb">
<sc-if value="{{ tvHasAction }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ tvDo }}">Do it for me</button></sc-if>
<sc-if value="{{ tvNotFirst }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ tvBack }}">Back</button></sc-if>
<button type="button" class="mb-chip" aria-disabled="{{ tvWaiting }}" onClick="{{ tvNext }}" style="opacity: {{ tvNextOp }}">{{ tvNextLabel }}</button>
<button type="button" class="mb-chip" onClick="{{ tvEnd }}">End</button>
</div>
</div></sc-if>
</div>""" % dict(
    tip=seg('tipS'), mark=MARK, crumb=seg('c.titleS'), chev=CHEV, secsub=seg('sec.subS'), cname=seg('c.nameS'),
    title=seg('titleS'), what=seg('whatS'), here=seg('hereS'), why=seg('whyS'), nk=seg('r.k', 'g1'), nv=seg('r.v', 'g2'),
    osub=seg('o.subS'), kt=seg('k.titleS'), arrow=ARROW, tabs=TABS, spanel=SPANEL, tvtext=seg('tvTextS', 'g8'), ic=ibtn('c'), gt=seg('c.gtS', 'g5'), exname=seg('exNameS', 'g6'), extext=seg('xs.textS', 'g7'), scard=SCARD, shud=SHUD,
    chips='\n'.join([chip(PLAY + '<span>{{ playLabel }}</span>', 'playing', 'play', 'cpBg', 'cpFg', 'cpBd', 'play'),
                     chip('Training objective', 'vLoss', 'tLoss', 'cvBg', 'cvFg', 'cvBd', 'chip-loss'),
                     chip('Search range', 'vRange', 'tRange', 'crBg', 'crFg', 'crBd', 'chip-range'),
                     chip('Ensemble', 'vGhosts', 'tGhosts', 'cgBg', 'cgFg', 'cgBd', 'chip-ghosts'),
                     chip('Labels', 'vLabels', 'tLabels', 'clBg', 'clFg', 'clBd', 'chip-labels')]))

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "purpose": {"editor": "enum", "options": ["setup", "loaded"], "default": "setup"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "expert"},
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
""" % (THREE_URL, CSS, MARKUP, json.dumps(PROPS, separators=(',', ':')), logic)
out = OUT + '/Builder.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
