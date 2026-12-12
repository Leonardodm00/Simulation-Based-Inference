#!/usr/bin/env python3
"""Generates the viewer mockups, minimal version, in four palettes (static
pages; every name and number is a placeholder)."""
import io
import json
import os
import random

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "project")

# name -> tokens. Two bright palettes on one light sand ground and two dark
# ones on plain black (the user, 2026-11-28 14:01); the accents and attention
# colours from the user's reference images: forest #0F4454 (sand / forest),
# teal from #45ADA8 and charcoal #594F4F (darkened for text), rose #E9BCB9
# and orange #ED9E59 (the sunset image), green #8A9A5B, grey #BDB7AB and
# coral #E27D60 (the last image). Text pairs checked at >= 4.5:1.
SAND, BLACK = "#F5EFEA", "#000000"
PALETTES = {
    "forest": dict(label="Forest", ground=SAND, surface="#FBF8F5", line="#DCCFC5", ink="#0F4454",
                   muted="#47656E", accent="#0F4454", on_accent=SAND, flag="#A6461C", mark="#0F4454"),
    "teal": dict(label="Teal", ground=SAND, surface="#FBF8F5", line="#DCCFC5", ink="#3F3838",
                 muted="#5F5A57", accent="#1A6B67", on_accent="#FFFFFF", flag="#AE3F2C", mark="#1A6B67"),
    "rose": dict(label="Rose", ground=BLACK, surface="#121212", line="#2C2C2C", ink="#F4ECEC",
                 muted="#BBAAC0", accent="#E9BCB9", on_accent=BLACK, flag="#ED9E59", mark="#E9BCB9"),
    "olive": dict(label="Olive", ground=BLACK, surface="#121212", line="#2C2C2C", ink="#ECE9E2",
                  muted="#BDB7AB", accent="#8A9A5B", on_accent=BLACK, flag="#E27D60", mark="#8A9A5B"),
}
ORDER = ("forest", "teal", "rose", "olive")
# U4: the example recording is the kit's (illustrative_project.json), never a name of this file's own
REC0 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frames", "shared", "kit", "illustrative_project.json"),
                      encoding="utf8"))["batches"][0]["recordings"][0]["id"]
LAYERS = [("Guided", "Main.dc.html"), ("Standard", "Standard.dc.html"),
          ("Expert", "Expert.dc.html"), ("Author", "Author.dc.html")]
PARAMS = [("Excitatory strength", "nS", 0.0, 4.0), ("Inhibitory strength", "nS", 0.0, 8.0),
          ("Connection probability", "1", 0.0, 0.5), ("Background rate", "Hz", 0.0, 20.0)]
POOL = [(0.42, 0.30, 0.57), (0.61, 0.38, 0.80), (0.33, 0.24, 0.45), (0.55, 0.41, 0.70)]
SANS = "Lato, system-ui, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, monospace"


def css():
    rules = []
    for name in ORDER:
        t = PALETTES[name]
        rules.append(".pal-%s{--ground:%s;--surface:%s;--line:%s;--ink:%s;--muted:%s;--accent:%s;--on-accent:%s;"
                     "--flag:%s;--mark:%s}" % (name, t["ground"], t["surface"], t["line"], t["ink"], t["muted"],
                                               t["accent"], t["on_accent"], t["flag"], t["mark"]))
    rules += [
        "body{margin:0}",
        "a{color:var(--accent)}a:hover{color:var(--ink)}",
        ".f-ink{fill:var(--ink)}.f-mark{fill:var(--mark)}.f-flag{fill:var(--flag)}.f-muted{fill:var(--muted)}"
        ".f-ground{fill:var(--ground)}.f-none{fill:none}",
        ".s-ink{stroke:var(--ink)}.s-mark{stroke:var(--mark)}.s-flag{stroke:var(--flag)}.s-line{stroke:var(--line)}"
        ".s-muted{stroke:var(--muted)}",
        "svg text{font-family:Lato,system-ui,sans-serif}",
    ]
    return "\n".join(rules)


def page(title, w, h, pal, body):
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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Lora:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
%s
</style>
</helmet>
<div class="pal-%s" style="font-family: %s; background: var(--ground); color: var(--ink); min-height: 100vh">%s</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":%d,"height":%d}}'>
class Component extends DCLogic {
renderVals() {
return {};
}
}
</script>
</body>
</html>
""" % (title, css(), pal, SANS, body, w, h)


# ------------------------------------------------------------------ small parts
def t(text, size=14, color="ink", weight=400, extra=""):
    return '<p style="margin: 0; font-size: %dpx; line-height: 1.5; color: var(--%s); font-weight: %d; %s">%s</p>' % (
        size, color, weight, extra, text)


def label(text):
    return ('<h2 style="margin: 0; font-size: 12px; font-weight: 500; '
            'color: var(--muted)">%s</h2>' % text)


def block(title, inner, extra=""):
    return '<section style="display: flex; flex-direction: column; gap: 10px; min-width: 0; %s">%s%s</section>' % (
        extra, label(title), inner)


def rule():
    return '<div style="height: 1px; background: var(--line)"></div>'


def swatch(name, active):
    p = PALETTES[name]
    ring = ('<circle cx="22" cy="22" r="13" fill="none" stroke="%s" stroke-width="1.5"/>' % p["accent"]) if active else ""
    return ('<button type="button" aria-label="Palette %s%s" aria-pressed="%s" style="width: 44px; height: 44px; padding: 0; '
            'border: none; background: transparent; cursor: pointer">'
            '<svg aria-hidden="true" viewBox="0 0 44 44" style="width: 44px; height: 44px; display: block">'
            '<circle cx="22" cy="22" r="9" fill="%s" stroke="%s" stroke-width="1"/>'
            '<path d="M22 13 A9 9 0 0 1 22 31 Z" fill="%s"/>%s</svg></button>'
            % (p["label"], ", selected" if active else "", "true" if active else "false", p["ground"], p["line"],
               p["accent"], ring))


def topbar(active, pal):
    tabs = ""
    for name, href in LAYERS:
        on = name == active
        tabs += ('<a href="%s"%s style="padding: 12px 2px; font-size: 14px; font-weight: %d; text-decoration: none; '
                 'color: var(--%s); border-bottom: 2px solid %s">%s</a>'
                 % (href, ' aria-current="page"' if on else "", 600 if on else 400, "ink" if on else "muted",
                    "var(--accent)" if on else "transparent", name))
    return ('<header style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 40px; padding: 8px 40px; '
            'border-bottom: 1px solid var(--line)">'
            '<div style="font-size: 15px; font-weight: 600; letter-spacing: 0.01em">sbitool</div>'
            '<nav aria-label="Layer of use" style="display: flex; flex-wrap: wrap; gap: 28px">%s</nav>'
            '<div style="flex-grow: 1"></div>'
            '<div role="group" aria-label="Palette" style="display: flex">%s</div></header>'
            % (tabs, "".join(swatch(n, n == pal) for n in ORDER)))


def field(lab, value, fid, mono=False, basis=110):
    return ('<div style="display: flex; flex-direction: column; gap: 4px; flex: 1 1 %dpx; min-width: 0">'
            '<label for="%s" style="font-size: 12px; color: var(--muted)">%s</label>'
            '<input id="%s" value="%s" style="width: 100%%; box-sizing: border-box; min-height: 44px; padding: 8px 10px; '
            'font-size: 14px; font-family: %s; color: var(--ink); background: transparent; border: 1px solid var(--muted); '
            'border-radius: 4px"></div>' % (basis, fid, lab, fid, value, MONO if mono else SANS))


def button(text, primary=True):
    return ('<button type="button" style="min-height: 44px; padding: 10px 20px; font-size: 14px; font-weight: 500; '
            'font-family: %s; border-radius: 4px; cursor: pointer; color: var(--%s); background: %s; '
            'border: 1px solid var(--%s)">%s</button>'
            % (SANS, "on-accent" if primary else "ink", "var(--accent)" if primary else "transparent",
               "accent" if primary else "muted", text))


def phys(k, u):
    name, unit, a, b = PARAMS[k]
    v = a + u * (b - a)
    return ("%.2f" % v) if b <= 1 else ("%.1f" % v)


def kv(rows, mono=False):
    out = '<dl style="margin: 0; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.6fr); gap: 6px 12px; font-size: 13px">'
    for a, b in rows:
        out += ('<dt style="color: var(--muted)">%s</dt><dd style="margin: 0; %s overflow-wrap: anywhere">%s</dd>'
                % (a, ("font-family: %s; font-size: 12px;" % MONO) if mono else "", b))
    return out + "</dl>"


def status(text, ok=True):
    mark = ('<circle cx="7" cy="7" r="5" class="f-mark"/>' if ok
            else '<rect x="2.5" y="2.5" width="9" height="9" class="f-none s-flag" stroke-width="2"/>')
    return ('<div style="display: flex; gap: 10px; align-items: flex-start; font-size: 14px; line-height: 1.5">'
            '<svg aria-hidden="true" viewBox="0 0 14 14" style="flex: none; width: 14px; height: 14px; margin-top: 4px">%s</svg>'
            '<span>%s</span></div>' % (mark, text))


# ------------------------------------------------------------------ figures
def device_svg(size, aria, selected=None):
    """8 x 8 electrodes; the four subregions of nine in the mark colour and
    numbered; hollow = no spike; the selected subregion framed."""
    rng = random.Random(7)
    n, pad = 8, 16
    step = (size - 2 * pad) / (n - 1)
    centres = [(1, 1), (5, 2), (2, 5), (6, 6)]
    member = {}
    for j, (cx, cy) in enumerate(centres):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                member[(cx + dx, cy + dy)] = j
    silent = set(rng.sample([(i, k) for i in range(n) for k in range(n) if (i, k) not in member], 9))
    out = '<svg role="img" aria-label="%s" viewBox="0 0 %d %d" style="width: 100%%; max-width: %dpx; height: auto; display: block">' % (
        aria, size, size, size)
    for i in range(n):
        for k in range(n):
            x, y = pad + i * step, pad + k * step
            used = (i, k) in member
            if (i, k) in silent:
                out += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="f-none s-muted" stroke-width="1"/>' % (x, y, step * 0.17)
            elif used:
                out += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="f-mark"/>' % (x, y, step * 0.2)
            else:
                out += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="f-muted" fill-opacity="0.45"/>' % (x, y, step * 0.13)
    for j, (cx, cy) in enumerate(centres):
        x, y = pad + cx * step, pad + cy * step
        out += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" class="f-none %s" stroke-width="%s"/>' % (
            x - 1.5 * step, y - 1.5 * step, 3 * step, 3 * step, "s-ink" if selected == j else "s-line",
            "1.5" if selected == j else "1")
        out += '<text x="%.1f" y="%.1f" font-size="11" font-weight="600" class="f-ink">%d</text>' % (
            x - 1.5 * step + 4, y - 1.5 * step + 13, j + 1)
    return out + "</svg>"


def strip_svg(k, w=520, h=40):
    rng = random.Random(100 + k)
    med, lo, hi = POOL[k]

    def x(u):
        return 6 + u * (w - 12)
    out = ('<svg role="img" aria-label="Pooled median and 90%% interval, with each window&#39;s median" viewBox="0 0 %d %d" '
           'style="width: 100%%; height: auto; display: block">' % (w, h))
    out += '<line x1="%.1f" y1="28" x2="%.1f" y2="28" class="s-line" stroke-width="1"/>' % (x(0), x(1))
    out += '<rect x="%.1f" y="24" width="%.1f" height="8" rx="4" class="f-mark" fill-opacity="0.3"/>' % (x(lo), x(hi) - x(lo))
    out += '<rect x="%.1f" y="18" width="2" height="20" class="f-mark"/>' % (x(med) - 1)
    for _ in range(48):
        u = min(0.98, max(0.02, rng.gauss(med, (hi - lo) / 3.3)))
        out += '<circle cx="%.1f" cy="%.1f" r="1.8" class="f-ink" fill-opacity="0.55"/>' % (x(u), 4 + rng.random() * 8)
    return out + "</svg>"


def window_svg(w=560, h=190, rows=9, seed=3, flag=False):
    rng = random.Random(seed)
    top, rh, x0 = 4, 9, 6
    span = w - 12
    out = ('<svg role="img" aria-label="Spikes of the nine electrodes, and the window&#39;s trace x" viewBox="0 0 %d %d" '
           'style="width: 100%%; height: auto; display: block">' % (w, h))
    bursts = [0.18, 0.47, 0.52, 0.83]
    for r in range(rows):
        y = top + r * rh
        ts = [min(0.995, max(0.005, rng.gauss(b, 0.018))) for b in bursts for _ in range(rng.randint(2, 5))]
        ts += [rng.random() for _ in range(rng.randint(1, 3))]
        d = "".join("M%.1f %dv6" % (x0 + u * span, y) for u in ts)
        out += '<path d="%s" class="f-none s-ink" stroke-width="1.1"/>' % d
    base, nb = h - 18, 64
    pts = []
    for i in range(nb):
        u = (i + 0.5) / nb
        v = 0.04 + sum(0.9 * pow(2.718, -((u - b) / 0.035) ** 2) for b in bursts)
        y = base - min(1.0, v) * 62
        pts.append("%.1f,%.1f %.1f,%.1f" % (x0 + i / nb * span, y, x0 + (i + 1) / nb * span, y))
    out += '<polyline points="%s" class="f-none %s" stroke-width="1.6"/>' % (" ".join(pts), "s-flag" if flag else "s-mark")
    out += '<line x1="%d" y1="%d" x2="%d" y2="%d" class="s-line"/>' % (x0, base, w - 6, base)
    out += '<text x="%d" y="%d" font-size="11" class="f-muted">0 s</text>' % (x0, h - 3)
    out += '<text x="%d" y="%d" font-size="11" text-anchor="end" class="f-muted">2.56 s</text>' % (w - 6, h - 3)
    return out + "</svg>"


def hist_svg(k, w=150, h=44):
    rng = random.Random(40 + k)
    med, lo, hi = POOL[k]
    med += rng.uniform(-0.06, 0.06)
    out = '<svg role="img" aria-label="Marginal posterior" viewBox="0 0 %d %d" style="width: 100%%; height: auto; display: block">' % (w, h)
    nb = 24
    for i in range(nb):
        u = (i + 0.5) / nb
        v = pow(2.718, -((u - med) / 0.09) ** 2)
        if v < 0.02:
            continue
        out += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" class="f-mark" fill-opacity="%s"/>' % (
            i * w / nb + 0.5, h - 4 - v * (h - 8), w / nb - 1, v * (h - 8), "0.9" if lo < u < hi else "0.35")
    out += '<line x1="0" y1="%d" x2="%d" y2="%d" class="s-line"/>' % (h - 4, w, h - 4)
    return out + "</svg>"


def timeline_svg(selected=16, flagged=(3, 25, 30, 31, 44), w=600):
    """Four rows (subregions) of twelve windows; a flagged window in the flag
    colour with a triangle above it; the selected one framed."""
    cw, ch, gap, left, rowh = (w - 30) / 12.0, 12, 3, 24, 30
    h = 4 * rowh + 6
    out = ('<svg role="img" aria-label="The 48 windows, one row per subregion; five are flagged; window 5 of subregion 2 is '
           'selected" viewBox="0 0 %d %d" style="width: 100%%; height: auto; display: block">' % (w, h))
    for j in range(4):
        y = 12 + j * rowh
        out += '<text x="0" y="%d" font-size="11" font-weight="600" class="f-ink">%d</text>' % (y + 10, j + 1)
        for i in range(12):
            idx = j * 12 + i
            x = left + i * cw
            f = idx in flagged
            out += '<rect x="%.1f" y="%d" width="%.1f" height="%d" rx="2" class="%s" fill-opacity="%s"/>' % (
                x, y, cw - gap, ch, "f-flag" if f else "f-mark", "1" if f else "0.3")
            if f:
                out += '<path d="M%.1f %d l4 -6 l4 6 Z" class="f-flag"/>' % (x + (cw - gap) / 2 - 4, y - 2)
            if idx == selected:
                out += '<rect x="%.1f" y="%d" width="%.1f" height="%d" rx="4" class="f-none s-ink" stroke-width="1.5"/>' % (
                    x - 3, y - 3, cw - gap + 6, ch + 6)
    return out + "</svg>"


def curves_svg(w=420, h=130):
    rng = random.Random(9)
    out = ('<svg role="img" aria-label="Validation loss of each of the five networks against the training epoch" '
           'viewBox="0 0 %d %d" style="width: 100%%; height: auto; display: block">' % (w, h))
    out += '<line x1="6" y1="%d" x2="%d" y2="%d" class="s-line"/>' % (h - 18, w - 6, h - 18)
    dash = ["", "6 3", "2 3", "8 3 2 3", "1 4"]
    for m in range(5):
        pts, off = [], rng.uniform(-0.04, 0.04)
        for e in range(41):
            v = 0.18 + off + 0.72 * pow(2.718, -e / (7.0 + m)) + rng.uniform(-0.012, 0.012)
            pts.append("%.1f,%.1f" % (6 + e / 40.0 * (w - 12), 4 + (1 - v) * (h - 26)))
        out += '<polyline points="%s" class="f-none s-ink" stroke-width="1.2" stroke-opacity="0.8" stroke-dasharray="%s"/>' % (
            " ".join(pts), dash[m])
    out += '<text x="6" y="%d" font-size="11" class="f-muted">epoch 0</text>' % (h - 3)
    out += '<text x="%d" y="%d" font-size="11" text-anchor="end" class="f-muted">40</text>' % (w - 6, h - 3)
    return out + "</svg>"


def trials_svg(w=420, h=130):
    rng = random.Random(21)
    out = ('<svg role="img" aria-label="Validation loss of each of the 60 trials of the search; the chosen trial is the diamond" '
           'viewBox="0 0 %d %d" style="width: 100%%; height: auto; display: block">' % (w, h))
    out += '<line x1="6" y1="%d" x2="%d" y2="%d" class="s-line"/>' % (h - 18, w - 6, h - 18)
    pts, best = [], (None, 9.0)
    for i in range(60):
        v = 0.25 + 0.6 * pow(2.718, -i / 25.0) * rng.random() + rng.random() * 0.25
        pts.append((i, v))
        if v < best[1]:
            best = (i, v)
    for i, v in pts:
        x, y = 10 + i / 59.0 * (w - 20), 6 + (1 - min(1, v)) * (h - 30)
        if i == best[0]:
            out += '<rect x="%.1f" y="%.1f" width="8" height="8" class="f-flag" transform="rotate(45 %.1f %.1f)"/>' % (x - 4, y - 4, x, y)
        else:
            out += '<circle cx="%.1f" cy="%.1f" r="2.2" class="f-ink" fill-opacity="0.55"/>' % (x, y)
    out += '<text x="6" y="%d" font-size="11" class="f-muted">trial 1</text>' % (h - 3)
    out += '<text x="%d" y="%d" font-size="11" text-anchor="end" class="f-muted">60</text>' % (w - 6, h - 3)
    return out + "</svg>"


def table(heads, rows, first_bold=True):
    out = ('<table style="width: 100%%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums"><thead><tr>'
           + "".join('<th scope="col" style="text-align: %s; padding: 6px 0; font-weight: 400; color: var(--muted); '
                     'border-bottom: 1px solid var(--line)">%s</th>' % ("left" if i == 0 else "right", hd)
                     for i, hd in enumerate(heads)) + "</tr></thead><tbody>")
    for r in rows:
        out += "<tr>" + "".join('<td style="padding: 6px 0; text-align: %s; %s">%s</td>' % (
            "left" if i == 0 else "right", "font-weight: 600;" if (i == 0 and first_bold) else "", v)
            for i, v in enumerate(r)) + "</tr>"
    return out + "</tbody></table>"


def main(inner, gap=28):
    return ('<main style="padding: 32px 40px 40px; max-width: 1240px; margin: 0 auto; box-sizing: border-box; display: flex; '
            'flex-direction: column; gap: %dpx">%s</main>' % (gap, inner))


def row(*cols, gap=48):
    return '<div style="display: flex; flex-wrap: wrap; gap: 32px %dpx">%s</div>' % (gap, "".join(cols))


# ------------------------------------------------------------------ guided
def guided(pal):
    rail = (block("Model", t("Cortical culture", 15, weight=600) + t("4 parameters, from 9-electrode subregions", 13, "muted")
                  + '<a href="Standard.dc.html" style="font-size: 13px">About this model</a>')
            + block("Recording", t(REC0 + ".h5", 15, weight=600) + t("10 min &middot; 64 electrodes &middot; 4 subregions", 13, "muted")
                    + device_svg(200, "The device: 64 electrodes, four numbered subregions of nine, hollow where no spike was recorded"))
            + block("Settings", '<div style="display: flex; flex-wrap: wrap; gap: 10px">' + field("Draws", "1000", "g-draws", basis=90)
                    + field("From (s)", "0", "g-from", basis=70) + field("To (s)", "600", "g-to", basis=70) + "</div>" + button("Run")))
    rows = ""
    for k, (name, unit, a, b) in enumerate(PARAMS):
        med, lo, hi = POOL[k]
        rows += ('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 28px; padding: 14px 0; '
                 'border-top: 1px solid var(--line)">'
                 '<div style="flex: 1 1 170px; min-width: 0">%s%s</div>'
                 '<div style="flex: 3 1 280px; min-width: 0">%s</div>'
                 '<div style="flex: 1 1 130px; min-width: 0; text-align: right">%s%s</div></div>'
                 % (t(name, 14, weight=500), t(unit if unit != "1" else "probability", 12, "muted"), strip_svg(k),
                    t(phys(k, med), 20, weight=600), t(phys(k, lo) + " to " + phys(k, hi), 12, "muted")))
    result = ('<section style="display: flex; flex-direction: column; gap: 6px; min-width: 0">'
              + '<h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">' + REC0 + '</h1>'
              + t("48 windows, pooled. A description of the windows, not one estimate for the culture.", 14, "muted")
              + '<div style="margin-top: 14px">%s</div>' % rows
              + t("Bar: 90% interval &middot; mark: median &middot; dots: each window&#39;s median", 12, "muted") + "</section>")
    flagged = ('<section style="flex: 1 1 260px; min-width: 0; display: flex; flex-direction: column; gap: 6px">' + label("Flagged windows")
               + '<div style="display: flex; align-items: baseline; gap: 10px">' + t("5", 30, "flag", 600) + t("of 48", 15) + "</div>"
               + t("Unlike the simulations the model was tested on. Reported as it is; no verdict is drawn.", 13, "muted")
               + '<a href="Standard.dc.html" style="font-size: 14px">See the windows</a></section>')
    example = ('<section style="flex: 2 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 8px">' + label("One window")
               + window_svg(560, 170, seed=5) + t("Subregion 2: spikes of its 9 electrodes, and the trace the model reads.", 12, "muted")
               + "</section>")
    body = topbar("Guided", pal) + main(
        '<div style="display: flex; flex-wrap: wrap; gap: 40px 64px">'
        '<div style="flex: 1 1 220px; max-width: 280px; min-width: 0; display: flex; flex-direction: column; gap: 32px">%s</div>'
        '<div style="flex: 999 1 520px; min-width: 0; display: flex; flex-direction: column; gap: 32px">%s%s</div></div>'
        % (rail, result, row(flagged, example)), gap=0)
    return page("Guided layer, palette %s" % PALETTES[pal]["label"], 1360, 940, pal, body)


# ------------------------------------------------------------------ standard
def subtabs(active, names):
    out = '<div role="tablist" style="display: flex; flex-wrap: wrap; gap: 4px 28px; border-bottom: 1px solid var(--line)">'
    for n in names:
        on = n == active
        out += ('<button type="button" role="tab" aria-selected="%s" style="min-height: 44px; padding: 0 2px; font-size: 14px; '
                'font-family: %s; font-weight: %d; color: var(--%s); background: transparent; border: none; '
                'border-bottom: 2px solid %s; cursor: pointer">%s</button>'
                % ("true" if on else "false", SANS, 600 if on else 400, "ink" if on else "muted",
                   "var(--accent)" if on else "transparent", n))
    return out + "</div>"


def marginals():
    out = '<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px 20px">'
    vals = [(0.44, 0.33, 0.56, 0.62), (0.58, 0.41, 0.77, 0.38), (0.31, 0.25, 0.40, 0.71), (0.52, 0.40, 0.66, 0.55)]
    for k, (name, unit, a, b) in enumerate(PARAMS):
        med, lo, hi, con = vals[k]
        out += ('<div style="display: flex; flex-direction: column; gap: 2px; min-width: 0">%s%s%s%s</div>'
                % (t(name, 12, "muted"), hist_svg(k), t(phys(k, med) + (" " + unit if unit != "1" else ""), 15, weight=600),
                   t(phys(k, lo) + " to " + phys(k, hi), 12, "muted")))
    return out + "</div>"


def standard_columns():
    left = block("Device", device_svg(220, "The device with subregion 2 selected", selected=1)
                 + table(("Subregion", "Windows", "Flagged"), (("1", "12", "1"), ("2", "12", "0"), ("3", "12", "1"), ("4", "12", "3")))
                 + t("9 electrodes each &middot; 40-ms bins. Set by the model.", 12, "muted"),
                 "flex: 1 1 220px; max-width: 260px")
    mid = block("Windows", timeline_svg() + '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">'
                + t("Subregion 2 &middot; window 5", 15, weight=600) + t("10.24 to 12.80 s", 13, "muted")
                + '<div style="flex-grow: 1"></div>' + button("Previous", False) + button("Next", False) + "</div>"
                + window_svg(620, 200, seed=11) + t("Spikes of the 9 electrodes, and x in spikes per electrode per bin.", 12, "muted"),
                "flex: 3 1 400px")
    right = block("Posterior of this window", marginals() + rule()
                  + '<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px">%s%s</div>'
                  % (t("Gate p = 0.31", 15, weight=600), t("not flagged (flagged below 0.05)", 13, "muted"))
                  + '<div style="display: flex; flex-wrap: wrap; gap: 8px">%s%s</div>' % (button("Pairs", False), button("Save", False)),
                  "flex: 2 1 300px")
    return left, mid, right


def calibration_line(details=True):
    """details: the link "Details" to the old Expert frame of D-186; the front page of D-232 has no such frame (False)."""
    return ('<div style="display: flex; flex-wrap: wrap; gap: 6px 28px; align-items: baseline; padding-top: 16px; '
            'border-top: 1px solid var(--line)">%s%s%s%s%s</div>'
            % (t("Model calibration, held-out simulations", 13, "muted"), t("90% intervals cover 0.89", 13),
               t("SBC uniform on 4 of 4", 13), t("TARP not rejected", 13),
               '<a href="Expert.dc.html" style="font-size: 13px">Details</a>' if details else ""))


def standard(pal):
    left, mid, right = standard_columns()
    body = topbar("Standard", pal) + main(subtabs("Windows", ("Result", "Windows", "Model", "Compare"))
                                          + row(left, mid, right) + calibration_line())
    return page("Standard layer", 1360, 900, pal, body)


# ------------------------------------------------------------------ expert
def expert(pal):
    left, mid, right = standard_columns()
    networks = block("This window, by network", table(("Network", "Gate p", "Draws", "Mean log q"), (
        ("1", "0.27", "200", "-3.12"), ("2", "0.35", "200", "-3.05"), ("3", "0.22", "200", "-3.31"),
        ("4", "0.41", "200", "-2.98"), ("5", "0.30", "200", "-3.10")))
        + t("The ensemble&#39;s p comes from the networks&#39; ranks averaged, not from these values.", 12, "muted"),
        "flex: 1 1 280px")
    sampling = block("Sampling", '<div style="display: flex; flex-wrap: wrap; gap: 10px">' + field("Seed", "4242", "e-seed", True, 80)
                     + field("Batch", "64", "e-batch", True, 70) + field("Draws", "1000", "e-draws", True, 80) + "</div>"
                     + t("The model&#39;s defaults. Other values give other draws of the same posteriors.", 12, "muted"),
                     "flex: 1 1 260px")
    bundle = block("Model file", kv([("Name", "cortical_9el_v2"), ("sha256", "9f2c41d0&hellip;c8d9e0f"), ("Format", "sbitool_bundle/1"),
                                      ("Check", "passed"), ("Software", "torch 2.10 &middot; sbi 0.27")], mono=True)
                   + '<div>%s</div>' % button("Arrays", False), "flex: 1 1 280px")
    training = block("Training, 5 networks", curves_svg() + t("Validation loss per epoch.", 12, "muted"), "flex: 1 1 280px")
    search = block("Search, 60 trials", trials_svg() + t("Diamond: the trial the networks were refitted from.", 12, "muted"),
                   "flex: 1 1 280px")
    cmd = block("Command", '<pre style="margin: 0; padding: 12px 14px; background: var(--surface); border: 1px solid var(--line); '
                'border-radius: 4px; font-family: %s; font-size: 12px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere">'
                'python3 -m sbitool infer \\\n  --bundle cortical_9el_v2.sbibundle \\\n  --recording ' + REC0 + '.h5 \\\n'
                '  --adapter spikeinterface \\\n  --n-post 1000 --seed 4242 --out results/</pre>' % MONO
                + '<div>%s</div>' % button("Copy", False), "flex: 1 1 280px")
    body = topbar("Expert", pal) + main(subtabs("Windows", ("Result", "Windows", "Model", "Compare", "Training", "Files"))
                                        + row(left, mid, right) + rule() + row(networks, sampling, bundle) + rule()
                                        + row(training, search, cmd) + calibration_line())
    return page("Expert layer", 1360, 1420, pal, body)


# ------------------------------------------------------------------ author
def card_field(lab, value, fid, todo=False, tall=False):
    border = "1px dashed var(--flag)" if todo else "1px solid var(--muted)"
    if tall:
        box = ('<textarea id="%s" rows="2" style="width: 100%%; box-sizing: border-box; padding: 8px 10px; font-size: 14px; '
               'font-family: %s; color: var(--ink); background: transparent; border: %s; border-radius: 4px; resize: vertical">%s</textarea>'
               % (fid, SANS, border, value))
    else:
        box = ('<input id="%s" value="%s" style="width: 100%%; box-sizing: border-box; min-height: 44px; padding: 8px 10px; '
               'font-size: 14px; font-family: %s; color: var(--ink); background: transparent; border: %s; border-radius: 4px">'
               % (fid, value, SANS, border))
    return ('<div style="display: flex; flex-direction: column; gap: 4px; flex: 1 1 250px; min-width: 0">'
            '<label for="%s" style="font-size: 12px; color: var(--%s)">%s%s</label>%s</div>'
            % (fid, "flag" if todo else "muted", lab, " &middot; to fill" if todo else "", box))


def author(pal):
    s1 = block("1 &middot; Project", '<div style="display: flex; flex-wrap: wrap; gap: 10px 16px">'
               + field("Project configuration", "projects/cortical/cortical.json", "a-cfg", True, 260)
               + field("Evaluation configuration", "projects/cortical/cortical_rec_eval.json", "a-ecfg", True, 260)
               + field("Ensemble", "S-A2:A2 &middot; 5 networks", "a-ens", False, 180) + "</div>"
               + status("The ensemble&#39;s evaluation is current."))
    s2 = block("2 &middot; Extraction and units", '<div style="display: flex; flex-wrap: wrap; gap: 10px 16px">'
               + field("Extraction file", "cortical_extraction.json", "a-ext", True, 220)
               + field("Units file", "cortical_units.json", "a-units", True, 220) + "</div>"
               + status("Bin width 0.04 s matches the training data.") + status("9 electrodes per subregion matches the training data.")
               + t("Smoothing, threshold, grid and spike detection are your declaration; nothing records them to check against.", 12, "muted"),
               "flex: 1 1 380px")
    s4 = block("4 &middot; Check", status("Every digest holds; the manifest agrees with its contents.")
               + status("The five networks load from the file alone.") + status("Verified against the evaluation: 512 windows, identical.")
               + kv([("sha256", "9f2c41d0&hellip;c8d9e0f"), ("Size", "2.4 MB")], mono=True)
               + '<div style="display: flex; flex-wrap: wrap; gap: 8px">%s%s</div>' % (button("Export"), button("Check again", False)),
               "flex: 1 1 380px")
    fields = ('<div style="display: flex; flex-wrap: wrap; gap: 14px 16px">'
              + card_field("Title", "Cortical culture, 9-electrode subregions", "c-title")
              + card_field("Simulator", "Spiking network, adaptive exponential neurons", "c-sim")
              + card_field("Licence", "CC BY 4.0", "c-lic")
              + card_field("Scientific question", "Which synaptic parameters explain the bursting of mature cortical cultures?", "c-q", tall=True)
              + card_field("Parameters inferred", "Excitatory strength, inhibitory strength, connection probability, background rate", "c-inf", tall=True)
              + card_field("Parameters held fixed", "", "c-fixed", todo=True, tall=True)
              + card_field("References", "", "c-ref", todo=True, tall=True)
              + card_field("Limitations", "", "c-lim", todo=True, tall=True) + "</div>")
    s3 = block("3 &middot; Card", '<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 14px">'
               + t("10 of 13 fields", 20, weight=600) + t("3 to fill. Until then the bundle is a draft.", 13, "muted") + "</div>"
               + t("Arm, networks, training windows, split, hyper-parameters and extraction are filled from the training records.", 12, "muted")
               + fields)
    body = topbar("Author", pal) + main(
        '<h1 style="margin: 0; font-size: 26px; font-weight: 600; letter-spacing: -0.01em">Prepare a model for others</h1>'
        + s1 + rule() + s3 + rule() + row(s2, s4))
    return page("Author layer", 1360, 1240, pal, body)


if __name__ == "__main__":
    os.makedirs(ROOT, exist_ok=True)
    made = {"Main.dc.html": guided("forest"), "Guided-Teal.dc.html": guided("teal"), "Guided-Rose.dc.html": guided("rose"),
            "Guided-Olive.dc.html": guided("olive"), "Standard.dc.html": standard("forest"), "Expert.dc.html": expert("olive"),
            "Author.dc.html": author("teal")}
    for name, text in made.items():
        text.encode("utf-8")
        with io.open(os.path.join(ROOT, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(name, len(text))
