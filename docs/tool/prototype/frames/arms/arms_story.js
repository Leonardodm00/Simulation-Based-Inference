// The narration of ONE training step of the joint model, per arm and per layer (written from the code; each statement
// carries its source in the comment above it).  Arm names are tokens @A1@ @A2@ @A5@, replaced at run time from
// shared/names.json (D-203: no name is hard-coded).  Texts may carry _{sub} and ^{sup}.  Guided texts carry no formula.
function armsStory() {
  // Phases of one step, in the order joint_train.py:train_joint executes them.  Durations (ms) are the animation's,
  // illustrative.
  var PH = [
    { id: 'data', title: 'Draw the batches', dur: 2400 },
    { id: 'encode', title: 'Encode', dur: 2000 },
    { id: 'flow', title: 'Through the flow', dur: 2400 },
    { id: 'terms', title: 'The loss terms', dur: 2400 },
    { id: 'sum', title: 'Add them up', dur: 1500 },
    { id: 'back', title: 'Gradients flow back', dur: 3200 },
    { id: 'clip', title: 'Clip', dur: 1500 },
    { id: 'update', title: 'Update the weights', dur: 1800 }
  ];
  // Which terms each arm adds: run_joint_arms.py:arm_config (A1: none; A2: dsn_domain "real", lambda_dsn; A5:
  // lambda_rep); the batch sizes of the unused streams are 0 (run_joint_arms.py:main, BatchSpec(b_sim, b_met if
  // dsn_domain else 0, b_rep if lambda_rep > 0 else 0)), so joint_batches.py:ThreeStreamBatcher.next returns None.
  var TERMS = { A1: ['term_npe'], A2: ['term_npe', 'term_dsn'], A5: ['term_npe', 'term_rep'] };
  // Settings shown per arm, with the arms' runner defaults (run_joint_arms.py:build_parser).  A search sets its own.
  var PARAMS = {
    A1: [],
    A2: [{ id: 'log10_lambda_dsn', v: '0.1', vx: '0.1 (log_{10}: −1)' },
         { id: 'loss_type', v: 'joint_sep' }, { id: 'mining_strategy', v: 'easy_pos_semihard_neg' },
         { id: 'margin', v: '0.2' }, { id: 'batch_size_metric', v: '32' },
         { id: 'angular_alpha_deg', v: '18', deep: true }, { id: 'lambda_sep', v: '0.1', deep: true }],
    A5: [{ id: 'log10_lambda_rep', v: '0.05', vx: '0.05 (log_{10}: −1.30)' },
         { id: 'warmup_frac_rep', v: '0.3' }, { id: 'n_posterior_draws', v: '128' }, { id: 'batch_size_replicate', v: '4' }]
  };
  // Shared settings (expert and author layers): run_joint_arms.py:build_parser defaults.
  var SHARED = [{ id: 'lr', v: '0.001' }, { id: 'one_minus_beta1', v: '0.1' }, { id: 'weight_decay', v: '0' },
                { id: 'batch_size_npe', v: '128' }];

  // Settings a step uses, shown with that step: the batch sizes where the batches are drawn (run_joint_arms.py:build_parser
  // --b-sim 128, --b-met 32, --b-rep 4; the unused streams get 0 in run_joint_arms.py:main), the clip threshold at the
  // clip (joint_train.py:TrainConfig grad_clip=5.0; run_joint_arms.py:main passes no grad_clip, so the default holds).
  var STEPPARAMS = {
    data: { A1: [{ id: 'batch_size_npe', v: '128' }],
            A2: [{ id: 'batch_size_npe', v: '128' }, { id: 'batch_size_metric', v: '32' }],
            A5: [{ id: 'batch_size_npe', v: '128' }, { id: 'batch_size_replicate', v: '4' }] },
    clip: { A1: [{ id: 'grad_clip', v: '5.0' }], A2: [{ id: 'grad_clip', v: '5.0' }], A5: [{ id: 'grad_clip', v: '5.0' }] }
  };
  // The synthetic tutorial data (names.json presets.synth): the values the synthetic project fixes, read from
  // hpc/pipeline/projects/synth/synth.json and the code that builds and trains on it.  B_sim is a searched axis
  // (npe_tune_search.py:default_space batch_sizes 256, 512, 1024; synth.json overrides only depth, embedding size and
  // pooling); the trials pass no --b-met, --b-rep or clip (npe_tune_joint.py:build_argv), so 32, 4 and 5.0 hold;
  // C = n_classes 3 (synth.json builder); 972 pairs = 27 donors x 6 x 6 cross-well rows (joint_batches.py:
  // enumerate_donor_pairs on build_latent_bank.py's id layout).  Settings the search chooses show SYN_SEARCHED.
  var SYNVAL = { batch_size_npe: 'searched: 256, 512 or 1024', batch_size_metric: '32: 10 of each of 3 conditions',
                 batch_size_replicate: '4 of the cohort\u2019s 972 pairs', grad_clip: '5.0, not changed by the search' };
  var SYN_SEARCHED = 'set by the search';
  // Facts of the synthetic data, for the inspector: [label, text].  synth.json (synthetic.sim, synthetic.real,
  // synthetic.searches, replicate), pipeline/stages/synthetic.py:build_of, build_latent_bank.py:main (theta per donor,
  // class per donor, theta recorded and withheld on the cohorts), latent_gap.py (range shift of the free axes, drift,
  // contamination; identity at severity 0).
  var SYNFACTS = [
    ['What they are', 'Data made by the project\u2019s own generator, so every window\u2019s true parameters are known. The pipeline was tested on them.'],
    ['Simulated bank', '40,000 windows: 20,000 parameter sets drawn over the whole parameter box (10 parameters), 2 wells of 1 window each.'],
    ['Two cohorts for recordings', 'Each 3 conditions \u00d7 9 donors \u00d7 2 wells \u00d7 6 windows = 324 windows. Their parameters are recorded but withheld from training.'],
    ['How the cohorts differ', 'The first has no simulation gap. The second has a gap of severity 0.3: the range of the two free parameters is shifted, a slow drift is added, some windows are contaminated.'],
    ['Donor, well, condition', 'A donor is one parameter set, shared by its two wells; each well draws its own connectivity. A window\u2019s condition label is its donor\u2019s.'],
    ['Replicate pairs', 'Two windows of one donor from two different wells: 36 per donor, 972 per cohort.'],
    ['Which search reads what', '@A1@ trains on simulations only; @A2@ and @A5@ each run one search on each cohort.']
  ];
  function by(a, t) { return t[a] !== undefined ? t[a] : t._; }
  // Each phase: g (guided), s (standard), e (expert: formula), code (expert: file:function), a (author).
  function phase(id, a) {
    if (id === 'data') return {
      // joint_batches.py: sim_batch (i.i.d. simulated rows), met_batch (class-balanced real rows, n_c = max(1,
      // b_met // C) per class), rep_batch (b_rep distinct pairs; default rule cross_well, key donor:
      // run_joint_arms.py:build_parser --rep-pairs, --rep-group-key); one torch.Generator per stream.
      g: by(a, { A1: 'The step starts by drawing a batch of simulated examples: each one pairs a set of model parameters with the activity the simulator produced from them. No recording is read in @A1@.',
                 A2: 'The step draws a batch of simulated examples, each a set of model parameters with the activity simulated from it, and a batch of recorded windows balanced across the experimental conditions, each with its condition label.',
                 A5: 'The step draws a batch of simulated examples, each a set of model parameters with the activity simulated from it, and a few pairs of recorded windows: the two windows of a pair come from one donor recorded in two different wells. No label is read.' }),
      s: by(a, { _: 'Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. ',
                 A1: 'Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. @A1@ reads one batch; the other two streams are empty.',
                 A2: 'Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. @A2@ reads two batches; the replicate stream is empty. Every condition contributes the same number of windows, whatever its share of the recordings.',
                 A5: 'Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. @A5@ reads two batches; the labelled stream is empty. A cohort with no donor recorded in two wells has no pair, and the run refuses to start.' }),
      e: by(a, { A1: '𝓑_{sim}: B_{sim} rows (θ_{i}, x_{i}) drawn i.i.d. from the simulated training split, the empirical p_{sim}.',
                 A2: '𝓑_{sim}: B_{sim} rows (θ_{i}, x_{i}) i.i.d. from p_{sim}; (X^{real}_{met}, y^{real}_{met}): n_{c} = max(1, ⌊B_{met}/C⌋) real windows of each class c, uniform with replacement within the class.',
                 A5: '𝓑_{sim}: B_{sim} rows (θ_{i}, x_{i}) i.i.d. from p_{sim}; 𝓑_{rep}: min(B_{rep}, N_{pair}) distinct pairs (x_{g}, x_{g′}), two rows of one donor in two different wells.' }),
      code: by(a, { A1: 'joint_batches.py:ThreeStreamBatcher.next, sim_batch; run_joint_arms.py:arm_config',
                    A2: 'joint_batches.py:ThreeStreamBatcher.sim_batch, met_batch; run_joint_arms.py:arm_config',
                    A5: 'joint_batches.py:ThreeStreamBatcher.sim_batch, rep_batch, enumerate_donor_pairs; run_joint_arms.py:arm_config' }),
      a: by(a, { A1: 'Fixed by @A1@: training needs the simulated bank alone. Recordings enter only at evaluation.',
                 A2: 'Fixed by @A2@: the recordings and their condition labels become training data, and the number of classes C is counted from them; the model is tied to the labelling of the cohort it trained on.',
                 A5: 'Fixed by @A5@: the recordings become training data without labels, but the pair rule (which rows count as replicates) is part of the model’s definition.' })
    };
    if (id === 'encode') return {
      // joint_model.py:assert_no_batchnorm (refused at construction), JointDSNNPE.encode; each stream is encoded in
      // its own call in joint_train.py:train_joint.
      g: by(a, { A1: 'Every simulated window goes through the encoder, which condenses it into a short summary: a point on a sphere.',
                 _: 'Every window, simulated or recorded, goes through the same encoder, which condenses it into a short summary: a point on a sphere.' }),
      s: by(a, { _: 'The encoder normalises each window by itself and never uses statistics of the batch, so the batches meet only through the encoder’s shared weights. What the summary looks like is what training changes.' }),
      e: by(a, { A1: 'z_{i} = h_{ψ}(x_{i}) ∈ S^{E−1}, one call for 𝓑_{sim}.',
                 A2: 'z_{i} = h_{ψ}(x_{i}) for 𝓑_{sim}, and h_{ψ}(X^{real}_{met}) in a separate call; GroupNorm only, so z of a row depends on ψ and that row alone.',
                 A5: 'z_{i} = h_{ψ}(x_{i}) for 𝓑_{sim}; z_{g} = h_{ψ}(x_{g}) and z_{g′} = h_{ψ}(x_{g′}) in separate calls; GroupNorm only, so z of a row depends on ψ and that row alone.' }),
      code: 'joint_model.py:JointDSNNPE.encode, assert_no_batchnorm; joint_train.py:train_joint',
      a: 'Shared by the three arms: the encoder’s architecture and its weights ψ are one object; the arm decides only which batches it reads.'
    };
    if (id === 'flow') return {
      // joint_model.py:JointDSNNPE.npe_loss = estimator.loss(theta, condition=x); the metric term reads z only
      // (joint_train.py:train_joint, dsn_loss_fn(model.encode(xm), cm)); the replicate draws are rsample_posterior
      // inside stop_grad_params(model.flow_parameters()); joint_losses.py:posterior_moments (ddof 1).
      g: by(a, { A1: 'The flow reads each summary and predicts a distribution over the parameters; the step scores how plausible the true parameters are under it.',
                 A2: 'The flow reads each simulated summary and scores how plausible the true parameters are. The labelled windows skip the flow: their summaries are compared with one another directly.',
                 A5: 'The flow reads each simulated summary and scores how plausible the true parameters are. For each recorded window it also draws many plausible parameter sets, while its own weights are held still.' }),
      s: by(a, { A1: 'The score depends on both networks: on the flow directly, and on the encoder through the summary.',
                 A2: 'The score of the simulated examples depends on both networks; the comparison of the labelled windows depends on the encoder alone.',
                 A5: 'The draws are reparameterised: they shift when the summary shifts, so the encoder can be taught through them. The flow’s weights are switched off for learning during these draws only, and switched back on after.' }),
      e: by(a, { A1: 'ℓ_{i} = −log q_{ω}(θ_{i} | h_{ψ}(x_{i})), per row of 𝓑_{sim}.',
                 A2: 'ℓ_{i} = −log q_{ω}(θ_{i} | h_{ψ}(x_{i})), per row of 𝓑_{sim}; the metric batch is not passed to q_{ω}.',
                 A5: 'ℓ_{i} = −log q_{ω}(θ_{i} | h_{ψ}(x_{i})); θ^{(s)}_{g} ~ q_{ω}(· | z_{g}), s = 1, …, S_{mc}, reparameterised, ω with requires_grad off; m̂_{g}, Ĉ_{g} the sample mean and covariance (ddof 1), the same for g′.' }),
      code: by(a, { A1: 'joint_model.py:JointDSNNPE.npe_loss',
                    A2: 'joint_model.py:JointDSNNPE.npe_loss; joint_train.py:train_joint',
                    A5: 'joint_model.py:JointDSNNPE.npe_loss, rsample_posterior; joint_losses.py:stop_grad_params, posterior_moments' }),
      a: by(a, { _: 'The flow q_{ω} is the same object in every arm: sbi’s neural spline flow with the encoder inside its estimator.',
                 A5: 'Fixed by @A5@: the number of draws S_{mc} sets the cost of every step and the noise of the replicate statistic; the stop-gradient must name the flow’s parameters, not the estimator, which holds the encoder too.' })
    };
    if (id === 'terms') return {
      // joint_train.py:train_joint: l_npe = npe_loss(theta, x).mean() (weight 1); cfg.lambda_dsn * dsn_loss_fn(z, c);
      // cfg.lambda_rep * l_rep with l_rep = ramp * mean over pairs (joint_losses.py:ReplicateConsistencyLoss.forward);
      // ramp = min(1, progress / warmup) (ReplicateConsistencyLoss.ramp), progress = step / total_steps (set_progress).
      // replicate_statistic (detach_metric=True, correct_mc: - d / S), p_eff_from_trace, replicate_loss (clamps).
      // dsn_loss_adapter.py:DSNLossAdapter.__call__: the miner selects triplets in the batch, then the loss.
      g: by(a, { A1: 'The step’s loss is computed: the less plausible the true parameters look to the flow, the larger it is.',
                 A2: 'Two losses are computed. The first grows when the true parameters look implausible to the flow. The second grows when summaries of windows from the same condition are not closer together than summaries from different conditions.',
                 A5: 'Two losses are computed. The first grows when the true parameters look implausible to the flow. The second compares the two wells of each pair: their predicted parameters should differ by about as much as their uncertainty allows, neither much more nor much less.' }),
      s: by(a, { A1: 'The loss counts with weight one, averaged over the simulated batch.',
                 A2: 'The first loss counts with weight one; the second is multiplied by its own weight. Which window pairs it compares is chosen inside the batch by the mining rule, and how far apart they must be by the margin.',
                 A5: 'The first loss counts with weight one; the second is multiplied by its weight and by a ramp that grows from zero to one over the warm-up share of training. The uncertainty it compares against is computed afresh in every step but is held fixed for learning.' }),
      e: by(a, { A1: '(1/B_{sim}) Σ_{i ∈ 𝓑_{sim}} ℓ_{i}, weight 1.',
                 A2: '(1/B_{sim}) Σ_{i ∈ 𝓑_{sim}} ℓ_{i}, weight 1; λ_{dsn} ℓ_{DSN}(h_{ψ}(X^{real}_{met}), y^{real}_{met}, 𝒯_{mined}), cosine distance on the sphere, 𝒯_{mined} the triplets the miner selects in the batch.',
                 A5: '(1/B_{sim}) Σ ℓ_{i}, weight 1; C̄ = (Ĉ_{g} + Ĉ_{g′})/2, detached; T̂_{gg′} = Δ̂_{gg′}^{⊤} (2C̄)^{−1} Δ̂_{gg′} − d_{θ}/S_{mc}, Δ̂_{gg′} = m̂_{g} − m̂_{g′}; p̂_{eff} = d_{θ} − tr(Σ_{0}^{−1} C̄); ℓ_{rep} = (log T̂_{gg′} − log p̂_{eff})^{2}, both clamped below before the log; weight λ_{rep} r_{rep}(t), r_{rep}(t) = min(1, t/t_{warm}), t = n_{done}/n_{plan}.' }),
      code: by(a, { A1: 'joint_train.py:train_joint; joint_model.py:JointDSNNPE.npe_loss',
                    A2: 'joint_train.py:train_joint; dsn_loss_adapter.py:DSNLossAdapter.__call__, build_dsn_loss',
                    A5: 'joint_losses.py:ReplicateConsistencyLoss.forward, replicate_statistic, p_eff_from_trace, replicate_loss, ReplicateConsistencyLoss.ramp; joint_train.py:train_joint (set_progress)' }),
      a: by(a, { A1: 'Fixed by @A1@: the objective is the NPE term alone, so every difference of @A2@ or @A5@ from @A1@ is the effect of their extra term.',
                 A2: 'Fixed by @A2@: the metric loss’s composition (its type, mining rule, margin and separation weight) becomes part of the model’s definition.',
                 A5: 'Fixed by @A5@: the target p̂_{eff} uses the prior box’s covariance Σ_{0} over all d_{θ} axes, so the prior is part of the replicate term; at t = 0 the ramp is 0, so the first step adds nothing from it.' })
    };
    if (id === 'sum') return {
      // joint_train.py:train_joint: total accumulates only the active terms (weight > 0, a batch, a loss function);
      // early stopping reads val_npe only.
      g: by(a, { A1: 'The step has one loss, so the sum is that loss.', _: 'The losses are added into one number for this step.' }),
      s: by(a, { _: 'A term whose weight is zero or whose batch is empty is simply not added. Early stopping later reads only the held-out prediction score, never this sum.' }),
      e: by(a, { A1: 'L̂_{step} = (1/B_{sim}) Σ_{i ∈ 𝓑_{sim}} ℓ_{i}.',
                 A2: 'L̂_{step} = (1/B_{sim}) Σ_{i ∈ 𝓑_{sim}} ℓ_{i} + λ_{dsn} ℓ_{DSN}.',
                 A5: 'L̂_{step} = (1/B_{sim}) Σ_{i ∈ 𝓑_{sim}} ℓ_{i} + λ_{rep} r_{rep}(t) (1/|𝓑_{rep}|) Σ_{(g, g′) ∈ 𝓑_{rep}} ℓ_{rep}.' }),
      code: 'joint_train.py:train_joint',
      a: 'Shared: the stopping rule reads the NPE validation score alone, so an extra term cannot buy patience for a worsening posterior.'
    };
    if (id === 'back') return {
      // total.backward() in joint_train.py:train_joint.  NPE reaches omega and psi; the metric term reads z only, so it
      // reaches psi only; the replicate term is computed with omega's requires_grad off (stop_grad_params) and C_bar
      // detached (replicate_statistic detach_metric=True, ReplicateConsistencyLoss.forward), so it reaches psi through
      // the reparameterised draws only; the loop raises if l_rep has no gradient.
      g: by(a, { A1: 'Learning signals flow backwards from the loss and reach both the flow and the encoder.',
                 A2: 'Learning signals flow backwards. The prediction loss reaches both the flow and the encoder; the grouping loss reaches only the encoder, since it never passed through the flow.',
                 A5: 'Learning signals flow backwards. The prediction loss reaches both the flow and the encoder. The signal of the agreement loss passes back through the flow to the encoder, but is stopped before it can change the flow itself.' }),
      s: by(a, { A1: 'Both networks learn from the same loss: the encoder learns the summary the flow needs.',
                 A2: 'On the encoder the two signals add and may pull in different directions; once per epoch, outside the steps, the code measures how well they agree.',
                 A5: 'What the barrier prevents: the flow could otherwise make the wells agree by ignoring the summary. With it, agreement can improve only by moving the summaries. The uncertainty is held fixed too, so the loss cannot be lowered by widening the posterior.' }),
      e: by(a, { A1: '∇_{ω} L̂_{step} = ∇_{ω}((1/B_{sim}) Σ ℓ_{i}); ∇_{ψ} L̂_{step} = ∇_{ψ}((1/B_{sim}) Σ ℓ_{i}).',
                 A2: '∇_{ω} L̂_{step} = ∇_{ω}((1/B_{sim}) Σ ℓ_{i}); ∇_{ψ} L̂_{step} = ∇_{ψ}((1/B_{sim}) Σ ℓ_{i}) + λ_{dsn} ∇_{ψ} ℓ_{DSN}; ρ_{grad}, the cosine of the two ψ-gradients, on one probe batch per epoch.',
                 A5: '∇_{ω} L̂_{step} = ∇_{ω}((1/B_{sim}) Σ ℓ_{i}); ∇_{ψ} L̂_{step} = ∇_{ψ}((1/B_{sim}) Σ ℓ_{i}) + λ_{rep} r_{rep}(t) ∇_{ψ}((1/|𝓑_{rep}|) Σ ℓ_{rep}), taken with ω and C̄ held fixed.' }),
      code: by(a, { A1: 'joint_train.py:train_joint (total.backward)',
                    A2: 'joint_train.py:train_joint (total.backward), gradient_cosine',
                    A5: 'joint_train.py:train_joint (total.backward); joint_losses.py:stop_grad_params, replicate_statistic' }),
      a: by(a, { A1: 'Fixed by @A1@: both weights answer one objective.',
                 A2: 'Fixed by @A2@: the zero gradient on ω is a property of the objective, since the metric loss is a function of the summary alone.',
                 A5: 'Fixed by @A5@: the zero gradient on ω is a choice of the implementation, the stop-gradient; the objective itself writes the replicate term as a function of both ψ and ω.' })
    };
    if (id === 'clip') return {
      // joint_train.py:train_joint: torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.grad_clip) when grad_clip > 0.
      g: 'If the combined signal is too strong it is scaled down as a whole, so no single step moves the weights too far.',
      s: by(a, { A1: 'One scale factor for all weights together.', _: 'One scale factor for all weights together: a large extra term can shrink the prediction loss’s step on the flow as well.' }),
      e: 'Γ̃_{τ} = ϱ_{τ} Γ_{τ}, ϱ_{τ} = min(1, γ_{clip}/(‖Γ_{τ}‖ + 10^{−6})), one norm over every parameter of (ψ, ω).',
      code: 'joint_train.py:train_joint (torch.nn.utils.clip_grad_norm_)',
      a: 'Shared: the clip threshold is the training configuration’s, the same in all three arms.'
    };
    // update: joint_train.py:train_joint, AdamW over [p for p in model.parameters() if p.requires_grad].
    return {
      g: 'The encoder’s and the flow’s weights both take one small step, and the next training step begins.',
      s: by(a, { A5: 'The optimiser scales each weight’s step by the history of its own signal. The step counter advances, and with it the ramp of the agreement loss.',
                 _: 'The optimiser scales each weight’s step by the history of its own signal, so it reads the shape of the signal more than its size.' }),
      e: 'ϖ_{τ} = (1 − η γ_{wd}) ϖ_{τ−1} − η u_{τ}, u_{τ} = μ̄^{(1)}_{τ} / (√μ̄^{(2)}_{τ} + ε_{adam}) elementwise; ϖ the requires_grad part of (ψ, ω).',
      code: 'joint_train.py:train_joint (torch.optim.AdamW)',
      a: 'Shared: learning rate, betas and weight decay are the same settings in all three arms, so the arms differ only in their objective.'
    };
  }
  // The "what differs" strip: [row label, guided cells, expert cells] (the code statements above).
  var STRIP = [
    ['Loss', ['the prediction loss', 'plus grouping by condition', 'plus agreement between wells'],
             ['(1/B_{sim}) Σ ℓ_{i}', '+ λ_{dsn} ℓ_{DSN}', '+ λ_{rep} r_{rep}(t) mean ℓ_{rep}']],
    ['Reads', ['simulations', 'simulations and labelled recordings', 'simulations and pairs of wells'],
              ['𝓑_{sim}', '𝓑_{sim}, (X^{real}_{met}, y^{real}_{met})', '𝓑_{sim}, 𝓑_{rep}']],
    ['The flow learns from', ['the prediction loss', 'the prediction loss', 'the prediction loss'],
                             ['∇_{ω}: ℓ_{i}', '∇_{ω}: ℓ_{i}', '∇_{ω}: ℓ_{i}']],
    ['The encoder learns from', ['the prediction loss', 'prediction and grouping', 'prediction and agreement'],
                                ['∇_{ψ}: ℓ_{i}', '∇_{ψ}: ℓ_{i}, ℓ_{DSN}', '∇_{ψ}: ℓ_{i}, ℓ_{rep}']],
    ['Stopped gradients', ['none', 'none needed', 'on the flow and on the uncertainty'],
                          ['none', 'none (ℓ_{DSN} reads z only)', 'ω and C̄']],
    ['Extra settings', ['none', 'weight, loss type, mining, margin', 'weight, warm-up, draws'],
                       ['none', 'λ_{dsn}, loss type, mining, margin', 'λ_{rep}, t_{warm}, S_{mc}']]
  ];
  return { PH: PH, TERMS: TERMS, PARAMS: PARAMS, SHARED: SHARED, STEPPARAMS: STEPPARAMS, SYNVAL: SYNVAL, SYN_SEARCHED: SYN_SEARCHED, SYNFACTS: SYNFACTS, phase: phase, STRIP: STRIP };
}
if (typeof module !== 'undefined') module.exports = armsStory;
