"""The builder's configuration blocks (space_cases.json, written by frame_check.js) through sci/pipeline's code (D-237),
and the builder's verdict compared with what that code does:
  (1) config.validate on the project's own file (giulia.json, linddup.json or synth.json) with the block merged in
      (the schema's checks, among them space_overrides' entries and search.flow.num_bins == 10, block 62);
  (2) joint_space.default_joint_space of the block's shape (it refuses a draws' upper bound below 4 * d_theta);
  (3) joint_space.apply_overrides on that space (an axis it does not know, a level it does not know, a numeric
      override that is not [lo, hi]);
  (4) for every search, joint_space.override_problems(spec, campaign): rule (i), the replay, exact over the
      combinations of the free categorical and switch axes; rule (ii), the draws below 4 * d_theta while rep_on can be 1.
      space_dimensions raises exactly when this list is not empty, before skopt is imported.
Only the modules that hold the rules are imported (joint_space, config): neither torch nor skopt is needed.
The builder is right on a case when it calls the block valid exactly when (1)-(4) all pass, when each class of problem
it reports is one the code shows, and when its override problems are the code's, text for text.
Usage: cd /tmp && python3 -I -B space_frame_oracle.py /home/claude/wt-pipeline"""
import copy, importlib, json, os, re, sys
sys.dont_write_bytecode = True
root = sys.argv[1]
sys.path[:0] = [root + '/hpc/joint/stage4', root + '/hpc/joint', root, root + '/hpc/pipeline']
import joint_space as JS
import config as CFG

PROJ = {n: json.load(open(root + '/hpc/pipeline/projects/%s/%s.json' % (n, n))) for n in ('giulia', 'linddup', 'synth')}
OUT = os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build')
cases = json.load(open(OUT + '/space_cases.json'))   # written by frame_check.js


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


def campaigns_of(block):
    if 'synthetic' in block:
        return list(dict.fromkeys(q['campaign'] for q in block['synthetic']['searches']))
    return [q['campaign'] for q in block['searches']] if block['searches'] else [block['search']['campaign']]


def real_verdict(case):
    block = case['block']
    out = {'validate': list(CFG.validate(merged(case['project'], block))), 'shape': None, 'apply': None, 'replay': [], 'draws': []}
    importlib.reload(JS)                         # apply_overrides changes the module's campaigns in place
    a = block['search']['shape_anchors']
    try:
        spec = JS.default_joint_space(a['p'], a['embedding_dim'], a['d_theta'])
    except ValueError as e:
        out['shape'] = str(e)
        return out
    try:
        JS.apply_overrides(spec, copy.deepcopy(block['search']['space_overrides']))
    except (KeyError, ValueError) as e:
        out['apply'] = str(e)
        return out
    for camp in campaigns_of(block):
        for axis, msg in JS.override_problems(spec, camp):
            (out['draws'] if msg.startswith('its lower end ') and axis == 'n_posterior_draws' else out['replay']).append((camp, axis, msg))
    return out


def builder_kind(t):
    if re.match(r'^(Configuration schema|search\.|best_fit\.|searches|synthetic\.)', t) or 'conditioner_hidden_layers' in t or 'num_bins' in t:
        return 'validate'
    if 'upper bound' in t and 'hard lower bound' in t:
        return 'shape'
    if re.match(r'^(space override names|level |apply_overrides)', t) or 'needs [lo, hi]' in t or 'is not one the space knows' in t:
        return 'apply'
    if re.search(r': n_posterior_draws: its lower end ', t):
        return 'draws'
    return 'replay'


def main():
    agree, rows, verdicts = 0, [], {}
    for case in cases:
        r = real_verdict(case)
        real_ok = not r['validate'] and r['shape'] is None and r['apply'] is None and not r['replay'] and not r['draws']
        kinds_b = set(builder_kind(p['text']) for p in case['probs'])
        kinds_r = set(k for k in ('validate', 'shape', 'apply', 'replay', 'draws') if r[k])
        # the override problems, text for text (the builder writes "<campaign>: <axis>: <message>")
        texts_b = sorted(p['text'] for p in case['probs'] if builder_kind(p['text']) in ('replay', 'draws'))
        texts_r = sorted('%s: %s: %s' % q for q in r['replay'] + r['draws'])
        ok = (case['valid'] == real_ok) and (kinds_b == kinds_r) and (texts_b == texts_r or r['apply'] is not None)
        agree += ok
        verdicts[case['tag']] = {'valid': real_ok, 'kinds': sorted(kinds_r)}
        if not ok:
            rows.append((case['tag'], case['valid'], sorted(kinds_b), sorted(kinds_r), r, texts_b, texts_r))
    json.dump(verdicts, open(OUT + '/space_oracle_verdicts.json', 'w'), indent=1, sort_keys=True)
    print('%d of %d cases agree' % (agree, len(cases)))
    for tag, vb, kb, kr, r, tb, tr in rows[:25]:
        print('DISAGREE %-40s builder valid=%s %s | code %s %s' % (tag, vb, kb, kr, json.dumps(
            {'validate': r['validate'][:2], 'shape': r['shape'], 'apply': r['apply'], 'only builder': [t for t in tb if t not in tr][:2],
             'only code': [t for t in tr if t not in tb][:2]})[:600]))
    return 0 if agree == len(cases) else 1


if __name__ == '__main__':
    sys.exit(main())
