# Sources of texts/explain.json (block 3, D-202)

Paths are relative to the clone `/home/claude/tool` unless stated. "Extractor" is the Sbi-extractor
checkout at `/home/claude/sbix` (the folder `sbitool/_sources.py` resolves through SBIX_DIR); its
`extractor/channel_subset_extraction.py` is byte-identical to the copy under `/tmp/t6/.../sbix/`.
"sbi" is the installed sbi 0.27.0 (`/usr/local/lib/python3.13/site-packages/sbi`). "Builder" is
`/home/claude/work/builder/` (checked ports: `arch.js`, `space.js`, `frame_logic.js` `_desc`,
`frame_space.js`). "Project configurations" are `hpc/pipeline/projects/*/*.json` (values quoted
without their project names).

## One line per id

### encoder
- depth_exponent: hpc/dsn/backbone.py BackboneConfig, compute_block_widths, allocate_stages, OneDCNNBackbone.__init__; hpc/joint/stage4/joint_space.py JointSpaceSpec, RANGE_PROVENANCE; hpc/joint/stage3/run_joint_arms.py build_parser, make_backbone; project configurations (space_overrides [3, 5]); sbitool/schema.py ARCHITECTURE_KEYS; sbitool/card.py MODEL_KEYS.
- width_multiplier: backbone.py compute_block_widths, adjust_width_to_group, allocate_stages, __post_init__; joint_space.py JointSpaceSpec; run_joint_arms.py make_backbone; builder arch.js (pyround).
- block_family: backbone.py ResNetBlock, ResNeXtBlock, OneDCNNBackbone.__init__, _init_weights (zero gamma), allocate_stages (snapping in both families); joint_space.py; run_joint_arms.py.
- embedding_size: backbone.py MultiScaleHead; joint_model.py encode; joint_space.py JointSpaceSpec, default_joint_space (anchor in width rule); run_joint_arms.py --embedding-size; schema.py MANIFEST_KEYS (d_z), ARCHITECTURE_KEYS; builder frame_space.js (anchor rule); project configurations ([16, 64]).
- head_fusion: backbone.py MultiScaleHead (fusion, head_prenorm, LayerNorm); condition_space.py decode_head_fusion; joint_space.py; run_joint_arms.py.
- dropout: torch 2.15 nn/modules/dropout.py Dropout docstring (outputs scaled by 1/(1-p) in training); backbone.py ResNetBlock / ResNeXtBlock self.drop, __post_init__; joint_model.py freeze_encoder, train; joint_space.py.
- head_pool_ops: backbone.py _pool, _STD_EPS, _POOL_ORDER, MultiScaleHead; condition_space.py HEAD_POOL_OPS_LEVELS, decode_head_pool_ops; joint_space.py _HEAD_POOL_PIN, OVERRIDE_FREEABLE, apply_overrides; pipeline/config.py _check_value("space_overrides") (>= 2 values); run_joint_arms.py --head-pool-ops.

### dsn_loss
- dsn_on: joint_space.py CAMPAIGNS, _DSN_AXES_OFF, canonicalise_config (a), apply_overrides (switch refused); stage4/npe_tune_joint.py build_argv, DERIVED, arm_for_config; stage2/joint_train.py train_joint; card.py OPTIMISATION_KEYS (lambda_dsn).
- log10_lambda_dsn: joint_space.py JointSpaceSpec, INACTIVE_CANONICAL, RANGE_PROVENANCE; npe_tune_joint.py build_argv; joint_train.py train_joint; run_joint_arms.py --lambda-dsn default 0.1; builder space.js invariants.
- loss_type: pytorch-metric-learning 2.9.0 losses/triplet_margin_loss.py TripletMarginLoss.compute_loss (swap via distance.smallest_dist = max for an inverted metric; violation = distance.margin(ap, an) + margin = an - ap + margin), reducers/avg_non_zero_reducer.py + threshold_reducer.py (mean of losses > 0), distances/base_distance.py, cosine_similarity.py (is_inverted); hpc/dsn/train.py build_loss_and_miner; hpc/dsn/dsn_joint_loss.py JointTripletLoss (docstring and forward), CompositeDSNLoss, module docstring; condition_space.py LOSS_TYPES, _ACTIVE / active_loss_hps, project_condition, reads_strict_semihard; joint_space.py canonicalise_config (c); stage2/dsn_loss_adapter.py DSNLossConfig.
- mining_strategy: pytorch-metric-learning 2.9.0 miners/triplet_margin_miner.py TripletMarginMiner.mine (all triplets; inverted: triplet_margin = ap - an; hard: <= margin and <= 0), miners/batch_easy_hard_miner.py BatchEasyHardMiner.mine, get_positives, get_negatives, get_mine_function, get_x_per_row (easy positive = max similarity; hard negative via the EASY function = max similarity; semihard negatives masked where s >= the chosen positive's s, no margin); train.py build_loss_and_miner (the three miners, CosineSimilarity); dsn_loss_adapter.py DSNLossAdapter.__call__; condition_space.py MINING_STRATEGIES, project_condition (clause b).
- margin: pytorch-metric-learning 2.9.0 TripletMarginLoss.compute_loss, TripletMarginMiner.mine; train.py build_loss_and_miner (margin_sq = 2 * margin; miner margin); dsn_joint_loss.py JointTripletLoss forward (hinge, filter); joint_space.py INACTIVE_CANONICAL (0.2) and its [CORRECTION] comment; dsn_loss_adapter.py DSNLossConfig margin=0.2.
- angular_alpha_deg: dsn_joint_loss.py JointTripletLoss __init__ (four_tan2, (0, 90) check), forward (l_ang, x_c); joint_space.py; DSNLossConfig 18.0.
- lambda_sep: dsn_joint_loss.py CentroidSeparationLoss.forward (read line by line: valid classes count >= min_per_class = 2, raw means normalised, ordered pairs off the diagonal, target -1/(n_valid - 1) clamped, zero when n_valid < 2), CompositeDSNLoss.forward (joint + lambda_sep * scale * sep), SepWarmup.forward, sep_warmup_scale, CompositeDSNLoss docstring; train.py build_loss_and_miner; joint_space.py space_dimensions (log-uniform), INACTIVE_CANONICAL.

### replicate
- rep_on: joint_space.py CAMPAIGNS, _REP_AXES_OFF, canonicalise_config (b); npe_tune_joint.py build_argv, arm_for_config (refuses both on); joint_train.py train_joint; run_joint_arms.py main (F-aa refusal when no pair).
- log10_lambda_rep: joint_space.py JointSpaceSpec, INACTIVE_CANONICAL; npe_tune_joint.py build_argv; joint_train.py; run_joint_arms.py --lambda-rep default 0.05.
- warmup_frac_rep: stage2/joint_losses.py ReplicateConsistencyLoss.ramp, set_progress, class docstring; joint_train.py train_joint (set_progress(step / total_steps), total_steps = epochs * steps_per_epoch); joint_space.py; run_joint_arms.py default 0.3.
- n_posterior_draws: joint_space.py default_joint_space (4 d_theta, 400, raise), INACTIVE_CANONICAL None, _inactive_value; joint_losses.py posterior_moments (ddof 1), replicate_statistic (correct_mc); joint_model.py rsample_posterior; joint_train.py; run_joint_arms.py (default 128; also used by sample_posterior and replicate_report in the diagnostics).

### flow
- hidden_features: joint_space.py default_joint_space (width rule), space_dimensions (log-uniform Integer); joint_model.py build_joint_model; run_joint_arms.py default 48; sbi net_builders/flow.py build_zuko_flow.
- num_transforms: zuko 1.6.0 flows/spline.py NSF (MAF with MonotonicRQSTransform), flows/autoregressive.py MAF.__init__ (orders arange / flipud alternating, randperm False; base UnconditionalDistribution(DiagNormal, 0, 1)), MaskedAutoregressiveTransform (passes None: fully autoregressive; hyper MaskedMLP), lazy.py Flow.forward, distributions.py NormalizingFlow (log_prob via transform, rsample = transform.inv(z)), transforms.py ComposedTransform._call (list order); sbi 0.27.0 net_builders/flow.py build_zuko_flow (transforms = x_transforms + base_transforms), _get_base_and_transforms, _prepare_x_transforms (randperm not passed); joint_space.py JointSpaceSpec; joint_model.py build_joint_model (posterior_nn zuko_nsf, z_score_theta transform_to_unconstrained); run_joint_arms.py default 3; builder frame_logic.js _desc 'flow', 'tr:' (structure wording).
- conditioner_hidden_layers: pipeline/config.py SCHEMA search.flow.conditioner_hidden_layers; pipeline/stages/search.py and best_fit.py (--flow-hidden-layers); joint_model.py build_joint_model docstring and body; sbi 0.27.0 net_builders/flow.py lines 1142-1143 ([hidden_features] * num_transforms) -- read; run_joint_arms.py default None; schema.py ARCHITECTURE_KEYS hidden_layers; project configurations (2).
- num_bins: joint_space.py default_joint_space fixed; npe_tune_joint.py build_argv (--num-bins from spec_fixed); pipeline/config.py SCHEMA search.flow.num_bins; pipeline/stages/search.py K_CFG, config_identity (identity only); run_joint_arms.py default 8; sbi build_zuko_nsf default 8; zuko 1.6.0 flows/spline.py NSF (shapes (bins,), (bins,), (bins - 1,)), transforms.py MonotonicRQSTransform (bound 5.0, widths K, heights K, derivatives K - 1); builder arch.js.

### optimiser
- lr: torch 2.15 optim/adamw.py AdamW (Adam with decoupled_weight_decay=True, eps 1e-8), optim/adam.py _single_tensor_adam (param.mul_(1 - lr*wd) first; exp_avg.lerp_(grad, 1 - beta1); exp_avg_sq.mul_(beta2).addcmul_; denom = sqrt(v)/sqrt(bc2) + eps; step lr/bc1), _multi_tensor_adam (_foreach_mul_ decay first); joint_space.py JointSpaceSpec, space_dimensions; joint_train.py TrainConfig (5e-4), train_joint (AdamW, clip_grad_norm_ 5.0); run_joint_arms.py default 1e-3.
- one_minus_beta1: torch 2.15 optim/adam.py _single_tensor_adam; run_joint_arms.py build_parser help, main (beta1 = 1 - x); joint_train.py TrainConfig [CHANGE Stage 4], train_joint; joint_space.py.
- weight_decay: torch 2.15 optim/adam.py _single_tensor_adam (decoupled branch); joint_space.py; joint_train.py train_joint (trainable only; comment on frozen encoder); TrainConfig / --weight-decay default 0.0.
- batch_size_npe: joint_space.py default_joint_space (n_train >= 20 b); npe_tune_joint.py AXIS_TO_FLAG (--b-sim); run_joint_arms.py build_parser (--b-sim 128, --passes help: steps per epoch formula), BatchSpec; card.py OPTIMISATION_KEYS (b_sim).

### ensemble
- members: project configurations (best_fit.member_seeds of the three files read: 10, 10, 5); pipeline/config.py SCHEMA best_fit.member_seeds (list_int_distinct_nonempty); pipeline/stages/best_fit.py module docstring; pipeline/evaluation/ev_rec_sample.py _log_mixture; ev_plan.py (members' arms must agree), ev_rec_plan.py _members; schema.py MANIFEST_KEYS (M, members), MEMBER_KEYS; specs/SPEC.md "An inference" (n_post / M per member); project configurations (10; 5).

### search
- campaign: joint_space.py CAMPAIGNS (notes); npe_tune_joint.py arm_for_config; pipeline/config.py _CAMPAIGNS, ALT_ARMS, _RECORDED_SEARCH_KEYS, duplicate-campaign refusal; shared/names.json (display labels, main / variant).
- shape_anchor_p: pipeline/config.py SCHEMA; pipeline/stages/common.py tuner_common_args (--p); joint_space.py default_joint_space; npe_tune_joint.py default 26.
- shape_anchor_d_theta: config.py SCHEMA; stages/search.py identity check (bank theta columns vs anchor); joint_space.py default_joint_space; module docstring (104 at d_theta 26).
- shape_anchor_embedding_dim: config.py SCHEMA; common.py tuner_common_args; joint_space.py default_joint_space; npe_tune_joint.py default 12; builder frame_space.js (anchor rule).
- n_initial_points: scikit-optimize 0.10.2 optimizer/optimizer.py Optimizer.__init__ (initial_point_generator 'random'), _ask (random while _n_initial_points > 0), _tell (decrements _n_initial_points per told point; fits the GP once <= 0); stages/search.py module docstring, _propose, n_total; hpc/npe_tune_search.py build_optimizer (skopt Optimizer, GP, EI), propose.
- gp_rounds: stages/search.py module docstring, the r >= gp_rounds stop, n_total.
- trials_per_round: scikit-optimize 0.10.2 optimizer/optimizer.py Optimizer.ask (cl_min: a copy of the optimiser, y_lie = np.min(opt.yi) or 0.0, told after each proposal); stages/search.py _propose; npe_tune_search.py propose (ask strategy "cl_min"), module docstring.
- searched_or_held: joint_space.py apply_overrides, INACTIVE_CANONICAL (invariant comment, J27), canonicalise_config, point_from_config; pipeline/config.py _check_value "space_overrides"; builder space.js invariants, frame_space.js (held categorical note).

### fixed
- stem_width: backbone.py BackboneConfig, Stem, compute_block_widths; run_joint_arms.py make_backbone (stem_width=16).
- group_width: backbone.py BackboneConfig, adjust_width_to_group, allocate_stages, ResNeXtBlock.
- groupnorm: backbone.py BackboneConfig norm_target_cpg / norm_g_max, pick_G, make_norm; joint_model.py assert_no_batchnorm.
- kernels_strides: backbone.py BackboneConfig, _pad_same_1d, Stem, OneDCNNBackbone.__init__.
- strict_semihard: joint_space.py default_joint_space (fixed, docstring); npe_tune_joint.py build_argv (--strict-semihard); condition_space.py project_condition; dsn_joint_loss.py JointTripletLoss forward.
- sep_warmup_frac: joint_space.py default_joint_space fixed; dsn_joint_loss.py sep_warmup_scale, module docstring (tau fixed, ridge); dsn_loss_adapter.py build_dsn_loss; run_joint_arms.py --sep-warmup-frac.
- one_minus_beta2: joint_space.py default_joint_space fixed; joint_train.py TrainConfig beta2=0.999, train_joint; run_joint_arms.py (no flag).

### training
- grad_clip: hpc/joint/stage2/joint_train.py TrainConfig (grad_clip 5.0), train_joint (clip_grad_norm_(model.parameters(), cfg.grad_clip) when > 0); run_joint_arms.py main (TrainConfig without grad_clip); torch 2.15 nn/utils/clip_grad.py clip_grad_norm_ (norm_type 2.0, clip_coef = max_norm / (total_norm + 1e-6), clamped at 1).
- batch_size_metric: run_joint_arms.py build_parser (--b-met 32), main (BatchSpec); joint_batches.py BatchSpec, ThreeStreamBatcher.__init__ (class_index), met_batch (per = max(1, b_met // len(classes)), randint with replacement); no tuner / pipeline flag (grep of hpc/pipeline and stage4).
- batch_size_replicate: run_joint_arms.py build_parser (--b-rep 4), main; joint_batches.py rep_batch (cross_well: min(b_rep, n_pairs) via randperm; within_group: draw_within_pairs(b_rep), may repeat); card.py OPTIMISATION_KEYS (b_met, b_rep).

### window
- window_bins: hpc/joint/stage3/run_joint_arms.py main (W = int(sim_side['W'])); sbitool/export.py (manifest W from the members' meta, a mismatch refused); sbitool/schema.py MANIFEST_KEYS, manifest validation (W int >= 1); sbitool/windows.py cut, from_file (NoWindow); Sbi-extractor export_windows/bank_real.py windows_of; hpc/dsn/backbone.py Stem, _pad_same_1d (ceil(W/4)); project configurations bank.t_win_s 180 with the comment 'one window per simulation'. W in bins for those banks was not read (no bank sidecar opened).

### extraction
- electrodes_per_subset: sbitool/schema.py EXTRACTION_KEYS, _extraction; sbitool/windows.py subregions, traces; extractor partition_subregions, subregion_ifr; specs/SPEC.md "From a recording to windows", block 41 fix round (D-182: compared with latent_spec.n_e).
- n_subsets: schema.py; windows.py subregions; extractor partition_subregions (greedy, refusal, ordering).
- mfr_threshold_hz: schema.py (>= 0); windows.py subregions (exclusion); extractor mean_firing_rates, partition_subregions; SPEC "Excluded electrodes".
- w_size_s: schema.py; windows.py traces, cut; extractor subregion_ifr, DEFAULT_W_SIZE, _ifr_params; hpc/dsn/generate_burst_data.py compute_ifr_trace; extractor export_windows/bank_real.py windows_of; SPEC block 41 (export comparison with sidecar w_size).
- gaussian_window_s: scipy 1.18.1 ndimage/_filters.py gaussian_filter1d (defaults mode 'reflect', truncate 4.0, radius = int(truncate * sd + 0.5)), _gaussian_kernel1d (normalised to sum 1); generate_burst_data.py line 248 calls gaussian_filter1d(C, sigma=sigma_bins) with no other argument; extractor _ifr_params, DEFAULT_GAUSSIAN_WINDOW; generate_burst_data.py compute_ifr_trace (sigma_bins, clip); SPEC block 41 fix round (compared with nothing).
- grid_width: schema.py; windows.py _placement; sbitool/recordings/layout.py grid, as_grid; extractor GRID_WIDTH, _rowcol, electrode_coords.
- index_base: schema.py (0, 1); windows.py _placement; extractor _rowcol, electrode_coords.
- pitch_um: schema.py; windows.py _placement, PITCH_TOL_UM; layout.py as_grid; extractor PITCH_UM; extractor module comment (neighbours on the integer grid).
- fs_raw_hz: schema.py; windows.py _check_rate, _inventory.

### detection
- detect_method: spikeinterface 0.106.0 sortingcomponents/peak_detection/by_channel.py ByChannelPeakDetector (__init__: abs_thresholds = noise_levels * detect_threshold, exclude_sweep_size = int(ms * fs / 1000); compute: local-extremum rule), main.py detect_peaks (noise via get_noise_levels(return_in_uV=False, random_slices_kwargs)); schema.py DETECTION_KEYS, DETECTION_DEFAULT, _extraction (only "by_channel"); recordings/si.py from_recording; SPEC "From a recording to windows" (D-176).
- detect_peak_sign: spikeinterface 0.106.0 by_channel.py compute (neg branch); schema.py (only "neg"); si.py from_recording.
- detect_threshold: spikeinterface 0.106.0 core/recording_tools.py get_noise_levels (method 'mad' default; mean over chunks), _noise_level_chunk (median |x - median| / 0.6744897501960817); by_channel.py __init__; schema.py DETECTION_DEFAULT 5.0; si.py from_recording, NOISE_SEED; SPEC (MAD-based noise level).
- detect_exclude_sweep_ms: spikeinterface 0.106.0 by_channel.py params_doc, __init__ (exclude_sweep_size = int(ms * fs / 1000)), get_margin, compute (traces_center = traces[size:-size]; with size 0 this is traces[0:-0], an empty array, so no peak is returned; the slice checked with numpy here: shape (0, 1)); schema.py DETECTION_DEFAULT 1.0; si.py from_recording; SPEC ("the least time between two peaks of one channel").
- (all four) windows.py _read_recording (applied only to raw voltage via spikeinterface), main (--option detection refused); SPEC D-190 (4) (read-only with an existing model).

### arms
- arm_A1: run_joint_arms.py module docstring, arm_config; npe_tune_joint.py arm_for_config; joint_train.py train_joint.
- arm_A2: run_joint_arms.py arm_config (dsn_domain "real"), main (metric_class_count, build_dsn_loss, BatchSpec, --b-met 32); joint_train.py.
- arm_A5: run_joint_arms.py arm_config, main (rep pairs, --rep-pairs, --rep-group-key, --b-rep 4, F-aa refusal, box_prior_covariance); joint_losses.py; joint_train.py.
- term_npe: sbi 0.27.0 neural_nets/estimators/zuko_flow.py ZukoFlow.loss (-log_prob); joint_model.py npe_loss; joint_train.py train_joint, evaluate_npe, early stopping; run_joint_arms.py record "L"; npe_tune_joint.py ("nll" = run["L"]); stages/search.py (--patience 99).
- term_dsn: dsn_loss_adapter.py; train.py build_loss_and_miner; dsn_joint_loss.py; joint_train.py (added when lambda_dsn > 0 and the met stream exists).
- term_rep: zuko 1.6.0 distributions.py NormalizingFlow.rsample (transform.inv(z): the draws come back through the inverse of the whole chain, including sbi's map to the unconstrained space, so they are in theta's own bounded space), sbi build_zuko_flow (that map is the first transform); joint_model.py rsample_posterior (estimator.net(emb).rsample); joint_losses.py (module docstring, _chol_of_twice, replicate_statistic, p_eff_from_trace, replicate_loss, ReplicateConsistencyLoss.forward, stop_grad_params); joint_train.py (stop_grad_params(model.flow_parameters()), rsample_posterior); run_joint_arms.py (BoxUniform on the unit box, Sigma0).

### run
- run_route: hpc/pipeline/pipeline.py module docstring, main (argparse: submit, run --dry-run, status, stop, retire, paths, stop-search; 'run' help: "the sequencer in this shell (tests; on a cluster only through submit, D-098)"); pbs.py module docstring (qsub, qstat, qselect, qdel only); run_pipeline.sh header; sbitool/__main__.py COMMANDS (no 'run').
- config_file: config.py module docstring, SCHEMA, CONFIG_VERSION 11, load_config (ASCII, JSON object, _strip_docs), validate, _recorded_cross_checks; pipeline.py _prepare_state (config_sha256, --accept-config-change).
- data_folder_simulations: config.py SCHEMA (sim.sim_main, sim.campaign_glob, sim.out_root, paths.banks_root); stages/inputs.py module docstring (S2 writes <out_root>/REEXTRACTION_RECORD.json); stages/common.py shard_globs (<banks_root>/<tag>_sim/shard_*.npz); stages/bank.py (bank roots); project configurations.
- data_folder_recordings: config.py SCHEMA (real.cohort_config, cohort_tag, extract_root, cohort_map); stages/inputs.py (S1: launch_stage_d.sh <extract_root>, CONFIG = real.cohort_config, cohort_manifest.json); common.py shard_globs (<tag>_real).
- work_folder: pipeline.py LOCK_FILE, LOG_FILE, read_lock, State.path_of(work_root); stages/search.py _dirs (tune_root/<campaign>/...); stages/best_fit.py _dirs (runs_root/<tag>_best); common.py paths_of (sbi_dir).
- python_environment: envs.py module docstring, run_in_env; jobs/activate_env.sh (exit 96); stages/inputs.py, bank.py (envs.extract), best_fit.py, search via run_tuner (envs.train).
- max_cores: config.py validate (the cap >= driver.ncpus + max of _SIZED_JOBS), _recorded_cross_checks (each search's max_cores), _SIZED_JOBS; common.py stage_budget (max_cores - driver.ncpus), cap_room; pipeline.py module docstring (D-099), cores_line.
- driver_ncpus: config.py SCHEMA driver.*; pipeline.py docstring (chain of PBS jobs), _dry_run (sequencer line); common.py stage_budget.
- trial_ncpus: stages/search.py _trial_argv (--threads), dry_run (cap_room), budget gate; common.py qsub_line.
- trial_mem: stages/search.py budget gate (worst maxrss vs search.trial.mem); run_joint_arms.py run_probe (peak memory); config.py _check_value 'mem' (^[0-9]+(kb|mb|gb|tb)$).
- trial_walltime: stages/search.py module docstring (gate: max_B T_B * safety <= walltime; T_B formula), budget gate code; run_joint_arms.py run_probe (projection); config.py 'walltime' (HH:MM:SS).
- queue: config.py SCHEMA (search.trial.queue, best_fit.queue, driver.queue, sim.queue, bank.queue); common.py qsub_line; pbs.py submit.
- max_concurrent_trials: stages/search.py module docstring, dry_run (cap_room(cfg, ncpus, max_concurrent_trials)); project configuration's comment (waves).
- max_resubmits: stages/search.py module docstring (resubmit with --resume up to max_resubmits, node faults within it, avoid-list holds and environment faults not counted); stages/best_fit.py module docstring (then the stage fails); joint_train.py train_joint (resume).
- max_total_walltime_h: stages/search.py module docstring and rounds phase (cap checked after a complete round; ended_by 'budget'); config.py ('float>0_or_null', walltime_reading 'elapsed').
- best_fit_ncpus: stages/best_fit.py dry_run (cap_room, --threads), module docstring; config.py SCHEMA best_fit.*.
- run_stage_smoke: sbitool/tests/ (10 test_smoke_tool_*.py; header 'Run python3 sbitool/tests/<file>'); hpc/pipeline/tests/ (test_smoke_*.py, fake_pbs/); find hpc -name 'smoke_test_*.py' (76 files).
- run_stage_dry: pipeline.py _dry_run, run(dry_run=True); stages/__init__.py Stage.dry_run; stages/search.py, best_fit.py, bank.py, inputs.py dry_run; run_pipeline.sh --dry-run; npe_tune_joint.py evaluate (prints the argv, returns before running when --dry-run); run_joint_arms.py main ('DRY RUN -- nothing trained').
- run_stage_full: pipeline.py module docstring (submit, drive, status, stop, --retry; exit codes), run; run_pipeline.sh.

### viewer
- n_post_draws: sbitool/infer.py run (defaults from manifest sample; multiple of M), _int_or; hpc/pipeline/evaluation/ev_sample.py sample_set (per = n_post // M, seed + k), draws_of (torch.manual_seed per member, batches); sbitool/export.py (sample from the evaluation configuration); sbitool/session.py infer (n_post, seed only); schema.py SAMPLE_KEYS.
- recording_span: sbitool/session.py _span, _selected, infer, statistics, spikes, _subs (subregions from the whole recording); windows.py cut.
- excluded_electrodes: sbitool/windows.py subregions, _excluded_ids; session.py set_excluded (clears the cache), excluded; SPEC 'Excluded electrodes' (D-189).
- sample_seed: sbitool/infer.py run (line 159: seed = _int_or(seed, smp["seed"], "seed", 0); line 169: sample_set(..., n_post, seed, batch, log)), main (--seed help "member k draws from seed + k"); hpc/pipeline/evaluation/ev_sample.py sample_set (line 134: draws_of(m, x, per, seed + k, batch) for k, m in enumerate(models)), draws_of (line 89: torch.manual_seed(int(seed)), then sample_posterior batch by batch, lines 91-93); sbitool/model.py (torch.Generator().manual_seed(EXAMPLE_SEED), line 82: the rebuild's example tensors only).
- sample_batch_rows: ev_sample.py _batches (lines 68-70), draws_of; sbitool/infer.py run (batch default sample.batch_rows); sbitool/export.py (sample from the evaluation configuration, lines 415-416); specs/SPEC.md sec. 2.7 'sample' (D-179: "a member's draws depend on it, measured") and block 45's contract (line 8453); sbitool/session.py infer (no batch argument).
- display_coordinates: sbitool/session.py _summary (phys, POOLED_KEYS q05/q50/q95, 'coordinate'); sbitool/infer.py ARRAYS comment ('bounds not applied'); schema.py PARAMETER_KEYS; SPEC sec. 2.7 'parameters' (lo_k + u_k (hi_k - lo_k)), the metrics' 'Coordinates' paragraph (log axes, means and SDs not mapped), sec. 2.8 'Display of a parameter (proposal, to be confirmed on the mockups)'; sbitool/plotting/device.py has no parameter coordinate (electrode positions only).
- model_file: sbitool/bundle.py module docstring, check, Bundle.__init__ / _read / state / gate_sets / training, read, main (--rebuild); sbitool/schema.py MANIFEST_KEYS, MEMBER_FILE, FIXED_MEMBERS, TRAINING_*; sbitool/model.py load (strict, state_sha256, backbone_repr).
- search_max_cores: hpc/pipeline/config.py _check_recorded_search_item (int >= 1 or null), _recorded_cross_checks (lines 481-495: the two rules); stages/common.py cap_room (min of the two rooms); project configuration with three searches of max_cores 148.
- selected_recording: sbitool/session.py Session.__init__ (one bundle, one recording; detection refused as an option; grid_of check); windows.py _read_recording; grep of sbitool for listdir / glob / scandir (only training_info.py, for a bundle's training folder).

### workbench
- source_kind: sbitool/recordings/si.py read (reader required; both lists; detection for a sorting refused; sorting options refused for raw), from_sorting (one unit per electrode, integer trains, one segment, n_samples), from_recording (DETECTION_KEYS, by_channel, one segment); recordings/ptrain.py read; windows.py _read_recording (spike trains first, then raw with the bundle's detection), from_file.
- raw_bandpass_hz: no code in sbitool (grep 'bandpass|filter|common_reference' in recordings/si.py: none); spikeinterface 0.106 preprocessing/filter.py BandpassFilterRecording (freq_min 300.0, freq_max 6000.0, margin_ms 'auto'), FilterRecording (btype 'bandpass', filter_order 5, ftype 'butter', filter_mode 'sos', direction 'forward-backward': zero phase, doubles the effective order), bandpass_filter (line 428). The Butterworth / filtfilt definition: textbook, from memory.
- raw_reference: no code in sbitool; spikeinterface 0.106 preprocessing/common_reference.py CommonReferenceRecording docstring (reference 'global' | 'single' | 'local', default 'global'; operator 'median' | 'average', default 'median'), common_reference (line 346). CMR / CAR formulas: textbook, from memory.
- mfr_max_hz: sbitool/schema.py EXTRACTION_KEYS (only mfr_threshold_hz); extractor partition_subregions (single lower mfr_threshold); windows.py subregions (exclude).
- preview_span: windows.py subregions (mean_firing_rates(inv, inv.T_rec)), traces (the whole recording); session.py _selected, statistics; no span-restricted computation exists.
- cache_folder: grep of sbitool for 'cache' (only session.py's in-memory self._cache, cleared by set_excluded); infer.py write, windows.py main (files the user names).

### statistics
- stat_spike_count: sbitool/session.py statistics ('n'), _in_span (t0 <= t < t1), _span.
- stat_firing_rate: session.py statistics ('rate_hz' = n / (t1 - t0)); extractor mean_firing_rates (N / T_rec); windows.py subregions.
- stat_cv_isi: session.py statistics ('isi_cv' = scipy.stats.variation(np.diff(t)) for n >= CV_MIN_SPIKES = 4, None otherwise; docstring: std ddof 0 over the mean). Interpretation of values near 0, 1, above 1: textbook, from memory.
- stat_burst: SPEC sec. 2.9 'Excluded electrodes, statistics' (definition not agreed) and the burst proposal paragraph ('proposal, not yet confirmed by the user'); no code.
- stat_noise_level: spikeinterface 0.106 core/recording_tools.py get_noise_levels (method 'mad' default; mean over chunks), _noise_level_chunk (median |x - median| / 0.6744897501960817), core/time_series_tools.py get_random_sample_slices (full_random, 20 chunks, 500 ms, may overlap); sortingcomponents/peak_detection/main.py (return_in_uV=False); sbitool/recordings/si.py from_recording (random_slices_kwargs seed NOISE_SEED = 0; the levels are not returned).
- stat_peak_amplitude: spikeinterface by_channel.py compute (peak_amplitude = traces[peak_sample_ind, peak_chan_ind]; neg rule v < -abs_threshold); sbitool/recordings/si.py from_recording (keeps sample_index and channel_index only).

## Not verified

Resolved in the second pass (moved to the id lines above, with file:function): the PML triplet loss and
reducer; the three miners; CentroidSeparationLoss.forward; zuko's NSF structure and spline parameter
count; AdamW's update order and Dropout's scaling; skopt's n_initial_points and cl_min; scipy's
gaussian_filter1d defaults as the extractor calls it; SpikeInterface's by_channel rule, its threshold in
MAD units and exclude_sweep_ms; that rsample returns theta in the bounded space. The project
configuration values were read from the JSON files and are now cited on their id lines.

Still not verified:
1. num_transforms expert.math, "its conditioner a masked MLP of (θ_{<i}, h_{ψ}(x))": zuko's MaskedMLP
   and the mask construction of MaskedAutoregressiveTransform were seen only in MAF's docstring repr
   and argument list, not read in their code; the sentence asserts only the inputs, which the
   autoregressive definition fixes.
2. detect_threshold expert.math, "in the recording's raw units": from get_noise_levels(return_in_uV=False)
   in detect_peaks; how a given recording's traces are scaled before detection (gain, offset) was not
   traced through the spikeinterface adapter.
3. window_bins standard.typical, "each simulation gives one window of 180 s": from bank.t_win_s and the
   configuration's comment; no bank sidecar was opened, so W in bins for those banks is not stated.

Not verified, third pass (run and viewer):
4. n_post_draws standard.interacts "A different number gives other draws of the same posteriors, so the
   summaries change by sampling noise only": the draws come from the same flows with a seed per member
   (read); that the change is sampling noise only is reasoning, not a computation. Whether a different
   batch size alone, at the same n_post and seed, changes the draws was not tested (the RNG is drawn batch
   by batch in draws_of); the text claims reproducibility only for the same number, seed and batch size.
5. trial_walltime standard.changes "long jobs often wait longer": a property of schedulers in general,
   not of this code (reasoning).
6. run_stage_smoke standard.interacts "tests that cannot run on a machine report that rather than pass":
   read in the header of sbitool/tests/test_smoke_tool_windows.py ("A check that cannot run here is not
   deleted: it raises ..."); not checked for every one of the 76 hpc smoke tests.
7. python_environment author.match, "may load with different numerics": reasoning; no check compares the
   environment's versions with the bundle's software block at load (not searched for).

Not verified, fourth pass:
8. sample_batch_rows: SPEC (D-179) records the batch dependence as measured; it was not re-measured here.
   (Resolved: zuko 1.6.0 DiagNormal is an Independent of torch's Normal, whose rsample calls
   _standard_normal with no generator argument (torch/distributions/normal.py, rsample), i.e. the global
   generator that torch.manual_seed reseeds.)
9. display_coordinates: whether the viewer's frames will follow the proposal of sec. 2.8 is not code.

Seeding, as read (fourth pass): ev_sample.draws_of calls torch.manual_seed(seed + k) on torch's GLOBAL
generator before member k's draws (member order, k from 0), then draws batch after batch from that
stream. "Member k draws from seed + k" is correct as a statement of the seed; it is not a member-owned
torch.Generator (model.py's Generator seeds only the rebuild's example tensors). n_post_draws's expert
math and range now say this exactly.

Not verified, fifth pass:
10. raw_bandpass_hz / raw_reference expert.math: the textbook definitions (Butterworth, filtfilt's zero
    phase and squared magnitude; CMR, CAR) are from memory; the SpikeInterface defaults beside them are read.
11. stat_cv_isi standard.typical: what values near 0, 1 and above 1 indicate is textbook, from memory.
12. stat_noise_level, stat_peak_amplitude "in the recording's own units": from return_in_uV=False in
    detect_peaks' noise estimate; that the traces the detector compares (and whose amplitude it returns)
    are the unscaled traces was not traced through the node pipeline.
13. stat_noise_level: the chunk count and length are get_random_sample_slices' defaults; si.py passes only
    the seed, so they apply (read), but whether detect_peaks passes other random_slices_kwargs was checked
    only in main.py's pop of random_slices_kwargs.

## Changed in the second pass (old claim -> what the source says)
- mining_strategy expert.math: hard "s_{an} > s_{ap}" -> s_{ap} − s_{an} ≤ 0 (ties included; the ≤ m test implied).
  Semi-hard negative "less similar than the positive but within the margin" -> the most similar negative with
  s_{an} < s_{ap*}; no margin bound (BatchEasyHardMiner masks by the chosen positive only). Easy positive: one
  triplet per anchor that has both a positive and a negative. standard.interacts reworded accordingly.
- margin standard.interacts "The hard miner uses it as its threshold too" -> it is passed, but implied by the
  hard rule, so it changes nothing there; expert.math likewise.
- loss_type expert.math triplet branch: unchanged in substance, now verified (mean of the positive losses).
- lambda_sep expert.math: "K the classes present in the batch" -> classes with at least 2 rows in the batch;
  mean over the ordered pairs of those; L_sep = 0 when fewer than 2 such classes.
- num_transforms expert.math: "masked autoregressive" kept and made exact: fully autoregressive, feature order
  ascending / descending alternately (not a learned or random permutation), base N(0, I); samples come back in
  θ's own space.
- num_bins expert.math: verified B, B, B − 1 per dimension; added the domain [−5, 5] with identity outside.
- lr, weight_decay, one_minus_beta1, one_minus_beta2 expert.math: the order is decay φ(1 − η λ) first, then the
  moments, then the bias-corrected step with ε = 10^{−8} added to sqrt(v̂); the earlier lr formula put the decay
  inside the Adam step.
- trials_per_round expert.math and standard.interacts: "lowest value seen so far" verified (y_lie = min of the
  recorded values, 0 if none), described as proposals on a copy of the optimiser.
- n_initial_points standard.interacts, expert.math: the model is used only once that many trials have been
  recorded (each told point decrements the counter).
- dropout expert.math: verified; wording unchanged.
- gaussian_window_s expert.math, standard.interacts: added the kernel truncation at round(4σ) bins, the
  normalisation to sum 1 and the reflected ends (mode 'reflect'); the call passes sigma only.
- detect_method, detect_peak_sign, detect_exclude_sweep_ms expert.math: "at least the dead time after the
  previous peak" -> a sample below −κ σ̂ that is the lowest value within ±n_{δ} samples (strictly lower than the
  n_{δ} before, ≤ the n_{δ} after), n_{δ} = int(δ f_s / 1000). The display name "Dead time between peaks" ->
  "Peak isolation window", and the guided and standard texts reworded.
- detect_exclude_sweep_ms standard.typical, expert.math, expert.range, author.match: added that a sweep shorter than one sample (int(ms · f_s / 1000) = 0) makes the detector return no peak at all.
- window_bins: new id (second addition of the orchestrator).
- detect_threshold expert.math: σ̂ is the mean over random chunks of the MAD / 0.6744897501960817, raw units.
- term_rep / arm_A5: no text change; the assumption that the draws are in θ's bounded space is now verified.

## The code against the id list (to the orchestrator)

1. search.flow.num_bins does not reach the trainer. The configuration key is validated (config.py SCHEMA) and part of the search's identity (stages/search.py K_CFG "flow"), but no stage passes it: the trials get --num-bins from default_joint_space's fixed 10 (npe_tune_joint.build_argv), and the best fit, which builds its members' command lines through the same build_argv, gets the same 10 (best_fit.py reads search.flow.conditioner_hidden_layers only). A configuration with num_bins 12 would record 12 and train 10. The project configurations' comment ("today never reaches the runner (it builds 8; F-a)") is stale on the 8: the 10 does reach the runner now, from the code, not from the key.
2. Stale docstrings on the margin's canonical value: joint_space.canonicalise_config and boundary_axes say 0.3; INACTIVE_CANONICAL (the value used) is 0.2. The texts say 0.2.
3. one_minus_beta2 in spec.fixed (1e-3) is never transmitted: no runner flag; agreement with the trainer (beta2 0.999) is by TrainConfig's default only. sep_warmup_frac likewise (runner default 0.0, not passed by the tuner).
4. The variant with both terms free (code: S-A25) is in the campaign tables of joint_space.py and pipeline/config.py, but npe_tune_joint.arm_for_config raises for dsn_on = rep_on = 1, so any of its trials with both terms on cannot be evaluated. The texts say so.
5. run_joint_arms.py --head-pool-ops defaults to 0 while every campaign pins 1; harmless inside the search (the tuner passes it), but a hand-run of the runner builds the other head.
6. The extraction schema requires pitch_um to be a positive number, while windows._placement and recordings/ptrain.py accept None. Not reflected in the texts beyond "positive".
7. conditioner_hidden_layers and num_bins are ids of the group "flow" but are not axes of JOINT_KNOB_ORDER (configuration keys and a fixed value respectively); campaign, shape_anchor_*, n_initial_points, gp_rounds, trials_per_round, searched_or_held, members are configuration keys, not axes; searched_or_held is a UI notion with no single code object behind it (it is the shape of search.space_overrides entries). All have texts.
9. The metric batch's classes are every distinct label of the non-surrogate real rows (joint_batches.ThreeStreamBatcher.__init__ class_index): rows with a negative label (unlabelled, which metric_class_count does not count) would form a class of their own and take a share of the batch; the DSN loss then ignores them (labels outside 0..C−1). The text of batch_size_metric says "the C classes present" without that caveat.
12. Third pass, against the contract's section on the two routes (D-206):
   a. "On this computer" has no built pipeline: the sequencer submits through PBS only (pbs.py:
      qsub / qstat / qselect / qdel), and pipeline.py run is the loop in this shell for the tests, which
      still submits through the scheduler adapter (the tests put a fake PBS first on PATH). Locally, only
      the runner (run_joint_arms.py) and the tuner can be started by hand.
   b. The dry runs train nothing. pipeline.py run --dry-run prints the stage table, every qsub and argv
      line, the cores lines and the refusals; npe_tune_joint.py evaluate --dry-run prints the runner's
      argv; run_joint_arms.py --dry-run prints the arm, the banks' sizes and the configuration and
      exits. There is no "dry run of the training" that runs a step: the only short training before the
      search is the budget gate's probes (run_joint_arms --probe-steps), which are part of the real
      search stage, on the cluster. A "dry run of the training" in the contract's sense does not exist.
   c. No single command runs all smoke tests; each test file is run on its own (sbitool/tests: 10 files;
      hpc/pipeline/tests: test_smoke_*.py; 76 hpc/**/smoke_test_*.py).
   d. The schema has no "folder of the simulations" or "folder of the recordings" key: the simulations
      are sim.sim_main + sim.campaign_glob (with sim.out_root for the re-detection and paths.banks_root
      for the banks); the recordings are listed through a cohort configuration file, real.cohort_config,
      with real.extract_root for the extraction's output. A folder-based description needs a mapping
      onto these keys.
   e. sbitool lists no folder: Session opens one bundle and one recording file; listing a folder's
      recordings is not built.
   f. sbitool has no run command (COMMANDS: export, bundle-check, card-template, card-check, windows,
      infer, device-figure, verify), as the contract says (proposed).
   g. The configuration's max_cores rule also counts sim.ncpus and bank.verify.ncpus (the simulations'
      re-detection and the bank check), which the contract's list of submission settings does not name.
13. Fifth pass, against the contract's section (D-207) and the brief:
   a. The brief says the statistics beyond the count are not coded. Session.statistics already computes
      three: the count, the firing rate n / (t1 - t0) and the CV of the intervals (scipy.stats.variation,
      n >= 4). Only the burst statistic (not defined), the noise level and the peak amplitude are not
      computed. The texts say "built" for the first three.
   b. The noise level is computed inside detect_peaks on 20 random 500 ms chunks of the whole recording
      (seed 0) and discarded; the peak amplitudes are returned by the detector and discarded by
      from_recording. Showing either needs a change of si.py.
   c. Compliance with the bank: _extraction_vs_bank compares w_size_s with the sidecar's w_size and
      electrodes_per_subset with latent_spec.n_e when present; gaussian_window_s is compared with nothing
      ("no sidecar holds them"). The window length W is compared between members at export, not with an
      extraction setting.
   d. There is no span-limited computation: subregions use the whole recording's rates and traces are
      computed for the whole recording; a preview on a short span alone would need its subregions from the
      whole recording to agree with the model's input.
   e. Nothing is saved between sessions (only an in-memory cache inside Session).
11. The schema accepts any exclude_sweep_ms > 0, but SpikeInterface detects nothing when it is shorter than one sample: a bundle could declare a detection that finds no spike.
10. b_met and b_rep (32 and 4) and grad_clip (5.0) are not reachable from the pipeline's configuration or the tuner: runner defaults only.
8. Parameters the code has that have no id (a frame that shows one must stop, by the contract): replicate.pairs and replicate.group_key (--rep-pairs, --rep-group-key); the training budget search.trial.passes / epochs, patience, best_fit.split_seed, best_fit.passes / epochs; search.gp_seed, search.gp_noise_sigma, search.max_concurrent_trials, search.max_total_walltime_h, search.train_seed; the loss's swap (True); head_prenorm (True); l2_normalize (True); z_score_theta ("transform_to_unconstrained") and z_score_x ("none"); the replicate term's jitter (1e-6), t_floor (1e-8), p_eff_min (1e-3), correct_mc (True); encoder_steps (two-stage arms only); in_channels (1); the separate linear weights lambda_dsn / lambda_rep the card records (the ids are their log10).
