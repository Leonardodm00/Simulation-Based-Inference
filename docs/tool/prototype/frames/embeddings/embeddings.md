# The Embeddings layout: tutorial

The tutorials open from the Tutorials button of the rail. Each tour highlights one control at a time and waits for you; "Do it for me" performs the step.

## What the layout is for

Once a recording has been processed into windows and passed through the trained model, the layout shows where the windows sit in the cloud of simulated windows the networks were trained on, how far each picture can be trusted, and a test that says whether the recording looks like the simulations. Every picture is conditional on the encoder named in the top bar.

## The data

The layout's own illustrative arrays (a seeded script makes them: 800 held-out simulations, two recordings of 4 subregions with 10 and 6 windows each, an embedding of 32 numbers); the synthetic project's embeddings exist only on the cluster.

## Reading the map and the test

*run the steps, read the map and the test, see a failing example (4 minutes, 7 steps)*

1. **The Run card.** The route, Run, the progress and the problems; the checklist opens from the steps' count.
2. **Run.** Run computes every checked step on this computer, with the parameters as they stand.
3. **The map.** The real windows on the density of the held-out simulations, projected on the chosen axes.
4. **One, two or three dimensions.** In 3D the simulated density lies on the floor and the windows above it.
5. **How much the picture keeps.** Its popover gives the variance held in 1, 2 and 3 dimensions, or the trustworthiness for t-SNE.
6. **What the test says.** This result, what it is, how to read it and its sources.
7. **A failing example.** The example switch shows each picture when the model does not fit; the panels turn stale until the run is repeated.

**In more detail.** Five steps: embeddings and projections, discrepancy test, witness, null-referenced map, nearest simulations. Each step keeps the values it ran with; a later change makes it stale, never recomputes it silently. PCA, the contrast axes or t-SNE, in one, two or three dimensions. Drag orbits, Alt+drag pans, the wheel zooms, Shift+drag selects. A collapsed embedding flags it. Expert adds the estimator, the code and the keys. The recording as a whole lies away from the simulations: the test calls it discrepant.

## Windows in time

*the path, the time navigator and the selection (3 minutes, 4 steps)*

1. **The overview.** Presets lay the panels out for a question.
2. **Outside the support.** A stretch of one subregion lies where no simulation goes. The panel says how many windows are flagged and how many a calibrated check would flag; the count is no verdict.
3. **The path in time.** The view options choose the subregion, or all of them, one line each. The strip under it is the whole recording; drag on it to choose a stretch.
4. **The same windows on the map.** Shift+drag a rectangle on the map to select; their times show on the strip.

**In more detail.** Overview is the first preset of every layout. A few windows beyond the simulated support: the recording passes as a whole, which is weak evidence. The selection is the kit's: the map, the path and the strip share it. Selection works in every dimension.

## Information, parameters, configuration

*the panels' buttons, the parameters and where they are written (3 minutes, 4 steps)*

1. **The recording.** Each recording keeps its own results and its own time window; switching back finds them unchanged.
2. **Parameters.** Each row: the value, its default and the configuration key it is written to.
3. **Configuration.** The embeddings section of the configuration file, read-only, with Copy.
4. **View.** Presets lay the panels out for a question; Witness is offered from Expert up.

**In more detail.** The map can draw another recording on the axes of this one, on PCA and Contrast. A change marks the panel stale until the next run. The names of the parameters are placeholders until the model's own are read. Sizes and cameras belong to the arrangement, not the configuration.
