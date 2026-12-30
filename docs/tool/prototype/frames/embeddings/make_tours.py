"""Writes the Embeddings layout's tours (embeddings.tours.json, the format of shared/tour_rt.js), their copy in
frames/tours/ and their written tutorial (embeddings.md, copied there too) from one list, so that the page's steps match the tours' one to
one. With --page it writes the application's tours instead (sbitool/web/pages/src/embeddings/tours.json), which belong to
the page's own block. Usage: python3 make_tours.py [--page]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
DATA = ("The layout's own illustrative arrays (a seeded script makes them: 800 held-out simulations, two recordings: "
        "4 subregions with 10 windows each, and 3 with 6, one more discarded and one electrode left out in Processing; an embedding of 32 numbers); the synthetic project's embeddings exist only on the cluster.")


def S(target, title, g, s, e, action=None, expect=None, **where):
    """One step; `where` is the step's `open`: the view, and the preset or the parameter the target stands in."""
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': e}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    if where:
        st['open'] = where
    return st


SET = {'phase': 'settings'}


def res(preset):
    return {'phase': 'results', 'preset': preset}


TOURS = [
    {'id': 'read', 'title': 'Reading the map and the test', 'minutes': 4, 'about': 'run the two stages, read the map and the test, see a failing example',
     'steps': [
         S('view-switch', 'Two views', 'Settings is where a run is started. Results is for looking.', 'Settings holds every parameter and the runs; Results only shows. Nothing switches by itself.', 'The view is kept with your arrangement, never in the configuration.', **SET),
         S('stage-foot-load', 'Run the projections', 'The filled button is always the next thing to do.', 'It encodes the windows and projects them with the simulations, on this computer.', 'PCA, the contrast axes and t-SNE, with the variance or the trustworthiness each one keeps.', action='runLoad', expect='loaded', **SET),
         S('panel-map', 'The map', 'Each dot is one window of the recording; the shading is where the simulations fall.', 'The real windows on the density of the held-out simulations, projected on the chosen axes.', 'Its options hold the projection, the colour and another recording to draw beside this one.', **res('space')),
         S('dim-map-3', 'One, two or three dimensions', 'Choose 1D, 2D or 3D; in 3D, drag to turn the picture.', 'In 3D the simulated density lies on the floor and the windows above it.', 'Drag orbits, Alt+drag pans, the wheel zooms, Shift+drag selects.', **res('space')),
         S('status-map', 'How much the picture keeps', 'This icon says how far the map can be trusted.', 'Its popover gives the variance held in 1, 2 and 3 dimensions, or the trustworthiness for t-SNE.', 'A collapsed embedding flags it.', **res('space')),
         S('change-settings-cmp', 'On to the comparison', 'This leads to the settings of the second stage.', 'Each line of "Computed with" leads to the settings of its stage.', 'Its icon and time say when the stage ran and whether it is out of date.', **res('space')),
         S('stage-foot-cmp', 'Run the comparison', 'It asks whether the windows look like the simulations.', 'Four steps: the discrepancy test, the witness, the null-referenced map and the nearest simulations.', 'Each step keeps the values it ran with; a later change makes it out of date, never recomputes it silently.', action='runCmp', expect='compared', **SET),
         S('info-test', 'What the test says', 'The "i" of each panel holds its result and how to read it.', 'This result, what it is, how to read it and its sources.', 'Expert adds the estimator, the code and the keys.', **res('overview')),
         S('panel-witness', 'Where they differ', 'One colour: simulations crowd here and the recording does not. The other: the reverse.', 'The witness on a plane of its own; beside it, the same field against what simulations alone produce.', 'Read no plane alone whose status is flagged.', **res('witness')),
         S('view-example', 'A failing example', 'Choose "Displaced in bulk", then run both stages again in Settings.', 'The example switch shows each picture when the model does not fit; the results are out of date until both stages run again.', 'The recording as a whole lies away from the simulations: the test calls it discrepant.', action='bulk', expect='isBulk', **res('overview')),
     ]},
    {'id': 'time', 'title': 'Windows in time', 'minutes': 3, 'about': 'the path, the time navigator and the selection',
     'steps': [
         S('view-example', 'Outside the support', 'Choose "Outside the support".', 'In this example a stretch of one subregion lies where no simulation goes.', 'A few windows beyond the simulated support: the recording passes as a whole, which is weak evidence.', action='support', expect='isSupport', **res('overview')),
         S('stage-foot-load', 'Run the projections', 'The first stage places the windows among the simulations.', 'The first stage places the windows among the simulations.', 'The path joins them on the same projections.', action='runLoad', expect='loaded', **SET),
         S('stage-foot-cmp', 'Run the comparison', 'Then the second.', 'Then the second: its test says which windows, if any, are flagged.', 'The count of flagged windows is no verdict; the test says how many a calibrated check would flag.', action='runCmp', expect='compared', **SET),
         S('panel-path', 'The path in time', 'The windows of one subregion joined in time; the flagged ones are marked. Choose S3 in the view options.', 'The flagged ones are marked. The view options choose the subregion (here S3), or all of them, one line each. The strip under it is the whole recording; drag on it to choose a stretch.', 'The selection is the kit\'s: the map, the path and the strip share it.', action='showFlagged', expect='flaggedShown', **res('overview')),
         S('panel-map', 'The same windows on the map', 'Selected windows are ringed on the map too.', 'Shift+drag a rectangle on the map to select; their times show on the strip.', 'Selection works in every dimension.', action='selectRun', expect='selected', **res('overview')),
     ]},
    {'id': 'shell', 'title': 'Settings and configuration', 'minutes': 3, 'about': 'the recording, the parameters and where they are written',
     'steps': [
         S('subject-chooser', 'The recording', 'Choose the recording here: every picture follows it.', 'Each recording keeps its own results and its own time window; switching back finds them unchanged.', 'The map can draw another recording on the axes of this one, on PCA and Contrast.'),
         S('par-alpha', 'One setting', 'Type a value, press minus or plus, or take a suggested one. The i explains it.', 'A step opens on its settings; the i of each gives its default and its range.', 'And the configuration key it is written to.', phase='settings', param='alpha'),
         S('set-top', 'What differs', 'When a setting differs from its default, a count appears at the right.', 'The count lists the changes and resets them.', 'A changed setting makes the steps that use it out of date.', **SET),
         S('params-test', 'Computed with', 'In Results this button lists the values a picture was computed with.', 'Each value leads back to its setting.', 'A value changed since stands beside the one that was used.', **res('overview')),
         S('rail-config', 'Configuration', 'Everything chosen here is written to the project\'s configuration.', 'The embeddings section of the configuration file, read-only, with Copy.', 'The view, the sizes and the cameras are not in it.'),
         S('card-view', 'View', 'Which panels, the presets and the example.', 'Presets lay the panels out for a question.', 'Sizes and cameras belong to the arrangement, not the configuration.', **res('overview')),
     ]}]


PAGE = os.path.join(HERE, *['..'] * 5, 'sbitool', 'web', 'pages', 'src', 'embeddings', 'tours.json')


def page_tours():
    """The application's tours (C10 of blocks 98 to 102): without the steps on the example switch, which a page has not."""
    out = json.loads(json.dumps([dict(t, steps=[dict(s) for s in t['steps'] if s['target'] != 'view-example']) for t in TOURS]))
    for t in out:
        for s in t['steps']:
            if s.get('action') in ('selectRun', 'showFlagged'):
                del s['action'], s['expect']
            for k in s['text']:
                s['text'][k] = s['text'][k].replace('Choose S3 in', 'Choose the subregion in').replace(' (here S3)', '')
            if s['target'] == 'card-view':
                s['text']['guided'] = 'Which panels, and the presets.'
        if t['id'] == 'read':
            t['about'] = 'run the two stages, read the map and the test'
    return {'frame': 'Embeddings.dc.html', 'data': 'The open recording and the model file of the project.', 'tours': out}


COPY = os.path.join(HERE, '..', 'tours', 'embeddings.tours.json')


def main():
    if '--page' in sys.argv[1:]:
        json.dump(page_tours(), open(PAGE, 'w', encoding='ascii'), indent=1, ensure_ascii=True)
        print('written', PAGE)
        return
    for path in (HERE + 'embeddings.tours.json', COPY):
        json.dump({'frame': 'Embeddings.dc.html', 'data': DATA, 'tours': TOURS}, open(path, 'w', encoding='ascii'), indent=1, ensure_ascii=True)
    L = ['# The Embeddings layout: tutorial', '', 'The tutorials open from the Tutorials button of the rail. Each tour highlights one control at a time and waits for you; "Do it for me" performs the step.', '',
         '## What the layout is for', '', 'Once a recording has been processed into windows and passed through the trained model, the layout shows where the windows sit in the cloud of simulated windows the networks were trained on, how far each picture can be trusted, and a test that says whether the recording looks like the simulations. Every picture is conditional on the encoder named in the top bar.', '',
         '## The data', '', DATA, '']
    for t in TOURS:
        L += ['## ' + t['title'], '', '*' + t['about'] + ' (' + str(t['minutes']) + ' minutes, ' + str(len(t['steps'])) + ' steps)*', '']
        L += ['%d. **%s.** %s' % (i + 1, s['title'], s['text']['standard']) for i, s in enumerate(t['steps'])]
        L += ['', '**In more detail.** ' + ' '.join(s['text']['expert'] for s in t['steps']), '']
    for path in (HERE + 'embeddings.md', COPY.replace('.tours.json', '.md')):
        open(path, 'w', encoding='ascii').write('\n'.join(L))
    print('written', len(TOURS), 'tours,', sum(len(t['steps']) for t in TOURS), 'steps')


if __name__ == '__main__':
    main()
