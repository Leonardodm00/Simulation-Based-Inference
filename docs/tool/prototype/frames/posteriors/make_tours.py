"""Writes posteriors.tours.json (the Posteriors layout's tours, format of ../shared/tour_rt.js, on the kit's targets),
posteriors.md (the written tutorial, one section per tour, the same steps) and, when the page's folder is there
(sbitool/web/pages/src/posteriors), its tours.json: the same tours without the steps on the frame's two examples. Usage: python3 make_tours.py. ASCII only."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
PAGE = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'sbitool', 'web', 'pages', 'src', 'posteriors'))
DATA = ('The frame\'s illustrative data: posteriors over the 23 parameters of a placeholder model of known form, an '
        'ensemble of 5 networks, 44 windows of a 30-s recording. The synthetic project has no counterpart for a processed '
        'recording with a misspecified twin.')


def st(target, title, text, action=None, expect=None, open_=None):
    o = {'target': target, 'title': title, 'text': text}
    if open_:
        o['open'] = open_   # U13: the state that shows the target (a page, the Run panel, an expanded panel)
    if action:
        o['action'] = action
    if expect:
        o['expect'] = expect
    return o


TOURS = [
    {'id': 'read', 'title': 'Reading the posteriors', 'minutes': 4, 'about': 'run, read the check first, choose the node, then the marginals and the windows; see a misspecified example',
     'steps': [
         st('card-run', 'The Run card', 'Everything this layout computes starts here: where it runs, Run, the progress and any problem.'),
         st('run-go', 'Run', 'Run performs the checked steps on this computer: those of the recording (its windows, their draws, the check, the summaries, the local calibration), then those of the node (its best vector, its draws, their structure, the conditionals).', 'runLocal', 'ran'),
         st('panel-misspec', 'The check comes first', 'The bars are the gate\'s statistic on simulated windows; the dots under them are this recording\'s windows. Read it before any posterior.'),
         st('info-misspec', 'What it says', 'The i opens the reading of this result, what the check is, how to read it, and its sources.', 'infoMisspec'),
         st('card-node', 'The node', 'The posterior is asked of a group of windows: one window, a region, the well, or a level of your own. All its windows are taken together, as recordings of one parameter set.', 'closePop'),
         st('panel-marginals', 'The marginals', 'The posterior of the node: each row is one parameter over its prior range, ordered by contraction. Click rows to select parameters.'),
         st('panel-marginals', 'The mixture, for comparison', 'The view options also show the mixture over the windows: where the windows put their mass one by one. It does not narrow as windows are added.', 'mixture'),
         st('panel-windows', 'The windows along the recording', 'Each window\'s median and interval for one parameter; the navigator under it chooses the time shown. A selected window can become the node with the button on the card Node.', 'selectWin', 'selWin'),
         st('panel-window1', 'One window', 'The selected window: its IFR as the networks read it, its posterior and, in its status, its gate p.', 'nodeAgain'),
         st('view-example', 'A misspecified example', 'Switch the example: a stretch of the recording is unlike the simulations. The panels become stale until you run again.', 'mis', 'mis'),
         st('run-go', 'Run again', 'Run with the misspecified example.', 'runLocal', 'ran'),
         st('status-misspec', 'The flag', 'The check is flagged: its icon opens the reason. Every posterior panel carries the same mark.', 'flagStatus'),
         st('view-example', 'Back to the well-specified example', 'Switch back.', 'well', 'well')]},
    {'id': 'run', 'title': 'The run, its parameters and the HPC', 'minutes': 4, 'about': 'choose the steps, ask how long one takes, set their parameters, prepare the job for the HPC',
     'steps': [
         st('run-open', 'What the run performs', 'The Run panel lists the steps; choose those to perform. A step that another needs is checked with it.', 'runPanel'),
         st('run-steps', 'The checklist', 'Three groups: the steps of the recording, those of the node chosen on its card, and the checks. The posterior predictive check is not available yet: it needs the simulator of recordings.', open_={'rp': True}),
         st('step-line-sample', 'How long it takes', 'The steps that evaluate the node\'s density can be timed first: Estimate gives the time on this computer. Nothing is started by it.', open_={'rp': True}),
         st('route-hpc', 'The HPC', 'Choose the HPC: the panel shows the job to copy, and Load results for when it is done.', 'hpc', 'hpc'),
         st('route-local', 'Back to this computer', 'Choose this computer again.', 'local', 'local'),
         st('params-cond', 'A step\'s parameters', 'Each panel\'s sliders button shows the parameters of its computation, with their defaults and their configuration keys.', 'paramsCond', None, {'layer': 'standard', 'preset': 'conditional', 'rp': False}),
         st('rail-config', 'The configuration', 'The Configuration page shows the inference section of the project file as it stands.', 'config'),
         st('rail-config', 'Close the page', 'Close it again.', 'closePage')]},
    {'id': 'structure', 'title': 'Structure and conditionals of the node', 'minutes': 5, 'about': 'pairs, correlations, stiff and sloppy directions, conditional distributions, the ensemble',
     'steps': [
         st('settings-open', 'Standard', 'The standard layer shows every main panel.', 'standard', 'standard'),
         st('preset-structure', 'The structure', 'Pairs, the correlation matrix and the stiff and sloppy directions.', 'structure', None, {'layer': 'standard'}),
         st('panel-pairs', 'Pairs', 'Choose the parameters with the list button in its head: all, none, the most correlated n, or one by one. Click a cell to enlarge it.', None, None, {'layer': 'standard', 'preset': 'structure'}),
         st('panel-sloppy', 'Stiff and sloppy', 'Which combinations of parameters the data fix and which they leave free.', None, None, {'layer': 'standard', 'preset': 'structure'}),
         st('preset-conditional', 'The conditionals', 'The conditional distributions and correlations: what remains when the other parameters are fixed at one parameter set.', 'conditional', None, {'layer': 'standard'}),
         st('run-go', 'Run the conditionals', 'Run computes them if they are not yet done.', 'runLocal', 'cond'),
         st('panel-cond', 'Conditional distributions', 'On the diagonal the conditional over the marginal: the narrowing shows compensation. A cell left empty is narrower than the grid can show.', None, None, {'layer': 'standard', 'preset': 'conditional'}),
         st('panel-ccorr', 'Conditional correlations', 'Beside the marginal correlations, the average over draws of the conditional ones.', None, None, {'layer': 'standard', 'preset': 'conditional'}),
         st('settings-open', 'Expert', 'The expert layer adds the networks one by one and the local calibration.', 'expert', 'expert'),
         st('preset-ensemble', 'Ensemble and calibration', 'The networks by colour; the coverage near every window of this recording.', 'ensemble', None, {'layer': 'expert'}),
         st('preset-verdict', 'Back to the overview', 'The default arrangement.', 'verdict', None, {'layer': 'expert'})]}]


def write(path, frame, data, tours):
    with open(path, 'w') as fh:
        json.dump({'frame': frame, 'data': data, 'tours': tours}, fh, indent=1, ensure_ascii=True)
        fh.write('\n')


def page_tours():
    """The page has one recording's own results in place of the frame's two examples."""
    out = [dict(t, steps=[s for s in t['steps'] if s['title'] not in EXAMPLE]) for t in TOURS]
    out[0]['about'] = out[0]['about'].replace('; see a misspecified example', '')
    return out


EXAMPLE = ('A misspecified example', 'Run again', 'The flag', 'Back to the well-specified example')


def main():
    write(HERE + 'posteriors.tours.json', 'Posteriors', DATA, TOURS)
    if os.path.isdir(PAGE):
        write(os.path.join(PAGE, 'tours.json'), 'Posteriors', 'The open project\'s own recordings and model.', page_tours())
    L = ['# The Posteriors layout: a tutorial', '',
         'The layout shows what a model says about one recording processed into its IFR: the misspecification check',
         'first; the windows along the recording, one window, the ensemble\'s networks and the local calibration; and the',
         'posterior of a NODE, the group of windows chosen on its card (a window, a region, a well, a batch or a level of',
         'your own), taken as recordings of one parameter set: marginals, pairs, correlations, stiff and sloppy directions,',
         'conditional distributions and correlations. The posterior predictive check has its place and is not available yet.',
         'It is opened from the front page\'s Results step.', '',
         'The data in this frame are illustrative data, generated by the frame\'s own script (`post_data.py`, seeded):',
         'posteriors over the 23 parameters of a placeholder model (simulator-style names, with units and prior ranges), each',
         'window\'s of known form, so that the node\'s product and its conditionals have closed forms; 5 networks; 44 windows',
         'of a 30-s recording; a well-specified and a misspecified example.', '',
         'Layers: Guided shows the check, one window, the marginals and the windows; Standard adds the pairs, the',
         'correlation matrix, the conditional distributions and correlations, the stiff and sloppy directions and the',
         'predictive check\'s place; Expert adds the networks and the local calibration; Author adds the result keys in every',
         'information panel.', '']
    for t in TOURS:
        L += ['## ' + t['title'], '', t['about'][0].upper() + t['about'][1:] + '.', '']
        for i, s in enumerate(t['steps']):
            L.append('%d. **%s.** %s' % (i + 1, s['title'], s['text']))
        L.append('')
    with open(HERE + 'posteriors.md', 'w') as fh:
        fh.write('\n'.join(L))
    print('tours: %d, steps: %d' % (len(TOURS), sum(len(t['steps']) for t in TOURS)))


if __name__ == '__main__':
    main()
