// The tours of the Arms frame (wave 2, D-202), built from the narration (arms_story.js) so the tours and the frame
// cannot disagree.  gen_tours.js writes tours/arms.tours.json and tours/arms.md from this.  Arm names are @A1@ tokens.
// Synthetic facts (SYNTH) are read from hpc/pipeline/projects/synth/synth.json and the code that builds the banks:
//   pipeline/stages/synthetic.py:build_of (rows of each bank), joint/stage1/build_latent_bank.py:main (theta per donor,
//   classes per donor, ids donor / well), joint/stage1/latent_gap.py (the gap modes), joint/stage2/joint_batches.py:
//   enumerate_donor_pairs (972 pairs per cohort, run on the cohort's id layout), joint/stage4/npe_tune_joint.py:
//   build_argv (the trials pass no --b-met, --b-rep or grad_clip: the runner's 32 and 4 and TrainConfig's 5.0 hold).
function armsTours(ST) {
  function L(g, s, e, a) { return { guided: g, standard: s, expert: e, author: a }; }
  function same(t) { return L(t, t, t, t); }
  var SYN = {
    A1: 'In the synthetic data the simulated bank holds 40,000 windows from 20,000 parameter sets; @A1@ reads only these.',
    A2: 'In the synthetic data the labelled batch comes from one cohort of 324 windows: 32 are requested, so 10 of each of the 3 conditions are drawn.',
    A5: 'In the synthetic data the cohort of 324 windows has 972 replicate pairs, 36 for each of its 27 donors; a step draws 4 of them.'
  };
  function phaseText(arm, k) {
    var C = ST.phase(ST.PH[k].id, arm), syn = k === 0 ? ' ' + SYN[arm] : '';
    return L(C.g + syn, C.g + syn + ' ' + C.s, C.g + syn + ' ' + C.s + ' In formulas: ' + C.e + ' Code: ' + C.code,
             C.g + syn + ' ' + C.s + ' In formulas: ' + C.e + ' Code: ' + C.code + ' ' + C.a);
  }
  function armTour(arm) {
    var steps = [{ target: 'arms', title: 'Set up @' + arm + '@ on the synthetic data', action: 'start' + arm, expect: 'start' + arm,
      text: L('This tour plays one training step of @' + arm + '@ on the synthetic tutorial data, one part at a time. Press "Do it for me" to choose the arm and the data.',
              'This tour plays one training step of @' + arm + '@ on the synthetic tutorial data. "Do it for me" chooses the arm, the data source and the start of the step; then each tour step opens one of the eight parts.',
              'Sets the arm, the data source "synthetic" and t = 0. Each following step jumps to the end of one of the eight parts of joint_train.py:train_joint’s loop body.',
              'Sets the arm, the synthetic data source and t = 0. The eight parts are the loop body of joint_train.py:train_joint; what each part fixes in a shared model is said at its end.') }];
    ST.PH.forEach(function (p, k) { steps.push({ target: 'steps', title: (k + 1) + '. ' + p.title, action: 'ph' + k, expect: 'ph' + k, text: phaseText(arm, k) }); });
    steps.push({ target: 'strip', title: 'Compare with the other arms', text: L(
      'The table below sums up how @' + arm + '@ differs from the other two arms.',
      'The table below sums up how @' + arm + '@ differs from the other two arms: what it reads, which losses it adds and where their learning signals go.',
      'The table’s rows are the loss, the batches read, the gradients on ω and on ψ, the stopped gradients and the extra settings.',
      'The table’s rows are the loss, the batches read, the gradients on ω and on ψ, the stopped gradients and the extra settings; everything else is shared by the arms.') });
    return { id: 'arm_' + arm, title: 'One training step of @' + arm + '@', about: 'The eight parts of one step of @' + arm + '@ (' + { A1: 'the NPE term alone', A2: 'with the metric term', A5: 'with the replicate term' }[arm] + '), on the synthetic data.', minutes: 4, steps: steps };
  }
  var tours = [
    { id: 'start', title: 'Start here: the data and the arms', about: 'What the synthetic tutorial data are, how to choose an arm, where the drawing and the explanations are.', minutes: 3, steps: [
      { target: 'src', title: 'Use the synthetic tutorial data', action: 'useSynth', expect: 'isSynth', text: L(
        'Choose the synthetic tutorial data. They were made by the project’s own generator, so the true parameters of every window are known, and the pipeline was tested on them.',
        'Choose the synthetic tutorial data. A generator made a simulated bank over the whole parameter box and two cohorts that stand in for recordings, one without and one with a simulation gap. Their true parameters are recorded, so the results can be checked against them.',
        'The synthetic project: a simulated bank of 40,000 windows (20,000 θ on the box, 2 wells × 1 window), two cohorts of 3 conditions × 9 donors × 2 wells × 6 windows, at gap severity 0 and 0.3, θ recorded and withheld from training.',
        'The synthetic project: a simulated bank of 40,000 windows and two cohorts of 324 windows at gap severity 0 and 0.3; θ is drawn per donor, shared by its two wells, recorded and withheld. The values the frame shows come from that configuration where it fixes them.') },
      { target: 'inspector', title: 'What the synthetic data hold', text: L(
        'The inspector now lists what the synthetic data contain: the simulated bank, the two cohorts and how they differ.',
        'The inspector lists the synthetic data: what a donor, a well, a condition and a replicate pair are there, and which searches read which cohort.',
        'A donor is one θ; its two wells draw independent connectivity; the condition label is the donor’s class; a replicate pair is two rows of one donor in two different wells.',
        'A donor is one θ; its two wells draw independent connectivity; the condition label is the donor’s class; a replicate pair is two rows of one donor in two different wells; the gap of the second cohort shifts the range of the two free axes and adds drift and contaminated windows.') },
      { target: 'arms', title: 'Choose an arm', action: 'armA2', expect: 'isA2', text: L(
        'An arm is one way of training the model. Choose @A2@, which adds a loss that groups recordings by condition.',
        'An arm is one training objective. @A1@ uses the prediction loss alone; @A2@ adds a loss on labelled recordings; @A5@ adds a loss on pairs of recordings. Choose @A2@.',
        'The arms differ only in the terms of L̂_{step}; choose @A2@ (λ_{dsn} ℓ_{DSN} added).',
        'The arms differ only in the terms of L̂_{step} and in the batches those terms read; choose @A2@.') },
      { target: 'stage', title: 'The drawing', text: L(
        'The drawing shows one training step: the data on the left, the encoder and the flow in the middle, the losses on the right. It is illustrative: nothing in it is computed from data.',
        'The drawing shows one training step: data on the left, the encoder and the flow in the middle, the losses on the right; forward signals in one colour, learning signals in another. It is illustrative.',
        'Routes follow the code’s data flow: what each term reads and which weights its gradient reaches. Shapes and timing are illustrative.',
        'Routes follow the code’s data flow: what each term reads and which weights its gradient reaches. Shapes and timing are illustrative.') },
      { target: 'tutorials', title: 'More tutorials', text: same('This button opens the list of tutorials at any time. Each one shows one part of the frame.') }
    ] },
    { id: 'playback', title: 'Play, pause, step, scrub and speed', about: 'The playback controls of the animation.', minutes: 2, steps: [
      { target: 'play', title: 'Play', action: 'play', expect: 'playing', text: L('Press Play to watch the step.', 'Press Play to watch the step from the start.', 'Play runs the animation’s clock.', 'Play runs the animation’s clock; it stops when the page is hidden.') },
      { target: 'play', title: 'Pause', action: 'pause', expect: 'paused', text: same('Press the same button again to pause.') },
      { target: 'next', title: 'Next step', action: 'next', expect: 'navNext', text: same('The arrow on the right jumps to the end of the next part of the step.') },
      { target: 'prev', title: 'Previous step', action: 'prev', expect: 'navPrev', text: same('The arrow on the left jumps back to the end of the previous part.') },
      { target: 'scrub', title: 'Scrub', action: 'scrubHalf', expect: 'navScrub', text: same('Drag the slider to move anywhere in the step.') },
      { target: 'speed', title: 'Speed', action: 'speed2', expect: 'speed2', text: same('Choose a speed. Try 2×.') },
      { target: 'steps', title: 'Jump to a part', action: 'chip5', expect: 'chip5', text: same('Each numbered button opens one part of the step. Open part 6, where the learning signals flow back.') },
      { target: 'restart', title: 'Restart', action: 'restart', expect: 'navRestart', text: same('Restart goes back to the beginning of the step.') }
    ] },
    armTour('A1'), armTour('A2'), armTour('A5'),
    { id: 'differs', title: 'What differs between the arms', about: 'The comparison table, in plain words and in formulas.', minutes: 2, steps: [
      { target: 'arms', title: 'Start from @A1@', action: 'startStrip', expect: 'startStrip', text: same('"Do it for me" chooses @A1@ on the synthetic data, in the Guided layer.') },
      { target: 'strip', title: 'Read the table', text: L(
        'Each column is an arm, each row one way the arms differ. The column of the chosen arm is shaded.',
        'Each column is an arm, each row one way the arms differ: the loss, what it reads, where the learning signals go, which are stopped, the extra settings.',
        'Rows: the loss, the batches, ∇_{ω}, ∇_{ψ}, the stopped gradients, the extra settings.',
        'Rows: the loss, the batches, ∇_{ω}, ∇_{ψ}, the stopped gradients, the extra settings. Everything not in a row is shared.') },
      { target: 'strip-heads', title: 'Choose an arm from the table', action: 'headA5', expect: 'isA5', text: same('A column head also chooses its arm. Choose @A5@.') },
      { target: 'layers', title: 'The table in formulas', action: 'layerExp', expect: 'layerExp', text: same('Switch to the Expert layer: the table then shows each row in formulas.') },
      { target: 'strip', title: 'Read it again', text: L('The rows now carry the symbols of the training loss.', 'The rows now carry the symbols of the training loss.',
        'For @A5@: + λ_{rep} r_{rep}(t) mean ℓ_{rep}; ∇_{ψ} from ℓ_{i} and ℓ_{rep}; ω and C̄ held fixed.', 'For @A5@: + λ_{rep} r_{rep}(t) mean ℓ_{rep}; ∇_{ψ} from ℓ_{i} and ℓ_{rep}; ω and C̄ held fixed.') }
    ] },
    { id: 'layers', title: 'Layers of detail', about: 'The four layers and what each adds to the captions and the explanations.', minutes: 2, steps: [
      { target: 'layers', title: 'Start from Guided', action: 'startLayers', expect: 'startLayers', text: same('"Do it for me" sets the Guided layer, the plainest, so each of the next steps adds one layer of detail.') },
      { target: 'layers', title: 'Standard', action: 'layerStd', expect: 'layerStd', text: same('Choose Standard: each caption adds what interacts and what changes.') },
      { target: 'caption', title: 'The caption grows', text: same('The caption now has a second part. The explanations in the inspector grow the same way.') },
      { target: 'layers', title: 'Expert', action: 'layerExp', expect: 'layerExp', text: same('Choose Expert: the caption adds the formulas and the place in the code.') },
      { target: 'layers', title: 'Author', action: 'layerAuth', expect: 'layerAuth', text: same('Choose Author: the caption adds what the choice of arm fixes in a shared model.') },
      { target: 'layers', title: 'Back to Guided', action: 'layerGuided', expect: 'layerGuided', text: same('Choose Guided to return to plain sentences.') }
    ] },
    { id: 'explain', title: 'An explanation card and the settings a step uses', about: 'The inspector: the settings a part of the step uses, with their values, and their explanations.', minutes: 2, steps: [
      { target: 'arms', title: 'Set up @A2@', action: 'startExplain', expect: 'startExplain', text: same('"Do it for me" chooses @A2@ on the synthetic data, at the end of part 1, in the Standard layer.') },
      { target: 'list', title: 'A setting this part uses', action: 'selMetric', expect: 'selMetric', text: L(
        'The list shows the settings this part of the step uses, with their values in the synthetic data. Open the size of the labelled batch.',
        'The list shows the settings this part uses, with their values in the synthetic data: 32 labelled windows, 10 per condition. Open it.',
        'batch_size_metric: B_{met} = 32 requested; n_{c} = ⌊32/3⌋ = 10 per class with C = 3.', 'batch_size_metric: B_{met} = 32 requested; n_{c} = ⌊32/3⌋ = 10 per class with C = 3; the trials do not change it.') },
      { target: 'inspector', title: 'Its explanation', text: same('The card explains the setting at the chosen layer of detail.') },
      { target: 'steps', title: 'Go to the clip', action: 'ph6', expect: 'ph6', text: same('Open part 7, the clip.') },
      { target: 'list', title: 'The clip threshold', action: 'selClip', expect: 'selClip', text: same('The clip uses one setting: its threshold. Open it.') },
      { target: 'inspector', title: 'Read it', text: same('Its value is the training configuration’s default, which the synthetic searches do not change.') }
    ] },
    { id: 'look', title: 'Palettes and the way back', about: 'The four palettes and the link back to the model builder.', minutes: 1, steps: [
      { target: 'palettes', title: 'A light palette', action: 'palForest', expect: 'palForest', text: same('Choose the Forest palette.') },
      { target: 'palettes', title: 'Back to Rose', action: 'palRose', expect: 'palRose', text: same('Choose Rose again.') },
      { target: 'back', title: 'Back to the builder', text: same('This link leads back to the model builder, where the same model is drawn in three dimensions.') }
    ] }
  ];
  return { frame: 'Arms', data: 'The synthetic tutorial data: a simulated bank and two cohorts built by the project’s generator, whose true parameters are known.', tours: tours };
}
if (typeof module !== 'undefined') module.exports = armsTours;
