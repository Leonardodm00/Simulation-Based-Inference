"""Block 81: the tool's configuration -- ONE table of keys (specs/SPEC.md
block 81; plan B block 81; GD7, D-243 (2), D-280 Q11 (a), Q12, Q14 (b), Q17,
Q21).

Every parameter a layout shows is ONE row of KEYS: the engines validate
against it, the pages read it (params_for_kit), and the configuration file
`<project>/config/sbitool.json` holds the five sections with ONLY the values
that were set (set_value, write; `stored` lists them, `reset` removes one). A
key not in the file follows its default at every `read`, whatever gives that
default: the table, or a context (the bundle's draws and seed, the
recording's end). A file holding every key is read the same way. The rows' values
are copied from the frozen layouts (docs/tool/prototype/frames/<layout>/
<layout>_layout.js, `params`) and pinned by the contract test
(sbitool/tests/test_smoke_tool_toolconfig.py, T81g), whose DEPARTURES lists
the rows and fields that differ from the frames on purpose, each with its
decision (D-307: the ranges of dynamics.span.* and inference.span.*; D-305:
the rows inference.node.*, and three of inference.conditional.*, block 84a;
D-337: the defaults of inference.conditional.point and .draw, block E3).
The names, chip labels and explanations of the parameters stay in the
layouts; this module holds none and computes nothing.

Notation
    cfg       a FLAT dict {key: value}, key dotted, its first part the section
              (`processing.extraction.w_size_s`); the values in their stored
              (canonical) form, see `normalise`.
    by_recording  a kind (block E1; D-337, D1): one list of electrode ids per
              recording, {subject: ids}, subject = "<label>/<name>". A subject
              that is not in it has the empty list; an empty list is not
              stored. `of_subject` gives one recording's list, `exclusions`
              what a recording leaves out, the one place where that is
              decided, but for LEFT_OUT_HERE (block E2): the subregions that
              Posteriors alone leaves out, read there. The kit is given such
              a row as an `ids` parameter: the list of the page's own
              recording.
    row       one dict of KEYS (fields: ROW_FIELDS).
    [lo, hi]  a row's `range`, inclusive; `step` the typed field's increment;
              with `step_only`, v is valid iff (v - lo) / step is within
              STEP_TOL of an integer. hi None: NO STATIC UPPER END, the
              maximum is the context's, unknown here (a T_rec row's is the
              recording's duration: the 299 and 300 s of the frame are its
              illustrative recording's, D-307). `range` None: neither end is
              static. What a page is given is in `params_for_kit`.
    context   a dict of data-dependent values (CONTEXTS):
              T_rec          the recording's duration [s], float > 0;
              bundle_sample  the bundle's sample {"n_post", "seed", "M"}:
                             n_post draws per window, the seed, M the
                             ensemble's networks (n_post must be a multiple
                             of M, as infer.run requires);
              draws          S, the number of draws of the node's posterior
                             (its record "sample"), int >= 1; the range of
                             inference.conditional.draw is then [0, S - 1];
              heldout_arrays {"n_post"}: the draws per observation the
                             evaluation's held-out arrays hold (Q7); the range
                             of diagnostics.draws.per_observation is then
                             [min(50, n_post), n_post].
              A rule applies only when its context value is given; without
              it only the static range (when any) is checked. A key whose
              context can widen that range (WIDENING_CONTEXTS) is then checked
              for its kind, its step and a minimum of 1 (0 for the seed, whose
              static minimum is 0), not for the static range: a value stored
              under a context never makes the file unreadable without it. Such
              a key is SET outside its static range only with the context
              (set_value).

Stored form of the special values (own decisions, reported to the
orchestrator):
    none_at   `processing.extraction.mfr_max_hz`: the kit value 0 is stored
              None ("no upper threshold", schema.EXTRACTION_OPTIONAL_KEYS).
              `inference.conditional.draw`: the kit value -1 is stored None
              ("the first of the conditioning draws", found by the engine from
              the node's draws and the seed; block E3).
    None for `inference.span.end_s` (NONE_MEANS_CONTEXT): "the recording's
              end"; its default without a T_rec context, resolved to T_rec
              by `defaults(context=...)`. No default is ever written.

Pure ASCII, LF only.
"""

import copy
import json
import math
import numbers
import os
import re
import tempfile

import numpy as np

from sbitool import bursts as BU
from sbitool import schema
from sbitool.problems import Refusal, problem

CONFIG_SCHEMA = "sbitool_config/1"
CONFIG_FILE = ("config", "sbitool.json")          # passed to project.path_for
SECTIONS = ("processing", "dynamics", "diagnostics", "inference", "embeddings")
LAYOUT_OF_SECTION = {"processing": "processing", "dynamics": "dynamics",
                     "diagnostics": "diagnostics", "inference": "posteriors",
                     "embeddings": "embeddings"}
BY_RECORDING = "by_recording"        # {subject: sorted distinct electrode ids} (block E1)
KINDS = ("int", "float", "bool", "choice", "ids", BY_RECORDING)
EXCLUDED = "processing.excluded_electrodes"     # left out in every recording of the project
EXCLUDED_HERE = "processing.excluded_electrodes_by_recording"      # ... in one recording
DROPPED_HERE = "processing.excluded_subregions_by_recording"       # centres, of one recording
LEFT_OUT_HERE = "inference.left_out_subregions_by_recording"       # centres, Posteriors only (E2)
ROW_FIELDS = ("key", "section", "layout", "param_id", "kind", "default", "range", "step",
              "step_only", "options", "unit", "display", "fixed", "none_at", "context",
              "exists")
CONTEXTS = {"T_rec": "[s]", "bundle_sample": ("n_post", "seed", "M"), "draws": "int",
            "heldout_arrays": ("n_post",)}
# the contexts that can widen a row's static range (`_range`): the bundle's sample
# (inference.n_post, inference.seed) and the held-out arrays (diagnostics.draws.per_observation);
# the rows of T_rec and `draws` have no static upper end
WIDENING_CONTEXTS = ("bundle_sample", "heldout_arrays")
CONTEXT_FREE_MIN = 1     # the least value of such a row without its context
STEP_TOL = 1e-9          # (v - lo) / step within this of an integer (step_only)
RANGE_RTOL = 1e-12       # a range end is inclusive up to this relative tolerance
PROBLEM_NAME = "Configuration"
FILE_PROBLEM_NAME = "Configuration file"
# keys whose stored None means the context's value (see the module's docstring)
NONE_MEANS_CONTEXT = {"inference.span.end_s": "T_rec"}
# a T_rec row that the engine clips at T_rec rather than refusing above it
# (the frame: t_end = min(span end, T), dyn_layout.js line 20)
CLIPPED_AT_T_REC = ("dynamics.span.end_s",)
# the words that make a key a level or a fraction (Q12: stored in (0, 1))
FRACTION_WORDS = ("level", "fraction")
BANDPASS_OFF = "off"
REFERENCE_NONE = "none"
_DIGITS = re.compile(r"^[0-9]+$")
_PCT = {"factor": 100, "unit": "%"}


class ConfigRefused(Refusal):
    """The configuration, a value or the file is refused (problems.Refusal)."""


def _o(values):
    return list(values)


def _r(key, param_id, kind, default, rng=None, step=None, step_only=False, options=None,
       unit="", display=None, fixed=None, none_at=None, context=None, exists=None):
    section = key.split(".", 1)[0]
    return {"key": key, "section": section, "layout": LAYOUT_OF_SECTION[section],
            "param_id": param_id, "kind": kind, "default": default,
            "range": list(rng) if rng is not None else None, "step": step,
            "step_only": bool(step_only), "options": options, "unit": unit,
            "display": dict(display) if display else None, "fixed": fixed,
            "none_at": none_at, "context": context, "exists": exists}


_LV, _LR = [0.9, 0.95, 0.99], [0.5, 0.999]
_FIXED_SCHEMA_METHOD = "the only method the code accepts (sbitool/schema.py)"
_FIXED_SCHEMA_SIGN = "the only sign the code accepts (sbitool/schema.py)"

# The table. Values read: proc_layout.js lines 396-416; dyn_layout.js lines 178-186;
# diag_layout.js lines 97-109 (levelParam, lines 55-58); post_layout.js lines 103-113;
# emb_layout.js lines 161-170. Pinned by the contract test T81g.
KEYS = (
    # ---- processing (21 frame keys + 2, Q21; + 2, block E1)
    _r("processing.extraction.preprocessing.bandpass_filter", "raw_bandpass_hz", "choice",
       "300-3000", options=["off", "300-3000", "300-5000"],
       exists="schema.PREPROCESSING_PARAMS['bandpass_filter'] (freq_min, freq_max)"),
    _r("processing.extraction.preprocessing.bandpass_filter.filter_order", "raw_filter_order",
       "int", 2, [1, 8], 1, exists="schema.PREPROCESSING_PARAMS['bandpass_filter'] filter_order (Q21)"),
    _r("processing.extraction.preprocessing.common_reference.operator", "raw_reference",
       "choice", "median", options=["none", "median", "average"],
       exists="schema.PREPROCESSING_OPERATORS"),
    _r("processing.extraction.preprocessing.common_reference.by", "raw_reference_by",
       "choice", "probe_row", options=list(schema.PREPROCESSING_BY),
       exists="schema.PREPROCESSING_BY (Q21)"),
    _r("processing.extraction.detection.detect_threshold", "detect_threshold", "float", 5.0,
       [2, 15], 0.5, options=_o([4, 5, 6, 8]), unit="\u00d7 noise",
       exists="schema.DETECTION_DEFAULT"),
    _r("processing.extraction.detection.exclude_sweep_ms", "detect_exclude_sweep_ms", "float",
       1.0, [0.05, 3], 0.05, options=_o([0.5, 1, 2]), unit="ms",
       exists="schema.DETECTION_DEFAULT"),
    _r("processing.extraction.detection.method", "detect_method", "choice", "by_channel",
       options=["by_channel"], fixed=_FIXED_SCHEMA_METHOD, exists="schema.DETECTION_DEFAULT"),
    _r("processing.extraction.detection.peak_sign", "detect_peak_sign", "choice", "neg",
       options=["neg"], fixed=_FIXED_SCHEMA_SIGN, exists="schema.DETECTION_DEFAULT"),
    _r("processing.extraction.mfr_threshold_hz", "mfr_threshold_hz", "float", 0.1, [0, 2], 0.01,
       options=_o([0.05, 0.1, 0.2, 0.5]), unit="Hz", exists="schema.EXTRACTION_KEYS"),
    _r("processing.extraction.mfr_max_hz", "mfr_max_hz", "float", 0, [0, 20], 0.5,
       options=_o([0, 5, 10, 20]), unit="Hz", none_at=0,
       exists="schema.EXTRACTION_OPTIONAL_KEYS (None = none)"),
    _r("processing.extraction.n_subsets", "n_subsets", "int", 9, [1, 16], 1,
       options=_o([4, 6, 9, 12]), exists="schema.EXTRACTION_KEYS"),
    _r("processing.extraction.electrodes_per_subset", "electrodes_per_subset", "int", 9,
       [1, 16], 1, options=_o([4, 9, 16]), exists="schema.EXTRACTION_KEYS"),
    _r("processing.excluded_electrodes", "excluded_electrodes", "ids", [],
       exists="workbench setting 'excluded' (block 68)"),
    _r(EXCLUDED_HERE, "excluded_here", BY_RECORDING, {},
       exists="argument exclude of windows.subregions, with excluded_electrodes (block E1)"),
    _r(DROPPED_HERE, "dropped_here", BY_RECORDING, {},
       exists="argument drop of windows.subregions: centre electrode ids (block E1)"),
    _r("processing.extraction.w_size_s", "w_size_s", "float", 0.02, [0.001, 0.1], 0.001,
       options=_o([0.01, 0.02, 0.05]), unit="s", exists="schema.EXTRACTION_KEYS"),
    _r("processing.extraction.gaussian_window_s", "gaussian_window_s", "float", 0.04,
       [0.001, 0.2], 0.001, options=_o([0.02, 0.04, 0.08]), unit="s",
       exists="schema.EXTRACTION_KEYS"),
    _r("processing.windows.window_bins", "window_bins", "int", 256, [16, 1024], 16,
       step_only=True, options=_o([128, 256, 512]), unit="bins",
       exists="manifest W; workbench setting 'W'"),
    _r("processing.bursts.max_begin_isi_s", "burst_max_begin_isi_s", "float", 0.17, [0.01, 1],
       0.01, options=_o([0.1, 0.17, 0.25]), unit="s", exists="bursts.DEFAULTS"),
    _r("processing.bursts.max_end_isi_s", "burst_max_end_isi_s", "float", 0.3, [0.01, 1], 0.01,
       options=_o([0.2, 0.3, 0.5]), unit="s", exists="bursts.DEFAULTS"),
    _r("processing.bursts.min_ibi_s", "burst_min_ibi_s", "float", 0.2, [0, 1], 0.01,
       options=_o([0.1, 0.2, 0.5]), unit="s", exists="bursts.DEFAULTS"),
    _r("processing.bursts.min_duration_s", "burst_min_duration_s", "float", 0.01, [0, 0.5],
       0.01, options=_o([0, 0.01, 0.05]), unit="s", exists="bursts.DEFAULTS"),
    _r("processing.bursts.min_spikes", "burst_min_spikes", "int", 3, [2, 10], 1,
       options=_o([3, 5]), exists="bursts.DEFAULTS"),
    _r("processing.histograms.bins", "hist_bins", "choice", "sturges",
       options=["sturges", "sqrt", "fd"], exists="numpy.histogram_bin_edges names"),
    _r("processing.histograms.kde_factor", "well_smooth", "float", 0, [0, 2], 0.05,
       options=_o([0, 0.5, 1]), exists="argument c of analysis.kde"),
    # ---- dynamics (9 frame keys + 1, Q11 (a))
    _r("dynamics.rates.bin_s", "bin_s", "float", 0.02, [0.005, 0.1], 0.005,
       options=_o([0.01, 0.02, 0.05]), unit="s"),
    _r("dynamics.rates.smoothing_s", "smooth_s", "float", 0.1, [0.01, 0.5], 0.01,
       options=_o([0.05, 0.1, 0.2]), unit="s"),
    _r("dynamics.span.start_s", "span_start", "float", 0, [0, None], 0.1,
       options=_o([0, 5, 10]), unit="s", context="T_rec"),
    _r("dynamics.span.to_end", "span_to_end", "bool", True),
    _r("dynamics.span.end_s", "span_end", "float", 20, [1, None], 0.1, options=_o([10, 20, 30]),
       unit="s", context="T_rec"),
    _r("dynamics.electrodes", "electrodes", "ids", []),
    _r("dynamics.pca.standardise", "standardise", "bool", False),
    _r("dynamics.pca.n_components", "n_keep", "int", 3, [1, 10], 1, options=_o([2, 3, 5]),
       exists="sklearn PCA n_components"),
    _r("dynamics.pca.variance_fraction", "frac", "float", 0.8, [0.5, 0.99], 0.01,
       options=_o([0.7, 0.8, 0.9]), display=_PCT),
    _r("dynamics.network_bursts.min_fraction", "burst_min_fraction", "float", 0.05,
       [0.01, 0.5], 0.01, display=_PCT, exists="the frame's constant BURST_SHARE (dyn_data.py)"),
    # ---- diagnostics (13 frame keys)
    _r("diagnostics.heldout.set", "split", "choice", "test", options=["test", "calibration"]),
    _r("diagnostics.draws.per_observation", "draws", "int", 100, [50, 100], 50, step_only=True,
       options=_o([50, 100]), unit="draws", context="heldout_arrays",
       exists="n_post of ev_config.py"),
    _r("diagnostics.coverage.band_level", "cov_level", "float", 0.95, _LR, 0.001,
       options=_o(_LV), display=_PCT),
    _r("diagnostics.sbc.bins", "sbc_bins", "int", 10, [5, 40], 1, options=_o([10, 20])),
    _r("diagnostics.sbc.band_level", "sbc_level", "float", 0.99, _LR, 0.001, options=_o(_LV),
       display=_PCT),
    _r("diagnostics.sbc.family_level", "sbc_family", "float", 0.95, _LR, 0.001,
       options=_o(_LV), display=_PCT),
    _r("diagnostics.tarp.band_level", "tarp_level", "float", 0.95, _LR, 0.001,
       options=_o(_LV), display=_PCT),
    _r("diagnostics.contraction.threshold", "con_thr", "float", 0.05, [0, 0.5], 0.01,
       options=_o([0.05, 0.1, 0.2])),
    _r("diagnostics.local.n_neighbors", "lct_k", "int", 50, [10, 100], 1,
       options=_o([25, 50, 100]), exists="argument of npe_local.local_coverage_test"),
    _r("diagnostics.local.band_level", "lct_level", "float", 0.95, _LR, 0.001,
       options=_o(_LV), display=_PCT),
    _r("diagnostics.embedding.variance_fraction", "var_frac", "float", 0.9, [0.5, 0.99], 0.01,
       options=_o([0.8, 0.9, 0.95]), display=_PCT),
    _r("diagnostics.information.threshold", "info_thr", "float", 0.05, [0.01, 0.5], 0.01,
       options=_o([0.05, 0.1, 0.2])),
    _r("diagnostics.replicate.correct_mc", "rep_correct", "bool", True,
       exists="argument correct_mc of replicate_statistic"),
    # ---- inference (11 frame keys + 5, D-305; + 1, block E2)
    _r("inference.span.start_s", "span_a", "float", 0, [0, None], 0.01, unit="s",
       context="T_rec"),
    _r("inference.span.end_s", "span_b", "float", None, [0, None], 0.01, unit="s",
       context="T_rec"),
    _r(LEFT_OUT_HERE, "left_out_here", BY_RECORDING, {},
       exists="argument drop of windows.kept_subregions, with dropped_here (block E2)"),
    _r("inference.n_post", "n_post", "int", 100, [50, 200], 10, options=_o([50, 100, 200]),
       unit="draws", context="bundle_sample", exists="schema.SAMPLE_KEYS; ev_config.py"),
    _r("inference.seed", "seed", "int", 4242, [0, 99999], 1, context="bundle_sample",
       exists="schema.SAMPLE_KEYS (sample.seed)"),
    _r("inference.node.exclude_flagged", "node_exclude_flagged", "bool", True),
    _r("inference.node.candidates_per_window", "node_candidates", "int", 20, [1, 200], 1,
       unit="draws"),
    _r("inference.node.chains", "node_chains", "int", 10, [4, 200], 1, unit="chains"),
    _r("inference.node.warmup", "node_warmup", "int", 300, [25, 5000], 25, step_only=True,
       unit="iterations"),
    # 400 kept draws a chain: over 16 seeds on a 14-parameter product target (block 84), 10
    # chains x 200 gave a largest R-hat below 1.01 in only 0.56 of the runs of a well-mixed
    # chain, and of exact independent draws, by Monte Carlo noise alone; 400 and above in all
    _r("inference.node.draws_per_chain", "node_draws", "int", 400, [50, 20000], 25,
       step_only=True, unit="draws"),
    # the slice sampler in whitened coordinates (poststruct.sample_group, whiten): an option,
    # off until the user decides the default (D-309)
    _r("inference.node.whiten", "node_whiten", "bool", False),
    _r("inference.summaries.bins", "bins", "int", 25, [10, 60], 1),
    # point, draw, n_draws and grid: not the frame's values (D-305; point and draw: D-337, D3)
    _r("inference.conditional.point", "cond_point", "choice", "draw", options=["best", "draw"]),
    # -1, stored None: the first of the conditioning draws of the averaged matrix, whose index
    # depends on the number of draws and the seed (conditionals.condition_indices)
    _r("inference.conditional.draw", "cond_draw", "int", -1, None, 1, none_at=-1,
       context="draws"),
    _r("inference.conditional.n_draws", "cond_n", "int", 500, [2, 2000], 1, unit="draws"),
    _r("inference.conditional.grid", "cond_grid", "int", 50, [16, 200], 1,
       unit="points per axis"),
    _r("inference.ppc_draws", "ppc_n", "int", 100, [10, 100], 10, options=_o([50, 100]),
       unit="windows", exists="ev_config.py (refused when > n_post)"),
    _r("inference.ppc.alpha", "ppc_alpha", "float", 0.05, [0.01, 0.2], 0.01,
       options=_o([0.01, 0.05, 0.1])),
    # ---- embeddings (10 frame keys)
    _r("embeddings.tsne.perplexity", "perplexity", "int", 30, [10, 50], 10, step_only=True,
       options=_o([10, 20, 30, 40, 50]), exists="sklearn TSNE perplexity"),
    _r("embeddings.tsne.trustworthiness_k", "trust_k", "int", 10, [2, 50], 1,
       options=_o([5, 10, 20]), exists="sklearn trustworthiness n_neighbors"),
    _r("embeddings.gate.factors", "factors", "choice", "0.25,0.5,1,2,4",
       options=["0.25,0.5,1,2,4", "0.5,1,2", "1"], unit="\u00d7 median distance",
       exists="bundle gate.factors (schema.GATE_KEYS)"),
    _r("embeddings.gate.n_reference", "n_ref", "int", 400, [50, 400], 1,
       options=_o([100, 200, 400]), exists="bundle gate.n_ref (schema.GATE_KEYS)"),
    _r("embeddings.gate.n_null", "n_null", "int", 400, [50, 400], 1,
       options=_o([100, 200, 400]), unit="windows", exists="bundle gate.n_null"),
    _r("embeddings.gate.alpha", "alpha", "float", 0.05, [0.001, 0.2], 0.001,
       options=_o([0.01, 0.05, 0.1]), exists="bundle gate.alpha"),
    _r("embeddings.witness.grid", "grid", "int", 36, [12, 64], 1, options=_o([24, 36, 48]),
       unit="cells a side", exists="argument grid of witness_null_map"),
    _r("embeddings.witness.n_null_draws", "B", "int", 200, [20, 400], 1,
       options=_o([50, 100, 200, 400]), exists="argument n_null of witness_null_map"),
    # O8: the frame has no percent display here; pinned as the frame has it
    _r("embeddings.witness.level", "level", "float", 0.95, [0.8, 0.999], 0.001,
       options=_o([0.9, 0.95, 0.99]), exists="argument level of witness_null_map"),
    _r("embeddings.neighbours.k", "k_nn", "int", 5, [1, 10], 1, options=_o([3, 5, 10]),
       exists="sklearn n_neighbors"),
)

_BY_KEY = {r["key"]: r for r in KEYS}
_BURST_KEYS = tuple("processing.bursts." + k for k in BU.DEFAULTS)
_EXTRACTION_SIX = ("electrodes_per_subset", "n_subsets", "mfr_threshold_hz", "mfr_max_hz",
                   "w_size_s", "gaussian_window_s")
_DETECTION = tuple("processing.extraction.detection." + k for k in schema.DETECTION_KEYS)


# ------------------------------------------------------------------ helpers
def _fmt(x):
    if isinstance(x, float):
        return "%.10g" % x
    return repr(x) if isinstance(x, str) else str(x)


def _is_fraction_key(row):
    words = (row["key"].rsplit(".", 1)[-1] + " " + (row["param_id"] or "")).lower()
    return any(w in words for w in FRACTION_WORDS)


def _refuse(key, line, what, problems=None):
    return ConfigRefused(PROBLEM_NAME, line, what, key=key, problems=problems)


def _prob(key, reason, what):
    return problem(PROBLEM_NAME, "%s: %s" % (key, reason), what, key=key)


def _is_int_number(v):
    return isinstance(v, (numbers.Integral, np.integer)) and not isinstance(v, (bool, np.bool_))


def _is_real(v):
    return isinstance(v, (numbers.Real, np.floating, np.integer)) \
        and not isinstance(v, (bool, np.bool_))


def _check_context(context):
    """None, or a dict of CONTEXTS' names with valid values; ConfigRefused otherwise."""
    if context is None:
        return {}
    if not isinstance(context, dict):
        raise _refuse(None, "context: not a dict", "The context is a dict of %s, got %r."
                      % (", ".join(CONTEXTS), context))
    bad = sorted(set(context) - set(CONTEXTS), key=repr)
    if bad:
        raise _refuse(None, "context: unknown %s" % ", ".join(repr(b) for b in bad),
                      "The context's names are %s." % ", ".join(CONTEXTS))
    out = {}
    for name, v in context.items():
        if v is None:
            continue
        if name == "T_rec":
            ok = _is_real(v) and math.isfinite(float(v)) and float(v) > 0
            v = float(v) if ok else v
        elif name == "draws":
            ok = _is_int_number(v) and int(v) >= 1
            v = int(v) if ok else v
        else:
            need = CONTEXTS[name]
            ok = isinstance(v, dict) and set(need) <= set(v) and all(
                _is_int_number(v[k]) and int(v[k]) >= (0 if k == "seed" else 1) for k in need)
            v = {k: int(v[k]) for k in need} if ok else v
        if not ok:
            raise _refuse(None, "context: %s %r is not valid" % (name, v),
                          "T_rec is a duration > 0 [s]; draws an int >= 1; bundle_sample "
                          "{n_post >= 1, seed >= 0, M >= 1}; heldout_arrays {n_post >= 1}.")
        out[name] = v
    return out


def _context_value(row, ctx):
    """The context's value for this row's rule, or None when not given."""
    c = row["context"]
    if c is None or c not in ctx:
        return None
    return ctx[c]


def _range(row, ctx):
    """The range in force: the static one, or the context's (resolved here)."""
    rng = row["range"]
    cv = _context_value(row, ctx)
    if cv is None:
        return rng
    c, key = row["context"], row["key"]
    if c == "T_rec":
        if key in CLIPPED_AT_T_REC:
            return rng
        return [rng[0], cv]     # every T_rec row is [lo, None]: no static upper end
    if c == "draws":
        return [0, cv - 1]
    if c == "bundle_sample":
        b = cv[key.rsplit(".", 1)[-1]]
        # a context range always holds the context's own default (own reasoning)
        return [min(rng[0], b), max(rng[1], b)]
    # heldout_arrays: up to the draws per observation the arrays hold, never empty (Q7; block
    # 86a, ruling P3)
    return [min(rng[0], cv["n_post"]), cv["n_post"]]


def _kit_value(row, v):
    """The kit's value of a stored value (None -> none_at)."""
    if v is None and row["none_at"] is not None:
        return row["none_at"]
    return v


# ------------------------------------------------------------------ the table
def row(key):
    """The row of `key` (a copy); ConfigRefused for an unknown key."""
    if key not in _BY_KEY:
        raise _refuse(key, "%s: not a key of the configuration" % (key,),
                      "The keys are the rows of sbitool.toolconfig.KEYS.")
    return copy.deepcopy(_BY_KEY[key])


def keys(section=None):
    """The keys in table order, of one section or of all."""
    if section is not None and section not in SECTIONS:
        raise _refuse(None, "section: %r is not a section" % (section,),
                      "The sections are %s." % ", ".join(SECTIONS))
    return [r["key"] for r in KEYS if section is None or r["section"] == section]


def defaults(section=None, context=None):
    """{key: default in its stored form}; the context supplies the data-
    dependent defaults: inference.span.end_s = T_rec; inference.n_post and
    inference.seed = the bundle's sample."""
    ctx = _check_context(context)
    out = {}
    for k in keys(section):
        r = _BY_KEY[k]
        v = normalise(k, r["default"])
        if k in NONE_MEANS_CONTEXT and "T_rec" in ctx:
            v = ctx["T_rec"]
        if r["context"] == "bundle_sample" and "bundle_sample" in ctx:
            v = ctx["bundle_sample"][k.rsplit(".", 1)[-1]]
        out[k] = v
    return out


def _ids_of(value, no):
    """The sorted distinct electrode ids of a list; no(what): the refusal."""
    if not isinstance(value, (list, tuple)):
        raise no("An ids key takes a list of electrode ids (non-negative integers).")
    ids = set()
    for e in value:
        if _is_int_number(e) and int(e) >= 0:
            ids.add(int(e))
        elif isinstance(e, str) and _DIGITS.match(e):
            ids.add(int(e))
        else:
            raise no("An ids key takes a list of electrode ids (non-negative integers "
                     "or digit strings); %s is not one." % _fmt(e))
    return sorted(ids)


def normalise(key, value):
    """The canonical stored form of `value` for `key`.

    float -> float (an int accepted, finite only); int -> int (a float of
    integral value accepted, a bool refused); bool -> bool (True / False
    only); choice -> the str; ids -> sorted list of distinct non-negative
    ints (digit strings accepted); by_recording -> {subject: such a list},
    the empty lists left out; the row's none_at value -> None; None
    accepted for a NONE_MEANS_CONTEXT key and for a none_at key.
    ConfigRefused (line "<key>: <value> is not <kind>") otherwise."""
    r = _BY_KEY.get(key)
    if r is None:
        raise _refuse(key, "%s: not a key of the configuration" % (key,),
                      "The keys are the rows of sbitool.toolconfig.KEYS.")
    kind = r["kind"]

    def no(what):
        return _refuse(key, "%s: %s is not %s" % (key, _fmt(value), kind), what)

    if value is None and (r["none_at"] is not None or key in NONE_MEANS_CONTEXT):
        return None
    if kind == "float":
        if not _is_real(value) or not math.isfinite(float(value)):
            raise no("A float key takes a finite number.")
        v = float(value)
    elif kind == "int":
        if _is_int_number(value):
            v = int(value)
        elif _is_real(value) and math.isfinite(float(value)) \
                and float(value) == math.floor(float(value)):
            v = int(float(value))
        else:
            raise no("An int key takes a whole number (not a bool).")
    elif kind == "bool":
        if not isinstance(value, (bool, np.bool_)):
            raise no("A bool key takes true or false.")
        return bool(value)
    elif kind == "choice":
        if not isinstance(value, str):
            raise no("A choice key takes one of its options, a string.")
        return str(value)
    elif kind == BY_RECORDING:
        if not isinstance(value, dict):
            raise no("A by_recording key takes an object {recording: list of electrode ids}, a "
                     "recording named <label>/<name>.")
        out = {}
        for s in value:
            if not isinstance(s, str) or s.count("/") != 1 or s.startswith("/") \
                    or s.endswith("/"):
                raise no("A recording is named <label>/<name>; %r is not." % (s,))
            ids = _ids_of(value[s], no)
            if ids:
                out[s] = ids
        return out
    else:   # ids
        return _ids_of(value, no)
    if r["none_at"] is not None and v == r["none_at"]:
        return None
    return v


# ------------------------------------------------------------------ validation
def _own_problems(r, v, ctx, static_range=False):
    """The problems of one normalised value on its own (range, step, options,
    fixed, level, context rules). Without its context a row of
    WIDENING_CONTEXTS is held to CONTEXT_FREE_MIN (or a lower static minimum)
    instead of its static range, unless static_range (set_value); its step is
    then checked from the static minimum up only, because below it a value
    can come only from a context, whose range starts elsewhere."""
    k, kind = r["key"], r["kind"]
    out = []
    if r["fixed"] is not None and v != r["default"]:
        out.append(_prob(k, "%s is fixed at %s" % (_fmt(v), _fmt(r["default"])),
                         "Fixed: %s." % r["fixed"]))
        return out
    if kind == "choice":
        if v not in r["options"]:
            out.append(_prob(k, "%s is not one of %s" % (_fmt(v), ", ".join(r["options"])),
                             "A choice takes one of its options."))
        return out
    if kind not in ("int", "float") or v is None:
        return out
    rng = _range(r, ctx)
    if rng is not None:
        lo, hi = rng
        tol = RANGE_RTOL * max(1.0, abs(lo), abs(hi or 0))
        no_context = r["context"] in WIDENING_CONTEXTS and _context_value(r, ctx) is None
        free = no_context and not static_range
        least = min(CONTEXT_FREE_MIN, lo)
        if free and v < least:
            out.append(_prob(k, "%s is below %s" % (_fmt(v), _fmt(least)),
                             "Without the context %s only this minimum is known."
                             % r["context"]))
        elif hi is None:                # no static upper end
            if v < lo - tol:
                out.append(_prob(k, "%s is below %s" % (_fmt(v), _fmt(lo)),
                                 "The value must be at least this; its upper end comes from the "
                                 "data (%s)." % r["context"]))
        elif not free and not (lo - tol <= v <= hi + tol):
            shown = ""
            if r["display"]:
                shown = " (%s %s)" % (_fmt(float(v) * r["display"]["factor"]),
                                      r["display"]["unit"])
            out.append(_prob(k, "%s%s is outside %s to %s" % (_fmt(v), shown, _fmt(lo),
                                                              _fmt(hi)),
                             "The value must lie in the key's range, both ends included%s."
                             % (" (from the data: %s)" % r["context"]
                                if _context_value(r, ctx) is not None else
                                "; a value outside it can be set only with its context, %s"
                                % r["context"] if no_context else "")))
        elif r["step_only"] and not (free and v < lo):
            q = (v - lo) / r["step"]
            if abs(q - round(q)) > STEP_TOL:
                out.append(_prob(k, "%s is not %s plus a multiple of %s" % (_fmt(v), _fmt(lo),
                                                                           _fmt(r["step"])),
                                 "This key takes only the steps of its range."))
    if _is_fraction_key(r) and not 0.0 < float(v) < 1.0:
        out.append(_prob(k, "%s is not a fraction in (0, 1)" % _fmt(v),
                         "Levels and fractions are stored as fractions (0.95, not 95); "
                         "the page shows them as percentages (D-280 Q12)."))
    cv = _context_value(r, ctx)
    if cv is not None:
        if r["context"] == "bundle_sample" and k == "inference.n_post" and v % cv["M"]:
            out.append(_prob(k, "%d is not a multiple of M = %d" % (v, cv["M"]),
                             "The draws are split equally over the ensemble's M networks "
                             "(infer.run refuses otherwise)."))
    return out


def validate(cfg, context=None):
    """Every problem of a FLAT cfg {key: value}, as problems.problem dicts
    (name "Configuration", line "<key>: <reason>", key); [] when valid.
    Unknown and missing keys, kinds, ranges (inclusive), step_only steps,
    choices, fixed keys, levels / fractions in (0, 1), the context rules, and
    the cross-key rules: mfr_max_hz >= mfr_threshold_hz; bursts.validate on
    the five burst keys; schema.validate_preprocessing on the preprocessing
    list; inference span start < end; ppc_draws <= n_post. Never raises on a
    JSON value (a bad `context` is refused: it is the caller's)."""
    ctx = _check_context(context)
    if not isinstance(cfg, dict):
        return [problem(PROBLEM_NAME, "configuration: not an object",
                        "The configuration is a flat object {key: value}, got %s."
                        % type(cfg).__name__)]
    probs, val = [], {}
    for k in sorted((k for k in cfg if k not in _BY_KEY), key=repr):
        ks = k if isinstance(k, str) else repr(k)
        probs.append(problem(PROBLEM_NAME, "%s: not a key of the configuration" % ks,
                             "A hand-edited or older file? The keys are the rows of "
                             "sbitool.toolconfig.KEYS.", key=ks))
    for r in KEYS:
        k = r["key"]
        if k not in cfg:
            probs.append(_prob(k, "missing", "Every key of the table must be given."))
            continue
        try:
            v = normalise(k, cfg[k])
        except ConfigRefused as exc:
            probs.append(exc.as_problem())
            continue
        own = _own_problems(r, v, ctx)
        probs.extend(own)
        if not own:
            val[k] = v
    probs.extend(_cross(val, cfg))
    return probs


def validate_only(free, cfg, context, only):
    """The problems when a context binds only the keys in `only` (D-307 (6)):
    validate(free), every key without the context, then those of
    validate(cfg, context) whose key is in `only`. `free` and `cfg` are the
    same configuration completed without and with the context, so that a
    default the context supplies cannot make another layout's keys refuse."""
    only = set(only)
    probs = validate(free)
    return probs + [p for p in validate(cfg, context) if p["key"] in only and p not in probs]


def _cross(val, cfg):
    out = []
    lo, hi = val.get("processing.extraction.mfr_threshold_hz"), \
        val.get("processing.extraction.mfr_max_hz")
    if lo is not None and hi is not None and hi < lo:
        out.append(_prob("processing.extraction.mfr_max_hz",
                         "%s is below the rate threshold %s" % (_fmt(hi), _fmt(lo)),
                         "No electrode could be valid (schema: mfr_threshold_hz <= MFR <= "
                         "mfr_max_hz)."))
    if all(k in val for k in _BURST_KEYS):
        for p in BU.validate({k.rsplit(".", 1)[-1]: val[k] for k in _BURST_KEYS}):
            key = next((k for k in _BURST_KEYS if p.startswith(k.rsplit(".", 1)[-1])),
                       "processing.bursts")
            out.append(problem(PROBLEM_NAME, "%s: %s" % (key, p),
                               "The burst detector's own check (bursts.validate).", key=key))
    pp_keys = [r["key"] for r in KEYS if r["key"].startswith("processing.extraction."
                                                             "preprocessing")]
    if all(k in val for k in pp_keys):
        for p in schema.validate_preprocessing(_preprocessing(val)):
            out.append(problem(PROBLEM_NAME, "processing.extraction.preprocessing: %s" % p,
                               "The schema's check of the preprocessing steps.",
                               key="processing.extraction.preprocessing.bandpass_filter"))
    a, b = val.get("inference.span.start_s"), val.get("inference.span.end_s")
    if a is not None and b is not None and not a < b:
        out.append(_prob("inference.span.end_s", "%s is not after the start %s"
                         % (_fmt(b), _fmt(a)), "The span [start, end] must not be empty."))
    n, m = val.get("inference.n_post"), val.get("inference.ppc_draws")
    if n is not None and m is not None and m > n:
        out.append(_prob("inference.ppc_draws", "%d is above n_post %d" % (m, n),
                         "The simulated windows are drawn from the posterior draws (the "
                         "evaluation's ev_config check)."))
    return out


def complete(cfg, context=None):
    """cfg with its missing keys filled from defaults(context); unknown keys
    kept (validate reports them)."""
    out = dict(defaults(context=context))
    out.update(cfg)
    return out


def diff(cfg, context=None):
    """{key: (value, default)} for the keys of cfg whose normalised value
    differs from the default (unknown or unreadable values reported as given)."""
    d = defaults(context=context)
    out = {}
    for k, v in cfg.items():
        if k not in d:
            continue
        try:
            nv = normalise(k, v)
        except ConfigRefused:
            nv = v
        if nv != d[k] or type(nv) is not type(d[k]):
            out[k] = (nv, d[k])
    return out


# ------------------------------------------------------------------ the file
def _path(project, parents=False):
    return project.path_for(CONFIG_FILE[0], *CONFIG_FILE[1:], parents=parents)


def _no_constant(name):
    raise ValueError("%s is not a JSON number" % name)


def _load(project):
    """The flat cfg of the file as written (not completed), or None when
    there is no file; ConfigRefused for a file that is not JSON or not of
    CONFIG_SCHEMA's form."""
    path = _path(project)
    if not os.path.isfile(path):
        return None

    def bad(line, what):
        return ConfigRefused(FILE_PROBLEM_NAME, line, what, key=None,
                             problems=[problem(FILE_PROBLEM_NAME, line, what)])

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f, parse_constant=_no_constant)
    except (ValueError, UnicodeDecodeError) as exc:
        raise bad("%s: not JSON" % path, str(exc))
    if not isinstance(data, dict) or data.get("schema") != CONFIG_SCHEMA:
        got = data.get("schema") if isinstance(data, dict) else type(data).__name__
        raise bad("%s: schema %r, not %r" % (path, got, CONFIG_SCHEMA),
                  "The file is not a configuration of this tool's version.")
    cfg = {}
    for sec, inner in data.items():
        if sec == "schema":
            continue
        if sec not in SECTIONS or not isinstance(inner, dict):
            raise bad("%s: %r is not a section" % (path, sec),
                      "The file holds \"schema\" and the sections %s, each an object."
                      % ", ".join(SECTIONS))
        for k, v in inner.items():
            cfg["%s.%s" % (sec, k)] = v
    return cfg


def stored(project):
    """{key: value}: what the file holds, as written there: the values that
    were set, the others following their defaults; {} without a file. Not
    validated (`read` does it); ConfigRefused for a file that is not JSON or
    not of CONFIG_SCHEMA's form."""
    return _load(project) or {}


def _refuse_file(project, probs):
    p0 = probs[0]
    raise ConfigRefused(FILE_PROBLEM_NAME, p0["line"],
                        "%s (%d problem(s) in %s)" % (p0["what"], len(probs), _path(project)),
                        key=p0["key"], problems=probs)


def read(project, context=None, only=None):
    """The flat cfg of `<project>/config/sbitool.json` completed with
    defaults(context); no file -> the defaults (nothing written). Without
    its context the static range of a WIDENING_CONTEXTS key is not checked.
    ConfigRefused (name "Configuration file", every problem in
    exc.problems) for a file that is not JSON, has another schema, or does
    not validate. `project`: any object with path_for(folder, *parts,
    parents=False). `only`: None (every key is held to the context), or the
    keys the context's ranges bind, the others being checked without it
    (validate_only); the defaults are completed with the context either way."""
    cfg = _load(project)
    out = complete(cfg or {}, context)
    if only is None:
        probs = validate(out, context)
    else:
        probs = validate_only(complete(cfg or {}), out, context, only)
    if probs:
        _refuse_file(project, probs)
    return {k: (normalise(k, v) if k in _BY_KEY else v) for k, v in out.items()}


def _dump(cfg):
    """The file's text: "schema" and the five sections, holding cfg's keys."""
    data = {"schema": CONFIG_SCHEMA}
    for sec in SECTIONS:
        data[sec] = {}
    for k in (k for k in keys() if k in cfg):
        sec, inner = k.split(".", 1)
        data[sec][inner] = normalise(k, cfg[k])
    return json.dumps(data, sort_keys=True, indent=1, ensure_ascii=True,
                      allow_nan=False) + "\n"


def write(project, cfg, context=None):
    """Validates complete(cfg, context) with the context (refused as
    `read`), then writes the keys of cfg, and no other, atomically to
    project.path_for("config", "sbitool.json", parents=True), in place of
    what the file held; returns the path. `context` (an addition
    to the entry's signature): without it the static range of a
    WIDENING_CONTEXTS key is not checked, as in `read` (set_value checks it
    for the key it sets)."""
    full = complete(cfg, context)
    probs = validate(full, context)
    if probs:
        p0 = probs[0]
        raise ConfigRefused(PROBLEM_NAME, p0["line"], p0["what"], key=p0["key"],
                            problems=probs)
    text = _dump(cfg)
    path = _path(project, parents=True)
    fd, tmp = tempfile.mkstemp(prefix=".sbitool.json.", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return path


def set_value(project, key, value, context=None):
    """Sets one key in the file: the keys it holds and this one are written,
    a value equal to the default too (it was set); returns the completed cfg
    (`read` with the context). The completed configuration is validated with
    the context first. The refusal names `key` (exc.key). Without its context a
    WIDENING_CONTEXTS key is checked against its whole static range; the
    other keys are judged as `read` does. A refused value leaves the file as
    it was."""
    ctx = _check_context(context)
    v = normalise(key, value)
    held = stored(project)
    held[key] = v
    own = _own_problems(_BY_KEY[key], v, ctx, static_range=True)
    probs = own + [p for p in validate(complete(held, ctx), ctx) if p not in own]
    return _write_checked(project, key, held, probs, context)


def reset(project, key, context=None):
    """Removes `key` from the file, so that it follows its default again;
    returns the completed cfg (`read` with the context). A key the file does
    not hold: nothing written. Refused, the refusal naming `key` and the file
    left as it was, when the configuration is not valid with the default in
    its place (a burst's end threshold below the stored begin threshold)."""
    row(key)                            # refuses an unknown key
    held = stored(project)
    if key not in held:
        return read(project, context)
    del held[key]
    return _write_checked(project, key, held, validate(complete(held, context), context),
                          context)


def _write_checked(project, key, held, probs, context):
    """set_value's and reset's end: refuse with probs, naming key, or write held."""
    if probs:
        p0 = ([p for p in probs if p["key"] == key] or probs)[0]
        raise ConfigRefused(PROBLEM_NAME, p0["line"], p0["what"], key=key, problems=probs)
    write(project, held, context)
    return read(project, context)


# ------------------------------------------------------------------ the consumers
def _preprocessing(cfg):
    p = "processing.extraction.preprocessing."
    steps = []
    band = cfg[p + "bandpass_filter"]
    if band != BANDPASS_OFF:
        f_lo, f_hi = (float(x) for x in band.split("-"))
        steps.append({"name": "bandpass_filter",
                      "params": {"freq_min": f_lo, "freq_max": f_hi,
                                 "filter_order": cfg[p + "bandpass_filter.filter_order"]}})
    op = cfg[p + "common_reference.operator"]
    if op != REFERENCE_NONE:
        steps.append({"name": "common_reference",
                      "params": {"operator": op, "by": cfg[p + "common_reference.by"]}})
    return steps or None


def of_subject(key, value, subject):
    """`value` of `key` as the recording `subject` ("<label>/<name>") has it: its own
    list (a copy; [] when it has none) for a by_recording key, `value` itself for any
    other key and for subject None."""
    if subject is None or _BY_KEY[key]["kind"] != BY_RECORDING:
        return value
    return list(value.get(subject, ()))


def with_subject(project, key, ids, subject):
    """The whole mapping of the by_recording `key`, as the project's file holds it, with
    the list of the recording `subject` replaced by `ids`; the other recordings' lists
    are as they were. ConfigRefused for a bad subject or list."""
    r = row(key)
    if r["kind"] != BY_RECORDING:
        raise _refuse(key, "%s: not a list per recording" % key,
                      "Only a by_recording key is set for one recording.")
    held = normalise(key, stored(project).get(key, r["default"]))
    held.pop(subject, None)
    held.update(normalise(key, {subject: ids}))
    return held


def rename_label(project, old, new):
    """Rewrites the subjects "<old>/<name>" of every by_recording key as "<new>/<name>" in
    the configuration file, for a recordings source whose label is renamed: the lists go with
    their recordings. The label is the whole part before the "/": "a" is not "ab". Returns None,
    nothing written, without a file or when no subject has the label; else what the file held
    before ({key: value}, as `stored`), which `write` puts back when the rename fails later.
    A list already kept under a new subject (of a removed source of that label) gives way to
    the renamed recording's. ConfigRefused for a file that cannot be read."""
    before = stored(project)
    after = dict(before)
    for k in [k for k in before if k in _BY_KEY and _BY_KEY[k]["kind"] == BY_RECORDING]:
        held = normalise(k, before[k])
        moved = {s: held.pop(s) for s in list(held) if s.split("/")[0] == old}
        if moved:
            held.update(("%s/%s" % (new, s.split("/")[1]), ids) for s, ids in moved.items())
            after[k] = held
    if after == before:
        return None
    write(project, after)
    return before


def exclusions(cfg, subject, held):
    """What the recording r = `subject` leaves out of its partition: the ONE place where
    the sets E_r and D_r are formed (block E1; D-337, D1).

    held: the ids of the electrodes r holds. Returns {
      "excluded"         E_r, the electrodes left out before the partition: the project's
                         list (EXCLUDED) kept to the ids r holds, united with r's own list
                         (EXCLUDED_HERE),
      "excluded_absent"  the ids of the PROJECT's list that r does not hold (one list for
                         all recordings: no error),
      "dropped"          D_r, r's list of centres (DROPPED_HERE): the subregions removed
                         after the partition},
    each sorted. An id of r's OWN list that r does not hold stays in E_r, and
    windows.subregions refuses it by name: that list was made for this recording."""
    held = set(int(e) for e in held)
    listed = normalise(EXCLUDED, cfg.get(EXCLUDED, []))
    own = of_subject(EXCLUDED_HERE, normalise(EXCLUDED_HERE, cfg.get(EXCLUDED_HERE, {})), subject)
    drop = of_subject(DROPPED_HERE, normalise(DROPPED_HERE, cfg.get(DROPPED_HERE, {})), subject)
    return {"excluded": sorted(held.intersection(listed).union(own)),
            "excluded_absent": [e for e in listed if e not in held], "dropped": drop}


def drop_absent_problem(absent):
    """The advice every engine gives on the ids `absent` of D_r (`exclusions`) that are
    the centre of no subregion of the partition as it is now (block E1)."""
    return problem("A discarded subregion no longer exists",
                   "no subregion has the centre %s" % ", ".join(str(c) for c in absent),
                   "The partition has changed since it was discarded: nothing is left out for it. "
                   "Remove it from the list.", key=DROPPED_HERE, severity="advise")


def processing_settings(cfg):
    """The Processing section in exactly the shape of
    workbench.SETTINGS_DEFAULT: preprocessing (None or the list of steps,
    band-pass then reference), detection (the four keys), bursts (the
    five), excluded (the ids of the PROJECT's list alone: what one recording
    leaves out is `exclusions`), extraction (its six keys; mfr_max_hz None =
    none), W (window_bins). cfg is completed with the defaults and
    normalised; ConfigRefused for a value of the wrong kind or one that
    fails its own row's checks (range, options, fixed)."""
    c = complete(cfg)
    n = {k: normalise(k, c[k]) for k in keys("processing")}
    for k in keys("processing"):
        own = _own_problems(_BY_KEY[k], n[k], {})
        if own:
            raise ConfigRefused(PROBLEM_NAME, own[0]["line"], own[0]["what"], key=k,
                                problems=own)
    return {
        "preprocessing": _preprocessing(n),
        "detection": {k.rsplit(".", 1)[-1]: n[k] for k in _DETECTION},
        "bursts": {k.rsplit(".", 1)[-1]: n[k] for k in _BURST_KEYS},
        "excluded": list(n["processing.excluded_electrodes"]),
        "extraction": {k: n["processing.extraction." + k] for k in _EXTRACTION_SIX},
        "W": n["processing.windows.window_bins"],
    }


def params_for_kit(section, context=None):
    """The rows of `section` as the kit reads them: {id, key, kind, range,
    step, stepOnly, options: [{v}], default, unit, display, fixed, none_at,
    context}. `none_at`: the kit value that means "none" (the file then holds
    null), or None: without it a page cannot tell "none" from a number.

    `context` (an addition to the kit's fields): the name in CONTEXTS of what
    in the data bounds the value, or None. range [lo, None], or range None:
    the upper end (or both ends) is not in the table but comes from that
    context, and a page says so instead of showing a number; for "T_rec" it is
    the recording's duration. With T_rec given the range is resolved to
    [lo, T_rec], except for a key of CLIPPED_AT_T_REC (dynamics.span.end_s),
    which stays [lo, None]: a value beyond the recording's end is accepted and
    the engine clips it there. A none_at
    key is sent with the kit value; context ranges and defaults resolved
    when the context is given (n_post's step M with the bundle's sample).
    A by_recording key is given as an `ids` parameter with the default []: the
    list of the page's own recording (block E1), whose value in force the
    server's `values` gives under the row's key.
    `id` is the frame's param id (of nine rows the id its frame is to declare,
    block 96b), or the key for a row that has none."""
    ctx = _check_context(context)
    d = defaults(section, context=ctx)
    out = []
    for k in keys(section):
        r = _BY_KEY[k]
        step = r["step"]
        if k == "inference.n_post" and "bundle_sample" in ctx:
            step = ctx["bundle_sample"]["M"]
        rng, mapped = _range(r, ctx), r["kind"] == BY_RECORDING
        out.append({"id": r["param_id"] or k, "key": k, "kind": "ids" if mapped else r["kind"],
                    "range": list(rng) if rng is not None else None, "step": step,
                    "stepOnly": r["step_only"],
                    "options": [{"v": v} for v in r["options"]] if r["options"] else None,
                    "default": [] if mapped else _kit_value(r, d[k]), "unit": r["unit"],
                    "display": dict(r["display"]) if r["display"] else None,
                    "fixed": r["fixed"], "none_at": r["none_at"], "context": r["context"]})
    return out
