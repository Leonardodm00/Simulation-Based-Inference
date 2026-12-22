#!/usr/bin/env python3
"""The opening on one background of waves (contract V18, D-249).

waves.js is a plain script defining one global, `Waves`.  Another frame's generator inlines it with its palettes:

    sys.path.insert(0, "<repo>/docs/tool/prototype/frames/loading")
    import gen_loading
    js = gen_loading.waves_script()          # waves.js + "Waves.palettes = {...};" (from ../shared/palettes.json)

Run as a script, it writes the demo frame Opening-Demo.dc.html: the three stages (the logo on the sharp waves, its
points absorbed into the wave, the page over the blurred waves) on a stand-in front page, with the real logo (its
data read from ../../viewer/gen3.py, its player from opening.js, unchanged) and a preview aid (palette, variant A / B, replay, a
scrubber over the sequence, motion).  The logo's data take minutes to compute: MAIN_LOGO_CACHE names a cache file
(default: the front page's, /home/claude/work/frames_d232/main/logo_cache.json, when it exists).

Run:  python3 gen_loading.py [outdir]        (default /home/claude/work/frames_d232/load2)
      python3 gen_loading.py --app [webdir]  the application's files (block 97): sbitool/web/opening.js, shared/logo.json
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "shared"))
VIEWER = os.path.normpath(os.path.join(HERE, "..", "..", "viewer"))
OUT = "/home/claude/work/frames_d232/load2"
CACHE = "/home/claude/work/frames_d232/main/logo_cache.json"
LABELS = {"forest": "Forest", "teal": "Teal", "rose": "Rose", "olive": "Olive"}
STEPS = ["Recordings", "Processing", "Features", "Simulation", "Training", "Results"]   # stand-ins
AID_H = 52            # the preview aid's height under the page [css px]
# the sequence [s]: the logo plays from 0 as on the front page; its points leave at T_ABS (the posterior held, the
# logo's last form); the page fades in from the absorption's end less PAGE_LEAD over PAGE_IN while the background
# racks to its blur over FOCUS_MS
SEQ = {"T_ABS": 12.2, "WORD": 1.0, "PAGE_LEAD": 0.3, "PAGE_IN": 1.0, "FOCUS_MS": 1000, "S_MAX": 20.0}


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def palettes():
    return json.loads(read(os.path.join(SHARED, "palettes.json")))


def waves_script():
    """waves.js with the palettes attached (Waves.palettes), ready to inline in a <script> or a component's code."""
    src = "\n".join(l for l in read(os.path.join(HERE, "waves.js")).splitlines() if not l.startswith("if (typeof module !== 'undefined')"))
    return src + "\nWaves.palettes = %s;\n" % json.dumps(palettes()["palettes"], separators=(",", ":"), sort_keys=True)


def opening_script():
    """opening.js (the global Opening), ready to inline after waves_script()."""
    return "\n".join(l for l in read(os.path.join(HERE, "opening.js")).splitlines() if not l.startswith("if (typeof module !== 'undefined')")) + "\n"


def logo_methods():
    """The logo's player as class methods: the text of opening.js between its two marks, unchanged."""
    src = read(os.path.join(HERE, "opening.js"))
    a, b = "//<LOGO_METHODS>\n", "//</LOGO_METHODS>"
    assert src.count(a) == 1 and src.count(b) == 1
    return src[src.index(a) + len(a):src.index(b)]


def app_files():
    """The application's two built files (block 97): {name under sbitool/web: text}.  opening.js: waves.js with the four
    palettes, then opening.js; shared/logo.json: the logo's data, as Main.dc.html inlines them."""
    head = "/* BUILT by docs/tool/prototype/frames/loading/gen_loading.py --app from waves.js, ../shared/palettes.json and opening.js: do not edit. */\n"
    return {"opening.js": head + waves_script() + opening_script(), "shared/logo.json": json.dumps(logo_parts()[0], separators=(",", ":")) + "\n"}


def logo_parts():
    if not os.environ.get("MAIN_LOGO_CACHE") and os.path.exists(CACHE):
        os.environ["MAIN_LOGO_CACHE"] = CACHE
    sys.path.insert(0, VIEWER)
    argv, sys.argv = sys.argv, [sys.argv[0]]
    try:
        import gen3
    finally:
        sys.argv = argv
    return gen3.LOGO, gen3.LOGO_METHODS.strip()


DEMO_JS = r"""
class Component extends DCLogic {
__LOGO_METHODS__
_cur() { const s = this.state || {}, p = this.props || {};
  return { pal: s.pal || (PALS[p.palette] ? p.palette : 'forest'), variant: s.variant || (p.variant === 'B' ? 'B' : 'A'),
    motion: s.motion != null ? s.motion : p.motion !== false, clean: !!p.clean }; }
_calm() { return !this._cur().motion || (typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
// the sequence's clock [s]: pinned (the scrubber, the prop at) or running from the origin
_s() { const p = this.props || {}; if (this._pin != null) return this._pin; if (typeof p.at === 'number') return p.at;
  const now = typeof performance !== 'undefined' ? performance.now() : Date.now(); if (this._origin == null) this._origin = now; return (now - this._origin) / 1000; }
// the logo's colours on the page's ground: its ink and accent
_logoInk() { const P = PALS[this._cur().pal]; return { ink: P.ink, acc: P.accent }; }
// the logo's last form as points for Waves.absorb, in css px of the background canvas
_points() { const cv = this._lcv, bg = this._bg; if (!cv || !bg || !cv.getBoundingClientRect) return null;
  const r = cv.getBoundingClientRect(), b = bg.getBoundingClientRect(), S = r.width, D = this._lgD(), calm = this._calm();
  const p = calm ? this._lgStill(D) : this._lgAt(D, SEQ.T_ABS), q = calm ? p : this._lgAt(D, SEQ.T_ABS + 0.05), f = S / 100, rr = S / 520 * 1.6, c = this._logoInk(), out = [];
  for (let i = 0; i < D.N; i++) { if (!(p.vis[i] > 0)) continue;
    out.push({ x: r.left - b.left + p.x[i] * f, y: r.top - b.top + p.y[i] * f, r: rr * D.r[i] * p.sz[i], color: p.m[i] >= 0.5 ? c.acc : c.ink,
      alpha: Math.max(D.o[i], p.tint[i] * 0.85) * p.vis[i], vx: (q.x[i] - p.x[i]) * f / 0.05, vy: (q.y[i] - p.y[i]) * f / 0.05 }); }
  return { pts: out, cx: r.left - b.left + S / 2, cy: r.top - b.top + S / 2, S }; }
// the background: mounted once, the logo's region quiet, the absorption and the rack of focus scheduled on the clock
_mountBg() { if (!this._bg || !this._lcv || typeof Waves === 'undefined') return;
  const c = this._cur(), P = this._points(); if (!P) return;
  if (!this._w) { this._w = Waves.mount(this._bg, { palette: c.pal, ground: 'page', version: c.variant, motion: c.motion, clock: () => this._s() });
    if (typeof window !== 'undefined') { window.__waves = this._w; window.__Waves = Waves; } }
  const q = [Waves.logoQuiet(P.cx, P.cy, P.S, P.pts.length)];
  if (this._word && this._word.getBoundingClientRect) { const r = this._word.getBoundingClientRect(), bb = this._bg.getBoundingClientRect();   // and under the word
    q.push({ x: r.left - bb.left + r.width / 2, y: r.top - bb.top + r.height / 2, r: r.width * 0.55 }); }
  this._w.setQuiet(q);
  this._w.absorb(P.pts, { start: SEQ.T_ABS });
  const pl = this._w.plan(); this._tEnd = pl.end; this._tPage = pl.end - SEQ.PAGE_LEAD;
  const light = !PALS[c.pal].dark, f = Waves.focusFor(light, this._bg.clientWidth || 1440);
  this._w.setFocus({ blur: 0, veil: 0 }, 0, -1e9); this._w.setFocus(f, SEQ.FOCUS_MS, this._tPage); }
// one loop for what the module does not draw: the logo before its points leave, the word, the page's fade
_loop() { if (this._raf || typeof requestAnimationFrame !== 'function') return;
  const tick = () => { this._raf = null; if (!this._on) return; this._frame(); this._raf = requestAnimationFrame(tick); };
  this._raf = requestAnimationFrame(tick); }
_frame() { const s = this._s(), calm = this._calm(), mj = (u) => { u = u < 0 ? 0 : u > 1 ? 1 : u; return u * u * u * (10 - 15 * u + 6 * u * u); };
  if (this._lcv) { const show = s < SEQ.T_ABS; if (this._lcv.style) this._lcv.style.visibility = show ? 'visible' : 'hidden';
    if (show) { const n = Math.round((this._lcv.clientWidth || 520) * ((typeof window !== 'undefined' && window.devicePixelRatio) || 1)); if (this._lcv.width !== n) { this._lcv.width = n; this._lcv.height = n; }
      if (!calm || this._lgStillDrawn !== this._cur().pal) { this._lgDraw(this._lcv, calm ? 0 : s, calm); this._lgStillDrawn = calm ? this._cur().pal : null; } } }
  if (this._word && this._word.style) this._word.style.opacity = String(1 - mj((s - SEQ.T_ABS) / SEQ.WORD));
  if (this._page && this._page.style && this._tPage != null) { const u = mj((s - this._tPage) / SEQ.PAGE_IN);
    this._page.style.opacity = String(u); this._page.style.transform = calm ? 'none' : 'translateY(' + (10 * (1 - u)).toFixed(2) + 'px)';
    this._page.style.pointerEvents = u > 0.5 ? 'auto' : 'none'; }
  if (this._read && this._lastRead !== Math.round(s * 10)) { this._lastRead = Math.round(s * 10); this._read.textContent = s.toFixed(1) + ' s';
    if (this._scrub && this._pin == null) this._scrub.value = String(Math.min(SEQ.S_MAX, s)); } }
componentDidMount() { this._on = true; this._mountBg(); this._loop();
  if (typeof window !== 'undefined' && window.addEventListener) { this._rs = () => { this._mountBg(); if (this._w) this._w.resize(); }; window.addEventListener('resize', this._rs); } }
componentDidUpdate(pp, ps) { const p = this.props || {};
  if (pp && (pp.palette !== p.palette || pp.motion !== p.motion || pp.variant !== p.variant)) { this.setState({ pal: null, motion: null, variant: null }); return; }
  const c = this._cur();
  if (this._w) { this._w.setPalette(c.pal); this._w.setVersion(c.variant); this._w.setMotion(c.motion); this._mountBg(); this._w.setTime(this._pin != null ? this._pin : typeof p.at === 'number' ? p.at : null); }
  this._lgStillDrawn = null; this._frame(); }
componentWillUnmount() { this._on = false; if (this._raf && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(this._raf); this._raf = null;
  if (this._w) this._w.destroy(); this._w = null; if (this._rs && typeof window !== 'undefined') window.removeEventListener('resize', this._rs); }
_fn(k, f) { this._fns = this._fns || {}; if (!this._fns[k]) this._fns[k] = f; return this._fns[k]; }
renderVals() {
  const c = this._cur(), P = PALS[c.pal];
  const btn = (on) => 'height: 30px; padding: 0 11px; border-radius: 15px; font-family: Lato, system-ui, sans-serif; font-size: 12px; cursor: pointer; '
    + (on ? 'background: #2E2D2B; color: #F7F6F3; border: 1px solid #2E2D2B; font-weight: 700' : 'background: #FBFAF8; color: #2E2D2B; border: 1px solid #A9A59E; font-weight: 400');
  const opt = (key, val, label) => ({ label, pressed: c[key] === val ? 'true' : 'false', style: btn(c[key] === val), click: this._fn(key + '|' + val, () => this.setState({ [key]: val })) });
  return {
    rootStyle: 'margin: 0; background: ' + P.ground + '; color: ' + P.ink + '; font-family: Lato, system-ui, sans-serif',
    screenStyle: 'position: relative; overflow: hidden; width: 100%; height: ' + (c.clean ? '100vh' : 'calc(100vh - ' + AID_H + 'px)') + '; background: ' + P.ground,
    logoVars: 'position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; --ink: ' + P.ink + '; --accent: ' + P.accent + '; color: ' + P.ink + '; pointer-events: none',
    barStyle: 'box-sizing: border-box; height: 56px; display: flex; align-items: center; gap: 18px; padding: 0 28px; background: ' + P.surface + '; border-bottom: 1px solid ' + P.line,
    mutedStyle: 'color: ' + P.muted + '; font-size: 13px',
    gearStyle: 'height: 36px; padding: 0 16px; border-radius: 18px; border: 1px solid ' + P.line + '; background: ' + P.surface + '; color: ' + P.ink + '; font-family: Lato, system-ui, sans-serif; font-size: 13px',
    steps: STEPS.map((name, i) => ({ name, num: String(i + 1),
      lineStyle: i === 0 ? 'display: none' : 'flex: 1 1 0; height: 2px; margin: 39px -21px 0; background: ' + P.line,
      circleStyle: 'box-sizing: border-box; width: 78px; height: 78px; border-radius: 50%; border: 2px solid ' + (i < 2 ? P.accent : P.ink) + '; background: ' + (i < 2 ? P.accent : P.ground)
        + '; color: ' + (i < 2 ? P.on : P.ink) + '; display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 700; position: relative' })),
    nameStyle: 'font-size: 15px; font-weight: 700; color: ' + P.ink,
    setBg: this._fn('bg', (el) => { this._bg = el; if (!el && this._w) { this._w.destroy(); this._w = null; } }),
    setLogo: this._fn('lg', (el) => { this._lcv = el; }), setWord: this._fn('wd', (el) => { this._word = el; }), setPage: this._fn('pg', (el) => { this._page = el; }),
    setRead: this._fn('rd', (el) => { this._read = el; }), setScrub: this._fn('sc', (el) => { this._scrub = el; }),
    aidOn: !c.clean,
    pals: ORDER.map((k) => opt('pal', k, LABELS[k])), variants: [opt('variant', 'A', 'A (full colour)'), opt('variant', 'B', 'B (paler)')],
    motions: [opt('motion', true, 'On'), opt('motion', false, 'Off')],
    replay: this._fn('replay', () => { this._pin = null; this._origin = null; this._lgStillDrawn = null; if (this._w) this._w.setTime(null); this._frame(); }),
    scrub: this._fn('scrub', (ev) => { const v = +((ev && ev.target && ev.target.value) || 0); this._pin = v; if (this._w) this._w.setTime(v); this._lgStillDrawn = null; this._frame(); }),
    smax: String(SEQ.S_MAX)
  };
}
}
"""


def demo(LOGO, METHODS):
    pals = palettes()
    btns = lambda lst: ('<sc-for list="{{ %s }}" as="o"><button type="button" aria-pressed="{{ o.pressed }}" onClick="{{ o.click }}" '
                        'style="{{ o.style }}">{{ o.label }}</button></sc-for>' % lst)
    group = lambda name, lst, tour: ('<div role="group" aria-label="%s" data-tour="%s" style="display: flex; align-items: center; gap: 6px">'
                                     '<span style="color: #5E5A55; margin-right: 2px">%s</span>%s</div>' % (name, tour, name, btns(lst)))
    page = ('<div ref="{{ setPage }}" data-tour="page" style="position: absolute; inset: 0; opacity: 0; pointer-events: none">'
            '<div data-tour="topbar" style="{{ barStyle }}"><span style="font-size: 18px; font-weight: 700">sbitool</span>'
            '<span style="{{ mutedStyle }}">culture_01 &#183; Synthetic tutorial data</span><span style="flex: 1"></span>'
            '<span style="{{ mutedStyle }}">Guided</span><button type="button" style="{{ gearStyle }}">Settings</button></div>'
            '<div style="padding: 44px 6% 0"><div style="font-size: 24px; font-weight: 700">Workflow</div></div>'
            '<div data-tour="flow" style="position: relative; margin: 72px 6% 0">'
            '<div style="position: relative; display: flex; align-items: flex-start">'
            '<sc-for list="{{ steps }}" as="s"><div style="{{ s.lineStyle }}"></div><div data-tour="step" style="display: flex; flex-direction: column; align-items: center; gap: 14px; width: 120px; flex: none">'
            '<div data-tour="circle" style="{{ s.circleStyle }}">{{ s.num }}</div>'
            '<div data-tour="name" style="{{ nameStyle }}">{{ s.name }}</div></div></sc-for></div></div></div>')
    body = ('<div style="{{ rootStyle }}">'
            '<div data-tour="screen" style="{{ screenStyle }}">'
            '<canvas id="page-bg" ref="{{ setBg }}" aria-hidden="true" style="position: absolute; left: 0; top: 0; width: 100%; height: 100%; display: block"></canvas>'
            '<div data-tour="logo" style="{{ logoVars }}">'
            '<canvas ref="{{ setLogo }}" role="img" aria-label="The sbitool logo: the recording, its spikes, the encoder and the flow, the posterior" '
            'style="display: block; width: min(520px, 72vmin); height: min(520px, 72vmin); margin: 0 auto"></canvas>'
            '<div ref="{{ setWord }}" style="font-size: 40px; line-height: 48px; font-weight: 700; letter-spacing: -0.02em">sbitool</div></div>'
            + page + '</div>'
            '<sc-if value="{{ aidOn }}" hint-placeholder-val="{{ true }}">'
            '<div role="region" aria-label="Preview aid, not part of the page" data-tour="aid" style="box-sizing: border-box; height: %dpx; display: flex; '
            'align-items: center; gap: 18px; padding: 0 16px; background: #E8E6E2; border-top: 1px solid #B9B5AE; color: #2E2D2B; font-size: 12px; '
            'overflow-x: auto; white-space: nowrap"><span style="font-weight: 700">Preview aid</span>' % AID_H
            + group("Palette", "pals", "aid-palette") + group("Variant", "variants", "aid-variant") + group("Motion", "motions", "aid-motion")
            + '<button type="button" data-tour="aid-replay" onClick="{{ replay }}" style="height: 30px; padding: 0 12px; border-radius: 15px; border: 1px solid #2E2D2B; '
              'background: #FBFAF8; color: #2E2D2B; font-family: Lato, system-ui, sans-serif; font-size: 12px; cursor: pointer">Replay</button>'
            '<label style="display: flex; align-items: center; gap: 6px">Sequence <input ref="{{ setScrub }}" data-tour="aid-scrub" type="range" min="0" max="{{ smax }}" step="0.05" value="0" '
            'onChange="{{ scrub }}" aria-label="Instant of the sequence" style="width: 200px"></label>'
            '<span ref="{{ setRead }}" style="font-family: monospace; min-width: 52px">0.0 s</span>'
            '</div></sc-if></div>')
    consts = ("const PALS = %s;\nconst ORDER = %s;\nconst LABELS = %s;\nconst STEPS = %s;\nconst SEQ = %s;\nconst AID_H = %d;\nconst LOGO = %s;\n"
              % (json.dumps(pals["palettes"], separators=(",", ":"), sort_keys=True), json.dumps(pals["order"]), json.dumps(LABELS),
                 json.dumps(STEPS), json.dumps(SEQ), AID_H, json.dumps(LOGO, separators=(",", ":"))))
    js = waves_script() + consts + DEMO_JS.replace("__LOGO_METHODS__", METHODS)
    assert "{{" not in js and "</script" not in js and "__LOGO_METHODS__" not in js and js.count("_lgD() {") == 1
    props = json.dumps({"palette": {"editor": "enum", "options": pals["order"], "default": "forest"},
                        "variant": {"editor": "enum", "options": ["A", "B"], "default": "A"},
                        "motion": {"editor": "boolean", "default": True},
                        "clean": {"editor": "boolean", "default": False},
                        "$preview": {"width": 1360, "height": 1360}})
    assert "'" not in props
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The opening on one background of waves (demo)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&display=swap">
<style>
body{margin:0}
button:focus-visible,input:focus-visible{outline:2px solid #1F5FBF;outline-offset:2px}
</style>
</helmet>
%s
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>%s</script>
</body>
</html>
""" % (body, props, js)


def main():
    if sys.argv[1:2] == ["--app"]:
        web = sys.argv[2] if len(sys.argv) > 2 else os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "..", "sbitool", "web"))
        for name, text in app_files().items():
            with io.open(os.path.join(web, name), "w", encoding="ascii", newline="\n") as fh:
                fh.write(text)
            print(os.path.join(web, name), len(text))
        return
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(out, exist_ok=True)
    LOGO, METHODS = logo_parts()
    path = os.path.join(out, "Opening-Demo.dc.html")
    with io.open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(demo(LOGO, METHODS))
    print(path)


if __name__ == "__main__":
    main()
