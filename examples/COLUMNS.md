# MatterBench data dictionary

Join the files on `run`. Each experiment has one archive named after `experiment`. The archived `experiment.json` identifies the task definitions and instructions at sampling time. Keep `kind`, `variant`, `task`, `version`, `track`, `environment`, `model`, `workflow` and `guide` separate. Some earlier pilots share a variant and use different instructions. Check the experiment ID and guide hash before matching trials. A seed is a pairing key within a design. It does not identify a unique build.

- **[trials.csv](trials.csv)** has one row per allocation, including unsupported requests, timeouts and authored controls. The outcome is the runner’s recorded classification. `verified`, `failed` and `review` count requirements in the last grade. `wall_s` includes failed attempts. `calls` counts model requests. `output_limit` is per call. `last_step_source_sha256` describes the last recorded step, which can contain a rejected batch.
- **[checks.csv](checks.csv)** has one row per scheduled turn and active requirement. A requirement first appears at `introduced` and repeats on later turns. Filter `last_scheduled_turn=True` for the final test. `recorded=False` means the step never produced a grade. `recorded_status` preserves a recorded pass, fail or review, including failures assigned when code did not run. `observation` requires a working build, connection, runtime, nonuniform frame and an actual check decision. Missing steps, review items and execution failures are `unobserved`. Every scheduled row stays in the denominator. Match `source_sha256` to the archived snapshot.
- **[calls.csv](calls.csv)** has one row per dispatched model request. A repair can add a second `attempt` to a turn. `seed` identifies the trial and `call_seed` the individual inference. `context_tokens` and `output_limit` come from the recorded arguments. `prompt_sha256` hashes the exact UTF-8 prompt string and `call_log_sha256` the original archived `calls.json` bytes. `response_recorded` distinguishes a completed response from an unanswered request. `attempt_status` describes the subsequent attempt, which can still fail after valid inference. `call_seconds` covers inference only. The local adapter's accounting method appears in each receipt.
- **[edits.csv](edits.csv)** reconstructs each completed edit batch using its recorded command grammar and interpreter. `batch` records whether it committed. For rejected batches, `rejection` gives the editor error, checked against both the tool log and a reconstruction. “Too many dynamic lights” means the scene exceeded the eight-beam limit. `unchanged_parts` counts geometry retained from the last accepted scene. The behavioral columns use recorded grades and address a different question. See [transitions.json](transitions.json) to check a new request on the preceding build as well as the current one.

## Rechecked results

Use `reviewed_verified` in trials, `reviewed_observation` in checks and `reviewed_passed` in edits for counts after review. Each matches its original column unless `correction` explains a change. The original columns, including `passed_ids` and `failed`, always describe the archival result. The grouped `summary.json` and experiment ZIPs also keep the original grades. Rechecking an automatic test does not supply human judgments.

The field study has separate tables for final automatic checks. In `field/checks.csv`, compare `outcome` and `reviewed_outcome`. In `field/sessions.csv`, compare `passed` and `reviewed_passed`. The `review.corrections` object in `field/results.json` identifies affected runs. The [railway review](../docs/RAILWAY_REVIEW.md) documents the three changes.

Blank measurements are unknown or inapplicable. A recorded zero is a measurement. Multiple turns in one trial and calls in one turn are related observations. Do not treat them as independent trials or convert unpriced local usage to zero cost.

## Following a request through a town

The field study includes 15 ten-turn projects. Each has seven automatic requirements introduced after turn one, plus requests for human review. For a given project, a first pass at a later turn does not earn credit at the original request.

- `field/incoming.csv` records each incoming check on the previous and current versions. `new_pass` requires a measured failure immediately before the request and a measured pass immediately after it.
- `field/preservation.csv` asks whether an earlier passing behavior still worked at the next turn. A behavior can contribute more than one pair.
- `field/timing.csv` follows the seven automatic requirements in each project from their first request through turn ten. This exploratory view came after observing one town with a late pass. Use `run` and `criterion` to find the corresponding `run` and `check` in the complete check table. `first_observed_pass` is blank when no pass was seen. `missing` counts unobserved checks, including the requested turn. `final` reports the last scheduled turn.

| Timing label | Evidence from the requested turn onward |
|---|---|
| `passed` | Passed at the requested turn. May already have worked beforehand. |
| `later` | Failed at the requested turn, then passed at least once. |
| `failed` | Failed on every turn, with every test observed. |
| `incomplete` | Failed at the requested turn. At least one later observation was missing and no later pass was seen. |
| `unknown` | Unobserved at the requested turn, regardless of later observations. |

An earlier request has more opportunities to pass later. A switch between outcomes can reflect camera visibility, the route or a change to the world. Read the version-specific evidence before attributing the change to a particular edit.
