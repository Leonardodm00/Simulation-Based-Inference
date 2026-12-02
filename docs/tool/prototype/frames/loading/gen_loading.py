#!/usr/bin/env python3
"""The dotted waves (contract V17 amended and V16.7, D-242 and D-247).

waves.js is a plain script defining one global, `Waves`.  Another frame's generator inlines it with its palettes:

    sys.path.insert(0, "<repo>/docs/tool/prototype/frames/loading")
    import gen_loading
    js = gen_loading.waves_script()          # waves.js + "Waves.palettes = {...};" (from ../shared/palettes.json)

This script also writes the demo frame, Waves-Demo.dc.html: a band of the front page's proportions with six
stand-in step circles and names on the page's own ground, in the four palettes, motion on and off.  (The three
Loading-A/B/C frames of the first round are no longer written: D-247 gave the loading screen a clean ground.)

Run:  python3 gen_loading.py [outdir]        (default /home/claude/work/frames_d232/load)
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "shared"))
OUT = "/home/claude/work/frames_d232/load"
LABELS = {"forest": "Forest", "teal": "Teal", "rose": "Rose", "olive": "Olive"}
STEPS = ["Recordings", "Processing", "Features", "Simulation", "Training", "Results"]   # stand-ins
BAND_H, R_CIRCLE, FADE = 360, 40, 80


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def palettes():
    return json.loads(read(os.path.join(SHARED, "palettes.json")))


def waves_script():
    """waves.js with the palettes attached (Waves.palettes), ready to inline in a <script> or a component's code."""
    src = "\n".join(l for l in read(os.path.join(HERE, "waves.js")).splitlines() if not l.startswith("if (typeof module !== 'undefined')"))
    return src + "\nWaves.palettes = %s;\n" % json.dumps(palettes()["palettes"], separators=(",", ":"), sort_keys=True)


DEMO_JS = r"""
const PALS = __PALS__;
const ORDER = __ORDER__;
class Component extends DCLogic {
_cur() { const s = this.state || {}, p = this.props || {};
  return { pal: s.pal || (PALS[p.palette] ? p.palette : 'forest'), motion: s.motion != null ? s.motion : p.motion !== false,
    version: s.version || p.version || 'C' }; }
// the quiet zones from the stand-ins' boxes, in css px of the canvas: 1.3 radii round each circle; round each name,
// its half-width
_quiet() { const cv = this._cv; if (!cv || !cv.getBoundingClientRect) return [];
  const b = cv.getBoundingClientRect(), out = [];
  (this._circles || []).forEach((el) => { if (!el) return; const r = el.getBoundingClientRect(); out.push({ x: r.left + r.width / 2 - b.left, y: r.top + r.height / 2 - b.top, r: 1.3 * r.width / 2 }); });
  (this._names || []).forEach((el) => { if (!el) return; const r = el.getBoundingClientRect(); out.push({ x: r.left + r.width / 2 - b.left, y: r.top + r.height / 2 - b.top, r: Math.max(r.width / 2, r.height) + 6 }); });
  return out; }
_sync() { const c = this._cur(), p = this.props || {};
  if (!this._cv) return;
  if (!this._w || this._w.options().version !== c.version) { if (this._w) this._w.destroy();
    this._w = Waves.mount(this._cv, { palette: c.pal, ground: 'page', version: c.version, motion: c.motion, fade: __FADE__, quiet: this._quiet(), at: typeof p.at === 'number' ? p.at : undefined });
    if (typeof window !== 'undefined') window.__waves = this._w; return; }
  this._w.setPalette(c.pal); this._w.setMotion(c.motion); this._w.setQuiet(this._quiet()); this._w.setTime(typeof p.at === 'number' ? p.at : null); }
componentDidMount() { this._sync();
  if (typeof window !== 'undefined' && window.addEventListener) { this._rs = () => { if (this._w) { this._w.setQuiet(this._quiet()); this._w.resize(); } }; window.addEventListener('resize', this._rs); } }
componentDidUpdate(pp) { const p = this.props || {};
  if (pp && (pp.palette !== p.palette || pp.motion !== p.motion || pp.version !== p.version)) { this.setState({ pal: null, motion: null, version: null }); return; }
  this._sync(); }
componentWillUnmount() { if (this._w) this._w.destroy(); this._w = null; if (this._rs && typeof window !== 'undefined') window.removeEventListener('resize', this._rs); }
_fn(k, f) { this._fns = this._fns || {}; if (!this._fns[k]) this._fns[k] = f; return this._fns[k]; }
renderVals() {
  const c = this._cur(), P = PALS[c.pal];
  this._circles = this._circles || []; this._names = this._names || [];
  const btn = (on) => 'height: 30px; padding: 0 11px; border-radius: 15px; font-family: Lato, system-ui, sans-serif; font-size: 12px; cursor: pointer; '
    + (on ? 'background: #2E2D2B; color: #F7F6F3; border: 1px solid #2E2D2B; font-weight: 700' : 'background: #FBFAF8; color: #2E2D2B; border: 1px solid #A9A59E; font-weight: 400');
  const opt = (key, val, label) => ({ label, pressed: c[key] === val ? 'true' : 'false', style: btn(c[key] === val), click: this._fn(key + '|' + val, () => this.setState({ [key]: val })) });
  return {
    pageStyle: 'min-height: 100vh; margin: 0; background: ' + P.ground + '; color: ' + P.ink + '; font-family: Lato, system-ui, sans-serif',
    lineStyle: 'position: absolute; left: 8%; right: 8%; top: ' + (BAND_H / 2 - 20) + 'px; height: 2px; background: ' + P.line,
    steps: STEPS.map((name, i) => ({ name,
      circleStyle: 'box-sizing: border-box; width: ' + 2 * R_CIRCLE + 'px; height: ' + 2 * R_CIRCLE + 'px; border-radius: 50%; border: 2px solid ' + (i < 2 ? P.accent : P.ink) + '; background: ' + (i < 2 ? P.accent : P.ground) + '; color: ' + (i < 2 ? P.on : P.ink) + '; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 700',
      num: String(i + 1),
      setC: this._fn('c' + i, (el) => { this._circles[i] = el; }), setN: this._fn('n' + i, (el) => { this._names[i] = el; }) })),
    setCv: this._fn('cv', (el) => { if (!el) { if (this._w) this._w.destroy(); this._w = null; this._cv = null; return; } this._cv = el; }),
    pals: ORDER.map((k) => opt('pal', k, PALS[k].label)), motions: [opt('motion', true, 'On'), opt('motion', false, 'Off')],
    versions: [opt('version', 'C', 'C (blurred)'), opt('version', 'A', 'A (sharp)'), opt('version', 'B', 'B (paler)')],
    mutedStyle: 'color: ' + P.muted + '; font-size: 13px'
  };
}
}
"""


def demo():
    pals = palettes()
    P = pals["palettes"]
    for k in P:
        P[k]["label"] = LABELS[k]
    btns = lambda lst: ('<sc-for list="{{ %s }}" as="o"><button type="button" aria-pressed="{{ o.pressed }}" onClick="{{ o.click }}" '
                        'style="{{ o.style }}">{{ o.label }}</button></sc-for>' % lst)
    group = lambda name, lst, tour: ('<div role="group" aria-label="%s" data-tour="%s" style="display: flex; align-items: center; gap: 6px">'
                                     '<span style="color: #5E5A55; margin-right: 2px">%s</span>%s</div>' % (name, tour, name, btns(lst)))
    body = ('<div style="{{ pageStyle }}">'
            '<div style="padding: 28px 40px 8px"><div style="font-size: 22px; font-weight: 700">Workflow</div>'
            '<div style="{{ mutedStyle }}">Stand-in of the front page\'s flow of steps, for the waves behind it</div></div>'
            '<div data-tour="band" style="position: relative; height: %dpx">'
            '<canvas id="flow-bg" ref="{{ setCv }}" aria-hidden="true" style="position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; display: block"></canvas>'
            '<div style="{{ lineStyle }}"></div>'
            '<div style="position: absolute; inset: 0; display: flex; justify-content: space-around; align-items: center; padding: 0 4%%">'
            '<sc-for list="{{ steps }}" as="s"><div style="display: flex; flex-direction: column; align-items: center; gap: 12px; margin-top: 30px">'
            '<div ref="{{ s.setC }}" style="{{ s.circleStyle }}">{{ s.num }}</div>'
            '<div ref="{{ s.setN }}" style="font-size: 14px; font-weight: 700">{{ s.name }}</div></div></sc-for></div></div>'
            '<div role="region" aria-label="Preview aid, not part of the page" data-tour="aid" style="box-sizing: border-box; height: 52px; display: flex; '
            'align-items: center; gap: 22px; padding: 0 16px; margin-top: 24px; background: #E8E6E2; border-top: 1px solid #B9B5AE; color: #2E2D2B; font-size: 12px; '
            'overflow-x: auto; white-space: nowrap"><span style="font-weight: 700">Preview aid</span>'
            % BAND_H
            + group("Palette", "pals", "aid-palette") + group("Motion", "motions", "aid-motion") + group("Version", "versions", "aid-version")
            + '</div></div>')
    consts = ("const BAND_H = %d, R_CIRCLE = %d;\nconst STEPS = %s;\n" % (BAND_H, R_CIRCLE, json.dumps(STEPS)))
    js = (waves_script() + consts + DEMO_JS.replace("__PALS__", json.dumps(P, separators=(",", ":"), sort_keys=True))
          .replace("__ORDER__", json.dumps(pals["order"])).replace("__FADE__", str(FADE)))
    assert "{{" not in js and "</script" not in js and "__PALS__" not in js and "__FADE__" not in js
    props = json.dumps({"palette": {"editor": "enum", "options": pals["order"], "default": "forest"},
                        "motion": {"editor": "boolean", "default": True},
                        "version": {"editor": "enum", "options": ["C", "A", "B"], "default": "C"},
                        "$preview": {"width": 1440, "height": 900}})
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The dotted waves behind the flow of steps (demo)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap">
<style>
body{margin:0}
button:focus-visible{outline:2px solid #1F5FBF;outline-offset:2px}
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>%s</script>
</body>
</html>
""" % (body, props, js)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "Waves-Demo.dc.html")
    with io.open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(demo())
    print(path)


if __name__ == "__main__":
    main()
