"""Generates project/PrepBench.dc.html: the preprocessing WORKBENCH in the working layout of D-218 (the shell: a top
bar of one row, a rail of icon buttons opening one page of the layout's submenu at a time as a side sheet, panels in
eight zones with a one-row header and their own options, a status bar of one row), in the viewer's minimal look
(hairlines, one accent at a time; the four palettes of shared/palettes.json with every token as a CSS variable).
The transforms are ../prep/prep_core.js (inlined, not forked) with bench_core.js on top; the drawing bench_draw.js;
the explanations, tours, names, panels, palettes and the waiting mark from ../shared; the Metadata and State pages
from bench_meta.json (bench_meta.py: real SpikeInterface objects on the frame's own signal).
Texts: per id, ../texts/explain.json when it holds the id, else shared/explain_stub.json (re-run to pick up new texts).
Usage: python3 gen_bench.py [out_dir]"""
import json
import os
import sys

HERE = '/home/claude/work/proto/bench/'
PREP = '/home/claude/work/proto/prep/'
SHARED = '/home/claude/work/proto/shared/'
TEXTS = '/home/claude/work/proto/texts/explain.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
TOURS = '/home/claude/work/proto/tours/bench.tours.json'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


def jdump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
db = {'params': dict(stub['params']), 'names': dict(stub.get('names', {}))}
n_texts = 0
if os.path.isfile(TEXTS):
    tx = json.load(open(TEXTS, encoding='utf8'))
    for k, v in tx.get('params', {}).items():
        db['params'][k] = v
        n_texts += 1
    db['names'].update(tx.get('names', {}))
PALJ = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
PANELS = json.load(open(SHARED + 'panels.json', encoding='utf8'))
META = json.load(open(HERE + 'bench_meta.json', encoding='utf8'))
for r in META['recs'].values():          # the page shows the list form only (contract C4); the check reads the full dump
    for c in r['chains'].values():
        c.pop('pipeline_obj', None)
META.pop('verify', None)
META.pop('frame_vs_si', None)
logic = read(HERE + 'bench_logic.js')
for tok, val in (('/*PREP_CORE*/', body(read(PREP + 'prep_core.js'), 'function prepCore() {')),
                 ('/*BENCH_CORE*/', body(read(HERE + 'bench_core.js'), 'function benchCore(P) {')),
                 ('/*BENCH_DRAW*/', body(read(HERE + 'bench_draw.js'), 'function benchDraw() {')),
                 ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
                 ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
                 ('/*EXPLAIN_DB*/', jdump(db)), ('/*NAMES*/', jdump(json.load(open(SHARED + 'names.json', encoding='utf8')))),
                 ('/*PALS*/', jdump(PALJ)), ('/*PANELS*/', jdump(PANELS)), ('/*META*/', jdump(META)),
                 ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')), ('/*TOURS*/', jdump(json.load(open(TOURS, encoding='utf8'))))):
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad


def pal_css(k, p):
    v = {'ground': p['ground'], 'surface': p['surface'], 'line': p['line'], 'ink': p['ink'], 'muted': p['muted'], 'accent': p['accent'],
         'on-accent': p['on'], 'flag': p['flag'], 'glass': p['glass'], 'hair': p['hair'], 'hair2': p['hair2'], 'sel': p['sel'], 'shadow': p['shadow'],
         'accent2': p['accent2'], 'accent3': p['accent3'], 'ok': p['ok']}
    for r in ('seq1', 'seq2', 'seq3'):
        for i, c in enumerate(p[r]):
            v['%s-%d' % (r, i + 1)] = c
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % kv for kv in v.items()))


PAL_CSS = '\n'.join(pal_css(k, PALJ['palettes'][k]) for k in PALJ['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = """body{margin:0}
a{color:var(--ink)}
@PALS@
sc-if,sc-for{display:contents}
.wb{position:relative;height:100vh;min-height:600px;display:flex;flex-direction:column;background:var(--ground);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:13px;-webkit-font-smoothing:antialiased;overflow:hidden}
.wb-top{flex:none;display:flex;align-items:center;gap:14px;padding:0 12px;border-bottom:1px solid var(--line);white-space:nowrap}
.wb-name{font-size:14px;font-weight:600}
.wb-grow{flex-grow:1}
.wb-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.wb-tabs{display:flex;gap:14px}
.wb-tab{min-height:38px;padding:0 2px;font:inherit;font-size:13px;background:transparent;border:none;cursor:pointer}
.wb-btn{display:inline-flex;align-items:center;gap:6px;min-height:38px;min-width:38px;padding:0 10px;font:inherit;font-size:12.5px;border-radius:4px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none;box-sizing:border-box;justify-content:center}
.wb-btn:hover{border-color:var(--hair2)}
.wb-btn[disabled]{opacity:.4;cursor:default}
.wb-quiet{border-color:transparent;color:var(--muted)}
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
.wb-sht{font-size:13.5px;font-weight:600}
.wb-sc{flex:1;overflow-y:auto;padding:4px 14px 20px}
.wb-centre{flex:1;position:relative;min-width:0;min-height:0}
.wb-zones{position:absolute;inset:6px}
.wb-panel{position:absolute;box-sizing:border-box;padding:3px;display:flex}
.wb-pi{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);position:relative}
.wb-ph{flex:none;display:flex;align-items:center;gap:8px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);white-space:nowrap;overflow:hidden}
.wb-pt{font-size:12.5px;font-weight:600}
.wb-prov{font-size:11px;color:var(--muted);overflow:hidden;text-overflow:ellipsis}
.wb-pb{flex:1;position:relative;min-height:0;overflow:hidden}
.wb-cv{display:block;width:100%;height:100%}
.wb-wait{position:absolute;left:50%;bottom:6px;transform:translateX(-50%);font-size:11.5px;background:var(--surface);padding:2px 8px;border-radius:4px;white-space:nowrap}
.wb-empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:12px}
.wb-tip{position:absolute;pointer-events:none;font-family:@MONO@;font-size:11px;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:2px 6px;white-space:nowrap}
.wb-scale{position:absolute;left:10px;right:10px;bottom:4px;display:flex;align-items:center;gap:6px;font-size:11px;color:var(--muted)}
.wb-ramp{display:flex;flex:1;max-width:160px;height:8px}
.wb-ramp span{flex:1}
.wb-pop{position:absolute;z-index:5;right:4px;top:38px;width:300px;max-height:min(70vh,520px);overflow-y:auto;padding:4px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.wb-opt{padding:4px 4px 6px;border-bottom:1px solid var(--hair);border-radius:2px}
.wb-ih{display:flex;align-items:center;gap:8px;min-height:38px}
.wb-in{flex:1;min-width:0;font-size:12.5px}
.wb-iv{font-family:@MONO@;font-size:12px;text-align:right;overflow-wrap:anywhere}
.wb-code{margin:0;font-family:@MONO@;font-size:11px;color:var(--muted);overflow-wrap:anywhere}
.wb-note{margin:2px 0 0;font-size:11.5px;color:var(--muted)}
.wb-tag{display:inline-block;font-size:11px;padding:0 5px;border:1px solid var(--line);border-radius:3px;color:var(--muted);white-space:nowrap}
.wb-i{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 12px Georgia,serif;cursor:pointer;padding:0}
.wb-i[aria-pressed="true"]{border-color:var(--accent)}
.wb-range{width:100%;accent-color:var(--accent);min-height:30px;margin:0}
.wb-gt{margin:16px 0 2px;font-size:12px;font-weight:600;color:var(--muted)}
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
.wb-tbl{width:100%;border-collapse:collapse;font-family:@MONO@;font-size:10.5px}
.wb-tbl th{position:sticky;top:0;background:var(--surface);text-align:left;font-weight:400;color:var(--muted);border-bottom:1px solid var(--line);padding:3px 4px}
.wb-tbl td{padding:2px 4px;border-bottom:1px solid var(--hair)}
.wb-tw{max-height:260px;overflow:auto;border:1px solid var(--hair);border-radius:4px}
.wb-pre{margin:4px 0;padding:8px 10px;border:1px solid var(--line);border-radius:4px;font-family:@MONO@;font-size:11px;line-height:1.45;white-space:pre;overflow:auto;max-height:280px}
.wb-step{border-left:2px solid var(--line);padding:4px 0 6px 10px;margin:6px 0}
.wb-crow{display:grid;grid-template-columns:16px minmax(0,1.3fr) minmax(0,.9fr) minmax(0,.9fr) auto;align-items:center;gap:6px;min-height:34px;font-size:12px;border-bottom:1px solid var(--hair)}
.wb-cls{margin:12px 0 2px;font-size:12px;font-weight:600;color:var(--muted);display:flex;gap:8px;align-items:center}
.wb-flag{color:var(--flag);font-weight:600}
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
.wb-dl{margin:8px 0 2px;font-size:11px;font-weight:600;color:var(--muted)}
.wb-dp{margin:0;font-size:12.5px;line-height:1.5}
sub,sup{font-size:.72em;line-height:0}
.wb-ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:6px;transition:left .35s,top .35s,width .35s,height .35s}
.wb-coach{position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
.wb-zoom{position:absolute;inset:0;padding:8px 12px;display:flex;flex-direction:column;gap:8px;overflow:auto}
.wb-zrow{display:flex;gap:12px;align-items:flex-start}
.wb-zmain{flex:1;min-width:0;display:flex;flex-direction:column;gap:8px}
.wb-zs{overflow-y:auto;border:1px solid var(--line);border-radius:4px;background:var(--surface)}
.wb-probe{flex:none;border:1px solid var(--line);border-radius:4px;padding:8px;background:var(--surface)}
.wb-cvz{display:block;width:100%}
.wb-still,.wb-still *{animation:none!important;transition:none!important}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
@media (max-width:1100px){.wb{height:auto;overflow:visible}.wb-main{flex-direction:column}.wb-rail{flex-direction:row;border-right:none;border-bottom:1px solid var(--line);padding:0 8px}.wb-sheet{width:auto!important;border-right:none;border-bottom:1px solid var(--line);max-height:70vh}
.wb-zones{position:static;display:flex;flex-direction:column;gap:6px;padding:6px}.wb-panel{position:static!important;width:auto!important;height:340px!important}.wb-top{flex-wrap:wrap;height:auto!important;padding:4px 10px}.wb-status{flex-wrap:wrap;height:auto!important}}
@media (prefers-reduced-motion:reduce){.wb,.wb *{transition:none!important}}""".replace('@PALS@', PAL_CSS).replace('@MONO@', MONO)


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


def chips(lst, var='q', cls='wb-btn'):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><button type="button" class="%s" aria-pressed="{{ %s.on }}" disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}">{{ %s.label }}</button></sc-for>' % (lst, var, cls, var, var, var, var, var, var, var))


def opt(v):
    """A generic option row: name (with the proposed tag), value, "i"; the code's key; chips, a slider, a list; notes."""
    return ("""<div class="wb-opt" data-tour="{{ @.tour }}" style="background: {{ @.bgSel }}">
<div class="wb-ih"><span class="wb-in">%s <sc-if value="{{ @.proposed }}" hint-placeholder-val="{{ false }}"><span class="wb-tag">{{ @.propLabel }}</span></sc-if></span><span class="wb-iv">{{ @.shown }}</span>%s</div>
<sc-if value="{{ @.showCode }}" hint-placeholder-val="{{ false }}"><p class="wb-code">{{ @.code }}</p></sc-if>
<sc-if value="{{ @.isChips }}" hint-placeholder-val="{{ false }}"><div class="wb-row">%s</div></sc-if>
<sc-if value="{{ @.isRange }}" hint-placeholder-val="{{ false }}"><input class="wb-range" type="range" min="{{ @.min }}" max="{{ @.max }}" step="{{ @.step }}" value="{{ @.v }}" onChange="{{ @.set }}" aria-label="{{ @.info.aria }}"></sc-if>
<sc-if value="{{ @.isList }}" hint-placeholder-val="{{ false }}"><div role="listbox" aria-label="Recordings in the folder"><sc-for list="{{ @.list }}" as="@r" hint-placeholder-count="6"><button type="button" class="wb-rec" role="option" aria-selected="{{ @r.on }}" onClick="{{ @r.pick }}" style="background: {{ @r.bg }}"><span>{{ @r.name }}</span><span class="wb-row"><sc-if value="{{ @r.saved }}" hint-placeholder-val="{{ false }}"><span class="wb-tag">{{ @r.savedLabel }}</span></sc-if><span class="wb-mono wb-mut">{{ @r.dur }}</span></span></button></sc-for></div></sc-if>
<sc-if value="{{ @.hasNote }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ @.note }}</p></sc-if>
<sc-if value="{{ @.hasMark }}" hint-placeholder-val="{{ false }}"><p class="wb-prob">{{ @.mark }}</p></sc-if>
<sc-if value="{{ @.hasProb }}" hint-placeholder-val="{{ false }}"><p class="wb-prob" role="alert">{{ @.prob }}</p></sc-if>
</div>""" % (seg('@.nameS', '@g'), ibtn('@.info'), chips('@.chips', '@q'))).replace('@', v)


def excard(var):
    return ("""<div class="wb-ex" data-tour="explain-card" aria-live="polite"><div class="wb-ih"><span class="wb-in" style="font-weight: 600">%s</span><button type="button" class="wb-btn wb-quiet" aria-label="Close the explanation" onClick="{{ exClose }}">×</button></div>
<sc-if value="{{ exHasUnit }}" hint-placeholder-val="{{ false }}"><p class="wb-code">unit: {{ exUnit }}</p></sc-if>
<sc-for list="{{ exSections }}" as="x%s" hint-placeholder-count="4"><p class="wb-dl">{{ x%s.label }}</p><p class="wb-dp">%s</p></sc-for></div>""" % (seg('exTitleS', 'et' + var), var, var, seg('x%s.textS' % var, 'xt' + var)))


def kv(lst, var):
    return '<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="4"><div class="wb-kv"><span>{{ %s.key }}</span><span>{{ %s.value }}</span></div></sc-for>' % (lst, var, var, var)


def crow(lst, var):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="2"><div class="wb-crow" data-tour="{{ %s.tour }}">'
            '<span style="color: {{ %s.col }}; font-weight: 600">{{ %s.mark }}</span><span>%s</span><span class="wb-mono">{{ %s.mine }}</span>'
            '<span class="wb-mono wb-mut">bank {{ %s.bank }}</span><span class="wb-row"><span class="wb-mut">{{ %s.note }}</span>%s</span></div></sc-for>'
            % (lst, var, var, var, var, seg(var + '.label', var + 'g'), var, var, var, ibtn(var + '.info')))


META_PAGE = """<sc-if value="{{ pgMeta }}" hint-placeholder-val="{{ false }}"><div data-tour="page-meta">
<input class="wb-q" type="search" data-tour="meta-filter" placeholder="Filter the keys" aria-label="Filter the keys" value="{{ metaQ }}" onChange="{{ setMetaQ }}">
<p class="wb-code">{{ metaLib }}<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"> · {{ metaWhat }}</sc-if></p>
<sc-if value="{{ metaNoSi }}" hint-placeholder-val="{{ false }}"><p class="wb-note" data-tour="meta-nosi">{{ metaNoSiText }}</p></sc-if>
<sc-for list="{{ metaGroups }}" as="mg" hint-placeholder-count="5"><section data-tour="{{ mg.tour }}"><div class="wb-ih"><span class="wb-in wb-gt" style="margin: 8px 0 0">{{ mg.title }}</span><span class="wb-mono wb-mut">{{ mg.count }}</span>@MGI@</div>
@KV@
</section></sc-for>
<sc-if value="{{ metaIsRaw }}" hint-placeholder-val="{{ true }}"><sc-if value="{{ chTable.has }}" hint-placeholder-val="{{ true }}"><div data-tour="meta-table"><p class="wb-gt">Channels · per channel</p><div class="wb-tw"><table class="wb-tbl"><thead><tr><sc-for list="{{ chTable.columns }}" as="th" hint-placeholder-count="5"><th>{{ th.t }}</th></sc-for></tr></thead>
<tbody><sc-for list="{{ chTable.rows }}" as="tr" hint-placeholder-count="4"><tr><sc-for list="{{ tr.cells }}" as="td" hint-placeholder-count="5"><td>{{ td.t }}</td></sc-for></tr></sc-for></tbody></table></div></div></sc-if></sc-if>
</div></sc-if>""".replace('@MGI@', ibtn('mg.info')).replace('@KV@', kv('mg.items', 'it'))

STATE_PAGE = """<sc-if value="{{ pgState }}" hint-placeholder-val="{{ false }}"><div data-tour="page-state">
<div class="wb-ih"><span class="wb-in wb-gt" style="margin: 8px 0 0">The recording object’s chain</span>@STI@</div>
<sc-if value="{{ stNoSi }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ stNoSiText }}</p></sc-if>
<sc-if value="{{ stIsRaw }}" hint-placeholder-val="{{ true }}"><div data-tour="state-chain"><sc-for list="{{ stSteps }}" as="cs" hint-placeholder-count="3"><div class="wb-step" data-tour="{{ cs.tour }}"><div class="wb-ih"><span class="wb-mono wb-mut">{{ cs.n }}</span><span class="wb-in" style="font-weight: 600">{{ cs.cls }}</span><span class="wb-mono">is_filtered {{ cs.filt }}</span></div>
<p class="wb-code">{{ cs.full }}</p><sc-if value="{{ cs.hasArgs }}" hint-placeholder-val="{{ true }}">@ARGS@</sc-if></div></sc-for>
<div class="wb-ih" data-tour="state-filtered"><span class="wb-in">is_filtered()</span><span class="wb-iv">{{ stFiltered }}</span>@SFI@</div>
<sc-if value="{{ stProposed }}" hint-placeholder-val="{{ false }}"><p class="wb-note"><span class="wb-tag">proposed</span> {{ stProposedText }}</p></sc-if>
<sc-if value="{{ stShowPipe }}" hint-placeholder-val="{{ false }}"><div data-tour="state-pipeline"><p class="wb-gt">As a pipeline list</p><pre class="wb-pre">{{ stPipe }}</pre><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ stPipeNote }}</p></sc-if></div></sc-if>
</div></sc-if>
<p class="wb-gt">The tool’s steps</p>
<div data-tour="state-tool"><sc-for list="{{ toolSteps }}" as="ts" hint-placeholder-count="7"><div class="wb-step" data-tour="{{ ts.tour }}"><div class="wb-ih"><span class="wb-in" style="font-weight: 600">{{ ts.name }}</span><span class="wb-iv">{{ ts.what }}</span></div>
<p class="wb-code">{{ ts.where }}</p><sc-if value="{{ ts.hasWhen }}" hint-placeholder-val="{{ true }}"><p class="wb-code">{{ ts.when }}</p></sc-if></div></sc-for></div>
</div></sc-if>""".replace('@STI@', ibtn('stInfo')).replace('@SFI@', ibtn('stFiltInfo')).replace('@ARGS@', kv('cs.args', 'ca'))

SETTINGS_PAGE = """<sc-if value="{{ pgSettings }}" hint-placeholder-val="{{ false }}"><div data-tour="page-settings">
<p class="wb-note">{{ roLabel }}</p>
<sc-for list="{{ groups }}" as="g" hint-placeholder-count="6"><section data-tour="{{ g.tour }}"><p class="wb-gt">{{ g.title }}</p><sc-for list="{{ g.items }}" as="c" hint-placeholder-count="2">@OPTC@</sc-for></section></sc-for>
<section data-tour="group-save"><p class="wb-gt">Preview and saving</p>
<div class="wb-opt" data-tour="span"><div class="wb-ih"><span class="wb-in">Preview span</span><span class="wb-iv">{{ spanShown }}</span>@ISPAN@</div>
<div class="wb-row">@SPANS@<button type="button" class="wb-btn" aria-label="Earlier span" onClick="{{ spanPrev }}">‹</button><button type="button" class="wb-btn" aria-label="Later span" onClick="{{ spanNext }}">›</button></div>
<canvas class="wb-ov" data-tour="overview" ref="{{ ovCanvas }}" data-h="46" tabindex="0" role="img" aria-label="{{ ovAria }}" onClick="{{ ovClick }}" onKeyDown="{{ ovKey }}" style="margin-top: 6px"></canvas>
<p class="wb-code">{{ ovWhat }}</p>
<sc-if value="{{ ovStatus.waiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note" role="status">{{ ovStatus.waitLabel }} · {{ ovStatus.simLabel }}</p></sc-if>
<div class="wb-row" data-tour="span-entry"><label class="wb-mut">start <input class="wb-num" type="number" min="0" max="{{ spanStartMax }}" step="0.1" value="{{ spanStart }}" onChange="{{ setStart }}"> s</label><label class="wb-mut">length <input class="wb-num" type="number" min="{{ spanMin }}" max="{{ spanMax }}" step="1" value="{{ spanLen }}" onChange="{{ setLen }}"> s</label></div>
<p class="wb-code">{{ spanLimits }}</p></div>
<div class="wb-opt" data-tour="cache"><div class="wb-ih"><span class="wb-in">Saved results <span class="wb-tag">{{ cacheTag }}</span></span>@ICACHE@</div><p class="wb-code">{{ cachePath }}</p></div>
<div class="wb-opt" data-tour="saved"><div class="wb-row"><button type="button" class="wb-btn wb-pri" data-tour="apply" disabled="{{ applyWaiting }}" onClick="{{ applyNow }}">{{ applyLabel }}</button>@IAPPLY@</div>
<sc-if value="{{ applyWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note" role="status">{{ applyWait }} · simulated wait</p></sc-if>
<sc-if value="{{ applyNone }}" hint-placeholder-val="{{ true }}"><p class="wb-note">{{ applyNoneLabel }}</p></sc-if>
<sc-if value="{{ applyDone }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ applyHow }}</p><p class="wb-code">{{ applySummary }}</p><p class="wb-code">{{ applyWhere }}</p><button type="button" class="wb-btn" onClick="{{ applyRecompute }}">Recompute</button></sc-if></div>
</section>
<section data-tour="config-block"><div class="wb-ih"><span class="wb-in wb-gt" style="margin: 14px 0 0">Configuration</span><span class="wb-tag">{{ cfgValidText }}</span><button type="button" class="wb-btn" data-tour="config-copy" onClick="{{ cfgCopy }}">{{ cfgCopyLabel }}</button>@ICFG@</div>
<pre class="wb-pre">{{ cfgJson }}</pre><p class="wb-note">{{ cfgWhere }}</p>
<sc-if value="{{ cfgHasNote }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ cfgNote }}</p></sc-if>
<sc-if value="{{ cfgHasProbs }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ cfgProbs }}" as="pr" hint-placeholder-count="1"><p class="wb-prob">{{ pr.text }}</p></sc-for></sc-if></section>
</div></sc-if>""".replace('@OPTC@', opt('c')).replace('@ISPAN@', ibtn('spanInfo')).replace('@SPANS@', chips('spanOpts')).replace('@ICACHE@', ibtn('cacheInfo')).replace('@IAPPLY@', ibtn('applyInfo')).replace('@ICFG@', ibtn('cfgInfo'))

COMPLY_PAGE = """<sc-if value="{{ pgComply }}" hint-placeholder-val="{{ false }}"><div data-tour="page-comply">
<div class="wb-ih" data-tour="comply-status"><span class="wb-in" role="status" style="color: {{ cCol }}; font-weight: 600">{{ cTitle }}</span>@CI@</div>
<sc-if value="{{ cNone }}" hint-placeholder-val="{{ false }}"><div data-tour="comply-fix">@FIX@</div></sc-if>
<sc-if value="{{ cKnown }}" hint-placeholder-val="{{ false }}"><div data-tour="comply-checks">
<div data-tour="checks-code"><p class="wb-cls">{{ codeClass }} <span class="wb-code">{{ codeCite }}</span></p>@CROWS@</div>
<div data-tour="checks-proposed"><p class="wb-cls">{{ propClass }} <span class="wb-code">{{ propCite }}</span></p>@PROWS@</div>
<div data-tour="checks-none"><p class="wb-cls">{{ noneClass }}</p>@NROWS@</div>
<sc-if value="{{ hasReasons }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ reasons }}" as="rs" hint-placeholder-count="1"><p class="wb-prob">@RS@</p></sc-for></sc-if></div></sc-if>
<div class="wb-opt" data-tour="comply-proto" style="margin-top: 14px"><div class="wb-ih"><span class="wb-in">Reference</span><span class="wb-tag">{{ protoLabel }}</span>@RI@</div><div class="wb-row">@REFS@</div></div>
</div></sc-if>""".replace('@CI@', ibtn('cInfo')).replace('@FIX@', opt('fixItem')).replace('@CROWS@', crow('codeRowsC', 'cr')).replace('@PROWS@', crow('propRowsC', 'pr2')).replace('@NROWS@', crow('noneRowsC', 'nr')).replace('@RS@', seg('rs.textS', 'rg')).replace('@RI@', ibtn('refInfo')).replace('@REFS@', chips('refChips'))

ZC = """<sc-for list="{{ @L@ }}" as="zc" hint-placeholder-count="4"><button type="button" class="wb-zc" data-tour="{{ zc.tour }}" aria-label="{{ zc.aria }}" aria-pressed="{{ zc.on }}" onClick="{{ zc.pick }}" style="border-color: {{ zc.bd }}; background: {{ zc.bg }}"><span class="wb-mut wb-mono">{{ zc.z }}</span><br><span>{{ zc.label }}</span></button></sc-for>"""
ZX = """<sc-for list="{{ zoneCells }}" as="zx" hint-placeholder-count="8"><sc-if value="{{ zx.has }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" data-tour="remove-{{ zx.z }}" aria-label="{{ zx.removeAria }}" onClick="{{ zx.remove }}">× {{ zx.z }}</button></sc-if></sc-for>"""
ARRANGE_PAGE = """<sc-if value="{{ pgArrange }}" hint-placeholder-val="{{ false }}"><div data-tour="page-arrange">
<div class="wb-ih"><span class="wb-in wb-gt" style="margin: 8px 0 0">Presets</span>@PI@</div>
<div class="wb-row" data-tour="arr-presets">@PRESETS@</div>
<sc-if value="{{ hasMine }}" hint-placeholder-val="{{ false }}"><p class="wb-note">My arrangement · {{ mineNote }}</p></sc-if>
<div class="wb-ih"><span class="wb-in wb-gt" style="margin: 12px 0 0">Zones</span><span class="wb-mut">{{ zoneSelLabel }}</span>@AI@</div>
<div class="wb-zg" data-tour="arr-zones">@ZT@@ZB@</div>
<div class="wb-row" data-tour="arr-remove">@ZX@</div>
<p class="wb-gt">Panels</p>
<div data-tour="arr-panels"><sc-for list="{{ panelList }}" as="pl" hint-placeholder-count="8"><button type="button" class="wb-rec" data-tour="{{ pl.tour }}" disabled="{{ pl.dis }}" onClick="{{ pl.pick }}"><span>{{ pl.title }}<sc-if value="{{ pl.hasNote }}" hint-placeholder-val="{{ false }}"> <span class="wb-tag">{{ pl.note }}</span></sc-if></span><span class="wb-mono wb-mut">{{ pl.at }}</span></button></sc-for></div>
<div class="wb-row" style="margin-top: 8px"><button type="button" class="wb-btn" data-tour="arr-reset" onClick="{{ resetArr }}">Reset</button></div>
<sc-if value="{{ showArrJson }}" hint-placeholder-val="{{ false }}"><pre class="wb-pre" data-tour="arr-json">{{ arrJson }}</pre></sc-if>
</div></sc-if>""".replace('@PI@', ibtn('presetInfo')).replace('@PRESETS@', chips('presetChips')).replace('@AI@', ibtn('arrInfo')).replace('@ZT@', ZC.replace('@L@', 'zoneTop')).replace('@ZB@', ZC.replace('@L@', 'zoneBot')).replace('@ZX@', ZX)

PANELS_M = """<sc-for list="{{ panels }}" as="p" hint-placeholder-count="3"><section class="wb-panel" data-tour="{{ p.tour }}" aria-label="{{ p.title }}" style="left: {{ p.l }}%; top: {{ p.t }}%; width: {{ p.w }}%; height: {{ p.h }}%"><div class="wb-pi">
<div class="wb-ph" style="height: {{ geo.hdrH }}px"><span class="wb-pt">{{ p.title }}</span><sc-if value="{{ p.hasProv }}" hint-placeholder-val="{{ true }}"><span class="wb-prov" data-tour="prov">{{ p.how }}</span></sc-if><span class="wb-grow"></span>
<button type="button" class="wb-btn wb-quiet" data-tour="{{ p.moreTour }}" aria-label="{{ p.moreAria }}" aria-expanded="{{ p.moreOn }}" onClick="{{ p.more }}">⋯</button><button type="button" class="wb-btn wb-quiet" data-tour="{{ p.expTour }}" aria-label="{{ p.expandAria }}" onClick="{{ p.expand }}">{{ p.expLabel }}</button></div>
<div class="wb-pb"><sc-if value="{{ p.isCanvas }}" hint-placeholder-val="{{ true }}"><canvas class="wb-cv" ref="{{ p.setCanvas }}" data-h="160" style="cursor: {{ p.cursor }}; touch-action: none" tabindex="0" role="img" aria-label="{{ p.aria }}" onPointerDown="{{ p.th.down }}" onPointerMove="{{ p.th.move }}" onPointerUp="{{ p.th.up }}" onPointerLeave="{{ p.leave }}" onDoubleClick="{{ p.th.dbl }}" onKeyDown="{{ p.th.key }}"></canvas></sc-if>
<sc-if value="{{ p.isChecks }}" hint-placeholder-val="{{ false }}"><div style="padding: 0 8px; overflow-y: auto; height: 100%">@PCROWS@</div></sc-if>
<sc-if value="{{ p.hasScale }}" hint-placeholder-val="{{ false }}"><div class="wb-scale" data-tour="map-scale"><span class="wb-mono">{{ p.scaleLo }}</span><span class="wb-ramp" aria-hidden="true"><sc-for list="{{ p.scaleSteps }}" as="sw" hint-placeholder-count="7"><span style="background: {{ sw.c }}"></span></sc-for></span><span class="wb-mono">{{ p.scaleHi }}</span><span>{{ p.scaleName }}</span></div></sc-if>
<sc-if value="{{ p.hasHover }}" hint-placeholder-val="{{ false }}"><span class="wb-tip" role="status" style="left: {{ p.hoverX }}px; top: {{ p.hoverY }}px">{{ p.hoverText }}</span></sc-if>
<sc-if value="{{ p.hasEmpty }}" hint-placeholder-val="{{ false }}"><span class="wb-empty">{{ p.empty }}</span></sc-if>
<sc-if value="{{ p.waiting }}" hint-placeholder-val="{{ false }}"><span class="wb-wait" role="status">{{ p.waitLabel }} · {{ p.simLabel }}</span></sc-if></div>
<sc-if value="{{ p.moreOn }}" hint-placeholder-val="{{ false }}"><div class="wb-pop" data-tour="popover" role="dialog" aria-label="{{ p.moreAria }}"><sc-for list="{{ p.opts }}" as="o" hint-placeholder-count="3">@OPTO@</sc-for>
<sc-if value="{{ p.canRecompute }}" hint-placeholder-val="{{ true }}"><div class="wb-row" style="margin-top: 6px"><button type="button" class="wb-btn" data-tour="recompute" onClick="{{ p.recompute }}">Recompute</button></div></sc-if>
<sc-if value="{{ p.exOn }}" hint-placeholder-val="{{ false }}">@EXM@</sc-if></div></sc-if>
</div></section></sc-for>""".replace('@PCROWS@', crow('p.checkRows', 'kr')).replace('@OPTO@', opt('o')).replace('@EXM@', excard('m'))

ZOOM = '''<sc-if value="{{ zoomOn }}" hint-placeholder-val="{{ false }}"><div class="wb-zoom" data-tour="zoom" aria-label="{{ zv.zoomTitle }}, expanded">
<div class="wb-row"><button type="button" class="wb-btn wb-pri" data-tour="zoom-back" onClick="{{ zv.zBack }}">Back to the panels</button><span class="wb-pt">{{ zv.zoomTitle }}</span><span class="wb-mono wb-mut">{{ zv.zTimeShown }}</span><span class="wb-grow"></span><span class="wb-tag">{{ illusTag }}</span></div>
<div class="wb-row" data-tour="tzoom-z" role="group" aria-label="Time window"><span class="wb-mut">window</span><button type="button" class="wb-btn" aria-label="Zoom in" onClick="{{ tz.tzIn }}">+</button><button type="button" class="wb-btn" aria-label="Zoom out" onClick="{{ tz.tzOut }}">−</button><button type="button" class="wb-btn" aria-pressed="{{ tz.tzFitOn }}" onClick="{{ tz.tzFit }}">Fit</button><span class="wb-mono">{{ tz.tzShown }}</span><span class="wb-mut">{{ tz.tzLimits }}</span><sc-if value="{{ tz.tzLib }}" hint-placeholder-val="{{ false }}"><span class="wb-code">{{ tz.tzLibName }}</span></sc-if><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><span class="wb-mut">{{ tz.tzNote }}</span></sc-if></div>
<div class="wb-zrow"><div class="wb-zmain">
<sc-if value="{{ zv.isStack }}" hint-placeholder-val="{{ true }}">
<div class="wb-row"><span class="wb-row" data-tour="pick-mode" role="group" aria-label="Electrodes drawn">@PICK@</span>
<label class="wb-row wb-mut" data-tour="row-height">row <input class="wb-range" style="width: 120px" type="range" min="16" max="80" step="4" value="{{ zv.rowHv }}" onChange="{{ zv.setRowH }}" aria-label="Row height"> <span class="wb-mono">{{ zv.rowHv }} px</span></label>
<span class="wb-mono" data-tour="hover" role="status">{{ zv.hoverShown }}</span><span class="wb-grow"></span>
<sc-if value="{{ zv.stackStatus.waiting }}" hint-placeholder-val="{{ false }}"><span role="status">{{ zv.stackStatus.waitLabel }} · simulated wait</span></sc-if>
<sc-if value="{{ zv.stackStatus.has }}" hint-placeholder-val="{{ false }}"><span class="wb-prov">{{ zv.stackStatus.how }}</span></sc-if></div>
<sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><p class="wb-note">{{ zv.pickNote }} {{ zv.rowNote }}</p></sc-if>
<div class="wb-row" style="align-items: flex-start; flex-wrap: nowrap">
<sc-if value="{{ zv.showProbe }}" hint-placeholder-val="{{ false }}"><div class="wb-probe" data-tour="probe">
<canvas ref="{{ zv.probeRef }}" data-h="{{ zv.probeH }}" style="width: {{ zv.probeW }}px; height: {{ zv.probeH }}px; display: block; cursor: crosshair" tabindex="0" role="img" aria-label="{{ zv.probeAria }}" onPointerDown="{{ zv.pDown }}" onPointerMove="{{ zv.pMove }}" onPointerUp="{{ zv.pUp }}" onKeyDown="{{ zv.pKey }}"></canvas>
<div class="wb-row" data-tour="probe-ops" style="margin-top: 6px"><button type="button" class="wb-btn" onClick="{{ zv.pAll }}">All</button><button type="button" class="wb-btn" onClick="{{ zv.pNone }}">None</button><button type="button" class="wb-btn" onClick="{{ zv.pInvert }}">Invert</button><button type="button" class="wb-btn" onClick="{{ zv.pRegion }}">This region</button></div>
<div data-tour="probe-legend" style="margin-top: 6px"><sc-for list="{{ zv.legend }}" as="lg" hint-placeholder-count="5"><div class="wb-row wb-mut" style="font-size: 12px"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ lg.svg }}" fill="{{ lg.fill }}" stroke="{{ lg.col }}" stroke-width="1.4" stroke-dasharray="{{ lg.dash }}"></path></svg><span>{{ lg.label }}</span><span class="wb-mono">{{ lg.n }}</span></div></sc-for></div>
</div></sc-if>
<div style="flex: 1; min-width: 0"><p class="wb-code" data-tour="cap">{{ zv.capShown }}</p>
<div class="wb-zs" data-tour="stack" style="height: {{ zv.zH }}px" onScroll="{{ zv.zScroll }}"><div style="height: {{ zv.zTotal }}px; position: relative">
<canvas class="wb-cvz" ref="{{ zv.stackRef }}" data-h="{{ zv.zH }}" style="position: sticky; top: 0; height: {{ zv.zH }}px" tabindex="0" role="img" aria-label="{{ zv.capShown }}" onPointerDown="{{ zv.stH.down }}" onPointerMove="{{ zv.stH.move }}" onPointerUp="{{ zv.stH.up }}" onDoubleClick="{{ zv.stH.dbl }}" onKeyDown="{{ zv.stH.key }}" onPointerLeave="{{ zv.sLeave }}"></canvas></div></div></div>
</div></sc-if>
<sc-if value="{{ zv.isTrace }}" hint-placeholder-val="{{ false }}">
<div class="wb-row" data-tour="overlays"><span class="wb-mut">regions overlaid</span><div class="wb-row">@OVL@</div><sc-if value="{{ explainOn }}" hint-placeholder-val="{{ false }}"><span class="wb-mut">{{ zv.ovlNote }}</span></sc-if><span class="wb-grow"></span>
<sc-if value="{{ zv.traceStatus.waiting }}" hint-placeholder-val="{{ false }}"><span role="status">{{ zv.traceStatus.waitLabel }} · simulated wait</span></sc-if>
<sc-if value="{{ zv.traceStatus.has }}" hint-placeholder-val="{{ false }}"><span class="wb-prov">{{ zv.traceStatus.how }}</span></sc-if></div>
<div data-tour="zoom-trace"><canvas class="wb-cvz" ref="{{ zv.bigRef }}" data-h="480" style="height: 480px; touch-action: none" tabindex="0" onPointerDown="{{ zv.bgH.down }}" onPointerMove="{{ zv.bgH.move }}" onPointerUp="{{ zv.bgH.up }}" onDoubleClick="{{ zv.bgH.dbl }}" onKeyDown="{{ zv.bgH.key }}" role="img" aria-label="{{ zv.zoomTitle }}, the regions overlaid, the windows' boundaries"></canvas></div>
</sc-if>
</div></div>
</div></sc-if>'''.replace('@PICK@', chips('zv.pickChips')).replace('@OVL@', chips('zv.ovlChips'))

RAIL_ICON = ('<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ r.icon }}" fill="none" stroke="{{ r.col }}" stroke-width="1.5" '
             'stroke-linecap="round" stroke-linejoin="round"></path></svg>')

MARKUP = """<div class="{{ rootCls }}" ref="{{ setRoot }}" onKeyDown="{{ onKey }}">
<header class="wb-top" data-tour="topbar" style="height: {{ geo.topH }}px">
<span class="wb-name" data-tour="layout-name">Preprocessing workbench</span>
<button type="button" class="wb-btn wb-quiet" data-tour="workflow" aria-haspopup="listbox" aria-expanded="{{ wfMenuOn }}" onClick="{{ toggleWf }}">{{ wfLabel }} ▾</button>@IWF@
<a class="wb-btn wb-quiet" data-tour="link-analysis" href="Analysis.dc.html" title="{{ analysisHover }}">Data analysis</a>
<span class="wb-grow"></span>
<nav class="wb-tabs" aria-label="Layer of use" data-tour="layers"><sc-for list="{{ layerTabs }}" as="ly" hint-placeholder-count="4"><button type="button" class="wb-tab" aria-current="{{ ly.on }}" onClick="{{ ly.pick }}" style="font-weight: {{ ly.weight }}; color: {{ ly.color }}; border-bottom: {{ ly.border }}">{{ ly.label }}</button></sc-for></nav>
<button type="button" class="wb-btn" data-tour="explain-switch" role="switch" aria-checked="{{ explainOn }}" onClick="{{ toggleExplain }}">{{ explainLabel }}</button>
<button type="button" class="wb-btn" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>
<div class="wb-row" role="group" aria-label="Palette" data-tour="palettes"><sc-for list="{{ palettes }}" as="pp" hint-placeholder-count="4"><button type="button" class="wb-sw" aria-label="Palette {{ pp.label }}" aria-pressed="{{ pp.on }}" onClick="{{ pp.pick }}"><span style="background: {{ pp.ground }}; border: 1px solid {{ pp.line }}; box-shadow: {{ pp.ring }}"><span style="display: block; width: 8px; height: 16px; margin-left: 8px; background: {{ pp.accent }}"></span></span></button></sc-for></div>
</header>
<sc-if value="{{ wfMenuOn }}" hint-placeholder-val="{{ false }}"><div class="wb-menu" data-tour="workflow-menu" role="listbox" aria-label="Workflow" style="left: 190px; top: {{ geo.topH }}px"><sc-for list="{{ wfItems }}" as="wi" hint-placeholder-count="4"><button type="button" class="wb-mi" role="option" aria-selected="{{ wi.on }}" onClick="{{ wi.pick }}"><span class="wb-mono">{{ wi.mark }}</span><span>{{ wi.label }}</span></button></sc-for></div></sc-if>
<div class="wb-main">
<nav class="wb-rail" data-tour="rail" aria-label="Pages of the workbench" style="width: {{ geo.railW }}px"><sc-for list="{{ railItems }}" as="r" hint-placeholder-count="5"><button type="button" class="wb-rb" data-tour="{{ r.tour }}" aria-label="{{ r.label }}" title="{{ r.label }}" aria-pressed="{{ r.on }}" onClick="{{ r.pick }}"><i style="background: {{ r.bar }}"></i>@RICON@</button></sc-for>
<span class="wb-grow"></span><button type="button" class="wb-rb" data-tour="tutorials" aria-label="Tutorials" title="Tutorials" aria-pressed="{{ toursOn }}" onClick="{{ toggleMenu }}"><i style="background: {{ toursBar }}"></i><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3a7 7 0 1 0 0.01 0z M8 8a2 2 0 1 1 3 1.7c-.8.5-1 .9-1 1.8 M10 14.5v.5" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-linecap="round"></path></svg></button></nav>
<sc-if value="{{ sheetOn }}" hint-placeholder-val="{{ false }}"><aside class="wb-sheet" data-tour="sheet" aria-label="{{ sheetTitle }}" style="width: {{ sheetW }}px">
<div class="wb-sh"><span class="wb-sht">{{ sheetTitle }}</span><span class="wb-grow"></span><button type="button" class="wb-btn wb-quiet" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closeSheet }}">×</button></div>
<div class="wb-sc">
@META@
@STATE@
@SETTINGS@
@COMPLY@
@ARRANGE@
<sc-if value="{{ pgTours }}" hint-placeholder-val="{{ false }}"><div data-tour="tour-list">
<p class="wb-note" style="margin: 8px 0">@TDATA@</p>
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="8"><button type="button" class="wb-mi" onClick="{{ t.start }}"><span class="wb-mono">{{ t.minutes }}</span><span><b>{{ t.title }}</b><br><span class="wb-mut">{{ t.about }} · {{ t.steps }}</span></span></button></sc-for>
<div class="wb-row" style="margin-top: 8px"><a class="wb-btn" data-tour="link-explainer" href="Preprocess.dc.html">How preprocessing works</a><a class="wb-btn" data-tour="link-main" href="Main.dc.html">Main view</a></div>
</div></sc-if>
</div><sc-if value="{{ showExSheet }}" hint-placeholder-val="{{ false }}"><div class="wb-foot" data-tour="sheet-foot">@EXS@</div></sc-if></aside></sc-if>
<main class="wb-centre" data-tour="centre" aria-label="Panels">
<sc-if value="{{ notStack }}" hint-placeholder-val="{{ true }}"><div class="wb-zones" data-tour="zones">@PANELS@
<sc-if value="{{ noPanels }}" hint-placeholder-val="{{ false }}"><div class="wb-empty"><button type="button" class="wb-btn" onClick="{{ openArrange }}">{{ emptyText }} · Arrangement</button></div></sc-if></div></sc-if>
@ZOOM@
</main>
</div>
<sc-if value="{{ showExBar }}" hint-placeholder-val="{{ false }}"><div class="wb-barcard" data-tour="bar-card" style="bottom: {{ geo.barH }}px">@EXB@</div></sc-if>
<footer class="wb-status" data-tour="statusbar" style="height: {{ geo.barH }}px">
<span class="wb-mono" data-tour="status-rec">{{ sbRec }}</span><span class="wb-mono wb-mut" data-tour="status-span">{{ sbSpan }}</span>
<span class="wb-row" data-tour="status-steps" style="flex-wrap: nowrap"><sc-for list="{{ stepsChips }}" as="sc" hint-placeholder-count="3"><button type="button" class="wb-sc2" onClick="{{ sc.pick }}">{{ sc.label }}</button></sc-for></span>
<sc-if value="{{ sbHasMark }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-mark" data-tour="status-comply" onClick="{{ openComply }}" style="color: {{ sbMarkCol }}">{{ sbMark }}</button></sc-if>
<span class="wb-grow"></span>
<span class="wb-row" data-tour="status-busy" style="flex-wrap: nowrap"><canvas ref="{{ spinRef }}" data-h="18" style="width: 18px; height: 18px" aria-hidden="true"></canvas><sc-if value="{{ busy }}" hint-placeholder-val="{{ false }}"><span role="status">{{ busyLabel }} · {{ busySim }}</span></sc-if></span>
</footer>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="wb-ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="wb-coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="wb-gt" style="margin-top: 0">{{ tTitle }} · {{ tCount }}</p><p class="wb-sht" style="margin: 0 0 6px">{{ tStepTitle }}</p><p class="wb-dp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="wb-note">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="wb-row" style="margin-top: 8px"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn wb-pri" onClick="{{ tDo }}">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="wb-btn" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="wb-btn" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="wb-btn" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>
</div>"""
for tok, val in (('@IWF@', ibtn('wfInfo')), ('@EXB@', excard('b')), ('@RICON@', RAIL_ICON), ('@EXS@', excard('s')), ('@META@', META_PAGE), ('@STATE@', STATE_PAGE), ('@SETTINGS@', SETTINGS_PAGE),
                 ('@COMPLY@', COMPLY_PAGE), ('@ARRANGE@', ARRANGE_PAGE), ('@PANELS@', PANELS_M), ('@ZOOM@', ZOOM), ('@TDATA@', seg('tourDataS', 'tg')), ('@TTEXT@', seg('tTextS', 'tt'))):
    assert MARKUP.count(tok) == 1, tok
    MARKUP = MARKUP.replace(tok, val)
assert '@' not in MARKUP.replace('&#64;', ''), 'a token was left: ' + MARKUP[MARKUP.index('@') - 40:MARKUP.index('@') + 40]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "workflow": {"editor": "enum", "options": ["infer", "quick", "full", "prepro"], "default": "full"},
         "reference": {"editor": "enum", "options": ["none", "bank"], "default": "bank"},
         "page": {"editor": "enum", "options": ["none", "meta", "state", "settings", "comply", "arrange", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": list(PANELS['presets']['bench'].keys()), "default": PANELS['default']['bench']},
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
print('written', out, len(HTML), 'bytes; texts: %d ids from texts/explain.json, the rest (%d) from the stub' % (n_texts, len(db['params']) - n_texts))
