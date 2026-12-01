"""Generates Builder.dc.html: the model builder (D-195, D-199; reworked for D-232: two modes, Search ranges and Model, and the settings menu) as a canvas frame.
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
logic = read('frame_logic.js').replace('/*ARCH*/', arch).replace('/*ENGINE*/', engine).replace('/*SPACEMETHODS*/', space_methods)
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
# The page's CSS. Lato 400 and 700 only (G1). Two panels at the sides and the drawing between them from 1100 px up; below,
# the panels stack under the drawing. Tokens: @MONO@.
CSS = """body{margin:0}
a{color:var(--accent)}a:hover{color:var(--ink)}
@PALS@
.mb{--lw:390px;--rw:354px;position:relative;width:100%;height:100vh;min-height:720px;background:var(--ground);color:var(--ink);font-family:Lato,system-ui,sans-serif;overflow:hidden;-webkit-font-smoothing:antialiased;transition:background .5s,color .5s}
sc-if,sc-for{display:contents}
.mb-stage{position:absolute;inset:0}
.mb-canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab;outline:none}
.glass{background:var(--glass);backdrop-filter:blur(18px) saturate(1.25);-webkit-backdrop-filter:blur(18px) saturate(1.25);border:1px solid var(--hair);box-shadow:var(--shadow);border-radius:16px}
.mb-top{position:absolute;top:14px;left:14px;right:14px;display:flex;align-items:center;gap:8px;pointer-events:none;z-index:6}
.mb-top>*{pointer-events:auto}
.mb-brand{display:flex;align-items:center;gap:11px;padding:8px 14px 8px 11px;min-width:0}
.mb-h1{margin:0;font-size:15px;font-weight:700;letter-spacing:-.01em;white-space:nowrap}
.mb-sub{margin:0;font-size:12px;color:var(--muted);white-space:nowrap}
.mb-grow{flex:1;min-width:0}
.mb-tools{display:flex;gap:4px;padding:5px;flex:none}
.mb-chip{display:inline-flex;align-items:center;justify-content:center;gap:7px;border:1px solid var(--hair2);background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:400;padding:0 12px;min-height:38px;border-radius:11px;cursor:pointer;white-space:nowrap;box-sizing:border-box;transition:background .25s,color .25s,border-color .25s}
.mb-chip:hover{border-color:var(--accent)}
.mb-chip[aria-disabled="true"]{cursor:not-allowed;opacity:.55}
.mb-chip[aria-disabled="true"]:hover{border-color:var(--hair2)}
a.mb-chip{text-decoration:none}
.mb-set{position:relative;display:flex;align-items:center;gap:8px;padding:5px 5px 5px 13px;flex:none}
.mb-lyr{font-size:13px;color:var(--muted);white-space:nowrap}
.mb-lyr b{color:var(--ink);font-weight:700}
.mb-menu{position:absolute;top:calc(100% + 8px);right:0;width:250px;padding:8px;box-sizing:border-box;z-index:12;background:var(--surface);backdrop-filter:none;-webkit-backdrop-filter:none;border-color:var(--hair2);display:flex;flex-direction:column;gap:2px;animation:mbIn .18s ease both}
.mb-mh{margin:6px 8px 4px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-mg{display:flex;flex-direction:column;gap:2px}
.mb-mi{display:flex;align-items:center;gap:10px;width:100%;min-height:38px;padding:0 10px;border:0;border-radius:10px;background:transparent;color:var(--ink);font:inherit;font-size:13.5px;text-align:left;cursor:pointer;box-sizing:border-box}
.mb-mi:hover{background:var(--sel)}
.mb-mi:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.mb-mi[aria-checked="true"]{font-weight:700}
.mb-rad{flex:none;width:14px;height:14px;border-radius:50%;border:1.5px solid var(--hair2);box-sizing:border-box;display:grid;place-items:center}
.mb-mi[aria-checked="true"] .mb-rad{border-color:var(--accent)}
.mb-mi[aria-checked="true"] .mb-rad::after{content:"";width:6px;height:6px;border-radius:50%;background:var(--accent)}
.mb-mil{flex:1}
.mb-tg{flex:none;position:relative;width:34px;height:20px;border-radius:10px;background:var(--hair2);transition:background .2s}
.mb-tg>span{position:absolute;top:3px;left:3px;width:14px;height:14px;border-radius:50%;background:var(--ground);transition:left .2s}
.mb-mi[aria-checked="true"] .mb-tg{background:var(--accent)}
.mb-mi[aria-checked="true"] .mb-tg>span{left:17px}
.mb-psw{flex:none;width:18px;height:18px;border-radius:50%;border:1px solid var(--hair2);display:grid;place-items:center;box-sizing:border-box}
.mb-psw>span{width:8px;height:8px;border-radius:50%}
.mb-msep{height:1px;background:var(--hair);margin:6px 4px}
.mb-left{position:absolute;top:80px;left:14px;bottom:112px;width:var(--lw);overflow-y:auto;padding:14px 16px 10px;box-sizing:border-box;z-index:2}
.mb-right{position:absolute;top:80px;right:14px;bottom:112px;width:var(--rw);overflow-y:auto;padding:16px 18px 14px;box-sizing:border-box;z-index:2}
.mb-hud{position:absolute;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);bottom:14px;min-height:84px;display:flex;align-items:center;gap:8px 20px;padding:10px 18px;flex-wrap:wrap;box-sizing:border-box;z-index:2}
.mb-rbar{position:absolute;top:80px;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);display:flex;justify-content:center;pointer-events:none;z-index:3}
.mb-rbar>*{pointer-events:auto}
.mb-rleg{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 14px;padding:5px 5px 5px 14px;max-width:100%;box-sizing:border-box}
.mb-lg{display:inline-flex;align-items:center;gap:7px;font-size:13px;white-space:nowrap}
.mb-lgn{font-family:@MONO@;font-size:12.5px;color:var(--muted)}
.mb-swl{width:22px;height:12px;border-radius:3px;border:1.5px solid var(--muted);box-sizing:border-box}
.mb-swl.hi{border-color:var(--accent)}
.mb-vt{display:flex;flex-wrap:wrap;justify-content:center;gap:4px;padding:5px;max-width:100%;box-sizing:border-box}
.mb-kicker{margin:0 0 4px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-note{margin:0 0 10px;font-size:12px;color:var(--muted);line-height:1.45}
.mb-ctlnote{margin:4px 0 0;font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-sec{border-top:1px solid var(--hair);padding:2px 0}
.mb-sech{display:flex;align-items:center;gap:9px;width:100%;background:none;border:0;color:var(--ink);font:inherit;padding:9px 2px;cursor:pointer;min-height:42px;text-align:left}
.mb-sech svg{transition:transform .3s ease;flex:none}
.mb-sect{font-size:14px;font-weight:700}
.mb-secs{font-size:12px;color:var(--muted);font-family:@MONO@;margin-left:auto;white-space:nowrap}
.mb-segs{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.mb-seg{border:1px solid var(--hair2);font:inherit;font-size:12.5px;padding:0 11px;min-height:34px;border-radius:9px;cursor:pointer;transition:background .25s,color .25s,border-color .25s}
.mb-h2{margin:2px 0 10px;font-size:21px;font-weight:700;letter-spacing:-.015em;line-height:1.25}
.mb-h3{margin:2px 0 6px;font-size:17px;font-weight:700;letter-spacing:-.01em;line-height:1.3}
.mb-dl{margin:13px 0 3px;font-size:11px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.mb-dlr{display:flex;align-items:center;justify-content:space-between;gap:8px}
.mb-dlr .mb-dl{margin:9px 0 3px}
.mb-dp{margin:0;font-size:13.5px;line-height:1.55}
.mb-nums{margin-top:12px;border-top:1px solid var(--hair)}
.mb-numr{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:6px 0;border-bottom:1px solid var(--hair);font-size:12.5px;min-height:26px}
.mb-numk{color:var(--muted)}
.mb-numv{font-family:@MONO@;text-align:right}
.mb-list{display:flex;flex-direction:column;gap:2px}
.mb-item{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:center;text-align:left;width:100%;border:0;background:transparent;border-radius:10px;padding:8px 10px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;transition:background .2s}
.mb-item:hover{background:var(--sel)}
.mb-itn{font-size:13px}
.mb-its{grid-column:1/2;font-size:11.5px;color:var(--muted);font-family:@MONO@}
.mb-itp{grid-column:2/3;grid-row:1/3;font-size:12px;font-family:@MONO@;color:var(--accent)}
.mb-notes{margin-top:14px;display:flex;flex-direction:column;gap:8px}
.mb-notep{margin:0;font-size:12.5px;line-height:1.5;padding:10px 12px;border-radius:10px;background:var(--sel)}
.mb-noteb{font-weight:700}
.mb-rfoot{margin-top:14px;display:flex;flex-wrap:wrap;gap:8px}
.mb-draft{margin:12px 0 0;font-size:11px;line-height:1.45;color:var(--muted)}
.mb-hb{display:flex;flex-direction:column;gap:1px;min-width:0}
.mb-hk{margin:0;font-size:10.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mb-hv{margin:0;font-size:24px;font-weight:700;letter-spacing:-.02em;font-family:@MONO@;color:var(--accent)}
.mb-hm{margin:0;font-size:14px;font-family:@MONO@}
.mb-hs{margin:0;font-size:11.5px;color:var(--muted)}
.mb-hwide{flex:1}
.mb-warn{border:1px solid var(--flag);color:var(--flag);background:transparent;font:inherit;font-size:13px;font-weight:700;padding:0 14px;min-height:38px;border-radius:11px;cursor:pointer}
.mb-hprob{display:inline-flex;align-items:center;border:1px solid var(--flag);color:var(--flag);border-radius:11px;padding:0 14px;min-height:38px;font-size:13px;font-weight:700}
.mb-tip{position:absolute;z-index:4;pointer-events:none;padding:7px 11px;border-radius:10px;background:var(--glass);border:1px solid var(--hair2);font-size:12.5px;white-space:nowrap;backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);box-shadow:var(--shadow);animation:mbIn .18s ease both}
.mb-err{position:absolute;left:calc(50% + (var(--lw) - var(--rw)) / 2);top:50%;transform:translate(-50%,-50%);width:max-content;max-width:calc(100% - var(--lw) - var(--rw) - 80px);box-sizing:border-box;margin:0;padding:12px 16px;border-radius:12px;background:var(--glass);border:1px solid var(--flag);color:var(--flag);font-size:13px;line-height:1.45;z-index:1}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@keyframes mbIn{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.mb-left::-webkit-scrollbar,.mb-right::-webkit-scrollbar{width:8px}
.mb-left::-webkit-scrollbar-thumb,.mb-right::-webkit-scrollbar-thumb{background:var(--hair2);border-radius:4px}
.mb-i{flex:none;width:38px;height:38px;margin:-4px 0;padding:0;border:0;border-radius:50%;background:transparent;color:var(--muted);display:inline-grid;place-items:center;cursor:pointer;transition:color .2s}
.mb-i:hover{color:var(--accent)}
.mb-ib{width:17px;height:17px;border-radius:50%;border:1px solid currentColor;display:grid;place-items:center;font-size:11px;font-weight:700;font-style:italic;font-family:Georgia,serif;line-height:1}
.mb-prob{margin:6px 0 0;font-size:11.5px;line-height:1.45}
.mb-card{padding:0 0 14px;margin-bottom:14px;border-bottom:1px solid var(--hair)}
.mb-valid{margin:0 0 4px;font-size:13.5px;font-weight:700;line-height:1.45}
.mb-pre{margin:6px 0 0;padding:10px 12px;border-radius:10px;background:var(--sel);font-family:@MONO@;font-size:11.5px;line-height:1.5;white-space:pre;overflow:auto;max-height:340px;color:var(--ink)}
.mb-ctlr{display:inline-flex;align-items:center;gap:2px;min-width:0}
.mb-autht{font-size:12px;line-height:1.4;text-align:right}
.mb-exh{display:flex;align-items:center;justify-content:space-between;gap:10px}
.mb-exu{font-size:14px;color:var(--muted)}
.mb-loaded{color:var(--ink);padding:9px 11px;border-radius:10px;background:var(--sel)}
.mb-crumbs{display:flex;align-items:center;flex-wrap:wrap;gap:0 2px;margin:-4px 0 10px -6px}
.mb-crumb{background:none;border:0;color:var(--ink);font:inherit;font-size:12.5px;padding:4px 6px;border-radius:8px;cursor:pointer;min-height:30px}
.mb-crumb:hover{background:var(--sel)}
.mb-sep{color:var(--muted);font-size:12px}
/* the ranges (D-232 V4.2): one grid per row -- the name, then the minimum, the slider with two heads, the maximum */
.rg-grp{border-top:1px solid var(--hair)}
.rg-sub{margin:10px 0 0;font-size:11px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.rg-row{padding:8px 0 10px;border-top:1px dashed var(--hair)}
.rg-row:has(.rg-rov){padding:3px 0}
.rg-sub+.rg-row,.rg-rows>.rg-row:first-child{border-top:0}
.rg-head{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;column-gap:8px;min-height:34px}
.rg-name{font-size:13px;line-height:1.3;min-width:0}
.rg-scale{margin-left:7px;font-family:@MONO@;font-size:10.5px;color:var(--muted);white-space:nowrap}
.rg-rov{font-family:@MONO@;font-size:12.5px;color:var(--accent);text-align:right;white-space:nowrap}
.rg-st{margin:0;font-size:11.5px;color:var(--muted)}
.rg-sw{display:inline-flex;align-items:center;gap:7px;min-height:34px;padding:0 4px 0 2px;border:0;border-radius:9px;background:transparent;color:var(--muted);font:inherit;font-size:12px;cursor:pointer;white-space:nowrap}
.rg-sw:hover{color:var(--ink)}
.rg-swt{position:relative;width:28px;height:16px;border-radius:8px;background:var(--hair2);transition:background .2s;flex:none}
.rg-swk{position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:var(--ground);transition:left .2s}
.rg-sw[aria-checked="true"]{color:var(--ink)}
.rg-sw[aria-checked="true"] .rg-swt{background:var(--accent)}
.rg-sw[aria-checked="true"] .rg-swk{left:14px}
.rg-body{display:grid;grid-template-columns:62px minmax(0,1fr) 62px;align-items:center;column-gap:10px;margin-top:4px}
.rg-body1{grid-template-columns:62px minmax(0,1fr)}
.rg-num{width:100%;box-sizing:border-box;min-height:34px;border:1px solid var(--hair2);border-radius:8px;background:transparent;color:var(--ink);font-family:@MONO@;font-size:12.5px;padding:0 7px;text-align:center}
.rg-num:hover{border-color:var(--accent)}
.rg-num:focus-visible,.rg-num:focus{outline:2px solid var(--accent);outline-offset:1px}
.rg-held{font-size:12px;color:var(--muted)}
.rg-dual{position:relative;height:34px}
.rg-track{position:absolute;left:9px;right:9px;top:15px;height:4px;border-radius:2px;background:var(--hair2);pointer-events:none}
.rg-inner{position:absolute;left:9px;right:9px;top:0;bottom:0;pointer-events:none}
.rg-band{position:absolute;top:15px;height:4px;border-radius:2px;background:var(--accent)}
.rg-codeb{position:absolute;top:23px;height:2px;border-radius:1px;background:var(--muted);opacity:.6}
.rg-r2{-webkit-appearance:none;appearance:none;position:absolute;left:0;top:0;width:100%;height:34px;margin:0;background:transparent;pointer-events:none;outline:none}
.rg-r2::-webkit-slider-runnable-track{height:34px;background:transparent}
.rg-r2::-moz-range-track{height:4px;background:transparent}
.rg-r2::-webkit-slider-thumb{-webkit-appearance:none;pointer-events:auto;width:18px;height:18px;margin-top:8px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent),0 2px 6px rgba(0,0,0,.25);cursor:grab;transition:transform .15s}
.rg-r2::-webkit-slider-thumb:hover{transform:scale(1.12)}
.rg-r2::-moz-range-thumb{pointer-events:auto;width:12px;height:12px;border-radius:50%;background:var(--accent);border:3px solid var(--ground);box-shadow:0 0 0 1px var(--accent);cursor:grab}
.rg-r2:focus-visible::-webkit-slider-thumb{box-shadow:0 0 0 3px var(--ground),0 0 0 5px var(--ink)}
.rg-r2:focus-visible::-moz-range-thumb{box-shadow:0 0 0 3px var(--ground),0 0 0 5px var(--ink)}
.rg-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
.rg-diff{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--accent);margin:0 0 2px 7px;vertical-align:middle}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.rg-reset{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:4px 0 10px}
.rg-reset .mb-chip[disabled]{opacity:.45;cursor:not-allowed}
.rg-resetn{font-size:11.5px;color:var(--muted);line-height:1.35;flex:1 1 140px;min-width:0}
.rg-ask{display:flex;flex-wrap:wrap;align-items:center;gap:6px;width:100%;padding:8px 10px;border-radius:10px;background:var(--sel);font-size:12.5px;box-sizing:border-box}
.rg-ask>span{flex:1 1 100%}
.pb{margin:0 0 14px}
.pb-h{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:6px}
.pb-t{margin:0;font-size:15px;font-weight:700}
.pb-n{display:inline-block;min-width:20px;padding:0 6px;margin-left:4px;border-radius:9px;background:var(--sel);font-family:@MONO@;font-size:12px;text-align:center}
.pb-sub{font-size:11.5px;color:var(--muted)}
.pb-none{margin:0;font-size:12.5px;line-height:1.45;color:var(--accent)}
.pb-row{border-top:1px solid var(--hair)}
.pb-btn{display:grid;grid-template-columns:18px minmax(0,1fr);gap:8px;width:100%;padding:8px 2px;border:0;background:transparent;color:var(--ink);font:inherit;text-align:left;cursor:pointer;min-height:42px;box-sizing:border-box}
.pb-btn:hover{background:var(--sel)}
.pb-mark{margin-top:2px}
.pb-txt{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 8px;min-width:0}
.pb-name{font-size:13px;font-weight:700}
.pb-sev{font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
.pb-line{flex:1 1 100%;font-size:12px;line-height:1.4;color:var(--muted);overflow-wrap:anywhere}
.pb-open{padding:0 2px 10px 28px}
.pb-dl{margin:8px 0 2px;font-size:10.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.pb-p{margin:0;font-size:12.5px;line-height:1.5}
.pb-code{margin:0;font-family:@MONO@;font-size:11px;line-height:1.45;color:var(--muted);overflow-wrap:anywhere}
.pb-src{margin:6px 0 0;font-family:@MONO@;font-size:10.5px;color:var(--muted);overflow-wrap:anywhere}
.pb-link{border:0;background:none;padding:6px 0;min-height:30px;color:var(--accent);font:inherit;font-size:12.5px;text-decoration:underline;cursor:pointer}
.pb-hows{margin:2px 0 0;padding-left:18px;font-size:12.5px;line-height:1.45}
.pb-hows li{margin:4px 0}
.pb-hows li>span{display:block}
.pb-fix{margin-top:4px;min-height:34px;font-size:12px}
.tr{margin:0 0 12px}
.tr-nums{margin-top:2px}
.tr-row{cursor:help}
.tr-row:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.tr-tip{margin:0;padding:4px 0 6px;font-family:@MONO@;font-size:11px;line-height:1.4;color:var(--muted);border-bottom:1px solid var(--hair);overflow-wrap:anywhere}
.rg-sgt{font-size:11px;color:var(--muted)}
.rg-sg{display:inline-flex;align-items:baseline;gap:6px;border:1px dashed var(--hair2);background:transparent;color:var(--ink);font:inherit;border-radius:9px;padding:0 9px;min-height:30px;cursor:pointer}
.rg-sg:hover{border-color:var(--accent);background:var(--sel)}
.rg-sgk{font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.rg-sgl{font-family:@MONO@;font-size:12px}
.rg-why{margin:4px 0 0;font-size:11px;line-height:1.4;color:var(--muted)}
.rg-fix{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;font-size:12.5px;padding:6px 0;border-bottom:1px solid var(--hair)}
/* the model's values, read only (D-232 V4.5) */
.mv-row{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;column-gap:8px;min-height:36px;border-top:1px dashed var(--hair)}
.mv-n{font-size:13px;line-height:1.3}
.mv-v{font-family:@MONO@;font-size:12.5px;color:var(--accent);text-align:right;white-space:nowrap}
.mv-gt{margin:0 0 8px;font-size:11.5px;line-height:1.4;color:var(--muted)}
.mb-ihead{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 12px}
.mb-map{margin-top:8px;display:flex;flex-direction:column;gap:1px}
.mb-maprow{display:flex;align-items:center;gap:1px}
.mb-mapy{width:12px;flex:none;margin-right:5px;font-size:10px;color:var(--muted);font-family:@MONO@;text-align:right}
.mb-cell{flex:1 1 0;min-width:0;height:13px;border-radius:2px;display:grid;place-items:center}
.mb-celld{width:4px;height:4px;border-radius:50%}
.mb-mapx{display:flex;justify-content:space-between;margin:4px 0 0 17px;font-size:10px;color:var(--muted);font-family:@MONO@}
.mb-view{position:absolute;left:calc(var(--lw) + 28px);right:calc(var(--rw) + 28px);top:136px;bottom:112px;pointer-events:none}
.mb-ring{position:absolute;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:12px;box-shadow:0 0 0 4px var(--sel),0 0 22px var(--accent);transition:left .25s,top .25s,width .25s,height .25s}
.mb-coach{position:absolute;z-index:9;width:340px;max-width:calc(100% - 28px);padding:14px 16px 12px;box-sizing:border-box;animation:mbIn .25s ease both}
.mb-coachh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.mb-coacht{margin:0 0 2px;font-size:15px;font-weight:700;line-height:1.3}
.mb-wait{margin:8px 0 0;font-size:12px;color:var(--accent);font-weight:700}
.mb-coachb{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.mb-tmenu{position:absolute;z-index:9;top:80px;right:14px;width:400px;max-width:calc(100% - 28px);max-height:calc(100% - 120px);overflow-y:auto;padding:14px 16px;box-sizing:border-box;animation:mbIn .25s ease both}
.mb-titem{display:flex;flex-direction:column;gap:3px;text-align:left;width:100%;border:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;border-radius:12px;padding:10px 12px;margin-top:6px;cursor:pointer;min-height:42px}
.mb-titem:hover{border-color:var(--accent);background:var(--sel)}
.mb-titn{font-size:13.5px;font-weight:700}
.mb-tits{font-size:12px;color:var(--muted);line-height:1.4}
.mb-still *,.mb-still *::before,.mb-still *::after{animation:none!important;transition:none!important}
@media (max-width:1279px){.mb{--lw:370px;--rw:320px}.mb-sub{display:none}.mb-hv{font-size:19px}.mb-hud{gap:6px 14px;padding:10px 14px}.mb-hwide{flex:1 1 100%}}
@media (max-width:1099px){
.mb{height:auto;min-height:0;overflow:visible;display:flex;flex-direction:column}
.mb-top{position:relative;top:auto;left:auto;right:auto;padding:12px;order:0;box-sizing:border-box;flex-wrap:wrap}
.mb-stage{position:relative;height:64vh;min-height:420px;order:1}
.mb-view{left:0;right:0;top:56px;bottom:0}
.mb-rbar{top:10px;left:12px;right:12px}
.mb-err{left:50%;max-width:calc(100% - 40px)}
.mb-hud{position:relative;left:auto;right:auto;bottom:auto;margin:12px;order:2;min-height:0}
.mb-left{position:relative;top:auto;left:auto;bottom:auto;width:auto;margin:0 12px 12px;order:3}
.mb-right{position:relative;top:auto;right:auto;bottom:auto;width:auto;margin:0 12px 12px;order:4}
.mb-tmenu{position:fixed;top:12px;right:12px}
}
@media (prefers-reduced-motion:reduce){.mb-ring{transition:none}.mb-coach,.mb-tmenu,.mb-menu{animation:none}.mb-tip{animation:none}.mb-sech svg{transition:none}}"""
CSS = CSS.replace('@PALS@', pal_css).replace('@MONO@', MONO)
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
GEAR = ('<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.2a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4z" fill="none" '
        'stroke="currentColor" stroke-width="1.7"></path><path d="M19.4 13.5c.1-.5.1-1 .1-1.5s0-1-.1-1.5l2-1.6-2-3.4-2.4 1a7.6 7.6 0 0 0-2.6-1.5L14 2.5h-4'
        'l-.4 2.5A7.6 7.6 0 0 0 7 6.5l-2.4-1-2 3.4 2 1.6c-.1.5-.1 1-.1 1.5s0 1 .1 1.5l-2 1.6 2 3.4 2.4-1c.8.6 1.6 1.1 2.6 1.5l.4 2.5h4l.4-2.5'
        'c1-.4 1.8-.9 2.6-1.5l2.4 1 2-3.4z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"></path></svg>')
MARK = ''.join('<circle cx="%g" cy="%g" r="%g" fill="%s"></circle>' % (4 + 9 * (i % 3), 4 + 9 * (i // 3), 2.1 if i % 4 else 2.7,
               'var(--accent)' if i in (0, 4, 8) else 'var(--muted)') for i in range(9))


def ibtn(v):
    """The "i" button of a parameter (D-202): 38 px target; selects the parameter, the inspector explains it. Shown only
    with the explanations on (D-232 V1: with them off there is no running text and no explanation)."""
    pre = v + '.' if v else ''
    return ('<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-i" aria-label="{{ %sexAria }}" '
            'onClick="{{ %sex }}"><span class="mb-ib" aria-hidden="true">i</span></button></sc-if>' % (pre, pre))


def chip(label_html, pressed, on, bg, fg, bd, tour, extra=''):
    return ('<button type="button" class="mb-chip" data-tour="%s" aria-pressed="{{ %s }}" onClick="{{ %s }}"%s style="background: {{ %s }}; '
            'color: {{ %s }}; border-color: {{ %s }}">%s</button>' % (tour, pressed, on, extra, bg, fg, bd, label_html))


CHIPBTN = ('<button type="button" class="mb-seg" aria-pressed="{{ @V@.on }}" onClick="{{ @V@.pick }}" style="background: {{ @V@.bg }}; '
           'color: {{ @V@.fg }}; border-color: {{ @V@.bd }}">{{ @V@.label }}</button>')


def num(f, cls='rg-num'):
    """A number field beside a slider, or a held value: typed text kept until Enter or leaving the field."""
    return ('<input class="%s" type="text" inputmode="decimal" spellcheck="false" autocomplete="off" value="{{ %s.t }}" '
            'onChange="{{ %s.input }}" onBlur="{{ %s.commit }}" onKeyDown="{{ %s.key }}" aria-label="{{ %s.aria }}">' % (cls, f, f, f, f, f))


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
<p class="mb-kicker">Search ranges</p>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-note">Each searched value is a range: drag either head, or type its number and press Enter. The thin line under a slider is the code&#8217;s own range.</p></sc-if>
<sc-if value="{{ resetOn }}" hint-placeholder-val="{{ true }}"><div class="rg-reset" data-tour="ranges-reset-bar">
<button type="button" class="mb-chip" id="ranges-reset" data-tour="ranges-reset" disabled="{{ resetDis }}" aria-disabled="{{ resetDis }}" onClick="{{ resetGo }}">{{ resetLabel }}</button><span class="rg-resetn">{{ resetNote }}</span>
<sc-if value="{{ resetAsk }}" hint-placeholder-val="{{ false }}"><div class="rg-ask" role="group" aria-label="Confirm the reset"><span>{{ resetAskText }}</span><button type="button" class="mb-chip" id="ranges-reset-yes" onClick="{{ resetYes }}">Reset</button><button type="button" class="mb-chip" onClick="{{ resetNo }}">Keep them</button></div></sc-if>
</div></sc-if>
<div data-tour="sp-searches"><div class="mb-dlr"><p class="mb-dl">Searches</p>@ICAMP@</div>
<div class="mb-segs" role="group" aria-label="Searches"><sc-for list="{{ spCamps }}" as="cq" hint-placeholder-count="3">@CHIPC@</sc-for></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ spCampNote }}</p></sc-if></div>
<div data-tour="rg-groups" style="margin-top: 12px">
<sc-for list="{{ rgGroups }}" as="g" hint-placeholder-count="3">
<section class="rg-grp" data-tour="{{ g.tour }}">
<button type="button" class="mb-sech" aria-expanded="{{ g.open }}" onClick="{{ g.toggle }}">@CHEVG@<span class="mb-sect">{{ g.title }}</span><span class="mb-secs">{{ g.count }}</span></button>
<sc-if value="{{ g.open }}" hint-placeholder-val="{{ true }}"><div class="rg-rows">
<sc-for list="{{ g.subs }}" as="sb" hint-placeholder-count="1"><sc-if value="{{ sb.hasTitle }}" hint-placeholder-val="{{ false }}"><p class="rg-sub">{{ sb.title }}</p></sc-if>
<sc-for list="{{ sb.rows }}" as="x" hint-placeholder-count="4">@ROW@</sc-for></sc-for>
<sc-if value="{{ g.hasMap }}" hint-placeholder-val="{{ false }}"><div data-tour="sp-map"><p class="rg-sub">Encoder size over depth and multiplier</p>
<div class="mb-map" role="img" aria-label="Encoder parameters over depth and width multiplier; your ranges outlined"><sc-for list="{{ mapRows }}" as="row" hint-placeholder-count="6"><div class="mb-maprow"><span class="mb-mapy">{{ row.d }}</span><sc-for list="{{ row.cells }}" as="cl" hint-placeholder-count="25"><span class="mb-cell" style="background: {{ cl.bg }}; box-shadow: {{ cl.ring }}; opacity: {{ cl.op }}"><sc-if value="{{ cl.dot }}" hint-placeholder-val="{{ false }}"><span class="mb-celld" style="background: {{ cl.dotC }}"></span></sc-if></span></sc-for></div></sc-for>
<div class="mb-mapx"><span>&#215;1.2</span><span>multiplier</span><span>&#215;3.6</span></div></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ mapNote }}</p></sc-if></div></sc-if>
<sc-if value="{{ g.hasGpNote }}" hint-placeholder-val="{{ false }}"><div data-tour="sp-gp"><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ gpNote }}</p></sc-if>
<sc-if value="{{ gpEdit }}" hint-placeholder-val="{{ true }}"><div class="mb-rfoot"><button type="button" class="mb-chip" onClick="{{ gpSugg }}">{{ gpSuggLabel }}</button></div></sc-if></div></sc-if>
<sc-if value="{{ g.hasFixed }}" hint-placeholder-val="{{ false }}"><p class="rg-sub">Fixed by the plan</p>
<div class="mb-nums" data-tour="sp-fixed" style="margin-top: 4px"><sc-for list="{{ spFixed }}" as="f" hint-placeholder-count="8"><div class="mb-numr"><span class="mb-numk">{{ f.k }}</span><span class="mb-ctlr"><span class="mb-numv">{{ f.v }}</span>@IF@</span></div></sc-for></div></sc-if>
</div></sc-if>
</section>
</sc-for>
</div>
</sc-if>"""
LEFT_RANGES = (LEFT_RANGES.replace('@ROW@', ROW).replace('@CHIPC@', CHIPBTN.replace('@V@', 'cq'))
               .replace('@ICAMP@', ibtn('spCampI')).replace('@IF@', ibtn('f')).replace('@CHEVG@', CHEV.replace('@V@', 'g')))
LEFT_MODEL = """<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<div data-tour="model-values">
<p class="mb-kicker">Model</p>
<h2 class="mb-h3">{{ modelTitle }}</h2>
<sc-if value="{{ instOn }}" hint-placeholder-val="{{ false }}">
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-note">{{ instNote }}</p></sc-if>
<div class="mb-ihead"><button type="button" class="mb-chip" data-tour="inst-another" onClick="{{ instAnother }}">Another</button><button type="button" class="mb-chip" data-tour="inst-back" onClick="{{ instBack }}">Back to the ranges</button></div>
</sc-if>
<sc-if value="{{ loaded }}" hint-placeholder-val="{{ false }}"><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-note mb-loaded">{{ loadedNote }}</p></sc-if></sc-if>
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
<div class="mb-exh"><p class="mb-kicker">This setting</p><button type="button" class="mb-chip" onClick="{{ exClose }}" aria-label="Close the explanation">Close</button></div>
<h2 class="mb-h2">@EXNAME@<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><span class="mb-exu"> &#183; {{ exUnit }}</span></sc-if></h2>
<sc-for list="{{ exSecs }}" as="xs" hint-placeholder-count="4"><p class="mb-dl">{{ xs.label }}</p><p class="mb-dp">@EXTEXT@</p></sc-for>
</div>
</sc-if>""".replace('@EXNAME@', seg('exNameS', 'g6')).replace('@EXTEXT@', seg('xs.textS', 'g7'))
TRROW_SRC = """<div class="mb-numr tr-row" tabindex="0" title="{{ tq.tipText }}" onMouseEnter="{{ tq.enter }}" onMouseLeave="{{ tq.leave }}" onFocus="{{ tq.enter }}" onBlur="{{ tq.leave }}"><span class="mb-numk">{{ tq.label }}</span><span class="mb-numv">{{ tq.value }}</span></div><sc-if value="{{ tq.tip }}" hint-placeholder-val="{{ false }}"><p class="tr-tip" role="note">{{ tq.tipText }}</p></sc-if>"""
SCARD = """<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}">
<div class="mb-card" data-tour="cfg">
<section class="pb" id="problems" data-tour="problems" aria-labelledby="problems-h">
<div class="pb-h"><h3 class="pb-t" id="problems-h">{{ probHead }} <span class="pb-n">{{ probCount }}</span></h3><span class="pb-sub">{{ probSub }}</span></div>
<sc-if value="{{ probNone }}" hint-placeholder-val="{{ false }}"><p class="pb-none">{{ probNoneText }}</p></sc-if>
<sc-for list="{{ probRows }}" as="pq" hint-placeholder-count="2"><div class="pb-row" data-tour="{{ pq.tour }}">
<button type="button" class="pb-btn" aria-expanded="{{ pq.expanded }}" onClick="{{ pq.toggle }}">
<sc-if value="{{ pq.sevRefusal }}" hint-placeholder-val="{{ true }}"><svg class="pb-mark" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.5" y="1.5" width="13" height="13" rx="2" fill="var(--flag)"></rect><path d="M5 5l6 6M11 5l-6 6" stroke="var(--ground)" stroke-width="1.8" stroke-linecap="round"></path></svg></sc-if>
<sc-if value="{{ pq.sevAdvice }}" hint-placeholder-val="{{ false }}"><svg class="pb-mark" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="var(--muted)" stroke-width="1.6"></circle><path d="M8 7.2v4" stroke="var(--muted)" stroke-width="1.6" stroke-linecap="round"></path><circle cx="8" cy="4.9" r="1" fill="var(--muted)"></circle></svg></sc-if>
<span class="pb-txt"><span class="pb-name">{{ pq.name }}</span><span class="pb-sev">{{ pq.markLabel }}</span><span class="pb-line">{{ pq.line }}</span></span></button>
<sc-if value="{{ pq.open }}" hint-placeholder-val="{{ false }}"><div class="pb-open">
<p class="pb-dl">What it means</p><p class="pb-p">{{ pq.means }}</p>
<sc-if value="{{ pq.hasCtl }}" hint-placeholder-val="{{ true }}"><p class="pb-dl">Which control</p><p class="pb-p"><button type="button" class="pb-link" onClick="{{ pq.ctlGo }}">{{ pq.ctlLabel }}</button></p></sc-if>
<sc-if value="{{ pq.hasWhy }}" hint-placeholder-val="{{ true }}"><p class="pb-dl">Why</p><p class="pb-p">{{ pq.why }}</p></sc-if>
<sc-if value="{{ pq.hasCode }}" hint-placeholder-val="{{ true }}"><p class="pb-dl">The code&#8217;s words</p><p class="pb-code">{{ pq.code }}</p></sc-if>
<sc-if value="{{ pq.hasSrc }}" hint-placeholder-val="{{ false }}"><p class="pb-src">{{ pq.src }}</p></sc-if>
<sc-if value="{{ pq.hasHows }}" hint-placeholder-val="{{ true }}"><p class="pb-dl">How to handle it</p><ol class="pb-hows"><sc-for list="{{ pq.hows }}" as="hw" hint-placeholder-count="2"><li><span>{{ hw.text }}{{ hw.noBtnNote }}</span><sc-if value="{{ hw.hasBtn }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip pb-fix" onClick="{{ hw.apply }}">{{ hw.btnLabel }}</button></sc-if></li></sc-for></ol></sc-if>
</div></sc-if>
</div></sc-for>
</section>
<section class="tr" data-tour="training" aria-label="The GP's search and the training">
<p class="mb-dl">The GP&#8217;s search</p>
<div class="mb-nums tr-nums"><sc-for list="{{ gpRows }}" as="tq" hint-placeholder-count="3">@TRROW@</sc-for></div>
<p class="mb-dl">Training</p>
<div class="mb-nums tr-nums"><sc-for list="{{ trainRows }}" as="tq" hint-placeholder-count="9">@TRROW@</sc-for></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ trainNote }}</p></sc-if>
</section>
<p class="mb-dl">The search</p>
<div class="mb-nums"><sc-for list="{{ cfgNums }}" as="r" hint-placeholder-count="6"><div class="mb-numr"><span class="mb-numk">@NK@</span><span class="mb-numv">@NV@</span></div></sc-for></div>
<sc-if value="{{ cfgJsonOn }}" hint-placeholder-val="{{ true }}">
<p class="mb-dl">The search keys, for the project&#8217;s configuration</p>
<pre class="mb-pre" data-tour="cfg-json">{{ cfgJson }}</pre>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-ctlnote">{{ cfgMergeNote }}</p></sc-if>
<div class="mb-rfoot"><button type="button" class="mb-chip" data-tour="cfg-copy" onClick="{{ copyCfg }}">{{ copyLabel }}</button></div>
</sc-if>
<sc-if value="{{ spAuthorOn }}" hint-placeholder-val="{{ false }}">
<p class="mb-dl">What a shared model fixes</p>
<div class="mb-nums" data-tour="cfg-author"><sc-for list="{{ spAuthor }}" as="w" hint-placeholder-count="8"><div class="mb-numr"><span class="mb-numk">{{ w.k }}</span><span class="mb-ctlr"><span class="mb-autht">@WT@</span>@IW@</span></div></sc-for></div>
</sc-if>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-draft">Checked here with the rules of hpc/pipeline/config.py and hpc/joint/stage4/joint_space.py, ported to this page and compared with the code.</p></sc-if>
</div>
</sc-if>""".replace('@NK@', seg('r.k', 'g1')).replace('@NV@', seg('r.v', 'g2')).replace('@WT@', seg('w.tS', 'g4')).replace('@IW@', ibtn('w')).replace('@TRROW@', TRROW_SRC)
INSPECTOR = """<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<nav class="mb-crumbs" data-tour="crumbs" aria-label="Where you are in the model"><sc-for list="{{ crumbs }}" as="c" hint-placeholder-count="2"><span class="mb-sep" aria-hidden="true" style="display: {{ c.sep }}">/</span><button type="button" class="mb-crumb" onClick="{{ c.go }}" style="font-weight: {{ c.weight }}">@CRUMB@</button></sc-for></nav>
<p class="mb-kicker">Inspector</p>
<h2 class="mb-h2">@TITLE@</h2>
<sc-if value="{{ hasWhat }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">What it is</p><p class="mb-dp">@WHAT@</p></sc-if>
<sc-if value="{{ hasHere }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">In this model</p><p class="mb-dp">@HERE@</p></sc-if>
<sc-if value="{{ hasWhy }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Why it is there</p><p class="mb-dp">@WHY@</p></sc-if>
<sc-if value="{{ showNums }}" hint-placeholder-val="{{ true }}"><div class="mb-nums"><sc-for list="{{ nums }}" as="r" hint-placeholder-count="4"><div class="mb-numr"><span class="mb-numk">@NK@</span><span class="mb-numv">@NV@</span></div></sc-for></div></sc-if>
<sc-if value="{{ hasOps }}" hint-placeholder-val="{{ false }}"><p class="mb-dl">Operations, in order</p><div class="mb-list"><sc-for list="{{ ops }}" as="o" hint-placeholder-count="4"><button type="button" class="mb-item" aria-pressed="{{ o.on }}" onClick="{{ o.go }}" style="background: {{ o.bg }}"><span class="mb-itn">{{ o.name }}</span><span class="mb-its">@OSUB@</span><span class="mb-itp">{{ o.params }}</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasKids }}" hint-placeholder-val="{{ true }}"><p class="mb-dl">Open</p><div class="mb-list"><sc-for list="{{ kids }}" as="k" hint-placeholder-count="4"><button type="button" class="mb-item" onClick="{{ k.go }}"><span class="mb-itn">@KT@</span><span class="mb-itp">@ARROW@</span></button></sc-for></div></sc-if>
<sc-if value="{{ hasNotes }}" hint-placeholder-val="{{ false }}"><div class="mb-notes"><sc-for list="{{ notes }}" as="n" hint-placeholder-count="1"><p class="mb-notep"><span class="mb-noteb" style="color: {{ n.col }}">{{ n.mark }}</span> {{ n.text }}</p></sc-for></div></sc-if>
<sc-if value="{{ canUp }}" hint-placeholder-val="{{ false }}"><div class="mb-rfoot"><button type="button" class="mb-chip" data-tour="up" onClick="{{ up }}">Up one level</button></div></sc-if>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ true }}"><p class="mb-draft">Descriptions are drafts written from the code (hpc/dsn/backbone.py, hpc/joint/stage2/joint_model.py, sbi and zuko). The drawing shows the architecture; its cell values, trace and particles are illustrative and computed from nothing.</p></sc-if>
</sc-if>""".replace('@CRUMB@', seg('c.titleS')).replace('@TITLE@', seg('titleS')).replace('@WHAT@', seg('whatS')).replace('@HERE@', seg('hereS')).replace('@WHY@', seg('whyS')).replace('@NK@', seg('r.k', 'g1')).replace('@NV@', seg('r.v', 'g2')).replace('@OSUB@', seg('o.subS')).replace('@KT@', seg('k.titleS')).replace('@ARROW@', ARROW)
SETTINGS = """<div class="glass mb-set" data-tour="settings">
<span class="mb-lyr">Layer <b>{{ layerName }}</b></span>
<button type="button" class="mb-chip" id="settings-open" data-tour="settings-open" aria-haspopup="menu" aria-expanded="{{ menuAria }}" aria-controls="settings-menu" ref="{{ setGear }}" onClick="{{ gearClick }}" onKeyDown="{{ gearKey }}">@GEAR@<span>Settings</span></button>
<sc-if value="{{ menuOn }}" hint-placeholder-val="{{ false }}"><div class="glass mb-menu" id="settings-menu" data-tour="settings-menu" role="menu" aria-label="Settings" ref="{{ setMenu }}" onKeyDown="{{ menuKey }}">
<p class="mb-mh" id="settings-h-layer">Layer</p>
<div class="mb-mg" role="group" aria-labelledby="settings-h-layer"><sc-for list="{{ setLayers }}" as="sl" hint-placeholder-count="4"><button type="button" class="mb-mi" role="menuitemradio" data-mi="1" id="{{ sl.id }}" aria-checked="{{ sl.on }}" onClick="{{ sl.pick }}"><span class="mb-rad" aria-hidden="true"></span><span class="mb-mil">{{ sl.label }}</span></button></sc-for></div>
<div class="mb-msep" role="separator"></div>
<button type="button" class="mb-mi" role="menuitemcheckbox" data-mi="1" id="settings-explain" aria-checked="{{ explainOn }}" onClick="{{ setExplain }}"><span class="mb-mil">Explanations</span><span class="mb-tg" aria-hidden="true"><span></span></span></button>
<button type="button" class="mb-mi" role="menuitemcheckbox" data-mi="1" id="settings-motion" aria-checked="{{ motionOn }}" onClick="{{ setMotionT }}"><span class="mb-mil">Motion</span><span class="mb-tg" aria-hidden="true"><span></span></span></button>
<div class="mb-msep" role="separator"></div>
<p class="mb-mh" id="settings-h-palette">Palette</p>
<div class="mb-mg" role="group" aria-labelledby="settings-h-palette"><sc-for list="{{ setPals }}" as="sp" hint-placeholder-count="4"><button type="button" class="mb-mi" role="menuitemradio" data-mi="1" id="{{ sp.id }}" aria-checked="{{ sp.on }}" onClick="{{ sp.pick }}"><span class="mb-psw" aria-hidden="true" style="background: {{ sp.ground }}"><span style="background: {{ sp.accent }}"></span></span><span class="mb-mil">{{ sp.label }}</span></button></sc-for></div>
</div></sc-if>
</div>""".replace('@GEAR@', GEAR)

MARKUP = """<div class="mb pal-{{ pal }}{{ stillCls }}" ref="{{ setRoot }}">
<div class="mb-stage">
<div class="mb-view" data-tour="drawing" aria-hidden="true"></div>
<canvas ref="{{ setCanvas }}" class="mb-canvas" role="img" aria-label="Three-dimensional drawing. In Search ranges: the smallest and the largest architecture of the current ranges, as two outlines. In Model: the model -- the window, the encoder's stem and stages, the head, the embedding on its sphere, the flow's transforms and the posterior; drag to turn, scroll to zoom, click a part to open it."></canvas>
<sc-if value="{{ hasErr }}" hint-placeholder-val="{{ false }}"><p class="mb-err">{{ err }}</p></sc-if>
<sc-if value="{{ tipOn }}" hint-placeholder-val="{{ false }}"><div class="mb-tip" style="left: {{ tipX }}px; top: {{ tipY }}px">@TIP@</div></sc-if>
<div class="mb-rbar" data-tour="render-bar">
<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}"><div class="glass mb-rleg" data-tour="render-legend" role="group" aria-label="The drawing: the two ends of the ranges">
<span class="mb-lg"><span class="mb-swl" aria-hidden="true"></span>smallest<span class="mb-lgn">{{ rgLoN }}</span></span>
<span class="mb-lg"><span class="mb-swl hi" aria-hidden="true"></span>largest<span class="mb-lgn">{{ rgHiN }}</span></span>
<button type="button" class="mb-chip" data-tour="show-instance" onClick="{{ showInstance }}">Show an instance</button>
</div></sc-if>
<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}"><div class="glass mb-vt" role="toolbar" aria-label="View" data-tour="view-tools">
@CHIPS@
<button type="button" class="mb-chip" onClick="{{ reset }}">Reset view</button>
</div></sc-if>
</div>
</div>
<header class="mb-top">
<div class="glass mb-brand">
<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">@MARK@</svg>
<div><p class="mb-h1">Architecture</p><p class="mb-sub">The joint DSN and NPE</p></div>
</div>
<div class="glass mb-tools" role="group" aria-label="Mode" data-tour="mode"><sc-for list="{{ modes }}" as="md" hint-placeholder-count="2"><button type="button" class="mb-chip" id="{{ md.id }}" aria-pressed="{{ md.on }}" aria-disabled="{{ md.dis }}" onClick="{{ md.pick }}" style="background: {{ md.bg }}; color: {{ md.fg }}; border-color: {{ md.bd }}">{{ md.label }}</button></sc-for></div>
<div class="mb-grow"></div>
<div class="glass mb-tools"><button type="button" class="mb-chip" data-tour="tutorials" aria-expanded="{{ tourMenuOn }}" onClick="{{ tourMenu }}">Tutorials</button></div>
<nav class="glass mb-tools" aria-label="Other windows" data-tour="links"><a class="mb-chip" href="Preprocess.dc.html">How preprocessing works</a><a class="mb-chip" href="Processing.dc.html">Processing layout</a></nav>
@SETTINGS@
</header>
<aside class="glass mb-left" aria-label="The search's ranges, or the model's values" data-tour="left" ref="{{ setLeft }}">
@LEFTR@
@LEFTM@
</aside>
<aside class="glass mb-right" aria-label="Inspector" data-tour="inspector">
@EXCARD@
@SCARD@
@INSPECTOR@
</aside>
<footer class="glass mb-hud" aria-label="Live numbers" data-tour="hud">
<sc-if value="{{ modeModel }}" hint-placeholder-val="{{ false }}">
<div class="mb-hb"><p class="mb-hk">Parameters per member</p><p class="mb-hv">{{ hudTot }}</p><p class="mb-hs">encoder {{ hudEnc }} &#183; flow {{ hudFlow }}</p></div>
<div class="mb-hb"><p class="mb-hk">All {{ hudM }} members</p><p class="mb-hv">{{ hudAll }}</p><p class="mb-hs">equal-weight mixture</p></div>
<div class="mb-hb mb-hwide"><p class="mb-hk">Length through the encoder</p><p class="mb-hm">{{ hudLen }}</p><p class="mb-hs">receptive field {{ hudRf }} bins</p></div>
<sc-if value="{{ hasWarn }}" hint-placeholder-val="{{ false }}"><button type="button" class="mb-warn" onClick="{{ showWarn }}">{{ hudWarn }}</button></sc-if>
</sc-if>
<sc-if value="{{ modeRanges }}" hint-placeholder-val="{{ true }}"><sc-for list="{{ hudSpace }}" as="h" hint-placeholder-count="3"><div class="mb-hb"><p class="mb-hk">{{ h.k }}</p><p class="mb-hm">{{ h.v }}</p></div></sc-for><sc-if value="{{ hasHudProb }}" hint-placeholder-val="{{ false }}"><span class="mb-hprob">{{ hudProb }}</span></sc-if></sc-if>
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
<p class="mb-dp">@TVTEXT@</p>
<sc-if value="{{ tvWaiting }}" hint-placeholder-val="{{ true }}"><p class="mb-wait">Waiting for you</p></sc-if>
<div class="mb-coachb">
<sc-if value="{{ tvHasAction }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ tvDo }}">Do it for me</button></sc-if>
<sc-if value="{{ tvNotFirst }}" hint-placeholder-val="{{ true }}"><button type="button" class="mb-chip" onClick="{{ tvBack }}">Back</button></sc-if>
<button type="button" class="mb-chip" aria-disabled="{{ tvWaiting }}" onClick="{{ tvNext }}" style="opacity: {{ tvNextOp }}">{{ tvNextLabel }}</button>
<button type="button" class="mb-chip" onClick="{{ tvEnd }}">End</button>
</div>
</div></sc-if>
</div>"""
CHIPS = '\n'.join([chip(PLAY + '<span>{{ playLabel }}</span>', 'playing', 'play', 'cpBg', 'cpFg', 'cpBd', 'play', ' aria-disabled="{{ playDis }}" title="{{ playTitle }}"'),
                   chip('Training objective', 'vLoss', 'tLoss', 'cvBg', 'cvFg', 'cvBd', 'chip-loss'),
                   chip('Ensemble', 'vGhosts', 'tGhosts', 'cgBg', 'cgFg', 'cgBd', 'chip-ghosts'),
                   chip('Labels', 'vLabels', 'tLabels', 'clBg', 'clFg', 'clBd', 'chip-labels')])
for k, v in (('@TIP@', seg('tipS')), ('@CHIPS@', CHIPS), ('@MARK@', MARK), ('@SETTINGS@', SETTINGS), ('@LEFTR@', LEFT_RANGES),
             ('@LEFTM@', LEFT_MODEL), ('@EXCARD@', EXCARD), ('@SCARD@', SCARD), ('@INSPECTOR@', INSPECTOR), ('@TVTEXT@', seg('tvTextS', 'g8'))):
    assert MARKUP.count(k) == 1, k
    MARKUP = MARKUP.replace(k, v)
assert '@' not in MARKUP.replace('aria-label', ''), 'a token was left: ' + re.findall(r'@\w+@', MARKUP)[0]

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
""" % (THREE_URL, CSS, MARKUP, json.dumps(PROPS, separators=(',', ':')), logic)
os.makedirs(OUT, exist_ok=True)
out = OUT + '/Builder.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
