"""Generates Diagnostics.dc.html: the Network diagnostics layout (contract V10, D-238 item 4; D-239's additions: the model's
card, the per-network table, the search's trials). Same family as the Processing layout (frames/processing/gen_proc.py:
its CSS class names and values are copied here, the frames being self-contained): a top bar of one row with the
settings menu (V1), a rail of pages (Model, Arrangement, Settings, Tutorials) opening one sheet at a time, the centre
with two groups of panels (NPE, Encoder), a right menu of two stacked cards (Checks, View), a status bar of one row.
Inlined: diag_logic.js (the component), diag_draw.js (the drawings), the data written by diag_data.py (diag_data.json,
illustrative, seeded), ../shared/ (explanations, names, palettes, tours' runtime, the waiting mark), diagnostics.tours.json.
Usage: python3 gen_diag.py [out_dir]   (default /home/claude/work/frames_d232/diag)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FR = os.path.dirname(HERE.rstrip('/')) + '/'
SHARED = FR + 'shared/'
TEXTS = FR + 'texts/explain.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/diag'
DATA = OUT + '/diag_data.json'           # written by diag_data.py (not in the repository)
TOURS = HERE + 'diagnostics.tours.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


def jdump(o):
    return json.dumps(o, ensure_ascii=True, separators=(',', ':'))


stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
db = {'params': {}, 'names': dict(stub.get('names', {}))}
USED = ['model_file', 'members', 'embedding_size', 'display_coordinates', 'arrangement_preset']
tx = json.load(open(TEXTS, encoding='utf8')) if os.path.isfile(TEXTS) else {'params': {}}
for i in USED:
    db['params'][i] = tx['params'].get(i) or stub['params'][i]
db['names'].update(tx.get('names', {}))
PALJ = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
logic = read(HERE + 'diag_logic.js')
for tok, val in (('/*DIAG_DRAW*/', body(read(HERE + 'diag_draw.js'), 'function diagDraw() {')),
                 ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
                 ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
                 ('/*EXPLAIN_DB*/', jdump(db)), ('/*NAMES*/', jdump(json.load(open(SHARED + 'names.json', encoding='utf8')))),
                 ('/*PALS*/', jdump(PALJ)), ('/*DATA*/', jdump(json.load(open(DATA)))),
                 ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')), ('/*TOURS*/', jdump(json.load(open(TOURS, encoding='utf8'))))):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad


def pal_css(k, p):
    v = {'ground': p['ground'], 'surface': p['surface'], 'line': p['line'], 'ink': p['ink'], 'muted': p['muted'], 'accent': p['accent'],
         'on-accent': p['on'], 'flag': p['flag'], 'hair': p['hair'], 'hair2': p['hair2'], 'sel': p['sel'], 'shadow': p['shadow'],
         'accent2': p['accent2'], 'accent3': p['accent3'], 'ok': p['ok']}
    for r in ('seq1', 'seq2', 'seq3', 'div'):
        for i, c in enumerate(p[r]):
            v['%s-%d' % (r, i + 1)] = c
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % kv for kv in v.items()))


PAL_CSS = '\n'.join(pal_css(k, PALJ['palettes'][k]) for k in PALJ['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
# the family's rules (frames/processing/gen_proc.py), then this layout's own (dg-)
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
.wb-quiet:hover{color:var(--ink)}
.wb-pri{border-color:var(--accent)}
.wb-sm{padding:2px 8px;font-size:11.5px;min-height:30px}
.wb-sw{width:38px;height:38px;padding:0;border:none;background:transparent;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}
.wb-sw>span{width:16px;height:16px;border-radius:50%;overflow:hidden}
.wb-main{flex:1;display:flex;min-height:0}
.wb-rail{flex:none;display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 0;border-right:1px solid var(--line);box-sizing:border-box}
.wb-rb{position:relative;width:38px;height:38px;border:none;border-radius:4px;background:transparent;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0}
.wb-rb:hover{background:var(--sel)}
.wb-rb i{position:absolute;left:-4px;top:9px;width:2px;height:20px;border-radius:1px}
.wb-sheet{flex:none;display:flex;flex-direction:column;border-right:1px solid var(--line);background:var(--surface);min-height:0;box-sizing:border-box}
.wb-sh{flex:none;display:flex;align-items:center;gap:8px;height:44px;padding:0 6px 0 14px;border-bottom:1px solid var(--line)}
.wb-sht{font-size:13.5px;font-weight:var(--bold)}
.wb-sc{flex:1;min-height:0;overflow-y:auto;padding:4px 14px 20px}
.wb-centre{flex:1;position:relative;min-width:0;min-height:0}
.wb-panel{position:absolute;box-sizing:border-box;padding:3px;display:flex}
.wb-pi{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);position:relative}
.wb-ph{flex:none;display:flex;align-items:center;gap:4px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);white-space:nowrap;overflow:hidden}
.wb-ph .wb-quiet{min-width:30px;padding:0 6px}
.wb-pt{font-size:12.5px;font-weight:var(--bold);flex:none;white-space:nowrap}
.wb-pb{flex:none;position:relative;overflow:hidden}
.wb-wait{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);font-size:11.5px;background:var(--surface);padding:2px 8px;border-radius:4px;white-space:nowrap}
.wb-pop{position:absolute;z-index:5;right:4px;width:320px;max-width:calc(100% - 12px);overflow-y:auto;padding:4px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-opt{padding:4px 4px 6px;border-bottom:1px solid var(--hair);border-radius:2px}
.wb-ih{display:flex;align-items:center;gap:8px;min-height:38px}
.wb-in{flex:1 1 40%;min-width:30%;font-size:12.5px}
.wb-note{margin:2px 0 0;font-size:11.5px;color:var(--muted)}
.wb-tag{display:inline-block;font-size:11px;padding:0 5px;border:1px solid var(--line);border-radius:3px;color:var(--muted);white-space:nowrap}
.wb-i{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 12px Georgia,serif;cursor:pointer;padding:0}
.wb-i[aria-pressed="true"]{border-color:var(--accent)}
.wb-gt{margin:16px 0 2px;font-size:12px;font-weight:var(--bold);color:var(--muted)}
.wb-gt:first-child{margin-top:8px}
.wb-rec{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-rec[disabled]{opacity:.45;cursor:default}
.wb-mono{font-family:@MONO@;font-size:11.5px}
.wb-mut{color:var(--muted)}
.wb-kv{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:2px 10px;padding:4px 0;border-bottom:1px solid var(--hair);font-size:12px;line-height:1.45}
.wb-kv span:first-child{color:var(--muted)}
.wb-kv span{overflow-wrap:anywhere}
.wb-pre{margin:4px 0;padding:8px 10px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:11px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere}
.wb-status{flex:none;display:flex;align-items:center;gap:12px;padding:0 10px;border-top:1px solid var(--line);font-size:12px;white-space:nowrap;overflow:hidden}
.wb-mi{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;padding:6px 4px;min-height:40px;cursor:pointer}
.wb-ex{border:1px solid var(--accent);border-radius:4px;padding:8px 10px;margin:8px 0}
.wb-foot{flex:none;max-height:45%;overflow-y:auto;border-top:1px solid var(--line);padding:0 14px}
.wb-dl{margin:8px 0 2px;font-size:11px;font-weight:var(--bold);color:var(--muted)}
.wb-dp{margin:0;font-size:12.5px;line-height:1.5}
sub,sup{font-size:.72em;line-height:0}
.wb-ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:6px;transition:left .35s,top .35s,width .35s,height .35s}
.wb-coach{position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
.wb-still,.wb-still *{animation:none!important;transition:none!important}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.wb-lname{font-size:12.5px;color:var(--muted);white-space:nowrap}
.wb-back{position:fixed;inset:0;z-index:9;background:transparent}
.wb-set{position:absolute;z-index:10;right:8px;width:300px;max-height:80vh;overflow-y:auto;padding:6px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-seth{margin:10px 0 4px;font-size:11.5px;font-weight:var(--bold);color:var(--muted)}
.wb-seti{display:flex;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-radius:4px;background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left;box-sizing:border-box}
.wb-seti:hover,.wb-rmh:hover{background:var(--sel)}
.wb-seti .wb-mk{width:14px;flex:none;color:var(--accent);font-size:10px}
.wb-tg{margin-left:auto;font-family:@MONO@;font-size:11.5px;color:var(--muted)}
.wb-rm{flex:none;display:flex;flex-direction:column;border-left:1px solid var(--line);background:var(--ground);min-height:0;box-sizing:border-box}
.wb-rmt{flex:none;display:flex;align-items:center;gap:6px;height:40px;padding:0 4px 0 12px;box-sizing:border-box}
.wb-rmc{flex:1;display:flex;flex-direction:column;gap:6px;padding:0 6px 6px;overflow-y:auto;min-height:0}
.wb-rms{display:flex;flex-direction:column;flex:none;border:1px solid var(--line);border-radius:4px;background:var(--surface);box-sizing:border-box}
.wb-rmh{display:flex;align-items:center;gap:8px;width:100%;min-height:40px;padding:0 10px;border:none;background:transparent;color:var(--ink);font:inherit;font-size:13px;font-weight:var(--bold);cursor:pointer;text-align:left;box-sizing:border-box;border-bottom:1px solid var(--hair)}
.wb-rmh .wb-chev{margin-left:auto;color:var(--muted);font-weight:400}
.wb-rmb{padding:0 10px 10px}
.wb-rmstrip{display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 0}
.wb-wt{display:flex;align-items:center;gap:8px;width:100%;min-height:34px;padding:0 4px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.wb-wt[disabled]{opacity:.45;cursor:default}
.wb-box{width:14px;height:14px;flex:none;border:1.5px solid var(--muted);border-radius:3px;box-sizing:border-box;display:grid;place-items:center;font-size:10px;line-height:1;color:var(--on-accent)}
.wb-box.on{background:var(--accent);border-color:var(--accent)}
.wb-run{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:10px 0 2px}
.dg-scroll{position:absolute;inset:0;overflow-y:auto;overflow-x:hidden}
.dg-gh{position:absolute;box-sizing:border-box;padding:6px 4px 0 6px;border-bottom:1px solid var(--line)}
.dg-gn{display:flex;align-items:baseline;gap:10px;min-width:0}
.dg-gname{font-size:15px;font-weight:var(--bold);flex:none}
.dg-gv{font-size:12.5px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dg-gc{margin:3px 0 0;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dg-gempty{position:absolute;font-size:12px;color:var(--muted)}
.dg-mk{display:inline-block;width:14px;flex:none;font-weight:var(--bold);text-align:center}
.dg-av{display:inline-flex;align-items:center;gap:4px;min-width:0;flex:0 100 auto;overflow:hidden;font-size:11px}
.dg-avt{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
.dg-sel{flex:none;min-height:30px;max-width:64px;padding:0 4px;font:inherit;font-size:12px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:4px}
.dg-cv{display:block}
.dg-empty{box-sizing:border-box;height:100%;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:6px;padding:12px 18px;text-align:center;color:var(--muted);font-size:12px;line-height:1.45}
.dg-empty b{color:var(--ink)}
.dg-leg{flex:none;display:flex;flex-wrap:wrap;align-content:flex-start;align-items:center;gap:0 12px;padding:2px 10px 0;font-size:11px;line-height:18px;color:var(--ink);overflow:hidden;box-sizing:border-box}
.dg-li{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.dg-ramp{display:inline-flex;width:70px;height:8px}.dg-ramp span{flex:1}
.dg-v{flex:none;display:flex;gap:6px;align-items:flex-start;padding:4px 10px 4px 8px;font-size:12px;line-height:15px;border-top:1px solid var(--hair);box-sizing:border-box;overflow:hidden}
.dg-key{flex:none;padding:0 10px;font-family:@MONO@;font-size:10.5px;line-height:16px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dg-pp{margin:6px 0 0;font-size:12px;line-height:1.45}
.dg-ph{margin:10px 0 0;font-size:11px;font-weight:var(--bold);color:var(--muted)}
.dg-tbl{width:100%;border-collapse:collapse;font-size:12px}
.dg-tbl th{text-align:left;font-weight:400;color:var(--muted);border-bottom:1px solid var(--line);padding:4px 4px}
.dg-tbl td{padding:4px 4px;border-bottom:1px solid var(--hair);font-family:@MONO@;font-size:11.5px}
.dg-todo{font-family:@MONO@;color:var(--flag)}
.dg-big{font-size:18px;font-weight:var(--bold)}
.dg-exl{display:flex;align-items:baseline;gap:8px;margin:8px 0 4px}
.dg-chk{display:flex;align-items:center;gap:8px;width:100%;min-height:34px;padding:0 4px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.dg-chk[disabled]{opacity:.55;cursor:default}
.dg-chk .dg-cs{margin-left:auto;font-size:11px;color:var(--muted);white-space:nowrap}
@media (max-width:1099px){.wb{height:auto;overflow:visible}.wb-main{flex-direction:column}.wb-rail{flex-direction:row;border-right:none;border-bottom:1px solid var(--line);padding:0 8px}}
@media (prefers-reduced-motion:reduce){.wb,.wb *{transition:none!important}}""".replace('@PALS@', PAL_CSS).replace('@MONO@', MONO)


def chips(lst, var='q', cls='wb-btn wb-sm', tour=False):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><button type="button" class="%s"%s aria-pressed="{{ %s.on }}" disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}">{{ %s.label }}</button></sc-for>'
            % (lst, var, cls, (' data-tour="{{ %s.tour }}"' % var) if tour else '', var, var, var, var, var, var, var))


def seg(lst, var):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>' % (lst, var, var, var, var, var, var, var))


def ibtn(v):
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-i" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def kv(lst, var):
    return '<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="4"><div class="wb-kv"><span>{{ %s.name }}</span><span>{{ %s.value }}</span></div></sc-for>' % (lst, var, var, var)


EXCARD = ("""<div class="wb-ex" data-tour="explain-card" aria-live="polite"><div class="wb-ih"><span class="wb-in" style="font-weight: var(--bold)">%s</span><button type="button" class="wb-btn wb-quiet" aria-label="Close the explanation" onClick="{{ exClose }}">&#215;</button></div>
<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><p class="wb-note">unit: {{ exUnit }}</p></sc-if>
<sc-for list="{{ exSections }}" as="xs" hint-placeholder-count="4"><p class="wb-dl">{{ xs.label }}</p><p class="wb-dp">%s</p></sc-for></div>""" % (seg('exTitleS', 'et'), seg('xs.textS', 'xt')))

MODEL_PAGE = """<sc-if value="{{ pgModel }}" hint-placeholder-val="{{ false }}"><div data-tour="page-model">
<p class="wb-gt">Card</p>
<div class="dg-exl" data-tour="card-count"><span class="dg-big">{{ cardCount }}</span></div><p class="wb-note">{{ cardMissing }}</p>
<div data-tour="card-fields"><sc-for list="{{ cardRows }}" as="cr" hint-placeholder-count="9"><div class="wb-kv"><span>{{ cr.name }}</span><sc-if value="{{ cr.todo }}" hint-placeholder-val="{{ false }}"><span class="dg-todo">{{ cr.value }}</span></sc-if><sc-if value="{{ cr.notTodo }}" hint-placeholder-val="{{ true }}"><span>{{ cr.value }}</span></sc-if></div></sc-for></div>
<div class="wb-ih"><span class="wb-in wb-gt" style="margin-top: 14px">Model file</span>@MI@</div>
<div data-tour="model-file">@FILE@</div>
<div class="wb-row" style="margin-top: 10px"><a class="wb-btn" data-tour="link-builder" href="Builder.dc.html">Open the model builder</a></div>
<sc-if value="{{ showNets }}" hint-placeholder-val="{{ false }}"><div data-tour="model-networks"><div class="wb-ih"><span class="wb-in wb-gt" style="margin-top: 14px">By network</span>@NI@</div>
<table class="dg-tbl"><thead><tr><th>Network</th><th>Gate p</th><th>Mean log q</th></tr></thead><tbody><sc-for list="{{ netRows }}" as="nr" hint-placeholder-count="5"><tr><td>{{ nr.net }}</td><td>{{ nr.gate }}</td><td>{{ nr.lq }}</td></tr></sc-for></tbody></table>
<p class="wb-note">{{ netNote }}</p></div></sc-if>
<sc-if value="{{ showAuthor }}" hint-placeholder-val="{{ false }}"><div data-tour="model-author"><p class="wb-gt" style="margin-top: 14px">Project</p>@AUTH@<p class="wb-note">{{ authStatus }}</p>
<p class="wb-gt">Check</p><sc-for list="{{ checkLines }}" as="cl" hint-placeholder-count="3"><p class="dg-pp"><span class="dg-mk" style="color: var(--ok)">&#10003;</span> {{ cl.t }}</p></sc-for>
<sc-if value="{{ checkBusy }}" hint-placeholder-val="{{ false }}"><p class="dg-pp" role="status">{{ checkWait }}</p></sc-if><sc-if value="{{ checkDone }}" hint-placeholder-val="{{ false }}"><p class="wb-note" role="status">{{ checkDoneText }}</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><button type="button" class="wb-btn" data-tour="check-again" disabled="{{ checkDis }}" onClick="{{ checkAgain }}">Check again</button></div></div></sc-if>
</div></sc-if>""".replace('@MI@', ibtn('modelInfo')).replace('@NI@', ibtn('membersInfo')).replace('@FILE@', kv('fileRows', 'fr')).replace('@AUTH@', kv('authRows', 'ar'))

ARRANGE_PAGE = """<sc-if value="{{ pgArrange }}" hint-placeholder-val="{{ false }}"><div data-tour="page-arrange">
<div class="wb-ih"><span class="wb-in wb-gt" style="margin-top: 8px">Presets</span>@PI@<button type="button" class="wb-btn wb-quiet" data-tour="arr-reset" onClick="{{ resetArr }}">Reset</button></div>
<div class="wb-row" data-tour="arr-presets">@PRESETS@</div>
<p class="wb-gt">Panels</p><p class="wb-note">{{ arrNote }}</p>
<div data-tour="arr-panels"><sc-for list="{{ panelList }}" as="pl" hint-placeholder-count="9"><button type="button" class="wb-wt" data-tour="{{ pl.tour }}" role="switch" aria-checked="{{ pl.on }}" disabled="{{ pl.dis }}" title="{{ pl.tip }}" onClick="{{ pl.pick }}"><span class="wb-box {{ pl.cls }}">{{ pl.tick }}</span><span>{{ pl.title }}</span><span class="wb-grow"></span><span class="wb-mut" style="font-size: 11.5px">{{ pl.group }}</span></button></sc-for></div>
<sc-if value="{{ showArrJson }}" hint-placeholder-val="{{ false }}"><pre class="wb-pre" data-tour="arr-json">{{ arrJson }}</pre></sc-if>
</div></sc-if>""".replace('@PI@', ibtn('presetInfo')).replace('@PRESETS@', chips('presetChips', 'pc'))

SETTINGS_PAGE = """<sc-if value="{{ pgSettings }}" hint-placeholder-val="{{ false }}"><div data-tour="page-settings">
<p class="wb-gt">The model</p><sc-for list="{{ setRows }}" as="sr" hint-placeholder-count="4"><div class="wb-ih" style="border-bottom: 1px solid var(--hair)"><span class="wb-in">{{ sr.name }}</span><span class="wb-mono">{{ sr.value }}</span>@SI@</div></sc-for>
<p class="wb-gt">What the checks are computed on</p>@FACTS@
</div></sc-if>""".replace('@SI@', ibtn('sr.info')).replace('@FACTS@', kv('facts', 'fa'))

TOURS_PAGE = """<sc-if value="{{ pgTours }}" hint-placeholder-val="{{ false }}"><div data-tour="tour-list">
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="3"><button type="button" class="wb-mi" onClick="{{ t.start }}"><span class="wb-mono">{{ t.minutes }}</span><span><b>{{ t.title }}</b><br><span class="wb-mut">{{ t.about }} &#183; {{ t.steps }}</span></span></button></sc-for>
<div class="wb-row" style="margin-top: 8px"><a class="wb-btn" data-tour="link-main" href="Main.dc.html">Main view</a></div>
</div></sc-if>"""

LEG = """<sc-if value="{{ p.hasLegend }}" hint-placeholder-val="{{ true }}"><div class="dg-leg" data-tour="legend" style="height: {{ p.legH }}px"><sc-for list="{{ p.legend }}" as="lg" hint-placeholder-count="3"><span class="dg-li"><sc-if value="{{ lg.hasSvg }}" hint-placeholder-val="{{ true }}"><svg width="18" height="10" viewBox="0 0 18 10" aria-hidden="true">
<sc-if value="{{ lg.isLine }}" hint-placeholder-val="{{ true }}"><line x1="1" y1="5" x2="17" y2="5" stroke="{{ lg.col }}" stroke-width="2" stroke-dasharray="{{ lg.dash }}"></line></sc-if>
<sc-if value="{{ lg.isBand }}" hint-placeholder-val="{{ false }}"><rect x="1" y="1" width="16" height="8" fill="{{ lg.col }}" fill-opacity="0.25"></rect></sc-if>
<sc-if value="{{ lg.isDot }}" hint-placeholder-val="{{ false }}"><circle cx="9" cy="5" r="3.2" fill="{{ lg.col }}"></circle></sc-if>
<sc-if value="{{ lg.isSquare }}" hint-placeholder-val="{{ false }}"><rect x="6" y="2" width="6" height="6" fill="{{ lg.col }}"></rect></sc-if>
<sc-if value="{{ lg.isTri }}" hint-placeholder-val="{{ false }}"><path d="M9 1.5L12.5 8.5H5.5z" fill="{{ lg.col }}"></path></sc-if>
<sc-if value="{{ lg.isDiamond }}" hint-placeholder-val="{{ false }}"><path d="M9 1L12.5 5 9 9 5.5 5z" fill="{{ lg.col }}"></path></sc-if>
</svg></sc-if><sc-if value="{{ lg.isRamp }}" hint-placeholder-val="{{ false }}"><span class="dg-ramp" aria-hidden="true"><sc-for list="{{ p.ramp }}" as="rp" hint-placeholder-count="7"><span style="background: {{ rp.c }}"></span></sc-for></span></sc-if><sc-if value="{{ lg.isN }}" hint-placeholder-val="{{ false }}"><span class="wb-mono wb-mut">{{ lg.label }}</span></sc-if><sc-if value="{{ lg.notN }}" hint-placeholder-val="{{ true }}"><span>{{ lg.label }}</span></sc-if></span></sc-for></div></sc-if>"""

POP = """<sc-if value="{{ p.infoOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="popover-info" role="dialog" aria-label="{{ p.infoAria }}" style="top: {{ p.popTop }}; max-height: {{ p.popMax }}px">
<p class="dg-ph">Why</p><p class="dg-pp">{{ p.why }}</p><p class="dg-ph">Source</p><p class="dg-pp">{{ p.src }}</p><p class="dg-ph">In our code today</p><p class="dg-pp">{{ p.code }}</p><p class="dg-pp wb-mut">{{ p.stateLine }}</p>
<sc-if value="{{ p.hasDetail }}" hint-placeholder-val="{{ false }}"><p class="dg-ph">What is computed</p><p class="dg-pp">{{ p.detail }}</p></sc-if></div></sc-if>
<sc-if value="{{ p.moreOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="popover" role="dialog" aria-label="{{ p.moreAria }}" style="top: {{ p.popTop }}; max-height: {{ p.popMax }}px">
<sc-for list="{{ p.opts }}" as="o" hint-placeholder-count="2"><div class="wb-opt" data-tour="{{ o.tour }}"><div class="wb-ih"><span class="wb-in">{{ o.label }}</span></div><div class="wb-row">@OCH@</div></div></sc-for></div></sc-if>""".replace('@OCH@', chips('o.chips', 'oq'))

PANELS_M = """<sc-for list="{{ panels }}" as="p" hint-placeholder-count="3"><section class="wb-panel" data-tour="{{ p.tour }}" aria-label="{{ p.title }}" style="left: {{ p.l }}px; top: {{ p.t }}px; width: {{ p.w }}px; height: {{ p.h }}px"><div class="wb-pi">
<div class="wb-ph" style="height: 34px"><span class="wb-pt">{{ p.title }}</span><sc-if value="{{ p.hasTag }}" hint-placeholder-val="{{ false }}"><span class="wb-tag">{{ p.tag }}</span></sc-if>
<sc-if value="{{ p.hasParam }}" hint-placeholder-val="{{ false }}"><select class="dg-sel" data-tour="{{ p.paramTour }}" aria-label="Parameter" onChange="{{ p.pickParam }}"><sc-for list="{{ params }}" as="pp" hint-placeholder-count="23"><option value="{{ pp.v }}" selected="{{ pp.on }}">{{ pp.label }}</option></sc-for></select></sc-if>
<span class="dg-av" data-tour="{{ p.availTour }}" title="{{ p.availFull }}" style="color: {{ p.availCol }}"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><path d="{{ p.availIcon }}" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"></path></svg><span class="dg-avt">{{ p.avail }}</span></span>
<span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="{{ p.infoTour }}" aria-label="{{ p.infoAria }}" aria-expanded="{{ p.infoOn }}" onClick="{{ p.info }}" style="font: italic 600 12px Georgia, serif">i</button>
<button type="button" class="wb-btn wb-quiet" data-tour="{{ p.moreTour }}" aria-label="{{ p.moreAria }}" aria-expanded="{{ p.moreOn }}" onClick="{{ p.more }}">&#8943;</button><button type="button" class="wb-btn wb-quiet" data-tour="{{ p.expTour }}" aria-label="{{ p.expandAria }}" onClick="{{ p.expand }}">{{ p.expLabel }}</button></div>
<div class="wb-pb" style="height: {{ p.cvH }}px"><sc-if value="{{ p.showCv }}" hint-placeholder-val="{{ true }}"><canvas class="dg-cv" ref="{{ p.setCanvas }}" style="width: {{ p.cvW }}px; height: {{ p.cvH }}px; cursor: {{ p.canClick }}" role="img" aria-label="{{ p.aria }}" onClick="{{ p.click }}"></canvas></sc-if>
<sc-if value="{{ p.hasEmpty }}" hint-placeholder-val="{{ false }}"><div class="dg-empty" data-tour="empty-state"><b>{{ p.emptyTitle }}</b><span>{{ p.emptyText }}</span></div></sc-if>
<sc-if value="{{ p.waiting }}" hint-placeholder-val="{{ false }}"><span class="wb-wait" role="status">{{ p.waitLabel }}</span></sc-if></div>
@LEG@
<div class="dg-v" data-tour="{{ p.vTour }}" style="height: {{ p.vH }}px"><span class="dg-mk" style="color: {{ p.vCol }}">{{ p.vMark }}</span><span>{{ p.verdict }}</span></div>
<sc-if value="{{ p.hasKey }}" hint-placeholder-val="{{ false }}"><div class="dg-key" title="{{ p.key }}">{{ p.key }}</div></sc-if>
@POP@
</div></section></sc-for>""".replace('@LEG@', LEG).replace('@POP@', POP)

GROUPS_M = """<sc-for list="{{ groups }}" as="g" hint-placeholder-count="2"><div class="dg-gh" data-tour="{{ g.tour }}" style="left: {{ g.l }}px; top: {{ g.t }}px; width: {{ g.w }}px; height: {{ g.h }}px">
<div class="dg-gn"><span class="dg-gname">{{ g.name }}</span><span class="dg-mk" style="color: {{ g.vCol }}">{{ g.vMark }}</span><span class="dg-gv" title="{{ g.verdict }}">{{ g.verdict }}</span></div><p class="dg-gc" title="{{ g.caution }}">{{ g.caution }}</p></div>
<sc-if value="{{ g.isEmpty }}" hint-placeholder-val="{{ false }}"><p class="dg-gempty" style="left: {{ g.l }}px; top: {{ g.emptyT }}px; margin: 0">{{ g.emptyText }}</p></sc-if></sc-for>"""

RAIL_ICON = ('<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ r.icon }}" fill="none" stroke="{{ r.col }}" stroke-width="1.5" '
             'stroke-linecap="round" stroke-linejoin="round"></path></svg>')

RM = """<aside class="wb-rm" id="rmenu" data-tour="rmenu" aria-label="Diagnostics menu" style="width: {{ rmW }}px">
<sc-if value="{{ rmOpen }}" hint-placeholder-val="{{ true }}"><div class="wb-rmt"><span class="wb-sht">Diagnostics</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="rmenu-collapse" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">&#8677;</button></div>
<div class="wb-rmc">
<section class="wb-rms" id="rmenu-checks" data-tour="rmenu-checks"><button type="button" class="wb-rmh" data-tour="rmenu-checks-head" aria-expanded="{{ rmChecksOn }}" onClick="{{ rmChecksT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10l3 3 7-7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg><span>Checks</span><span class="wb-chev">{{ rmChecksChev }}</span></button>
<sc-if value="{{ rmChecksOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb">
<div class="dg-exl" data-tour="ex-label"><span class="wb-gt" style="margin: 0">{{ exLabel }}</span><span class="wb-tag">{{ exTag }}</span></div>
<div class="wb-row" data-tour="ex-switch" role="group" aria-label="Example">@EXC@</div>
<p class="wb-gt">Held-out set</p><div class="wb-row" data-tour="split-switch" role="group" aria-label="Held-out set">@SPC@</div><p class="wb-note">{{ splitNote }}</p>
<sc-if value="{{ showCheckList }}" hint-placeholder-val="{{ true }}"><p class="wb-gt">Which to compute</p><div data-tour="check-list"><sc-for list="{{ checkList }}" as="ck" hint-placeholder-count="8"><button type="button" class="dg-chk" data-tour="{{ ck.tour }}" role="switch" aria-checked="{{ ck.on }}" disabled="{{ ck.dis }}" onClick="{{ ck.go }}"><span class="wb-box {{ ck.cls }}">{{ ck.tick }}</span><span>{{ ck.label }}</span><span class="dg-cs">{{ ck.state }}</span></button></sc-for></div></sc-if>
<div class="wb-run"><button type="button" class="wb-btn wb-pri" id="compute" data-tour="compute" disabled="{{ computeDis }}" onClick="{{ compute }}">{{ computeLabel }}</button></div>
<sc-if value="{{ showComputeNote }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ computeNote }}</p></sc-if>
</div></sc-if></section>
<section class="wb-rms" id="rmenu-view" data-tour="rmenu-view"><button type="button" class="wb-rmh" data-tour="rmenu-view-head" aria-expanded="{{ rmViewOn }}" onClick="{{ rmViewT }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M2.5 10s3-5 7.5-5 7.5 5 7.5 5-3 5-7.5 5-7.5-5-7.5-5z M10 8a2 2 0 1 0 .01 0z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg><span>View</span><span class="wb-chev">{{ rmViewChev }}</span></button>
<sc-if value="{{ rmViewOn }}" hint-placeholder-val="{{ true }}"><div class="wb-rmb"><p class="wb-gt" style="margin-top: 6px">Preset</p><div class="wb-row" data-tour="view-presets">@VPC@</div>
<div class="wb-row" style="margin-top: 6px"><button type="button" class="wb-btn wb-quiet" data-tour="view-arrange" onClick="{{ openArrange }}">Panels&#8230;</button></div></div></sc-if></section>
</div></sc-if>
<sc-if value="{{ rmClosed }}" hint-placeholder-val="{{ false }}"><div class="wb-rmstrip" data-tour="rmenu-strip"><button type="button" class="wb-rb" data-tour="rmenu-expand" aria-label="{{ rmToggleAria }}" aria-expanded="{{ rmOpen }}" onClick="{{ rmToggle }}">&#8676;</button><sc-for list="{{ rmStrip }}" as="rs" hint-placeholder-count="2"><button type="button" class="wb-rb" id="{{ rs.id }}" data-tour="{{ rs.id }}" aria-label="{{ rs.label }}" title="{{ rs.label }}" onClick="{{ rs.pick }}"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rs.icon }}" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button></sc-for></div></sc-if>
</aside>""".replace('@EXC@', chips('exChips', 'ec', tour=True)).replace('@SPC@', chips('splitChips', 'sc', tour=True)).replace('@VPC@', chips('viewPresets', 'vp'))

MARKUP = """<div class="{{ rootCls }}" ref="{{ setRoot }}" onKeyDown="{{ onKey }}">
<header class="wb-top" data-tour="topbar" style="height: {{ geo.topH }}px">
<span class="wb-name" data-tour="layout-name">Network diagnostics</span><span class="wb-mono wb-mut" data-tour="model-name" title="The model file">{{ modelName }}</span>
<a class="wb-btn wb-quiet" data-tour="link-viewer" href="Main.dc.html" title="Back to the front page">Viewer</a>
<span class="wb-grow"></span>
<span class="wb-lname" data-tour="layer-name">{{ layerName }}</span>
<button type="button" class="wb-btn wb-quiet" id="settings-open" data-tour="settings-open" aria-haspopup="menu" aria-expanded="{{ setOn }}" aria-controls="settings-menu" ref="{{ setGear }}" onClick="{{ toggleSet }}"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 7a3 3 0 1 0 0.01 0z M10 1.8v2.4 M10 15.8v2.4 M1.8 10h2.4 M15.8 10h2.4 M4.2 4.2l1.7 1.7 M14.1 14.1l1.7 1.7 M4.2 15.8l1.7-1.7 M14.1 5.9l1.7-1.7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg><span>Settings</span></button>
</header>
<sc-if value="{{ setOn }}" hint-placeholder-val="{{ false }}"><div class="wb-back" aria-hidden="true" onClick="{{ closeSet }}"></div><div class="wb-set" id="settings-menu" data-tour="settings-menu" role="menu" aria-label="Settings" style="top: {{ geo.topH }}px">
<p class="wb-seth">Layer</p><sc-for list="{{ setLayers }}" as="sl" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sl.id }}" data-tour="{{ sl.id }}" role="menuitemradio" aria-checked="{{ sl.on }}" onClick="{{ sl.pick }}"><span class="wb-mk">{{ sl.mark }}</span><span>{{ sl.label }}</span></button></sc-for>
<p class="wb-seth">Explanations</p><button type="button" class="wb-seti" id="settings-explain" data-tour="settings-explain" role="menuitemcheckbox" aria-checked="{{ setExplainOn }}" onClick="{{ setExplain }}"><span class="wb-mk"></span><span>Explanations</span><span class="wb-tg">{{ setExplainLabel }}</span></button>
<p class="wb-seth">Motion</p><button type="button" class="wb-seti" id="settings-motion" data-tour="settings-motion" role="menuitemcheckbox" aria-checked="{{ setMotionOn }}" onClick="{{ setMotion }}"><span class="wb-mk"></span><span>Motion</span><span class="wb-tg">{{ setMotionLabel }}</span></button>
<p class="wb-seth">Palette</p><sc-for list="{{ setPals }}" as="sp" hint-placeholder-count="4"><button type="button" class="wb-seti" id="{{ sp.id }}" data-tour="{{ sp.id }}" role="menuitemradio" aria-checked="{{ sp.on }}" onClick="{{ sp.pick }}"><span class="wb-mk">{{ sp.mark }}</span><span class="wb-sw" style="pointer-events: none; width: 22px; height: 22px"><span style="background: {{ sp.ground }}; border: 1px solid {{ sp.line }}"><span style="display: block; width: 8px; height: 16px; margin-left: 8px; background: {{ sp.accent }}"></span></span></span><span>{{ sp.label }}</span></button></sc-for>
</div></sc-if>
<div class="wb-main">
<nav class="wb-rail" data-tour="rail" aria-label="Pages of the diagnostics layout" style="width: {{ geo.railW }}px"><sc-for list="{{ railItems }}" as="r" hint-placeholder-count="3"><button type="button" class="wb-rb" data-tour="{{ r.tour }}" aria-label="{{ r.label }}" title="{{ r.label }}" aria-pressed="{{ r.on }}" onClick="{{ r.pick }}"><i style="background: {{ r.bar }}"></i>@RICON@</button></sc-for>
<span class="wb-grow"></span><button type="button" class="wb-rb" data-tour="tutorials" aria-label="Tutorials" title="Tutorials" aria-pressed="{{ toursOn }}" onClick="{{ toggleTours }}"><i style="background: {{ toursBar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3a7 7 0 1 0 0.01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round"></path></svg></button></nav>
<sc-if value="{{ sheetOn }}" hint-placeholder-val="{{ false }}"><aside class="wb-sheet" data-tour="sheet" aria-label="{{ sheetTitle }}" style="width: {{ sheetW }}px">
<div class="wb-sh"><span class="wb-sht">{{ sheetTitle }}</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closeSheet }}">&#215;</button></div>
<div class="wb-sc">
@MODEL@
@ARRANGE@
@SETTINGS@
@TOURSP@
</div><sc-if value="{{ showExSheet }}" hint-placeholder-val="{{ false }}"><div class="wb-foot" data-tour="sheet-foot">@EXS@</div></sc-if></aside></sc-if>
<main class="wb-centre" data-tour="centre" aria-label="Diagnostics">
<div class="dg-scroll" data-tour="scroll" onScroll="{{ onScroll }}"><div style="position: relative; height: {{ scrollH }}px">
@GROUPS@
@PANELS@
</div></div>
</main>
@RMENU@
</div>
<footer class="wb-status" data-tour="statusbar" style="height: {{ geo.barH }}px">
<sc-if value="{{ sbTour }}" hint-placeholder-val="{{ false }}"><span class="wb-tag" data-tour="status-tour">{{ sbTourText }}</span></sc-if><span class="wb-mono" data-tour="status-model">{{ sbModel }}</span><span class="wb-mono wb-mut" data-tour="status-set">{{ sbSet }}</span><span class="wb-mut" data-tour="status-example">{{ sbEx }}</span>
<span class="wb-grow"></span>
<span class="wb-row" data-tour="status-busy" style="flex-wrap: nowrap"><canvas ref="{{ spinRef }}" style="width: 18px; height: 18px; visibility: {{ spinVis }}" aria-hidden="true"></canvas><sc-if value="{{ busy }}" hint-placeholder-val="{{ false }}"><span role="status">{{ busyLabel }}</span></sc-if></span>
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="wb-coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="wb-gt" style="margin-top: 0">{{ tTitle }} &#183; {{ tCount }}</p><p class="wb-sht" style="margin: 0 0 6px">{{ tStepTitle }}</p><p class="wb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-pri" onClick="{{ tDo }}">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="wb-btn" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
for tok, val in (('@RMENU@', RM), ('@RICON@', RAIL_ICON), ('@EXS@', EXCARD), ('@MODEL@', MODEL_PAGE), ('@ARRANGE@', ARRANGE_PAGE), ('@SETTINGS@', SETTINGS_PAGE),
                 ('@TOURSP@', TOURS_PAGE), ('@GROUPS@', GROUPS_M), ('@PANELS@', PANELS_M), ('@TTEXT@', seg('tTextS', 'tt'))):
    assert MARKUP.count(tok) == 1, tok
    MARKUP = MARKUP.replace(tok, val)
assert '@' not in MARKUP, 'a token was left'

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "example": {"editor": "enum", "options": ["calibrated", "overconfident", "biased"], "default": "calibrated"},
         "page": {"editor": "enum", "options": ["none", "model", "arrange", "settings", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": ["auto", "Overview", "Calibration", "Accuracy", "Training", "Encoder", "All"], "default": "auto"},
         "explanations": {"editor": "boolean", "default": False},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Network diagnostics</title>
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
out = OUT + '/Diagnostics.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes')
