#!/usr/bin/env python3
"""The loading screen's background (contract V17, D-242): three frames from one source.

  Loading-A.dc.html   the brightness and the sharpness of the user's picture
  Loading-B.dc.html   the same, sharp, slightly paler (WAVES.V.B_CHROMA, B_LIGHT in waves.js)
  Loading-C.dc.html   the colours of A, slightly blurred (WAVES.V.C_BLUR)

Inlined into each: waves.js (the surface, its motion, the colours), loading_logic.js (the component), the palettes
(../shared/palettes.json) and the logo: its data and its player are read from the viewer's generator
(../../viewer/gen3.py: LOGO, LOGO_METHODS), unchanged, as the front page uses them.  The logo's data takes minutes to
compute; set MAIN_LOGO_CACHE to a cache file (the front page's, /home/claude/work/frames_d232/main/logo_cache.json).

Run:  MAIN_LOGO_CACHE=/home/claude/work/frames_d232/main/logo_cache.json python3 gen_loading.py [outdir]
      (default outdir /home/claude/work/frames_d232/load)
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "shared"))
VIEWER = os.path.normpath(os.path.join(HERE, "..", "..", "viewer"))
OUT = "/home/claude/work/frames_d232/load"

AID_H = 52            # the aid's height [css px], under the screen
LOGO_DROP = 33        # the logo's centre above the screen's centre [css px]: half of the name's gap and line (18 + 48)
VERSIONS = {"A": "Version A: as the picture", "B": "Version B: paler", "C": "Version C: soft focus"}
TITLES = {"A": "Loading screen A: the picture's brightness, sharp", "B": "Loading screen B: paler colours, sharp",
          "C": "Loading screen C: the colours of A, slightly blurred"}


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def strip_module(src):
    return "\n".join(l for l in src.splitlines() if not l.startswith("if (typeof module !== 'undefined')"))


def logo_parts():
    sys.path.insert(0, VIEWER)
    argv, sys.argv = sys.argv, [sys.argv[0]]
    try:
        import gen3
    finally:
        sys.argv = argv
    return gen3.LOGO, gen3.LOGO_METHODS.strip(), gen3.G


def markup():
    btns = lambda lst: ('<sc-for list="{{ %s }}" as="o"><button type="button" aria-pressed="{{ o.pressed }}" onClick="{{ o.click }}" '
                        'style="{{ o.style }}">{{ o.label }}</button></sc-for>' % lst)
    group = lambda name, lst, tour: ('<div role="group" aria-label="%s" data-tour="%s" style="display: flex; align-items: center; gap: 6px">'
                                     '<span style="color: #5E5A55; margin-right: 2px">%s</span>%s</div>' % (name, tour, name, btns(lst)))
    return ('<div style="margin: 0; background: #DAD7D2; font-family: Lato, system-ui, sans-serif">'
            '<div data-tour="screen" style="{{ screenStyle }}">'
            '<canvas ref="{{ setWave }}" aria-hidden="true" data-tour="waves" style="{{ waveStyle }}"></canvas>'
            '<sc-if value="{{ logoOn }}" hint-placeholder-val="{{ true }}"><div data-tour="logo" style="{{ logoVars }}">'
            '<canvas ref="{{ setLogo }}" role="img" aria-label="The sbitool logo: the recording, its spikes, the encoder and the flow, the posterior" '
            'style="display: block; width: min(520px, 72vmin); height: min(520px, 72vmin); margin: 0 auto"></canvas>'
            '<div style="font-size: 40px; line-height: 48px; font-weight: 700; letter-spacing: -0.02em">sbitool</div></div></sc-if>'
            '</div>'
            '<sc-if value="{{ aidOn }}" hint-placeholder-val="{{ true }}">'
            '<div role="region" aria-label="Preview aid, not part of the screen" data-tour="aid" style="box-sizing: border-box; height: %dpx; '
            'display: flex; align-items: center; gap: 22px; padding: 0 16px; background: #E8E6E2; border-top: 1px solid #B9B5AE; '
            'color: #2E2D2B; font-size: 12px; overflow-x: auto; white-space: nowrap">'
            '<span style="font-weight: 700">Preview aid</span><span data-tour="version" style="color: #5E5A55">{{ version }}</span>'
            % AID_H
            + group("Palette", "pals", "aid-palette") + group("Ground", "grounds", "aid-ground") + group("Logo", "logos", "aid-logo")
            + group("Motion", "motions", "aid-motion") + '</div></sc-if></div>')


def frame(version, LOGO, METHODS, G):
    pals = json.loads(read(os.path.join(SHARED, "palettes.json")))
    P = pals["palettes"]
    for k in P:
        P[k]["label"] = G.PALETTES[k]["label"]
    head = ("const PALS = %s;\nconst ORDER = %s;\nconst VERSION = %s;\nconst VERSION_LABEL = %s;\nconst AID_H = %d;\nconst LOGO_DROP = %d;\nconst LOGO = %s;\n"
            % (json.dumps(P, separators=(",", ":"), sort_keys=True), json.dumps(pals["order"]), json.dumps(version),
               json.dumps(VERSIONS[version]), AID_H, LOGO_DROP, json.dumps(LOGO, separators=(",", ":"))))
    js = head + strip_module(read(os.path.join(HERE, "waves.js"))) + "\n" + read(os.path.join(HERE, "loading_logic.js")).replace("__LOGO_METHODS__", METHODS)
    assert "{{" not in js and "</script" not in js and "__LOGO_METHODS__" not in js and js.count("_lgD() {") == 1
    props = json.dumps({"palette": {"editor": "enum", "options": pals["order"], "default": "forest"},
                        "ground": {"editor": "enum", "options": ["dark", "light"], "default": "dark"},
                        "logo": {"editor": "boolean", "default": True},
                        "motion": {"editor": "boolean", "default": True},
                        "clean": {"editor": "boolean", "default": False},
                        "$preview": {"width": 1440, "height": 900}})
    assert "'" not in props
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>%s</title>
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
""" % (TITLES[version], markup(), props, js)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(out, exist_ok=True)
    LOGO, METHODS, G = logo_parts()
    for v in "ABC":
        text = frame(v, LOGO, METHODS, G)
        path = os.path.join(out, "Loading-%s.dc.html" % v)
        with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(path, len(text))


if __name__ == "__main__":
    main()
