import sys, torch
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import joint_model as J
sd = {"w": torch.arange(6.).reshape(2, 3), "n": torch.tensor([float("nan"), 1.0]), "i": torch.tensor(3)}
cp = {k: v.clone() for k, v in sd.items()}
assert J.state_differs(sd, cp) is None
c = dict(cp); c["w"] = c["w"].clone(); c["w"][0, 0] = 1e-30
assert "values differ" in J.state_differs(sd, c)
c = dict(cp); c["w"] = c["w"].double(); assert "w:" in J.state_differs(sd, c)
c = dict(cp); del c["i"]; assert "keys differ" in J.state_differs(sd, c)
c = dict(cp); c["w"] = c["w"].reshape(3, 2); assert "w:" in J.state_differs(sd, c)
# load_checkpoint: a foreign digest with equal tensors passes; changed tensors refuse
class M(torch.nn.Module):
    def __init__(s):
        super().__init__(); s.l = torch.nn.Linear(3, 2); s.meta = {}
    load_checkpoint = J.JointDSNNPE.load_checkpoint
m = M(); st = {k: v.clone() for k, v in m.state_dict().items()}
ck = {"format": "joint_dsn_npe/1", "model_state": st, "model_sha256": J.state_sha256(st), "meta": {}}
M().load_checkpoint(ck)                                   # true digest
ck2 = dict(ck); ck2["model_sha256"] = "0" * 64
M().load_checkpoint(ck2)                                  # foreign digest, same tensors
class Bad(M):
    def load_state_dict(s, sd, strict=True):
        r = super().load_state_dict(sd, strict=strict)
        with torch.no_grad(): s.l.bias.add_(1e-3)
        return r
try:
    Bad().load_checkpoint(ck2); raise SystemExit("FAIL: altered state accepted")
except RuntimeError as e:
    assert "values differ" in str(e), e
print("ALL 8 CHECKS PASSED")
