"""Scratch: builds rec_fixture's tree with search.gp_seed given, no repository file changed.
python3 build_fixture.py <repo> <gp_seed>"""
import os, sys
repo, seed = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, os.path.join(repo, "hpc", "pipeline", "tests"))
os.environ["REC_KEEP"] = "1"
import test_smoke_synthetic as TS
import rec_fixture as RF
small = TS._small
TS._small = lambda root, searches=None, **over: small(root, searches=searches, **dict(over, **{"search.gp_seed": seed}))
try:
    print(RF.fixture()["root"])
finally:
    RF.cleanup()
