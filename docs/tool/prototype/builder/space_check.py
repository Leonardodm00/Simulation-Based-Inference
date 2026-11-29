"""Reference values for space.js from the real code: joint_space.default_joint_space, apply_overrides (errors, pins,
frees), the campaigns' free axes, and config._check_value for search.space_overrides.  Writes space_ref.json.
Usage: python3 space_check.py /home/claude/tool"""
import copy, importlib, json, sys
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
importlib.reload(JS)
for n in JS.CAMPAIGNS:
    ref['free'][n] = list(JS.free_axes(n))
ref['canon'] = {k: v for k, v in JS.INACTIVE_CANONICAL.items()}
ref['order'] = list(JS.JOINT_KNOB_ORDER)
ref['prov'] = dict(JS.RANGE_PROVENANCE)
json.dump(ref, open('/home/claude/work/builder/space_ref.json', 'w'))
print('written space_ref.json:', {k: len(v) for k, v in ref.items()})
