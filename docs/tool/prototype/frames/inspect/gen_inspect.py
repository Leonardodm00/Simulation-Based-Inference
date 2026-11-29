"""Generates project/Inspect.dc.html: the DATA INSPECTOR, a working screen (minimal look) where the user inspects each
recording of a folder: the probe coloured by a per-electrode statistic, selection, traces and spike trains, the
thresholds and the electrodes left out, and whether the regions can still be formed.
Inlined into the component: prep/prep_core.js (the illustrative recordings and the code's rules, read, not forked),
inspect_core.js, inspect_draw.js, shared/logo_spinner.js, shared/explain_rt.js with texts/explain.json (fallback per
id to shared/explain_stub.json), shared/names.json, shared/tour_rt.js with tours/inspect.tours.json, and the table of
SpikeInterface's noise chunks (si_slices.py, numpy). The look is the viewer's minimal one (viewer_mock/gen2.py PALETTES,
gen3.py: flat surfaces, hairlines, Inter / JetBrains Mono).  Usage: python3 gen_inspect.py [out_dir]"""
import json
import os
import sys

HERE = '/home/claude/work/proto/inspect/'
PROTO = '/home/claude/work/proto/'
SHARED = PROTO + 'shared/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/viewer_mock/project'
sys.path.insert(0, HERE)
import si_slices  # noqa: E402


def read(path):
    return open(path, encoding='utf8').read()


def body(src, start):
    return src[src.index(start):src.index('if (typeof module')].rstrip()


# the explanations: the final texts, each id falling back to the stub when the texts lack it
stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
final_p = PROTO + 'texts/explain.json'
final = json.load(open(final_p, encoding='utf8')) if os.path.isfile(final_p) else {'params': {}, 'names': stub.get('names', {})}
DB = {'names': final.get('names') or stub.get('names', {}), 'params': dict(stub.get('params', {}))}
DB['params'].update(final.get('params', {}))
fallback = sorted(k for k in DB['params'] if k not in final.get('params', {}))
slices = si_slices.table()
json.dump(slices, open(HERE + 'si_slices.json', 'w'))
PALS = {   # viewer_mock/gen2.py PALETTES (the minimal look), plus the canvas's derived tones
    'forest': dict(label='Forest', ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#0F4454', muted='#47656E', accent='#0F4454', on='#F5EFEA', flag='#A6461C', sel='rgba(15,68,84,.09)', band='#F5EFEA', low='#E8DDD3'),
    'teal': dict(label='Teal', ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#3F3838', muted='#5F5A57', accent='#1A6B67', on='#FFFFFF', flag='#AE3F2C', sel='rgba(26,107,103,.10)', band='#F5EFEA', low='#E8DDD3'),
    'rose': dict(label='Rose', ground='#000000', surface='#121212', line='#2C2C2C', ink='#F4ECEC', muted='#BBAAC0', accent='#E9BCB9', on='#000000', flag='#ED9E59', sel='rgba(233,188,185,.12)', band='#181818', low='#3A3436'),
    'olive': dict(label='Olive', ground='#000000', surface='#121212', line='#2C2C2C', ink='#ECE9E2', muted='#BDB7AB', accent='#8A9A5B', on='#000000', flag='#E27D60', sel='rgba(138,154,91,.16)', band='#181818', low='#363830'),
}
logic = read(HERE + 'inspect_logic.js')
parts = (('/*PREP_CORE*/', body(read(PROTO + 'prep/prep_core.js'), 'function prepCore() {')),
         ('/*CORE*/', body(read(HERE + 'inspect_core.js'), 'function inspectCore(')),
         ('/*SLICES*/', json.dumps(slices, separators=(',', ':'))),
         ('/*LOGO_SPINNER*/', body(read(SHARED + 'logo_spinner.js'), 'function logoSpinnerPoints(')),
         ('/*DRAW*/', body(read(HERE + 'inspect_draw.js'), 'function inspectDraw(')),
         ('/*EXPLAIN_RT*/', body(read(SHARED + 'explain_rt.js'), 'function explainFor(')),
         ('/*EXPLAIN_DB*/', json.dumps(DB, ensure_ascii=False, separators=(',', ':'))),
         ('/*NAMES*/', json.dumps(json.load(open(SHARED + 'names.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))),
         ('/*PALS*/', json.dumps(PALS, separators=(',', ':'))),
         ('/*TOUR_RT*/', body(read(SHARED + 'tour_rt.js'), 'function tourList(')),
         ('/*TOURS*/', json.dumps(json.load(open(PROTO + 'tours/inspect.tours.json', encoding='utf8')), ensure_ascii=False, separators=(',', ':'))))
for tok, val in parts:
    assert '{{' not in val and '</script' not in val, tok
    assert logic.count(tok) == 1, tok
    logic = logic.replace(tok, val)
for bad in ('{{', '</script'):
    assert bad not in logic, 'the logic contains %r' % bad

pal_css = '\n'.join('.pal-%s{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;--flag:%s;--sel:%s}'
                    % (k, v['ground'], v['surface'], v['line'], v['ink'], v['muted'], v['accent'], v['on'], v['flag'], v['sel']) for k, v in PALS.items())
MONO = "'JetBrains Mono',ui-monospace,monospace"
CSS = """body{margin:0}
a{color:var(--accent)}
@PALS@
sc-if,sc-for{display:contents}
.ins{position:relative;min-height:100vh;background:var(--ground);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:13px;-webkit-font-smoothing:antialiased;transition:background .4s,color .4s;display:flex;flex-direction:column}
.ins-top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;padding:8px 18px;border-bottom:1px solid var(--line)}
.ins-brand{font-size:15px;font-weight:600;letter-spacing:.01em}
.ins-sub{font-size:12px;color:var(--muted)}
.ins-grow{flex:1}
.ins-grp{display:flex;gap:4px;align-items:center;flex-wrap:wrap}
.ch{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;font-size:12.5px;padding:0 11px;min-height:38px;min-width:38px;border-radius:19px;cursor:pointer;text-decoration:none;box-sizing:border-box;transition:background .2s,color .2s,border-color .2s}
.ch:hover{border-color:var(--accent)}
.sw{display:inline-flex;align-items:center;gap:8px;background:none;border:0;color:var(--ink);font:inherit;font-size:12.5px;min-height:38px;cursor:pointer;padding:0 4px}
.sw-t{position:relative;width:36px;height:20px;border-radius:10px;transition:background .2s}
.sw-k{position:absolute;top:2px;width:16px;height:16px;border-radius:50%;background:var(--surface);transition:left .2s}
.dot{width:38px;height:38px;border-radius:50%;border:1px solid var(--line);cursor:pointer;display:grid;place-items:center;padding:0}
.dot>span{width:13px;height:13px;border-radius:50%}
.ins-body{flex:1;display:grid;min-height:0}
.side{border-right:1px solid var(--line);background:var(--surface);overflow-y:auto;padding:12px 14px 18px;box-sizing:border-box;max-height:calc(100vh - 56px)}
.side.r{border-right:0;border-left:1px solid var(--line)}
.col{display:flex;min-width:0;min-height:0}.col>.side,.col>.handle{flex:1;min-width:0}
.handle{background:var(--surface);border-right:1px solid var(--line);display:flex;justify-content:center;padding-top:10px}
.handle.r{border-right:0;border-left:1px solid var(--line)}
.sh{display:flex;align-items:center;gap:6px;margin:14px 0 6px}
.sh:first-child{margin-top:0}
.k{font-size:11px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);flex:1}
.ib{flex:none;width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:italic 600 13px Georgia,serif;cursor:pointer;padding:0}
.ib[aria-pressed=true]{border-color:var(--accent);background:var(--sel)}
.hb{width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;font-size:15px;cursor:pointer;padding:0}
.row{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:30px}
.v{font-family:@MONO@;font-size:12.5px;color:var(--accent)}
.m{font-family:@MONO@;font-size:11.5px;color:var(--muted)}
.tag{font-size:10.5px;letter-spacing:.04em;color:var(--muted);border:1px solid var(--line);border-radius:9px;padding:1px 7px}
.note{margin:4px 0 6px;font-size:12px;line-height:1.45;color:var(--muted)}
.rec{display:grid;grid-template-columns:1fr auto;gap:0 8px;width:100%;text-align:left;border:0;border-radius:10px;padding:6px 8px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px}
.rec:hover{background:var(--sel)}
.rn{font-weight:600;font-size:13px}
.rm{font-size:11.5px;color:var(--muted)}
.rng{width:100%;margin:2px 0;accent-color:var(--accent);min-height:30px}
.main{display:flex;flex-direction:column;min-width:0;padding:10px 16px 16px;gap:10px;box-sizing:border-box}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.probe-w{position:relative;height:46vh;min-height:300px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--surface)}
.trace-w{position:relative;height:30vh;min-height:220px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--surface)}
.cv{position:absolute;inset:0;width:100%;height:100%;display:block;outline:none;touch-action:none}
.cv:focus-visible{outline:2px solid var(--accent);outline-offset:-3px}
.scale{width:140px;height:10px;border-radius:5px;border:1px solid var(--line)}
.leg{display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--ink);margin-right:10px}
.tbl{width:100%;border-collapse:collapse;font-size:12px}
.tbl th{font-weight:600;color:var(--muted);text-align:right;padding:2px 4px;border-bottom:1px solid var(--line)}
.tbl th:first-child,.tbl td:first-child{text-align:left}
.tbl td{font-family:@MONO@;text-align:right;padding:3px 4px;border-bottom:1px solid var(--line)}
.tw{max-height:240px;overflow:auto}
.hist-w{position:relative;height:96px;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.flag{color:var(--flag)}
.xcard{border:1px solid var(--line);border-radius:12px;padding:10px 14px;background:var(--surface)}
.xl{margin:10px 0 2px;font-size:10.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.xp{margin:0;font-size:13px;line-height:1.5}
.ring{position:fixed;z-index:6;pointer-events:none;border:2px solid var(--accent);border-radius:12px;transition:left .3s,top .3s,width .3s,height .3s}
.coach{position:fixed;z-index:7;padding:12px 14px;box-sizing:border-box;overflow-y:auto;background:var(--surface);border:1px solid var(--line);border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.tmenu{position:absolute;z-index:6;top:58px;right:18px;width:400px;max-height:70vh;overflow-y:auto;padding:14px;box-sizing:border-box;background:var(--surface);border:1px solid var(--line);border-radius:14px}
.titem{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;text-align:left;width:100%;border:0;border-radius:10px;padding:8px;color:var(--ink);font:inherit;cursor:pointer;min-height:42px;background:transparent}
.titem:hover{background:var(--sel)}
sub,sup{font-size:.72em;line-height:0}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media (max-width:1100px){.ins-body{display:flex !important;flex-direction:column}.side{max-height:none;border:0;border-bottom:1px solid var(--line)}.handle{border:0;border-bottom:1px solid var(--line);padding:4px}.main{order:-1}}
@media (prefers-reduced-motion:reduce){.ring,.sw-t,.sw-k,.ch,.ins{transition:none}}""".replace('@PALS@', pal_css).replace('@MONO@', MONO)


def seg(lst, var='g'):
    """Text with _{sub} and ^{sup} parts as inline segments (builder/gen_builder.py seg)."""
    return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">'
            '<span>{{ %s.t }}</span></sc-if><sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.t }}</sub></sc-if>'
            '<sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.t }}</sup></sc-if></sc-for>' % (lst, var, var, var, var, var, var, var))


def ib(v):
    return ('<sc-if value="{{ %s.show }}" hint-placeholder-val="{{ false }}"><button type="button" class="ib" aria-label="{{ %s.aria }}" '
            'aria-pressed="{{ %s.on }}" onClick="{{ %s.go }}">i</button></sc-if>' % (v, v, v, v))


def chips(lst, var, tour=None, aria='', extra=''):
    t = ' data-tour="%s"' % tour if tour else ''
    return ('<div class="ins-grp" role="group" aria-label="%s"%s><sc-for list="{{ %s }}" as="%s" hint-placeholder-count="3">'
            '<button type="button" class="ch" aria-pressed="{{ %s.on }}" aria-disabled="{{ %s.dis }}" onClick="{{ %s.pick }}" '
            'style="background: {{ %s.bg }}; color: {{ %s.fg }}; border-color: {{ %s.bd }}; opacity: {{ %s.op }}">{{ %s.label }}%s</button></sc-for></div>'
            % (aria, t, lst, var, var, var, var, var, var, var, var, var, extra))


def expl(text_hole, cls='note'):
    return '<sc-if value="{{ explOn }}" hint-placeholder-val="{{ false }}"><p class="%s">{{ %s }}</p></sc-if>' % (cls, text_hole)


STATTAG = '<sc-if value="{{ q.hasTag }}" hint-placeholder-val="{{ false }}"><span class="tag">{{ q.tag }}</span></sc-if>'
TOP = """<header class="ins-top">
<div><div class="ins-brand">Data inspector</div><div class="ins-sub">{{ layerName }} · {{ recName }} · <span class="tag">illustrative</span></div></div>
@LAYERS@
@MODES@
<div class="ins-grow"></div>
<button type="button" class="sw" data-tour="explain-switch" role="switch" aria-checked="{{ explOn }}" onClick="{{ toggleExpl }}"><span class="sw-t" style="background: {{ explTrack }}"><span class="sw-k" style="left: {{ explKnob }}"></span></span><span>{{ explLabel }}</span></button>
<button type="button" class="ch" data-tour="pause" aria-pressed="{{ paused }}" onClick="{{ togglePause }}">{{ pauseLabel }}</button>
<button type="button" class="ch" data-tour="tutorials" aria-expanded="{{ tourMenuOn }}" onClick="{{ toggleMenu }}">Tutorials</button>
<div class="ins-grp" data-tour="links"><a class="ch" href="PrepBench.dc.html">Preprocessing workbench</a><a class="ch" href="Preprocess.dc.html">How preprocessing works</a><a class="ch" href="Main.dc.html">Viewer</a></div>
<div class="ins-grp" role="group" aria-label="Palette" data-tour="palettes"><sc-for list="{{ palettes }}" as="p" hint-placeholder-count="4"><button type="button" class="dot" aria-label="{{ p.name }} palette" aria-pressed="{{ p.on }}" onClick="{{ p.pick }}" style="background: {{ p.ground }}; box-shadow: 0 0 0 2px {{ p.ring }}"><span style="background: {{ p.accent }}"></span></button></sc-for></div>
</header>""".replace('@LAYERS@', chips('layerChips', 'q', 'layers', 'Layer of use')).replace('@MODES@', chips('modeChips', 'q', 'modes', 'Model'))

LEFT = """<div class="col" data-tour="left-edge"><sc-if value="{{ leftOpen }}" hint-placeholder-val="{{ true }}"><aside class="side" aria-label="The folder and its recordings" data-tour="left-panel">
<div class="sh"><span class="k">Data</span><button type="button" class="hb" aria-label="Hide the left panel" onClick="{{ hideLeft }}">‹</button></div>
<div data-tour="source">@SOURCE@
<sc-if value="{{ isSynth }}" hint-placeholder-val="{{ false }}"><p class="m">{{ synthLabel }}</p>@SYNTHNOTE@</sc-if></div>
<div data-tour="folder"><div class="sh"><span class="k">Folder</span>@FOLDERI@</div><div class="row"><span class="v">{{ folder }}</span><span class="tag">{{ folderTag }}</span></div>@FOLDERNOTE@</div>
<div data-tour="recordings"><div class="sh"><span class="k">Recordings</span>@RECI@@KINDI@</div>
<div role="listbox" aria-label="Recordings in the folder"><sc-for list="{{ recItems }}" as="r" hint-placeholder-count="6"><button type="button" class="rec" role="option" aria-selected="{{ r.on }}" onClick="{{ r.pick }}" style="background: {{ r.bg }}"><span class="rn">{{ r.name }}</span><sc-if value="{{ r.hasBadge }}" hint-placeholder-val="{{ false }}"><span class="tag">{{ r.badge }}</span></sc-if><span class="rm">{{ r.kind }} · {{ r.meta }}</span></button></sc-for></div></div>
<div data-tour="span"><div class="sh"><span class="k">Span</span>@SPANI@</div>
<div class="row"><span class="v">{{ spanText }}</span><span class="m">{{ spanLen }}</span></div>
<label class="m">start</label><input class="rng" type="range" min="0" max="{{ spanMax }}" step="{{ spanStep }}" value="{{ t0 }}" onChange="{{ setT0 }}" aria-label="Start of the span, s">
<label class="m">end</label><input class="rng" type="range" min="0" max="{{ spanMax }}" step="{{ spanStep }}" value="{{ t1 }}" onChange="{{ setT1 }}" aria-label="End of the span, s">
<button type="button" class="ch" aria-pressed="{{ spanIsWhole }}" onClick="{{ spanWhole }}">Whole recording</button>@SPANNOTE@</div>
<div data-tour="saved"><div class="sh"><span class="k">Saved results</span>@CACHEI@</div>
<div class="row"><span class="m">{{ cachePath }}</span><sc-if value="{{ hasCacheTag }}" hint-placeholder-val="{{ false }}"><span class="tag">{{ cacheTag }}</span></sc-if></div>
<div class="row"><span>Recording</span><span class="m">{{ provRec }}</span></div><div class="row"><span>Statistics</span><span class="m">{{ provStats }}</span></div>
<button type="button" class="ch" data-tour="recompute" aria-disabled="{{ recomputeDis }}" onClick="{{ recompute }}">Recompute</button>@CACHENOTE@</div>
<div data-tour="probe-facts"><div class="sh"><span class="k">Probe</span></div>
<div class="row"><span>Grid width</span><span class="v">{{ gridText }}</span>@GRIDI@</div><div class="row"><span>Pitch</span><span class="v">{{ pitchText }}</span>@PITCHI@</div></div>
</aside></sc-if>
<sc-if value="{{ leftClosed }}" hint-placeholder-val="{{ false }}"><div class="handle"><button type="button" class="hb" aria-label="Show the left panel" onClick="{{ showLeft }}">›</button></div></sc-if></div>"""
for tok, val in (('@SOURCE@', chips('sourceChips', 'q', None, 'Data source')), ('@SYNTHNOTE@', expl('synthNote')), ('@FOLDERI@', ib('folderInfo')),
                 ('@FOLDERNOTE@', expl('folderNote')), ('@RECI@', ib('recInfo')), ('@KINDI@', ib('kindInfo')), ('@SPANI@', ib('spanInfo')),
                 ('@SPANNOTE@', expl('spanNote')), ('@CACHEI@', ib('cacheInfo')), ('@CACHENOTE@', expl('cacheNote')), ('@GRIDI@', ib('gridInfo')), ('@PITCHI@', ib('pitchInfo'))):
    LEFT = LEFT.replace(tok, val)

CENTRE = """<main class="main">
<div class="bar" data-tour="stat-chips"><span class="k" style="flex: none">Colour by</span><sc-for list="{{ statChips }}" as="q" hint-placeholder-count="6"><button type="button" class="ch" aria-pressed="{{ q.on }}" onClick="{{ q.pick }}" style="background: {{ q.bg }}; color: {{ q.fg }}; border-color: {{ q.bd }}">{{ q.label }}@STATTAG@</button></sc-for>@STATI@</div>
<div class="bar" data-tour="scale"><span>{{ statName }}</span><sc-if value="{{ hasScale }}" hint-placeholder-val="{{ true }}"><span class="m">{{ scaleLo }}</span><span class="scale" style="background: {{ scaleBg }}"></span><span class="m">{{ scaleHi }}</span></sc-if><span class="m">{{ statUnit }}</span><span class="tag">{{ statSpan }}</span><sc-if value="{{ isBurst }}" hint-placeholder-val="{{ false }}"><span class="tag">not defined yet</span></sc-if></div>
<div class="probe-w" data-tour="probe"><canvas class="cv" ref="{{ setProbe }}" tabindex="0" role="img" aria-label="{{ probeAria }}"></canvas></div>
<div class="bar" data-tour="legend"><sc-for list="{{ legend }}" as="l" hint-placeholder-count="5"><span class="leg"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="{{ l.svg }}" fill="none" stroke="{{ l.col }}" stroke-width="1.6" stroke-dasharray="{{ l.dash }}"></path></svg>{{ l.label }} <span class="v">{{ l.count }}</span></span></sc-for></div>
<div class="bar" data-tour="sel-tools"><button type="button" class="ch" onClick="{{ selAll }}">All</button><button type="button" class="ch" onClick="{{ selNone }}">None</button><button type="button" class="ch" onClick="{{ selInvert }}">Invert</button><span class="m">{{ selCount }}</span><div class="ins-grow"></div>
<div class="ins-grp" data-tour="probe-zoom" role="group" aria-label="Probe view"><span class="k" style="flex: none">Probe</span><button type="button" class="ch" aria-label="Zoom the probe in" aria-disabled="{{ pZoomMaxOn }}" onClick="{{ pZoomIn }}">+</button><button type="button" class="ch" aria-label="Zoom the probe out" aria-disabled="{{ pFitOn }}" onClick="{{ pZoomOut }}">−</button><button type="button" class="ch" aria-pressed="{{ pFitOn }}" onClick="{{ pFit }}">Fit</button><span class="v">{{ pZoomText }}</span></div></div>
@PROBEHOW@@ZOOMHOW@
<div class="bar" data-tour="trace-tools">@VIEW@<span class="m">{{ rowNote }}</span><sc-if value="{{ hasSpikeLegend }}" hint-placeholder-val="{{ true }}"><span class="leg" data-tour="dot-legend"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="4" fill="var(--accent)" stroke="var(--surface)" stroke-width="1.5"></circle></svg>{{ spikeLegend }}</span></sc-if><div class="ins-grow"></div>
<div class="ins-grp" data-tour="time-zoom" role="group" aria-label="Time view"><button type="button" class="ch" aria-label="Pan back" onClick="{{ scrollL }}">‹</button><span class="v">{{ winText }}</span><button type="button" class="ch" aria-label="Pan on" onClick="{{ scrollR }}">›</button><button type="button" class="ch" aria-label="Zoom in" aria-disabled="{{ tMinOn }}" onClick="{{ zoomIn }}">+</button><button type="button" class="ch" aria-label="Zoom out" aria-disabled="{{ tFitOn }}" onClick="{{ zoomOut }}">−</button><button type="button" class="ch" aria-pressed="{{ tFitOn }}" onClick="{{ winSpan }}">Fit</button><span class="m">{{ limitText }}</span></div></div>
<sc-if value="{{ hasTrNote }}" hint-placeholder-val="{{ false }}"><p class="m">{{ trNote }}</p></sc-if>
<div class="trace-w" data-tour="traces"><canvas class="cv" ref="{{ setTraces }}" tabindex="0" role="img" aria-label="{{ tracesAria }}"></canvas></div>
@TRACEHOW@
<sc-if value="{{ xOn }}" hint-placeholder-val="{{ false }}"><section class="xcard" data-tour="explain" aria-live="polite"><div class="row"><strong>@XNAME@</strong><sc-if value="{{ xHasUnit }}" hint-placeholder-val="{{ false }}"><span class="m">unit: {{ xUnit }}</span></sc-if><button type="button" class="ch" onClick="{{ xClose }}">Close</button></div>
<sc-for list="{{ xSections }}" as="x" hint-placeholder-count="4"><p class="xl">{{ x.label }}</p><p class="xp">@XTEXT@</p></sc-for></section></sc-if>
<p class="m">{{ illus }}</p>@ILLUSNOTE@
</main>"""
for tok, val in (('@STATTAG@', STATTAG), ('@STATI@', ib('statInfo')), ('@PROBEHOW@', expl('probeHow')), ('@ZOOMHOW@', expl('zoomHow')), ('@VIEW@', chips('viewChips', 'q', None, 'Trace view')),
                 ('@TRACEHOW@', expl('traceHow')), ('@XNAME@', seg('xNameS')), ('@XTEXT@', seg('x.textS')), ('@ILLUSNOTE@', expl('illusNote'))):
    CENTRE = CENTRE.replace(tok, val)

RIGHT = """<div class="col" data-tour="right-edge"><sc-if value="{{ rightOpen }}" hint-placeholder-val="{{ true }}"><aside class="side r" aria-label="The selected electrodes and the regions" data-tour="right-panel">
<div class="sh"><button type="button" class="hb" aria-label="Hide the right panel" onClick="{{ hideRight }}">›</button><span class="k">Selected electrodes</span><span class="m">{{ statsSpanText }}</span></div>
<div data-tour="table"><div class="tw"><table class="tbl"><thead><tr><th>Electrode</th><sc-for list="{{ colHead }}" as="h" hint-placeholder-count="5"><th>{{ h.label }}@HI@</th></sc-for></tr></thead>
<tbody><sc-for list="{{ tRows }}" as="t" hint-placeholder-count="3"><tr style="background: {{ t.bg }}"><td>{{ t.id }}</td><sc-for list="{{ t.cells }}" as="c" hint-placeholder-count="5"><td>{{ c.v }}</td></sc-for></tr></sc-for></tbody></table></div>
<sc-if value="{{ tEmpty }}" hint-placeholder-val="{{ false }}"><p class="m">none selected</p></sc-if><sc-if value="{{ tMore }}" hint-placeholder-val="{{ false }}"><p class="m">{{ tMoreText }}</p></sc-if>
<sc-if value="{{ showBurstLine }}" hint-placeholder-val="{{ true }}"><div class="row"><span>Burst statistic</span><span class="tag">{{ burstText }}</span>@BURSTI@</div></sc-if></div>
<sc-if value="{{ showThr }}" hint-placeholder-val="{{ false }}"><div data-tour="thresholds"><div class="sh"><span class="k">Thresholds</span><span class="tag">{{ thrTag }}</span></div>
<div class="row"><span>Lower threshold</span><span class="v">{{ thetaText }}</span>@THETAI@</div>
<sc-if value="{{ editThr }}" hint-placeholder-val="{{ false }}"><input class="rng" type="range" min="0" max="2" step="0.01" value="{{ theta }}" onChange="{{ setTheta }}" aria-label="Lower threshold, Hz"></sc-if>
<div class="row"><span>Upper threshold</span><span class="tag">{{ maxTag }}</span><span class="v">{{ maxText }}</span>@MAXI@</div>
<sc-if value="{{ editThr }}" hint-placeholder-val="{{ false }}">@MAXCHIPS@</sc-if>
<sc-if value="{{ maxOn }}" hint-placeholder-val="{{ false }}"><input class="rng" type="range" min="0.5" max="20" step="0.1" value="{{ max }}" onChange="{{ setMaxV }}" aria-label="Upper threshold, Hz"></sc-if>
<div class="hist-w" data-tour="hist"><canvas class="cv" ref="{{ setHist }}" role="img" aria-label="Histogram of the electrodes’ mean rates with the two thresholds"></canvas></div>@HISTNOTE@@THRNOTE@</div></sc-if>
<sc-if value="{{ showExcl }}" hint-placeholder-val="{{ true }}"><div data-tour="exclusion"><div class="sh"><span class="k">Excluded</span><span class="tag">{{ exclTag }}</span>@EXCLI@</div>
<div class="bar"><button type="button" class="ch" aria-disabled="{{ excludeDis }}" onClick="{{ exclude }}">Exclude selected</button><button type="button" class="ch" onClick="{{ include }}">Include selected</button></div>
<div class="row"><span class="v">{{ exclCount }}</span></div>
<sc-if value="{{ hasExcl }}" hint-placeholder-val="{{ false }}"><div class="bar"><sc-for list="{{ exclItems }}" as="x" hint-placeholder-count="3"><button type="button" class="ch" aria-label="Include electrode {{ x.label }}" onClick="{{ x.pick }}">{{ x.label }} ×</button></sc-for></div></sc-if>@EXCLNOTE@</div></sc-if>
<div data-tour="regions"><div class="sh"><span class="k">Into the regions</span>@REGIN@@REGIE@</div>
<div class="row"><span class="v">{{ keptText }}</span><span class="m">{{ thetaRo }}</span>@REGIT@</div><div class="row"><span class="m">{{ regSub }}</span></div>
<div class="row"><span>{{ regLine }}</span></div>
<sc-if value="{{ regRefused }}" hint-placeholder-val="{{ false }}"><p class="m flag" role="alert">{{ refusalShort }}</p>@REFUSAL@</sc-if>@REGNOTE@</div>
<sc-if value="{{ isAuthor }}" hint-placeholder-val="{{ false }}"><div data-tour="author-line"><div class="sh"><span class="k">Configuration</span></div><p class="m" style="color: var(--ink)">{{ authorShort }}</p><sc-if value="{{ explOn }}" hint-placeholder-val="{{ false }}"><p class="note" style="color: var(--ink)">{{ authorLine }}</p></sc-if></div></sc-if>
</aside></sc-if>
<sc-if value="{{ rightClosed }}" hint-placeholder-val="{{ false }}"><div class="handle r"><button type="button" class="hb" aria-label="Show the right panel" onClick="{{ showRight }}">‹</button></div></sc-if></div>"""
for tok, val in (('@HI@', ib('h.info')), ('@BURSTI@', ib('burstInfo')), ('@THETAI@', ib('thetaInfo')), ('@MAXI@', ib('maxInfo')),
                 ('@MAXCHIPS@', chips('maxChips', 'q', None, 'Upper threshold')), ('@HISTNOTE@', expl('histNote').replace('{{ histNote }}', seg('histNoteS'))),
                 ('@THRNOTE@', expl('thrNote')), ('@EXCLI@', ib('exclInfo')), ('@EXCLNOTE@', expl('exclNote')), ('@REGIN@', ib('regInfoN')), ('@REGIT@', ib('regInfoT')), ('@REGIE@', ib('regInfoE')),
                 ('@REFUSAL@', expl('refusalText', 'note flag')), ('@REGNOTE@', expl('regNote'))):
    RIGHT = RIGHT.replace(tok, val)

OVER = """<sc-if value="{{ tourMenuOn }}" hint-placeholder-val="{{ false }}"><div class="tmenu" role="dialog" aria-label="Tutorials">
<p class="k">Tutorials</p><p class="note">@TDATA@</p>
<sc-for list="{{ tourItems }}" as="t" hint-placeholder-count="6"><button type="button" class="titem" onClick="{{ t.start }}"><span class="v">{{ t.minutes }}</span><span class="rn">{{ t.title }}</span><span></span><span class="rm">{{ t.about }} · {{ t.steps }}</span></button></sc-for>
<button type="button" class="ch" onClick="{{ toggleMenu }}">Close</button></div></sc-if>
<sc-if value="{{ ringOn }}" hint-placeholder-val="{{ false }}"><div class="ring" aria-hidden="true" style="left: {{ ringX }}px; top: {{ ringY }}px; width: {{ ringW }}px; height: {{ ringH }}px"></div></sc-if>
<sc-if value="{{ tourOn }}" hint-placeholder-val="{{ false }}"><div class="coach" role="dialog" aria-label="{{ tTitle }}" aria-live="polite" style="left: {{ coachX }}px; top: {{ coachY }}px; width: {{ coachW }}px; max-height: {{ coachH }}px">
<p class="k">{{ tTitle }} · {{ tCount }}</p><p class="rn" style="font-size: 16px">{{ tStepTitle }}</p><p class="xp">@TTEXT@</p>
<sc-if value="{{ tWaiting }}" hint-placeholder-val="{{ false }}"><p class="note" style="color: var(--accent)">Waiting for you: do it in the page, or let the tour do it.</p></sc-if>
<div class="bar"><sc-if value="{{ tHasAction }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tDo }}" style="background: var(--accent); color: var(--on-accent); border-color: var(--accent)">Do it for me</button></sc-if><sc-if value="{{ tCanBack }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tBack }}">Back</button></sc-if><sc-if value="{{ tCanNext }}" hint-placeholder-val="{{ true }}"><button type="button" class="ch" onClick="{{ tNext }}">Next</button></sc-if><sc-if value="{{ tCanFinish }}" hint-placeholder-val="{{ false }}"><button type="button" class="ch" onClick="{{ tEnd }}">Finish</button></sc-if><button type="button" class="ch" onClick="{{ tEnd }}">End</button></div>
</div></sc-if>""".replace('@TDATA@', seg('tourDataS')).replace('@TTEXT@', seg('tTextS'))

MARKUP = ('<div class="ins pal-{{ pal }}" ref="{{ setRoot }}">' + TOP + '<div class="ins-body" style="grid-template-columns: {{ gridCols }}">'
          + LEFT + CENTRE + RIGHT + '</div>' + OVER + '</div>')
assert '@' not in MARKUP.replace('aria-label', ''), [l for l in MARKUP.split('\n') if '@' in l][:3]

PROPS = {"palette": {"editor": "enum", "options": ["rose", "olive", "forest", "teal"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "model": {"editor": "enum", "options": ["loaded", "preparing"], "default": "loaded"},
         "$preview": {"width": 1440, "height": 900}}
HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Data inspector: each recording of the folder, its probe, its electrodes</title>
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
out = OUT + '/Inspect.dc.html'
open(out, 'w', encoding='utf8').write(HTML)
print('written', out, len(HTML), 'bytes; explanations from', final_p, '; ids from the stub:', len(fallback))
