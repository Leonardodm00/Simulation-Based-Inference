import json, sys, glob, os, collections
for d in sys.argv[1:]:
    files = sorted(glob.glob(os.path.join(d, '*_audit.json')))
    tot = collections.Counter(); rows = []
    for f in files:
        A = json.load(open(f)); fs = A.get('findings', A if isinstance(A, list) else [])
        for x in fs:
            sev = x.get('severity'); kind = x.get('kind')
            if sev in ('high', 'medium'):
                tot[(sev, kind)] += 1
                a = x.get('a') or {}; b = x.get('b') or {}
                rows.append('%s %s %s | %r x %r %s' % (os.path.basename(f).replace('_audit.json', ''), sev, kind, (a.get('text') or a.get('path') or '')[:40], (b.get('text') or b.get('path') or '')[:40], x.get('detail', '')[:80] if isinstance(x.get('detail'), str) else ''))
    print('==', d, len(files), 'audits;', dict(tot))
    for r in rows[:int(os.environ.get('N', '40'))]: print('  ', r)
