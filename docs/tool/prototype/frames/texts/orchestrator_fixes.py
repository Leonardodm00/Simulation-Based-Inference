"""Fixes the orchestrator made to explain.json after the texts' implementer finished (2026-11-29). Idempotent: run it
again after any regeneration of explain.json from the implementer's scratch.   Usage: python3 orchestrator_fixes.py"""
import json
P = '/home/claude/work/proto/texts/explain.json'
d = json.load(open(P, encoding='utf8')); p = d['params']; n = 0
def setf(i, sec, key, new):
    global n
    if p[i][sec][key] != new: p[i][sec][key] = new; n += 1
def rep(i, sec, key, old, new):
    global n
    t = p[i][sec][key]
    if old in t: p[i][sec][key] = t.replace(old, new); n += 1
# the code's return values are quoted literals, not display names
for i, a in (('arm_A1', 'A1'), ('arm_A2', 'A2'), ('arm_A5', 'A5')):
    rep(i, 'expert', 'range', 'gives %s when' % a, "returns '%s' when" % a)
# no decision ID in a shown field
rep('sample_batch_rows', 'expert', 'range', 'SPEC sec. 2.7 (D-179):', 'SPEC sec. 2.7:')
# no campaign identifier in a shown field (the independent check's R1): the searches in words, arms as tokens
setf('dsn_on', 'expert', 'range',
     "A switch set by the search, not a range (joint_space.CAMPAIGNS): held at 0 in the search of @A1@, in the search of "
     "@A5@ and in the variant of @A5@ that also searches its term; held at 1 in the search of @A2@; searched "
     "(Categorical [0, 1]) in the variant of @A2@ that also searches its term and in the variant with both terms free. "
     "canonicalise_config clause (a) pins the metric-loss axes when it is 0. apply_overrides refuses it "
     "('a campaign switch, not a range').")
setf('rep_on', 'expert', 'range',
     "A switch set by the search, not a range (joint_space.CAMPAIGNS): held at 0 in the search of @A1@, in the search of "
     "@A2@ and in the variant of @A2@ that also searches its term; held at 1 in the search of @A5@; searched "
     "(Categorical [0, 1]) in the variant of @A5@ that also searches its term and in the variant with both terms free. "
     "canonicalise_config clause (b). npe_tune_joint.arm_for_config raises for dsn_on = rep_on = 1.")
setf('campaign', 'expert', 'range',
     "Six values, the keys of joint_space.CAMPAIGNS (config.py _CAMPAIGNS lists the same six): one for @A1@ (both terms "
     "off), one for @A2@ with the metric term always on, one for @A5@ with the replicate term always on, one variant of "
     "@A2@ and one of @A5@ in which the search also decides whether the term is on, and one with both terms free. "
     "Configuration: search.campaign (one search) or searches[].campaign (a list, config v11); the configuration block "
     "the builder writes carries the code's value for each. arm_for_config raises for dsn_on = rep_on = 1.")
# the independent check's W1: one of the three project configurations has no limit
setf('max_total_walltime_h', 'standard', 'typical',
     "400 h in two of the three project configurations in the repository, no limit in the third; empty means no time limit.")
json.dump(d, open(P, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('fields changed:', n)
