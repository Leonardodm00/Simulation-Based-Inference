# Presentation rules of the interface (from the literature)

| Date | Change |
|---|---|
| 2026-11-30 | v1. Written after the user asked for a study of the literature on presenting information (decision D-223, point 8). Nine rules, each with its source and where it is applied. Five papers read in full text; two sources named and not read. |

Binding copy of the rules: `frames/shared/CONTRACT.md`, section "Presentation rules from the literature" (P1 to P9).
This file says where each rule comes from, what was read, and what is not established.

## The rules, their sources, and where they are applied

| Rule | Statement | Source (class) | Applied in the working layouts |
|---|---|---|---|
| P1 | Show the data, not only its summary: a distribution is drawn with its points or its shape, never as a bar with an error bar | Weissgerber 2015; Allen 2012 (PubMed, full text) | Box plots: every counted electrode is a dot behind its box (contract V6a) |
| P2 | Compare on one labelled axis; position before colour | Allen 2012 (PubMed, full text; the ranking of position over colour is its citation of Cleveland and McGill 1985, not read) | Cultures compared row by row on one axis per statistic, named directly (V6d) |
| P3 | Every drawing says what is plotted and in which unit; every colour scale has its bar with quantity, unit and ends | Allen 2012, Table 1; Crameri 2020 (PubMed, full text) | Every axis carries quantity and unit; the map's foot and the raw map's scale are its colour bars |
| P4 | n is shown wherever a distribution or a summary is drawn | Allen 2012, Table 1; Weissgerber 2015 (PubMed, full text) | n beside each box (V6b), on the whole-well and ISI panels |
| P5 | Colour maps: one hue with monotone lightness for a magnitude; two hues around a neutral centre for a signed value; even steps; no rainbow; no red against green | Crameri 2020; Rougier 2014, rule 6 (PubMed, full text) | `palettes.json`: `seq1..3`, `div`; measured, see "Measured here" |
| P6 | No ink without information; the simplest drawing that carries the message | Rougier 2014, rules 7 and 8 (PubMed, full text) | No grid beyond time ticks, no decorative fill, direct labels instead of legends |
| P7 | Overview first, zoom and filter, details on demand | Shneiderman's phrase as quoted by Durant 2022, rule 5 (PubMed, full text of Durant; Shneiderman 1996 not read) | The shell: panels at rest, time view and selection, options and explanations on request |
| P8 | A drawing must hold at the data's size | Durant 2022, rule 3 (PubMed, full text) | Raw traces: lines up to 64 electrodes, a map above (contract R6); dots in rasters; a density curve over a histogram |
| P9 | What a mark means is said where it is drawn | Rougier 2014, rule 4; Allen 2012 (define the type of uncertainty shown) (PubMed, full text) | Caption under the box plots: box, line, whiskers, dots (V6c) |

Own reasoning, not from a source: which rule applies to which panel; the choice to draw all electrodes as dots at
n of about 130 (the papers argue for showing points at small n and for box plots or histograms when there are
enough data; showing both is this project's choice); the tolerance 1.15 in the ramp check.

## Sources read

| Source | DOI | Read | What is used |
|---|---|---|---|
| Allen EA, Erhardt EB, Calhoun VD. Data visualization in the neurosciences: overcoming the curse of dimensionality. Neuron 2012;74:603-608 | [10.1016/j.neuron.2012.05.001](https://doi.org/10.1016/j.neuron.2012.05.001) | PubMed, full text (PMC4427844) | The checklist of its Table 1 (label the variable and its unit, colour bar, uncertainty and its type, n, direct labels, no red against green); "show more, hide less"; a survey of 1451 figures in 288 articles of 2010: 43 % of the 3-D graphics label the dependent variable, 20 % show uncertainty |
| Weissgerber TL, Milic NM, Winham SJ, Garovic VD. Beyond bar and line graphs. PLoS Biol 2015;13:e1002128 | [10.1371/journal.pbio.1002128](https://doi.org/10.1371/journal.pbio.1002128) | PubMed, full text (PMC4406565) | Many distributions give the same bar graph; show the full data at small n; summary statistics are meaningful only when there are enough data. Its review of 703 papers: 85.6 % had a bar graph, 13.4 % a univariate scatterplot, 5.3 % a box plot |
| Rougier NP, Droettboom M, Bourne PE. Ten simple rules for better figures. PLoS Comput Biol 2014;10:e1003833 | [10.1371/journal.pcbi.1003833](https://doi.org/10.1371/journal.pcbi.1003833) | PubMed, full text (PMC4161295) | Rules 4 (captions), 5 (do not trust defaults), 6 (colour; sequential, diverging, qualitative), 7 (do not mislead), 8 (chartjunk) |
| Crameri F, Shephard GE, Heron PJ. The misuse of colour in science communication. Nat Commun 2020;11:5444 | [10.1038/s41467-020-19160-7](https://doi.org/10.1038/s41467-020-19160-7) | PubMed, full text (PMC7595127) | Perceptually uniform and ordered maps; class of map by class of data; colour bar always shown; cells with gaps; about 8 % of men and 0.5 % of women have a colour-vision deficiency, as it reports |
| Durant E, et al. Ten simple rules for developing visualization tools in genomics. PLoS Comput Biol 2022;18:e1010622 | [10.1371/journal.pcbi.1010622](https://doi.org/10.1371/journal.pcbi.1010622) | PubMed, full text (PMC9648702) | Rule 3 (visual scalability), rule 5 (interactivity; Shneiderman's phrase), rule 7 (test with small simulated, large simulated and real data) |

## Not read: nothing is taken from these

| Source | Why it matters | State |
|---|---|---|
| Krzywinski M, Altman N. Visualizing samples with box plots. Nat Methods 2014;11:119-120, [10.1038/nmeth.2813](https://doi.org/10.1038/nmeth.2813) | Box-plot conventions (whiskers, notches, n) | Full text not accessible through the connector (no PMC copy); the user was told and may upload the PDF |
| Nielsen J. Response times: the 3 important limits (nngroup.com) | When a wait needs feedback and of which kind; bears on the waiting text (contract V7) | Page not readable on 2026-11-30 (rate limited twice). V7 is the user's instruction and rests on nothing from this page |
| Cleveland WS, McGill R, 1984 and 1985; Shneiderman B, 1996; Tufte ER, 2001 | The primary sources behind P2, P7 and P6 | Not in PubMed; known here only through the papers above that cite them |

Searches run: project knowledge (nothing on this topic beyond the deck pack's style guide, which records that its
palette passed the colour-vision checks); PubMed (ten queries in this session, by title for the known papers and by topic; the one on waiting
indicators returned three records that were not opened, the one on dashboards none); bioRxiv, category "scientific communication and
education", last 120 days (nothing relevant; the connector has no keyword search, so this is a browse, not a
search).

## Measured here

| Claim | Command | Result (2026-11-30) |
|---|---|---|
| The ramps are evenly stepped and ordered in lightness | `python3 docs/tool/checks/ramp_steps_check.py` | Adjacent steps of the sequential ramps differ by 10.4 to 11.4 (OKLab distance x 100), largest over smallest at most 1.08; diverging ramp 18.6 to 20.5, at most 1.06, arms mirrored within 0.002; ALL PASS |
| The two poles of the diverging ramp stay apart under colour-vision deficiency | the `dataviz` skill's `validate_palette.js` on the two poles, dark and light | Separation 21.9 (dark palettes) and 19.1 (light palettes) against its target of 8; its lightness-band test is for categorical colours and does not apply to the poles of a diverging ramp |

Not measured: whether readers of this tool read the box plots with dots faster or more accurately than without;
whether the map of raw traces is read correctly (no user test exists).

## Open items

- The screens are checked against these rules by the frames' own checks only where a rule is mechanical (an axis
  has a quantity and a unit; n is drawn). Rules P6 and P9 are judged by looking at the rendered screens.
- The viewer's other frames (workflow, builder, arms, preprocessing explained) were not reviewed against P1 to P9.
- A statistical test for the comparison of cultures is deliberately absent (D-223, "what it does not decide").
