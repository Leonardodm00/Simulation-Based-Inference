#!/usr/bin/env python3
"""The enriched palettes of D-218 (the user, 2026-11-29 17:36: "Slightly enrich
the palettes and remember to be MINIMAL"; heatmaps "maybe different colors").

Each of the four palettes keeps its tokens (gen_builder.py PALS) and gains:
  accent2, accent3     two quiet secondary hues (marks, never text)
  ok                   the reserved "in order" colour (flag stays the warning)
  seq1, seq2, seq3     three sequential ramps of 7 steps for maps, one hue
                       each (seq1 the accent's hue): on a light ground they
                       run light -> dark, on a black ground dark -> light, so
                       that step 1 is always nearest the ground ("little")
                       and step 7 farthest ("much").
Ramps are computed in OKLCH (Ottosson 2020) and clipped to sRGB by reducing
chroma; the script checks that OKLab lightness is strictly monotone along
every ramp, that neighbouring steps differ by >= 0.06 in L, and that step 7
has a contrast ratio >= 3 with the ground (WCAG relative luminance).

Run:  python3 make_palettes.py        writes palettes.json beside it
"""
import json
import math
import os

BASE = {
    'forest': dict(ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#0F4454', muted='#47656E',
                   accent='#0F4454', on='#F5EFEA', flag='#A6461C', glass='rgba(251,248,245,.82)',
                   hair='rgba(15,68,84,.10)', hair2='rgba(15,68,84,.24)', sel='rgba(15,68,84,.08)',
                   shadow='0 12px 40px rgba(15,68,84,.10)', dark=False),
    'teal': dict(ground='#F5EFEA', surface='#FBF8F5', line='#DCCFC5', ink='#3F3838', muted='#5F5A57',
                 accent='#1A6B67', on='#FFFFFF', flag='#AE3F2C', glass='rgba(251,248,245,.82)',
                 hair='rgba(63,56,56,.10)', hair2='rgba(63,56,56,.24)', sel='rgba(26,107,103,.10)',
                 shadow='0 12px 40px rgba(63,56,56,.10)', dark=False),
    'rose': dict(ground='#000000', surface='#121212', line='#2C2C2C', ink='#F4ECEC', muted='#BBAAC0',
                 accent='#E9BCB9', on='#000000', flag='#ED9E59', glass='rgba(14,14,14,.70)',
                 hair='rgba(244,236,236,.09)', hair2='rgba(244,236,236,.24)', sel='rgba(233,188,185,.12)',
                 shadow='0 12px 48px rgba(0,0,0,.55)', dark=True),
    'olive': dict(ground='#000000', surface='#121212', line='#2C2C2C', ink='#ECE9E2', muted='#BDB7AB',
                  accent='#8A9A5B', on='#000000', flag='#E27D60', glass='rgba(14,14,14,.70)',
                  hair='rgba(236,233,226,.09)', hair2='rgba(236,233,226,.24)', sel='rgba(138,154,91,.16)',
                  shadow='0 12px 48px rgba(0,0,0,.55)', dark=True),
}
# secondary hues [degrees in OKLCH], chosen beside each palette's accent and flag: quiet, earthy
HUES = {'forest': (None, 75.0, 300.0), 'teal': (None, 60.0, 320.0),
        'rose': (None, 300.0, 200.0), 'olive': (None, 85.0, 230.0)}
OK_HUE = 150.0      # the reserved "in order" green; flag is the warning


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(x):
    x = min(1.0, max(0.0, x))
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_oklab(rgb):
    r, g, b = (_lin(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_to_lin(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def oklch_to_hex(L, C, h):
    """sRGB hex of OKLCH (L, C, h deg); chroma reduced until in gamut."""
    for _ in range(60):
        a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
        rgb = oklab_to_lin(L, a, b)
        if all(-1e-4 <= v <= 1 + 1e-4 for v in rgb):
            break
        C *= 0.95
    return '#%02X%02X%02X' % tuple(int(round(255 * _gam(v))) for v in rgb)


def hue_of(hexcol):
    L, a, b = rgb_to_oklab(hex_to_rgb(hexcol))
    return math.degrees(math.atan2(b, a)) % 360.0


def rel_lum(hexcol):
    r, g, b = (_lin(c) for c in hex_to_rgb(hexcol))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((rel_lum(a), rel_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def ramp(h, dark, n=7):
    """One hue, n steps; step 1 nearest the ground, step n farthest."""
    out = []
    for i in range(n):
        t = i / (n - 1.0)
        if dark:
            L = 0.26 + t * (0.90 - 0.26)
        else:
            L = 0.93 - t * (0.93 - 0.30)
        C = 0.020 + 0.090 * math.sin(math.pi * (0.05 + 0.80 * t))     # quiet at the ends
        out.append(oklch_to_hex(L, C, h))
    return out


# Diverging ramp for a signed quantity (the voltage map of the raw traces): two fixed hues, a cool one for
# negative values and a warm one for positive ones (the direction of matplotlib's RdBu_r, which SpikeInterface's
# traces map uses), and a neutral midpoint at the surface's lightness. The pair is the same in every palette:
# blue against orange stays apart under the common colour-vision deficiencies, which a pair taken from a
# palette's own accents does not promise.
DIV_NEG_HUE, DIV_POS_HUE = 250.0, 55.0


def diverging(surface, dark, n_arm=3):
    """7 steps: 1 = most negative, 4 = neutral (no hue), 7 = most positive; the arms mirror each other in lightness."""
    L_mid = rgb_to_oklab(hex_to_rgb(surface))[0]
    L_pole = 0.76 if dark else 0.42
    arm = lambda h: [oklch_to_hex(L_mid + (k / float(n_arm)) * (L_pole - L_mid), 0.035 + 0.095 * (k / float(n_arm)), h)
                     for k in range(1, n_arm + 1)]
    neg, pos = arm(DIV_NEG_HUE), arm(DIV_POS_HUE)
    return neg[::-1] + [oklch_to_hex(L_mid, 0.0, 0.0)] + pos


def main():
    out, report = {}, []
    for name, base in BASE.items():
        dark = base['dark']
        h1 = hue_of(base['accent'])
        _, h2, h3 = HUES[name]
        pal = dict(base)
        pal['accent2'] = oklch_to_hex(0.74 if dark else 0.50, 0.085, h2)
        pal['accent3'] = oklch_to_hex(0.74 if dark else 0.50, 0.075, h3)
        pal['ok'] = oklch_to_hex(0.78 if dark else 0.46, 0.10, OK_HUE)
        for key, h in (('seq1', h1), ('seq2', h2), ('seq3', h3)):
            r = ramp(h, dark)
            Ls = [rgb_to_oklab(hex_to_rgb(c))[0] for c in r]
            d = [b - a for a, b in zip(Ls, Ls[1:])]
            mono = all(x > 0 for x in d) if dark else all(x < 0 for x in d)
            assert mono, (name, key, Ls)
            assert min(abs(x) for x in d) >= 0.06, (name, key, d)
            assert contrast(r[-1], base['ground']) >= 3.0, (name, key, r[-1], contrast(r[-1], base['ground']))
            pal[key] = r
            report.append('%-6s %s  h=%5.1f  %s  step7:ground %.1f' % (name, key, h, ' '.join(r), contrast(r[-1], base['ground'])))
        dv = diverging(base['surface'], dark)
        Ld = [rgb_to_oklab(hex_to_rgb(c))[0] for c in dv]
        for k in range(1, 4):                                  # the arms mirror each other, and leave the midpoint steadily
            assert abs(Ld[3 - k] - Ld[3 + k]) <= 0.02, (name, 'div', k, Ld)
            assert abs(Ld[3 - k] - Ld[3]) > abs(Ld[3 - k + 1] - Ld[3]), (name, 'div', k, Ld)
        assert contrast(dv[0], base['surface']) >= 3.0 and contrast(dv[6], base['surface']) >= 3.0, (name, dv)
        pal['div'] = dv
        report.append('%-6s div   %s  poles:surface %.1f %.1f' % (name, ' '.join(dv), contrast(dv[0], base['surface']), contrast(dv[6], base['surface'])))
        for key in ('accent2', 'accent3', 'ok'):
            c = contrast(pal[key], base['ground'])
            assert c >= 3.0, (name, key, pal[key], c)
            report.append('%-6s %-7s %s  :ground %.1f' % (name, key, pal[key], c))
        out[name] = pal
    here = os.path.dirname(os.path.abspath(__file__))
    doc = {'_note': 'Written by make_palettes.py; do not edit by hand. D-186, D-187, D-195 (the four palettes) and '
                    'D-218 (accent2, accent3, ok, seq1-3). CSS variables: --ground --surface --line --ink --muted '
                    '--accent --on-accent --flag --glass --hair --hair2 --sel --shadow --accent2 --accent3 --ok and '
                    '--seq1-1 .. --seq1-7, --seq2-1 .. --seq2-7, --seq3-1 .. --seq3-7; round 3 of D-221: the diverging ramp '
                    '--div-1 .. --div-7 (1 most negative, 4 neutral, 7 most positive).',
           'order': ['forest', 'teal', 'rose', 'olive'], 'palettes': out}
    with open(os.path.join(here, 'palettes.json'), 'w', encoding='ascii', newline='\n') as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write('\n')
    print('\n'.join(report))
    print('palettes.json written: 4 palettes, 3 sequential ramps and 1 diverging ramp of 7 each, all checks passed')


if __name__ == '__main__':
    main()
