"""Generates Embeddings.dc.html (contract V10, D-238 item 4): the layout that shows where a recording's windows sit in
the cloud of simulated embeddings, how far each picture can be trusted, and the discrepancy test. Same family as the
Processing layout (frames/processing/gen_proc.py: its CSS class names and values, the settings menu of V1, the rail and
its sheet, the panels' head, the right menu in stacked cards); the logic emb_logic.js, the drawings emb_draw.js, the
numbers emb_data.json written by emb_data.py (seeded, illustrative), the tours embeddings.tours.json (make_tours.py).
Usage: python3 gen_emb.py [out_dir]   (default /home/claude/work/frames_d232/emb)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FR = os.path.dirname(HERE.rstrip('/')) + '/'
SHARED = FR + 'shared/'
TEXTS = FR + 'texts/explain.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/emb'
DATA = OUT + '/emb_data.json'          # written by emb_data.py (not in the repository)
TOURS = HERE + 'embeddings.tours.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


def jdump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
db = {'params': {}, 'names': dict(stub.get('names', {}))}
USED_IDS = ('embedding_size', 'members', 'model_file', 'selected_recording')   # the shared ids this layout shows
tx = json.load(open(TEXTS, encoding='utf8')) if os.path.isfile(TEXTS) else {'params': {}}
for k in USED_IDS:
    db['params'][k] = tx['params'].get(k, stub['params'].get(k))
db['names'].update(tx.get('names', {}))
PALJ = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
logic = read(HERE + 'emb_logic.js')
for tok, val in (('/*EMB_DRAW*/', body(read(HERE + 'emb_draw.js'), 'function embDraw() {')),
                 ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
                 ('/*EXPLAIN_DB*/', jdump(db)), ('/*PALS*/', jdump(PALJ)), ('/*ARRS*/', jdump(json.load(open(SHARED + 'arrangements.json', encoding='utf8')))),
                 ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')), ('/*TOURS*/', jdump(json.load(open(TOURS, encoding='utf8')))),
                 ('/*DATA*/', read(DATA).strip())):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad


def pal_css(k, p):
    v = {'ground': p['ground'], 'surface': p['surface'], 'line': p['line'], 'ink': p['ink'], 'muted': p['muted'], 'accent': p['accent'],
         'on-accent': p['on'], 'flag': p['flag'], 'glass': p['glass'], 'hair': p['hair'], 'hair2': p['hair2'], 'sel': p['sel'], 'shadow': p['shadow'],
         'accent2': p['accent2'], 'accent3': p['accent3'], 'ok': p['ok']}
    for r in ('seq1', 'seq2', 'seq3', 'div'):
        for i, c in enumerate(p[r]):
            v['%s-%d' % (r, i + 1)] = c
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % kv for kv in v.items()))


PAL_CSS = '\n'.join(pal_css(k, PALJ['palettes'][k]) for k in PALJ['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
# The Processing layout's classes and values (frames/processing/gen_proc.py), those this layout uses, and its own (em-*)
CSS = """body{margin:0}
a{color:var(--ink)}
@PALS@
sc-if,sc-for{display:contents}
.wb.font-lora{--sans:Lora,Georgia,serif;--bold:600}
.wb{position:relative;height:100vh;min-height:600px;display:flex;flex-direction:column;background:var(--ground);color:var(--ink);font-family:var(--sans);font-size:13px;--sans:Lato,system-ui,sans-serif;--bold:700;-webkit-font-smoothing:antialiased;overflow:hidden}
.wb-top{flex:none;display:flex;align-items:center;gap:10px;padding:0 10px;border-bottom:1px solid var(--line);white-space:nowrap;min-width:0}
.wb-name{font-size:14px;font-weight:var(--bold)}
.wb-grow{flex-grow:1}
.wb-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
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
.wb-zones{position:absolute;inset:0}
.wb-panel{position:absolute;box-sizing:border-box;padding:3px;display:flex}
.wb-pi{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);position:relative}
.wb-ph{flex:none;display:flex;align-items:center;gap:8px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);white-space:nowrap;overflow:hidden}
.wb-pt{font-size:12.5px;font-weight:var(--bold);flex:none;white-space:nowrap}
.wb-hv{flex:none;gap:2px;flex-wrap:nowrap}
.wb-sm{padding:2px 7px;font-size:11.5px;min-height:0}
.wb-ph .wb-btn{flex:none}
.em-av{flex:0 1 auto;min-width:0}
.em-np{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wb-status .wb-mark,.wb-status .wb-tag{flex:none}
.wb-prov{font-size:11px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:0 100 auto;min-width:0}
.wb-pb{flex:1;position:relative;min-height:0;overflow:hidden;display:flex;flex-direction:column}
.wb-pc{flex:1;position:relative;min-height:0}
.wb-cv{display:block;position:absolute;left:0;top:0;width:100%;height:100%}
.wb-empty{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);max-width:calc(100% - 40px);text-align:center;color:var(--muted);font-size:12px;pointer-events:none;background:var(--surface);padding:2px 6px}
.wb-tip{position:absolute;pointer-events:none;font-family:@MONO@;font-size:11px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:2px 6px;white-space:nowrap;z-index:3}
.wb-sgrp{display:inline-flex;align-items:center;gap:6px;flex:0 1 auto;min-width:0}
.wb-legend{flex:none;display:flex;flex-wrap:wrap;align-content:center;align-items:center;gap:0 14px;padding:0 10px;font-size:11.5px;line-height:22px;color:var(--ink);white-space:nowrap;overflow:hidden;box-sizing:border-box;border-top:1px solid var(--hair)}
.wb-lgi{display:inline-flex;align-items:center;gap:5px}
.wb-ramp{display:flex;width:90px;flex:none;height:8px}
.wb-ramp span{flex:1}
.wb-phn{gap:4px;padding:0 0 0 6px}.wb-phn .wb-quiet{min-width:28px;padding:0 3px}.wb-phn .wb-pt{font-size:11.5px}
.wb-pop{position:absolute;z-index:5;right:4px;width:300px;max-width:calc(100% - 8px);overflow-y:auto;padding:4px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-opt{padding:4px 4px 6px;border-bottom:1px solid var(--hair);border-radius:2px}
.wb-ih{display:flex;align-items:center;gap:8px;min-height:34px}
.wb-in{flex:1 1 40%;min-width:30%;font-size:12.5px}
.wb-iv{flex:0 1 auto;min-width:0;font-family:@MONO@;font-size:11.5px;text-align:right;overflow-wrap:anywhere}
.wb-code{margin:0;font-family:@MONO@;font-size:11px;color:var(--muted);overflow-wrap:anywhere}
.wb-note{margin:2px 0 0;font-size:11.5px;color:var(--muted)}
.wb-tag{display:inline-block;font-size:11px;padding:0 5px;border:1px solid var(--line);border-radius:3px;color:var(--muted);white-space:nowrap}
.wb-i{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 12px Georgia,serif;cursor:pointer;padding:0}
.wb-i[aria-pressed="true"]{border-color:var(--accent)}
.wb-gt{margin:16px 0 4px;font-size:12px;font-weight:var(--bold);color:var(--muted)}
.wb-gt:first-child{margin-top:8px}
.wb-rec{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-rec[disabled]{cursor:default}
.wb-mono{font-family:@MONO@;font-size:11.5px}
.wb-mut{color:var(--muted)}
.wb-pre{margin:4px 0;padding:8px 10px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:11px;line-height:1.45;white-space:pre;overflow:auto;max-height:280px}
.wb-mini{position:relative;width:100%;height:0;border:1px solid var(--line);border-radius:4px;margin:6px 0;box-sizing:border-box}
.wb-ms{position:absolute;box-sizing:border-box;padding:2px}
.wb-msb{width:100%;height:100%;border:1px solid var(--line);border-radius:3px;background:transparent;color:var(--ink);font:inherit;font-size:11px;cursor:pointer;padding:0 4px;display:flex;align-items:center;justify-content:center;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wb-msx{position:absolute;right:2px;top:2px;width:22px;height:22px;border:none;background:transparent;color:var(--muted);cursor:pointer;font-size:13px;padding:0}
.wb-thumbs{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.wb-thumb{position:relative;height:38px;border:1px solid var(--line);border-radius:3px;background:transparent;cursor:pointer;padding:0}
.wb-thumb i{position:absolute;box-sizing:border-box;border:1px solid var(--hair2);border-radius:1px}
.wb-status{flex:none;display:flex;align-items:center;gap:12px;padding:0 10px;border-top:1px solid var(--line);font-size:12px;white-space:nowrap;overflow:hidden}
.wb-mark{min-height:30px;border:none;background:transparent;font:inherit;font-size:12px;cursor:pointer;padding:0 4px}
.wb-menu{position:absolute;z-index:6;width:300px;max-height:70vh;overflow-y:auto;padding:6px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-mi{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;padding:6px 4px;min-height:40px;cursor:pointer}
.wb-foot{flex:none;max-height:45%;overflow-y:auto;border-top:1px solid var(--line);padding:0 14px}
.wb-barcard{position:absolute;z-index:7;right:12px;width:460px;max-width:calc(100vw - 80px);max-height:52vh;overflow-y:auto;background:var(--surface);padding:0 12px 8px;border:1px solid var(--accent);border-radius:4px;box-shadow:var(--shadow);box-sizing:border-box}
.wb-dl{margin:8px 0 2px;font-size:11px;font-weight:var(--bold);color:var(--muted)}
.wb-dp{margin:0;font-size:12.5px;line-height:1.5}
sub,sup{font-size:.72em;line-height:0}
.wb-ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:6px;transition:left .35s,top .35s,width .35s,height .35s}
.wb-coach{position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
.wb-still,.wb-still *{animation:none!important;transition:none!important}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.wb-lname{font-size:12.5px;color:var(--muted);white-space:nowrap}
.wb-back{position:fixed;inset:0;z-index:9;background:transparent}
.wb-set{position:absolute;z-index:10;right:8px;width:320px;max-height:80vh;overflow-y:auto;padding:6px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-seth{margin:10px 0 4px;font-size:11.5px;font-weight:var(--bold);color:var(--muted)}
.wb-seti{display:flex;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left;box-sizing:border-box}
.wb-seti:hover,.wb-rmh:hover{background:var(--sel)}
.wb-seti .wb-mk{width:14px;flex:none;color:var(--accent);font-size:10px}
.wb-tg{margin-left:auto;font-family:@MONO@;font-size:11.5px;color:var(--muted)}
.wb-rm{flex:none;display:flex;flex-direction:column;border-left:1px solid var(--line);background:var(--ground);min-height:0;box-sizing:border-box}
.wb-rmt{flex:none;display:flex;align-items:center;gap:6px;height:40px;padding:0 4px 0 12px;box-sizing:border-box}
.wb-rmc{flex:1;display:flex;flex-direction:column;gap:6px;padding:0 6px 6px;overflow:hidden;min-height:0}
.wb-rms{display:flex;flex-direction:column;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);overflow:hidden;box-sizing:border-box}
.wb-rms>.wb-rmh{flex:none;border-bottom:1px solid var(--hair)}
.wb-rms>.wb-rmb{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden}
.wb-rmh{display:flex;align-items:center;gap:8px;width:100%;min-height:40px;padding:0 10px;border:none;background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:var(--bold);cursor:pointer;text-align:left;box-sizing:border-box}
.wb-rmh .wb-chev{margin-left:auto;color:var(--muted);font-weight:400}
.wb-rmb{padding:0 10px 10px}
.wb-rmstrip{display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 0}
.wb-wt{display:flex;align-items:center;gap:8px;width:100%;min-height:34px;padding:0 4px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-wt[disabled]{opacity:.6;cursor:default}
.wb-box{width:14px;height:14px;flex:none;border:1.5px solid var(--muted);border-radius:3px;box-sizing:border-box;display:grid;place-items:center;font-size:10px;line-height:1;color:var(--on-accent)}
.wb-box.on{background:var(--accent);border-color:var(--accent)}
.em-chip{flex:0 1 auto;min-width:0;font-family:@MONO@;font-size:11px;color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.em-ib{font:italic 600 12px Georgia,serif}
.em-ib[aria-pressed="true"]{color:var(--accent)}
.em-line{flex:none;box-sizing:border-box;padding:3px 10px 3px;font-size:11.5px;line-height:17px;color:var(--ink);overflow:hidden;border-bottom:1px solid var(--hair)}
.em-ckpt{font-size:11.5px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:0 1 auto}
.em-model{flex:0 1 auto;overflow:hidden;text-overflow:ellipsis;min-width:0}
.em-nav{flex:none;position:relative;border-top:1px solid var(--hair);display:flex;flex-direction:column}
.em-navh{flex:none;display:flex;align-items:center;gap:10px;height:18px;padding:0 10px 0 58px;font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden}
.em-navc{flex:1;position:relative;min-height:0}
.em-navc canvas{position:absolute;left:0;top:0;width:100%;height:100%;cursor:ew-resize;touch-action:none}
.em-hint{display:block;font-size:11px;color:var(--muted);white-space:normal;line-height:1.3}
.em-lab{display:flex;flex-direction:column;align-items:flex-start;padding:4px 0}
.em-ckline{display:flex;align-items:center;gap:6px;min-width:0;flex:0 1 auto;overflow:hidden}
@media (max-width:1279px){.wb-top{gap:4px}.wb-top .wb-btn{padding:0 6px}.wb-name{font-size:13px}.em-ckline{gap:4px}}
@media (max-width:1099px){.wb{height:auto;overflow:visible}.wb-main{flex-direction:column}.wb-rail{flex-direction:row;border-right:none;border-bottom:1px solid var(--line);padding:0 8px}.wb-sheet{width:auto!important;border-right:none;border-bottom:1px solid var(--line);max-height:70vh}
.wb-zones{position:static;display:flex;flex-direction:column;gap:6px;padding:6px}.wb-panel{position:static!important;width:auto!important;height:420px!important}.wb-top{flex-wrap:wrap;height:auto!important;padding:4px 10px}.wb-status{flex-wrap:wrap;height:auto!important}
.wb-rm{width:auto!important;border-left:none;border-top:1px solid var(--line)}.wb-rmc{overflow:visible}.wb-rms{flex:none!important}.wb-rms>.wb-rmb{overflow:visible}}
@media (prefers-reduced-motion:reduce){.wb,.wb *{transition:none!important}}""".replace('@PALS@', PAL_CSS).replace('@MONO@', MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts (builder/gen_builder.py seg)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>'
            % (lst, var, var, var, var, var, var, var))


def chips(lst, var='q', cls='wb-btn', tour=True):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><button type="button" class="%s"%s aria-pressed="{{ %s.on }}" disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}">{{ %s.label }}</button></sc-for>'
            % (lst, var, cls, (' data-tour="{{ %s.tour }}"' % var) if tour else '', var, var, var, var, var, var, var))


def toggles(lst, var):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3"><button type="button" class="wb-wt" data-tour="{{ %s.tour }}" role="switch" aria-checked="{{ %s.on }}" disabled="{{ %s.dis }}" onClick="{{ %s.go }}">'
            '<span class="wb-box {{ %s.cls }}">{{ %s.tick }}</span><span>{{ %s.label }}</span></button></sc-for>' % (lst, var, var, var, var, var, var, var, var))


def card(title, sections, close):
    return ('<div class="wb-ih"><span class="wb-in" style="font-weight: var(--bold)">{{ %s }}</span><button type="button" class="wb-btn wb-quiet" aria-label="Close the explanation" onClick="{{ %s }}">\u00d7</button></div>'
            '<sc-for list="{{ %s }}" as="cx" hint-placeholder-count="4"><p class="wb-dl">{{ cx.label }}</p><p class="wb-dp">%s</p></sc-for>' % (title, close, sections, seg('cx.textS', 'cxg')))


LEG = ('<sc-for list="{{ @.items }}" as="it" hint-placeholder-count="3">'
       '<sc-if value="{{ it.isRamp }}" hint-placeholder-val="{{ false }}"><span class="wb-sgrp"><span>{{ it.name }}</span><span class="wb-mono">{{ it.lo }}</span><span class="wb-ramp" aria-hidden="true"><sc-for list="{{ it.steps }}" as="st" hint-placeholder-count="7"><span style="background: {{ st.c }}"></span></sc-for></span><span class="wb-mono">{{ it.hi }}</span></span></sc-if>'
       '<sc-if value="{{ it.isMark }}" hint-placeholder-val="{{ true }}"><span class="wb-lgi"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="{{ it.d }}" fill="{{ it.fill }}" stroke="{{ it.stroke }}" stroke-width="1.4"></path></svg>{{ it.label }}</span></sc-if>'
       '<sc-if value="{{ it.isLine }}" hint-placeholder-val="{{ false }}"><span class="wb-lgi"><svg width="22" height="10" viewBox="0 0 22 10" aria-hidden="true"><path d="M1 5h20" stroke="var(--ink)" stroke-width="1.4" stroke-dasharray="{{ it.dash }}"></path></svg>{{ it.label }}</span></sc-if>'
       '<sc-if value="{{ it.isText }}" hint-placeholder-val="{{ false }}"><span class="wb-mono wb-mut">{{ it.label }}</span></sc-if></sc-for>')

CANVAS_MAP = ('<canvas class="wb-cv" data-tour="{{ p.cvTour }}" ref="{{ p.setCanvas }}" tabindex="0" role="img" aria-label="{{ p.cvAria }}" style="cursor: crosshair; touch-action: none" '
              'onPointerDown="{{ p.mapH.down }}" onPointerMove="{{ p.mapH.move }}" onPointerUp="{{ p.mapH.up }}" onPointerLeave="{{ p.mapH.leave }}" onKeyDown="{{ p.mapH.key }}"></canvas>')
CANVAS = '<canvas class="wb-cv" data-tour="{{ p.cvTour }}" ref="{{ p.setCanvas }}" role="img" aria-label="{{ p.cvAria }}"></canvas>'
NAV = ('<sc-if value="{{ p.isPath }}" hint-placeholder-val="{{ false }}"><div class="em-nav" data-tour="timenav" style="height: {{ p.navH }}px">'
       '<div class="em-navc"><canvas data-tour="timenav-window" ref="{{ navRef }}" tabindex="0" role="slider" aria-label="{{ navAria }}" aria-valuemin="{{ navMin }}" aria-valuemax="{{ navMax }}" aria-valuenow="{{ navA }}" aria-valuetext="{{ navText }}" '
       'onPointerDown="{{ navH.down }}" onPointerMove="{{ navH.move }}" onPointerUp="{{ navH.up }}" onDoubleClick="{{ navH.dbl }}" onKeyDown="{{ navH.key }}" onFocus="{{ navH.focus }}" onBlur="{{ navH.blur }}"></canvas></div></div></sc-if>')

PANELS_M = """<sc-for list="{{ panels }}" as="p" hint-placeholder-count="2"><section class="wb-panel" data-tour="{{ p.tour }}" aria-label="{{ p.title }}" style="left: {{ p.l }}px; top: {{ p.t }}px; width: {{ p.w }}px; height: {{ p.h }}px"><div class="wb-pi">
<div class="{{ p.hdrCls }}" style="height: {{ geo.hdrH }}px"><span class="wb-pt">{{ p.title }}</span><sc-if value="{{ p.hasView }}" hint-placeholder-val="{{ false }}"><span class="wb-row wb-hv" data-tour="wview" role="group" aria-label="Field shown">@VCH@</span></sc-if>
<sc-if value="{{ p.hasChip }}" hint-placeholder-val="{{ true }}"><span class="em-chip" data-tour="fid-{{ p.id }}" title="{{ p.chip }}">{{ p.chip }}</span></sc-if><sc-if value="{{ p.hasProv }}" hint-placeholder-val="{{ true }}"><span class="wb-prov em-av" data-tour="{{ p.provTour }}" title="{{ p.provFull }}" style="color: {{ p.availCol }}">{{ p.prov }}</span></sc-if><span class="wb-grow"></span>
<button type="button" class="wb-btn wb-quiet em-ib" data-tour="{{ p.infoTour }}" aria-label="{{ p.infoAria }}" aria-pressed="{{ p.infoOn }}" onClick="{{ p.info }}">i</button>
<sc-if value="{{ p.hasOpts }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-quiet" data-tour="{{ p.moreTour }}" aria-label="{{ p.moreAria }}" aria-expanded="{{ p.moreOn }}" onClick="{{ p.more }}">\u22ef</button></sc-if>
<button type="button" class="wb-btn wb-quiet" data-tour="{{ p.expTour }}" aria-label="{{ p.expandAria }}" onClick="{{ p.expand }}">{{ p.expLabel }}</button></div>
<div class="em-line" data-tour="{{ p.lineTour }}" role="status" style="height: {{ p.lineH }}px">{{ p.line }}</div>
<div class="wb-pb"><div class="wb-pc"><sc-if value="{{ p.isMap }}" hint-placeholder-val="{{ true }}">@CVM@</sc-if><sc-if value="{{ p.notMap }}" hint-placeholder-val="{{ false }}">@CV@</sc-if>
<sc-if value="{{ p.hasHover }}" hint-placeholder-val="{{ false }}"><span class="wb-tip" role="status" style="left: {{ p.hoverX }}px; top: {{ p.hoverY }}px">{{ p.hoverText }}</span></sc-if>
<sc-if value="{{ p.hasEmpty }}" hint-placeholder-val="{{ false }}"><span class="wb-empty">{{ p.empty }}</span></sc-if></div></div>
@NAV@
<sc-if value="{{ p.hasFoot }}" hint-placeholder-val="{{ false }}"><div class="wb-legend" data-tour="{{ p.footTour }}" style="height: {{ p.footH }}px">@LEG@</div></sc-if>
<sc-if value="{{ p.moreOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="popover" role="dialog" aria-label="{{ p.moreAria }}" style="top: {{ p.popTop }}"><sc-for list="{{ p.opts }}" as="o" hint-placeholder-count="2"><p class="wb-gt">{{ o.title }}</p><div class="wb-row">@OCH@</div></sc-for></div></sc-if>
</div></section></sc-for>""".replace('@VCH@', chips('p.viewChips', 'vq', 'wb-btn wb-sm')).replace('@CVM@', CANVAS_MAP).replace('@CV@', CANVAS).replace('@NAV@', NAV).replace('@LEG@', LEG.replace('@', 'p')).replace('@OCH@', chips('o.chips', 'oc', 'wb-btn wb-sm', False))

SETTINGS_PAGE = """<sc-if value="{{ pgSettings }}" hint-placeholder-val="{{ false }}"><div data-tour="page-settings">
<sc-for list="{{ setGroups }}" as="sg" hint-placeholder-count="3"><section data-tour="{{ sg.tour }}"><p class="wb-gt">{{ sg.title }}</p>
<sc-for list="{{ sg.rows }}" as="sr" hint-placeholder-count="4"><div class="wb-opt"><div class="wb-ih"><span class="wb-in">{{ sr.name }}</span><span class="wb-iv">{{ sr.value }}</span>
<sc-if value="{{ sr.hasInfo }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-i" aria-label="{{ sr.info.aria }}" aria-pressed="{{ sr.info.on }}" onClick="{{ sr.info.go }}">i</button></sc-if></div>
<sc-if value="{{ sr.showKey }}" hint-placeholder-val="{{ false }}"><p class="wb-code">{{ sr.key }}</p></sc-if></div></sc-for></section></sc-for>
</div></sc-if>"""

ARRANGE_PAGE = """<sc-if value="{{ pgArrange }}" hint-placeholder-val="{{ false }}"><div data-tour="page-arrange">
<div class="wb-ih"><span class="wb-in wb-gt" style="margin: 8px 0 0">The main view</span><span class="wb-mut" style="font-size: 11.5px">{{ slotSelLabel }}</span></div>
<div class="wb-mini" data-tour="arr-mini" style="padding-top: {{ miniAspect }}%"><sc-for list="{{ miniSlots }}" as="ms" hint-placeholder-count="4"><div class="wb-ms" style="left: {{ ms.l }}%; top: {{ ms.t }}%; width: {{ ms.w }}%; height: {{ ms.h }}%"><button type="button" class="wb-msb" data-tour="{{ ms.tour }}" aria-label="{{ ms.aria }}" aria-pressed="{{ ms.on }}" onClick="{{ ms.pick }}" style="border-color: {{ ms.bd }}">{{ ms.label }}</button><sc-if value="{{ ms.full }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-msx" aria-label="Empty this slot" onClick="{{ ms.clear }}">\u00d7</button></sc-if></div></sc-for></div>
<p class="wb-gt">Presets</p>
<div class="wb-row" data-tour="arr-presets">@PRESETS@<button type="button" class="wb-btn" data-tour="arr-mine" disabled="{{ mineDis }}" onClick="{{ pickMine }}" style="border-color: {{ mineBd }}">My arrangement</button></div>
<p class="wb-gt">Arrangements</p>
<div class="wb-thumbs" data-tour="arr-thumbs"><sc-for list="{{ thumbs }}" as="tb" hint-placeholder-count="12"><button type="button" class="wb-thumb" data-tour="{{ tb.tour }}" aria-label="{{ tb.aria }}" title="{{ tb.title }}" aria-pressed="{{ tb.on }}" onClick="{{ tb.pick }}" style="border-color: {{ tb.bd }}"><sc-for list="{{ tb.cells }}" as="tc" hint-placeholder-count="4"><i style="left: {{ tc.l }}%; top: {{ tc.t }}%; width: {{ tc.w }}%; height: {{ tc.h }}%"></i></sc-for></button></sc-for></div>
<p class="wb-gt">Panels</p>
<div data-tour="arr-panels"><sc-for list="{{ panelList }}" as="pl" hint-placeholder-count="7"><button type="button" class="wb-rec" data-tour="{{ pl.tour }}" disabled="{{ pl.dis }}" title="{{ pl.tip }}" style="opacity: {{ pl.op }}" onClick="{{ pl.pick }}"><span>{{ pl.title }}</span><span class="wb-tag">{{ pl.note }}</span></button></sc-for></div>
<div class="wb-row" style="margin-top: 8px"><button type="button" class="wb-btn" data-tour="arr-reset" onClick="{{ resetArr }}">Reset</button></div>
<sc-if value="{{ showArrJson }}" hint-placeholder-val="{{ false }}"><pre class="wb-pre" data-tour="arr-json">{{ arrJson }}</pre></sc-if>
</div></sc-if>""".replace('@PRESETS@', chips('presetChips', 'pc', 'wb-btn', False))

RM = """<aside class="wb-rm" id="rmenu" data-tour="rmenu" aria-label="Embeddings menu" style="width: {{ rmW }}px">
<sc-if value="{{ rmOpen }}" hint-placeholder-val="{{ true }}"><div class="wb-rmt"><span class="wb-sht">Embeddings</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="rmenu-collapse" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">\u21e5</button></div>
<div class="wb-rmc">
<section class="wb-rms" id="rmenu-map" data-tour="rmenu-map" style="flex: {{ rmMapFlex }}"><button type="button" class="wb-rmh" data-tour="rmenu-map-head" aria-expanded="{{ rmMapOn }}" onClick="{{ rmMapT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rmIcon.map }}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg><span>Map</span><span class="wb-chev">{{ rmMapChev }}</span></button>
<sc-if value="{{ rmMapOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb">
<p class="wb-gt">Projection</p><div class="wb-row" data-tour="map-proj" role="group" aria-label="Projection">@PROJ@</div>
<sc-if value="{{ hasProjNote }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ projNote }}</p></sc-if>
<p class="wb-gt">Colour by</p><div class="wb-row" data-tour="map-color" role="group" aria-label="Colour by">@COL@</div>
<p class="wb-gt">Windows shown</p><div data-tour="map-arrays">@RECS@<p class="wb-note wb-mono">{{ simLine }}</p></div>
<sc-if value="{{ hasOv }}" hint-placeholder-val="{{ false }}"><p class="wb-gt">On the map</p><div data-tour="map-overlays">@OVS@</div></sc-if>
</div></sc-if></section>
<section class="wb-rms" id="rmenu-view" data-tour="rmenu-view" style="flex: {{ rmViewFlex }}"><button type="button" class="wb-rmh" data-tour="rmenu-view-head" aria-expanded="{{ rmViewOn }}" onClick="{{ rmViewT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rmIcon.view }}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg><span>View</span><span class="wb-chev">{{ rmViewChev }}</span></button>
<sc-if value="{{ rmViewOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb">
<p class="wb-gt">Example</p><div class="wb-row" data-tour="view-example" role="group" aria-label="Example">@EX@</div>
<p class="wb-gt">Panels</p><div data-tour="view-panels">@PAN@</div>
<p class="wb-gt">Arrangement</p><div class="wb-row" data-tour="view-presets">@PRV@<button type="button" class="wb-btn wb-quiet" data-tour="view-arrange" onClick="{{ openArrange2 }}">More\u2026</button></div>
</div></sc-if></section>
</div></sc-if>
<sc-if value="{{ rmClosed }}" hint-placeholder-val="{{ false }}"><div class="wb-rmstrip" data-tour="rmenu-strip"><button type="button" class="wb-rb" data-tour="rmenu-expand" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">\u21e4</button><sc-for list="{{ rmStrip }}" as="rs" hint-placeholder-count="2"><button type="button" class="wb-rb" id="{{ rs.id }}" data-tour="{{ rs.id }}" aria-label="{{ rs.label }}" title="{{ rs.label }}" onClick="{{ rs.pick }}"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rs.icon }}" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button></sc-for></div></sc-if>
</aside>""".replace('@PROJ@', chips('projChips', 'pj', 'wb-btn wb-sm')).replace('@COL@', chips('colChips', 'cb', 'wb-btn wb-sm')).replace('@RECS@', toggles('recToggles', 'rt')).replace('@OVS@', toggles('ovToggles', 'ot')) \
    .replace('@EX@', chips('exChips', 'ec', 'wb-btn wb-sm')).replace('@PAN@', toggles('panelToggles', 'pt')).replace('@PRV@', chips('presetChipsV', 'pv', 'wb-btn wb-sm'))

GEAR = ('<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 7a3 3 0 1 0 0.01 0z M10 1.8v2.4 M10 15.8v2.4 M1.8 10h2.4 M15.8 10h2.4 M4.2 4.2l1.7 1.7 M14.1 14.1l1.7 1.7 M4.2 15.8l1.7-1.7 M14.1 5.9l1.7-1.7" '
        'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>')

MARKUP = """<div class="{{ rootCls }}" ref="{{ setRoot }}" onKeyDown="{{ onKey }}">
<header class="wb-top" data-tour="topbar" style="height: {{ geo.topH }}px">
<span class="wb-name" data-tour="layout-name">Embeddings</span>
<button type="button" class="wb-btn wb-quiet wb-mono" data-tour="rec-chooser" aria-haspopup="listbox" aria-expanded="{{ recMenuOn }}" onClick="{{ toggleRec }}">{{ recName }} \u25be</button>
<a class="wb-btn wb-quiet" data-tour="link-viewer" href="Main.dc.html" title="Back to the front page">Viewer</a>
<span class="em-ckline" data-tour="encoder"><span class="wb-mono em-model" data-tour="model-name">{{ modelName }}</span><span class="em-ckpt" title="{{ ckptLine }}">{{ ckptLine }}</span></span>
<span class="wb-grow"></span>
<span class="wb-lname" data-tour="layer-name">{{ layerName }}</span>
<button type="button" class="wb-btn wb-quiet" id="settings-open" data-tour="settings-open" aria-haspopup="menu" aria-expanded="{{ setOn }}" aria-controls="settings-menu" ref="{{ setGear }}" onClick="{{ toggleSet }}">@GEAR@<span>Settings</span></button>
</header>
<sc-if value="{{ setOn }}" hint-placeholder-val="{{ false }}"><div class="wb-back" aria-hidden="true" onClick="{{ closeSet }}"></div><div class="wb-set" id="settings-menu" data-tour="settings-menu" role="menu" aria-label="Settings" style="top: {{ geo.topH }}px" onKeyDown="{{ setKey }}">
<p class="wb-seth">Layer</p><sc-for list="{{ setLayers }}" as="sl" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sl.id }}" data-tour="{{ sl.id }}" role="menuitemradio" aria-checked="{{ sl.on }}" onClick="{{ sl.pick }}"><span class="wb-mk">{{ sl.mark }}</span><span class="em-lab"><span>{{ sl.label }}</span><span class="em-hint">{{ sl.hint }}</span></span></button></sc-for>
<p class="wb-seth">Explanations</p><button type="button" class="wb-seti" id="settings-explain" data-tour="settings-explain" role="menuitemcheckbox" aria-checked="{{ setExplainOn }}" onClick="{{ setExplain }}"><span class="wb-mk"></span><span>Explanations</span><span class="wb-tg">{{ setExplainLabel }}</span></button>
<p class="wb-seth">Motion</p><button type="button" class="wb-seti" id="settings-motion" data-tour="settings-motion" role="menuitemcheckbox" aria-checked="{{ setMotionOn }}" onClick="{{ setMotion }}"><span class="wb-mk"></span><span>Motion</span><span class="wb-tg">{{ setMotionLabel }}</span></button>
<p class="wb-seth">Palette</p><sc-for list="{{ setPals }}" as="sp" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sp.id }}" data-tour="{{ sp.id }}" role="menuitemradio" aria-checked="{{ sp.on }}" onClick="{{ sp.pick }}"><span class="wb-mk">{{ sp.mark }}</span><span class="wb-sw" style="pointer-events: none; width: 22px; height: 22px"><span style="background: {{ sp.ground }}; border: 4px solid {{ sp.accent }}; box-sizing: border-box"></span></span><span>{{ sp.label }}</span></button></sc-for>
</div></sc-if>
<sc-if value="{{ recMenuOn }}" hint-placeholder-val="{{ false }}"><div class="wb-menu" data-tour="rec-menu" role="listbox" aria-label="Recordings" style="left: 110px; top: {{ geo.topH }}px"><sc-for list="{{ recList }}" as="rl" hint-placeholder-count="2"><button type="button" class="wb-rec" role="option" aria-selected="{{ rl.on }}" onClick="{{ rl.pick }}" style="background: {{ rl.bg }}"><span class="wb-mono">{{ rl.name }}</span><span class="wb-mono wb-mut">{{ rl.info }}</span></button></sc-for></div></sc-if>
<div class="wb-main">
<nav class="wb-rail" data-tour="rail" aria-label="Pages of the Embeddings layout" style="width: {{ geo.railW }}px"><sc-for list="{{ railItems }}" as="r" hint-placeholder-count="2"><button type="button" class="wb-rb" data-tour="{{ r.tour }}" aria-label="{{ r.label }}" title="{{ r.label }}" aria-pressed="{{ r.on }}" onClick="{{ r.pick }}"><i style="background: {{ r.bar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ r.icon }}" fill="none" stroke="{{ r.col }}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button></sc-for>
<span class="wb-grow"></span><button type="button" class="wb-rb" data-tour="tutorials" aria-label="Tutorials" title="Tutorials" aria-pressed="{{ toursOn }}" onClick="{{ toggleTours }}"><i style="background: {{ toursBar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3a7 7 0 1 0 0.01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round"></path></svg></button></nav>
<sc-if value="{{ sheetOn }}" hint-placeholder-val="{{ false }}"><aside class="wb-sheet" data-tour="sheet" aria-label="{{ sheetTitle }}" style="width: {{ sheetW }}px">
<div class="wb-sh"><span class="wb-sht">{{ sheetTitle }}</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closeSheet }}">\u00d7</button></div>
<div class="wb-sc">
@SETTINGS@
@ARRANGE@
<sc-if value="{{ pgTours }}" hint-placeholder-val="{{ false }}"><div data-tour="tour-list">
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="4"><button type="button" class="wb-mi" onClick="{{ t.start }}"><span class="wb-mono">{{ t.minutes }}</span><span><b>{{ t.title }}</b><br><span class="wb-mut">{{ t.about }} \u00b7 {{ t.steps }}</span></span></button></sc-for>
<div class="wb-row" style="margin-top: 8px"><a class="wb-btn" data-tour="link-main" href="Main.dc.html">Main view</a></div>
</div></sc-if>
</div><sc-if value="{{ showExSheet }}" hint-placeholder-val="{{ false }}"><div class="wb-foot" data-tour="sheet-foot" aria-live="polite">@CARD@</div></sc-if></aside></sc-if>
<main class="wb-centre" data-tour="centre" aria-label="Panels" ref="{{ setCentre }}">
<div class="wb-zones" data-tour="zones">@PANELS@
<sc-if value="{{ noPanels }}" hint-placeholder-val="{{ false }}"><div class="wb-empty" style="pointer-events: auto"><button type="button" class="wb-btn" onClick="{{ openArrange }}">No panel placed \u00b7 Arrangement</button></div></sc-if></div>
</main>
@RMENU@
</div>
<sc-if value="{{ showExBar }}" hint-placeholder-val="{{ false }}"><div class="wb-barcard" data-tour="bar-card" aria-live="polite" style="bottom: {{ barBottom }}px">@CARD@</div></sc-if>
<footer class="wb-status" data-tour="statusbar" style="height: {{ geo.barH }}px">
<span class="wb-mono" data-tour="status-rec">{{ sbRec }}</span><span class="wb-tag" data-tour="status-data">{{ sbData }}</span><span class="wb-mut" data-tour="status-example">{{ sbEx }}</span>
<span class="wb-grow"></span><sc-if value="{{ hasNotPlaced }}" hint-placeholder-val="{{ false }}"><span class="wb-mut em-np" data-tour="status-notplaced" title="{{ notPlacedText }}">{{ notPlacedText }}</span></sc-if>
<button type="button" class="wb-mark" data-tour="status-test" onClick="{{ openTest }}" style="color: {{ sbVerdictCol }}">{{ sbVerdict }}</button>
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="wb-coach" data-tour="coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="wb-gt" style="margin-top: 0">{{ tTitle }} \u00b7 {{ tCount }}</p><p class="wb-sht" style="margin: 0 0 6px">{{ tStepTitle }}</p><p class="wb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-pri" onClick="{{ tDo }}">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="wb-btn" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
for tok, val in (('@RMENU@', RM), ('@SETTINGS@', SETTINGS_PAGE), ('@ARRANGE@', ARRANGE_PAGE), ('@PANELS@', PANELS_M), ('@GEAR@', GEAR), ('@TTEXT@', seg('tTextS', 'tt'))):
    assert MARKUP.count(tok) == 1, tok
    MARKUP = MARKUP.replace(tok, val)
MARKUP = MARKUP.replace('@CARD@', card('cardTitle', 'cardSections', 'cardClose'))
assert '@' not in MARKUP, 'a token was left: ' + MARKUP[MARKUP.index('@') - 60:MARKUP.index('@') + 60]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "example": {"editor": "enum", "options": ["well", "bulk", "support", "collapsed"], "default": "well"},
         "projection": {"editor": "enum", "options": ["pca", "contrast", "tsne"], "default": "pca"},
         "recording": {"editor": "enum", "options": ["culture_01", "culture_02"], "default": "culture_01"},
         "page": {"editor": "enum", "options": ["none", "settings", "arrange", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": ["auto", "Map and test", "Overview", "Structure", "Neighbours", "Witness"], "default": "auto"},
         "font": {"editor": "enum", "options": ["Lato", "Lora"], "default": "Lato"},
         "explanations": {"editor": "boolean", "default": False},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Embeddings</title>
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
out = OUT + '/Embeddings.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML.encode('utf8')), 'bytes')
