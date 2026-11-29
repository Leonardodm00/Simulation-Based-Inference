import json, re
P = json.load(open('/home/claude/work/proto/shared/palettes.json'))
RES = []
def ok(c, w, ev=None): RES.append(dict(pass_=bool(c), what=w, ev=None if c else ev)); print(('PASS ' if c else 'FAIL ') + w + ('' if c else ' ' + str(ev)[:300]))
def lin(c): c /= 255; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def oklab(h):
    r, g, b = (lin(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b; m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b; s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = l ** (1 / 3), m ** (1 / 3), s ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)
TOK = ['ground', 'surface', 'line', 'ink', 'muted', 'accent', 'on', 'flag', 'glass', 'hair', 'hair2', 'sel', 'shadow', 'accent2', 'accent3', 'ok', 'seq1', 'seq2', 'seq3']
for name in P['order']:
    p = P['palettes'][name]
    ok(all(t in p for t in TOK), name + ': every token, accent2, accent3, ok, three ramps', [t for t in TOK if t not in p])
    Lg = oklab(p['ground'])[0]
    for r in ('seq1', 'seq2', 'seq3'):
        L = [oklab(c)[0] for c in p[r]]
        ok(len(p[r]) == 7, '%s %s: seven steps' % (name, r))
        mono = all(a < b for a, b in zip(L, L[1:])) or all(a > b for a, b in zip(L, L[1:]))
        d = [abs(x - Lg) for x in L]
        ok(mono and all(a < b for a, b in zip(d, d[1:])), '%s %s: OKLab lightness strictly monotonic, step 1 nearest the ground, step 7 farthest (L %s, ground %.3f)' % (name, r, [round(x, 3) for x in L], Lg), d)
        hues = [oklab(c) for c in p[r]]
        import math
        H = [math.degrees(math.atan2(b, a)) % 360 for _, a, b in hues]; C = [math.hypot(a, b) for _, a, b in hues]
        spread = max(H) - min(H)
        print('   %s %s hue range %.1f deg, chroma %s' % (name, r, spread, [round(c, 3) for c in C]))
    # flag and ok used for nothing else: different from accent
    ok(p['flag'] != p['ok'] and p['ok'] not in (p['accent'], p['accent2'], p['accent3']), name + ': ok and flag distinct from accents')
json.dump(RES, open('out_palettes.json', 'w'), indent=1)
print('SUMMARY palettes: %d passed, %d failed' % (sum(r['pass_'] for r in RES), sum(not r['pass_'] for r in RES)))
