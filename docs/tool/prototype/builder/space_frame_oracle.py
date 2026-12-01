"""The builder's configuration blocks (space_cases.json, written by frame_check.js) through the real code, and the
builder's verdict compared with what the code does:
  (1) config.validate on the project's own file (giulia.json, linddup.json or synth.json) with the block merged in;
  (2) joint_space.apply_overrides on the default space of the block's shape;
  (3) for every search, the GP's replay as the tuner runs it: points of the campaign's space (random, plus every
      switch and loss-type level at the lower and upper ends of the rest) -> config_from_point (pins, canonicalisation,
      the legality projection) -> point_from_config -> inside the space? (skopt refuses a point outside it);
  (4) the draws' hard lower bound 4 d_theta (default_joint_space's docstring; no code checks an override against it).
The builder is right on a case when it calls the block valid exactly when (1)-(4) all pass, and when each class of
problem it reports is one the code shows.   Usage: python3 space_frame_oracle.py /home/claude/tool"""
import copy, importlib, itertools, json, sys
root = sys.argv[1]
sys.path[:0] = [root + '/hpc/joint/stage4', root + '/hpc/joint', root, root + '/hpc/pipeline']
import joint_space as JS
import config as CFG
from skopt import Optimizer
from skopt.space import Space, Categorical

PROJ = {n: json.load(open(root + '/hpc/pipeline/projects/%s/%s.json' % (n, n))) for n in ('giulia', 'linddup', 'synth')}
import os
cases = json.load(open(os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build') + '/space_cases.json'))   # written by frame_check.js


def merged(project, block):
    data = CFG._strip_docs(copy.deepcopy(PROJ[project]))
    s = data['search']
    for k, v in block['search'].items():
        s[k] = copy.deepcopy(v)
    if 'synthetic' in block:                      # a synthetic project: its searches are synthetic.searches (SCHEMA_SYNTHETIC)
        data['synthetic']['searches'] = copy.deepcopy(block['synthetic']['searches'])
        return data
    data['searches'] = copy.deepcopy(block['searches'])
    if block['searches'] is not None:            # each search names its campaign (the card's merge note)
        s.pop('campaign', None)
        s.pop('arm', None)
    return data


def probe_points(S, free):
    """Every combination of the switches and loss types at the low and the high end of the other dimensions."""
    keys = [k for k in ('dsn_on', 'rep_on', 'loss_type', 'mining_strategy') if k in free]
    levels = [list(S.dimensions[free.index(k)].categories) if isinstance(S.dimensions[free.index(k)], Categorical)
              else list(range(S.dimensions[free.index(k)].low, S.dimensions[free.index(k)].high + 1)) for k in keys]
    out = []
    for end in (0, 1):
        base = []
        for d in S.dimensions:
            base.append((d.categories[0] if end == 0 else d.categories[-1]) if isinstance(d, Categorical) else (d.low if end == 0 else d.high))
        for combo in itertools.product(*levels):
            pt = list(base)
            for k, v in zip(keys, combo):
                pt[free.index(k)] = v
            out.append(pt)
    return out


def replay_failures(spec, camp, n_random=120):
    free = list(JS.campaign(camp).free())
    dims = JS.space_dimensions(spec, camp)
    S = Space(dims)
    pts = probe_points(S, free) + S.rvs(n_samples=n_random, random_state=0)
    bad = set()
    for pt in pts:
        back = JS.point_from_config(JS.config_from_point(list(pt), camp, spec), camp)
        if back not in S:
            for a, v, d in zip(free, back, dims):
                if v not in d:
                    bad.add(a)
    if bad:                                      # confirm with the optimiser itself, as the replay calls it
        try:
            Optimizer(dims, random_state=0).tell(back if back not in S else back, 1.0)
        except ValueError:
            pass
    return sorted(bad)


def real_verdict(case):
    block = case['block']
    out = {'validate': [], 'apply': None, 'replay': {}, 'draws': False}
    out['validate'] = CFG.validate(merged(case['project'], block))
    importlib.reload(JS)                         # apply_overrides changes the module's campaigns in place
    a = block['search']['shape_anchors']
    try:
        spec = JS.default_joint_space(a['p'], a['embedding_dim'], a['d_theta'])
    except ValueError as e:                      # 4 d_theta above the draws' upper bound
        out['draws'] = True
        out['apply'] = None
        return out
    try:
        JS.apply_overrides(spec, copy.deepcopy(block['search']['space_overrides']))
    except (KeyError, ValueError) as e:
        out['apply'] = str(e)
        return out
    if 'synthetic' in block:
        camps = list(dict.fromkeys(q['campaign'] for q in block['synthetic']['searches']))
    else:
        camps = [q['campaign'] for q in block['searches']] if block['searches'] else [block['search']['campaign']]
    for camp in camps:
        try:
            f = replay_failures(spec, camp)
        except Exception as e:                   # a space the optimiser cannot even be built on
            f = ['<space: %s: %s>' % (type(e).__name__, str(e)[:80])]
        if f:
            out['replay'][camp] = f
        c = JS.campaign(camp)
        rep_can_be_on = 'rep_on' in c.free() or c.pinned.get('rep_on') == 1
        if rep_can_be_on and spec.range_of('n_posterior_draws')[0] < 4 * a['d_theta']:     # free or pinned: the term reads it
            out['draws'] = True
    return out


agree, rows = 0, []
for case in cases:
    r = real_verdict(case)
    real_ok = not r['validate'] and r['apply'] is None and not r['replay'] and not r['draws']
    kinds_b = set()
    for p in case['probs']:
        t = p['text']
        if p['sev'] == 'gap' or t.startswith('Configuration schema') or 'conditioner_hidden_layers' in t:
            kinds_b.add('validate')
        elif t.startswith('apply_overrides'):
            kinds_b.add('apply')
        elif 'n_posterior_draws must start' in t or 'upper bound' in t:
            kinds_b.add('draws')
        else:
            kinds_b.add('replay')
    kinds_r = set(k for k, bad in (('validate', r['validate']), ('apply', r['apply']), ('replay', r['replay']), ('draws', r['draws'])) if bad)
    # a replay problem can only be seen once apply_overrides passed; the builder reports it regardless (it is a
    # separate rule), so compare the replay class only where the code got that far
    if r['apply'] is not None:
        kinds_b.discard('replay')
    ok = (case['valid'] == real_ok) and (kinds_b == kinds_r)
    agree += ok
    if not ok:
        rows.append((case['tag'], case['valid'], sorted(kinds_b), sorted(kinds_r), r))
print('%d of %d cases agree' % (agree, len(cases)))
for tag, vb, kb, kr, r in rows[:25]:
    print('DISAGREE %-40s builder valid=%s %s | code %s %s' % (tag, vb, kb, kr,
          json.dumps({'validate': r['validate'][:2], 'apply': r['apply'], 'replay': r['replay'], 'draws': r['draws']})[:400]))
sys.exit(0 if agree == len(cases) else 1)
