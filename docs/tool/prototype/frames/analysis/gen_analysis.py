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
import re as _re
_shown = set(_re.findall(r"'([a-z0-9_]+)'", read(HERE + 'an_logic.js')[read(HERE + 'an_logic.js').index('_shownIds() {'):read(HERE + 'an_logic.js').index('; }', read(HERE + 'an_logic.js').index('_shownIds() {'))]))
DB['params'] = {k: v for k, v in DB['params'].items() if k in _shown}   # only the ids the frame can show (the frame's size)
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
         ('/*ARRS*/', json.dumps(json.load(open(SHARED + 'arrangements.json', encoding='utf8')), separators=(',', ':'))),
         ('/*LABELS*/', json.dumps(json.load(open(SHARED + 'meta_labels.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))),
         ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')),
         ('/*TOURS*/', json.dumps(json.load(open(PROTO + 'tours/analysis.tours.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))))
DJ = json.dumps(DATA, separators=(',', ':'))
for tok, val in parts + (('/*DATA*/', DJ),):
    assert '{{' not in val and '</script' not in val, tok
for tok, val in parts:
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
assert logic.count('/*DATA*/') == 1
logic = logic.replace('/*DATA*/', DJ)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

# every token of every palette as a CSS variable (shared/palettes.json)
def pal_css(k, v):
    t = {'ground': v['ground'], 'surface': v['surface'], 'line': v['line'], 'ink': v['ink'], 'muted': v['muted'], 'accent': v['accent'], 'on-accent': v['on'],
         'flag': v['flag'], 'glass': v['glass'], 'hair': v['hair'], 'hair2': v['hair2'], 'sel': v['sel'], 'shadow': v['shadow'], 'accent2': v['accent2'],
         'accent3': v['accent3'], 'ok': v['ok']}
    for r in ('seq1', 'seq2', 'seq3', 'div'):
        for i, c in enumerate(v[r]):
            t['%s-%d' % (r, i + 1)] = c
    return '.pal-%s{%s}' % (k, ';'.join('--%s:%s' % (a, b) for a, b in t.items()))


PAL_CSS = '\n'.join(pal_css(k, PALS['palettes'][k]) for k in PALS['order'])
MONO = "'JetBrains Mono',ui-monospace,monospace"
# G1: Lato (400, 700) by default, Lora (400, 500, 600) by the prop `font`; values, keys and code in JetBrains Mono
CSS = """body{margin:0}
@PALS@
sc-if,sc-for{display:contents}
.an{position:relative;height:100vh;min-height:640px;background:var(--ground);color:var(--ink);font-size:13px;-webkit-font-smoothing:antialiased;display:flex;flex-direction:column;overflow:hidden}
.an.f-Lato{font-family:Lato,system-ui,sans-serif;--wb:700}
.an.f-Lora{font-family:Lora,Georgia,serif;--wb:600}
.top{display:flex;align-items:center;gap:10px;height:48px;padding:0 10px;border-bottom:1px solid var(--line);flex:none;white-space:nowrap;overflow:hidden;box-sizing:border-box}
.brand{font-size:14px;font-weight:var(--wb);flex:none}
.grow{flex:1;min-width:0}
.tgrp{display:contents}
.narrow{display:none !important}
.dot.narrow{align-items:center;justify-content:center}
@media (max-width:1379px){.wide{display:none !important}.narrow{display:inline-flex !important}.top .btn{padding:0 7px}.top{gap:6px}.brand{font-size:13px}}
.tabs{display:flex;gap:10px;flex:none}
.tab{min-height:38px;padding:0 2px;font:inherit;font-size:13px;background:transparent;border:none;cursor:pointer;flex:none}
.btn{display:inline-flex;align-items:center;gap:6px;min-height:38px;min-width:38px;padding:0 10px;font:inherit;font-size:12.5px;border-radius:4px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none;box-sizing:border-box;justify-content:center;white-space:nowrap;flex:none}
.btn:hover{border-color:var(--hair2)}
.btn.quiet{border-color:transparent;color:var(--muted)}
.btn.quiet:hover{color:var(--ink)}
.btn.quiet[aria-expanded=true],.btn.quiet[aria-pressed=true]{color:var(--ink)}
.mono{font-family:@MONO@;font-size:11.5px}
.mut{color:var(--muted)}
.sw{width:38px;height:38px;padding:0;border:none;background:transparent;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;flex:none}
.sw>span{width:16px;height:16px;border-radius:50%;overflow:hidden;box-sizing:border-box;display:block}
.sw>span>span{display:block;width:8px;height:16px;margin-left:8px}
.grp{display:flex;gap:3px;align-items:center;flex-wrap:wrap;min-width:0}
.top .grp{flex-wrap:nowrap}
.ch{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;padding:0 10px;min-height:38px;min-width:38px;border-radius:4px;cursor:pointer;text-decoration:none;box-sizing:border-box;white-space:nowrap;flex:none}
.ch:hover{border-color:var(--hair2)}
.ch.q{border-color:transparent;color:var(--muted);max-width:220px;overflow:hidden;text-overflow:ellipsis;display:inline-block;line-height:36px}
.ch.s{min-height:28px;padding:0 8px;font-size:11.5px;border-radius:4px}
.recname{font-family:@MONO@;font-size:12px;color:var(--muted);flex:none}
.body{flex:1;display:grid;min-height:0}
.rail{display:flex;flex-direction:column;gap:4px;align-items:center;padding:8px 0;border-right:1px solid var(--line);box-sizing:border-box;min-height:0}
.rb{position:relative;width:38px;height:38px;border:none;border-radius:4px;background:transparent;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0;flex:none}
.rb:hover{background:var(--sel)}
.rb i{position:absolute;left:-7px;top:9px;width:2px;height:20px;border-radius:1px}
.sheet{border-right:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column;min-height:0;min-width:0}
.sh-t{display:flex;align-items:center;gap:8px;height:44px;padding:0 6px 0 14px;border-bottom:1px solid var(--line);flex:none;box-sizing:border-box}
.sht{font-size:13.5px;font-weight:var(--wb)}
.sh-b{flex:1;overflow-y:auto;overflow-x:hidden;padding:4px 14px 20px;min-height:0}
.sfoot{flex:none;max-height:45%;overflow-y:auto;border-top:1px solid var(--line);padding:0 14px 10px}
.prow{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;min-height:38px;padding:0 6px;border:none;border-bottom:1px solid var(--hair);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;cursor:pointer;text-align:left}
.prow[aria-disabled=true]{cursor:default}
.gh{display:flex;align-items:center;gap:6px;margin:16px 0 4px;font-size:12px;font-weight:var(--wb);color:var(--muted);min-width:0}
.gh>span:first-child{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:30px;min-width:0}
.row>.lab{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis}
.lib{display:block;font-family:@MONO@;font-size:10.5px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.v{font-family:@MONO@;font-size:12px;color:var(--ink);overflow-wrap:anywhere}
.m{font-family:@MONO@;font-size:11px;color:var(--muted);overflow-wrap:anywhere}
.tag{font-size:10.5px;color:var(--muted);border:1px solid var(--line);border-radius:9px;padding:1px 7px;white-space:nowrap;flex:none}
.note{margin:4px 0 6px;font-size:12px;line-height:1.45;color:var(--muted)}
.num{width:84px;min-height:30px;box-sizing:border-box;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink);font-family:@MONO@;font-size:12px;padding:0 6px;flex:none}
.txt{width:100%;min-height:38px;box-sizing:border-box;border:1px solid var(--line);border-radius:4px;margin:8px 0 4px;background:transparent;color:var(--ink);font:inherit;padding:0 10px}
.ib{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 12px Georgia,serif;cursor:pointer;padding:0}
.ib[aria-pressed=true]{border-color:var(--accent)}
.kv{margin:0}
.kvr{display:grid;grid-template-columns:minmax(0,46%) minmax(0,1fr);gap:0 10px;padding:3px 0;border-bottom:1px solid var(--hair)}
.kvr>dt{font-size:12px;min-width:0;overflow-wrap:anywhere}
.kvw{grid-column:1/-1;margin:0}
.kvh{margin:10px 0 2px;font-size:11.5px;color:var(--muted)}
.kvs{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1px 10px;padding:0 0 0 12px;font-family:@MONO@;font-size:11px}
.kvs>span:nth-child(odd){font-family:inherit;color:var(--muted)}
.path{display:flex;min-width:0;font-family:@MONO@;font-size:11px;line-height:1.45}
.path .pth{flex:0 1 auto;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.path .ptl{flex:none;white-space:nowrap}.kvr>dd{margin:0;font-family:@MONO@;font-size:11.5px;min-width:0;overflow-wrap:anywhere}
.tbl{width:100%;border-collapse:collapse;font-size:11px;font-family:@MONO@;table-layout:fixed}
.tbl th{font-weight:var(--wb);color:var(--muted);text-align:left;vertical-align:bottom;padding:2px 4px;border-bottom:1px solid var(--line);font-family:inherit;white-space:normal;overflow-wrap:anywhere}
.an .tbl th{font-family:inherit}
.tbl td{padding:2px 4px;border-bottom:1px solid var(--hair);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tw{max-height:260px;overflow:auto}
pre.js{font-family:@MONO@;font-size:11px;white-space:pre-wrap;word-break:break-all;margin:4px 0;padding:8px 10px;border:1px solid var(--line);border-radius:4px}
.centre{position:relative;min-height:0;min-width:0;overflow:hidden}
.pnl{position:absolute;display:flex;flex-direction:column;min-height:0;min-width:0;border:1px solid var(--line);border-radius:4px;background:var(--surface);overflow:hidden;box-sizing:border-box}
.ph{display:flex;align-items:center;gap:8px;height:38px;padding:0 2px 0 10px;border-bottom:1px solid var(--hair);flex:none;min-width:0;white-space:nowrap;overflow:hidden;box-sizing:border-box}
.pt{font-size:12.5px;font-weight:var(--wb);white-space:nowrap;flex:none}
.pv{font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 100 auto}
.ph .grp{flex-wrap:nowrap}.ph .hv{flex:none}
.pm{width:16px;height:16px;flex:none}
.hb{width:38px;height:38px;border-radius:50%;border:0;background:transparent;color:var(--ink);cursor:pointer;padding:0;display:grid;place-items:center;flex:none}
.hb[aria-pressed=true],.hb[aria-expanded=true]{background:var(--sel)}
.pb{position:relative;flex:1;min-height:0}
.pb.s{overflow:auto;padding:6px 10px}
.cv{position:absolute;inset:0;width:100%;height:100%;display:block;outline:none;touch-action:none}
.scv{position:absolute;inset:0;overflow-y:auto;overflow-x:hidden}
.scs{position:relative;min-height:100%}
.cv.sct{position:sticky;top:0;inset:auto;touch-action:pan-y}
.fade{position:absolute;left:0;right:0;bottom:0;height:12px;pointer-events:none;background:linear-gradient(to bottom, transparent, var(--surface))}
.cv:focus-visible{outline:2px solid var(--accent);outline-offset:-3px}
.foot{display:flex;align-items:center;gap:8px;height:28px;padding:0 10px;font-size:11px;color:var(--muted);flex:none;white-space:nowrap;overflow:hidden;border-top:1px solid var(--hair)}
.foot>*{flex:none}.foot>.fill{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.scale{width:72px;height:8px;border-radius:4px}
.pnl{container-type:inline-size}.hv-p{display:none}
@container (max-width:439px){.ph .pv{display:none}}
@container (max-width:339px){.ph .hv{display:none}.hv-p{display:block}}
@container (max-width:200px){.foot .scale{width:36px}}
@container (max-width:239px){.ph{gap:2px;padding-left:8px}.ph .btn{padding:0 6px}}
@container (max-width:199px){.ph{padding-left:6px}.ph .btn{padding:0 3px;min-width:28px}.ph .pm{display:none}}
[data-tour=raw-scale] .scale{flex:0 1 72px;min-width:12px}
.mf{flex-wrap:wrap;row-gap:2px;column-gap:8px;line-height:18px;padding-top:5px;padding-bottom:5px;box-sizing:border-box;white-space:nowrap}
.mfg{display:inline-flex;align-items:center;gap:8px}
.capw{height:auto;flex-wrap:wrap;white-space:normal;column-gap:10px;row-gap:0;line-height:16px;padding-top:5px;padding-bottom:5px}
.capw>*{flex:0 1 auto !important;min-width:0;white-space:normal}
.lgw{flex-wrap:wrap;align-content:center;row-gap:2px;column-gap:12px;line-height:18px;padding-top:5px;padding-bottom:5px;box-sizing:border-box;font-size:11.5px;color:var(--ink)}
.lg{display:inline-flex;align-items:center;gap:4px;flex:none !important}
.lg>span{white-space:nowrap}
.lg>svg{flex:none}
.pop{position:absolute;z-index:4;top:38px;right:4px;width:300px;max-width:calc(100% - 8px);max-height:calc(100% - 44px);overflow-y:auto;overflow-x:hidden;padding:4px 12px 10px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.tip{position:absolute;z-index:3;pointer-events:none;padding:3px 7px;font-size:11px;border-radius:6px;background:var(--surface);border:1px solid var(--hair2);color:var(--ink);white-space:nowrap;max-width:calc(100% - 16px);overflow:hidden;text-overflow:ellipsis}
.status{display:flex;align-items:center;gap:12px;height:40px;padding:0 10px;border-top:1px solid var(--line);flex:none;font-size:12px;white-space:nowrap;overflow:hidden;box-sizing:border-box}
.status>span{flex:none}
.sc{min-height:30px;padding:0 8px;font:inherit;font-size:11.5px;border:1px solid var(--line);border-radius:12px;background:transparent;color:var(--ink);cursor:pointer;white-space:nowrap;flex:none}
.dual{position:relative;height:38px;margin:2px 0}
.dual .trk{position:absolute;left:19px;right:19px;top:17px;height:4px;border-radius:2px;background:var(--line)}
.dual .sel{position:absolute;top:0;height:4px;border-radius:2px;background:var(--accent)}
.dual{touch-action:none;cursor:pointer}
.dual .trk{pointer-events:none}
.hd{position:absolute;top:0;width:38px;height:38px;margin-left:-19px;border:0;background:transparent;padding:0;cursor:grab;display:grid;place-items:center}
.hd::after{content:'';width:16px;height:16px;border-radius:50%;background:var(--accent);border:2px solid var(--surface);box-sizing:border-box}
.mini{position:relative;width:100%;border:1px solid var(--line);border-radius:4px;box-sizing:border-box;margin:6px 0}
.ms{position:absolute;box-sizing:border-box;padding:2px}
.msb{position:absolute;inset:2px;border:1px solid var(--line);border-radius:3px;background:transparent;color:var(--ink);font:inherit;font-size:11px;cursor:pointer;padding:0 22px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:center;min-height:0}
.msb.e{color:var(--muted);text-align:center;padding:2px}
.msx{position:absolute;top:3px;right:3px;width:22px;height:22px;border:0;border-radius:50%;background:transparent;color:var(--muted);cursor:pointer;padding:0;font-size:13px;line-height:22px}
.thg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin:4px 0}
.th{position:relative;height:38px;border:1px solid var(--line);border-radius:3px;background:transparent;cursor:pointer;padding:0;min-width:0}
.th i{position:absolute;box-sizing:border-box;border:1px solid var(--hair2);border-radius:1px}
.xcard{margin-top:8px;padding-top:2px}
.barx{flex:none;max-height:34vh;overflow-y:auto;padding:0 16px 8px;border-top:1px solid var(--line);background:var(--surface)}
.xl{margin:8px 0 2px;font-size:11px;font-weight:var(--wb);color:var(--muted)}
.xp{margin:0;font-size:12.5px;line-height:1.5}
.menu{position:absolute;z-index:6;top:48px;width:300px;max-height:70vh;overflow-y:auto;padding:10px 12px;box-sizing:border-box;background:var(--surface);border:1px solid var(--hair2);border-radius:4px;box-shadow:var(--shadow)}
.titem{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 10px;text-align:left;width:100%;border:0;border-bottom:1px solid var(--hair);border-radius:0;padding:8px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;background:transparent}
.titem:hover{background:var(--sel)}
.rn{font-weight:var(--wb)}.rm{font-size:11.5px;color:var(--muted)}
.ring{position:fixed;z-index:8;pointer-events:none;border:2px solid var(--accent);border-radius:6px}
.coach{position:fixed;z-index:9;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--accent);border-radius:4px}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media (max-width:1099px){.an{height:auto;overflow:visible}.body{display:flex !important;flex-direction:column}.rail{flex-direction:row;border-right:0;border-bottom:1px solid var(--line);justify-content:center}
.sheet{border-right:0;border-bottom:1px solid var(--line);max-height:70vh}.centre{display:flex;flex-direction:column;gap:8px;padding:8px}
.pnl{position:relative !important;left:auto !important;top:auto !important;width:auto !important;height:auto !important;min-height:320px}.top{overflow-x:auto}}
@media (prefers-reduced-motion:reduce){*{transition:none !important;animation:none !important}}""".replace('@PALS@', PAL_CSS).replace('@MONO@', MONO)


def seg(lst, var='g'):
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>' % (lst, var, var, var, var, var, var, var))


def ib(v):
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="ib" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def chips(lst, var='q', tour=None, aria='', small=False):
    t = ' data-tour="%s"' % tour if tour else ''
    return ('<div class="grp" role="group" aria-label="%s"%s><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
            '<button type="button" class="ch%s" aria-pressed="{{ %s.on }}" aria-disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}; opacity: {{ %s.op }}">{{ %s.label }}</button></sc-for></div>'
            % (aria, t, lst, var, ' s' if small else '', var, var, var, var, var, var, var, var))


def expl(hole):
    return '<sc-if value="{{ explOn }}" hint-placeholder-val="{{ false }}"><p class="note">{{ %s }}</p></sc-if>' % hole


def iff(cond, html, hint='false'):
    return '<sc-if value="{{ %s }}" hint-placeholder-val="{{ %s }}">%s</sc-if>' % (cond, hint, html)


def lib(hole):
    """the library's own name, a muted line under a label, at the expert and author layers only (G2, G4)"""
    return iff('isExpert', '<span class="lib">{{ %s }}</span>' % hole)


def xcard(x):
    return ('<section class="xcard" aria-live="polite"><div class="row"><strong>%s</strong>%s<button type="button" class="ch" onClick="{{ xClose }}">Close</button></div>'
            '<sc-for list="{{ %s.sections }}" as="x" hint-placeholder-count="3"><p class="xl">{{ x.label }}</p><p class="xp">%s</p></sc-for></section>'
            % (seg(x + '.nameS'), iff(x + '.hasUnit', '<span class="m">unit: {{ %s.unit }}</span>' % x), x, seg('x.textS')))


def row(label, value, info, extra='', libh=None):
    return '<div class="row"><span class="lab">%s%s</span>%s<span class="v">%s</span>%s</div>' % (label, lib(libh) if libh else '', extra, value, ib(info) if info else '')


# ---------------------------------------------------------------- the top bar (D-218 + G3: the recording beside the name)
TAB = lambda lst, aria, tour: ('<nav class="tabs"%s aria-label="%s"><sc-for list="{{ %s }}" as="q" hint-placeholder-count="3"><button type="button" class="tab" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" '
                                 'style="font-weight: {{ q.weight }}; color: {{ q.color }}; border-bottom: {{ q.border }}">{{ q.label }}</button></sc-for></nav>' % ((' data-tour="%s"' % tour) if tour else '', aria, lst))
TOP = ('<header class="top" data-tour="top"><span class="brand">Data analysis</span>'
       + TAB('modeChips', 'Analysis', 'analyses') + ib('modeInfo')
       + '<span data-tour="rec" class="tgrp">' + iff('recMany', '<button type="button" class="btn quiet mono" aria-expanded="{{ recOpen }}" aria-label="Recording {{ recLabel }}: choose another" onClick="{{ toggleRec }}">{{ recLabel }} ▾</button>')
       + iff('recOne', '<span class="mono">{{ recLabel }}</span>') + '</span>'
       + '<button type="button" class="btn quiet" data-tour="workflow" aria-expanded="{{ wfOpen }}" onClick="{{ toggleWf }}">{{ wfLabel }} ▾</button>'
       + '<a class="btn quiet" data-tour="link" href="PrepBench.dc.html" title="{{ linkHover }}" aria-label="{{ linkHover }}"><span class="wide">Preprocessing workbench</span><span class="narrow">Workbench</span></a>'
       + '<span class="grow"></span><span data-tour="layers" class="tgrp">' + TAB('layerChips', 'Layer of use', None).replace('class="tabs"', 'class="tabs wide"')
       + '<button type="button" class="btn quiet narrow" aria-expanded="{{ layerOpen }}" aria-label="Layer of use: {{ layerNow }}" onClick="{{ toggleLayer }}">{{ layerNow }} ▾</button></span>'
       + '<button type="button" class="btn" data-tour="explain-switch" role="switch" aria-checked="{{ explOn }}" onClick="{{ toggleExpl }}">{{ explLabel }}</button>'
       + '<button type="button" class="btn" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>'
       + '<span data-tour="palettes" class="tgrp"><div class="grp wide" role="group" aria-label="Palette" style="gap: 0"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="sw" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}"><span style="background: {{ p.ground }}; border: 1px solid {{ p.line }}; box-shadow: {{ p.ring }}"><span style="background: {{ p.accent }}"></span></span></button></sc-for></div>'
       + '<button type="button" class="sw narrow" aria-expanded="{{ palOpen }}" aria-label="Palette: {{ palNow.name }}" onClick="{{ togglePal }}"><span style="background: {{ palNow.ground }}; border: 1px solid {{ palNow.line }}"><span style="background: {{ palNow.accent }}"></span></span></button></span>'
       + '</header>')
RECMENU = iff('recOpen', '<div class="menu" role="dialog" aria-label="Recordings" data-tour="rec-list" style="left: 120px"><div class="gh"><span>Recordings</span></div>'
              '<sc-for list="{{ recItems }}" as="q" hint-placeholder-count="2"><button type="button" class="titem" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="grid-template-columns: 1fr; background: {{ q.bg }}; color: {{ q.fg }}"><span class="v" style="color: inherit">{{ q.label }}</span></button></sc-for></div>')
LAYERMENU = iff('layerOpen', '<div class="menu" role="dialog" aria-label="Layer of use" data-tour="layer-list" style="right: 140px; width: 200px"><sc-for list="{{ layerItems }}" as="q" hint-placeholder-count="4"><button type="button" class="titem" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="grid-template-columns: 1fr; background: {{ q.bg }}; color: {{ q.fg }}">{{ q.label }}</button></sc-for></div>')
PALMENU = iff('palOpen', '<div class="menu" role="dialog" aria-label="Palette" data-tour="pal-list" style="right: 8px; width: 200px"><sc-for list="{{ palItems }}" as="p" hint-placeholder-count="4"><button type="button" class="titem" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="grid-template-columns: auto 1fr; align-items: center"><span class="sw" style="width: 20px; height: 20px"><span style="background: {{ p.ground }}; border: 1px solid {{ p.line }}; box-shadow: {{ p.ring }}"><span style="background: {{ p.accent }}"></span></span></span><span>{{ p.name }}</span></button></sc-for></div>')
WFMENU = iff('wfOpen', '<div class="menu" role="dialog" aria-label="Workflow" data-tour="workflow-list" style="left: 430px"><div class="gh"><span>Workflow</span>' + ib('wfInfo') + '</div>'
             + '<sc-for list="{{ wfItems }}" as="q" hint-placeholder-count="5"><button type="button" class="titem" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="grid-template-columns: 1fr; background: {{ q.bg }}; color: {{ q.fg }}">{{ q.label }}</button></sc-for></div>')


def rbtn(p, tour=None):
    return ('<button type="button" class="rb" data-tour="%s" aria-label="{{ rail.%s.label }}" title="{{ rail.%s.label }}" aria-pressed="{{ rail.%s.on }}" onClick="{{ rail.%s.go }}"><i style="background: {{ rail.%s.bar }}"></i>'
            '<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="{{ rail.%s.path }}" fill="none" stroke="{{ rail.%s.col }}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg></button>' % ((tour or 'rail-' + p,) + (p,) * 7))


RAIL = ('<nav class="rail" aria-label="Pages" data-tour="rail">' + ''.join(rbtn(p) for p in ('meta', 'state', 'settings', 'params', 'arrange'))
        + '<span class="grow"></span>' + rbtn('tours', 'tutorials') + '</nav>')

# ---------------------------------------------------------------- the pages
KV = ('<dl class="kv"><sc-for list="{{ %s }}" as="r" hint-placeholder-count="6"><sc-if value="{{ r.hasHead }}" hint-placeholder-val="{{ false }}"><p class="kvh">{{ r.head }}</p></sc-if><div class="kvr"><dt>{{ r.name }}' + lib('r.lib') + '</dt><dd>{{ r.v }}</dd>'
      '<sc-if value="{{ r.isPath }}" hint-placeholder-val="{{ false }}"><p class="path kvw" aria-label="{{ r.pathFull }}" title="{{ r.pathFull }}"><span class="pth">{{ r.pathHead }}</span><span class="ptl">{{ r.pathTail }}</span></p></sc-if>'
      '<sc-if value="{{ r.hasRows }}" hint-placeholder-val="{{ false }}"><div class="kvw kvs"><sc-for list="{{ r.rows }}" as="rr" hint-placeholder-count="3"><span>{{ rr.name }}</span><span>{{ rr.v }}</span></sc-for></div></sc-if></div></sc-for></dl>')
META = ('<div data-tour="page-meta"><input class="txt" type="search" data-tour="meta-filter" placeholder="Filter" aria-label="Filter the items" value="{{ metaQ }}" onChange="{{ setMetaQ }}">'
        + iff('metaNone', '<p class="m">no item matches</p>')
        + '<sc-for list="{{ metaGroups }}" as="g" hint-placeholder-count="5"><div class="gh"><span>{{ g.title }}</span>' + ib('g.info') + '</div>'
        + iff('g.hasRows', KV % 'g.rows', 'true')
        + iff('g.hasTable', '<div class="tw"><table class="tbl"><thead><tr><sc-for list="{{ g.table.head }}" as="h" hint-placeholder-count="4"><th title="{{ h.lib }}">{{ h.name }}' + lib('h.lib') + '</th></sc-for></tr></thead>'
              '<tbody><sc-for list="{{ g.table.rows }}" as="t" hint-placeholder-count="4"><tr><sc-for list="{{ t.cells }}" as="c" hint-placeholder-count="4"><td>{{ c.v }}</td></sc-for></tr></sc-for></tbody></table></div>')
        + '</sc-for></div>')
STATE = ('<div data-tour="page-state"><div class="gh"><span>The recording’s steps</span>' + ib('chainInfo') + ib('filtInfo') + '</div>'
         + iff('isExpert', '<div class="row"><span class="lab">{{ chainInput }}' + lib('chainInputLib') + '</span></div>') +
         '<sc-for list="{{ chain }}" as="c" hint-placeholder-count="2"><div class="row"><span class="lab"><strong>{{ c.n }}. {{ c.title }}</strong>' + lib('c.lib') + '</span>'
         + iff('c.hasTag', '<span class="tag">{{ c.tag }}</span>') + '<span class="m">{{ c.filt }}</span>' + ib('c.info') + '</div>'
         + iff('isStd', KV % 'c.kw') + '</sc-for>'
         + iff('isExpert', '<div data-tour="state-list"><div class="gh"><span>As the library reads it</span></div><pre class="js">{{ pipeJson }}</pre></div>')
         + '<div class="gh" data-tour="state-steps"><span>The tool’s steps</span></div>'
         '<sc-for list="{{ stepsRows }}" as="sr" hint-placeholder-count="4"><div class="row"><span class="lab"><strong>{{ sr.n }}. {{ sr.step }}</strong></span>' + ib('sr.info') + '</div>'
         + iff('isStd', KV % 'sr.rows') + '</sc-for></div>')
SETTINGS = ('<div data-tour="page-settings"><div data-tour="set-rec"><div class="gh"><span>Recording</span>' + ib('recInfo') + '</div>'
            '<div class="row"><span class="lab m">{{ recPath }}</span></div>' + iff('recMany', chips('recItemsS', aria='Recordings'))
            + '<div class="row"><span class="lab v">{{ recFile }}</span><span class="m">{{ recDur }}</span></div></div>'
            '<div data-tour="set-span"><div class="gh"><span>Span</span>' + ib('spanInfo') + '</div>'
            '<div class="dual" ref="{{ setSpanTrack }}"><div class="trk"><div class="sel" style="left: {{ spanLeft }}; width: {{ spanWidth }}"></div></div>'
            '<button type="button" class="hd" role="slider" data-h="0" aria-label="Start of the span, s" aria-valuemin="0" aria-valuemax="{{ spanMax }}" aria-valuenow="{{ t0 }}" style="left: {{ spanLeft }}"></button>'
            '<button type="button" class="hd" role="slider" data-h="1" aria-label="End of the span, s" aria-valuemin="0" aria-valuemax="{{ spanMax }}" aria-valuenow="{{ t1 }}" style="left: {{ spanRight }}"></button></div>'
            '<div class="row"><span class="v">{{ t0Text }}</span><span class="v">{{ t1Text }}</span></div></div>'
            '<div data-tour="set-saved"><div class="gh"><span>Saved results</span>' + iff('isExpert', '<span class="tag">proposed</span>') + ib('cacheInfo') + '</div><div class="row"><span class="lab m">{{ cachePath }}</span></div></div></div>')
CH = lambda lst, aria: chips(lst, aria=aria, small=True)
PARAMS = ('<div data-tour="page-params">'
          '<div data-tour="set-electrode"><div class="gh"><span>Electrode</span></div>'
          '<div class="row"><span class="lab">ISI window' + lib('libW') + '</span><input class="num" type="number" min="1" step="10" value="{{ isiW }}" onChange="{{ setIsiW }}" aria-label="ISI window, ms"><span class="m">ms</span>' + ib('isiWInfoP') + '</div>'
          '<div class="row"><span class="lab">ISI bin' + lib('libB') + '</span><input class="num" type="number" min="0.1" step="0.5" value="{{ isiB }}" onChange="{{ setIsiB }}" aria-label="ISI bin, ms"><span class="m">ms</span>' + ib('isiBInfoP') + '</div></div>'
          '<div data-tour="set-culture"><div class="gh"><span>Culture</span></div>'
          '<div class="row"><span class="lab">Map statistic</span>' + ib('statInfoP') + '</div>' + CH('statListP', 'Map statistic')
          + '<div class="row"><span class="lab">Map</span>' + ib('modeInfoMapP') + '</div>' + CH('mapModes', 'Map mode')
          + iff('isStd', '<div class="row"><span class="lab">Map smoothing</span>' + ib('smoothInfoP') + '</div>' + CH('smoothChips', 'Map smoothing')
                + '<div class="row"><span class="lab">Colour range</span>' + ib('rangeInfo') + '</div>' + CH('rangeChips', 'Colour range')
                + iff('isFixed', '<div class="row"><span class="lab">from</span><input class="num" type="number" value="{{ mapLo }}" onChange="{{ setMapLo }}" aria-label="Lowest value of the colour range"><span class="lab">to</span><input class="num" type="number" value="{{ mapHi }}" onChange="{{ setMapHi }}" aria-label="Highest value of the colour range"></div>'))
          + '<div class="row"><span class="lab">Whole well: bins</span>' + ib('wellInfoP') + '</div>' + CH('binChips', 'Bins')
          + '<div class="row"><span class="lab">Whole well: smoothing</span>' + ib('kdeInfoP') + '</div>' + CH('kdeChips', 'Smoothing of the histogram')
          + iff('isStd', '<div class="row"><span class="lab">Raster order' + lib('libOrder') + '</span>' + ib('orderInfoP') + '</div>' + CH('orderChips', 'Raster order')
                + '<div class="row"><span class="lab">Raster electrodes' + lib('libSel') + '</span>' + ib('rselInfoP') + '</div>' + CH('rselChips', 'Raster electrodes')) + '</div>'
          '<div data-tour="set-spikes"><div class="gh"><span>Spikes</span></div><div class="row"><span class="lab">Statistics computed</span></div>'
          '<div class="grp" role="group" aria-label="Statistics computed"><sc-for list="{{ computedChips }}" as="q" hint-placeholder-count="4"><button type="button" class="ch s" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="background: {{ q.bg }}; color: {{ q.fg }}; border-color: {{ q.bd }}">{{ q.label }}</button>' + ib('q.info') + '</sc-for></div>'
          + iff('cmpOffered', '<div class="row"><span class="lab">Compare</span>' + ib('cmpInfoP') + '</div>' + chips('cmpChips', aria='Compare the recordings', small=True))
          + iff('hasProp', '<sc-for list="{{ propStats }}" as="q" hint-placeholder-count="2"><div class="row"><span class="lab" style="color: var(--muted)">{{ q.label }}</span><span class="tag">{{ q.tag }}</span>' + ib('q.info') + '</div></sc-for>') + '</div>'
          '<div data-tour="set-bursts"><div class="gh"><span>Bursts</span></div>'
          '<sc-for list="{{ burstSet }}" as="b" hint-placeholder-count="5"><div class="row"><span class="lab">{{ b.label }}' + iff('isExpert', '<span class="lib">{{ b.sym }}</span>') + '</span>'
          + iff('thEdit', '<input class="num" type="number" min="0" step="{{ b.step }}" value="{{ b.value }}" onChange="{{ b.set }}" aria-label="{{ b.label }}, {{ b.unit }}">', 'true')
          + iff('thRo', '<span class="v">{{ b.text }}</span>') + '<span class="m">{{ b.unit }}</span>' + ib('b.info') + '</div></sc-for>'
          + iff('thBad', '<p class="m" style="color: var(--flag)" role="alert">{{ thProblems }}</p>')
          + iff('thEdit', '<button type="button" class="ch" aria-pressed="{{ thIsDefault }}" onClick="{{ resetTh }}">Defaults</button>')
          + '<div class="row"><span class="lab">Show bursts</span>' + ib('showBInfoP') + '</div>' + CH('showBChips', 'Show bursts') + '</div></div>')
ARRANGE = ('<div data-tour="page-arrange"><div class="gh"><span>The main view</span><span class="mut" style="font-weight: 400">{{ azoneText }}</span>' + ib('arrInfo') + '</div>'
           '<div class="mini" data-tour="mini" style="padding-bottom: {{ miniPad }}"><sc-for list="{{ miniSlots }}" as="z" hint-placeholder-count="4">'
           '<div class="ms" style="left: {{ z.l }}; top: {{ z.t }}; width: {{ z.w }}; height: {{ z.h }}"><button type="button" class="msb" aria-label="{{ z.name }}" aria-pressed="{{ z.on }}" onClick="{{ z.pick }}" style="background: {{ z.bg }}; border-color: {{ z.bd }}">{{ z.label }}</button>'
           + iff('z.has', '<button type="button" class="msx" aria-label="{{ z.clearName }}" onClick="{{ z.clear }}">×</button>') + '</div></sc-for></div>'
           '<div class="gh"><span>Presets</span>' + ib('presetInfo') + '</div><div data-tour="presets">' + chips('presetChips', aria='Presets') + '</div>'
           '<div class="gh"><span>Arrangements</span></div>'
           '<div class="thg" data-tour="thumbs"><sc-for list="{{ thumbs }}" as="a" hint-placeholder-count="12"><button type="button" class="th" aria-label="{{ a.title }}" title="{{ a.title }}" aria-pressed="{{ a.on }}" onClick="{{ a.pick }}" style="border-color: {{ a.bd }}">'
           '<sc-for list="{{ a.rects }}" as="r" hint-placeholder-count="3"><i style="left: {{ r.l }}; top: {{ r.t }}; width: {{ r.w }}; height: {{ r.h }}"></i></sc-for></button></sc-for></div>'
           '<div class="gh"><span>Panels</span></div><div data-tour="panel-list" role="group" aria-label="Panels"><sc-for list="{{ panelList }}" as="q" hint-placeholder-count="9"><button type="button" class="prow" aria-disabled="{{ q.dis }}" title="{{ q.why }}" onClick="{{ q.pick }}" style="opacity: {{ q.dimOp }}"><span>{{ q.label }}</span><span class="mono mut">{{ q.at }}</span></button></sc-for></div>'
           '<div class="grp" style="margin-top: 8px"><button type="button" class="ch" onClick="{{ resetArr }}">Reset</button></div>'
           + iff('isExpert', '<div data-tour="arrange-json"><div class="gh"><span>As saved</span></div><pre class="js">{{ arrJson }}</pre></div>') + '</div>')
TOURSP = ('<div data-tour="page-tours"><p class="note">' + seg('tourDataS') + '</p>'
          '<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="6"><button type="button" class="titem" onClick="{{ t.start }}"><span class="v">{{ t.minutes }}</span><span class="rn">{{ t.title }}</span><span></span><span class="rm">{{ t.about }} · {{ t.steps }}</span></button></sc-for>'
          '<div class="gh" data-tour="tours-links"><span>Other screens</span></div><div class="grp"><a class="ch" href="Preprocess.dc.html">How preprocessing works</a><a class="ch" href="Main.dc.html">Viewer</a></div></div>')
SHEET = iff('sheetOn', '<aside class="sheet" data-tour="sheet" aria-label="{{ pageTitle }}"><div class="sh-t"><span class="sht">{{ pageTitle }}</span><span class="grow"></span>'
            '<button type="button" class="btn quiet" data-tour="sheet-close" aria-label="Close the page" onClick="{{ closePage }}">×</button></div><div class="sh-b">'
            + iff('isMeta', META) + iff('isState', STATE) + iff('isSettings', SETTINGS) + iff('isParams', PARAMS) + iff('isArrange', ARRANGE) + iff('isTours', TOURSP)
            + '</div>' + iff('hasSheetX', '<div class="sfoot" data-tour="sheet-foot">' + xcard('sheetX') + '</div>') + '</aside>')


# ---------------------------------------------------------------- the panels (absolutely placed: the logic computes G6, G7)
def panel(p, inner, more, canvas=None, scroll=False, foot='', head=''):
    q = 'pn.' + p
    cv = ('<canvas class="cv" ref="{{ setCv.%s }}" tabindex="0" role="img" aria-label="%s"></canvas>' % (p, canvas)) if canvas else ''
    return iff(q + '.on', ('<section class="pnl" data-tour="p-%s" aria-label="{{ %s.title }}" style="left: {{ %s.left }}; top: {{ %s.top }}; width: {{ %s.width }}; height: {{ %s.height }}">'
        '<div class="ph"><span class="pt">{{ %s.title }}</span>%s<sc-if value="{{ %s.hasProv }}" hint-placeholder-val="{{ true }}"><span class="pv" title="{{ %s.provTitle }}">{{ %s.prov }}</span></sc-if><canvas class="pm" ref="{{ %s.setMark }}" aria-hidden="true"></canvas><span class="grow"></span>'
        '<button type="button" class="btn quiet" data-tour="more-%s" aria-label="Options of the panel" aria-expanded="{{ %s.moreOn }}" onClick="{{ %s.more }}">⋯</button>'
        '<button type="button" class="btn quiet" data-tour="expand-%s" aria-label="{{ %s.expandLabel }}" aria-pressed="{{ %s.expanded }}" onClick="{{ %s.expand }}">{{ %s.expWord }}</button></div>'
        '<div class="pb%s">%s%s%s</div>%s'
        '<sc-if value="{{ %s.moreOn }}" hint-placeholder-val="{{ false }}"><div class="pop" data-tour="pop-%s" role="dialog" aria-label="Options">%s'
        '<div class="row"><span class="lab m" title="{{ %s.provTitle }}">{{ %s.provTitle }}</span><button type="button" class="ch s" onClick="{{ %s.recompute }}">Recompute</button></div>'
        '<sc-if value="{{ %s.hasX }}" hint-placeholder-val="{{ false }}">%s</sc-if></div></sc-if></section>')
        % (p, q, q, q, q, q, q, head, q, q, q, q, p, q, q, p, q, q, q, q, ' s' if scroll else '', cv,
           inner, iff(q + '.hasHover', '<div class="tip" role="status" style="left: {{ %s.hoverX }}px; top: {{ %s.hoverY }}px">{{ %s.hoverText }}</div>' % (q, q, q)),
           foot, q, p, more, q, q, q, q, xcard(q + '.x')))


LEG = ('<div class="foot lgw" data-tour="probe-legend" style="height: {{ pn.probe.legH }}px"><sc-for list="{{ legend }}" as="l" hint-placeholder-count="3"><span class="lg"><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">'
       '<rect x="1.5" y="1.5" width="9" height="9" fill="none" stroke="{{ l.col }}" stroke-width="1.4" stroke-dasharray="{{ l.dash }}"></rect>'
       + iff('l.diag', '<path d="M1.5 10.5L10.5 1.5" stroke="{{ l.col }}" stroke-width="1.4"></path>') + '</svg><span>{{ l.label }}</span></span></sc-for></div>')
P_PROBE = panel('probe', '', ('<div class="gh"><span>Selection</span><span class="m">{{ selCount }}</span></div><div class="grp"><button type="button" class="ch s" onClick="{{ selAll }}">All</button><button type="button" class="ch s" onClick="{{ selNone }}">None</button><button type="button" class="ch s" onClick="{{ selInvert }}">Invert</button></div>'
    '<div class="gh"><span>Exclusion</span>' + ib('exclInfo') + '</div><div class="grp"><button type="button" class="ch s" aria-disabled="{{ excludeDis }}" onClick="{{ exclude }}">Exclude selected</button><button type="button" class="ch s" onClick="{{ include }}">Include selected</button></div>'
    '<div class="row"><span class="m">{{ exclCount }}</span><button type="button" class="ch s" onClick="{{ includeAll }}">Include all</button></div>'
    '<div class="gh"><span>Shown</span></div>' + chips('idsChips', aria='Electrode ids', small=True)
    + '<div class="gh"><span>View</span></div><div class="grp"><button type="button" class="ch s" aria-label="Zoom the probe in" aria-disabled="{{ pZoomMaxOn }}" onClick="{{ pZoomIn }}">+</button><button type="button" class="ch s" aria-label="Zoom the probe out" aria-disabled="{{ pFitOn }}" onClick="{{ pZoomOut }}">−</button><button type="button" class="ch s" aria-pressed="{{ pFitOn }}" onClick="{{ pFit }}">Fit</button><span class="v">{{ pZoomText }}</span></div>'
    + iff('isExpert', '<div class="gh"><span>Thresholds</span></div>' + row('Lower', '{{ thetaText }}', 'thetaInfo') + row('Upper', '{{ maxText }}', 'maxInfo', '<span class="tag">proposed</span>'))),
    canvas='{{ probeAria }}', foot=LEG)
MAPFOOT = ('<div class="foot mf" data-tour="map-scale" style="height: {{ pn.map.footH }}px"><span>{{ statName }}</span><span class="m">{{ scaleLo }}</span><span class="scale" style="background: {{ scaleBg }}"></span><span class="m">{{ scaleHiU }}</span>'
           '<span class="m">{{ removedText }}</span></div>')
MAPLEG = LEG.replace('data-tour="probe-legend" style="height: {{ pn.probe.legH }}px"', 'data-tour="map-legend" style="height: {{ pn.map.legH }}px"')
P_MAP = panel('map', '', ('<div class="gh"><span>Statistic</span>' + ib('statInfo') + '</div>' + chips('statList', aria='Statistic', small=True)
    + '<div class="gh"><span>Map</span>' + ib('modeInfoMap') + '</div>' + chips('mapModes', aria='Map mode', small=True)
    + iff('isStd', '<div class="gh"><span>Smoothing</span>' + ib('smoothInfo') + '</div>' + chips('smoothChips', aria='Smoothing', small=True))), canvas='{{ mapAria }}', foot=MAPFOOT + MAPLEG)
WELLFOOT = '<div class="foot" data-tour="well-line"><span class="fill">{{ statName }} · {{ wellLine }}</span><span class="m">{{ wellCount }}</span></div>'
P_WELL = panel('well', '', ('<div class="gh"><span>Bins</span>' + ib('wellInfo') + '</div>' + chips('binChips', aria='Bins', small=True)
    + '<div class="gh"><span>Smoothing</span>' + ib('kdeInfo') + '</div>' + chips('kdeChips', aria='Smoothing of the histogram', small=True)), canvas='The distribution of the statistic over the analysed electrodes', foot=WELLFOOT)
STATSCV = ('<div class="scv" data-tour="stats-scroll" onScroll="{{ statsScroll }}"><div class="scs" style="height: {{ statsCvH }}"><canvas class="cv sct" ref="{{ setCv.stats }}" tabindex="0" role="img" aria-label="Box plots of every statistic computed, each with its own scale and unit" style="height: {{ statsVisH }}"></canvas></div></div>'
           + iff('statsFade', '<div class="fade" aria-hidden="true"></div>'))
P_STATS = panel('stats', STATSCV, ('<div class="gh"><span>One box per statistic</span>' + ib('statsInfo') + '</div><p class="m">{{ statsCount }}</p>'
    + '<div class="gh"><span>Dots</span></div>' + chips('pointsChips', aria='Dots', small=True) + iff('cmpOffered', '<div class="gh"><span>Compare</span>' + ib('cmpInfo') + '</div>' + chips('cmpChips', aria='Compare the recordings', small=True))),
    foot='<div class="foot capw" data-tour="stats-caption"><span>box: quartiles · line: median · whiskers: 1.5 IQR · dots: electrodes</span>' + iff('cmpOnNow', '<span class="m">{{ cmpSpans }}</span>') + '</div>')
TIMEMORE = ('<div class="gh"><span>Time view</span></div>' + lib('libRange') + '<div class="grp"><button type="button" class="ch s" aria-label="Pan back" onClick="{{ scrollL }}">‹</button><button type="button" class="ch s" aria-label="Pan on" onClick="{{ scrollR }}">›</button>'
            '<button type="button" class="ch s" aria-label="Zoom in" aria-disabled="{{ tMinOn }}" onClick="{{ zoomIn }}">+</button><button type="button" class="ch s" aria-label="Zoom out" aria-disabled="{{ tFitOn }}" onClick="{{ zoomOut }}">−</button><button type="button" class="ch s" aria-pressed="{{ tFitOn }}" onClick="{{ fitT }}">Fit</button></div><p class="m">{{ winText }}</p>')
P_TRAIN = panel('train', '', ('<div class="gh"><span>Electrode</span><span class="v">{{ trainTitle }}</span></div><div class="grp"><button type="button" class="ch s" aria-label="The previous analysed electrode" onClick="{{ trainPrev }}">‹</button><button type="button" class="ch s" aria-label="The next analysed electrode" onClick="{{ trainNext }}">›</button><span class="m">{{ trainStats }}</span></div>'
    + TIMEMORE), canvas='{{ timeAria }}')
P_RASTER = panel('raster', '', ('<div class="hv-p"><div class="gh"><span>View</span></div>' + chips('rViewChipsP', aria='Raster or raw traces', small=True) + '</div><div class="gh"><span>Order</span>' + ib('orderInfo') + '</div>' + lib('libOrder') + chips('orderChips', aria='Raster order', small=True)
    + '<div class="gh"><span>Electrodes</span>' + ib('rselInfo') + '</div>' + lib('libSel') + chips('rselChips', aria='Raster electrodes', small=True) + '<p class="m">{{ rasterCount }}</p>'
    + '<div class="gh"><span>Show bursts</span>' + ib('showBInfo') + '</div>' + chips('showBChips', aria='Show bursts', small=True)
    + '<div class="gh"><span>The trace</span>' + ib('ovInfo') + '</div>' + chips('ovChips', aria='Overlay the trace', small=True) + TIMEMORE
    + iff('isRawView', '<div class="gh"><span>Traces as</span>' + ib('rawModeInfo') + '</div>' + chips('rawModeChips', aria='Traces as', small=True) + '<p class="m">{{ fullResText }}</p>') + iff('hasFullRes', '<button type="button" class="ch s" onClick="{{ goFullRes }}">Show it</button>')),
    canvas='{{ rasterAria }}', foot=iff('hasRawScale', '<div class="foot" data-tour="raw-scale"><span class="m">{{ rawLo }}</span><span class="scale" style="background: {{ rawRamp }}"></span><span class="m">{{ rawHi }}</span><span class="mut">{{ rawCap }}</span></div>'), head='<span class="hv" data-tour="raster-view">' + chips('rViewChips', aria='Raster or raw traces', small=True) + '</span>')
P_TRACE = panel('trace', '', ('<div class="gh"><span>Pooled over</span><span class="m">{{ traceOf }}</span></div><p class="m">{{ traceUnit }}</p>'
    + row('Bin width', '{{ traceDt }}', 'wInfo') + row('Smoothing width', '{{ traceSigma }}', 'gInfo') + TIMEMORE), canvas='{{ timeAria }}')
P_ISI = panel('isi', '', ('<div class="gh"><span>Of</span><span class="m">{{ isiOf }}</span></div>'
    '<div class="row"><span class="lab">Window' + lib('libW') + '</span><input class="num" type="number" min="1" step="10" value="{{ isiW }}" onChange="{{ setIsiW }}" aria-label="ISI window, ms"><span class="m">ms</span>' + ib('isiWInfo') + '</div>'
    '<div class="row"><span class="lab">Bin' + lib('libB') + '</span><input class="num" type="number" min="0.1" step="0.5" value="{{ isiB }}" onChange="{{ setIsiB }}" aria-label="ISI bin, ms"><span class="m">ms</span>' + ib('isiBInfo') + '</div>'),
    canvas='The ISI distribution of the electrode picked')
P_BURSTS = panel('bursts', ('<p class="m" data-tour="bursts-count">{{ burstCount }}</p>'
    + iff('isList', '<table class="tbl" data-tour="bursts-list"><thead><tr><th>Start [s]</th><th>Duration [s]' + ib('durInfo') + '</th><th>Spikes' + ib('sizeInfo') + '</th></tr></thead><tbody>'
          '<sc-for list="{{ burstRows }}" as="b" hint-placeholder-count="4"><tr onClick="{{ b.go }}" style="cursor: pointer"><td>{{ b.start }}</td><td>{{ b.dur }}</td><td>{{ b.size }}</td></tr></sc-for></tbody></table>'
          + iff('burstMore', '<p class="m">{{ burstMoreText }}</p>') + iff('burstNone', '<p class="m">no burst</p>') + iff('burstWait', '<p class="m">computing</p>'), 'true')
    + iff('isPerEl', '<table class="tbl" data-tour="bursts-per"><thead><tr><th>Electrode</th><th>Count' + ib('bcInfo') + '</th><th>Per min' + ib('brInfo') + '</th><th>Share' + ib('bsInfo') + '</th></tr></thead><tbody>'
          '<sc-for list="{{ perEl }}" as="b" hint-placeholder-count="4"><tr><td>{{ b.e }}</td><td>{{ b.count }}</td><td>{{ b.rate }}</td><td>{{ b.share }}</td></tr></sc-for></tbody></table>')),
    ('<div class="gh"><span>Show</span></div>' + chips('bViewChips', aria='Bursts view', small=True)), scroll=True)
P_SUMMARY = panel('summary', ('<p class="m" data-tour="summary-scope">{{ sumScope }}</p><sc-for list="{{ sumRows }}" as="r" hint-placeholder-count="5"><div class="row"><span class="lab">{{ r.label }}</span><span class="v">{{ r.v }}</span><span class="m">{{ r.unit }}</span>' + ib('r.info') + '</div></sc-for>'),
    ('<div class="grp"><button type="button" class="ch s" onClick="{{ copySummary }}">Copy the numbers</button><span class="m">{{ copiedText }}</span></div>'), scroll=True)
CENTRE = '<main class="centre" data-tour="centre" ref="{{ setCentre }}">' + P_PROBE + P_MAP + P_WELL + P_STATS + P_RASTER + P_TRACE + P_TRAIN + P_ISI + P_BURSTS + P_SUMMARY + '</main>'

STATUS = ('<footer class="status" data-tour="status"><span class="mono" data-tour="status-rec">{{ statusRec }}</span><span class="mono mut">{{ statusSpan }}</span>'
          '<div class="grp" data-tour="status-state" style="flex-wrap: nowrap"><sc-for list="{{ stateChips }}" as="c" hint-placeholder-count="4"><button type="button" class="sc" onClick="{{ c.go }}">{{ c.label }}</button></sc-for></div>'
          '<span class="grow"></span><canvas class="pm" ref="{{ setCv.status }}" aria-hidden="true"></canvas><span data-tour="status-job" role="status">{{ statusJob }}</span></footer>')
OVER = ('<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>'
        '<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">'
        '<p class="m">{{ tTitle }} · {{ tCount }}</p><p class="rn" style="font-size: 15px">{{ tStepTitle }}</p><p class="xp">' + seg('tTextS') + '</p>'
        '<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="note" style="color: var(--accent)">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>'
        '<div class="grp"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tDo }}" style="background: var(--accent); color: var(--on-accent); border-color: var(--accent)">Do it for me</button></sc-if>'
        '<sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="ch" onClick="{{ tNext }}">Next</button></sc-if>'
        '<sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="ch" onClick="{{ tEnd }}">End</button></div></div></sc-if>')
BARX = iff('hasBarX', '<div class="barx" data-tour="explain-card" role="region" aria-label="Explanation">' + xcard('barX') + '</div>')
MARKUP = ('<div class="an pal-{{ pal }} f-{{ font }}" ref="{{ setRoot }}">' + TOP + RECMENU + WFMENU + LAYERMENU + PALMENU + '<div class="body" style="grid-template-columns: {{ bodyCols }}">'
          + RAIL + SHEET + CENTRE + '</div>' + BARX + STATUS + OVER + '</div>')
assert '@' not in MARKUP, [l for l in MARKUP.split('>') if '@' in l][:3]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "mode": {"editor": "enum", "options": ["Culture", "Spikes", "Bursts"], "default": "Culture"},
         "page": {"editor": "enum", "options": ["none", "meta", "state", "settings", "params", "arrange", "tours"], "default": "none"},
         "preset": {"editor": "enum", "options": ["Culture", "Spikes", "Bursts"], "default": "Culture"},
         "font": {"editor": "enum", "options": ["Lato", "Lora"], "default": "Lato"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Data analysis: the culture, the spikes, the bursts</title>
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
out = OUT + '/Analysis.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; explanations from', final_p, '; ids from the stub:', len(fallback))
