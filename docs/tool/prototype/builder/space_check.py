"""Reference values for space.js from the real code: joint_space.default_joint_space, apply_overrides (errors, pins,
frees), the campaigns' free axes, and config._check_value for search.space_overrides.  Writes space_ref.json.
Usage: python3 -I space_check.py /home/claude/wt-pipeline  (sci/pipeline, block 62; D-237)"""
import copy, importlib, json, os, sys
sys.dont_write_bytecode = True        # the checkout is read, never written
root = sys.argv[1]
sys.path.insert(0, root + '/hpc/joint/stage4'); sys.path.insert(0, root + '/hpc/joint'); sys.path.insert(0, root)
import joint_space as JS
sys.path.insert(0, root + '/hpc/pipeline')
import config as CFG

ref = {'defaults': [], 'overrides': [], 'schema': [], 'free': {}}
for shape in [dict(p=23, embedding_dim=64, d_theta=23), dict(p=14, embedding_dim=64, d_theta=14), dict(p=4, embedding_dim=8, d_theta=4),
              dict(p=50, embedding_dim=16, d_theta=50), dict(p=23, embedding_dim=64, d_theta=23, n_train=12000),
              dict(p=23, embedding_dim=64, d_theta=23, n_train=900)]:
    sp = JS.default_joint_space(shape['p'], shape['embedding_dim'], shape['d_theta'], n_train=shape.get('n_train'))
    ref['defaults'].append(dict(shape=shape, ranges={a: list(sp.range_of(a)) for a in JS.JOINT_KNOB_ORDER}))
cases = [
    {"depth_exponent": [3, 5], "embedding_size": [16, 64], "head_pool_ops": [0, 1]},
    {"depth_exponent": [4, 4]}, {"block_family": [0]}, {"block_family": [0, 0]}, {"block_family": [0, 2]},
    {"loss_type": ["triplet", "joint"]}, {"loss_type": ["triplet"]}, {"width_multiplier": [2.5, 2.0]},
    {"width_multiplier": [2.0, 2.5, 3.0]}, {"dsn_on": [0, 1]}, {"nonsense": [1, 2]}, {"batch_size_npe": [128, 512]},
    {"margin": [0.3, 0.6]}, {"lr": [0.0001, 0.0001]}, {"head_pool_ops": [1]}, {"mining_strategy": ["hard", "medium"]},
    {"head_pool_ops": [0]}, {"block_family": []}, {"lr": [0.001]}, {"Bad-Name": [1, 2]}, {"margin": "x"},
    {"loss_type": ["joint", "joint_sep"], "n_posterior_draws": [60, 300]}, {"warmup_frac_rep": [0.1, 0.4], "log10_lambda_dsn": [-2.0, -1.0]},
    {"mining_strategy": ["easy_positive", "hard"], "angular_alpha_deg": [2.0, 10.0], "lambda_sep": [0.2, 0.5]},
]
for ov in cases:
    importlib.reload(JS)
    sp = JS.default_joint_space(23, 64, 23)
    rec = dict(ov=ov)
    try:
        JS.apply_overrides(sp, copy.deepcopy(ov))
        rec['error'] = None
        rec['ranges'] = {a: list(sp.range_of(a)) for a in ov if a in JS.JOINT_KNOB_ORDER}
        rec['pinned'] = {n: {k: v for k, v in c.pinned.items()} for n, c in JS.CAMPAIGNS.items()}
    except (KeyError, ValueError) as e:
        rec['error'] = str(e)
    ref['overrides'].append(rec)
    rec['schema'] = CFG._check_value('search.space_overrides', 'space_overrides', ov)
    # [D-237] block 62a: the tuner's refusal, word for word, for every campaign (only where apply_overrides passed)
    if rec.get('error') is None:
        rec['problems'] = {n: ['%s: %s' % (a, m) for a, m in JS.override_problems(sp, n)] for n in JS.CAMPAIGNS}
importlib.reload(JS)
for n in JS.CAMPAIGNS:
    ref['free'][n] = list(JS.free_axes(n))
ref['canon'] = {k: v for k, v in JS.INACTIVE_CANONICAL.items()}
ref['order'] = list(JS.JOINT_KNOB_ORDER)
ref['prov'] = dict(JS.RANGE_PROVENANCE)
try:
    JS.default_joint_space(150, 64, 150)
    ref['draws_error'] = None
except ValueError as e:
    ref['draws_error'] = str(e)
ref['schema_extra'] = [CFG._check_value('search.space_overrides', 'space_overrides', v) for v in ([1, 2], {"x": [2, 1]})]
# ---- the catalogue's entries the frame's controls cannot produce (V7.4): each message made once by the pipeline's own
# function, with an input that triggers it, and mapped to its entry by the entry's own pattern (read from frame_space.js;
# frame_check.js maps the same messages with the frame's _catOf, first match first)
import re as _re
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frame_space.js'), encoding='utf8').read()
_cat = _src[_src.index('_catalogue() {'):]
_cat = _cat[:_cat.index('\n}\n')]
PATS = [(m.group(1), m.group(2), m.group(3) == 'true') for m in
        _re.finditer(r"R\('([a-z0-9-]+)', '[^']*', /((?:\\.|[^/])+)/[a-z]*, (true|false)", _cat)]


def _validate(project, fn):
    d = CFG._strip_docs(copy.deepcopy(json.load(open(root + '/hpc/pipeline/projects/%s/%s.json' % (project, project)))))
    fn(d)
    return CFG.validate(d)


def _raises(fn):
    try:
        fn()
    except (KeyError, ValueError, SystemExit) as e:
        return e.args[0] if isinstance(e, KeyError) and e.args else str(e)
    return None


def _setk(path, v):
    def f(d):
        o = d
        for k in path[:-1]:
            o = o[k]
        o[path[-1]] = v
    return f


def _spec():
    importlib.reload(JS)
    return JS.default_joint_space(23, 64, 23)


_two = [{'name': 'A1', 'campaign': 'S-A1', 'max_cores': None}, {'name': 'A1', 'campaign': 'S-A2-only', 'max_cores': None}]
_same = [{'name': 'A1', 'campaign': 'S-A1', 'max_cores': None}, {'name': 'B1', 'campaign': 'S-A1', 'max_cores': None}]
_cores = [{'name': 'A1', 'campaign': 'S-A1', 'max_cores': 1}]


def _synth_bad(d):
    d['synthetic']['searches'][0]['name'] = '-bad'


TRIG = {
    'ov-object': lambda: _validate('giulia', _setk(['search', 'space_overrides'], [1])),
    'ov-axis-name': lambda: _validate('giulia', _setk(['search', 'space_overrides'], {'Bad-Name': [0, 1]})),
    'ov-empty': lambda: _validate('giulia', _setk(['search', 'space_overrides'], {'margin': []})),
    'ov-lohi-schema': lambda: _validate('giulia', _setk(['search', 'space_overrides'], {'margin': [0.6, 0.3]})),
    'ap-no-axis': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'nope': [0, 1]})),
    'ap-switch': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'dsn_on': [0, 1]})),
    'ap-levels': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'block_family': [0, 0]})),
    'ap-level-unknown': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'block_family': [7]})),
    'ap-numeric-two': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'margin': [0.1, 0.2, 0.3]})),
    'ap-lohi': lambda: _raises(lambda: JS.apply_overrides(_spec(), {'margin': [0.6, 0.3]})),
    'sp-dtheta': lambda: _raises(lambda: JS.default_joint_space(23, 64, 0)),
    'cfg-hidden-layers': lambda: _validate('giulia', _setk(['search', 'flow', 'conditioner_hidden_layers'], 0)),
    'cfg-num-bins': lambda: _validate('giulia', _setk(['search', 'flow', 'num_bins'], 8)),
    'cfg-budget': lambda: _validate('giulia', _setk(['search', 'n_initial_points'], 0)),
    'cfg-anchors': lambda: _validate('giulia', _setk(['search', 'shape_anchors', 'p'], 0)),
    'cfg-campaign': lambda: _validate('giulia', _setk(['search', 'campaign'], 'S-XX')),
    'cfg-searches-names': lambda: _validate('linddup', _setk(['searches'], _two)),
    'cfg-searches-campaign': lambda: _validate('linddup', _setk(['searches'], _same)),
    'cfg-searches-cores': lambda: _validate('linddup', _setk(['searches'], _cores)),
    'cfg-synthetic': lambda: _validate('synth', _synth_bad),
}
try:
    import npe_tune_joint as NTJ     # the command line's loader (imports numpy and joint_space only at its top)
    TRIG['cli-object'] = lambda: _raises(lambda: NTJ.load_space_overrides('[1, 2]'))
except Exception as e:               # noqa: BLE001 -- reported, not hidden
    print('cli-object: npe_tune_joint not importable here: %s: %s' % (type(e).__name__, e))
ref['cat_msgs'] = {}
cat_bad, cat_none = [], []
for cid, pat, reach in PATS:
    if reach:
        continue                     # made through the controls by frame_check.js
    if cid not in TRIG:
        cat_none.append(cid)
        continue
    got = TRIG[cid]()
    msgs = got if isinstance(got, list) else ([got] if got else [])
    hit = [m for m in msgs if _re.search(pat, m)]
    first = [next((c for c, p, _r in PATS if _re.search(p, m)), None) for m in hit]
    if not hit or any(f != cid for f in first):
        cat_bad.append('%s: %r (first match %r)' % (cid, msgs[:2], first))
    else:
        ref['cat_msgs'][cid] = hit[0]
print('catalogue: %d of %d file/CLI-only entries produced by the code and mapped to their own entry%s%s'
      % (len(ref['cat_msgs']), len([1 for _c, _p, r in PATS if not r]),
         ('; NOT MAPPED: ' + ' | '.join(cat_bad)) if cat_bad else '', ('; NOT TRIGGERED: ' + ', '.join(cat_none)) if cat_none else ''))
if cat_bad or cat_none:
    print('CATALOGUE CHECK FAILED')
json.dump(ref, open(os.environ.get('BUILDER_OUT', '/home/claude/work/frames_d232/build') + '/space_ref.json', 'w'))
print('written space_ref.json:', {k: len(v) for k, v in ref.items()})
if cat_bad or cat_none:
    sys.exit(1)
