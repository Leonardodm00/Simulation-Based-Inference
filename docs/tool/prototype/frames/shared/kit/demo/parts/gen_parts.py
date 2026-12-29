"""Generates KitParts.dc.html: ONE page (not a panel layout) dressed entirely with the kit's exported parts -- the top bar,
Settings, cards with chips, segments and a typed field, an "i", the status marks, the stepper, Problems, the tutorials list
and the coach card (kitExamplePage, below) -- the kit's parts used OUTSIDE a kit layout (README.md, "Added 2026-12-02 (7)"), as the
front page and the model builder take them: kit_build.parts_css() in the style, kit_build.parts_js() in the script,
each part mounted into an element given by a ref. Usage: python3 gen_parts.py [out_dir]
(default /home/claude/work/frames_d232/kit)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE.rstrip('/'))))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/kit'
MARKUP = """<div class="kt-tokens pal-forest" ref="{{ setRoot }}" style="min-height: 100vh; background: var(--ground)"></div>"""
# The page: every exported part together, mounted from ONE element (the "kit look" of a page that is not a panel layout)
SCRIPT = r"""
var PARTS_TOURS = @TOURS@;
function kitExamplePage(root) { var doc = root.ownerDocument, set = { layer: 'standard', explain: false, motion: true, palette: 'forest' }; kitApplySettings(root, set);
  var bar = kitTopbar(root, { name: 'Front page', model: 'cortical_9el_v2', items: [{ text: 'project cortical', tour: 'top-project' }], layouts: '', settings: { value: set,
    onChange: function (k, v) { if (k !== 'page') { set[k] = v; kitApplySettings(root, set); } }, page: { title: 'Front page', items: [{ id: 'logo', label: 'Play the opening logo again' }, { id: 'edit', label: 'Edit the layouts of the steps', on: false }] } } });
  var grid = doc.createElement('main'); grid.className = 'kt-grid'; root.appendChild(grid);
  var par = kitCard(doc, 'Parameters', { tour: 'card-params', explain: { title: 'Parameters', parts: [{ head: 'What it is', paras: ['The values the run uses; the band level is stored as a fraction and shown in percent.'] }] } }), lvl = kitField(doc, { label: 'Band level', value: 0.95, range: [0.5, 0.999], display: { factor: 100, unit: '%' }, tour: 'field-level' });
  par.kitBody.appendChild(kitRow(doc, 'Band level', [0.9, 0.95, 0.99].map(function (v) { return kitChip(doc, Math.round(v * 100) + ' %', { on: v === 0.95, onClick: function () { lvl.kitSet(v); } }); }).concat([lvl])));
  var tfF = kitTextField(doc, { label: 'Project folder', value: '/home/you/sbi-projects/cortical', mono: true, id: 'project-folder', placeholder: 'a folder on this computer', onCommit: function (v) { tfF.kitUpdate({ problem: /^\//.test(v) ? '' : 'Write the folder\u2019s full path, starting with /.' }); } });
  par.kitBody.appendChild(kitRow(doc, 'Project folder', [tfF]));
  par.kitBody.appendChild(kitRow(doc, 'Project name', [kitTextField(doc, { label: 'Project name', value: 'cortical copy', id: 'project-name', problem: 'A project name has no spaces: use cortical_copy.' })]));
  par.kitBody.appendChild(kitRow(doc, 'Where the run is performed', [kitSeg(doc, [{ v: 'local', label: 'This computer' }, { v: 'hpc', label: 'The cluster' }], 'local', null, { label: 'Where the run is performed', tour: 'route' })])); grid.appendChild(par);
  var st = kitCard(doc, 'States', { tour: 'card-states' }); st.kitBody.appendChild(kitRow(doc, 'The eight states', ['notrun', 'waiting', 'running', 'done', 'stale', 'failed', 'blocked', 'flagged'].map(function (k) { return kitStatusIcon(doc, k, { reason: k === 'blocked' ? 'waits for Embedding' : '' }); })));
  st.kitBody.appendChild(kitRow(doc, 'Information', [kitInfoButton(doc, { title: 'Discrepancy test', tour: 'part-info-i', parts: [{ head: 'What it is', paras: ['T = \u2016s_{obs} \u2212 s\u0304_{sim}\u2016^{2}, against the simulations.'] }, { head: 'Sources', sources: [{ text: 'Example, A. (2020). A paper.', tag: 'full', doi: '10.0000/example' }] }] })])); grid.appendChild(st);
  var run = kitCard(doc, 'Run', { tour: 'card-run' }), rr = doc.createElement('div'); rr.className = 'kt-row'; rr.appendChild(kitButton(doc, 'Run', { kind: 'primary', tour: 'run-go', disabled: true, title: 'Nothing to run: every chosen step is done' })); rr.appendChild(kitButton(doc, 'Steps and parameters', { kind: 'quiet' })); run.kitBody.appendChild(rr);
  var sp = doc.createElement('div'); sp.setAttribute('data-tour', 'run-stepper'); run.kitBody.appendChild(sp); kitStepper(sp, { steps: [{ id: 'a', name: 'Summaries', group: 'prep', groupName: 'Preparation', state: 'done', duration: 1.6 }, { id: 'b', name: 'Embedding', group: 'prep', state: 'running', elapsed: 0.8 }, { id: 'c', name: 'Predictive check', group: 'an', groupName: 'Analysis', state: 'blocked', reason: 'Waits for Embedding' }], total: 2.4, motion: set.motion });
  var pb = doc.createElement('div'); run.kitBody.appendChild(pb); kitProblems(pb, [{ id: 'smooth', severity: 'refuse', name: 'Smoothing', line: 'narrower than two bins', what: 'The smoothing is narrower than two bins.', why: 'A band narrower than two bins is noise.', fixes: [{ label: 'Set the smoothing to 0.5 s', patch: { smooth: 0.5 } }] }, { id: 'bins', severity: 'advice', name: 'Bins', line: 'few intervals per bin' }]); grid.appendChild(run);
  var tu = kitCard(doc, 'Tutorials', { tour: 'card-tours' }), runner = kitTourRunner({ tours: PARTS_TOURS, root: root, layer: function () { return set.layer; }, top: 46 }); kitTourList(tu.kitBody, PARTS_TOURS, function (id) { runner.start(id); }); grid.appendChild(tu);
  return { bar: bar, runner: runner }; }
class Component extends DCLogic {
  renderVals() { var self = this; return { setRoot: function (el) { if (el && !self._page) self._page = kitExamplePage(el); } }; }
}
"""
TOURS = {'tours': [{'id': 'parts', 'title': 'The parts', 'about': 'The settings, the information and the run, outside a layout.', 'minutes': 1, 'steps': [
    {'target': 'settings-open', 'title': 'Settings', 'text': 'The one settings menu of the tool, with this page\u2019s own section last.'},
    {'target': 'part-info-i', 'title': 'Information', 'text': 'The kit\u2019s information \u201ci\u201d.'},
    {'target': 'run-stepper', 'title': 'The run', 'text': 'The run stepper, as in every layout.'},
    {'target': 'part-nowhere', 'title': 'A missing target', 'text': 'This step\u2019s target is not on the page: no frame is drawn.'}]}]}


def main():
    css = kit_build.parts_css()
    code = kit_build.parts_js() + '\n' + SCRIPT.replace('@TOURS@', json.dumps(TOURS, ensure_ascii=True))
    assert '{{' not in code and '</script' not in code
    html = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Kit parts</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="%s">
<style>
body{margin:0}
.kt-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px;padding:12px;align-items:start}
%s
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":1440,"height":900}}'>
%s
</script>
</body>
</html>
""" % (kit_build.FONTS, css, MARKUP, code)
    out = os.path.join(OUT, 'KitParts.dc.html')
    open(out, 'w', encoding='utf8').write(html)
    print('written', out)


main()
