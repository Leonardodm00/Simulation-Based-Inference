#!/bin/bash
# make_frames.sh WORKTREE DATA_FROM OUT : the frames' build folder for the suites (SBITOOL_FRAMES_BUILD=OUT). OUT is new; the data files come from an
# earlier build (DATA_FROM; the frames' data scripts make them), the pages from the worktree's own generators.
set -e
W=$1; S=$2; G=$3; [ ! -e "$G" ] || { echo "$G exists: give a new folder"; exit 1; }
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2; F=$W/docs/tool/prototype/frames
for d in proc post diag emb kit; do mkdir -p $G/$d; ( cd $S/$d; for f in *; do case "$f" in *.dc.html) ;; *) cp -r "$f" $G/$d/ ;; esac; done ); done
gen() { ( cd $F/$1 && flock /tmp/heavy.lock python3 $2 $G/$3 ) | tail -1 | cut -c1-120; }
gen processing gen_proc.py proc; gen posteriors gen_post.py post; gen diagnostics gen_diag.py diag; gen embeddings gen_emb.py emb; gen shared/kit/demo gen_demo.py kit
