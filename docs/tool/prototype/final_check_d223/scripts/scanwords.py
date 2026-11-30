import json, glob, re, collections, sys
W = [r'prototype', r'illustrative', r'simulated wait', r'Illustrative recording', r'Synthetic tutorial data', r'synthetic', r'[Ll]ibrary:', r'row-major', r'both orders coincide', r'kept for this session', r'triangulat', r"default order is 5",
     r'Computing the', r'Queued', r'\d+\s?%', r'Interpolating', r'electrode \d+ of \d+', r'\(\d of \d\)', r'Giulia', r'LindDUP', r'D-\d{3}', r'S-A\d', r'simulated']
hits = collections.defaultdict(set)
for f in sorted(glob.glob('shots/*/*_texts.json')):
    T = json.load(open(f))
    for t in T:
        s = t.get('text', '') if isinstance(t, dict) else str(t)
        vis = t.get('visible', True) if isinstance(t, dict) else True
        if not vis: continue
        for w in W:
            if re.search(w, s): hits[(w, s[:140])].add(f.split('/')[1] + ':' + f.split('/')[2].split('_')[1])
for (w, s), fs in sorted(hits.items()): print(repr(w), '|', s, '|', sorted(fs)[:4], len(fs))
