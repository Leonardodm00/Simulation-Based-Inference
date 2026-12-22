"""Generates the model builder (D-195, D-199; D-232: two modes, Search ranges and Model; D-314: the kit's look, the one the user
chose of D-250 V19's two) as ONE canvas frame, Builder.dc.html. The page stands under the kit's top bar (kitTopbar), and its
controls, cards and type are the kit's: the templates below carry the kit's classes (kt-, kit.css) directly, with the builder's
own (mb-, rg-, mv-, pb-, tr-) for its places and its own controls. The kit's shared parts (shared/kit/kit_parts.js, inlined
unchanged): the settings menu, the Viewer link and the Layouts menu (kitTopbar), the information "i" (the kit's drawing), the
status marks, Problems, the tutorials' list and coach card, the formatter (kit_draw.js), the focus ring and sentence-case
headings (D-246 U3 to U13).
The 3-D engine (engine_*.js) and the architecture port (arch.js) are inlined into the component class; Three.js r187 is
loaded from the canvas asset uploaded on 2026-11-28.  Usage: python3 gen_builder.py [<out_dir> [<explain.json>]]; BUILDER_OUT names the work folder (tours in, frame out)"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'          # this folder: the sources
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
THREE_URL = '/_blob/17c0a0dc284869b7baed0a48de8ee9ee'
WORK = os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build')   # generated, not in the repository
OUT = sys.argv[1] if len(sys.argv) > 1 else WORK + '/project'
SHARED = PROTO + 'frames/shared/'
sys.path.insert(0, SHARED + 'kit')
import kit_build  # noqa: E402

# the explanations' texts (D-202): an optional second argument, else texts/explain.json if it exists, else the stub
if len(sys.argv) > 2:
    EXPLAIN = sys.argv[2]
elif os.path.exists(PROTO + 'frames/texts/explain.json'):
    EXPLAIN = PROTO + 'frames/texts/explain.json'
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
logic = read('frame_logic.js').replace('/*PARTS*/', read('frame_parts.js').split('// ASCII only.\n', 1)[1].rstrip()).replace('/*ARCH*/', arch).replace('/*ENGINE*/', engine).replace('/*SPACEMETHODS*/', space_methods)
logic = logic.replace('/*EXPLAIN_RT*/', rt).replace('/*EXPLAIN_DB*/', xdb).replace('/*NAMES*/', names)
TOURS_PATH = WORK + '/tours/builder.tours.json'   # written by tours_src.py
trt = open(SHARED + 'tour_rt.js', encoding='utf8').read()
trt = trt[trt.index('function tourList('):trt.index('if (typeof module')].rstrip()
tours = json.dumps(json.load(open(TOURS_PATH, encoding='utf8')), ensure_ascii=False, separators=(',', ':'))
assert '{{' not in tours and '</' not in tours, 'the tours cannot be inlined'
logic = logic.replace('/*TOUR_RT*/', trt).replace('/*TOURS*/', tours)
for tok in ('/*EXPLAIN_RT*/', '/*EXPLAIN_DB*/', '/*NAMES*/', '/*TOUR_RT*/', '/*TOURS*/'):
    assert tok not in logic
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

GLASS = {'forest': 'rgba(251,248,245,.82)', 'teal': 'rgba(251,248,245,.82)', 'rose': 'rgba(14,14,14,.70)', 'olive': 'rgba(14,14,14,.70)'}
pal_css = '\n'.join('.pal-%s{--glass:%s}' % kv for kv in GLASS.items())   # the palettes themselves: kit_build.parts_css()
MONO = "'JetBrains Mono',ui-monospace,monospace"
# The page's CSS, after the kit's stylesheet (kit_build.parts_css()): the places of the panels, the builder's own controls (the
# two-headed range, the disclosures, the map) and, on the kit's classes, only what a place needs. Lato 400 and 700 only (G1).
# Two panels at the sides and the drawing between them from 1100 px up; below, the panels stack under the drawing.
# Tokens: @MONO@, @PALS@, @KITFOCUS@.
CSS = """body{margin:0}
a{color:var(--accent)}a:hover{color:var(--ink)}
@PALS@
.mb{--lw:390px;--rw:354px;position:relative;width:100%;height:100vh;min-height:720px;background:var(--ground);color:var(--ink);font-family:Lato,system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s}
sc-if,sc-for{display:contents}
.mb-stage{position:absolute;inset:0}
.mb-canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab;outline:none}
.mb-kbar{position:absolute;top:0;left:0;right:0;z-index:6}
.mb-left{position:absolute;top:58px;left:14px;bottom:112px;width:var(--lw);display:block;overflow-x:visible;overflow-y:auto;padding:10px 14px;box-sizing:border-box;z-index:2}
.mb-right{position:absolute;top:58px;right:14px;bottom:112px;width:var(--rw);display:block;overflow-x:visible;overflow-y:auto;padding:10px 14px 12px;box-sizing:border-box;z-index:2}
.mb-hud{position:absolute;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);bottom:14px;min-height:84px;display:flex;flex-direction:row;align-items:center;gap:8px 20px;padding:10px 18px;flex-wrap:wrap;overflow:visible;box-sizing:border-box;z-index:2}
.mb-rbar{position:absolute;top:80px;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);display:flex;justify-content:center;pointer-events:none;z-index:3}
.mb-rbar>*{pointer-events:auto}
/* the legend's padding and type sizes set its height, hence the free view's top and the range's framing (D-234): do not change */
.mb-rleg{display:flex;flex-direction:row;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 14px;padding:8px 4px 8px 12px;max-width:100%;overflow:visible;box-sizing:border-box}
.mb-rleg .kt-lgi{font-size:13px}
.mb-rleg .kt-mono{font-size:12.5px}
.mb-swl{width:14px;height:8px;border-radius:2px;border:1.5px solid var(--muted);box-sizing:border-box}
.mb-swl.hi{border-color:var(--accent)}
.mb-vt{display:flex;flex-direction:row;align-items:center;flex-wrap:wrap;justify-content:center;gap:4px;padding:4px;max-width:100%;overflow:visible;box-sizing:border-box}
.mb-vt .kt-chip{display:inline-flex;align-items:center;gap:6px}
.kt-top>.kt-route{flex:none;margin:0}
.kt-top>.kt-route .kt-seg{flex:none;padding:0 10px}
.mb-kick{display:block;margin:0 0 6px}
.mb-knote{margin:0 0 8px}
.mb-kh{margin:2px 0 8px}
.mb-sec{border-top:1px solid var(--hair);padding:2px 0}
.mb-sech{display:flex;align-items:center;gap:9px;width:100%;background:none;border:0;color:var(--ink);font:inherit;padding:6px 2px;cursor:pointer;min-height:36px;text-align:left}
.mb-sech svg{transition:transform .3s ease;flex:none}
.mb-sect{font-size:12.5px;font-weight:700}
.mb-secs{font-size:11px;color:var(--muted);font-family:@MONO@;margin-left:auto;white-space:nowrap}
.mb-segs{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.mb-dlr{display:flex;align-items:center;justify-content:space-between;gap:8px}
.mb-nums{margin-top:12px;border-top:1px solid var(--hair)}
.mb-kv{align-items:center;min-height:28px}
.mb-kv .mb-ctlr{justify-content:flex-end}
.mb-list{display:flex;flex-direction:column;gap:2px}
.mb-kitem{display:grid;grid-template-columns:1fr auto;gap:1px 10px;min-height:34px;padding:4px 6px;height:auto}
.mb-itn{font-size:12.5px}
.mb-its{grid-column:1/2;font-size:11px;color:var(--muted);font-family:@MONO@}
.mb-itp{grid-column:2/3;grid-row:1/3;font-size:11px;font-family:@MONO@;color:var(--accent)}
.mb-notes{margin-top:14px;display:flex;flex-direction:column;gap:8px}
.mb-noteb{font-weight:700}
.mb-rfoot{margin-top:14px;display:flex;flex-wrap:wrap;gap:8px}
.mb-hb{display:flex;flex-direction:column;gap:1px;min-width:0}
.mb-hk{margin:0;font-size:10.5px;font-weight:700;color:var(--muted)}
.mb-hv{margin:0;font-size:24px;font-weight:700;letter-spacing:-.02em;font-family:@MONO@;color:var(--accent)}
.mb-hm{margin:0;font-size:14px;font-family:@MONO@}
.mb-hs{margin:0;font-size:11.5px;color:var(--muted)}
.mb-hwide{flex:1}
.mb-warn{display:inline-flex;align-items:center;gap:6px;background:transparent;font:inherit;font-size:13px;font-weight:700;padding:0 14px;min-height:38px;border-radius:11px;cursor:pointer}
.mb .mb-warn{border:1px solid var(--flag);color:var(--flag)}   /* two classes: the kit's button hover does not take the border's colour */
.mb-wico{display:inline-flex;margin:0 0 0 -6px}
.mb-wico:empty{display:none}
.mb-hcnt{display:inline-flex;align-items:center}
.mb-hcnt:not(:empty){min-height:40px}   /* the bottom panel's height, hence the free view (D-234): do not change */
.mb-hcnt .kt-probs{width:auto;margin:0}
.kt-tip{z-index:4}
.mb-err{position:absolute;left:calc(50% + (var(--lw) - var(--rw)) / 2);top:50%;transform:translate(-50%,-50%);width:max-content;max-width:calc(100% - var(--lw) - var(--rw) - 80px);box-sizing:border-box;margin:0;padding:12px 16px;border-radius:12px;background:var(--glass);border:1px solid var(--flag);color:var(--flag);font-size:13px;line-height:1.45;z-index:1}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.mb-left::-webkit-scrollbar,.mb-right::-webkit-scrollbar{width:8px}
.mb-left::-webkit-scrollbar-thumb,.mb-right::-webkit-scrollbar-thumb{background:var(--hair2);border-radius:4px}
.mb-prob{margin:6px 0 0;font-size:11.5px;line-height:1.45}
.mb-card{padding:0 0 14px;margin-bottom:14px;border-bottom:1px solid var(--hair)}
.mb-valid{margin:0 0 4px;font-size:13.5px;font-weight:700;line-height:1.45}
.mb-kpre{max-height:340px;overflow:auto}
.mb-ctlr{display:inline-flex;align-items:center;gap:2px;min-width:0}
.mb-autht{font-size:12px;line-height:1.4;text-align:right}
.mb-exh{display:flex;align-items:center;justify-content:space-between;gap:10px}
.mb-exu{font-size:14px;color:var(--muted)}
.mb-crumbs{display:flex;align-items:center;flex-wrap:wrap;gap:0 2px;margin:-2px 0 8px -4px}
.mb-sep{color:var(--muted);font-size:12px}
/* the ranges (D-232 V4.2): one grid per row -- the name, then the minimum, the slider with two heads, the maximum */
.rg-grp{border-top:1px solid var(--hair)}
.rg-row{padding:8px 0 10px;border-top:1px solid var(--hair)}
.rg-row:has(.rg-rov){padding:3px 0}
.rg-row:has(.rg-rov) .rg-head{grid-template-columns:minmax(min-content,1fr) auto auto}   /* a long value wraps: it never takes the name's place */
.rg-rows>.rg-row:first-child{border-top:0}
.rg-head{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;column-gap:8px;min-height:34px}
.rg-name{font-size:12.5px;line-height:1.3;min-width:0}
.rg-scale{margin-left:7px;font-family:@MONO@;font-size:10.5px;color:var(--muted);white-space:nowrap}
.rg-rov{font-family:@MONO@;font-size:12px;color:var(--ink);text-align:right;text-wrap:balance}
.rg-st{margin:0;font-size:11.5px;color:var(--muted)}
.rg-sw{display:inline-flex;align-items:center;gap:7px;min-height:28px;padding:0 4px 0 2px;border:0;border-radius:4px;background:transparent;color:var(--muted);font:inherit;font-size:11.5px;cursor:pointer;white-space:nowrap}
.rg-sw:hover{color:var(--ink)}
.rg-swt{position:relative;width:28px;height:16px;border-radius:8px;background:var(--hair2);transition:background .2s;flex:none}
.rg-swk{position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:var(--ground);transition:left .2s}
.rg-sw[aria-checked="true"]{color:var(--ink)}
.rg-sw[aria-checked="true"] .rg-swt{background:var(--accent)}
.rg-sw[aria-checked="true"] .rg-swk{left:14px}
.rg-body{display:grid;grid-template-columns:62px minmax(0,1fr) 62px;align-items:center;column-gap:10px;margin-top:4px}
.rg-body1{grid-template-columns:62px minmax(0,1fr)}
.rg-numk{width:100%;box-sizing:border-box;text-align:center;min-height:30px}
.rg-held{font-size:11.5px;color:var(--muted)}
.rg-dual{position:relative;height:34px}
.rg-track{position:absolute;left:9px;right:9px;top:16px;height:2px;border-radius:1px;background:var(--line);pointer-events:none}
.rg-inner{position:absolute;left:9px;right:9px;top:0;bottom:0;pointer-events:none}
.rg-band{position:absolute;top:16px;height:2px;border-radius:1px;background:var(--accent)}
.rg-codeb{position:absolute;top:22px;height:2px;border-radius:1px;background:var(--muted);opacity:.6}
.rg-r2{-webkit-appearance:none;appearance:none;position:absolute;left:0;top:0;width:100%;height:34px;margin:0;background:transparent;pointer-events:none;outline:none}
.rg-r2::-webkit-slider-runnable-track{height:34px;background:transparent}
.rg-r2::-moz-range-track{height:4px;background:transparent}
.rg-r2::-webkit-slider-thumb{-webkit-appearance:none;pointer-events:auto;width:14px;height:14px;margin-top:10px;border-radius:50%;background:var(--accent);border:2px solid var(--surface);box-shadow:0 0 0 1px var(--accent);cursor:grab;transition:transform .15s}
.rg-r2::-webkit-slider-thumb:hover{transform:scale(1.12)}
.rg-r2::-moz-range-thumb{pointer-events:auto;width:10px;height:10px;border-radius:50%;background:var(--accent);border:2px solid var(--surface);box-shadow:0 0 0 1px var(--accent);cursor:grab}
.rg-r2:focus-visible::-moz-range-thumb{@KITFOCUS@}
.rg-r2:focus-visible::-webkit-slider-thumb{box-shadow:0 0 0 2px var(--surface),0 0 0 4px var(--accent)}
.rg-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
.rg-diff{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--accent);margin:0 0 2px 7px;vertical-align:middle}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.rg-reset{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:4px 0 10px}
.rg-resetn{font-size:11.5px;color:var(--muted);line-height:1.35;flex:1 1 140px;min-width:0}
.rg-ask{display:flex;flex-wrap:wrap;align-items:center;gap:6px;width:100%;padding:8px 10px;border-radius:4px;background:var(--sel);font-size:12px;box-sizing:border-box}
.rg-ask>span{flex:1 1 100%}
.pb{margin:0 0 14px}
.pb-h0{margin-top:2px}
.mb-kvalid{color:var(--ink)}
.tr{margin:0 0 12px}
.tr-nums{margin-top:2px}
.tr-row{cursor:help}
.tr-row:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.tr-tip{margin:0;padding:4px 0 6px;font-family:@MONO@;font-size:11px;line-height:1.4;color:var(--muted);border-bottom:1px solid var(--hair);overflow-wrap:anywhere}
.rg-sgt{font-size:11px;color:var(--muted)}
.rg-sg{display:inline-flex;align-items:baseline;gap:6px;border:1px dashed var(--hair2);background:transparent;color:var(--ink);font:inherit;border-radius:9px;padding:0 9px;min-height:30px;cursor:pointer}
.rg-sg:hover{border-color:var(--accent);background:var(--sel)}
.rg-sgk{font-size:10.5px;font-weight:700;color:var(--accent)}
.rg-sgl{font-family:@MONO@;font-size:12px}
.rg-why{margin:4px 0 0;font-size:11px;line-height:1.4;color:var(--muted)}
.rg-fix{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;font-size:12.5px;padding:6px 0;border-bottom:1px solid var(--hair)}
/* the model's values, read only (D-232 V4.5) */
.mv-row{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;column-gap:8px;min-height:36px;border-top:1px dashed var(--hair)}
.mv-n{font-size:12.5px;line-height:1.3}
.mv-v{font-family:@MONO@;font-size:12px;color:var(--ink);text-align:right;white-space:nowrap}
.mv-gt{margin:0 0 8px;font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-ihead{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 12px}
.mb-map{margin-top:6px;display:flex;flex-direction:column;gap:1px}
.mb-maprow{display:flex;align-items:center;gap:1px}
.mb-mapy{width:12px;flex:none;margin-right:5px;font-size:10px;color:var(--muted);font-family:@MONO@;text-align:right}
.mb-cell{flex:1 1 0;min-width:0;height:13px;border-radius:2px;display:grid;place-items:center}
.mb-celld{width:4px;height:4px;border-radius:50%}
.mb-mapx{display:flex;justify-content:space-between;margin:4px 0 0 17px;font-size:10px;color:var(--muted);font-family:@MONO@}
.mb-view{position:absolute;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);top:136px;bottom:112px;pointer-events:none}
.mb-still *,.mb-still *::before,.mb-still *::after{animation:none!important;transition:none!important}
@media (max-width:1279px){.mb{--lw:370px;--rw:320px}.mb-hv{font-size:19px}.mb-hud{gap:6px 14px;padding:10px 14px}.mb-hwide{flex:1 1 100%}}
@media (max-width:1099px){
.mb{height:auto;min-height:0;overflow:visible;display:flex;flex-direction:column}
.mb-kbar{position:relative;order:0}
.mb-stage{position:relative;height:64vh;min-height:420px;order:1}
.mb-view{left:0;right:0;top:56px;bottom:0}
.mb-rbar{top:10px;left:12px;right:12px}
.mb-err{left:50%;max-width:calc(100% - 40px)}
.mb-hud{position:relative;left:auto;right:auto;bottom:auto;margin:12px;order:2;min-height:0}
.mb-left{position:relative;top:auto;left:auto;bottom:auto;width:auto;margin:0 12px 12px;order:3}
.mb-right{position:relative;top:auto;right:auto;bottom:auto;width:auto;margin:0 12px 12px;order:4}
}
@media (prefers-reduced-motion:reduce){.mb-sech svg{transition:none}}"""
# the kit's focus ring (kit.css, the rule of its buttons and chips), for the one place that rule cannot reach: a slider's head in Firefox
KITFOCUS = re.search(r'\.kt-chip:focus-visible\{([^}]+)\}', kit_build.read(SHARED + 'kit/kit.css')).group(1)
CSS = CSS.replace('@PALS@', pal_css).replace('@KITFOCUS@', KITFOCUS).replace('@MONO@', MONO)
assert not re.search(r'font-weight:\s*(500|600)', CSS), 'G1: Lato has 400 and 700 only'


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


CHEV = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" style="transform: {{ @V@.chev }}"><path d="M5 3l4 4-4 4" '
        'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>')
ARROW = ('<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M3 7h8M8 4l3 3-3 3" fill="none" '
         'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg>')
PLAY = ('<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 2l7 4-7 4z" fill="currentColor"></path></svg>')


def ibtn(v):
    """The "i" button of a parameter (D-202): the kit's drawing of the small "i" (U8, kit_markup.html's kt-ib kt-exi); it
    selects the parameter and the right panel's card explains it, as before. Shown only with the explanations on (V1, U13)."""
    pre = v + '.' if v else ''
    return ('<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><button type="button" class="kt-ib kt-exi" aria-label="{{ %sexAria }}" '
            'title="{{ %sexAria }}" onClick="{{ %sex }}">%s</button></sc-if>' % (pre, pre, pre, kit_build.ICONS['INFO']))


def chip(label_html, pressed, on, tour, extra=''):
    """A chip of the view: the kit's (its pressed state is drawn from aria-pressed)."""
    return ('<button type="button" class="kt-chip" data-tour="%s" aria-pressed="{{ %s }}" onClick="{{ %s }}"%s>%s</button>'
            % (tour, pressed, on, extra, label_html))


CHIPBTN = '<button type="button" class="kt-chip" aria-pressed="{{ @V@.on }}" onClick="{{ @V@.pick }}">{{ @V@.label }}</button>'


def num(f):
    """A number field beside a slider, or a held value: typed text kept until Enter or leaving the field."""
    return ('<input class="kt-num rg-numk" type="text" inputmode="decimal" spellcheck="false" autocomplete="off" value="{{ %s.t }}" '
            'onChange="{{ %s.input }}" onBlur="{{ %s.commit }}" onKeyDown="{{ %s.key }}" aria-label="{{ %s.aria }}">' % (f, f, f, f, f))


# --- the ranges (left panel in "Search ranges"): start, searches, then the groups of rows
ROW = """<div class="rg-row" data-tour="{{ x.tour }}">
<div class="rg-head"><span class="rg-name">@XLABEL@<sc-if value="{{ x.differs }}" hint-placeholder-val="{{ false }}"><span class="rg-diff" role="img" aria-label="{{ x.differsAria }}" title="{{ x.differsAria }}"></span></sc-if><sc-if value="{{ x.hasScale }}" hint-placeholder-val="{{ false }}"><span class="rg-scale">{{ x.scale }}</span></sc-if></span>
<sc-if value="{{ x.isRO }}" hint-placeholder-val="{{ false }}"><span class="rg-rov">{{ x.roText }}</span></sc-if>
<sc-if value="{{ x.swOn }}" hint-placeholder-val="{{ true }}"><button type="button" role="switch" class="rg-sw" aria-checked="{{ x.swChecked }}" aria-label="{{ x.swAria }}" onClick="{{ x.swToggle }}"><span class="rg-swt" aria-hidden="true"><span class="rg-swk"></span></span><span>Search this</span></button></sc-if>
@IX@</div>
<sc-if value="{{ x.hasStatus }}" hint-placeholder-val="{{ false }}"><p class="rg-st">{{ x.status }}</p></sc-if>
<sc-if value="{{ x.rangeOn }}" hint-placeholder-val="{{ true }}"><div class="rg-body">@FLO@<div class="rg-dual"><div class="rg-track"></div><div class="rg-inner"><div class="rg-codeb" style="left: {{ x.codeL }}%; width: {{ x.codeW }}%"></div><div class="rg-band" style="left: {{ x.bandL }}%; width: {{ x.bandW }}%"></div></div><input class="rg-r2" type="range" min="{{ x.min }}" max="{{ x.max }}" step="{{ x.step }}" value="{{ x.uLo }}" onChange="{{ x.setLo }}" aria-label="{{ x.ariaLo }}" aria-valuetext="{{ x.vtLo }}" aria-describedby="{{ x.codeId }}" style="z-index: {{ x.zLo }}"><input class="rg-r2" type="range" min="{{ x.min }}" max="{{ x.max }}" step="{{ x.step }}" value="{{ x.uHi }}" onChange="{{ x.setHi }}" aria-label="{{ x.ariaHi }}" aria-valuetext="{{ x.vtHi }}" aria-describedby="{{ x.codeId }}" style="z-index: {{ x.zHi }}"><span class="sr-only" id="{{ x.codeId }}">{{ x.codeDesc }}</span></div>@FHI@</div></sc-if>
<sc-if value="{{ x.valOn }}" hint-placeholder-val="{{ false }}"><div class="rg-body rg-body1">@FV@<span class="rg-held">{{ x.valNote }}</span></div></sc-if>
<sc-if value="{{ x.catOn }}" hint-placeholder-val="{{ false }}"><div class="rg-chips" role="group" aria-label="{{ x.catAria }}"><sc-for list="{{ x.levels }}" as="l" hint-placeholder-count="2">@CHIPL@</sc-for></div></sc-if>
<sc-if value="{{ x.hasProb }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ x.probs }}" as="pr" hint-placeholder-count="1"><p class="mb-prob" style="color: {{ pr.col }}">{{ pr.text }}</p></sc-for></sc-if>
</div>"""
ROW = (ROW.replace('@XLABEL@', seg('x.labelS')).replace('@IX@', ibtn('x')).replace('@FLO@', num('x.fLo')).replace('@FHI@', num('x.fHi'))
       .replace('@FV@', num('x.fV')).replace('@CHIPL@', CHIPBTN.replace('@V@', 'l')))
LEFT_RANGES = """<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}">
<p class="kt-cht mb-kick">Search ranges</p>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note mb-knote">{{ rgIntro }}</p></sc-if>
<sc-if value="{{ resetOn }}" hint-placeholder-val="{{ true }}"><div class="rg-reset" data-tour="ranges-reset-bar">
<button type="button" class="kt-btn" id="ranges-reset" data-tour="ranges-reset" disabled="{{ resetDis }}" aria-disabled="{{ resetDis }}" onClick="{{ resetGo }}">{{ resetLabel }}</button><span class="kt-note rg-resetn">{{ resetNote }}</span>
<sc-if value="{{ resetAsk }}" hint-placeholder-val="{{ false }}"><div class="rg-ask" role="group" aria-label="Confirm the reset"><span>{{ resetAskText }}</span><button type="button" class="kt-btn" id="ranges-reset-yes" onClick="{{ resetYes }}">Reset</button><button type="button" class="kt-btn" onClick="{{ resetNo }}">Keep them</button></div></sc-if>
</div></sc-if>
<div data-tour="sp-searches"><div class="mb-dlr"><p class="kt-dl">Searches</p>@ICAMP@</div>
<div class="mb-segs" role="group" aria-label="Searches"><sc-for list="{{ spCamps }}" as="cq" hint-placeholder-count="3">@CHIPC@</sc-for></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note">{{ spCampNote }}</p></sc-if></div>
<div data-tour="rg-groups" style="margin-top: 12px">
<sc-for list="{{ rgGroups }}" as="g" hint-placeholder-count="3">
<section class="rg-grp" data-tour="{{ g.tour }}">
<button type="button" class="mb-sech" aria-expanded="{{ g.open }}" onClick="{{ g.toggle }}">@CHEVG@<span class="mb-sect">{{ g.title }}</span><span class="mb-secs">{{ g.count }}</span></button>
<sc-if value="{{ g.open }}" hint-placeholder-val="{{ true }}"><div class="rg-rows">
<sc-for list="{{ g.subs }}" as="sb" hint-placeholder-count="1"><sc-if value="{{ sb.hasTitle }}" hint-placeholder-val="{{ false }}"><p class="kt-grp">{{ sb.title }}</p></sc-if>
<sc-for list="{{ sb.rows }}" as="x" hint-placeholder-count="4">@ROW@</sc-for></sc-for>
<sc-if value="{{ g.hasMap }}" hint-placeholder-val="{{ false }}"><div data-tour="sp-map"><p class="kt-grp">Encoder size over depth and multiplier</p>
<div class="mb-map" role="img" aria-label="Encoder parameters over depth and width multiplier; your ranges outlined"><sc-for list="{{ mapRows }}" as="row" hint-placeholder-count="6"><div class="mb-maprow"><span class="mb-mapy">{{ row.d }}</span><sc-for list="{{ row.cells }}" as="cl" hint-placeholder-count="25"><span class="mb-cell" style="background: {{ cl.bg }}; box-shadow: {{ cl.ring }}; opacity: {{ cl.op }}"><sc-if value="{{ cl.dot }}" hint-placeholder-val="{{ false }}"><span class="mb-celld" style="background: {{ cl.dotC }}"></span></sc-if></span></sc-for></div></sc-for>
<div class="mb-mapx"><span>&#215;1.2</span><span>multiplier</span><span>&#215;3.6</span></div></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note">{{ mapNote }}</p></sc-if></div></sc-if>
<sc-if value="{{ g.hasGpNote }}" hint-placeholder-val="{{ false }}"><div data-tour="sp-gp"><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note">{{ gpNote }}</p></sc-if>
<sc-if value="{{ gpEdit }}" hint-placeholder-val="{{ true }}"><div class="mb-rfoot"><button type="button" class="kt-btn" onClick="{{ gpSugg }}">{{ gpSuggLabel }}</button></div></sc-if></div></sc-if>
<sc-if value="{{ g.hasFixed }}" hint-placeholder-val="{{ false }}"><p class="kt-grp">Fixed by the plan</p>
<div class="mb-nums" data-tour="sp-fixed" style="margin-top: 4px"><sc-for list="{{ spFixed }}" as="f" hint-placeholder-count="8"><div class="kt-kv mb-kv"><span>{{ f.k }}</span><span class="mb-ctlr"><span>{{ f.v }}</span>@IF@</span></div></sc-for></div></sc-if>
</div></sc-if>
</section>
</sc-for>
</div>
</sc-if>"""
LEFT_RANGES = (LEFT_RANGES.replace('@ROW@', ROW).replace('@CHIPC@', CHIPBTN.replace('@V@', 'cq'))
               .replace('@ICAMP@', ibtn('spCampI')).replace('@IF@', ibtn('f')).replace('@CHEVG@', CHEV.replace('@V@', 'g')))
LEFT_MODEL = """<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<div data-tour="model-values">
<p class="kt-cht mb-kick">Model</p>
<h2 class="kt-sht mb-kh">{{ modelTitle }}</h2>
<sc-if value="{{ instOn }}" hint-placeholder-val="{{ false }}">
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note mb-knote">{{ instNote }}</p></sc-if>
<div class="mb-ihead"><button type="button" class="kt-btn" data-tour="inst-another" onClick="{{ instAnother }}">Another</button><button type="button" class="kt-btn" data-tour="inst-back" onClick="{{ instBack }}">Back to the ranges</button></div>
</sc-if>
<sc-if value="{{ loaded }}" hint-placeholder-val="{{ false }}"><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note mb-knote kt-res">{{ loadedNote }}</p></sc-if></sc-if>
<sc-for list="{{ sections }}" as="sec" hint-placeholder-count="5">
<section class="mb-sec" data-tour="{{ sec.tour }}">
<button type="button" class="mb-sech" aria-expanded="{{ sec.open }}" onClick="{{ sec.toggle }}">@CHEVS@<span class="mb-sect">{{ sec.title }}</span><span class="mb-secs">@SECSUB@</span></button>
<sc-if value="{{ sec.open }}" hint-placeholder-val="{{ true }}">
<sc-for list="{{ sec.items }}" as="c" hint-placeholder-count="4"><div class="mv-row"><span class="mv-n">@CNAME@</span><span class="mv-v">{{ c.value }}</span>@IC@</div>
<sc-if value="{{ c.hasGt }}" hint-placeholder-val="{{ false }}"><p class="mv-gt">@GT@</p></sc-if></sc-for>
</sc-if>
</section>
</sc-for>
</div>
</sc-if>"""
LEFT_MODEL = (LEFT_MODEL.replace('@CHEVS@', CHEV.replace('@V@', 'sec')).replace('@SECSUB@', seg('sec.subS')).replace('@CNAME@', seg('c.nameS'))
              .replace('@IC@', ibtn('c')).replace('@GT@', seg('c.gtS', 'g5')))
EXCARD = """<sc-if value="{{ exOn }}" hint-placeholder-val="{{ false }}">
<div class="mb-card" role="region" aria-label="This setting" data-tour="excard">
<div class="mb-exh"><p class="kt-cht mb-kick">This setting</p><button type="button" class="kt-btn" onClick="{{ exClose }}" aria-label="Close the explanation">Close</button></div>
<h2 class="kt-sht mb-kh">@EXNAME@<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><span class="mb-exu"> &#183; {{ exUnit }}</span></sc-if></h2>
<sc-for list="{{ exSecs }}" as="xs" hint-placeholder-count="4"><p class="kt-dl">{{ xs.label }}</p><p class="kt-dp">@EXTEXT@</p></sc-for>
</div>
</sc-if>""".replace('@EXNAME@', seg('exNameS', 'g6')).replace('@EXTEXT@', seg('xs.textS', 'g7'))
TRROW_SRC = """<div class="kt-kv mb-kv tr-row" tabindex="0" title="{{ tq.tipText }}" onMouseEnter="{{ tq.enter }}" onMouseLeave="{{ tq.leave }}" onFocus="{{ tq.enter }}" onBlur="{{ tq.leave }}"><span>{{ tq.label }}</span><span>{{ tq.value }}</span></div><sc-if value="{{ tq.tip }}" hint-placeholder-val="{{ false }}"><p class="tr-tip" role="note">{{ tq.tipText }}</p></sc-if>"""
SCARD = """<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}">
<div class="mb-card" data-tour="cfg">
<section class="pb" id="problems" data-tour="problems" aria-label="Problems">
<sc-if value="{{ probNone }}" hint-placeholder-val="{{ false }}"><p class="kt-dl pb-h0">{{ probHead0 }}</p><p class="kt-dp mb-kvalid">{{ probNoneText }}</p></sc-if>
<div class="pb-kit" ref="{{ setProbs }}"></div>
</section>
<section class="tr" data-tour="training" aria-label="The GP's search and the training">
<p class="kt-dl">The GP&#8217;s search</p>
<div class="mb-nums tr-nums"><sc-for list="{{ gpRows }}" as="tq" hint-placeholder-count="3">@TRROW@</sc-for></div>
<p class="kt-dl">Training</p>
<div class="mb-nums tr-nums"><sc-for list="{{ trainRows }}" as="tq" hint-placeholder-count="9">@TRROW@</sc-for></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note">{{ trainNote }}</p></sc-if>
</section>
<p class="kt-dl">The search</p>
<div class="mb-nums"><sc-for list="{{ cfgNums }}" as="r" hint-placeholder-count="6"><div class="kt-kv mb-kv"><span>@NK@</span><span>@NV@</span></div></sc-for></div>
<sc-if value="{{ cfgJsonOn }}" hint-placeholder-val="{{ true }}">
<p class="kt-dl">The search keys, for the project&#8217;s configuration</p>
<pre class="kt-pre mb-kpre" data-tour="cfg-json">{{ cfgJson }}</pre>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note">{{ cfgMergeNote }}</p></sc-if>
<div class="mb-rfoot"><button type="button" class="kt-btn" data-tour="cfg-copy" onClick="{{ copyCfg }}">{{ copyLabel }}</button></div>
</sc-if>
<sc-if value="{{ spAuthorOn }}" hint-placeholder-val="{{ false }}">
<p class="kt-dl">What a shared model fixes</p>
<div class="mb-nums" data-tour="cfg-author"><sc-for list="{{ spAuthor }}" as="w" hint-placeholder-count="8"><div class="kt-kv mb-kv"><span>{{ w.k }}</span><span class="mb-ctlr"><span class="mb-autht">@WT@</span>@IW@</span></div></sc-for></div>
</sc-if>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note mb-knote">Checked here with the rules of hpc/pipeline/config.py and hpc/joint/stage4/joint_space.py, ported to this page and compared with the code.</p></sc-if>
</div>
</sc-if>""".replace('@NK@', seg('r.k', 'g1')).replace('@NV@', seg('r.v', 'g2')).replace('@WT@', seg('w.tS', 'g4')).replace('@IW@', ibtn('w')).replace('@TRROW@', TRROW_SRC)
INSPECTOR = """<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<nav class="mb-crumbs" data-tour="crumbs" aria-label="Where you are in the model"><sc-for list="{{ crumbs }}" as="c" hint-placeholder-count="2"><span class="mb-sep" aria-hidden="true" style="display: {{ c.sep }}">/</span><button type="button" class="kt-btn kt-quiet kt-sm" onClick="{{ c.go }}" style="font-weight: {{ c.weight }}">@CRUMB@</button></sc-for></nav>
<p class="kt-cht mb-kick">Inspector</p>
<h2 class="kt-sht mb-kh">@TITLE@</h2>
<sc-if value="{{ hasWhat }}" hint-placeholder-val="{{ true }}"><p class="kt-dl">What it is</p><p class="kt-dp">@WHAT@</p></sc-if>
<sc-if value="{{ hasHere }}" hint-placeholder-val="{{ true }}"><p class="kt-dl">In this model</p><p class="kt-dp">@HERE@</p></sc-if>
<sc-if value="{{ hasWhy }}" hint-placeholder-val="{{ true }}"><p class="kt-dl">Why it is there</p><p class="kt-dp">@WHY@</p></sc-if>
<sc-if value="{{ showNums }}" hint-placeholder-val="{{ true }}"><div class="mb-nums"><sc-for list="{{ nums }}" as="r" hint-placeholder-count="4"><div class="kt-kv mb-kv"><span>@NK@</span><span>@NV@</span></div></sc-for></div></sc-if>
<sc-if value="{{ hasOps }}" hint-placeholder-val="{{ false }}"><p class="kt-dl">Operations, in order</p><div class="mb-list"><sc-for list="{{ ops }}" as="o" hint-placeholder-count="4"><button type="button" class="kt-pli mb-kitem" aria-pressed="{{ o.on }}" onClick="{{ o.go }}" style="background: {{ o.bg }}"><span class="mb-itn">{{ o.name }}</span><span class="mb-its">@OSUB@</span><span class="mb-itp">{{ o.params }}</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasKids }}" hint-placeholder-val="{{ true }}"><p class="kt-dl">Open</p><div class="mb-list"><sc-for list="{{ kids }}" as="k" hint-placeholder-count="4"><button type="button" class="kt-pli mb-kitem" onClick="{{ k.go }}"><span class="mb-itn">@KT@</span><span class="mb-itp">@ARROW@</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasNotes }}" hint-placeholder-val="{{ false }}"><div class="mb-notes"><sc-for list="{{ notes }}" as="n" hint-placeholder-count="1"><p class="kt-res"><span class="mb-noteb" style="color: {{ n.col }}">{{ n.mark }}</span> {{ n.text }}</p></sc-for></div></sc-if>
<sc-if value="{{ canUp }}" hint-placeholder-val="{{ false }}"><div class="mb-rfoot"><button type="button" class="kt-btn" data-tour="up" onClick="{{ up }}">Up one level</button></div></sc-if>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="kt-note mb-knote">Descriptions are drafts written from the code (hpc/dsn/backbone.py, hpc/joint/stage2/joint_model.py, sbi and zuko). The drawing shows the architecture; its cell values, trace and particles are illustrative and computed from nothing.</p></sc-if>
</sc-if>""".replace('@CRUMB@', seg('c.titleS')).replace('@TITLE@', seg('titleS')).replace('@WHAT@', seg('whatS')).replace('@HERE@', seg('hereS')).replace('@WHY@', seg('whyS')).replace('@NK@', seg('r.k', 'g1')).replace('@NV@', seg('r.v', 'g2')).replace('@OSUB@', seg('o.subS')).replace('@KT@', seg('k.titleS')).replace('@ARROW@', ARROW)
MARKUP = """<div class="mb kt-tokens pal-{{ pal }}{{ stillCls }}" data-kit="@KIT@" ref="{{ setRoot }}">
<div class="mb-stage">
<div class="mb-view" data-tour="drawing" aria-hidden="true"></div>
<canvas ref="{{ setCanvas }}" class="mb-canvas" role="img" aria-label="Three-dimensional drawing. In Search ranges: the smallest and the largest architecture of the current ranges, as two outlines. In Model: the model -- the window, the encoder's stem and stages, the head, the embedding on its sphere, the flow's transforms and the posterior; drag to turn, scroll to zoom, click a part to open it."></canvas>
<sc-if value="{{ hasErr }}" hint-placeholder-val="{{ false }}"><p class="mb-err">{{ err }}</p></sc-if>
<sc-if value="{{ tipOn }}" hint-placeholder-val="{{ false }}"><div class="kt-tip" style="left: {{ tipX }}px; top: {{ tipY }}px">@TIP@</div></sc-if>
<div class="mb-rbar" data-tour="render-bar">
<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}"><div class="kt-card mb-rleg" data-tour="render-legend" role="group" aria-label="The drawing: the two ends of the ranges">
<span class="kt-lgi"><span class="mb-swl" aria-hidden="true"></span>smallest<span class="kt-mono kt-mut">{{ rgLoN }}</span></span>
<span class="kt-lgi"><span class="mb-swl hi" aria-hidden="true"></span>largest<span class="kt-mono kt-mut">{{ rgHiN }}</span></span>
<button type="button" class="kt-btn" data-tour="show-instance" onClick="{{ showInstance }}">Show an instance</button>
</div></sc-if>
<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}"><div class="kt-card mb-vt" role="toolbar" aria-label="View" data-tour="view-tools">
@CHIPS@
<button type="button" class="kt-btn" onClick="{{ reset }}">Reset view</button>
</div></sc-if>
</div>
</div>
<div class="mb-kbar" ref="{{ setBar }}"></div>
<aside class="kt-card mb-left" aria-label="The search's ranges, or the model's values" data-tour="left" ref="{{ setLeft }}">
@LEFTR@
@LEFTM@
</aside>
<aside class="kt-card mb-right" aria-label="Inspector" data-tour="inspector">
@EXCARD@
@SCARD@
@INSPECTOR@
</aside>
<footer class="kt-card mb-hud" aria-label="Live numbers" data-tour="hud">
<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<div class="mb-hb"><p class="mb-hk">Parameters per member</p><p class="mb-hv">{{ hudTot }}</p><p class="mb-hs">encoder {{ hudEnc }} &#183; flow {{ hudFlow }}</p></div>
<div class="mb-hb"><p class="mb-hk">All {{ hudM }} members</p><p class="mb-hv">{{ hudAll }}</p><p class="mb-hs">equal-weight mixture</p></div>
<div class="mb-hb mb-hwide"><p class="mb-hk">Length through the encoder</p><p class="mb-hm">{{ hudLen }}</p><p class="mb-hs">receptive field {{ hudRf }} bins</p></div>
<sc-if value="{{ hasWarn }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-btn mb-warn" onClick="{{ showWarn }}"><span class="mb-wico" ref="{{ setWarnIco }}"></span>{{ hudWarn }}</button></sc-if>
</sc-if>
<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}"><sc-for list="{{ hudSpace }}" as="h" hint-placeholder-count="3"><div class="mb-hb"><p class="mb-hk">{{ h.k }}</p><p class="mb-hm">{{ h.v }}</p></div></sc-for><span class="mb-hcnt" ref="{{ setProbCount }}"></span></sc-if>
</footer>
</div>"""
CHIPS = '\n'.join([chip(PLAY + '<span>{{ playLabel }}</span>', 'playing', 'play', 'play', ' aria-disabled="{{ playDis }}" title="{{ playTitle }}"'),
                   chip('Training objective', 'vLoss', 'tLoss', 'chip-loss'),
                   chip('Ensemble', 'vGhosts', 'tGhosts', 'chip-ghosts'),
                   chip('Labels', 'vLabels', 'tLabels', 'chip-labels')])
for k, v in (('@TIP@', seg('tipS')), ('@CHIPS@', CHIPS), ('@LEFTR@', LEFT_RANGES),
             ('@LEFTM@', LEFT_MODEL), ('@EXCARD@', EXCARD), ('@SCARD@', SCARD), ('@INSPECTOR@', INSPECTOR),
             ('@KIT@', kit_build.kit_commit())):
    assert MARKUP.count(k) == 1, k
    MARKUP = MARKUP.replace(k, v)
assert '@' not in MARKUP.replace('aria-label', ''), 'a token was left: ' + re.findall(r'@\w+@', MARKUP)[0]

# before the component: the illustrative project and the placeholder model (U4), the kit's parts (kit_parts.js,
# kit_stepper.js, with the palettes, names.json, the spinner and the tours' runtime) and the kit's formatter (kit_draw.js)
PRE = '\n'.join(['var BUILDER_PROJECT = %s;' % kit_build.jdump(kit_build.illustrative_project()),
                 'var BUILDER_MODEL = %s;' % json.dumps(kit_build.placeholder_model()['name']), kit_build.parts_js(),
                 kit_build.strip_module(kit_build.read(SHARED + 'kit/kit_draw.js'))])
for bad in ('{{', '</script'):
    assert bad not in PRE, 'the kit\'s script contains %r' % bad
PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "purpose": {"editor": "enum", "options": ["setup", "loaded"], "default": "setup"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "expert"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Model builder</title>
<script src="./support.js"></script>
<script src="%s"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap">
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
""" % (THREE_URL, kit_build.parts_css() + '\n' + CSS, MARKUP,
       json.dumps(PROPS, separators=(',', ':')), PRE + '\n' + logic)
os.makedirs(OUT, exist_ok=True)
out = OUT + '/Builder.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
