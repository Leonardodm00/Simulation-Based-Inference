"""Writes the Embeddings layout's tours (embeddings.tours.json, the format of shared/tour_rt.js), the application's
(sbitool/web/pages/src/embeddings/tours.json) and their written
tutorial (embeddings.md) from one list, so that the page's steps match the tours' one to one. Usage: python3 make_tours.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
DATA = ("The layout's own illustrative arrays (a seeded script makes them: 800 held-out simulations, two recordings of 4 "
        "subregions with 10 and 6 windows each, an embedding of 32 numbers); the synthetic project's embeddings exist only on the cluster.")


def S(target, title, g, s, e, action=None, expect=None):
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': e}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    return st


TOURS = [
    {'id': 'read', 'title': 'Reading the map and the test', 'minutes': 4, 'about': 'run the steps, read the map and the test, see a failing example',
     'steps': [
         S('card-run', 'The Run card', 'Everything this layout computes starts here.', 'The route, Run, the progress and the problems; the checklist opens from the steps\' count.', 'Five steps: embeddings and projections, discrepancy test, witness, null-referenced map, nearest simulations.'),
         S('run-go', 'Run', 'Run computes the checked steps.', 'Run computes every checked step on this computer, with the parameters as they stand.', 'Each step keeps the values it ran with; a later change makes it stale, never recomputes it silently.', action='runAll', expect='ran'),
         S('panel-map', 'The map', 'Each dot is one window of the recording; the shading is where the simulations fall. Another recording can be added from the view options.', 'The real windows on the density of the held-out simulations, projected on the chosen axes.', 'PCA, the contrast axes or t-SNE, in one, two or three dimensions.'),
         S('dim-map-3', 'One, two or three dimensions', 'Choose 1D, 2D or 3D; in 3D, drag to turn the picture.', 'In 3D the simulated density lies on the floor and the windows above it.', 'Drag orbits, Alt+drag pans, the wheel zooms, Shift+drag selects.'),
         S('status-map', 'How much the picture keeps', 'This icon says how far the map can be trusted.', 'Its popover gives the variance held in 1, 2 and 3 dimensions, or the trustworthiness for t-SNE.', 'A collapsed embedding flags it.'),
         S('info-test', 'What the test says', 'The "i" of each panel holds its result and how to read it.', 'This result, what it is, how to read it and its sources.', 'Expert adds the estimator, the code and the keys.'),
         S('view-example', 'A failing example', 'Choose "Displaced in bulk", then run again.', 'The example switch shows each picture when the model does not fit; the panels turn stale until the run is repeated.', 'The recording as a whole lies away from the simulations: the test calls it discrepant.', action='bulk', expect='isBulk'),
     ]},
    {'id': 'time', 'title': 'Windows in time', 'minutes': 3, 'about': 'the path, the time navigator and the selection',
     'steps': [
         S('view-presets', 'The overview', 'The "Overview" preset shows the test, the map and the path; choose it again here if you moved the panels.', 'Presets lay the panels out for a question.', 'Overview is the first preset of every layout.', action='overview'),
         S('view-example', 'Outside the support', 'Choose "Outside the support" and run.', 'A stretch of one subregion lies where no simulation goes. The panel says how many windows are flagged and how many a calibrated check would flag; the count is no verdict.', 'A few windows beyond the simulated support: the recording passes as a whole, which is weak evidence.', action='support', expect='isSupport'),
         S('panel-path', 'The path in time', 'The windows of one subregion joined in time; red ones are flagged.', 'The view options choose the subregion, or all of them, one line each. The strip under it is the whole recording; drag on it to choose a stretch.', 'The selection is the kit\'s: the map, the path and the strip share it.'),
         S('panel-map', 'The same windows on the map', 'Selected windows are ringed on the map too.', 'Shift+drag a rectangle on the map to select; their times show on the strip.', 'Selection works in every dimension.', action='selectRun', expect='selected'),
     ]},
    {'id': 'shell', 'title': 'Information, parameters, configuration', 'minutes': 3, 'about': 'the panels\' buttons, the parameters and where they are written',
     'steps': [
         S('subject-chooser', 'The recording', 'Choose the recording here: the test, the path, the witness and the neighbours follow it.', 'Each recording keeps its own results and its own time window; switching back finds them unchanged.', 'The map can draw another recording on the axes of this one, on PCA and Contrast.'),
         S('params-test', 'Parameters', 'The sliders icon holds the parameters of this picture.', 'Each row: the value, its default and the configuration key it is written to.', 'A change marks the panel stale until the next run.'),
         S('rail-config', 'Configuration', 'Everything chosen here is written to the project\'s configuration.', 'The embeddings section of the configuration file, read-only, with Copy.', 'The names of the parameters are placeholders until the model\'s own are read.'),
         S('card-view', 'View', 'Which panels, the presets and the example.', 'Presets lay the panels out for a question; Witness is offered from Expert up.', 'Sizes and cameras belong to the arrangement, not the configuration.'),
     ]}]


PAGE = os.path.join(HERE, *['..'] * 5, 'sbitool', 'web', 'pages', 'src', 'embeddings', 'tours.json')


def page_tours():
    """The application's tours (C10 of blocks 98 to 102): without the steps on the example switch, which a page has not."""
    out = json.loads(json.dumps([dict(t, steps=[dict(s) for s in t['steps'] if s['target'] != 'view-example']) for t in TOURS]))
    for t in out:
        for s in t['steps']:
            if s.get('action') == 'selectRun':
                del s['action'], s['expect']
            if s['target'] == 'card-view':
                s['text']['guided'] = 'Which panels, and the presets.'
        if t['id'] == 'read':
            t['about'] = 'run the steps, read the map and the test'
    return {'frame': 'Embeddings.dc.html', 'data': 'The open recording and the model file of the project.', 'tours': out}


def main():
    json.dump({'frame': 'Embeddings.dc.html', 'data': DATA, 'tours': TOURS}, open(HERE + 'embeddings.tours.json', 'w', encoding='ascii'), indent=1, ensure_ascii=True)
    json.dump(page_tours(), open(PAGE, 'w', encoding='ascii'), indent=1, ensure_ascii=True)
    L = ['# The Embeddings layout: tutorial', '', 'The tutorials open from the Tutorials button of the rail. Each tour highlights one control at a time and waits for you; "Do it for me" performs the step.', '',
         '## What the layout is for', '', 'Once a recording has been processed into windows and passed through the trained model, the layout shows where the windows sit in the cloud of simulated windows the networks were trained on, how far each picture can be trusted, and a test that says whether the recording looks like the simulations. Every picture is conditional on the encoder named in the top bar.', '',
         '## The data', '', DATA, '']
    for t in TOURS:
        L += ['## ' + t['title'], '', '*' + t['about'] + ' (' + str(t['minutes']) + ' minutes, ' + str(len(t['steps'])) + ' steps)*', '']
        L += ['%d. **%s.** %s' % (i + 1, s['title'], s['text']['standard']) for i, s in enumerate(t['steps'])]
        L += ['', '**In more detail.** ' + ' '.join(s['text']['expert'] for s in t['steps']), '']
    open(HERE + 'embeddings.md', 'w', encoding='ascii').write('\n'.join(L))
    print('written', len(TOURS), 'tours,', sum(len(t['steps']) for t in TOURS), 'steps')


if __name__ == '__main__':
    main()
