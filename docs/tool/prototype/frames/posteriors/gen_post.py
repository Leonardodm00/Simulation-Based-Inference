"""Generates Posteriors.dc.html (contract V10, D-238 item 4; D-239): the layout "Posteriors". The family of the
Processing layout (frames/processing/gen_proc.py: its CSS and its shell, copied here and changed): the top bar with the
settings menu (V1), the rail (Arrangement, Tutorials), panels arranged by presets (shared/arrangements.json), the right
menu in two cards (Inference, View), the Run panel with the route (V8.2), the status bar, the tours.
The data: post_data.json, written by post_data.py (illustrative, seeded; not in the repository).
Texts: per id, ../texts/explain.json when it holds the id, else shared/explain_stub.json.
Usage: python3 gen_post.py [out_dir]   (default /home/claude/work/frames_d232/post)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FR = os.path.dirname(HERE.rstrip('/')) + '/'
SHARED = FR + 'shared/'
TEXTS = FR + 'texts/explain.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/post'
DATA = os.path.join(OUT, 'data', 'post_data.json')     # written by post_data.py
TOURS = HERE + 'posteriors.tours.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


def jdump(o):
    return json.dumps(o, ensure_ascii=True, separators=(',', ':'))


stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
db = {'params': dict(stub['params']), 'names': dict(stub.get('names', {}))}
if os.path.isfile(TEXTS):
    tx = json.load(open(TEXTS, encoding='utf8'))
    db['params'].update(tx.get('params', {}))
    db['names'].update(tx.get('names', {}))
PALJ = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
logic = read(HERE + 'post_logic.js')
for tok, val in (('/*POST_CORE*/', body(read(HERE + 'post_core.js'), 'function postCore(D) {')),
                 ('/*POST_DRAW*/', body(read(HERE + 'post_draw.js'), 'function postDraw() {')),
                 ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
                 ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
                 ('/*EXPLAIN_DB*/', jdump(db)), ('/*NAMES*/', jdump(json.load(open(SHARED + 'names.json', encoding='utf8')))),
                 ('/*PALS*/', jdump(PALJ)), ('/*ARRS*/', jdump(json.load(open(SHARED + 'arrangements.json', encoding='utf8')))),
                 ('/*DATA*/', jdump(json.load(open(DATA)))),
                 ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')), ('/*TOURS*/', jdump(json.load(open(TOURS, encoding='utf8'))))):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad


def pal_css(k, p):
    v = {'ground': p['ground'], 'surface': p['surface'], 'line': p['line'], 'ink': p['ink'], 'muted': p['muted'], 'accent': p['accent'],
         'on-accent': p['on'], 'flag': p['flag'], 'glass': p['glass'], 'hair': p['hair'], 'hair2': p['hair2'], 'sel': p['sel'], 'shadow': p['shadow'],
         'accent2': p['accent2'], 'accent3': p['accent3'], 'ok': p['ok']}
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % kv for kv in v.items()))


PAL_CSS = '\n'.join(pal_css(k, PALJ['palettes'][k]) for k in PALJ['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
# the Processing layout's CSS (frames/processing/gen_proc.py, copied 2026-12-01), then this layout's own rules
CSS = """
body{margin:0}
a{color:var(--ink)}
@PALS@
sc-if,sc-for{display:contents}
.wb.font-lora{--sans:Lora,Georgia,serif;--bold:600}
.wb{position:relative;height:100vh;min-height:600px;display:flex;flex-direction:column;background:var(--ground);color:var(--ink);font-family:var(--sans);font-size:13px;--sans:Lato,system-ui,sans-serif;--bold:700;-webkit-font-smoothing:antialiased;overflow:hidden}
.wb-top{flex:none;display:flex;align-items:center;gap:10px;padding:0 10px;border-bottom:1px solid var(--line);white-space:nowrap;min-width:0}
.wb-name{font-size:14px;font-weight:var(--bold)}
@media (max-width:1279px){.wb-top .wb-btn{padding:0 7px}.wb-name{font-size:13px}}
.wb-narrow{display:none!important}
@media (max-width:1379px){.wb-wide{display:none!important}.wb-narrow{display:inline-flex!important}}
.wb-grow{flex-grow:1}
.wb-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.wb-tabs{display:flex;gap:10px}
.wb-tab{min-height:38px;padding:0 2px;font:inherit;font-size:13px;background:transparent;border:none;cursor:pointer}
.wb-btn{display:inline-flex;align-items:center;gap:6px;min-height:38px;min-width:38px;padding:0 10px;font:inherit;font-size:12.5px;border-radius:4px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none;box-sizing:border-box;justify-content:center}
.wb-btn:hover{border-color:var(--hair2)}
.wb-btn[disabled]{opacity:.4;cursor:default}
.wb-quiet{border-color:transparent;color:var(--muted)}
.wb-ph .wb-quiet{min-width:30px;padding:0 6px}
.wb-quiet:hover{color:var(--ink)}
.wb-pri{border-color:var(--accent)}
.wb-sw{width:38px;height:38px;padding:0;border:none;background:transparent;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.wb-sw>span{width:16px;height:16px;border-radius:50%;overflow:hidden}
.wb-main{flex:1;display:flex;min-height:0}
.wb-rail{flex:none;display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 0;border-right:1px solid var(--line);box-sizing:border-box}
.wb-rb{position:relative;width:38px;height:38px;border:none;border-radius:4px;background:transparent;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0}
.wb-rb:hover{background:var(--sel)}
.wb-rb i{position:absolute;left:-7px;top:9px;width:2px;height:20px;border-radius:1px}
.wb-sheet{flex:none;display:flex;flex-direction:column;border-right:1px solid var(--line);background:var(--surface);min-height:0;box-sizing:border-box}
.wb-sh{flex:none;display:flex;align-items:center;gap:8px;height:44px;padding:0 6px 0 14px;border-bottom:1px solid var(--line)}
.wb-sht{font-size:13.5px;font-weight:var(--bold)}
.wb-sc{flex:1;overflow-y:auto;padding:4px 14px 20px}
.wb-centre{flex:1;position:relative;min-width:0;min-height:0}
.wb-zones{position:absolute;inset:6px}
.wb-panel{position:absolute;box-sizing:border-box;padding:3px;display:flex}
.wb-pi{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);position:relative}
.wb-ph{flex:none;display:flex;align-items:center;gap:8px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);white-space:nowrap;overflow:hidden}
.wb-pt{font-size:12.5px;font-weight:var(--bold);flex:none;white-space:nowrap}
.wb-hv{flex:none;gap:2px}
.wb-sm{padding:2px 7px;font-size:11.5px;min-height:0}
.wb-cap{flex:none;padding:2px 8px 3px;font-size:10.5px;line-height:13px;color:var(--muted);overflow:hidden;box-sizing:border-box}
.wb-cap span{line-height:13px}
.wb-prov{font-size:11px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:0 100 auto;min-width:0}
.wb-pb{flex:1;position:relative;min-height:0;overflow:hidden;display:flex;flex-direction:column}
.wb-cv{display:block;width:100%;height:100%}
.wb-pc canvas.wb-cv{position:absolute;left:0;top:0}
.wb-cvw{position:relative;width:100%}
.wb-wait{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);font-size:11.5px;background:var(--surface);padding:2px 8px;border-radius:4px;white-space:nowrap}
.wb-empty{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);max-width:calc(100% - 24px);text-align:center;color:var(--muted);font-size:12px;pointer-events:none;background:var(--surface);padding:2px 6px}
.wb-tip{position:absolute;pointer-events:none;font-family:@MONO@;font-size:11px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:2px 6px;white-space:nowrap}
.wb-scale{flex:none;display:flex;flex-wrap:wrap;align-items:center;align-content:center;gap:0 6px;padding:0 8px;font-size:11px;line-height:22px;color:var(--muted);white-space:nowrap;overflow:hidden;box-sizing:border-box}
.wb-sgrp{display:inline-flex;align-items:center;gap:6px;flex:1 1 auto;min-width:0;max-width:260px}
.wb-kn{font-family:var(--sans);font-size:12px;color:var(--muted)}
.wb-lib{display:inline-block;margin:0;font-family:@MONO@;font-size:10.5px;color:var(--muted);opacity:.75;overflow-wrap:anywhere}
.wb-wrap{min-width:0;padding:4px 0;line-height:1.35;overflow-wrap:normal;hyphens:auto}
.wb-ell{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;padding:3px 0;line-height:1.4}
.wb-pc{flex:1;position:relative;min-height:0}
.wb-legend{flex:none;display:flex;flex-wrap:wrap;align-content:center;align-items:center;gap:0 12px;padding:0 8px;font-size:11.5px;color:var(--ink);white-space:nowrap;overflow:hidden;box-sizing:border-box}
.wb-lgi{display:inline-flex;align-items:center;gap:4px}
.wb-span{position:relative;height:30px;margin-top:4px}
.wb-r2{position:absolute;left:0;right:0;top:0;pointer-events:none;background:transparent}
.wb-r2::-webkit-slider-thumb{pointer-events:auto}
.wb-r2::-moz-range-thumb{pointer-events:auto}
.wb-mini{position:relative;width:100%;height:0;border:1px solid var(--line);border-radius:4px;margin:6px 0;box-sizing:border-box}
.wb-ms{position:absolute;box-sizing:border-box;padding:2px}
.wb-msb{width:100%;height:100%;border:1px solid var(--line);border-radius:3px;background:transparent;color:var(--ink);font:inherit;font-size:11px;cursor:pointer;padding:0 4px;display:flex;align-items:center;justify-content:center;min-width:0}
.wb-msx{position:absolute;right:2px;top:2px;width:22px;height:22px;border:none;background:transparent;color:var(--muted);cursor:pointer;font-size:13px;padding:0}
.wb-thumbs{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.wb-thumb{position:relative;height:38px;border:1px solid var(--line);border-radius:3px;background:transparent;cursor:pointer;padding:0}
.wb-thumb i{position:absolute;box-sizing:border-box;border:1px solid var(--hair2);border-radius:1px}

.wb-ramp{display:flex;flex:1 0 24px;max-width:160px;height:8px}
.wb-phn{gap:2px;padding:0 0 0 6px}.wb-phn .wb-quiet{min-width:24px;padding:0 2px}.wb-phn .wb-pt{font-size:11.5px}
.wb-scalen{flex:none;display:flex;align-items:flex-end;padding:0 8px;font-size:11px;line-height:1.3;color:var(--muted);overflow-wrap:break-word;box-sizing:border-box}
.wb-ramp span{flex:1}
.wb-pop{position:absolute;z-index:5;right:4px;width:300px;max-width:calc(100vw - 80px);overflow-y:auto;padding:4px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-opt{padding:4px 4px 6px;border-bottom:1px solid var(--hair);border-radius:2px}
.wb-ih{display:flex;align-items:center;gap:8px;min-height:38px}
.wb-in{flex:1 1 40%;min-width:30%;font-size:12.5px}
.wb-iv{flex:0 1 auto;min-width:0;font-family:@MONO@;font-size:12px;text-align:right;overflow-wrap:anywhere}
.wb-code{margin:0;font-family:@MONO@;font-size:11px;color:var(--muted);overflow-wrap:anywhere}
.wb-note{margin:2px 0 0;font-size:11.5px;color:var(--muted)}
.wb-tag{display:inline-block;font-size:11px;padding:0 5px;border:1px solid var(--line);border-radius:3px;color:var(--muted);white-space:nowrap}
.wb-i{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 12px Georgia,serif;cursor:pointer;padding:0}
.wb-i[aria-pressed="true"]{border-color:var(--accent)}
.wb-range{width:100%;accent-color:var(--accent);min-height:30px;margin:0}
.wb-gt{margin:16px 0 2px;font-size:12px;font-weight:var(--bold);color:var(--muted)}
.wb-gt:first-child{margin-top:8px}
.wb-rec{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-mono{font-family:@MONO@;font-size:11.5px}
.wb-mut{color:var(--muted)}
.wb-ov{display:block;width:100%;height:46px;cursor:pointer;border:1px solid var(--line);border-radius:4px;box-sizing:border-box}
.wb-num{width:72px;min-height:38px;padding:0 6px;font:inherit;font-size:12.5px;color:var(--ink);background:transparent;border:1px solid var(--line);border-radius:4px}
.wb-q{width:100%;min-height:38px;padding:0 8px;box-sizing:border-box;font:inherit;color:var(--ink);background:transparent;border:1px solid var(--line);border-radius:4px;margin:8px 0 4px}
.wb-kv{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:2px 10px;padding:3px 0;border-bottom:1px solid var(--hair);font-family:@MONO@;font-size:11px;line-height:1.45}
.wb-kv span:first-child{color:var(--muted)}
.wb-kv span{overflow-wrap:anywhere}
.wb-kvw{grid-column:1/-1;margin:0}
.wb-kv3{grid-template-columns:64px minmax(0,1fr)}
.wb-kv .wb-kvr span,.wb-kv .wb-path span{color:var(--ink)}
.wb-kv .wb-kvr .wb-krn{color:var(--muted)}
.wb-kvr{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1px 10px;padding:0 0 0 12px}
.wb-path{display:flex;min-width:0;margin:2px 0 0;font-family:@MONO@;font-size:11px;line-height:1.45;color:var(--ink)}
.wb-path .wb-pth{flex:0 1 auto;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;overflow-wrap:normal}
.wb-path .wb-ptl{flex:none;white-space:nowrap;overflow-wrap:normal}
.wb-tbl{width:100%;border-collapse:collapse;font-family:@MONO@;font-size:10.5px}
.wb-tbl th{position:sticky;top:0;background:var(--surface);text-align:left;font-weight:400;color:var(--muted);border-bottom:1px solid var(--line);padding:3px 4px}
.wb-tbl td{padding:2px 4px;border-bottom:1px solid var(--hair)}
.wb-tw{max-height:260px;overflow:auto;border:1px solid var(--hair);border-radius:4px}
.wb-pre{margin:4px 0;padding:8px 10px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:11px;line-height:1.45;white-space:pre;overflow:auto;max-height:280px}
.wb-step{border-left:2px solid var(--line);padding:4px 0 6px 10px;margin:6px 0}
.wb-crow{display:grid;grid-template-columns:16px minmax(0,1.3fr) minmax(0,.9fr) minmax(0,.9fr) auto;align-items:center;gap:6px;min-height:34px;font-size:12px;border-bottom:1px solid var(--hair)}
.wb-crow2{display:grid;grid-template-columns:16px minmax(min-content,1fr) auto auto;align-items:center;gap:6px;min-height:34px;font-size:12px;border-bottom:1px solid var(--hair)}
.wb-cls{margin:12px 0 2px;font-size:12px;font-weight:var(--bold);color:var(--muted);display:flex;gap:8px;align-items:center}
.wb-flag{color:var(--flag);font-weight:var(--bold)}
.wb-prob{margin:2px 0;font-size:11.5px;color:var(--flag)}
.wb-zg{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin:6px 0}
.wb-zc{position:relative;min-height:46px;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:11.5px;cursor:pointer;padding:4px 18px 4px 6px;text-align:left}
.wb-zx{position:absolute;right:0;top:0;width:38px;height:38px;border:none;background:transparent;color:var(--muted);cursor:pointer;font-size:14px}
.wb-status{flex:none;display:flex;align-items:center;gap:12px;padding:0 10px;border-top:1px solid var(--line);font-size:12px;white-space:nowrap;overflow:hidden}
.wb-sc2{min-height:30px;padding:0 8px;font:inherit;font-size:11.5px;border:1px solid var(--line);border-radius:12px;background:transparent;color:var(--ink);cursor:pointer}
.wb-mark{min-height:38px;border:none;background:transparent;font:inherit;font-size:12px;cursor:pointer;padding:0 4px}
.wb-menu{position:absolute;z-index:6;width:380px;max-height:70vh;overflow-y:auto;padding:10px 12px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-mi{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;padding:6px 4px;min-height:40px;cursor:pointer}
.wb-ex{border:1px solid var(--accent);border-radius:4px;padding:8px 10px;margin:8px 0}
.wb-foot{flex:none;max-height:45%;overflow-y:auto;border-top:1px solid var(--line);padding:0 14px}
.wb-barcard{position:absolute;z-index:7;right:12px;width:420px;max-height:50vh;overflow-y:auto;background:var(--surface);padding:0 10px;border-radius:4px;box-shadow:var(--shadow)}
.wb-dl{margin:8px 0 2px;font-size:11px;font-weight:var(--bold);color:var(--muted)}
.wb-dp{margin:0;font-size:12.5px;line-height:1.5}
sub,sup{font-size:.72em;line-height:0}
.wb-ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:6px;transition:left .35s,top .35s,width .35s,height .35s}
.wb-coach{z-index:11!important;position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
.wb-zoom{position:absolute;inset:0;padding:8px 12px;display:flex;flex-direction:column;gap:8px;overflow:auto}
.wb-zrow{display:flex;gap:12px;align-items:flex-start}
.wb-zmain{flex:1;min-width:0;display:flex;flex-direction:column;gap:8px}
.wb-zs{overflow-y:auto;border:1px solid var(--line);border-radius:4px;background:var(--surface)}
.wb-probe{flex:none;border:1px solid var(--line);border-radius:4px;padding:8px;background:var(--surface)}
.wb-cvz{display:block;width:100%}
.wb-still,.wb-still *{animation:none!important;transition:none!important}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.wb-lname{font-size:12.5px;color:var(--muted);white-space:nowrap}
.wb-gear{gap:6px}
.wb-back{position:fixed;inset:0;z-index:9;background:transparent}
.wb-set{position:absolute;z-index:10;right:8px;width:300px;max-height:80vh;overflow-y:auto;padding:6px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-seth{margin:10px 0 4px;font-size:11.5px;font-weight:var(--bold);color:var(--muted)}
.wb-seti{display:flex;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left;box-sizing:border-box}
.wb-seti:hover,.wb-rmh:hover,.wb-anb:hover{background:var(--sel)}
.wb-seti .wb-mk{width:14px;flex:none;color:var(--accent);font-size:10px}
.wb-tg{margin-left:auto;font-family:@MONO@;font-size:11.5px;color:var(--muted)}
.wb-rm{flex:none;display:flex;flex-direction:column;border-left:1px solid var(--line);background:var(--ground);min-height:0;box-sizing:border-box}
.wb-rmt{flex:none;display:flex;align-items:center;gap:6px;height:40px;padding:0 4px 0 12px;box-sizing:border-box}
.wb-rmc{flex:1;display:flex;flex-direction:column;gap:6px;padding:0 6px 6px;overflow:hidden;min-height:0}
.wb-rms{display:flex;flex-direction:column;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);overflow:hidden;box-sizing:border-box}
.wb-rms>.wb-rmh{flex:none;border-bottom:1px solid var(--hair)}
.wb-rms>.wb-rmb{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden}
.wb-anp{margin:2px 0 0;padding:0 0 4px;border-top:1px solid var(--hair)}
.wb-rmh{display:flex;align-items:center;gap:8px;width:100%;min-height:40px;padding:0 10px;border:none;background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:var(--bold);cursor:pointer;text-align:left;box-sizing:border-box}
.wb-rmh .wb-chev{margin-left:auto;color:var(--muted);font-weight:400}
.wb-rmb{padding:0 10px 10px}
.wb-rmstrip{display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 0}
.wb-ang{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:4px 0 6px}
.wb-anb{position:relative;display:flex;flex-direction:column;align-items:flex-start;gap:2px;min-height:56px;padding:6px 8px;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left;box-sizing:border-box;min-width:0}
.wb-anb[disabled]{opacity:.45;cursor:default}
.wb-anb .wb-ans{font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.wb-anb .wb-ani{display:flex;align-items:center;gap:6px}
.wb-anw{display:flex;align-items:flex-start;gap:2px}
.wb-anw .wb-anb{flex:1}
.wb-wt{display:flex;align-items:center;gap:8px;width:100%;min-height:34px;padding:0 4px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-wt[disabled]{opacity:.45;cursor:default}
.wb-box{width:14px;height:14px;flex:none;border:1.5px solid var(--muted);border-radius:3px;box-sizing:border-box;display:grid;place-items:center;font-size:10px;line-height:1;color:var(--on-accent)}
.wb-box.on{background:var(--accent);border-color:var(--accent)}
.wb-run{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:10px 0 2px}
.wb-ovl{flex:none;display:flex;flex-wrap:wrap;align-content:center;align-items:center;gap:2px 6px;padding:0 6px;border-top:1px solid var(--hair);overflow:hidden;box-sizing:border-box}
.wb-ovb{display:inline-flex;align-items:center;gap:5px;min-height:26px;padding:0 6px;border:1px solid transparent;border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:11.5px;cursor:pointer;white-space:nowrap}
.wb-ovb[aria-pressed=true]{border-color:var(--line)}
.wb-reg{flex:none;display:flex;flex-wrap:wrap;align-content:center;align-items:center;gap:0 4px;padding:0 6px;overflow:hidden;box-sizing:border-box}
.wb-regb{display:inline-flex;align-items:center;gap:4px;min-height:28px;padding:0 5px;border:none;border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:11.5px;cursor:pointer;white-space:nowrap}
span.wb-regb{cursor:default;color:var(--muted)}
.wb-regb:hover{background:var(--sel)}
.wb-pk{position:absolute;z-index:6;padding:6px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow);overflow-y:auto}
.wb-pkc{display:block;margin:4px 0;cursor:crosshair;touch-action:none}
.wb-pkreg{display:flex;flex-wrap:wrap;gap:0 2px;margin:2px 0 4px}
@media (max-width:1099px){.wb-rm{width:auto!important;border-left:none;border-top:1px solid var(--line)}.wb-rmc{max-height:none;overflow:visible}.wb-rms{flex:none!important}.wb-rms>.wb-rmb{overflow:visible}}
@media (max-width:1099px){.wb{height:auto;overflow:visible}.wb-main{flex-direction:column}.wb-rail{flex-direction:row;border-right:none;border-bottom:1px solid var(--line);padding:0 8px}.wb-sheet{width:auto!important;border-right:none;border-bottom:1px solid var(--line);max-height:70vh}
.wb-zones{position:static;display:flex;flex-direction:column;gap:6px;padding:6px}.wb-panel{position:static!important;width:auto!important;height:340px!important}.wb-top{flex-wrap:wrap;height:auto!important;padding:4px 10px}.wb-status{flex-wrap:wrap;height:auto!important}}
@media (prefers-reduced-motion:reduce){.wb,.wb *{transition:none!important}}.wb-psub{flex:none;display:flex;align-items:center;gap:8px;padding:0 10px;font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden;box-sizing:border-box}
.wb-av{overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto}
.wb-flagm{display:inline-flex;align-items:center;gap:4px;font-weight:var(--bold);overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 100 auto}
.wb-verdict{flex:none;margin:0;padding:3px 10px 4px;font-size:12px;line-height:1.38;border-bottom:1px solid var(--hair)}
.wb-why{flex:none;margin:0;padding:2px 10px 3px;font-size:11px;line-height:1.35;color:var(--muted)}
.wb-emptyc{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:calc(100% - 40px);max-width:420px;text-align:center;color:var(--muted);font-size:12px;line-height:1.45}
.wb-emptyc p{margin:0 0 4px}
.wb-et{font-weight:var(--bold);color:var(--ink)}
.wb-prow{flex:none;display:flex;align-items:center;gap:8px;padding:0 8px;min-height:30px;font-size:11.5px;color:var(--muted);border-top:1px solid var(--hair);box-sizing:border-box}
.wb-sel{min-height:28px;font:inherit;font-size:12px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:0 4px}
.wb-navw{flex:none;padding:2px 8px 4px;border-top:1px solid var(--hair)}
.wb-navc{display:block;width:100%;cursor:grab;touch-action:none}
.wb-list{flex:none;max-height:96px;overflow-y:auto;padding:2px 10px 6px;border-top:1px solid var(--hair);font-size:11.5px}
.wb-lrow{display:flex;justify-content:space-between;gap:8px;line-height:20px;font-family:@MONO@;font-size:11px}
.wb-wd{flex:none;width:380px;max-width:45%;border-left:1px solid var(--hair);overflow-y:auto;padding:6px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-wdg{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:10px}
.wb-pinfo{font:italic 600 12px Georgia,serif}
.wb-rmhw{display:flex;align-items:center;border-bottom:1px solid var(--hair)}
.wb-rmhw .wb-rmh{flex:1;min-width:0}
.wb-route{font-size:11.5px;padding:0 6px;min-width:0;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;display:inline-block;line-height:36px}
.wb-rp{position:absolute;z-index:8;width:440px;max-width:calc(100vw - 80px);max-height:calc(100vh - 110px);overflow-y:auto;padding:6px 14px 12px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-rt{display:grid;grid-template-columns:18px minmax(0,1fr);gap:0 6px;width:100%;text-align:left;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;padding:6px 4px;min-height:40px;cursor:pointer}
.wb-rt .wb-mk{color:var(--accent)}
.wb-stp{display:grid;grid-template-columns:18px minmax(0,1fr);gap:0 6px;padding:3px 0;font-size:12px}
.wb-prog{margin:8px 0 2px;padding:6px 8px;border:1px solid var(--hair);border-radius:4px}
.wb-stg{display:flex;flex-wrap:wrap;gap:2px 10px;font-size:11.5px}
.wb-cmd{margin:4px 0;padding:6px 8px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:10.5px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}
.wb-pc>.wb-cvw{position:relative;width:100%}
.wb-prow .wb-lgi{white-space:nowrap}
.wb-spn{display:block;width:100%;cursor:grab;touch-action:none;margin-top:4px}
"""
CSS = CSS.replace('@MONO@', MONO).replace('@PALS@', PAL_CSS)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts, as a list of segments rendered inline (builder/gen_builder.py seg)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


def ibtn(v):
    """The "i" of a setting: only with the Explanations switch on."""
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-i" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def chips(lst, var='q', cls='wb-btn wb-sm'):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><button type="button" class="%s" data-tour="{{ %s.tour }}" aria-pressed="{{ %s.on }}" disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="min-height: 30px; background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}">{{ %s.label }}</button></sc-for>' % (lst, var, cls, var, var, var, var, var, var, var, var))


EXCARD = ("""<sc-if value="{{ exOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ex" data-tour="explain-card" aria-live="polite"><div class="wb-ih"><span class="wb-in" style="font-weight: var(--bold)">%s</span><button type="button" class="wb-btn wb-quiet" aria-label="Close the explanation" onClick="{{ exClose }}">&#215;</button></div>
<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><p class="wb-code">unit: {{ exUnit }}</p></sc-if>
<sc-for list="{{ exSections }}" as="xs" hint-placeholder-count="4"><p class="wb-dl">{{ xs.label }}</p><p class="wb-dp">%s</p></sc-for></div></sc-if>""" % (seg('exTitleS', 'et'), seg('xs.textS', 'xt')))

GEAR = ('<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 7a3 3 0 1 0 0.01 0z M10 1.8v2.4 M10 15.8v2.4 M1.8 10h2.4 M15.8 10h2.4 M4.2 4.2l1.7 1.7 M14.1 14.1l1.7 1.7 M4.2 15.8l1.7-1.7 M14.1 5.9l1.7-1.7" '
        'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>')
EXPAND_ICON = ('<sc-if value="{{ p.notZoom }}" hint-placeholder-val="{{ true }}"><svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><path d="M9.5 2.5h4v4 M13.5 2.5l-5 5 M6.5 13.5h-4v-4 M2.5 13.5l5-5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"></path></svg></sc-if>'
               '<sc-if value="{{ p.isZoom }}" hint-placeholder-val="{{ false }}"><svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><path d="M13.5 6.5h-4v-4 M9.5 6.5l5-5 M2.5 9.5h4v4 M6.5 9.5l-5 5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"></path></svg></sc-if>')
FLAG_ICON = '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 11V1.5 M2.5 2h6.5l-1.6 2.4 1.6 2.4H2.5" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"></path></svg>'

PANELS = """<sc-for list="{{ panels }}" as="p" hint-placeholder-count="3"><section class="wb-panel" data-tour="{{ p.tour }}" aria-label="{{ p.title }}" style="left: {{ p.l }}px; top: {{ p.t }}px; width: {{ p.w }}px; height: {{ p.h }}px"><div class="wb-pi">
<div class="wb-ph" style="height: {{ p.hdrH }}px"><span class="wb-pt">{{ p.title }}</span><span class="wb-grow"></span>
<button type="button" class="wb-btn wb-quiet wb-pinfo" data-tour="{{ p.infoTour }}" aria-label="{{ p.infoAria }}" title="{{ p.infoAria }}" aria-expanded="{{ p.infoOn }}" onClick="{{ p.toggleInfo }}">i</button>
<sc-if value="{{ p.hasOpts }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn wb-quiet" data-tour="{{ p.moreTour }}" aria-label="{{ p.moreAria }}" title="{{ p.moreAria }}" aria-expanded="{{ p.moreOn }}" onClick="{{ p.toggleMore }}">&#8943;</button></sc-if>
<button type="button" class="wb-btn wb-quiet" data-tour="{{ p.expandTour }}" aria-label="{{ p.expandAria }}" title="{{ p.expandAria }}" onClick="{{ p.expand }}">@EXP@</button></div>
<div class="wb-psub" style="height: {{ p.subH }}px"><span class="wb-av" data-tour="{{ p.availTour }}">{{ p.avail }}</span><sc-if value="{{ p.exp }}" hint-placeholder-val="{{ false }}"><span class="wb-tag">{{ p.expLabel }}</span></sc-if>
<sc-if value="{{ p.flagMark }}" hint-placeholder-val="{{ false }}"><span class="wb-flagm" data-tour="{{ p.flagTour }}" style="color: var(--flag)">@FLAG@<span>{{ p.flagText }}</span></span></sc-if></div>
<sc-if value="{{ p.hasVerdict }}" hint-placeholder-val="{{ false }}"><p class="wb-verdict" data-tour="{{ p.verdictTour }}" role="status" style="color: {{ p.verdictCol }}">{{ p.verdict }}</p></sc-if>
<sc-if value="{{ p.hasWhy }}" hint-placeholder-val="{{ false }}"><p class="wb-why">{{ p.why }}</p></sc-if>
<div class="wb-pb" style="flex-direction: {{ p.pbDir }}"><div class="wb-pc" style="overflow-y: {{ p.over }}">
<sc-if value="{{ p.showCv }}" hint-placeholder-val="{{ true }}"><div class="wb-cvw" style="height: {{ p.cvH }}"><canvas class="wb-cv" ref="{{ p.setCanvas }}" role="img" aria-label="{{ p.cvAria }}" style="cursor: {{ p.cursor }}; opacity: {{ p.dim }}" onPointerMove="{{ p.cvMove }}" onPointerLeave="{{ p.cvLeave }}" onClick="{{ p.cvClick }}"></canvas></div></sc-if>
<sc-if value="{{ p.hasEmpty }}" hint-placeholder-val="{{ false }}"><div class="wb-emptyc" data-tour="{{ p.emptyTour }}"><p class="wb-et">{{ p.emptyTitle }}</p><p>{{ p.emptyText }}</p></div></sc-if>
<sc-if value="{{ p.waiting }}" hint-placeholder-val="{{ false }}"><span class="wb-wait" role="status">{{ p.waitLabel }}</span></sc-if>
<sc-if value="{{ p.hasHover }}" hint-placeholder-val="{{ false }}"><span class="wb-tip" role="status" style="left: {{ p.hoverX }}px; top: {{ p.hoverY }}px">{{ p.hoverText }}</span></sc-if>
</div><sc-if value="{{ p.hasWin }}" hint-placeholder-val="{{ false }}"><div class="wb-wd" data-tour="window-card" role="dialog" aria-label="{{ p.wc.winTitle }}"><div class="wb-ih"><span class="wb-in" style="font-weight: var(--bold)">{{ p.wc.winTitle }}</span><span class="wb-mono wb-mut">{{ p.wc.winTime }}</span><button type="button" class="wb-btn wb-quiet" aria-label="Close the window" onClick="{{ p.wc.winClose }}">&#215;</button></div>
<div class="wb-row"><span style="font-weight: var(--bold)">{{ p.wc.winGate }}</span><span style="color: {{ p.wc.winGateCol }}">{{ p.wc.winGateNote }}</span></div>
<div><div style="position: relative; height: 170px"><canvas class="wb-cv" ref="{{ p.wc.winTraceRef }}" role="img" aria-label="The window&#8217;s IFR"></canvas></div><div style="position: relative; height: 262px; margin-top: 6px"><canvas class="wb-cv" ref="{{ p.wc.winMargRef }}" role="img" aria-label="The window&#8217;s posterior"></canvas></div></div>
<p class="wb-note">{{ p.wc.winCap }}</p></div></sc-if></div>
<sc-if value="{{ p.hasNav }}" hint-placeholder-val="{{ false }}"><div class="wb-navw" id="timenav" data-tour="timenav"><canvas class="wb-navc" id="timenav-window" ref="{{ p.navRef }}" style="height: {{ p.navH }}px" tabindex="0" role="slider" aria-label="Time shown" aria-valuemin="0" aria-valuemax="{{ p.navMax }}" aria-valuenow="{{ p.navNow }}" aria-valuetext="{{ p.navAria }}" onPointerDown="{{ p.nav.down }}" onPointerMove="{{ p.nav.move }}" onPointerUp="{{ p.nav.up }}" onDoubleClick="{{ p.nav.dbl }}" onKeyDown="{{ p.nav.key }}" onFocus="{{ p.nav.focus }}" onBlur="{{ p.nav.blur }}"></canvas>
<sc-if value="{{ p.hasNavMsg }}" hint-placeholder-val="{{ false }}"><p class="wb-note" role="status" style="margin: 0">{{ p.navMsg }}</p></sc-if></div></sc-if>
<sc-if value="{{ p.hasParamSel }}" hint-placeholder-val="{{ false }}"><div class="wb-prow" data-tour="win-param"><label class="wb-row" style="flex-wrap: nowrap"><span>Parameter</span><select class="wb-sel" aria-label="Parameter shown" onChange="{{ p.paramSet }}"><sc-for list="{{ p.paramOpts }}" as="po" hint-placeholder-count="3"><option value="{{ po.v }}" selected="{{ po.sel }}">{{ po.label }}</option></sc-for></select></label><span class="wb-grow"></span><span>subregions</span>
<sc-for list="{{ p.legend }}" as="lg" hint-placeholder-count="3"><span class="wb-lgi"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="{{ lg.d }}" fill="{{ lg.fill }}" stroke="{{ lg.stroke }}" stroke-width="1.5" opacity="{{ lg.op }}"></path></svg>{{ lg.label }}</span></sc-for></div></sc-if>
<sc-if value="{{ p.hasLegendOnly }}" hint-placeholder-val="{{ false }}"><div class="wb-prow" data-tour="{{ p.legendTour }}"><sc-for list="{{ p.legend }}" as="lg" hint-placeholder-count="3"><span class="wb-lgi"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="{{ lg.d }}" fill="{{ lg.fill }}" stroke="{{ lg.stroke }}" stroke-width="1.5" opacity="{{ lg.op }}"></path></svg>{{ lg.label }}</span></sc-for></div></sc-if>
<sc-if value="{{ p.hasList }}" hint-placeholder-val="{{ false }}"><div class="wb-list" data-tour="flagged-list"><p class="wb-gt" style="margin: 4px 0 2px">{{ p.listTitle }}</p><sc-for list="{{ p.list }}" as="li" hint-placeholder-count="3"><div class="wb-lrow"><span>{{ li.text }}</span><span>{{ li.p }}</span></div></sc-for></div></sc-if>
<sc-if value="{{ p.infoOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="info-card" role="dialog" aria-label="{{ p.infoAria }}" style="top: 40px; max-height: calc(100% - 48px)"><sc-for list="{{ p.infoRows }}" as="ir" hint-placeholder-count="4"><p class="wb-dl">{{ ir.k }}</p><p class="wb-dp">{{ ir.v }}</p></sc-for></div></sc-if>
<sc-if value="{{ p.moreOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="popover" role="dialog" aria-label="{{ p.moreAria }}" style="top: 40px; max-height: calc(100% - 48px)"><sc-for list="{{ p.opts }}" as="o" hint-placeholder-count="2"><div class="wb-opt"><p class="wb-dl">{{ o.name }}</p><div class="wb-row">@OCH@</div></div></sc-for></div></sc-if>
</div></section></sc-for>""".replace('@EXP@', EXPAND_ICON).replace('@FLAG@', FLAG_ICON).replace('@OCH@', chips('o.chips', 'oc'))

ARRANGE = """<sc-if value="{{ pgArrange }}" hint-placeholder-val="{{ false }}"><div data-tour="page-arrange">
<p class="wb-note">{{ layerNote }}</p>
<div class="wb-ih"><span class="wb-in wb-gt" style="margin: 8px 0 0">The main view</span><span class="wb-mut">{{ slotSelLabel }}</span></div>
<div class="wb-mini" data-tour="arr-mini" style="padding-top: {{ miniAspect }}%"><sc-for list="{{ miniSlots }}" as="ms" hint-placeholder-count="3"><div class="wb-ms" style="left: {{ ms.l }}%; top: {{ ms.t }}%; width: {{ ms.w }}%; height: {{ ms.h }}%"><button type="button" class="wb-msb" data-tour="{{ ms.tour }}" aria-label="{{ ms.aria }}" aria-pressed="{{ ms.on }}" onClick="{{ ms.pick }}" style="border-color: {{ ms.bd }}"><span class="wb-ell">{{ ms.label }}</span></button><sc-if value="{{ ms.hasX }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-msx" aria-label="Empty this slot" onClick="{{ ms.clear }}">&#215;</button></sc-if></div></sc-for></div>
<p class="wb-gt">Presets</p><div class="wb-row" data-tour="arr-presets">@PRE@</div>
<p class="wb-gt">Arrangements</p>
<div class="wb-thumbs" data-tour="arr-thumbs"><sc-for list="{{ thumbs }}" as="tb" hint-placeholder-count="12"><button type="button" class="wb-thumb" data-tour="{{ tb.tour }}" aria-label="{{ tb.aria }}" title="{{ tb.title }}" aria-pressed="{{ tb.on }}" onClick="{{ tb.pick }}" style="border-color: {{ tb.bd }}"><sc-for list="{{ tb.cells }}" as="tc" hint-placeholder-count="3"><i style="left: {{ tc.l }}%; top: {{ tc.t }}%; width: {{ tc.w }}%; height: {{ tc.h }}%"></i></sc-for></button></sc-for></div>
<p class="wb-gt">Panels</p>
<div data-tour="arr-panels"><sc-for list="{{ panelList }}" as="pl" hint-placeholder-count="9"><button type="button" class="wb-rec" data-tour="{{ pl.tour }}" disabled="{{ pl.dis }}" title="{{ pl.tip }}" style="opacity: {{ pl.op }}" onClick="{{ pl.pick }}"><span>{{ pl.title }}</span><span class="wb-mono wb-mut">{{ pl.at }}</span></button></sc-for></div>
<div class="wb-row" style="margin-top: 8px"><button type="button" class="wb-btn" data-tour="arr-reset" onClick="{{ resetArr }}">Reset</button></div>
<sc-if value="{{ showArrJson }}" hint-placeholder-val="{{ false }}"><pre class="wb-pre" data-tour="arr-json">{{ arrJson }}</pre></sc-if>
</div></sc-if>""".replace('@PRE@', chips('presetChips', 'pc'))

TOURS_PAGE = """<sc-if value="{{ pgTours }}" hint-placeholder-val="{{ false }}"><div data-tour="tour-list">
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="3"><button type="button" class="wb-mi" data-tour="{{ t.tour }}" onClick="{{ t.start }}"><span class="wb-mono">{{ t.minutes }}</span><span><b>{{ t.title }}</b><br><span class="wb-mut">{{ t.about }} &#183; {{ t.steps }}</span></span></button></sc-for>
<div class="wb-row" style="margin-top: 8px"><a class="wb-btn" data-tour="link-main" href="Main.dc.html">Main view</a></div>
</div></sc-if>"""

RM = """<aside class="wb-rm" id="rmenu" data-tour="rmenu" aria-label="Posteriors menu" style="width: {{ rmW }}px">
<sc-if value="{{ rmOpen }}" hint-placeholder-val="{{ true }}"><div class="wb-rmt"><span class="wb-sht">Posteriors</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="rmenu-collapse" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">&#8677;</button></div>
<div class="wb-rmc">
<section class="wb-rms" id="rmenu-infer" data-tour="rmenu-infer" style="flex: {{ rmInfFlex }}"><div class="wb-rmhw"><button type="button" class="wb-rmh" data-tour="rmenu-infer-head" aria-expanded="{{ rmInfOn }}" onClick="{{ rmInfT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 15c3 0 4-10 7-10s4 10 7 10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg><span>Inference</span><span class="wb-chev">{{ rmInfChev }}</span></button>
<button type="button" class="wb-btn wb-quiet wb-route" id="route-open" data-tour="route-open" ref="{{ routeRef }}" aria-haspopup="dialog" aria-expanded="{{ runPanelOn }}" aria-controls="run-panel" aria-label="{{ routeAria }}" title="{{ routeAria }}" onClick="{{ toggleRoute }}">{{ routeLabel }} &#9662;</button></div>
<sc-if value="{{ rmInfOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb">
<div data-tour="span"><div class="wb-ih"><span class="wb-in">Span</span><span class="wb-iv">{{ spanText }}</span>@ISPAN@</div>
<div id="span-nav" data-tour="span-nav"><canvas class="wb-spn" id="span-nav-window" ref="{{ spanRef }}" style="height: {{ navH }}px" tabindex="0" role="slider" aria-label="The span" aria-valuemin="0" aria-valuemax="{{ spanMax }}" aria-valuenow="{{ spanNow }}" aria-valuetext="{{ spanAria }}" onPointerDown="{{ spanNav.down }}" onPointerMove="{{ spanNav.move }}" onPointerUp="{{ spanNav.up }}" onDoubleClick="{{ spanNav.dbl }}" onKeyDown="{{ spanNav.key }}" onFocus="{{ spanNav.focus }}" onBlur="{{ spanNav.blur }}"></canvas></div>
<sc-if value="{{ hasSpanMsg }}" hint-placeholder-val="{{ false }}"><p class="wb-note" role="status">{{ spanMsg }}</p></sc-if>
<div class="wb-row" style="justify-content: space-between"><span class="wb-mut" style="font-size: 11.5px">{{ spanWin }}</span><a class="wb-btn wb-quiet wb-sm" data-tour="link-processing" href="Processing.dc.html">Open the Processing layout</a></div></div>
<div data-tour="draws"><div class="wb-ih"><span class="wb-in">Draws per window</span><div class="wb-row">@DRAWS@</div>@IDRAWS@</div></div>
<div class="wb-ih" data-tour="seed"><label class="wb-in" for="seed-input">Seed</label><input class="wb-num" id="seed-input" type="number" min="0" step="1" value="{{ seedV }}" onChange="{{ seedSet }}">@ISEED@</div>
<sc-if value="{{ showCmd }}" hint-placeholder-val="{{ false }}"><div data-tour="batch"><div class="wb-ih"><span class="wb-in">Batch rows</span><span class="wb-iv">{{ batchV }}</span>@IBATCH@</div><p class="wb-note" style="margin-top: 0">{{ batchNote }}</p></div></sc-if>
<div class="wb-run" data-tour="run-row"><button type="button" class="wb-btn wb-pri" id="infer-run" data-tour="infer-run" disabled="{{ runDis }}" onClick="{{ runGo }}">{{ runLabel }}</button>
<sc-if value="{{ isHpc }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" id="load-results" data-tour="load-results" disabled="{{ runDis }}" onClick="{{ loadResults }}">Load results</button></sc-if>
<span role="status" style="color: {{ runStateCol }}; font-size: 11.5px">{{ runState }}</span></div>
<sc-if value="{{ hasRunMsg }}" hint-placeholder-val="{{ false }}"><p class="wb-prob" role="alert">{{ runMsg }}</p></sc-if>
<sc-if value="{{ pv.on }}" hint-placeholder-val="{{ false }}"><div class="wb-prog" data-tour="progress"><div class="wb-stg"><sc-for list="{{ pv.stages }}" as="st" hint-placeholder-count="4"><span style="opacity: {{ st.op }}; font-weight: {{ st.weight }}">{{ st.label }}</span></sc-for></div>
<div class="wb-row" style="justify-content: space-between; margin-top: 4px"><span>{{ pv.text }}</span><span class="wb-mut">{{ pv.eta }}</span></div>
<sc-if value="{{ pv.hasCounts }}" hint-placeholder-val="{{ false }}"><p class="wb-note" style="margin: 2px 0 0">{{ pv.counts }}</p></sc-if>
<sc-if value="{{ pv.hasLog }}" hint-placeholder-val="{{ false }}"><pre class="wb-cmd" data-tour="progress-log">{{ pv.log }}</pre></sc-if></div></sc-if>
<sc-if value="{{ showCmd }}" hint-placeholder-val="{{ false }}"><div data-tour="command"><div class="wb-ih"><span class="wb-in">Command</span><button type="button" class="wb-btn wb-sm" data-tour="command-copy" onClick="{{ cmdCopy }}">{{ cmdCopyLabel }}</button></div><pre class="wb-cmd">{{ cmdText }}</pre></div></sc-if>
@EXCARD@
</div></sc-if></section>
<section class="wb-rms" id="rmenu-view" data-tour="rmenu-view" style="flex: {{ rmViewFlex }}"><button type="button" class="wb-rmh" data-tour="rmenu-view-head" aria-expanded="{{ rmViewOn }}" onClick="{{ rmViewT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M2 10c2.5-4 5-6 8-6s5.5 2 8 6c-2.5 4-5 6-8 6s-5.5-2-8-6z M10 8a2 2 0 1 0 0.01 0z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg><span>View</span><span class="wb-chev">{{ rmViewChev }}</span></button>
<sc-if value="{{ rmViewOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb">
<p class="wb-gt" style="margin-top: 6px">Example</p><div class="wb-row" data-tour="example-switch" role="group" aria-label="Example">@EX@</div>
<div data-tour="coordinates"><div class="wb-ih"><span class="wb-in wb-gt" style="margin: 10px 0 0">Coordinates</span>@ICOORD@</div><div class="wb-row" role="group" aria-label="Coordinates">@COORD@</div><p class="wb-note">{{ coordNote }}</p></div>
<p class="wb-gt">Arrangement</p><div class="wb-row" data-tour="view-presets">@PRV@<button type="button" class="wb-btn wb-quiet wb-sm" data-tour="view-arrange" onClick="{{ openArrange2 }}">More&#8230;</button></div>
<sc-if value="{{ hasFocusSel }}" hint-placeholder-val="{{ false }}"><div class="wb-ih" data-tour="view-focus"><label class="wb-in" for="focus-sel">Marginal in focus</label><select class="wb-sel" id="focus-sel" onChange="{{ focusSet }}"><sc-for list="{{ focusOpts }}" as="fo" hint-placeholder-count="3"><option value="{{ fo.v }}" selected="{{ fo.sel }}">{{ fo.label }}</option></sc-for></select></div></sc-if>
</div></sc-if></section>
</div></sc-if>
<sc-if value="{{ rmClosed }}" hint-placeholder-val="{{ false }}"><div class="wb-rmstrip" data-tour="rmenu-strip"><button type="button" class="wb-rb" data-tour="rmenu-expand" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">&#8676;</button><sc-for list="{{ rmStrip }}" as="rs" hint-placeholder-count="2"><button type="button" class="wb-rb" id="{{ rs.id }}" data-tour="{{ rs.id }}" aria-label="{{ rs.label }}" title="{{ rs.label }}" onClick="{{ rs.pick }}"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rs.icon }}" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button></sc-for></div></sc-if>
</aside>""".replace('@ISPAN@', ibtn('infoSpan')).replace('@DRAWS@', chips('drawChips', 'dc')).replace('@IDRAWS@', ibtn('infoDraws')).replace('@ISEED@', ibtn('infoSeed')).replace('@IBATCH@', ibtn('infoBatch')) \
    .replace('@EXCARD@', EXCARD).replace('@EX@', chips('exChips', 'ec')).replace('@ICOORD@', ibtn('infoCoord')).replace('@COORD@', chips('coordChips', 'cc')).replace('@PRV@', chips('presetChipsV', 'pv2'))

RUNP = """<sc-if value="{{ runPanelOn }}" hint-placeholder-val="{{ false }}"><div class="wb-rp" id="run-panel" data-tour="run-panel" role="dialog" aria-label="Run" style="right: {{ rpRight }}px; top: {{ rpTop }}px">
<div class="wb-ih"><span class="wb-sht">Run</span><span class="wb-grow"></span>@IROUTE@<button type="button" class="wb-btn wb-quiet" aria-label="Close the Run panel" onClick="{{ rpClose }}">&#215;</button></div>
<p class="wb-gt" style="margin-top: 4px">Where</p><div data-tour="run-route" role="radiogroup" aria-label="Where it runs"><sc-for list="{{ rpRoutes }}" as="ro" hint-placeholder-count="2"><button type="button" class="wb-rt" data-tour="{{ ro.tour }}" role="radio" aria-checked="{{ ro.on }}" onClick="{{ ro.pick }}"><span class="wb-mk">{{ ro.mark }}</span><span><b>{{ ro.label }}</b><br><span class="wb-mut" style="font-size: 11.5px">{{ ro.line }}</span></span></button></sc-for></div>
<p class="wb-gt">What the run performs</p><div data-tour="run-steps"><sc-for list="{{ rpSteps }}" as="rs2" hint-placeholder-count="4"><div class="wb-stp" data-tour="{{ rs2.tour }}"><span class="wb-box on" aria-hidden="true">&#10003;</span><span><b>{{ rs2.name }}</b> <span class="wb-mut">{{ rs2.line }}</span></span></div></sc-for><p class="wb-note">{{ rpTogether }}</p></div>
<p class="wb-gt">Settings</p><div data-tour="run-params"><sc-for list="{{ rpParams }}" as="rq" hint-placeholder-count="4"><div class="wb-kv"><span class="wb-kn">{{ rq.k }}</span><span>{{ rq.v }}</span></div></sc-for></div>
<sc-if value="{{ rpLocal }}" hint-placeholder-val="{{ true }}"><div class="wb-run" data-tour="run-local"><button type="button" class="wb-btn wb-pri" disabled="{{ runDis }}" onClick="{{ runGo }}">{{ runLabel }}</button><span class="wb-mut" style="font-size: 11.5px">{{ runState }}</span></div></sc-if>
<sc-if value="{{ rpHpc }}" hint-placeholder-val="{{ false }}"><div data-tour="run-job"><div class="wb-ih"><span class="wb-in wb-gt" style="margin: 10px 0 0">The job</span><button type="button" class="wb-btn wb-sm" data-tour="job-copy" onClick="{{ rpCopy }}">{{ rpCopyLabel }}</button></div><pre class="wb-cmd">{{ rpJob }}</pre>
<p class="wb-note">It would be written to <span class="wb-mono">{{ rpFile }}</span>. This page submits nothing: copy the job to the cluster and submit it there, then Load results.</p>
<div class="wb-run"><button type="button" class="wb-btn" disabled="{{ runDis }}" onClick="{{ loadResults }}">Load results</button></div></div></sc-if>
<sc-if value="{{ rpCfg }}" hint-placeholder-val="{{ false }}"><p class="wb-gt">As a configuration</p><pre class="wb-cmd" data-tour="run-config">{{ rpCfgJson }}</pre></sc-if>
</div></sc-if>""".replace('@IROUTE@', ibtn('infoRoute'))

MARKUP = """<div class="{{ rootCls }}" ref="{{ setRoot }}" onKeyDown="{{ onKey }}">
<header class="wb-top" data-tour="topbar" style="height: {{ geo.topH }}px">
<span class="wb-name" data-tour="layout-name">Posteriors</span>
<span class="wb-mono" data-tour="model-name" title="The model">{{ modelName }}</span><span class="wb-mono wb-mut" data-tour="rec-name" title="The recording">{{ recName }}</span>
<span class="wb-tag" data-tour="illustrative">{{ illus }}</span>
<a class="wb-btn wb-quiet" data-tour="link-viewer" href="Main.dc.html" title="Back to the front page">Viewer</a>
<span class="wb-grow"></span>
<span class="wb-lname" data-tour="layer-name">{{ layerName }}</span>
<button type="button" class="wb-btn wb-quiet wb-gear" id="settings-open" data-tour="settings-open" aria-haspopup="menu" aria-expanded="{{ setOn }}" aria-controls="settings-menu" ref="{{ setGear }}" onClick="{{ toggleSet }}">@GEAR@<span>Settings</span></button>
</header>
<sc-if value="{{ setOn }}" hint-placeholder-val="{{ false }}"><div class="wb-back" aria-hidden="true" onClick="{{ closeSet }}"></div><div class="wb-set" id="settings-menu" data-tour="settings-menu" role="menu" aria-label="Settings" style="top: {{ geo.topH }}px" onKeyDown="{{ setKey }}">
<p class="wb-seth">Layer</p><sc-for list="{{ setLayers }}" as="sl" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sl.id }}" data-tour="{{ sl.id }}" role="menuitemradio" aria-checked="{{ sl.on }}" onClick="{{ sl.pick }}"><span class="wb-mk">{{ sl.mark }}</span><span>{{ sl.label }}</span></button></sc-for>
<p class="wb-seth">Explanations</p><button type="button" class="wb-seti" id="settings-explain" data-tour="settings-explain" role="menuitemcheckbox" aria-checked="{{ setExplainOn }}" onClick="{{ setExplain }}"><span class="wb-mk"></span><span>Explanations</span><span class="wb-tg">{{ setExplainLabel }}</span></button>
<p class="wb-seth">Motion</p><button type="button" class="wb-seti" id="settings-motion" data-tour="settings-motion" role="menuitemcheckbox" aria-checked="{{ setMotionOn }}" onClick="{{ setMotion }}"><span class="wb-mk"></span><span>Motion</span><span class="wb-tg">{{ setMotionLabel }}</span></button>
<p class="wb-seth">Palette</p><sc-for list="{{ setPals }}" as="sp" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sp.id }}" data-tour="{{ sp.id }}" role="menuitemradio" aria-checked="{{ sp.on }}" onClick="{{ sp.pick }}"><span class="wb-mk">{{ sp.mark }}</span><span class="wb-sw" style="pointer-events: none; width: 22px; height: 22px"><span style="background: {{ sp.ground }}; border: 3px solid {{ sp.accent }}; box-sizing: border-box"></span></span><span>{{ sp.label }}</span></button></sc-for>
</div></sc-if>
<div class="wb-main">
<nav class="wb-rail" data-tour="rail" aria-label="Pages of the Posteriors layout" style="width: {{ geo.railW }}px"><sc-for list="{{ railItems }}" as="r" hint-placeholder-count="1"><button type="button" class="wb-rb" data-tour="{{ r.tour }}" aria-label="{{ r.label }}" title="{{ r.label }}" aria-pressed="{{ r.on }}" onClick="{{ r.pick }}"><i style="background: {{ r.bar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ r.icon }}" fill="none" stroke="{{ r.col }}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button></sc-for>
<span class="wb-grow"></span><button type="button" class="wb-rb" data-tour="tutorials" aria-label="Tutorials" title="Tutorials" aria-pressed="{{ toursOn }}" onClick="{{ toggleTours }}"><i style="background: {{ toursBar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3a7 7 0 1 0 0.01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round"></path></svg></button></nav>
<sc-if value="{{ sheetOn }}" hint-placeholder-val="{{ false }}"><aside class="wb-sheet" data-tour="sheet" aria-label="{{ sheetTitle }}" style="width: {{ sheetW }}px">
<div class="wb-sh"><span class="wb-sht">{{ sheetTitle }}</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closeSheet }}">&#215;</button></div>
<div class="wb-sc">
@ARRANGE@
@TOURSP@
</div></aside></sc-if>
<main class="wb-centre" data-tour="centre" aria-label="Panels" ref="{{ setCentre }}">
<div class="wb-zones" data-tour="zones">@PANELS@
<sc-if value="{{ noPanels }}" hint-placeholder-val="{{ false }}"><div class="wb-empty"><button type="button" class="wb-btn" onClick="{{ openArrange }}">{{ emptyText }} &#183; Arrangement</button></div></sc-if></div>
</main>
@RM@
</div>
@RUNP@
<footer class="wb-status" data-tour="statusbar" style="height: {{ geo.barH }}px">
<sc-if value="{{ sbTour }}" hint-placeholder-val="{{ false }}"><span class="wb-tag" data-tour="status-tour">{{ sbTourText }}</span></sc-if><span class="wb-mono" data-tour="status-rec">{{ sbRec }}</span><span class="wb-mono wb-mut" data-tour="status-span">{{ sbSpan }}</span>
<sc-if value="{{ sbHasGate }}" hint-placeholder-val="{{ false }}"><span data-tour="status-gate" style="color: {{ sbGateCol }}">{{ sbGate }}</span></sc-if>
<span class="wb-grow"></span>
<span class="wb-row" data-tour="status-busy" style="flex-wrap: nowrap"><canvas ref="{{ spinRef }}" style="width: 18px; height: 18px; visibility: {{ spinVis }}" aria-hidden="true"></canvas><sc-if value="{{ busy }}" hint-placeholder-val="{{ false }}"><span role="status">{{ busyLabel }}</span></sc-if></span>
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="wb-coach" data-tour="coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="wb-gt" style="margin-top: 0">{{ tTitle }} &#183; {{ tCount }}</p><p class="wb-sht" style="margin: 0 0 6px">{{ tStepTitle }}</p><p class="wb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-pri" data-tour="tour-do" onClick="{{ tDo }}">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" data-tour="tour-next" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="wb-btn" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
for tok, val in (('@GEAR@', GEAR), ('@ARRANGE@', ARRANGE), ('@TOURSP@', TOURS_PAGE), ('@PANELS@', PANELS), ('@RM@', RM), ('@RUNP@', RUNP), ('@TTEXT@', seg('tTextS', 'tt'))):
    assert MARKUP.count(tok) == 1, tok
    MARKUP = MARKUP.replace(tok, val)
assert '@' not in MARKUP, MARKUP[MARKUP.index('@') - 60:MARKUP.index('@') + 60]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "example": {"editor": "enum", "options": ["well", "mis"], "default": "well"},
         "page": {"editor": "enum", "options": ["none", "arrange", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": ["verdict", "structure", "recording", "checks"], "default": "verdict"},
         "font": {"editor": "enum", "options": ["Lato", "Lora"], "default": "Lato"},
         "explanations": {"editor": "boolean", "default": False},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Posteriors</title>
<script src="./support.js"></script>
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
""" % (CSS, MARKUP, json.dumps(PROPS, separators=(',', ':')), logic)
os.makedirs(OUT, exist_ok=True)
out = os.path.join(OUT, 'Posteriors.dc.html')
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
