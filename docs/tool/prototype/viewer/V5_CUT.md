# Block V5: what stands in each window of the front page, before and after

| Date | Change |
|---|---|
| 2026-12-30 | v1, written before the build: the cut of block V5 (`specs/SPEC.md`, 'Wave V, block V5'). |
| 2026-12-30 | v2, as built: the mark of 'Windows not checked' is the kit's 'Not run' (the step's dot reads the same); 'Choose a model' (Network diagnostics without a model file) and 'Search under way' (model builder) join the words; the run's substeps are Search, Training, Evaluation, Model; the kit reads `#settings` and `#results` since kit id f86fe7f; the entries' information names the stages of each layout. |
| 2026-12-30 | v3, block X1 (D-344): the tool has four analyses; the Processing window holds one entry, and the word 'No electrodes' goes with the layout that used it. |

Reader: the orchestrator. 'Paragraphs' are the written sentences seen at rest in the Example and in the synthetic data, Explanations off unless said ('+x with Explanations').

## Each step's window

| Window | Today | After |
|---|---|---|
| Processing (`proc`) | the sources; the recordings; 2 buttons ('Open Processing', 'How preprocessing works'); 3 paragraphs (+2 with Explanations), 1 key tag | the sources; the recordings; ONE entry: Processing. 'How preprocessing works' is a link inside the information of Processing's entry. No paragraph |
| Simulation (`sim`) | the sources; 3 paragraphs, 1 key tag | the sources; the numbers of the simulated data as names and values; the entry of the model builder is NOT here. No paragraph |
| Architecture (`arch`) | the drawing, the ranges or the values, the GP's search, the training; 2 link buttons to the builder; 4 paragraphs (+2) | the entry 'Model builder' on top (Settings: the architecture and the search's space; Results: the trials and the training); the rest as it is. No paragraph; the texts of the selected part stay behind the switch 'Explanations' (its purpose), and behind an information button when it is off |
| Run (`run`) | 2 route cards with a sentence each; 3 stages with Run; the stepper 'Progress of the job'; for the cluster the folders, the submission's settings, the file, 3 commands to mark as done, the proposed call; 7 paragraphs | the Model part's run, below |
| Results (`results`) | the model file; 3 cards with a sentence and 'Open the layout'; 4 paragraphs (+1) | the model file; THREE entries in the order Embeddings, Posteriors, Network diagnostics. No paragraph |
| Summary (`summary`) | no paragraph | as it is; the key tags at Expert and Author only |

Order of the entries over the page (D-328): Processing | Embeddings, Posteriors, Network diagnostics.

## One entry

Icon, name, information button; the state's mark and at most three words; the main button 'Open <name>'; the quiet links 'Settings' and 'Results' ('Results' is off while nothing is computed).

| State | Words | Mark (the kit's) |
|---|---|---|
| nothing computed | Not run | Not run |
| computed | Done | Done |
| computed with other settings | Out of date | Out of date |
| a job for the cluster is written, its results not loaded | On the cluster | Waiting (its title: 'A job for the cluster: waits for its results') |
| Posteriors, nothing evaluated, regions and windows not looked at | Windows not checked | Not run |
| no model | Needs a model | Blocked |
| no processed recording | Needs a recording | Blocked |
| model builder, ranges not looked at / a model loaded | Default ranges / Model loaded | Flagged / Done |

The states are illustrative, one set per recording in the Example; the synthetic data start with nothing computed.

A link to a view is `<file>#settings`, `<file>#results`; the kit opens the layout in that view (kit id f86fe7f).

## The Model part's run, in block E5's forms

- Two choices, 'This computer' and 'The cluster'; one line 'The cluster is recommended' with the estimate for this computer (`estimate`: `trials`, `epochs`, `simulations`, `cores`, `seconds`, `why_none`; the time printed as `pipeline_run.duration` prints it, 'time not known' when `seconds` is None, its reason in the information).
- This computer: 'Start' (`start(route='local', until='evaluation')`), 'Dry run' (`until='dry'`), 'Stop'; the stages of `describe().stages` in four columns (Data, Search, Training, Evaluation), each with its mark, its jobs (`jobs_done` of `jobs_total`) and its `detail` ('starting', the trials and the best value); `describe().search` as a line of numbers.
- The cluster: the submission's settings and the folders (values, as today, with the rule of the cores), 'Write the job' (`job_folder`: `<dataset>.json`, `<dataset>_rec_eval.json`, `COMMANDS.txt`), 'Load results' (`load`). A written job reads 'A job for the cluster'.
- The model that comes back: its name, its date, its file; the run's other models by name.
- `problems(route)`: the refusals in the kit's Problems block; the advice of D-336 is the one line above and is not repeated.
- Gone from the window: the smoke tests (not a user's run, E5), 'Mark as done', the commands (they are in `COMMANDS.txt`), 'One call, proposed'.

## The evaluation's settings (point 3, proposed)

Where the keys are read. The clone named in the task, `/home/claude/wt-pipeline` (b4584cf), holds NO evaluation of recordings, and neither does `origin/sci/pipeline` (03e3015): no `ev_rec_*.py`, no `*_rec_eval.json`. The code that block E5's engine runs is this repository's own `hpc/pipeline/evaluation/` (`sbitool/pipeline_run.py` line 93, `PIPELINE_DIR`), on sci/tool and here. The keys below are that code's: `hpc/pipeline/evaluation/ev_rec_config.py`, `KEYS` lines 28 to 46, `GATE_KEYS` lines 49 to 59; 'every key is required, there are no defaults in the code'.

| Key | Line | Unit | Meaning in the pipeline |
|---|---|---|---|
| `out_root` | 29 | path | the evaluation's folder: samples/, metrics/, figures/, jobs/ under it |
| `seed` | 30 | - | the base of every seed of the evaluation |
| `n_post` | 31 | draws | posterior draws per row (per window), a multiple of the members |
| `batch_rows` | 32 | windows | windows per batch through a member |
| `oracle_tol` | 33 | nats | the largest difference between a rebuilt member's NLL of a row and the recorded one |
| `as_recorded` | 34 | yes / no | a synthetic project read as recorded |
| `sim_draw_rows_per_donor` | 35 | rows | held-out rows per simulated network that get draws; null: every row |
| `edge_eps` | 36 | unit box | the width of the edge strip of a parameter's range |
| `gate.donor_fracs` | 50 | shares | how the held-out networks are dealt: reference, rank, null, check |
| `gate.n_ref`, `gate.n_rank`, `gate.n_null` | 52 to 54 | rows | the caps of the three sets |
| `gate.n_null_min` | 55 | rows | a smaller null set is refused |
| `gate.rows_per_donor` | 56 | rows | rows of a network in the rank, null and check sets |
| `gate.factors` | 57 | - | the kernel's bandwidths over the median distance |
| `gate.alpha` | 58 | - | a window is flagged when its p-value is below it |
| `bootstrap_n` | 38 | resamples | resamples of every bootstrap |
| `level` | 39 | - | the level of the bands and the intervals |
| `dpi`, `formats` | 40, 41 | dots per inch; - | the figures' |
| `ncpus` | 42 | cores | worker processes of a command run by hand |
| `validate_against` | 43 | path | null, or the synthetic evaluation the validation compares with |
| `jobs.queue`; `jobs.sample`, `jobs.report`, `jobs.validate`: `ncpus`, `mem`, `walltime` | 45 | cores; memory; h:min:s | the queue and what each kind of job asks for |

Values shown: `synth_rec_eval.json` for the synthetic data; the same for the Example with `as_recorded` no, `sim_draw_rows_per_donor` 1 and `validate_against` none, as a recorded project needs. The group is marked 'proposed' and its controls are off, as the kit does for a proposed tool. No key is missing from the code that was read.
