# The data-analysis layout: a tutorial

The tutorials open from the last button of the rail, at its foot: it lists the tours of this screen, and a running tour shows each step in a card beside its target.

The data-analysis layout analyses one preprocessed recording: the spike trains after detection and exclusion. Four analyses sit beside the layout's name: Electrode (one electrode), Culture (the whole well), Spikes (counts, rates, intervals) and Bursts. Each is an arrangement of the same panels: the probe, the map, the whole well, the spike train, the raster, the pooled trace, the ISI distribution, the bursts and the summary. Every option lives in a page of the rail (Metadata, State, Settings, Arrangement) or in a panel's own options.

## The data

Synthetic tutorial data: the synthetic project, whose true parameters are known because its windows are simulated. It has no electrodes, no probe and no spike detection (each window pools 100 simulated neurons), so these tours run on the illustrative recording of this page, made from a fixed seed and labelled as such. The recording, culture_01, is 30 s of a seeded signal on a 12 x 12 patch of electrodes at a 60 um pitch, written to a file, read with SpikeInterface, band-passed (300 to 3000 Hz, a Butterworth of order 2 applied forward and backward) and re-referenced (the median of each probe row), with its spikes detected by the package.

## Tour 1: A first look at the culture

The four analyses, the panels, the status bar (5 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **Only panels.** At rest the screen shows the top bar, the rail, the panels and the status bar; every option lives in a page or in a panel's own options.
3. **The map.** One cell per electrode, coloured by the chosen statistic over the span; electrodes left out are drawn as empty marks, never as zero.
4. **The colour scale.** The scale gives the statistic, the two end values and the unit; holes are counted beside it.
5. **The raster.** One row per analysed electrode, the first at the bottom, as SpikeInterface's raster draws it; bursts are marked behind the dots.
6. **The trace under it.** The pooled trace of the raster's electrodes, smoothed; it follows the raster's time view and selection.
7. **The whole well.** The distribution over the analysed electrodes, its median, its quartiles and how many electrodes it counts.
8. **The status bar.** The recording and its duration, the span, the preprocessing steps applied (each opens the State page) and the current computation.
9. **One electrode.** Electrode: one electrode, its spike train, its intervals, its bursts, its place on the probe.
10. **Its spike train.** The spikes are drawn as dots on the electrode's line, the bursts as bands with their start and end.
11. **Its intervals.** The distribution of the inter-spike intervals, one row per selected electrode, in ms.
12. **Its bursts.** Each row a burst of the selection: electrode, start, duration, spikes. Click a row to see it on the train.
13. **The numbers.** The summary of the current analysis: one electrode here, the selection or the whole well in the others.
14. **The bursts of the culture.** Bursts: the bursts found, their count, rate, duration and size, on the raster and on the probe.
15. **The spikes.** Spikes: counts, rates and intervals, per electrode and over the well.
16. **Back to the culture.** Culture: the map, the raster, the pooled trace and the whole well.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. The panels sit in eight zones, two rows of four; a panel stretches into free zones below it first, then to its right. The firing rate is n / (t1 - t0) in Hz over the span [t0, t1), as Session.statistics computes it. One sequential ramp of seven steps per kind of quantity: rates and counts, bursts, intervals and regularity. The raster follows plot_rasters: one row per unit (here per electrode) at the index of unit_ids, time_range as the axis limits. The code's region trace: counts in bins of 20 ms summed over the electrodes, Gaussian smoothing of 40 ms, divided by their number. Quartiles as numpy.quantile computes them (linear); electrodes where the statistic is undefined are not counted. The step chips are read from the recording object; the job on the right shows the waiting mark while it runs. Each analysis is a default arrangement of the same panels. Bursts by the MaxInterval method with five thresholds; the train shares the raster's time view. As plot_isi_distribution: edges numpy.arange(0, window_ms, bin_ms), a density; at the defaults 99 bins, the last edge 99 ms. Phase 1 cuts at intervals above b, phase 2 merges gaps below g, phase 3 keeps bursts of at least m spikes and D_min seconds. Count, rate and CV are Session.statistics'; mean ISI and the burst numbers are computed by the frame. The map shows the burst rate in bursts per minute. The ISI view shows the selected electrodes, or the electrode in focus. The raster and the trace share columns, so the trace lies exactly under the raster.

## Tour 2: Panels and their options

A panel's own options, hover, expand, zoom (5 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **Open the map's options.** Each panel's three dots open its own options, and only those.
3. **Choose the statistic.** The CV of the intervals: how irregular the firing is; it needs at least 4 spikes.
4. **Interpolated.** Between electrodes the value is interpolated; a cell next to a hole stays empty.
5. **Smoothed.** The map is smoothed with a Gaussian of the chosen width.
6. **A fixed colour range.** Fixed: you set the two ends; values outside are clipped to them.
7. **Hover an electrode.** The hover names the electrode and its value, or why it is a hole.
8. **Close the options.** A second press, Escape or another panel's dots close it.
9. **Expand a view.** Expand shows one panel over the whole centre; press it again to restore.
10. **Restore.** Press the button again: the arrangement comes back.
11. **Zoom with the wheel.** The wheel zooms in time around the pointer; shift and the wheel pans.
12. **Drag to pan.** Drag the raster sideways to move along the recording.
13. **Fit.** Double-click, the 0 key or Fit shows the whole span.
14. **The raster's options.** Order, the electrodes shown, the bursts, the time view.
15. **Order by position.** By position: by row, then by column of the probe.
16. **Close.** Close the options.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. The options of one panel never live elsewhere, except the ones the Settings page repeats. scipy.stats.variation(np.diff(t)) for n >= 4, as Session.statistics; the ramp changes to the one of intervals and regularity. Bilinear on the grid, checked against RegularGridInterpolator; SpikeInterface's activity map triangulates instead. A normalised convolution G[V] / G[M], kept where G[M] >= 0.5 inside the defined part; G is gaussian_filter. The data's own range is the smallest and largest value among the analysed electrodes. The value shown is the per-electrode value, also in the interpolated mode. One popover at a time. The arrangement is not changed by an expand. The trace and the spike train follow the same time view. In plot_rasters this is time_range: it only sets the axis limits. The library's names appear beside them in the expert and author layers. sort_by_depth in the library orders by y alone; row then column is the tool's own. On this grid both orders coincide with the ids.

## Tour 3: One electrode

Choose an electrode, its train, its intervals, exclusion (5 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **Electrode.** Choose the Electrode analysis.
3. **Pick an electrode.** A click selects one electrode and puts it in focus; shift-click adds one, a drag selects a rectangle.
4. **Its spike train.** The train of the electrode in focus over the span.
5. **Another electrode.** The arrows step through the analysed electrodes; bursts can be hidden.
6. **Step through the electrodes.** The two arrows move the focus to the previous or the next analysed electrode.
7. **Close.** Close the options.
8. **The ISI view's options.** The window and the bin of the histogram, in ms.
9. **A wider window.** A wider window shows longer intervals; a wider bin smooths the histogram.
10. **Close.** Close the options.
11. **The probe's options.** Selection, exclusion, the ids, the zoom.
12. **Leave electrodes out.** An excluded electrode leaves the map, the raster, the trace and the well; it becomes a hole.
13. **Include them again.** Press Include all.
14. **Zoom the probe.** Use + or the wheel over the probe to zoom it.
15. **Fit the probe.** Press Fit.
16. **Its numbers.** Spike count, rate, CV, mean ISI and the burst numbers over the span.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. Arrow keys move the focus, space toggles it; the wheel zooms the probe. Only spikes inside the span are used: a burst crossing an end is seen by its part inside. The time view is shared with the raster and the trace. window_ms 100 and bin_ms 1.0 by default, the library's. Intervals at or beyond the last edge are not counted; the density is normalised over those that are. The thresholds shown there are the workbench's: 0.1 Hz below, none above. An excluded electrode is treated as one below the lower threshold. Mean ISI is (s_n - s_1) / (n - 1), defined for n >= 2.

## Tour 4: The bursts

Bursts on the raster, the list, the thresholds (5 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **Bursts.** Choose the Bursts analysis.
3. **Bursts on the raster.** Each burst is a bar from its first to its last spike on the electrode's row.
4. **The list.** Start, duration and spikes per burst; the selected electrodes only when some are selected.
5. **The panel's options.** Open the options of the bursts panel.
6. **Per electrode.** Per electrode: the count, the rate per minute and the share of spikes in bursts.
7. **The table.** One row per electrode of the selection, or of the whole well.
8. **The list again.** Choose The bursts.
9. **The thresholds.** The five burst thresholds are in the Settings page.
10. **Let bursts merge.** With a gap larger than b, bursts close together merge into one.
11. **A value that is refused.** The five values must satisfy 0 < a <= b, g >= 0, D_min >= 0, m >= 2.
12. **Back to the defaults.** Press Defaults.
13. **The numbers of the bursts.** Medians and quartiles over the analysed electrodes, or the selection.
14. **The close button.** The close button, Escape or a second click on the rail closes the page.
15. **Close the page.** Close the page: the centre takes the room back.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. MaxInterval with a = 0.17 s, b = 0.3 s, g = 0.2 s, D_min = 0.01 s, m = 3 by default. The list is computed with the statistics of the span. Share = sum of the bursts' spikes / n, undefined only for n = 0. Their names in the definition are shown beside them: a, b, g, D_min, m. With g <= b phase 2 never merges; g = 0.4 s > b = 0.3 s makes it active. A refused set is kept as typed and not applied; the last valid one stays in use. Duration is s_q - s_p of each burst; size is q - p + 1.

## Tour 5: The pages of the submenu

Metadata, State, Settings, Arrangement (7 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **The rail.** One button per page: Metadata, State, Settings, Arrangement.
3. **Metadata.** Everything the recording object holds, read through SpikeInterface.
4. **Filter the keys.** Type "gain" in the filter: only the matching keys stay.
5. **Clear the filter.** Empty the filter.
6. **State.** Which preprocessing produced what is analysed: the chain in the recording object, then the tool's steps.
7. **The chain as a list.** The list of steps, innermost first, each with its name and its arguments.
8. **The tool's steps.** Detection, spike trains, exclusion and the rest: where each was done and whether it is saved.
9. **Settings.** Open Settings.
10. **A shorter span.** Every number is computed on the spikes with t0 <= t < t1.
11. **The ISI view.** The window and the bin of the ISI view, with the library's names.
12. **Order of the raster.** Choose By position.
13. **The workbench's thresholds.** Below 0.1 Hz an electrode is not analysed; the upper threshold is proposed and off.
14. **The whole recording.** Press Whole recording.
15. **Arrangement.** Eight zones, two rows of four; the panels; the presets.
16. **Empty a zone.** Press the cross of zone 6.
17. **Choose a zone.** Click zone 6.
18. **Put a panel there.** Choose Bursts: it goes to zone 6.
19. **A preset.** Choose the Culture preset.
20. **My arrangement.** Choose My arrangement: yours comes back.
21. **As it is saved.** The arrangement as the small description it would be saved as.
22. **Back to the preset.** Choose Culture again.
23. **Close the page.** Close the page.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. A second click, Escape or the close button closes the page; the centre takes the room back. Recording, Channels, Annotations, Probe, Provenance, under the library's own key names. The band-pass and the reference are proposed for the tool; the package applies none today. apply_preprocessing_pipeline rebuilds the chain from this list; the prototype's script checked it. The thresholds of the workbench use the whole recording's rates. MFR_e = N_e / T_rec over the whole recording. A zone with free room below or to its right stretches into it, downwards first.

## Tour 6: Working with the screen

Layers, explanations, motion, palettes, the workflow, the link (5 minutes).

1. **Start from the tutorial data.** "Synthetic tutorial data" simulates its windows directly, so their true parameters are known; it has no probe, no electrodes and no spike detection. The analysis therefore runs on culture_01, a recording made from a fixed seed.
2. **More detail.** The layer decides which options a page shows and how much an explanation says.
3. **Explanations.** Off by default: then only labels, values and units are shown.
4. **Open Settings.** Open Settings.
5. **Read one explanation.** Press an "i": the explanation appears at the foot of the page.
6. **An explanation outside a page.** An "i" outside an open page or popover shows its text in the card above the status bar; its Close button or Escape closes it.
7. **Explanations off.** Turn Explanations off again.
8. **Pause motion.** Press Pause motion: the waiting mark stands still.
9. **Resume.** Press Resume motion.
10. **Another palette.** Choose the olive dot.
11. **Back.** Choose the rose dot.
12. **The workflow.** Press the workflow chip: the list of workflows opens.
13. **The list.** Five workflows, the same as in the viewer.
14. **Choose one.** The analysis is the same in every workflow: it reads the preprocessed recording.
15. **The workbench.** In the application the recording, the span, the selection and the exclusions travel with you.
16. **The steps applied.** Each chip opens the State page.
17. **What is computed.** The waiting mark, with what is computed; the controls stay usable.
18. **Recompute.** Open the map's options.
19. **Recompute it.** Each view says where its numbers come from: computed now, or read from the saved results.
20. **The tutorials.** The last button of the rail, at its foot, opens the list of every tour of this screen.
21. **Other screens.** Under the list: the explainer of preprocessing and the main view.
22. **Close the list.** Close the page.
23. **Author.** Choose Author.
24. **Guided again.** Choose Guided.

**In more detail.** "Synthetic tutorial data" is the bench generator: 100 simulated neurons, 100 Hz, windows of 180 s, each the pooled smoothed count divided by 100. Nothing of it maps onto electrodes. culture_01 is a seeded signal written to a file, read with SpikeInterface, band-passed and re-referenced (300-3000 Hz, order 2; the median of each probe row), its spikes detected by the package. Expert adds the library's names and what is the tool's own. An explanation is shown at the current layer's level of detail. Every "i" shows its explanation somewhere on the screen: the sheet's foot, the popover's foot, or this card. The workflow decides the steps of the viewer. In this prototype each screen starts from the same seeded recording; its hover text says so. The wait is simulated in the prototype and labelled so. Saved results are proposed: a folder beside the recordings, one manifest per result.

