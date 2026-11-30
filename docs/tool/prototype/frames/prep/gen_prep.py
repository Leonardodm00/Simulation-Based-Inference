"""Generates project/Preprocess.dc.html: the preprocessing (how a recording becomes the windows the model reads) as
a canvas frame. The transforms (prep_core.js), the drawing (prep_draw.js) and the explanations' runtime and texts
(shared/explain_rt.js, texts/explain.json or shared/explain_stub.json) are inlined into the component class.
The CSS reuses the model builder's class names and values (builder/gen_builder.py, snapshot of 2026-11-29) so
that the frames read as one application.  Usage: python3 gen_prep.py [out_dir] [explain.json]"""
import json
import os
import sys

HERE = '/home/claude/work/proto/prep/'
SHARED = '/home/claude/work/proto/shared/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
if len(sys.argv) > 2:
    EXPLAIN = sys.argv[2]
elif os.path.isfile('/home/claude/work/proto/texts/explain.json'):
    EXPLAIN = '/home/claude/work/proto/texts/explain.json'
else:
    EXPLAIN = SHARED + 'explain_stub.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


core = body(read(HERE + 'prep_core.js'), 'function prepCore() {')
draw = body(read(HERE + 'prep_draw.js'), 'function prepDraw(host) {')
rt = body(read(SHARED + 'explain_rt.js'), 'function explainFor(')
xdb = json.dumps(json.load(open(EXPLAIN, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
_ids = json.load(open(SHARED + 'explain_ids.json', encoding='utf8'))['groups']
_missing = [i for g in ('extraction', 'detection', 'window') for i in _ids.get(g, [])] + ['selected_recording', 'data_folder_recordings']
_missing = [i for i in _missing if i not in json.loads(xdb)['params']]
if _missing:
    print('WARNING: %s has no text for %s: the check will fail on them' % (EXPLAIN, ', '.join(_missing)))
logic = read(HERE + 'frame_logic.js')
names = json.dumps(json.load(open(SHARED + 'names.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
trt = body(read(SHARED + 'tour_rt.js'), 'function tourList(')
TOURS = '/home/claude/work/proto/tours/preprocess.tours.json'
tours = json.dumps(json.load(open(TOURS, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
for t in (xdb, names, tours):
    assert '{{' not in t and '</script' not in t
for tok, val in (('/*CORE*/', core), ('/*DRAW*/', draw), ('/*EXPLAIN_RT*/', rt), ('/*EXPLAIN_DB*/', xdb),
                 ('/*NAMES*/', names), ('/*TOUR_RT*/', trt), ('/*TOURS*/', tours)):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

PALS = {   # builder/gen_builder.py PALS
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
@PALS@
sc-if,sc-for{display:contents}
.mb{position:relative;width:100%;height:100vh;min-height:720px;background:var(--ground);color:var(--ink);font-family:Lato,system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s}
.mb-stage{position:absolute;inset:0}
.mb-canvas{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:pointer;outline:none}
.mb-canvas:focus-visible{outline:2px solid var(--accent);outline-offset:-4px}
.glass{background:var(--glass);backdrop-filter:blur(18px) saturate(1.25);-webkit-backdrop-filter:blur(18px) saturate(1.25);border:1px solid var(--hair);box-shadow:var(--shadow);border-radius:16px}
.mb-top{position:absolute;top:14px;left:14px;right:14px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;pointer-events:none;z-index:3}
.mb-top>*{pointer-events:auto}
.mb-brand{display:flex;align-items:center;gap:12px;padding:9px 16px 9px 12px}
.mb-h1{margin:0;font-size:15px;font-weight:600;letter-spacing:-.01em}
.mb-sub{margin:0;font-size:12px;color:var(--muted)}
.mb-grow{flex:1}
.mb-tools{display:flex;gap:6px;padding:6px;flex-wrap:wrap;align-items:center}
.mb-chip{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--hair2);background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:500;padding:0 13px;min-height:38px;border-radius:11px;cursor:pointer;text-decoration:none;box-sizing:border-box;transition:background .25s,color .25s,border-color .25s}
.mb-chip:hover{border-color:var(--accent);color:var(--ink)}
.mb-pals{display:flex;gap:4px;padding:6px}
.mb-dot{width:38px;height:38px;border-radius:50%;border:1px solid var(--hair2);cursor:pointer;display:grid;place-items:center;padding:0;transition:box-shadow .25s}
.mb-dot>span{width:13px;height:13px;border-radius:50%}
.mb-left{position:absolute;top:86px;left:14px;bottom:112px;width:320px;overflow-y:auto;padding:16px 16px 8px;box-sizing:border-box;z-index:2}
.mb-right{position:absolute;top:86px;right:14px;bottom:112px;width:360px;overflow-y:auto;padding:18px 18px 14px;box-sizing:border-box;z-index:2}
.mb-hud{position:absolute;left:348px;right:388px;bottom:14px;min-height:84px;display:flex;align-items:center;gap:22px;padding:10px 18px;flex-wrap:wrap;box-sizing:border-box;z-index:2}
.mb-kicker{margin:0 0 4px;font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-note{margin:0 0 10px;font-size:12px;color:var(--muted);line-height:1.45}
.mb-sec{border-top:1px solid var(--hair);padding:2px 0}
.mb-sech{display:flex;align-items:center;gap:9px;width:100%;background:none;border:0;color:var(--ink);font:inherit;padding:10px 2px;cursor:pointer;min-height:42px;text-align:left}
.mb-sech svg{transition:transform .3s ease;flex:none}
.mb-sect{font-size:14px;font-weight:600}
.mb-secs{font-size:12px;color:var(--muted);font-family:@MONO@;margin-left:auto}
.mb-ctl{padding:7px 6px 10px;border-radius:10px;animation:mbIn .4s ease both}
.mb-ctlh{display:flex;justify-content:space-between;align-items:center;gap:8px}
.mb-ctln{font-size:13px;flex:1;min-width:0}
.mb-ctlv{font-family:@MONO@;font-size:12.5px;color:var(--accent);font-weight:500;text-align:right}
.mb-ctlnote{margin:4px 0 0;font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-code{margin:2px 0 0;font-size:11px;font-family:@MONO@;color:var(--muted)}
.mb-info{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--hair2);background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:600;font-style:italic;font-family:Georgia,serif;cursor:pointer;padding:0}
.mb-info:hover{border-color:var(--accent)}
.mb-rangew{position:relative;height:30px;margin-top:2px}
.mb-track{position:absolute;left:0;right:0;top:13px;height:4px;border-radius:2px;background:var(--hair2)}
.mb-range{-webkit-appearance:none;appearance:none;position:relative;z-index:1;width:100%;height:30px;margin:0;background:transparent;cursor:pointer}
.mb-range::-webkit-slider-runnable-track{height:30px;background:transparent}
.mb-range::-moz-range-track{height:4px;background:transparent}
.mb-range::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;margin-top:6px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent),0 2px 8px rgba(0,0,0,.25);transition:transform .15s}
.mb-range::-moz-range-thumb{width:13px;height:13px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent)}
.mb-range:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.mb-segs{display:flex;flex-wrap:wrap;gap:4px;margin-top:7px}
.mb-seg{border:1px solid var(--hair2);font:inherit;font-size:12.5px;padding:0 11px;min-height:38px;min-width:38px;border-radius:9px;cursor:pointer;transition:background .25s,color .25s,border-color .25s}
.mb-h2{margin:2px 0 10px;font-size:21px;font-weight:600;letter-spacing:-.015em;line-height:1.25}
.mb-dl{margin:13px 0 3px;font-size:11px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.mb-dp{margin:0;font-size:13.5px;line-height:1.55}
.mb-math{margin:0 0 6px;font-size:12.5px;line-height:1.55;font-family:@MONO@;padding:8px 10px;border-radius:9px;background:var(--sel)}
.mb-nums{margin-top:10px;border-top:1px solid var(--hair)}
.mb-list{display:flex;flex-direction:column;gap:2px}
.mb-item{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;align-items:start;text-align:left;width:100%;border:0;border-radius:10px;padding:8px 10px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;transition:background .2s}
.mb-item:hover{background:var(--sel)}
.mb-itk{font-family:@MONO@;font-size:13px;color:var(--accent);font-weight:600;grid-row:1/3}
.mb-itn{font-size:13px;font-weight:600}
.mb-its{font-size:12px;line-height:1.45;color:var(--muted)}
.mb-rfoot{margin-top:16px;display:flex;gap:8px;flex-wrap:wrap}
.mb-draft{margin:14px 0 0;font-size:11px;line-height:1.45;color:var(--muted)}
.mb-hb{display:flex;flex-direction:column;gap:1px;min-width:0;background:none;border:0;color:var(--ink);font:inherit;text-align:left;padding:4px 6px;border-radius:10px;cursor:pointer;min-height:38px}
.mb-hb:hover{background:var(--sel)}
.mb-hk{margin:0;font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-hv{margin:0;font-size:21px;font-weight:600;letter-spacing:-.02em;font-family:@MONO@;color:var(--accent)}
.mb-hs{margin:0;font-size:11.5px;color:var(--muted)}
.mb-hprob{display:inline-flex;align-items:center;border:1px solid var(--flag);color:var(--flag);border-radius:11px;padding:6px 12px;min-height:38px;box-sizing:border-box;font-size:12.5px;font-weight:600;max-width:100%}
.mb-card{padding:0 0 16px;margin-bottom:16px;border-bottom:1px solid var(--hair)}
.mb-valid{margin:0 0 4px;font-size:13.5px;font-weight:600;line-height:1.45}
.mb-prob{margin:6px 0 0;font-size:11.5px;line-height:1.45;color:var(--flag)}
.mb-pre{margin:6px 0 0;padding:10px 12px;border-radius:10px;background:var(--sel);font-family:@MONO@;font-size:11.5px;line-height:1.5;white-space:pre;overflow:auto;max-height:340px;color:var(--ink)}
.mb-rule{margin:8px 0 0;font-size:12.5px;line-height:1.5;padding:10px 12px;border-radius:10px;border:1px solid var(--hair2)}
.mb-view{position:absolute;left:348px;right:388px;top:84px;bottom:104px;pointer-events:none}
.mb-ring{position:fixed;z-index:6;pointer-events:none;border:2px solid var(--accent);border-radius:14px;box-shadow:0 0 0 4px var(--sel);transition:left .3s,top .3s,width .3s,height .3s}
.mb-coach{position:fixed;z-index:7;padding:14px 16px;box-sizing:border-box;overflow-y:auto}
.mb-tmenu{position:absolute;z-index:6;top:86px;right:388px;width:400px;max-height:70vh;overflow-y:auto;padding:16px;box-sizing:border-box}
.mb-err{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);margin:0;padding:14px 18px;border-radius:12px;background:var(--glass);border:1px solid var(--flag);color:var(--flag);font-size:14px;z-index:5}
.mb-mode{font-size:12px;color:var(--muted);padding:0 6px;max-width:230px;line-height:1.35}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@keyframes mbIn{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.mb-left::-webkit-scrollbar,.mb-right::-webkit-scrollbar{width:8px}
.mb-left::-webkit-scrollbar-thumb,.mb-right::-webkit-scrollbar-thumb{background:var(--hair2);border-radius:4px}
@media (max-width:1100px){
.mb-view{left:0;right:0;top:0;bottom:0}
.mb-tmenu{position:relative;top:auto;right:auto;width:auto;margin:0 12px 12px;order:1}
.mb{height:auto;min-height:0;overflow:visible;display:flex;flex-direction:column}
.mb-top{position:relative;top:auto;left:auto;right:auto;padding:12px;order:0;box-sizing:border-box}
.mb-stage{position:relative;height:64vh;min-height:420px;order:1}
.mb-hud{position:relative;left:auto;right:auto;bottom:auto;margin:12px;order:2;min-height:0}
.mb-right{position:relative;top:auto;right:auto;bottom:auto;width:auto;margin:0 12px 12px;order:3}
.mb-left{position:relative;top:auto;left:auto;bottom:auto;width:auto;margin:0 12px 12px;order:4}
}
.mb-still,.mb-still *{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){.mb-ring{transition:none}.mb-ctl{animation:none}.mb-sech svg{transition:none}}""".replace('@PALS@', pal_css).replace('@MONO@', MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline (builder/gen_builder.py seg)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


CHEV = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" style="transform: {{ g.chev }}"><path d="M5 3l4 4-4 4" '
        'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>')
PLAY = '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 2l7 4-7 4z" fill="currentColor"></path></svg>'
MARK = ''.join('<circle cx="%g" cy="%g" r="%g" fill="%s"></circle>' % (4 + 9 * (i % 3), 4 + 9 * (i // 3), 2.1 if i % 4 else 2.7,
               'var(--accent)' if i in (0, 4, 8) else 'var(--muted)') for i in range(9))
CHIP = ('<button type="button" class="mb-seg" aria-pressed="{{ @V@.on }}" onClick="{{ @V@.pick }}" style="background: {{ @V@.bg }}; '
        'color: {{ @V@.fg }}; border-color: {{ @V@.bd }}">{{ @V@.label }}</button>')
TOPCHIP = CHIP.replace('mb-seg', 'mb-chip')


def item(v, tour):
    """One parameter: name, value, the i button; the control when editable, the read-only note otherwise."""
    return ("""<div class="mb-ctl" data-tour="%s-{{ @.id }}" style="background: {{ @.bgSel }}">
<div class="mb-ctlh"><span class="mb-ctln">%s</span><span class="mb-ctlv">{{ @.shown }}</span><button type="button" class="mb-info" aria-label="{{ @.infoAria }}" aria-pressed="{{ @.on }}" onClick="{{ @.info }}">i</button></div>
<sc-if value="{{ @.showCode }}" hint-placeholder-val="{{ false }}"><p class="mb-code">{{ @.code }} · {{ @.rangeText }}</p></sc-if>
<sc-if value="{{ @.isRange }}" hint-placeholder-val="{{ false }}"><div class="mb-rangew"><div class="mb-track"></div><input class="mb-range" type="range" min="{{ @.min }}" max="{{ @.max }}" step="{{ @.step }}" value="{{ @.v }}" onChange="{{ @.set }}" aria-label="{{ @.infoAria }}"></div></sc-if>
<sc-if value="{{ @.isSeg }}" hint-placeholder-val="{{ false }}"><div class="mb-segs" role="group" aria-label="{{ @.code }}"><sc-for list="{{ @.opts }}" as="o" hint-placeholder-count="2">%s</sc-for></div></sc-if>
<sc-if value="{{ @.isFixed }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">{{ @.fixedNote }}</p></sc-if>
<sc-if value="{{ @.hasProb }}" hint-placeholder-val="{{ false }}"><p class="mb-prob" role="alert">{{ @.probText }}</p></sc-if>
<sc-if value="{{ @.hasChanges }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote">%s</p></sc-if>
</div>""" % (tour, seg('@.nameS', 'g1'), CHIP.replace('@V@', 'o'), seg('@.changesS', 'g2'))).replace('@', v)


MARKUP = """<div class="mb {{ rootCls }}" ref="{{ setRoot }}">
<div class="mb-stage">
<div class="mb-view" data-tour="stage-view" aria-hidden="true"></div>
<canvas ref="{{ setCanvas }}" class="mb-canvas" tabindex="0" role="img" aria-label="{{ canvasAria }}"></canvas>
<sc-if value="{{ hasErr }}" hint-placeholder-val="{{ false }}"><p class="mb-err">{{ err }}</p></sc-if>
</div>
<header class="mb-top">
<div class="glass mb-brand"><svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">@MARK@</svg>
<div><p class="mb-h1">Preprocessing explained</p><p class="mb-sub">From a recording to the windows the model reads · {{ layerName }} layer</p></div></div>
<div class="glass mb-tools" role="group" aria-label="Layer of use" data-tour="layers"><sc-for list="{{ layerChips }}" as="q" hint-placeholder-count="4">@TOPQ@</sc-for></div>
<div class="glass mb-tools" role="group" aria-label="Model" data-tour="modes"><sc-for list="{{ modeChips }}" as="q" hint-placeholder-count="2">@TOPQ@</sc-for><span class="mb-mode">{{ modeNote }}</span></div>
<div class="mb-grow"></div>
<div class="glass mb-tools" role="toolbar" aria-label="View">
<button type="button" class="mb-chip" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>
<button type="button" class="mb-chip" data-tour="run" aria-pressed="{{ playing }}" aria-disabled="{{ playDisabled }}" title="{{ playNote }}" onClick="{{ play }}" style="background: {{ cpBg }}; color: {{ cpFg }}; border-color: {{ cpBd }}">@PLAY@<span>{{ playLabel }}</span></button>
<sc-if value="{{ playDisabled }}" hint-placeholder-val="{{ false }}"><span class="mb-mode" data-tour="pause-note">{{ playNote }}</span></sc-if>
<button type="button" class="mb-chip" data-tour="overview" onClick="{{ overview }}">Overview</button>
<button type="button" class="mb-chip" data-tour="tutorials" aria-expanded="{{ tourMenuOn }}" onClick="{{ toggleMenu }}">{{ tourMenuLabel }}</button>
<a class="mb-chip" data-tour="bench-link" href="PrepBench.dc.html">Open the workbench</a>
<a class="mb-chip" data-tour="builder-link" href="Builder.dc.html">Model builder</a>
</div>
<div class="glass mb-pals" role="group" aria-label="Palette" data-tour="palettes"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="mb-dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for></div>
</header>
<sc-if value="{{ tourMenuOn }}" hint-placeholder-val="{{ false }}"><div class="glass mb-tmenu" role="dialog" aria-label="Tutorials">
<p class="mb-kicker">Tutorials</p><p class="mb-note">@TDATA@</p>
<div class="mb-list"><sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="10"><button type="button" class="mb-item" onClick="{{ t.start }}"><span class="mb-itk">{{ t.minutes }}</span><span class="mb-itn">{{ t.title }}</span><span class="mb-its">{{ t.about }} · {{ t.steps }}</span></button></sc-for></div>
<div class="mb-rfoot"><button type="button" class="mb-chip" onClick="{{ toggleMenu }}">Close</button></div>
</div></sc-if>
<aside class="glass mb-left" aria-label="The preprocessing's settings, by stage">
<div data-tour="recording"><p class="mb-kicker">Recording</p>
<div class="mb-ctlh"><span class="mb-ctln">Folder</span><button type="button" class="mb-info" aria-label="{{ recFolderInfo.aria }}" aria-pressed="{{ recFolderInfo.on }}" onClick="{{ recFolderInfo.go }}">i</button></div>
<p class="mb-code">{{ recFolder }}</p>
<div class="mb-ctlh" style="margin-top: 6px"><span class="mb-ctln">Recordings found · selected: {{ recName }}</span><button type="button" class="mb-info" aria-label="{{ recSelInfo.aria }}" aria-pressed="{{ recSelInfo.on }}" onClick="{{ recSelInfo.go }}">i</button></div>
<div class="mb-list" role="listbox" aria-label="Recordings in the folder" data-tour="recording-list"><sc-for list="{{ recItems }}" as="rr" hint-placeholder-count="6"><button type="button" class="mb-item" role="option" aria-selected="{{ rr.on }}" onClick="{{ rr.pick }}" style="background: {{ rr.bg }}; grid-template-columns: 1fr; min-height: 38px; padding: 6px 10px"><span class="mb-itn">{{ rr.name }}</span><span class="mb-its">{{ rr.meta }}</span></button></sc-for></div>
<p class="mb-ctlnote">{{ recFolderNote }}</p>
<sc-if value="{{ recShowOneSet }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote" style="color: var(--accent)">{{ recOneSet }}</p></sc-if>
</div>
<div data-tour="source" style="margin-top: 14px"><p class="mb-kicker">Data</p><div class="mb-segs" role="group" aria-label="Data source"><sc-for list="{{ sourceChips }}" as="q" hint-placeholder-count="2">@CHIPQ@</sc-for></div><p class="mb-ctlnote">{{ sourceNote }}</p></div>
<sc-if value="{{ isGuided }}" hint-placeholder-val="{{ true }}">
<p class="mb-kicker" style="margin-top: 14px">The stages</p>
<p class="mb-note">{{ leftNote }}</p>
<div class="mb-list" data-tour="stagelist"><sc-for list="{{ stageList }}" as="t" hint-placeholder-count="8"><button type="button" class="mb-item" aria-pressed="{{ t.on }}" onClick="{{ t.go }}" style="background: {{ t.bg }}"><span class="mb-itk">{{ t.n }}</span><span class="mb-itn">{{ t.title }}</span><span class="mb-its">@TCAP@</span></button></sc-for></div>
</sc-if>
<sc-if value="{{ notGuided }}" hint-placeholder-val="{{ false }}">
<p class="mb-kicker" style="margin-top: 14px">Settings, by stage</p>
<p class="mb-note">{{ leftNote }}</p>
<sc-for list="{{ groups }}" as="g" hint-placeholder-count="4">
<section class="mb-sec" data-tour="group-{{ g.key }}">
<button type="button" class="mb-sech" aria-expanded="{{ g.open }}" onClick="{{ g.toggle }}">@CHEV@<span class="mb-sect">{{ g.title }}</span><span class="mb-secs">{{ g.stagesS }}</span></button>
<sc-if value="{{ g.open }}" hint-placeholder-val="{{ true }}">
<sc-for list="{{ g.items }}" as="c" hint-placeholder-count="4">@ITEMC@</sc-for>
</sc-if>
</section>
</sc-for>
</sc-if>
</aside>
<aside class="glass mb-right" aria-label="Inspector" data-tour="inspector">
<sc-if value="{{ showCard }}" hint-placeholder-val="{{ false }}">
<div class="mb-card" data-tour="card">
<p class="mb-kicker">{{ cardTitle }}</p>
<p class="mb-valid" style="color: {{ cfgValidCol }}">{{ cfgValidText }}</p>
<sc-for list="{{ cfgProbs }}" as="pr" hint-placeholder-count="1"><p class="mb-prob">{{ pr.text }}</p></sc-for>
<pre class="mb-pre">{{ cfgJson }}</pre>
<p class="mb-rule">{{ cfgRule }}</p>
<div class="mb-rfoot"><button type="button" class="mb-chip" onClick="{{ copyCfg }}">{{ copyLabel }}</button></div>
</div>
</sc-if>
<p class="mb-kicker">Inspector</p>
<sc-if value="{{ insNone }}" hint-placeholder-val="{{ true }}">
<h2 class="mb-h2">How a recording becomes windows</h2>
<p class="mb-dp">@OVER@</p>
</sc-if>
<sc-if value="{{ insParam }}" hint-placeholder-val="{{ false }}"><div data-tour="explain">
<h2 class="mb-h2">@PTITLE@</h2>
<div class="mb-nums"><div class="mb-ctlh" style="padding: 7px 0"><span class="mb-ctln">Value</span><span class="mb-ctlv">{{ pValue }}</span></div></div>
<sc-if value="{{ hasUnit }}" hint-placeholder-val="{{ false }}"><p class="mb-code">unit: {{ pUnit }}</p></sc-if>
<p class="mb-ctlnote" style="color: {{ pStatusCol }}">{{ pStatus }}</p>
<sc-if value="{{ hasDerived }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote" style="color: var(--accent)">@DERIV@</p></sc-if>
<sc-for list="{{ pSections }}" as="x" hint-placeholder-count="4"><p class="mb-dl">{{ x.label }}</p><p class="mb-dp">@XTEXT@</p></sc-for>
<p class="mb-dl">Drawn in</p>
<div class="mb-rfoot"><sc-for list="{{ pStages }}" as="q" hint-placeholder-count="2"><button type="button" class="mb-chip" onClick="{{ q.go }}">{{ q.label }}</button></sc-for><button type="button" class="mb-chip" onClick="{{ pBack }}">Back</button></div>
</div></sc-if>
<sc-if value="{{ insStage }}" hint-placeholder-val="{{ false }}">
<h2 class="mb-h2">{{ sTitle }}</h2>
<p class="mb-dp">@SPLAIN@</p>
<sc-if value="{{ hasNote }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">@SNOTE@</p></sc-if>
<sc-if value="{{ hasRegions }}" hint-placeholder-val="{{ false }}"><p class="mb-dl">Region drawn</p><div class="mb-segs" role="group" aria-label="Region drawn"><sc-for list="{{ regions }}" as="q" hint-placeholder-count="9">@CHIPQ@</sc-for></div></sc-if>
<sc-if value="{{ hasReads }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">What it reads</p><sc-for list="{{ sReads }}" as="r" hint-placeholder-count="3">@ITEMR@</sc-for></sc-if>
<sc-if value="{{ hasMath }}" hint-placeholder-val="{{ false }}">
<p class="mb-dl">In formulas</p><sc-for list="{{ sMath }}" as="m" hint-placeholder-count="3"><p class="mb-math">@MATH@</p></sc-for>
<p class="mb-dl">Where the code does it</p><p class="mb-code">{{ sCode }}</p>
</sc-if>
<sc-if value="{{ hasRefuse }}" hint-placeholder-val="{{ false }}"><p class="mb-dl">What the code refuses</p><sc-for list="{{ sRefuse }}" as="m" hint-placeholder-count="2"><p class="mb-prob">@MATH@</p></sc-for></sc-if>
<div class="mb-rfoot" data-tour="stage-nav"><sc-if value="{{ canPrev }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ prev }}">Previous stage</button></sc-if><sc-if value="{{ canNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ next }}">Next stage</button></sc-if><button type="button" class="mb-chip" onClick="{{ overview }}">Overview</button></div>
</sc-if>
<p class="mb-draft">The signal is synthetic and made in this page from a fixed seed (illustrative). The rules applied to it are the code’s (sbitool/windows.py, the extractor’s channel_subset_extraction.py, hpc/dsn/generate_burst_data.py, SpikeInterface’s by_channel detection), ported to this page and compared with the code on the same signal.</p>
</aside>
<footer class="glass mb-hud" aria-label="Live numbers" data-tour="hud">
<sc-for list="{{ hud }}" as="h" hint-placeholder-count="5"><span style="display: inline-flex; align-items: center; gap: 4px"><button type="button" class="mb-hb" onClick="{{ h.go }}"><span class="mb-hk">{{ h.k }}</span><span class="mb-hv">{{ h.v }}</span><span class="mb-hs">@HS@</span></button><sc-if value="{{ h.hasInfo }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-info" aria-label="{{ h.infoAria }}" onClick="{{ h.info }}">i</button></sc-if></span></sc-for>
<sc-if value="{{ hasRefused }}" hint-placeholder-val="{{ false }}"><span class="mb-hprob">{{ hudRefused }}</span></sc-if>
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="mb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="glass mb-coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="mb-kicker">{{ tTitle }} · {{ tCount }}</p>
<h2 class="mb-h2" style="font-size: 17px">{{ tStepTitle }}</h2>
<p class="mb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="mb-ctlnote" style="color: var(--accent)">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="mb-rfoot"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-chip" onClick="{{ tDo }}" style="background: var(--accent); color: var(--on-accent); border-color: var(--accent)">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-chip" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-chip" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="mb-chip" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
for tok, val in (('@MARK@', MARK), ('@TOPQ@', TOPCHIP.replace('@V@', 'q')), ('@PLAY@', PLAY), ('@TCAP@', seg('t.captionS')),
                 ('@CHEV@', CHEV), ('@ITEMC@', item('c', 'ctl')), ('@ITEMR@', item('r', 'read')), ('@OVER@', seg('overviewS')),
                 ('@PTITLE@', seg('pTitleS')), ('@XTEXT@', seg('x.textS')), ('@SPLAIN@', seg('sPlainS')), ('@SNOTE@', seg('sNoteS')),
                 ('@CHIPQ@', CHIP.replace('@V@', 'q')), ('@TDATA@', seg('tourDataS')), ('@TTEXT@', seg('tTextS')), ('@MATH@', seg('m.s')), ('@HS@', seg('h.sS')), ('@DERIV@', seg('derivedS', 'dg'))):
    MARKUP = MARKUP.replace(tok, val)
assert '@' not in MARKUP.replace('aria-label', ''), 'a token was left'

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "model": {"editor": "enum", "options": ["existing", "preparing"], "default": "existing"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Preprocessing explained: from a recording to the windows the model reads</title>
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
out = OUT + '/Preprocess.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; explanations from', EXPLAIN)
