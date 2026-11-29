import json, sys, copy
sys.path.insert(0, '/home/claude/tool/hpc/pipeline'); sys.path.insert(0, '/home/claude/tool/hpc')
import config as C
schema_keys = set(k for k, _ in C.SCHEMA) | set(k for k, _ in C.SCHEMA_SYNTHETIC)
def leaves(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, p + ('.' if p else '') + k)
    else:
        yield p, o
def merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): merge(a[k], v)
        else: a[k] = v
for name, base in [('main_cl_synth.json', '/home/claude/tool/hpc/pipeline/projects/synth/synth.json'), ('main_cl_illus.json', None)]:
    blk = json.load(open(name))
    print('==', name)
    ks = [k for k, _ in leaves(blk)]
    unknown = [k for k in ks if k not in schema_keys and not any(s.startswith(k + '.') for s in schema_keys) and not k.startswith('proposed')]
    print('leaf keys', len(ks), 'not in schema:', unknown)
    if base:
        full = C._strip_docs(json.load(open(base)))
        print('base synth.json validates:', C.validate(full))
        m = copy.deepcopy(full); merge(m, blk)
        print('synth.json + block:', C.validate(m))
        # drive the rule: lower max_cores
        for mc in [12, 9, 8]:
            m2 = copy.deepcopy(m); m2['resources']['max_cores'] = mc
            print('  max_cores', mc, '->', [p for p in C.validate(m2) if 'max_cores' in p])
