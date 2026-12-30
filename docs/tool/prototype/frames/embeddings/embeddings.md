# The Embeddings layout: tutorial

The tutorials open from the Tutorials button of the rail. Each tour highlights one control at a time and waits for you; "Do it for me" performs the step.

## What the layout is for

Once a recording has been processed into windows and passed through the trained model, the layout shows where the windows sit in the cloud of simulated windows the networks were trained on, how far each picture can be trusted, and a test that says whether the recording looks like the simulations. Every picture is conditional on the encoder named in the top bar.

## The data

The layout's own illustrative arrays (a seeded script makes them: 800 held-out simulations, two recordings: 4 subregions with 10 windows each, and 3 with 6, one more discarded and one electrode left out in Processing; an embedding of 32 numbers); the synthetic project's embeddings exist only on the cluster.

## Reading the map and the test

*run the two stages, read the map and the test, see a failing example (4 minutes, 10 steps)*

1. **Two views.** Settings holds every parameter and the runs; Results only shows. Nothing switches by itself.
2. **Run the projections.** It encodes the windows and projects them with the simulations, on this computer.
3. **The map.** The real windows on the density of the held-out simulations, projected on the chosen axes.
4. **One, two or three dimensions.** In 3D the simulated density lies on the floor and the windows above it.
5. **How much the picture keeps.** Its popover gives the variance held in 1, 2 and 3 dimensions, or the trustworthiness for t-SNE.
6. **On to the comparison.** Each line of "Computed with" leads to the settings of its stage.
7. **Run the comparison.** Four steps: the discrepancy test, the witness, the null-referenced map and the nearest simulations.
8. **What the test says.** This result, what it is, how to read it and its sources.
9. **Where they differ.** The witness on a plane of its own; beside it, the same field against what simulations alone produce.
10. **A failing example.** The example switch shows each picture when the model does not fit; the results are out of date until both stages run again.

**In more detail.** The view is kept with your arrangement, never in the configuration. PCA, the contrast axes and t-SNE, with the variance or the trustworthiness each one keeps. Its options hold the projection, the colour and another recording to draw beside this one. Drag orbits, Alt+drag pans, the wheel zooms, Shift+drag selects. A collapsed embedding flags it. Its icon and time say when the stage ran and whether it is out of date. Each step keeps the values it ran with; a later change makes it out of date, never recomputes it silently. Expert adds the estimator, the code and the keys. Read no plane alone whose status is flagged. The recording as a whole lies away from the simulations: the test calls it discrepant.

## Windows in time

*the path, the time navigator and the selection (3 minutes, 5 steps)*

1. **Outside the support.** In this example a stretch of one subregion lies where no simulation goes.
2. **Run the projections.** The first stage places the windows among the simulations.
3. **Run the comparison.** Then the second: its test says which windows, if any, are flagged.
4. **The path in time.** The flagged ones are marked. The view options choose the subregion (here S3), or all of them, one line each. The strip under it is the whole recording; drag on it to choose a stretch.
5. **The same windows on the map.** Shift+drag a rectangle on the map to select; their times show on the strip.

**In more detail.** A few windows beyond the simulated support: the recording passes as a whole, which is weak evidence. The path joins them on the same projections. The count of flagged windows is no verdict; the test says how many a calibrated check would flag. The selection is the kit's: the map, the path and the strip share it. Selection works in every dimension.

## Settings and configuration

*the recording, the parameters and where they are written (3 minutes, 6 steps)*

1. **The recording.** Each recording keeps its own results and its own time window; switching back finds them unchanged.
2. **One setting.** A step opens on its settings; the i of each gives its default and its range.
3. **What differs.** The count lists the changes and resets them.
4. **Computed with.** Each value leads back to its setting.
5. **Configuration.** The embeddings section of the configuration file, read-only, with Copy.
6. **View.** Presets lay the panels out for a question.

**In more detail.** The map can draw another recording on the axes of this one, on PCA and Contrast. And the configuration key it is written to. A changed setting makes the steps that use it out of date. A value changed since stands beside the one that was used. The view, the sizes and the cameras are not in it. Sizes and cameras belong to the arrangement, not the configuration.
