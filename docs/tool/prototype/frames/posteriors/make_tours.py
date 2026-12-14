"""Writes posteriors.tours.json (the Posteriors layout's tours, format of ../shared/tour_rt.js, on the kit's targets) and
posteriors.md (the written tutorial, one section per tour, the same steps). Usage: python3 make_tours.py. ASCII only."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
DATA = ('The frame\'s illustrative data: a posterior over the 23 parameters of a placeholder model, drawn from a known '
        'mixture, an ensemble of 5 networks, 44 windows of a 30-s recording; illustrative simulations for the predictive '
        'check. The synthetic project has no counterpart for a processed recording with a misspecified twin.')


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
    {'id': 'read', 'title': 'Reading the posteriors', 'minutes': 4, 'about': 'run, read the check first, then the marginals and the windows; see a misspecified example',
     'steps': [
         st('card-run', 'The Run card', 'Everything this layout computes starts here: where it runs, Run, the progress and any problem.'),
         st('run-go', 'Run', 'Run performs the checked steps on this computer: the windows of the span, the draws, the gate, the summaries and the conditionals.', 'runLocal', 'ran'),
         st('panel-misspec', 'The check comes first', 'The bars are the gate\'s statistic on simulated windows; the dots under them are this recording\'s windows. Read it before any posterior.'),
         st('info-misspec', 'What it says', 'The i opens the reading of this result, what the check is, how to read it, and its sources.', 'infoMisspec'),
         st('panel-marginals', 'The marginals', 'Each row is one parameter over its prior range, ordered by contraction. Click rows to select parameters.', 'closePop'),
         st('panel-windows', 'The windows along the recording', 'Each window\'s median and interval for one parameter; the navigator under it chooses the time shown.', 'selectWin', 'selWin'),
         st('panel-window1', 'One window', 'The selected window: its IFR as the networks read it, its posterior and, in its status, its gate p.'),
         st('view-example', 'A misspecified example', 'Switch the example: a stretch of the recording is unlike the simulations. The panels become stale until you run again.', 'mis', 'mis'),
         st('run-go', 'Run again', 'Run with the misspecified example.', 'runLocal', 'ran'),
         st('status-misspec', 'The flag', 'The check is flagged: its icon opens the reason. Every posterior panel carries the same mark.', 'flagStatus'),
         st('view-example', 'Back to the well-specified example', 'Switch back.', 'well', 'well')]},
    {'id': 'run', 'title': 'The run, its parameters and the HPC', 'minutes': 4, 'about': 'choose the steps, set their parameters, prepare the job for the HPC, load the predictive check',
     'steps': [
         st('run-open', 'What the run performs', 'The Run panel lists the steps; choose those to perform. A step that another needs is checked with it.', 'runPanel'),
         st('run-steps', 'The checklist', 'The posterior predictive check needs the simulator: it is a step of the HPC route only.', open_={'rp': True}),
         st('route-hpc', 'The HPC', 'Choose the HPC: the panel shows the job to copy and Load results.', 'hpc', 'hpc'),
         st('load-results', 'Load the results', 'When the job is done, load its results: the predictive check fills.', 'load', 'loaded', {'route': 'hpc', 'rp': True}),
         st('route-local', 'Back to this computer', 'Choose this computer again.', 'local', 'local'),
         st('params-cond', 'A step\'s parameters', 'Each panel\'s sliders button shows the parameters of its computation, with their defaults and their configuration keys.', 'paramsCond', None, {'layer': 'standard', 'preset': 'conditional', 'rp': False}),
         st('rail-config', 'The configuration', 'The Configuration page shows the inference section of the project file as it stands.', 'config'),
         st('rail-config', 'Close the page', 'Close it again.', 'closePage')]},
    {'id': 'structure', 'title': 'Structure, conditionals and the predictive check', 'minutes': 5, 'about': 'pairs, correlations, stiff and sloppy directions, conditional distributions, the ensemble',
     'steps': [
         st('settings-open', 'Standard', 'The standard layer shows every main panel.', 'standard', 'standard'),
         st('preset-structure', 'The structure', 'Pairs, the correlation matrix and the stiff and sloppy directions.', 'structure', None, {'layer': 'standard'}),
         st('panel-pairs', 'Pairs', 'Choose the parameters with the list button in its head: all, none, the most correlated n, or one by one. Click a cell to enlarge it.', None, None, {'layer': 'standard', 'preset': 'structure'}),
         st('panel-sloppy', 'Stiff and sloppy', 'Which combinations of parameters the data fix and which they leave free.', None, None, {'layer': 'standard', 'preset': 'structure'}),
         st('preset-conditional', 'The conditionals', 'The conditional distributions and correlations: what remains when the other parameters are fixed at a draw.', 'conditional', None, {'layer': 'standard'}),
         st('run-go', 'Run the conditionals', 'Run computes them if they are not yet done.', 'runLocal', 'cond'),
         st('panel-cond', 'Conditional distributions', 'On the diagonal the conditional over the marginal: the narrowing shows compensation.', None, None, {'layer': 'standard', 'preset': 'conditional'}),
         st('panel-ccorr', 'Conditional correlations', 'Beside the marginal correlations, the average over draws of the conditional ones.', None, None, {'layer': 'standard', 'preset': 'conditional'}),
         st('settings-open', 'Expert', 'The expert layer adds the networks one by one and the local calibration.', 'expert', 'expert'),
         st('preset-ensemble', 'Ensemble and calibration', 'The five networks by colour; the coverage near this recording.', 'ensemble', None, {'layer': 'expert'}),
         st('preset-verdict', 'Back to the overview', 'The default arrangement.', 'verdict', None, {'layer': 'expert'})]}]


def main():
    with open(HERE + 'posteriors.tours.json', 'w') as fh:
        json.dump({'frame': 'Posteriors', 'data': DATA, 'tours': TOURS}, fh, indent=1, ensure_ascii=True)
        fh.write('\n')
    L = ['# The Posteriors layout: a tutorial', '',
         'The layout shows what a model says about one recording processed into its IFR: the misspecification check',
         'first, then the posterior of the parameters (marginals, pairs, correlations, conditional distributions, stiff',
         'and sloppy directions), the windows along the recording, one window, the ensemble\'s networks, the posterior',
         'predictive check and the local calibration. It is opened from the front page\'s Results step.', '',
         'The data in this frame are illustrative data, generated by the frame\'s own script (`post_data.py`, seeded): a',
         'posterior over the 23 parameters of a placeholder model (simulator-style names, with units and prior ranges),',
         'drawn from a known Gaussian mixture so that its conditionals are exact; 5 networks; 44 windows of a 30-s',
         'recording; illustrative simulations for the predictive check; a well-specified and a misspecified example.', '',
         'Layers: Guided shows the check, one window, the marginals and the windows; Standard adds the pairs, the',
         'correlation matrix, the conditional distributions and correlations, the stiff and sloppy directions and the',
         'predictive check; Expert adds the networks and the local calibration; Author adds the result keys in every',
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
