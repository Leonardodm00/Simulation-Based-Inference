// node gen_tours.js : writes tours/arms.tours.json (the tours, format of shared/tour_rt.js) and tours/arms.md (the
// written tutorial) from arms_tours_src.js and the narration.  Run by gen_arms.py before the frame is generated.
const fs = require('fs');
const ST = require('./arms_story.js')(), T = require('./arms_tours_src.js')(ST);
const NJ = require('/home/claude/work/proto/shared/names.json');
const OUT = '/home/claude/work/proto/tours/';
fs.writeFileSync(OUT + 'arms.tours.json', JSON.stringify(T, null, 1) + '\n');
const { NAME, ascii } = require('./tours_ascii.js');
const DO = { useSynth: 'In the top bar, under "Data", choose "' + NJ.presets.synth + '".', armA2: 'Choose ' + NJ.arms.A2 + ' in the top bar.',
  play: 'Press Play.', pause: 'Press the same button (now Pause).', next: 'Press the right arrow.', prev: 'Press the left arrow.',
  scrubHalf: 'Drag the slider to the middle.', speed2: 'Choose 2x.', chip5: 'Press the step button numbered 6.', restart: 'Press Restart.',
  startA1: 'Choose ' + NJ.arms.A1 + ' and "' + NJ.presets.synth + '", then Restart.', startA2: 'Choose ' + NJ.arms.A2 + ' and "' + NJ.presets.synth + '", then Restart.',
  startA5: 'Choose ' + NJ.arms.A5 + ' and "' + NJ.presets.synth + '", then Restart.',
  startStrip: 'Choose ' + NJ.arms.A1 + ', "' + NJ.presets.synth + '" and the Guided layer.', headA5: 'Press the ' + NJ.arms.A5 + ' column head in the table.',
  startLayers: 'Choose Guided in the top bar.', layerStd: 'Choose Standard in the top bar.', layerExp: 'Choose Expert in the top bar.', layerAuth: 'Choose Author in the top bar.', layerGuided: 'Choose Guided in the top bar.',
  startExplain: 'Choose ' + NJ.arms.A2 + ', "' + NJ.presets.synth + '" and the Standard layer, then press the step button numbered 1.',
  selMetric: 'In the inspector\'s list, open the metric batch size.', selClip: 'In the inspector\'s list, open the clip threshold.',
  palForest: 'Press the Forest palette dot.', palRose: 'Press the Rose palette dot.' };
for (let k = 0; k < 8; k++) DO['ph' + k] = 'Press the step button numbered ' + (k + 1) + '.';
const WHERE = { src: 'the data chips in the top bar', inspector: 'the inspector on the right', arms: 'the arm chips in the top bar', stage: 'the drawing',
  tutorials: 'the Tutorials button', play: 'the Play button', next: 'the right arrow', prev: 'the left arrow', scrub: 'the slider', speed: 'the speed chips',
  steps: 'the numbered step buttons', restart: 'the Restart button', strip: 'the table "What differs"', 'strip-heads': 'the table\'s column heads',
  layers: 'the layer chips', caption: 'the caption under the drawing', list: 'the inspector\'s list', palettes: 'the palette dots', back: 'the link "Back to the builder"' };
let md = '# Training arms: a tutorial\n\n';
md += '## What this page is for\n\n' + ascii('The Arms page shows, as an animation, one training step of the joint model (an encoder that condenses a window of activity into a summary, and a flow that turns the summary into a distribution over the model\'s parameters) under each of the three training arms: ' +
  ['A1', 'A2', 'A5'].map(a => NJ.arms[a] + ' (' + NJ.arm_summary[a] + ')').join(', ') + '. It says what data enter, where each loss attaches, where its learning signal goes and where it is stopped. The drawing is illustrative: its routes follow the code, its shapes and timing are not computed from data.') + '\n\n';
md += '## The synthetic tutorial data\n\n' + ascii('The tutorials run on "' + NJ.presets.synth + '": the synthetic project the pipeline was tested on. The project\'s own generator built every window, so the true parameters of every window are known and recorded; that is why results on these data can be checked. ' +
  'The simulated bank holds 40,000 windows: 20,000 parameter sets drawn uniformly over the whole parameter box (10 parameters), each simulated in 2 wells with 1 window each. ' +
  'Two cohorts stand in for recordings: each has 3 conditions x 9 donors x 2 wells x 6 windows = 324 windows. A donor is one parameter set, shared by its two wells; each well draws its own connectivity. A window\'s condition label is its donor\'s condition. A replicate pair is two windows of one donor from two different wells: 36 per donor, 972 per cohort. ' +
  'The first cohort has no simulation gap; the second has a gap of severity 0.3: the range of the two free parameters is shifted, a slow drift is added, and some windows are contaminated. Their parameters are recorded but withheld from training. ' +
  'The search of ' + NJ.arms.A1 + ' trains on simulations only; the searches of ' + NJ.arms.A2 + ' and ' + NJ.arms.A5 + ' run once on each cohort. Where the synthetic project fixes a value the frame shows (the batch sizes, the classes, the pairs, the clip), the frame shows it under "' + NJ.presets.synth + '"; the values the searches choose are shown as "set by the search".') + '\n\n';
md += '## The tutorials\n\n' + ascii('Each tutorial below is also an interactive tour: press "Tutorials" in the top bar and choose it. A tour draws a ring round the control of each step, waits until you have done the step (or press "Do it for me"), and explains it at the layer of detail you chose.') + '\n\n';
T.tours.forEach((t, ti) => {
  md += '### ' + (ti + 1) + '. ' + ascii(t.title) + '\n\n' + ascii(t.about) + ' (' + t.minutes + ' min, ' + t.steps.length + ' steps)\n\n';
  t.steps.forEach((s, i) => {
    md += (i + 1) + '. **' + ascii(s.title) + '.** ' + (s.action ? ascii(DO[s.action]) + ' ' : 'Look at ' + ascii(WHERE[s.target]) + '. ') + ascii(s.text.standard) + '\n';
  });
  const detail = t.steps.map(s => s.text.expert).filter((x, i, a) => a.indexOf(x) === i && x !== t.steps[0].text.standard);
  md += '\nIn more detail: ' + ascii(t.id.indexOf('arm_') === 0 ? t.steps.slice(1, 9).map((s, k) => s.title + ': ' + ST.phase(ST.PH[k].id, t.id.slice(4)).e).join(' ')
    : detail.join(' ')) + '\n\n';
});
fs.writeFileSync(OUT + 'arms.md', md);
console.log('written', OUT + 'arms.tours.json', T.tours.length, 'tours,', T.tours.reduce((a, t) => a + t.steps.length, 0), 'steps;', OUT + 'arms.md', md.length, 'bytes');
