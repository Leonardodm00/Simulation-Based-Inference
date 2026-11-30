"""Are the colour ramps of the interface evenly stepped and ordered in lightness?

Usage:  python3 ramp_steps_check.py [<shared dir with make_palettes.py and palettes.json>]
        (default: ../prototype/frames/shared beside this file)

For every palette and every ramp (seq1, seq2, seq3: sequential; div: diverging) it prints the colour difference
between adjacent steps (Euclidean distance in OKLab, times 100), its smallest and largest value and their ratio,
and whether the lightness is monotone (sequential) or monotone on each arm with the two arms mirrored (diverging).
It exits 1 if a ratio exceeds 1.15, a sequential ramp is not monotone in lightness, or the arms of a diverging
ramp differ in lightness by more than 0.02.

Why: a colour map that is to show a magnitude must give equal data differences equal colour differences and
be ordered in lightness (Crameri, Shephard, Heron 2020, Nat Commun 11:5444, doi:10.1038/s41467-020-19160-7).
The 1.15 bound is this project's own tolerance, not a value from that paper.
"""
import importlib.util
import json
import math
import os
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    shared = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', 'prototype', 'frames', 'shared')
    spec = importlib.util.spec_from_file_location('make_palettes', os.path.join(shared, 'make_palettes.py'))
    mp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mp)
    with open(os.path.join(shared, 'palettes.json'), encoding='ascii') as f:
        palettes = json.load(f)['palettes']

    def lab(h):
        return mp.rgb_to_oklab(mp.hex_to_rgb(h))

    def diff(a, b):
        return 100.0 * math.sqrt(sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))))

    bad = 0
    for name in sorted(palettes):
        for key in ('seq1', 'seq2', 'seq3', 'div'):
            ramp = palettes[name][key]
            d = [diff(a, b) for a, b in zip(ramp, ramp[1:])]
            L = [lab(c)[0] for c in ramp]
            if key == 'div':
                neg = [abs(L[3 - k] - L[3]) for k in (1, 2, 3)]      # distance in lightness from the neutral step
                pos = [abs(L[3 + k] - L[3]) for k in (1, 2, 3)]
                up = 0 < neg[0] < neg[1] < neg[2] and 0 < pos[0] < pos[1] < pos[2]
                mirror = max(abs(L[3 - k] - L[3 + k]) for k in range(1, 4))
                order = 'each arm monotone: %s; arms mirrored within %.3f' % (up, mirror)
                ok = up and mirror <= 0.02
            else:
                mono = all(b > a for a, b in zip(L, L[1:])) or all(b < a for a, b in zip(L, L[1:]))
                order = 'lightness monotone: %s' % mono
                ok = mono
            ratio = max(d) / min(d)
            ok = ok and ratio <= 1.15
            bad += 0 if ok else 1
            print('%-6s %-4s adjacent steps %.1f to %.1f (ratio %.2f); %s  %s' % (name, key, min(d), max(d), ratio, order, 'PASS' if ok else 'FAIL'))
    print('ALL PASS' if not bad else 'FAILED: %d' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
