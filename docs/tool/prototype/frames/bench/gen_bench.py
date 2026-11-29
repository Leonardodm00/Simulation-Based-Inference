"""Generates project/PrepBench.dc.html: the preprocessing WORKBENCH, a minimal working screen (the viewer's look:
flat, quiet, the four palettes of viewer_mock/gen2.py PALETTES, Inter and JetBrains Mono, 1-px lines, 4-px radii,
44-px targets). The transforms are ../prep/prep_core.js (read and inlined, not forked) with bench_core.js on top;
the drawing bench_draw.js; the explanations, tours, names and the waiting mark from ../shared.
Usage: python3 gen_bench.py [out_dir] [explain.json]"""
import json
import os
import sys

HERE = '/home/claude/work/proto/bench/'
PREP = '/home/claude/work/proto/prep/'
SHARED = '/home/claude/work/proto/shared/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
if len(sys.argv) > 2:
    EXPLAIN = sys.argv[2]
elif os.path.isfile('/home/claude/work/proto/texts/explain.json'):
    EXPLAIN = '/home/claude/work/proto/texts/explain.json'
else:
    EXPLAIN = SHARED + 'explain_stub.json'
TOURS = '/home/claude/work/proto/tours/bench.tours.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


# viewer_mock/gen2.py PALETTES (snapshot of 2026-11-29), the viewer's four palettes
PALS = {
    'forest': dict(label='Forest', ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#0F4454', muted='#47656E', accent='#0F4454', on_accent='#F5EFEA', flag='#A6461C'),
    'teal': dict(label='Teal', ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#3F3838', muted='#5F5A57', accent='#1A6B67', on_accent='#FFFFFF', flag='#AE3F2C'),
    'rose': dict(label='Rose', ground='#000000', surface='#121212', line='#2C2C2C', ink='#F4ECEC', muted='#BBAAC0', accent='#E9BCB9', on_accent='#000000', flag='#ED9E59'),
    'olive': dict(label='Olive', ground='#000000', surface='#121212', line='#2C2C2C', ink='#ECE9E2', muted='#BDB7AB', accent='#8A9A5B', on_accent='#000000', flag='#E27D60'),
}
xdb = json.dumps(json.load(open(EXPLAIN, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
names = json.dumps(json.load(open(SHARED + 'names.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
tours = json.dumps(json.load(open(TOURS, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
logic = read(HERE + 'bench_logic.js')
for tok, val in (('/*PREP_CORE*/', body(read(PREP + 'prep_core.js'), 'function prepCore() {')),
                 ('/*BENCH_CORE*/', body(read(HERE + 'bench_core.js'), 'function benchCore(P) {')),
                 ('/*BENCH_DRAW*/', body(read(HERE + 'bench_draw.js'), 'function benchDraw() {')),
                 ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
                 ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
                 ('/*EXPLAIN_DB*/', xdb), ('/*NAMES*/', names), ('/*PALS*/', json.dumps(PALS, separators=(',', ':'))),
                 ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')), ('/*TOURS*/', tours)):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

pal_css = '\n'.join('.pal-%s{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;--flag:%s}'
                    % (k, v['ground'], v['surface'], v['line'], v['ink'], v['muted'], v['accent'], v['on_accent'], v['flag']) for k, v in PALS.items())
MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = """body{margin:0}
a{color:var(--accent)}a:hover{color:var(--ink)}
@PALS@
sc-if,sc-for{display:contents}
.wb{position:relative;min-height:100vh;display:flex;flex-direction:column;background:var(--ground);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:14px;-webkit-font-smoothing:antialiased;transition:background-color .4s ease,color .4s ease}
.wb-top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 22px;padding:6px 24px;border-bottom:1px solid var(--line)}
.wb-brand{font-size:15px;font-weight:600;letter-spacing:.01em}
.wb-sub{font-size:13px;color:var(--muted)}
.wb-grow{flex-grow:1}
.wb-tabs{display:flex;gap:20px}
.wb-tab{min-height:44px;padding:0 2px;font:inherit;font-size:14px;background:transparent;border:none;cursor:pointer;transition:color .3s ease,border-color .3s ease}
.wb-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.wb-btn{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 14px;font:inherit;font-size:13px;font-weight:500;border-radius:4px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none;box-sizing:border-box;transition:background-color .2s ease,border-color .2s ease}
.wb-btn:hover{border-color:var(--accent)}
.wb-btn[aria-pressed="true"]{border-color:var(--accent)}
.wb-btn[disabled]{opacity:.45;cursor:default}
.wb-sm{min-height:38px;min-width:38px;padding:0 10px;font-size:12.5px;justify-content:center}
.wb-pri{background:var(--accent);color:var(--on-accent);border-color:var(--accent)}
.wb-sw{width:44px;height:44px;padding:0;border:none;background:transparent;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.wb-sw>span{width:18px;height:18px;border-radius:50%;transition:box-shadow .25s ease}
.wb-body{flex:1;display:flex;min-height:0;align-items:stretch}
.wb-side{flex:none;border-right:1px solid var(--line);display:flex;transition:width .35s cubic-bezier(.2,.7,.2,1)}
.wb-side-r{border-right:none;border-left:1px solid var(--line)}
.wb-pane{width:286px;padding:14px 16px 20px;box-sizing:border-box;overflow-y:auto;max-height:calc(100vh - 58px)}
.wb-side-r .wb-pane{width:318px}
.wb-handle{flex:none;width:28px;min-height:44px;border:none;background:transparent;color:var(--muted);font:inherit;font-size:16px;cursor:pointer;display:flex;align-items:flex-start;justify-content:center;padding-top:12px}
.wb-handle:hover{color:var(--ink);background:var(--line)}
.wb-centre{flex:1;min-width:0;padding:12px 20px 16px;display:flex;flex-direction:column;gap:10px}
.wb-lab{margin:14px 0 6px;font-size:12px;font-weight:500;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);display:flex;align-items:center;justify-content:space-between;gap:6px}
.wb-lab:first-child{margin-top:0}
.wb-mono{font-family:@MONO@;font-size:12px}
.wb-mut{color:var(--muted);font-size:12px}
.wb-tag{display:inline-block;font-size:11px;padding:1px 6px;border:1px solid var(--line);border-radius:4px;color:var(--muted);white-space:nowrap}
.wb-tagp{border-color:var(--flag);color:var(--flag)}
.wb-i{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 13px Georgia,serif;cursor:pointer;padding:0}
.wb-i[aria-pressed="true"]{border-color:var(--accent);color:var(--accent)}
.wb-list{display:flex;flex-direction:column;border-top:1px solid var(--line)}
.wb-rec{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:40px;padding:0 8px;border:none;border-bottom:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;font-size:13px;cursor:pointer;text-align:left}
.wb-ov{display:block;width:100%;height:46px;cursor:pointer;border:1px solid var(--line);border-radius:4px;box-sizing:border-box}
.wb-ov:focus-visible,.wb-btn:focus-visible,.wb-tab:focus-visible,.wb-i:focus-visible,.wb-rec:focus-visible,.wb-sw:focus-visible,.wb-handle:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wb-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px}
.wb-h{font-size:15px;font-weight:600}
.wb-view{border:1px solid var(--line);border-radius:4px;padding:6px 10px 8px;background:var(--surface)}
.wb-vh{display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;min-height:38px}
.wb-vt{font-size:13px;font-weight:600}
.wb-stat{display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--muted)}
.wb-stat b{font-family:@MONO@;font-weight:400;color:var(--ink)}
.wb-cw{position:relative;width:100%}
.wb-cv{display:block;width:100%}
.wb-wait{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);font-size:12px;color:var(--ink);background:var(--surface);padding:2px 8px;border-radius:4px;white-space:nowrap}
.wb-math{margin:4px 0 0;font-family:@MONO@;font-size:12px;line-height:1.5;color:var(--ink)}
.wb-code{margin:2px 0 0;font-family:@MONO@;font-size:11px;color:var(--muted)}
.wb-grp{border-top:1px solid var(--line);padding:6px 0 4px}
.wb-gt{font-size:12px;font-weight:500;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:6px 0 2px}
.wb-it{padding:4px 6px 6px;border-radius:4px}
.wb-ih{display:flex;align-items:center;gap:8px;min-height:38px}
.wb-in{flex:1;min-width:0;font-size:13px}
.wb-iv{font-family:@MONO@;font-size:12.5px;color:var(--accent);text-align:right}
.wb-range{width:100%;accent-color:var(--accent);min-height:30px;margin:0}
.wb-ex{border:1px solid var(--accent);border-radius:4px;padding:10px 12px;margin-bottom:10px}
.wb-dl{margin:10px 0 2px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.wb-dp{margin:0;font-size:13px;line-height:1.5}
.wb-foot{border-top:1px solid var(--line);padding:10px 24px 14px;display:flex;flex-direction:column;gap:8px}
.wb-st{font-size:14px;font-weight:600}
.wb-checks{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:8px 18px}
.wb-cls{border:1px solid var(--line);border-radius:4px;padding:6px 10px}
.wb-cls-p{border-style:dashed}
.wb-crow{display:grid;grid-template-columns:20px minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr) auto;align-items:center;gap:6px;min-height:38px;font-size:12.5px}
.wb-pre{margin:0;padding:10px 12px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:11.5px;line-height:1.5;white-space:pre;overflow:auto;max-height:300px}
.wb-prob{margin:0;font-size:12px;color:var(--flag)}
.wb-ring{position:fixed;z-index:6;pointer-events:none;border:2px solid var(--accent);border-radius:6px;transition:left .35s,top .35s,width .35s,height .35s}
.wb-coach{position:fixed;z-index:7;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
.wb-menu{position:absolute;z-index:6;top:58px;right:24px;width:420px;max-height:70vh;overflow-y:auto;padding:14px;box-sizing:border-box;background:var(--surface);border:1px solid var(--line);border-radius:4px}
.wb-mi{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:none;border-bottom:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;padding:8px 6px;min-height:44px;cursor:pointer}
sub,sup{font-size:.72em;line-height:0}
.wb-num{width:72px;min-height:38px;padding:0 6px;font:inherit;font-size:13px;color:var(--ink);background:transparent;border:1px solid var(--line);border-radius:4px}
.wb-work{flex:1;display:flex;flex-direction:column;min-height:0}
.wb-zoom{flex:1;padding:10px 20px 16px;display:flex;flex-direction:column;gap:8px}
.wb-zrow{display:flex;gap:16px;align-items:flex-start}
.wb-zmain{flex:1;min-width:0;display:flex;flex-direction:column;gap:8px}
.wb-zs{overflow-y:auto;border:1px solid var(--line);border-radius:4px;background:var(--surface)}
.wb-probe{flex:none;border:1px solid var(--line);border-radius:4px;padding:8px;background:var(--surface)}
.wb-drawer{flex:none;width:300px;max-height:calc(100vh - 140px);overflow-y:auto;border:1px solid var(--line);border-radius:4px;padding:10px 12px;background:var(--surface)}
.wb-still,.wb-still *{animation:none!important;transition:none!important}
@media (max-width:1100px){.wb-body{flex-direction:column}.wb-side,.wb-side-r{border:none;border-bottom:1px solid var(--line)}.wb-pane,.wb-side-r .wb-pane{width:auto;flex:1;max-height:none}.wb-top{padding:6px 12px}.wb-foot{padding:10px 12px}}
@media (prefers-reduced-motion:reduce){.wb,.wb *{transition:none!important}}""".replace('@PALS@', pal_css).replace('@MONO@', MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline (builder/gen_builder.py seg)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


def ibtn(v):
    """The "i" button of a value: only with the Explanations switch on."""
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-i" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def chips(lst, var='q', cls='wb-btn wb-sm'):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><button type="button" class="%s" aria-pressed="{{ %s.on }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}">{{ %s.label }}</button></sc-for>' % (lst, var, cls, var, var, var, var, var, var))


def crow(lst, var):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><div class="wb-crow" data-tour="{{ %s.tour }}">'
            '<span style="color: {{ %s.col }}; font-weight: 600">{{ %s.mark }}</span><span>%s</span><span class="wb-mono">{{ %s.mine }}</span>'
            '<span class="wb-mono wb-mut">bank {{ %s.bank }}</span><span class="wb-row"><span class="wb-mut">{{ %s.note }}</span>%s</span></div></sc-for>'
            % (lst, var, var, var, var, seg(var + '.label', var + 'g'), var, var, var, ibtn(var + '.info')))


ITEM = """<div class="wb-it" data-tour="{{ c.tour }}" style="background: {{ c.bgSel }}">
<div class="wb-ih"><span class="wb-in">@NAME@ <sc-if value="{{ c.proposed }}" hint-placeholder-val="{{ false }}"><span class="wb-tag wb-tagp">{{ c.propLabel }}</span></sc-if></span><span class="wb-iv">{{ c.shown }}</span>@I@</div>
<sc-if value="{{ c.showCode }}" hint-placeholder-val="{{ false }}"><p class="wb-code">{{ c.code }}</p></sc-if>
<sc-if value="{{ c.isSeg }}" hint-placeholder-val="{{ false }}"><div class="wb-row">@OPTS@</div></sc-if>
<sc-if value="{{ c.isRange }}" hint-placeholder-val="{{ false }}"><input class="wb-range" type="range" min="{{ c.min }}" max="{{ c.max }}" step="{{ c.step }}" value="{{ c.v }}" onChange="{{ c.set }}" aria-label="{{ c.info.aria }}"></sc-if>
<sc-if value="{{ c.hasProbMark }}" hint-placeholder-val="{{ false }}"><p class="wb-prob">{{ c.probMark }}</p></sc-if>
<sc-if value="{{ c.hasProb }}" hint-placeholder-val="{{ false }}"><p class="wb-prob" role="alert">{{ c.prob }}</p></sc-if>
</div>""".replace('@NAME@', seg('c.nameS', 'cg')).replace('@I@', ibtn('c.info')).replace('@OPTS@', chips('c.opts', 'o'))

VIEWM = """<sc-for list="{{ views }}" as="v" hint-placeholder-count="4"><section class="wb-view" data-tour="{{ v.tour }}" aria-label="{{ v.title }}">
<div class="wb-vh"><span class="wb-vt">{{ v.title }}</span><span class="wb-tag">{{ v.tag }}</span><sc-if value="{{ v.isRawView }}" hint-placeholder-val="{{ false }}"><span class="wb-stat" data-tour="dot-legend"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="3.6" fill="var(--accent)" stroke="var(--surface)" stroke-width="1.4"></circle></svg>{{ dotLegend }}</span></sc-if>
<sc-for list="{{ v.stats }}" as="x" hint-placeholder-count="2"><span class="wb-stat">{{ x.label }} <b>{{ x.value }}</b>@XI@</span></sc-for>
<span class="wb-grow"></span>
<sc-if value="{{ v.has }}" hint-placeholder-val="{{ true }}"><span class="wb-tag" data-tour="view-status" style="border-color: var(--accent); color: var(--ink)">{{ v.how }}</span></sc-if>
<button type="button" class="wb-btn wb-sm" data-tour="recompute" onClick="{{ v.recompute }}">Recompute</button><button type="button" class="wb-btn wb-sm" data-tour="expand" aria-label="{{ v.expandAria }}" onClick="{{ v.expand }}">Expand</button></div>
<div class="wb-cw"><canvas class="wb-cv" ref="{{ v.setCanvas }}" data-h="{{ v.h }}" style="height: {{ v.h }}px; cursor: zoom-in; touch-action: none" tabindex="0" role="img" aria-label="{{ v.aria }}" onPointerDown="{{ v.th.down }}" onPointerMove="{{ v.th.move }}" onPointerUp="{{ v.th.up }}" onDoubleClick="{{ v.th.dbl }}" onKeyDown="{{ v.th.key }}"></canvas>
<sc-if value="{{ v.waiting }}" hint-placeholder-val="{{ false }}"><span class="wb-wait" role="status">{{ v.waitLabel }} · {{ v.simLabel }}</span></sc-if></div>
<sc-if value="{{ v.showMath }}" hint-placeholder-val="{{ false }}"><p class="wb-math">@MATH@</p><p class="wb-code">{{ v.code }}</p></sc-if>
</section></sc-for>""".replace('@XI@', ibtn('x.info')).replace('@MATH@', seg('v.mathS', 'vg'))

MARKUP = """<div class="{{ rootCls }}" ref="{{ setRoot }}" onKeyDown="{{ onKey }}">
<header class="wb-top">
<div class="wb-brand">sbitool</div><span class="wb-sub">Preprocessing workbench · {{ layerName }} · {{ modeLabel }}</span>
<nav class="wb-tabs" aria-label="Layer of use" data-tour="layers"><sc-for list="{{ layerTabs }}" as="ly" hint-placeholder-count="4"><button type="button" class="wb-tab" aria-current="{{ ly.on }}" onClick="{{ ly.pick }}" style="font-weight: {{ ly.weight }}; color: {{ ly.color }}; border-bottom: {{ ly.border }}">{{ ly.label }}</button></sc-for></nav>
<div class="wb-row" role="group" aria-label="Model" data-tour="modes">@MODES@</div>
<div class="wb-grow"></div>
<div class="wb-row" role="toolbar" aria-label="View">
<button type="button" class="wb-btn" data-tour="explain-switch" role="switch" aria-checked="{{ explainOn }}" onClick="{{ toggleExplain }}">{{ explainLabel }}</button>
<button type="button" class="wb-btn" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>
<button type="button" class="wb-btn" data-tour="tutorials" aria-expanded="{{ tourMenuOn }}" onClick="{{ toggleMenu }}">{{ tourMenuLabel }}</button>
<a class="wb-btn" data-tour="link-explainer" href="Preprocess.dc.html">How this works</a>
<a class="wb-btn" data-tour="link-inspect" href="Inspect.dc.html">Data inspector</a>
<a class="wb-btn" data-tour="link-main" href="Main.dc.html">Main view</a>
</div>
<div class="wb-row" role="group" aria-label="Palette" data-tour="palettes"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="wb-sw" aria-label="Palette {{ p.label }}" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}"><span style="background: {{ p.ground }}; border: 1px solid {{ p.line }}; box-shadow: {{ p.ring }}"><span style="display: block; width: 9px; height: 18px; margin-left: 9px; border-radius: 0 9px 9px 0; background: {{ p.accent }}"></span></span></button></sc-for></div>
</header>
<sc-if value="{{ tourMenuOn }}" hint-placeholder-val="{{ false }}"><div class="wb-menu" role="dialog" aria-label="Tutorials">
<p class="wb-lab">Tutorials</p><p class="wb-mut" style="margin: 0 0 8px">@TDATA@</p>
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="8"><button type="button" class="wb-mi" onClick="{{ t.start }}"><span class="wb-mono" style="color: var(--accent)">{{ t.minutes }}</span><span><b>{{ t.title }}</b><br><span class="wb-mut">{{ t.about }} · {{ t.steps }}</span></span></button></sc-for>
<div class="wb-row" style="margin-top: 8px"><button type="button" class="wb-btn" onClick="{{ toggleMenu }}">Close</button></div>
</div></sc-if>
<div class="wb-work" data-tour="workspace">
<sc-if value="{{ notZoom }}" hint-placeholder-val="{{ true }}">
<div class="wb-body">
<aside class="wb-side" aria-label="Source" data-tour="left">
<sc-if value="{{ leftOpen }}" hint-placeholder-val="{{ true }}"><div class="wb-pane">
<div data-tour="bank"><p class="wb-lab">Simulated data @IBANK@</p><div class="wb-row">@BANKS@</div><p class="wb-code">{{ bankPath }}</p></div>
<div data-tour="folder"><p class="wb-lab">Recordings folder @IFOLD@</p><p class="wb-mono" style="margin: 0">{{ folderPath }}</p><span class="wb-tag">{{ folderTag }}</span></div>
<p class="wb-lab">Recording @IREC@</p>
<div class="wb-list" role="listbox" aria-label="Recordings in the folder" data-tour="recordings"><sc-for list="{{ recItems }}" as="r" hint-placeholder-count="6"><button type="button" class="wb-rec" role="option" aria-selected="{{ r.on }}" onClick="{{ r.pick }}" style="background: {{ r.bg }}"><span>{{ r.name }}</span><span class="wb-row"><sc-if value="{{ r.saved }}" hint-placeholder-val="{{ false }}"><span class="wb-tag">{{ r.savedLabel }}</span></sc-if><span class="wb-mono wb-mut">{{ r.dur }}</span></span></button></sc-for></div>
<div data-tour="kind"><p class="wb-lab">Source kind @IKIND@</p><div class="wb-row">@KINDS@</div></div>
<div data-tour="fs" class="wb-ih"><span class="wb-in wb-mut">Sampling rate</span><span class="wb-iv">{{ fsShown }}</span>@IFS@</div>
<div data-tour="span"><p class="wb-lab">Preview span @ISPAN@</p>
<div class="wb-row" style="justify-content: space-between"><span class="wb-mono">{{ spanShown }}</span><span class="wb-row"><button type="button" class="wb-btn wb-sm" aria-label="Earlier span" onClick="{{ spanPrev }}">‹</button><button type="button" class="wb-btn wb-sm" aria-label="Later span" onClick="{{ spanNext }}">›</button></span></div>
<canvas class="wb-ov" data-tour="overview" ref="{{ ovCanvas }}" data-h="46" tabindex="0" role="img" aria-label="{{ ovAria }}" onClick="{{ ovClick }}" onKeyDown="{{ ovKey }}"></canvas>
<p class="wb-mut" style="margin: 4px 0">{{ ovWhat }}</p>
<sc-if value="{{ ovStatus.waiting }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" role="status" style="margin: 0">{{ ovStatus.waitLabel }} · {{ ovStatus.simLabel }}</p></sc-if>
<sc-if value="{{ ovStatus.has }}" hint-placeholder-val="{{ true }}"><span class="wb-tag">{{ ovStatus.how }}</span></sc-if>
<div class="wb-row" style="margin-top: 6px">@SPANS@</div>
<div class="wb-row" data-tour="span-entry" style="margin-top: 6px"><label class="wb-mut">start <input class="wb-num" type="number" min="0" max="{{ spanStartMax }}" step="0.1" value="{{ spanStart }}" onChange="{{ setStart }}"> s</label><label class="wb-mut">length <input class="wb-num" type="number" min="{{ spanMin }}" max="{{ spanMax }}" step="1" value="{{ spanLen }}" onChange="{{ setLen }}"> s</label></div>
<p class="wb-mut" style="margin: 4px 0 0">{{ spanLimits }}</p></div>
<div data-tour="cache"><p class="wb-lab">Saved results @ICACHE@</p><p class="wb-mono" style="margin: 0; overflow-wrap: anywhere">{{ cachePath }}</p><span class="wb-tag wb-tagp">{{ cacheTag }}</span></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" style="margin-top: 12px">{{ illusNote }}</p></sc-if>
</div></sc-if>
<button type="button" class="wb-handle" data-tour="left-handle" aria-label="{{ leftAria }}" aria-expanded="{{ leftOpen }}" onClick="{{ toggleLeft }}">{{ leftHandle }}</button>
</aside>
<main class="wb-centre" data-tour="centre" aria-label="Live views of the preview span">
<div class="wb-bar"><span class="wb-h">{{ recName }}</span><span class="wb-mono wb-mut">{{ spanShown }}</span>
<sc-if value="{{ hasRegions }}" hint-placeholder-val="{{ true }}"><span class="wb-row" data-tour="region"><button type="button" class="wb-btn wb-sm" aria-label="Previous region" onClick="{{ regionPrev }}">‹</button><span>{{ regionShown }}</span><button type="button" class="wb-btn wb-sm" aria-label="Next region" onClick="{{ regionNext }}">›</button>@IREG@</span></sc-if>
<sc-if value="{{ isRaw }}" hint-placeholder-val="{{ true }}"><span class="wb-row" data-tour="electrodes"><button type="button" class="wb-btn wb-sm" aria-label="Previous electrodes" onClick="{{ pagePrev }}">‹</button><span>{{ elecShown }}</span><button type="button" class="wb-btn wb-sm" aria-label="Next electrodes" onClick="{{ pageNext }}">›</button>@IEL@</span></sc-if>
<span class="wb-grow"></span><span class="wb-tag">{{ illusTag }}</span><sc-if value="{{ isRaw }}" hint-placeholder-val="{{ true }}"><span class="wb-tag">{{ standIn }}</span></sc-if></div>
<div class="wb-bar"><div class="wb-row" data-tour="tzoom" role="group" aria-label="Time window"><span class="wb-mut">window</span><button type="button" class="wb-btn wb-sm" aria-label="Zoom in" onClick="{{ tz.tzIn }}">+</button><button type="button" class="wb-btn wb-sm" aria-label="Zoom out" onClick="{{ tz.tzOut }}">−</button><button type="button" class="wb-btn wb-sm" aria-pressed="{{ tz.tzFitOn }}" onClick="{{ tz.tzFit }}">Fit</button><span class="wb-mono">{{ tz.tzShown }}</span><span class="wb-mut">{{ tz.tzLimits }}</span><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><span class="wb-mut">{{ tz.tzNote }}</span></sc-if></div></div>
<sc-if value="{{ noRegions }}" hint-placeholder-val="{{ false }}"><p class="wb-prob" role="alert">{{ refusedText }}</p></sc-if>
<sc-if value="{{ isRaw }}" hint-placeholder-val="{{ true }}"><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" style="margin: 0">{{ standInNote }}</p></sc-if></sc-if>
<sc-if value="{{ hasRegions }}" hint-placeholder-val="{{ true }}">@VIEWS@</sc-if>
</main>
<aside class="wb-side wb-side-r" aria-label="Settings" data-tour="right">
<button type="button" class="wb-handle" data-tour="right-handle" aria-label="{{ rightAria }}" aria-expanded="{{ rightOpen }}" onClick="{{ toggleRight }}">{{ rightHandle }}</button>
<sc-if value="{{ rightOpen }}" hint-placeholder-val="{{ true }}"><div class="wb-pane">
<sc-if value="{{ showEx }}" hint-placeholder-val="{{ false }}"><div class="wb-ex" data-tour="explain-card" aria-live="polite">
<div class="wb-ih"><span class="wb-in" style="font-weight: 600">@EXT@</span><button type="button" class="wb-btn wb-sm" aria-label="Close the explanation" onClick="{{ exClose }}">×</button></div>
<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><p class="wb-code">unit: {{ exUnit }}</p></sc-if>
<sc-for list="{{ exSections }}" as="x" hint-placeholder-count="4"><p class="wb-dl">{{ x.label }}</p><p class="wb-dp">@EXX@</p></sc-for>
</div></sc-if>
<p class="wb-lab">Settings <span class="wb-tag">{{ roLabel }}</span></p>
<sc-if value="{{ hasRoNote }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" style="margin: 0 0 6px">{{ roNote }}</p></sc-if>
<sc-for list="{{ groups }}" as="g" hint-placeholder-count="6"><section class="wb-grp" data-tour="{{ g.tour }}"><p class="wb-gt">{{ g.title }}</p>
<sc-for list="{{ g.items }}" as="c" hint-placeholder-count="2">@ITEM@</sc-for></section></sc-for>
</div></sc-if>
</aside>
</div>
<footer class="wb-foot" data-tour="compliance" aria-label="Compliance with the simulated data">
<div class="wb-bar"><span class="wb-st" role="status" style="color: {{ statusCol }}">{{ status }}</span><span class="wb-grow"></span>
<button type="button" class="wb-btn" data-tour="config" aria-expanded="{{ cfgOpen }}" onClick="{{ toggleCfg }}">{{ cfgLabel }}</button>
<button type="button" class="wb-btn wb-pri" data-tour="apply" disabled="{{ applyWaiting }}" onClick="{{ applyNow }}">{{ applyLabel }}</button></div>
<div class="wb-checks">
<div class="wb-cls" data-tour="checks-code"><p class="wb-lab">{{ codeClass }} <span class="wb-code">{{ codeCite }}</span></p>@CROWS@</div>
<div class="wb-cls wb-cls-p" data-tour="checks-proposed"><p class="wb-lab">{{ propClass }} <span class="wb-tag wb-tagp">{{ propCite }}</span></p>@PROWS@</div>
<div class="wb-cls wb-cls-p" data-tour="checks-none"><p class="wb-lab">{{ noneClass }}</p>@NROWS@</div>
</div>
<sc-if value="{{ hasReasons }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ reasons }}" as="rs" hint-placeholder-count="1"><p class="wb-prob">@RS@</p></sc-for></sc-if>
<div class="wb-bar" data-tour="saved"><span class="wb-mut">Whole recording</span>
<sc-if value="{{ applyWaiting }}" hint-placeholder-val="{{ false }}"><span role="status">{{ applyWait }} · simulated wait</span></sc-if>
<sc-if value="{{ applyNone }}" hint-placeholder-val="{{ true }}"><span class="wb-mut">{{ applyNoneLabel }}</span></sc-if>
<sc-if value="{{ applyDone }}" hint-placeholder-val="{{ false }}"><span class="wb-tag" style="border-color: var(--accent); color: var(--ink)">{{ applyHow }}</span><span class="wb-mono">{{ applySummary }}</span><span class="wb-mono wb-mut">{{ applyWhere }}</span><button type="button" class="wb-btn wb-sm" onClick="{{ applyRecompute }}">Recompute</button></sc-if>
@IAPPLY@</div>
<sc-if value="{{ cfgOpen }}" hint-placeholder-val="{{ false }}"><div data-tour="config-block"><p class="wb-lab">Configuration <span class="wb-tag">{{ cfgValidText }}</span></p>
<pre class="wb-pre">{{ cfgJson }}</pre>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-mut">{{ cfgNote }}</p></sc-if>
<sc-if value="{{ cfgHasProbs }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ cfgProbs }}" as="pr" hint-placeholder-count="1"><p class="wb-prob">{{ pr.text }}</p></sc-for></sc-if></div></sc-if>
</footer>
</sc-if>
@ZOOM@
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="wb-coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="wb-lab">{{ tTitle }} · {{ tCount }}</p><p class="wb-h" style="margin: 0 0 6px">{{ tStepTitle }}</p><p class="wb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" style="color: var(--accent)">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-pri" onClick="{{ tDo }}">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="wb-btn" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
ZOOM = '''<sc-if value="{{ zoomOn }}" hint-placeholder-val="{{ false }}"><main class="wb-zoom" data-tour="zoom" aria-label="{{ zv.zoomTitle }}, expanded">
<div class="wb-bar"><button type="button" class="wb-btn wb-pri" data-tour="zoom-back" onClick="{{ zv.zBack }}">Back to all views</button><span class="wb-h">{{ zv.zoomTitle }}</span><span class="wb-mono wb-mut">{{ recName }} · {{ zv.zTimeShown }}</span>
<span class="wb-grow"></span><span class="wb-tag">{{ illusTag }}</span><button type="button" class="wb-btn" data-tour="drawer-toggle" aria-expanded="{{ zv.drawerOn }}" onClick="{{ zv.toggleDrawer }}">{{ zv.drawerLabel }}</button></div>
<div class="wb-bar"><div class="wb-row" data-tour="tzoom-z" role="group" aria-label="Time window"><span class="wb-mut">window</span><button type="button" class="wb-btn wb-sm" aria-label="Zoom in" onClick="{{ tz.tzIn }}">+</button><button type="button" class="wb-btn wb-sm" aria-label="Zoom out" onClick="{{ tz.tzOut }}">−</button><button type="button" class="wb-btn wb-sm" aria-pressed="{{ tz.tzFitOn }}" onClick="{{ tz.tzFit }}">Fit</button><span class="wb-mono">{{ tz.tzShown }}</span><span class="wb-mut">{{ tz.tzLimits }}</span><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><span class="wb-mut">{{ tz.tzNote }}</span></sc-if></div><span class="wb-stat"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="3.6" fill="var(--accent)" stroke="var(--surface)" stroke-width="1.4"></circle></svg>{{ dotLegend }}</span></div>
<div class="wb-zrow">
<div class="wb-zmain">
<sc-if value="{{ zv.isStack }}" hint-placeholder-val="{{ true }}">
<div class="wb-bar"><span class="wb-row" data-tour="pick-mode" role="group" aria-label="Electrodes drawn">@PICK@</span>
<label class="wb-row wb-mut" data-tour="row-height">row <input class="wb-range" style="width: 120px" type="range" min="16" max="80" step="4" value="{{ zv.rowHv }}" onChange="{{ zv.setRowH }}" aria-label="Row height"> <span class="wb-mono">{{ zv.rowHv }} px</span></label>
<span class="wb-mono" data-tour="hover" role="status">{{ zv.hoverShown }}</span><span class="wb-grow"></span>
<sc-if value="{{ zv.stackStatus.waiting }}" hint-placeholder-val="{{ false }}"><span role="status">{{ zv.stackStatus.waitLabel }} · simulated wait</span></sc-if>
<sc-if value="{{ zv.stackStatus.has }}" hint-placeholder-val="{{ false }}"><span class="wb-tag" style="border-color: var(--accent); color: var(--ink)">{{ zv.stackStatus.how }}</span></sc-if></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-mut" style="margin: 0">{{ zv.pickNote }} {{ zv.rowNote }}</p></sc-if>
<div class="wb-row" style="align-items: flex-start; flex-wrap: nowrap">
<sc-if value="{{ zv.showProbe }}" hint-placeholder-val="{{ false }}"><div class="wb-probe" data-tour="probe">
<canvas ref="{{ zv.probeRef }}" data-h="{{ zv.probeH }}" style="width: {{ zv.probeW }}px; height: {{ zv.probeH }}px; display: block; cursor: crosshair" tabindex="0" role="img" aria-label="{{ zv.probeAria }}" onPointerDown="{{ zv.pDown }}" onPointerMove="{{ zv.pMove }}" onPointerUp="{{ zv.pUp }}" onKeyDown="{{ zv.pKey }}"></canvas>
<div class="wb-row" data-tour="probe-ops" style="margin-top: 6px"><button type="button" class="wb-btn wb-sm" onClick="{{ zv.pAll }}">All</button><button type="button" class="wb-btn wb-sm" onClick="{{ zv.pNone }}">None</button><button type="button" class="wb-btn wb-sm" onClick="{{ zv.pInvert }}">Invert</button><button type="button" class="wb-btn wb-sm" onClick="{{ zv.pRegion }}">This region</button></div>
<div data-tour="probe-legend" style="margin-top: 6px"><sc-for list="{{ zv.legend }}" as="lg" hint-placeholder-count="5"><div class="wb-row wb-mut" style="font-size: 12px"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ lg.svg }}" fill="{{ lg.fill }}" stroke="{{ lg.col }}" stroke-width="1.4" stroke-dasharray="{{ lg.dash }}"></path></svg><span>{{ lg.label }}</span><span class="wb-mono">{{ lg.n }}</span></div></sc-for></div>
</div></sc-if>
<div style="flex: 1; min-width: 0"><p class="wb-mut" style="margin: 0 0 4px" data-tour="cap">{{ zv.capShown }}</p>
<div class="wb-zs" data-tour="stack" style="height: {{ zv.zH }}px" onScroll="{{ zv.zScroll }}"><div style="height: {{ zv.zTotal }}px; position: relative">
<canvas class="wb-cv" ref="{{ zv.stackRef }}" data-h="{{ zv.zH }}" style="position: sticky; top: 0; height: {{ zv.zH }}px" tabindex="0" role="img" aria-label="{{ zv.capShown }}" onPointerDown="{{ zv.stH.down }}" onPointerMove="{{ zv.stH.move }}" onPointerUp="{{ zv.stH.up }}" onDoubleClick="{{ zv.stH.dbl }}" onKeyDown="{{ zv.stH.key }}" onPointerLeave="{{ zv.sLeave }}"></canvas></div></div></div>
</div></sc-if>
<sc-if value="{{ zv.isTrace }}" hint-placeholder-val="{{ false }}">
<div class="wb-bar" data-tour="overlays"><span class="wb-mut">regions overlaid</span><div class="wb-row">@OVL@</div><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><span class="wb-mut">{{ zv.ovlNote }}</span></sc-if><span class="wb-grow"></span>
<sc-if value="{{ zv.traceStatus.waiting }}" hint-placeholder-val="{{ false }}"><span role="status">{{ zv.traceStatus.waitLabel }} · simulated wait</span></sc-if>
<sc-if value="{{ zv.traceStatus.has }}" hint-placeholder-val="{{ false }}"><span class="wb-tag" style="border-color: var(--accent); color: var(--ink)">{{ zv.traceStatus.how }}</span></sc-if></div>
<div class="wb-cw" data-tour="zoom-trace"><canvas class="wb-cv" ref="{{ zv.bigRef }}" data-h="480" style="height: 480px; touch-action: none" tabindex="0" onPointerDown="{{ zv.bgH.down }}" onPointerMove="{{ zv.bgH.move }}" onPointerUp="{{ zv.bgH.up }}" onDoubleClick="{{ zv.bgH.dbl }}" onKeyDown="{{ zv.bgH.key }}" role="img" aria-label="{{ zv.zoomTitle }}, the regions overlaid, the windows' boundaries"></canvas></div>
</sc-if>
</div>
<sc-if value="{{ zv.drawerOn }}" hint-placeholder-val="{{ false }}"><aside class="wb-drawer" data-tour="drawer" aria-label="Settings">
<p class="wb-lab">Settings <span class="wb-tag">{{ roLabel }}</span></p>
<sc-if value="{{ showEx }}" hint-placeholder-val="{{ false }}"><div class="wb-ex">@EXT2@<sc-for list="{{ exSections }}" as="x" hint-placeholder-count="2"><p class="wb-dl">{{ x.label }}</p><p class="wb-dp">@EXX2@</p></sc-for></div></sc-if>
<sc-for list="{{ groups }}" as="g" hint-placeholder-count="6"><section class="wb-grp"><p class="wb-gt">{{ g.title }}</p><sc-for list="{{ g.items }}" as="c" hint-placeholder-count="2">@ITEM@</sc-for></section></sc-for>
<p class="wb-st" style="color: {{ statusCol }}; font-size: 13px">{{ status }}</p>
</aside></sc-if>
</div>
</main></sc-if>
</div>'''
MARKUP = MARKUP.replace('@ZOOM@', ZOOM)
for tok, val in (('@PICK@', chips('zv.pickChips')), ('@OVL@', chips('zv.ovlChips')), ('@EXT2@', seg('exTitleS', 'eg2')), ('@EXX2@', seg('x.textS', 'xg2')), ('@MODES@', chips('modeChips', 'q', 'wb-btn')), ('@BANKS@', chips('bankChips')), ('@KINDS@', chips('kindChips')), ('@SPANS@', chips('spanOpts')),
                 ('@IBANK@', ibtn('bankInfo')), ('@IFOLD@', ibtn('folderInfo')), ('@IREC@', ibtn('recInfo')), ('@IKIND@', ibtn('kindInfo')), ('@IFS@', ibtn('fsInfo')),
                 ('@ISPAN@', ibtn('spanInfo')), ('@ICACHE@', ibtn('cacheInfo')), ('@IREG@', ibtn('regionInfo')), ('@IEL@', ibtn('elecInfo')), ('@IAPPLY@', ibtn('applyInfo')),
                 ('@VIEWS@', VIEWM), ('@ITEM@', ITEM), ('@EXT@', seg('exTitleS', 'eg')), ('@EXX@', seg('x.textS', 'xg')),
                 ('@CROWS@', crow('codeRows', 'cr')), ('@PROWS@', crow('propRows', 'pr2')), ('@NROWS@', crow('noneRows', 'nr')),
                 ('@RS@', seg('rs.textS', 'rg')), ('@TDATA@', seg('tourDataS', 'tg')), ('@TTEXT@', seg('tTextS', 'tt'))):
    assert tok in MARKUP, tok
    MARKUP = MARKUP.replace(tok, val)
assert '@' not in MARKUP, 'a token was left'

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "model": {"editor": "enum", "options": ["loaded", "preparing"], "default": "loaded"},
         "source": {"editor": "enum", "options": ["raw", "trains"], "default": "raw"},
         "bank": {"editor": "enum", "options": ["synth", "illustrative"], "default": "synth"},
         "explanations": {"editor": "boolean", "default": False},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Preprocessing workbench</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap">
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
out = OUT + '/PrepBench.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; explanations from', EXPLAIN)
