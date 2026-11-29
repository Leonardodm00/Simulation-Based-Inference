import json, re, glob
FORB = re.compile(r'S-A\d|Giulia|LindDUP|\bD-\d{2,3}\b')
names = json.load(open('/home/claude/work/proto/shared/names.json'))
for f in ['arms', 'builder', 'main', 'preprocess', 'inspect', 'bench']:
    T = json.load(open('/home/claude/work/proto/tours/%s.tours.json' % f))
    md = open('/home/claude/work/proto/tours/%s.md' % f, encoding='utf-8').read()
    nonascii = sorted(set(ch for ch in md if ord(ch) > 127))
    forb = FORB.findall(md)
    secs = [x for x in re.split(r'^#{2,3} (?=(?:Tour )?\d)', md, flags=re.M)[1:]]
    issues = []
    if len(secs) != len(T['tours']): issues.append('tour count page %d vs json %d' % (len(secs), len(T['tours'])))
    for k, (sec, t) in enumerate(zip(secs, T['tours'])):
        title = re.sub(r'^(Tour )?\d+[.:]\s*', '', sec.splitlines()[0]).strip()
        want = re.sub(r'@(A\d)@', lambda m: names['arms'][m.group(1)], t['title']).replace('@synth@', names['presets']['synth'])
        if title != want: issues.append('tour %d title: page %r vs json %r' % (k + 1, title, want))
        steps = [x.rstrip(':').rstrip('.') for x in re.findall(r'^\d+\. \*\*(.+?)\*\*', sec, flags=re.M)]
        jt = [re.sub(r'@(A\d)@', lambda m: names['arms'][m.group(1)], s['title']) for s in t['steps']]
        if len(steps) != len(jt): issues.append('tour %s: %d steps on page vs %d' % (t['id'], len(steps), len(jt)))
        for a, b in zip(steps, jt):
            if a.rstrip('.') != b.rstrip('.'): issues.append('tour %s step title: %r vs %r' % (t['id'], a, b))
        if 'In more detail' not in sec: issues.append('tour %s: no In more detail' % t['id'])
    # tour texts: forbidden + tokens
    tt = json.dumps(T, ensure_ascii=False)
    print(f, 'tours', len(T['tours']), 'steps', sum(len(t['steps']) for t in T['tours']), '| page non-ASCII:', ''.join(nonascii)[:40], '| page forbidden:', forb[:5], '| tours forbidden:', FORB.findall(tt)[:5])
    for i in issues[:12]: print('   ', i)
