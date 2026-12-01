"""Writes posteriors.tours.json (the Posteriors layout's tours, format of ../shared/tour_rt.js) and posteriors.md (the
written tutorial, one section per tour, the same steps). Usage: python3 make_tours.py. Pure ASCII, LF only."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
DATA = ('The frame\'s illustrative data: a posterior over 23 parameters drawn from a model made up for this page, an '
        'ensemble of 5 networks, 44 windows of a 30-s recording; the synthetic project has no counterpart for a recording '
        'processed into windows with a misspecified twin, so the tours use these data, labelled.')


def st(target, title, g, s, e, action=None, expect=None):
    o = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': e}}
    if action:
        o['action'] = action
    if expect:
        o['expect'] = expect
    return o


TOURS = [
    {'id': 'read', 'title': 'Reading the posteriors', 'minutes': 4,
     'about': 'run the inference, read the check first, then the marginals and the windows; see a misspecified example',
     'steps': [
         st('centre', 'Start', 'The page shows what the model says about one recording. Nothing is run yet: every panel says so.',
            'The page starts on the verdict preset: the misspecification check, the marginals and the windows. The data are illustrative, as the top bar says.',
            'The data are illustrative: 23 parameters on the 0 to 1 scale, 5 networks, 44 windows. Every number drawn is computed in the page from its draws.'),
         st('infer-run', 'Run the inference', 'Press Run. The model is asked about every window of the span.',
            'Run draws the posterior of each window, checks each window against the simulations, and pools the windows.',
            'Run samples n_post draws per window, n_post / 5 from each network seeded with seed + k, then the gate and the summaries.', 'run', 'ran'),
         st('panel-misspec', 'The check comes first', 'Read this first: if the recording looks unlike the simulations, the posteriors below may be wrong.',
            'The bars are the gate\'s statistic on simulated windows; the crosses under them are this recording\'s windows. The line under it compares the share flagged with what a calibrated gate flags.',
            'p = (1 + #{T_null >= T}) / (1 + N_null); a window is flagged when p < 0.05. The band is the central 95 % of Beta(k, N_null + 1 - k), k the gate\'s critical count.'),
         st('info-misspec', 'Where it comes from', 'The i of a panel says why it is there and where the method comes from.',
            'Each panel\'s i names its reason, its source in the literature and whether it is computed here, loaded or not available yet.',
            'At the author layer the i also names the keys of the session\'s results that the panel reads.', 'info', 'info'),
         st('panel-marginals', 'The marginals', 'Each row is one parameter over its whole prior range: narrow means the data constrain it. Click a row to see it larger.',
            'Rows are ordered by contraction, one minus the posterior\'s variance over the prior\'s; the bar is the 90 % interval, the tick the median.',
            'The pooled posterior is the mixture over the windows: their draws pooled, each window weighing the same; its width does not shrink with the number of windows.', 'focusRow', 'focused'),
         st('panel-windows', 'The windows along the recording', 'Each mark is one window: its median and its interval, for the parameter chosen under the plot. The pooled posterior stands on the right.',
            'The four subregions differ by form and colour; a flagged window is drawn hollow with a cross. Click a window to see its trace, its posterior and its gate p.',
            'The bands behind the marks are the windows of the extraction, as in the Processing layout.'),
         st('timenav', 'Zoom on part of the recording', 'The strip under the plot is the whole recording; the outlined part is what the plot shows. Drag it, or let the tour do it.',
            'Drag the window to move it, an edge to resize it, the empty strip to draw a new one; the wheel zooms, a double click shows everything.',
            'With the keyboard: the arrows move it, Shift and the arrows resize it, Home and End go to the ends. It is never shorter than one window.', 'zoomView', 'zoomed'),
         st('example-switch', 'A misspecified example', 'Switch to the misspecified example to see how the panels look when the recording is unlike the simulations.',
            'In this example a stretch of three subregions cannot be produced by the simulator: the gate flags it.',
            'The flagged windows\' posteriors are shifted and too narrow, and the networks disagree there: the pooled posterior inherits both.', 'mis', 'mis'),
         st('flagmark-marginals', 'Every panel carries the mark', 'With the recording flagged, every posterior panel says so in its head.',
            'The mark stays as long as the share flagged is above the band of a calibrated gate.',
            'Read what the panels show as a description of the draws, not as an estimate you can trust.'),
         st('example-switch', 'Back to the well-specified example', 'Switch back: the check passes and the marks go.',
            'A few windows are flagged by chance, as a calibrated gate does.', 'Three of 44 here, inside the band.', 'well', 'well')]},
    {'id': 'menu', 'title': 'The Inference card and the route', 'minutes': 4,
     'about': 'set the span, the draws and the seed; run here or prepare a job for the HPC and load its results',
     'steps': [
         st('rmenu-infer', 'The Inference card', 'Everything that sets a run is here: the span, the draws, the seed and Run.',
            'The card\'s head also says where the run goes: this computer or the HPC.', 'Batch rows and the command appear from the expert layer.'),
         st('span-nav', 'The span', 'The strip is the whole recording. Drag to choose the part whose windows are used.',
            'Only whole windows inside the span are used; the line under the strip counts them.', 'The span is at least one window long.', 'span', 'span'),
         st('link-processing', 'The recording', 'The recording itself, its spikes and its windows are in the Processing layout.',
            'Open it to change the preprocessing; the windows here are the ones it cuts.', 'The same windows\' marks are drawn on both layouts.'),
         st('draws', 'Draws per window', 'More draws give smoother pictures and take longer.',
            'The draws are shared out among the five networks.', 'n_post must be a multiple of the number of networks.', 'draws', 'draws'),
         st('seed', 'The seed', 'The seed fixes the random draws: the same seed gives the same pictures.',
            'Another seed gives other draws of the same posteriors.', 'Network k draws from seed + k.'),
         st('infer-run', 'Run', 'Run with the new settings.', 'The panels redraw when the run is done.', 'Until you run again, the card says that the settings changed.', 'run', 'ran'),
         st('progress', 'Its progress', 'While it runs, the card shows the four stages and the time left.',
            'The standard layer adds the counts of windows and of window-network pairs.', 'The expert layer adds the log.'),
         st('route-open', 'Where it runs', 'This opens the Run panel: where the run goes, what it performs and with which settings.',
            'On this computer the run starts at once; on the HPC the page writes the job.', 'One command performs the four steps together.', 'routeOpen', 'routeOpen'),
         st('run-panel', 'The HPC', 'Choose the HPC: the page shows the job to copy.',
            'The job holds the two command lines and the job\'s settings, those of the front page\'s Run step.', 'The page submits nothing.', 'hpc', 'hpc'),
         st('run-job', 'The job', 'Copy it, submit it on the cluster, then come back.', 'It names the file it would be written to.',
            'The span is applied when the results are loaded: the command infers on every window.'),
         st('load-results', 'Load the results', 'When the job is done, load its results: the panels say they come from the cluster.',
            'Every panel computed from the draws then reads "loaded from the cluster\'s results".', 'Nothing else changes in the pictures.', 'load', 'loaded'),
         st('route-open', 'Back to this computer', 'Choose this computer again.', 'The card\'s head follows.', 'So does the Run button.', 'local', 'local'),
         st('rmenu-view', 'The View card', 'The example, the coordinates and the arrangement.', 'The marginal in focus can be chosen here too.', 'The presets differ by layer.', 'viewCard'),
         st('coordinates', 'Coordinates', 'This model\'s file declares no ranges for its parameters, so they are shown from 0 to 1.',
            'With ranges declared, physical units could be chosen here.', 'The choice changes the display only, never the inference.'),
         st('rmenu-strip', 'Collapse the menu', 'The menu folds into a strip of icons to give the panels more room.', 'Each icon opens its card again.', 'Each card also folds to its heading.', 'collapse', 'collapsed'),
         st('rmenu-infer', 'Open it again', 'Open the menu again.', 'Its cards are as you left them.', 'The state is kept.', 'expand', 'expanded')]},
    {'id': 'layers', 'title': 'Layers, structure and arrangement', 'minutes': 5,
     'about': 'what the standard and expert layers add: pairs, the correlation matrix, stiff and sloppy directions, members, local calibration; the arrangement',
     'steps': [
         st('infer-run', 'Run first', 'Run the inference so that the panels have something to show.', 'The run is the same in every layer.', 'Only what is shown changes with the layer.', 'run', 'ran'),
         st('settings-open', 'The settings', 'The layer, the explanations, the motion and the palette are in this menu.', 'Escape, a click outside or the gear close it.', 'Every item is reachable by keyboard.', 'settings', 'settings'),
         st('settings-menu', 'Standard', 'Choose Standard: every main panel becomes available.', 'The bar shows the layer\'s name.', 'Guided keeps the verdict and the two main pictures.', 'standard', 'standard'),
         st('view-presets', 'The structure', 'The Structure preset shows how the parameters depend on one another.', 'Four panels: correlations, conditionals, pairs, stiff and sloppy directions.', 'Each is the standard form of its picture.', 'structure', 'structure'),
         st('panel-corr', 'The correlation matrix', 'Blue and orange cells are parameters that move against or with each other; dark cells, neither.',
            'Pearson\'s r of the pooled draws, on a diverging ramp centred at zero.', 'The diagonal is left empty: r = 1 says nothing.'),
         st('more-corr', 'Order the matrix', 'Its options order the rows and columns.', 'Clustered puts parameters that correlate next to each other.', 'The angular order of the eigenvectors.', 'more', 'more'),
         st('corr-aoe', 'Clustered', 'Choose Clustered.', 'Blocks of related parameters appear along the diagonal.', 'The angle of each parameter in the plane of the two leading eigenvectors of the matrix.', 'corrAoe', 'corrAoe'),
         st('panel-pairs', 'Pairs', 'The 2-D marginals of a few parameters, with their correlation above.', 'Choose the parameters in its options.', 'Shown on a sequential ramp, with its bar.'),
         st('panel-cond', 'Not available yet', 'Some pictures need what the tool does not compute yet; the panel says what.',
            'The conditional distributions need the flow\'s density on a grid.', 'Broad marginals can hide parameters that are tuned together: only the conditionals show it.'),
         st('panel-sloppy', 'Stiff and sloppy directions', 'Some combinations of parameters are fixed by the data, others are free.',
            'Left: the variance along each direction, on a log axis, with the prior\'s; right: the stiffest and the sloppiest direction over the parameters.',
            'Eigenvalues and eigenvectors of the pooled draws\' covariance, in the networks\' coordinates.'),
         st('expand-sloppy', 'Expand', 'Any panel can take the whole page.', 'Escape or the same button go back.', 'Its options stay.', 'zoom', 'zoom'),
         st('expand-sloppy', 'Back', 'Back to the panels.', 'The arrangement is as before.', 'Nothing is recomputed.', 'unzoom', 'unzoom'),
         st('layer-name', 'Expert', 'Choose Expert: the networks one by one and the local calibration appear.', 'Also batch rows and the command.', 'And the log of a run.', 'expert', 'expert'),
         st('view-presets', 'Checks', 'The Checks preset puts the misspecification check beside the local calibration and the predictive check.', 'The predictive check needs the simulator on the cluster.', 'The local calibration is experimental.', 'checks', 'checks'),
         st('panel-local', 'Local calibration', 'Whether the posterior is calibrated near this recording.', 'Coverage against credibility level, with the band of a calibrated posterior.', 'Below the band: too narrow here; above: too broad.'),
         st('panel-ppc', 'The predictive check', 'Simulating from the posterior and comparing with the recording would be the strongest check.', 'It needs the simulator, which runs on the cluster.', 'A passed check is not proof.'),
         st('view-presets', 'The networks', 'The Along the recording preset shows the windows and the five networks.', 'Each network\'s interval per parameter, the ensemble below.', 'Disagreement is honest extra width.', 'recording', 'recording'),
         st('panel-members', 'Ensemble members', 'Five networks, five forms: where they disagree, trust the result less.', 'The spread column compares their medians with the ensemble\'s interval.', 'Above one half, it is marked.'),
         st('batch', 'Batch rows', 'The model\'s own value: it is shown, not set.', 'Another split of the windows would change the draws.', 'Not the distribution they come from.'),
         st('command', 'The command', 'The same run from a terminal.', 'Copy it with its button.', 'It uses the model\'s batch rows, as the page does.'),
         st('rail-arrange', 'The arrangement', 'Choose where each panel goes.', 'Pick a slot in the miniature, then a panel; wide panels go only in wide slots.', 'My arrangement keeps your last one.', 'arrange', 'arrange'),
         st('page-arrange', 'Presets and slots', 'The presets of this layer, the twelve arrangements and the list of panels.', 'Reset returns to the default.', 'The saved form appears at the expert layer.'),
         st('rail-arrange', 'Close the page', 'Close the page to give the panels their room.', 'The rail\'s button closes it too.', 'So does Escape.', 'closePage', 'closed'),
         st('tutorials', 'More tours', 'The tours are listed here.', 'Each covers part of the page.', 'Together they cover all of it.')]}]


def main():
    doc = {'frame': 'Posteriors.dc.html', 'data': DATA, 'tours': TOURS}
    with open(HERE + 'posteriors.tours.json', 'w') as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=True)
        fh.write('\n')
    L = ['# The Posteriors layout: a tutorial', '',
         'The layout shows what a model says about one recording: the misspecification check first, then the posterior of',
         'its parameters (marginals, pairs, correlations, stiff and sloppy directions), the windows along the recording, the',
         'networks one by one and the local calibration. It is opened from the front page\'s Results step.', '',
         'The data in this frame are illustrative data, generated by the frame\'s own script (`post_data.py`, seeded): a',
         'posterior over 23 parameters on the 0 to 1 scale, 5 networks, 44 windows of a 30-s recording, with a',
         'well-specified and a misspecified example. The synthetic project has no counterpart for this page, so the tours',
         'use these data.', '',
         'What each layer shows: Guided the verdict of the check, the marginals and the windows; Standard adds the pairs,',
         'the correlation matrix, the stiff and sloppy directions, and the two checks not available yet (conditionals,',
         'posterior predictive); Expert adds the networks, the local calibration (experimental), batch rows, the command and',
         'the log of a run; Author adds the keys of every number.', '']
    for t in TOURS:
        L += ['## ' + t['title'], '', t['about'][0].upper() + t['about'][1:] + '.', '']
        for i, s in enumerate(t['steps']):
            L.append('%d. **%s.** %s %s' % (i + 1, s['title'], s['text']['guided'], s['text']['standard']))
        L += ['', 'In more detail: ' + ' '.join(s['text']['expert'] for s in t['steps']), '']
    with open(HERE + 'posteriors.md', 'w') as fh:
        fh.write('\n'.join(L))
    print('tours: %d, steps: %d' % (len(TOURS), sum(len(t['steps']) for t in TOURS)))


if __name__ == '__main__':
    main()
