# Training arms: a tutorial

## What this page is for

The Arms page shows, as an animation, one training step of the joint model (an encoder that condenses a window of activity into a summary, and a flow that turns the summary into a distribution over the model's parameters) under each of the three training arms: A1 (the NPE term alone), A2 (plus the metric term on the recordings), A5 (plus the replicate term). It says what data enter, where each loss attaches, where its learning signal goes and where it is stopped. The drawing is illustrative: its routes follow the code, its shapes and timing are not computed from data.

## The synthetic tutorial data

The tutorials run on "Synthetic tutorial data": the synthetic project the pipeline was tested on. The project's own generator built every window, so the true parameters of every window are known and recorded; that is why results on these data can be checked. The simulated bank holds 40,000 windows: 20,000 parameter sets drawn uniformly over the whole parameter box (10 parameters), each simulated in 2 wells with 1 window each. Two cohorts stand in for recordings: each has 3 conditions x 9 donors x 2 wells x 6 windows = 324 windows. A donor is one parameter set, shared by its two wells; each well draws its own connectivity. A window's condition label is its donor's condition. A replicate pair is two windows of one donor from two different wells: 36 per donor, 972 per cohort. The first cohort has no simulation gap; the second has a gap of severity 0.3: the range of the two free parameters is shifted, a slow drift is added, and some windows are contaminated. Their parameters are recorded but withheld from training. The search of A1 trains on simulations only; the searches of A2 and A5 run once on each cohort. Where the synthetic project fixes a value the frame shows (the batch sizes, the classes, the pairs, the clip), the frame shows it under "Synthetic tutorial data"; the values the searches choose are shown as "set by the search".

## The tutorials

Each tutorial below is also an interactive tour: press "Tutorials" in the top bar and choose it. A tour draws a ring round the control of each step, waits until you have done the step (or press "Do it for me"), and explains it at the layer of detail you chose.

### 1. Start here: the data and the arms

What the synthetic tutorial data are, how to choose an arm, where the drawing and the explanations are. (3 min, 5 steps)

1. **Use the synthetic tutorial data.** In the top bar, under "Data", choose "Synthetic tutorial data". Choose the synthetic tutorial data. A generator made a simulated bank over the whole parameter box and two cohorts that stand in for recordings, one without and one with a simulation gap. Their true parameters are recorded, so the results can be checked against them.
2. **What the synthetic data hold.** Look at the inspector on the right. The inspector lists the synthetic data: what a donor, a well, a condition and a replicate pair are there, and which searches read which cohort.
3. **Choose an arm.** Choose A2 in the top bar. An arm is one training objective. A1 uses the prediction loss alone; A2 adds a loss on labelled recordings; A5 adds a loss on pairs of recordings. Choose A2.
4. **The drawing.** Look at the drawing. The drawing shows one training step: data on the left, the encoder and the flow in the middle, the losses on the right; forward signals in one colour, learning signals in another. It is illustrative.
5. **More tutorials.** Look at the Tutorials button. This button opens the list of tutorials at any time. Each one shows one part of the frame.

In more detail: The synthetic project: a simulated bank of 40,000 windows (20,000 theta on the box, 2 wells x 1 window), two cohorts of 3 conditions x 9 donors x 2 wells x 6 windows, at gap severity 0 and 0.3, theta recorded and withheld from training. A donor is one theta; its two wells draw independent connectivity; the condition label is the donor's class; a replicate pair is two rows of one donor in two different wells. The arms differ only in the terms of L^_step; choose A2 (lambda_dsn l_DSN added). Routes follow the code's data flow: what each term reads and which weights its gradient reaches. Shapes and timing are illustrative. This button opens the list of tutorials at any time. Each one shows one part of the frame.

### 2. Play, pause, step, scrub and speed

The playback controls of the animation. (2 min, 8 steps)

1. **Play.** Press Play. Press Play to watch the step from the start.
2. **Pause.** Press the same button (now Pause). Press the same button again to pause.
3. **Next step.** Press the right arrow. The arrow on the right jumps to the end of the next part of the step.
4. **Previous step.** Press the left arrow. The arrow on the left jumps back to the end of the previous part.
5. **Scrub.** Drag the slider to the middle. Drag the slider to move anywhere in the step.
6. **Speed.** Choose 2x. Choose a speed. Try 2x.
7. **Jump to a part.** Press the step button numbered 6. Each numbered button opens one part of the step. Open part 6, where the learning signals flow back.
8. **Restart.** Press Restart. Restart goes back to the beginning of the step.

In more detail: Play runs the animation's clock. Press the same button again to pause. The arrow on the right jumps to the end of the next part of the step. The arrow on the left jumps back to the end of the previous part. Drag the slider to move anywhere in the step. Choose a speed. Try 2x. Each numbered button opens one part of the step. Open part 6, where the learning signals flow back. Restart goes back to the beginning of the step.

### 3. One training step of A1

The eight parts of one step of A1 (the NPE term alone), on the synthetic data. (4 min, 10 steps)

1. **Set up A1 on the synthetic data.** Choose A1 and "Synthetic tutorial data", then Restart. This tour plays one training step of A1 on the synthetic tutorial data. "Do it for me" chooses the arm, the data source and the start of the step; then each tour step opens one of the eight parts.
2. **1. Draw the batches.** Press the step button numbered 1. The step starts by drawing a batch of simulated examples: each one pairs a set of model parameters with the activity the simulator produced from them. No recording is read in A1. In the synthetic data the simulated bank holds 40,000 windows from 20,000 parameter sets; A1 reads only these. Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. A1 reads one batch; the other two streams are empty.
3. **2. Encode.** Press the step button numbered 2. Every simulated window goes through the encoder, which condenses it into a short summary: a point on a sphere. The encoder normalises each window by itself and never uses statistics of the batch, so the batches meet only through the encoder's shared weights. What the summary looks like is what training changes.
4. **3. Through the flow.** Press the step button numbered 3. The flow reads each summary and predicts a distribution over the parameters; the step scores how plausible the true parameters are under it. The score depends on both networks: on the flow directly, and on the encoder through the summary.
5. **4. The loss terms.** Press the step button numbered 4. The step's loss is computed: the less plausible the true parameters look to the flow, the larger it is. The loss counts with weight one, averaged over the simulated batch.
6. **5. Add them up.** Press the step button numbered 5. The step has one loss, so the sum is that loss. A term whose weight is zero or whose batch is empty is simply not added. Early stopping later reads only the held-out prediction score, never this sum.
7. **6. Gradients flow back.** Press the step button numbered 6. Learning signals flow backwards from the loss and reach both the flow and the encoder. Both networks learn from the same loss: the encoder learns the summary the flow needs.
8. **7. Clip.** Press the step button numbered 7. If the combined signal is too strong it is scaled down as a whole, so no single step moves the weights too far. One scale factor for all weights together.
9. **8. Update the weights.** Press the step button numbered 8. The encoder's and the flow's weights both take one small step, and the next training step begins. The optimiser scales each weight's step by the history of its own signal, so it reads the shape of the signal more than its size.
10. **Compare with the other arms.** Look at the table "What differs". The table below sums up how A1 differs from the other two arms: what it reads, which losses it adds and where their learning signals go.

In more detail: 1. Draw the batches: B_sim: B_sim rows (theta_i, x_i) drawn i.i.d. from the simulated training split, the empirical p_sim. 2. Encode: z_i = h_psi(x_i) in S^E-1, one call for B_sim. 3. Through the flow: l_i = -log q_omega(theta_i | h_psi(x_i)), per row of B_sim. 4. The loss terms: (1/B_sim) sum_i in B_{sim} l_i, weight 1. 5. Add them up: L^_step = (1/B_sim) sum_i in B_{sim} l_i. 6. Gradients flow back: grad _omega L^_step = grad _omega((1/B_sim) sum l_i); grad _psi L^_step = grad _psi((1/B_sim) sum l_i). 7. Clip: Gamma~_tau = rho_tau Gamma_tau, rho_tau = min(1, gamma_clip/(||Gamma_tau|| + 10^-6)), one norm over every parameter of (psi, omega). 8. Update the weights: varpi_tau = (1 - eta gamma_wd) varpi_tau-1 - eta u_tau, u_tau = mubar^(1)_tau / (sqrtmubar^(2)_tau + eps_adam) elementwise; varpi the requires_grad part of (psi, omega).

### 4. One training step of A2

The eight parts of one step of A2 (with the metric term), on the synthetic data. (4 min, 10 steps)

1. **Set up A2 on the synthetic data.** Choose A2 and "Synthetic tutorial data", then Restart. This tour plays one training step of A2 on the synthetic tutorial data. "Do it for me" chooses the arm, the data source and the start of the step; then each tour step opens one of the eight parts.
2. **1. Draw the batches.** Press the step button numbered 1. The step draws a batch of simulated examples, each a set of model parameters with the activity simulated from it, and a batch of recorded windows balanced across the experimental conditions, each with its condition label. In the synthetic data the labelled batch comes from one cohort of 324 windows: 32 are requested, so 10 of each of the 3 conditions are drawn. Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. A2 reads two batches; the replicate stream is empty. Every condition contributes the same number of windows, whatever its share of the recordings.
3. **2. Encode.** Press the step button numbered 2. Every window, simulated or recorded, goes through the same encoder, which condenses it into a short summary: a point on a sphere. The encoder normalises each window by itself and never uses statistics of the batch, so the batches meet only through the encoder's shared weights. What the summary looks like is what training changes.
4. **3. Through the flow.** Press the step button numbered 3. The flow reads each simulated summary and scores how plausible the true parameters are. The labelled windows skip the flow: their summaries are compared with one another directly. The score of the simulated examples depends on both networks; the comparison of the labelled windows depends on the encoder alone.
5. **4. The loss terms.** Press the step button numbered 4. Two losses are computed. The first grows when the true parameters look implausible to the flow. The second grows when summaries of windows from the same condition are not closer together than summaries from different conditions. The first loss counts with weight one; the second is multiplied by its own weight. Which window pairs it compares is chosen inside the batch by the mining rule, and how far apart they must be by the margin.
6. **5. Add them up.** Press the step button numbered 5. The losses are added into one number for this step. A term whose weight is zero or whose batch is empty is simply not added. Early stopping later reads only the held-out prediction score, never this sum.
7. **6. Gradients flow back.** Press the step button numbered 6. Learning signals flow backwards. The prediction loss reaches both the flow and the encoder; the grouping loss reaches only the encoder, since it never passed through the flow. On the encoder the two signals add and may pull in different directions; once per epoch, outside the steps, the code measures how well they agree.
8. **7. Clip.** Press the step button numbered 7. If the combined signal is too strong it is scaled down as a whole, so no single step moves the weights too far. One scale factor for all weights together: a large extra term can shrink the prediction loss's step on the flow as well.
9. **8. Update the weights.** Press the step button numbered 8. The encoder's and the flow's weights both take one small step, and the next training step begins. The optimiser scales each weight's step by the history of its own signal, so it reads the shape of the signal more than its size.
10. **Compare with the other arms.** Look at the table "What differs". The table below sums up how A2 differs from the other two arms: what it reads, which losses it adds and where their learning signals go.

In more detail: 1. Draw the batches: B_sim: B_sim rows (theta_i, x_i) i.i.d. from p_sim; (X^real_met, y^real_met): n_c = max(1, floor(B_met/C)) real windows of each class c, uniform with replacement within the class. 2. Encode: z_i = h_psi(x_i) for B_sim, and h_psi(X^real_met) in a separate call; GroupNorm only, so z of a row depends on psi and that row alone. 3. Through the flow: l_i = -log q_omega(theta_i | h_psi(x_i)), per row of B_sim; the metric batch is not passed to q_omega. 4. The loss terms: (1/B_sim) sum_i in B_{sim} l_i, weight 1; lambda_dsn l_DSN(h_psi(X^real_met), y^real_met, T_mined), cosine distance on the sphere, T_mined the triplets the miner selects in the batch. 5. Add them up: L^_step = (1/B_sim) sum_i in B_{sim} l_i + lambda_dsn l_DSN. 6. Gradients flow back: grad _omega L^_step = grad _omega((1/B_sim) sum l_i); grad _psi L^_step = grad _psi((1/B_sim) sum l_i) + lambda_dsn grad _psi l_DSN; rho_grad, the cosine of the two psi-gradients, on one probe batch per epoch. 7. Clip: Gamma~_tau = rho_tau Gamma_tau, rho_tau = min(1, gamma_clip/(||Gamma_tau|| + 10^-6)), one norm over every parameter of (psi, omega). 8. Update the weights: varpi_tau = (1 - eta gamma_wd) varpi_tau-1 - eta u_tau, u_tau = mubar^(1)_tau / (sqrtmubar^(2)_tau + eps_adam) elementwise; varpi the requires_grad part of (psi, omega).

### 5. One training step of A5

The eight parts of one step of A5 (with the replicate term), on the synthetic data. (4 min, 10 steps)

1. **Set up A5 on the synthetic data.** Choose A5 and "Synthetic tutorial data", then Restart. This tour plays one training step of A5 on the synthetic tutorial data. "Do it for me" chooses the arm, the data source and the start of the step; then each tour step opens one of the eight parts.
2. **1. Draw the batches.** Press the step button numbered 1. The step draws a batch of simulated examples, each a set of model parameters with the activity simulated from it, and a few pairs of recorded windows: the two windows of a pair come from one donor recorded in two different wells. No label is read. In the synthetic data the cohort of 324 windows has 972 replicate pairs, 36 for each of its 27 donors; a step draws 4 of them. Each batch has its own random generator, so the size of one batch never changes which rows another batch draws. A5 reads two batches; the labelled stream is empty. A cohort with no donor recorded in two wells has no pair, and the run refuses to start.
3. **2. Encode.** Press the step button numbered 2. Every window, simulated or recorded, goes through the same encoder, which condenses it into a short summary: a point on a sphere. The encoder normalises each window by itself and never uses statistics of the batch, so the batches meet only through the encoder's shared weights. What the summary looks like is what training changes.
4. **3. Through the flow.** Press the step button numbered 3. The flow reads each simulated summary and scores how plausible the true parameters are. For each recorded window it also draws many plausible parameter sets, while its own weights are held still. The draws are reparameterised: they shift when the summary shifts, so the encoder can be taught through them. The flow's weights are switched off for learning during these draws only, and switched back on after.
5. **4. The loss terms.** Press the step button numbered 4. Two losses are computed. The first grows when the true parameters look implausible to the flow. The second compares the two wells of each pair: their predicted parameters should differ by about as much as their uncertainty allows, neither much more nor much less. The first loss counts with weight one; the second is multiplied by its weight and by a ramp that grows from zero to one over the warm-up share of training. The uncertainty it compares against is computed afresh in every step but is held fixed for learning.
6. **5. Add them up.** Press the step button numbered 5. The losses are added into one number for this step. A term whose weight is zero or whose batch is empty is simply not added. Early stopping later reads only the held-out prediction score, never this sum.
7. **6. Gradients flow back.** Press the step button numbered 6. Learning signals flow backwards. The prediction loss reaches both the flow and the encoder. The signal of the agreement loss passes back through the flow to the encoder, but is stopped before it can change the flow itself. What the barrier prevents: the flow could otherwise make the wells agree by ignoring the summary. With it, agreement can improve only by moving the summaries. The uncertainty is held fixed too, so the loss cannot be lowered by widening the posterior.
8. **7. Clip.** Press the step button numbered 7. If the combined signal is too strong it is scaled down as a whole, so no single step moves the weights too far. One scale factor for all weights together: a large extra term can shrink the prediction loss's step on the flow as well.
9. **8. Update the weights.** Press the step button numbered 8. The encoder's and the flow's weights both take one small step, and the next training step begins. The optimiser scales each weight's step by the history of its own signal. The step counter advances, and with it the ramp of the agreement loss.
10. **Compare with the other arms.** Look at the table "What differs". The table below sums up how A5 differs from the other two arms: what it reads, which losses it adds and where their learning signals go.

In more detail: 1. Draw the batches: B_sim: B_sim rows (theta_i, x_i) i.i.d. from p_sim; B_rep: min(B_rep, N_pair) distinct pairs (x_g, x_g'), two rows of one donor in two different wells. 2. Encode: z_i = h_psi(x_i) for B_sim; z_g = h_psi(x_g) and z_g' = h_psi(x_g') in separate calls; GroupNorm only, so z of a row depends on psi and that row alone. 3. Through the flow: l_i = -log q_omega(theta_i | h_psi(x_i)); theta^(s)_g ~ q_omega(. | z_g), s = 1, ..., S_mc, reparameterised, omega with requires_grad off; m^_g, C^_g the sample mean and covariance (ddof 1), the same for g'. 4. The loss terms: (1/B_sim) sum l_i, weight 1; Cbar = (C^_g + C^_g')/2, detached; T^_gg' = Delta^_gg'^T (2Cbar)^-1 Delta^_gg' - d_theta/S_mc, Delta^_gg' = m^_g - m^_g'; p^_eff = d_theta - tr(sum_0^-1 Cbar); l_rep = (log T^_gg' - log p^_eff)^2, both clamped below before the log; weight lambda_rep r_rep(t), r_rep(t) = min(1, t/t_warm), t = n_done/n_plan. 5. Add them up: L^_step = (1/B_sim) sum_i in B_{sim} l_i + lambda_rep r_rep(t) (1/|B_rep|) sum_(g, g') in B_{rep} l_rep. 6. Gradients flow back: grad _omega L^_step = grad _omega((1/B_sim) sum l_i); grad _psi L^_step = grad _psi((1/B_sim) sum l_i) + lambda_rep r_rep(t) grad _psi((1/|B_rep|) sum l_rep), taken with omega and Cbar held fixed. 7. Clip: Gamma~_tau = rho_tau Gamma_tau, rho_tau = min(1, gamma_clip/(||Gamma_tau|| + 10^-6)), one norm over every parameter of (psi, omega). 8. Update the weights: varpi_tau = (1 - eta gamma_wd) varpi_tau-1 - eta u_tau, u_tau = mubar^(1)_tau / (sqrtmubar^(2)_tau + eps_adam) elementwise; varpi the requires_grad part of (psi, omega).

### 6. What differs between the arms

The comparison table, in plain words and in formulas. (2 min, 5 steps)

1. **Start from A1.** Choose A1, "Synthetic tutorial data" and the Guided layer. "Do it for me" chooses A1 on the synthetic data, in the Guided layer.
2. **Read the table.** Look at the table "What differs". Each column is an arm, each row one way the arms differ: the loss, what it reads, where the learning signals go, which are stopped, the extra settings.
3. **Choose an arm from the table.** Press the A5 column head in the table. A column head also chooses its arm. Choose A5.
4. **The table in formulas.** Choose Expert in the top bar. Switch to the Expert layer: the table then shows each row in formulas.
5. **Read it again.** Look at the table "What differs". The rows now carry the symbols of the training loss.

In more detail: Rows: the loss, the batches, grad _omega, grad _psi, the stopped gradients, the extra settings. A column head also chooses its arm. Choose A5. Switch to the Expert layer: the table then shows each row in formulas. For A5: + lambda_rep r_rep(t) mean l_rep; grad _psi from l_i and l_rep; omega and Cbar held fixed.

### 7. Layers of detail

The four layers and what each adds to the captions and the explanations. (2 min, 6 steps)

1. **Start from Guided.** Choose Guided in the top bar. "Do it for me" sets the Guided layer, the plainest, so each of the next steps adds one layer of detail.
2. **Standard.** Choose Standard in the top bar. Choose Standard: each caption adds what interacts and what changes.
3. **The caption grows.** Look at the caption under the drawing. The caption now has a second part. The explanations in the inspector grow the same way.
4. **Expert.** Choose Expert in the top bar. Choose Expert: the caption adds the formulas and the place in the code.
5. **Author.** Choose Author in the top bar. Choose Author: the caption adds what the choice of arm fixes in a shared model.
6. **Back to Guided.** Choose Guided in the top bar. Choose Guided to return to plain sentences.

In more detail: Choose Standard: each caption adds what interacts and what changes. The caption now has a second part. The explanations in the inspector grow the same way. Choose Expert: the caption adds the formulas and the place in the code. Choose Author: the caption adds what the choice of arm fixes in a shared model. Choose Guided to return to plain sentences.

### 8. An explanation card and the settings a step uses

The inspector: the settings a part of the step uses, with their values, and their explanations. (2 min, 6 steps)

1. **Set up A2.** Choose A2, "Synthetic tutorial data" and the Standard layer, then press the step button numbered 1. "Do it for me" chooses A2 on the synthetic data, at the end of part 1, in the Standard layer.
2. **A setting this part uses.** In the inspector's list, open the metric batch size. The list shows the settings this part uses, with their values in the synthetic data: 32 labelled windows, 10 per condition. Open it.
3. **Its explanation.** Look at the inspector on the right. The card explains the setting at the chosen layer of detail.
4. **Go to the clip.** Press the step button numbered 7. Open part 7, the clip.
5. **The clip threshold.** In the inspector's list, open the clip threshold. The clip uses one setting: its threshold. Open it.
6. **Read it.** Look at the inspector on the right. Its value is the training configuration's default, which the synthetic searches do not change.

In more detail: batch_size_metric: B_met = 32 requested; n_c = floor(32/3) = 10 per class with C = 3. The card explains the setting at the chosen layer of detail. Open part 7, the clip. The clip uses one setting: its threshold. Open it. Its value is the training configuration's default, which the synthetic searches do not change.

### 9. Palettes and the way back

The four palettes and the link back to the model builder. (1 min, 3 steps)

1. **A light palette.** Press the Forest palette dot. Choose the Forest palette.
2. **Back to Rose.** Press the Rose palette dot. Choose Rose again.
3. **Back to the builder.** Look at the link "Back to the builder". This link leads back to the model builder, where the same model is drawn in three dimensions.

In more detail: Choose Rose again. This link leads back to the model builder, where the same model is drawn in three dimensions.

