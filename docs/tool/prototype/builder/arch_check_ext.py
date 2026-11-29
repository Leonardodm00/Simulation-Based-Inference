"""Reference values for arch.js on the search UI's whole domain (depth 1-7, multiplier 1.10-4.00), beyond the
3-6 x 1.5-3.0 that arch_check.py covers: stage allocation from hpc/dsn/backbone.py, encoder parameter counts from
the real modules (numel; models above 6e7 parameters are skipped to keep memory small), and lengths from a forward
pass.  Writes arch_ref_ext.json; arch_check_ext.js compares.   Usage: python3 arch_check_ext.py /home/claude/tool"""
import json, random, sys
sys.path.insert(0, sys.argv[1] + "/hpc/dsn")
import torch
import backbone as B
from count_check import enc_formula

ref = {"alloc": [], "real": [], "formula": [], "lengths": []}
WMS = [round(1.10 + 0.05 * i, 2) for i in range(59)]           # 1.10, 1.15, ..., 4.00
for d in range(1, 8):
    for wm in WMS:
        sw, sd = B.allocate_stages(d, 16, wm, 16)
        ref["alloc"].append(dict(d=d, wm=wm, sw=list(sw), sd=list(sd)))


def real_enc(d, wm, fam, E, fus, pool):
    cfg = B.BackboneConfig(depth_exponent=d, width_multiplier=wm, block_family=fam, embedding_size=E,
                           head_fusion=bool(fus), head_pool_ops=("mean", "max", "std") if pool else ("mean",))
    return sum(p.numel() for p in B.build_backbone(cfg).parameters())


torch.manual_seed(0)
rng = random.Random(11)
corners = [(1, 1.1), (1, 4.0), (2, 1.2), (2, 3.6), (7, 1.1), (7, 1.2), (3, 4.0), (4, 3.5), (6, 3.6), (7, 1.5)]
picks = corners + [(rng.randint(1, 7), rng.choice(WMS)) for _ in range(40)]
for d, wm in picks:
    fam, E, fus, pool = rng.choice((0, 1)), rng.choice((8, 16, 32, 64)), rng.choice((0, 1)), rng.choice((0, 1))
    f = enc_formula(d, wm, fam, E, fus, pool)
    ref["formula"].append(dict(d=d, wm=wm, fam=fam, E=E, fus=fus, pool=pool, enc=f))
    if f <= 6e7:
        ref["real"].append(dict(d=d, wm=wm, fam=fam, E=E, fus=fus, pool=pool, enc=real_enc(d, wm, fam, E, fus, pool)))
for d, wm, fam in [(1, 1.5, 0), (2, 1.2, 1), (7, 1.2, 0), (7, 1.1, 1), (2, 3.6, 0)]:
    bb = B.build_backbone(B.BackboneConfig(depth_exponent=d, width_multiplier=wm, block_family=fam)).eval()
    with torch.no_grad():
        x = bb.stem(torch.randn(1, 1, 256)); L = [256, int(x.shape[-1])]
        for st in bb.stages:
            x = st(x); L.append(int(x.shape[-1]))
    ref["lengths"].append(dict(d=d, wm=wm, fam=fam, L=L))
json.dump(ref, open("/home/claude/work/builder/arch_ref_ext.json", "w"))
print("written arch_ref_ext.json:", {k: len(v) for k, v in ref.items()},
      "formula vs real:", sum(1 for r in ref["real"] for g in ref["formula"] if all(r[k] == g[k] for k in r if k != "enc")
                              and r["enc"] == g["enc"]), "of", len(ref["real"]), "agree")
