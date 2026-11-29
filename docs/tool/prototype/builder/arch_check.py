"""Reference values for arch.js, from the real code (hpc/dsn/backbone.py) and the counts validated against the
real modules (count_check.py, 8 of 8).  Writes arch_ref.json; arch_check.js compares.
Usage: python3 arch_check.py /home/claude/tool"""
import itertools, json, math, random, sys
sys.path.insert(0, sys.argv[1] + "/hpc/dsn")
import torch
import backbone as B
from count_check import enc_formula, flow_formula

ref = {"alloc": [], "lengths": [], "counts": [], "groups": []}
for d in (3, 4, 5, 6):
    for i in range(31):                                   # wm 1.50, 1.55, ..., 3.00
        wm = round(1.5 + 0.05 * i, 2)
        sw, sd = B.allocate_stages(d, 16, wm, 16)
        ref["alloc"].append(dict(d=d, wm=wm, sw=sw, sd=sd))
# lengths from a forward pass of the real stem and stages on a 256-bin window
torch.manual_seed(0)
for d, wm, fam in [(3, 1.5, 0), (4, 2.0, 1), (5, 2.5, 0), (6, 3.0, 1), (6, 1.75, 0), (5, 1.6, 1)]:
    cfg = B.BackboneConfig(depth_exponent=d, width_multiplier=wm, block_family=fam)
    bb = B.build_backbone(cfg).eval()
    with torch.no_grad():
        x = bb.stem(torch.randn(1, 1, 256))
        L = [256, int(x.shape[-1])]
        for st in bb.stages:
            x = st(x)
            L.append(int(x.shape[-1]))
    ref["lengths"].append(dict(d=d, wm=wm, fam=fam, L=L))
for c in (16, 24, 32, 48, 64, 96, 112, 128, 144, 160, 256, 400, 512, 1024, 1296):
    ref["groups"].append(dict(c=c, G=B.pick_G(c, 16, 32)))
rng = random.Random(7)
for _ in range(60):
    d = rng.choice((3, 4, 5, 6)); wm = round(rng.uniform(1.5, 3.0), 2); fam = rng.choice((0, 1))
    E = rng.randint(8, 16); fus = rng.choice((0, 1)); pool = rng.choice((0, 1))
    K = rng.randint(4, 12); hf = rng.choice((64, 96, 128, 160, 192, 256)); hl = rng.choice((0, 1, 2, 3, 4))
    ref["counts"].append(dict(d=d, wm=wm, fam=fam, E=E, fus=fus, pool=pool, K=K, hf=hf, hl=hl,
                              enc=enc_formula(d, wm, fam, E, fus, pool), flow=flow_formula(4, E, K, hf, hl or K)))
ref["real"] = json.load(open("/home/claude/work/builder/counts.json"))
json.dump(ref, open("/home/claude/work/builder/arch_ref.json", "w"))
print("written arch_ref.json:", {k: len(v) for k, v in ref.items()})
