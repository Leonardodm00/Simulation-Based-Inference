import json, sys, copy
sys.path.insert(0, '/home/claude/tool/hpc/pipeline')
import config as C
G = json.load(open('main_grid.json'))
synth = C._strip_docs(json.load(open('/home/claude/tool/hpc/pipeline/projects/synth/synth.json')))
def merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): merge(a[k], v)
        else: a[k] = v
agree = dis = 0; bad = []
for g in G:
    if g['syn']:
        m = copy.deepcopy(synth); merge(m, g['json'])
        vp = [p for p in C.validate(m) if 'max_cores' in p]
    else:
        # recorded: only the core rule is evaluable without a full recorded config; reproduce it with validate's own sized-job list
        J = g['json']
        sized = [J['search']['trial']['ncpus'], J['best_fit']['ncpus'], (J.get('sim') or {}).get('ncpus'), ((J.get('bank') or {}).get('verify') or {}).get('ncpus')]
        if None in sized: vp = ['?missing sized keys: %r' % sized]
        else: vp = ['x'] if J['resources']['max_cores'] < J['driver']['ncpus'] + max(sized) else []
    fp = g['probs'] or []
    if bool(vp) == bool(fp): agree += 1
    else: dis += 1; bad.append((g['syn'], g['mc'], g['drv'], g['tn'], g['bfn'], vp, fp))
print('agree', agree, 'disagree', dis); [print(b) for b in bad[:10]]
