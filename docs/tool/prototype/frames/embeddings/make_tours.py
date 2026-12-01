"""Writes the Embeddings layout's tours (embeddings.tours.json, the format of shared/tour_rt.js) and its written
tutorial (embeddings.md), one from the other, so that the page's steps match the tours' one to one.
Usage: python3 make_tours.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
DATA = ("The layout's own illustrative arrays (a seeded script makes them: 800 held-out simulations, two recordings of 40 and 24 "
        "windows, an embedding of 32 numbers). The synthetic project's embeddings exist only on the cluster, so the tutorial "
        "uses these arrays; their four examples show a good fit and three ways a fit fails.")


def S(target, title, g, s, e, a=None, action=None, expect=None):
    st = {'target': target, 'title': title, 'text': {'guided': g, 'standard': s, 'expert': e, 'author': a or e}}
    if action:
        st['action'] = action
    if expect:
        st['expect'] = expect
    return st


TOURS = [
    {'id': 'read', 'title': 'Reading the map', 'minutes': 4, 'about': 'the map, its fidelity, the test and its verdict, an example that fails',
     'steps': [
         S('centre', 'Start', 'The tour shows the Guided layer: the map and the test. Press "Do it for me" or choose Guided in Settings.',
           'The tour starts in the Guided layer, where the layout shows its two main pictures: the map and the discrepancy test.',
           'Guided shows the map with its fidelity and the test with its verdict; the other layers add panels.',
           action='setGuided', expect='isGuided'),
         S('panel-map', 'The map', 'Each mark is one window of the recording. The shaded cloud is where the simulations the networks learned from fall.',
           'The recording\'s windows (marks) on the cloud of held-out simulated windows (shaded by density), both passed through the same encoder and projected on a plane.',
           'Real embeddings and the held-out simulated embeddings of the same encoder, projected on a plane of the pooled cloud; the simulations as a Gaussian kernel density in one sequential ramp.'),
         S('fid-map', 'Its fidelity', 'This number says how much of the picture the flat map keeps. Less than all: some differences are hidden.',
           'The share of the variance the plane holds. The rest lies in directions the map cannot show.',
           'var_frac of the pooled cloud for a linear plane; trustworthiness at k = 10 for t-SNE. It reports where the points are, not whether a difference is visible.',
           'var_frac of the pooled cloud (npe_misspec._project_2d); trustworthiness from sklearn.manifold.trustworthiness at k = 10.'),
         S('verdict-map', 'How far to trust it', 'This line, worked out from the number above, says what the map can and cannot be used for.',
           'The line under the head is computed from the fidelity: what may be read on this map and what may not.',
           'Rules: at least 70 % "most of the spread", 40 to 70 % "part", below 40 % "little"; t-SNE: 0.9 trustworthiness; a collapsed embedding (effective rank below 2) overrides them.'),
         S('map-proj', 'Another plane', 'Choose the contrast plane: its first axis points from the recordings to the simulations.',
           'The contrast plane puts the difference of the two means on its first axis, so a shift shows by construction.',
           'Contrast: a1 = normalised difference of the arm means, a2 = leading direction of the pooled cloud orthogonal to it. Expect a lower var_frac than PCA.',
           action='projContrast', expect='isContrast'),
         S('panel-test', 'The test', 'The grey bars are how far simulations are from other simulations. The black line is this recording.',
           'The null distribution (one simulated window against the reference simulations, repeated) and the recording\'s statistic; the ticks under the axis are its windows.',
           'Squared MMD, biased, summed Gaussian kernels at 0.25 to 4 times the median distance; the null from the disjoint simulated pool; p = (#null >= t + 1) / (B + 1); medians over the windows.'),
         S('verdict-test', 'Its verdict', 'This line says whether the recording looks like the simulations.',
           'The verdict is computed from the p-value and from the count of flagged windows against what chance allows.',
           'p_group < 0.05: a displacement in bulk; otherwise more flagged windows than the binomial 95 % quantile: a support failure; else consistent.'),
         S('view-example', 'A failing example', 'Choose "Displaced in bulk": every window has moved away from the simulations.',
           'The example switch shows how each picture looks when the model does not fit: here every window is displaced.',
           'Mode 1 of the witness guide: the whole real arm displaced from the simulated bulk.',
           action='exBulk', expect='isBulk'),
         S('status-test', 'The verdict, always in view', 'The status bar repeats the test\'s verdict. Click it for the test\'s information.',
           'The status bar keeps the recording, the example and the verdict in view.',
           'The status bar\'s verdict is the open recording\'s.'),
         S('info-map', 'Why a panel is there', 'Press "i" on a panel: why it is shown and where the idea comes from.',
           'Each panel\'s "i" gives why it is shown, its source, and how it is computed.',
           'The "i" adds the code that computes it at the expert layer, the arrays and keys at the author layer.',
           action='infoMap', expect='infoMap'),
         S('encoder', 'Conditional on the encoder', 'Every picture here depends on the trained encoder named in the top bar.',
           'Every embedding figure is conditional on the encoder that produced it: the top bar names the model file and the member shown.',
           'One member\'s encoder of the ensemble of five; another member gives another space.'),
     ]},
    {'id': 'where', 'title': 'Where the difference lies', 'minutes': 5, 'about': 'a support failure, the windows in time, selecting on the map, the pair plots',
     'steps': [
         S('centre', 'Start', 'The tour moves to the Standard layer, where every main panel is shown.',
           'The Standard layer adds the pair plots, the effective rank, the path in time and the neighbours.',
           'Standard: all main panels, preset Overview.', action='setStandard', expect='isStandard'),
         S('view-example', 'Outside the support', 'Choose "Outside the support": a stretch of the recording leaves the simulations.',
           'In this example most windows fit, but a stretch of them lies where no simulation goes.',
           'Mode 2: the bulks overlap and a few real windows sit outside the simulated support.',
           action='exSupport', expect='isSupport'),
         S('panel-test', 'Passes, yet windows are flagged', 'The recording as a whole passes, but some windows are flagged (long red ticks).',
           'The median p-value passes, while more windows are flagged than chance allows: the verdict calls it a support failure.',
           'The group-level test (median over windows) has little power against a few outlying windows; the count of flags against the binomial quantile catches them.'),
         S('panel-path', 'The windows in time', 'Each window\'s position on the map, along the recording. Red marks on the strip below are flagged windows.',
           'The two coordinates of each window on the map\'s plane against time; the strip below spans the whole recording.',
           'The strip\'s profile is each window\'s statistic; its shades the extraction\'s windows; red ticks the flagged ones.'),
         S('timenav', 'Choose a time range', 'Drag on the strip to choose a stretch of the recording; its windows light up on the map.',
           'Drag the window, its edges, or draw a new one; the wheel zooms; a double-click returns to the whole recording.',
           'Keyboard: arrows move the window by one window, Shift with arrows resizes it, Home and End go to the ends.',
           action='navSome', expect='navSet'),
         S('panel-map', 'The chosen windows on the map', 'The chosen windows keep their colour and a ring; the others fade.',
           'The selection is one for the layout: the map, the path and the test\'s ticks show it.',
           'The selection is kept per example and plane.'),
         S('cv-map', 'Select on the map', 'Drag a rectangle on the map around some windows: their times are marked on the strip.',
           'A rectangle on the map selects windows; their times are shaded on the navigator.',
           'Click a window to choose it for the neighbours; Escape clears the selection.',
           action='rectSome', expect='rectSet'),
         S('map-arrays', 'Which windows are shown', 'Show or hide the second recording\'s windows.',
           'The open recording is always shown; another recording\'s windows can be added to compare cultures.',
           'The planes are computed once on the pooled cloud of every recording, so hiding one does not move the others.'),
         S('view-presets', 'The pair plots', 'Choose the "Structure" arrangement: the pair plots beside the effective rank.',
           'Presets lay the panels out for a question; "Structure" puts the pair plots beside the effective rank.',
           'The presets are this layout\'s own.', action='presetStructure', expect='hasPairs'),
         S('panel-pairs', 'Four directions, pair by pair', 'Each small square is another flat view. A window outside the dots in any square is unusual.',
           'The four leading directions pair by pair, simulations as dots, windows as marks; the diagonal compares the two densities.',
           'A corner plot of the four leading principal directions of the pooled cloud.'),
         S('map-color', 'Colour by flag', 'Colour the windows by whether the test flagged them.',
           'Windows can be coloured by time, culture, condition or flag; the shape always tells the recordings apart.',
           'Flagged: own p < 0.05 against the null of single simulated windows.',
           action='colorFlag', expect='isFlag'),
     ]},
    {'id': 'trust', 'title': 'Can the picture be believed', 'minutes': 5, 'about': 't-SNE, the witness and its null, a collapsed embedding, the effective rank, the neighbours',
     'steps': [
         S('centre', 'Start', 'The tour moves to the Expert layer.', 'The Expert layer adds the witness, the null-referenced map and t-SNE.',
           'Expert: the witness and its null map, t-SNE, the per-bandwidth scope.', action='setExpert', expect='isExpert'),
         S('map-proj', 't-SNE', 'Choose t-SNE: a map that bends space to keep neighbours together.',
           't-SNE is non-linear: it keeps neighbourhoods and loses distances; it was computed offline and stored.',
           'Perplexity 30, PCA initialisation, seed fixed; no inverse map, so no witness on it.', action='projTsne', expect='isTsne'),
         S('fid-map', 'Its fidelity', 'For t-SNE the number is how many of a window\'s neighbours on the map are true neighbours.',
           'Trustworthiness at k = 10: 1 when every map neighbour is a true neighbour.',
           'sklearn.manifold.trustworthiness on the pooled cloud and its layout.'),
         S('map-proj', 'Back to a linear plane', 'Return to the PCA plane.', 'The witness needs a linear plane: choose PCA.', 'A linear plane has an exact lift back into the embedding.',
           action='projPca', expect='isPca'),
         S('view-presets', 'The witness', 'Choose the "Witness" arrangement.', 'The witness shows where on the plane the two clouds disagree.',
           'g = mean kernel to the reference simulations minus mean kernel to the windows, on the lifted plane.', action='presetWitness', expect='hasWitness'),
         S('panel-witness', 'Simulation-dense and real-dense', 'One colour where simulations crowd and the recording does not; the other colour where the recording is and simulations are not.',
           'Positive: simulation-dense; negative: real-dense; the line is zero. The head gives the slice fidelity, the verdict whether the plane may be read.',
           'A slice, not a marginal: the discarded coordinates are held at the pooled mean. Faithful iff rho >= 0.9 and some bandwidth resolves the data.'),
         S('wview', 'Against the null', 'Switch to "Against the null": the same field in units of what simulations alone produce.',
           'The observed field in null standard deviations; the lines are the 95 % thresholds for the whole plane.',
           'Family-wise thresholds from the maximum over the plane in each of 200 null draws; separate negative and positive thresholds.',
           action='witnessNull', expect='isNull'),
         S('view-example', 'A collapsed embedding', 'Choose "Collapsed embedding".', 'In this example the encoder squeezes everything onto about one direction.',
           'Effective rank near 1.', action='exCollapsed', expect='isCollapsed'),
         S('verdict-map', 'Maps that agree for no reason', 'Every map now shows the same line. The layout says that this agreement proves nothing.',
           'When the embedding has collapsed, PCA, contrast and t-SNE agree because there is only one direction left, and the test passes for the same reason.',
           'A collapsed embedding makes a pass weak evidence while a rejection stays decisive.'),
         S('view-presets', 'The effective rank', 'Choose the "Structure" arrangement.', 'Structure shows the pair plots and the effective rank.',
           'Structure.', action='presetStructureR', expect='hasRank'),
         S('panel-rank', 'How many directions', 'The curve rises at once when the embedding has collapsed.',
           'Cumulative share of variance against the number of directions, simulations and this recording; the dashed line is an isotropic embedding.',
           'Effective rank: (sum of eigenvalues) squared over the sum of their squares, the participation ratio.'),
         S('view-presets', 'The neighbours', 'Choose the "Neighbours" arrangement.', 'The nearest simulations of one window.', 'Neighbours.',
           action='presetNeighbours', expect='hasNbrs'),
         S('ov-nbrs', 'On the map', 'Show the chosen window\'s nearest simulations on the map.',
           'The chosen window (a ring) and its five nearest simulations (diamonds) are drawn on the map.',
           'Euclidean distance in all 32 dimensions; their traces are not available yet: the model file does not hold the simulated windows.',
           action='chooseFar', expect='nbrsOn'),
         S('panel-nbrs', 'How near is near', 'If even the nearest simulation is far, nothing simulated looks like this window.',
           'The neighbours\' distances against the simulations\' own nearest distance, and where their parameters sit in the prior\'s range.',
           'The parameters are shown in prior units (0 lower bound, 1 upper); their names are the model file\'s.'),
     ]},
    {'id': 'shell', 'title': 'Settings, pages and menus', 'minutes': 3, 'about': 'the settings menu, the rail\'s pages, the right menu, expanding a panel',
     'steps': [
         S('settings-open', 'Settings', 'Open the settings menu.', 'The settings menu holds the layer, the explanations, motion and the palette.',
           'The same menu in every layout.', action='openSettings', expect='setOpen'),
         S('settings-menu', 'Layers', 'Each layer says what it adds.', 'Guided: the map, its fidelity and the verdict; Standard adds the other main panels; Expert the witness and t-SNE; Author the names of the arrays and the code.',
           'Escape, a click outside or the gear closes it; arrows move between its items.'),
         S('settings-open', 'Close it', 'Close the menu.', 'Close the menu with the gear or Escape.', 'Focus returns to the gear.', action='closeSettings', expect='setClosed'),
         S('rail-settings', 'The Settings page', 'Open the Settings page from the rail.', 'The rail\'s pages: Settings and Arrangement; the tutorials at its foot.',
           'Settings is read-only here: the values the stored results were computed with.', action='openPage', expect='pageOpen'),
         S('page-settings', 'What was computed with what', 'The recording, the model and the values used.', 'Recording, model, and the computation\'s fixed values.',
           'With Explanations on, each value has its "i".'),
         S('rail-arrange', 'Arrangement', 'Open the Arrangement page.', 'Choose an arrangement, a preset, or place panels yourself.', 'Wide panels go only into wide slots.',
           action='openArrange', expect='arrOpen'),
         S('arr-thumbs', 'Arrangements', 'Each small picture is a way of dividing the screen.', 'Choosing one keeps the panels placed.', 'The twelve arrangements are shared with the other layouts.'),
         S('sheet-close', 'Close the page', 'Close the page.', 'The panels take the room back.', 'Escape closes it too.', action='closePage', expect='pageClosed'),
         S('rmenu-map-head', 'The right menu', 'Fold the Map card.', 'Each card folds to its heading; the menu folds to a strip of icons.', 'The Map and View cards.',
           action='collapseMap', expect='mapCollapsed'),
         S('rmenu-map-head', 'Unfold it', 'Unfold the Map card.', 'Unfold it again.', 'Unfold.', action='openMap', expect='mapOpen'),
         S('view-panels', 'Which panels', 'Tick a panel to show it, untick to hide it.', 'Panels are placed in the first free slot that fits them.', 'A panel the layer does not offer is not listed.'),
         S('more-map', 'A panel\'s options', 'The three dots open the options of that panel only.', 'The map\'s own options: projection and colouring.', 'They repeat the Map card\'s two settings.',
           action='moreMap', expect='moreOpen'),
         S('more-map', 'Close the options', 'Close them.', 'Close them.', 'Escape closes them too.', action='moreClose', expect='moreClosed'),
         S('expand-map', 'Expand', 'Expand the map to the whole centre.', 'A panel can take the whole centre.', 'Back returns to the arrangement.', action='expandMap', expect='zoomed'),
         S('expand-map', 'Back', 'Return to the panels.', 'Back to the arrangement.', 'Escape works too.', action='back', expect='notZoomed'),
         S('rec-chooser', 'The recording', 'Choose which recording is open.', 'The open recording\'s windows are tested, drawn on the path and chosen from.',
           'Each recording has its own test; the planes are shared.'),
         S('link-viewer', 'Back to the viewer', 'This link returns to the front page.', 'The Viewer link returns to the front page.', 'Main.dc.html.'),
         S('tutorials', 'The tutorials', 'The tours are here, at the foot of the rail.', 'The last button of the rail lists the tours.', 'Four tours.'),
     ]},
]


def main():
    T = {'frame': 'Embeddings.dc.html', 'data': DATA, 'tours': TOURS}
    with open(HERE + 'embeddings.tours.json', 'w', encoding='ascii') as f:
        json.dump(T, f, indent=1, ensure_ascii=True)
    L = ['# The Embeddings layout: tutorial', '',
         'The tutorials open from the last button of the rail, at its foot (the question mark). Each tour highlights one control '
         'at a time and waits for you; "Do it for me" performs the step.', '',
         '## What the layout is for', '',
         'Once a recording has been processed into windows and passed through the trained model, the Embeddings layout shows where '
         'the recording\'s windows sit in the cloud of simulated windows the networks were trained on, how far each picture can be '
         'trusted, and a test that says whether the recording looks like the simulations. Every picture is conditional on the encoder '
         'named in the top bar.', '',
         '## The data', '', DATA + ' The arrays are generated by the layout\'s own script `emb_data.py` (seeded), so the four examples '
         'are reproducible; nothing in them comes from a real recording.', '']
    for t in TOURS:
        L += ['## ' + t['title'], '', '*' + t['about'] + ' (' + str(t['minutes']) + ' minutes, ' + str(len(t['steps'])) + ' steps)*', '']
        for i, s in enumerate(t['steps']):
            L.append('%d. **%s.** %s' % (i + 1, s['title'], s['text']['standard']))
        L += ['', '**In more detail.** ' + ' '.join(s['text']['expert'] for s in t['steps']), '']
    with open(HERE + 'embeddings.md', 'w', encoding='ascii') as f:
        f.write('\n'.join(L))
    print('written', len(TOURS), 'tours,', sum(len(t['steps']) for t in TOURS), 'steps')


if __name__ == '__main__':
    main()
