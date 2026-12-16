# Architecture

The benchmark runs from a checkout. All trusted logic is in the Python package and checked-in viewer. A model can return source text only. It never gets a terminal, evaluator function, scoring endpoint or saved trial directory.

```text
task + suite   model + agent   track + adapter   workflow + budget
    └────────────────── plan / ordered allocation ───────────────┘
                                │
             source request → attempt → evaluate → revision?
                    ↑                        │
            next turn ← immutable snapshot ──┘
                                             ↓
    trial record → aggregate → private report → allowlisted bundle
                                                       ↓
                                        static gallery + replay
```

## Boundaries

| Unit | Contract and extension point |
|---|---|
| Task / suite | Versioned JSON validated by `core.py`. A suite pins ID and version. The plan additionally records content hashes. |
| Experiment | `plan.py` expands a Cartesian product of task, environment, model, workflow and repetition. One schedule is shuffled by a stored seed. An occurrence suffix protects identical reruns. |
| Agent | `runner.py` retains prior requests and last source, exposes a single-file authoring interface, runs approved tools and optionally supplies one feedback turn. A separate local fixture agent tests the harness. |
| Model | `providers.py` implements two hosted request formats. `offline.py` runs pinned GGUF weights through an isolated local completion command. `models.json` stores no keys. |
| Environment / toolset | `adapters.py` selects the named output, supplies the technical guide, initializes execution and returns raw observations. The VM adapter only uses a new test editor. `world.py` bounds the data-only kit. Raw JavaScript goes to `raw.py` in a separate offline Docker container. |
| Budget | `budget.py` uses monotonic elapsed time and a durable reservation journal. One writer holds a POSIX advisory lock on the experiment. No distributed scheduler. |
| Grader | `browser.py` sends inputs, reads runtime state and captures evidence. `grading.py` joins those observations to requirements. Missing checks need review. `reviews.py` keeps subjective judgments independent. |
| Artifact / report | `runner.py` preserves attempts and snapshots. `bundles.py` selects a public subset with checksums. `publish.py` creates private HTML reports and a local-only static site. There is no remote publishing service. |

## Storage and recovery

```text
runs/exp-<plan-hash>-<occurrence>/
  manifest.json                 allocation, prompts, versions, seed, host
  reproduction-models.json      resolved model configuration
  ledger.jsonl                  hosted reservations and settlements, when used
  report.html   summary.json    every finished allocation and grouped metrics
  <experiment>-t0001/
    manifest.json   configuration.json   environment.json   task.json
    prompt.md                     first brief
    execution/events.jsonl        observable events and failures
    steps/01/prompt.md
    steps/01/attempt-1/           input, model output if applicable, source,
                                 tool log, screenshots, observation, grade
    steps/01/snapshot.json        committed turn, hash, preservation and usage
    source/   screenshots/        latest completed snapshot copies, if available
    evaluation/original.json      original verdict
    evaluation/replay-*/          independent subsequent evaluations
    evaluation/reviews/           separate human submissions
    metrics.json   result.json   report.html
```

Source of truth is the numbered attempt. The model never reads the frozen task file. For turn k, the runner renders only instructions 1…k, current code and applicable feedback. The benchmark operator can see all ten turns. A fixture is authored with knowledge of the suite and cannot represent a blind participant.

A complete result file is the trial commit point. Single JSON documents use temporary-file replacement. JSONL events are flushed to disk. A stopped allocation stays stopped. Resume seals a partial trial as interrupted and runs untouched allocations. It never retries an in-flight charge or silently reconstructs a hosted editor. A fresh experiment is required to try again. Model attempts, benchmark reruns, rubric replays and earlier versions stay distinct.

## Validity and deployment boundaries

The incremental path adds a bounded edit interpreter in `edits.py`. It receives only the previous accepted world and a command list. It copies state before applying changes. A validation failure discards that copy. The interpreter has no task ID or access to scores. `scripts/example_report.py` reconstructs transactions from archived model commands. `audit.py` optionally tests incoming requirements on the previous source as well as the current one. The two sides use the same local tests.

The controlled client consumes typed primitives only. It has no grade fields or arbitrary shaders. It supplies movement, simple collision and opt-in game behaviors. A separate Playwright process renders at a fixed size, intercepts every asset on an in-memory origin and drives the page. A private raw module receives only Three.js and an empty document. Unknown code cannot provide trusted state to the grader. Only external liveness and human review apply to that track.

`replay.py` can serve one validated local or archived world from memory on loopback. A random path scopes each session. The optional shared path uses the [websockets synchronous server](https://websockets.readthedocs.io/en/stable/reference/sync/server.html). It admits two player sockets, forwards bounded state messages, sends departure notifications and drops stale events following a reset. It exposes no grade API. This diagnostic is independent of the historical observer.

The static application has no backend. It reads a generated data file, embeds bounded worlds with a local viewer bundle and links to immutable evidence. Live sharing, distributed play, long-lived accounts and paid access remain external. The repository, CLI name and stored record schema stay stable if the presentation name changes.
