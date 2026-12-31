"""Writes posteriors.tours.json (the Posteriors layout's tours, format of ../shared/tour_rt.js, on the kit's targets),
posteriors.md (the written tutorial, one section per tour, the same steps) and their copies in ../tours/. With --page also the
tours.json of the application's page (sbitool/web/pages/src/posteriors): the same tours without the steps on the frame's two
examples; not by itself, since the page's folder is built and tested apart. Usage: python3 make_tours.py [--page]. ASCII only."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
COPY = os.path.normpath(os.path.join(HERE, '..', 'tours'))
PAGE = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'sbitool', 'web', 'pages', 'src', 'posteriors'))
DATA = ('The frame\'s illustrative data: posteriors over the 23 parameters of a placeholder model of known form, an '
        'ensemble of 5 networks, 44 windows of a 30-s recording, in 4 of '
        '5 subregions (one is discarded in Processing). The synthetic project has no counterpart for a processed '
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


SET, REG = {'phase': 'settings'}, {'phase': 'results', 'preset': 'regions'}
OVER, EVAL = {'phase': 'results', 'preset': 'verdict'}, {'phase': 'results', 'preset': 'evaluation'}


def res(preset, layer='standard'):
    return {'phase': 'results', 'preset': preset, 'layer': layer}


TOURS = [
    {'id': 'first', 'title': 'From the windows to the node', 'minutes': 4, 'about': 'check the regions and the windows, evaluate them, then ask for the posterior of a node',
     'steps': [
         st('view-switch', 'Two views', 'Settings is where every parameter is chosen and a run is started. Results is for looking. Nothing switches by itself.', open_=SET),
         st('stage-head-win', 'Four stages', 'First the windows, then what each says, then a group of them together. The predictive check is not available yet.', open_=SET),
         st('stage-foot-win', 'Cut the windows', 'The filled button is always the next thing to do. This one runs no network.', 'runWin', 'win', SET),
         st('panel-subs', 'Check the subregions', 'The outline of an electrode says whether its subregion is fed to the networks. A subregion discarded in Processing is drawn faint.', open_=REG),
         st('panel-strip', 'Check the windows', 'The bands are the windows that will be used, between the two limits of the span.', open_=REG),
         st('change-settings-eval', 'Go on', 'When they are right, go on to the evaluation.', open_=REG),
         st('stage-foot-eval', 'Evaluate', 'It checks the windows, then draws the posterior of each.', 'runEval', 'eval', SET),
         st('panel-misspec', 'The check comes first', 'The bars are the statistic of simulated windows, the dots under them this recording\'s windows. Read it before any posterior.', open_=EVAL),
         st('panel-windows', 'The windows along the recording', 'Each window\'s median and interval for one parameter. Click a window to see it alone.', 'selectWin', 'selWin', EVAL),
         st('stage-foot-node', 'The node', 'A node is a group of windows taken as recordings of one parameter set. One can be asked for, or several of a level.', 'runNode', 'node', SET),
         st('panel-corr', 'Its structure', 'Which parameters move together in the posterior of the node.', open_=res('structure', 'guided')),
         st('card-node', 'Which node is shown', 'When several nodes are chosen, Show picks one of them or their average. It changes the pictures only.', open_=OVER),
         st('many-card-node-nodes', 'Other nodes', 'The nodes of the level: tick one or several of a level, windows, regions, wells, or a level of your own. Each keeps its own results.', open_=dict(SET, param='node_exclude_flagged'))]},
    {'id': 'regions', 'title': 'Leave a subregion out', 'minutes': 2, 'about': 'choose what the posterior is drawn from',
     'steps': [
         st('stage-foot-win', 'The windows first', 'There is something to choose from once the windows are cut.', 'runWin', 'win', SET),
         st('panel-subs', 'Choose a subregion', 'Click one of its electrodes, or its strip beside.', 'pickRegion', 'region', REG),
         st('tool-subs-leave-out', 'Leave it out', 'Only the posterior changes. Processing and Embeddings keep the subregion.', open_=REG),
         st('tool-strip-span', 'Choose the time', 'Move the navigator to a stretch, then make it the span.', open_=REG),
         st('par-left_out_here', 'Where it is written', 'The subregions left out are a setting of this recording. The windows have to be cut again to use it.', open_={'phase': 'settings', 'param': 'left_out_here'})]},
    {'id': 'read', 'title': 'A misspecified recording', 'minutes': 2, 'about': 'see what the check says when the simulator cannot produce the recording',
     'steps': [
         st('view-example', 'A misspecified example', 'Switch the example: a stretch of the recording is unlike the simulations. The results are out of date until you run again.', 'mis', 'mis', OVER),
         st('stage-foot-win', 'Run again', 'Cut the windows of this example.', 'runWin', 'ranMisWin', SET),
         st('stage-foot-eval', 'Evaluate again', 'Then check and draw them.', 'runEval', 'ranMis', SET),
         st('status-misspec', 'The flag', 'The check is flagged: its icon opens the reason. Every posterior panel carries the same mark.', 'flagStatus', None, EVAL),
         st('view-example', 'Back to the well-specified example', 'Switch back.', 'well', 'well', OVER)]},
    {'id': 'run', 'title': 'The settings and the cluster', 'minutes': 3, 'about': 'change a setting, ask how long a step takes, prepare the job for the cluster',
     'steps': [
         st('par-n_post', 'One setting', 'A step opens on its settings. Type a value, press minus or plus, or take a suggested one. The i explains it.', open_={'phase': 'settings', 'param': 'n_post'}),
         st('stage-steps-node', 'How long it takes', 'The list of steps offers an estimate for those that evaluate the density of the node. Nothing is started by it.', open_=SET),
         st('stage-foot-node', 'The cluster', 'With the cluster chosen, the button writes the job; its results are loaded when it is done.', open_={'phase': 'settings', 'route': 'hpc'}),
         st('params-cond', 'Computed with', 'In Results this button lists the values a picture was computed with. Each leads back to its setting.', open_=dict(res('conditional'), route='local')),
         st('rail-config', 'The configuration', 'Every setting is written to the inference section of the project file, shown here as it stands.')]},
    {'id': 'structure', 'title': 'Structure and conditionals of the node', 'minutes': 4, 'about': 'pairs, correlations, stiff and sloppy directions, conditional distributions, the ensemble',
     'steps': [
         st('panel-pairs', 'Pairs', 'Choose the parameters with the list button in its head: all, none, the most correlated n, or one by one. Click a cell to enlarge it.', open_=res('structure')),
         st('panel-sloppy', 'Stiff and sloppy', 'Which combinations of parameters the data fix and which they leave free.', open_=res('structure')),
         st('panel-marginals', 'The marginals', 'The posterior of the node, one row for each parameter. The view options also show the mixture over its windows, which does not narrow as windows are added.', open_=res('verdict')),
         st('panel-cond', 'Conditional distributions', 'What remains when the other parameters are fixed at one draw. A cell left empty is narrower than the grid can show.', open_=res('conditional')),
         st('panel-ccorr', 'Conditional correlations', 'Beside the marginal correlations, the average over draws of the conditional ones.', open_=res('conditional')),
         st('panel-members', 'The networks', 'The networks by colour: where they agree, and where they do not.', open_=res('ensemble', 'expert')),
         st('panel-local', 'Local calibration', 'The coverage near every window of this recording.', open_=res('ensemble', 'expert'))]}]


def write(path, frame, data, tours):
    with open(path, 'w') as fh:
        json.dump({'frame': frame, 'data': data, 'tours': tours}, fh, indent=1, ensure_ascii=True)
        fh.write('\n')


def page_tours():
    """The page has one recording's own results in place of the frame's two examples."""
    out = [dict(t, steps=[s for s in t['steps'] if s['title'] not in EXAMPLE]) for t in TOURS]
    return [t for t in out if t['id'] != 'read']


EXAMPLE = ()   # the tour 'read' is of the frame's two examples alone: the page does without it


def main():
    for d in (HERE, COPY):
        write(os.path.join(d, 'posteriors.tours.json'), 'Posteriors', DATA, TOURS)
    if '--page' in sys.argv[1:]:
        write(os.path.join(PAGE, 'tours.json'), 'Posteriors', 'The open project\'s own recordings and model.', page_tours())
    L = ['# The Posteriors layout: a tutorial', '',
         'The layout shows what a model says about one recording processed into its IFR, in two views: Settings, where every',
         'parameter is chosen and a run is started, and Results. It has four stages: the regions and the windows fed to the',
         'networks; their evaluation, the misspecification check first; the posterior of a NODE, the group of windows chosen',
         'in its step (a window, a region, a well, a batch or a level of your own), taken as recordings of one parameter set;',
         'the posterior predictive check, which has its place and is not available yet.', '',
         'The data in this frame are illustrative data, generated by the frame\'s own script (`post_data.py`, seeded):',
         'posteriors over the 23 parameters of a placeholder model (simulator-style names, with units and prior ranges), each',
         'window\'s of known form, so that the node\'s product and its conditionals have closed forms; 5 networks; 5 subregions,',
         'one of them discarded in Processing; 44 windows of a 30-s recording; a well-specified and a misspecified example.', '',
         'Layers: Guided shows the regions, the check, the local calibration, the windows, the marginals and the structure; Standard adds the',
         'conditional distributions and correlations; Expert adds the networks; Author adds the',
         'result keys in every information panel.', '']
    for t in TOURS:
        L += ['## ' + t['title'], '', t['about'][0].upper() + t['about'][1:] + '.', '']
        for i, s in enumerate(t['steps']):
            L.append('%d. **%s.** %s' % (i + 1, s['title'], s['text']))
        L.append('')
    for d in (HERE, COPY):
        with open(os.path.join(d, 'posteriors.md'), 'w') as fh:
            fh.write('\n'.join(L))
    print('tours: %d, steps: %d' % (len(TOURS), sum(len(t['steps']) for t in TOURS)))


if __name__ == '__main__':
    main()
