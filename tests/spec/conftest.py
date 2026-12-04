import os, sys
os.environ.setdefault("WT_SBIX_DIR", "/home/claude/sbix_rap")
HERE = os.path.dirname(os.path.abspath(__file__))
WT = os.path.abspath(os.path.join(HERE, "..", "..", "hpc", "pipeline", "projects", "linddup", "window_test"))
sys.path.insert(0, WT)
