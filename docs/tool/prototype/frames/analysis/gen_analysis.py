"""Generates project/Analysis.dc.html: the DATA-ANALYSIS layout, a working screen of the D-218 shell (top bar of one
row, a rail of four pages opening a side sheet, panels in eight zones, a status bar of one row), on the recording
an_build.py made with the real SpikeInterface and the package's detection.
Inlined into the component: an_core.js (with an_data.json), an_draw.js, shared/logo_spinner.js, shared/explain_rt.js
with texts/explain.json (each id falling back to shared/explain_stub.json), shared/names.json, shared/palettes.json,
shared/panels.json, shared/tour_rt.js with tours/analysis.tours.json.  Usage: python3 gen_analysis.py [out_dir]"""
import json
import os
import sys

HERE = '/home/claude/work/proto/analysis/'
PROTO = '/home/claude/work/proto/'
SHARED = PROTO + 'shared/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
final_p = PROTO + 'texts/explain.json'
final = json.load(open(final_p, encoding='utf8')) if os.path.isfile(final_p) else {'params': {}, 'names': stub.get('names', {})}
DB = {'names': final.get('names') or stub.get('names', {}), 'params': dict(stub.get('params', {}))}
DB['params'].update(final.get('params', {}))
fallback = sorted(k for k in DB['params'] if k not in final.get('params', {}))
PALS = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
PANELS = json.load(open(SHARED + 'panels.json', encoding='utf8'))
DATA = json.load(open(HERE + 'an_data.json', encoding='utf8'))
logic = read(HERE + 'an_logic.js')
parts = (('/*CORE*/', body(read(HERE + 'an_core.js'), 'function analysisCore(')),
         ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
         ('/*DRAW*/', body(read(HERE + 'an_draw.js'), 'function analysisDraw(')),
         ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
         ('/*EXPLAIN_DB*/', json.dumps(DB, ensure_ascii=False, separators=(',', ':'))),
         ('/*NAMES*/', json.dumps(json.load(open(SHARED + 'names.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))),
         ('/*PALS*/', json.dumps(PALS, separators=(',', ':'))),
         ('/*PANELS*/', json.dumps(PANELS, separators=(',', ':'))),
         ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')),
         ('/*TOURS*/', json.dumps(json.load(open(PROTO + 'tours/analysis.tours.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))))
DJ = json.dumps(DATA, separators=(',', ':'))
for tok, val in parts + (('/*DATA*/', DJ),):
    assert '{{' not in val and '</script' not in val, tok
for tok, val in parts:
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
assert logic.count('/*DATA*/') == 2
logic = logic.replace('/*DATA*/', DJ)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

# every token of every palette as a CSS variable (shared/palettes.json)
def pal_css(k, v):
    t = {'ground': v['ground'], 'surface': v['surface'], 'line': v['line'], 'ink': v['ink'], 'muted': v['muted'], 'accent': v['accent'], 'on-accent': v['on'],
         'flag': v['flag'], 'glass': v['glass'], 'hair': v['hair'], 'hair2': v['hair2'], 'sel': v['sel'], 'shadow': v['shadow'], 'accent2': v['accent2'],
         'accent3': v['accent3'], 'ok': v['ok']}
    for r in ('seq1', 'seq2', 'seq3'):
        for i, c in enumerate(v[r]):
            t['%s-%d' % (r, i + 1)] = c
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % (a, b) for a, b in t.items()))


PAL_CSS = '\n'.join(pal_css(k, PALS['palettes'][k]) for k in PALS['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = """body{margin:0}
@PALS@
sc-if,sc-for{display:contents}
.an{position:relative;height:100vh;min-height:620px;background:var(--ground);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:13px;-webkit-font-smoothing:antialiased;display:flex;flex-direction:column;overflow:hidden}
.top{display:flex;align-items:center;gap:10px;height:48px;padding:0 12px;border-bottom:1px solid var(--line);flex:none;white-space:nowrap;overflow-x:auto}
.brand{font-size:14px;font-weight:600;letter-spacing:.01em;margin-right:4px}
.grow{flex:1}
.grp{display:flex;gap:3px;align-items:center}
.ch{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;font-size:12px;padding:0 10px;min-height:38px;min-width:38px;border-radius:19px;cursor:pointer;text-decoration:none;box-sizing:border-box}
.ch:hover{border-color:var(--accent)}
.ch.q{border-color:transparent;color:var(--muted)}
.sw{display:inline-flex;align-items:center;gap:8px;background:none;border:0;color:var(--ink);font:inherit;font-size:12px;min-height:38px;cursor:pointer;padding:0 4px}
.sw-t{position:relative;width:36px;height:20px;border-radius:10px}
.sw-k{position:absolute;top:2px;width:16px;height:16px;border-radius:50%;background:var(--surface)}
.dot{width:38px;height:38px;border-radius:50%;border:1px solid var(--line);cursor:pointer;display:grid;place-items:center;padding:0}
.dot>span{width:12px;height:12px;border-radius:50%}
.body{flex:1;display:grid;min-height:0}
.rail{display:flex;flex-direction:column;gap:4px;align-items:center;padding:8px 0;border-right:1px solid var(--line);background:var(--surface)}
.rb{width:38px;height:38px;border-radius:10px;border:1px solid transparent;color:var(--ink);cursor:pointer;display:grid;place-items:center;padding:0}
.rb[aria-pressed=true]{border-color:var(--accent)}
.sheet{border-right:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column;min-height:0;min-width:0}
.sh-t{display:flex;align-items:center;gap:8px;height:44px;padding:0 10px 0 14px;border-bottom:1px solid var(--hair2);flex:none}
.sh-b{flex:1;overflow-y:auto;padding:6px 14px 18px}
.gh{display:flex;align-items:center;gap:6px;margin:14px 0 4px;font-size:12px;font-weight:600;color:var(--muted)}
.gh>span:first-child{flex:1}
.row{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:30px}
.row>.lab{flex:1;min-width:0}
.v{font-family:@MONO@;font-size:12px;color:var(--ink)}
.m{font-family:@MONO@;font-size:11px;color:var(--muted)}
.tag{font-size:10.5px;color:var(--muted);border:1px solid var(--line);border-radius:9px;padding:1px 7px;white-space:nowrap}
.tag.f{color:var(--flag);border-color:var(--flag)}
.note{margin:4px 0 6px;font-size:12px;line-height:1.45;color:var(--muted)}
.num{width:84px;min-height:30px;box-sizing:border-box;border:1px solid var(--line);border-radius:8px;background:transparent;color:var(--ink);font-family:@MONO@;font-size:12px;padding:0 6px}
.txt{width:100%;min-height:34px;box-sizing:border-box;border:1px solid var(--line);border-radius:8px;background:transparent;color:var(--ink);font:inherit;padding:0 10px}
.rng{width:100%;margin:2px 0;accent-color:var(--accent);min-height:30px}
.ib{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 13px Georgia,serif;cursor:pointer;padding:0}
.ib[aria-pressed=true]{border-color:var(--accent);background:var(--sel)}
.kv{display:grid;grid-template-columns:minmax(120px,40%) 1fr;gap:2px 10px;font-family:@MONO@;font-size:11px;margin:0}
.kv>dt{color:var(--muted);word-break:break-all}.kv>dd{margin:0;word-break:break-all}
.tbl{width:100%;border-collapse:collapse;font-size:11px;font-family:@MONO@}
.tbl th{font-weight:600;color:var(--muted);text-align:left;padding:2px 4px;border-bottom:1px solid var(--line);font-family:Inter,system-ui,sans-serif}
.tbl td{padding:2px 4px;border-bottom:1px solid var(--hair)}
.tw{max-height:260px;overflow:auto}
pre.js{font-family:@MONO@;font-size:11px;white-space:pre-wrap;word-break:break-all;margin:4px 0;padding:8px;border:1px solid var(--hair2);border-radius:8px}
.centre{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:8px;padding:8px;min-height:0;min-width:0}
.pnl{position:relative;display:flex;flex-direction:column;min-height:0;min-width:0;border:1px solid var(--line);border-radius:10px;background:var(--surface);overflow:hidden}
.ph{display:flex;align-items:center;gap:6px;height:38px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);flex:none}
.pt{font-size:12.5px;font-weight:600}
.pv{font-size:10.5px;color:var(--muted)}
.pm{width:16px;height:16px;flex:none}
.hb{width:38px;height:38px;border-radius:50%;border:0;background:transparent;color:var(--ink);cursor:pointer;padding:0;display:grid;place-items:center}
.hb[aria-pressed=true],.hb[aria-expanded=true]{background:var(--sel)}
.pb{position:relative;flex:1;min-height:0}
.pb.s{overflow:auto;padding:6px 10px}
.cv{position:absolute;inset:0;width:100%;height:100%;display:block;outline:none;touch-action:none}
.cv:focus-visible{outline:2px solid var(--accent);outline-offset:-3px}
.foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:2px 10px 4px;font-size:11px;color:var(--muted);flex:none}
.scale{width:96px;height:8px;border-radius:4px}
.pop{position:absolute;z-index:4;top:40px;right:6px;width:300px;max-width:calc(100% - 12px);max-height:calc(100% - 48px);overflow-y:auto;padding:6px 12px 12px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:10px;box-shadow:var(--shadow)}
.tip{position:absolute;z-index:3;pointer-events:none;padding:3px 7px;font-size:11px;border-radius:6px;background:var(--surface);border:1px solid var(--hair2);color:var(--ink);white-space:nowrap}
.leg{display:inline-flex;align-items:center;gap:4px}
.status{display:flex;align-items:center;gap:10px;height:34px;padding:0 12px;border-top:1px solid var(--line);flex:none;font-size:11.5px;white-space:nowrap;overflow-x:auto}
.sc{border:1px solid var(--hair2);background:transparent;color:var(--muted);font:inherit;font-size:11px;border-radius:12px;padding:0 9px;min-height:26px;cursor:pointer}
.zg{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin:4px 0}
.zc{position:relative;min-height:52px;border:1px solid var(--line);border-radius:8px;background:transparent;color:var(--ink);font:inherit;font-size:11px;cursor:pointer;padding:4px}
.zx{position:absolute;top:0;right:0;width:24px;height:24px;border:0;background:transparent;color:var(--muted);cursor:pointer;padding:0}
.barx{flex:none;max-height:34vh;overflow-y:auto;padding:0 16px 8px;border-top:1px solid var(--line);background:var(--surface)}
.xcard{margin-top:12px;border-top:1px solid var(--hair2);padding-top:6px}
.xl{margin:8px 0 2px;font-size:11px;font-weight:600;color:var(--muted)}
.xp{margin:0;font-size:12.5px;line-height:1.5}
.menu{position:absolute;z-index:6;top:46px;width:300px;max-height:70vh;overflow-y:auto;padding:10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:12px;box-shadow:var(--shadow)}
.titem{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:0;border-radius:10px;padding:8px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;background:transparent}
.titem:hover{background:var(--sel)}
.rn{font-weight:600}.rm{font-size:11.5px;color:var(--muted)}
.ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:10px}
.coach{position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--hair2);border-radius:12px;box-shadow:var(--shadow)}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media (max-width:1100px){.an{height:auto;overflow:visible}.body{display:flex !important;flex-direction:column}.rail{flex-direction:row;border-right:0;border-bottom:1px solid var(--line);justify-content:center}
.sheet{border-right:0;border-bottom:1px solid var(--line);max-height:70vh}.centre{display:flex;flex-direction:column}.pnl{min-height:300px}}
@media (prefers-reduced-motion:reduce){*{transition:none !important;animation:none !important}}""".replace('@PALS@', PAL_CSS).replace('@MONO@', MONO)


def seg(lst, var='g'):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>' % (lst, var, var, var, var, var, var, var))


def ib(v):
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="ib" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def chips(lst, var='q', tour=None, aria=''):
    t = ' data-tour="%s"' % tour if tour else ''
    return ('<div class="grp" role="group" aria-label="%s"%s><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
            '<button type="button" class="ch" aria-pressed="{{ %s.on }}" aria-disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}; opacity: {{ %s.op }}">{{ %s.label }}</button></sc-for></div>'
            % (aria, t, lst, var, var, var, var, var, var, var, var, var))


def expl(hole):
    return '<sc-if value="{{ explOn }}" hint-placeholder-val="{{ false }}"><p class="note">{{ %s }}</p></sc-if>' % hole


def iff(cond, html, hint='false'):
    return '<sc-if value="{{ %s }}" hint-placeholder-val="{{ %s }}">%s</sc-if>' % (cond, hint, html)


def xcard(x):
    return ('<section class="xcard" aria-live="polite"><div class="row"><strong>%s</strong>%s<button type="button" class="ch" onClick="{{ xClose }}">Close</button></div>'
            '<sc-for list="{{ %s.sections }}" as="x" hint-placeholder-count="3"><p class="xl">{{ x.label }}</p><p class="xp">%s</p></sc-for></section>'
            % (seg(x + '.nameS'), iff(x + '.hasUnit', '<span class="m">unit: {{ %s.unit }}</span>' % x), x, seg('x.textS')))


def row(label, value, info, extra=''):
    return '<div class="row"><span class="lab">%s</span>%s<span class="v">%s</span>%s</div>' % (label, extra, value, ib(info) if info else '')


# ---------------------------------------------------------------- the top bar
TOP = ('<header class="top" data-tour="top"><span class="brand">Data analysis</span>'
       + chips('modeChips', tour='analyses', aria='Analysis') + ib('modeInfo')
       + '<button type="button" class="ch q" data-tour="workflow" aria-expanded="{{ wfOpen }}" onClick="{{ toggleWf }}">{{ wfLabel }} ▾</button>'
       + '<a class="ch" data-tour="link" href="PrepBench.dc.html" title="{{ linkHover }}" aria-label="{{ linkHover }}">Preprocessing workbench</a>'
       + '<div class="grow"></div>' + chips('layerChips', tour='layers', aria='Layer of use')
       + '<button type="button" class="sw" data-tour="explain-switch" role="switch" aria-checked="{{ explOn }}" onClick="{{ toggleExpl }}"><span class="sw-t" style="background: {{ explTrack }}"><span class="sw-k" style="left: {{ explKnob }}"></span></span><span>{{ explLabel }}</span></button>'
       + '<button type="button" class="ch" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>'
       + '<div class="grp" role="group" aria-label="Palette" data-tour="palettes"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for></div>'
       + '</header>')
WFMENU = iff('wfOpen', '<div class="menu" role="dialog" aria-label="Workflow" data-tour="workflow-list" style="left: 330px"><div class="gh"><span>Workflow</span>' + ib('wfInfo') + '</div>'
             + '<sc-for list="{{ wfItems }}" as="q" hint-placeholder-count="5"><button type="button" class="titem" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="grid-template-columns: 1fr; background: {{ q.bg }}; color: {{ q.fg }}">{{ q.label }}</button></sc-for>'
             + expl('wfNote') + '</div>')

# ---------------------------------------------------------------- the rail
def rbtn(p):
    return ('<button type="button" class="rb" data-tour="rail-%s" aria-label="{{ rail.%s.label }}" title="{{ rail.%s.label }}" aria-pressed="{{ rail.%s.on }}" onClick="{{ rail.%s.go }}" style="background: {{ rail.%s.bg }}">'
            '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ rail.%s.path }}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg></button>' % ((p,) * 7))


RAIL = ('<nav class="rail" aria-label="Pages" data-tour="rail">' + ''.join(rbtn(p) for p in ('meta', 'state', 'settings', 'arrange'))
        + '<span class="grow"></span><button type="button" class="rb" data-tour="tutorials" aria-label="{{ rail.tours.label }}" title="{{ rail.tours.label }}" aria-pressed="{{ rail.tours.on }}" onClick="{{ rail.tours.go }}" style="background: {{ rail.tours.bg }}">'
          '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ rail.tours.path }}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg></button></nav>')

# ---------------------------------------------------------------- the pages
META = ('<div data-tour="page-meta"><input class="txt" type="search" data-tour="meta-filter" placeholder="Filter the keys" aria-label="Filter the keys" value="{{ metaQ }}" onChange="{{ setMetaQ }}">'
        '<p class="m">{{ metaVersion }}</p>' + iff('metaNone', '<p class="m">no key matches</p>')
        + '<sc-for list="{{ metaGroups }}" as="g" hint-placeholder-count="5"><div class="gh"><span>{{ g.title }}</span>' + ib('g.info') + '</div>'
        + iff('g.hasRows', '<dl class="kv"><sc-for list="{{ g.rows }}" as="r" hint-placeholder-count="6"><dt>{{ r.k }}</dt><dd>{{ r.v }}</dd></sc-for></dl>', 'true')
        + iff('g.hasTable', '<div class="tw"><table class="tbl"><thead><tr><sc-for list="{{ g.table.head }}" as="h" hint-placeholder-count="4"><th>{{ h.label }}</th></sc-for></tr></thead>'
              '<tbody><sc-for list="{{ g.table.rows }}" as="t" hint-placeholder-count="4"><tr><sc-for list="{{ t.cells }}" as="c" hint-placeholder-count="4"><td>{{ c.v }}</td></sc-for></tr></sc-for></tbody></table></div>')
        + '</sc-for></div>')
STATE = ('<div data-tour="page-state"><div class="gh"><span>In the recording object</span>' + ib('chainInfo') + ib('filtInfo') + '</div>'
         '<p class="m">input: {{ chainInput }}</p><p class="m">band-pass {{ bandText }}</p>'
         '<sc-for list="{{ chain }}" as="c" hint-placeholder-count="2"><div class="row"><span class="lab"><span class="v">{{ c.n }}. {{ c.cls }}</span></span>'
         + iff('c.hasTag', '<span class="tag">{{ c.tag }}</span>') + '<span class="m">{{ c.filt }}</span>' + ib('c.info') + '</div>'
         '<dl class="kv"><sc-for list="{{ c.kw }}" as="r" hint-placeholder-count="4"><dt>{{ r.k }}</dt><dd>{{ r.v }}</dd></sc-for></dl></sc-for>'
         + iff('isExpert', '<div data-tour="state-list"><div class="gh"><span>The list form</span><span class="tag">{{ pipeNote }}</span></div><pre class="js">{{ pipeJson }}</pre></div>')
         + '<div class="gh" data-tour="state-steps"><span>The tool’s steps</span></div>'
         '<table class="tbl"><thead><tr><th>Step</th><th>What</th><th>Where</th><th>Saved</th><th></th></tr></thead><tbody><sc-for list="{{ stepsRows }}" as="r" hint-placeholder-count="6">'
         '<tr><td>{{ r.step }}</td><td>{{ r.what }}</td><td>{{ r.where }}</td><td>{{ r.saved }}</td><td>' + ib('r.info') + '</td></tr></sc-for></tbody></table></div>')
BURSTS_SET = ('<div data-tour="set-bursts"><div class="gh"><span>Bursts</span>' + iff('isExpert', '<span class="tag">{{ notInPackage }}</span>') + '</div>'
              '<sc-for list="{{ burstSet }}" as="b" hint-placeholder-count="5"><div class="row"><span class="lab">{{ b.label }}' + iff('isExpert', ' <span class="m">{{ b.sym }}</span>') + '</span>'
              + iff('thEdit', '<input class="num" type="number" min="0" step="{{ b.step }}" value="{{ b.value }}" onChange="{{ b.set }}" aria-label="{{ b.label }}, {{ b.unit }}">', 'true')
              + iff('thRo', '<span class="v">{{ b.text }}</span>') + '<span class="m">{{ b.unit }}</span>' + ib('b.info') + '</div></sc-for>'
              + iff('thBad', '<p class="m" style="color: var(--flag)" role="alert">{{ thProblems }}</p>')
              + iff('thEdit', '<button type="button" class="ch" aria-pressed="{{ thIsDefault }}" onClick="{{ resetTh }}">Defaults</button>') + '</div>')
SETTINGS = ('<div data-tour="page-settings"><div data-tour="set-data"><div class="gh"><span>Data</span><span class="tag">prototype</span>' + ib('srcInfo') + '</div>'
            + chips('sourceChips', aria='Data source') + iff('isSynth', '<p class="m">{{ synthLabel }}</p>' + expl('synthNote'))
            + row('Recording', '{{ recName }}', 'recInfo') + '<div class="row"><span class="lab m">{{ recFile }}</span><span class="m">{{ recDur }}</span></div>'
            + iff('isExpert', '<div class="row"><span class="lab">Saved results</span><span class="tag">{{ cacheTag }}</span><span class="m">{{ cachePath }}</span>' + ib('cacheInfo') + '</div>') + '</div>'
            '<div data-tour="set-span"><div class="gh"><span>Span</span>' + ib('spanInfo') + '</div><div class="row"><span class="v">{{ spanText }}</span></div>'
            '<input class="rng" type="range" min="0" max="{{ spanMax }}" step="0.1" value="{{ t0 }}" onChange="{{ setT0 }}" aria-label="Start of the span, s">'
            '<input class="rng" type="range" min="0" max="{{ spanMax }}" step="0.1" value="{{ t1 }}" onChange="{{ setT1 }}" aria-label="End of the span, s">'
            '<button type="button" class="ch" aria-pressed="{{ spanIsWhole }}" onClick="{{ spanWhole }}">Whole recording</button></div>'
            + BURSTS_SET
            + iff('isStd', '<div data-tour="set-isi"><div class="gh"><span>ISI view</span>' + iff('isExpert', '<span class="tag">library: whole train · span: the tool’s</span>') + '</div>'
                  '<div class="row"><span class="lab">Window' + iff('isExpert', ' <span class="m">{{ libW }}</span>') + '</span><input class="num" type="number" min="1" step="10" value="{{ isiW }}" onChange="{{ setIsiW }}" aria-label="ISI window, ms"><span class="m">ms</span>' + ib('isiWSInfo') + '</div>'
                  '<div class="row"><span class="lab">Bin' + iff('isExpert', ' <span class="m">{{ libB }}</span>') + '</span><input class="num" type="number" min="0.1" step="0.5" value="{{ isiB }}" onChange="{{ setIsiB }}" aria-label="ISI bin, ms"><span class="m">ms</span>' + ib('isiBSInfo') + '</div></div>'
                  '<div data-tour="set-raster"><div class="gh"><span>Raster</span></div>'
                  '<div class="row"><span class="lab">Order' + iff('isExpert', ' <span class="m">{{ libOrder }}</span>') + '</span>' + ib('orderInfoS') + '</div>' + chips('orderChips', aria='Raster order')
                  + iff('isExpert', '<p class="m">library: y alone · row, column: the tool’s</p><p class="m">{{ orderSame }}</p>')
                  + '<div class="row"><span class="lab">Electrodes' + iff('isExpert', ' <span class="m">{{ libSel }}</span>') + '</span>' + ib('rselInfoS') + '</div>' + chips('rselChips', aria='Raster electrodes')
                  + iff('isExpert', '<p class="m">{{ libRange }}: axis limits only</p>') + '</div>')
            + iff('isExpert', '<div data-tour="set-thresholds"><div class="gh"><span>Thresholds</span><span class="tag">{{ workbenchThr }}</span></div>'
                  + row('Lower', '{{ thetaText }}', 'thetaInfoS') + row('Upper', '{{ maxText }}', 'maxInfoS', '<span class="tag">proposed</span>') + '</div>')
            + '</div>')
ARRANGE = ('<div data-tour="page-arrange"><div class="gh"><span>Zones</span><span class="tag">{{ keptTag }}</span>' + ib('arrInfo') + '</div><p class="m">{{ azoneText }}</p>'
           '<div class="zg" data-tour="zones"><sc-for list="{{ zoneCells }}" as="z" hint-placeholder-count="8"><div style="position: relative"><button type="button" class="zc" aria-label="{{ z.name }}" aria-pressed="{{ z.on }}" onClick="{{ z.pick }}" style="background: {{ z.bg }}; width: 100%">{{ z.label }}</button>'
           + iff('z.has', '<button type="button" class="zx" aria-label="{{ z.aria }}" onClick="{{ z.clear }}">×</button>') + '</div></sc-for></div>'
           '<div class="gh"><span>Panels</span></div><div data-tour="panel-list">' + chips('panelList', aria='Panels') + '</div>'
           '<div class="gh"><span>Presets</span>' + ib('presetInfo') + '</div><div data-tour="presets">' + chips('presetChips', aria='Presets')
           + '<button type="button" class="ch" onClick="{{ resetArr }}">Reset</button></div>'
           + iff('isExpert', '<div data-tour="arrange-json"><div class="gh"><span>As saved</span></div><pre class="js">{{ arrJson }}</pre></div>') + '</div>')
TOURSP = ('<div data-tour="page-tours"><p class="note">' + seg('tourDataS') + '</p>'
          '<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="6"><button type="button" class="titem" onClick="{{ t.start }}"><span class="v">{{ t.minutes }}</span><span class="rn">{{ t.title }}</span><span></span><span class="rm">{{ t.about }} · {{ t.steps }}</span></button></sc-for>'
          '<div class="gh" data-tour="tours-links"><span>Other screens</span></div><div class="grp"><a class="ch" href="Preprocess.dc.html">How preprocessing works</a><a class="ch" href="Main.dc.html">Viewer</a></div></div>')
SHEET = iff('sheetOn', '<aside class="sheet" data-tour="sheet" aria-label="{{ pageTitle }}"><div class="sh-t"><strong style="flex: 1">{{ pageTitle }}</strong>'
            '<button type="button" class="hb" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closePage }}">×</button></div><div class="sh-b">'
            + iff('isMeta', META) + iff('isState', STATE) + iff('isSettings', SETTINGS) + iff('isArrange', ARRANGE) + iff('isTours', TOURSP)
            + iff('hasSheetX', xcard('sheetX')) + '</div></aside>')

# ---------------------------------------------------------------- the panels
def panel(p, inner, more, canvas=None, scroll=False):
    q = 'pn.' + p
    cv = ('<canvas class="cv" ref="{{ setCv.%s }}" tabindex="0" role="img" aria-label="{{ %s }}"></canvas>' % (p, canvas)) if canvas else ''
    return iff(q + '.on', ('<section class="pnl" data-tour="p-%s" aria-label="{{ %s.title }}" style="grid-column: {{ %s.col }}; grid-row: {{ %s.row }}">'
        '<div class="ph"><span class="pt">{{ %s.title }}</span><span class="pv" title="{{ %s.provTitle }}">{{ %s.prov }}</span><canvas class="pm" ref="{{ %s.setMark }}" aria-hidden="true"></canvas><span class="grow"></span>'
        '<button type="button" class="hb" data-tour="more-%s" aria-label="Options of the panel" aria-expanded="{{ %s.moreOn }}" onClick="{{ %s.more }}">⋯</button>'
        '<button type="button" class="hb" data-tour="expand-%s" aria-label="{{ %s.expandLabel }}" aria-pressed="{{ %s.expanded }}" onClick="{{ %s.expand }}"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ %s.expandIcon }}" fill="none" stroke="currentColor" stroke-width="1.4"></path></svg></button></div>'
        '<div class="pb%s">%s%s%s</div>'
        '%s'
        '<sc-if value="{{ %s.moreOn }}" hint-placeholder-val="{{ false }}"><div class="pop" data-tour="pop-%s" role="dialog" aria-label="Options">%s'
        '<div class="row"><span class="lab m" title="{{ %s.provTitle }}">{{ %s.prov }}</span><button type="button" class="ch" onClick="{{ %s.recompute }}">Recompute</button></div>'
        '<sc-if value="{{ %s.hasX }}" hint-placeholder-val="{{ false }}">%s</sc-if></div></sc-if></section>')
        % (p, q, q, q, q, q, q, q, p, q, q, p, q, q, q, q, ' s' if scroll else '', cv,
           inner, iff(q + '.hasHover', '<div class="tip" role="status" style="left: {{ %s.hoverX }}px; top: {{ %s.hoverY }}px">{{ %s.hoverText }}</div>' % (q, q, q)),
           '', q, p, more, q, q, q, q, xcard(q + '.x')))


LEG = '<div class="foot" data-tour="probe-legend"><sc-for list="{{ legend }}" as="l" hint-placeholder-count="3"><span class="leg"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="{{ l.svg }}" fill="{{ l.fill }}" stroke="{{ l.col }}" stroke-width="1.4" stroke-dasharray="{{ l.dash }}"></path></svg>{{ l.label }} <span class="v">{{ l.count }}</span></span></sc-for></div>'
P_PROBE = panel('probe', '', ('<div class="gh"><span>Selection</span><span class="m">{{ selCount }}</span></div><div class="grp"><button type="button" class="ch" onClick="{{ selAll }}">All</button><button type="button" class="ch" onClick="{{ selNone }}">None</button><button type="button" class="ch" onClick="{{ selInvert }}">Invert</button></div>'
    '<div class="gh"><span>Exclusion</span>' + ib('exclInfo') + '</div><div class="grp"><button type="button" class="ch" aria-disabled="{{ excludeDis }}" onClick="{{ exclude }}">Exclude selected</button><button type="button" class="ch" onClick="{{ include }}">Include selected</button></div>'
    '<div class="row"><span class="m">{{ exclCount }}</span><button type="button" class="ch" onClick="{{ includeAll }}">Include all</button></div>'
    '<div class="gh"><span>Shown</span></div>' + chips('idsChips', aria='Electrode ids')
    + '<div class="gh"><span>View</span></div><div class="grp"><button type="button" class="ch" aria-label="Zoom the probe in" aria-disabled="{{ pZoomMaxOn }}" onClick="{{ pZoomIn }}">+</button><button type="button" class="ch" aria-label="Zoom the probe out" aria-disabled="{{ pFitOn }}" onClick="{{ pZoomOut }}">−</button><button type="button" class="ch" aria-pressed="{{ pFitOn }}" onClick="{{ pFit }}">Fit</button><span class="v">{{ pZoomText }}</span></div>'
    + iff('isExpert', '<div class="gh"><span>The workbench’s thresholds</span></div>' + row('Lower', '{{ thetaText }}', 'thetaInfo') + row('Upper', '{{ maxText }}', 'maxInfo', '<span class="tag">proposed</span>')
          + row('Grid width', '{{ gridText }}', 'gridInfo') + row('Pitch', '{{ pitchText }}', 'pitchInfo'))), canvas='probeAria')
# the probe's legend sits under its canvas, inside the panel
P_PROBE = P_PROBE.replace('<div class="pb"><canvas class="cv" ref="{{ setCv.probe }}"', '<div class="pb"><canvas class="cv" ref="{{ setCv.probe }}"', 1)
P_PROBE = P_PROBE.replace('</div><sc-if value="{{ pn.probe.moreOn }}"', '</div>' + LEG + '<sc-if value="{{ pn.probe.moreOn }}"', 1)
MAPFOOT = ('<div class="foot" data-tour="map-scale"><span>{{ statName }}</span><span class="m">{{ scaleLo }}</span><span class="scale" style="background: {{ scaleBg }}"></span><span class="m">{{ scaleHi }}</span><span class="m">{{ scaleUnit }}</span>'
           '<span class="tag">{{ scaleFixed }}</span><span class="m">{{ holesText }}</span></div>')
P_MAP = panel('map', '', ('<div class="gh"><span>Statistic</span>' + ib('statInfo') + '</div><div class="grp" role="group" aria-label="Statistic" style="flex-wrap: wrap"><sc-for list="{{ statList }}" as="q" hint-placeholder-count="4"><button type="button" class="ch" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="background: {{ q.bg }}; color: {{ q.fg }}; border-color: {{ q.bd }}">{{ q.label }}</button></sc-for></div>'
    + iff('hasProp', '<sc-for list="{{ propStats }}" as="q" hint-placeholder-count="2"><div class="row"><span class="lab" style="color: var(--muted)">{{ q.label }}</span><span class="tag">{{ q.tag }}</span>' + ib('q.info') + '</div></sc-for>')
    + iff('isExpert', '<p class="m">mean ISI, bursts: defined, not yet in package</p>')
    + '<div class="gh"><span>Mode</span>' + ib('modeInfoMap') + '</div>' + chips('mapModes', aria='Map mode') + '<p class="m">bilinear on the grid</p>' + iff('isExpert', '<p class="m">SpikeInterface’s activity map triangulates instead</p>')
    + iff('isStd', '<div class="gh"><span>Smoothing</span>' + ib('smoothInfo') + '</div>' + chips('smoothChips', aria='Smoothing')
          + '<div class="gh"><span>Colour range</span>' + ib('rangeInfo') + '</div>' + chips('rangeChips', aria='Colour range')
          + iff('isFixed', '<div class="row"><span class="lab">from</span><input class="num" type="number" value="{{ mapLo }}" onChange="{{ setMapLo }}" aria-label="Lowest value of the colour range"><span class="lab">to</span><input class="num" type="number" value="{{ mapHi }}" onChange="{{ setMapHi }}" aria-label="Highest value of the colour range"></div>'))), canvas='mapAria')
P_MAP = P_MAP.replace('</div><sc-if value="{{ pn.map.moreOn }}"', '</div>' + MAPFOOT + '<sc-if value="{{ pn.map.moreOn }}"', 1)
WELLFOOT = '<div class="foot" data-tour="well-line"><span>{{ statName }}</span><span class="m">{{ wellLine }}</span><span class="m">{{ wellCount }}</span>' + ib('pn.well.info') + '</div>'
P_WELL = panel('well', '', ('<div class="gh"><span>Statistic</span>' + ib('wellStatInfo') + '</div><div class="grp" style="flex-wrap: wrap"><sc-for list="{{ wellStats }}" as="q" hint-placeholder-count="4"><button type="button" class="ch" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="background: {{ q.bg }}; color: {{ q.fg }}; border-color: {{ q.bd }}">{{ q.label }}</button></sc-for></div>'
    '<div class="row"><span class="lab">Median, quartiles, count</span>' + ib('wellInfo') + '</div>'), canvas='timeAria')
P_WELL = P_WELL.replace('</div><sc-if value="{{ pn.well.moreOn }}"', '</div>' + WELLFOOT.replace(ib('pn.well.info'), '') + '<sc-if value="{{ pn.well.moreOn }}"', 1)
P_WELL = P_WELL.replace('aria-label="{{ timeAria }}"', 'aria-label="The distribution over the analysed electrodes"')
TIMEMORE = ('<div class="gh"><span>Time view</span>' + iff('isExpert', '<span class="m">{{ libRange }}</span>') + '</div><div class="grp"><button type="button" class="ch" aria-label="Pan back" onClick="{{ scrollL }}">‹</button><button type="button" class="ch" aria-label="Pan on" onClick="{{ scrollR }}">›</button>'
            '<button type="button" class="ch" aria-label="Zoom in" aria-disabled="{{ tMinOn }}" onClick="{{ zoomIn }}">+</button><button type="button" class="ch" aria-label="Zoom out" aria-disabled="{{ tFitOn }}" onClick="{{ zoomOut }}">−</button><button type="button" class="ch" aria-pressed="{{ tFitOn }}" onClick="{{ fitT }}">Fit</button></div><p class="m">{{ winText }}</p>')
P_TRAIN = panel('train', '', ('<div class="gh"><span>Electrode</span><span class="v">{{ trainTitle }}</span></div><div class="grp"><button type="button" class="ch" aria-label="The previous analysed electrode" onClick="{{ trainPrev }}">‹</button><button type="button" class="ch" aria-label="The next analysed electrode" onClick="{{ trainNext }}">›</button><span class="m">{{ trainStats }}</span></div>'
    '<div class="gh"><span>Bursts</span>' + iff('isExpert', '<span class="tag">{{ notInPackage }}</span>') + '</div>' + chips('trainBChips', aria='Bursts on the train') + TIMEMORE), canvas='timeAria')
P_RASTER = panel('raster', '', ('<div class="gh"><span>Order</span>' + iff('isExpert', '<span class="m">{{ libOrder }}</span>') + ib('orderInfo') + '</div>' + chips('orderChips', aria='Raster order')
    + iff('isExpert', '<p class="m">library: y alone · row, column: the tool’s</p>')
    + '<div class="gh"><span>Electrodes</span>' + iff('isExpert', '<span class="m">{{ libSel }}</span>') + ib('rselInfo') + '</div>' + chips('rselChips', aria='Raster electrodes') + '<p class="m">{{ rasterCount }}</p>'
    + '<div class="gh"><span>Bursts</span></div>' + chips('rasterBChips', aria='Bursts on the raster') + TIMEMORE + iff('isExpert', '<p class="m">{{ libRange }}: axis limits only</p>')), canvas='rasterAria')
P_TRACE = panel('trace', '', ('<div class="gh"><span>Pooled over</span><span class="m">{{ traceOf }}</span></div><p class="m">{{ traceUnit }}</p>'
    + row('Bin width', '{{ traceDt }}', 'wInfo') + row('Smoothing width', '{{ traceSigma }}', 'gInfo') + TIMEMORE), canvas='timeAria')
P_ISI = panel('isi', '', ('<div class="gh"><span>Of</span><span class="m">{{ isiOf }}</span></div>'
    '<div class="row"><span class="lab">Window' + iff('isExpert', ' <span class="m">{{ libW }}</span>') + '</span><input class="num" type="number" min="1" step="10" value="{{ isiW }}" onChange="{{ setIsiW }}" aria-label="ISI window, ms"><span class="m">ms</span>' + ib('isiWInfo') + '</div>'
    '<div class="row"><span class="lab">Bin' + iff('isExpert', ' <span class="m">{{ libB }}</span>') + '</span><input class="num" type="number" min="0.1" step="0.5" value="{{ isiB }}" onChange="{{ setIsiB }}" aria-label="ISI bin, ms"><span class="m">ms</span>' + ib('isiBInfo') + '</div>'
    + iff('isExpert', '<p class="m">library: whole train · span: the tool’s</p>')), canvas='timeAria')
P_ISI = P_ISI.replace('aria-label="{{ timeAria }}"', 'aria-label="The ISI distribution, one row per electrode"')
P_BURSTS = panel('bursts', ('<p class="m" data-tour="bursts-count">{{ burstCount }}' + iff('isExpert', ' · <span>{{ notInPackage }}</span>') + '</p>'
    + iff('isList', '<table class="tbl" data-tour="bursts-list"><thead><tr><th>Electrode</th><th>Start, s</th><th>Duration, s' + ib('durInfo') + '</th><th>Spikes' + ib('sizeInfo') + '</th></tr></thead><tbody>'
          '<sc-for list="{{ burstRows }}" as="b" hint-placeholder-count="4"><tr onClick="{{ b.go }}" style="cursor: pointer"><td>{{ b.e }}</td><td>{{ b.start }}</td><td>{{ b.dur }}</td><td>{{ b.size }}</td></tr></sc-for></tbody></table>'
          + iff('burstMore', '<p class="m">{{ burstMoreText }}</p>') + iff('burstNone', '<p class="m">no burst</p>') + iff('burstWait', '<p class="m">computing</p>'), 'true')
    + iff('isPerEl', '<table class="tbl" data-tour="bursts-per"><thead><tr><th>Electrode</th><th>Count' + ib('bcInfo') + '</th><th>Per min' + ib('brInfo') + '</th><th>Share' + ib('bsInfo') + '</th></tr></thead><tbody>'
          '<sc-for list="{{ perEl }}" as="b" hint-placeholder-count="4"><tr><td>{{ b.e }}</td><td>{{ b.count }}</td><td>{{ b.rate }}</td><td>{{ b.share }}</td></tr></sc-for></tbody></table>')),
    ('<div class="gh"><span>Show</span></div>' + chips('bViewChips', aria='Bursts view')), scroll=True)
P_SUMMARY = panel('summary', ('<p class="m" data-tour="summary-scope">{{ sumScope }}</p><sc-for list="{{ sumRows }}" as="r" hint-placeholder-count="5"><div class="row"><span class="lab">{{ r.label }}</span><span class="v">{{ r.v }}</span><span class="m">{{ r.unit }}</span>' + ib('r.info') + '</div></sc-for>'
    + iff('isExpert', '<p class="m">mean ISI, bursts: defined, not yet in package</p>')),
    ('<div class="grp"><button type="button" class="ch" onClick="{{ copySummary }}">Copy the numbers</button><span class="m">{{ copiedText }}</span></div>'), scroll=True)
CENTRE = '<main class="centre" data-tour="centre">' + P_PROBE + P_MAP + P_WELL + P_TRAIN + P_RASTER + P_TRACE + P_ISI + P_BURSTS + P_SUMMARY + '</main>'

STATUS = ('<footer class="status" data-tour="status"><span data-tour="status-rec">{{ statusRec }}</span><span class="m">{{ statusSpan }}</span>'
          '<div class="grp" data-tour="status-state"><sc-for list="{{ stateChips }}" as="c" hint-placeholder-count="4"><button type="button" class="sc" onClick="{{ c.go }}">{{ c.label }}</button></sc-for></div>'
          '<span class="grow"></span><span class="tag">{{ illus }}</span><canvas class="pm" ref="{{ setCv.status }}" aria-hidden="true"></canvas><span class="m" data-tour="status-job" role="status">{{ statusJob }}</span></footer>')

OVER = ('<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>'
        '<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">'
        '<p class="m">{{ tTitle }} · {{ tCount }}</p><p class="rn" style="font-size: 15px">{{ tStepTitle }}</p><p class="xp">' + seg('tTextS') + '</p>'
        '<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="note" style="color: var(--accent)">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>'
        '<div class="grp" style="flex-wrap: wrap"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tDo }}" style="background: var(--accent); color: var(--on-accent); border-color: var(--accent)">Do it for me</button></sc-if>'
        '<sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="ch" onClick="{{ tNext }}">Next</button></sc-if>'
        '<sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="ch" onClick="{{ tEnd }}">End</button></div></div></sc-if>')

BARX = iff('hasBarX', '<div class="barx" data-tour="explain-card" role="region" aria-label="Explanation">' + xcard('barX') + '</div>')
MARKUP = ('<div class="an pal-{{ pal }}" ref="{{ setRoot }}">' + TOP + WFMENU + '<div class="body" style="grid-template-columns: {{ bodyCols }}">'
          + RAIL + SHEET + CENTRE + '</div>' + BARX + STATUS + OVER + '</div>')
assert '@' not in MARKUP, [l for l in MARKUP.split('>') if '@' in l][:3]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "mode": {"editor": "enum", "options": ["Electrode", "Culture", "Spikes", "Bursts"], "default": "Culture"},
         "page": {"editor": "enum", "options": ["none", "meta", "state", "settings", "arrange", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": ["Electrode", "Culture", "Spikes", "Bursts"], "default": "Culture"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Data analysis: one electrode, the culture, the spikes, the bursts</title>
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
out = OUT + '/Analysis.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; explanations from', final_p, '; ids from the stub:', len(fallback))
