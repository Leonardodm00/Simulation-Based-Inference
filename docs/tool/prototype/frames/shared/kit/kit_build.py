"""The kit's generator helper (contract GD0): writes ONE self-contained .dc.html from the kit's sources, inlined
unchanged, and a layout's own sources. A layout's generator calls build(); nothing of the shell is written by a layout.

    import sys; sys.path.insert(0, '<frames>/shared/kit'); import kit_build
    kit_build.build(title='Kit demo', layout_js=['demo_layout.js'], data=data_dict, tours=tours_dict,
                    out='/path/KitDemo.dc.html', props={'example': {...}})

What is inlined, in this order, into the component's script: KIT_PALS (shared/palettes.json), KIT_COLORS
(kit_colors.json), KIT_ARRS (shared/arrangements.json), KIT_TOURS (the layout's tours, the format of
shared/tour_rt.js), KIT_DATA (the layout's data), shared/logo_spinner.js, shared/tour_rt.js, kit_draw.js, kit_view.js,
kit_nav.js, the layout's files (which define kitLayout(kit)), then kit_core.js (the class Component). Each file's
trailing `if (typeof module ...` line is dropped. The markup is kit_markup.html with its macros expanded
(@ICON_*@, @SEG(list,var)@, @PROWS(list)@, @SROWS(list)@); the stylesheet is the palettes' classes and kit.css. ASCII only."""
import json
import os

KIT = os.path.dirname(os.path.abspath(__file__)) + '/'
SHARED = os.path.dirname(KIT.rstrip('/')) + '/'
MONO = "'JetBrains Mono',ui-monospace,monospace"
FONTS = 'https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap'


def read(path):
    return open(path, encoding='utf8').read()


def strip_module(src):
    i = src.rfind('if (typeof module')
    return src[:i].rstrip() + '\n' if i >= 0 else src


def jdump(o):
    return json.dumps(o, ensure_ascii=True, separators=(',', ':'))


def pal_css():
    P = json.load(open(SHARED + 'palettes.json', encoding='utf8'))
    out = []
    for k in P['order']:
        p = P['palettes'][k]
        v = {'ground': p['ground'], 'surface': p['surface'], 'line': p['line'], 'ink': p['ink'], 'muted': p['muted'], 'accent': p['accent'],
             'on-accent': p['on'], 'flag': p['flag'], 'hair': p['hair'], 'hair2': p['hair2'], 'sel': p['sel'], 'shadow': p['shadow'],
             'accent2': p['accent2'], 'accent3': p['accent3'], 'ok': p['ok']}
        out.append('.pal-%s{%s}' % (k, ';'.join('--%s:%s' % kv for kv in v.items())))
    return '\n'.join(out)


ICON16 = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="%s" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"></path></svg>'
ICON20 = '<svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="%s" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></svg>'
# icons of one weight and size (16 px, stroke 1.4); the three dots of "more" are drawn as round caps of a zero-length
# stroke at width 2.2 so that they weigh as the others' lines
ICONS = {
    'GEAR': 'M8 5.6a2.4 2.4 0 1 0 .01 0z M8 1.6v1.9 M8 12.5v1.9 M1.6 8h1.9 M12.5 8h1.9 M3.5 3.5l1.3 1.3 M11.2 11.2l1.3 1.3 M3.5 12.5l1.3-1.3 M11.2 4.8l1.3-1.3',
    'INFO': ICON16 % 'M8 2.6a5.4 5.4 0 1 0 .01 0z M8 7.3v4 M8 5.1v.05',
    'PARAMS': ICON16 % 'M2.5 4.5h11 M2.5 8h11 M2.5 11.5h11 M5.5 3v3 M10.5 6.5v3 M7 10v3',
    'MORE': '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3.6 8h.01 M8 8h.01 M12.4 8h.01" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"></path></svg>',
    'CLOSE': ICON16 % 'M4 4l8 8 M12 4l-8 8',
    'RESET': ICON16 % 'M3.2 8a4.8 4.8 0 1 0 1.4-3.4 M3.2 2.8v2.6h2.6',
    'FOLD': ICON16 % 'M6 4l4 4-4 4',
    'UNFOLD': ICON20 % 'M12 5l-5 5 5 5',
    'RUN': 'M6 4.5l9 5.5-9 5.5z',
    'WARN': ICON16 % 'M8 2.6l5.9 10.4H2.1z M8 6.6v3 M8 11.3v.05',
}


def seg(lst, var):
    """The markup of a text's segments (kitSegs in kit_parts.js): plain text, <sub>, <sup>, and in a mark its own marks, one
    level. lst: the hole of the list, var: the loop's name. For the kit's markup (@SEG(list,var)@) and a page's own."""
    def level(l, v, inner):
        return ('<sc-for list="{{ %s }}" as="%s" hint-placeholder-count="1"><sc-if value="{{ %s.pl }}" hint-placeholder-val="{{ true }}">{{ %s.t }}</sc-if>'
                '<sc-if value="{{ %s.sub }}" hint-placeholder-val="{{ false }}"><sub>{{ %s.h }}%s</sub></sc-if><sc-if value="{{ %s.sup }}" hint-placeholder-val="{{ false }}"><sup>{{ %s.h }}%s</sup></sc-if></sc-for>'
                % (l, v, v, v, v, v, inner, v, v, inner))
    return level(lst, var, level(var + '.kids', var + 'k', '').replace('hint-placeholder-count="1"', 'hint-placeholder-count="0"'))


# the controls of a parameter's row, by kind: the same in a panel's list, in the Run panel (PROWS) and in Settings (SROWS)
PCTL = ('<div class="kt-pr2"><sc-if value="{{ pr.isSlider }}" hint-placeholder-val="{{ true }}"><input type="range" class="kt-range" aria-label="{{ pr.name }}" min="{{ pr.min }}" max="{{ pr.max }}" step="{{ pr.step }}" value="{{ pr.value }}" disabled="{{ pr.dis }}" onChange="{{ pr.onRange }}"></sc-if>'
         '<sc-if value="{{ pr.openOn }}" hint-placeholder-val="{{ false }}"><span class="kt-note kt-grow">{{ pr.openNote }}</span></sc-if>'
         '<sc-if value="{{ pr.isNumChips }}" hint-placeholder-val="{{ false }}"><div class="kt-row kt-grow"><sc-for list="{{ pr.opts }}" as="pn" hint-placeholder-count="3"><button type="button" class="kt-chip" aria-pressed="{{ pn.on }}" disabled="{{ pn.dis }}" title="{{ pn.title }}" onClick="{{ pn.pick }}">{{ pn.label }}</button></sc-for></div></sc-if>'
         '<sc-if value="{{ pr.isNum }}" hint-placeholder-val="{{ true }}"><input class="kt-num" aria-label="{{ pr.numAria }}" aria-invalid="{{ pr.hasErr }}" aria-describedby="{{ pr.errId }}" value="{{ pr.numText }}" disabled="{{ pr.dis }}" onChange="{{ pr.onNumType }}" onKeyDown="{{ pr.onNumKey }}" onBlur="{{ pr.onNumCommit }}"></sc-if>'
         '<sc-if value="{{ pr.isChoice }}" hint-placeholder-val="{{ false }}"><div class="kt-row"><sc-for list="{{ pr.opts }}" as="po" hint-placeholder-count="2"><button type="button" class="kt-chip" aria-pressed="{{ po.on }}" disabled="{{ po.dis }}" title="{{ po.title }}" onClick="{{ po.pick }}">{{ po.label }}</button></sc-for></div></sc-if>'
         '<sc-if value="{{ pr.isIds }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-btn kt-sm" disabled="{{ pr.idsClearDis }}" onClick="{{ pr.idsClear }}">Clear</button></sc-if>'
         '<sc-if value="{{ pr.isBool }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-chip" aria-pressed="{{ pr.boolOn }}" disabled="{{ pr.dis }}" onClick="{{ pr.toggle }}">{{ pr.boolLabel }}</button></sc-if></div>')

PROWS = ('<sc-for list="{{ %s }}" as="pr" hint-placeholder-count="2"><div class="kt-prow" id="{{ pr.domId }}" data-tour="{{ pr.tour }}">'
         '<div class="kt-pr1"><span class="kt-pn"><i class="{{ pr.markCls }}" style="visibility: {{ pr.markVis }}" title="{{ pr.markTitle }}"></i>{{ pr.name }}<sc-if value="{{ pr.exOn }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-ib kt-exi" data-tour="{{ pr.exTour }}" aria-label="{{ pr.exAria }}" title="{{ pr.exAria }}" aria-pressed="{{ pr.exPressed }}" onClick="{{ pr.exToggle }}">' + ICONS['INFO'] + '</button></sc-if><sc-if value="{{ pr.ownOn }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-ib kt-exi" data-tour="{{ pr.ownTour }}" aria-label="{{ pr.ownAria }}" title="{{ pr.ownAria }}" disabled="{{ pr.ownDis }}" onClick="{{ pr.ownReset }}">' + ICONS['RESET'] + '</button></sc-if></span><span class="kt-pv">{{ pr.valText }}</span></div>'
         '<sc-if value="{{ pr.exShow }}" hint-placeholder-val="{{ false }}"><div class="kt-exbox" role="note"><sc-for list="{{ pr.exSecs }}" as="xs" hint-placeholder-count="1"><p class="kt-dl">{{ xs.head }}</p><p class="kt-dp">' + seg('xs.segs', 'xg') + '</p></sc-for></div></sc-if>'
         '<sc-if value="{{ pr.notFixed }}" hint-placeholder-val="{{ true }}">' + PCTL +
         '</sc-if>'
         '<sc-if value="{{ pr.whyOn }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ pr.whys }}" as="pw" hint-placeholder-count="1"><p class="kt-note kt-why">{{ pw.text }}</p></sc-for></sc-if>'
         '<sc-if value="{{ pr.hasErr }}" hint-placeholder-val="{{ false }}"><p class="kt-perr" id="{{ pr.errId }}" role="alert">{{ pr.err }}</p></sc-if>'
         '<div class="kt-pr3"><sc-if value="{{ pr.notFixed }}" hint-placeholder-val="{{ true }}"><span>default {{ pr.defText }}</span></sc-if><sc-if value="{{ pr.isFixed }}" hint-placeholder-val="{{ false }}"><span class="kt-fixed" title="{{ pr.fixedWhy }}">fixed</span></sc-if><span class="kt-pk" title="{{ pr.key }}">{{ pr.key }}</span></div></div></sc-for>')

# a parameter's full row in the Settings view (README (16)): name and key; the controls, the value, its default and its range; what it does
SROWS = ('<sc-for list="{{ %s }}" as="pr" hint-placeholder-count="2"><div class="kt-srow" id="{{ pr.domId }}" data-tour="{{ pr.tour }}" tabindex="-1">'
         '<div class="kt-s1"><span class="kt-pn"><i class="{{ pr.markCls }}" style="visibility: {{ pr.markVis }}" title="{{ pr.markTitle }}"></i><span>{{ pr.name }}</span></span><sc-if value="{{ pr.keyOn }}" hint-placeholder-val="{{ false }}"><span class="kt-skey" title="{{ pr.key }}">{{ pr.key }}</span></sc-if></div>'
         '<div class="kt-s2"><sc-if value="{{ pr.ctlOn }}" hint-placeholder-val="{{ true }}">' + PCTL + '</sc-if>'
         '<div class="kt-sval"><span class="kt-pv">{{ pr.valText }}</span><sc-if value="{{ pr.sameOn }}" hint-placeholder-val="{{ true }}"><span>default</span></sc-if>'
         '<sc-if value="{{ pr.changedOn }}" hint-placeholder-val="{{ false }}"><span>default {{ pr.defText }}</span></sc-if><sc-if value="{{ pr.backOn }}" hint-placeholder-val="{{ false }}"><button type="button" class="kt-ib kt-exi" data-tour="{{ pr.backTour }}" aria-label="{{ pr.backAria }}" title="{{ pr.backAria }}" disabled="{{ pr.backDis }}" onClick="{{ pr.back }}">' + ICONS['RESET'] + '</button></sc-if>'
         '<sc-if value="{{ pr.fixedOn }}" hint-placeholder-val="{{ false }}"><span>fixed: {{ pr.fixedWhy }}</span></sc-if><sc-if value="{{ pr.rangeOn }}" hint-placeholder-val="{{ false }}"><span class="kt-srg">range {{ pr.range }}</span></sc-if></div>'
         '<sc-if value="{{ pr.idsOn }}" hint-placeholder-val="{{ false }}"><p class="kt-note kt-mono">{{ pr.idsText }}</p></sc-if>'
         '<sc-if value="{{ pr.whyOn }}" hint-placeholder-val="{{ false }}"><sc-for list="{{ pr.whys }}" as="pw" hint-placeholder-count="1"><p class="kt-note kt-why">{{ pw.text }}</p></sc-for></sc-if>'
         '<sc-if value="{{ pr.hasErr }}" hint-placeholder-val="{{ false }}"><p class="kt-perr" id="{{ pr.errId }}" role="alert">{{ pr.err }}</p></sc-if></div>'
         '<div class="kt-s3"><sc-for list="{{ pr.exAll }}" as="xa" hint-placeholder-count="1"><p class="{{ xa.cls }}">' + seg('xa.segs', 'xg') + '</p></sc-for></div></div></sc-for>')


def pick(v):
    """The markup of one choice from a long list (_pickVals in kit_core.js; README (14), K-a). v: the hole of its values."""
    box = ('role="combobox" aria-expanded="true" aria-controls="{{ @V@.listId }}" aria-activedescendant="{{ @V@.active }}" aria-label="{{ @V@.name }}" data-tour="{{ @V@.inTour }}" onKeyDown="{{ @V@.key }}"')
    return ('<div class="kt-pick"><button type="button" class="kt-btn kt-sm kt-pkb" data-tour="{{ @V@.tour }}" aria-haspopup="listbox" aria-expanded="{{ @V@.exp }}" aria-label="{{ @V@.aria }}" title="{{ @V@.aria }}" disabled="{{ @V@.none }}" onClick="{{ @V@.toggle }}"><span class="kt-pkl">{{ @V@.label }}</span>'
            '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 3.5l3 3 3-3" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"></path></svg></button>'
            '<sc-if value="{{ @V@.open }}" hint-placeholder-val="{{ false }}"><div class="kt-pkx"><sc-if value="{{ @V@.long }}" hint-placeholder-val="{{ false }}"><span class="kt-cl">Search</span><input class="kt-text" ' + box + ' value="{{ @V@.q }}" onChange="{{ @V@.type }}"></sc-if>'
            '<sc-if value="{{ @V@.short }}" hint-placeholder-val="{{ false }}"><div class="kt-pkf" tabindex="0" ' + box + '></div></sc-if>'
            '<div class="kt-pks" id="{{ @V@.listId }}" role="listbox" aria-label="{{ @V@.name }}"><sc-for list="{{ @V@.rows }}" as="pko" hint-placeholder-count="3"><sc-if value="{{ pko.isGroup }}" hint-placeholder-val="{{ false }}"><p class="kt-seth">{{ pko.label }}</p></sc-if>'
            '<sc-if value="{{ pko.isOpt }}" hint-placeholder-val="{{ true }}"><button type="button" tabindex="-1" role="option" class="{{ pko.cls }}" id="{{ pko.domId }}" aria-selected="{{ pko.on }}" disabled="{{ pko.dis }}" title="{{ pko.title }}" onClick="{{ pko.take }}"><span class="kt-mk">{{ pko.mark }}</span><span class="kt-pkl">{{ pko.label }}</span></button></sc-if></sc-for>'
            '<sc-if value="{{ @V@.nothing }}" hint-placeholder-val="{{ false }}"><p class="kt-note" role="status">Nothing matches</p></sc-if></div></div></sc-if></div>').replace('@V@', v)


def trial(settings, m):
    """TRIAL (SPEC 106.3): the markup with the Settings view replaced by one of three versions, 'path', 'board', 'sheet' (kit_trial.*)."""
    import re
    T = dict(q.split('\n', 1) for q in ('\n' + read(KIT + 'kit_trial.html')).split('\n@@')[1:])
    T = {k: v.strip('\n') for k, v in T.items()}
    i = m.index('<div class="kt-prb"')
    T['prob'] = m[i:m.index('</div></sc-if></div></sc-for></div></sc-if>', i)] + '</div></sc-if></div>'
    v = T[settings] + '\n' + T['common']
    for _ in range(4):
        v = re.sub(r'@(MARK|WHERE|ICO)\(([\w.]+)\)@', lambda g: T[g.group(1).lower()].replace('@V@', g.group(2)), v)
        v = re.sub(r'@(NAME|NUM|OPTS|OTHER|ERR|INFO|GO|SIDE|CHIP|PROB|LOCKSVG)@', lambda g: T[g.group(1).lower()], v)
    a, z = m.index('<main class="kt-setv"'), m.index('</main>', m.index('<main class="kt-setv"')) + len('</main>')
    return m[:a] + v + m[z:]


def markup(settings=None):
    m = read(KIT + 'kit_markup.html')
    if settings:
        m = trial(settings, m)
    for k, v in ICONS.items():
        m = m.replace('@ICON_%s@' % k, v)
    import re
    m = re.sub(r'@PROWS\(([\w.]+)\)@', lambda g: PROWS % g.group(1), m)
    m = re.sub(r'@SROWS\(([\w.]+)\)@', lambda g: SROWS % g.group(1), m)
    m = re.sub(r'@PICK\(([\w.]+)\)@', lambda g: pick(g.group(1)), m)
    m = re.sub(r'@SEG\(([\w.]+),(\w+)\)@', lambda g: seg(g.group(1), g.group(2)), m)
    assert '@' not in m.replace('&#183;', ''), m[m.index('@') - 80:m.index('@') + 80]
    return m


def kit_commit():
    """U2: the kit's commit short id (the last commit that touched this folder), '+' when the folder has changes not committed."""
    import subprocess
    try:
        h = subprocess.run(['git', '-C', KIT, 'log', '-1', '--format=%h', '--', '.'], capture_output=True, text=True).stdout.strip()
        d = subprocess.run(['git', '-C', KIT, 'status', '--porcelain', '--', '.'], capture_output=True, text=True).stdout.strip()
        return (h or 'unknown') + ('+' if d else '')
    except Exception:
        return 'unknown'


def illustrative_project():
    """U4: the ONE illustrative content of the frames (illustrative_project.json)."""
    return json.load(open(KIT + 'illustrative_project.json', encoding='utf8'))


def subject_options(ids=None):
    """The subject chooser's options from the illustrative project: [{id, name, batch}], all recordings or those named."""
    P = illustrative_project()
    out = [{'id': r['id'], 'name': r['id'], 'batch': b['label']} for b in P['batches'] for r in b['recordings']]
    return [o for o in out if ids is None or o['id'] in ids]


def explain_db():
    """U13: the shared explanations (shared/explain_stub.json, then frames/texts/explain.json where it holds an id)."""
    stub = json.load(open(SHARED + 'explain_stub.json', encoding='utf8'))
    db = {'params': dict(stub.get('params', {})), 'names': dict(stub.get('names', {}))}
    tx = os.path.join(os.path.dirname(SHARED.rstrip('/')), 'texts', 'explain.json')
    if os.path.isfile(tx):
        t = json.load(open(tx, encoding='utf8'))
        db['params'].update(t.get('params', {}))
        db['names'].update(t.get('names', {}))
    return db


def placeholder_model(n=None):
    """The ONE placeholder model of the frames (placeholder_model.json; D-241): every layout shows these names. A layout
    with fewer parameters takes the first n."""
    M = json.load(open(KIT + 'placeholder_model.json', encoding='utf8'))
    M = {'name': M['name'], 'placeholder': True, 'parameters': M['parameters'][:n] if n else M['parameters']}
    return M


def names():
    """U11: shared/names.json (the Layouts menu's entries, the states' names, ...)."""
    return json.load(open(SHARED + 'names.json', encoding='utf8'))


def parts_css():
    """The kit's CSS for the parts used outside a kit layout (2026-12-02 (7)): the palettes' classes (.pal-<name>) and
    kit.css. Put it in the page's <style>; give an ancestor of the parts the classes `kt-tokens pal-<name>`."""
    return pal_css() + '\n' + read(KIT + 'kit.css').replace('@MONO@', MONO)


def parts_js():
    """The kit's script for the parts used outside a kit layout: KIT_PALS, KIT_NAMES, the spinner, the tours' runtime,
    kit_parts.js (with the formatter, kitFormat()) and kit_stepper.js. Inline it before the page's own component."""
    return '\n'.join(['var KIT_PALS = %s;' % jdump(json.load(open(SHARED + 'palettes.json', encoding='utf8'))), 'var KIT_NAMES = %s;' % jdump(names()),
                      strip_module(read(SHARED + 'logo_spinner.js')), strip_module(read(SHARED + 'tour_rt.js')),
                      strip_module(read(KIT + 'kit_parts.js')), strip_module(read(KIT + 'kit_stepper.js'))])


def script(layout_js, data, tours):
    parts = ['var KIT_COMMIT = %s;' % jdump(kit_commit()), 'var KIT_PROJECT = %s;' % jdump(illustrative_project()), 'var KIT_EXPLAIN = %s;' % jdump(explain_db()),
             strip_module(read(SHARED + 'explain_rt.js')),
             'var KIT_PALS = %s;' % jdump(json.load(open(SHARED + 'palettes.json', encoding='utf8'))),
             'var KIT_COLORS = %s;' % jdump(json.load(open(KIT + 'kit_colors.json', encoding='utf8'))),
             'var KIT_ARRS = %s;' % jdump(json.load(open(SHARED + 'arrangements.json', encoding='utf8'))),
             'var KIT_TOURS = %s;' % jdump(tours or {'tours': []}),
             'var KIT_DATA = %s;' % jdump(data),
             strip_module(read(SHARED + 'logo_spinner.js')), strip_module(read(SHARED + 'tour_rt.js')),
             'var KIT_NAMES = %s;' % jdump(names()), strip_module(read(KIT + 'kit_parts.js')),
             strip_module(read(KIT + 'kit_draw.js')), strip_module(read(KIT + 'kit_stepper.js')), strip_module(read(KIT + 'kit_probe.js')), strip_module(read(KIT + 'kit_view.js')), strip_module(read(KIT + 'kit_nav.js'))]
    for f in layout_js:
        parts.append(strip_module(read(f)))
    parts.append(read(KIT + 'kit_core.js'))
    code = '\n'.join(parts)
    for bad in ('{{', '</script'):
        assert bad not in code, 'the script contains %r' % bad
    return code


def trial_js(settings):
    return "\nvar KIT_SETTINGS = '%s';\n" % settings + read(KIT + 'kit_trial.js') if settings else ''


def build(title, layout_js, data, out, tours=None, props=None, settings=None):
    assert settings in (None, 'path', 'board', 'sheet'), settings   # the trial of SPEC 106.3; None: the Settings view of README (16)
    css = pal_css() + '\n' + read(KIT + 'kit.css').replace('@MONO@', MONO) + (('\n' + read(KIT + 'kit_trial.css').replace('@MONO@', MONO)) if settings else '')
    P = {"palette": {"editor": "enum", "options": ["forest", "teal", "rose", "olive"], "default": "rose"},
         "layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "page": {"editor": "enum", "options": ["none", "arrange", "config", "tours"], "default": "none"},
         "font": {"editor": "enum", "options": ["Lato", "Lora"], "default": "Lato"},
         "explanations": {"editor": "boolean", "default": False},
         "route": {"editor": "enum", "options": ["local", "hpc"], "default": "local"},
         "$preview": {"width": 1440, "height": 900}}
    P.update(props or {})
    html = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>%s</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="%s">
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
""" % (title, FONTS, css, markup(settings), json.dumps(P, separators=(',', ':')), script(layout_js, data, tours) + trial_js(settings))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf8').write(html)
    return out
