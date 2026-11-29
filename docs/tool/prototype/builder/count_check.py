"""Parameter counts of the joint model: closed-form formulas vs the real modules (hpc/dsn/backbone.py and
hpc/joint/stage2/joint_model.build_joint_model).  The formulas are what the model builder's prototype shows.
Usage: python3 count_check.py /home/claude/tool  -> table and PASS/FAIL; writes counts.json for the JS check."""
import itertools, json, math, sys
sys.path.insert(0, sys.argv[1] + "/hpc/dsn"); sys.path.insert(0, sys.argv[1] + "/hpc/joint/stage2"); sys.path.insert(0, sys.argv[1])
import torch
import backbone as B


def pick_G(c, cpg=16, gmax=32):
    for G in range(min(max(1, c // cpg), gmax), 0, -1):
        if c % G == 0:
            return G
    return 1


def enc_formula(d, wm, fam, E, fus, pool, W0=16, GW=16):
    sw, sd = B.allocate_stages(d, W0, wm, GW)
    n = 5 * 1 * W0 + 2 * W0                                     # stem conv (no bias) + GN
    cin = W0
    for w, k in zip(sw, sd):
        for b in range(k):
            s = 2 if b == 0 else 1
            if fam == 0:
                n += 3 * cin * w + 2 * w + 3 * w * w + 2 * w
            else:
                g = min(GW, w)
                n += cin * w + 2 * w + 3 * w * g + 2 * w + w * w + 2 * w
            if s != 1 or cin != w:
                n += cin * w + 2 * w
            cin = w
    nops = 3 if pool else 1
    fw = sw if fus else [sw[-1]]
    if fus:
        n += sum(2 * nops * w for w in fw)
    hin = nops * sum(fw)
    n += hin * E + E
    return n


def flow_formula(D, E, K, hf, hl, bins=10):
    out = D * (3 * bins - 1)
    per = (D + E) * hf + hf + (hl - 1) * (hf * hf + hf) + hf * out + out
    return K * per


def real(d, wm, fam, E, fus, pool, K, hf, hl):
    from joint_model import build_joint_model
    from sbi.utils import BoxUniform
    cfg = B.BackboneConfig(depth_exponent=d, width_multiplier=wm, block_family=fam, embedding_size=E,
                           head_fusion=bool(fus), head_pool_ops=("mean", "max", "std") if pool else ("mean",))
    bb = B.build_backbone(cfg)
    n_enc = sum(p.numel() for p in bb.parameters())
    prior = BoxUniform(torch.zeros(4), torch.ones(4))
    th = prior.sample((64,)); x = torch.randn(64, 256)
    est = build_joint_model(bb, prior, th, x, hidden_features=hf, num_transforms=K, num_bins=10,
                            flow_hidden_layers=hl)
    n_all = sum(p.numel() for p in est.parameters())
    return n_enc, n_all - n_enc


rows, ok = [], True
grid = [(3, 1.5, 0, 8, 0, 0, 4, 64, None), (4, 2.0, 0, 16, 0, 1, 6, 128, 2), (4, 2.0, 1, 16, 1, 1, 6, 128, 2),
        (5, 2.5, 1, 12, 1, 0, 8, 96, 1), (6, 3.0, 0, 16, 1, 1, 12, 256, 3), (6, 1.75, 1, 10, 0, 1, 5, 64, None),
        (3, 3.0, 1, 16, 1, 1, 4, 256, 4), (5, 1.5, 0, 14, 0, 0, 10, 160, None)]
torch.manual_seed(0)
for d, wm, fam, E, fus, pool, K, hf, hl in grid:
    re, rf = real(d, wm, fam, E, fus, pool, K, hf, hl)
    fe = enc_formula(d, wm, fam, E, fus, pool)
    ff = flow_formula(4, E, K, hf, K if hl is None else hl)
    good = (re == fe) and (rf == ff)
    ok &= good
    rows.append(dict(d=d, wm=wm, fam=fam, E=E, fus=fus, pool=pool, K=K, hf=hf, hl=hl, enc=re, flow=rf))
    print("%s d=%d wm=%.2f fam=%d E=%2d fus=%d pool=%d K=%2d hf=%3d hl=%s | enc real %8d formula %8d | flow real %8d formula %8d"
          % ("PASS" if good else "FAIL", d, wm, fam, E, fus, pool, K, hf, hl, re, fe, rf, ff))
json.dump(rows, open("/home/claude/work/builder/counts.json", "w"))
print("ALL PASS" if ok else "SOME FAILED")
